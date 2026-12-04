"""
OpenPulse AI - Portal unificado de comunicaciones (FastAPI, MIT).

Reune en un solo lugar, con el mismo inicio de sesion (Keycloak OIDC + TOTP):
  * Telefonia IP (directorio de extensiones -> Linphone via enlaces sip:)
  * Chat, video y presencia (Nextcloud Talk) y nube privada (Nextcloud + Collabora)
  * Asistente de IA local (chat con Ollama) y actas de reunion con revision humana
  * Estado de los servicios y accesos al monitoreo del SLA
"""
import asyncio
import base64
import datetime
import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from contextlib import asynccontextmanager
from pathlib import Path as RutaArchivo
from threading import BoundedSemaphore
from typing import Annotated, Literal
from uuid import UUID

import httpx
from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi import Path as ParamRuta
from fastapi.responses import PlainTextResponse, FileResponse, JSONResponse, RedirectResponse, Response, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StringConstraints
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

import acta_core
import agenda
import admin_api
import auditoria
import chat_pool
import conversaciones
import correo_equipo
import emergencias
import espacios
import seguridad_asistente
import identidad_admin
import llamadas
import monitoreo
import preferencias
import sesiones
import talk_usuario

# ------------------------------------------------------------------ configuracion
HOST_IP = os.environ.get("HOST_IP", "localhost")
REQUIRE_LOGIN = os.environ.get("PORTAL_REQUIRE_LOGIN", "true").lower() != "false"
KC_REALM_URL = os.environ.get("KC_REALM_URL", f"http://{HOST_IP}:8081/realms/openpulse")
KC_BACKCHANNEL = os.environ.get("KC_BACKCHANNEL_URL") or KC_REALM_URL
KC_CLIENT_ID = os.environ.get("KC_CLIENT_ID", "portal")
COOKIE_SEGURA = os.environ.get("PORTAL_SECURE_COOKIE", "false").lower() == "true"
NC_INTERNAL = os.environ.get("NC_INTERNAL_URL", "http://nextcloud")
NC_PUBLIC = os.environ.get("NC_PUBLIC_URL", f"http://{HOST_IP}:8080")
# Talk por HTTPS: el navegador solo permite camara y microfono en conexiones seguras
NC_HTTPS = os.environ.get("NC_HTTPS_URL", f"https://{HOST_IP}:8443")
NC_SSO_PROVIDER = os.environ.get("NC_SSO_PROVIDER_ID", "")
NC_BOT_USER = os.environ.get("NC_BOT_USER", "asistente")
NC_BOT_PASSWORD = os.environ.get("NC_BOT_PASSWORD", "")
TALK_ROOM_NAME = os.environ.get("TALK_ROOM_NAME", "Actas Andes")
TALK_GROUP = os.environ.get("TALK_GROUP", "openpulse")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://ollama:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:7b")
OLLAMA_ENABLED = os.environ.get("OPENPULSE_OLLAMA_ENABLED", "true").lower() == "true"
CHAT_POOL = tuple(p for p in chat_pool.proveedores(OLLAMA_URL, OLLAMA_MODEL) if OLLAMA_ENABLED or p.externo)
WHISPER_URL = os.environ.get("WHISPER_URL", "http://whisper:9000")
MAX_AUDIO_MB = int(os.environ.get("MAX_AUDIO_MB", "40"))
MAX_AUDIO_MIN = int(os.environ.get("MAX_AUDIO_MIN", "20"))
TURNO_AUDIO = BoundedSemaphore(1)
TURN_SECRET = os.environ.get("TURN_SECRET", "")
TURN_TTL_S = 8 * 3600

EQUIPO = [
    {"nombre": "Willian Antaurco", "rol": "Integración y SSO", "ext": "1001", "nc": "wantaurco", "kc": "willian.antaurco"},
    {"nombre": "Rosell Pretel", "rol": "Voz y telefonía IP", "ext": "1002", "nc": "rpretel", "kc": "rosell.pretel"},
    {"nombre": "Abdón Vallejo", "rol": "Video, chat y presencia", "ext": "1003", "nc": "avallejo", "kc": "abdon.vallejo"},
    {"nombre": "Lucía Gil", "rol": "Documentos e IA", "ext": "1004", "nc": "lgil", "kc": "lucia.gil"},
    {"nombre": "Luis Paredes", "rol": "QoS y monitoreo", "ext": "1005", "nc": "lparedes", "kc": "luis.paredes"},
]

if os.environ.get("OPENPULSE_NC_UID_MODE") == "oidc":
    EQUIPO = [{**persona, "nc": persona["kc"]} for persona in EQUIPO]

def acceso_nextcloud(ruta: str) -> str:
    if NC_SSO_PROVIDER.isdecimal():
        consulta = urllib.parse.urlencode({"redirectUrl": ruta})
        return f"{NC_HTTPS}/index.php/apps/user_oidc/login/{NC_SSO_PROVIDER}?{consulta}"
    return f"{NC_HTTPS}{ruta}"


ENLACES = {
    "nextcloud": acceso_nextcloud("/apps/files/"),
    "talk": acceso_nextcloud("/apps/spreed/"),
    "archivos": acceso_nextcloud("/apps/files/"),
    "nextcloud_https": NC_HTTPS,
    "grafana": f"http://{HOST_IP}:3000",
    "prometheus": "/api/monitoreo",
    "uptime": f"http://{HOST_IP}:3001",
    "keycloak_cuenta": f"{KC_REALM_URL}/account/",
    "keycloak_seguridad": f"{KC_REALM_URL}/account/account-security/signing-in",
}

if os.getenv("OPENPULSE_MONITOR_LOCAL") == "true":
    for enlace in ("grafana", "uptime"):
        ENLACES.pop(enlace, None)


logger = logging.getLogger(__name__)


@asynccontextmanager
async def ciclo(_):
    tareas = [asyncio.create_task(vigilar_servicios()), asyncio.create_task(correo_equipo.vigilar_cola()),
              asyncio.create_task(agenda.vigilar())]
    try:
        yield
    finally:
        for tarea in tareas:
            tarea.cancel()
        await asyncio.gather(*tareas, return_exceptions=True)


app = FastAPI(title="OpenPulse AI - Portal", docs_url=None, redoc_url=None, lifespan=ciclo)
app.include_router(admin_api.router)
app.add_middleware(
    SessionMiddleware,
    secret_key=os.environ.get("PORTAL_SECRET") or secrets.token_urlsafe(32),
    session_cookie="openpulse_portal_v2",
    same_site="lax",
    https_only=COOKIE_SEGURA,
    max_age=sesiones.DURACION,
)
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.middleware("http")
async def proteger_respuestas(request: Request, call_next):
    origen = request.headers.get("origin")
    if (request.method in {"POST", "PUT", "PATCH", "DELETE"}
            and origen is not None and origen != _base_url(request)):
        response = JSONResponse({"error": "La petición debe venir del portal."}, status_code=403)
    else:
        try:
            response = await call_next(request)
        except Exception:
            await registrar_peticion(request, 500)
            raise
    await registrar_peticion(request, response.status_code)
    if getattr(request.state, "conservar_cookie", False):
        response.raw_headers = [
            (key, value) for key, value in response.raw_headers
            if key.lower() != b"set-cookie" or not value.startswith(b"openpulse_portal_v2=")
        ]
    if request.url.path.startswith(("/portal", "/api/", "/auth/", "/login")):
        response.headers["Cache-Control"] = "no-store, private"
        response.headers["Pragma"] = "no-cache"
    if "openpulse_portal" in request.cookies:
        response.delete_cookie("openpulse_portal", secure=COOKIE_SEGURA, httponly=True)
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


async def registrar_peticion(request, estado_http):
    ruta = getattr(request.scope.get("route"), "path", "")
    if not ruta.startswith(("/api/", "/auth/")):
        return
    if ruta == "/api/presencia/latido" and estado_http < 400:
        return
    if request.method == "GET" and not ruta.startswith("/auth/") and estado_http not in (403, 429) and estado_http < 500:
        return
    categoria = "Acceso" if ruta.startswith("/auth/") else "Portal"
    try:
        await asyncio.to_thread(auditoria.registrar, categoria, f"{request.method} {ruta}",
                                getattr(request.state, "actor", ""), str(estado_http))
    except Exception:
        logger.exception("No se pudo escribir el registro de auditoría")


# ------------------------------------------------------------------ sesion / SSO (OIDC + PKCE)
def sesion_actual(request: Request) -> dict | None:
    sesion = sesiones.leer(request.session.get("sid"))
    if sesion:
        request.state.actor = sesion["usuario"].get("usuario", "")
    return sesion


def usuario_actual(request: Request) -> dict:
    sesion = sesion_actual(request)
    if sesion:
        return sesion["usuario"]
    if not REQUIRE_LOGIN:
        return {"usuario": "invitado", "nombre": "Invitado (modo demo sin SSO)", "email": ""}
    raise HTTPException(status_code=401, detail="Inicia sesion con Keycloak")


def miembro_comunicaciones(usuario: dict = Depends(usuario_actual)) -> dict:
    if identidad_admin.es_admin(usuario):
        raise HTTPException(403, "Las comunicaciones están reservadas para las cuentas de miembro.")
    return usuario


def _base_url(request: Request) -> str:
    return str(request.base_url).rstrip("/")


@app.get("/auth/login")
def login(request: Request):
    if sesion_actual(request):
        return RedirectResponse("/portal")
    return redireccion_keycloak(request)


def redireccion_keycloak(request, cambiar_clave=False):
    request.session.setdefault("navegador", secrets.token_urlsafe(32))
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = secrets.token_urlsafe(24)
    pendiente = {"state": state, "verifier": verifier}
    request.session["oidc_clave" if cambiar_clave else "oidc"] = pendiente
    params = {
        "client_id": KC_CLIENT_ID,
        "response_type": "code",
        "scope": "openid profile email",
        "redirect_uri": f"{_base_url(request)}/auth/callback",
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
        "prompt": "login",
    }
    if cambiar_clave:
        params.update(kc_action="UPDATE_PASSWORD", login_hint=sesion_actual(request)["usuario"]["usuario"])
    return RedirectResponse(f"{KC_REALM_URL}/protocol/openid-connect/auth?{urllib.parse.urlencode(params)}")


@app.get("/auth/cambiar-contrasena")
def cambiar_contrasena(request: Request):
    if not sesion_actual(request):
        return RedirectResponse("/login")
    return redireccion_keycloak(request, cambiar_clave=True)


