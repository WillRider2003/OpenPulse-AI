"""Administración autenticada del portal, sin acceso a credenciales desde el navegador."""

import asyncio
import csv
import io
import json
import time
import datetime as dt
import hmac
import logging
import os
import sqlite3
import re
import secrets
import unicodedata
from typing import Annotated, Literal
from urllib.parse import quote, urlsplit
from uuid import UUID, uuid4

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, EmailStr, Field, StrictBool, StringConstraints, ValidationError, field_validator

import archivo_invitados
import auditoria
import correo_equipo
import espacios
import llamadas
import emergencias
import identidad_admin as identidad
import preferencias
import permisos_proyecto
import sesiones

router = APIRouter(prefix="/api/admin")
logger = logging.getLogger(__name__)
ERRORES_IDENTIDAD = (httpx.HTTPError, RuntimeError, KeyError, ValueError)
ACCIONES_INVITACION = ["VERIFY_EMAIL", "UPDATE_PASSWORD", "CONFIGURE_TOTP"]
CAMBIOS_CUENTAS = asyncio.Lock()
VIGENCIA_INVITACION = 86400
FIRMA_AVISOS = (os.environ.get("PORTAL_SECRET") or secrets.token_urlsafe(32)).encode()
USUARIOS_SIP_EXISTENTES = {"willian.antaurco", "rosell.pretel", "abdon.vallejo", "lucia.gil", "luis.paredes",
                          "wantaurco", "rpretel", "avallejo", "lgil", "lparedes"}


def administrador(request: Request):
    sesion = sesiones.leer(request.session.get("sid"))
    if not sesion:
        raise HTTPException(401, "Inicia sesión con Keycloak.")
    usuario = sesion["usuario"]
    request.state.actor = usuario.get("usuario", "")
    if not identidad.es_admin(usuario):
        raise HTTPException(403, "Esta operación requiere una cuenta administradora de OpenPulse.")
    if request.method in {"PUT", "POST", "PATCH", "DELETE"}:
        csrf = request.headers.get("X-CSRF-Token", "")
        if not hmac.compare_digest(csrf.encode(), sesion["csrf"].encode()):
            raise HTTPException(403, "Verificación de seguridad inválida. Recarga el portal.")
    return usuario["usuario"]


class PrivacidadEmergencias(BaseModel):
    model_config = ConfigDict(extra="forbid")
    activa: StrictBool


@router.put("/privacidad-emergencias")
def configurar_privacidad(cambio: PrivacidadEmergencias, actor: str = Depends(administrador)):
    emergencias.configurar(cambio.activa)
    auditoria.registrar("Configuración", "Privacidad de emergencias actualizada", actor,
                        detalle="Activada" if cambio.activa else "Desactivada")
    return {"privacidad": cambio.activa}


@router.get("/resumen")
def resumen(_: str = Depends(administrador)):
    hoy = dt.datetime.now(dt.UTC).date()
    reciente = auditoria.listar(hoy, hoy, "", "", 1)
    return {"sesiones": sesiones.activas(), "hoy": hoy, "minimo": auditoria.limite(hoy),
            "eventos_hoy": reciente["total"], "actividad": reciente["filas"][:5], "politica": sesiones.politica()}


def alta_completada(correo_verificado, acciones):
    return correo_verificado and not (set(acciones or []) & set(ACCIONES_INVITACION))


def texto_busqueda(texto):
    return "".join(c for c in unicodedata.normalize("NFKD", texto.casefold()) if not unicodedata.combining(c))


def estado_invitacion(cuenta, invitacion):
    if not invitacion:
        return None
    if invitacion["activada"] or alta_completada(cuenta["correo_verificado"], cuenta["acciones"]):
        return "activada"
    if not invitacion["enviada"]:
        return "pendiente"
    # Las invitaciones históricas pueden carecer de la fecha de aceptación.
    fecha = invitacion.get("ultimo_envio")
    return "vencida" if fecha and fecha + VIGENCIA_INVITACION <= time.time() else "enviada"


