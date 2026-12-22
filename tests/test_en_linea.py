"""La demo en línea (python -m asistente publicar): contesta lo mismo que la pantalla local, no guarda nada y no publica
datos personales."""
from __future__ import annotations

import json
import re
import zipfile

import pytest

from asistente import pantalla as modulo
from asistente.configuracion import RAIZ, RUTA_NOTAS
from asistente.ejemplos import CASOS, nota_al_azar
from asistente.en_linea import RUTA_DEMO, PantallaEnLinea, atender, publicar
from asistente.ficha import ficha
from asistente.pantalla import MAX_CUERPO, Pantalla
from test_aceptacion import _sin_fugas, canarios


@pytest.fixture(scope="module")
def recien_hecha(tmp_path_factory):
    carpeta = tmp_path_factory.mktemp("en_linea") / "demo"
    publicar(carpeta)
    return carpeta


@pytest.fixture(scope="module")
def local():
    p = Pantalla()
    p.llm = PantallaEnLinea.llm.__get__(p)                           # como en el navegador: sin modelo local
    return p


def _sin_tiempos(x):
    if isinstance(x, dict):
        return {k: _sin_tiempos(v) for k, v in x.items() if k not in ("ms", "total_ms")}
    return [_sin_tiempos(v) for v in x] if isinstance(x, list) else x


def _textos(x) -> set[str]:
    """Todos los textos de un JSON, una vez cada uno y sin los nombres de sus campos."""
    if isinstance(x, (dict, list)):
        return set().union(*map(_textos, x.values() if isinstance(x, dict) else x))
    return {str(x)}


def _contenido(carpeta) -> dict:
    """Cada archivo de la demo, y los de adentro de asistente.zip. Los .json van sin lo que demoró cada etapa."""
    todo = {r.relative_to(carpeta).as_posix(): r.read_bytes() for r in carpeta.rglob("*") if r.is_file()}
    with zipfile.ZipFile(carpeta / "asistente.zip") as z:
        todo["asistente.zip"] = None
        todo |= {f"asistente.zip/{n}": z.read(n) for n in z.namelist()}
    return {n: _sin_tiempos(json.loads(b)) if n.startswith("datos/") else b for n, b in todo.items()}


def test_la_demo_guardada_esta_al_dia(recien_hecha):
    """Si falla: se cambió el código, la página o los datos sin rehacer demo/ (python -m asistente publicar)."""
    guardada, nueva = _contenido(RUTA_DEMO), _contenido(recien_hecha)
    assert sorted(guardada) == sorted(nueva)
    assert [n for n in nueva if guardada[n] != nueva[n]] == []


def test_ca3_la_demo_no_publica_datos_personales(notas_por_id, tmp_path):
    with zipfile.ZipFile(RUTA_DEMO / "asistente.zip") as z:
        assert not [n for n in z.namelist() if RUTA_NOTAS.name in n], "las notas originales no se publican"
        z.extractall(tmp_path)
    valores = set().union(*canarios(notas_por_id).values())
    # En el código y los diccionarios «Fuentes» puede ser otra cosa que un apellido: ahí se buscan los datos completos.
    archivos = [r for r in [*RUTA_DEMO.iterdir(), *tmp_path.rglob("*")] if r.is_file() and r.suffix != ".zip"]
    _sin_fugas(archivos, {v for v in valores if re.search(r"[\s\d@]", v)})
    # En las notas, sus lecturas y sus avisos, también cada nombre y cada apellido por separado.
    datos = _textos([json.loads(r.read_text(encoding="utf-8")) for r in (RUTA_DEMO / "datos").iterdir()])
    textos = tmp_path / "textos.txt"
    textos.write_text("\n".join(sorted(datos)), encoding="utf-8")
    assert "Datos de contacto: [NOMBRE]" in textos.read_text(encoding="utf-8")       # las 10 notas están, con sus marcas
    _sin_fugas([textos, *(tmp_path / "cache_llm").rglob("*.jsonl")], valores)


def test_trae_las_67_notas_evaluadas_igual_que_la_pantalla_local(local):
    flujos = json.loads((RUTA_DEMO / "datos" / "flujos.json").read_text(encoding="utf-8"))
    pedidos = [{"fuente": f, "nota_id": i, "modo": "replay"} for f, notas in local.notas.items() for i in notas]
    assert len(pedidos) == 67 and flujos.keys() == {f"{p['fuente']}:{p['nota_id']}" for p in pedidos}
    for p in pedidos:
        assert _sin_tiempos(flujos[f"{p['fuente']}:{p['nota_id']}"]["ficha"]) == _sin_tiempos(ficha(local.eventos(p))), p


