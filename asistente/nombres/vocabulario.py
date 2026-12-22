"""Capa 1 del motor de nombres: lo que se sabe de cada palabra antes de mirar la oración.

- Nivel: término clínico, palabra común del español o desconocida. Una palabra desconocida es sospechosa: casi todo
  lo que no está en ningún vocabulario es un nombre, una marca o una falta de tipeo. Otra forma de una palabra conocida
  también es conocida: «eupneicas» sale de «eupneico» y «postrada», de «postrar».
- Diccionario de nombres: no decide aquí, solo desempata al final (capa 7).
- Vocabulario protegido: palabras que no se deben tapar (criterios del estudio, fármacos, diagnósticos, lugares…).

El vocabulario vive en lexico/ y se puede editar; de dónde salió cada lista está en lexico/FUENTES.md.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

LEXICO = Path(__file__).with_name("lexico")
RUTA_CLASES = LEXICO / "clases.json"       # clases gramaticales y listas cortas (se editan desde la app del laboratorio)
RUTA_COMUNES = LEXICO / "comunes_es.txt"   # palabras frecuentes del español
RUTA_CLINICAS = LEXICO / "clinicas.txt"    # palabras corrientes de una ficha clínica
RUTA_NOMBRES = LEXICO / "nombres.txt"      # nombres y apellidos que no tienen otro significado
RUTA_CIE10 = LEXICO / "cie10.txt"          # palabras sueltas de la lista oficial de diagnósticos (DEIS, MINSAL)

CLINICA, COMUN, DESCONOCIDA = "nivel1_clinico", "nivel2_comun", "nivel4_desconocida"

# Cómo se llama cada clase en la app, en términos gramaticales (el orden es la prioridad al mostrarla).
ETIQUETAS = (
    ("determinante", "artículo / determinante"), ("clitico", "pronombre"), ("estado", "preposición / conjunción"),
    ("rol", "sustantivo de persona (rol)"), ("verbo_persona", "verbo de persona"), ("verbo_dicendi", "verbo de decir"),
    ("verbo_contacto", "verbo de contacto"), ("verbo_cosa", "verbo de cosa"), ("adj_cosa", "adjetivo de cosa"),
    ("eponimo_antes", "sustantivo (antes de epónimo)"), ("nombres_frecuentes", "nombre (diccionario)"),
    ("nivel3_ambiguas", "palabra ambigua (también nombre)"), ("nivel1_clinico", "término clínico"),
)

GRAMATICALES = ("determinante", "clitico", "estado", "rol", "verbo_persona", "verbo_dicendi", "verbo_contacto", "verbo_compania",
                "verbo_traslado", "verbo_cosa", "adj_cosa", "participio_por", "seccion", "cuerpo")


def normalizar(palabra: str) -> str:
    """Minúsculas y sin tildes. La ñ se conserva: «Peña» no es «pena»."""
    p = unicodedata.normalize("NFC", palabra).lower().replace("ñ", "\0").replace("’", "'").replace("´", "'")
    return "".join(c for c in unicodedata.normalize("NFD", p) if unicodedata.category(c) != "Mn").replace("\0", "ñ")


def _palabras(ruta: Path) -> set[str]:
    """Una o más palabras por línea; «#» abre un comentario."""
    lineas = ruta.read_text(encoding="utf-8").splitlines()
    return {normalizar(p) for linea in lineas for p in linea.split("#", 1)[0].split()}


# Terminaciones de una misma palabra. Las de verbo piden una raíz de 4 letras o más: con menos, casi todo calza.
_VERBO = re.compile(r"(?:[aei]r|ad[oa]s?|id[oa]s?|ando|iendo|[aei]re)$")
_TRAS_INFINITIVO = re.compile(r"(?<=[aei]r)(?:l[eoa]s?|se)$")
_FORMAS_DE_VERBO = ("ar", "er", "ir", "ado", "ada", "ido", "ida", "ando", "iendo", "acion", "a", "e")
_CONJUGADO = re.compile(r"(?:[aeo]|[ae]n|i|io|ieron|aron|[ae]mos|imos)$")      # «suspira», «excluí», «añadió», «revisamos»


_DIMINUTIVO = re.compile(r"(?P<enlace>e?c?)it[oa]s?$")


def sin_diminutivo(norm: str, finales: tuple[str, ...] = ("", "e", "o", "a", "os", "as")) -> set[str]:
    """De qué palabra puede venir un diminutivo: «Santiaguito» de Santiago, «dolorcito» de dolor, «establecito» de estable."""
    m = _DIMINUTIVO.search(norm)
    if not m or m.start() < 3:
        return set()
    raices = {norm[:m.start()], norm[:m.start()] + m["enlace"]}
    raices |= {r.removesuffix(antes) + letra for r in raices for antes, letra in (("gu", "g"), ("qu", "c"), ("c", "z")) if r.endswith(antes)}
    return {r + f for r in raices for f in finales}