@router.get("/usuarios")
async def usuarios(
    buscar: str = Query("", max_length=100),
    pagina: int = Query(1, ge=1, le=500),
    grupo: Literal["miembros", "invitaciones"] | None = None,
    acceso: Literal["todos", "activas", "suspendidas"] = "todos",
    envio: Literal["todos", "pendiente", "enviada", "activada", "vencida"] = "todos",
    orden: Literal["usuario", "nombre", "recientes"] = "usuario",
    _: str = Depends(administrador),
):
    try:
        cuentas = await identidad.listar()
    except ERRORES_IDENTIDAD:
        raise HTTPException(503, "No se pudo consultar el directorio de Keycloak.") from None

    invitaciones = preferencias.invitaciones()
    sesiones_activas = sesiones.activas_por_usuario()
    activadas = []
    totales = {"miembros": 0, "invitaciones": 0, "pendientes": 0, "vencidas": 0}
    filas = []
    terminos = texto_busqueda(buscar).split()
    for cuenta in cuentas:
        invitacion = invitaciones.get(cuenta["id"])
        estado_envio = estado_invitacion(cuenta, invitacion)
        if estado_envio == "activada" and not invitacion["activada"]:
            activadas.append(cuenta["id"])
        categoria = "invitaciones" if estado_envio and estado_envio != "activada" else "miembros"
        totales[categoria] += 1
        if estado_envio in ("pendiente", "vencida"):
            totales["pendientes" if estado_envio == "pendiente" else "vencidas"] += 1
        if grupo == "miembros" and categoria != "miembros":
            continue
        if grupo == "invitaciones" and (not estado_envio or estado_envio == "activada" and envio != "activada"):
            continue
        if acceso != "todos" and cuenta["habilitada"] != (acceso == "activas"):
            continue
        if envio != "todos" and estado_envio != envio:
            continue
        texto = texto_busqueda(" ".join(cuenta[k] for k in ("usuario", "nombre", "correo")))
        if not all(termino in texto for termino in terminos):
            continue
        filas.append({
            **{k: cuenta[k] for k in ("id", "usuario", "nombre", "correo", "habilitada", "protegida", "creacion")},
            "invitacion": estado_envio, "invitacion_pendiente": estado_envio == "pendiente",
            "sesiones_portal": sesiones_activas.get(cuenta["id"], 0),
            "ultimo_envio": invitacion.get("ultimo_envio") if invitacion else None,
            "ultimo_detalle": invitacion.get("ultimo_detalle") if invitacion else None,
        })
    preferencias.activar_invitaciones(activadas)

    def clave(cuenta):
        usuario = texto_busqueda(cuenta["usuario"])
        if orden == "nombre":
            return (texto_busqueda(cuenta["nombre"]) or usuario, usuario, cuenta["id"])
        if orden == "recientes":
            return (-cuenta["creacion"], usuario, cuenta["id"])
        return (usuario, cuenta["id"])

    filas.sort(key=clave)
    por_pagina = 20
    total = len(filas)
    paginas = max(1, (total + por_pagina - 1) // por_pagina)
    pagina = min(pagina, paginas)
    inicio = (pagina - 1) * por_pagina
    return {"usuarios": filas[inicio:inicio + por_pagina], "siguiente": pagina < paginas,
            "pagina": pagina, "paginas": paginas, "total": total, "totales": totales}


NombreInvitado = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=75,
                                                   pattern=r"^[^\x00-\x1F\x7F]+$")]


