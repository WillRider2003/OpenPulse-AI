"""Verificación del calendario con identidades y salas de ensayo."""
import base64
import datetime as dt
import json
import os
import time
from tempfile import TemporaryDirectory
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from fastapi.testclient import TestClient
from itsdangerous import TimestampSigner

temporal = TemporaryDirectory(prefix="openpulse-agenda-")
os.environ.update(PORTAL_DATA_DIR=temporal.name, PORTAL_SECRET="agenda-qa", NC_BOT_PASSWORD="ensayo",
                  OPENPULSE_ADMIN_SUB=str(uuid4()))

import agenda
import espacios
import main
import sesiones

sub1, sub2, sub3 = [str(uuid4()) for _ in range(3)]
equipo = [{"id":sub,"usuario":nombre,"nombre":nombre,"habilitada":True,
           "protegida":False,"correo_verificado":True,"acciones":[]} 
          for sub,nombre in [(sub1,"organiza"),(sub2,"invitada"),(sub3,"externa")]]
chat = "salachat"
salas = {}
creadas = []


def cliente(sub, usuario):
    sid = sesiones.crear({"sub":sub,"usuario":usuario,"nombre":usuario},"")
    raw = base64.b64encode(json.dumps({"sid":sid}).encode())
    c = TestClient(main.app, base_url="https://portal.test")
    c.cookies.set("openpulse_portal_v2",TimestampSigner(os.environ["PORTAL_SECRET"]).sign(raw).decode())
    c.headers.update({"X-CSRF-Token":sesiones.leer(sid)["csrf"]})
    return c


def toma(c, estado=200):
    assert c.status_code == estado, (c.request.method,c.request.url.path,c.status_code,c.text[:400])
    return c.json() if c.headers.get("content-type","").startswith("application/json") else c.text


def ocs(metodo,ruta,datos=None,timeout=8):
    partes = ruta.split("/")
    base = partes[-1]
    if metodo == "POST" and base == "room":
        assert datos["roomType"] == 2
        token = f"privada{len(creadas)+1}"
        salas[token] = {main.NC_BOT_USER}
        creadas.append(token)
        resultado = {"token":token,"type":2}
    elif base == "participants":
        integrantes = salas[partes[-2]]
        if metodo == "POST":
            assert datos["source"] == "users"
            integrantes.add(datos["newParticipant"])
        resultado = [{"actorType":"users","actorId":u} for u in integrantes]
    else:
        resultado = {"token":base,"type":2}
    return {"ocs":{"meta":{"statuscode":200},"data":resultado}}


async def talk(request,metodo,ruta):
    assert metodo == "GET" and f"/{chat}" in ruta
    from fastapi import HTTPException
    if main.sesion_actual(request)["usuario"]["sub"] == sub3:
        raise HTTPException(404)
    if ruta.endswith("/participants"):
        return 200, [{"actorType":"users","actorId":u} for u in ("organiza","invitada")]
    return 200, {"type":1,"name":"invitada"}


o = cliente(sub1,"organiza")
i = cliente(sub2,"invitada")
x = cliente(sub3,"externa")
admin = cliente(os.environ["OPENPULSE_ADMIN_SUB"],"admin")
fecha = dt.datetime.now(dt.UTC) + dt.timedelta(days=1)
formato = {"id":str(uuid4()),"titulo":"Reunión, café y datos", "notas":"Revisar un acuerdo\nX-PRUEBA: no es cabecera.",
           "inicio":fecha.isoformat(),"fin":(fecha+dt.timedelta(minutes=30)).isoformat(),
           "chat":chat,"invitados":[sub2]}
rango = {"desde":(fecha-dt.timedelta(days=2)).date(),"hasta":(fecha+dt.timedelta(days=3)).date()}

