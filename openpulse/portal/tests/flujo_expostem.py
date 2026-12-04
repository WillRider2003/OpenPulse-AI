import base64
from contextlib import asynccontextmanager
import io
import json
import os
import smtplib
import time
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch
from uuid import uuid4
import wave

from fastapi.testclient import TestClient
import httpx
from itsdangerous import TimestampSigner
from openpyxl import Workbook

temporal = TemporaryDirectory(prefix="openpulse-expo-")
os.environ["PORTAL_DATA_DIR"] = temporal.name
os.environ["PORTAL_SECRET"] = "qa-expo-secret"
os.environ["OPENPULSE_ADMIN_SUB"] = str(uuid4())
os.environ["TURN_SECRET"] = "isolated-qa"
import main, sesiones, identidad_admin, admin_api, espacios, preferencias

def cliente(sub, usuario):
    sid = sesiones.crear({"sub":sub, "usuario":usuario, "nombre":usuario}, "")
    raw = base64.b64encode(json.dumps({"sid":sid}).encode())
    c = TestClient(main.app, base_url="https://portal.test")
    c.cookies.set("openpulse_portal_v2", TimestampSigner(os.environ["PORTAL_SECRET"]).sign(raw).decode())
    c.headers.update({"X-CSRF-Token":sesiones.leer(sid)["csrf"]})
    assert c.get("/api/yo").json()["autenticado"]
    return c

ids = [str(uuid4()) for i in range(4)]
a, m, n, o, libre = [cliente(sub, username) for sub, username in zip([os.environ["OPENPULSE_ADMIN_SUB"], *ids],
                                     ["admin","maria.nunez","carlos.leon","ana.luna","otra.persona"])]
personas = [dict(id=i, usuario=u, nombre=u, correo=c, habilitada=True, protegida=False, correo_verificado=True, acciones=[])
            for i,u,c in zip(ids, ("maria.nunez","carlos.leon","ana.luna","otra.persona"),
                             ("maria@example.org","carlos@example.org","ana@example.org","otra@example.org"))]
equipos = "/api/admin/equipos"
def check(r, code=200):
    assert r.status_code == code, (r.request.method, r.request.url.path, r.status_code, r.text[:350])
    return r.json() if r.headers.get("content-type","").startswith("application/json") else r.text

altas, mails, nuevas = [], [], []
class Keycloak:
    async def post(self, url, json):
        altas.append(json)
        sub = str(uuid4())
        nuevas.append(dict(id=sub, usuario=json["username"], nombre=json["firstName"], correo=json["email"],
                          habilitada=True, protegida=False, correo_verificado=False, acciones=json["requiredActions"], creacion=0))
        return httpx.Response(201,headers={"Location":url+"/"+sub},request=httpx.Request("POST",url))
    async def put(self, url, params, json):
        mails.append((params,json))
        return httpx.Response(500 if len(mails)==2 else 204, request=httpx.Request("PUT",url))

@asynccontextmanager
async def kc():
    yield Keycloak()

