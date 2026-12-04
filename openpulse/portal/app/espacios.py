"""Datos de colaboración de OpenPulse, con acceso por identidad de Keycloak."""

import json
import os
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

ARCHIVO = Path(os.environ.get("PORTAL_DATA_DIR", "/var/lib/openpulse")) / "espacios.sqlite3"
EXTENSIONES = tuple(str(n) for n in range(1100, 1120))


@contextmanager
def conexion():
    ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
    os.close(os.open(ARCHIVO, os.O_CREAT | os.O_WRONLY, 0o600))
    with closing(sqlite3.connect(ARCHIVO, timeout=5)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript("""
        CREATE TABLE IF NOT EXISTS directorio (
            sub TEXT PRIMARY KEY, usuario TEXT NOT NULL UNIQUE, nombre TEXT NOT NULL,
            equipo TEXT NOT NULL, funcion TEXT NOT NULL, extension TEXT UNIQUE,
            telefono INT NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS proyectos (
            id TEXT PRIMARY KEY, nombre TEXT NOT NULL COLLATE NOCASE UNIQUE, descripcion TEXT NOT NULL,
            sala TEXT NOT NULL, documentos TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS miembros (
            proyecto TEXT REFERENCES proyectos(id), sub TEXT NOT NULL, nombre TEXT NOT NULL,
            usuario TEXT NOT NULL, PRIMARY KEY(proyecto, sub)
        );
        CREATE TABLE IF NOT EXISTS actas (
            id TEXT PRIMARY KEY, proyecto TEXT NOT NULL REFERENCES proyectos(id), autor TEXT NOT NULL,
            titulo TEXT NOT NULL, url TEXT NOT NULL, contenido TEXT NOT NULL DEFAULT '{}', creada TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS tareas (
            id INTEGER PRIMARY KEY, acta TEXT NOT NULL REFERENCES actas(id), accion TEXT NOT NULL,
            sugerido TEXT NOT NULL, fecha_sugerida TEXT NOT NULL, cita TEXT NOT NULL,
            marca_s REAL, responsable TEXT, vencimiento TEXT, estado TEXT NOT NULL DEFAULT 'pendiente'
        );
        CREATE INDEX IF NOT EXISTS tareas_acta ON tareas(acta);
        CREATE TABLE IF NOT EXISTS avisos (
            id TEXT PRIMARY KEY, titulo TEXT NOT NULL, mensaje TEXT NOT NULL, actor TEXT NOT NULL,
            proyecto TEXT, email INT NOT NULL, creado TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS aviso_destinos (
            aviso TEXT NOT NULL REFERENCES avisos(id), sub TEXT NOT NULL, correo TEXT NOT NULL,
            estado TEXT NOT NULL, leido INT NOT NULL DEFAULT 0, PRIMARY KEY(aviso, sub)
        );
        CREATE TABLE IF NOT EXISTS inicio (
            sub TEXT PRIMARY KEY, completado TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """)
        yield db


def asignacion(sub):
    with conexion() as db:
        fila = db.execute("SELECT * FROM directorio WHERE sub=?", (sub,)).fetchone()
        return dict(fila) if fila else None


def directorio():
    with conexion() as db:
        return [dict(fila) for fila in db.execute("SELECT * FROM directorio ORDER BY nombre")]


def asignar(persona, equipo, funcion, telefono):
    with conexion() as db, db:
        db.execute("BEGIN IMMEDIATE")
        previa = db.execute("SELECT extension FROM directorio WHERE sub=?", (persona["id"],)).fetchone()
        extension = previa["extension"] if previa else None
        if telefono and not extension:
            ocupadas = {f["extension"] for f in db.execute("SELECT extension FROM directorio WHERE extension IS NOT NULL")}
            extension = next((n for n in EXTENSIONES if n not in ocupadas), None)
            if not extension:
                raise OverflowError("Se agotaron las extensiones disponibles.")
        db.execute("""INSERT INTO directorio VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(sub) DO UPDATE SET usuario=excluded.usuario,nombre=excluded.nombre,
            equipo=excluded.equipo,funcion=excluded.funcion,extension=excluded.extension,telefono=excluded.telefono""",
            (persona["id"], persona["usuario"], persona["nombre"], equipo, funcion, extension, telefono))
    return asignacion(persona["id"])


def telefono_activo(extension):
    with conexion() as db:
        fila = db.execute("SELECT sub FROM directorio WHERE extension=? AND telefono=1", (extension,)).fetchone()
        return fila["sub"] if fila else None


def proyectos(sub=None):
    with conexion() as db:
        filas = db.execute("SELECT p.* FROM proyectos p ORDER BY nombre") if sub is None else db.execute(
            """SELECT p.* FROM proyectos p JOIN miembros m ON p.id=m.proyecto WHERE m.sub=? ORDER BY p.nombre""", (sub,))
        return [dict(f) for f in filas]


def miembros(id_proyecto):
    with conexion() as db:
        return [dict(f) for f in db.execute(
            "SELECT sub,nombre,usuario FROM miembros WHERE proyecto=? ORDER BY nombre", (id_proyecto,))]


def es_miembro(proyecto, sub):
    with conexion() as db:
        return db.execute("SELECT 1 FROM miembros WHERE proyecto=? AND sub=?", (proyecto, sub)).fetchone() is not None


def crear_proyecto(id_proyecto, nombre, descripcion, sala, documentos, equipo):
    with conexion() as db, db:
        db.execute("INSERT INTO proyectos VALUES (?, ?, ?, ?, ?)", (id_proyecto, nombre, descripcion, sala, documentos))
        db.executemany("INSERT INTO miembros VALUES (?, ?, ?, ?)",
                       [(id_proyecto, p["id"], p["nombre"], p["usuario"]) for p in equipo])


def acta_de(id_revision, autor):
    with conexion() as db:
        fila = db.execute("SELECT * FROM actas WHERE id=? AND autor=?", (id_revision, autor)).fetchone()
        return dict(fila) if fila else None


def importar_acta(id_revision, proyecto, autor, titulo, acta):
    with conexion() as db, db:
        db.execute("BEGIN IMMEDIATE")
        previa = db.execute("SELECT proyecto,autor FROM actas WHERE id=?", (id_revision,)).fetchone()
        if previa:
            if tuple(previa) != (proyecto, autor):
                raise ValueError("El identificador del acta ya está en uso.")
            return False
        contenido = json.dumps({"resumen": acta["resumen"], "temas": acta["temas"]}, ensure_ascii=False)
        db.execute("INSERT INTO actas(id,proyecto,autor,titulo,url,contenido) VALUES (?, ?, ?, ?, '', ?)",
                   (id_revision, proyecto, autor, titulo, contenido))
        db.executemany("""INSERT INTO tareas(acta,accion,sugerido,fecha_sugerida,cita,marca_s)
            VALUES (?, ?, ?, ?, ?, ?)""", [
            (id_revision, a["accion"], a["responsable"], a["fecha"], a["cita"], a.get("marca_s"))
            for a in acta["acuerdos"] if a["accion"].strip()
        ])
        return True


def actas_proyecto(proyecto):
    with conexion() as db:
        filas = db.execute("SELECT id,titulo,contenido,creada FROM actas WHERE proyecto=? ORDER BY creada DESC LIMIT 50",
                           (proyecto,))
        return [{"id": f["id"], "titulo": f["titulo"], "creada": f["creada"], **json.loads(f["contenido"])}
                for f in filas]


def tareas(sub, proyecto=None, *, propias=False):
    with conexion() as db:
        return [dict(f) for f in db.execute("""
            SELECT t.*, a.titulo, a.url, a.autor, p.nombre AS proyecto_nombre, a.proyecto,
                m2.nombre AS asignada_a
            FROM tareas t JOIN actas a ON a.id=t.acta JOIN proyectos p ON p.id=a.proyecto
            JOIN miembros m ON m.proyecto=p.id AND m.sub=?
            LEFT JOIN miembros m2 ON m2.proyecto=p.id AND m2.sub=t.responsable
            WHERE (? IS NULL OR p.id=?) AND (?=0 OR t.responsable=?)
            ORDER BY t.estado='completada', t.vencimiento IS NULL, t.vencimiento, t.id DESC LIMIT 100
        """, (sub, proyecto, proyecto, propias, sub))]


def cambiar_tarea(identificador, sub, campos):
    with conexion() as db, db:
        db.execute("BEGIN IMMEDIATE")
        fila = db.execute("""
            SELECT t.responsable,t.estado,a.autor,a.proyecto FROM tareas t JOIN actas a ON a.id=t.acta
            JOIN miembros m ON m.proyecto=a.proyecto AND m.sub=? WHERE t.id=?
        """, (sub, identificador)).fetchone()
        if not fila:
            return False
        if "responsable" in campos or "vencimiento" in campos:
            if fila["autor"] != sub:
                raise PermissionError
            responsable = campos.get("responsable", fila["responsable"])
            if responsable and not db.execute("SELECT 1 FROM miembros WHERE proyecto=? AND sub=?",
                                              (fila["proyecto"], responsable)).fetchone():
                raise ValueError("La persona debe pertenecer al proyecto.")
        if "estado" in campos and sub not in (fila["autor"], fila["responsable"]):
            raise PermissionError
        for campo, valor in campos.items():
            if campo not in ("responsable", "vencimiento", "estado"):
                raise ValueError("Campo desconocido.")
            db.execute(f"UPDATE tareas SET {campo}=? WHERE id=?", (valor, identificador))
        return True


def registrar_aviso(identificador, titulo, mensaje, actor, proyecto, email, personas):
    with conexion() as db, db:
        previa = db.execute("SELECT titulo,mensaje,actor,proyecto,email FROM avisos WHERE id=?", (identificador,)).fetchone()
        firma = (titulo, mensaje, actor, proyecto, email)
        if previa:
            if tuple(previa) != firma:
                raise ValueError("Ya existe un comunicado con ese identificador.")
            return
        db.execute("INSERT INTO avisos(id,titulo,mensaje,actor,proyecto,email) VALUES (?, ?, ?, ?, ?, ?)",
                   (identificador, *firma))
        db.executemany("INSERT INTO aviso_destinos(aviso,sub,correo,estado) VALUES (?, ?, ?, ?)",
                       [(identificador, p["id"], p["correo"], "pendiente" if email else "solo_portal") for p in personas])


def destinos_aviso(identificador):
    with conexion() as db:
        return [dict(f) for f in db.execute(
            "SELECT sub,correo FROM aviso_destinos WHERE aviso=? AND estado IN ('pendiente','error')", (identificador,))]


def resultado_email(identificador, sub, estado):
    with conexion() as db, db:
        db.execute("UPDATE aviso_destinos SET estado=? WHERE aviso=? AND sub=?", (estado, identificador, sub))


def estado_avisos(identificador=None):
    with conexion() as db:
        return [dict(f) for f in db.execute("""SELECT a.id,a.titulo,a.creado,a.email,
            COUNT(d.sub) AS total, COUNT(*) FILTER(WHERE d.estado='aceptado') AS aceptados,
            COUNT(*) FILTER(WHERE d.estado IN ('error','pendiente')) AS pendientes
            FROM avisos a LEFT JOIN aviso_destinos d ON a.id=d.aviso
            WHERE (? IS NULL OR a.id=?) GROUP BY a.id ORDER BY a.creado DESC LIMIT 30""", (identificador, identificador))]


def avisos(sub):
    with conexion() as db:
        return [dict(f) for f in db.execute("""SELECT a.id,a.titulo,a.mensaje,a.creado,d.leido
            FROM avisos a JOIN aviso_destinos d ON a.id=d.aviso WHERE d.sub=?
            ORDER BY a.creado DESC LIMIT 30""", (sub,))]


def leer_aviso(sub, aviso):
    with conexion() as db, db:
        return bool(db.execute("UPDATE aviso_destinos SET leido=1 WHERE sub=? AND aviso=?", (sub, aviso)).rowcount)


def inicio(sub, completar=False):
    with conexion() as db, db:
        if completar:
            db.execute("INSERT OR IGNORE INTO inicio(sub) VALUES (?)", (sub,))
        return bool(db.execute("SELECT 1 FROM inicio WHERE sub=?", (sub,)).fetchone())
