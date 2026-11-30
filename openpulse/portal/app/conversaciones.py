"""Historial privado del asistente en el volumen persistente del portal."""
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from chat_pool import Mensaje

ARCHIVO = Path(os.environ.get("PORTAL_DATA_DIR", "/var/lib/openpulse")) / "asistente.sqlite3"


class Conversacion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    titulo: str = Field(min_length=1, max_length=100)
    fijada: bool = False
    mensajes: list[Mensaje] = Field(default_factory=list, max_length=32)
    proveedor: str = Field(default="", max_length=100)
    relacionadas: list[str] = Field(default_factory=list, max_length=3)

    @field_validator("titulo")
    @classmethod
    def validar_titulo(cls, titulo):
        if not titulo.strip():
            raise ValueError("Escribe un título")
        return titulo.strip()

    @field_validator("relacionadas")
    @classmethod
    def validar_preguntas(cls, preguntas):
        if any(not 1 <= len(pregunta.strip()) <= 180 for pregunta in preguntas):
            raise ValueError("Cada pregunta relacionada admite hasta 180 caracteres.")
        return preguntas


def _db():
    ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(ARCHIVO, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS conversacion (
        propietario TEXT NOT NULL,
        id TEXT NOT NULL,
        datos TEXT NOT NULL,
        updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (propietario, id))""")
    return db


def listar(propietario: str):
    with closing(_db()) as db:
        filas = db.execute(
            "SELECT id, datos, updated FROM conversacion WHERE propietario=? ORDER BY updated DESC, id",
            (propietario,),
        ).fetchall()
    return [{**json.loads(fila["datos"]), "id": fila["id"], "actualizada": fila["updated"]} for fila in filas]


def guardar(propietario: str, id_conversacion: UUID, conversacion: Conversacion):
    with closing(_db()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        actual = db.execute(
            "SELECT 1 FROM conversacion WHERE propietario=? AND id=?", (propietario, str(id_conversacion))
        ).fetchone()
        if not actual and db.execute(
            "SELECT COUNT(*) FROM conversacion WHERE propietario=?", (propietario,)
        ).fetchone()[0] >= 50:
            raise OverflowError("Alcanzaste el límite de 50 conversaciones")
        db.execute(
            """INSERT INTO conversacion (propietario,id,datos) VALUES (?,?,?)
               ON CONFLICT(propietario,id) DO UPDATE SET datos=excluded.datos,updated=CURRENT_TIMESTAMP""",
            (propietario, str(id_conversacion), conversacion.model_dump_json()),
        )


def eliminar(propietario: str, id_conversacion: UUID):
    with closing(_db()) as db, db:
        db.execute("DELETE FROM conversacion WHERE propietario=? AND id=?", (propietario, str(id_conversacion)))
