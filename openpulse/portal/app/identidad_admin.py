"""Cliente administrativo de OpenPulse, limitado al realm de la aplicación."""

import os
from contextlib import asynccontextmanager

import httpx

REALM = os.environ.get("KC_BACKCHANNEL_URL", "http://keycloak:8080/realms/openpulse").rstrip("/")
API = REALM.rsplit("/realms/", 1)[0] + "/admin/realms/openpulse"
CLIENT_ID = "portal-gestion"
USUARIO = "admin"
SECRET = os.environ.get("OPENPULSE_ADMIN_CLIENT_SECRET", "")
ADMIN_SUB = os.environ.get("OPENPULSE_ADMIN_SUB", "")


def es_admin(usuario):
    return bool(ADMIN_SUB and usuario and usuario.get("sub") == ADMIN_SUB)


@asynccontextmanager
async def cliente():
    if not SECRET or not ADMIN_SUB:
        raise RuntimeError("Administración de Keycloak sin configurar")
    async with httpx.AsyncClient(timeout=8, follow_redirects=False) as http:
        respuesta = await http.post(f"{REALM}/protocol/openid-connect/token", data={
            "grant_type": "client_credentials", "client_id": CLIENT_ID, "client_secret": SECRET,
        })
        respuesta.raise_for_status()
        http.headers["Authorization"] = "Bearer " + respuesta.json()["access_token"]
        yield http


async def get(http, ruta, **params):
    respuesta = await http.get(API + ruta, params=params)
    respuesta.raise_for_status()
    return respuesta.json()


async def listar():
    cuentas = {}
    lote = 100
    async with cliente() as http:
        for inicio in range(0, 2**31 - 1, lote):
            usuarios = await get(http, "/users", first=inicio, max=lote, briefRepresentation="false")
            for item in usuarios:
                if item["username"].startswith("service-account-") or item.get("serviceAccountClientId"):
                    continue
                cuentas[item["id"]] = {
                    "id": item["id"], "usuario": item["username"],
                    "nombre": " ".join(filter(None, [item.get("firstName"), item.get("lastName")])),
                    "correo": item.get("email") or "",
                    "habilitada": item["enabled"], "protegida": item["id"] == ADMIN_SUB,
                    "correo_verificado": item.get("emailVerified") is True,
                    "acciones": item.get("requiredActions") or [],
                    "creacion": item.get("createdTimestamp") or 0,
                }
            if len(usuarios) < lote:
                break
    return list(cuentas.values())
