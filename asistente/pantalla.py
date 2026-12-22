"""La pantalla del asistente: un servidor local mínimo (solo 127.0.0.1) con dos pestañas.

    python -m asistente abrir              # enciende el LLM local y la abre en el navegador (abrir.py)
    python -m asistente pantalla           # solo la pantalla: abra http://127.0.0.1:8790

- «Médico»: sus pacientes con aviso, la evidencia y los botones que registran su decisión (R7), con las mismas reglas que
  el comando `registrar`.
- «Cómo funciona»: la misma nota, etapa por etapa, sobre el árbol del flujo (traza.py).

Una nota elegida, al azar o escrita a mano pasa por el mismo camino que las del paquete. Si su lectura con el modelo ya está
guardada, se usa esa; si no, se le pide a Ollama y queda en una carpeta temporal, nunca en cache_llm/: la pantalla no
altera la corrida reproducible de la entrega. Arriba dice siempre si el LLM local está conectado; si no lo está, esas notas
las leen solo las reglas.

Nada sale del equipo: el servidor escucha solo en 127.0.0.1, no atiende a otras páginas web y la suya tiene prohibido
conectarse a otro sitio (Content-Security-Policy).
"""
from __future__ import annotations

import json
import os
import random
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .configuracion import RAIZ, RUTA_ETIQUETAS, RUTA_NOTAS, RUTA_REGISTRO, cargar_estudio
from .datos import Nota, codigos_n231, leer_etiquetas, leer_notas
from .ejemplos import CASOS, nota_al_azar
from .ficha import ficha
from .llm import RUTA_CACHE_LLM, ErrorModelo, LectorModelo, cargar_config_llm, estado_llm
from .privacidad import sanitizar
from .registro import MOTIVOS_FRECUENTES, ErrorRegistro, registrar, ultimas, validar
from .traza import trazar

WEB = Path(__file__).with_name("web")
ARCHIVOS = {"/": ("index.html", "text/html"), "/estilo.css": ("estilo.css", "text/css"),
            **{f"/{n}.js": (f"{n}.js", "text/javascript") for n in ("comun", "editor", "medico", "flujo")}}
FUENTES = {
    "oficial": (RUTA_NOTAS, RUTA_ETIQUETAS, "Paquete oficial (60 notas)"),
    "variantes": (RAIZ / "stress" / "variantes_ia2_notas.csv", RAIZ / "stress" / "variantes_ia2_etiquetas.csv",
                  "Variantes difíciles (7 notas)"),
}
CACHE_EJEMPLOS = RUTA_CACHE_LLM / "ejemplos"        # lecturas del modelo para los casos elegidos: se ven sin Ollama
CACHE_EN_VIVO = Path(tempfile.gettempdir()) / "asistente_flujo_cache"
MODOS_PANTALLA = ("auto", "replay", "live", "reglas")
HOSTS = {"127.0.0.1", "localhost", "::1"}
MAX_CUERPO = 200_000
SEGURIDAD = {"Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:",
             "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"}


class PedidoInvalido(ValueError):
    """El navegador pidió algo que no existe o no se permite."""


