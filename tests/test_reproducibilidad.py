"""Reproducibilidad: datos idénticos al paquete oficial, corridas idénticas y salidas guardadas al día.

Las lecturas del modelo local salen de cache_llm/ (modo replay), así que cualquiera reproduce byte a byte la
corrida entregada sin instalar Ollama ni descargar el modelo.
"""
from __future__ import annotations

import json
import re

from asistente.configuracion import RAIZ, RUTA_DATOS, RUTA_NOTAS, RUTA_SALIDA
from asistente.datos import leer_notas
from asistente.evaluacion import comparar_modelos, evaluar
from asistente.llm import LectorModelo, cargar_config_llm
from asistente.pipeline import escribir_salidas, procesar, sha256

# sha256 de los archivos del paquete oficial (verificados contra el ZIP descargado el 21-dic-2026).
OFICIAL = {
    "notas_clinicas.csv": "66820543a730d5d15b6eb99ee32b05ff32adb398699219b7e0dbfca2db15c25c",
    "etiquetas.csv": "0a1d52e7dd3af0be781fa5aebb1b2a81a23cdfbed7c6cbc9190658176af4b9c2",
}


def _corrida(notas, estudio, carpeta):
    cfg = cargar_config_llm()
    lector = LectorModelo(cfg.modelo, cfg, modo="replay")
    resultados = procesar(notas, estudio, lector=lector)
    return escribir_salidas(resultados, carpeta, estudio, [RUTA_NOTAS], lector.info())


def test_los_datos_son_los_del_paquete_oficial():
    for nombre, esperado in OFICIAL.items():
        assert sha256(RUTA_DATOS / nombre) == esperado, nombre


def test_dos_corridas_dan_bytes_identicos(notas, estudio, tmp_path):
    a = _corrida(notas, estudio, tmp_path / "a")
    b = _corrida(notas, estudio, tmp_path / "b")
    assert a == b
    assert (tmp_path / "a" / "manifest.json").read_bytes() == (tmp_path / "b" / "manifest.json").read_bytes()


def test_las_salidas_guardadas_en_el_repo_estan_al_dia(salidas):
    """Si falla: se cambió el código o la caché sin regenerar outputs/ (python -m asistente procesar)."""
    guardado = json.loads((RUTA_SALIDA / "manifest.json").read_text(encoding="utf-8"))
    nuevo = json.loads((salidas / "manifest.json").read_text(encoding="utf-8"))
    assert guardado["salidas"] == nuevo["salidas"]
    assert guardado["entradas"] == nuevo["entradas"]
    assert guardado["modelo"] == nuevo["modelo"]


def test_las_salidas_guardadas_de_la_ronda_1_estan_al_dia(estudio, tmp_path):
    """outputs/stress_ronda1/ se rehace igual desde stress/cache_ronda1/, sin Ollama."""
    cfg, ruta = cargar_config_llm(), RAIZ / "stress" / "ronda1_notas.csv"
    lector = LectorModelo(cfg.modelo, cfg, modo="replay", carpeta_cache=RAIZ / "stress" / "cache_ronda1")
    escribir_salidas(procesar(leer_notas(ruta), estudio, lector=lector), tmp_path, estudio, [ruta], lector.info())
    guardado, nuevo = (json.loads((c / "manifest.json").read_text(encoding="utf-8")) for c in (RUTA_SALIDA / "stress_ronda1", tmp_path))
    assert guardado == nuevo


def test_lo_que_aporta_la_ia_se_rehace_desde_las_lecturas_grabadas(redacciones):
    """outputs/redacciones/ se rehace sin Ollama, y las notas y etiquetas son las que se fijaron antes de correr."""
    guardado = json.loads((RUTA_SALIDA / "redacciones" / "metricas.json").read_text(encoding="utf-8"))
    assert guardado == json.loads(json.dumps(evaluar(*redacciones), ensure_ascii=False))
    doc = (RAIZ / "docs" / "validacion.md").read_text(encoding="utf-8")
    for nombre in ("redacciones_notas.csv", "redacciones_etiquetas.csv"):
        assert f"`{nombre}` · sha256 `{sha256(RAIZ / 'stress' / nombre)}`" in doc


def test_la_comparacion_de_modelos_guardada_esta_al_dia(notas, estudio, etiquetas):
    """outputs/comparacion_modelos.json se rehace desde las cachés de los 3 modelos, sin Ollama, y
    docs/doble_lectura.md cita las mismas cifras de cada modelo."""
    cfg = cargar_config_llm()
    comp = comparar_modelos(notas, estudio, etiquetas, list(cfg.candidatos), cfg, "replay")
    guardado = json.loads((RUTA_SALIDA / "comparacion_modelos.json").read_text(encoding="utf-8"))
    assert guardado == json.loads(json.dumps(comp, ensure_ascii=False, sort_keys=True))
    assert comp["ranking"][0] == cfg.modelo, "config/llm.json no usa el modelo que ganó la comparación"
    doc = (RAIZ / "docs" / "doble_lectura.md").read_text(encoding="utf-8")
    for f in comp["modelos"]:
        fila = next(l for l in doc.splitlines() if l.startswith("|") and f"`{f['modelo']}`" in l)
        cm, s = f["criterios_modelo"], f["solo_modelo"]
        assert f"{cm['aciertos']}/{cm['n']}" in fila and f"{s['aciertos']}/{s['n']}" in fila, fila


def test_el_manifest_identifica_el_modelo(salidas):
    """Qué modelo exacto leyó (digest de Ollama), con qué prompt y una huella de sus 60 respuestas."""
    m = json.loads((salidas / "manifest.json").read_text(encoding="utf-8"))["modelo"]
    assert m["modelo"] == cargar_config_llm().modelo
    assert m["lecturas"] == 60 and len(m["digest"]) == 1 and re.fullmatch(r"[0-9a-f]{64}", m["digest"][0])
    assert re.fullmatch(r"[0-9a-f]{64}", m["huella_lecturas"]) and m["version_prompt"]
