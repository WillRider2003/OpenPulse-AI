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
    "voz_activa": "max(openpulse_voice_calls_active)",
    "exportador": 'min(up{job="openpulse-sla-exporter"})',
    "disponibilidad": "100 * min(avg_over_time(openpulse_service_up[30d]))",
    "latencia": "max(openpulse_service_latency_ms and on(servicio) (openpulse_service_up == 1))",
}
# Consultas instantaneas agrupadas por una etiqueta (detalle por servicio y de seguridad)
POR_ETIQUETA = {
    "disponibilidad_servicio": ("100 * avg_over_time(openpulse_service_up[24h])", "servicio"),
    "muestras_servicio": ("count_over_time(openpulse_service_up[24h])", "servicio"),
    "muestras_mes": ("count_over_time(openpulse_service_up[30d])", "servicio"),
    "fail2ban": ("openpulse_security_fail2ban", "dato"),
    "descartes_regla": ("openpulse_security_nft_dropped_packets", "regla"),
}
SCRAPE_EXPORTADOR_S = 10  # intervalo del job openpulse-sla-exporter en prometheus.yml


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

        async def por_etiqueta(expresion, etiqueta, serie=False):
            params = {"query": expresion}
            if serie:
                params.update(start=fin - 1800, end=fin, step=60)
            respuesta = await cliente.get(f"{URL}/api/v1/{'query_range' if serie else 'query'}", params=params)
            respuesta.raise_for_status()
            datos = respuesta.json()
            if datos["status"] != "success":
                raise ValueError("Consulta inválida de Prometheus")
            salida = {}
            for r in datos["data"]["result"]:
                nombre = r.get("metric", {}).get(etiqueta)
                if not nombre:
                    continue
                if serie:
                    salida[nombre] = [p for par in r.get("values", []) if (p := _punto(par))]
                elif (p := _punto(r["value"])):
                    salida[nombre] = p[1]
            return salida

        grupos = await asyncio.gather(
            *[consultar(q, True) for q in SERIES.values()],
            *[consultar(q, False) for q in MEDIDAS.values()],
            *[por_etiqueta(q, e) for q, e in POR_ETIQUETA.values()],
            por_etiqueta("openpulse_service_latency_ms and on(servicio) (openpulse_service_up == 1)", "servicio", serie=True),
        )
    n_series, n_medidas = len(SERIES), len(MEDIDAS)
    detalle = dict(zip(POR_ETIQUETA, grupos[n_series + n_medidas:-1]))
    medidas = dict(zip(MEDIDAS, grupos[n_series:n_series + n_medidas]))
    cobertura = min(100, 100 * min(detalle["muestras_mes"].values(), default=0) * SCRAPE_EXPORTADOR_S / (30 * 86400))
    if cobertura < 99.5:
        medidas["disponibilidad"] = None
    if medidas["exportador"] != 1 or not medidas["voz_activa"]:
        for clave in ("jitter", "perdida", "mos", "llamadas"):
            medidas[clave] = None
    return {
        "series": dict(zip(SERIES, grupos)),
        "medidas": medidas,
        "cobertura_30d_pct": round(cobertura, 2),
        "servicios": {"disponibilidad": detalle["disponibilidad_servicio"], "latencia": grupos[-1]},
        "ventana_horas": round(min(detalle["muestras_servicio"].values(), default=0) * SCRAPE_EXPORTADOR_S / 3600, 1),
        "seguridad": {"fail2ban": detalle["fail2ban"], "descartes": detalle["descartes_regla"]},
    }