class Pantalla:
    def __init__(self, registro: Path = RUTA_REGISTRO) -> None:
        self.registro = registro
        self.estudio = cargar_estudio()
        self.sexos, self.tipos = codigos_n231()
        self.config = cargar_config_llm()
        self.notas: dict[str, dict[str, Nota]] = {}
        self.etiquetas: dict[str, dict] = {}
        for clave, (notas, etiquetas, _) in FUENTES.items():
            if notas.exists():
                self.notas[clave] = {n.nota_id: n for n in leer_notas(notas)}
                self.etiquetas[clave] = leer_etiquetas(etiquetas) if etiquetas.exists() else {}
        self._fichas: list[dict] | None = None
        self._llm: dict[str, tuple[float, dict]] = {}
        self._candado = threading.Lock()

    # ------------------------------------------------------------------ modelo local
    def llm(self, modelo: str | None = None) -> dict:
        """Si el modelo está conectado (llm.estado_llm). Se recuerda 5 s: en Windows, notar que está apagado tarda 2 s."""
        modelo = modelo or self.config.modelo
        if modelo not in self._llm or time.monotonic() - self._llm[modelo][0] > 5:
            estado = estado_llm(self.config, modelo)
            self._llm[modelo] = (time.monotonic(), estado)
        return self._llm[modelo][1]

    def lector(self, nota: Nota, modo: str = "auto", modelo: str | None = None) -> LectorModelo | None:
        """auto: la lectura guardada si existe; si no, el modelo en vivo; si no está conectado, None (solo reglas)."""
        modelo = modelo or self.config.modelo
        if modelo not in self.config.candidatos:          # solo los modelos locales evaluados
            raise PedidoInvalido(f"Modelo no permitido: {modelo}")
        if modo not in MODOS_PANTALLA:
            raise PedidoInvalido(f"Modo de lectura desconocido: {modo}")
        if modo == "reglas":
            return None
        if modo != "live":
            texto = sanitizar(nota.texto).texto
            for carpeta in (RUTA_CACHE_LLM, CACHE_EJEMPLOS, CACHE_EN_VIVO):
                guardado = LectorModelo(modelo, self.config, modo="replay", carpeta_cache=carpeta)
                if guardado.cache.obtener(guardado.clave(texto)):
                    return guardado
            if modo == "replay":
                return LectorModelo(modelo, self.config, modo="replay")      # la traza explica que falta en la caché
            if self.llm(modelo)["estado"] != "conectado":
                return None
        return LectorModelo(modelo, self.config, modo="live", carpeta_cache=CACHE_EN_VIVO)

    # ------------------------------------------------------------------ notas
    def nota(self, pedido: dict) -> Nota:
        if pedido.get("texto"):
            numero, sexo = pedido.get("numero", 0), str(pedido.get("sexo", "2"))
            if not isinstance(numero, int) or not 0 <= numero < 300:       # PAC-301 en adelante son los del paquete
                raise PedidoInvalido("El número de la nota de prueba va de 0 a 299.")
            if sexo not in self.sexos:
                raise PedidoInvalido(f"«{sexo}» no es un código de sexo del Decreto N°231.")
            texto = str(pedido["texto"]).encode("utf-8", "replace").decode("utf-8")       # un emoji cortado al pegar no la bota
            return Nota(f"PRUEBA-{numero:03d}", f"PAC-{numero:03d}", "7", sexo, "MED-00", texto)
        nota = self.notas.get(pedido.get("fuente", "oficial"), {}).get(pedido.get("nota_id", ""))
        if nota is None:
            raise PedidoInvalido("Esa nota no existe.")
        return nota

    def eventos(self, pedido: dict):
        nota = self.nota(pedido)
        lector = self.lector(nota, pedido.get("modo") or "auto", pedido.get("modelo"))
        return trazar(nota, self.estudio, self.sexos, self.tipos, lector)

    def catalogo(self) -> dict:
        modelos = [{"nombre": m, "elegido": m == self.config.modelo,
                    "en_cache": LectorModelo(m, self.config, modo="replay").cache.ruta.exists()} for m in self.config.candidatos]
        fuentes = {clave: {"nombre": FUENTES[clave][2], "notas": [
            {"id": i, "resultado_real": self.etiquetas[clave].get(i, {}).get("resultado"),
             "que_prueba": self.etiquetas[clave].get(i, {}).get("que_prueba")} for i in sorted(notas)]}
            for clave, notas in self.notas.items()}
        return {"modelo": self.config.modelo, "llm": self.llm(), "modelos": modelos, "fuentes": fuentes, "ejemplos": CASOS,
                "sexos": self.sexos}

    # ------------------------------------------------------------------ pacientes y registro (R7)
    def pacientes(self) -> list[dict]:
        """Las fichas del paquete oficial, en el orden de los avisos. Se calculan una vez."""
        with self._candado:
            if self._fichas is None:
                lector = LectorModelo(self.config.modelo, self.config, modo="replay")
                fichas = [ficha(trazar(n, self.estudio, self.sexos, self.tipos, lector)) for n in self.notas["oficial"].values()]
                self._fichas = sorted(fichas, key=lambda f: (f["prioridad"], len(f["faltan"]), f["nota_id"]))
            return self._fichas

    def bandeja(self) -> dict:
        """El registro, en cambio, se lee siempre del archivo: puede cambiar desde la consola."""
        return {"estudio": self.estudio.codigo, "pacientes": self.pacientes(), "motivos": MOTIVOS_FRECUENTES,
                "registro": {p: asdict(a) for p, a in ultimas(self.registro).items()}}

    def registrar(self, pedido: dict) -> dict:
        """El médico sale de la ficha, no de lo que diga el navegador. Una nota de prueba se valida igual, pero no se guarda."""
        paciente, accion = str(pedido.get("paciente", "")), str(pedido.get("accion", ""))
        motivo, corregir = str(pedido.get("motivo") or ""), pedido.get("corregir") is True
        if pedido.get("prueba") is True:
            return asdict(validar(paciente, accion, "MED-00", motivo, correccion=corregir)) | {"guardado": False}
        tratante = {f["paciente"]: f["medico_id"] for f in self.pacientes() if f["aviso"]}
        with self._candado:
            fila = registrar(self.registro, paciente, accion, tratante.get(paciente, ""), motivo, list(tratante), corregir)
        return asdict(fila) | {"guardado": True}


