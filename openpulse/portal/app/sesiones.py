"""Sesiones revocables y política de acceso en el volumen del portal."""

import json
import os
import secrets
import sqlite3
import threading
import time
from contextlib import closing
from pathlib import Path

DURACION = 8 * 3600
VENTANA_PRESENCIA = 60
ARCHIVO = Path(os.environ.get("PORTAL_DATA_DIR", "/var/lib/openpulse")) / "sesiones.sqlite3"
_esquemas = set()
_candado = threading.Lock()


class SesionOcupada(Exception):
    pass


class CuentaSuspendida(Exception):
    pass


def _db():
    ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
    os.close(os.open(ARCHIVO, os.O_CREAT | os.O_WRONLY, 0o600))
    db = sqlite3.connect(ARCHIVO, timeout=5)
    if ARCHIVO not in _esquemas:
        with _candado:
            with db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("""CREATE TABLE IF NOT EXISTS sesiones (
                    id TEXT PRIMARY KEY, vence INTEGER NOT NULL, datos TEXT NOT NULL,
                    inicio INTEGER, navegador TEXT
                )""")
                columnas = {fila[1] for fila in db.execute("PRAGMA table_info(sesiones)")}
                if "inicio" not in columnas:
                    db.execute("ALTER TABLE sesiones ADD COLUMN inicio INTEGER")
                    db.execute("UPDATE sesiones SET inicio = vence - ?", (DURACION,))
                if "navegador" not in columnas:
                    db.execute("ALTER TABLE sesiones ADD COLUMN navegador TEXT")
                if "visto" not in columnas:
                    db.execute("ALTER TABLE sesiones ADD COLUMN visto INTEGER NOT NULL DEFAULT 0")
                if "llamada" not in columnas:
                    db.execute("ALTER TABLE sesiones ADD COLUMN llamada INTEGER NOT NULL DEFAULT 0")
                db.execute("CREATE UNIQUE INDEX IF NOT EXISTS sesiones_navegador ON sesiones(navegador)")
                db.execute("CREATE TABLE IF NOT EXISTS suspendidos (sub TEXT PRIMARY KEY)")
                db.execute("""CREATE TABLE IF NOT EXISTS politica (
                    id INTEGER PRIMARY KEY CHECK(id = 1), minutos INTEGER NOT NULL,
                    ia_local INTEGER NOT NULL, ia_externa INTEGER NOT NULL
                )""")
                db.execute("INSERT OR IGNORE INTO politica VALUES (1, ?, 1, 1)", (DURACION // 60,))
            _esquemas.add(ARCHIVO)
    return db


def politica():
    with closing(_db()) as db:
        minutos, local, externa = db.execute(
            "SELECT minutos, ia_local, ia_externa FROM politica WHERE id = 1"
        ).fetchone()
    return {"minutos": minutos, "ia_local": bool(local), "ia_externa": bool(externa)}


def configurar(minutos, ia_local, ia_externa):
    with closing(_db()) as db, db:
        db.execute("UPDATE politica SET minutos = ?, ia_local = ?, ia_externa = ? WHERE id = 1",
                   (minutos, ia_local, ia_externa))
        db.execute("UPDATE sesiones SET vence = MIN(vence, inicio + ?)", (minutos * 60,))
        db.execute("DELETE FROM sesiones WHERE vence <= ?", (int(time.time()),))


def suspendida(sub):
    with closing(_db()) as db:
        return bool(db.execute("SELECT 1 FROM suspendidos WHERE sub=?", (sub,)).fetchone())


def suspender(sub, suspendida):
    with closing(_db()) as db, db:
        if suspendida:
            db.execute("INSERT OR IGNORE INTO suspendidos VALUES (?)", (sub,))
            db.execute("DELETE FROM sesiones WHERE json_extract(datos, '$.usuario.sub') = ?", (sub,))
        else:
            db.execute("DELETE FROM suspendidos WHERE sub = ?", (sub,))


def _tokens(respuesta):
    """Solo lo necesario para hablar con Talk en nombre de la persona."""
    return {
        "access_token": respuesta.get("access_token", ""),
        "refresh_token": respuesta.get("refresh_token", ""),
        "vence": int(time.time()) + int(respuesta.get("expires_in") or 60),
    }


def crear(usuario, id_token, anterior=None, tokens=None, navegador=None):
    identificador = secrets.token_urlsafe(32)
    ahora = int(time.time())
    datos = json.dumps({"usuario": usuario, "id_token": id_token, "csrf": secrets.token_urlsafe(32),
                        "tokens": _tokens(tokens or {})})
    with closing(_db()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM suspendidos WHERE sub = ?", (usuario.get("sub"),)).fetchone():
            raise CuentaSuspendida
        db.execute("DELETE FROM sesiones WHERE vence <= ?", (ahora,))
        if db.execute("SELECT 1 FROM sesiones WHERE id = ? OR navegador = ?", (anterior, navegador)).fetchone():
            raise SesionOcupada
        minutos = db.execute("SELECT minutos FROM politica WHERE id = 1").fetchone()[0]
        db.execute("INSERT INTO sesiones (id, vence, datos, inicio, navegador, visto) VALUES (?, ?, ?, ?, ?, ?)",
                   (identificador, ahora + minutos * 60, datos, ahora, navegador, ahora))
    return identificador


def activas():
    with closing(_db()) as db:
        return db.execute("SELECT COUNT(*) FROM sesiones WHERE vence > ?", (int(time.time()),)).fetchone()[0]


def activas_por_usuario():
    with closing(_db()) as db:
        return dict(db.execute("""SELECT json_extract(datos, '$.usuario.sub'), COUNT(*)
            FROM sesiones WHERE vence > ? GROUP BY 1""", (int(time.time()),)))


def latido(identificador, llamada):
    ahora = int(time.time())
    with closing(_db()) as db, db:
        db.execute("UPDATE sesiones SET visto = ?, llamada = ? WHERE id = ? AND vence > ?",
                   (ahora, llamada, identificador, ahora))


def presencia():
    ahora = int(time.time())
    with closing(_db()) as db:
        return {usuario: bool(llamada) for usuario, llamada in db.execute("""SELECT
            json_extract(datos, '$.usuario.usuario'), MAX(llamada) FROM sesiones
            WHERE vence > ? AND visto > ? GROUP BY json_extract(datos, '$.usuario.usuario')
        """, (ahora, ahora - VENTANA_PRESENCIA)) if usuario}


def leer(identificador):
    if not identificador:
        return None
    with closing(_db()) as db:
        fila = db.execute("SELECT datos, vence FROM sesiones WHERE id = ? AND vence > ?",
                          (identificador, int(time.time()))).fetchone()
    return {**json.loads(fila[0]), "vence": fila[1]} if fila else None


def guardar_tokens(identificador, respuesta):
    nuevos = _tokens(respuesta)
    with closing(_db()) as db, db:
        fila = db.execute("SELECT datos FROM sesiones WHERE id = ? AND vence > ?",
                          (identificador, int(time.time()))).fetchone()
        if not fila:
            return nuevos
        datos = json.loads(fila[0])
        datos["tokens"] = nuevos
        if respuesta.get("id_token"):
            datos["id_token"] = respuesta["id_token"]
        db.execute("UPDATE sesiones SET datos = ? WHERE id = ?", (json.dumps(datos), identificador))
    return nuevos


def actualizar_nombre(sub, nombre, apellido):
    with closing(_db()) as db, db:
        db.execute("""UPDATE sesiones SET datos = json_set(datos, '$.usuario.nombre', ?,
            '$.usuario.nombres', ?, '$.usuario.apellidos', ?)
            WHERE json_extract(datos, '$.usuario.sub') = ?""",
            (f"{nombre} {apellido}", nombre, apellido, sub))


def revocar_usuario(sub):
    with closing(_db()) as db, db:
        filas = db.execute("DELETE FROM sesiones WHERE json_extract(datos, '$.usuario.sub') = ?", (sub,))
        return filas.rowcount


def revocar(identificador):
    if identificador:
        with closing(_db()) as db, db:
            db.execute("DELETE FROM sesiones WHERE id = ?", (identificador,))