with patch.object(identidad_admin,"listar",AsyncMock(return_value=personas)), patch.object(identidad_admin,"cliente",kc):
    lote="/api/admin/usuarios/invitaciones/lote"
    texto="Nombre | Apellido | Correo\n María | Núñez | nueva@example.net\n María | Núñez | otra@example.net\n X | Y | nueva@example.net\n inválida"
    check(m.post(lote,json={"texto":texto}),403)
    vista=check(a.post(lote,json={"texto":texto}))
    assert [x["estado"] for x in vista["filas"]]==["lista","lista","duplicada","invalida"]
    assert [x.get("usuario") for x in vista["filas"][:2]]==["maria.nunez.2","maria.nunez.3"]
    assert altas==[]
    check(a.post(lote,json={"texto":texto,"confirmar":True}),422)
    cambios=check(a.post(lote,json={"texto":texto,"confirmar":True,"usuarios":{"2":"desactualizado"}}))
    assert cambios["filas"][0]["estado"]=="revisar" and altas==[]
    res=check(a.post(lote,json={"texto":texto,"confirmar":True,"usuarios":{"2":"maria.nunez.2","3":"maria.nunez.3"}}))
    assert [x["estado"] for x in res["filas"][:2]]==["enviada","pendiente"]
    assert len(altas)==2 and altas[0]["credentials"][0]["temporary"] is True
    acceso={"VERIFY_EMAIL","UPDATE_PASSWORD","CONFIGURE_TOTP"}
    assert set(altas[0]["requiredActions"])==acceso and set(mails[0][1])==acceso and mails[0][0]["lifespan"]==86400
    assert altas[0]["credentials"][0]["value"] not in str(res)
    csv=check(a.post(lote,json={"texto":"\ufeffNombre;Apellido;Correo\n\"Ofelia\";Díaz;correo-invalido", "formato":"csv"}))
    assert csv["filas"][0]["errores"]["correo"]
    corregida=check(a.post(lote,json={"filas":[{"fila":2,"nombres":"Ofelia","apellidos":"Díaz","correo":"ofelia@example.net"}]}))
    assert corregida["filas"][0]["usuario"]=="ofelia.diaz"
    archivo = "/api/admin/usuarios/invitaciones/archivo"
    libro = Workbook()
    for celdas in [("Nombre", "Apellido", "Correo"), ("Ofelia", "Díaz", "ofelia@example.net"),
                   ("Sofía", "Vega"), ("=1+2", "Figueroa", "formula@example.net"), ("123", "321", "nombre@example.net")]:
        libro.active.append(celdas)
    excel = io.BytesIO()
    libro.save(excel)
    ficheros = {"archivo": ("invitaciones.xlsx", excel.getvalue())}
    check(m.post(archivo, files=ficheros), 403)
    check(a.post(archivo, files=ficheros, headers={"X-CSRF-Token":"invalido"}), 403)
    xlsx = check(a.post(archivo, files=ficheros))["filas"]
    assert [f["estado"] for f in xlsx] == ["lista", "invalida", "invalida", "invalida"]
    assert xlsx[1]["errores"]["correo"] and "fórmula" in xlsx[2]["errores"]["nombres"]
    assert set(xlsx[3]["errores"]) == {"nombres","apellidos"}
    csv_excel = {"archivo": ("invitaciones.csv", "Nombre;Apellido;Correo\nMaría;López;ml@example.net".encode("cp1252"))}
    assert check(a.post(archivo, files=csv_excel))["filas"][0]["usuario"] == "maria.lopez"
    txt = {"archivo": ("invitaciones.txt", "Luis | Díaz | ld@example.net".encode("utf-16"))}
    assert check(a.post(archivo, files=txt))["filas"][0]["usuario"] == "luis.diaz"
    for nombre, contenido in (("archivo.xls", b"incorrecto"), ("archivo.xlsx", b"incorrecto"),
                              ("archivo.txt", b""), ("archivo.csv", b"x" * (2*1024*1024+1))):
        check(a.post(archivo, files={"archivo":(nombre, contenido)}), 422)
    assert len(altas) == 2
    # Keycloak devuelve la ficha de la invitación recién creada al revalidar o renovar.
    invitacion=nuevas[0]["id"]
    for cuenta in personas:
        cuenta["creacion"]=0
    personas.extend(nuevas)
    ruta_invitacion="/api/admin/usuarios/"+invitacion
    with patch.object(admin_api,"cuenta_editable",AsyncMock(return_value={"username":"maria.nunez.2","enabled":True,"emailVerified":False,"requiredActions":list(acceso)})):
        check(a.post(ruta_invitacion+"/reenviar-invitacion"),409)
        with preferencias._db() as db:
            db.execute("UPDATE invitacion_envios SET fecha=? WHERE sub=?",(int(time.time())-86410,invitacion))
        assert check(a.get("/api/admin/usuarios?grupo=invitaciones&envio=vencida"))["usuarios"][0]["id"]==invitacion
        assert check(a.post(ruta_invitacion+"/reenviar-invitacion"))["enviada"]
        assert len(check(a.get(ruta_invitacion+"/invitacion/envios"))["envios"])==2
        nuevas[0]["correo_verificado"]=True
        nuevas[0]["acciones"]=[]
        assert check(a.get("/api/admin/usuarios?grupo=invitaciones&envio=activada"))["usuarios"][0]["id"]==invitacion
    print("OK alta masiva: vista previa, duplicados, roles, colisión, clave temporal, acciones, fallo parcial SMTP.")

    check(m.get(equipos),403)
    ficha={"equipo":"Redes","funcion":"Operación","telefono":True}
    assert check(a.put(f"{equipos}/personas/{ids[0]}",json=ficha))["extension"]=="1100"
    assert check(m.get("/api/sip"))["ext"]=="1100"
    assert check(m.get("/api/diagnostico"))=={"extension":"1100","web":True}
    assert check(m.get("/interno/telefonia/extension/1100"))=="1"
    check(a.put(f"{equipos}/personas/{ids[0]}",json=ficha | {"telefono":False}))
    assert check(m.get("/interno/telefonia/extension/1100"))=="0"
    assert check(a.put(f"{equipos}/personas/{ids[0]}",json=ficha))["extension"]=="1100"
    assert check(m.get("/api/espacios"))["inicio_completado"] is False
    check(m.put("/api/espacios/inicio"))
    assert check(m.get("/api/espacios"))["inicio_completado"] is True
    assert next(u for u in check(n.get("/api/config"))["equipo"] if u["kc"]=="maria.nunez")["equipo"]=="Redes"
    print("OK directorio, asignación y revocación de extensión y persistencia de revisión.")

    formato={"nombre":"ExpoSTEM Redes","miembros":ids[:2],"descripcion":"Sala y materiales"}
    check(a.post(equipos+"/proyectos",json=formato | {"sala":"https://example.org/call/123456"}),422)
    proyecto=check(a.post(equipos+"/proyectos",json=formato),201)["id"]
    check(a.post(equipos+"/proyectos",json=formato),409)
    assert check(m.get("/api/espacios"))["proyectos"][0]["id"]==proyecto
    assert check(o.get("/api/espacios"))["proyectos"]==[]
    check(o.get("/api/espacios/"+proyecto),404)
    check(a.get("/api/espacios"),403)

    comunicado={"id":str(uuid4()), "titulo":"Ensayo", "mensaje":"Traer materiales", "proyecto":proyecto}
    prev=check(a.post(equipos+"/avisos",json=comunicado))
    assert set(prev["destinos"])=={"maria.nunez","carlos.leon"}
    check(m.post(equipos+"/avisos",json=comunicado),403)
    check(a.post(equipos+"/avisos",json=comunicado | {"confirmar":True,"email":True}),409)
    aviso=check(a.post(equipos+"/avisos",json=comunicado | {"confirmar":True,"revision":prev["revision"]}))
    assert aviso["total"]==2 and aviso["pendientes"]==0
    assert check(a.post(equipos+"/avisos",json=comunicado | {"confirmar":True}))["total"]==2
    assert not check(o.get("/api/espacios"))["avisos"]
    check(o.put("/api/espacios/avisos/"+aviso["id"]),404)
    check(n.put("/api/espacios/avisos/"+aviso["id"]),204)
    assert check(n.get("/api/espacios"))["avisos"][0]["leido"]
    ext=comunicado | {"id":str(uuid4()),"email":True}
    with patch.object(admin_api.correo_equipo,"disponible",return_value=True), patch.object(admin_api.correo_equipo,"enviar",side_effect=[None, smtplib.SMTPDataError(450,b"retry"),None]) as envio:
        previa=check(a.post(equipos+"/avisos",json=ext))
        check(a.post(equipos+"/avisos",json=ext | {"confirmar":True,"revision":"antigua"}),409)
        assert check(a.post(equipos+"/avisos",json=ext | {"confirmar":True,"revision":previa["revision"]}))["pendientes"]==2
        assert envio.call_count==0
        assert admin_api.correo_equipo.procesar_uno() and admin_api.correo_equipo.procesar_uno()
        detalle=equipos+"/avisos/"+ext["id"]
        assert check(a.get(detalle))["errores"]==1
        assert check(a.post(detalle+"/reintentar",json={}))["encolados"]==1
        assert admin_api.correo_equipo.procesar_uno()
        assert check(a.get(detalle))["aceptados"]==2 and envio.call_count==3
        pendiente=ext | {"id":str(uuid4())}
        previa=check(a.post(equipos+"/avisos",json=pendiente))
        check(a.post(equipos+"/avisos",json=pendiente | {"confirmar":True,"revision":previa["revision"]}))
        trabajo=espacios.tomar_correo()
        with espacios.conexion() as db, db:
            db.execute("UPDATE correo_cola SET tomado=0 WHERE aviso=?", (trabajo["aviso"],))
        segundo=espacios.tomar_correo()
        assert segundo["sub"]!=trabajo["sub"]
        espacios.resultado_email(segundo,"aceptado")
        assert check(a.get(equipos+"/avisos/"+pendiente["id"]))["inciertos"]==1
        assert check(a.post(equipos+"/avisos/"+pendiente["id"]+"/reintentar",json={}))["encolados"]==0
        assert check(a.post(equipos+"/avisos/"+pendiente["id"]+"/reintentar",json={"incluir_inciertos":True}))["encolados"]==1
    print("OK proyectos privados y comunicados por segmento: portada, lectura, fallo SMTP y reintento por destinatario.")

    revision=str(uuid4())
    acta={"titulo":"Revisión Expo","modo":"aprobada","revisado":True,"proyecto":proyecto,"revision":revision,
          "acta":{"resumen":"Revisamos el portal.","temas":["Voz"],"acuerdos":[{"accion":"Validar telefonía","responsable":"Carlos",
                        "cita":"Carlos valida telefonía","marca_s":0.2}]}}
    check(m.post("/api/actas/publicar",json=acta | {"revisado":False}),400)
    check(o.post("/api/actas/publicar",json=acta),404)
    check(m.post("/api/actas/publicar",json=acta))
    check(m.post("/api/actas/publicar",json=acta))
    check(n.post("/api/actas/publicar",json=acta),409)
    espacio=check(n.get("/api/espacios/"+proyecto))
    assert len(espacio["tareas"])==1 and espacio["actas"][0]["resumen"]=="Revisamos el portal."
    id_tarea=espacio["tareas"][0]["id"]
    ruta=f"/api/tareas/{id_tarea}"
    check(n.patch(ruta,json={"responsable":ids[1]}),403)
    check(m.patch(ruta,json={"responsable":ids[2]}),422)
    check(m.patch(ruta,json={"responsable":ids[1],"vencimiento":"2026-12-05"},headers={"X-CSRF-Token":"incorrecto"}),403)
    check(m.patch(ruta,json={"responsable":ids[1],"vencimiento":"2026-12-05"}),204)
    respuesta=check(n.post("/api/chat",json={"modo":"externo","mensajes":[{"role":"user","content":"¿Qué tareas tengo pendientes?"}]}))
    assert "Validar telefonía" in respuesta and "Revisión Expo" in respuesta and "#proyectos" in respuesta
    ruta_audio=f"/api/actas/{revision}/audio"
    bytes_audio=io.BytesIO()
    with wave.open(bytes_audio,"wb") as grabacion:
        grabacion.setparams((1,2,8000,0,"NONE","not compressed"))
        grabacion.writeframes(b"\x00\x00"*4000)
    check(m.put(ruta_audio,files={"audio":("ensayo.wav",bytes_audio.getvalue(),"audio/wav")}),204)
    check(o.get(ruta_audio),404)
    check(n.get(ruta_audio,headers={"Range":"bytes=0-3"}),206)
    assert f"#proyectos/{proyecto}/{id_tarea}" in check(n.post("/api/chat",json={"modo":"local","mensajes":[{"role":"user","content":"¿Qué quedó pendiente y de dónde salió este acuerdo?"}]}))
    assert "Validar telefonía" not in check(o.post("/api/chat",json={"modo":"local","mensajes":[{"role":"user","content":f"Fuente de la tarea {id_tarea}"}]}))
    edicion = formato | {"miembros":[ids[0],ids[3]],"responsable":ids[3],"version":1}
    gestion=equipos+"/proyectos/"+proyecto
    assert check(a.put(gestion,json=edicion))["tareas"][0]["id"]==id_tarea
    check(a.put(gestion,json=edicion | {"confirmar":True}),409)
    assert check(a.put(gestion,json=edicion | {"confirmar":True,"reasignar":ids[3]}))["version"]==2
    check(a.put(gestion,json=edicion | {"confirmar":True,"reasignar":ids[3]}),409)
    check(n.get("/api/espacios/"+proyecto),404)
    check(n.get(ruta_audio),404)
    assert check(a.get(gestion+"/permisos/"+ids[1]))=={"portal":False,"talk":"sin_enlace","archivos":"sin_enlace"}
    assert check(libre.get("/api/espacios/"+proyecto))["historial"]
    check(libre.patch(ruta,json={"vencimiento":"2026-12-06"}),204)
    check(libre.patch(ruta,json={"estado":"completada"}),204)
    check(a.put(gestion,json=edicion | {"version":2,"archivado":True,"confirmar":True}))
    check(libre.patch(ruta,json={"estado":"pendiente"}),422)
    assert check(libre.get("/api/espacios"))["proyectos"][0]["archivado"]
    assert check(libre.get("/api/espacios"))["tareas"][0]["estado"]=="completada"
    print("OK acta aprobada, reintento idempotente, tareas, fecha, guía privada y reproducción parcial de evidencia.")

    ruta="/api/emergencias/mensajes"
    check(m.post(ruta,json={"texto":"Incidencia de ensayo"}),204)
    check(a.post(ruta+"?hilo="+ids[0],json={"texto":"Recibido"}),204)
    hilo=check(a.get("/api/emergencias"))["hilos"][0]
    assert hilo["estado"]=="atencion" and hilo["primera_respuesta"]
    check(n.put(f"/api/admin/emergencias/{ids[0]}/estado",json={"estado":"resuelto"}),403)
    check(a.put(f"/api/admin/emergencias/{ids[0]}/estado",json={"estado":"resuelto"}))
    check(m.post(ruta,json={"texto":"Persiste la incidencia"}),204)
    assert check(a.get("/api/emergencias"))["hilos"][0]["estado"]=="nuevo"

    llamada={"id":str(uuid4()),"direccion":"saliente","resultado":"contestada","contacto":"Contacto privado",
             "duracion":15,"calidad":{"muestras":3,"paquetes":30,"perdida_pct":0.5,"jitter_ms":11,"rtt_ms":22}}
    check(m.post("/api/llamadas",json=llamada),204)
    check(n.get(equipos+"/diagnosticos"),403)
    evidencia=check(a.get(equipos+"/diagnosticos"))["filas"]
    assert len(evidencia)==1 and evidencia[0]["rtt_ms"]==22 and "Contacto privado" not in str(evidencia)
    print("OK emergencias con cambio y reapertura, y telemetría con permisos y sin identidad del interlocutor.")
