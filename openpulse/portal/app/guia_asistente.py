"""Respuestas verificadas y contexto del portal a partir de la guía de uso."""

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

GUIA = Path(__file__).with_name("GUIA_OPENPULSE.md")
GUIA_ADMIN = Path(__file__).with_name("GUIA_ADMINISTRACION.md")
VISTAS = {
    "telefonia": "Telefonía",
    "chat-video": "Chat y video",
    "nube": "Documentos",
    "actas": "Actas de reunión",
    "operacion": "Operación y SLA",
    "cuenta": "Mi cuenta",
    "notificaciones": "Notificaciones",
    "emergencias": "Canal de emergencias",
    "asistente": "Asistente IA",
    "admin-resumen": "Vista general",
    "admin-usuarios": "Usuarios",
    "admin-configuracion": "Configuración",
    "admin-auditoria": "Auditoría",
}
PALABRAS_COMUNES = frozenset("""
    a al como con cual cuales de del desde donde el en es esta estan este hago hacer hay
    la las le lo los me mi mis openpulse para por puedo pues que quiero se si te tengo tiene tu un una y
""".split())
VARIANTES = {
    "llama": "llamar",
    "llamada": "llamar",
    "llamadas": "llamar",
    "llamo": "llamar",
    "hago": "hacer",
    "videollamadas": "videollamada",
    "actas": "acta",
}


def palabras(texto: str) -> frozenset[str]:
    letras = "".join(
        letra for letra in unicodedata.normalize("NFKD", texto.casefold())
        if not unicodedata.combining(letra)
    )
    return frozenset(
        VARIANTES.get(palabra, palabra)
        for palabra in re.findall(r"[a-z0-9]+", letras)
        if palabra not in PALABRAS_COMUNES
    )


@dataclass(frozen=True)
class Tema:
    titulo: str
    vista: str
    preguntas: tuple[frozenset[str], ...]
    ejemplos: tuple[str, ...]
    pasos: str

    def respuesta(self) -> str:
        return f"**{self.titulo}**\n\n{self.pasos}\n\n[Abrir {VISTAS[self.vista]}](#{self.vista})"


def _cargar(archivo: Path, *, administracion=False) -> tuple[Tema, ...]:
    temas = []
    for bloque in re.split(r"^## ", archivo.read_text(encoding="utf-8"), flags=re.MULTILINE)[1:]:
        titulo, contenido = bloque.strip().split("\n", 1)
        encabezado, pasos = contenido.split("\n### Pasos\n", 1)
        vista, preguntas = encabezado.split("\n### Preguntas frecuentes\n", 1)
        vista = re.fullmatch(r"<!-- Vista: ([a-z-]+) -->", vista.strip())
        ejemplos = tuple(linea[2:] for linea in preguntas.splitlines() if linea.startswith("- "))
        alternativas = tuple(palabras(ejemplo) for ejemplo in ejemplos)
        if vista is None or vista[1] not in VISTAS or not alternativas or not all(alternativas) or not pasos.strip():
            raise ValueError(f"Revisa el formato de la guía en «{titulo}»")
        if vista[1].startswith("admin-") != administracion:
            raise ValueError(f"«{titulo}» está en la guía incorrecta")
        temas.append(Tema(titulo, vista[1], alternativas, ejemplos, pasos.strip()))
    if not temas:
        raise ValueError("La guía de OpenPulse está vacía")
    return tuple(temas)


TEMAS = _cargar(GUIA)
TEMAS_ADMIN = _cargar(GUIA_ADMIN, administracion=True)


def buscar_respuesta(texto: str, *, temas=TEMAS) -> Tema | None:
    """Usa la respuesta directa solo cuando la consulta encaja con un único tema."""
    consulta = palabras(texto)
    if not consulta or len(consulta) > 10 or len(texto) > 350 or "\n" in texto or "?" in texto.rstrip(" ?!"):
        return None
    coincidencias = [tema for tema in temas if consulta in tema.preguntas]
    if len(coincidencias) == 1:
        return coincidencias[0]
    if coincidencias or len(consulta) < 2:
        return None

    proximas = [
        tema for tema in temas
        if any(consulta < alternativa and len(consulta) / len(alternativa) >= 2 / 3 for alternativa in tema.preguntas)
    ]
    return proximas[0] if len(proximas) == 1 else None


def contexto(preguntas: list[str], *, temas=TEMAS) -> str:
    """Adjunta hasta dos temas pertinentes. La pregunta más reciente tiene prioridad."""
    seleccion = _relevantes(preguntas, temas)
    if not seleccion:
        return ""
    return "\n\nGuía verificada del portal:\n" + "\n\n".join(
        f"{tema.titulo}\n{tema.pasos}" for tema in seleccion
    )


def _relevantes(preguntas: list[str], temas) -> list[Tema]:
    consultas = [palabras(texto) for texto in preguntas[-2:]][::-1]

    def afinidad(consulta: frozenset[str], alternativa: frozenset[str]) -> tuple[int, float]:
        comunes = len(consulta & alternativa)
        return comunes, comunes / len(alternativa)

    ordenados = [
        (tuple(max(afinidad(consulta, alternativa) for alternativa in tema.preguntas) for consulta in consultas), tema)
        for tema in temas
    ]
    ordenados.sort(key=lambda resultado: resultado[0], reverse=True)
    return [
        tema for relevancias, tema in ordenados
        if any(comunes >= 2 or cobertura == 1 for comunes, cobertura in relevancias)
    ][:2]


def destacadas(*, administrador=False) -> list[str]:
    if administrador:
        return [tema.ejemplos[0] for tema in TEMAS_ADMIN]
    vistas = ("telefonia", "chat-video", "nube", "actas", "operacion", "emergencias", "cuenta")
    return [next(tema.ejemplos[0] for tema in TEMAS if tema.vista == vista) for vista in vistas]


def grupos_administracion():
    vistas = {
        "admin-resumen": "Servicios y sesiones",
        "admin-usuarios": "Usuarios e invitaciones",
        "admin-auditoria": "Auditoría",
        "admin-configuracion": "Acceso, IA y privacidad",
    }
    return [{"titulo": titulo, "preguntas": [tema.ejemplos[0] for tema in TEMAS_ADMIN if tema.vista == vista]}
            for vista, titulo in vistas.items()]


def relacionadas(tema: Tema | None, preguntas: list[str], *, temas=TEMAS) -> list[str]:
    if tema is None:
        relevantes = _relevantes(preguntas, temas)
        if not relevantes:
            return []
        tema = relevantes[0]
    if tema.vista.startswith("admin-"):
        alternativas = [otra for otra in TEMAS_ADMIN if otra is not tema]
        alternativas.sort(key=lambda otra: otra.vista != tema.vista)
        return [otra.ejemplos[0] for otra in alternativas[:3]]
    referencias = {
        "telefonia": ("chat-video",), "chat-video": ("actas", "telefonia"),
        "nube": ("chat-video", "actas"), "actas": ("chat-video", "nube"),
        "operacion": ("telefonia",), "cuenta": ("asistente",), "asistente": ("cuenta",),
        "notificaciones": ("chat-video", "telefonia"), "emergencias": ("operacion",),
    }
    seleccion = [
        otra.ejemplos[0] for vista in (tema.vista, *referencias[tema.vista])
        for otra in TEMAS if otra is not tema and otra.vista == vista
    ]
    return seleccion[:3]