@app.get("/auth/callback")
async def callback(request: Request, code: str = "", state: str = "", error: str = ""):
    if sesion_actual(request):
        pendiente_clave = request.session.get("oidc_clave")
        if pendiente_clave and state == pendiente_clave.get("state"):
            request.session.pop("oidc_clave")
            return RedirectResponse("/portal#cuenta")
        return RedirectResponse("/portal")
    pendiente = request.session.get("oidc")
    if error or not pendiente or state != pendiente.get("state") or not code:
        request.state.conservar_cookie = True
        return RedirectResponse("/login?error=sso")
    request.session.pop("oidc", None)
    async with httpx.AsyncClient(timeout=15, follow_redirects=False) as cli:
        tok = await cli.post(f"{KC_BACKCHANNEL}/protocol/openid-connect/token", data={
            "grant_type": "authorization_code",
            "client_id": KC_CLIENT_ID,
            "code": code,
            "redirect_uri": f"{_base_url(request)}/auth/callback",
            "code_verifier": pendiente["verifier"],
        })
        if tok.status_code != 200:
            return RedirectResponse("/login?error=token")
        tokens = tok.json()
        info = await cli.get(f"{KC_BACKCHANNEL}/protocol/openid-connect/userinfo",
                             headers={"Authorization": f"Bearer {tokens['access_token']}"})
        if info.status_code != 200:
            return RedirectResponse("/login?error=userinfo")
        datos = info.json()
    if not datos.get("sub") or not datos.get("preferred_username"):
        return RedirectResponse("/login?error=userinfo")
    usuario = {
        "sub": datos["sub"],
        "usuario": datos["preferred_username"],
        "nombre": datos.get("name") or datos.get("preferred_username", ""),
        "nombres": datos.get("given_name") or "",
        "apellidos": datos.get("family_name") or "",
        "email": datos.get("email", ""),
        "email_verificado": datos.get("email_verified") is True,
    }
    navegador = request.session.get("navegador") or secrets.token_urlsafe(32)
    request.state.actor = usuario["usuario"]
    try:
        sid = sesiones.crear(usuario, tokens.get("id_token", ""), request.session.get("sid"), tokens, navegador)
    except sesiones.CuentaSuspendida:
        auditoria.registrar("Acceso", "Ingreso bloqueado", usuario["usuario"], "denegado")
        return RedirectResponse("/login?error=suspendida")
    except sesiones.SesionOcupada:
        # Do not overwrite the session cookie set by the successful parallel OIDC callback.
        request.state.conservar_cookie = True
        return RedirectResponse("/portal")
    request.session.clear()
    request.session.update(sid=sid, navegador=navegador)
    try:
        await asyncio.to_thread(preferencias.activar_invitaciones, (usuario["sub"],))
    except sqlite3.Error:
        logger.warning("No se pudo registrar la activación de la invitación", exc_info=True)
    auditoria.registrar("Acceso", "Sesión iniciada", usuario["usuario"])
    return RedirectResponse("/portal")


@app.post("/auth/logout")
def logout(request: Request, csrf: str = Form("")):
    sesion = sesion_actual(request)
    if not sesion:
        return RedirectResponse("/", status_code=303)
    if not hmac.compare_digest(csrf.encode(), sesion["csrf"].encode()):
        raise HTTPException(403, "Solicitud de cierre de sesión inválida")
    sesiones.revocar(request.session.get("sid"))
    auditoria.registrar("Acceso", "Sesión cerrada", sesion["usuario"].get("usuario", ""))
    request.session.clear()
    params = {"client_id": KC_CLIENT_ID, "post_logout_redirect_uri": f"{_base_url(request)}/"}
    if sesion["id_token"]:
        params["id_token_hint"] = sesion["id_token"]
    return RedirectResponse(f"{KC_REALM_URL}/protocol/openid-connect/logout?{urllib.parse.urlencode(params)}", status_code=303)


# ------------------------------------------------------------------ paginas y configuracion
@app.get("/")
def inicio():
    return FileResponse(os.path.join(STATIC_DIR, "landing.html"))


@app.get("/login")
def pagina_acceso(request: Request, error: str = ""):
    if sesion_actual(request) or not REQUIRE_LOGIN:
        return RedirectResponse("/portal")
    if error:
        return FileResponse(os.path.join(STATIC_DIR, "login.html"))
    return login(request)


@app.get("/portal")
def pagina_portal(request: Request):
    if REQUIRE_LOGIN and not sesion_actual(request):
        return RedirectResponse("/login")
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/api/yo")
def yo(request: Request):
    sesion = sesion_actual(request)
    usuario = sesion["usuario"] if sesion else None
    if not usuario and not REQUIRE_LOGIN:
        usuario = usuario_actual(request)
    if identidad_admin.es_admin(usuario):
        usuario = {**usuario, "nombre": emergencias.NOMBRE}
    return {"autenticado": bool(usuario), "usuario": usuario, "requiere_login": REQUIRE_LOGIN,
            "csrf": sesion["csrf"] if sesion else "", "administrador": identidad_admin.es_admin(usuario),
            "vence": sesion["vence"] if sesion else None, "ahora": int(time.time())}


def cuenta_portal(request: Request, usuario: dict = Depends(usuario_actual)):
    if not usuario.get("sub"):
        raise HTTPException(403, "Esta función requiere una cuenta de Keycloak.")
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        sesion = sesion_actual(request)
        csrf = request.headers.get("X-CSRF-Token", "")
        if not hmac.compare_digest(csrf.encode(), sesion["csrf"].encode()):
            raise HTTPException(403, "Recarga el portal para validar esta acción.")
    return usuario


NombrePerfil = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=75,
                                                pattern=r"^[^\x00-\x1F\x7F]+$")]


class NombreCuenta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nombres: NombrePerfil
    apellidos: NombrePerfil


@app.get("/api/perfil")
async def leer_perfil(usuario: dict = Depends(cuenta_portal)):
    if identidad_admin.es_admin(usuario):
        return {"nombres": "Administración", "apellidos": "OpenPulse",
                "usuario": usuario["usuario"], "tiene_foto": preferencias.foto(usuario["sub"]) is not None}
    try:
        async with identidad_admin.cliente() as http:
            identidad = await identidad_admin.get(http, "/users/" + urllib.parse.quote(usuario["sub"], safe=""))
    except admin_api.ERRORES_IDENTIDAD:
        raise HTTPException(503, "No se pudo consultar el perfil en Keycloak.") from None
    return {"nombres": identidad.get("firstName", ""), "apellidos": identidad.get("lastName", ""),
            "usuario": usuario["usuario"], "tiene_foto": preferencias.foto(usuario["sub"]) is not None}


@app.put("/api/perfil")
async def actualizar_perfil(datos: NombreCuenta, usuario: dict = Depends(cuenta_portal)):
    if identidad_admin.es_admin(usuario):
        raise HTTPException(403, "El nombre de la cuenta administradora es fijo.")
    sub = usuario["sub"]
    try:
        async with identidad_admin.cliente() as http:
            respuesta = await http.put(identidad_admin.API + "/users/" + urllib.parse.quote(sub, safe=""),
                                       json={"firstName": datos.nombres, "lastName": datos.apellidos})
            if respuesta.status_code == 400:
                raise HTTPException(422, "Keycloak no aceptó los nombres ingresados.")
            respuesta.raise_for_status()
    except admin_api.ERRORES_IDENTIDAD:
        raise HTTPException(503, "No se pudo guardar el perfil en Keycloak.") from None
    sesiones.actualizar_nombre(sub, datos.nombres, datos.apellidos)
    nombre = f"{datos.nombres} {datos.apellidos}"
    preferencias.guardar_nombre(usuario["usuario"], nombre)
    auditoria.registrar("Usuarios", "Perfil actualizado", usuario["usuario"])
    return {**datos.model_dump(), "nombre": nombre}


@app.get("/api/perfil/foto")
def foto_perfil(usuario: dict = Depends(cuenta_portal)):
    imagen = preferencias.foto(usuario["sub"])
    if imagen is None:
        raise HTTPException(404, "Esta cuenta no tiene foto.")
    return Response(imagen, media_type="image/jpeg")


@app.put("/api/perfil/foto", status_code=204)
async def subir_foto(request: Request, usuario: dict = Depends(cuenta_portal)):
    datos = bytearray()
    async for bloque in request.stream():
        if len(datos) + len(bloque) > preferencias.MAX_FOTO:
            raise HTTPException(413, "La imagen supera los 5 MB.")
        datos.extend(bloque)
    try:
        imagen = await asyncio.to_thread(preferencias.normalizar_foto, datos)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    await asyncio.to_thread(preferencias.guardar_foto, usuario["sub"], imagen)
    return Response(status_code=204)


@app.delete("/api/perfil/foto", status_code=204)
def quitar_foto(usuario: dict = Depends(cuenta_portal)):
    preferencias.guardar_foto(usuario["sub"], None)
    return Response(status_code=204)


@app.get("/api/notificaciones", dependencies=[Depends(miembro_comunicaciones)])
def centro_notificaciones(
    estado: Literal["todas", "sin_leer", "leidas"] = "todas",
    tipo: Literal["todos", "mensajes", "videollamadas", "llamadas", "reuniones"] = "todos",
    pagina: int = Query(1, ge=1, le=200),
    limite: int = Query(50, ge=1, le=50),
    usuario: dict = Depends(cuenta_portal),
):
    return preferencias.notificaciones(usuario["sub"], estado, tipo, pagina, limite)


class PreferenciasBandeja(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mensajes: StrictBool
    videollamadas: StrictBool
    llamadas: StrictBool


@app.get("/api/notificaciones/preferencias", dependencies=[Depends(miembro_comunicaciones)])
def ver_preferencias_bandeja(usuario: dict = Depends(cuenta_portal)):
    return preferencias.bandeja(usuario["sub"])


@app.put("/api/notificaciones/preferencias", dependencies=[Depends(miembro_comunicaciones)])
def cambiar_preferencias_bandeja(cambio: PreferenciasBandeja, usuario: dict = Depends(cuenta_portal)):
    preferencias.guardar_bandeja(usuario["sub"], cambio.model_dump())
    return cambio


class EstadoLectura(BaseModel):
    model_config = ConfigDict(extra="forbid")
    leida: StrictBool


@app.put("/api/notificaciones/{identificador}/lectura", dependencies=[Depends(miembro_comunicaciones)], status_code=204)
def estado_lectura(cambio: EstadoLectura, identificador: int = ParamRuta(ge=1, le=2**63 - 1),
                   usuario: dict = Depends(cuenta_portal)):
    if not preferencias.actualizar_lectura(usuario["sub"], identificador, cambio.leida):
        raise HTTPException(404, "No se encontró el aviso.")
    return Response(status_code=204)


@app.put("/api/notificaciones/leer", dependencies=[Depends(miembro_comunicaciones)], status_code=204)
def leer_notificaciones(id: int | None = Query(None, ge=1), usuario: dict = Depends(cuenta_portal)):
    preferencias.marcar_leidas(usuario["sub"], id)
    return Response(status_code=204)


class MensajeEmergencia(BaseModel):
    model_config = ConfigDict(extra="forbid")
    texto: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1200)]


