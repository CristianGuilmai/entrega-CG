"""La demo en línea: la misma pantalla, sin servidor.

    python -m asistente publicar           # rehace demo/, que es lo que se sube a Vercel (vercel.json)

- Las notas de las bases y las variantes van ya evaluadas. Las notas originales no se publican: se publica su traza, que
  no trae ningún dato personal.
- Una nota al azar o escrita a mano la lee este mismo código dentro del navegador, con Pyodide (Python en WebAssembly).
  No se envía a ningún servidor.
- El modelo de lenguaje no corre en la demo. Esas notas las leen solo las reglas, y la página lo dice.
- Las respuestas del médico se validan igual, pero no se guardan.
"""
from __future__ import annotations

import json
import random
import shutil
import zipfile
from pathlib import Path

from .configuracion import RAIZ, RUTA_CONFIG, RUTA_DATOS
from .ejemplos import nota_al_azar
from .ficha import ficha
from .llm import RUTA_CACHE_LLM, RUTA_CONFIG_LLM, ErrorModelo, LectorModelo
from .pantalla import ARCHIVOS, CACHE_EJEMPLOS, MAX_CUERPO, WEB, Pantalla, PedidoInvalido
from .registro import ErrorRegistro

RUTA_DEMO = RAIZ / "demo"
RUTA_CONFIG_DEMO = RAIZ / "config" / "demo.json"        # dirección del repositorio, para el enlace «corra el proyecto en su equipo»
SOLO_EN_LINEA = {"en_linea.js", "trabajador.js"}               # la pantalla local no los usa


class PantallaEnLinea(Pantalla):
    def __init__(self) -> None:
        super().__init__(registro=Path("sin-registro.csv"))      # no existe ni se crea: nada se guarda

    def llm(self, modelo: str | None = None) -> dict:             # en el navegador no hay un modelo local
        return {"estado": "apagado", "modelo": modelo or self.config.modelo, "ollama": None}

    def registrar(self, pedido: dict) -> dict:
        return super().registrar({**pedido, "prueba": True})     # valida igual, sin guardar


# ======================================================================= dentro del navegador
_pantalla: PantallaEnLinea | None = None


def atender(ruta: str, cuerpo: str = "") -> tuple[int, str]:
    """Contesta lo mismo que pantalla.py en la versión local: el código HTTP y el texto de la respuesta."""
    global _pantalla
    _pantalla = p = _pantalla or PantallaEnLinea()
    if len(cuerpo.encode("utf-8", "replace")) > MAX_CUERPO:
        return 413, _json({"error": "La nota es demasiado larga."})
    try:
        pedido = json.loads(cuerpo or "{}")
        if ruta == "/api/azar":
            return 200, _json(nota_al_azar(random.randrange(1, 1_000_000), p.estudio))
        if ruta == "/api/registrar":
            return 200, _json(p.registrar(pedido))
        if ruta == "/api/evaluar":
            return 200, _json(ficha(p.eventos(pedido)))
        if ruta == "/api/flujo":
            return 200, "".join(_json(e) + "\n" for e in p.eventos(pedido))
    except (PedidoInvalido, ErrorRegistro, ErrorModelo) as error:
        return 400, _json({"error": str(error)})
    return 404, _json({"error": "No existe."})


def _json(datos) -> str:
    return json.dumps(datos, ensure_ascii=False)


# ======================================================================= armar demo/
def _datos(p: PantallaEnLinea) -> dict[str, dict]:
    catalogo = p.catalogo() | {"en_linea": json.loads(RUTA_CONFIG_DEMO.read_text(encoding="utf-8"))}
    catalogo["modelos"] = [m for m in catalogo["modelos"] if m["elegido"]]
    flujos = {}
    for fuente, notas in p.notas.items():
        for nota_id in notas:
            eventos = list(p.eventos({"fuente": fuente, "nota_id": nota_id, "modo": "replay"}))
            flujos[f"{fuente}:{nota_id}"] = {"eventos": eventos, "ficha": ficha(eventos)}
    return {"notas": catalogo, "pacientes": p.bandeja(), "flujos": flujos}


def _del_asistente(p: PantallaEnLinea) -> list[Path]:
    """Lo que necesita el asistente para leer una nota en el navegador. Sin data/notas_clinicas.csv: trae datos personales."""
    paquete = [r for r in (RAIZ / "asistente").rglob("*") if r.is_file() and not {"__pycache__", "web"} & set(r.parts)]
    lecturas = [LectorModelo(p.config.modelo, p.config, modo="replay", carpeta_cache=c).cache.ruta for c in (RUTA_CACHE_LLM, CACHE_EJEMPLOS)]
    return sorted([*paquete, RUTA_CONFIG, RUTA_CONFIG_LLM, *lecturas, *(RUTA_DATOS / "codigos_n231").glob("*.csv")])


def _pagina() -> str:
    """La misma página, con en_linea.js cargado antes de que alguien pida algo."""
    pagina, comun = (WEB / "index.html").read_text(encoding="utf-8"), '<script src="comun.js"></script>\n'
    if pagina.count(comun) != 1:
        raise RuntimeError("index.html cambió: no se encontró dónde agregar en_linea.js")
    return pagina.replace(comun, comun + '<script src="en_linea.js"></script>\n')


def publicar(destino: Path = RUTA_DEMO) -> None:
    """Rehace la carpeta completa. Todo se calcula antes de borrar la anterior."""
    p = PantallaEnLinea()
    textos = {"index.html": _pagina()} | {f"datos/{nombre}.json": _json(datos) + "\n" for nombre, datos in _datos(p).items()}
    if destino.exists():
        shutil.rmtree(destino)
    (destino / "datos").mkdir(parents=True)
    for nombre, texto in textos.items():
        (destino / nombre).write_text(texto, encoding="utf-8", newline="\n")
    for nombre in {nombre for nombre, _ in ARCHIVOS.values()} - {"index.html"} | SOLO_EN_LINEA:
        shutil.copyfile(WEB / nombre, destino / nombre)
    with zipfile.ZipFile(destino / "asistente.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for ruta in _del_asistente(p):                            # sin fecha: el mismo código da el mismo zip
            z.writestr(zipfile.ZipInfo(ruta.relative_to(RAIZ).as_posix()), ruta.read_bytes(), zipfile.ZIP_DEFLATED)