class InvitacionUsuario(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nombres: NombreInvitado
    apellidos: NombreInvitado
    correo: EmailStr

    @field_validator("nombres", "apellidos")
    @classmethod
    def nombre_con_letras(cls, valor):
        if not any(caracter.isalpha() for caracter in valor):
            raise ValueError("El nombre debe contener letras.")
        return valor


def usuario_base(nombres, apellidos):
    partes = []
    for nombre in (nombres, apellidos):
        sin_tildes = unicodedata.normalize("NFKD", nombre).encode("ascii", errors="ignore").decode()
        palabras = re.findall("[a-z0-9]+", sin_tildes.lower())
        if not palabras:
            raise HTTPException(422, "El nombre y el apellido deben formar un usuario del tipo nombre.apellido.")
        partes.append(palabras[0][:24])
    return ".".join(partes)


async def enviar_invitacion(http, sub, usuario, actor):
    try:
        respuesta = await http.put(f"{identidad.API}/users/{sub}/execute-actions-email",
                                   params={"lifespan": VIGENCIA_INVITACION}, json=ACCIONES_INVITACION)
        respuesta.raise_for_status()
    except httpx.HTTPError:
        preferencias.registrar_envio_invitacion(sub, False, "Keycloak no confirmó el envío.")
        auditoria.registrar("Usuarios", "Invitación pendiente de envío", actor, "pendiente", usuario)
        return {"usuario": usuario, "enviada": False,
                "mensaje": "La cuenta existe. El correo sigue pendiente. Revisa la configuración SMTP de Keycloak y reintenta."}
    preferencias.registrar_envio_invitacion(sub, True, "Aceptada por el servicio de correo.")
    auditoria.registrar("Usuarios", "Invitación enviada", actor, "correcto", usuario)
    return {"usuario": usuario, "enviada": True, "mensaje": "Keycloak confirmó el envío de la invitación."}


async def crear_invitacion(http, datos, usuario, actor):
    respuesta = await http.post(identidad.API + "/users", json={
        "username": usuario, "firstName": datos.nombres, "lastName": datos.apellidos,
        "email": str(datos.correo), "emailVerified": False, "enabled": True,
        "requiredActions": ACCIONES_INVITACION,
        "credentials": [{"type": "password", "value": secrets.token_urlsafe(32) + "Aa7!", "temporary": True}],
    })
    if respuesta.status_code == 409:
        raise HTTPException(409, "El correo o el usuario ya está registrado.")
    if respuesta.status_code == 400:
        raise HTTPException(422, "Keycloak no aceptó los datos de la cuenta.")
    respuesta.raise_for_status()
    sub = str(UUID(respuesta.headers["Location"].rsplit("/", 1)[-1]))
    preferencias.registrar_invitacion(sub, usuario, f"{datos.nombres} {datos.apellidos}")
    return await enviar_invitacion(http, sub, usuario, actor)


class EntradaLote(BaseModel):
    model_config = ConfigDict(extra="forbid")
    fila: int = Field(ge=1, le=10000)
    nombres: str = Field(default="", max_length=300)
    apellidos: str = Field(default="", max_length=300)
    correo: str = Field(default="", max_length=400)


class LoteInvitaciones(BaseModel):
    model_config = ConfigDict(extra="forbid")
    texto: str = Field(default="", max_length=15000)
    formato: Literal["texto", "csv"] = "texto"
    filas: list[EntradaLote] = Field(default_factory=list, max_length=25)
    confirmar: StrictBool = False
    usuarios: dict[int, str] = Field(default_factory=dict, max_length=25)


def entradas_lote(lote):
    if lote.filas:
        if lote.texto or len({r.fila for r in lote.filas}) != len(lote.filas):
            raise HTTPException(422, "Envía una sola lista y conserva una referencia distinta por fila.")
        return [(r.fila, (r.nombres, r.apellidos, r.correo)) for r in lote.filas]
    texto = lote.texto.removeprefix("\ufeff")
    formato = lote.formato
    if formato == "csv":
        primera = next((l for l in texto.splitlines() if l.strip()), "")
        delimitador = "\t" if "\t" in primera else ";" if ";" in primera else ","
        lector = csv.reader(io.StringIO(texto, newline=""), delimiter=delimitador, strict=True)
        try:
            lineas = [(lector.line_num, campos) for campos in lector if any(c.strip() for c in campos)]
        except csv.Error:
            raise HTTPException(422, "Revisa las comillas y separadores del CSV.") from None
    else:
        lineas = [(n, l.split("|")) for n, l in enumerate(texto.splitlines(), 1) if l.strip()]
    return lineas[1:] if lineas and encabezado_lote(lineas[0][1]) else lineas


def encabezado_lote(campos):
    encabezado = tuple(texto_busqueda(c.strip()) for c in campos)
    return (len(encabezado) == 3 and encabezado[0] in ("nombre", "nombres")
            and encabezado[1] in ("apellido", "apellidos")
            and encabezado[2] in ("correo", "email", "correo electronico"))


@router.post("/usuarios/invitaciones/archivo")
async def previsualizar_archivo_invitaciones(request: Request, actor: str = Depends(administrador)):
    longitud = request.headers.get("content-length", "")
    if longitud.isdecimal() and int(longitud) > archivo_invitados.LIMITE_ARCHIVO + 8192:
        raise HTTPException(422, "El archivo supera el límite de 2 MB.")
    async with request.form(max_files=1, max_fields=0) as formulario:
        archivo = formulario.get("archivo")
        if not isinstance(archivo, UploadFile):
            raise HTTPException(422, "Selecciona un archivo TXT, CSV o XLSX.")
        contenido = await archivo.read(archivo_invitados.LIMITE_ARCHIVO + 1)
        try:
            formato, datos = await run_in_threadpool(archivo_invitados.leer, archivo.filename or "", contenido)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
    if formato == "xlsx":
        if not datos or not encabezado_lote(datos[0][1]):
            raise HTTPException(422, "La primera fila con contenido debe decir Nombre, Apellido y Correo.")
        return await revisar_lote(LoteInvitaciones(), datos[1:], actor)
    return await invitar_lote(LoteInvitaciones(texto=datos, formato=formato), actor)


@router.post("/usuarios/invitaciones/lote")
async def invitar_lote(lote: LoteInvitaciones, actor: str = Depends(administrador)):
    return await revisar_lote(lote, entradas_lote(lote), actor)


async def revisar_lote(lote, lineas, actor):
    if not 1 <= len(lineas) <= 25:
        raise HTTPException(422, "Cada lote admite de 1 a 25 filas de personas.")
    try:
        async with CAMBIOS_CUENTAS:
            return await procesar_lote(lote, lineas, actor)
    except ERRORES_IDENTIDAD:
        raise HTTPException(503, "No se pudo verificar el directorio de Keycloak.") from None


async def procesar_lote(lote, lineas, actor):
    cuentas = await identidad.listar()
    ocupados = {u["usuario"].casefold() for u in cuentas}
    registrados = {u["correo"].casefold() for u in cuentas}
    correos = set()
    filas = []
    for numero, entrada in lineas:
        campos = ("nombres", "apellidos", "correo")
        valores = {c: str(entrada[i]).strip()[:400 if c == "correo" else 300] if i < len(entrada) else ""
                   for i, c in enumerate(campos)}
        fila = {"fila": numero, "estado": "invalida", **valores}
        filas.append(fila)
        if len(entrada) > 3:
            fila["detalle"] = "La fila tiene columnas de más. Conserva solo Nombre, Apellido y Correo."
            continue
        formulas = {campo: "Reemplaza la fórmula por texto." for campo, valor in valores.items()
                    if valor.startswith("=")}
        if formulas:
            fila["errores"] = formulas
            continue
        try:
            datos = InvitacionUsuario(**valores)
        except ValidationError as error:
            mensajes = {"nombres": "Ingresa nombres válidos (hasta 75 caracteres).",
                        "apellidos": "Ingresa apellidos válidos (hasta 75 caracteres).",
                        "correo": "Ingresa una dirección de correo válida."}
            fila["errores"] = {e["loc"][0]: mensajes[e["loc"][0]] for e in error.errors()}
            continue
        try:
            base = usuario_base(datos.nombres, datos.apellidos)
        except HTTPException as error:
            fila["detalle"] = error.detail
            continue
        correo = str(datos.correo).casefold()
        fila.update(nombre=f"{datos.nombres} {datos.apellidos}", correo=str(datos.correo))
        if correo in correos or correo in registrados:
            fila.update(estado="duplicada", errores={"correo": "Este correo ya figura en el lote o en el directorio."})
            continue
        correos.add(correo)
        usuario = next((candidato for candidato in (base, *(f"{base}.{i}" for i in range(2, 102)))
                        if candidato not in ocupados), "")
        if not usuario:
            fila["detalle"] = "Se agotaron los nombres disponibles."
            continue
        ocupados.add(usuario)
        fila.update(estado="lista", usuario=usuario, usuario_base=base, datos=datos)
    if lote.confirmar:
        if not lote.usuarios:
            raise HTTPException(422, "Primero revisa el lote de invitaciones.")
        async with identidad.cliente() as http:
            for fila in filas:
                if fila["estado"] != "lista":
                    continue
                if lote.usuarios.get(fila["fila"]) != fila["usuario"]:
                    fila.update(estado="revisar", detalle="El directorio cambió. Genera una nueva vista previa.")
                    continue
                try:
                    resultado = await crear_invitacion(http, fila["datos"], fila["usuario"], actor)
                    fila.update(estado="enviada" if resultado["enviada"] else "pendiente", detalle=resultado["mensaje"])
                except HTTPException as error:
                    fila.update(estado="revisar", detalle=error.detail)
                except ERRORES_IDENTIDAD:
                    fila.update(estado="revisar", detalle="Verifica el directorio antes de volver a intentar esta fila.")
        auditoria.registrar("Usuarios", "Lote de invitaciones procesado", actor,
                            detalle=f"{sum(f['estado'] in {'enviada','pendiente'} for f in filas)} altas de {len(filas)} filas")
    return {"filas": [{k: v for k, v in f.items() if k != "datos"} for f in filas],
            "confirmado": lote.confirmar}


@router.post("/usuarios/invitar", status_code=201)
async def invitar_usuario(datos: InvitacionUsuario, actor: str = Depends(administrador)):
    base = usuario_base(datos.nombres, datos.apellidos)
    try:
        async with CAMBIOS_CUENTAS, identidad.cliente() as http:
            if await identidad.get(http, "/users", email=str(datos.correo), exact="true", max=1):
                raise HTTPException(409, "Ya existe una cuenta con ese correo.")
            usuario = base
            for sufijo in range(2, 102):
                if not await identidad.get(http, "/users", username=usuario, exact="true", max=1):
                    break
                usuario = f"{base}.{sufijo}"
            else:
                raise HTTPException(409, "No hay un nombre de usuario disponible para estos datos.")
            return await crear_invitacion(http, datos, usuario, actor)
    except ERRORES_IDENTIDAD:
        raise HTTPException(503, "No se pudo completar el alta en Keycloak. Consulta el directorio antes de reintentar.") from None


@router.post("/usuarios/{identificador}/reenviar-invitacion")
async def reenviar_invitacion(identificador: UUID, actor: str = Depends(administrador)):
    sub = str(identificador)
    try:
        async with CAMBIOS_CUENTAS, identidad.cliente() as http:
            pendiente = preferencias.invitaciones().get(sub)
            if not pendiente or pendiente["activada"]:
                raise HTTPException(409, "Esta cuenta no tiene una invitación pendiente.")
            usuario = await cuenta_editable(http, sub)
            if not usuario["enabled"] or alta_completada(usuario.get("emailVerified"), usuario.get("requiredActions")):
                raise HTTPException(409, "La cuenta está suspendida o ya completó la activación.")
            fecha = pendiente.get("ultimo_envio")
            if pendiente["enviada"] and fecha and fecha + VIGENCIA_INVITACION > time.time():
                raise HTTPException(409, "El enlace anterior sigue vigente.")
            return await enviar_invitacion(http, sub, usuario["username"], actor)
    except ERRORES_IDENTIDAD:
        raise HTTPException(503, "No se pudo reenviar la invitación.") from None


@router.get("/usuarios/{identificador}/invitacion/envios")
def historial_invitacion(identificador: UUID, _: str = Depends(administrador)):
    sub = str(identificador)
    if sub not in preferencias.invitaciones():
        raise HTTPException(404, "Invitación no encontrada.")
    return {"envios": preferencias.envios_invitacion(sub)}


def proteger_alta(sub, usuario):
    invitacion = preferencias.invitaciones().get(sub)
    if not invitacion or invitacion["activada"]:
        raise HTTPException(409, "Solo se pueden eliminar invitaciones de cuentas que aún no se incorporaron.")
    if alta_completada(usuario.get("emailVerified"), usuario.get("requiredActions")):
        preferencias.activar_invitaciones((sub,))
        raise HTTPException(409, "Esta cuenta ya completó el alta y figura entre los usuarios del sistema.")


@router.delete("/usuarios/{identificador}/invitacion")
async def borrar_invitacion(identificador: UUID, actor: str = Depends(administrador)):
    sub = str(identificador)
    ruta = f"/users/{sub}"
    try:
        async with CAMBIOS_CUENTAS, identidad.cliente() as http:
            invitacion = preferencias.invitaciones().get(sub)
            if not invitacion or invitacion["activada"] or sub == identidad.ADMIN_SUB:
                raise HTTPException(409, "Solo se pueden eliminar invitaciones de cuentas que aún no se incorporaron.")

            try:
                usuario = await cuenta_editable(http, sub)
            except httpx.HTTPStatusError as error:
                if error.response.status_code != 404:
                    raise
                # La cuenta provisional ya desapareció de Keycloak.
                usuario = None

            if usuario:
                proteger_alta(sub, usuario)
                bloqueo_aplicado = borrada = False
                try:
                    if usuario["enabled"]:
                        respuesta = await http.put(identidad.API + ruta, json={"enabled": False})
                        respuesta.raise_for_status()
                        bloqueo_aplicado = True
                    # Comprueba otra vez después de impedir nuevos accesos.
                    proteger_alta(sub, await cuenta_editable(http, sub))
                    respuesta = await http.delete(identidad.API + ruta)
                    if respuesta.status_code != 404:
                        respuesta.raise_for_status()
                    borrada = True
                finally:
                    if bloqueo_aplicado and not borrada:
                        try:
                            respuesta = await http.put(identidad.API + ruta, json={"enabled": True})
                            if respuesta.status_code != 404:
                                respuesta.raise_for_status()
                        except httpx.HTTPError:
                            logger.exception("No se pudo restablecer el acceso después de intentar eliminar una invitación")
                            raise HTTPException(503, "Revisa el estado de la cuenta en Keycloak antes de reintentar.") from None

            preferencias.eliminar_invitacion(sub)
            sesiones.revocar_usuario(sub)
    except ERRORES_IDENTIDAD:
        raise HTTPException(503, "No se pudo confirmar la eliminación en Keycloak. Actualiza el directorio.") from None

    auditoria.registrar("Usuarios", "Invitación eliminada", actor, "correcto", invitacion["usuario"])
    return {"eliminada": True}


class CambioUsuario(BaseModel):
    model_config = ConfigDict(extra="forbid")
    habilitada: StrictBool


async def cuenta_editable(http, sub):
    if sub == identidad.ADMIN_SUB:
        raise HTTPException(409, "La cuenta administradora está protegida.")
    usuario = await identidad.get(http, "/users/" + sub)
    if usuario["username"].startswith("service-account-") or usuario.get("serviceAccountClientId"):
        raise HTTPException(409, "Esta es una cuenta de servicio protegida.")
    return usuario


@router.put("/usuarios/{identificador}")
async def cambiar_usuario(identificador: UUID, cambio: CambioUsuario, actor: str = Depends(administrador)):
    sub = str(identificador)
    ruta = "/users/" + sub
    revocada = True
    try:
        async with CAMBIOS_CUENTAS, identidad.cliente() as http:
            usuario = await cuenta_editable(http, sub)
            nombre = usuario["username"]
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


@router.post("/usuarios/{identificador}/cerrar-sesiones")
async def cerrar_sesiones(identificador: UUID, actor: str = Depends(administrador)):
    sub = str(identificador)
    try:
        async with CAMBIOS_CUENTAS, identidad.cliente() as http:
            usuario = await cuenta_editable(http, sub)
            invitacion = preferencias.invitaciones().get(sub)
            if invitacion and not invitacion["activada"] and not alta_completada(
                usuario.get("emailVerified"), usuario.get("requiredActions")
            ):
                raise HTTPException(409, "La cuenta todavía está pendiente de activación.")
            sso_cerrado = True
            try:
                respuesta = await http.post(f"{identidad.API}/users/{sub}/logout")
                respuesta.raise_for_status()
            except httpx.HTTPError:
                sso_cerrado = False
            retiradas = sesiones.revocar_usuario(sub)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            raise HTTPException(404, "La cuenta ya no existe.") from None
        raise HTTPException(503, "No se pudo verificar la cuenta en Keycloak.") from None
    except ERRORES_IDENTIDAD:
        raise HTTPException(503, "No se pudo verificar la cuenta en Keycloak.") from None

    auditoria.registrar("Usuarios", "Cierre de sesiones por administrador", actor,
                        "correcto" if sso_cerrado else "parcial",
                        f"{usuario['username']} · {retiradas} sesiones del portal")
    return {"sesiones_portal": retiradas, "keycloak_confirmado": sso_cerrado}


@router.post("/usuarios/{identificador}/restablecer-2fa")
async def restablecer_2fa(identificador: UUID, actor: str = Depends(administrador)):
    sub = str(identificador)
    ruta = f"/users/{sub}"
    retiro_completo = cierre_completo = True
    try:
        async with identidad.cliente() as http:
            usuario = await cuenta_editable(http, sub)
            nombre = usuario["username"]
            credenciales = await identidad.get(http, ruta + "/credentials")
            otp = [quote(credencial["id"], safe="") for credencial in credenciales
                   if credencial["type"] == "otp"]
            acciones = usuario.get("requiredActions") or []
            # Obliga a configurar el factor antes de retirar los autenticadores anteriores.
            if "CONFIGURE_TOTP" not in acciones:
                respuesta = await http.put(identidad.API + ruta, json={
                    "requiredActions": [*acciones, "CONFIGURE_TOTP"],
                })
                respuesta.raise_for_status()
            for credencial in otp:
                try:
                    respuesta = await http.delete(f"{identidad.API}{ruta}/credentials/{credencial}")
                    if respuesta.status_code != 404:  # Otro restablecimiento pudo retirarla.
                        respuesta.raise_for_status()
                except httpx.HTTPError:
                    retiro_completo = False
            try:
                respuesta = await http.post(identidad.API + ruta + "/logout")
                respuesta.raise_for_status()
            except httpx.HTTPError:
                cierre_completo = False
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404:
            raise HTTPException(404, "La cuenta ya no existe.") from None
        raise HTTPException(503, "No se pudo preparar la reinscripción del autenticador.") from None
    except ERRORES_IDENTIDAD:
        raise HTTPException(503, "No se pudo preparar la reinscripción del autenticador.") from None
    sesiones.revocar_usuario(sub)
    completo = retiro_completo and cierre_completo
    auditoria.registrar("Usuarios", "Restablecimiento de 2FA", actor,
                        "correcto" if completo else "parcial", nombre)
    if not completo:
        raise HTTPException(503, "La reinscripción se programó. Reintenta para confirmar el retiro de los "
                                 "autenticadores anteriores y el cierre de todas las sesiones.")
    return {"restablecida": True}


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


DescripcionCorta = Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)]
TituloComunicado = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120,
                                                     pattern=r"^[^\x00-\x1F\x7F]+$")]


