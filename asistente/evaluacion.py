"""Evaluación (R8 / CA1 / CA7): asistente frente a reglas simples de palabras clave.

Métrica principal (justificación en el README): los errores no cuestan lo mismo.
- Perder un candidato (candidato -> no_candidato) es lo peor: el paciente nunca llega al médico. R5 lo prohíbe.
- Un falso candidato cuesta unos minutos del médico, que revisa la evidencia y descarta.
- Mandar a «revisar» cuesta buscar un dato.
Por eso se informan, en este orden: candidatos perdidos (debe ser 0), costo ponderado de errores,
exactitud, F1 macro, matriz de confusión y exactitud por criterio (7 x 30 = 210 decisiones).

Líneas base:
- B0, «regla simple»: palabras clave sin negación. Es la regla que pide R8.
- B1, «regla simple mejorada»: palabras clave + negación básica + umbrales numéricos. Sirve para medir
  cuánto aporta el asistente frente a una regla razonable, no solo frente a una ingenua.

Ablación de la doble lectura: además del asistente final se mide cada lector por separado (solo reglas,
solo modelo con sus citas verificadas), con la misma regla de decisión.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .adjudicacion import VIAS
from .configuracion import Estudio
from .datos import Nota
from .decision import RESULTADOS, decidir
from .extractor import CRITERIOS
from .llm import VERSION_PROMPT, ConfigLLM, LectorModelo
from .pipeline import ResultadoNota, procesar

# Costo de cada tipo de error (fila = real, columna = predicho). Diagonal = 0.
COSTO = {
    ("candidato", "no_candidato"): 10, ("candidato", "revisar"): 1,
    ("no_candidato", "candidato"): 3, ("no_candidato", "revisar"): 1,
    ("revisar", "candidato"): 3, ("revisar", "no_candidato"): 5,
}


def regla_b0(texto: str) -> str:
    """Regla simple de palabras clave, sin negación (lo que haría una búsqueda ingenua)."""
    if re.search(r"insulina|embarazo|estudio|tipo 1", texto, re.IGNORECASE):
        return "no_candidato"
    return "candidato" if re.search(r"HbA1c|hemoglobina glicosilada", texto, re.IGNORECASE) else "revisar"


def regla_b1(texto: str) -> str:
    """Palabras clave + negación básica + umbrales numéricos. No lee fechas ni contexto."""
    t = texto.lower()
    insulina_negada = re.search(r"\b(?:sin|no usa|niega)\b[^.]{0,20}insulina", t)
    if ("insulina" in t and not insulina_negada) or re.search(r"cursa embarazo|participa actualmente", t) \
            or "tipo 1" in t:
        return "no_candidato"
    hba1c = re.search(r"(?:hba1c|hemoglobina glicosilada)\s*(\d+(?:[.,]\d+)?)", t)
    edad = re.search(r"de (\d+) años", t)
    if not hba1c or not edad:
        return "revisar"
    valor, anios = float(hba1c.group(1).replace(",", ".")), int(edad.group(1))
    vfg = re.search(r"vfg estimada (\d+)", t)
    if not 7.5 <= valor <= 10 or not 40 <= anios <= 75 or (vfg and int(vfg.group(1)) < 30):
        return "no_candidato"
    return "candidato"


@dataclass
class Metricas:
    nombre: str
    n: int
    aciertos: int
    candidatos_perdidos: list[str]
    costo: int
    f1_macro: float
    matriz: dict[str, dict[str, int]]
    errores: list[tuple[str, str, str]]   # (nota_id, real, predicho)

    @property
    def exactitud(self) -> float:
        return self.aciertos / self.n if self.n else 0.0

    def a_dict(self) -> dict:
        return {"nombre": self.nombre, "n": self.n, "aciertos": self.aciertos, "exactitud": round(self.exactitud, 4),
                "candidatos_perdidos": self.candidatos_perdidos, "costo_ponderado": self.costo,
                "f1_macro": round(self.f1_macro, 4), "matriz": self.matriz,
                "errores": [{"nota_id": i, "real": r, "predicho": p} for i, r, p in self.errores]}


def medir(nombre: str, reales: dict[str, str], predichos: dict[str, str]) -> Metricas:
    ids = sorted(reales)
    matriz = {r: {p: 0 for p in RESULTADOS} for r in RESULTADOS}
    errores, costo = [], 0
    for i in ids:
        r, p = reales[i], predichos[i]
        matriz[r][p] += 1
        if r != p:
            errores.append((i, r, p))
            costo += COSTO[(r, p)]
    f1s = []
    for k in RESULTADOS:
        tp = matriz[k][k]
        fp = sum(matriz[r][k] for r in RESULTADOS if r != k)
        fn = sum(matriz[k][p] for p in RESULTADOS if p != k)
        f1s.append(2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 1.0)
    perdidos = [i for i in ids if reales[i] == "candidato" and predichos[i] == "no_candidato"]
    return Metricas(nombre, len(ids), len(ids) - len(errores), perdidos, costo, sum(f1s) / len(f1s), matriz, errores)


def por_criterio(resultados: list[ResultadoNota], etiquetas: dict[str, dict[str, str]],
                 fuente: str = "criterios") -> dict[str, dict]:
    """fuente: "criterios" (asistente final), "reglas" (lector A) o "modelo" (lector B)."""
    salida = {}
    for c in CRITERIOS:
        pares = [(r.nota_id, etiquetas[r.nota_id][c], getattr(r, fuente)[c].estado) for r in resultados
                 if r.nota_id in etiquetas]
        salida[c] = {"n": len(pares), "aciertos": sum(a == b for _, a, b in pares),
                     "errores": [{"nota_id": i, "real": a, "predicho": b} for i, a, b in pares if a != b]}
    return salida


def evaluar(notas: list[Nota], resultados: list[ResultadoNota], etiquetas: dict[str, dict[str, str]]) -> dict:
    por_id = {n.nota_id: n for n in notas}
    ids = sorted(i for i in etiquetas if i in por_id)
    reales = {i: etiquetas[i]["resultado"] for i in ids}
    etiquetados = [r for r in resultados if r.nota_id in reales]
    doble = all(r.modelo is not None for r in etiquetados) and bool(etiquetados)
    asistente = {r.nota_id: r.decision.resultado for r in etiquetados}
    b0 = {i: regla_b0(por_id[i].texto) for i in ids}
    b1 = {i: regla_b1(por_id[i].texto) for i in ids}
    con_aviso = sum(r.aviso is not None for r in etiquetados)
    ev = {
        "n_etiquetadas": len(ids),
        "distribucion_real": {k: sum(v == k for v in reales.values()) for k in RESULTADOS},
        "asistente": medir("Asistente" + (" · doble lectura" if doble else " · solo reglas"), reales, asistente).a_dict(),
        "reglas": medir("Solo reglas (lector A)", reales,
                        {r.nota_id: decidir(r.reglas).resultado for r in etiquetados}).a_dict(),
        "b0": medir("B0 · regla simple de palabras clave", reales, b0).a_dict(),
        "b1": medir("B1 · palabras clave + negación + umbrales", reales, b1).a_dict(),
        "por_criterio": por_criterio(etiquetados, etiquetas),
        "por_criterio_reglas": por_criterio(etiquetados, etiquetas, "reglas"),
        "carga_medico": {"notas": len(ids), "con_aviso": con_aviso, "sin_aviso": len(ids) - con_aviso},
    }
    if doble:
        ev["modelo"] = medir("Solo modelo local (lector B)", reales,
                             {r.nota_id: decidir(r.modelo).resultado for r in etiquetados}).a_dict()
        ev["por_criterio_modelo"] = por_criterio(etiquetados, etiquetas, "modelo")
        vias = Counter(v for r in etiquetados for v in r.vias.values())
        ev["doble_lectura"] = {
            "vias": {v: vias.get(v, 0) for v in VIAS},
            "no_coinciden": [{"nota_id": r.nota_id, "criterio": c, "via": v} for r in etiquetados
                             for c, v in r.vias.items() if v != "coinciden"],
            "lecturas_descartadas": [{"nota_id": r.nota_id, "motivo": x} for r in etiquetados for x in r.rechazos_modelo],
        }
    return ev


METODOS = (("asistente", True), ("reglas", True), ("modelo", True), ("b0", False), ("b1", False))


def _fila_metodo(m: dict) -> str:
    return (f"| {m['nombre']} | {len(m['candidatos_perdidos'])} | {m['costo_ponderado']} | "
            f"{m['aciertos']}/{m['n']} ({m['exactitud'] * 100:.0f} %) | " + f"{m['f1_macro']:.2f} |".replace(".", ","))


def informe_md(ev: dict, estudio: Estudio, titulo: str) -> str:
    claves = [k for k, _ in METODOS if k in ev]
    reales = ev["distribucion_real"]
    md = [f"# {titulo}", "",
          f"Estudio {estudio.codigo} · fecha de referencia {estudio.fecha_referencia:%d-%m-%Y} · "
          f"{ev['n_etiquetadas']} notas etiquetadas: {reales.get('candidato', 0)} candidatos, "
          f"{reales.get('no_candidato', 0)} no candidatos y {reales.get('revisar', 0)} por revisar.", "",
          "| Método | Candidatos perdidos (debe ser 0) | Costo ponderado (menor es mejor) | Exactitud | F1 macro |",
          "|---|---|---|---|---|", *(_fila_metodo(ev[k]) for k in claves), "",
          "Costo ponderado: perder un candidato = 10; mandar a no candidato un «revisar» = 5; "
          "falso candidato = 3; mandar a revisar algo decidible = 1.", ""]
    for clave in claves:
        m = ev[clave]
        md += [f"## Matriz de confusión · {m['nombre']}", "", "| real \\ predicho | candidato | no_candidato | revisar |",
               "|---|---|---|---|"]
        for r in RESULTADOS:
            md.append(f"| {r} | " + " | ".join(str(m["matriz"][r][p]) for p in RESULTADOS) + " |")
        if m["errores"]:
            md += ["", "Errores: " + ", ".join(f"{e['nota_id']} ({e['real']} → {e['predicho']})" for e in m["errores"])]
        md.append("")
    fuentes = [("por_criterio", "Asistente"), ("por_criterio_reglas", "Solo reglas"), ("por_criterio_modelo", "Solo modelo")]
    fuentes = [(k, t) for k, t in fuentes if k in ev]
    md += ["## Exactitud por criterio", "", "| Criterio | " + " | ".join(t for _, t in fuentes) + " | Errores del asistente |",
           "|---|" + "---|" * len(fuentes) + "---|"]
    for c in CRITERIOS:
        celdas = [f"{ev[k][c]['aciertos']}/{ev[k][c]['n']}" for k, _ in fuentes]
        err = ", ".join(f"{e['nota_id']} ({e['real']} → {e['predicho']})" for e in ev["por_criterio"][c]["errores"]) or "—"
        md.append(f"| {c} | " + " | ".join(celdas) + f" | {err} |")
    totales = [f"{sum(d['aciertos'] for d in ev[k].values())}/{sum(d['n'] for d in ev[k].values())}" for k, _ in fuentes]
    md += ["| **Total** | " + " | ".join(totales) + " | |", ""]
    if "doble_lectura" in ev:
        dl = ev["doble_lectura"]
        md += ["## Doble lectura: cómo se resolvió cada criterio", "", "| Vía | Criterios |", "|---|---|"]
        md += [f"| {v} | {n} |" for v, n in dl["vias"].items()]
        if dl["no_coinciden"]:
            md += ["", "Criterios sin acuerdo simple: " + ", ".join(f"{x['nota_id']} {x['criterio']} ({x['via']})"
                                                                    for x in dl["no_coinciden"]) + "."]
        md += ["", f"Lecturas del modelo descartadas por no pasar la verificación: {len(dl['lecturas_descartadas'])}."]
        md += [f"- {x['nota_id']} · {x['motivo']}" for x in dl["lecturas_descartadas"]]
        md.append("")
    carga = ev["carga_medico"]
    md += [f"Carga del médico: {carga['con_aviso']} de {carga['notas']} notas generan aviso; "
           f"{carga['sin_aviso']} quedan solo en la auditoría.", ""]
    return "\n".join(md)


# ======================================================================================= comparación de modelos
def comparar_modelos(notas: list[Nota], estudio: Estudio, etiquetas: dict[str, dict[str, str]],
                     modelos: list[str], config: ConfigLLM, modo: str) -> dict:
    """Mismo arnés para cada modelo candidato (DEC-05). Criterio de elección, en orden: el modelo solo no pierde
    candidatos, menos lecturas descartadas por no verificables, más criterios acertados y menor latencia."""
    filas = []
    for nombre in modelos:
        lector = LectorModelo(nombre, config, modo=modo)
        resultados = procesar(notas, estudio, lector=lector)
        ev = evaluar(notas, resultados, etiquetas)
        info = lector.info()
        etiquetados = [r for r in resultados if r.nota_id in etiquetas]
        segundos = sorted(r.segundos_modelo for r in resultados if r.segundos_modelo is not None)
        pm = ev["por_criterio_modelo"]
        filas.append({
            "modelo": nombre, "digest": info["digest"], "ollama": info["ollama"],
            "solo_modelo": {k: ev["modelo"][k] for k in ("aciertos", "n", "candidatos_perdidos", "costo_ponderado",
                                                         "f1_macro", "errores")},
            "criterios_modelo": {"aciertos": sum(d["aciertos"] for d in pm.values()), "n": sum(d["n"] for d in pm.values()),
                                 "por_criterio": {c: pm[c]["aciertos"] for c in CRITERIOS}},
            "doble": {k: ev["asistente"][k] for k in ("aciertos", "n", "candidatos_perdidos", "costo_ponderado", "errores")},
            "vias": ev["doble_lectura"]["vias"],
            "lecturas_descartadas": len(ev["doble_lectura"]["lecturas_descartadas"]),
            "respuestas_invalidas": sum(any(x.startswith("respuesta completa") for x in r.rechazos_modelo)
                                        for r in etiquetados),
            "segundos": {"mediana": segundos[len(segundos) // 2] if segundos else None,
                         "p90": segundos[int(len(segundos) * 0.9)] if segundos else None,
                         "total": round(sum(segundos), 1), "notas": len(segundos)},
        })
    orden = sorted(filas, key=lambda f: (len(f["solo_modelo"]["candidatos_perdidos"]), f["lecturas_descartadas"],
                                         -f["criterios_modelo"]["aciertos"], f["doble"]["costo_ponderado"],
                                         f["segundos"]["mediana"] or 0))
    return {"version_prompt": VERSION_PROMPT, "n_etiquetadas": len(etiquetas), "modelos": filas,
            "ranking": [f["modelo"] for f in orden]}


def informe_modelos_md(comp: dict, estudio: Estudio) -> str:
    md = [f"# Comparación de modelos locales · {estudio.codigo}", "",
          f"Mismo prompt (versión `{comp['version_prompt']}`), mismas notas y misma verificación para cada modelo. "
          f"Métricas sobre las {comp['n_etiquetadas']} notas etiquetadas; la latencia es por nota, en este equipo "
          "(GTX 1080 Ti de 11 GB).", "",
          "| Modelo | Solo modelo: candidatos perdidos | Solo modelo: exactitud | Criterios acertados (solo modelo) | "
          "Lecturas descartadas | Doble lectura: exactitud | Doble lectura: costo | Segundos por nota (mediana · p90) |",
          "|---|---|---|---|---|---|---|---|"]
    def seg(x) -> str:
        return "—" if x is None else f"{x:.2f}".replace(".", ",")

    for f in comp["modelos"]:
        s, d, cm, t = f["solo_modelo"], f["doble"], f["criterios_modelo"], f["segundos"]
        md.append(f"| `{f['modelo']}` | {len(s['candidatos_perdidos'])} | {s['aciertos']}/{s['n']} | "
                  f"{cm['aciertos']}/{cm['n']} | {f['lecturas_descartadas']} | {d['aciertos']}/{d['n']} | "
                  f"{d['costo_ponderado']} | {seg(t['mediana'])} · {seg(t['p90'])} |")
    md += ["", "Orden según el criterio de elección (el modelo solo no pierde candidatos → menos lecturas descartadas → "
           "más criterios acertados → menor costo de la doble lectura → menor latencia): "
           + " > ".join(f"`{m}`" for m in comp["ranking"]) + ".", "", "## Aciertos por criterio (solo modelo)", "",
           "| Modelo | " + " | ".join(CRITERIOS) + " |", "|---|" + "---|" * len(CRITERIOS)]
    for f in comp["modelos"]:
        pc = f["criterios_modelo"]["por_criterio"]
        md.append(f"| `{f['modelo']}` | " + " | ".join(str(pc[c]) for c in CRITERIOS) + " |")
    md += ["", "## Digest de cada modelo", ""]
    md += [f"- `{f['modelo']}`: {', '.join(f['digest'])} (Ollama {', '.join(f['ollama'])})" for f in comp["modelos"]]
    return "\n".join(md) + "\n"


def escribir_evaluacion(ev: dict, carpeta: Path, estudio: Estudio, titulo: str) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "metricas.json").write_text(json.dumps(ev, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                           encoding="utf-8", newline="\n")
    (carpeta / "metricas.md").write_text(informe_md(ev, estudio, titulo), encoding="utf-8", newline="\n")


def escribir_comparacion(comp: dict, carpeta: Path, estudio: Estudio) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "comparacion_modelos.json").write_text(json.dumps(comp, ensure_ascii=False, indent=2, sort_keys=True)
                                                      + "\n", encoding="utf-8", newline="\n")
    (carpeta / "comparacion_modelos.md").write_text(informe_modelos_md(comp, estudio), encoding="utf-8", newline="\n")
