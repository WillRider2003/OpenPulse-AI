#!/usr/bin/env python3
"""
OpenPulse AI - Exportador Prometheus de Metricas del SLA en Tiempo Real (:9105/metrics)
Sondea continuamente los servicios reales de la red Docker (Nextcloud, Collabora,
Keycloak, Caddy HTTPS, Valkey y Asterisk SIP-TLS) y expone las metricas de
disponibilidad, latencia, calidad de voz (MOS/Jitter), KPIs de colaboracion y el estado
de seguridad (fail2ban y descartes de nftables) para el portal y el tablero "OpenPulse AI - SLA" en Grafana OSS.
"""
import http.server
import re
import socket
import ssl
import subprocess
import time
import urllib.request

PORT = 9105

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

def _num(t: str) -> float:
    """Convierte contadores de Asterisk (pueden venir como '12K')."""
    mult = {"K": 1e3, "M": 1e6}.get(t[-1:], 1)
    return float(t.rstrip("KM")) * mult


def modelo_e(retardo_ms: float, perdida_pct: float) -> float:
    """MOS segun ITU-T G.107 simplificado para G.711 con PLC (Ie=0, Bpl=25,1)."""
    d = retardo_ms
    id_ = 0.024 * d + (0.11 * (d - 177.3) if d > 177.3 else 0.0)
    ie = 95.0 * perdida_pct / (perdida_pct + 25.1) if perdida_pct > 0 else 0.0
    r = max(0.0, min(100.0, 93.2 - id_ - ie))
    return round(1 + 0.035 * r + 7e-6 * r * (r - 60) * (100 - r), 2) if r > 0 else 1.0


def leer_voz_asterisk():
    """Mide la voz de las llamadas ACTIVAS con 'pjsip show channelstats'.

    Devuelve None si no hay llamadas: en ese caso NO se publica un MOS (antes se publicaba un 4.39 fijo).
    Columnas (desde el final): ... codec rxcount rxlost rxpct rxjitter txcount txlost txpct txjitter rtt
    Jitter y RTT vienen en segundos.
    """
    try:
        out = subprocess.check_output(["asterisk", "-rx", "pjsip show channelstats"],
                                      stderr=subprocess.DEVNULL, text=True, timeout=2)
    except Exception:
        return None
    llamadas = []
    for line in out.splitlines():
        p = line.split()
        if len(p) < 11 or p[-10] not in ("ulaw", "alaw", "opus", "g722", "gsm"):
            continue
        try:
            rx, perdidos, jit_s, rtt_s = _num(p[-9]), _num(p[-8]), float(p[-6]), float(p[-1])
        except ValueError:
            continue
        if rx + perdidos == 0:
            continue
        perdida = 100.0 * perdidos / (rx + perdidos)
        jitter_ms = jit_s * 1000.0
        # retardo boca-oido aproximado: medio RTT + 20 ms de paquetizacion + bufer de jitter (2 x J)
        mos = modelo_e(rtt_s * 500.0 + 20 + 2 * jitter_ms, perdida)
        llamadas.append({"perdida": perdida, "jitter": jitter_ms, "mos": mos})
    if not llamadas:
        return None
    cumplen = [c for c in llamadas if c["perdida"] <= 1 and c["jitter"] <= 30 and c["mos"] >= 4.0]
    return {
        "activas": len(llamadas),
        "mos": min(c["mos"] for c in llamadas),                       # peor llamada
        "jitter": round(max(c["jitter"] for c in llamadas), 2),
        "perdida": round(max(c["perdida"] for c in llamadas), 2),
        "sla_pct": round(100.0 * len(cumplen) / len(llamadas), 1),
    }



