"""Lectura acotada de archivos para la vista previa de invitaciones."""

from io import BytesIO
from pathlib import PurePath
from zipfile import BadZipFile, ZipFile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException
from xml.etree.ElementTree import ParseError
from defusedxml.common import DefusedXmlException

LIMITE_ARCHIVO = 2 * 1024 * 1024
LIMITE_DESCOMPRIMIDO = 12 * 1024 * 1024


def leer(nombre: str, contenido: bytes):
    extension = PurePath(nombre).suffix.lower()
    if extension not in {".txt", ".csv", ".xlsx"}:
        raise ValueError("Elige un archivo TXT, CSV o Excel (.xlsx).")
    if not contenido:
        raise ValueError("El archivo está vacío.")
    if len(contenido) > LIMITE_ARCHIVO:
        raise ValueError("El archivo supera el límite de 2 MB.")
    if extension == ".xlsx":
        return "xlsx", leer_excel(contenido)
    try:
        texto = contenido.decode("utf-16" if contenido.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
    except UnicodeDecodeError:
        texto = contenido.decode("cp1252", errors="replace")
    if "\x00" in texto or "\ufffd" in texto:
        raise ValueError("Guarda la lista como texto en UTF-8 o usa un archivo XLSX.")
    if len(texto) > 15000:
        raise ValueError("La lista supera los 15 000 caracteres.")
    return ("csv" if extension == ".csv" else "texto"), texto


def leer_excel(contenido):
    try:
        with ZipFile(BytesIO(contenido)) as zip_excel:
            elementos = zip_excel.infolist()
            if (len(elementos) > 200 or sum(e.file_size for e in elementos) > LIMITE_DESCOMPRIMIDO
                    or any(e.flag_bits & 1 for e in elementos)):
                raise ValueError("El archivo Excel es demasiado grande o está protegido.")
            if len({e.filename for e in elementos}) != len(elementos):
                raise ValueError("El archivo Excel contiene entradas duplicadas.")
        libro = load_workbook(BytesIO(contenido), read_only=True, data_only=False, keep_links=False)
        try:
            hoja = next((h for h in libro.worksheets if h.sheet_state == "visible"), None)
            if hoja is None:
                raise ValueError("El archivo Excel debe contener una hoja visible.")
            if (hoja.max_row or 0) > 10000 or (hoja.max_column or 0) > 64:
                raise ValueError("Usa una hoja de Excel con solo las columnas de la plantilla.")
            hoja.reset_dimensions()
            lineas = []
            for numero, celdas in enumerate(hoja.iter_rows(max_row=10001, max_col=64, values_only=True), 1):
                valores = [str(celda).strip() if celda is not None else "" for celda in celdas]
                if not any(valores):
                    continue
                if numero > 10000:
                    raise ValueError("Coloca las invitaciones al inicio de la hoja de Excel.")
                while len(valores) > 3 and not valores[-1]:
                    valores.pop()
                lineas.append((numero, valores))
                if len(lineas) > 26:
                    raise ValueError("Cada lote admite de 1 a 25 filas de personas.")
            return lineas
        finally:
            libro.close()
    except (BadZipFile, InvalidFileException, KeyError, OSError, ParseError, DefusedXmlException,
            TypeError, IndexError, OverflowError, RuntimeError) as error:
        raise ValueError("No pudimos leer el Excel. Vuelve a guardarlo como .xlsx.") from error
