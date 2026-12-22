"""Abrir todo con un archivo (abrir.bat, python -m asistente abrir), con un Ollama de mentira: no descarga ni enciende nada."""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import threading
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from asistente import abrir as modulo
from asistente.configuracion import RAIZ
from asistente.llm import cargar_config_llm, estado_llm

BAT = RAIZ / "abrir.bat"


class OllamaFalso:
    """Contesta /api/version, /api/tags y /api/chat. Apagado hasta que se llama a encender()."""

    def __init__(self) -> None:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.puerto = s.getsockname()[1]
        self.modelos: list[dict] = []
        self.pedidos: list[tuple[str, dict]] = []
        self.servidor = None

    def encender(self) -> None:
        falso = self

        class Manejador(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _contestar(self, datos):
                cuerpo = json.dumps(datos).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(cuerpo)))
                self.end_headers()
                self.wfile.write(cuerpo)

            def do_GET(self):
                self._contestar({"version": "0.0.1"} if self.path == "/api/version" else {"models": falso.modelos})

            def do_POST(self):
                falso.pedidos.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
                self._contestar({})

        self.servidor = ThreadingHTTPServer(("127.0.0.1", self.puerto), Manejador)
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()


class ProcesoFalso:
    def __init__(self, vivo: bool = True) -> None:
        self.vivo, self.terminado = vivo, False

    def poll(self):
        return None if self.vivo else 1

    def wait(self, timeout=None):
        if self.vivo:
            raise subprocess.TimeoutExpired("ollama", timeout)

    def terminate(self):
        self.vivo, self.terminado = False, True


@pytest.fixture
def ollama():
    o = OllamaFalso()
    yield o
    if o.servidor:
        o.servidor.shutdown()
        o.servidor.server_close()


@pytest.fixture
def config(ollama):
    return replace(cargar_config_llm(), url=f"http://127.0.0.1:{ollama.puerto}")


def _llegan(ollama, cuantos: int) -> list[tuple[str, dict]]:
    """El modelo se carga en otro hilo: se espera a que llegue el pedido."""
    espera = threading.Event()
    for _ in range(100):
        if len(ollama.pedidos) >= cuantos:
            break
        espera.wait(0.05)
    return ollama.pedidos


# ------------------------------------------------------------------------------------------- estado
def test_conectado_exige_que_ollama_responda_y_tenga_el_modelo(ollama, config):
    """«Funcionando con LLM local» no puede salir si el modelo falta o si corre en un servidor remoto."""
    assert estado_llm(config) == {"estado": "apagado", "modelo": config.modelo, "ollama": None}
    ollama.encender()
    ollama.modelos = [{"name": "otro:1b"}]
    assert estado_llm(config) == {"estado": "falta_modelo", "modelo": config.modelo, "ollama": "0.0.1"}
    ollama.modelos = [{"name": config.modelo, "remote_host": "https://ollama.com"}]
    assert estado_llm(config)["estado"] == "falta_modelo"
    ollama.modelos = [{"name": config.modelo}]
    assert estado_llm(config)["estado"] == "conectado"
    assert estado_llm(config, "otro:1b")["estado"] == "falta_modelo"


# ------------------------------------------------------------------------------------------- preparar
def test_enciende_ollama_solo_para_este_equipo_y_carga_el_modelo(ollama, config, monkeypatch):
    ollama.modelos, llamadas = [{"name": config.modelo}], []

    def popen(orden, env, **resto):
        llamadas.append((orden, env["OLLAMA_HOST"]))
        ollama.encender()
        return ProcesoFalso()

    monkeypatch.setenv("OLLAMA_HOST", "0.0.0.0")                       # aunque el sistema lo tenga abierto a la red
    monkeypatch.setattr(modulo, "buscar_ollama", lambda: "ollama")
    monkeypatch.setattr(modulo.subprocess, "Popen", popen)
    proceso = modulo.preparar(config)
    assert llamadas == [(["ollama", "serve"], f"127.0.0.1:{ollama.puerto}")] and proceso.vivo
    (ruta, pedido), = _llegan(ollama, 1)                               # se adelanta la carga, sin mandar ninguna nota
    assert (ruta, pedido["model"], pedido["messages"], pedido["options"]) == ("/api/chat", config.modelo, [], config.opciones)