def variantes(norm: str) -> set[str]:
    """Otras formas de la misma palabra: género, número y conjugación."""
    if len(norm) < 6:
        return set()
    singulares = {norm, norm.removesuffix("s"), norm.removesuffix("es")}
    otro_genero = {x[:-1] + ("o" if x[-1] == "a" else "a") for x in singulares if x[-1] in "ao"}
    otro_genero |= {x[:-1] for x in singulares if x.endswith("ora")} | {x + "a" for x in singulares if x.endswith("or")}
    v = {x + fin for x in singulares | otro_genero for fin in ("", "s", "es")}
    base = _TRAS_INFINITIVO.sub("", norm)
    if (m := _VERBO.search(base)) and m.start() >= 4:
        v |= {base[:m.start()] + f for f in _FORMAS_DE_VERBO}
    if (m := _CONJUGADO.search(norm)) and m.start() >= 4:
        v |= {norm[:m.start()] + f for f in ("ar", "er", "ir")}
    return (v | sin_diminutivo(norm)) - {norm}


class Vocabulario:
    def __init__(self, ruta_clases: Path = RUTA_CLASES):
        crudo = json.loads(ruta_clases.read_text(encoding="utf-8"))
        self.clases = {k: {normalizar(p) for p in v} for k, v in crudo.items() if not k.startswith("_")}
        self.clases["nombres_frecuentes"] = (self.clases["nombres_frecuentes"] | _palabras(RUTA_NOMBRES)) \
            - self.clases["nivel3_ambiguas"]
        self.clases["nivel1_clinico"] |= _palabras(RUTA_CLINICAS)
        self.expresiones = [(e.split(), clase == "lugares_compuestos") for clase in ("expresiones_fijas", "lugares_compuestos")
                            for e in sorted(self.clases[clase])]
        # Las palabras de las clases gramaticales también son conocidas, salvo las que además son nombre.
        gramaticales = set().union(*(self.clases[k] for k in GRAMATICALES))
        self.comunes = _palabras(RUTA_COMUNES) | gramaticales - self.clases["nombres_frecuentes"] - self.clases["nivel3_ambiguas"]
        self.diagnosticos = _palabras(RUTA_CIE10) | self.clases["eponimos"]
        # Cualquier clase que empiece con «nunca_» se suma aquí: basta editar clases.json.
        self.nunca_nombre = set().union(self.clases["institucion"], *(v for k, v in self.clases.items() if k.startswith("nunca_")))
        # Muchos sistemas pierden la ñ («MUNOZ», «NUNEZ»). No se agrega si la palabra sin ñ ya significa otra cosa («pena»).
        nombres = self.clases["nombres_frecuentes"]
        nombres |= {x for n in nombres | self.clases["nivel3_ambiguas"] if "ñ" in n and self._nivel_directo(x := n.replace("ñ", "n"))
                    == DESCONOCIDA and x not in self.nunca_nombre | self.diagnosticos and not self.en("farmacos", x)}

    def en(self, clase: str, norm: str) -> bool:
        return norm in self.clases.get(clase, ())

    def _nivel_directo(self, norm: str) -> str:
        return CLINICA if self.en("nivel1_clinico", norm) else COMUN if norm in self.comunes else DESCONOCIDA

    def nivel(self, norm: str) -> str:
        directo = self._nivel_directo(norm)
        if directo != DESCONOCIDA or self.es_nombre(norm):
            return directo
        niveles = {self._nivel_directo(v) if v not in self.diagnosticos else CLINICA
                   for v in variantes(norm) if not self.es_nombre(v)}
        return CLINICA if CLINICA in niveles else COMUN if COMUN in niveles else DESCONOCIDA

    def es_nombre(self, norm: str) -> bool:
        """Está en el diccionario de nombres, sea inequívoco («Yusneidy») o ambiguo («Dolores»)."""
        return self.en("nivel3_ambiguas", norm) or self.es_nombre_inequivoco(norm)

    def es_nombre_inequivoco(self, norm: str) -> bool:
        """Un nombre sin otro significado, o su diminutivo: «Daniela», «Danielita». También «Santiaguito»: Santiago puede ser
        un lugar, pero de un lugar no se dice el diminutivo. «Zapatito» no: viene de «zapato» antes que de Zapata."""
        if self.en("nombres_frecuentes", norm):
            return True
        if self._nivel_directo(norm) != DESCONOCIDA:
            return False
        raices = sin_diminutivo(norm)
        return any(self.en("nombres_frecuentes", x) or self.en("lugar_y_nombre", x) for x in raices | sin_diminutivo(norm, ("io", "ia"))) \
            and not any(self._nivel_directo(x) != DESCONOCIDA and not self.en("lugar_y_nombre", x) for x in raices)

    def clases_de(self, norm: str) -> list[str]:
        """Clases gramaticales de la palabra, con su nombre legible; vacío si no se le conoce ninguna."""
        return [nombre for clase, nombre in ETIQUETAS if self.en(clase, norm)]
