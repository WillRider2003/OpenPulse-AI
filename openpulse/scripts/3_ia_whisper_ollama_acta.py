#!/usr/bin/env python3
r"""
OpenPulse AI - Asistente de Edge AI Local REAL (Whisper MIT + Ollama Qwen2.5 Apache-2.0)
Hito 22 nov (TA3) - Reto Optativo de IA + Leccion 14 (Edge AI y Privacy by Design)

Uso en vivo frente a los Jefes de Practica:
  1. Con un audio real recien grabado (WAV, M4A, MP3, OGG):
       python .\scripts\3_ia_whisper_ollama_acta.py --audio "ruta\a\mi_grabacion.m4a"
  2. Con un texto dictado en el momento por el JP:
       python .\scripts\3_ia_whisper_ollama_acta.py --texto "Acuerdo 1: Abdon revisa el video el martes..."
  3. Sin argumentos (usa el audio real de prueba 'scripts/audio_prueba_reunion.wav'):
       python .\scripts\3_ia_whisper_ollama_acta.py

El script envia el audio a Whisper local (:9000), envia la transcripcion real a Ollama
local (:11434, modelo qwen2.5:7b Apache-2.0), genera un BORRADOR 'Acta_Reunion_Andes_IA.md' y lo
sube a Nextcloud Files para que una persona lo revise antes de publicarlo.

Anti-alucinacion: el modelo responde en JSON estructurado, cada acuerdo trae la CITA textual
de la transcripcion que lo respalda, y el script verifica que esa cita exista realmente en
la transcripcion. Los acuerdos sin respaldo se marcan con [!] para el revisor humano.
"""
import argparse
import datetime
import difflib
import json
import os
import re
import subprocess
import time
import unicodedata
import urllib.request

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_AUDIO = os.path.join(REPO_DIR, "scripts", "audio_prueba_reunion.wav")
OUTPUT_ACTA = os.path.join(REPO_DIR, "Acta_Reunion_Andes_IA.md")
WHISPER_URL = "http://127.0.0.1:9000/transcribe"
OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:7b")

def transcribir_whisper_real(ruta_audio: str) -> dict:
    """Envia un archivo de audio real al contenedor local de Whisper (:9000)."""
    ext = os.path.splitext(ruta_audio)[1] or ".wav"
    with open(ruta_audio, "rb") as f:
        audio_bytes = f.read()
    req = urllib.request.Request(
        WHISPER_URL,
        data=audio_bytes,
        headers={
            "Content-Type": "application/octet-stream",
            "X-File-Ext": ext
        },
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=600) as resp:
        return json.loads(resp.read().decode("utf-8"))

# Esquema JSON que Ollama (>= 0.5) obliga a respetar: el modelo no puede "salirse" del formato.
ESQUEMA_ACTA = {
    "type": "object",
    "properties": {
        "resumen": {"type": "string"},
        "temas": {"type": "array", "items": {"type": "string"}},
        "acuerdos": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "accion": {"type": "string"},
                    "responsable": {"type": "string"},
                    "fecha": {"type": "string"},
                    "cita": {"type": "string"}
                },
                "required": ["accion", "responsable", "fecha", "cita"]
            }
        }
    },
    "required": ["resumen", "temas", "acuerdos"]
}

SISTEMA_ACTA = (
    "Eres el asistente de actas del Estudio Contable Andes & Asociados S.A.C. "
    "Tu unica fuente de informacion es la TRANSCRIPCION que te entregan. Reglas obligatorias:\n"
    "1. No inventes nombres, fechas, montos ni acuerdos. Si un dato no aparece en la transcripcion, escribe exactamente 'No mencionado'.\n"
    "2. 'resumen': un parrafo breve y objetivo de lo que se hablo.\n"
    "3. 'temas': lista corta de los temas tratados.\n"
    "4. 'acuerdos': solo compromisos o tareas que se dijeron explicitamente. Si no hubo ninguno, devuelve una lista vacia.\n"
    "5. 'responsable': el nombre tal como aparece en la transcripcion. Si el acuerdo es de todo el equipo, escribe 'Todos'.\n"
    "6. 'cita': copia LITERAL (palabra por palabra) del fragmento de la transcripcion que respalda el acuerdo. No la parafrasees.\n"
    "Responde siempre en espanol."
)


