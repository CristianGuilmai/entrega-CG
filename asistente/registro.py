"""Registro de la acción del médico (R7): si vio el aviso, aceptó evaluar o descartó.

Es un CSV solo de anexar: nunca se borra ni se reescribe una fila. Estados por paciente:
    pendiente -> visto -> acepto_evaluar | descarto
"acepto_evaluar" y "descarto" son finales; para cambiarlos hay que registrar una corrección explícita.
El motivo de un descarte es obligatorio y pasa por el escudo de privacidad: si trae datos personales, se rechaza.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .privacidad import detectar

ACCIONES = ("visto", "acepto_evaluar", "descarto")
FINALES = ("acepto_evaluar", "descarto")
COLUMNAS = ("fecha_hora", "paciente", "medico_id", "accion", "motivo", "correccion")
# Los ofrece la pantalla para no tener que escribir. También pasan por el escudo, como cualquier otro motivo.
MOTIVOS_FRECUENTES = ("No quiere participar", "Vive lejos y no puede viajar", "Otra enfermedad lo impide",
                      "Hay un examen más nuevo fuera de rango")


class ErrorRegistro(ValueError):
    pass


@dataclass(frozen=True)
class Accion:
    fecha_hora: str
    paciente: str
    medico_id: str
    accion: str
    motivo: str
    correccion: bool


def leer(ruta: Path) -> list[Accion]:
    if not ruta.exists():
        return []
    with open(ruta, encoding="utf-8", newline="") as f:
        return [Accion(r["fecha_hora"], r["paciente"], r["medico_id"], r["accion"], r["motivo"], r["correccion"] == "si")
                for r in csv.DictReader(f)]


def ultimas(ruta: Path) -> dict[str, Accion]:
    """La última acción de cada paciente: la que vale."""
    return {a.paciente: a for a in leer(ruta)}


def estados(ruta: Path, pacientes_con_aviso: list[str]) -> dict[str, str]:
    return {p: "pendiente" for p in pacientes_con_aviso} | {p: a.accion for p, a in ultimas(ruta).items()}


def validar(paciente: str, accion: str, medico_id: str, motivo: str = "", pacientes_con_aviso: list[str] | None = None,
            previa: Accion | None = None, correccion: bool = False, ahora: datetime | None = None) -> Accion:
    """Aplica todas las reglas del registro y devuelve la fila que se anotaría. No escribe nada."""
    accion = accion.strip().lower()
    motivo = " ".join(motivo.split())
    if accion not in ACCIONES:
        raise ErrorRegistro(f"Acción desconocida: {accion}. Use una de: {', '.join(ACCIONES)}.")
    if pacientes_con_aviso is not None and paciente not in pacientes_con_aviso:
        raise ErrorRegistro(f"{paciente} no tiene un aviso (solo se registran acciones sobre avisos enviados).")
    if accion == "descarto" and not motivo:
        raise ErrorRegistro("Para descartar hay que indicar un motivo clínico.")
    if motivo and detectar(motivo):
        raise ErrorRegistro("El motivo parece contener datos personales (nombre, teléfono, correo o RUT). "
                            "Escríbalo sin ellos y use solo el código del paciente.")
    if previa and previa.accion in FINALES and not correccion:
        raise ErrorRegistro(f"{paciente} ya quedó como «{previa.accion}». Para cambiarlo hay que corregir el registro "
                            "(en la consola, con --corregir).")
    return Accion((ahora or datetime.now()).isoformat(timespec="seconds"), paciente, medico_id, accion, motivo, correccion)


def registrar(ruta: Path, paciente: str, accion: str, medico_id: str, motivo: str = "",
              pacientes_con_aviso: list[str] | None = None, correccion: bool = False,
              ahora: datetime | None = None) -> Accion:
    fila = validar(paciente, accion, medico_id, motivo, pacientes_con_aviso, ultimas(ruta).get(paciente), correccion, ahora)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    nuevo = not ruta.exists()
    with open(ruta, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(COLUMNAS)
        w.writerow([fila.fecha_hora, fila.paciente, fila.medico_id, fila.accion, fila.motivo, "si" if correccion else "no"])
    return fila
