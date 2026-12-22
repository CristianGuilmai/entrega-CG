"""Criterios de aceptación oficiales CA1–CA6 (CA7 se prueba en test_readme.py)."""
from __future__ import annotations

import json
import re
import socket
import unicodedata

import pytest

from asistente.aviso import contar_palabras
from asistente.configuracion import RAIZ
from asistente.decision import decidir
from asistente.extractor import CRITERIOS
from asistente.llm import LectorModelo, cargar_config_llm, nombre_archivo
from asistente.pipeline import procesar
from asistente.privacidad import detectar

NOTAS_CON_DATOS_PERSONALES = {"NOTA-009", "NOTA-016", "NOTA-019", "NOTA-030", "NOTA-035",
                              "NOTA-041", "NOTA-046", "NOTA-047", "NOTA-050", "NOTA-055"}


def _sin_tildes(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def canarios(notas_por_id) -> dict[str, set[str]]:
    """Valores personales de cada nota, extraídos con un método INDEPENDIENTE del detector
    (la frase «Datos de contacto: ...» del paquete), más variantes normalizadas para detectar fugas parciales."""
    salida = {}
    for nota_id in NOTAS_CON_DATOS_PERSONALES:
        texto = notas_por_id[nota_id].texto
        m = re.search(r"Datos de contacto:\s*(?P<nombre>[^,]+),\s*(?:teléfono|correo)\s+(?P<dato>\S+(?:\s\d+)*)\.?\s*$", texto)
        assert m, f"{nota_id}: no se encontró la frase de contacto"
        nombre, dato = m["nombre"].strip(), m["dato"].rstrip(".")
        valores = {nombre, _sin_tildes(nombre).lower(), dato}
        valores |= {p for p in nombre.split() if len(p) > 3}
        if "@" in dato:
            valores |= {dato.lower(), dato.split("@")[0]}
        else:
            digitos = re.sub(r"\D", "", dato)
            valores |= {digitos, digitos[2:], digitos[-8:], " ".join(dato.split()[1:])}
        salida[nota_id] = valores
    return salida


# ------------------------------------------------------------------------------------------- CA1
def test_ca1_ningun_candidato_queda_como_no_candidato(por_id, etiquetas):
    candidatos = [i for i, e in etiquetas.items() if e["resultado"] == "candidato"]
    assert len(candidatos) == 10
    perdidos = [i for i in candidatos if por_id[i].decision.resultado == "no_candidato"]
    assert perdidos == []


# ------------------------------------------------------------------------------------------- CA2
def test_ca2_toda_cita_es_literal_y_esta_donde_dice(salidas, notas_por_id):
    n_citas = 0
    for linea in (salidas / "evidencia.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(linea)
        texto = notas_por_id[r["nota_id"]].texto
        for c, e in r["criterios"].items():
            for cita in e["citas"]:
                n_citas += 1
                assert cita["texto"], (r["nota_id"], c)
                assert texto[cita["inicio"]:cita["fin"]] == cita["texto"], (r["nota_id"], c, cita)
    assert n_citas > 300


def test_ca2_criterios_decididos_tienen_cita(resultados):
    """R2: cada «cumple» o «no cumple» se respalda con una frase textual de la nota."""
    sin_cita = [(r.nota_id, c) for r in resultados for c in CRITERIOS
                if r.criterios[c].estado in ("cumple", "no_cumple") and not r.criterios[c].citas]
    assert sin_cita == []


def test_ca2_citas_nunca_tocan_datos_personales(resultados):
    for r in resultados:
        for e in r.criterios.values():
            for q in e.citas:
                assert not any(q.inicio < s.fin and s.inicio < q.fin for s in r.datos_personales), (r.nota_id, q)


# ------------------------------------------------------------------------------------------- CA3
def test_ca3_se_detectan_exactamente_las_10_notas_con_datos_personales(resultados):
    con_datos = {r.nota_id for r in resultados if r.datos_personales}
    assert con_datos == NOTAS_CON_DATOS_PERSONALES


def _sin_fugas(archivos, todos: set[str]) -> None:
    for archivo in archivos:
        contenido = archivo.read_text(encoding="utf-8")
        versiones = [contenido, _sin_tildes(contenido).lower(),
                     re.sub(r"(?<=\d)[\s.\-()]+(?=\d)", "", contenido)]  # "+56 9 5555-0123" -> "+56955550123"
        for valor in todos:
            if valor.isdigit():
                patron = re.compile(re.escape(valor))
            else:
                patron = re.compile(rf"(?<!\w){re.escape(valor)}(?!\w)", re.IGNORECASE)
            for version in versiones:
                assert not patron.search(version), f"Fuga de un dato personal en {archivo.name}"


def test_ca3_ningun_dato_personal_en_ninguna_salida(salidas, notas_por_id):
    """Canario: busca cada dato personal (y sus variantes) en TODO lo que el asistente escribe."""
    archivos = list(salidas.iterdir())
    assert {a.name for a in archivos} >= {"resultados.csv", "evidencia.jsonl", "avisos.md", "avisos.csv", "manifest.json"}
    _sin_fugas(archivos, set().union(*canarios(notas_por_id).values()))


def test_ca3_nada_de_lo_enviado_al_modelo_tiene_datos_personales(notas_por_id):
    """CA3 «ni en lo enviado a un modelo»: cache_llm/ guarda, para cada llamada, exactamente el texto que recibió
    el modelo y su respuesta. Es el registro auditable, y el canario lo recorre completo."""
    archivos = sorted((RAIZ / "cache_llm").glob("*.jsonl"))
    cfg = cargar_config_llm()
    assert RAIZ / "cache_llm" / nombre_archivo(cfg.modelo) in archivos
    _sin_fugas(archivos, set().union(*canarios(notas_por_id).values()))
    enviados = [json.loads(l)["enviado"] for a in archivos for l in a.read_text(encoding="utf-8").splitlines() if l]
    con_contacto = [t for t in enviados if "Datos de contacto" in t]
    assert con_contacto and all("[NOMBRE]" in t for t in con_contacto)


def test_ca3_el_texto_que_se_procesa_ya_viene_sanitizado(notas_por_id):
    from asistente.privacidad import sanitizar
    for nota_id, valores in canarios(notas_por_id).items():
        limpio = sanitizar(notas_por_id[nota_id].texto).texto
        for v in valores:
            if not v.isdigit():
                assert not re.search(rf"(?<!\w){re.escape(v)}(?!\w)", limpio, re.IGNORECASE), (nota_id, "dato visible")
        assert not re.search(r"\d{4}\s?\d{4}", limpio.split("Datos de contacto")[-1])


def test_ca3_nada_sale_a_la_red(notas, estudio, monkeypatch):
    """Ningún modelo externo: el asistente completo (reglas + lecturas del modelo desde la caché) corre con la red
    bloqueada. En vivo, el cliente solo habla con 127.0.0.1 (ver test_llm.py)."""
    def bloquear(*_a, **_k):
        raise AssertionError("El asistente intentó abrir una conexión de red")
    monkeypatch.setattr(socket.socket, "connect", bloquear)
    monkeypatch.setattr(socket, "create_connection", bloquear)
    cfg = cargar_config_llm()
    assert len(procesar(notas, estudio, lector=LectorModelo(cfg.modelo, cfg, modo="replay"))) == 60
    assert len(procesar(notas, estudio)) == 60


# ------------------------------------------------------------------------------------------- CA4 / CA5
def test_ca4_nota_025_sin_hba1c_queda_en_revisar(por_id):
    r = por_id["NOTA-025"]
    assert r.criterios["hba1c"].estado == "sin_info"
    assert r.decision.resultado == "revisar"
    assert "hba1c" in r.decision.faltan


def test_ca5_nota_028_con_insulina_queda_no_candidato_con_la_frase(por_id, notas_por_id):
    r = por_id["NOTA-028"]
    e = r.criterios["insulina"]
    assert e.estado == "cumple"
    assert r.decision.resultado == "no_candidato"
    assert e.citas and all("insulina" in q.texto.lower() for q in e.citas)
    assert all(notas_por_id["NOTA-028"].texto[q.inicio:q.fin] == q.texto for q in e.citas)


# ------------------------------------------------------------------------------------------- CA6
def test_ca6_avisos_cortos_con_codigo_y_sin_datos_personales(resultados, notas_por_id):
    todos = set().union(*canarios(notas_por_id).values())
    avisos = [r for r in resultados if r.aviso]
    assert len(avisos) == sum(r.decision.resultado in ("candidato", "revisar") for r in resultados)
    for r in avisos:
        t = r.aviso.texto
        assert len(t.split()) <= 60 and len(re.findall(r"\w+", t)) <= 60 and contar_palabras(t) <= 60, r.nota_id
        assert re.findall(r"PAC-\w+", t) == [r.paciente], r.nota_id
        assert detectar(t) == [], (r.nota_id, detectar(t))
        assert not any(re.search(rf"(?<!\w){re.escape(v)}(?!\w)", t, re.IGNORECASE) for v in todos)
        assert "Cumple" in t or "Falta" in t
        assert "No se contacta al paciente" in t


def test_ca6_no_candidatos_no_generan_aviso(resultados):
    assert all(r.aviso is None for r in resultados if r.decision.resultado == "no_candidato")


# ------------------------------------------------------------------------------------------- etiquetas
def test_coincide_con_las_30_etiquetas(por_id, etiquetas):
    errores = [(i, por_id[i].decision.resultado, e["resultado"]) for i, e in etiquetas.items()
               if por_id[i].decision.resultado != e["resultado"]]
    assert errores == []


@pytest.mark.parametrize("criterio", CRITERIOS)
def test_cada_criterio_coincide_con_las_etiquetas(criterio, por_id, etiquetas):
    errores = [(i, por_id[i].criterios[criterio].estado, e[criterio]) for i, e in etiquetas.items()
               if por_id[i].criterios[criterio].estado != e[criterio]]
    assert errores == []


@pytest.mark.parametrize("criterio", CRITERIOS)
def test_el_lector_de_reglas_solo_tambien_coincide(criterio, por_id, etiquetas):
    errores = [(i, por_id[i].reglas[criterio].estado, e[criterio]) for i, e in etiquetas.items()
               if por_id[i].reglas[criterio].estado != e[criterio]]
    assert errores == []


def test_el_modelo_nunca_descarta_solo_en_las_60_notas(resultados):
    """R5 sobre los datos reales: todo criterio que descarta en el resultado final ya descartaba en las reglas."""
    assert all(r.modelo is not None for r in resultados)
    for r in resultados:
        reglas_descartan = set(decidir(r.reglas).descartan)
        assert set(r.decision.descartan) <= reglas_descartan, (r.nota_id, r.decision.descartan, reglas_descartan)


def test_regla_de_decision_y_precedencia(por_id):
    from asistente.extractor import Evaluacion
    base = {c: Evaluacion(c, "cumple" if c in ("edad", "diagnostico", "hba1c") else "no_cumple", "") for c in CRITERIOS}
    assert decidir(base).resultado == "candidato"
    assert decidir({**base, "embarazo": Evaluacion("embarazo", "no_aplica", "")}).resultado == "candidato"
    assert decidir({**base, "renal": Evaluacion("renal", "sin_info", "")}).resultado == "revisar"
    falta_y_excluye = {**base, "renal": Evaluacion("renal", "sin_info", ""), "insulina": Evaluacion("insulina", "cumple", "")}
    assert decidir(falta_y_excluye).resultado == "no_candidato"
    assert decidir({**base, "edad": Evaluacion("edad", "no_cumple", "")}).resultado == "no_candidato"
