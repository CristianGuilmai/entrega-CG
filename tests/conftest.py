from __future__ import annotations

import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from asistente.configuracion import RUTA_ETIQUETAS, RUTA_NOTAS, cargar_estudio  # noqa: E402
from asistente.datos import leer_etiquetas, leer_notas  # noqa: E402
from asistente.llm import LectorModelo, cargar_config_llm  # noqa: E402
from asistente.pipeline import escribir_salidas, procesar  # noqa: E402


def lector_replay() -> LectorModelo:
    """El asistente tal como se entrega: reglas + modelo local, con las lecturas del modelo desde cache_llm/.
    Los tests no necesitan Ollama ni red."""
    cfg = cargar_config_llm()
    return LectorModelo(cfg.modelo, cfg, modo="replay")


def procesar_entrega(notas, estudio):
    lector = lector_replay()
    return procesar(notas, estudio, lector=lector), lector.info()


@pytest.fixture(scope="session")
def estudio():
    return cargar_estudio()


@pytest.fixture(scope="session")
def notas():
    return leer_notas(RUTA_NOTAS)


@pytest.fixture(scope="session")
def notas_por_id(notas):
    return {n.nota_id: n for n in notas}


@pytest.fixture(scope="session")
def etiquetas():
    return leer_etiquetas(RUTA_ETIQUETAS)


@pytest.fixture(scope="session")
def redacciones(estudio):
    """Las 55 notas que miden cuánto aporta la IA: (notas, resultados, etiquetas), con sus lecturas grabadas."""
    cfg, carpeta = cargar_config_llm(), RAIZ / "stress"
    lector = LectorModelo(cfg.modelo, cfg, modo="replay", carpeta_cache=carpeta / "cache_redacciones")
    notas = leer_notas(carpeta / "redacciones_notas.csv")
    return notas, procesar(notas, estudio, lector=lector), leer_etiquetas(carpeta / "redacciones_etiquetas.csv")


@pytest.fixture(scope="session")
def corrida(notas, estudio):
    return procesar_entrega(notas, estudio)


@pytest.fixture(scope="session")
def resultados(corrida):
    return corrida[0]


@pytest.fixture(scope="session")
def por_id(resultados):
    return {r.nota_id: r for r in resultados}


@pytest.fixture(scope="session")
def salidas(corrida, estudio, tmp_path_factory):
    """Salidas escritas en una carpeta temporal (no se tocan las de outputs/)."""
    carpeta = tmp_path_factory.mktemp("salidas")
    escribir_salidas(corrida[0], carpeta, estudio, [RUTA_NOTAS], corrida[1])
    return carpeta
