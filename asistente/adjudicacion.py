"""Doble lectura con adjudicación, tal como lo piden las bases.

- R5: «Ante la duda se prefiere "revisar". Un candidato etiquetado nunca puede quedar como "no candidato".»
- R3: las citas del modelo ya llegan verificadas (lector_modelo.py); las que no se pudieron verificar no cuentan.

El lector A (reglas) y el lector B (modelo local) leen por separado la misma nota sanitizada; B no ve lo que dijo A.
Por criterio:

| Lector A (reglas)   | Lector B (modelo)            | Resultado                                          | Vía                       |
|---------------------|------------------------------|----------------------------------------------------|---------------------------|
| X                   | X (o ambos favorables)       | X                                                  | coinciden                 |
| decide              | sin dato o no verificable    | lo de A                                            | solo_reglas               |
| sin dato            | decide y NO descarta         | lo de B, marcado «lo leyó la IA»                   | completa_modelo           |
| sin dato            | decide y descartaría         | sin información, con la cita de B: B no descarta solo | modelo_no_descarta_solo |
| decide              | decide otra cosa             | sin información, con las dos citas: duda → revisar | discrepan                 |
| dato contradictorio | decide y NO descarta         | sin información: B no resuelve solo una contradicción | discrepan              |

Si ninguno lo resuelve pero solo B encontró la frase, se muestra esa frase: decir «la nota no lo dice» sería falso.
«Dato contradictorio» es una nota que dice dos cosas a la vez («VFG 34» y «dializada»), un número partido o imposible,
o una pregunta («usa insulina? no»). Consecuencia: el modelo nunca descarta a nadie por sí solo, nunca aprueba lo que la
nota contradice y, en el peor caso, agrega trabajo humano.
"""
from __future__ import annotations

from dataclasses import replace

from .extractor import Cita, Evaluacion

VIAS = ("coinciden", "solo_reglas", "completa_modelo", "modelo_no_descarta_solo", "discrepan")
DESCRIPCION_VIA = {
    "coinciden": "las dos lecturas coinciden",
    "solo_reglas": "decidieron las reglas; el modelo no tenía el dato o su lectura no se pudo verificar",
    "completa_modelo": "el modelo aportó un dato que las reglas no resolvieron (no descarta)",
    "modelo_no_descarta_solo": "el modelo ve una posible exclusión que las reglas no confirman: queda para revisar",
    "discrepan": "las lecturas no coinciden: queda para revisar",
}


def favorable(e: Evaluacion) -> bool:
    """El criterio no impide la inclusión: inclusión cumplida, exclusión ausente o que no aplica."""
    return e.estado == "no_aplica" or (e.tipo == "inclusion" and e.estado == "cumple") or \
        (e.tipo == "exclusion" and e.estado == "no_cumple")


def desfavorable(e: Evaluacion) -> bool:
    """El criterio descarta: inclusión no cumplida o exclusión presente."""
    return (e.tipo == "inclusion" and e.estado == "no_cumple") or (e.tipo == "exclusion" and e.estado == "cumple")


def _decide(e: Evaluacion) -> bool:
    return e.estado != "sin_info"


def unir_citas(*grupos: tuple[Cita, ...]) -> tuple[Cita, ...]:
    """Une citas sin repetir y sin solapes (se queda con la primera que cubre cada tramo)."""
    salida: list[Cita] = []
    for grupo in grupos:
        for c in grupo:
            if not any(c.inicio < s.fin and s.inicio < c.fin for s in salida):
                salida.append(c)
    return tuple(salida)


def adjudicar(reglas: Evaluacion, modelo: Evaluacion) -> tuple[Evaluacion, str]:
    """Evaluación final de un criterio y la vía por la que se llegó (ver la tabla del módulo)."""
    if reglas.estado == modelo.estado or (favorable(reglas) and favorable(modelo)):
        if not _decide(reglas) and modelo.citas and not reglas.citas:
            return replace(modelo, motivo=f"{modelo.motivo} Lo leyó la IA.", cie10=reglas.cie10 or modelo.cie10), "coinciden"
        return reglas, "coinciden"
    if not _decide(modelo):
        return reglas, "solo_reglas"
    if not _decide(reglas):
        if favorable(modelo) and reglas.conflicto:
            return replace(reglas, motivo=f"{reglas.motivo} La IA lee: {modelo.motivo} Revisar.",
                           citas=unir_citas(reglas.citas, modelo.citas)), "discrepan"
        if favorable(modelo):
            return replace(modelo, motivo=f"{modelo.motivo} Lo leyó la IA: las reglas no lo resolvieron."), \
                "completa_modelo"
        return Evaluacion(reglas.criterio, "sin_info",
                          f"Posible exclusión según la IA: {modelo.motivo} Las reglas no la confirman: "
                          "revisar antes de descartar.",
                          unir_citas(reglas.citas, modelo.citas), reglas.valor, reglas.cie10 or modelo.cie10), \
            "modelo_no_descarta_solo"
    return Evaluacion(reglas.criterio, "sin_info",
                      f"Las lecturas no coinciden. Reglas: {reglas.motivo} IA: {modelo.motivo} Revisar.",
                      unir_citas(reglas.citas, modelo.citas), reglas.valor, reglas.cie10 or modelo.cie10), "discrepan"