class FichaDirectorio(BaseModel):
    model_config = ConfigDict(extra="forbid")
    equipo: DescripcionCorta
    funcion: DescripcionCorta
    telefono: StrictBool = False


async def cuentas_para_equipos():
    try:
        cuentas = await identidad.listar()
    except ERRORES_IDENTIDAD:
        raise HTTPException(503, "No se pudo consultar el directorio de Keycloak.") from None
    invitaciones = preferencias.invitaciones()
    return [p for p in cuentas if not p["protegida"] and p["habilitada"] and
            (p["id"] not in invitaciones or alta_completada(p["correo_verificado"], p["acciones"]))]


@router.get("/equipos")
async def equipos(_: str = Depends(administrador)):
    cuentas = await cuentas_para_equipos()
    fichas = {p["sub"]: p for p in espacios.directorio()}
    return {
        "personas": [{k: p[k] for k in ("id", "usuario", "nombre")} | {
            "ficha": fichas.get(p["id"])
        } for p in cuentas],
        "proyectos": espacios.proyectos(),
        "smtp": correo_equipo.disponible(),
        "avisos": espacios.estado_avisos(),
    }


@router.put("/equipos/personas/{sub}")
async def asignar_equipo(sub: UUID, ficha: FichaDirectorio, actor: str = Depends(administrador)):
    persona = next((p for p in await cuentas_para_equipos() if p["id"] == str(sub)), None)
    if not persona:
        raise HTTPException(404, "Cuenta de miembro activa no encontrada.")
    if ficha.telefono and persona["usuario"] in USUARIOS_SIP_EXISTENTES:
        raise HTTPException(409, "La cuenta ya tiene una extensión del equipo original.")
    try:
        asignada = espacios.asignar(persona, ficha.equipo, ficha.funcion, ficha.telefono)
    except OverflowError as error:
        raise HTTPException(409, str(error)) from None
    auditoria.registrar("Usuarios", "Directorio actualizado", actor, detalle=persona["usuario"])
    return asignada


