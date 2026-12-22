"""Abre todo con un solo paso: enciende el LLM local, levanta la pantalla y abre el navegador.

    python -m asistente abrir              # en Windows, doble clic en abrir.bat

- Si Ollama está instalado y cerrado, lo enciende. Al terminar apaga solo el que encendió.
- Si falta el modelo, pregunta antes de descargarlo.
- Sin Ollama la pantalla se abre igual: las notas de las bases ya traen la lectura de la IA.
"""
from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from urllib.parse import urlsplit

from .configuracion import RUTA_REGISTRO
from .llm import ClienteOllama, ConfigLLM, ErrorModelo, cargar_config_llm, estado_llm
from .pantalla import servir

SIN_OLLAMA = """No encontré Ollama, el programa gratuito que corre la IA en este equipo.
  1. Instálelo desde https://ollama.com/download
  2. Cierre esta ventana y abra este archivo otra vez.
Mientras tanto abro la pantalla sin él: las notas de las bases ya traen la lectura de la IA, pero una nota nueva la leerán
solo las reglas."""


def buscar_ollama() -> str | None:
    """También donde lo deja el instalador: recién instalado, puede que esta consola todavía no lo tenga en el PATH."""
    windows, mac = Path(os.environ.get("LOCALAPPDATA", ".")) / "Programs/Ollama/ollama.exe", Path("/Applications/Ollama.app/Contents/Resources/ollama")
    return shutil.which("ollama") or next((str(r) for r in (windows, mac) if r.is_file()), None)


def _entorno(config: ConfigLLM) -> dict[str, str]:
    """Ollama escuchando solo en este equipo, aunque el sistema tenga configurado otra cosa."""
    return {**os.environ, "OLLAMA_HOST": urlsplit(config.url).netloc}


def encender(programa: str, config: ConfigLLM, espera_s: float = 40) -> subprocess.Popen | None:
    """Comparte esta consola: al cerrar la ventana se cierra también."""
    callado = subprocess.DEVNULL
    proceso = subprocess.Popen([programa, "serve"], env=_entorno(config), stdin=callado, stdout=callado, stderr=callado)
    limite = time.monotonic() + espera_s
    while time.monotonic() < limite and proceso.poll() is None:
        if estado_llm(config)["estado"] != "apagado":
            return proceso
        time.sleep(0.3)
    apagar(proceso)
    return None


def apagar(proceso: subprocess.Popen) -> None:
    """Con Ctrl+C, Ollama ya recibió la misma señal y se está cerrando: se le da tiempo antes de cortarlo."""
    try:
        proceso.wait(timeout=8)
    except subprocess.TimeoutExpired:
        proceso.terminate()
        proceso.wait(timeout=8)


def _confirmar(pregunta: str) -> bool:
    if not sys.stdin or not sys.stdin.isatty():
        return False
    return input(f"{pregunta} [s/N] ").strip().lower() in ("s", "si", "sí")


def _cargar_en_memoria(config: ConfigLLM) -> None:
    """Se adelanta mientras se abre la pantalla: si no, la primera nota espera a que el modelo se cargue."""
    try:
        ClienteOllama(config.url, config.timeout_s).cargar(config.modelo, config.opciones, config.keep_alive)
    except ErrorModelo:
        pass                                          # si algo falla, lo dirá la primera lectura


def preparar(config: ConfigLLM) -> subprocess.Popen | None:
    """Deja el modelo listo para leer. Devuelve el Ollama que encendió, para apagarlo al final."""
    encendido, estado = None, estado_llm(config)["estado"]
    if estado == "apagado":
        programa = buscar_ollama()
        if programa is None:
            print(SIN_OLLAMA)
            return None
        print("Encendiendo Ollama...", flush=True)
        encendido = encender(programa, config)
        estado = estado_llm(config)["estado"]
        if estado == "apagado":
            print("Ollama no respondió. Ábralo a mano; la pantalla avisará cuando se conecte.")
    if estado == "falta_modelo":
        print(f"Falta el modelo que lee las notas: {config.modelo}. Pesa unos 8 GB y se descarga una sola vez.")
        if _confirmar("¿Descargarlo ahora?"):
            subprocess.run([buscar_ollama() or "ollama", "pull", config.modelo], env=_entorno(config), check=False)
            estado = estado_llm(config)["estado"]
        if estado != "conectado":
            print(f"Queda pendiente. Para descargarlo después, abra este archivo otra vez o use: ollama pull {config.modelo}")
    if estado == "conectado":
        threading.Thread(target=_cargar_en_memoria, args=(config,), daemon=True).start()
    return encendido


def puerto_libre(desde: int) -> int:
    """El primero libre desde ese. Si no hay ninguno cerca, devuelve el mismo, y servir() explica el problema."""
    for puerto in range(desde, desde + 10):
        with socket.socket() as prueba:
            try:
                prueba.bind(("127.0.0.1", puerto))
                return puerto
            except OSError:
                continue
    return desde


def abrir(puerto: int = 8790, registro: Path = RUTA_REGISTRO) -> int:
    print("Asistente EST-01\n", flush=True)
    encendido = preparar(cargar_config_llm())
    try:
        return servir(puerto_libre(puerto), registro, al_abrir=webbrowser.open)
    finally:
        if encendido:
            apagar(encendido)