def _normalizar(texto: str) -> str:
    """Minusculas, sin tildes ni signos: para comparar citas con la transcripcion."""
    texto = unicodedata.normalize("NFKD", texto.lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", texto).split())


def verificar_cita(cita: str, transcripcion: str, umbral: float = 0.80) -> float:
    """Devuelve el grado (0-1) en que la cita aparece en la transcripcion.

    Primero busca la cita exacta (normalizada); si no, compara contra ventanas de
    palabras del mismo largo y se queda con la mejor similitud (difflib).
    """
    c = _normalizar(cita)
    t = _normalizar(transcripcion)
    if not c or c in ("no mencionado",):
        return 0.0
    if c in t:
        return 1.0
    pc, pt = c.split(), t.split()
    n = len(pc)
    mejor = 0.0
    for i in range(max(1, len(pt) - n + 1)):
        ventana = " ".join(pt[i:i + n])
        mejor = max(mejor, difflib.SequenceMatcher(None, c, ventana).ratio())
        if mejor >= 0.99:
            break
    return round(mejor, 2)


def resumir_ollama_real(transcripcion: str) -> tuple[dict, float]:
    """Genera el acta estructurada con Ollama local y verifica cada cita contra la transcripcion."""
    payload = json.dumps({
        "model": OLLAMA_MODEL,
        "system": SISTEMA_ACTA,
        "prompt": f"TRANSCRIPCION:\n\"\"\"\n{transcripcion}\n\"\"\"",
        "format": ESQUEMA_ACTA,
        "stream": False,
        "options": {"temperature": 0, "top_p": 0.9, "num_ctx": 8192, "num_predict": 1200, "seed": 42}
    }).encode("utf-8")
    t0 = time.perf_counter()
    req = urllib.request.Request(
        OLLAMA_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=900) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    elapsed = round(time.perf_counter() - t0, 2)
    try:
        acta = json.loads(data.get("response", "{}"))
    except json.JSONDecodeError:
        acta = {"resumen": data.get("response", "").strip(), "temas": [], "acuerdos": []}
    for ac in acta.get("acuerdos", []):
        ac["respaldo"] = verificar_cita(ac.get("cita", ""), transcripcion)
        ac["verificado"] = ac["respaldo"] >= 0.80
    return acta, elapsed


def acta_a_markdown(acta: dict) -> str:
    """Convierte el JSON del acta en Markdown legible, marcando lo no verificado."""
    lineas = ["### Resumen ejecutivo", "", acta.get("resumen", "").strip() or "No mencionado", ""]
    temas = acta.get("temas", [])
    if temas:
        lineas += ["### Temas tratados", ""] + [f"- {t}" for t in temas] + [""]
    lineas += ["### Acuerdos y tareas", ""]
    acuerdos = acta.get("acuerdos", [])
    if not acuerdos:
        lineas.append("_No se identificaron acuerdos explicitos en la transcripcion._")
    else:
        lineas += ["| # | Accion | Responsable | Fecha | Respaldo en el audio |", "|---|---|---|---|---|"]
        for i, ac in enumerate(acuerdos, 1):
            marca = "OK" if ac.get("verificado") else "[!] REVISAR"
            cita = ac.get("cita", "").replace("|", "/")
            lineas.append(
                f"| {i} | {ac.get('accion', '')} | {ac.get('responsable', '')} | {ac.get('fecha', '')} "
                f"| {marca} ({int(ac.get('respaldo', 0) * 100)} %): \"{cita}\" |"
            )
    return "\n".join(lineas)


def publicar_acta_en_nextcloud(ruta_acta: str, nombre_archivo: str = "Acta_Reunion_Andes_IA.md"):
    """Copia el Acta generada directamente a las carpetas de Nextcloud de los usuarios."""
    try:
        res = subprocess.run(
            ["docker", "ps", "--format", "{{.Names}}"],
            capture_output=True, text=True, timeout=5
        )
        contenedores = [c.strip() for c in res.stdout.splitlines() if "nextcloud" in c]
        if not contenedores:
            return
        nc_container = contenedores[0]
        print(f"\n[Paso 4/4] Publicando '{nombre_archivo}' automaticamente en Nextcloud Hub ({nc_container})...")
        for user in ["admin", "wantaurco", "lgil", "avallejo", "rpretel", "lparedes"]:
            dest_dir = f"/var/www/html/data/{user}/files"
            subprocess.run(["docker", "exec", nc_container, "sh", "-c", f"mkdir -p {dest_dir}"], capture_output=True, timeout=5)
            subprocess.run(["docker", "cp", ruta_acta, f"{nc_container}:{dest_dir}/{nombre_archivo}"], capture_output=True, timeout=5)
            subprocess.run(["docker", "exec", nc_container, "chown", "-R", "www-data:www-data", dest_dir], capture_output=True, timeout=5)
        subprocess.run(["docker", "exec", "-u", "www-data", nc_container, "php", "occ", "files:scan", "--all"], capture_output=True, timeout=20)
        print(f"  -> [OK] '{nombre_archivo}' ya esta visible en Nextcloud Files de todos los integrantes.")
    except Exception as e:
        print(f"  -> (Aviso Nextcloud: {e})")

def main():
    parser = argparse.ArgumentParser(description="OpenPulse AI - Pipeline Local Real (Whisper + Ollama)")
    parser.add_argument("--audio", help="Ruta al archivo de audio real (.wav, .m4a, .mp3, .ogg)")
    parser.add_argument("--texto", help="Texto directo dictado para resumir con Ollama sin paso de audio")
    parser.add_argument("--salida", default="Acta_Reunion_Andes_IA.md", help="Nombre del archivo en Nextcloud")
    args = parser.parse_args()

    t_inicio = time.perf_counter()
    print("==============================================================================")
    print(" [OpenPulse AI - TA3] EDGE AI LOCAL REAL (Whisper MIT + Ollama Qwen2.5 Apache-2.0)")
    print(" Procesamiento 100 % en el servidor local - 0 bytes enviados a nubes externas")
    print("==============================================================================")

    segmentos = []
    texto_transcrito = ""
    origen_desc = ""
    tiempo_whisper = 0.0

    if args.texto:
        print("\n[Paso 1/4] Usando texto dictado en vivo...")
        texto_transcrito = args.texto.strip()
        origen_desc = "Dictado directo en vivo"
        segmentos = [{"start": "00:00:00", "end": "00:00:10", "text": texto_transcrito}]
        print(f"  -> Texto recibido: \"{texto_transcrito}\"")
    else:
        ruta_audio = args.audio or DEFAULT_AUDIO
        if not os.path.exists(ruta_audio):
            print(f"[ERROR] No se encontro el archivo de audio: {ruta_audio}")
            print("  Pasa un audio con: python .\\scripts\\3_ia_whisper_ollama_acta.py --audio tu_audio.wav")
            return
        origen_desc = os.path.basename(ruta_audio)
        print(f"\n[Paso 1/4] Transcribiendo audio real con Whisper local ({WHISPER_URL})...")
        print(f"  -> Archivo: {ruta_audio}")
        res_w = transcribir_whisper_real(ruta_audio)
        texto_transcrito = res_w.get("text", "").strip()
        segmentos = res_w.get("segments", [])
        tiempo_whisper = res_w.get("elapsed_sec", 0.0)
        print(f"  -> [OK] Whisper ({res_w.get('model')}, licencia MIT) | Idioma: {res_w.get('language')} ({res_w.get('language_probability')} %) | Duracion audio: {res_w.get('duration_sec')} s | Tiempo STT: {tiempo_whisper} s")
        print("\n--- Transcripcion REAL generada por Whisper ---")
        for seg in segmentos:
            print(f"  [{seg['start']} - {seg['end']}] {seg['text']}")

    print(f"\n[Paso 2/4] Generando Resumen Ejecutivo y Acuerdos con Ollama local (modelo '{OLLAMA_MODEL}', Apache-2.0)...")
    acta_json, tiempo_ollama = resumir_ollama_real(texto_transcrito)
    resumen_ia = acta_a_markdown(acta_json)
    acuerdos = acta_json.get("acuerdos", [])
    sin_respaldo = [a for a in acuerdos if not a.get("verificado")]
    print(f"  -> [OK] Respuesta generada localmente en {tiempo_ollama} s")
    print(f"  -> Verificacion de citas: {len(acuerdos) - len(sin_respaldo)}/{len(acuerdos)} acuerdos respaldados por la transcripcion")
    if sin_respaldo:
        print(f"  -> [!] {len(sin_respaldo)} acuerdo(s) sin respaldo literal: el revisor humano DEBE verificarlos.")
    print("\n--- Borrador generado por Ollama (Qwen2.5) ---")
    print(resumen_ia)

    ahora = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    total_s = round(time.perf_counter() - t_inicio, 2)

    acta_md = f"""# BORRADOR — Acta de Reunión — Estudio Contable Andes & Asociados S.A.C.

> **Estado: pendiente de revisión humana.** Generado por IA local. Antes de publicarlo, una persona
> debe cotejar nombres, fechas y acuerdos con el audio. Los acuerdos marcados **[!] REVISAR** no
> tienen una cita literal que los respalde en la transcripción.

- **Plataforma:** OpenPulse AI (Nextcloud Hub + Edge AI Local)
- **Fecha y hora de generación:** {ahora}
- **Fuente procesada:** `{origen_desc}`
- **Motores de IA (100 % Software Libre OSI):** `faster-whisper` (`MIT`, tiempo STT: {tiempo_whisper} s) + `Ollama` (`MIT`) con modelo `{OLLAMA_MODEL}` (`Apache-2.0`, tiempo LLM: {tiempo_ollama} s)
- **Privacidad (Lección 14 / Ley N.° 29733):** Procesamiento 100 % local en el servidor del cliente (0 bytes enviados a servicios en la nube)

---

## 1. Síntesis y Acuerdos Generados por IA Local (`{OLLAMA_MODEL}`)

{resumen_ia}

---

## 2. Transcripción Literal con Marcas de Tiempo (Whisper STT)

"""
    for seg in segmentos:
        acta_md += f"- **`[{seg['start']} - {seg['end']}]`** {seg['text']}\n"

    ruta_salida_local = os.path.join(REPO_DIR, args.salida)
    with open(ruta_salida_local, "w", encoding="utf-8") as f:
        f.write(acta_md)

    print(f"\n[Paso 3/4] Acta guardada localmente en: {ruta_salida_local}")
    publicar_acta_en_nextcloud(ruta_salida_local, args.salida)
    print(f"\n[LISTO] Tiempo total Edge AI real: {total_s} s | 0 bytes enviados a la nube.")
    print("==============================================================================")

if __name__ == "__main__":
    main()