@pytest.mark.parametrize("sin_archivos", [False, True], ids=["con las notas", "como en el navegador"])
def test_una_nota_nueva_da_lo_mismo_que_en_la_pantalla_local(local, monkeypatch, sin_archivos):
    """En el navegador no están las notas del paquete: el asistente tiene que arrancar y leer igual."""
    monkeypatch.setattr("asistente.en_linea._pantalla", None)
    if sin_archivos:
        monkeypatch.setattr(modulo, "FUENTES", {k: (RAIZ / "no-existe.csv", *resto) for k, (_, *resto) in modulo.FUENTES.items()})
    notas = [(c["texto"], c["sexo"]) for c in CASOS] + [(n["texto"], n["sexo"]) for n in (nota_al_azar(s, local.estudio) for s in range(1, 21))]
    for texto, sexo in notas:
        pedido = {"texto": texto, "sexo": sexo, "numero": 5, "modo": "auto"}
        codigo, cuerpo = atender("/api/evaluar", json.dumps(pedido))
        assert codigo == 200 and _sin_tiempos(json.loads(cuerpo)) == _sin_tiempos(ficha(local.eventos(pedido))), texto
    codigo, cuerpo = atender("/api/flujo", json.dumps(pedido))
    assert codigo == 200 and [json.loads(l)["etapa"] for l in cuerpo.splitlines()] == [e["etapa"] for e in local.eventos(pedido)]
    assert json.loads(atender("/api/azar")[1]).keys() == nota_al_azar(1, local.estudio).keys()


def test_valida_la_respuesta_del_medico_pero_no_la_guarda(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    def responder(**pedido):
        codigo, cuerpo = atender("/api/registrar", json.dumps({"paciente": "PAC-306", **pedido}))
        return codigo, json.loads(cuerpo)
    codigo, fila = responder(accion="acepto_evaluar")
    assert codigo == 200 and fila["accion"] == "acepto_evaluar" and fila["guardado"] is False
    assert responder(accion="descarto")[0] == 400
    codigo, error = responder(accion="descarto", motivo="Lo pidió su hija Yusneidy, fono 9 5555 0123")
    assert codigo == 400 and "datos personales" in error["error"]
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("ruta, cuerpo, codigo", [
    ("/api/evaluar", {"texto": "Mujer de 50 años.", "sexo": "x"}, 400), ("/api/evaluar", {"nota_id": "NOTA-999"}, 400),
    ("/api/evaluar", {"texto": "a" * MAX_CUERPO}, 413), ("/api/otra", {}, 404)])
def test_un_pedido_raro_recibe_un_error_claro(ruta, cuerpo, codigo):
    recibido, texto = atender(ruta, json.dumps(cuerpo))
    assert recibido == codigo and json.loads(texto)["error"]


def test_vercel_publica_solo_la_demo_y_la_pagina_solo_puede_bajar_python():
    """El navegador mismo impide que la página mande la nota a otro sitio: solo puede hablar con el suyo y con el de Pyodide."""
    vercel = json.loads((RAIZ / "vercel.json").read_text(encoding="utf-8"))
    assert (vercel["outputDirectory"], vercel["framework"], vercel["buildCommand"], vercel["installCommand"]) == (RUTA_DEMO.name, None, "", "")
    csp = next(h["value"] for h in vercel["headers"][0]["headers"] if h["key"] == "Content-Security-Policy")
    reglas = {r.split()[0]: r.split()[1:] for r in csp.split(";")}
    assert vercel["headers"][0]["source"] == "/(.*)" and reglas["default-src"] == ["'none'"]
    assert reglas["connect-src"] == ["'self'", "https://cdn.jsdelivr.net"]
    sitios = {u for r in RUTA_DEMO.glob("*.js") for u in re.findall(r"https?://[^/\"'`]+", r.read_text(encoding="utf-8"))}
    assert sitios <= {"https://cdn.jsdelivr.net", "http://www.w3.org", "http://127.0.0.1:11434"}, sitios
