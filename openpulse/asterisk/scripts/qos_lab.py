#!/usr/bin/env python3
"""
OpenPulse AI - Laboratorio de QoS con medicion REAL (sin valores predefinidos).

Dos roles:
  send  (en el contenedor de Asterisk, cuya interfaz eth0 tiene las colas tc):
        - flujo de voz tipo G.711: 50 paquetes/s de 172 bytes (12 B cabecera RTP + 160 B de audio),
          marcado DSCP EF (46), puerto origen 10050 (rango RTP de Asterisk)
        - trafico de carga UDP de "mejor esfuerzo" (DSCP 0) a la tasa pedida, para congestionar el enlace
  recv  (en un contenedor temporal de la misma red Docker):
        - recibe ambos flujos y CALCULA a partir de los paquetes reales:
          perdida, retardo de un sentido, jitter (RFC 3550), Factor R y MOS (ITU-T G.107)

Los dos contenedores comparten el reloj del mismo kernel (Docker), por lo que el retardo de
un sentido se mide directamente con las marcas de tiempo de envio y recepcion.
"""
import argparse
import json
import math
import socket
import statistics
import struct
import threading
import time

PUERTO_VOZ = 5004
PUERTO_CARGA = 5005
PPS_VOZ = 50                 # G.711 con paquetes de 20 ms
TAM_VOZ = 172                # 12 B cabecera RTP + 160 B de muestras
TAM_CARGA = 1400
TOS_EF = 0xB8                # DSCP 46 << 2
CAB = struct.Struct("!IQ")   # numero de secuencia + instante de envio (ns)


# ------------------------------------------------------------------ emisor
def enviar_voz(destino: str, duracion: float, resumen: dict) -> None:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.IPPROTO_IP, socket.IP_TOS, TOS_EF)
    try:
        s.bind(("0.0.0.0", 10050))
    except OSError:
        pass  # si el puerto esta ocupado, el DSCP EF sigue marcado por el socket
    relleno = b"\xd5" * (TAM_VOZ - CAB.size)
    total = int(duracion * PPS_VOZ)
    t0 = time.perf_counter()
    for i in range(total):
        objetivo = t0 + i / PPS_VOZ
        espera = objetivo - time.perf_counter()
        if espera > 0:
            time.sleep(espera)
        s.sendto(CAB.pack(i, time.time_ns()) + relleno, (destino, PUERTO_VOZ))
    resumen["voz_enviados"] = total


def enviar_carga(destino: str, duracion: float, mbps: float, resumen: dict, rafagas: bool = False) -> None:
    """Carga constante, o en rafagas (300 ms encendida / 200 ms apagada) como una descarga real."""
    if mbps <= 0:
        resumen["carga_enviados"] = 0
        return
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4 * 1024 * 1024)
    datos = b"\x00" * TAM_CARGA
    pps = mbps * 1e6 / 8 / TAM_CARGA
    rafaga = 0.005                      # enviar en rafagas cada 5 ms
    por_rafaga = max(1, round(pps * rafaga))
    enviados = 0
    t0 = time.perf_counter()
    k = 0
    while time.perf_counter() - t0 < duracion:
        encendida = not rafagas or ((time.perf_counter() - t0) % 0.5) < 0.3
        for _ in range(por_rafaga if encendida else 0):
            try:
                s.sendto(datos, (destino, PUERTO_CARGA))
                enviados += 1
            except OSError:
                pass  # la cola local esta llena: el paquete se descarta (es parte de la congestion)
        k += 1
        espera = t0 + k * rafaga - time.perf_counter()
        if espera > 0:
            time.sleep(espera)
    resumen["carga_enviados"] = enviados


def modo_envio(a) -> None:
    resumen = {"destino": a.dst, "duracion_s": a.dur, "carga_mbps": a.carga, "patron": "rafagas" if a.rafagas else "constante"}
    hilos = [threading.Thread(target=enviar_voz, args=(a.dst, a.dur, resumen)),
             threading.Thread(target=enviar_carga, args=(a.dst, a.dur, a.carga, resumen, a.rafagas))]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    print(json.dumps(resumen))