class ProyectoNuevo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nombre: NombreInvitado
    descripcion: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] = ""
    sala: str = Field(default="", max_length=600)
    documentos: str = Field(default="", max_length=600)
    miembros: set[UUID] = Field(min_length=1, max_length=50)
    responsable: UUID | None = None
    reunion: dt.datetime | None = None


def enlace_proyecto(valor, *, sala=False):
    if not valor:
        return ""
    try:
        url = urlsplit(valor)
        base = urlsplit(os.environ.get("NC_HTTPS_URL", f"https://{os.environ.get('HOST_IP', '127.0.0.1')}:8443"))
        ruta = url.path.removeprefix("/index.php")
        valida = bool(re.fullmatch(r"/call/[a-z0-9]{4,32}/?", ruta)) if sala else ruta.rstrip("/") == "/apps/files"
        if url.scheme == "https" and url.netloc.casefold() == base.netloc.casefold() and not url.username and valida:
            return valor
    except ValueError:
        pass
    raise HTTPException(422, "Usa un enlace HTTPS de Talk o Archivos en el Nextcloud del proyecto.")


async def datos_proyecto(datos):
    sala = enlace_proyecto(datos.sala, sala=True)
    documentos = enlace_proyecto(datos.documentos)
    ids = {str(x) for x in datos.miembros}
    responsable = str(datos.responsable) if datos.responsable else None
    if responsable and responsable not in ids:
        raise HTTPException(422, "El responsable debe pertenecer al proyecto.")
    if datos.reunion and (not sala or datos.reunion.utcoffset() is None):
        raise HTTPException(422, "La reunión requiere una sala y una fecha con zona horaria.")
    personas = [p for p in await cuentas_para_equipos() if p["id"] in ids]
    if len(personas) != len(ids):
        raise HTTPException(422, "Selecciona integrantes activos del directorio.")
    reunion = datos.reunion.astimezone(dt.UTC).isoformat() if datos.reunion else None
    return personas, {"nombre":datos.nombre, "descripcion":datos.descripcion, "sala":sala, 
                      "documentos":documentos, "responsable":responsable, "reunion":reunion}


