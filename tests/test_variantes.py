"""Variantes difíciles que el paquete no trae (stress/variantes_ia2_*.csv), con el modelo reproducido desde la caché.

No son ciegas: las escribió Claude conociendo los errores de las reglas. Lo que se exige aquí no es acertar, sino
lo que piden las bases: ningún candidato perdido, el modelo nunca descarta solo, nada personal llega al modelo, y
la documentación cuenta lo que de verdad pasa con cada variante.
"""
from __future__ import annotations

import json
import re

import pytest

from asistente.configuracion import RAIZ, RUTA_SALIDA, cargar_estudio
from asistente.datos import leer_etiquetas, leer_notas
from asistente.decision import decidir
from asistente.evaluacion import evaluar
from asistente.llm import LectorModelo, cargar_config_llm
from asistente.pipeline import procesar

NOTAS = RAIZ / "stress" / "variantes_ia2_notas.csv"
ETIQUETAS = RAIZ / "stress" / "variantes_ia2_etiquetas.csv"
SALIDA = RUTA_SALIDA / "variantes_ia2"
README = (RAIZ / "README.md").read_text(encoding="utf-8")
VALIDACION = (RAIZ / "docs" / "validacion.md").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def corrida():
    notas, etiquetas = leer_notas(NOTAS), leer_etiquetas(ETIQUETAS)
    cfg = cargar_config_llm()
    resultados = procesar(notas, cargar_estudio(), lector=LectorModelo(cfg.modelo, cfg, modo="replay"))
    return notas, etiquetas, resultados


def test_ningun_candidato_perdido_y_el_modelo_nunca_descarta_solo(corrida):
    notas, etiquetas, resultados = corrida
    assert evaluar(notas, resultados, etiquetas)["asistente"]["candidatos_perdidos"] == []
    for r in resultados:
        assert set(r.decision.descartan) <= set(decidir(r.reglas).descartan), r.nota_id


def test_la_fecha_de_nacimiento_nunca_llega_al_modelo():
    """VAR-005 trae una fecha de nacimiento (ficticia): se oculta antes de leer, también para el modelo."""
    assert "03/05/1964" in NOTAS.read_text(encoding="utf-8")
    for archivo in (RAIZ / "cache_llm").glob("*.jsonl"):
        assert "03/05/1964" not in archivo.read_text(encoding="utf-8"), archivo.name


def test_las_metricas_guardadas_estan_al_dia(corrida):
    notas, etiquetas, resultados = corrida
    nuevo = json.loads(json.dumps(evaluar(notas, resultados, etiquetas), ensure_ascii=False, sort_keys=True))
    assert json.loads((SALIDA / "metricas.json").read_text(encoding="utf-8")) == nuevo


def _texto(resultado: str) -> str:
    return resultado.replace("_", " ")


def test_la_documentacion_cuenta_lo_que_pasa_con_cada_variante(corrida):
    _, etiquetas, resultados = corrida
    filas = {m[0]: [c.strip() for c in m[1].split("|")] for m in
             re.findall(r"^\| (VAR-\d{3}) \|(.+)\|\s*$", VALIDACION, flags=re.M)}
    assert set(filas) == {r.nota_id for r in resultados}
    for r in resultados:
        _, correcto, reglas, doble, *_ = filas[r.nota_id]
        assert correcto == _texto(etiquetas[r.nota_id]["resultado"]), r.nota_id
        assert reglas == _texto(decidir(r.reglas).resultado), r.nota_id
        assert doble == _texto(r.decision.resultado), r.nota_id
    aciertos_reglas = sum(decidir(r.reglas).resultado == etiquetas[r.nota_id]["resultado"] for r in resultados)
    aciertos_doble = sum(r.decision.resultado == etiquetas[r.nota_id]["resultado"] for r in resultados)
    assert f"las reglas solas aciertan {aciertos_reglas} y la doble lectura {aciertos_doble}" in README


def test_el_aviso_dice_que_dato_leyo_solo_el_modelo(corrida):
    """Si un criterio lo resolvió solo el modelo, el aviso de ≤60 palabras lo dice."""
    _, _, resultados = corrida
    con_modelo = [r for r in resultados if "completa_modelo" in r.vias.values()]
    assert {r.nota_id for r in con_modelo} == {"VAR-004", "VAR-007"}
    for r in con_modelo:
        assert r.aviso is not None and "lo leyó solo el modelo" in r.aviso.texto and r.aviso.palabras <= 60
    for r in resultados:
        if r.aviso and "completa_modelo" not in r.vias.values():
            assert "solo el modelo" not in r.aviso.texto
