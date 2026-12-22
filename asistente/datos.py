"""Lectura del paquete oficial.

Detalles de formato verificados en el paquete:
- notas_clinicas.csv y etiquetas.csv: UTF-8 sin BOM, fin de línea CRLF (se lee con newline="").
- codigos_n231/*.csv: formato oficial MINSAL, UTF-8 con BOM, separador ";" (se lee con utf-8-sig).
El texto de la nota nunca se modifica: todas las posiciones (offsets) se calculan sobre él.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from .configuracion import RUTA_DATOS


@dataclass(frozen=True)
class Nota:
    nota_id: str
    paciente_id: str
    tipo_identificador: str
    sexo_biologico_codigo: str
    medico_id: str
    texto: str


def leer_notas(ruta: Path) -> list[Nota]:
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        notas = []
        for fila in csv.DictReader(f):
            notas.append(Nota(
                nota_id=fila["nota_id"].strip(),
                paciente_id=fila["paciente_id"].strip(),
                tipo_identificador=fila["tipo_identificador"].strip(),
                sexo_biologico_codigo=fila["sexo_biologico_codigo"].strip(),
                medico_id=fila["medico_id"].strip(),
                texto=fila["texto"],
            ))
    return notas


def leer_etiquetas(ruta: Path) -> dict[str, dict[str, str]]:
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        return {fila["nota_id"].strip(): {k: v.strip() for k, v in fila.items()} for fila in csv.DictReader(f)}


def leer_lista_n231(nombre_archivo: str, ruta_datos: Path = RUTA_DATOS) -> dict[str, str]:
    """Lista oficial N°231 (Código;Valor)."""
    with open(ruta_datos / "codigos_n231" / nombre_archivo, encoding="utf-8-sig", newline="") as f:
        return {fila["Código"].strip(): fila["Valor"].strip() for fila in csv.DictReader(f, delimiter=";")}


def codigos_n231(ruta_datos: Path = RUTA_DATOS) -> tuple[dict[str, str], dict[str, str]]:
    return (leer_lista_n231("sexo_biologico_v1.0.0.csv", ruta_datos),
            leer_lista_n231("tipo_identificador_v1.0.0.csv", ruta_datos))
