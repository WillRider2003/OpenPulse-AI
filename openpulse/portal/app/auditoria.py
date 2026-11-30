"""Auditoría estructurada del portal con retención de seis meses calendario."""

import calendar
import csv
import datetime as dt
import io
import os
import sqlite3
from contextlib import closing
from pathlib import Path

ARCHIVO = Path(os.environ.get("PORTAL_DATA_DIR", "/var/lib/openpulse")) / "auditoria.sqlite3"
CATEGORIAS = ("Acceso", "Usuarios", "Configuración", "IA", "Servicios", "Portal")


def limite(hoy: dt.date) -> dt.date:
    anio, mes = divmod(hoy.year * 12 + hoy.month - 7, 12)
    dia = min(hoy.day, calendar.monthrange(anio, mes + 1)[1])
    return dt.date(anio, mes + 1, dia)


def _instante(fecha):
    return int(dt.datetime.combine(fecha, dt.time.min, dt.UTC).timestamp())


def _db(*, mismo_hilo=True):
    ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
    os.close(os.open(ARCHIVO, os.O_CREAT | os.O_WRONLY, 0o600))
    db = sqlite3.connect(ARCHIVO, timeout=8, check_same_thread=mismo_hilo)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS eventos (
        id INTEGER PRIMARY KEY, instante INTEGER NOT NULL, categoria TEXT NOT NULL,
        evento TEXT NOT NULL, actor TEXT NOT NULL, resultado TEXT NOT NULL,
        detalle TEXT NOT NULL, referencia TEXT UNIQUE
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS eventos_fecha ON eventos(instante DESC, id DESC)")
    return db


def purgar():
    ahora = dt.datetime.now(dt.UTC)
    with closing(_db()) as db, db:
        db.execute("DELETE FROM eventos WHERE instante < ?", (_instante(limite(ahora.date())),))


def registrar(categoria, evento, actor="", resultado="correcto", detalle="", *, instante=None, referencia=None):
    if instante is None:
        instante = int(dt.datetime.now(dt.UTC).timestamp())
    with closing(_db()) as db, db:
        db.execute("""INSERT INTO eventos (instante, categoria, evento, actor, resultado, detalle, referencia)
            VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(referencia) DO NOTHING""",
            (instante, categoria, evento, str(actor)[:100], resultado, str(detalle)[:300], referencia))


def _consulta(desde, hasta, categoria, buscar):
    sql = "SELECT instante, categoria, evento, actor, resultado, detalle FROM eventos WHERE instante >= ? AND instante < ?"
    parametros = [_instante(desde), _instante(hasta + dt.timedelta(days=1))]
    if categoria:
        sql += " AND categoria = ?"
        parametros.append(categoria)
    if buscar:
        sql += " AND instr(lower(actor || ' ' || evento || ' ' || detalle), lower(?)) > 0"
        parametros.append(buscar)
    return sql, parametros


def _fila(fila):
    return {"fecha": dt.datetime.fromtimestamp(fila["instante"], dt.UTC).isoformat(),
            **{campo: fila[campo] for campo in ("categoria", "evento", "actor", "resultado", "detalle")}}


def listar(desde, hasta, categoria, buscar, pagina):
    sql, params = _consulta(desde, hasta, categoria, buscar)
    with closing(_db()) as db:
        total = db.execute("SELECT COUNT(*) FROM (" + sql + ")", params).fetchone()[0]
        cursor = db.execute(sql + " ORDER BY instante DESC, id DESC LIMIT 30 OFFSET ?", [*params, 30 * (pagina - 1)])
        return {"total": total, "filas": [_fila(fila) for fila in cursor]}


def _celda(texto):
    sin_espacios = texto.lstrip()
    return "'" + texto if sin_espacios.startswith(("=", "+", "-", "@")) or texto.startswith(("\t", "\r", "\n")) else texto


def exportar(desde, hasta, categoria, buscar):
    sql, params = _consulta(desde, hasta, categoria, buscar)
    campos = ("fecha", "categoria", "evento", "actor", "resultado", "detalle")
    buffer = io.StringIO()
    salida = csv.writer(buffer)
    salida.writerow(campos)
    yield "\ufeff" + buffer.getvalue()
    # StreamingResponse may continue this sequential iterator on a different worker thread.
    with closing(_db(mismo_hilo=False)) as db:
        cursor = db.execute(sql + " ORDER BY instante DESC, id DESC", params)
        for fila in cursor:
            buffer.seek(0)
            buffer.truncate()
            item = _fila(fila)
            salida.writerow([_celda(item[campo]) for campo in campos])
            yield buffer.getvalue()
