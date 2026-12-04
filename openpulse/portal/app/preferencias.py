"""Fotos y notificaciones privadas del portal."""
import io
import os
import sqlite3
import warnings
from contextlib import closing
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

BASE = Path(os.environ.get("PORTAL_DATA_DIR", "/var/lib/openpulse"))
ARCHIVO = BASE / "preferencias.sqlite3"
MAX_FOTO = 5 * 1024 * 1024
MAX_PIXELES = 16_000_000
TIPOS_AVISO = {"talk": "mensajes", "video": "videollamadas", "sip": "llamadas", "agenda": "reuniones"}
AVISOS_PREDETERMINADOS = dict.fromkeys(("mensajes", "videollamadas", "llamadas"), True)


def _db():
    BASE.mkdir(parents=True, exist_ok=True)
    os.close(os.open(ARCHIVO, os.O_CREAT | os.O_WRONLY, 0o600))
    db = sqlite3.connect(ARCHIVO, timeout=5)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS fotos (sub TEXT PRIMARY KEY, imagen BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS nombres (usuario TEXT PRIMARY KEY, nombre TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS notificaciones (
            id INTEGER PRIMARY KEY, sub TEXT NOT NULL, origen TEXT NOT NULL, titulo TEXT NOT NULL,
            detalle TEXT NOT NULL, seccion TEXT NOT NULL, sala TEXT, fecha INTEGER NOT NULL,
            leida INTEGER NOT NULL DEFAULT 0, UNIQUE (sub, origen)
        );
        CREATE INDEX IF NOT EXISTS notificaciones_sub ON notificaciones (sub, fecha DESC, id DESC);
        CREATE TABLE IF NOT EXISTS preferencias_bandeja (
            sub TEXT PRIMARY KEY, mensajes INTEGER NOT NULL,
            videollamadas INTEGER NOT NULL, llamadas INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS invitaciones (
            sub TEXT PRIMARY KEY, usuario TEXT NOT NULL, nombre TEXT NOT NULL, enviada INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS invitaciones_activadas (sub TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS invitacion_envios (
            id INTEGER PRIMARY KEY, sub TEXT NOT NULL, fecha INTEGER NOT NULL DEFAULT(unixepoch()),
            estado TEXT NOT NULL, detalle TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS invitacion_envios_sub ON invitacion_envios(sub, id DESC);
    """)
    return db


def normalizar_foto(datos):
    if not 0 < len(datos) <= MAX_FOTO:
        raise ValueError("Selecciona una imagen de hasta 5 MB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(datos), formats=["JPEG", "PNG", "WEBP"]) as imagen:
                if imagen.width * imagen.height > MAX_PIXELES or getattr(imagen, "is_animated", False):
                    raise ValueError("Usa una imagen fija de hasta 16 megapíxeles.")
                imagen = ImageOps.exif_transpose(imagen)
                imagen.thumbnail((512, 512))
                salida = io.BytesIO()
                imagen.convert("RGB").save(salida, format="JPEG", quality=86, optimize=True)
                return salida.getvalue()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise ValueError("Usa una imagen JPEG, PNG o WebP válida.") from None


def foto(sub):
    with closing(_db()) as db:
        fila = db.execute("SELECT imagen FROM fotos WHERE sub = ?", (sub,)).fetchone()
        return fila["imagen"] if fila else None


def guardar_foto(sub, imagen):
    with closing(_db()) as db, db:
        if imagen is None:
            db.execute("DELETE FROM fotos WHERE sub = ?", (sub,))
        else:
            db.execute("INSERT OR REPLACE INTO fotos (sub, imagen) VALUES (?, ?)", (sub, imagen))


def guardar_nombre(usuario, nombre):
    with closing(_db()) as db, db:
        db.execute("INSERT OR REPLACE INTO nombres VALUES (?, ?)", (usuario, nombre))


def nombres():
    with closing(_db()) as db:
        return {f["usuario"]: f["nombre"] for f in db.execute("SELECT usuario, nombre FROM nombres")}


def _bandeja(db, sub):
    fila = db.execute("""SELECT mensajes, videollamadas, llamadas FROM preferencias_bandeja
                      WHERE sub = ?""", (sub,)).fetchone()
    return {k: bool(fila[k]) for k in AVISOS_PREDETERMINADOS} if fila else AVISOS_PREDETERMINADOS.copy()


def bandeja(sub):
    with closing(_db()) as db:
        return _bandeja(db, sub)


def guardar_bandeja(sub, seleccion):
    with closing(_db()) as db, db:
        db.execute("""INSERT INTO preferencias_bandeja (sub, mensajes, videollamadas, llamadas) VALUES (?, ?, ?, ?)
            ON CONFLICT(sub) DO UPDATE SET mensajes = excluded.mensajes,
            videollamadas = excluded.videollamadas, llamadas = excluded.llamadas""",
            (sub, *(seleccion[k] for k in AVISOS_PREDETERMINADOS)))


def avisar(sub, eventos):
    if not eventos:
        return
    with closing(_db()) as db, db:
        db.execute("BEGIN IMMEDIATE")
        opciones = _bandeja(db, sub)
        db.executemany("""INSERT OR IGNORE INTO notificaciones
            (sub, origen, titulo, detalle, seccion, sala, fecha) VALUES (?, ?, ?, ?, ?, ?, ?)""",
            ((sub, *evento) for evento in eventos
             if opciones.get(TIPOS_AVISO.get(evento[0].partition(":")[0]), True)))
        db.execute("""DELETE FROM notificaciones WHERE sub = ? AND id NOT IN
            (SELECT id FROM notificaciones WHERE sub = ? ORDER BY fecha DESC, id DESC LIMIT 200)""", (sub, sub))


def notificaciones(sub, estado="todas", tipo="todos", pagina=1, limite=50):
    filtro = " WHERE sub = ?"
    params = [sub]
    if estado != "todas":
        filtro += " AND leida = ?"
        params.append(int(estado == "leidas"))
    if tipo != "todos":
        prefijo = next(prefijo for prefijo, nombre in TIPOS_AVISO.items() if nombre == tipo)
        filtro += " AND origen LIKE ?"
        params.append(prefijo + ":%")
    with closing(_db()) as db:
        db.execute("BEGIN")
        total = db.execute("SELECT COUNT(*) FROM notificaciones" + filtro, params).fetchone()[0]
        paginas = max(1, (total + limite - 1) // limite)
        pagina = min(pagina, paginas)
        filas = db.execute("""SELECT id, titulo, detalle, seccion, sala, fecha, leida, origen
            FROM notificaciones""" + filtro + " ORDER BY fecha DESC, id DESC LIMIT ? OFFSET ?",
            [*params, limite, (pagina - 1) * limite]).fetchall()
        sin_leer = db.execute("SELECT COUNT(*) FROM notificaciones WHERE sub = ? AND leida = 0", (sub,)).fetchone()[0]
    avisos = []
    for fila in filas:
        aviso = dict(fila)
        aviso["tipo"] = TIPOS_AVISO.get(aviso.pop("origen").partition(":")[0], "otros")
        avisos.append(aviso)
    return {"notificaciones": avisos, "no_leidas": sin_leer, "total": total, "pagina": pagina, "paginas": paginas}


def actualizar_lectura(sub, identificador, leida):
    with closing(_db()) as db, db:
        return db.execute("UPDATE notificaciones SET leida = ? WHERE sub = ? AND id = ?",
                          (leida, sub, identificador)).rowcount > 0


def marcar_leidas(sub, identificador=None):
    with closing(_db()) as db, db:
        if identificador is None:
            db.execute("UPDATE notificaciones SET leida = 1 WHERE sub = ?", (sub,))
        else:
            db.execute("UPDATE notificaciones SET leida = 1 WHERE sub = ? AND id = ?", (sub, identificador))


def registrar_invitacion(sub, usuario, nombre):
    with closing(_db()) as db, db:
        db.execute("INSERT INTO invitaciones (sub, usuario, nombre) VALUES (?, ?, ?)", (sub, usuario, nombre))


def registrar_envio_invitacion(sub, aceptado, detalle=""):
    with closing(_db()) as db, db:
        db.execute("INSERT INTO invitacion_envios (sub,estado,detalle) VALUES (?,?,?)",
                   (sub, "aceptada" if aceptado else "pendiente", detalle))
        db.execute("UPDATE invitaciones SET enviada = ? WHERE sub = ?", (aceptado, sub))


def envios_invitacion(sub):
    with closing(_db()) as db:
        return [dict(r) for r in db.execute(
            "SELECT fecha,estado,detalle FROM invitacion_envios WHERE sub=? ORDER BY id DESC LIMIT 30", (sub,))]


def activar_invitaciones(cuentas):
    if not cuentas:
        return
    with closing(_db()) as db, db:
        db.executemany("""INSERT OR IGNORE INTO invitaciones_activadas (sub)
            SELECT sub FROM invitaciones WHERE sub = ?""", ((sub,) for sub in cuentas))


def eliminar_invitacion(sub):
    with closing(_db()) as db, db:
        db.execute("DELETE FROM invitaciones_activadas WHERE sub = ?", (sub,))
        db.execute("DELETE FROM invitacion_envios WHERE sub = ?", (sub,))
        db.execute("DELETE FROM invitaciones WHERE sub = ?", (sub,))


def invitaciones():
    with closing(_db()) as db:
        return {r["sub"]: dict(r) for r in db.execute("""
            SELECT i.*, a.sub IS NOT NULL AS activada, e.fecha AS ultimo_envio, e.detalle AS ultimo_detalle
            FROM invitaciones i LEFT JOIN invitacion_envios e ON e.id = (
                SELECT x.id FROM invitacion_envios x WHERE x.sub=i.sub ORDER BY x.id DESC LIMIT 1
            )
            LEFT JOIN invitaciones_activadas a USING (sub)
        """)}