def manejador(pantalla: Pantalla):
    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, formato, *args):  # silencioso: no imprime rutas ni notas
            pass

        def _cabecera(self, codigo: int, tipo: str, largo: int | None = None) -> None:
            self.send_response(codigo)
            self.send_header("Content-Type", f"{tipo}; charset=utf-8")
            if largo is not None:
                self.send_header("Content-Length", str(largo))
            for nombre, valor in SEGURIDAD.items():
                self.send_header(nombre, valor)
            self.end_headers()

        def _enviar(self, codigo: int, tipo: str, cuerpo: bytes) -> None:
            self._cabecera(codigo, tipo, len(cuerpo))
            self.wfile.write(cuerpo)

        def _json(self, datos, codigo: int = 200) -> None:
            self._enviar(codigo, "application/json", json.dumps(datos, ensure_ascii=False).encode("utf-8"))

        def _error(self, codigo: int, mensaje: str) -> None:
            self._json({"error": mensaje}, codigo)

        def _es_de_aqui(self) -> bool:
            """Otra página web abierta en el mismo navegador no puede leer las notas ni registrar por el médico."""
            host, origen = self.headers.get("Host") or "", self.headers.get("Origin")
            return urlsplit(f"//{host}").hostname in HOSTS and (origen is None or urlsplit(origen).netloc == host)

        def do_GET(self):
            ruta, _, consulta = self.path.partition("?")
            if not self._es_de_aqui():
                return self._error(403, "La pantalla solo se abre desde este equipo.")
            if ruta in ARCHIVOS:
                nombre, tipo = ARCHIVOS[ruta]
                return self._enviar(200, tipo, (WEB / nombre).read_bytes())
            if ruta == "/api/notas":
                return self._json(pantalla.catalogo())
            if ruta == "/api/llm":
                return self._json(pantalla.llm())
            if ruta == "/api/pacientes":
                return self._json(pantalla.bandeja())
            if ruta == "/api/azar":
                semilla = parse_qs(consulta).get("semilla", [""])[0]
                return self._json(nota_al_azar(int(semilla) if semilla.isdecimal() else random.randrange(1, 1_000_000), pantalla.estudio))
            self._error(404, "No existe.")

        def do_POST(self):
            # El pedido se recibe entero antes de contestar. Si no, el navegador a veces ve un corte en vez del mensaje.
            largo = self.headers.get("Content-Length") or "0"
            largo = int(largo) if largo.isdecimal() else 0
            cuerpo = self.rfile.read(min(largo, 50 * MAX_CUERPO))
            if not self._es_de_aqui():
                return self._error(403, "La pantalla solo se abre desde este equipo.")
            if self.path not in ("/api/flujo", "/api/evaluar", "/api/registrar"):
                return self._error(404, "No existe.")
            if (self.headers.get("Content-Type") or "").split(";")[0].strip() != "application/json":
                return self._error(415, "El pedido tiene que ser JSON.")
            if largo > MAX_CUERPO:
                return self._error(413, "La nota es demasiado larga.")
            try:
                pedido = json.loads(cuerpo or b"{}")
            except ValueError:                         # tampoco sirve si no viene en UTF-8
                return self._error(400, "El pedido no es JSON válido.")
            try:
                if not isinstance(pedido, dict):
                    raise PedidoInvalido("El pedido no tiene la forma esperada.")
                if self.path == "/api/registrar":
                    return self._json(pantalla.registrar(pedido))
                eventos = pantalla.eventos(pedido)
                if self.path == "/api/evaluar":
                    return self._json(ficha(eventos))
            except (PedidoInvalido, ErrorRegistro, ErrorModelo) as error:
                return self._error(400, str(error))
            self._cabecera(200, "application/x-ndjson")
            try:
                for evento in eventos:                 # cada etapa sale apenas se calcula
                    self.wfile.write((json.dumps(evento, ensure_ascii=False) + "\n").encode("utf-8"))
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass                                   # el navegador pidió otra nota antes de terminar esta

    return Manejador


class Servidor(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"              # en Windows dejaría que dos programas compartan el puerto


def servir(puerto: int = 8790, registro: Path = RUTA_REGISTRO, al_abrir: Callable[[str], object] | None = None) -> int:
    pantalla = Pantalla(registro)
    try:
        servidor = Servidor(("127.0.0.1", puerto), manejador(pantalla))
    except OSError:
        print(f"El puerto {puerto} ya está ocupado. Pruebe con otro: python -m asistente pantalla --puerto {puerto + 1}", file=sys.stderr)
        return 1
    llm, direccion = pantalla.llm(), f"http://127.0.0.1:{puerto}"
    print(f"Funcionando con LLM local: {llm['modelo']}, con Ollama {llm['ollama']}." if llm["estado"] == "conectado" else
          f"LLM local sin conectar ({llm['modelo']}): una nota nueva la leen solo las reglas.")
    print(f"Pantalla en {direccion}  (para cerrar: Ctrl+C o cierre esta ventana)", flush=True)
    if al_abrir:
        al_abrir(direccion)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
    return 0
