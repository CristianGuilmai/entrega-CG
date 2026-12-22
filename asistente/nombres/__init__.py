"""Motor de nombres: encuentra nombres de persona que ninguna lista conoce y que no traen un disparador delante.

`sellar(texto)` es lo que usa privacidad.py. Cómo funciona por dentro: docs/motor_de_nombres.md.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from .motor import Analisis, Motor, Token
from .vocabulario import DESCONOCIDA

__all__ = ["Analisis", "Motor", "Sello", "Token", "cargar_motor", "sellar"]


@dataclass(frozen=True)
class Sello:
    inicio: int
    fin: int
    por_que: tuple[tuple[str, int], ...]     # qué sumó y qué restó; son textos fijos, nunca palabras de la nota


@lru_cache(maxsize=1)
def cargar_motor() -> Motor:
    """El vocabulario se carga una sola vez, la primera vez que se usa."""
    return Motor()


def sellar(texto: str) -> list[Sello]:
    """Palabras que hay que ocultar: las que son nombre y, ante la duda, las que además llevan mayúscula.

    En una nota escrita toda en mayúsculas o toda en minúsculas la mayúscula no dice nada: ahí la duda no se oculta, porque
    se taparía buena parte de la nota. Una palabra escrita ENTERA en mayúsculas dentro de una nota normal solo se oculta en la
    duda si no está en ningún vocabulario."""
    a = cargar_motor().analizar(texto)
    mixta = not a.gritada and any(c.islower() for c in texto) and any(c.isupper() for c in texto)
    return [Sello(t.inicio, t.fin, tuple(t.motivos)) for t in a.tokens if t.es_palabra and (t.decision == "nombre"
            or t.decision == "duda" and mixta and t.capital and (not t.texto.isupper() or t.nivel == DESCONOCIDA))]