@app.get("/api/emergencias")
def estado_emergencias(usuario: dict = Depends(cuenta_portal)):
    administrador = identidad_admin.es_admin(usuario)
    return {"privacidad": emergencias.privacidad(), "extension": emergencias.EXTENSION,
            "hilos": emergencias.hilos() if administrador else [],
            "incidente": None if administrador else emergencias.incidente(usuario["sub"])}


def hilo_emergencia(usuario, hilo):
    if identidad_admin.es_admin(usuario):
        if hilo is None:
            raise HTTPException(422, "Selecciona la conversación que quieres responder.")
        return str(hilo), True
    if hilo is not None:
        raise HTTPException(403, "Solo tienes acceso a tu propia conversación.")
    return usuario["sub"], False


@app.get("/api/emergencias/mensajes")
def mensajes_emergencia(hilo: UUID | None = None, usuario: dict = Depends(cuenta_portal)):
    sub, _ = hilo_emergencia(usuario, hilo)
    return {"mensajes": emergencias.mensajes(sub)}


@app.post("/api/emergencias/mensajes", status_code=204)
def enviar_emergencia(datos: MensajeEmergencia, hilo: UUID | None = None,
                      usuario: dict = Depends(cuenta_portal)):
    sub, administrador = hilo_emergencia(usuario, hilo)
    try:
        enviado = emergencias.enviar(sub, usuario, datos.texto, administrador)
    except emergencias.PrivacidadActiva:
        raise HTTPException(403, "La administración cerró temporalmente el canal de emergencia.") from None
    if not enviado:
        raise HTTPException(404, "La conversación no existe.")
    return Response(status_code=204)


@app.get("/interno/telefonia/emergencias", response_class=PlainTextResponse, include_in_schema=False)
def emergencia_pbx():
    # Asterisk consulta este indicador antes de timbrar. Solo expone la política, sin presencia.
    habilitado = bool(identidad_admin.ADMIN_SUB and TURN_SECRET) and not emergencias.privacidad()
    return PlainTextResponse("1" if habilitado else "0", headers={"Cache-Control": "no-store"})


def directorio_portal():
    nombres = preferencias.nombres()
    fichas = {p["usuario"]: p for p in espacios.directorio() if not sesiones.suspendida(p["sub"])}
    equipo = []
    for integrante in EQUIPO:
        ficha = fichas.pop(integrante["kc"], {})
        equipo.append({**integrante, "nombre": nombres.get(integrante["kc"], integrante["nombre"]),
                       "rol": ficha.get("funcion") or integrante["rol"], "equipo": ficha.get("equipo", "")})
    equipo.extend({"nc": p["usuario"], "kc": p["usuario"], "nombre": nombres.get(p["usuario"], p["nombre"]),
                   "ext": p["extension"] if p["telefono"] else "", "rol": p["funcion"], "equipo": p["equipo"],
                   "web_solo": True} for p in fichas.values())
    return equipo


@app.get("/api/espacios")
def panel_espacios(usuario: dict = Depends(cuenta_portal)):
    if identidad_admin.es_admin(usuario):
        raise HTTPException(403, "Consulta los proyectos desde el panel de administración.")
    sub = usuario["sub"]
    ahora = int(time.time())
    programadas = [evento_publico(f,sub) for f in agenda.listar(sub, ahora, ahora + 93*86400)
                  if f["estado"] == "programada" and f["respuesta"] != "rechazada" and f["inicio"] > ahora]
    programadas += [f for f in reuniones_proyecto(sub) if f["inicio"] > ahora]
    return {"proyectos": espacios.proyectos(sub), "tareas": espacios.tareas(sub, propias=True),
            "proxima_reunion": min(programadas, key=lambda f:f["inicio"], default=None),
            "avisos": espacios.avisos(sub), "avisos_sin_leer": espacios.avisos_sin_leer(sub),
            "inicio_completado": espacios.inicio(sub)}


@app.get("/api/espacios/{proyecto}")
def ver_espacio(proyecto: UUID, usuario: dict = Depends(cuenta_portal)):
    sub = usuario["sub"]
    id_proyecto = str(proyecto)
    if not espacios.es_miembro(id_proyecto, sub):
        raise HTTPException(404, "Proyecto no encontrado.")
    return {"tareas": espacios.tareas(sub, id_proyecto), "miembros": espacios.miembros(id_proyecto),
            "actas": espacios.actas_proyecto(id_proyecto), "historial": espacios.historial_proyecto(sub, id_proyecto)}


class ActualizarTarea(BaseModel):
    model_config = ConfigDict(extra="forbid")
    responsable: UUID | None = None
    vencimiento: datetime.date | None = None
    estado: Literal["pendiente", "completada"] | None = None


@app.patch("/api/tareas/{identificador}", status_code=204)
def actualizar_tarea(identificador: int, cambio: ActualizarTarea, usuario: dict = Depends(cuenta_portal)):
    campos = cambio.model_dump(mode="json", exclude_unset=True)
    if not campos or ("estado" in campos and not campos["estado"]):
        raise HTTPException(422, "Indica un cambio válido.")
    try:
        cambiada = espacios.cambiar_tarea(identificador, usuario["sub"], campos, usuario["usuario"])
    except PermissionError:
        raise HTTPException(403, "Solo la persona autorizada puede hacer ese cambio.") from None
    except ValueError as error:
        raise HTTPException(422, str(error)) from None
    if not cambiada:
        raise HTTPException(404, "Tarea no encontrada.")
    return Response(status_code=204)


@app.put("/api/espacios/avisos/{aviso}", status_code=204)
def marcar_comunicado(aviso: UUID, usuario: dict = Depends(cuenta_portal)):
    if not espacios.leer_aviso(usuario["sub"], str(aviso)):
        raise HTTPException(404, "Comunicado no encontrado.")
    return Response(status_code=204)


@app.put("/api/espacios/inicio")
def completar_inicio(usuario: dict = Depends(cuenta_portal)):
    return {"inicio_completado": espacios.inicio(usuario["sub"], completar=True)}


@app.get("/api/diagnostico")
def diagnostico_acceso(usuario: dict = Depends(cuenta_portal)):
    ext = _mi_extension(usuario)
    return {"extension": ext, "web": bool(ext and TURN_SECRET)}


@app.get("/interno/telefonia/extension/{extension}", response_class=PlainTextResponse, include_in_schema=False)
def permiso_extension(extension: str):
    sub = espacios.telefono_activo(extension) if extension in espacios.EXTENSIONES else None
    habilitada = sub and TURN_SECRET and not sesiones.suspendida(sub)
    return PlainTextResponse("1" if habilitada else "0", headers={"Cache-Control": "no-store"})


@app.get("/api/config")
def config(usuario: dict = Depends(usuario_actual)):
    administrador = identidad_admin.es_admin(usuario)
    nombres = preferencias.nombres()
    equipo = directorio_portal()
    existentes = {p["kc"] for p in equipo}
    invitados = [{"nc": i["usuario"], "kc": i["usuario"], "nombre": nombres.get(i["usuario"], i["nombre"])}
                 for i in preferencias.invitaciones().values() if i["activada"] and i["usuario"] not in existentes]
    return {
        "host": HOST_IP,
        "sip": {"udp": f"{HOST_IP}:5070", "tls": f"{HOST_IP}:5061", "eco": "600",
                "grupo": "610", "buzon": "620"},
        "equipo": equipo,
        "extension_administracion": emergencias.EXTENSION,
        "contactos_chat": [] if administrador else equipo + invitados,
        "enlaces": {
            clave: valor for clave, valor in ENLACES.items()
            if not administrador or clave not in {"nextcloud", "talk", "archivos", "nextcloud_https"}
        },
        "modelo": OLLAMA_MODEL,
        "proveedores_externos": [p.nombre for p in CHAT_POOL if p.externo],
        "politica": sesiones.politica(),
        "preguntas_frecuentes": chat_pool.guia_asistente.destacadas(administrador=administrador),
        "guia_administracion": chat_pool.guia_asistente.grupos_administracion() if administrador else [],
        "ollama_disponible": OLLAMA_ENABLED,
        "max_audio_mb": MAX_AUDIO_MB,
        "max_audio_min": MAX_AUDIO_MIN,
        "sala_actas": TALK_ROOM_NAME,
    }


@app.get("/api/politica")
def politica(_: dict = Depends(usuario_actual)):
    return sesiones.politica()

# ------------------------------------------------------------------ telefono WebRTC del portal
def clave_sip_web(ext: str) -> str:
    """Clave de la extension web w<ext>; setup.py calcula la misma (HMAC-SHA256)."""
    b64 = base64.b64encode(hmac.new(TURN_SECRET.encode(), f"sip-web:{ext}".encode(), hashlib.sha256).digest()).decode()
    return "".join("x" if c in "+/=" else c for c in b64[:24])


def credenciales_turn(usuario: str) -> dict:
    """Credenciales TURN temporales (mecanismo REST de coturn con --use-auth-secret)."""
    nombre = f"{int(time.time()) + TURN_TTL_S}:{usuario}"
    clave = base64.b64encode(hmac.new(TURN_SECRET.encode(), nombre.encode(), hashlib.sha1).digest()).decode()
    return {
        "urls": [f"turn:{HOST_IP}:3478?transport=udp", f"turn:{HOST_IP}:3478?transport=tcp"],
        "username": nombre,
        "credential": clave,
    }


@app.get("/api/sip")
def sip_web(usuario: dict = Depends(usuario_actual)):
    """Datos para que el navegador se registre como la extension web del usuario conectado."""
    administrador = identidad_admin.es_admin(usuario)
    ext = emergencias.EXTENSION if administrador else _mi_extension(usuario)
    if not ext or not TURN_SECRET:
        return {"disponible": False, "motivo": "Tu usuario no tiene una extension asignada" if TURN_SECRET else "Falta TURN_SECRET en el portal"}
    return {
        "disponible": True,
        "solo_entrantes": administrador,
        "ext": ext,
        "usuario_sip": f"w{ext}",
        "clave": clave_sip_web(ext),
        "dominio": HOST_IP,
        "ws_ruta": "/ws",
        "ice": [credenciales_turn(f"w{ext}")],
    }


# ------------------------------------------------------------------ estado de servicios
@app.get("/api/llamadas")
def historial_llamadas(pagina: int | None = Query(None, ge=1, le=10), usuario: dict = Depends(miembro_comunicaciones)):
    sub = usuario.get("sub")
    if pagina is None:
        return llamadas.listar(sub) if sub else []
    return llamadas.paginar(sub, pagina)


