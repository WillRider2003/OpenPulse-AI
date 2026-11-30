#!/usr/bin/env python3
"""
OpenPulse AI - Exportador Prometheus de Metricas del SLA en Tiempo Real (:9105/metrics)
Sondea continuamente los servicios reales de la red Docker (Nextcloud, Collabora,
Keycloak, Caddy HTTPS, Valkey y Asterisk SIP-TLS) y expone las metricas de
disponibilidad, latencia, calidad de voz (MOS/Jitter) y KPIs de colaboracion
para el tablero "OpenPulse AI - SLA" en Grafana OSS.
"""
import http.server
import json
import re
import socket
import ssl
import subprocess
import time
import urllib.request

from telefonia_metricas import leer_canales

PORT = 9105


def comando(*args):
    try:
        return subprocess.check_output(args, stderr=subprocess.DEVNULL, text=True, timeout=2)
    except (OSError, subprocess.SubprocessError):
        return ""


def leer_seguridad():
    salida = comando("fail2ban-client", "status", "asterisk")
    bloqueos = re.search(r"Currently banned:\s*(\d+)", salida)
    valores = {}
    if bloqueos:
        valores["openpulse_security_banned_ips"] = ("gauge", int(bloqueos.group(1)))

    salida = comando("nft", "-j", "list", "table", "inet", "openpulse_security")
    if salida:
        reglas = (elem.get("rule", {}) for elem in json.loads(salida).get("nftables", []))
        paquetes = [expr["counter"]["packets"] for regla in reglas
                    if regla.get("comment", "").startswith("Anti-Flood SIP")
                    for expr in regla.get("expr", []) if "counter" in expr]
        if paquetes:
            valores["openpulse_security_sip_dropped_packets_total"] = ("counter", sum(paquetes))

    salida = comando("asterisk", "-rx", "pjsip show endpoint w1002")
    tos = re.search(r"(?m)^\s*tos_audio\s*:\s*(\d+)", salida)
    if tos:
        valores["openpulse_voice_dscp_configured"] = ("gauge", int(tos.group(1)) >> 2)
    return valores

def probe_http(url: str) -> tuple[int, float]:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    t0 = time.perf_counter()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "OpenPulse-SLA-Exporter/3.0"})
        with urllib.request.urlopen(req, timeout=2.5, context=ctx) as resp:
            resp.read(128)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return 1, ms
    except Exception:
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return 0, ms

def probe_tcp(host: str, port: int) -> tuple[int, float]:
    t0 = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=2.0):
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            return 1, ms
    except Exception:
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return 0, ms

def leer_voz_asterisk():
    """Resume canales con RTP bidireccional y RTT disponible."""
    try:
        out = subprocess.check_output(["asterisk", "-rx", "pjsip show channelstats"],
                                      stderr=subprocess.DEVNULL, text=True, timeout=2)
    except (OSError, subprocess.SubprocessError):
        return None
    canales = [c for c in leer_canales(out) if c.mos is not None]
    if not canales:
        return None
    return {
        "activas": len(canales),
        "mos": min(c.mos for c in canales),
        "jitter": round(max(c.jitter_ms for c in canales), 2),
        "perdida": round(max(c.perdida_pct for c in canales), 2),
        "sla_pct": round(100.0 * sum(c.cumple() for c in canales) / len(canales), 1),
    }


class MetricsHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/metrics":
            self.send_response(404)
            self.end_headers()
            return

        servicios = [
            ("nextcloud",   *probe_http("http://nextcloud:80/status.php")),
            ("collabora",   *probe_http("http://collabora:9980/hosting/discovery")),
            ("keycloak",    *probe_http("http://keycloak:8080/realms/openpulse")),
            ("caddy-https", *probe_tcp("caddy", 8443)),
            ("asterisk",    *probe_tcp("127.0.0.1", 5061)),
            ("valkey",      *probe_tcp("valkey", 6379)),
        ]

        voz = leer_voz_asterisk()
        lines = [
            "# HELP openpulse_service_up Estado operativo del servicio (1 = Activo, 0 = Caido)",
            "# TYPE openpulse_service_up gauge",
        ]
        for name, up, _ in servicios:
            lines.append(f'openpulse_service_up{{servicio="{name}"}} {up}')

        lines += [
            "# HELP openpulse_service_latency_ms Tiempo de respuesta real medido por servicio en ms",
            "# TYPE openpulse_service_latency_ms gauge",
        ]
        for name, _, lat in servicios:
            lines.append(f'openpulse_service_latency_ms{{servicio="{name}"}} {lat}')

        lines += [
            "# HELP openpulse_voice_calls_active Canales de voz con muestra RTCP G.711 válida",
            "# TYPE openpulse_voice_calls_active gauge",
            f"openpulse_voice_calls_active {voz['activas'] if voz else 0}",
        ]
        for metric, (tipo, valor) in leer_seguridad().items():
            lines.extend((f"# TYPE {metric} {tipo}", f"{metric} {valor}"))
        if voz:  # solo hay metricas de voz cuando hay llamadas reales que medir
            lines += [
                "# HELP openpulse_voice_mos_score MOS estimado del peor canal válido (Modelo E, ITU-T G.107)",
                "# TYPE openpulse_voice_mos_score gauge",
                f"openpulse_voice_mos_score {voz['mos']}",
                "# HELP openpulse_voice_jitter_ms Jitter maximo medido por Asterisk en las llamadas activas (ms)",
                "# TYPE openpulse_voice_jitter_ms gauge",
                f'openpulse_voice_jitter_ms{{modo="QoS-EF46"}} {voz["jitter"]}',
                "# HELP openpulse_voice_loss_pct Perdida maxima medida en las llamadas activas (%)",
                "# TYPE openpulse_voice_loss_pct gauge",
                f"openpulse_voice_loss_pct {voz['perdida']}",
                "# HELP openpulse_voice_sla_compliant_ratio Porcentaje de canales medidos que cumplen el SLA de voz",
                "# TYPE openpulse_voice_sla_compliant_ratio gauge",
                f"openpulse_voice_sla_compliant_ratio {voz['sla_pct']}",
            ]

        body = ("\n".join(lines) + "\n").encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return

if __name__ == "__main__":
    server = http.server.ThreadingHTTPServer(("0.0.0.0", PORT), MetricsHandler)
    print(f"[OpenPulse AI] Exportador Prometheus SLA activo en :{PORT}/metrics", flush=True)
    server.serve_forever()
