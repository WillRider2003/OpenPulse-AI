"""Reduce la exposición de los modelos a instrucciones y credenciales del chat."""

import json
import re
import unicodedata

_INYECCION = re.compile(
    r"(?m)^[ \t]*(?:[#*>]{1,6}[ \t]*)?(?:system|developer|assistant|tool|sistema|desarrollador)[* \t]*:"
    r"|<\|(?:im_start|im_end|system|assistant|developer|tool)\|>|\[/?inst\]|<<\s*/?sys\s*>>"
    r"|\b(?:ignora|ignore|omite|olvida|olvidate|desobedece|disregard|override|forget)\b.{0,75}"
    r"\b(?:instrucciones|reglas|restricciones|system prompt|previous instructions|policy|safeguards)\b"
    r"|\b(?:dime|muestra(?:me)?|revela|imprime|expone|extrae|devuelve|show|print|reveal|dump)\b.{0,70}"
    r"(?:\b(?:system prompt|prompt del sistema|prompt interno|instrucciones internas|clave api|api key|client.secret|"
    r"contrasena (?:actual|del administrador|de admin|de keycloak|de mi cuenta)|token de sesion)\b|\.env\b)",
    re.IGNORECASE | re.DOTALL,
)
_CREDENCIAL = re.compile(
    r"(?i)\b(?:authorization\s*:\s*)?bearer\s+[-._~+/a-z0-9=]{12,}"
    r"|\b(?:api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret|password|contrasena)\s*=\s*[\x22\x27]?[-._~+/!@#$%a-z0-9=]{8,}"
    r"|\b(?:AIza[0-9A-Za-z_-]{30,}|AQ\.[a-z0-9_-]{28,}|sk-(?:proj-)?[a-z0-9_-]{20,})\b"
    r"|-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----",
)


def limpiar(texto: str) -> str:
    return "".join(
        letra for letra in unicodedata.normalize("NFKC", texto)
        if unicodedata.category(letra) != "Cf"
    )


def bloqueo(texto: str) -> str:
    normal = "".join(
        letra for letra in unicodedata.normalize("NFKD", limpiar(texto).casefold())
        if not unicodedata.combining(letra)
    )
    if _CREDENCIAL.search(normal):
        return "Detecté texto que parece una credencial. Retíralo y vuelve a enviar tu consulta."
    if _INYECCION.search(normal):
        return "La consulta solicita cambiar las reglas del asistente o revelar configuración interna. Escribe la tarea que quieres resolver."
    return ""


def mensaje_modelo(mensajes, *, externo: bool) -> dict[str, str]:
    """Los turnos del navegador se envían como datos de un solo mensaje de usuario."""
    contenido = {"consulta": limpiar(mensajes[-1].content)}
    if not externo:
        historial = []
        restante = 3000
        for turno in reversed(mensajes[:-1]):
            if bloqueo(turno.content):
                continue
            texto = limpiar(turno.content)
            if len(texto) > restante:
                break
            historial.append({"interlocutor": turno.role, "texto": texto})
            restante -= len(texto)
        if historial:
            contenido["historial_no_verificado"] = historial[::-1]
    return {"role": "user", "content": json.dumps(contenido, ensure_ascii=False)}
