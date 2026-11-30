"""Lectura de series acotadas y métricas vigentes desde el Prometheus interno."""

import asyncio
import math
import os
import time

import httpx


URL = os.environ.get("PROMETHEUS_INTERNAL_URL", "http://prometheus:9090").rstrip("/")
SERIES = {
    "disponibilidad": "100 * avg(openpulse_service_up)",
    "latencia": "avg(openpulse_service_latency_ms and on(servicio) (openpulse_service_up == 1))",
}
MEDIDAS = {
    "jitter": "max(openpulse_voice_jitter_ms)",
    "perdida": "max(openpulse_voice_loss_pct)",
    "mos": "min(openpulse_voice_mos_score)",
    "llamadas": "min(openpulse_voice_sla_compliant_ratio)",
    "bloqueos": "max(openpulse_security_banned_ips)",
    "descartes": "max(openpulse_security_sip_dropped_packets_total)",
    "marcado": "max(openpulse_voice_dscp_configured)",
}


def _punto(par):
    timestamp, value = map(float, par)
    if math.isfinite(timestamp) and math.isfinite(value):
        return [timestamp, round(value, 3)]
    return None


async def leer():
    fin = int(time.time())
    async with httpx.AsyncClient(timeout=3, trust_env=False) as cliente:
        async def consultar(expresion, serie):
            params = {"query": expresion}
            if serie:
                params.update(start=fin - 1800, end=fin, step=60)
            endpoint = "query_range" if serie else "query"
            respuesta = await cliente.get(f"{URL}/api/v1/{endpoint}", params=params)
            respuesta.raise_for_status()
            datos = respuesta.json()
            if datos["status"] != "success":
                raise ValueError("Consulta inválida de Prometheus")
            resultado = datos["data"]["result"]
            if serie:
                return [p for par in (resultado[0]["values"] if resultado else []) if (p := _punto(par))]
            punto = _punto(resultado[0]["value"]) if resultado else None
            return punto[1] if punto else None

        grupos = await asyncio.gather(
            *[consultar(q, True) for q in SERIES.values()],
            *[consultar(q, False) for q in MEDIDAS.values()],
        )
    return {"series": dict(zip(SERIES, grupos)), "medidas": dict(zip(MEDIDAS, grupos[len(SERIES):]))}