def test_si_ollama_ya_estaba_abierto_no_lo_apaga(ollama, config, monkeypatch):
    ollama.encender()
    ollama.modelos = [{"name": config.modelo}]
    monkeypatch.setattr(modulo.subprocess, "Popen", lambda *a, **k: pytest.fail("no tenía que encender otro"))
    assert modulo.preparar(config) is None


def test_sin_ollama_explica_como_instalarlo_y_la_pantalla_se_abre_igual(config, monkeypatch, capsys):
    monkeypatch.setattr(modulo, "buscar_ollama", lambda: None)
    assert modulo.preparar(config) is None
    assert "https://ollama.com/download" in capsys.readouterr().out


@pytest.mark.parametrize("respuesta, descarga", [(True, True), (False, False)])
def test_no_descarga_el_modelo_sin_preguntar(ollama, config, monkeypatch, capsys, respuesta, descarga):
    ollama.encender()
    ordenes = []

    def run(orden, **resto):
        ordenes.append(orden)
        ollama.modelos = [{"name": config.modelo}]

    monkeypatch.setattr(modulo, "buscar_ollama", lambda: "ollama")
    monkeypatch.setattr(modulo, "_confirmar", lambda pregunta: respuesta)
    monkeypatch.setattr(modulo.subprocess, "run", run)
    assert modulo.preparar(config) is None
    salida = capsys.readouterr().out
    assert "8 GB" in salida and ordenes == ([["ollama", "pull", config.modelo]] if descarga else [])
    assert (f"ollama pull {config.modelo}" in salida) is not descarga


def test_sin_una_consola_donde_preguntar_no_descarga(monkeypatch):
    monkeypatch.setattr(modulo.sys, "stdin", None)
    assert modulo._confirmar("¿Descargarlo ahora?") is False


def test_si_ollama_no_parte_lo_dice_y_no_lo_deja_a_medias(config, monkeypatch, capsys):
    monkeypatch.setattr(modulo, "buscar_ollama", lambda: "ollama")
    monkeypatch.setattr(modulo.subprocess, "Popen", lambda *a, **k: ProcesoFalso(vivo=False))
    assert modulo.preparar(config) is None and "no respondió" in capsys.readouterr().out


# ------------------------------------------------------------------------------------------- abrir y cerrar
def test_abre_el_navegador_en_un_puerto_libre_y_al_final_apaga_lo_que_encendio(tmp_path, monkeypatch):
    proceso, abiertas = ProcesoFalso(), []
    monkeypatch.setattr(modulo, "preparar", lambda config: proceso)
    monkeypatch.setattr(modulo.webbrowser, "open", abiertas.append)
    monkeypatch.setattr("asistente.pantalla.Servidor.serve_forever", lambda self: None)
    with socket.socket() as otro:
        otro.bind(("127.0.0.1", 0))
        otro.listen()
        ocupado = otro.getsockname()[1]
        assert modulo.abrir(ocupado, tmp_path / "acciones.csv") == 0
    direccion, = abiertas
    assert direccion.startswith("http://127.0.0.1:") and ocupado < int(direccion.rsplit(":", 1)[1]) < ocupado + 10
    assert proceso.terminado


# ------------------------------------------------------------------------------------------- abrir.bat
def test_abrir_bat_lo_entiende_cmd():
    """cmd no lee bien las tildes ni los saltos de línea de Unix, y git no puede cambiarlos (.gitattributes)."""
    datos = BAT.read_bytes()
    assert datos.isascii() and datos.count(b"\n") == datos.count(b"\r\n") > 10
    assert datos.count(b"-m asistente abrir") == 2 and b"(3, 10)" in datos
    assert "\n*.bat -text\n" in (RAIZ / ".gitattributes").read_text(encoding="utf-8")


@pytest.mark.skipif(os.name != "nt", reason="abrir.bat es para Windows")
def test_abrir_bat_dentro_de_un_zip_dice_que_hay_que_extraerlo(tmp_path):
    """Con doble clic dentro del ZIP, Windows saca solo ese archivo."""
    shutil.copy(BAT, tmp_path)
    r = subprocess.run(["cmd", "/c", str(tmp_path / BAT.name)], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30)
    assert "extraerlo completo" in r.stdout and "Python" not in r.stdout
