"""La pantalla (python -m asistente pantalla): muestra lo mismo que las salidas, registra con las reglas de la consola y no
deja entrar a otras páginas."""
from __future__ import annotations

import csv
import inspect
import json
import re
import socket
import threading
import urllib.error
import urllib.request

import pytest

from asistente import pantalla as modulo
from asistente.configuracion import RUTA_SALIDA
from asistente.ejemplos import CASOS
from asistente.en_linea import SOLO_EN_LINEA
from asistente.extractor import CRITERIOS
from asistente.llm import cargar_config_llm
from asistente.pantalla import ARCHIVOS, FUENTES, MAX_CUERPO, WEB, Pantalla, Servidor, manejador, servir
from asistente.privacidad import detectar
from asistente.registro import MOTIVOS_FRECUENTES, leer, registrar
from test_aceptacion import _sin_fugas, canarios

NOTA = "Paciente mujer de 47 años. DM2 diagnosticada en marzo de 2018. HbA1c 8,4 %. VFG 95. Test de embarazo negativo. Sin insulina."


@pytest.fixture(scope="module")
def pantalla():
    p = Pantalla()
    p.llm = lambda modelo=None: {"estado": "apagado", "modelo": p.config.modelo, "ollama": None}   # aunque Ollama esté abierto aquí
    return p


@pytest.fixture(autouse=True)
def registro(pantalla, tmp_path):
    pantalla.registro = tmp_path / "acciones.csv"
    return pantalla.registro


@pytest.fixture(scope="module")
def servidor(pantalla):
    srv = Servidor(("127.0.0.1", 0), manejador(pantalla))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def _abrir(url, cuerpo=None, cabeceras=None):
    """Código, cabeceras y texto de la respuesta. cuerpo: dict (se manda como JSON) o bytes."""
    datos = json.dumps(cuerpo).encode() if isinstance(cuerpo, dict) else cuerpo
    req = urllib.request.Request(url, data=datos, headers={"Content-Type": "application/json", **(cabeceras or {})})
    try:
        r = urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=30)
    except urllib.error.HTTPError as error:
        r = error
    with r:
        return r.status, r.headers, r.read().decode("utf-8")


def _json(url, cuerpo=None):
    codigo, _, texto = _abrir(url, cuerpo)
    return codigo, json.loads(texto)


def _eventos(texto):
    return [json.loads(linea) for linea in texto.splitlines() if linea]


# ------------------------------------------------------------------------------------------- página
def test_entrega_la_pagina_y_prohibe_conectarse_a_otro_sitio(servidor):
    for ruta, (nombre, tipo) in ARCHIVOS.items():
        codigo, cabeceras, texto = _abrir(servidor + ruta)
        assert codigo == 200 and cabeceras["Content-Type"].startswith(tipo) and texto == (WEB / nombre).read_text(encoding="utf-8")
        assert cabeceras["Content-Security-Policy"].startswith("default-src 'self'")
        assert set(re.findall(r"https?://[^\"' )]+", texto)) <= {"http://www.w3.org/2000/svg"}, nombre   # solo el nombre del formato SVG
    assert {p.name for p in WEB.iterdir()} - SOLO_EN_LINEA == {nombre for nombre, _ in ARCHIVOS.values()}


def test_los_limites_que_muestra_la_pantalla_son_los_del_estudio(estudio):
    js = (WEB / "comun.js").read_text(encoding="utf-8")
    coma = lambda x: f"{x:.1f}".replace(".", ",")  # noqa: E731
    for texto in (f"entre {estudio.edad_min} y {estudio.edad_max} años", f"entre {coma(estudio.hba1c_min)} y {coma(estudio.hba1c_max)} %",
                  f"VFG < {estudio.vfg_grave_menor_a:g}", f"mayores de {estudio.embarazo_no_aplica_sobre_edad}",
                  f"en los últimos {estudio.otro_estudio_meses} meses"):
        assert texto in js, texto
    assert json.loads(re.search(r"const CRITERIOS = (\[.+?\]);", js)[1]) == list(CRITERIOS)


def test_el_catalogo_trae_las_notas_los_modelos_y_los_casos(servidor):
    _, d = _json(servidor + "/api/notas")
    assert len(d["fuentes"]["oficial"]["notas"]) == 60 and len(d["fuentes"]["variantes"]["notas"]) == 7
    assert {m["nombre"] for m in d["modelos"]} == set(cargar_config_llm().candidatos) and all(m["en_cache"] for m in d["modelos"])
    assert [c["clave"] for c in d["ejemplos"]] == [c["clave"] for c in CASOS]


