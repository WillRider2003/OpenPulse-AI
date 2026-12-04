"""Historial privado de las llamadas observadas por el teléfono del portal."""

import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


ARCHIVO = Path(os.environ.get("PORTAL_DATA_DIR", "/var/lib/openpulse")) / "llamadas.sqlite3"


class CalidadWebRTC(BaseModel):
    model_config = ConfigDict(extra="forbid")
    muestras: int = Field(ge=1, le=50000)
    audio_recibido: bool | None = None
    paquetes: int = Field(ge=1, le=100000000)
    jitter_ms: float | None = Field(default=None, ge=0, le=10000)
    perdida_pct: float = Field(ge=0, le=100)
    rtt_ms: float | None = Field(default=None, ge=0, le=60000)


class Llamada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: UUID
    direccion: Literal["entrante", "saliente"]
    resultado: Literal["contestada", "perdida", "sin_conexion"]
    contacto: str = Field(min_length=1, max_length=120)
    duracion: int = Field(ge=0, le=86400)
    calidad: CalidadWebRTC | None = None


def _db():
    ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
    os.close(os.open(ARCHIVO, os.O_CREAT | os.O_WRONLY, 0o600))
    db = sqlite3.connect(ARCHIVO, timeout=5)
    db.execute("""CREATE TABLE IF NOT EXISTS llamadas (
        propietario TEXT NOT NULL, id TEXT NOT NULL, payload TEXT NOT NULL,
        fecha TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
        PRIMARY KEY (propietario, id)
    )""")
    return db


def listar(propietario):
    with closing(_db()) as db:
        rows = db.execute("SELECT fecha, payload FROM llamadas WHERE propietario = ? ORDER BY fecha DESC, id DESC LIMIT 50",
                          (propietario,)).fetchall()
    return [{**json.loads(payload), "fecha": fecha} for fecha, payload in rows]


def paginar(propietario, pagina):
    por_pagina = 5
    with closing(_db()) as db:
        db.execute("BEGIN")
        total = db.execute("SELECT COUNT(*) FROM llamadas WHERE propietario = ?", (propietario,)).fetchone()[0]
        paginas = max(1, (total + por_pagina - 1) // por_pagina)
        pagina = min(pagina, paginas)
        filas = db.execute("""SELECT fecha, payload FROM llamadas WHERE propietario = ?
            ORDER BY fecha DESC, id DESC LIMIT ? OFFSET ?""",
            (propietario, por_pagina, (pagina - 1) * por_pagina)).fetchall()
    return {"pagina": pagina, "paginas": paginas, "total": total,
            "llamadas": [{**json.loads(payload), "fecha": fecha} for fecha, payload in filas]}


def registrar(propietario, llamada):
    with closing(_db()) as db, db:
        db.execute("INSERT OR IGNORE INTO llamadas (propietario, id, payload) VALUES (?, ?, ?)",
                   (propietario, str(llamada.id), llamada.model_dump_json()))
        db.execute("""DELETE FROM llamadas WHERE propietario = ? AND id NOT IN (
            SELECT id FROM llamadas WHERE propietario = ? ORDER BY fecha DESC, id DESC LIMIT 50
        )""", (propietario, propietario))


def diagnosticos():
    with closing(_db()) as db:
        filas = db.execute("""SELECT id, fecha, payload FROM llamadas
            WHERE json_type(payload, '$.calidad')='object'
            ORDER BY fecha DESC LIMIT 40""").fetchall()
    return [{"referencia": id_llamada[:8], "fecha": fecha, **json.loads(payload)["calidad"]}
            for id_llamada, fecha, payload in filas]
