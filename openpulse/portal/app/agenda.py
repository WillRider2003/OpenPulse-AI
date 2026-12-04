"""Calendario privado y avisos persistentes para los participantes."""

import asyncio
import datetime as dt
import logging
import os
import secrets
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path
from zoneinfo import ZoneInfo

import preferencias
import espacios

ARCHIVO = Path(os.environ.get("PORTAL_DATA_DIR", "/var/lib/openpulse")) / "agenda.sqlite3"
LIMA = ZoneInfo("America/Lima")
logger = logging.getLogger(__name__)


@contextmanager
def conexion():
    ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
    os.close(os.open(ARCHIVO, os.O_CREAT | os.O_WRONLY, 0o600))
    with closing(sqlite3.connect(ARCHIVO, timeout=5)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript("""
        CREATE TABLE IF NOT EXISTS reuniones (
            id TEXT PRIMARY KEY, organizador TEXT NOT NULL, titulo TEXT NOT NULL, notas TEXT NOT NULL,
            inicio INTEGER NOT NULL, fin INTEGER NOT NULL CHECK(fin > inicio), chat TEXT, sala TEXT,
            estado TEXT NOT NULL CHECK(estado IN ('preparando','borrador','programada','cancelada')),
            version INTEGER NOT NULL DEFAULT 0, intento TEXT, bloqueo_hasta INTEGER NOT NULL DEFAULT 0,
            modificada INTEGER NOT NULL DEFAULT(unixepoch())
        );
        CREATE INDEX IF NOT EXISTS reuniones_inicio ON reuniones(inicio,fin);
        CREATE INDEX IF NOT EXISTS reuniones_chat ON reuniones(chat,inicio);
        CREATE TABLE IF NOT EXISTS invitados (
            reunion TEXT NOT NULL REFERENCES reuniones(id), sub TEXT NOT NULL,
            nombre TEXT NOT NULL, usuario_talk TEXT NOT NULL,
            respuesta TEXT NOT NULL CHECK(respuesta IN ('pendiente','aceptada','rechazada')),
            PRIMARY KEY(reunion,sub)
        );
        CREATE INDEX IF NOT EXISTS invitados_sub ON invitados(sub,reunion);
        CREATE TABLE IF NOT EXISTS avisos_agenda (
            reunion TEXT NOT NULL REFERENCES reuniones(id), sub TEXT NOT NULL, version INTEGER NOT NULL,
            tipo TEXT NOT NULL, momento INTEGER NOT NULL, vencimiento INTEGER, entregado INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(reunion,sub,version,tipo)
        );
        CREATE INDEX IF NOT EXISTS avisos_agenda_pendientes ON avisos_agenda(entregado,momento);
        """)
        yield db


class Conflicto(ValueError):
    pass


def preparar(identificador, sub, datos, invitados):
    ahora = int(time.time())
    intento = secrets.token_hex(16)
    with conexion() as db, db:
        db.execute("BEGIN IMMEDIATE")
        fila = db.execute("SELECT * FROM reuniones WHERE id=?", (identificador,)).fetchone()
        if fila:
            if fila["organizador"] != sub:
                raise Conflicto("El identificador no está disponible.")
            if fila["estado"] in ("programada", "cancelada"):
                return None, fila["sala"]
            otros = {p[0] for p in db.execute("SELECT sub FROM invitados WHERE reunion=? AND sub<>?", (identificador, sub))}
            if any(fila[k] != v for k, v in datos.items()) or otros != {p["sub"] for p in invitados[1:]}:
                raise Conflicto("La reunión en borrador tiene otros datos. Abre un formulario nuevo para cambiarlos.")
            if fila["bloqueo_hasta"] > ahora:
                raise Conflicto("Ya estamos preparando la sala. Vuelve a intentar en unos segundos.")
        else:
            db.execute("""INSERT INTO reuniones(id,organizador,titulo,notas,inicio,fin,chat,estado)
                VALUES (?,?,?,?,?,?,?,'borrador')""", (identificador, sub, datos["titulo"], datos["notas"],
                                                      datos["inicio"], datos["fin"], datos["chat"]))
            db.executemany("INSERT INTO invitados VALUES (?,?,?,?,?)",
                           [(identificador, p["sub"], p["nombre"], p["usuario_talk"],
                             "aceptada" if p["sub"] == sub else "pendiente") for p in invitados])
        db.execute("UPDATE reuniones SET estado='preparando',intento=?,bloqueo_hasta=? WHERE id=?",
                   (intento, ahora + 180, identificador))
        return intento, fila["sala"] if fila else None


def guardar_sala(identificador, intento, sala):
    with conexion() as db, db:
        if not db.execute("UPDATE reuniones SET sala=?,bloqueo_hasta=unixepoch()+180 WHERE id=? AND intento=? AND estado='preparando'",
                          (sala, identificador, intento)).rowcount:
            raise Conflicto("El intento de preparación ya cambió.")


def liberar(identificador, intento):
    with conexion() as db, db:
        db.execute("""UPDATE reuniones SET estado='borrador', intento=NULL, bloqueo_hasta=0
                      WHERE id=? AND intento=? AND estado='preparando'""", (identificador, intento))


def programar_avisos(db, fila, tipo):
    ahora = int(time.time())
    identificador, version = fila["id"], fila["version"]
    db.execute("DELETE FROM avisos_agenda WHERE reunion=? AND entregado=0", (identificador,))
    subs = [r[0] for r in db.execute("SELECT sub FROM invitados WHERE reunion=?", (identificador,))]
    db.executemany("INSERT INTO avisos_agenda VALUES (?,?,?,?,?,NULL,0)", [
        (identificador, sub, version, tipo, ahora) for sub in subs if sub != fila["organizador"]
    ])
    momento = fila["inicio"] - 600
    if tipo != "cancelada" and momento > ahora:
        db.executemany("INSERT INTO avisos_agenda VALUES (?,?,?,'recordatorio',?,?,0)", [
            (identificador, sub, version, momento, fila["inicio"]) for sub in subs
        ])


def publicar(identificador, intento):
    with conexion() as db, db:
        fila = db.execute("""UPDATE reuniones SET estado='programada',version=1,intento=NULL,bloqueo_hasta=0,
            modificada=unixepoch() WHERE id=? AND intento=? AND estado='preparando' RETURNING *""",
                          (identificador, intento)).fetchone()
        if not fila:
            raise Conflicto("El intento de preparación ya cambió.")
        programar_avisos(db, fila, "invitacion")


def visible(db, identificador, sub):
    return db.execute("""SELECT r.*,i.respuesta FROM reuniones r JOIN invitados i ON i.reunion=r.id
        WHERE r.id=? AND i.sub=? AND r.estado IN ('programada','cancelada')""", (identificador, sub)).fetchone()


def obtener(identificador, sub):
    with conexion() as db:
        fila = visible(db, identificador, sub)
        if not fila:
            return None
        asistentes = db.execute("""SELECT sub,nombre,respuesta FROM invitados WHERE reunion=?
            ORDER BY sub<>?,nombre,sub""", (identificador, fila["organizador"]))
        return {**dict(fila), "asistentes":[dict(p) for p in asistentes]}


def listar(sub, inicio, fin, chat=None):
    with conexion() as db:
        return [dict(f) for f in db.execute("""SELECT r.*,i.respuesta FROM reuniones r
            JOIN invitados i ON i.reunion=r.id WHERE i.sub=? AND r.fin>? AND r.inicio<?
            AND r.estado IN ('programada','cancelada') AND (? IS NULL OR r.chat=?)
            ORDER BY r.inicio,r.id""", (sub, inicio, fin, chat, chat))]


def editar(identificador, sub, version, datos=None):
    with conexion() as db, db:
        db.execute("BEGIN IMMEDIATE")
        fila = visible(db, identificador, sub)
        if not fila:
            raise LookupError
        if fila["organizador"] != sub:
            raise PermissionError
        if fila["version"] != version:
            raise Conflicto("La reunión cambió. Abre nuevamente su ficha.")
        if fila["estado"] == "cancelada" or fila["fin"] <= time.time():
            raise Conflicto("La reunión ya terminó o fue cancelada.")
        if datos is None:
            db.execute("UPDATE reuniones SET estado='cancelada' WHERE id=?", (identificador,))
        else:
            if datos["inicio"] != fila["inicio"] and datos["inicio"] < time.time():
                raise Conflicto("La nueva hora de inicio debe ser futura.")
            if all(fila[k] == v for k, v in datos.items()):
                return
            db.execute("UPDATE reuniones SET titulo=?,notas=?,inicio=?,fin=? WHERE id=?",
                       (datos["titulo"], datos["notas"], datos["inicio"], datos["fin"], identificador))
            if any(fila[k] != datos[k] for k in ("inicio","fin")):
                db.execute("UPDATE invitados SET respuesta='pendiente' WHERE reunion=? AND sub<>?", (identificador, sub))
        fila = db.execute("UPDATE reuniones SET version=version+1,modificada=unixepoch() WHERE id=? RETURNING *",
                          (identificador,)).fetchone()
        programar_avisos(db, fila, "actualizada" if datos is not None else "cancelada")


def responder(identificador, sub, version, respuesta):
    with conexion() as db, db:
        db.execute("BEGIN IMMEDIATE")
        fila = visible(db, identificador, sub)
        if not fila:
            raise LookupError
        if fila["organizador"] == sub:
            raise PermissionError
        if fila["estado"] != "programada" or fila["fin"] <= time.time() or fila["version"] != version:
            raise Conflicto("La reunión cambió o terminó. Actualiza la ficha.")
        db.execute("UPDATE invitados SET respuesta=? WHERE reunion=? AND sub=?", (respuesta, identificador, sub))


def entregar_avisos():
    ahora = int(time.time())
    with conexion() as db, db:
        db.execute("""DELETE FROM avisos_agenda WHERE (entregado=1 AND momento<?) OR
                   (vencimiento IS NOT NULL AND vencimiento<=?)""", (ahora-7*86400, ahora))
        pendientes = [dict(f) for f in db.execute("""SELECT a.reunion,a.sub,a.version,a.tipo,
            r.titulo,r.inicio,i.respuesta FROM avisos_agenda a
            JOIN reuniones r ON r.id=a.reunion AND r.version=a.version
            JOIN invitados i ON i.reunion=a.reunion AND i.sub=a.sub
            WHERE a.entregado=0 AND a.momento<=? ORDER BY a.momento LIMIT 100""", (ahora,))]
    for a in pendientes:
        with conexion() as db, db:
            db.execute("BEGIN IMMEDIATE")
            clave = (a["reunion"],a["sub"],a["version"],a["tipo"])
            actual = db.execute("""SELECT i.respuesta FROM avisos_agenda e JOIN invitados i
                ON i.reunion=e.reunion AND i.sub=e.sub WHERE e.reunion=? AND e.sub=? AND
                e.version=? AND e.tipo=? AND e.entregado=0""", clave).fetchone()
            if not actual:
                continue
            if a["tipo"] != "recordatorio" or actual["respuesta"] != "rechazada":
                fecha = dt.datetime.fromtimestamp(a["inicio"], LIMA).strftime("%d/%m a las %H:%M")
                titulo = {"invitacion":"Invitación a reunión","actualizada":"Reunión actualizada",
                          "cancelada":"Reunión cancelada","recordatorio":"Tu reunión empieza pronto"}[a["tipo"]]
                origen = f"agenda:{a['reunion']}:{a['version']}:{a['tipo']}"
                preferencias.avisar(a["sub"], [(origen, titulo, f"{a['titulo']} · {fecha} (Lima)",
                                                 "calendario", a["reunion"], ahora)])
            db.execute("UPDATE avisos_agenda SET entregado=1 WHERE reunion=? AND sub=? AND version=? AND tipo=?", clave)


async def vigilar():
    while True:
        try:
            await asyncio.to_thread(entregar_avisos)
            await asyncio.to_thread(espacios.entregar_avisos_proyecto)
        except Exception:
            logger.exception("No se pudieron entregar los avisos del calendario.")
        await asyncio.sleep(10)


def _ics_texto(texto):
    return str(texto).replace("\\","\\\\").replace("\r\n","\n").replace("\r","\n").replace(
        "\n","\\n").replace(";","\\;").replace(",","\\,")


def _plegar(linea):
    fragmentos, parte, ancho = [], [], 0
    for caracter in linea:
        bytes_caracter = len(caracter.encode("utf-8"))
        if ancho + bytes_caracter > 75:
            fragmentos.append("".join(parte))
            parte, ancho = [" "], 1
        parte.append(caracter)
        ancho += bytes_caracter
    return "\r\n".join([*fragmentos, "".join(parte)])


def icalendar(evento, url, dominio="openpulse.local"):
    def utc(segundos):
        return dt.datetime.fromtimestamp(segundos, dt.UTC).strftime("%Y%m%dT%H%M%SZ")

    lineas = ["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//OpenPulse AI//Calendario//ES","CALSCALE:GREGORIAN",
              "BEGIN:VEVENT",f"UID:{evento['id']}@{dominio}",f"DTSTAMP:{utc(evento.get('modificada',time.time()))}",
              f"DTSTART:{utc(evento['inicio'])}",f"SEQUENCE:{evento.get('version',0)}",
              f"SUMMARY:{_ics_texto(evento['titulo'])}",f"DESCRIPTION:{_ics_texto(evento.get('notas','') + chr(10) + url)}",
              f"URL:{url}","CLASS:PRIVATE"]
    if evento.get("fin"):
        lineas.append(f"DTEND:{utc(evento['fin'])}")
    lineas += ["END:VEVENT","END:VCALENDAR"]
    return "\r\n".join(_plegar(linea) for linea in lineas) + "\r\n"
