"""Aviso al médico tratante (R7 / CA6).

- Máximo 60 palabras, contadas de dos formas y respetando la más estricta: separadas por espacios
  (como un procesador de texto) y como secuencias alfanuméricas ("PAC-001" cuenta 2).
- Solo usa el código del paciente (PAC-###). Nunca nombre, teléfono, correo ni RUT.
- Dice qué criterios se cumplen y cuáles faltan. No contacta al paciente: el aviso es solo para el médico.
Si una versión supera el límite, se usa otra más breve. Nunca se corta una frase a la mitad.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .decision import Decision
from .extractor import CRITERIOS, Evaluacion

MAX_PALABRAS = 60

_FALTA = {
    "edad": "edad", "diagnostico": "fecha del diagnóstico de DM2", "hba1c": "valor de HbA1c",
    "embarazo": "embarazo (test)", "renal": "VFG", "insulina": "uso de insulina",
    "otro_estudio": "participación en otro estudio (6 meses)",
}
_FALTA_CORTO = {
    "edad": "edad", "diagnostico": "fecha DM2", "hba1c": "HbA1c", "embarazo": "embarazo", "renal": "VFG",
    "insulina": "insulina", "otro_estudio": "otro estudio",
}


def _falta(c: str, e: Evaluacion) -> str:
    if c == "diagnostico" and not (e.valor or "").startswith("DM2"):
        return "diagnóstico de DM2 con fecha"
    return _FALTA[c]


@dataclass(frozen=True)
class Aviso:
    paciente: str
    medico_id: str
    prioridad: int
    texto: str

    @property
    def palabras(self) -> int:
        return contar_palabras(self.texto)


def contar_palabras(texto: str) -> int:
    return max(len(texto.split()), len(re.findall(r"\w+", texto)))


def _logro(c: str, e: Evaluacion) -> str | None:
    """Frase corta para un criterio que está bien (inclusión cumplida o exclusión ausente)."""
    if e.estado == "no_aplica":
        return "embarazo no aplica"
    if c == "edad" and e.estado == "cumple":
        return f"edad {e.valor.split()[0]}" if e.valor else "edad"
    if c == "diagnostico" and e.estado == "cumple":
        return e.valor or "DM2"
    if c == "hba1c" and e.estado == "cumple":
        return e.valor or "HbA1c"
    if c == "embarazo" and e.estado == "no_cumple":
        return "sin embarazo"
    if c == "renal" and e.estado == "no_cumple":
        return e.valor if e.valor and e.valor.startswith("VFG") else "VFG ≥30"
    if c == "insulina" and e.estado == "no_cumple":
        return "sin insulina"
    if c == "otro_estudio" and e.estado == "no_cumple":
        return "sin otro estudio"
    return None


def _versiones(paciente: str, estudio: str, decision: Decision, criterios: dict[str, Evaluacion],
               por_modelo: tuple[str, ...] = ()) -> list[str]:
    logros = [x for c in CRITERIOS if (x := _logro(c, criterios[c])) and x != "embarazo no aplica"]
    if criterios["embarazo"].estado == "no_aplica":
        logros[-1:] = [f"{logros[-1]}; embarazo no aplica"] if logros else ["embarazo no aplica"]
    faltan = list(decision.faltan)
    cierre = "Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente."
    cierre_corto = "Usted decide. No se contacta al paciente."
    cumple = f"Cumple: {', '.join(logros)}." if logros else "Ningún criterio confirmado."
    # Un dato que solo leyó el modelo (las reglas no lo resolvieron) se dice en el aviso mismo, en todas las versiones.
    if por_modelo:
        cumple += f" Confirme {', '.join(_FALTA_CORTO[c] for c in por_modelo)}: lo leyó solo el modelo."
    if decision.resultado == "candidato":
        cabeza = f"{estudio}: {paciente} es posible candidato."
        aviso_modelo = cumple[cumple.index(" Confirme"):] if por_modelo else ""
        return [f"{cabeza} {cumple} Falta: nada. {cierre}",
                f"{cabeza} {cumple} {cierre_corto}",
                f"{cabeza} Cumple todos los criterios.{aviso_modelo} {cierre_corto}"]
    n = len(faltan)
    cabeza = f"{estudio}: {paciente} para revisar, falta{'n' if n > 1 else ''} {n} dato{'s' if n > 1 else ''}."
    largo = "; ".join(_falta(c, criterios[c]) for c in faltan)
    corto = ", ".join(_FALTA_CORTO[c] for c in faltan)
    sugerencia = " Con ese dato podría ser candidato." if n == 1 else ""
    aviso_modelo = cumple[cumple.index(" Confirme"):] if por_modelo else ""
    return [f"{cabeza} {cumple} Falta: {largo}.{sugerencia} {cierre}",
            f"{cabeza} {cumple} Falta: {corto}. {cierre_corto}",
            f"{cabeza} Falta: {corto}.{aviso_modelo} {cierre_corto}"]


def generar_aviso(paciente: str, medico_id: str, estudio: str, decision: Decision,
                  criterios: dict[str, Evaluacion], max_palabras: int = MAX_PALABRAS,
                  por_modelo: tuple[str, ...] = ()) -> Aviso | None:
    """por_modelo: criterios que resolvió solo el modelo (vía completa_modelo); el aviso pide confirmarlos."""
    if not decision.requiere_aviso:
        return None
    for texto in _versiones(paciente, estudio, decision, criterios, por_modelo):
        if contar_palabras(texto) <= max_palabras:
            return Aviso(paciente, medico_id, decision.prioridad, texto)
    raise ValueError(f"No se pudo generar un aviso de {max_palabras} palabras o menos para {paciente}.")