@router.post("/equipos/proyectos", status_code=201)
async def crear_proyecto(datos: ProyectoNuevo, actor: str = Depends(administrador)):
    personas, campos = await datos_proyecto(datos)
    identificador = str(uuid4())
    try:
        espacios.crear_proyecto(identificador, equipo=personas, **campos)
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Ya existe un proyecto con ese nombre.") from None
    auditoria.registrar("Usuarios", "Proyecto creado", actor, detalle=datos.nombre)
    return {"id": identificador}


class ProyectoEdicion(ProyectoNuevo):
    version: int = Field(ge=0)
    archivado: StrictBool = False
    confirmar: StrictBool = False
    reasignar: UUID | None = None


@router.get("/equipos/proyectos/{identificador}")
def ficha_proyecto(identificador: UUID, _: str = Depends(administrador)):
    proyecto = next((p for p in espacios.proyectos() if p["id"] == str(identificador)), None)
    if not proyecto:
        raise HTTPException(404, "Proyecto no encontrado.")
    return {**proyecto, "miembros": espacios.miembros(str(identificador))}


@router.get("/equipos/proyectos/{identificador}/permisos/{sub}")
async def revisar_permisos_proyecto(identificador: UUID, sub: UUID, actor: str = Depends(administrador)):
    proyecto = ficha_proyecto(identificador, actor)
    try:
        persona = next((p for p in await identidad.listar() if p["id"] == str(sub) and not p["protegida"]), None)
    except ERRORES_IDENTIDAD:
        raise HTTPException(503, "No se pudo consultar el directorio de Keycloak.") from None
    if not persona:
        raise HTTPException(404, "Cuenta no encontrada.")
    accesos = await permisos_proyecto.verificar(proyecto, persona["usuario"])
    return {**accesos, "portal": espacios.es_miembro(str(identificador), str(sub))}


