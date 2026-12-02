"""Canal de texto entre una cuenta del equipo y Administración."""
import os
import sqlite3
from contextlib import closing
from pathlib import Path

EXTENSION = "1099"
NOMBRE = "Administración OpenPulse"
ARCHIVO = Path(os.environ.get("PORTAL_DATA_DIR", "/var/lib/openpulse")) / "emergencias.sqlite3"


class PrivacidadActiva(Exception):
    pass


def _db():
    ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
    os.close(os.open(ARCHIVO, os.O_CREAT | os.O_WRONLY, 0o600))
    db = sqlite3.connect(ARCHIVO, timeout=5)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS privacidad (
            id INTEGER PRIMARY KEY CHECK(id = 1), activa INTEGER NOT NULL
        );
        INSERT OR IGNORE INTO privacidad VALUES (1, 0);
        CREATE TABLE IF NOT EXISTS hilos (
            sub TEXT PRIMARY KEY, usuario TEXT NOT NULL, nombre TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS mensajes (
            id INTEGER PRIMARY KEY, hilo TEXT NOT NULL, administracion INTEGER NOT NULL,
            texto TEXT NOT NULL, fecha INTEGER NOT NULL DEFAULT (unixepoch())
        );
        CREATE INDEX IF NOT EXISTS mensajes_hilo_id ON mensajes(hilo, id);
    """)
    return db


def _privacidad(db):
    return bool(db.execute("SELECT activa FROM privacidad WHERE id = 1").fetchone()[0])


def privacidad():
    with closing(_db()) as db:
        return _privacidad(db)


def configurar(activa):
    with closing(_db()) as db, db:
        db.execute("UPDATE privacidad SET activa = ? WHERE id = 1", (activa,))


def hilos():
    with closing(_db()) as db:
        return [dict(fila) for fila in db.execute("""
            SELECT h.sub AS id, h.nombre, h.usuario, MAX(m.id) AS ultimo
            FROM hilos h JOIN mensajes m ON m.hilo = h.sub
            GROUP BY h.sub ORDER BY ultimo DESC
        """)]


def mensajes(hilo):
    with closing(_db()) as db:
        lista = db.execute("""
            SELECT id, administracion, texto, fecha FROM mensajes
            WHERE hilo = ? ORDER BY id DESC LIMIT 100
        """, (hilo,)).fetchall()
    return [dict(fila) for fila in reversed(lista)]


def enviar(hilo, usuario, texto, administrador):
    with closing(_db()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        if _privacidad(db):
            raise PrivacidadActiva
        if administrador:
            if not db.execute("SELECT 1 FROM hilos WHERE sub = ?", (hilo,)).fetchone():
                return False
        else:
            db.execute("""INSERT INTO hilos VALUES (?, ?, ?)
                ON CONFLICT(sub) DO UPDATE SET usuario=excluded.usuario, nombre=excluded.nombre""",
                (hilo, usuario["usuario"], usuario["nombre"]))
        db.execute("INSERT INTO mensajes(hilo, administracion, texto) VALUES (?, ?, ?)",
                   (hilo, administrador, texto))
    return True