# ------------------------------------------------------------------------------------------- la IA
def test_la_senal_solo_dice_que_el_llm_local_funciona_si_esta_conectado(servidor):
    """La página pinta lo que contesta /api/llm. Los tres estados de llm.estado_llm() se prueban en test_abrir.py."""
    assert _json(servidor + "/api/llm") == (200, {"estado": "apagado", "modelo": cargar_config_llm().modelo, "ollama": None})
    js = (WEB / "comun.js").read_text(encoding="utf-8")
    assert re.findall(r'^  (\w+): \["Funcionando con LLM local"', js, flags=re.M) == ["conectado"]
    assert set(re.findall(r"^  (\w+): \[", js.split("const SENAL_IA = {")[1].split("};")[0], flags=re.M)) == {
        "conectado", "falta_modelo", "apagado", "en_linea"}


def test_la_ficha_cuenta_que_hizo_la_ia(servidor):
    """El caso «ia»: dos frases que las reglas no entienden y el modelo sí, y qué habría pasado sin él."""
    pedido = {"texto": CASOS[0]["texto"], "sexo": CASOS[0]["sexo"], "numero": 1}
    con, sin = (_json(servidor + "/api/evaluar", pedido | {"modo": modo})[1] for modo in ("auto", "reglas"))
    assert (con["resultado"], con["ia"]["sin_ia"], sin["resultado"], sin["ia"]) == ("candidato", "revisar", "revisar", None)
    vias = {c["criterio"]: c["via"] for c in con["criterios"]}
    assert {c for c, via in vias.items() if via == "completa_modelo"} == {"insulina", "otro_estudio"}
    # Embarazo no se cuenta: en un hombre lo decide el código, no el modelo.
    assert set(con["ia"]["citas"]) == set(CRITERIOS) - {"embarazo"} and con["ia"]["sin_mencion"] == con["ia"]["descartadas"] == []
    faltante = _json(servidor + "/api/evaluar", {"fuente": "oficial", "nota_id": "NOTA-013", "modo": "replay"})[1]
    assert faltante["ia"]["sin_mencion"] == ["otro_estudio"] and faltante["ia"]["sin_ia"] == faltante["resultado"] == "revisar"


# ------------------------------------------------------------------------------------------- pacientes
def test_la_bandeja_del_medico_es_la_de_las_salidas(servidor):
    """Los mismos 32 avisos que outputs/avisos.csv, con el mismo texto y en el mismo orden."""
    _, d = _json(servidor + "/api/pacientes")
    with open(RUTA_SALIDA / "avisos.csv", encoding="utf-8-sig", newline="") as f:
        avisos = [(a["paciente"], a["medico_id"], a["aviso"]) for a in csv.DictReader(f)]
    assert len(d["pacientes"]) == 60 and len(avisos) == 32
    assert [(p["paciente"], p["medico_id"], p["aviso"]["texto"]) for p in d["pacientes"] if p["aviso"]] == avisos
    with open(RUTA_SALIDA / "resultados.csv", encoding="utf-8-sig", newline="") as f:
        assert {p["nota_id"]: p["resultado"] for p in d["pacientes"]} == {r["nota_id"]: r["resultado"] for r in csv.DictReader(f)}


def test_ca3_la_pantalla_no_recibe_datos_personales(servidor, notas_por_id, tmp_path):
    archivo = tmp_path / "pacientes.json"
    archivo.write_text(_abrir(servidor + "/api/pacientes")[2], encoding="utf-8")
    _sin_fugas([archivo], set().union(*canarios(notas_por_id).values()))


def test_las_dos_pestanas_dicen_lo_mismo(servidor):
    """La ficha del médico y el árbol salen de la misma traza."""
    pedido = {"fuente": "oficial", "nota_id": "NOTA-019", "modo": "replay"}
    codigo, cabeceras, texto = _abrir(servidor + "/api/flujo", pedido)
    assert codigo == 200 and cabeceras["Content-Type"].startswith("application/x-ndjson")
    datos = {e["etapa"]: e["datos"] for e in _eventos(texto)}
    _, ficha = _json(servidor + "/api/evaluar", pedido)
    assert (ficha["resultado"], ficha["aviso"]["texto"], ficha["alertas"]) == (
        datos["decision"]["resultado"], datos["aviso"]["texto"], datos["decision"]["alertas"])
    assert ficha == next(p for p in _json(servidor + "/api/pacientes")[1]["pacientes"] if p["nota_id"] == "NOTA-019")