@router.put("/equipos/proyectos/{identificador}")
async def editar_proyecto(identificador: UUID, datos: ProyectoEdicion, actor: str = Depends(administrador)):
    personas, campos = await datos_proyecto(datos)
    try:
        resultado = espacios.editar_proyecto(str(identificador), campos | {"archivado": datos.archivado},
                                              personas, actor, confirmar=datos.confirmar, version=datos.version,
                                              reasignar=str(datos.reasignar) if datos.reasignar else None)
    except LookupError:
        raise HTTPException(404, "Proyecto no encontrado.") from None
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Ya existe un proyecto con ese nombre.") from None
    except ValueError as error:
        raise HTTPException(409, str(error)) from None
    if datos.confirmar:
        auditoria.registrar("Usuarios", "Proyecto actualizado", actor, detalle=f"{identificador} · retirados {len(resultado['retirados'])}")
    return resultado


class Comunicado(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: UUID
    titulo: TituloComunicado
    mensaje: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=3500)]
    proyecto: UUID | None = None
    email: StrictBool = False
    confirmar: StrictBool = False
    revision: str = Field(default="", max_length=64)


@router.post("/equipos/avisos")
async def publicar_comunicado(datos: Comunicado, actor: str = Depends(administrador)):
    proyecto = str(datos.proyecto) if datos.proyecto else None
    identificador = str(datos.id)
    firma = (datos.titulo, datos.mensaje, actor, proyecto, datos.email)
    try:
        if datos.confirmar and espacios.aviso_registrado(identificador, firma):
            return espacios.estado_avisos(identificador)[0]
    except ValueError as error:
        raise HTTPException(409, str(error)) from None
    personas = await cuentas_para_equipos()
    if proyecto:
        validos = {p["sub"] for p in espacios.miembros(proyecto)} if espacios.proyecto_activo(proyecto) else set()
        personas = [p for p in personas if p["id"] in validos]
    if not personas:
        raise HTTPException(422, "El segmento no tiene integrantes activos.")
    if len(personas) > 50:
        raise HTTPException(422, "Selecciona un proyecto de hasta 50 destinatarios.")
    destinos = [p | {"correo": p["correo"] if p["correo_verificado"] else ""} for p in personas]
    huella = json.dumps([identificador, firma, sorted((p["id"], p["correo"]) for p in destinos)], ensure_ascii=False)
    revision = hmac.digest(FIRMA_AVISOS, huella.encode(), "sha256").hex()
    if not datos.confirmar:
        return {"destinos": [p["nombre"] or p["usuario"] for p in destinos],
                "con_correo": sum(bool(p["correo"] and not p["correo"].endswith(".example")) for p in destinos),
                "smtp": correo_equipo.disponible(), "revision": revision}
    if not hmac.compare_digest(datos.revision.encode(), revision.encode()):
        raise HTTPException(409, "La vista previa cambió. Revisa de nuevo los destinatarios.")
    if datos.email and not correo_equipo.disponible():
        raise HTTPException(409, "Configura SMTP para comunicados o elige publicar solo en el portal.")
    try:
        nueva = espacios.registrar_aviso(identificador, *firma, destinos)
    except ValueError as error:
        raise HTTPException(409, str(error)) from None
    if nueva:
        auditoria.registrar("Portal", "Comunicado publicado", actor, detalle=f"Referencia {identificador}")
    return espacios.estado_avisos(identificador)[0]


