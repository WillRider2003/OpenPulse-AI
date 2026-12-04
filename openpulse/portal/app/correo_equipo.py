"""Remitente opcional de comunicados. Las invitaciones siguen usando Keycloak."""

import asyncio
import logging
import os
import smtplib
import ssl
from email.message import EmailMessage

import espacios

logger = logging.getLogger(__name__)


def disponible():
    return bool(os.environ.get("OPENPULSE_CORREO_HOST") and os.environ.get("OPENPULSE_CORREO_REMITENTE"))


def enviar(titulo, texto, correo):
    if not disponible():
        raise RuntimeError("SMTP de comunicados sin configurar.")
    entorno = os.environ
    mensaje = EmailMessage()
    mensaje["Subject"] = titulo
    mensaje["From"] = entorno["OPENPULSE_CORREO_REMITENTE"]
    mensaje["To"] = correo
    mensaje.set_content(texto)
    with smtplib.SMTP(entorno["OPENPULSE_CORREO_HOST"], int(entorno.get("OPENPULSE_CORREO_PUERTO", "587")),
                      timeout=8) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        if entorno.get("OPENPULSE_CORREO_USUARIO"):
            smtp.login(entorno["OPENPULSE_CORREO_USUARIO"], entorno.get("OPENPULSE_CORREO_CLAVE", ""))
        smtp.send_message(mensaje)


def procesar_uno():
    if not disponible() or not (trabajo := espacios.tomar_correo()):
        return False
    try:
        enviar(trabajo["titulo"], trabajo["mensaje"], trabajo["correo"])
    except smtplib.SMTPResponseException:
        estado = "error"
    except (OSError, smtplib.SMTPException):
        # Si se pierde la conexión después de DATA, Gmail pudo haber aceptado el mensaje.
        estado = "incierto"
    except (ValueError, RuntimeError):
        estado = "error"
    else:
        estado = "aceptado"
    espacios.resultado_email(trabajo, estado)
    return True


async def vigilar_cola():
    while True:
        try:
            procesado = await asyncio.to_thread(procesar_uno)
        except Exception:
            logger.exception("No se pudo consultar la cola de comunicados.")
            procesado = False
        await asyncio.sleep(0.3 if procesado else 3)