@app.post("/api/llamadas", status_code=204)
def guardar_llamada(llamada: llamadas.Llamada, request: Request, usuario: dict = Depends(miembro_comunicaciones)):
    cuenta_portal(request, usuario)
    if not usuario.get("sub"):
        raise HTTPException(403, "Se requiere una cuenta para guardar el historial de llamadas")
    llamadas.registrar(usuario["sub"], llamada)
    if llamada.resultado == "perdida" and llamada.direccion == "entrante":
        preferencias.avisar(usuario["sub"], [(f"sip:{llamada.id}", "Llamada perdida",
                            llamada.contacto, "telefonia", None, int(time.time()))])
    return Response(status_code=204)


@app.get("/api/monitoreo")
async def datos_monitoreo(_: dict = Depends(usuario_actual)):
    try:
        return await monitoreo.leer()
    except (httpx.HTTPError, ValueError, KeyError):
        raise HTTPException(503, "No se pudieron leer las mediciones de Prometheus") from None


SERVICIOS = [
    ("nextcloud", "Nube privada", "Nextcloud · archivos, Talk y portal", "http", f"{NC_INTERNAL}/status.php"),
    ("collabora", "Documentos", "Collabora Online · edición compartida", "http", "http://collabora:9980/hosting/discovery"),
    ("keycloak", "Identidad", "Keycloak · SSO con doble factor", "http", "http://keycloak:8080/realms/openpulse"),
    ("asterisk", "Telefonía IP", "Asterisk · SIP-TLS :5061", "tcp", ("asterisk", 5061)),
    ("coturn", "Tiempo real", "coturn · TURN/STUN :3478", "tcp", ("coturn", 3478)),
    ("ollama", "IA local", "Ollama · modelo de lenguaje", "ollama", f"{OLLAMA_URL}/api/tags"),
    ("whisper", "Transcripción", "Whisper · voz a texto y traducción", "http", f"{WHISPER_URL}/health"),
    ("grafana", "Tablero SLA", "Grafana OSS", "http", "http://grafana:3000/api/health"),
    ("prometheus", "Métricas", "Prometheus", "http", "http://prometheus:9090/-/ready"),
    ("uptime", "Disponibilidad", "Uptime Kuma", "http", "http://uptime-kuma:3001"),
]


async def _chequear(cli: httpx.AsyncClient, sid, nombre, detalle, tipo, destino) -> dict:
    t0 = time.perf_counter()
    estado, nota = "caido", ""
    try:
        if tipo == "tcp":
            _, w = await asyncio.wait_for(asyncio.open_connection(*destino), timeout=3)
            w.close()
            estado = "ok"
        else:
            r = await cli.get(destino)
            if r.status_code < 400:
                estado = "ok"
                if tipo == "ollama":
                    modelos = [m.get("name", "") for m in r.json().get("models", [])]
                    if OLLAMA_MODEL not in modelos:
                        estado, nota = "degradado", f"falta descargar {OLLAMA_MODEL}"
                    else:
                        nota = OLLAMA_MODEL
                elif tipo == "http" and sid == "whisper":
                    nota = "modelo " + r.json().get("model", "?")
            else:
                nota = f"HTTP {r.status_code}"
    except Exception as e:  # noqa: BLE001 - cualquier fallo de red = servicio caido
        nota = type(e).__name__
    return {"id": sid, "nombre": nombre, "detalle": detalle, "estado": estado, "nota": nota,
            "ms": round((time.perf_counter() - t0) * 1000)}


@app.get("/api/estado")
async def estado(_: dict = Depends(usuario_actual)):
    async with httpx.AsyncClient(timeout=4, follow_redirects=True) as cli:
        res = await asyncio.gather(*(_chequear(cli, *s) for s in SERVICIOS if OLLAMA_ENABLED or s[0] != "ollama"))
    ahora = datetime.datetime.now(datetime.timezone.utc)
    return {"servicios": res, "hora": ahora.isoformat()}


async def vigilar_servicios():
    anterior = {}
    while True:
        try:
            await asyncio.to_thread(auditoria.purgar)
            revision = await estado(None)
            for servicio in revision["servicios"]:
                clave, condicion = servicio["id"], servicio["estado"]
                if anterior.get(clave) != condicion:
                    await asyncio.to_thread(auditoria.registrar, "Servicios", servicio["nombre"],
                                            "monitor", condicion, servicio["nota"])
                    anterior[clave] = condicion
            if identidad_admin.SECRET:
                async with identidad_admin.cliente() as http:
                    eventos = await identidad_admin.get(http, "/events", type="LOGIN_ERROR", max=100)
                for evento in eventos:
                    momento = int(evento["time"]) // 1000
                    if momento < time.time() - 31 * 86400:
                        continue
                    referencia = "kc-" + hashlib.sha256(json.dumps(evento, sort_keys=True).encode()).hexdigest()
                    await asyncio.to_thread(auditoria.registrar, "Acceso", "Ingreso rechazado por Keycloak",
                                            "Keycloak", "denegado", evento.get("error", ""),
                                            instante=momento, referencia=referencia)
        except Exception:
            logger.exception("No se completó el muestreo de auditoría")
        await asyncio.sleep(60)


# ------------------------------------------------------------------ asistente IA (chat)
@app.post("/api/chat")
async def chat(request: Request, consulta: chat_pool.Consulta, usuario: dict = Depends(usuario_actual)):
    if consulta.usa_externo and not usuario.get("sub"):
        raise HTTPException(403, "El acceso a proveedores externos requiere una cuenta de Keycloak")
    politica = sesiones.politica()
    ndjson = "application/x-ndjson" in request.headers.get("accept", "")
    pregunta = consulta.mensajes[-1].content
    sub = usuario.get("sub")
    datos_tareas = None
    consulta_normal = admin_api.texto_busqueda(pregunta).strip(" ¿?¡!.,")
    tarea_directa = re.fullmatch(r"(?:(?:de donde salio|fuente de) (?:la tarea|el acuerdo) #?)([0-9]{1,10})", consulta_normal)
    pregunta_tareas = re.fullmatch(
        r"(?:que tareas tengo(?: pendientes)?|mis tareas(?: pendientes)?|que me toca hacer|que quedo pendiente(?: para mi)?"
        r"(?: y de donde salio (?:este|el) acuerdo)?)", consulta_normal)
    if sub and not identidad_admin.es_admin(usuario) and not seguridad_asistente.bloqueo(pregunta):
        if pregunta_tareas:
            datos_tareas = [t for t in espacios.tareas(sub, propias=True) if t["estado"] == "pendiente" and not t["archivado"]][:8]
        elif tarea_directa:
            datos_tareas = [t for t in espacios.tareas(sub) if t["id"] == int(tarea_directa[1])]
    if datos_tareas is None and consulta.modo == "externo" and not politica["ia_externa"]:
        raise HTTPException(403, "IA externa deshabilitada por el administrador.")

    async def flujo():
        if datos_tareas is not None:
            lineas = []
            for t in datos_tareas:
                minutos, segundos = divmod(int(t["marca_s"] or 0), 60)
                marca = f" · {minutos}:{segundos:02d}" if t["marca_s"] is not None else ""
                lineas.append(f"- {t['accion']} · {t['asignada_a'] or 'Sin asignar'} · {t['vencimiento'] or 'Sin fecha'}. "
                              f"Fuente: {t['titulo']}{marca}. [Ver evidencia del acuerdo](#proyectos/{t['proyecto']}/{t['id']})")
            texto = "\n".join(lineas) if lineas else "No hay un acuerdo disponible para esta consulta." if tarea_directa else "No tienes tareas pendientes asignadas."
            texto += "\n\n[Ver mis tareas y fuentes](#proyectos)"
            eventos = [{"tipo": "proveedor", "nombre": "Mis tareas de OpenPulse", "externo": False},
                       {"tipo": "texto", "texto": texto}, {"tipo": "fin"}]
            if ndjson:
                for evento in eventos:
                    yield json.dumps(evento, ensure_ascii=False) + "\n"
            else:
                yield texto
            return
        proveedor = ""
        async for evento in chat_pool.responder(CHAT_POOL, consulta, administrador=identidad_admin.es_admin(usuario),
                                                local=politica["ia_local"], externo=politica["ia_externa"]):
            if evento["tipo"] == "proveedor":
                proveedor = evento["nombre"]
            if evento.get("codigo") == "seguridad":
                await asyncio.to_thread(auditoria.registrar, "IA", "Consulta bloqueada por seguridad",
                                        usuario.get("usuario", ""), "denegado")
            elif evento["tipo"] in {"fin", "error"}:
                await asyncio.to_thread(auditoria.registrar, "IA", "Respuesta del asistente",
                                        usuario.get("usuario", ""), evento["tipo"], proveedor or (consulta.modo or "local"))
            if ndjson:
                yield json.dumps(evento, ensure_ascii=False) + "\n"
            elif evento["tipo"] == "texto":
                yield evento["texto"]
            elif evento["tipo"] == "error":
                yield f"\n[{evento['mensaje']}]"

    tipo = "application/x-ndjson" if ndjson else "text/plain"
    return StreamingResponse(flujo(), media_type=tipo, headers={"Cache-Control": "no-store"})


def propietario(usuario: dict = Depends(usuario_actual)) -> str:
    if not usuario.get("sub"):
        raise HTTPException(403, "Vuelve a iniciar sesión con Keycloak para usar tu historial")
    return usuario["sub"]


@app.get("/api/conversaciones")
def historial(cuenta: str = Depends(propietario)):
    return JSONResponse(conversaciones.listar(cuenta), headers={"Cache-Control": "no-store"})


@app.put("/api/conversaciones/{identificador}", status_code=204)
def guardar_conversacion(identificador: UUID, datos: conversaciones.Conversacion,
                         cuenta: str = Depends(propietario)):
    try:
        conversaciones.guardar(cuenta, identificador, datos)
    except OverflowError as exc:
        raise HTTPException(409, str(exc)) from exc
    return Response(status_code=204)


@app.delete("/api/conversaciones/{identificador}", status_code=204)
def eliminar_conversacion(identificador: UUID, cuenta: str = Depends(propietario)):
    conversaciones.eliminar(cuenta, identificador)
    return Response(status_code=204)