with patch.object(main.identidad_admin,"listar",AsyncMock(return_value=equipo)), patch.object(main,"_ocs",ocs), patch.object(main,"_talk",talk):
    assert [p["sub"] for p in toma(o.get("/api/calendario/invitables",params={"chat":chat}))["personas"]]==[sub2]
    toma(x.get("/api/calendario/invitables",params={"chat":chat}),404)
    toma(admin.get("/api/calendario",params=rango),403)
    toma(o.post("/api/calendario/reuniones",json=formato,headers={"X-CSRF-Token":"incorrecto"}),403)
    toma(o.post("/api/calendario/reuniones",json=formato | {"inicio":formato["fin"]}),422)
    toma(o.post("/api/calendario/reuniones",json=formato | {"invitados":[sub3]}),422)
    assert salas == {}
    reunion = toma(o.post("/api/calendario/reuniones",json=formato),201)
    ruta = "/api/calendario/reuniones/"+reunion["id"]
    assert reunion["organiza"] and reunion["estado"]=="programada"
    assert salas["privada1"]=={main.NC_BOT_USER,"organiza","invitada"}
    toma(o.post("/api/calendario/reuniones",json=formato),201)
    assert len(creadas)==1
    assert toma(i.get("/api/calendario",params=rango|{"chat":chat}))["eventos"][0]["respuesta"]=="pendiente"
    assert toma(x.get("/api/calendario",params=rango))["eventos"]==[]
    toma(x.get(ruta),404)
    toma(x.get(ruta+"/evento.ics"),404)
    toma(x.put(ruta+"/respuesta",json={"version":1,"respuesta":"aceptada"}),404)
    toma(i.post(ruta+"/cancelar",json={"version":1}),403)
    descarga=i.get(ruta+"/evento.ics")
    assert descarga.headers["content-disposition"] == 'attachment; filename="openpulse-reunion.ics"'
    ics=toma(descarga)
    assert "\r\nBEGIN:VEVENT\r\n" in ics and "Reunión\\, café y datos" in ics and "\\nX-PRUEBA" in ics
    assert max(len(l.encode()) for l in ics.split("\r\n"))<=75
    assert "DTSTART:"+fecha.strftime("%Y%m%dT%H%M%SZ") in ics
    assert toma(i.get("/api/espacios"))["proxima_reunion"]["id"] == reunion["id"]

    agenda.entregar_avisos()
    agenda.entregar_avisos()
    avisos = toma(i.get("/api/notificaciones",params={"tipo":"reuniones"}))["notificaciones"]
    assert len(avisos)==1 and avisos[0]["titulo"]=="Invitación a reunión" and avisos[0]["sala"]==reunion["id"]
    assert toma(i.put(ruta+"/respuesta",json={"version":1,"respuesta":"aceptada"}))["respuesta"]=="aceptada"
    datos = {k:formato[k] for k in ("titulo","notas","inicio","fin")}
    datos["inicio"]=(fecha+dt.timedelta(minutes=30)).isoformat()
    datos["fin"]=(fecha+dt.timedelta(minutes=60)).isoformat()
    assert toma(o.put(ruta,json=datos | {"version":1}))["version"]==2
    toma(i.put(ruta+"/respuesta",json={"version":1,"respuesta":"aceptada"}),409)
    assert toma(i.get(ruta))["respuesta"]=="pendiente"
    # El proceso despierta después de un reinicio y retoma los avisos que siguen vigentes.
    with agenda.conexion() as db, db:
        db.execute("UPDATE avisos_agenda SET momento=? WHERE tipo='recordatorio'",(int(time.time())-10,))
    agenda.entregar_avisos()
    agenda.entregar_avisos()
    avisos=toma(i.get("/api/notificaciones",params={"tipo":"reuniones"}))["notificaciones"]
    assert {a["titulo"] for a in avisos}=={"Invitación a reunión","Reunión actualizada","Tu reunión empieza pronto"}
    assert len(avisos)==3
    assert toma(o.post(ruta+"/cancelar",json={"version":2}))["estado"]=="cancelada"
    agenda.entregar_avisos()
    assert toma(i.get("/api/notificaciones",params={"tipo":"reuniones"}))["notificaciones"][0]["titulo"]=="Reunión cancelada"
    toma(i.get(ruta+"/evento.ics"),409)
    assert toma(i.get("/api/espacios"))["proxima_reunion"] is None

    proyecto = str(uuid4())
    espacios.crear_proyecto(proyecto,"Revisión del proyecto","","https://example.net/call/test","",
                            equipo[:2],reunion=fecha.isoformat())
    assert next(e for e in toma(i.get("/api/calendario",params=rango))["eventos"] if e["tipo"]=="proyecto")["id"]==proyecto
    toma(x.get("/api/calendario/proyectos/"+proyecto+"/evento.ics"),404)
    toma(x.get("/api/calendario/proyectos/"+proyecto),404)
    assert toma(i.get("/api/calendario/proyectos/"+proyecto))["tipo"]=="proyecto"
    espacios.entregar_avisos_proyecto()
    espacios.entregar_avisos_proyecto()
    avisos=toma(i.get("/api/notificaciones",params={"tipo":"reuniones"}))["notificaciones"]
    assert len([a for a in avisos if a["seccion"]=="calendario-proyecto" and a["sala"]==proyecto])==1

    # Un fallo de Talk conserva la sala privada y queda fuera del calendario hasta el reintento.
    otro=formato | {"id":str(uuid4())}
    def ocs_corta(metodo,ruta,datos=None,timeout=8):
        if metodo=="POST" and ruta.endswith("/participants") and datos["newParticipant"]=="invitada":
            raise OSError("corte de ensayo")
        return ocs(metodo,ruta,datos,timeout)
    with patch.object(main,"_ocs",ocs_corta):
        toma(o.post("/api/calendario/reuniones",json=otro),502)
        toma(i.get("/api/calendario/reuniones/"+otro["id"]),404)
    toma(o.post("/api/calendario/reuniones",json=otro),201)
    assert len(creadas)==2 and salas["privada2"]=={main.NC_BOT_USER,"organiza","invitada"}

print("OK: calendario privado, creación desde chat, repetición segura, agenda de proyectos, archivo iCalendar, avisos únicos, respuesta, reprogramación, cancelación y recuperación.")
