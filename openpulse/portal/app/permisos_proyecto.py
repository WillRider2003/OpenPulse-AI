"""Comprueba accesos directos visibles mediante las API de Nextcloud."""

import asyncio
import os
from urllib.parse import parse_qs, urlsplit

import httpx


async def consultar(cliente, raiz, recurso, parametros):
    try:
        respuesta = await cliente.get(raiz + recurso, params={"format": "json", **parametros})
        respuesta.raise_for_status()
        sobre = respuesta.json()["ocs"]
        if str(sobre["meta"]["statuscode"]) not in ("100", "200") or not isinstance(sobre["data"], list):
            return None
        return sobre["data"]
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return None


async def verificar(proyecto, usuario):
    uid = usuario
    if os.getenv("OPENPULSE_NC_UID_MODE") != "oidc":
        uid = {"willian.antaurco":"wantaurco", "rosell.pretel":"rpretel", "abdon.vallejo":"avallejo",
               "lucia.gil":"lgil", "luis.paredes":"lparedes"}.get(usuario, usuario)
    token = urlsplit(proyecto["sala"]).path.rstrip("/").rsplit("/", 1)[-1]
    carpeta = parse_qs(urlsplit(proyecto["documentos"]).query).get("dir", [""])[0]
    usuario_nc = os.getenv("NC_PROYECTOS_USUARIO") or os.getenv("NC_BOT_USER", "asistente")
    clave = os.getenv("NC_PROYECTOS_CLAVE") or os.getenv("NC_BOT_PASSWORD", "")
    talk = "requiere_revision" if token else "sin_enlace"
    archivos = "requiere_revision" if proyecto["documentos"] else "sin_enlace"
    if not clave:
        return {"talk":talk, "archivos":archivos}
    raiz = os.getenv("NC_INTERNAL_URL", "http://nextcloud").rstrip("/")
    async with httpx.AsyncClient(auth=(usuario_nc, clave), headers={"OCS-APIRequest":"true"}, timeout=5) as cliente:
        consultas = {}
        if token:
            consultas["talk"] = consultar(cliente, raiz, f"/ocs/v2.php/apps/spreed/api/v4/room/{token}/participants", {})
        if carpeta.startswith("/") and carpeta != "/":
            consultas["archivos"] = consultar(cliente, raiz, "/ocs/v2.php/apps/files_sharing/api/v1/shares",
                                              {"path":carpeta, "reshares":"true", "subfiles":"false"})
        datos = dict(zip(consultas, await asyncio.gather(*consultas.values())))
    if datos.get("talk") is not None:
        talk = "directo_visible" if any(
            p.get("actorType") == "users" and p.get("actorId") == uid for p in datos["talk"]
        ) else "sin_directo_visible"
    if datos.get("archivos") is not None:
        archivos = "directo_visible" if any(
            str(p.get("share_type")) == "0" and p.get("share_with") == uid for p in datos["archivos"]
        ) else "sin_directo_visible"
    return {"talk":talk, "archivos":archivos}