# ------------------------------------------------------------------ receptor
def modelo_e(retardo_ms: float, perdida_pct: float) -> tuple[float, float]:
    """Factor R y MOS segun ITU-T G.107 (simplificado) para G.711 con PLC (Ie=0, Bpl=25,1)."""
    d = retardo_ms
    id_ = 0.024 * d + (0.11 * (d - 177.3) if d > 177.3 else 0.0)
    ie_eff = 95.0 * perdida_pct / (perdida_pct + 25.1) if perdida_pct > 0 else 0.0
    r = max(0.0, min(100.0, 93.2 - id_ - ie_eff))
    mos = 1.0 if r <= 0 else 4.5 if r >= 100 else 1 + 0.035 * r + 7e-6 * r * (r - 60) * (100 - r)
    return round(r, 1), round(mos, 2)


def modo_recepcion(a) -> None:
    voz, carga = [], [0, 0]
    sv = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sv.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
    sv.bind(("0.0.0.0", PUERTO_VOZ))
    sc = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sc.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 8 * 1024 * 1024)
    sc.bind(("0.0.0.0", PUERTO_CARGA))
    fin = time.time() + a.dur

    def recibir_carga():
        sc.settimeout(0.5)
        while time.time() < fin:
            try:
                n = len(sc.recv(65535))
                carga[0] += 1
                carga[1] += n
            except socket.timeout:
                pass

    h = threading.Thread(target=recibir_carga, daemon=True)
    h.start()
    sv.settimeout(0.5)
    while time.time() < fin:
        try:
            p = sv.recv(2048)
        except socket.timeout:
            continue
        llegada = time.time_ns()
        seq, envio = CAB.unpack_from(p)
        voz.append((seq, envio, llegada))
    h.join(timeout=1)

    if not voz:
        print(json.dumps({"error": "no llego ningun paquete de voz"}))
        return
    esperados = a.esperados or (max(v[0] for v in voz) + 1)
    recibidos = len({v[0] for v in voz})
    perdida = max(0.0, 100.0 * (esperados - recibidos) / esperados)
    retardos = [(ll - en) / 1e6 for _, en, ll in voz]
    # Jitter entre llegadas segun RFC 3550 (J = J + (|D| - J) / 16), en orden de llegada
    j = 0.0
    for (_, s1, r1), (_, s2, r2) in zip(voz, voz[1:]):
        dif = abs((r2 - r1) - (s2 - s1)) / 1e6
        j += (dif - j) / 16
    ordenados = sorted(retardos)
    p95 = ordenados[min(len(ordenados) - 1, math.ceil(0.95 * len(ordenados)) - 1)]
    # Retardo boca-oido aproximado: retardo de red p95 + 20 ms de paquetizacion + bufer de jitter (2*J)
    boca_oido = p95 + 20 + 2 * j
    r, mos = modelo_e(boca_oido, perdida)
    print(json.dumps({
        "voz_esperados": esperados,
        "voz_recibidos": recibidos,
        "perdida_pct": round(perdida, 2),
        "retardo_prom_ms": round(statistics.mean(retardos), 2),
        "retardo_p95_ms": round(p95, 2),
        "retardo_max_ms": round(max(retardos), 2),
        "jitter_ms": round(j, 2),
        "retardo_boca_oido_ms": round(boca_oido, 1),
        "factor_r": r,
        "mos": mos,
        "carga_recibida_mbps": round(carga[1] * 8 / a.dur / 1e6, 2),
    }))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="OpenPulse AI - laboratorio de QoS con medicion real")
    sub = ap.add_subparsers(dest="modo", required=True)
    e = sub.add_parser("send")
    e.add_argument("--dst", required=True)
    e.add_argument("--dur", type=float, default=20)
    e.add_argument("--carga", type=float, default=15, help="Mbps de trafico de mejor esfuerzo")
    e.add_argument("--rafagas", action="store_true", help="carga intermitente (300 ms si / 200 ms no)")
    r = sub.add_parser("recv")
    r.add_argument("--dur", type=float, default=24)
    r.add_argument("--esperados", type=int, default=0)
    a = ap.parse_args()
    modo_envio(a) if a.modo == "send" else modo_recepcion(a)
