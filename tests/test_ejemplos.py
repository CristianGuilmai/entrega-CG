"""Las notas que ofrece la pantalla: lo que promete cada caso es cierto, y las notas al azar traen su respuesta correcta.

Las notas al azar son también una prueba de consistencia: así apareció un error que perdía candidatos (docs/validacion.md).
"""
from __future__ import annotations

import json

import pytest

from asistente.configuracion import RAIZ
from asistente.datos import codigos_n231, Nota
from asistente.ejemplos import CASOS, nota_al_azar
from asistente.extractor import CRITERIOS
from asistente.ficha import ficha
from asistente.llm import LectorModelo, cargar_config_llm
from asistente.pantalla import CACHE_EJEMPLOS
from asistente.privacidad import sanitizar
from asistente.traza import trazar

SEMILLAS = range(1, 501)


def _evaluar(texto, sexo, estudio, lector=None) -> dict:
    return ficha(trazar(Nota("PRUEBA-001", "PAC-001", "7", sexo, "MED-00", texto), estudio, *codigos_n231(), lector))


def _lector_guardado() -> LectorModelo:
    cfg = cargar_config_llm()
    return LectorModelo(cfg.modelo, cfg, modo="replay", carpeta_cache=CACHE_EJEMPLOS)


def _caso(clave: str) -> dict:
    return next(c for c in CASOS if c["clave"] == clave)


@pytest.fixture(scope="module")
def fichas(estudio):
    """Cada caso, leído solo por las reglas y con la lectura guardada del modelo."""
    lector = _lector_guardado()
    return {c["clave"]: (_evaluar(c["texto"], c["sexo"], estudio), _evaluar(c["texto"], c["sexo"], estudio, lector)) for c in CASOS}


@pytest.mark.parametrize("caso", CASOS, ids=lambda c: c["clave"])
def test_cada_caso_da_lo_que_dice_con_y_sin_el_modelo(caso, fichas):
    solo_reglas, doble = fichas[caso["clave"]]
    assert doble["ia"], "falta su lectura: python -m asistente.ejemplos, con Ollama encendido"
    assert doble["resultado"] == caso["esperado"] and solo_reglas["resultado"] == caso.get("solo_reglas", caso["esperado"])
    assert (doble["ia"]["modelo"], doble["ia"]["sin_ia"]) == (cargar_config_llm().modelo, solo_reglas["resultado"])


def test_lo_que_promete_cada_caso_es_cierto(fichas, estudio):
    """La frase «qué muestra» de cada caso, comprobada una por una."""
    estados = {k: {c["criterio"]: c for c in doble["criterios"]} for k, (_, doble) in fichas.items()}
    texto = fichas["nombres"][1]["texto_sanitizado"]
    assert not any(n in texto for n in ("Yusneidy", "Dolores", "Kintu", "Huaiquipán"))
    assert all(p in texto for p in ("dolores lumbares", "enfermedad de Wilson", "Glafornil 850 mg"))

    lo_leyo_la_ia = {c: e["citas"][0]["texto"] for c, e in estados["ia"].items() if e["via"] == "completa_modelo"}
    assert "la insulina no ha sido necesaria" in lo_leyo_la_ia["insulina"] and "Nunca ha sido voluntario" in lo_leyo_la_ia["otro_estudio"]
    assert fichas["ia"][0]["faltan"] == list(lo_leyo_la_ia) and "Confirme insulina, otro estudio" in fichas["ia"][1]["aviso"]["texto"]
    assert fichas["completa"][1]["prioridad"] == 1
    assert fichas["falta"][1]["faltan"] == ["hba1c"]
    completada = _caso("falta")["texto"] + " HbA1c 8,1 %."
    assert _evaluar(completada, "1", estudio)["resultado"] == "candidato"

    assert fichas["insulina"][1]["aviso"] is None and "glargina" in estados["insulina"]["insulina"]["citas"][0]["texto"]
    assert all(estados["familia"][c]["estado"] == "no_cumple" for c in ("insulina", "renal", "otro_estudio"))
    assert [estados["abreviada"][c]["valor"] for c in ("edad", "hba1c", "renal")] == ["68 años", "HbA1c 9,1 %", "VFG 58"]
    assert "2014" in estados["abreviada"]["diagnostico"]["motivo"]
    assert len(estados["contradiccion"]["insulina"]["citas"]) == 2
    assert fichas["orden"][1]["descartan"] == ["insulina"]


def test_las_lecturas_guardadas_de_los_casos_no_traen_datos_personales():
    """cache_llm/ejemplos/ guarda el texto exacto que recibió el modelo: solo el sellado, y solo el de estos casos."""
    archivo, = CACHE_EJEMPLOS.glob("*.jsonl")
    contenido = archivo.read_text(encoding="utf-8")
    assert not any(n in contenido for n in ("Yusneidy", "Kintu", "Huaiquipán"))
    enviados = {json.loads(linea)["enviado"] for linea in contenido.splitlines()}
    assert enviados == {sanitizar(c["texto"]).texto for c in CASOS}
    assert CACHE_EJEMPLOS.is_relative_to(RAIZ / "cache_llm")


# ------------------------------------------------------------------------------------------- notas al azar
def test_la_misma_semilla_da_la_misma_nota(estudio):
    assert nota_al_azar(7, estudio) == nota_al_azar(7, estudio)
    assert len({nota_al_azar(i, estudio)["texto"] for i in SEMILLAS}) == len(SEMILLAS)


def test_las_reglas_aciertan_cada_criterio_de_las_notas_al_azar(estudio):
    """El generador sortea la verdad antes de escribir la nota, así que sabe la respuesta sin preguntarle al asistente."""
    vistos, errores = set(), []
    for i in SEMILLAS:
        n = nota_al_azar(i, estudio)
        f = _evaluar(n["texto"], n["sexo"], estudio)
        vistos.add(n["esperado"])
        leidos = {c["criterio"]: c["estado"] for c in f["criterios"]}
        if (f["resultado"], leidos) != (n["esperado"], n["estados"]):
            errores.append((i, n["esperado"], f["resultado"], {c: leidos[c] for c in CRITERIOS if leidos[c] != n["estados"][c]}, n["texto"]))
    assert errores == [] and vistos == {"candidato", "revisar", "no_candidato"}


def test_ningun_dato_personal_de_las_notas_al_azar_queda_a_la_vista(estudio):
    puestos = 0
    for i in SEMILLAS:
        n = nota_al_azar(i, estudio)
        f = json.dumps(_evaluar(n["texto"], n["sexo"], estudio), ensure_ascii=False)
        assert all(d in n["texto"] for d in n["datos_personales"])
        assert [d for d in n["datos_personales"] if d in f] == [], (i, n["texto"])
        puestos += len(n["datos_personales"])
    assert puestos > len(SEMILLAS)                                       # la prueba no pasa por falta de datos que buscar
