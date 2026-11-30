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


def crear(usuario, id_token, anterior=None):
    identificador = secrets.token_urlsafe(32)
    ahora = int(time.time())
    datos = json.dumps({"usuario": usuario, "id_token": id_token, "csrf": secrets.token_urlsafe(32)})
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


def revocar(identificador):
    if identificador:
        with closing(_db()) as db, db:
            db.execute("DELETE FROM sesiones WHERE id = ?", (identificador,))