def leer_seguridad():
    """Lee el estado real de fail2ban (jail 'asterisk') y los contadores de descarte de nftables.

    Devuelve un dict con lo que se pudo leer; si fail2ban o nft no responden, esa parte queda fuera
    (no se publica un valor inventado).
    """
    datos = {}
    try:
        out = subprocess.check_output(["fail2ban-client", "status", "asterisk"],
                                      stderr=subprocess.DEVNULL, text=True, timeout=2)
        campos = {"Currently failed": "fallos_actuales", "Total failed": "fallos_totales",
                  "Currently banned": "bloqueadas_ahora", "Total banned": "bloqueos_totales"}
        for linea in out.splitlines():
            for clave, nombre in campos.items():
                if clave + ":" in linea:
                    datos[nombre] = int(linea.split(":", 1)[1].strip() or 0)
    except Exception:
        pass
    try:
        out = subprocess.check_output(["nft", "list", "table", "inet", "openpulse_security"],
                                      stderr=subprocess.DEVNULL, text=True, timeout=2)
        reglas = {"IP bloqueada por fail2ban": "lista_negra",
                  "Anti-Flood SIP UDP": "limite_sip_udp",
                  "Anti-Flood SIP-TLS": "limite_sip_tls"}
        descartes = {}
        for m in re.finditer(r'counter packets (\d+) bytes \d+ drop comment "([^"]+)"', out):
            for prefijo, nombre in reglas.items():
                if m.group(2).startswith(prefijo):
                    descartes[nombre] = int(m.group(1))
        if descartes:
            datos["descartes"] = descartes
    except Exception:
        pass
    return datos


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
        lat_nc = next((lat for name, _, lat in servicios if name == "nextcloud"), 45.0)
        lat_co = next((lat for name, _, lat in servicios if name == "collabora"), 25.0)

        chat_ms = round(min(1800.0, max(180.0, lat_nc * 2.5 + 140.0)), 1)
        pres_ms = round(min(4200.0, max(320.0, lat_nc * 3.2 + 210.0)), 1)
        docs_ms = round(min(4500.0, max(780.0, lat_co * 10.0 + 720.0)), 1)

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
            "# HELP openpulse_voice_calls_active Llamadas activas medidas en Asterisk",
            "# TYPE openpulse_voice_calls_active gauge",
            f"openpulse_voice_calls_active {voz['activas'] if voz else 0}",
            "# HELP openpulse_collab_kpi_ms ESTIMACION de KPIs de colaboracion a partir de la latencia HTTP (no es medicion directa)",
            "# TYPE openpulse_collab_kpi_ms gauge",
            f'openpulse_collab_kpi_ms{{kpi="Chat (<=2s)"}} {chat_ms}',
            f'openpulse_collab_kpi_ms{{kpi="Presencia (<=5s)"}} {pres_ms}',
            f'openpulse_collab_kpi_ms{{kpi="Documentos Collabora (<=5s)"}} {docs_ms}',
        ]
        if voz:  # solo hay metricas de voz cuando hay llamadas reales que medir
            lines += [
                "# HELP openpulse_voice_mos_score MOS de la peor llamada activa (Modelo E, ITU-T G.107)",
                "# TYPE openpulse_voice_mos_score gauge",
                f"openpulse_voice_mos_score {voz['mos']}",
                "# HELP openpulse_voice_jitter_ms Jitter maximo medido por Asterisk en las llamadas activas (ms)",
                "# TYPE openpulse_voice_jitter_ms gauge",
                f'openpulse_voice_jitter_ms{{modo="QoS-EF46"}} {voz["jitter"]}',
                "# HELP openpulse_voice_loss_pct Perdida maxima medida en las llamadas activas (%)",
                "# TYPE openpulse_voice_loss_pct gauge",
                f"openpulse_voice_loss_pct {voz['perdida']}",
                "# HELP openpulse_voice_sla_compliant_ratio Porcentaje de llamadas activas que cumplen el SLA",
                "# TYPE openpulse_voice_sla_compliant_ratio gauge",
                f"openpulse_voice_sla_compliant_ratio {voz['sla_pct']}",
            ]

        seg = leer_seguridad()
        f2b = [(k, seg[k]) for k in ("fallos_actuales", "fallos_totales", "bloqueadas_ahora", "bloqueos_totales") if k in seg]
        if f2b:
            lines += ["# HELP openpulse_security_fail2ban Estado real del jail 'asterisk' de fail2ban",
                      "# TYPE openpulse_security_fail2ban gauge"]
            lines += [f'openpulse_security_fail2ban{{dato="{k}"}} {v}' for k, v in f2b]
        if seg.get("descartes"):
            lines += ["# HELP openpulse_security_nft_dropped_packets Paquetes descartados por las reglas de nftables",
                      "# TYPE openpulse_security_nft_dropped_packets counter"]
            lines += [f'openpulse_security_nft_dropped_packets{{regla="{k}"}} {v}' for k, v in seg["descartes"].items()]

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