# ------------------------------------------------------------------ actas: IA genera -> humano revisa -> se publica
@app.post("/api/actas/procesar")
def procesar_acta(audio: UploadFile | None = File(None), texto: str = Form(""),
                  tarea: Literal["transcribe", "translate"] = Form("transcribe"),
                  _: dict = Depends(miembro_comunicaciones)):
    if not sesiones.politica()["ia_local"]:
        raise HTTPException(403, "IA local deshabilitada por el administrador.")
    t0 = time.perf_counter()
    info_stt = {}
    if audio is not None and audio.filename:
        ext = os.path.splitext(audio.filename)[1].lower()
        if ext not in {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac", ".aac", ".mp4"}:
            raise HTTPException(422, "Selecciona un archivo de audio compatible")
        if not TURNO_AUDIO.acquire(blocking=False):
            raise HTTPException(429, "Whisper está procesando otro audio. Inténtalo cuando termine.")
        try:
            datos = audio.file.read(MAX_AUDIO_MB * 1024 * 1024 + 1)
            if len(datos) > MAX_AUDIO_MB * 1024 * 1024:
                raise HTTPException(413, f"El audio supera {MAX_AUDIO_MB} MB")
            if not datos:
                raise HTTPException(422, "El archivo de audio está vacío")
            info_stt = acta_core.transcribir(datos, ext, WHISPER_URL, tarea=tarea)
        except urllib.error.HTTPError as error:
            if error.code in {413, 422, 429}:
                with error:
                    detalle = json.load(error).get("error", "Whisper no pudo procesar el audio.")
                raise HTTPException(error.code, detalle) from None
            error.close()
            raise HTTPException(502, "Whisper no pudo procesar el audio.") from None
        except (urllib.error.URLError, OSError):
            raise HTTPException(503, "Whisper no responde. Inténtalo de nuevo en unos momentos.") from None
        finally:
            TURNO_AUDIO.release()
        segmentos = info_stt.get("segments", [])
        transcripcion = info_stt.get("text", "").strip()
    elif tarea == "translate":
        raise HTTPException(422, "La traducción de Whisper requiere un archivo de audio")
    elif texto.strip():
        transcripcion = texto.strip()
        if len(transcripcion) > 24000:
            raise HTTPException(422, "La transcripción admite hasta 24 000 caracteres")
        segmentos = [{"start": "00:00:00", "end": "--:--:--", "text": transcripcion}]
    else:
        raise HTTPException(400, "Sube un audio o escribe el texto de la reunion")
    if not transcripcion:
        raise HTTPException(422, "Whisper no detectó voz en el audio")
    usa_ollama = OLLAMA_ENABLED and tarea == "transcribe"
    acta, t_llm = {"resumen": "", "temas": [], "acuerdos": []}, 0
    if usa_ollama:
        try:
            acta, t_llm = acta_core.generar_acta(transcripcion, OLLAMA_URL, OLLAMA_MODEL)
        except ValueError:
            raise HTTPException(502, "La IA local devolvió un borrador con formato inválido. Vuelve a intentarlo.") from None
        except (urllib.error.URLError, OSError):
            raise HTTPException(503, "Ollama no responde. Inténtalo de nuevo en unos momentos.") from None
    return {
        "transcripcion": transcripcion,
        "segmentos": segmentos,
        "tarea": tarea,
        "idioma_original": info_stt.get("language"),
        "idioma_salida": info_stt.get("output_language"),
        "acta": acta,
        "metricas": {
            "whisper_modelo": info_stt.get("model", "texto directo"),
            "duracion_audio_s": info_stt.get("duration_sec", 0),
            "stt_s": info_stt.get("elapsed_sec", 0),
            "llm_s": t_llm,
            "llm_modelo": OLLAMA_MODEL if usa_ollama else None,
            "total_s": round(time.perf_counter() - t0, 1),
        },
    }


def _ocs(metodo: str, ruta: str, datos: dict | None = None, *, timeout=20) -> dict:
    """Llamada a la API OCS de Nextcloud como la cuenta de servicio del asistente."""
    cuerpo = urllib.parse.urlencode(datos).encode() if datos else None
    cred = base64.b64encode(f"{NC_BOT_USER}:{NC_BOT_PASSWORD}".encode()).decode()
    req = urllib.request.Request(f"{NC_INTERNAL}{ruta}", data=cuerpo, method=metodo, headers={
        "OCS-APIRequest": "true",
        "Accept": "application/json",
        "Authorization": f"Basic {cred}",
        "Content-Type": "application/x-www-form-urlencoded",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode() or "{}")


def _sala_actas() -> str:
    """Devuelve el token de la sala de Talk de actas; la crea (con el grupo openpulse) si no existe."""
    salas = _ocs("GET", "/ocs/v2.php/apps/spreed/api/v4/room")["ocs"]["data"]
    for s in salas:
        if s.get("name") == TALK_ROOM_NAME or s.get("displayName") == TALK_ROOM_NAME:
            return s["token"]
    nueva = _ocs("POST", "/ocs/v2.php/apps/spreed/api/v4/room", {"roomType": 2, "roomName": TALK_ROOM_NAME})
    token = nueva["ocs"]["data"]["token"]
    _ocs("POST", f"/ocs/v2.php/apps/spreed/api/v4/room/{token}/participants",
         {"newParticipant": TALK_GROUP, "source": "groups"})
    return token


class AcuerdoPublicable(BaseModel):
    accion: str = Field(min_length=1, max_length=1000)
    responsable: str = Field(default="", max_length=300)
    fecha: str = Field(default="", max_length=150)
    cita: str = Field(default="", max_length=1500)
    marca_s: float | None = Field(default=None, ge=0, le=86400)


class ActaPublicable(BaseModel):
    resumen: str = Field(min_length=1, max_length=8000)
    temas: list[str] = Field(default_factory=list, max_length=50)
    acuerdos: list[AcuerdoPublicable] = Field(default_factory=list, max_length=50)


class Publicacion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    acta: ActaPublicable
    modo: str = Field(default="borrador", pattern="^(borrador|aprobada)$")
    transcripcion: str = Field(default="", max_length=100000)
    titulo: str = Field(default="Reunión", max_length=120)
    revisado: bool = Field(default=False, strict=True)
    proyecto: UUID | None = None
    revision: UUID | None = None


@app.post("/api/actas/publicar")
async def publicar_acta(cuerpo: Publicacion, request: Request, usuario: dict = Depends(miembro_comunicaciones)):
    acta = cuerpo.acta.model_dump()
    modo = cuerpo.modo
    transcripcion = cuerpo.transcripcion
    titulo = cuerpo.titulo.strip() or "Reunión"
    if not acta["resumen"].strip():
        raise HTTPException(422, "El resumen del acta es obligatorio")
    if modo == "aprobada" and not cuerpo.revisado:
        raise HTTPException(400, "Para aprobar, confirma que revisaste el acta contra el audio")
    if cuerpo.proyecto is not None:
        cuenta_portal(request, usuario)
        proyecto, sub = str(cuerpo.proyecto), usuario["sub"]
        if modo != "aprobada" or not cuerpo.revision:
            raise HTTPException(422, "Aprueba el acta antes de adjuntarla al proyecto.")
        if not espacios.es_miembro(proyecto, sub):
            raise HTTPException(404, "Proyecto no encontrado.")
        if not espacios.proyecto_activo(proyecto):
            raise HTTPException(409, "El proyecto está archivado.")
        revision = str(cuerpo.revision)
        try:
            nueva = espacios.importar_acta(revision, proyecto, sub, titulo, acta)
        except ValueError as error:
            raise HTTPException(409, str(error)) from None
        if nueva:
            auditoria.registrar("Portal", "Acta aprobada en proyecto", usuario["usuario"], detalle=proyecto)
        return {"ok": True, "proyecto": proyecto, "revision": revision, "url": "/portal#proyectos"}
    if not NC_BOT_PASSWORD:
        raise HTTPException(500, "Falta NC_BOT_PASSWORD en el contenedor del portal")
    if transcripcion:  # recalcula el respaldo por si el revisor edito las citas
        acta_core.marcar_respaldo(acta, transcripcion)
    ahora = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
    quien = f"{usuario.get('nombre')} ({usuario.get('usuario')})"
    if modo == "aprobada":
        cabecera = f"📝 **Acta aprobada — {titulo}**\nRevisada y aprobada por {quien} el {ahora}. Contenido verificado contra la fuente."
        cuerpo_md = acta_core.acta_a_markdown(acta, tabla=False, marcas=False)
    else:
        cabecera = f"⚠️ **BORRADOR (pendiente de revisión) — {titulo}**\nEnviado por {quien} el {ahora}. Pendiente de aprobación."
        cuerpo_md = acta_core.acta_a_markdown(acta, tabla=False, marcas=True)
    mensaje = f"{cabecera}\n\n{cuerpo_md}"[:31000]
    try:
        token = await asyncio.to_thread(_sala_actas)
        await asyncio.to_thread(_ocs, "POST", f"/ocs/v2.php/apps/spreed/api/v1/chat/{token}", {"message": mensaje})
    except urllib.error.HTTPError as e:
        raise HTTPException(502, f"Nextcloud rechazo la publicacion (HTTP {e.code}). Revisa la cuenta '{NC_BOT_USER}'.")
    except (urllib.error.URLError, OSError, KeyError) as e:
        raise HTTPException(502, f"No se pudo publicar en Talk: {e}")
    ruta = f"/call/{token}"
    return {"ok": True, "sala": TALK_ROOM_NAME, "url": f"{NC_HTTPS}{ruta}",
            "url_acceso": acceso_nextcloud(ruta)}


_AUDIO_ACTAS = RutaArchivo(os.environ.get("PORTAL_DATA_DIR", "/var/lib/openpulse")) / "actas-audio"
_MIME_ACTAS = {"wav": "audio/wav", "mp3": "audio/mpeg", "m4a": "audio/mp4", "ogg": "audio/ogg",
               "webm": "audio/webm", "flac": "audio/flac", "aac": "audio/aac", "mp4": "audio/mp4"}


@app.put("/api/actas/{revision}/audio", status_code=204)
async def audio_acta_subir(revision: UUID, audio: UploadFile = File(...), usuario: dict = Depends(cuenta_portal)):
    acta = espacios.acta_de(str(revision), usuario["sub"])
    if not acta or not espacios.es_miembro(acta["proyecto"], usuario["sub"]):
        raise HTTPException(404, "Acta no encontrada.")
    extension = (audio.filename or "").rpartition(".")[2].lower()
    if extension not in _MIME_ACTAS:
        raise HTTPException(422, "Selecciona un audio compatible.")
    datos = await audio.read(MAX_AUDIO_MB * 1048576 + 1)
    if not datos or len(datos) > MAX_AUDIO_MB * 1048576:
        raise HTTPException(413, "El audio supera el límite o está vacío.")
    _AUDIO_ACTAS.mkdir(mode=0o700, parents=True, exist_ok=True)
    destino = _AUDIO_ACTAS / f"{revision}.{extension}"
    temporal = _AUDIO_ACTAS / f"{revision}.{secrets.token_hex(8)}.tmp"
    try:
        with os.fdopen(os.open(temporal, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as salida:
            salida.write(datos)
        os.replace(temporal, destino)
    finally:
        temporal.unlink(missing_ok=True)
    return Response(status_code=204)


@app.get("/api/actas/{revision}/audio")
def audio_acta_leer(revision: UUID, usuario: dict = Depends(cuenta_portal)):
    with espacios.conexion() as db:
        fila = db.execute("""SELECT a.id FROM actas a JOIN miembros m ON a.proyecto=m.proyecto
                             WHERE a.id=? AND m.sub=?""", (str(revision), usuario["sub"])).fetchone()
    if fila:
        for extension, tipo in _MIME_ACTAS.items():
            archivo = _AUDIO_ACTAS / f"{revision}.{extension}"
            if archivo.is_file():
                return FileResponse(archivo, media_type=tipo)
    raise HTTPException(404, "Audio no disponible.")


# ------------------------------------------------------------------ Talk: salas y presencia
def _exigir_bot():
    if not NC_BOT_PASSWORD:
        raise HTTPException(500, "Falta NC_BOT_PASSWORD en el contenedor del portal")


@app.get("/api/talk/sala-actas")
async def ir_sala_actas(_: dict = Depends(miembro_comunicaciones)):
    _exigir_bot()
    try:
        token = await asyncio.to_thread(_sala_actas)
    except (urllib.error.URLError, OSError, KeyError) as e:
        raise HTTPException(502, f"No se pudo abrir la sala de actas: {e}")
    ruta = f"/call/{token}"
    return {"url": f"{NC_HTTPS}{ruta}", "url_acceso": acceso_nextcloud(ruta)}


@app.post("/api/talk/reunion")
async def nueva_reunion(usuario: dict = Depends(miembro_comunicaciones)):
    """Crea al momento una sala publica de videollamada (el equipo es miembro; los clientes entran con el enlace)."""
    _exigir_bot()
    nombre = f"Reunión de {usuario.get('nombre')} · {datetime.datetime.now():%d/%m %H:%M}"

    def crear() -> str:
        nueva = _ocs("POST", "/ocs/v2.php/apps/spreed/api/v4/room", {"roomType": 3, "roomName": nombre})
        token = nueva["ocs"]["data"]["token"]
        _ocs("POST", f"/ocs/v2.php/apps/spreed/api/v4/room/{token}/participants",
             {"newParticipant": TALK_GROUP, "source": "groups"})
        return token

    try:
        token = await asyncio.to_thread(crear)
    except (urllib.error.URLError, OSError, KeyError) as e:
        raise HTTPException(502, f"No se pudo crear la sala: {e}")
    ruta = f"/call/{token}"
    return {"nombre": nombre, "token": token, "url": f"{NC_HTTPS}{ruta}", "url_acceso": acceso_nextcloud(ruta)}


@app.get("/api/talk/reuniones-hoy")
async def reuniones_hoy(_: dict = Depends(miembro_comunicaciones)):
    """Lista las salas publicas de videollamada creadas o activas hoy en Nextcloud Talk."""
    _exigir_bot()
    try:
        datos = await asyncio.to_thread(_ocs, "GET", "/ocs/v2.php/apps/spreed/api/v4/room")
    except (urllib.error.URLError, OSError) as e:
        raise HTTPException(502, f"No se pudieron listar las salas de hoy: {e}")
    ahora = datetime.datetime.now()
    etiqueta_hoy = ahora.strftime("%d/%m")
    inicio_hoy = int(ahora.replace(hour=0, minute=0, second=0, microsecond=0).timestamp())
    reuniones = []
    for sala in datos.get("ocs", {}).get("data", []) or []:
        if sala.get("type") != 3:
            continue
        nombre = sala.get("displayName") or sala.get("name") or ""
        if nombre == TALK_ROOM_NAME:
            continue
        actividad = int(sala.get("lastActivity") or 0)
        if etiqueta_hoy not in nombre and actividad < inicio_hoy:
            continue
        token = sala.get("token") or ""
        if not token:
            continue
        ruta = f"/call/{token}"
        hora = datetime.datetime.fromtimestamp(actividad).strftime("%H:%M") if actividad else ""
        reuniones.append({
            "nombre": nombre,
            "token": token,
            "url": f"{NC_HTTPS}{ruta}",
            "url_acceso": acceso_nextcloud(ruta),
            "hora": hora,
            "_ts": actividad,
        })
    reuniones.sort(key=lambda r: r["_ts"], reverse=True)
    for r in reuniones:
        r.pop("_ts", None)
    return {"reuniones": reuniones, "fecha": ahora.strftime("%d/%m/%Y")}


MENSAJES_ESTADO = {
    "call": "En una llamada", "meeting": "En una reunión", "commuting": "En camino",
    "remote-work": "Trabajando en remoto", "sick-leave": "De baja por enfermedad",
    "vacationing": "De vacaciones", "out-of-office": "Fuera de la oficina",
}


class Latido(BaseModel):
    model_config = ConfigDict(extra="forbid")
    llamada: bool = Field(default=False, strict=True)


@app.post("/api/presencia/latido", status_code=204)
def registrar_latido(request: Request, datos: Latido):
    sesion = sesion_actual(request)
    if not sesion:
        raise HTTPException(401, "Inicia sesión con Keycloak.")
    token = request.headers.get("X-CSRF-Token", "")
    if not hmac.compare_digest(token.encode(), sesion["csrf"].encode()):
        raise HTTPException(403, "Verificación de seguridad inválida.")
    if not identidad_admin.es_admin(sesion["usuario"]):
        sesiones.latido(request.session.get("sid"), datos.llamada)
    return Response(status_code=204)


_cache_presencia = (0.0, None)
_consulta_presencia = asyncio.Lock()


async def estados_nextcloud():
    global _cache_presencia
    async with _consulta_presencia:
        if time.monotonic() < _cache_presencia[0]:
            return _cache_presencia[1]
        mapa = None
        if NC_BOT_PASSWORD:
            try:
                datos = await asyncio.to_thread(_ocs, "GET", "/ocs/v2.php/apps/user_status/api/v1/statuses?limit=100", timeout=3)
                lista = datos["ocs"]["data"]
                if isinstance(lista, list):
                    mapa = {item["userId"]: item for item in lista}
            except (urllib.error.URLError, OSError, TypeError, KeyError, ValueError):
                pass
        _cache_presencia = (time.monotonic() + 8, mapa)
        return mapa


@app.get("/api/presencia")
async def presencia(_: dict = Depends(usuario_actual)):
    ubicaciones = await estados_nextcloud()
    portal = await asyncio.to_thread(sesiones.presencia)
    miembros = {}
    for persona in directorio_portal():
        nc = persona["nc"]
        actividad = next((portal[alias] for alias in (persona["kc"], nc) if alias in portal), None)
        informado = (ubicaciones or {}).get(nc, {})
        estado_nc = informado.get("status") or "offline"
        visible = estado_nc != "invisible"
        if not visible:
            estado = "offline"
        elif estado_nc in {"away", "dnd", "busy"}:
            estado = estado_nc
        elif actividad is not None or estado_nc == "online":
            estado = "online"
        else:
            estado = "desconocido" if ubicaciones is None else "offline"
        miembros[nc] = {
            "estado": estado, "portal": visible and actividad is not None,
            "nextcloud": visible and estado_nc in {"online", "away", "dnd", "busy"},
            "icono": informado.get("icon") if visible else "",
            "mensaje": (informado.get("message") or MENSAJES_ESTADO.get(informado.get("messageId") or "", "")) if visible else "",
            "en_llamada": visible and (bool(actividad) or informado.get("messageId") == "call"),
        }
    return {"presencia": miembros, "nextcloud_disponible": ubicaciones is not None,
            "hora": datetime.datetime.now().strftime("%H:%M:%S")}


# ------------------------------------------------------------------ grabaciones de llamadas (*3 en Asterisk)
GRAB_DIR = os.environ.get("GRABACIONES_DIR", "/var/lib/openpulse-grabaciones")
# Asterisk (automixmon) antepone "auto-<epoch>-" al nombre; la hora del nombre esta en UTC
GRAB_RE = re.compile(r"^(?:auto-\d+-)?llamada_(\d{8})-(\d{6})_(\d{3,6})-(\d{3,6})\.wav(?:\.wav)?$")
GRAB_DIAS = int(os.environ.get("GRABACIONES_DIAS", "7"))   # retencion: se borran solas pasados N dias


def _mi_extension(usuario: dict) -> str:
    ext = next((p["ext"] for p in EQUIPO if usuario.get("usuario") in (p["kc"], p["nc"])), "")
    if ext or not usuario.get("sub"):
        return ext
    ficha = espacios.asignacion(usuario["sub"])
    return ficha["extension"] if ficha and ficha["telefono"] else ""


def _grabacion_permitida(nombre: str, usuario: dict):
    m = GRAB_RE.match(nombre)
    ext = _mi_extension(usuario)
    if not m or not ext or ext not in (m.group(3), m.group(4)):
        raise HTTPException(404, "Grabación no encontrada")
    ruta = os.path.join(GRAB_DIR, nombre)
    if not os.path.isfile(ruta):
        raise HTTPException(404, "Grabación no encontrada")
    return m, ruta


@app.get("/api/grabaciones")
def grabaciones(usuario: dict = Depends(miembro_comunicaciones)):
    """Solo las grabaciones de llamadas en las que participó la persona (su extensión está en el nombre)."""
    ext = _mi_extension(usuario)
    nombres = {p["ext"]: p["nombre"] for p in EQUIPO}
    lista = []
    if ext and os.path.isdir(GRAB_DIR):
        limite = time.time() - GRAB_DIAS * 86400
        for nombre in os.listdir(GRAB_DIR):
            m = GRAB_RE.match(nombre)
            if not m:
                continue
            ruta = os.path.join(GRAB_DIR, nombre)
            if os.path.getmtime(ruta) < limite:
                try:
                    os.remove(ruta)
                except OSError:
                    pass
                continue
            if ext not in (m.group(3), m.group(4)):
                continue
            otro = m.group(4) if m.group(3) == ext else m.group(3)
            fecha = (datetime.datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H%M%S")
                     .replace(tzinfo=datetime.timezone.utc).astimezone().replace(tzinfo=None))
            tam = os.path.getsize(ruta)
            lista.append({"nombre": nombre, "fecha": fecha.isoformat(), "con": nombres.get(otro, f"Ext. {otro}"),
                          "ext_otro": otro, "segundos": max(0, round((tam - 44) / 16000)), "bytes": tam})
    lista.sort(key=lambda x: x["fecha"], reverse=True)
    return {"grabaciones": lista, "retencion_dias": GRAB_DIAS}


@app.get("/api/grabaciones/{nombre}")
def grabacion_audio(nombre: str, usuario: dict = Depends(miembro_comunicaciones)):
    _, ruta = _grabacion_permitida(nombre, usuario)
    return FileResponse(ruta, media_type="audio/wav", filename=nombre)


@app.delete("/api/grabaciones/{nombre}", status_code=204)
def grabacion_borrar(nombre: str, usuario: dict = Depends(miembro_comunicaciones)):
    _, ruta = _grabacion_permitida(nombre, usuario)
    try:
        os.remove(ruta)
    except OSError as e:
        raise HTTPException(500, f"No se pudo borrar: {e}")
    return Response(status_code=204)


# ------------------------------------------------------------------ Talk como la propia persona (chat nativo)
class MensajeTalk(BaseModel):
    model_config = ConfigDict(extra="forbid")
    texto: str = Field(min_length=1, max_length=4000)


class DirectoTalk(BaseModel):
    model_config = ConfigDict(extra="forbid")
    usuario: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z0-9._@-]+$")


_TOKEN_SALA = r"^[a-z0-9]{4,32}$"


async def _talk(request: Request, metodo: str, ruta: str, datos: dict | None = None,
                params: dict | None = None, espera_s: float = 20, errores: dict[int, str] | None = None):
    sid = request.session.get("sid")
    if not sid:
        raise HTTPException(401, "Inicia sesion con Keycloak")
    return await talk_usuario.ocs(sid, KC_BACKCHANNEL, KC_CLIENT_ID, NC_INTERNAL, metodo, ruta,
                                  datos=datos, params=params, espera_s=espera_s, errores=errores)


def sala_de_administracion(sala):
    return sala.get("type") == 1 and str(sala.get("name", "")).casefold() == identidad_admin.USUARIO


@app.get("/api/talk/diagnostico")
async def talk_diagnostico(request: Request, _: dict = Depends(miembro_comunicaciones)):
    _, datos = await _talk(request, "GET", "/ocs/v2.php/cloud/user")
    return {"ok": True, "usuario_nextcloud": datos.get("id"), "nombre": datos.get("displayname")}


@app.get("/api/talk/salas")
async def talk_salas(request: Request, usuario: dict = Depends(miembro_comunicaciones)):
    _, datos = await _talk(request, "GET", "/ocs/v2.php/apps/spreed/api/v4/room")
    salas = [talk_usuario.sala(s) for s in datos or []
             if s.get("type") in (1, 2, 3) and not sala_de_administracion(s)]
    # participantFlags solo describe la sesion de la API del portal; para saber si la persona ya esta en la
    # llamada (desde el recuadro de Talk u otro dispositivo) se revisan los participantes de las salas con llamada
    for s in salas:
        if not s["en_llamada"]:
            continue
        try:
            _, gente = await _talk(request, "GET", f"/ocs/v2.php/apps/spreed/api/v4/room/{s['token']}/participants")
        except HTTPException:
            continue
        s["yo_en_llamada"] = any(p.get("actorType") == "users" and p.get("actorId") == usuario.get("usuario")
                                 and int(p.get("inCall") or 0) > 0 for p in gente or [])
    salas.sort(key=lambda x: (not x["en_llamada"], -x["actividad"]))
    llamadas_vivas = [x for x in salas if x["en_llamada"] and not x["yo_en_llamada"]]
    eventos = []
    for sala in salas:
        ultimo = sala["ultimo"]
        if (sala["no_leidos"] and ultimo and ultimo["id"] and not ultimo["sistema"]
                and ultimo["autor"] != usuario.get("usuario")):
            eventos.append((f"talk:{sala['token']}:{ultimo['id']}", sala["nombre"][:180],
                            "Mensaje sin leer en Talk", "chat-video", sala["token"], ultimo["fecha"]))
    for sala in llamadas_vivas:
        if sala["llamada_desde"]:
            eventos.append((f"video:{sala['token']}:{sala['llamada_desde']}", "Videollamada en Talk",
                            sala["nombre"][:140], "chat-video", sala["token"], sala["llamada_desde"]))
    if usuario.get("sub") and eventos:
        await asyncio.to_thread(preferencias.avisar, usuario["sub"], eventos)
    return {"salas": salas, "no_leidos": sum(x["no_leidos"] for x in salas), "llamadas": llamadas_vivas}


@app.get("/api/talk/salas/{token}/mensajes")
async def talk_mensajes(request: Request, token: str = ParamRuta(pattern=_TOKEN_SALA), desde: int = 0,
                        esperar: bool = False, _: dict = Depends(miembro_comunicaciones)):
    if desde and esperar:
        params = {"lookIntoFuture": 1, "lastKnownMessageId": desde, "timeout": 20, "setReadMarker": 1, "limit": 100}
    else:
        params = {"lookIntoFuture": 0, "limit": 60, "setReadMarker": 1}
    estado, datos = await _talk(request, "GET", f"/ocs/v2.php/apps/spreed/api/v1/chat/{token}", params=params, espera_s=22)
    if estado == 304:
        return {"mensajes": []}
    mensajes = [talk_usuario.mensaje(m) for m in datos or []]
    mensajes.sort(key=lambda m: m["id"] or 0)
    return {"mensajes": mensajes}


@app.post("/api/talk/salas/{token}/mensajes")
async def talk_enviar(request: Request, cuerpo: MensajeTalk, token: str = ParamRuta(pattern=_TOKEN_SALA),
                      _: dict = Depends(miembro_comunicaciones)):
    _, sala = await _talk(request, "GET", f"/ocs/v2.php/apps/spreed/api/v4/room/{token}")
    if sala_de_administracion(sala or {}):
        raise HTTPException(403, "Usa el canal de emergencia para contactar a Administración.")
    _, m = await _talk(request, "POST", f"/ocs/v2.php/apps/spreed/api/v1/chat/{token}", datos={"message": cuerpo.texto})
    return {"mensaje": talk_usuario.mensaje(m or {})}


@app.get("/api/talk/salas/{token}/transcripcion")
async def talk_transcripcion(request: Request, token: str = ParamRuta(pattern=_TOKEN_SALA),
                             _: dict = Depends(miembro_comunicaciones)):
    """Texto del chat (ultimos 200 mensajes) para que la IA redacte un resumen o acta."""
    _, datos = await _talk(request, "GET", f"/ocs/v2.php/apps/spreed/api/v1/chat/{token}",
                           params={"lookIntoFuture": 0, "limit": 200, "setReadMarker": 0})
    mensajes = sorted((talk_usuario.mensaje(m) for m in datos or []), key=lambda m: m["id"] or 0)
    lineas = [f"[{datetime.datetime.fromtimestamp(m['fecha']):%d/%m %H:%M}] {m['nombre']}: {m['texto']}"
              for m in mensajes if not m["sistema"] and not m["borrado"] and m["texto"].strip()]
    texto = "\n".join(lineas)
    while len(texto) > 23500 and lineas:   # limite del flujo de actas: se conservan los mensajes mas recientes
        lineas.pop(0)
        texto = "\n".join(lineas)
    return {"texto": texto, "mensajes": len(lineas)}


@app.delete("/api/talk/salas/{token}/mensajes/{mensaje_id}")
async def talk_borrar(request: Request, token: str = ParamRuta(pattern=_TOKEN_SALA),
                      mensaje_id: int = ParamRuta(gt=0), _: dict = Depends(miembro_comunicaciones)):
    """Eliminar para todos. Talk solo lo permite con mensajes propios de las ultimas 6 horas (o a moderadores)."""
    _, sistema = await _talk(request, "DELETE", f"/ocs/v2.php/apps/spreed/api/v1/chat/{token}/{mensaje_id}", errores={
        400: "Solo puedes eliminar mensajes de las últimas 6 horas.",
        403: "Solo puedes eliminar tus propios mensajes.",
        404: "El mensaje ya no existe.",
        405: "Este mensaje no se puede eliminar.",
    })
    padre = (sistema or {}).get("parent") if isinstance(sistema, dict) else None
    return {"mensaje": talk_usuario.mensaje(padre) if isinstance(padre, dict) else {"id": mensaje_id, "borrado": True}}


@app.post("/api/talk/directo")
async def talk_directo(request: Request, cuerpo: DirectoTalk, _: dict = Depends(miembro_comunicaciones)):
    if cuerpo.usuario.casefold() == identidad_admin.USUARIO:
        raise HTTPException(403, "Usa el canal de emergencia para contactar a Administración.")
    _, s = await _talk(request, "POST", "/ocs/v2.php/apps/spreed/api/v4/room", datos={"roomType": 1, "invite": cuerpo.usuario})
    return {"sala": talk_usuario.sala(s or {})}


def cuenta_agenda(usuario: dict = Depends(cuenta_portal)):
    return miembro_comunicaciones(usuario)


def evento_publico(fila, sub):
    enlace = acceso_nextcloud("/call/" + fila["sala"]) if fila["estado"] == "programada" and fila["sala"] else None
    return {**{k:fila[k] for k in ("id","titulo","notas","inicio","fin","chat","estado","version","modificada","respuesta")},
            "tipo":"reunion","organiza":fila["organizador"] == sub,"enlace":enlace}


def reuniones_proyecto(sub):
    eventos = []
    for p in espacios.proyectos(sub):
        if p["archivado"] or not p["reunion"] or not p["sala"]:
            continue
        inicio = int(datetime.datetime.fromisoformat(p["reunion"]).timestamp())
        eventos.append({"id":p["id"],"titulo":p["nombre"],"notas":p["descripcion"],"inicio":inicio,
                         "fin":None,"estado":"programada","tipo":"proyecto","enlace":p["sala"]})
    return eventos


def detalle_agenda(identificador,sub):
    fila = agenda.obtener(identificador,sub)
    if not fila:
        raise HTTPException(404,"Reunión no encontrada.")
    return {**evento_publico(fila,sub),"asistentes":[
        {"nombre":p["nombre"],"respuesta":p["respuesta"],"organiza":p["sub"] == fila["organizador"]}
        for p in fila["asistentes"]
    ]}


# ------------------------------------------------------------------ agenda y reuniones programadas
@app.get("/api/calendario")
def calendario(desde: datetime.date, hasta: datetime.date, chat: str | None = Query(None, pattern=_TOKEN_SALA),
               usuario: dict = Depends(cuenta_agenda)):
    if not 1 <= (hasta - desde).days <= 93:
        raise HTTPException(422, "Selecciona un intervalo de hasta 93 días.")
    inicio, fin = (int(datetime.datetime.combine(d, datetime.time(), agenda.LIMA).timestamp()) for d in (desde,hasta))
    eventos = [evento_publico(f, usuario["sub"]) for f in agenda.listar(usuario["sub"], inicio, fin, chat)]
    if not chat:
        eventos.extend(f for f in reuniones_proyecto(usuario["sub"]) if inicio <= f["inicio"] < fin)
    return {"eventos": sorted(eventos, key=lambda f: (f["inicio"], f["id"]))}


async def personas_agenda(request, usuario, chat):
    try:
        cuentas = await identidad_admin.listar()
        invitados = preferencias.invitaciones()
    except admin_api.ERRORES_IDENTIDAD:
        raise HTTPException(503, "No se pudo consultar el directorio.") from None
    candidatas = [p for p in cuentas if p["habilitada"] and not p["protegida"] and p["id"] != usuario["sub"]
                 and not sesiones.suspendida(p["id"]) and
                 (p["id"] not in invitados or admin_api.alta_completada(p["correo_verificado"],p["acciones"]))]
    correspondencia = {p["kc"]:p["nc"] for p in EQUIPO}
    personal = [{"sub":p["id"], "nombre":p["nombre"] or p["usuario"],
                 "usuario_talk":correspondencia.get(p["usuario"],p["usuario"])} for p in candidatas]
    if chat:
        ruta = f"/ocs/v2.php/apps/spreed/api/v4/room/{chat}"
        try:
            _, sala = await _talk(request, "GET", ruta)
            if sala_de_administracion(sala) or sala.get("type") not in (1,2,3):
                raise HTTPException(404, "Conversación no disponible.")
            _, integrantes = await _talk(request, "GET", ruta + "/participants")
        except (HTTPException, httpx.HTTPError):
            raise HTTPException(404, "No pudimos verificar los integrantes de esta conversación.") from None
        permitidos = {p.get("actorId") for p in integrantes or [] if p.get("actorType") == "users"}
        personal = [p for p in personal if p["usuario_talk"] in permitidos]
    return sorted(personal, key=lambda p: p["nombre"].casefold())


@app.get("/api/calendario/invitables")
async def invitables_agenda(request: Request, chat: str | None = Query(None, pattern=_TOKEN_SALA),
                            usuario: dict = Depends(cuenta_agenda)):
    return {"personas": [{k:p[k] for k in ("sub","nombre")} for p in await personas_agenda(request, usuario, chat)]}


class HorarioAgenda(BaseModel):
    model_config = ConfigDict(extra="forbid")
    titulo: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120,
                                              pattern=r"^[^\x00-\x1F\x7F]+$")]
    notas: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000,
                                            pattern=r"^[^\x00-\x08\x0B\x0C\x0E-\x1F\x7F]*$")] = ""
    inicio: datetime.datetime
    fin: datetime.datetime

    def campos(self, permitir_iniciada=False):
        if self.inicio.utcoffset() is None or self.fin.utcoffset() is None:
            raise HTTPException(422, "El horario debe incluir su zona horaria.")
        ahora = datetime.datetime.now(datetime.UTC)
        if self.fin <= self.inicio:
            raise HTTPException(422, "La reunión debe terminar después de la hora de inicio.")
        if self.fin <= ahora or (self.inicio < ahora and not permitir_iniciada):
            raise HTTPException(422, "Selecciona un horario futuro.")
        return {"titulo":self.titulo,"notas":self.notas,
                "inicio":int(self.inicio.timestamp()),"fin":int(self.fin.timestamp())}


