"""CA7: el README muestra la métrica del asistente, la de la regla simple y 3 errores explicados,
y esas cifras coinciden con la evaluación real (no se pueden quedar desactualizadas)."""
from __future__ import annotations

import csv
import json
import re

import pytest

from asistente.configuracion import RAIZ, RUTA_SALIDA
from asistente.evaluacion import evaluar

README = (RAIZ / "README.md").read_text(encoding="utf-8")


def _fila(nombre: str) -> str:
    fila = next((l for l in README.splitlines() if l.startswith("|") and nombre in l), None)
    assert fila, f"El README no tiene la fila de {nombre}"
    return fila


def test_ca7_metricas_del_asistente_y_de_la_regla_simple_coinciden(notas, resultados, etiquetas):
    ev = evaluar(notas, resultados, etiquetas)
    for clave, nombre in (("asistente", "**Asistente**"), ("b0", "B0 · regla simple"), ("b1", "B1 · palabras clave")):
        m = ev[clave]
        fila = _fila(nombre)
        assert f"{m['aciertos']}/{m['n']}" in fila, (clave, fila)
        celdas = [c.strip(" *") for c in fila.strip("|").split("|")]
        assert celdas[1] == str(len(m["candidatos_perdidos"])), (clave, fila)
        assert celdas[2] == str(m["costo_ponderado"]), (clave, fila)
    total = sum(d["aciertos"] for d in ev["por_criterio"].values())
    assert f"{total}/210" in README


def test_ca7_hay_al_menos_3_errores_explicados_y_son_errores_reales(notas, resultados, etiquetas):
    ev = evaluar(notas, resultados, etiquetas)
    seccion = README.split("## 3 errores explicados", 1)[1].split("\n## ", 1)[0]
    explicados = re.findall(r"^\*\*\d\. .*?(NOTA-\d{3}): (.+?) → (.+?)[ .(]", seccion, flags=re.M)
    assert len(explicados) >= 3
    reales = {(e["nota_id"]) for clave in ("asistente", "b0", "b1") for e in ev[clave]["errores"]}
    for nota_id, _, _ in explicados:
        assert nota_id in reales, f"{nota_id} se explica como error pero no lo es"


def test_el_aviso_de_ejemplo_es_el_de_las_salidas():
    """El aviso y las citas que muestra el README son los de outputs/, no una versión retocada."""
    ejemplo = README.split("## Un aviso de ejemplo", 1)[1].split("\n## ", 1)[0]
    texto = re.search(r"^> (EST-01: (PAC-\d{3}) .+)$", ejemplo, flags=re.M)
    with open(RUTA_SALIDA / "avisos.csv", encoding="utf-8-sig", newline="") as f:
        avisos = {a["paciente"]: a["aviso"] for a in csv.DictReader(f)}
    assert texto and texto[1] == avisos[texto[2]]
    evidencia = next(e for e in map(json.loads, open(RUTA_SALIDA / "evidencia.jsonl", encoding="utf-8")) if e["paciente"] == texto[2])
    citas = {c["texto"] for d in evidencia["criterios"].values() for c in d["citas"]}
    assert set(re.findall(r"«(.+?)»", ejemplo)) == citas


def test_lo_que_aporta_la_ia_coincide_con_la_evaluacion(redacciones):
    """La tabla sale de outputs/redacciones/, y cada frase de ejemplo la resolvió solo la IA."""
    seccion = README.split("## Qué aporta la IA", 1)[1].split("\n## ", 1)[0]
    filas = [[c.strip(" *") for c in l.strip("|").split("|")] for l in seccion.splitlines() if l.startswith("|")]
    m = json.loads((RUTA_SALIDA / "redacciones" / "metricas.json").read_text(encoding="utf-8"))
    for clave, nombre in (("b0", "Regla simple"), ("reglas", "Solo las reglas"), ("modelo", "Solo la IA"), ("asistente", "Las reglas y la IA")):
        fila, d = next(f for f in filas if f[0].startswith(nombre)), m[clave]
        assert fila[1:] == [f"{d['aciertos']}/{d['n']}", str(d["matriz"]["candidato"]["candidato"]), str(len(d["candidatos_perdidos"]))], fila
    errores = m["asistente"]["errores"]
    assert f"**Los {len(errores)} errores que quedan van a revisar.**" in seccion and {e["predicho"] for e in errores} == {"revisar"}
    resueltas = {c.texto for r in redacciones[1] for k, v in r.vias.items() if v == "completa_modelo" for c in r.criterios[k].citas}
    ejemplos = [f[0].strip("«»") for f in filas if f[0].startswith("«")]
    assert len(ejemplos) >= 3 and set(ejemplos) <= resueltas


@pytest.mark.parametrize("carpeta, fila", [("variantes_ia2", "7 variantes escritas para hacerlo fallar"),
                                           ("redacciones", "55 notas con frases que nadie previó"),
                                           ("stress_ronda1", "Las mismas 25, después de corregir")])
def test_las_cifras_de_fuera_del_paquete_estan_al_dia(carpeta, fila):
    m = json.loads((RUTA_SALIDA / carpeta / "metricas.json").read_text(encoding="utf-8"))
    def celda(d: dict) -> str:
        n = len(d["candidatos_perdidos"])
        return f"{d['aciertos']}/{d['n']}, " + (f"pierde {n}" if n else "no pierde")
    celdas = [c.strip() for c in _fila(fila).strip("|").split("|")][1:]
    assert all(c.startswith(celda(m[k])) for c, k in zip(celdas, ("b0", "reglas", "asistente"), strict=True)), celdas


@pytest.mark.parametrize("ruta", ["README.md", "stress/LEEME.md", "asistente/nombres/lexico/FUENTES.md",
                                  *(f"docs/{p.name}" for p in sorted((RAIZ / "docs").glob("*.md")))])
def test_los_enlaces_llevan_a_alguna_parte(ruta):
    """Cada enlace local apunta a un archivo que existe y, si lleva #sección, a un título de ese archivo."""
    doc = RAIZ / ruta
    for destino in re.findall(r"\]\(([^)\s]+)\)", doc.read_text(encoding="utf-8")):
        if destino.startswith("http"):
            continue
        archivo, _, seccion = destino.partition("#")
        otro = (doc.parent / archivo).resolve() if archivo else doc
        assert otro.exists(), f"{ruta}: {destino}"
        if seccion:
            titulos = re.findall(r"^#+ (.+)$", otro.read_text(encoding="utf-8"), flags=re.M)
            assert seccion in {re.sub(r"[^\w\- ]", "", t.lower()).replace(" ", "-") for t in titulos}, f"{ruta}: {destino}"
