#!/usr/bin/env python3
"""Verificación de telefonía, medición RTCP y captura de señalización."""
import argparse
import csv
from dataclasses import asdict, fields
from datetime import datetime
from pathlib import Path
import re
import subprocess
import sys
import time

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "asterisk" / "scripts"))
from telefonia_metricas import Canal, leer_canales


def compose(proyecto):
    return ["docker", "compose", "-p", proyecto, "exec", "-T", "asterisk"]


def ast(proyecto, consulta):
    proceso = subprocess.run(
        [*compose(proyecto), "asterisk", "-rx", consulta],
        cwd=RAIZ, capture_output=True, text=True, timeout=8, check=True,
    )
    if re.search(r"No such command|Unable to connect", proceso.stdout + proceso.stderr, re.I):
        raise RuntimeError(f"Asterisk no pudo ejecutar {consulta}")
    return proceso.stdout


def estado(proyecto):
    modulos = ast(proyecto, "module show like chan_sip.so")
    print(modulos)
    if re.search(r"(?m)^\s*chan_sip\.so\b", modulos):
        raise RuntimeError("chan_sip sigue cargado")
    voz = ast(proyecto, "module show like app_voicemail.so")
    if not re.search(r"(?m)^\s*app_voicemail\.so\b.*\bRunning\b", voz):
        raise RuntimeError("El módulo app_voicemail no está operativo")
    print(voz)
    for aplicacion in ("VoiceMail", "VoiceMailMain"):
        salida = ast(proyecto, f"core show application {aplicacion}")
        if "not registered" in salida or "Synopsis" not in salida:
            raise RuntimeError(f"Asterisk no registró {aplicacion}")
    contactos = ast(proyecto, "pjsip show contacts")
    print(contactos)
    for ext in ("600", "610", "620"):
        salida = ast(proyecto, f"dialplan show {ext}@internos")
        if not re.search(rf"['\x22]?{ext}['\x22]?\s*=>", salida):
            raise RuntimeError(f"Falta {ext}@internos")
        print(salida)
    print("Confirma en la tabla los contactos de los Linphone del laboratorio.")


def destino(proyecto):
    marca = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    ruta = RAIZ / "resultados" / "telefonia-privado" / f"{marca}-{proyecto}"
    ruta.mkdir(parents=True)
    return ruta


def medir(proyecto, endpoint, llamadas, segundos):
    ruta = destino(proyecto)
    prefijo = endpoint + "-"
    vistos = set()
    filas = []
    with (ruta / "channelstats.txt").open("x", encoding="utf-8") as crudo:
        for numero in range(1, llamadas + 1):
            input(f"[{numero}/{llamadas}] Cuelga llamadas previas de {endpoint}. Pulsa Enter al estar listo. ")
            previo = ast(proyecto, "pjsip show channelstats")
            if any(re.search(rf"\b{re.escape(prefijo)}[\da-f]+\b", l, re.I) for l in previo.splitlines()):
                raise RuntimeError(f"Hay un canal previo de {endpoint}; cuélgalo antes de medir.")
            print(f"Marca 600 desde {endpoint}. Habla y mantén el eco activo durante {segundos} s.", flush=True)
            fin = time.monotonic() + segundos
            ultimo = {}
            while time.monotonic() < fin:
                raw = ast(proyecto, "pjsip show channelstats")
                crudo.write(f"\n[{numero}] {datetime.now().astimezone().isoformat(timespec='seconds')}\n{raw}")
                for canal in leer_canales(raw):
                    if canal.id.startswith(prefijo) and canal.id not in vistos:
                        ultimo[canal.id] = canal
                time.sleep(1)
            fila = {"llamada": numero, "estado": "sin_muestra"}
            if len(ultimo) == 1:
                canal = next(iter(ultimo.values()))
                vistos.add(canal.id)
                fila.update(asdict(canal), perdida_pct=canal.perdida_pct,
                            mos=canal.mos, cumple_sla=canal.cumple() if canal.mos is not None else None,
                            estado="medida" if canal.mos is not None else "codec_sin_modelo")
            elif ultimo:
                vistos.update(ultimo)
                fila["estado"] = "varios_canales"
            filas.append(fila)
            print(f"  {fila['estado']}", flush=True)
    columnas = ["llamada", "estado", *[f.name for f in fields(Canal)], "perdida_pct", "mos", "cumple_sla"]
    with (ruta / "llamadas.csv").open("x", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=columnas)
        escritor.writeheader()
        escritor.writerows(filas)
    mos = [f for f in filas if f["estado"] == "medida"]
    print(f"Evidencia privada: {ruta}")
    print(f"Cobertura: {len(mos)}/{llamadas} llamadas con MOS estimable")
    if mos:
        cumplen = sum(f["cumple_sla"] for f in mos)
        media = sum(f["mos"] for f in mos) / len(mos)
        print(f"MOS estimado medio: {media:.2f}. Cumplen umbrales de voz: {cumplen}/{len(mos)} medibles.")
    return 0 if len(mos) == llamadas else 2


def capturar(proyecto, segundos, protocolo):
    ruta = destino(proyecto)
    filtro = {"udp": ("udp", "5060"), "tls": ("tcp", "5061")}
    transporte, puerto = filtro[protocolo]
    archivo = ruta / f"sip-{protocolo}.pcap"
    print(f"Ahora llama desde Linphone por {protocolo.upper()} en la LAN de pruebas ({segundos} s).", flush=True)
    with archivo.open("xb") as destino_pcap:
        proc = subprocess.run(
            [*compose(proyecto), "timeout", "-s", "INT", str(segundos),
             "tcpdump", "-p", "-i", "any", "-s", "0", "-U", "-w", "-", transporte, "port", puerto],
            cwd=RAIZ, stdout=destino_pcap, stderr=subprocess.PIPE, timeout=segundos + 12,
        )
    if proc.returncode not in (0, 124) or archivo.stat().st_size <= 24:
        raise RuntimeError(f"Captura sin evidencia válida. Revisa transporte y llamada: {archivo}")
    print(f"Captura privada: {archivo}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, help="Nombre exacto del proyecto Docker Compose")
    sub = parser.add_subparsers(dest="accion", required=True)
    sub.add_parser("estado")
    media = sub.add_parser("medir")
    media.add_argument("--endpoint", required=True, choices=[f"{web}{i}" for web in ("", "w") for i in range(1001, 1006)])
    media.add_argument("--llamadas", type=int, default=1, choices=range(1, 101), metavar="1..100")
    media.add_argument("--segundos", type=int, default=35, choices=range(15, 181), metavar="15..180")
    captura = sub.add_parser("capturar")
    captura.add_argument("--protocolo", required=True, choices=("udp", "tls"))
    captura.add_argument("--segundos", type=int, default=30, choices=range(10, 181), metavar="10..180")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", args.project):
        parser.error("Proyecto Compose inválido")
    try:
        if args.accion == "estado":
            estado(args.project)
        elif args.accion == "capturar":
            capturar(args.project, args.segundos, args.protocolo)
        else:
            return medir(args.project, args.endpoint, args.llamadas, args.segundos)
    except (RuntimeError, OSError, EOFError, subprocess.SubprocessError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
