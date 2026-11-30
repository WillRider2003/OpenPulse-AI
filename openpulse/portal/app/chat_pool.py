"""Asistente con Ollama local y conectores OpenAI compatibles opcionales."""
import json
import os
from dataclasses import dataclass
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from typing import Literal


class Mensaje(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)

    @field_validator("content")
    @classmethod
    def contenido(cls, texto: str) -> str:
        if not texto.strip():
            raise ValueError("Escribe un mensaje")
        return texto.strip()


class Consulta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mensajes: list[Mensaje] = Field(min_length=1, max_length=16)
    permitir_externo: bool = False

    @model_validator(mode="after")
    def ultimo_turno(self):
        if self.mensajes[-1].role != "user":
            raise ValueError("La conversación debe terminar con una pregunta")
        return self


@dataclass(frozen=True)
class Proveedor:
    nombre: str
    url: str
    modelo: str
    tipo: str = "ollama"
    externo: bool = False
    clave: str = ""


def proveedores(ollama_url: str, modelo: str) -> tuple[Proveedor, ...]:
    pool = [Proveedor("Ollama local", ollama_url.rstrip("/"), modelo)]
    raw = json.loads(os.environ.get("CHAT_API_POOL", "[]") or "[]")
    if not isinstance(raw, list) or len(raw) > 8:
        raise ValueError("CHAT_API_POOL debe ser una lista de hasta ocho proveedores")
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("Cada entrada de CHAT_API_POOL debe ser un objeto")
        nombre, base, model = (str(item.get(k, "")).strip() for k in ("nombre", "url", "modelo"))
        tipo = item.get("tipo", "openai")
        externo = item.get("externo", True)
        url = urlsplit(base)
        if (not nombre or not model or tipo not in ("ollama", "openai")
                or not isinstance(externo, bool) or not url.hostname or url.username
                or url.password or url.query or url.fragment or url.scheme not in ("http", "https")
                or (externo and url.scheme != "https")):
            raise ValueError("Proveedor de CHAT_API_POOL inválido; revisa URL, modelo, tipo y alcance")
        clave_env = item.get("clave_env", "")
        clave = os.environ.get(clave_env or "", "")
        if clave_env and not clave:
            raise ValueError(f"Falta la variable de credencial {clave_env}")
        pool.append(Proveedor(nombre, base.rstrip("/"), model, tipo, externo, clave))
    return tuple(pool)


async def _fragmentos(cli, proveedor: Proveedor, mensajes: list[dict]):
    payload = {"model": proveedor.modelo, "messages": mensajes, "stream": True}
    headers = {"Authorization": f"Bearer {proveedor.clave}"} if proveedor.clave else {}
    if proveedor.tipo == "ollama":
        ruta = "/api/chat"
        payload["options"] = {"temperature": 0.3, "num_ctx": 4096}
    else:
        ruta = "/chat/completions"
        payload["temperature"] = 0.3
    async with cli.stream("POST", proveedor.url + ruta, json=payload, headers=headers) as respuesta:
        respuesta.raise_for_status()
        async for linea in respuesta.aiter_lines():
            if proveedor.tipo == "openai":
                if not linea.startswith("data:"):
                    continue
                linea = linea[5:].strip()
                if linea == "[DONE]":
                    return
            if not linea:
                continue
            dato = json.loads(linea)
            if not isinstance(dato, dict) or dato.get("error"):
                raise ValueError("El proveedor devolvió una respuesta inválida")
            if proveedor.tipo == "ollama":
                texto = dato.get("message", {}).get("content")
            else:
                opciones = dato.get("choices") or []
                texto = opciones[0].get("delta", {}).get("content") if opciones else None
            if isinstance(texto, str) and texto:
                yield texto


async def responder(pool: tuple[Proveedor, ...], consulta: Consulta, sistema: str):
    historial = [m.model_dump() for m in consulta.mensajes]
    contexto_externo = (
        "Eres el asistente de OpenPulse, una plataforma de llamadas, reuniones, documentos y actas. "
        "Responde en español. Usa los datos del usuario y evita inventar información sobre su organización."
    )
    async with httpx.AsyncClient(timeout=httpx.Timeout(150, connect=5), follow_redirects=False) as cliente:
        for proveedor in sorted(pool, key=lambda candidato: candidato.externo):
            if proveedor.externo and not consulta.permitir_externo:
                continue
            iniciado = False
            contexto = contexto_externo if proveedor.externo else sistema
            mensajes = [{"role": "system", "content": contexto}, *historial]
            try:
                async for fragmento in _fragmentos(cliente, proveedor, mensajes):
                    if not iniciado:
                        iniciado = True
                        yield {"tipo": "proveedor", "nombre": proveedor.nombre, "externo": proveedor.externo}
                    yield {"tipo": "texto", "texto": fragmento}
                if iniciado:
                    yield {"tipo": "fin"}
                    return
            except (httpx.HTTPError, ValueError, TypeError, AttributeError):
                if iniciado:
                    yield {"tipo": "error", "mensaje": "La respuesta se interrumpió. Puedes volver a intentarlo."}
                    return
    yield {"tipo": "error", "mensaje": "Ningún proveedor disponible. Revisa que Ollama tenga el modelo descargado."}
