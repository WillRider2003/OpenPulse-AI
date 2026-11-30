"""Sesiones revocables del portal en el volumen persistente."""

import json
import os
import secrets
import sqlite3
import time
from contextlib import closing
from pathlib import Path


DURACION = 8 * 3600
ARCHIVO = Path(os.environ.get("PORTAL_DATA_DIR", "/var/lib/openpulse")) / "sesiones.sqlite3"


def _db():
    ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
    os.close(os.open(ARCHIVO, os.O_CREAT | os.O_WRONLY, 0o600))
    db = sqlite3.connect(ARCHIVO, timeout=5)
    db.execute("""CREATE TABLE IF NOT EXISTS sesiones (
        id TEXT PRIMARY KEY, vence INTEGER NOT NULL, datos TEXT NOT NULL
    )""")
    return db


def _tokens(respuesta):
    """Solo lo necesario para hablar con Talk en nombre de la persona (se renueva con refresh_token)."""
    return {
        "access_token": respuesta.get("access_token", ""),
        "refresh_token": respuesta.get("refresh_token", ""),
        "vence": int(time.time()) + int(respuesta.get("expires_in") or 60),
    }


def crear(usuario, id_token, anterior=None, tokens=None):
    identificador = secrets.token_urlsafe(32)
    ahora = int(time.time())
    datos = json.dumps({"usuario": usuario, "id_token": id_token, "csrf": secrets.token_urlsafe(32),
                        "tokens": _tokens(tokens or {})})
    with closing(_db()) as db, db:
        db.execute("DELETE FROM sesiones WHERE vence <= ? OR id = ?", (ahora, anterior))
        db.execute("INSERT INTO sesiones VALUES (?, ?, ?)", (identificador, ahora + DURACION, datos))
    return identificador


def leer(identificador):
    if not identificador:
        return None
    with closing(_db()) as db:
        fila = db.execute("SELECT datos FROM sesiones WHERE id = ? AND vence > ?",
                          (identificador, int(time.time()))).fetchone()
    return json.loads(fila[0]) if fila else None


def guardar_tokens(identificador, respuesta):
    nuevos = _tokens(respuesta)
    with closing(_db()) as db, db:
        fila = db.execute("SELECT datos FROM sesiones WHERE id = ?", (identificador,)).fetchone()
        if not fila:
            return nuevos
        datos = json.loads(fila[0])
        datos["tokens"] = nuevos
        if respuesta.get("id_token"):
            datos["id_token"] = respuesta["id_token"]
        db.execute("UPDATE sesiones SET datos = ? WHERE id = ?", (json.dumps(datos), identificador))
    return nuevos


def revocar(identificador):
    if identificador:
        with closing(_db()) as db, db:
            db.execute("DELETE FROM sesiones WHERE id = ?", (identificador,))