# ------------------------------------------------------------------------------------------- nota nueva
def test_una_nota_escrita_a_mano_sin_ollama_la_leen_las_reglas_y_se_dice(servidor):
    _, f = _json(servidor + "/api/evaluar", {"texto": NOTA + " Avisar a su hija Yusneidy, fono 9 5555 0123.", "sexo": "2", "numero": 4})
    assert (f["nota_id"], f["paciente"], f["resultado"], f["faltan"], f["ia"]) == ("PRUEBA-004", "PAC-004", "revisar", ["otro_estudio"], None)
    assert "Yusneidy" not in json.dumps(f, ensure_ascii=False) and "5555" not in json.dumps(f)
    eventos = _eventos(_abrir(servidor + "/api/flujo", {"texto": NOTA, "sexo": "2", "modo": "reglas"})[2])
    assert "lector_b_envio" not in {e["etapa"] for e in eventos} and eventos[-1]["etapa"] == "salida"


def test_un_emoji_cortado_no_bota_la_nota(servidor):
    assert _json(servidor + "/api/evaluar", {"texto": NOTA + " \ud83d", "sexo": "2"})[1]["faltan"] == ["otro_estudio"]


def test_un_caso_y_una_nota_de_las_bases_usan_la_lectura_guardada_del_modelo(servidor):
    """Así el jurado ve la doble lectura aunque no tenga Ollama, también al volver a evaluar una nota de las bases."""
    caso = CASOS[0]
    guardada = next(p for p in _json(servidor + "/api/pacientes")[1]["pacientes"] if p["datos_ocultos"])
    for texto, sexo, esperado in ((caso["texto"], caso["sexo"], caso["esperado"]),
                                  (guardada["texto_sanitizado"], guardada["sexo_codigo"], guardada["resultado"])):
        _, f = _json(servidor + "/api/evaluar", {"texto": texto, "sexo": sexo, "numero": 1, "modo": "auto"})
        assert (f["resultado"], f["ia"]["modelo"], f["ia"]["en_vivo"]) == (esperado, cargar_config_llm().modelo, False)


def test_la_nota_al_azar_trae_su_respuesta(servidor):
    _, n = _json(servidor + "/api/azar?semilla=12")
    assert n == _json(servidor + "/api/azar?semilla=12")[1] and n["semilla"] == 12
    assert _json(servidor + "/api/evaluar", {"texto": n["texto"], "sexo": n["sexo"]})[1]["resultado"] == n["esperado"]
    assert _json(servidor + "/api/azar")[0] == 200


# ------------------------------------------------------------------------------------------- registro (R7)
def test_la_accion_del_medico_queda_en_el_mismo_registro_que_usa_la_consola(servidor, registro):
    codigo, fila = _json(servidor + "/api/registrar", {"paciente": "PAC-306", "accion": "visto", "medico_id": "MED-99"})
    assert codigo == 200 and fila["guardado"] is True
    codigo, _ = _json(servidor + "/api/registrar", {"paciente": "PAC-306", "accion": "descarto", "motivo": MOTIVOS_FRECUENTES[0]})
    assert codigo == 200
    assert [(a.paciente, a.medico_id, a.accion, a.motivo) for a in leer(registro)] == [
        ("PAC-306", "MED-03", "visto", ""), ("PAC-306", "MED-03", "descarto", "No quiere participar")]   # el médico sale de la ficha
    registrar(registro, "PAC-311", "acepto_evaluar", "MED-03")                                      # y lo que anota la consola se ve aquí
    estado = _json(servidor + "/api/pacientes")[1]["registro"]
    assert {p: a["accion"] for p, a in estado.items()} == {"PAC-306": "descarto", "PAC-311": "acepto_evaluar"}


@pytest.mark.parametrize("pedido, mensaje", [
    ({"paciente": "PAC-306", "accion": "descarto"}, "motivo"),
    ({"paciente": "PAC-306", "accion": "descarto", "motivo": "Yusneidy dice que no, fono 9 5555 0123"}, "datos personales"),
    ({"paciente": "PAC-309", "accion": "visto"}, "no tiene un aviso"),                              # es no candidato
    ({"paciente": "PAC-306", "accion": "llamar"}, "desconocida"),
    ({}, "desconocida"),
])
def test_lo_que_la_consola_rechaza_la_pantalla_tambien(servidor, registro, pedido, mensaje):
    codigo, respuesta = _json(servidor + "/api/registrar", pedido)
    assert codigo == 400 and mensaje in respuesta["error"] and "Yusneidy" not in respuesta["error"]
    assert not registro.exists()


