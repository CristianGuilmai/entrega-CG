"""Utilidades de texto: segmentación con posiciones, fechas difusas y números con coma decimal."""
from __future__ import annotations

import calendar
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation

MESES = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8,
    "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}
PATRON_MES = "(?:" + "|".join(MESES) + ")"
NUMEROS_PALABRA = {
    "un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
    "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12,
}
PATRON_CANTIDAD = r"(?:\d{1,2}|" + "|".join(NUMEROS_PALABRA) + ")"

# Una oración termina en . ! ? seguido de espacio. El punto decimal ("7.5") no corta.
_FIN_ORACION = re.compile(r"(?<=[.!?])\s+")
# Un ámbito (cláusula) termina en coma o punto y coma seguidos de espacio. La coma decimal ("7,6") no corta.
_FIN_AMBITO = re.compile(r",\s+|;\s*")
# Encabezado de sección al inicio de una cláusula ("Medicamentos: ...", "Exámenes recientes: ...").
_ENCABEZADO = re.compile(r"([A-ZÁÉÍÓÚÑ][^\W\d_]*(?:\s+[^\W\d_]+){0,3}):\s+")
_NEGACION_EN_ENCABEZADO = re.compile(r"\b(?:no|sin|niega)\b", re.IGNORECASE)


@dataclass(frozen=True)
class Tramo:
    inicio: int
    fin: int

    def contiene(self, pos: int) -> bool:
        return self.inicio <= pos < self.fin


def _recortar(texto: str, inicio: int, fin: int) -> Tramo:
    while inicio < fin and texto[inicio].isspace():
        inicio += 1
    while fin > inicio and (texto[fin - 1].isspace() or texto[fin - 1] in ".!?"):
        fin -= 1
    return Tramo(inicio, fin)


def oraciones(texto: str) -> list[Tramo]:
    tramos, inicio = [], 0
    for m in _FIN_ORACION.finditer(texto):
        tramos.append(_recortar(texto, inicio, m.start()))
        inicio = m.end()
    tramos.append(_recortar(texto, inicio, len(texto)))
    return [t for t in tramos if t.fin > t.inicio]


def ambitos(texto: str) -> list[Tramo]:
    """Cláusulas de cada oración. Es el alcance para negaciones y la unidad de cita."""
    resultado = []
    for o in oraciones(texto):
        inicio = o.inicio
        for m in _FIN_AMBITO.finditer(texto, o.inicio, o.fin):
            resultado.append(_recortar(texto, inicio, m.start()))
            inicio = m.end()
        resultado.append(_recortar(texto, inicio, o.fin))
    return [t for t in resultado if t.fin > t.inicio]


def tramo_que_contiene(tramos: list[Tramo], pos: int) -> Tramo | None:
    for t in tramos:
        if t.contiene(pos):
            return t
    return None


def sin_encabezado(texto: str, t: Tramo) -> Tramo:
    """Quita un encabezado de sección corto ("Medicamentos: ") para que la cita vaya al grano."""
    m = _ENCABEZADO.match(texto, t.inicio, t.fin)
    if m and not _NEGACION_EN_ENCABEZADO.search(m.group(1)) and m.end() < t.fin:
        return Tramo(m.end(), t.fin)
    return t


def unir(a: Tramo, b: Tramo) -> Tramo:
    return Tramo(min(a.inicio, b.inicio), max(a.fin, b.fin))


# ----------------------------------------------------------------------------------- fechas
@dataclass(frozen=True)
class Intervalo:
    """Una fecha conocida solo con precisión de mes o de año es un intervalo de días posibles."""
    desde: date
    hasta: date


def intervalo_mes(mes: int, anio: int) -> Intervalo:
    return Intervalo(date(anio, mes, 1), date(anio, mes, calendar.monthrange(anio, mes)[1]))


def intervalo_anio(anio: int) -> Intervalo:
    return Intervalo(date(anio, 1, 1), date(anio, 12, 31))


def restar_meses(d: date, meses: int) -> date:
    total = d.year * 12 + (d.month - 1) - meses
    anio, mes = divmod(total, 12)
    mes += 1
    return date(anio, mes, min(d.day, calendar.monthrange(anio, mes)[1]))


def anios_cumplidos(desde: date, hasta: date) -> int:
    return hasta.year - desde.year - ((hasta.month, hasta.day) < (desde.month, desde.day))


def cantidad(palabra_o_numero: str) -> int:
    p = palabra_o_numero.lower()
    return NUMEROS_PALABRA[p] if p in NUMEROS_PALABRA else int(p)


def intervalo_hace(n: int, unidad: str, ancla: date) -> Intervalo:
    """"hace N años" se interpreta como el intervalo [ancla − (N+1) unidades, ancla − N unidades]."""
    meses = n * 12 if unidad.lower().startswith("a") else n
    paso = 12 if unidad.lower().startswith("a") else 1
    return Intervalo(restar_meses(ancla, meses + paso), restar_meses(ancla, meses))


_FECHA_NOTA = re.compile(rf"\b(\d{{1,2}}) de ({PATRON_MES}) de (\d{{4}})\b", re.IGNORECASE)


def fecha_de_la_nota(texto: str) -> date | None:
    """Primera fecha completa de la nota ("Control ambulatorio del 2 de diciembre de 2026")."""
    m = _FECHA_NOTA.search(texto)
    if not m:
        return None
    try:
        return date(int(m.group(3)), MESES[m.group(2).lower()], int(m.group(1)))
    except ValueError:
        return None


# ----------------------------------------------------------------------------------- números
def decimal_es(valor: str) -> Decimal | None:
    """'7,6' o '7.6' -> Decimal('7.6')."""
    try:
        return Decimal(valor.replace(",", "."))
    except InvalidOperation:
        return None


# Lo que sigue a un entero cuando el número quedó partido al escribirlo. Los casos dudosos exigen la unidad detrás.
_UNIDAD = r"\s*(?:%|mmol|ml\b)"
_DECIMAL_PARTIDO = re.compile(rf"(?:\s+[.,](?=\d)|['’´`·](?=\d)|\s*[.,]\s+(?=\d{{1,2}}{_UNIDAD}))(\d{{1,2}})(?!\d)", re.IGNORECASE)
_DIGITOS_PARTIDOS = re.compile(rf"\s(\d{{1,2}})(?={_UNIDAD}|\s*a[ñn]os\b)", re.IGNORECASE)


def lecturas(texto: str, inicio: int, fin: int) -> tuple[list[str], int]:
    """Lecturas posibles del número texto[inicio:fin], y dónde termina de verdad.

    «7 ,8 %», «7, 8 %» y «7'8» pueden ser 7 o 7,8; «6 5 mL/min» puede ser 6, 6,5 o 65. Si no hay señal de que el número
    esté partido, hay una sola lectura."""
    entero = texto[inicio:fin]
    if not entero.isdigit():
        return [entero.replace(".", ",")], fin
    m = _DECIMAL_PARTIDO.match(texto, fin)
    if m:
        return [entero, f"{entero},{m.group(1)}"], m.end()
    m = _DIGITOS_PARTIDOS.match(texto, fin) if len(entero) == 1 else None
    if m:
        return [entero, f"{entero},{m.group(1)}", entero + m.group(1)], m.end()
    return [entero], fin


def formato_es(valor: Decimal) -> str:
    return format(valor.normalize(), "f").replace(".", ",")