@router.get("/equipos/avisos/{identificador}")
def detalle_comunicado(identificador: UUID, _: str = Depends(administrador)):
    avisos = espacios.estado_avisos(str(identificador))
    if not avisos:
        raise HTTPException(404, "Comunicado no encontrado.")
    return {**avisos[0], "destinatarios": espacios.destinatarios_aviso(str(identificador))}


class ReintentoComunicado(BaseModel):
    model_config = ConfigDict(extra="forbid")
    incluir_inciertos: StrictBool = False


@router.post("/equipos/avisos/{identificador}/reintentar")
def reintentar_comunicado(identificador: UUID, datos: ReintentoComunicado, actor: str = Depends(administrador)):
    detalle_comunicado(identificador, actor)
    if not correo_equipo.disponible():
        raise HTTPException(409, "SMTP de comunicados sin configurar.")
    total = espacios.reintentar_aviso(str(identificador), datos.incluir_inciertos)
    auditoria.registrar("Portal", "Comunicado reenviado a la cola", actor, detalle=f"{identificador} · {total}")
    return {"encolados": total}


@router.get("/equipos/diagnosticos")
def diagnosticos_llamadas(_: str = Depends(administrador)):
    return {"fuente": "Cliente WebRTC · audio recibido y RTT ICE", "filas": llamadas.diagnosticos()}

class IncidenteCambio(BaseModel):
    model_config = ConfigDict(extra="forbid")
    estado: Literal["nuevo", "atencion", "resuelto"]


@router.put("/emergencias/{hilo}/estado")
def actualizar_incidente(hilo: UUID, cambio: IncidenteCambio, actor: str = Depends(administrador)):
    if not emergencias.cambiar_estado(str(hilo), cambio.estado, actor):
        raise HTTPException(404, "Incidente no encontrado.")
    auditoria.registrar("Portal", "Estado de incidente actualizado", actor, detalle=cambio.estado)
    return {"estado": cambio.estado}
