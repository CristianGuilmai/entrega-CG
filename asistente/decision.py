"""Regla de decisión (R4/R5) y modelo de priorización.

Precedencia: no_candidato > revisar > candidato.
- no_candidato: alguna inclusión no se cumple o alguna exclusión se cumple (aunque falten otros datos:
  un motivo cierto para descartar no depende de lo que falte).
- revisar: no hay motivo para descartar, pero algún criterio quedó sin información.
- candidato: las tres inclusiones se cumplen y ninguna exclusión se da (no_aplica no bloquea).

Prioridad para el médico:
1 = posible candidato (aviso)            2 = revisar, falta 1 dato (aviso pidiendo ese dato)
3 = revisar, faltan 2 o más datos (aviso) 4 = no candidato (sin aviso; queda en la auditoría)
"""
from __future__ import annotations

from dataclasses import dataclass

from .extractor import CRITERIOS, EXCLUSIONES, INCLUSIONES, Evaluacion

RESULTADOS = ("candidato", "no_candidato", "revisar")
ETIQUETA_RESULTADO = {"candidato": "posible candidato", "no_candidato": "no candidato", "revisar": "revisar"}


@dataclass(frozen=True)
class Decision:
    resultado: str
    prioridad: int
    descartan: tuple[str, ...]   # criterios que descartan
    faltan: tuple[str, ...]      # criterios sin información

    @property
    def requiere_aviso(self) -> bool:
        return self.resultado in ("candidato", "revisar")


def decidir(criterios: dict[str, Evaluacion]) -> Decision:
    descartan = tuple([c for c in INCLUSIONES if criterios[c].estado == "no_cumple"] +
                      [c for c in EXCLUSIONES if criterios[c].estado == "cumple"])
    faltan = tuple(c for c in CRITERIOS if criterios[c].estado == "sin_info")
    if descartan:
        return Decision("no_candidato", 4, descartan, faltan)
    if faltan:
        return Decision("revisar", 2 if len(faltan) == 1 else 3, (), faltan)
    return Decision("candidato", 1, (), ())
