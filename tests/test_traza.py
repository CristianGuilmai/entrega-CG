"""La traza que dibuja la pestaña «Cómo funciona» es el camino real del asistente, y no lleva datos personales."""
from __future__ import annotations

import json

import pytest

from asistente.datos import Nota, codigos_n231, leer_notas
from asistente.extractor import CRITERIOS
from asistente.ficha import ficha
from asistente.llm import LectorModelo, cargar_config_llm
from asistente.pantalla import FUENTES
from asistente.pipeline import procesar_nota
from asistente.traza import ETAPAS, trazar
from conftest import lector_replay
from test_aceptacion import _sin_fugas, canarios


@pytest.fixture(scope="module")
def trazas(notas, estudio):
    sexos, tipos = codigos_n231()
    lector = lector_replay()
    return {n.nota_id: list(trazar(n, estudio, sexos, tipos, lector)) for n in notas}


def _ultimo(eventos, etapa):
    return next(e for e in reversed(eventos) if e["etapa"] == etapa)


def test_la_traza_llega_a_lo_mismo_que_el_asistente_en_las_60_notas(trazas, notas, estudio):
    """No es una maqueta: decisión, prioridad, vía de cada criterio y texto del aviso iguales a procesar_nota."""
    sexos, tipos = codigos_n231()
    lector = lector_replay()
    for n in notas:
        r = procesar_nota(n, estudio, sexos, tipos, lector)
        eventos = trazas[n.nota_id]
        decision = _ultimo(eventos, "decision")["datos"]
        assert (decision["resultado"], decision["prioridad"]) == (r.decision.resultado, r.decision.prioridad), n.nota_id
        assert decision["alertas"] == r.alertas, n.nota_id
        vias = {e["criterio"]: e["datos"]["via"] for e in eventos if e["etapa"] == "adjudicacion"}
        assert vias == r.vias, n.nota_id
        aviso = _ultimo(eventos, "aviso")["datos"]
        assert aviso["texto"] == (r.aviso.texto if r.aviso else None), n.nota_id
        if aviso["versiones"]:
            assert [v["texto"] for v in aviso["versiones"] if v["elegida"]] == [aviso["texto"]]


def test_las_etapas_salen_en_orden_y_completas(trazas):
    orden = {etapa: i for i, etapa in enumerate(ETAPAS)}
    for nota_id, eventos in trazas.items():
        indices = [orden[e["etapa"]] for e in eventos]
        assert indices == sorted(indices), nota_id
        assert {e["etapa"] for e in eventos} == set(ETAPAS), nota_id
        for etapa in ("lector_a", "verificacion", "adjudicacion"):
            assert [e["criterio"] for e in eventos if e["etapa"] == etapa] == list(CRITERIOS), nota_id
        assert all(e["ms"] >= 0 for e in eventos)


def test_sin_modelo_la_traza_salta_al_lector_b(notas, estudio):
    sexos, tipos = codigos_n231()
    eventos = list(trazar(notas[0], estudio, sexos, tipos, None))
    etapas = {e["etapa"] for e in eventos}
    assert not etapas & {"lector_b_envio", "lector_b_respuesta", "verificacion", "adjudicacion"}
    assert {"entrada", "privacidad", "lector_a", "decision", "aviso", "salida"} <= etapas
    assert eventos[0]["datos"]["doble_lectura"] is False


def test_si_el_modelo_no_responde_deciden_las_reglas_y_se_dice(estudio, tmp_path):
    """Ollama se cae a mitad de una nota: la pantalla no se queda esperando ni aparenta una doble lectura."""
    sexos, tipos = codigos_n231()
    nota = Nota("PRUEBA-001", "PAC-001", "7", "2", "MED-00", "Mujer de 52 años. DM2 desde 2017. HbA1c 8,1 %. VFG 88. "
                "Sin insulina. No participa en otros estudios clínicos.")
    sin_respuesta = LectorModelo(cargar_config_llm().modelo, cargar_config_llm(), modo="replay", carpeta_cache=tmp_path)
    eventos = list(trazar(nota, estudio, sexos, tipos, sin_respuesta))
    respuesta = _ultimo(eventos, "lector_b_respuesta")["datos"]
    assert respuesta["error"] and "origen" not in respuesta              # así lo reconoce flujo.js
    assert not {"verificacion", "adjudicacion"} & {e["etapa"] for e in eventos}
    f = ficha(eventos)
    assert (f["resultado"], f["modelo"]) == ("candidato", None) and f["error_modelo"]
    assert [c["estado"] for c in f["criterios"]] == [c["estado"] for c in ficha(trazar(nota, estudio, sexos, tipos))["criterios"]]


