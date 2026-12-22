"""La ficha que ve el médico: un resumen de los eventos de traza.trazar().

Sale de la misma traza que dibuja el árbol, no de una segunda corrida: las dos pestañas de la pantalla no pueden decir
cosas distintas sobre la misma nota. Tampoco trae valores de datos personales, porque la traza no los trae.
"""
from __future__ import annotations

from collections.abc import Iterable

from .extractor import CRITERIOS


def _lectura_ia(etapas: dict[str, dict], por_criterio: dict[str, dict[str, dict]]) -> dict | None:
    """Qué hizo el modelo con esta nota. None si no la leyó."""
    if not etapas["salida"]["doble_lectura"]:
        return None
    respuesta, grupos = etapas["lector_b_respuesta"], {"citas": [], "sin_mencion": [], "descartadas": []}
    for c, leido in por_criterio.items():
        v = leido["verificacion"]
        if v["evaluacion"]["estado"] == "no_aplica":            # lo decide el código por sexo o edad, no el modelo
            continue
        grupos["descartadas" if v["rechazo"] else "citas" if v["usada"] else "sin_mencion"].append(c)
    return {"modelo": etapas["lector_b_envio"]["modelo"], "segundos": respuesta["segundos"],
            "en_vivo": respuesta["origen"] == "en vivo", "sin_ia": etapas["decision"]["sin_ia"], **grupos}


def ficha(eventos: Iterable[dict]) -> dict:
    etapas: dict[str, dict] = {}
    por_criterio: dict[str, dict[str, dict]] = {c: {} for c in CRITERIOS}
    for e in eventos:
        (por_criterio[e["criterio"]] if e["criterio"] else etapas)[e["etapa"]] = e["datos"]

    criterios = []
    for c in CRITERIOS:
        leido = por_criterio[c]
        adjudicado = leido.get("adjudicacion")
        fila = dict(adjudicado["final"] if adjudicado else leido["lector_a"], via=adjudicado["via"] if adjudicado else None)
        if adjudicado and adjudicado["via"] != "coinciden":          # el médico ve las dos lecturas si no dijeron lo mismo
            fila["lecturas"] = {"reglas": leido["lector_a"], "modelo": leido["verificacion"]["evaluacion"]}
        criterios.append(fila)

    entrada, privacidad, decision, aviso = (etapas[k] for k in ("entrada", "privacidad", "decision", "aviso"))
    codigo, sexo = entrada["sexo"].split(" = ", 1)
    final = {f["criterio"]: f for f in criterios}
    return {
        "nota_id": entrada["nota_id"], "paciente": etapas["identificador"]["paciente"], "medico_id": entrada["medico_id"],
        "sexo": sexo, "sexo_codigo": codigo, "edad": final["edad"]["valor"], "cie10": final["diagnostico"]["cie10"],
        "resultado": decision["resultado"], "etiqueta": decision["etiqueta"], "prioridad": decision["prioridad"],
        "descartan": decision["descartan"], "faltan": decision["faltan"], "alertas": decision["alertas"],
        "aviso": {k: aviso[k] for k in ("texto", "palabras", "limite")} if aviso["texto"] else None,
        "criterios": criterios,
        "texto_tapado": entrada["texto_tapado"], "texto_sanitizado": privacidad["texto_sanitizado"],
        "datos_ocultos": [{k: s[k] for k in ("tipo", "inicio", "fin")} for s in privacidad["datos_ocultos"]],
        "ia": _lectura_ia(etapas, por_criterio), "error_ia": etapas.get("lector_b_respuesta", {}).get("error"),
    }
