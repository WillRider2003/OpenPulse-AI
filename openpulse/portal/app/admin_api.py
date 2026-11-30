"""Administración autenticada del portal, sin acceso a credenciales desde el navegador."""

import datetime as dt
import hmac
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool

import auditoria
import identidad_admin as identidad
import sesiones

router = APIRouter(prefix="/api/admin")
ERRORES_IDENTIDAD = (httpx.HTTPError, RuntimeError, KeyError, ValueError)


def administrador(request: Request):
    sesion = sesiones.leer(request.session.get("sid"))
    if not sesion:
        raise HTTPException(401, "Inicia sesión con Keycloak.")
    usuario = sesion["usuario"]
    request.state.actor = usuario.get("usuario", "")
    if not identidad.es_admin(usuario):
        raise HTTPException(403, "Esta operación requiere una cuenta administradora de OpenPulse.")
    if request.method in {"PUT", "POST", "DELETE"}:
        csrf = request.headers.get("X-CSRF-Token", "")
        if not hmac.compare_digest(csrf.encode(), sesion["csrf"].encode()):
            raise HTTPException(403, "Verificación de seguridad inválida. Recarga el portal.")
    return usuario["usuario"]


@router.get("/resumen")
def resumen(_: str = Depends(administrador)):
    hoy = dt.datetime.now(dt.UTC).date()
    reciente = auditoria.listar(hoy, hoy, "", "", 1)
    return {"sesiones": sesiones.activas(), "hoy": hoy, "minimo": auditoria.limite(hoy),
            "eventos_hoy": reciente["total"], "politica": sesiones.politica()}


@router.get("/usuarios")
async def usuarios(buscar: str = Query("", max_length=100),
                   pagina: int = Query(1, ge=1, le=500), _: str = Depends(administrador)):
    try:
        return await identidad.listar(buscar.strip(), pagina)
    except ERRORES_IDENTIDAD:
        raise HTTPException(503, "No se pudo consultar el directorio de Keycloak.") from None


class CambioUsuario(BaseModel):
    model_config = ConfigDict(extra="forbid")
    habilitada: StrictBool


@router.put("/usuarios/{identificador}")
async def cambiar_usuario(identificador: UUID, cambio: CambioUsuario, actor: str = Depends(administrador)):
    sub = str(identificador)
    if sub == identidad.ADMIN_SUB:
        raise HTTPException(409, "La cuenta administradora está protegida.")
    ruta = "/users/" + sub
    revocada = True
    try:
        async with identidad.cliente() as http:
            usuario = await identidad.get(http, ruta)
            nombre = usuario["username"]
            if nombre.startswith("service-account-") or usuario.get("serviceAccountClientId"):
                raise HTTPException(409, "Esta es una cuenta de servicio protegida.")
            respuesta = await http.put(identidad.API + ruta, json={"enabled": cambio.habilitada})
            respuesta.raise_for_status()
            sesiones.suspender(sub, not cambio.habilitada)
            if not cambio.habilitada:
                try:
                    respuesta = await http.post(identidad.API + ruta + "/logout")
                    respuesta.raise_for_status()
                except httpx.HTTPError:
                    revocada = False
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            raise HTTPException(404, "La cuenta ya no existe.") from None
        raise HTTPException(503, "No se completó el cambio en Keycloak.") from None
    except ERRORES_IDENTIDAD:
        raise HTTPException(503, "No se completó el cambio en Keycloak.") from None
    resultado = "correcto" if revocada else "parcial"
    auditoria.registrar("Usuarios", "Cuenta reactivada" if cambio.habilitada else "Cuenta suspendida", actor,
                        resultado, nombre)
    return {"habilitada": cambio.habilitada, "revocada": revocada}


class Configuracion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    minutos: int = Field(strict=True, ge=5, le=480)
    ia_local: StrictBool
    ia_externa: StrictBool


@router.put("/configuracion")
def configurar(cambio: Configuracion, actor: str = Depends(administrador)):
    sesiones.configurar(**cambio.model_dump())
    local = "activa" if cambio.ia_local else "deshabilitada"
    externa = "activa" if cambio.ia_externa else "deshabilitada"
    auditoria.registrar("Configuración", "Política actualizada", actor, detalle=
                        f"Sesión {cambio.minutos} min · IA local {local} · IA externa {externa}")
    return sesiones.politica()


def filtros(desde: dt.date | None = None, hasta: dt.date | None = None,
            categoria: str = Query("", max_length=30), buscar: str = Query("", max_length=100)):
    hoy = dt.datetime.now(dt.UTC).date()
    minimo = auditoria.limite(hoy)
    desde = desde or minimo
    hasta = hasta or hoy
    if not minimo <= desde <= hasta <= hoy:
        raise HTTPException(422, "Elige un intervalo válido dentro de los últimos seis meses.")
    if categoria and categoria not in auditoria.CATEGORIAS:
        raise HTTPException(422, "Categoría de auditoría desconocida.")
    return desde, hasta, categoria, buscar.strip()


@router.get("/logs")
def logs(criterios: tuple = Depends(filtros), pagina: int = Query(1, ge=1, le=100000),
         _: str = Depends(administrador)):
    return auditoria.listar(*criterios, pagina)


@router.get("/logs.csv")
def exportar(criterios: tuple = Depends(filtros), actor: str = Depends(administrador)):
    desde, hasta, _, _ = criterios
    auditoria.registrar("Portal", "Exportación de auditoría", actor, detalle=f"{desde} a {hasta}")
    return StreamingResponse(auditoria.exportar(*criterios), media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": 'attachment; filename="openpulse-auditoria.csv"'})
