"""Datos de colaboración de OpenPulse, con acceso por identidad de Keycloak."""

import datetime as dt
import json
import os
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path
from zoneinfo import ZoneInfo

import preferencias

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
        CREATE TABLE IF NOT EXISTS proyecto_gestion (
            proyecto TEXT PRIMARY KEY REFERENCES proyectos(id), responsable TEXT,
            archivado INTEGER NOT NULL DEFAULT 0, reunion TEXT, version INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS avisos_reunion_proyecto (
            proyecto TEXT NOT NULL REFERENCES proyectos(id), sub TEXT NOT NULL, version INTEGER NOT NULL,
            tipo TEXT NOT NULL, inicio INTEGER NOT NULL, momento INTEGER NOT NULL, entregado INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(proyecto,sub,version,tipo)
        );
        CREATE INDEX IF NOT EXISTS avisos_reunion_proyecto_pendientes ON avisos_reunion_proyecto(entregado,momento);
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
        CREATE TABLE IF NOT EXISTS tarea_historial (
            id INTEGER PRIMARY KEY, tarea INTEGER NOT NULL REFERENCES tareas(id), actor TEXT NOT NULL,
            fecha TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, cambio TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS tarea_historial_tarea ON tarea_historial(tarea,id DESC);
        CREATE TABLE IF NOT EXISTS avisos (
            id TEXT PRIMARY KEY, titulo TEXT NOT NULL, mensaje TEXT NOT NULL, actor TEXT NOT NULL,
            proyecto TEXT, email INT NOT NULL, creado TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS aviso_destinos (
            aviso TEXT NOT NULL REFERENCES avisos(id), sub TEXT NOT NULL, correo TEXT NOT NULL,
            estado TEXT NOT NULL, leido INT NOT NULL DEFAULT 0, PRIMARY KEY(aviso, sub)
        );
        CREATE TABLE IF NOT EXISTS correo_cola (
            aviso TEXT NOT NULL, sub TEXT NOT NULL, intento INTEGER NOT NULL, tomado INTEGER NOT NULL,
            PRIMARY KEY(aviso, sub), FOREIGN KEY(aviso, sub) REFERENCES aviso_destinos(aviso, sub)
        );
        CREATE INDEX IF NOT EXISTS aviso_destinos_estado ON aviso_destinos(estado, aviso);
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
    base = """SELECT p.*, g.responsable,g.reunion,COALESCE(g.archivado,0) AS archivado,
            COALESCE(g.version,0) AS version FROM proyectos p LEFT JOIN proyecto_gestion g ON g.proyecto=p.id"""
    with conexion() as db:
        if sub is None:
            filas = db.execute(base + " ORDER BY archivado,p.nombre")
        else:
            filas = db.execute(base + " JOIN miembros m ON p.id=m.proyecto WHERE m.sub=? ORDER BY archivado,p.nombre",
                               (sub,))
        return [dict(f) for f in filas]


def proyecto_activo(proyecto):
    with conexion() as db:
        return bool(db.execute("""SELECT 1 FROM proyectos p LEFT JOIN proyecto_gestion g ON g.proyecto=p.id
            WHERE p.id=? AND COALESCE(g.archivado,0)=0""", (proyecto,)).fetchone())


def miembros(id_proyecto):
    with conexion() as db:
        return [dict(f) for f in db.execute(
            "SELECT sub,nombre,usuario FROM miembros WHERE proyecto=? ORDER BY nombre", (id_proyecto,))]


def es_miembro(proyecto, sub):
    with conexion() as db:
        return db.execute("SELECT 1 FROM miembros WHERE proyecto=? AND sub=?", (proyecto, sub)).fetchone() is not None


def guardar_miembros(db, proyecto, equipo):
    db.executemany("""INSERT INTO miembros VALUES (?, ?, ?, ?) ON CONFLICT(proyecto, sub)
        DO UPDATE SET nombre=excluded.nombre,usuario=excluded.usuario""",
                   [(proyecto, p["id"], p["nombre"], p["usuario"]) for p in equipo])


def crear_proyecto(id_proyecto, nombre, descripcion, sala, documentos, equipo, responsable=None, reunion=None):
    with conexion() as db, db:
        db.execute("INSERT INTO proyectos VALUES (?, ?, ?, ?, ?)", (id_proyecto, nombre, descripcion, sala, documentos))
        guardar_miembros(db, id_proyecto, equipo)
        db.execute("INSERT INTO proyecto_gestion(proyecto,responsable,reunion) VALUES (?,?,?)",
                   (id_proyecto, responsable, reunion))
        if reunion:
            avisar_reunion_proyecto(db, id_proyecto, 1, None, reunion, set(), {p["id"] for p in equipo})


def historial_tarea(db, tarea, actor, cambio):
    db.execute("INSERT INTO tarea_historial(tarea,actor,cambio) VALUES (?,?,?)",
               (tarea, actor, json.dumps(cambio, ensure_ascii=False)))


def editar_proyecto(proyecto, campos, equipo, actor, *, confirmar, version, reasignar=None):
    with conexion() as db, db:
        db.execute("BEGIN IMMEDIATE")
        previa = db.execute("""SELECT COALESCE(g.version,0) AS version,g.reunion,COALESCE(g.archivado,0) AS archivado FROM proyectos p
            LEFT JOIN proyecto_gestion g ON p.id=g.proyecto WHERE p.id=?""", (proyecto,)).fetchone()
        if previa is None:
            raise LookupError
        if previa["version"] != version:
            raise ValueError("El proyecto cambió. Vuelve a cargar sus datos.")
        nuevos = {p["id"] for p in equipo}
        integrantes = [dict(f) for f in db.execute("SELECT sub,nombre FROM miembros WHERE proyecto=?", (proyecto,))]
        retirados = [m for m in integrantes if m["sub"] not in nuevos]
        excluidos = {m["sub"] for m in retirados}
        afectadas = [dict(f) for f in db.execute("""SELECT t.id,t.accion,t.responsable,
            (SELECT nombre FROM miembros WHERE sub=t.responsable AND proyecto=a.proyecto) AS nombre
            FROM tareas t JOIN actas a ON t.acta=a.id WHERE a.proyecto=? AND t.estado='pendiente'""", (proyecto,))
                     if f["responsable"] in excluidos]
        if not confirmar:
            return {"retirados": retirados, "tareas": afectadas}
        if afectadas and not reasignar:
            raise ValueError("Selecciona quién asumirá las tareas pendientes antes de retirar a alguien.")
        if reasignar and reasignar not in nuevos:
            raise ValueError("La reasignación requiere un integrante que permanezca en el proyecto.")
        db.execute("UPDATE proyectos SET nombre=?,descripcion=?,sala=?,documentos=? WHERE id=?",
                   (campos["nombre"], campos["descripcion"], campos["sala"], campos["documentos"], proyecto))
        guardar_miembros(db, proyecto, equipo)
        for t in afectadas:
            db.execute("UPDATE tareas SET responsable=? WHERE id=?", (reasignar, t["id"]))
            historial_tarea(db, t["id"], actor, {"responsable": [t["responsable"], reasignar]})
        db.executemany("DELETE FROM miembros WHERE proyecto=? AND sub=?", [(proyecto, sub) for sub in excluidos])
        db.execute("""INSERT INTO proyecto_gestion(proyecto,responsable,archivado,reunion,version) VALUES (?,?,?,?,?)
            ON CONFLICT(proyecto) DO UPDATE SET responsable=excluded.responsable,archivado=excluded.archivado,
                reunion=excluded.reunion,version=excluded.version""",
                   (proyecto, campos["responsable"], campos["archivado"], campos["reunion"], version + 1))
        previa_reunion = None if previa["archivado"] else previa["reunion"]
        reunion = None if campos["archivado"] else campos["reunion"]
        avisar_reunion_proyecto(db, proyecto, version+1, previa_reunion, reunion, {m["sub"] for m in integrantes}, nuevos)
        return {"retirados": retirados, "tareas": afectadas, "version": version + 1}


def avisar_reunion_proyecto(db, proyecto, version, previa, actual, miembros_previos, miembros):
    ahora = int(time.time())
    db.executemany("DELETE FROM avisos_reunion_proyecto WHERE proyecto=? AND sub=? AND entregado=0",
                   [(proyecto, sub) for sub in miembros_previos-miembros])
    if previa != actual:
        db.execute("DELETE FROM avisos_reunion_proyecto WHERE proyecto=? AND entregado=0", (proyecto,))
    destinatarios = miembros if previa != actual else miembros-miembros_previos
    if not destinatarios or not (actual or previa):
        return
    inicio = int(dt.datetime.fromisoformat(actual or previa).timestamp())
    if inicio <= ahora:
        return
    tipo = "cancelada" if not actual else "actualizada" if previa and previa != actual else "invitacion"
    db.executemany("INSERT INTO avisos_reunion_proyecto VALUES (?,?,?,?,?,?,0)",
                   [(proyecto,sub,version,tipo,inicio,ahora) for sub in destinatarios])
    if actual and inicio-600 > ahora:
        db.executemany("INSERT INTO avisos_reunion_proyecto VALUES (?,?,?,'recordatorio',?,?,0)",
                       [(proyecto,sub,version,inicio,inicio-600) for sub in destinatarios])


def entregar_avisos_proyecto():
    ahora = int(time.time())
    with conexion() as db, db:
        db.execute("""DELETE FROM avisos_reunion_proyecto WHERE (entregado=1 AND momento<?) OR
            (tipo='recordatorio' AND inicio<=?)""", (ahora-7*86400, ahora))
        pendientes = [tuple(f) for f in db.execute("""SELECT proyecto,sub,version,tipo FROM avisos_reunion_proyecto
            WHERE entregado=0 AND momento<=? ORDER BY momento LIMIT 100""", (ahora,))]
    for clave in pendientes:
        with conexion() as db, db:
            db.execute("BEGIN IMMEDIATE")
            fila = db.execute("""SELECT a.*,p.nombre FROM avisos_reunion_proyecto a JOIN proyectos p ON p.id=a.proyecto
                JOIN miembros m ON m.proyecto=a.proyecto AND m.sub=a.sub WHERE a.proyecto=? AND a.sub=? AND a.version=?
                AND a.tipo=? AND a.entregado=0""", clave).fetchone()
            if not fila:
                continue
            fecha = dt.datetime.fromtimestamp(fila["inicio"], ZoneInfo("America/Lima")).strftime("%d/%m a las %H:%M")
            titulos = {"invitacion":"Reunión de proyecto programada","actualizada":"Reunión de proyecto actualizada",
                       "cancelada":"Reunión de proyecto cancelada","recordatorio":"Tu reunión de proyecto empieza pronto"}
            origen = "agenda:proyecto:" + ":".join(map(str,clave))
            seccion = "proyectos" if fila["tipo"] == "cancelada" else "calendario-proyecto"
            preferencias.avisar(fila["sub"], [(origen,titulos[fila["tipo"]],f"{fila['nombre']} · {fecha} (Lima)",
                                              seccion,fila["proyecto"],ahora)])
            db.execute("UPDATE avisos_reunion_proyecto SET entregado=1 WHERE proyecto=? AND sub=? AND version=? AND tipo=?", clave)


def acta_de(id_revision, autor):
    with conexion() as db:
        fila = db.execute("SELECT * FROM actas WHERE id=? AND autor=?", (id_revision, autor)).fetchone()
        return dict(fila) if fila else None


def importar_acta(id_revision, proyecto, autor, titulo, acta):
    with conexion() as db, db:
        db.execute("BEGIN IMMEDIATE")
        permiso = db.execute("""SELECT 1 FROM miembros m LEFT JOIN proyecto_gestion g ON g.proyecto=m.proyecto
            WHERE m.proyecto=? AND m.sub=? AND COALESCE(g.archivado,0)=0""", (proyecto, autor)).fetchone()
        if not permiso:
            raise ValueError("El proyecto ya no está disponible para publicar.")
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
                m2.nombre AS asignada_a, g.responsable AS responsable_proyecto, COALESCE(g.archivado,0) AS archivado
            FROM tareas t JOIN actas a ON a.id=t.acta JOIN proyectos p ON p.id=a.proyecto
            JOIN miembros m ON m.proyecto=p.id AND m.sub=?
            LEFT JOIN miembros m2 ON m2.proyecto=p.id AND m2.sub=t.responsable
            LEFT JOIN proyecto_gestion g ON g.proyecto=p.id
            WHERE (? IS NULL OR p.id=?) AND (?=0 OR t.responsable=?)
            ORDER BY t.estado='completada', t.vencimiento IS NULL, t.vencimiento, t.id DESC LIMIT 100
        """, (sub, proyecto, proyecto, propias, sub))]


def cambiar_tarea(identificador, sub, campos, actor=""):
    with conexion() as db, db:
        db.execute("BEGIN IMMEDIATE")
        fila = db.execute("""
            SELECT t.responsable,t.estado,t.vencimiento,a.autor,a.proyecto,g.responsable AS responsable_proyecto,
                COALESCE(g.archivado,0) AS archivado FROM tareas t JOIN actas a ON a.id=t.acta
            JOIN miembros m ON m.proyecto=a.proyecto AND m.sub=?
            LEFT JOIN proyecto_gestion g ON g.proyecto=a.proyecto WHERE t.id=?
        """, (sub, identificador)).fetchone()
        if not fila:
            return False
        if fila["archivado"]:
            raise ValueError("El proyecto está archivado.")
        gestores = (fila["autor"], fila["responsable_proyecto"])
        if "responsable" in campos or "vencimiento" in campos:
            if sub not in gestores:
                raise PermissionError
            responsable = campos.get("responsable", fila["responsable"])
            if responsable and not db.execute("SELECT 1 FROM miembros WHERE proyecto=? AND sub=?",
                                              (fila["proyecto"], responsable)).fetchone():
                raise ValueError("La persona debe pertenecer al proyecto.")
        if "estado" in campos and sub not in (*gestores, fila["responsable"]):
            raise PermissionError
        cambios = {}
        for campo, valor in campos.items():
            if campo not in ("responsable", "vencimiento", "estado"):
                raise ValueError("Campo desconocido.")
            if fila[campo] != valor:
                db.execute(f"UPDATE tareas SET {campo}=? WHERE id=?", (valor, identificador))
                cambios[campo] = [fila[campo], valor]
        if cambios:
            historial_tarea(db, identificador, actor or sub, cambios)
        return True


def historial_proyecto(sub, identificador):
    with conexion() as db:
        filas = db.execute("""SELECT h.id,h.tarea,h.actor,h.fecha,h.cambio FROM tarea_historial h
            JOIN tareas t ON t.id=h.tarea JOIN actas a ON a.id=t.acta
            JOIN miembros m ON m.proyecto=a.proyecto AND m.sub=?
            WHERE a.proyecto=? ORDER BY h.id DESC LIMIT 100""", (sub, identificador))
        return [{**dict(f), "cambio": json.loads(f["cambio"])} for f in filas]


def aviso_registrado(identificador, firma):
    with conexion() as db:
        previa = db.execute("SELECT titulo,mensaje,actor,proyecto,email FROM avisos WHERE id=?", (identificador,)).fetchone()
    if previa and tuple(previa) != firma:
        raise ValueError("Ya existe un comunicado con ese identificador.")
    return bool(previa)


def registrar_aviso(identificador, titulo, mensaje, actor, proyecto, email, personas):
    with conexion() as db, db:
        nueva = db.execute("INSERT OR IGNORE INTO avisos(id,titulo,mensaje,actor,proyecto,email) VALUES (?, ?, ?, ?, ?, ?)",
                           (identificador, titulo, mensaje, actor, proyecto, email))
        if not nueva.rowcount:
            previa = db.execute("SELECT titulo,mensaje,actor,proyecto,email FROM avisos WHERE id=?", (identificador,)).fetchone()
            if tuple(previa) != (titulo, mensaje, actor, proyecto, email):
                raise ValueError("Ya existe un comunicado con ese identificador.")
            return False
        db.executemany("INSERT INTO aviso_destinos(aviso,sub,correo,estado) VALUES (?, ?, ?, ?)", [
            (identificador, p["id"], p["correo"], "solo_portal" if not email else
             "pendiente" if p["correo"] and not p["correo"].endswith(".example") else "sin_correo")
            for p in personas
        ])
        return True


def tomar_correo():
    with conexion() as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""UPDATE aviso_destinos SET estado='incierto' WHERE estado='procesando'
            AND EXISTS(SELECT 1 FROM correo_cola c WHERE c.aviso=aviso_destinos.aviso
                       AND c.sub=aviso_destinos.sub AND c.tomado < unixepoch()-120)""")
        db.execute("""UPDATE aviso_destinos SET estado='sin_correo' WHERE estado='pendiente'
            AND (correo='' OR correo LIKE '%.example')""")
        fila = db.execute("""SELECT d.aviso,d.sub,d.correo,a.titulo,a.mensaje FROM aviso_destinos d
            JOIN avisos a ON a.id=d.aviso WHERE d.estado='pendiente' AND a.email=1 ORDER BY a.creado,d.aviso,d.sub LIMIT 1""").fetchone()
        if not fila:
            return None
        clave = (fila["aviso"], fila["sub"])
        intento = db.execute("""INSERT INTO correo_cola VALUES (?, ?, 1, unixepoch())
            ON CONFLICT(aviso,sub) DO UPDATE SET intento=intento+1,tomado=unixepoch() RETURNING intento""", clave).fetchone()[0]
        db.execute("UPDATE aviso_destinos SET estado='procesando' WHERE aviso=? AND sub=?", clave)
        return {**dict(fila), "intento": intento}


def resultado_email(trabajo, estado):
    with conexion() as db, db:
        db.execute("""UPDATE aviso_destinos SET estado=? WHERE aviso=? AND sub=? AND estado='procesando'
            AND EXISTS(SELECT 1 FROM correo_cola c WHERE c.aviso=aviso_destinos.aviso
                       AND c.sub=aviso_destinos.sub AND c.intento=?)""",
                   (estado, trabajo["aviso"], trabajo["sub"], trabajo["intento"]))


def reintentar_aviso(identificador, incluir_inciertos=False):
    with conexion() as db, db:
        return db.execute("""UPDATE aviso_destinos SET estado='pendiente' WHERE aviso=?
            AND (estado='error' OR (?=1 AND estado='incierto')) AND correo<>''""",
                          (identificador, incluir_inciertos)).rowcount


def destinatarios_aviso(identificador):
    with conexion() as db:
        return [dict(f) for f in db.execute("""SELECT d.sub,d.correo,d.estado,d.leido,
            COALESCE(c.intento,0) AS intentos FROM aviso_destinos d
            LEFT JOIN correo_cola c ON c.aviso=d.aviso AND c.sub=d.sub
            WHERE d.aviso=? ORDER BY d.estado,d.correo""", (identificador,))]


def estado_avisos(identificador=None):
    with conexion() as db:
        return [dict(f) for f in db.execute("""SELECT a.id,a.titulo,a.creado,a.email,
            COUNT(d.sub) AS total, COUNT(*) FILTER(WHERE d.estado='aceptado') AS aceptados,
            COUNT(*) FILTER(WHERE d.estado IN ('procesando','pendiente')) AS pendientes,
            COUNT(*) FILTER(WHERE d.estado='error') AS errores, COUNT(*) FILTER(WHERE d.estado='incierto') AS inciertos,
            COUNT(*) FILTER(WHERE d.estado='sin_correo') AS sin_correo, COUNT(*) FILTER(WHERE d.leido=1) AS leidos
            FROM avisos a LEFT JOIN aviso_destinos d ON a.id=d.aviso
            WHERE (? IS NULL OR a.id=?) GROUP BY a.id ORDER BY a.creado DESC,a.id DESC LIMIT 30""",
                                          (identificador, identificador))]


def avisos(sub):
    with conexion() as db:
        return [dict(f) for f in db.execute("""SELECT a.id,a.titulo,a.mensaje,a.creado,d.leido
            FROM avisos a JOIN aviso_destinos d ON a.id=d.aviso WHERE d.sub=?
            ORDER BY a.creado DESC LIMIT 30""", (sub,))]


def avisos_sin_leer(sub):
    with conexion() as db:
        return db.execute("SELECT COUNT(*) FROM aviso_destinos WHERE sub=? AND leido=0", (sub,)).fetchone()[0]


def leer_aviso(sub, aviso):
    with conexion() as db, db:
        return bool(db.execute("UPDATE aviso_destinos SET leido=1 WHERE sub=? AND aviso=?", (sub, aviso)).rowcount)


def inicio(sub, completar=False):
    with conexion() as db, db:
        if completar:
            db.execute("INSERT OR IGNORE INTO inicio(sub) VALUES (?)", (sub,))
        return bool(db.execute("SELECT 1 FROM inicio WHERE sub=?", (sub,)).fetchone())