class ReunionNueva(HorarioAgenda):
    id: UUID
    chat: str | None = Field(default=None, pattern=_TOKEN_SALA)
    invitados: set[UUID] = Field(min_length=1, max_length=50)


class EditarReunion(HorarioAgenda):
    version: int = Field(ge=1, strict=True)


class VersionAgenda(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int = Field(ge=1, strict=True)


class RespuestaAgenda(VersionAgenda):
    respuesta: Literal["aceptada","rechazada","pendiente"]


def ocs_agenda(metodo, ruta, datos=None):
    sobre = _ocs(metodo, ruta, datos, timeout=8).get("ocs", {})
    if str(sobre.get("meta", {}).get("statuscode")) not in {"100", "200", "201", "204"}:
        raise RuntimeError("Talk no confirmó la operación.")
    return sobre.get("data")


def preparar_talk(identificador, intento, sala, titulo, participantes):
    base = "/ocs/v2.php/apps/spreed/api/v4/room"
    if sala:
        try:
            info = ocs_agenda("GET", f"{base}/{sala}")
        except urllib.error.HTTPError as error:
            if error.code != 404:
                raise
            error.close()
            sala = None
        else:
            if not isinstance(info,dict) or info.get("type") != 2:
                raise RuntimeError("La sala dejó de ser privada.")
    if not sala:
        info = ocs_agenda("POST", base, {"roomType":2, "roomName":titulo})
        sala = info.get("token","") if isinstance(info,dict) else ""
        if not re.fullmatch(_TOKEN_SALA, sala):
            raise RuntimeError("Talk no devolvió una sala válida.")
        if info.get("type") != 2:
            raise RuntimeError("Talk no confirmó una sala privada.")
        agenda.guardar_sala(identificador, intento, sala)
    ruta = f"{base}/{sala}/participants"

    def presentes():
        miembros = ocs_agenda("GET", ruta)
        if not isinstance(miembros, list) or any(p.get("actorType") != "users" for p in miembros):
            raise RuntimeError("No se pudo comprobar el acceso a la sala.")
        return {p["actorId"] for p in miembros}

    previstos = {p["usuario_talk"] for p in participantes} | {NC_BOT_USER}
    actuales = presentes()
    if actuales - previstos:
        raise RuntimeError("La sala contiene participantes que no pertenecen a esta reunión.")
    # Los reintentos usan la misma sala y solo completan los accesos que falten.
    for participante in participantes:
        uid = participante["usuario_talk"]
        if uid not in actuales:
            agenda.guardar_sala(identificador, intento, sala)
            try:
                ocs_agenda("POST", ruta, {"newParticipant":uid,"source":"users"})
            except (urllib.error.URLError, RuntimeError) as error:
                raise RuntimeError(f"Talk no pudo añadir a {participante['nombre']}. Verifica que haya entrado a Chat y video.") from error
    if presentes() != previstos:
        raise RuntimeError("Talk no confirmó el acceso de todos los participantes.")


@app.post("/api/calendario/reuniones", status_code=201)
async def crear_reunion_agenda(datos: ReunionNueva, request: Request, usuario: dict = Depends(cuenta_agenda)):
    sub = usuario["sub"]
    identificador = str(datos.id)
    anterior = agenda.obtener(identificador,sub)
    if anterior and anterior["organizador"] == sub:
        return detalle_agenda(identificador,sub)
    campos = datos.campos()
    seleccion = {str(v) for v in datos.invitados}
    candidatas = await personas_agenda(request, usuario, datos.chat)
    participantes = [p for p in candidatas if p["sub"] in seleccion]
    if len(participantes) != len(seleccion):
        raise HTTPException(422, "Selecciona integrantes disponibles de la conversación.")
    mapa = {p["kc"]:p["nc"] for p in EQUIPO}
    organizador = {"sub":sub,"nombre":usuario.get("nombre") or usuario["usuario"],
                   "usuario_talk":mapa.get(usuario["usuario"],usuario["usuario"])}
    participantes.insert(0, organizador)
    _exigir_bot()
    try:
        intento, sala = agenda.preparar(identificador,sub,campos | {"chat":datos.chat},participantes)
    except agenda.Conflicto as e:
        raise HTTPException(409, str(e)) from None
    if intento:
        try:
            # Esperar dentro del hilo permite liberar el borrador tras un fallo, incluso si se cerró la página.
            await asyncio.to_thread(preparar_talk, identificador,intento,sala,datos.titulo,participantes)
            agenda.publicar(identificador,intento)
        except agenda.Conflicto as e:
            agenda.liberar(identificador,intento)
            raise HTTPException(409, str(e)) from None
        except (urllib.error.URLError, OSError, ValueError, KeyError, RuntimeError) as e:
            agenda.liberar(identificador,intento)
            detalle = str(e) if isinstance(e, RuntimeError) else "No se pudo preparar la sala de Talk. Reintenta con este mismo formulario."
            raise HTTPException(502,detalle) from None
    return detalle_agenda(identificador,sub)


@app.get("/api/calendario/reuniones/{identificador}")
def ver_reunion_agenda(identificador: UUID, usuario: dict = Depends(cuenta_agenda)):
    return detalle_agenda(str(identificador),usuario["sub"])


def cambio_agenda(operacion, identificador, usuario, *args):
    try:
        operacion(identificador,usuario["sub"],*args)
    except LookupError:
        raise HTTPException(404,"Reunión no encontrada.") from None
    except PermissionError:
        raise HTTPException(403,"Tu cuenta no puede hacer ese cambio en la reunión.") from None
    except agenda.Conflicto as e:
        raise HTTPException(409,str(e)) from None
    return detalle_agenda(identificador,usuario["sub"])


@app.put("/api/calendario/reuniones/{identificador}")
def editar_reunion_agenda(identificador: UUID, datos: EditarReunion, usuario: dict = Depends(cuenta_agenda)):
    return cambio_agenda(agenda.editar,str(identificador),usuario,datos.version,datos.campos(permitir_iniciada=True))


@app.post("/api/calendario/reuniones/{identificador}/cancelar")
def cancelar_reunion_agenda(identificador: UUID, datos: VersionAgenda, usuario: dict = Depends(cuenta_agenda)):
    return cambio_agenda(agenda.editar,str(identificador),usuario,datos.version)


@app.put("/api/calendario/reuniones/{identificador}/respuesta")
def responder_reunion_agenda(identificador: UUID, datos: RespuestaAgenda, usuario: dict = Depends(cuenta_agenda)):
    return cambio_agenda(agenda.responder,str(identificador),usuario,datos.version,datos.respuesta)


def archivo_agenda(evento):
    return Response(agenda.icalendar(evento, evento["enlace"]), media_type="text/calendar; charset=utf-8",
                    headers={"Content-Disposition":'attachment; filename="openpulse-reunion.ics"', "Cache-Control":"no-store"})


@app.get("/api/calendario/reuniones/{identificador}/evento.ics")
def descargar_reunion_agenda(identificador: UUID, usuario: dict = Depends(cuenta_agenda)):
    evento = detalle_agenda(str(identificador),usuario["sub"])
    if not evento["enlace"]:
        raise HTTPException(409,"La reunión fue cancelada.")
    return archivo_agenda(evento)


@app.get("/api/calendario/proyectos/{identificador}")
def ver_proyecto_agenda(identificador: UUID, usuario: dict = Depends(cuenta_agenda)):
    evento = next((f for f in reuniones_proyecto(usuario["sub"]) if f["id"] == str(identificador)), None)
    if not evento:
        raise HTTPException(404,"Reunión de proyecto no encontrada.")
    return evento


@app.get("/api/calendario/proyectos/{identificador}/evento.ics")
def descargar_proyecto_agenda(identificador: UUID, usuario: dict = Depends(cuenta_agenda)):
    return archivo_agenda(ver_proyecto_agenda(identificador,usuario))


@app.exception_handler(HTTPException)
async def error_json(_: Request, exc: HTTPException):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)
