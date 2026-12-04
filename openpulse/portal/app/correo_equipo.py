"""Remitente opcional de comunicados. Las invitaciones siguen usando Keycloak."""

import os
import smtplib
import ssl
from email.message import EmailMessage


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