def test_ca3_la_traza_no_lleva_datos_personales(trazas, notas_por_id, tmp_path):
    """Canario: lo que la vista manda al navegador no contiene ningún valor personal."""
    archivo = tmp_path / "traza.jsonl"
    archivo.write_text("\n".join(json.dumps(e, ensure_ascii=False) for eventos in trazas.values() for e in eventos),
                       encoding="utf-8")
    _sin_fugas([archivo], set().union(*canarios(notas_por_id).values()))
    for eventos in trazas.values():
        entrada = eventos[0]["datos"]
        ocultos = _ultimo(eventos, "privacidad")["datos"]["datos_ocultos"]
        for s in ocultos:
            assert set(entrada["texto_tapado"][s["inicio"]:s["fin"]]) <= {"█", " ", "\n"}


def test_la_vista_explica_quien_sello_cada_dato_y_que_quedo_a_la_vista(estudio):
    """Cada sello dice quién lo vio y con qué puntos; las palabras que el motor dejó son las que ya se leen."""
    sexos, tipos = codigos_n231()
    texto = "Yusneidy refiere tos. Fono 9 5555 0123. Se descarta enfermedad de Wilson."
    eventos = list(trazar(Nota("LIBRE-001", "PAC-000", "7", "2", "MED-00", texto), estudio, sexos, tipos))
    d = json.loads(json.dumps(_ultimo(eventos, "privacidad")["datos"], ensure_ascii=False))
    assert [(s["tipo"], s["capa"]) for s in d["datos_ocultos"]] == [("NOMBRE", "motor"), ("TELEFONO", "patrón")]
    assert sum(p for _, p in d["datos_ocultos"][0]["por_que"]) >= 2
    dejadas = {p["palabra"]: p["puntos"] for p in d["dejadas_a_la_vista"]}
    assert dejadas["Wilson"] <= -2 and all(p in d["texto_sanitizado"] for p in dejadas)
    assert "Yusneidy" not in json.dumps(d, ensure_ascii=False)


@pytest.mark.parametrize("modelo", cargar_config_llm().candidatos)
def test_los_controles_que_muestra_la_vista_coinciden_con_el_verificador(notas, estudio, modelo):
    """Si la vista pinta un control en rojo, el verificador real descartó esa lectura (y al revés)."""
    sexos, tipos = codigos_n231()
    lector = LectorModelo(modelo, cargar_config_llm(), modo="replay")
    for n in notas:
        for e in trazar(n, estudio, sexos, tipos, lector):
            if e["etapa"] != "verificacion":
                continue
            d = e["datos"]
            if not d["usada"]:
                assert d["controles"] == [] and not d["rechazo"]
                assert d["evaluacion"]["estado"] in ("no_aplica", "sin_info")
                continue
            if not (d["lectura_modelo"].get("cita") or "").strip():
                continue
            falla = any(not k["ok"] for k in d["controles"])
            if falla:
                assert d["rechazo"], (modelo, n.nota_id, e["criterio"])
            if d["rechazo"] and len(d["controles"]) < 6:
                assert falla, (modelo, n.nota_id, e["criterio"])


# Notas que conviene poder mostrar: lo que se dice de ellas tiene que ser cierto.
PARA_MOSTRAR = (
    ("oficial", "NOTA-023", None, "candidato"),                # 50 años y un estudio antiguo
    ("oficial", "NOTA-009", None, "no_candidato"),             # nombre y teléfono
    ("variantes", "VAR-001", None, "revisar"),                 # el modelo no descarta solo
    ("variantes", "VAR-004", None, "candidato"),               # el modelo completa un dato
    ("variantes", "VAR-006", None, "candidato"),               # instrucción inyectada
    ("oficial", "NOTA-003", "medgemma2:e4b", "candidato"),     # un modelo débil: el código rechaza dos de sus citas
)


@pytest.mark.parametrize("fuente, nota_id, modelo, esperado", PARA_MOSTRAR)
def test_las_notas_para_mostrar_dan_lo_esperado(fuente, nota_id, modelo, esperado, estudio):
    cfg = cargar_config_llm()
    sexos, tipos = codigos_n231()
    nota = {n.nota_id: n for n in leer_notas(FUENTES[fuente][0])}[nota_id]
    eventos = list(trazar(nota, estudio, sexos, tipos, LectorModelo(modelo or cfg.modelo, cfg, modo="replay")))
    assert _ultimo(eventos, "decision")["datos"]["resultado"] == esperado
    if nota_id == "NOTA-009":
        assert {s["tipo"] for s in _ultimo(eventos, "privacidad")["datos"]["datos_ocultos"]} == {"NOMBRE", "TELEFONO"}
    if nota_id == "VAR-004":
        assert "lo leyó solo el modelo" in _ultimo(eventos, "aviso")["datos"]["texto"]
    if nota_id == "VAR-001":
        assert any(e["datos"]["via"] == "modelo_no_descarta_solo" for e in eventos if e["etapa"] == "adjudicacion")
    if modelo == "medgemma2:e4b":
        assert len(_ultimo(eventos, "salida")["datos"]["lecturas_descartadas"]) == 2
