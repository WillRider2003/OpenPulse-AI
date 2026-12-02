"""Talk (Nextcloud) en nombre de la persona que usa el portal.

El portal guarda el token de acceso de Keycloak de la sesion y lo presenta a Nextcloud como
"Authorization: Bearer". user_oidc lo valida contra Keycloak (opcion --check-bearer=1), asi que
cada persona solo ve sus propias conversaciones; no se comparte ninguna contraseña.
"""
import re
import time

import httpx
from fastapi import HTTPException

import sesiones

MARGEN_S = 30


async def _renovar(sid: str, tokens: dict, kc_url: str, client_id: str) -> dict:
    async with httpx.AsyncClient(timeout=10) as cli:
        r = await cli.post(f"{kc_url}/protocol/openid-connect/token", data={
            "grant_type": "refresh_token", "client_id": client_id,
            "refresh_token": tokens.get("refresh_token", ""),
        })
    if r.status_code != 200:
        raise HTTPException(409, f"No se pudo renovar el acceso al chat ({r.status_code}). Pulsa «Reconectar chat».")
    nuevos = sesiones.guardar_tokens(sid, r.json())
    return nuevos


async def token_acceso(sid: str, kc_url: str, client_id: str) -> str:
    sesion = sesiones.leer(sid)
    tokens = (sesion or {}).get("tokens") or {}
    if not tokens.get("access_token"):
        raise HTTPException(409, "El chat aún no está conectado a tu sesión. Pulsa «Reconectar chat».")
    if tokens.get("vence", 0) - MARGEN_S < time.time():
        tokens = await _renovar(sid, tokens, kc_url, client_id)
    return tokens["access_token"]


async def ocs(sid: str, kc_url: str, client_id: str, nc_url: str, metodo: str, ruta: str,
              datos: dict | None = None, params: dict | None = None, espera_s: float = 20,
              errores: dict[int, str] | None = None) -> tuple[int, dict]:
    token = await token_acceso(sid, kc_url, client_id)
    cabeceras = {"OCS-APIRequest": "true", "Accept": "application/json", "Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient(timeout=espera_s + 10) as cli:
        r = await cli.request(metodo, f"{nc_url}{ruta}", data=datos, params=params, headers=cabeceras)
    if r.status_code == 304:
        return 304, {}
    if r.status_code == 401:
        raise HTTPException(502, "Nextcloud no aceptó el token de Keycloak (¿falta --check-bearer=1 en user_oidc?)")
    try:
        cuerpo = r.json()
    except ValueError:
        cuerpo = {}
    if errores and r.status_code in errores:
        raise HTTPException(409, errores[r.status_code])
    if r.status_code >= 400:
        meta = cuerpo.get("ocs", {}).get("meta", {}) if isinstance(cuerpo, dict) else {}
        raise HTTPException(502, f"Talk respondió {r.status_code}: {meta.get('message') or r.text[:120]}")
    return r.status_code, cuerpo.get("ocs", {}).get("data", cuerpo)


_MARCA = re.compile(r"\{([a-z0-9_-]+)\}", re.I)


def texto_mensaje(m: dict) -> str:
    """Reemplaza {file}, {mention-user1}, {actor}... por el nombre que Talk adjunta en messageParameters."""
    parametros = m.get("messageParameters") or {}
    if not isinstance(parametros, dict):
        parametros = {}

    def poner(match):
        p = parametros.get(match.group(1))
        if isinstance(p, dict):
            nombre = p.get("name") or p.get("id") or ""
            return f"@{nombre}" if str(match.group(1)).startswith("mention") else nombre
        return match.group(0)
    return _MARCA.sub(poner, m.get("message") or "")


def mensaje(m: dict) -> dict:
    return {
        "id": m.get("id"),
        "autor": m.get("actorId") or "",
        "nombre": m.get("actorDisplayName") or m.get("actorId") or "",
        "tipo_autor": m.get("actorType") or "",
        "fecha": m.get("timestamp") or 0,
        "texto": texto_mensaje(m),
        "sistema": bool(m.get("systemMessage")),
        "borrado": m.get("messageType") == "comment_deleted",   # «eliminado para todos», como en WhatsApp
        "evento": m.get("systemMessage") or "",
        "padre": (m.get("parent") or {}).get("id") if isinstance(m.get("parent"), dict) else None,
    }


def sala(s: dict) -> dict:
    ultimo = s.get("lastMessage") if isinstance(s.get("lastMessage"), dict) else {}
    return {
        "token": s.get("token"),
        "nombre": s.get("displayName") or s.get("name") or "",
        "tipo": s.get("type"),                      # 1 directo, 2 grupo, 3 publica, 4 changelog, 6 notas
        "contraparte": s.get("name") if s.get("type") == 1 else "",
        "no_leidos": s.get("unreadMessages") or 0,
        "mencion": bool(s.get("unreadMention")),
        "en_llamada": bool(s.get("hasCall")),
        "yo_en_llamada": bool(s.get("participantFlags")),
        "actividad": s.get("lastActivity") or 0,
        "ultimo": {"nombre": ultimo.get("actorDisplayName") or "", "texto": texto_mensaje(ultimo)[:140],
                   "sistema": bool(ultimo.get("systemMessage")), "id": ultimo.get("id"),
                   "autor": ultimo.get("actorId"), "fecha": ultimo.get("timestamp") or 0} if ultimo else None,
        "llamada_desde": s.get("callStartTime") or 0,
    }