def test_cambiar_una_decision_exige_decirlo_y_no_borra_la_anterior(servidor, registro):
    ruta, acepta = servidor + "/api/registrar", {"paciente": "PAC-306", "accion": "acepto_evaluar"}
    descarta = {"paciente": "PAC-306", "accion": "descarto", "motivo": "Vive lejos y no puede viajar"}
    assert _json(ruta, acepta)[0] == 200
    codigo, respuesta = _json(ruta, descarta)
    assert codigo == 400 and "corregir" in respuesta["error"]
    assert _json(ruta, descarta | {"corregir": True})[0] == 200
    assert [(a.accion, a.correccion) for a in leer(registro)] == [("acepto_evaluar", False), ("descarto", True)]


def test_una_nota_de_prueba_se_valida_pero_no_se_guarda(servidor, registro):
    prueba = {"paciente": "PAC-004", "prueba": True}
    codigo, fila = _json(servidor + "/api/registrar", prueba | {"accion": "acepto_evaluar"})
    assert codigo == 200 and fila["guardado"] is False
    assert _json(servidor + "/api/registrar", prueba | {"accion": "descarto", "motivo": "Lo pidió Yusneidy"})[0] == 400
    assert not registro.exists()


def test_los_motivos_que_ofrece_la_pantalla_pasan_el_escudo():
    assert [m for m in MOTIVOS_FRECUENTES if detectar(m)] == []


# ------------------------------------------------------------------------------------------- quién puede entrar
def test_escucha_solo_en_este_equipo():
    assert '("127.0.0.1", puerto)' in inspect.getsource(modulo.servir)


@pytest.mark.parametrize("cabeceras", [{"Host": "otro.example"}, {"Origin": "https://otro.example"}, {"Origin": "null"},
                                       {"Host": "127.0.0.1.otro.example"}])
def test_otra_pagina_web_no_puede_leer_ni_registrar(servidor, registro, cabeceras):
    """Una página cualquiera abierta en el mismo navegador podría intentar hablar con 127.0.0.1."""
    assert _abrir(servidor + "/api/pacientes", cabeceras=cabeceras)[0] == 403
    assert _abrir(servidor + "/api/registrar", {"paciente": "PAC-306", "accion": "visto"}, cabeceras)[0] == 403
    assert not registro.exists()


@pytest.mark.parametrize("ruta, cuerpo, cabeceras, codigo", [
    ("/api/evaluar", b"texto=hola", {"Content-Type": "application/x-www-form-urlencoded"}, 415),
    ("/api/evaluar", b" " * (10 * MAX_CUERPO), {}, 413),
    ("/api/evaluar", b"{no es json", {}, 400),
    ("/api/evaluar", '{"texto": "años"}'.encode("latin-1"), {}, 400),
    ("/api/evaluar", b"[1, 2]", {}, 400),
    ("/api/evaluar", {"nota_id": "NOTA-999"}, {}, 400),
    ("/api/evaluar", {"texto": NOTA, "numero": 306}, {}, 400),            # ese código es de un paciente del paquete
    ("/api/evaluar", {"texto": NOTA, "sexo": "77"}, {}, 400),
    ("/api/flujo", {"nota_id": "NOTA-001", "modelo": "otro:1b"}, {}, 400),
    ("/api/flujo", {"nota_id": "NOTA-001", "modo": "nube"}, {}, 400),
    ("/api/otra", {}, {}, 404),
    ("/../README.md", None, {}, 404),
], ids=lambda v: str(v)[:40])
def test_un_pedido_raro_recibe_un_error_claro(servidor, ruta, cuerpo, cabeceras, codigo):
    recibido, _, texto = _abrir(servidor + ruta, cuerpo, cabeceras)
    assert recibido == codigo and json.loads(texto)["error"]


def test_si_el_puerto_esta_ocupado_lo_dice(capsys):
    with socket.socket() as otro:
        otro.bind(("127.0.0.1", 0))
        otro.listen()
        assert servir(otro.getsockname()[1]) == 1
    assert "ya está ocupado" in capsys.readouterr().err


def test_las_fuentes_de_la_pantalla_existen():
    assert all(notas.exists() and etiquetas.exists() for notas, etiquetas, _ in FUENTES.values())
