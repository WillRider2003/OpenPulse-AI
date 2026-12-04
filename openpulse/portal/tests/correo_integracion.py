import base64
from html.parser import HTMLParser
import json
import os
import time
from urllib.parse import urlsplit
from uuid import uuid4
import httpx
from fastapi.testclient import TestClient
from itsdangerous import TimestampSigner

kc = "http://qa-keycloak:8080"
for _ in range(80):
    try:
        r=httpx.post(kc+"/realms/master/protocol/openid-connect/token",data={
            "grant_type":"password","client_id":"admin-cli","username":"qa-admin","password":os.environ["QA_ADMIN"]},timeout=3)
        if r.status_code==200:
            break
    except httpx.HTTPError:
        pass
    time.sleep(1)
else:
    raise SystemExit("Keycloak PostgreSQL de prueba no inició.")
adm=httpx.Client(base_url=kc,headers={"Authorization":"Bearer "+r.json()["access_token"]})
def ok(r):
    assert r.is_success,(r.request.url.path,r.status_code)
    return r

ok(adm.post("/admin/realms",json={"realm":"openpulse","enabled":True,"sslRequired":"none",
    "smtpServer":{"host":"qa-mail","port":"1025","from":"qa@example.net","auth":"false","starttls":"false","ssl":"false"}}))
base="/admin/realms/openpulse"
client=ok(adm.post(base+"/clients",json={"clientId":"portal-gestion","protocol":"openid-connect","publicClient":False,
    "serviceAccountsEnabled":True,"standardFlowEnabled":False,"directAccessGrantsEnabled":False})).headers["Location"].split("/")[-1]
cuenta=ok(adm.get(base+f"/clients/{client}/service-account-user")).json()["id"]
roles=ok(adm.get(base+"/clients",params={"clientId":"realm-management"})).json()[0]["id"]
permisos=[ok(adm.get(base+f"/clients/{roles}/roles/{rol}")).json() for rol in ["manage-users","view-users","view-events"]]
ok(adm.post(base+f"/users/{cuenta}/role-mappings/clients/{roles}",json=permisos))
os.environ["OPENPULSE_ADMIN_CLIENT_SECRET"]=ok(adm.get(base+f"/clients/{client}/client-secret")).json()["value"]
os.environ["OPENPULSE_ADMIN_SUB"]=str(uuid4())
import main, sesiones, correo_equipo
sid=sesiones.crear({"sub":os.environ["OPENPULSE_ADMIN_SUB"],"usuario":"admin","nombre":"Administración"},"")
raw=base64.b64encode(json.dumps({"sid":sid}).encode())
portal=TestClient(main.app,base_url="http://portal.test")
portal.cookies.set("openpulse_portal_v2",TimestampSigner(os.environ["PORTAL_SECRET"]).sign(raw).decode())
portal.headers.update({"X-CSRF-Token":sesiones.leer(sid)["csrf"]})
lote="/api/admin/usuarios/invitaciones/lote"
datos={"texto":"Ana | Ensayo | ana@example.net\nLuis | Ensayo | luis@example.net"}
previa=ok(portal.post(lote,json=datos)).json()
usuarios={r["fila"]:r["usuario"] for r in previa["filas"]}
res=ok(portal.post(lote,json=datos|{"confirmar":True,"usuarios":usuarios})).json()
assert [f["estado"] for f in res["filas"]]==["enviada","enviada"]

mail=httpx.Client(base_url="http://qa-mail:8025")
def esperar_mail(total):
    for _ in range(16):
        mensajes=ok(mail.get("/api/v1/messages")).json()["messages"]
        if len(mensajes)>=total:
            return mensajes
        time.sleep(0.5)
    raise AssertionError("No llegaron los mensajes al buzón de prueba.")

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a" and dict(attrs).get("href"):
            self.links.append(dict(attrs)["href"])

invitaciones=esperar_mail(2)
assert {m["To"][0]["Address"] for m in invitaciones}=={"ana@example.net","luis@example.net"}
for mensaje in invitaciones:
    contenido=ok(mail.get("/api/v1/message/"+mensaje["ID"])).json()
    enlaces=Links()
    enlaces.feed(contenido["HTML"])
    activar=next(url for url in enlaces.links if "action-token" in url)
    assert urlsplit(activar).hostname=="qa-keycloak"
    r=httpx.get(activar,follow_redirects=True)
    assert r.is_success and "error" not in urlsplit(str(r.url)).path
print("Keycloak y PostgreSQL: dos invitaciones recibidas en SMTP de ensayo y enlaces de activación respondieron.")

for m in ok(adm.get(base+"/users")).json():
    if m["username"] in usuarios.values():
        ok(adm.put(base+f"/users/{m['id']}",json={"enabled":True,"emailVerified":True,"requiredActions":[]}))
aviso={"id":str(uuid4()),"titulo":"Ensayo de comunicado","mensaje":"Mensaje de la cola persistente.","email":True}
r=ok(portal.post("/api/admin/equipos/avisos",json=aviso)).json()
a=ok(portal.post("/api/admin/equipos/avisos",json=aviso|{"confirmar":True,"revision":r["revision"]})).json()
assert a["pendientes"]==2 and correo_equipo.procesar_uno() and correo_equipo.procesar_uno()
assert len([m for m in esperar_mail(4) if m["Subject"]=="Ensayo de comunicado"])==2
assert ok(portal.get("/api/admin/equipos/avisos/"+a["id"])).json()["aceptados"]==2
print("Comunicados: dos entregas al SMTP local con STARTTLS y el historial marcó la aceptación.")
