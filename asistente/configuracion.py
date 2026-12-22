"""Rutas del proyecto y configuración declarativa del estudio (config/EST-01.json)."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RUTA_CONFIG = RAIZ / "config" / "EST-01.json"
RUTA_DATOS = RAIZ / "data" / "03_estudios_clinicos"
RUTA_NOTAS = RUTA_DATOS / "notas_clinicas.csv"
RUTA_ETIQUETAS = RUTA_DATOS / "etiquetas.csv"
RUTA_SALIDA = RAIZ / "outputs"
RUTA_REGISTRO = RAIZ / "registro" / "acciones_medico.csv"


@dataclass(frozen=True)
class Estudio:
    codigo: str
    fecha_referencia: date
    edad_min: int
    edad_max: int
    diagnostico_min_anios: int
    hba1c_min: Decimal
    hba1c_max: Decimal
    embarazo_no_aplica_si_hombre: bool
    embarazo_no_aplica_sobre_edad: int
    vfg_grave_menor_a: Decimal
    otro_estudio_meses: int
    cie10_dm2: str
    cie10_dm1: str
    aviso_max_palabras: int


def cargar_estudio(ruta: Path = RUTA_CONFIG) -> Estudio:
    d = json.loads(ruta.read_text(encoding="utf-8"))
    inc, exc = d["inclusion"], d["exclusion"]
    return Estudio(
        codigo=d["estudio"],
        fecha_referencia=date.fromisoformat(d["fecha_referencia"]),
        edad_min=inc["edad"]["min"],
        edad_max=inc["edad"]["max"],
        diagnostico_min_anios=inc["diagnostico_dm2"]["min_anios"],
        hba1c_min=Decimal(str(inc["hba1c_porcentaje"]["min"])),
        hba1c_max=Decimal(str(inc["hba1c_porcentaje"]["max"])),
        embarazo_no_aplica_si_hombre=exc["embarazo"]["no_aplica_si_hombre"],
        embarazo_no_aplica_sobre_edad=exc["embarazo"]["no_aplica_si_edad_mayor_a"],
        vfg_grave_menor_a=Decimal(str(exc["renal"]["vfg_grave_menor_a"])),
        otro_estudio_meses=exc["otro_estudio"]["ventana_meses"],
        cie10_dm2=inc["diagnostico_dm2"]["cie10"],
        cie10_dm1=d["cie10_otros"]["diabetes_tipo_1"],
        aviso_max_palabras=d["aviso"]["max_palabras"],
    )
