#!/usr/bin/env python3
"""Servicio local de transcripción y traducción de audio con faster-whisper."""
import http.server
import json
import os
import socket
import subprocess
import tempfile
import threading
import time
import wave
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from faster_whisper import WhisperModel

MODEL_NAME = os.environ.get("WHISPER_MODEL", "base")
BEAM_SIZE = int(os.environ.get("WHISPER_BEAM_SIZE", "3"))
CPU_THREADS = int(os.environ.get("WHISPER_THREADS", "2"))
MAX_BYTES = int(os.environ.get("MAX_AUDIO_MB", "40")) * 1024 * 1024
MAX_SECONDS = int(os.environ.get("MAX_AUDIO_MIN", "20")) * 60
CHUNK_SIZE = 64 * 1024
TAREAS = {"transcribe", "translate"}
turno = threading.BoundedSemaphore(1)


def fmt_ts(sec: float) -> str:
    s = int(max(0, sec))
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def procesar_audio(ruta: Path, tarea: str) -> dict:
    normalizado = ruta.with_name("audio.wav")
    # Acota el audio decodificado incluso si el archivo comprimido es pequeño.
    subprocess.run(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-threads", "1", "-i", str(ruta),
         "-map", "0:a:0", "-t", str(MAX_SECONDS + 1), "-ac", "1", "-ar", "16000",
         "-c:a", "pcm_s16le", str(normalizado)],
        check=True, timeout=45, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    with wave.open(str(normalizado), "rb") as datos:
        if datos.getnframes() > MAX_SECONDS * datos.getframerate():
            raise ValueError(f"El audio supera los {MAX_SECONDS // 60} minutos. Divídelo en partes.")
    segmentos, info = model.transcribe(
        str(normalizado), task=tarea, beam_size=BEAM_SIZE, temperature=0.0,
        vad_filter=True, vad_parameters={"min_silence_duration_ms": 500},
        condition_on_previous_text=False,
    )
    resultado = []
    for seg in segmentos:
        texto = seg.text.strip()
        if texto and not (seg.no_speech_prob > 0.6 and seg.avg_logprob < -1.0):
            resultado.append({"start": fmt_ts(seg.start), "end": fmt_ts(seg.end), "text": texto})
    return {
        "model": MODEL_NAME,
        "task": tarea,
        "language": info.language,
        "output_language": "en" if tarea == "translate" else info.language,
        "language_probability": round(float(info.language_probability) * 100.0, 1),
        "duration_sec": round(float(info.duration), 2),
        "text": " ".join(seg["text"] for seg in resultado),
        "segments": resultado,
    }


class WhisperHandler(http.server.BaseHTTPRequestHandler):
    def responder(self, status: int, data: dict):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != "/health":
            self.send_error(404)
            return
        self.responder(200, {
            "status": "ok", "model": MODEL_NAME, "beam_size": BEAM_SIZE,
            "threads": CPU_THREADS, "vad": True, "license": "MIT",
        })

    def do_POST(self):
        url = urlsplit(self.path)
        if url.path != "/transcribe":
            self.send_error(404)
            return
        tarea = parse_qs(url.query).get("task", ["transcribe"])[0]
        if tarea not in TAREAS:
            self.responder(422, {"error": "La tarea debe ser transcribe o translate."})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = 0
        if not 0 < length <= MAX_BYTES:
            self.responder(413, {"error": f"El audio debe pesar entre 1 byte y {MAX_BYTES // 1048576} MB."})
            return
        if not turno.acquire(blocking=False):
            self.responder(429, {"error": "Whisper está procesando otro audio. Inténtalo cuando termine."})
            return
        try:
            self.connection.settimeout(30)
            inicio = time.perf_counter()
            with tempfile.TemporaryDirectory() as directorio:
                ruta = Path(directorio) / "original"
                with ruta.open("wb") as archivo:
                    restante = length
                    while restante:
                        bloque = self.rfile.read(min(restante, CHUNK_SIZE))
                        if not bloque:
                            raise ValueError("El audio llegó incompleto.")
                        archivo.write(bloque)
                        restante -= len(bloque)
                datos = procesar_audio(ruta, tarea)
            datos["elapsed_sec"] = round(time.perf_counter() - inicio, 2)
            estado = 200
        except ValueError as error:
            estado, datos = 422, {"error": str(error)}
        except (subprocess.SubprocessError, wave.Error):
            estado, datos = 422, {"error": "No se pudo leer el audio. Revisa el formato o prueba con un fragmento más corto."}
        except socket.timeout:
            estado, datos = 408, {"error": "Se agotó el tiempo al recibir el audio."}
        except Exception:
            estado, datos = 500, {"error": "Whisper no pudo procesar el audio."}
        finally:
            turno.release()
        self.responder(estado, datos)

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    print(f"[Whisper] Cargando {MODEL_NAME} (CPU int8, {CPU_THREADS} hilos)", flush=True)
    model = WhisperModel(MODEL_NAME, device="cpu", compute_type="int8", cpu_threads=CPU_THREADS, num_workers=1)
    print(f"[Whisper] Modelo {MODEL_NAME} listo en :9000", flush=True)
    http.server.ThreadingHTTPServer(("0.0.0.0", 9000), WhisperHandler).serve_forever()
