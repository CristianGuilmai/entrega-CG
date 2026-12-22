"""Motor de nombres: decide, palabra por palabra, si es (parte de) el nombre de una persona.

No necesita conocer el nombre. Mira qué tipo de palabra es y qué palabras tiene al lado, y va sumando o restando
puntos por capas. Todo queda anotado en la palabra (`motivos`), así cada decisión se puede explicar:

    1 nivel         qué tan conocida es la palabra (vocabulario.py): clínica −3, común −1, desconocida +1
    2 forma         mayúscula en medio de la oración, minúscula, terminación técnica o de fármaco, sigla
    3 contexto      reglas de reglas.json: «su nieta X», «X refiere», «enfermedad de X», «X 5 mg»
    4 gramática     gramatica.py: «paciente» + adjetivo, y lo que se usa o se toma
    5 protegidas    palabras que no se deben tapar: criterios del estudio, fármacos, diagnósticos, lugares…
    6 vecinas       un epónimo o una institución protege lo que le sigue; nombre y apellido se arrastran; memoria
    7 desempate     si todavía hay duda: diccionario de nombres (+) o de fármacos (−)

Desde +2 es nombre, hasta −2 es palabra común y entre medio es duda. Los pesos están en reglas.json.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import gramatica
from .gramatica import ADJETIVO, TRATOS, TRATOS_CORTOS
from .vocabulario import CLINICA, COMUN, DESCONOCIDA, RUTA_CLASES, Vocabulario, normalizar

RUTA_REGLAS = Path(__file__).with_name("reglas.json")

_TOKEN = re.compile(r"[AaEe][Ll]-[^\W\d_]{3,}|[DdLlOo]['’´][^\W\d_]{3,}|(?:[^\W\d_][\u0300-\u036f]*)+|\d+(?:[.,]\d+)?|[,.;:()¿?¡!/\-–—=]")   # «Al-Rashid», «D'Angelo»
# Nunca son un nombre por cómo se escriben: números romanos («IIIa»), abreviaturas que terminan en mayúscula («ProtU»,
# «MgSO») o con minúsculas al final («AINEs», «TFGe», «UCINeo»), y abreviaturas sin vocales («Plt»). Esta última se mira
# sin tildes ni diéresis: «Dörr» sí tiene vocal.
_ABREVIATURA = re.compile(r"(?=[XVI])X{0,3}(?:IX|IV|V?I{0,3})[ab]?|[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+[A-ZÁÉÍÓÚÑ]{1,2}|"
                          r"[A-ZÁÉÍÓÚÑ]{2,5}[a-z]|[A-ZÁÉÍÓÚÑ]{4,6}[a-z]{2,3}")
_SIN_VOCALES = re.compile(r"[b-df-hj-np-tv-xz]{3,}")
# Comienzo de línea, con su viñeta o numeración si la trae («- », «• », «2) »): lo que sigue abre una oración.
_COMIENZO_DE_LINEA = re.compile(r"(?:^|\n)[^\S\n]*(?:[-–—•*·>#]+[^\S\n]*|\d{1,2}[.)][^\S\n]+)*")
_CIERRA_ORACION = {".", "¿", "¡", "?", "!"}
_CIERRA_INCISO = _CIERRA_ORACION | {":", ";", "("}
_SUFIJO_TECNICO = re.compile(r"(cion|sion|metro|metria|grafia|ble|ados|adas|idos|idas|itis|emia|osis|patia|algia|ismo|"
                             r"mente|logo|loga|scopia|terapia)$")
# Terminaciones que solo tienen las cosas: términos médicos y sustantivos abstractos («Anticoagulación», «Comorbilidad»).
# Se dejan fuera las que también son de nombres: Eufemia, Nuria, Paloma, Demetria, Eulogia, Hipatia, Prudencia.
_SUFIJO_DE_COSA = re.compile(r"(?:ectomia|ostomia|otomia|plastia|oscopia|ografia|[oi]metria|opatia|ologia|algia|plejia|"
                             r"paresia|megalia|rragia|trofia|penia|itis|osis|iasis|ismo|(?:[cdlk]|nat|ter)emia|terapia|cardia|"
                             r"pnea|pneic[oa]|cardic[oa]|orrea|fagia|fobia|somnia|estesia|cinesia|uria|plasia|oma|grama|cultivo|"
                             r"[eo]rtens[oa]|motens[oa]|[cs]ion(?:es)?|bilidad(?:es)?|[ai]miento)s?$")
# Comienzos que solo tienen los términos técnicos. Quedan fuera poli- (Policarpo), sub- (Subiabre), anti- y angio-.
_PREFIJO_TECNICO = re.compile(r"(?:hiper|normo|hipo(?!lit)|bradi|taqui|electro|neuro|cardio|nefro|gastro|hepato|osteo|intra|"
                              r"micro|macro|auto(?=[a-z]{5})|psico|bronco|trombo|foto|termo|inmuno|hemo|multi|dermato|farmaco)")
_SUFIJO_FARMACO = re.compile(r"(gliptina|gliflozina|glutida|xaban|statina|pril|sartan|olol|prazol|parina|formina|mab|nib|"
                             r"tidina|azepam|cilina|micina|floxacino|tiazida|semida|dipino|glinida|glitazona)$")
# Palabras que leen los 7 criterios del estudio: taparlas podría cambiar una decisión.
_CRITERIOS = re.compile(r"insul[ií]n|dializ|di[aá]lisis|trasplant|aleatoriz|randomiz|enrol|reclutad|menop[aá]us|"
                        r"histerectom|glicosilad|glucosilad|gest(?:ante|aci)|embaraz|gr[aá]vid|pu[eé]rper|"
                        r"^(?:hb|masc|fem|ctrl|secretar[ií]a)$", re.I)
# Las mismas, con una falta de tipeo («insulna», «dialsis»): taparlas escondería una exclusión.
_CRITERIOS_ENTEROS = tuple("""
    insulina insulinas dialisis hemodialisis embarazo embarazada gestante gestacion puerperio trasplante trasplantado trasplantada
    menopausia histerectomia glicosilada glucosilada aleatorizado aleatorizada randomizado randomizada diabetes diabetico
    diabetica hemoglobina creatinina metformina""".split())
# Palabras comunes que empiezan una oración y pueden llevar un verbo de persona detrás sin ser un nombre.
_SUJETO_COMUN = frozenset("""
    hoy ayer anoche ahora luego despues antes siempre nunca jamas tambien tampoco ademas actualmente recien aun todavia
    ya solo solamente unicamente posteriormente finalmente previamente inicialmente ella el ellos ellas usted uno una
    alguien nadie quien quienes todo toda todos todas ambos ambas otro otra si no asi aqui alli mientras cuando como donde pero
    porque aunque entonces familia familiares equipo usuaria usuario adolescente joven niña niño lactante menor mayor
    adulto adulta mujer hombre abuela abuelo suegra suegro hijastra hijastro pariente medico medica gente personal
    residencia hogar laboratorio farmacia turno unidad servicio policia carabineros colegio trabajo empresa""".split())
_ADVERBIO = {"no", "ya", "tambien", "tb", "tampoco", "nunca", "siempre", "hoy", "ayer", "solo", "aun", "todavia", "despues", "luego", "ahora"}
_EL_PACIENTE = {"paciente", "usuaria", "usuario", "pcte", "contacto"}
_PARTICULAS = {"de", "del", "la", "las", "los"}
_COORDINA = {",", "y", "e", "o", "u"}
_CONECTA_EPONIMO = {"de", "del", "la", "los", "-", "san", "santa", "von", "van"}
_TERMINA_INSTITUCION = {"por", "con", "a", "al", "en", "para", "y", "e", "o", "se", "que", "donde", "desde", "hacia", "hasta", "sin", "segun",
                        "su", "sus", "lo", "le", "no", "ya", "es", "paciente", "usuario", "usuaria"}


def _lleva_mayuscula(palabra: str) -> bool:
    """«Pérez» y también «pEREZ», escrita con el bloqueo de mayúsculas puesto. «mL», «iPTH» y «iSGLT» no son eso."""
    return palabra[0].isupper() or len(palabra) > 3 and palabra[1:].isupper() and not _SIN_VOCALES.fullmatch(normalizar(palabra[1:]))


def _a_una_tecla(a: str, b: str) -> bool:
    """«a» es «b» con una letra de más, de menos, cambiada, o con dos vecinas invertidas."""
    if abs(len(a) - len(b)) > 1:
        return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    return a[i + 1:] == b[i + 1:] or a[i + 1:] == b[i:] or a[i:] == b[i + 1:] or \
        a[i:i + 2] == b[i:i + 2][::-1] and a[i + 2:] == b[i + 2:]


@dataclass
class Token:
    texto: str
    inicio: int
    fin: int
    norm: str
    es_palabra: bool
    capital: bool = False                                          # lleva mayúscula inicial (o el bloqueo puesto: «pEREZ»)
    nivel: str = ""
    inicio_oracion: bool = False
    sin_caja: bool = False                                         # en su tramo la mayúscula no dice nada (todo mayúsculas o todo minúsculas)
    gritada: bool = False                                          # su tramo va entero en mayúsculas
    fija: bool = False                                             # «Cruz Roja», «Lantus®», «IIIa»: nunca es candidata
    candidata: bool = False
    puntaje: int = 0
    decision: str = ""                                             # nombre, duda, comun ("" = no es candidata)
    motivos: list[tuple[str, int]] = field(default_factory=list)   # por qué, y cuántos puntos: nunca citan la nota
    pistas: dict[str, int] = field(default_factory=dict)           # lo mismo por código: {"R06": 3, "cadena": 2}
    usados: list[tuple[str, list[int]]] = field(default_factory=list)   # regla → posiciones de las vecinas que usó

    def sumar(self, codigo: str, motivo: str, peso: int, vecinas: list[int] | None = None) -> None:
        self.motivos.append((motivo, peso))
        self.pistas[codigo] = self.pistas.get(codigo, 0) + peso
        self.puntaje += peso
        if vecinas is not None:
            self.usados.append((codigo, vecinas))

    def hay_pista(self, *codigos: str) -> bool:
        """Alguna regla de contexto (R…) o de gramática (G…), o alguna de estas capas, sumó a favor de «persona»."""
        return any(p > 0 and (c[0] in "RG" or c in codigos) for c, p in self.pistas.items())


@dataclass
class Analisis:
    texto: str
    tokens: list[Token]
    seguros: dict[str, Token]      # nombres vistos con evidencia fuerte (memoria; vive solo en RAM)
    gritada: bool = False          # la nota entera va en mayúsculas


class Motor:
    def __init__(self, ruta_clases: Path = RUTA_CLASES, ruta_reglas: Path = RUTA_REGLAS):
        self.ruta_clases, self.ruta_reglas = ruta_clases, ruta_reglas
        self.recargar()

    def recargar(self) -> None:
        self.voc = Vocabulario(self.ruta_clases)
        self.config = json.loads(self.ruta_reglas.read_text(encoding="utf-8"))
        self.indirectas = {r["id"] for r in self.config["reglas"] if r.get("indirecta")}      # «según Wells», «la paciente, Parkinson, …»
        self.por_vecina = {r["id"] for r in self.config["reglas"] if r.get("solo_sin_mayusculas") or r.get("misma_caja")}

    # ================================================================================= análisis
    def analizar(self, texto: str, memoria: dict[str, str] | None = None) -> Analisis:
        """memoria: nombres seguros de otras notas del mismo paciente {palabra normalizada: forma escrita}."""
        toks = self._separar(texto)
        gritada = self._mirar_mayusculas(texto, toks)
        for i, t in enumerate(toks):
            if t.es_palabra:
                self._puntuar(toks, i, gritada)
        self._proteger_eponimos(toks)
        self._unir_nombre_y_apellido(toks)
        self._recordar(toks, memoria or {})
        for _ in range(4):      # un apellido resuelto por el diccionario puede resolver al nombre que va al lado
            self._desempatar(toks)
            self._unir_nombre_y_apellido(toks)
        seguros = self._recordar(toks, memoria or {})      # otra vez: ahora también cuentan los que resolvió el diccionario
        self._unir_nombre_y_apellido(toks)
        self._apellido_que_parece_otra_cosa(toks)
        return Analisis(texto, toks, seguros, gritada)

    def _mirar_mayusculas(self, texto: str, toks: list[Token]) -> bool:
        """Marca dónde la mayúscula no dice nada: en una nota toda en mayúsculas (devuelve True) o toda en minúsculas, y en un
        tramo en mayúsculas de una nota normal («PACIENTE: ROSA CAMPOS MORA», «INDICACIONES: REPOSO RELATIVO»)."""
        letras = [c for c in texto if c.isalpha()]
        gritada = bool(letras) and sum(c.isupper() for c in letras) / len(letras) > 0.8
        inicios = [t for t in toks if t.es_palabra and t.inicio_oracion]
        sin_caja = gritada or bool(inicios) and sum(t.capital for t in inicios) / len(inicios) < 0.3
        for t in toks:
            t.sin_caja, t.gritada = sin_caja, gritada
        tramo: list[Token] = []
        for t in [*toks, None] if not gritada else ():
            if t is not None and not t.inicio_oracion and (not t.es_palabra or t.texto.isupper()):
                tramo.append(t)
                continue
            palabras = [x for x in tramo if x.es_palabra]
            # Una lista de siglas («HTA, DM, TBC») no es un tramo en mayúsculas: tiene que haber alguna palabra conocida.
            if len(palabras) > 1 and any(len(x.texto) > 3 and not self.voc.en("nunca_siglas", x.norm) and (
                    self.voc.es_nombre(x.norm) or self.voc.nivel(x.norm) != DESCONOCIDA) for x in palabras):
                for x in tramo:
                    x.sin_caja = x.gritada = True
            tramo = [t] if t is not None and (not t.es_palabra or t.texto.isupper()) else []
        return gritada

    def _separar(self, texto: str) -> list[Token]:
        toks = [Token(p := "-" if m.group() in "–—" else m.group(), m.start(), m.end(), normalizar(p), p[0].isalpha(),
                      _lleva_mayuscula(p))
                for m in _TOKEN.finditer(texto)]
        # «Dr.», «Sra.»: ese punto es de la abreviatura, no cierra la oración. Una inicial tampoco: «Dr. A. Rojas».
        todos, toks = toks, []
        for t in todos:
            previo = toks[-1].norm if toks else ""
            if t.texto == "." and self.voc.en("abreviatura", previo):
                continue
            if t.texto == "." and len(previo) == 1 and len(toks) > 1 and (
                    self.voc.en("abreviatura", toks[-2].norm) or self.voc.en("rol", toks[-2].norm)):
                toks.pop()
                continue
            toks.append(t)
        comienzos = {m.end() for m in _COMIENZO_DE_LINEA.finditer(texto)}
        for j, t in enumerate(toks):
            t.inicio_oracion = j == 0 or toks[j - 1].texto in _CIERRA_ORACION or t.inicio in comienzos
            t.fija = texto[t.fin:t.fin + 1] in ("®", "™") or not self.voc.es_nombre(t.norm) and bool(
                _ABREVIATURA.fullmatch(t.texto) or _SIN_VOCALES.fullmatch(t.norm))
        for e, es_lugar in self.voc.expresiones:
            for j, t in enumerate(toks):
                if t.norm != e[0] or not self._secuencia(e, toks, j):
                    continue
                despues = toks[j + len(e)].norm if j + len(e) < len(toks) else ""
                if es_lugar and (self._sigue_un_apellido(toks, j) or self.voc.en("verbo_persona", despues)):
                    continue
                if e[-1] == "#puntos" and self.voc.en("edad", despues):
                    continue                                                 # «Eva 7 años» no es «EVA 7»
                for k in range(j, j + len(e)):
                    toks[k].fija = True
        return toks

    def _sigue_un_apellido(self, toks: list[Token], j: int) -> bool:
        """«Vive en San Miguel» es un lugar; en «Yusneidy de San Miguel», «Sra. San Miguel» o «Rosa del Río Claro» es el apellido."""
        k = j - 1
        while k >= 0 and toks[k].norm in _PARTICULAS:
            k -= 1
        a = toks[k] if k >= 0 else None
        if a is None or not a.es_palabra or a.norm in self.voc.nunca_nombre:
            return False
        return (a.norm in TRATOS or self.voc.en("rol", a.norm) and k == j - 1 or self.voc.es_nombre(a.norm)
                or self.voc.nivel(a.norm) == DESCONOCIDA and len(a.texto) > 2)

    # ================================================================================= capas 1 a 5
    def _puntuar(self, toks: list[Token], i: int, nota_gritada: bool) -> None:
        t, voc, base = toks[i], self.voc, self.config["base"]
        sin_caja = t.sin_caja
        t.nivel = voc.nivel(t.norm)
        conocido = voc.es_nombre(t.norm)
        mayuscula = t.capital and not t.gritada      # en una nota escrita en minúsculas, una mayúscula es a propósito
        minuscula = not t.capital and not sin_caja
        t.candidata = len(t.texto) > 1 and not t.fija and not voc.en("abreviatura", t.norm) and (
            t.nivel == DESCONOCIDA or conocido
            or mayuscula and not t.inicio_oracion and t.nivel != CLINICA and not self._abre_un_apartado(toks, i)
            and (not voc.clases_de(t.norm) or self._tras_un_nombre(toks, i))
            or mayuscula and t.inicio_oracion and self._parece_sujeto(toks, i)
            or t.nivel == COMUN and self._apellido_tras_trato(toks, i))
        if not t.candidata:
            return
        # 1 · nivel de vocabulario
        t.sumar("nivel", {CLINICA: "Término clínico", COMUN: "Palabra común del español",
                          DESCONOCIDA: "No está en ningún vocabulario"}[t.nivel], base[t.nivel])
        # 2 · forma
        if mayuscula and not t.inicio_oracion:
            t.sumar("mayuscula", "Mayúscula en medio de la oración", base["mayuscula_en_medio"])
        if minuscula:
            t.sumar("minuscula", "Minúscula en una nota que usa mayúsculas", base["minuscula_en_texto_mixto"])
        if t.nivel == DESCONOCIDA and not conocido:
            if _SUFIJO_FARMACO.search(t.norm):
                t.sumar("sufijo_farmaco", "Terminación de fármaco", base["sufijo_farmaco"])
            elif len(t.norm) > 6 and (_SUFIJO_DE_COSA.search(t.norm) or _PREFIJO_TECNICO.match(t.norm)):
                t.sumar("forma_de_cosa", "Empieza o termina como solo lo hacen las cosas", base["forma_de_cosa"])
            elif minuscula and _SUFIJO_TECNICO.search(t.norm):
                t.sumar("tecnica", "Terminación de palabra técnica", base["sufijo_tecnico"])
        # «EVA 7/10» y «ANA positivo» son siglas; «ROSA» o «MORA», no.
        if 2 <= len(t.texto) <= 4 and t.texto.isupper() and not nota_gritada and not (conocido and (t.gritada or len(t.texto) == 4)):
            t.sumar("sigla", "Sigla", base["sigla"])
        # 3 · contexto
        for r in self.config["reglas"]:
            if r.get("solo_con_mayuscula") and not mayuscula or r.get("solo_sin_mayusculas") and not sin_caja:
                continue
            if r.get("solo_un_nombre") and not conocido or r.get("solo_una_desconocida") and not self._podria_ser_apellido(t):
                continue
            if r.get("no_un_adjetivo") and (voc.en("tambien_adjetivo", t.norm) and not mayuscula if conocido else ADJETIVO.search(t.norm)):
                continue                                  # «la paciente, normotensa, refiere…», «llega delgado»
            if r.get("indirecta") and "sigla" in t.pistas and not conocido:
                continue                                  # «Solicito EKG», «ingresa a HD»
            if r.get("cede_ante_un_nombre") and conocido and not voc.en("eponimos", t.norm):
                continue                                  # «la enfermedad de Rosa» no es «la enfermedad de Wilson»
            if r.get("cede_ante_un_nombre_con_mayuscula") and conocido and mayuscula:
                continue                                  # «sin dolores», pero no «vive sola, sin Rosa ni Luz»
            if r.get("cede_si_sigue_un_nombre") and i + 1 < len(toks) and voc.es_nombre(toks[i + 1].norm):
                continue                                  # «Evolución: Luz Quispe refiere…»
            if r.get("solo_lugares") and not (voc.en("lugar_y_nombre", t.norm) and not self._sigue_mayuscula(toks, i)):
                continue                                  # «se deriva a Santiago», pero no «se deriva a Santiago Pérez»
            vecinas = self._cumple(r, toks, i)
            if vecinas is not None:
                t.sumar(r["id"], r["descripcion"], r["peso"], vecinas)
        # 4 · gramática
        g = self.config["gramatica"]
        if not conocido:
            if cosa := gramatica.lo_que_se_usa(toks, i, voc):
                t.sumar("G2", cosa, g["lo_que_se_usa"])
            if gramatica.con_ambiguo(toks, i):
                t.sumar("G2b", "«con» tras un verbo de uso: puede ser cosa o persona", g["con_ambiguo"])
            if (minuscula or sin_caja) and gramatica.paciente_mas_adjetivo(toks, i, voc, sin_caja):
                t.sumar("G1", "«paciente» + adjetivo", g["paciente_mas_adjetivo"])
            if gramatica.es_verbo_de_uso(t.norm) or t.texto[-1] in "óÓ" or t.inicio_oracion and gramatica.es_infinitivo(t.norm, voc):
                t.sumar("G3", "La palabra misma es un verbo", g["es_un_verbo"])
        if not t.hay_pista() and not t.pistas.keys() & {"R12", "R15", "G2"} and gramatica.actua_sobre_el_paciente(toks, i):
            t.sumar("G4", "Hace algo por el paciente: «le recetó», «lo vio»", g["actua_sobre_el_paciente"])
        # 5 · vocabulario protegido
        self._proteger_vocabulario(toks, i)
        self._decidir(t)

    def _abre_un_apartado(self, toks: list[Token], i: int) -> bool:
        """«Plan: Aumentar dosis», «Control. - Bajar de peso», «(Notar: vive sola)»: tras dos puntos, un guion suelto o un
        paréntesis, la mayúscula de una palabra común no dice nada. Sí dice algo si antes hay un rol («Contacto: Bella»)
        o si sigue otra palabra con mayúscula («Avisar a: Bella Soto»)."""
        if i < 2 or toks[i].nivel != COMUN or self.voc.en("rol", toks[i - 2].norm):
            return False
        if not (toks[i - 1].texto in ":(" or toks[i - 1].texto == "-" and toks[i].inicio > toks[i - 1].fin):
            return False
        return not self._sigue_mayuscula(toks, i)

    def _tras_un_nombre(self, toks: list[Token], i: int) -> bool:
        """Una palabra con función propia («hija», «técnico», «refiere») solo es apellido si va detrás de un trato o de un
        nombre: «Sra. Nieto», «Carlos Nieto», pero no «Nieto Carlos»."""
        a = toks[i - 1] if i else None
        return a is not None and (a.norm in TRATOS or a.capital and (
            self.voc.es_nombre(a.norm) or a.es_palabra and len(a.texto) > 2 and self.voc.nivel(a.norm) == DESCONOCIDA))

    @staticmethod
    def _sigue_mayuscula(toks: list[Token], i: int) -> bool:
        return i + 1 < len(toks) and toks[i + 1].es_palabra and toks[i + 1].capital

    def _apellido_tras_trato(self, toks: list[Token], i: int) -> bool:
        """«sra cabello», «don segundo»: después de un trato abreviado, hasta una palabra común puede ser un apellido."""
        n = toks[i].norm
        return (i > 0 and toks[i - 1].norm in TRATOS_CORTOS and not self.voc.clases_de(n) and n not in _SUJETO_COMUN
                and not n.endswith("mente") and not ADJETIVO.search(n))

    def _parece_sujeto(self, toks: list[Token], i: int) -> bool:
        """Palabra común al inicio de la oración que hace algo que solo hacen las personas: «Bravo refiere…»."""
        t = toks[i]
        return (t.nivel == COMUN and not self.voc.clases_de(t.norm) and t.norm not in _SUJETO_COMUN
                and not t.norm.endswith("mente") and not ADJETIVO.search(t.norm)
                and any(self._cumple(r, toks, i) for r in self.config["reglas"] if r["id"] in ("R06", "R07")))

    def _proteger_vocabulario(self, toks: list[Token], i: int) -> None:
        t, antes, voc, peso = toks[i], toks[i - 1].norm if i else "", self.voc, self.config["protegidas"]
        sin_caja = t.sin_caja
        mal_tipeada = not voc.es_nombre(t.norm) and any(_a_una_tecla(t.norm, c) for c in _CRITERIOS_ENTEROS)
        if (_CRITERIOS.search(t.texto) or mal_tipeada) and antes not in TRATOS:
            t.sumar("criterio", "Palabra que leen los 7 criterios del estudio", peso["criterios"])
            return
        # Un lugar pegado a un nombre o a un trato es un apellido: «Yusneidy Paine», «Sra. Limache».
        apellido = voc.en("nunca_lugares", t.norm) and (antes in TRATOS or i > 0 and (sin_caja or t.capital and
                   toks[i - 1].capital) and (toks[i - 1].decision == "nombre" or voc.es_nombre(antes)))
        if t.norm in voc.nunca_nombre and not apellido:
            t.sumar("nunca_nombre", "Está en la lista de palabras que nunca son un nombre", peso["nunca_nombre"])
            return
        if t.norm in ("julio", "abril") and self._es_fecha(toks, i):
            t.sumar("mes", "Es un mes: va junto a un día o un año", peso["nunca_nombre"])
            return
        if antes == "paciente" and not t.capital and not sin_caja:
            t.sumar("adjetivo", "«paciente» + minúscula: lo describe", peso["paciente_minuscula"])
        # Fármacos y diagnósticos ceden si la palabra también es un nombre conocido («Sra. Choque») o si hay una pista
        # directa de persona («su hija Glargina»).
        if voc.es_nombre(t.norm):
            return
        fuertes = {c for c, w in t.pistas.items() if c[0] == "R" and w >= 3} - self.indirectas
        if voc.en("farmacos", t.norm):
            # Un verbo de persona no basta para llamar persona a un fármaco («Eutirox le ayuda»), y con una dosis o una
            # vía detrás no hay duda posible («paciente Lantus 20 UI»).
            if not fuertes - {"R06", "R07", "R10"} or t.pistas.keys() & {"R19", "R20"}:
                t.sumar("farmaco", "Está en la lista de fármacos", peso["farmacos"])
        elif t.norm in voc.diagnosticos and not fuertes and not self._pegada_a_un_nombre(toks, i):
            t.sumar("diagnostico", "Es una palabra de la lista de diagnósticos (CIE-10)", peso["diagnosticos"])

    @staticmethod
    def _es_fecha(toks: list[Token], i: int) -> bool:
        """«12 de Julio», «Julio 2020», «julio de 2020», «desde Julio»."""
        def numero(j: int) -> bool:
            return 0 <= j < len(toks) and toks[j].texto[0].isdecimal()
        def n(j: int) -> str:
            return toks[j].norm if 0 <= j < len(toks) else ""
        if numero(i - 1) or numero(i + 1) or n(i - 1) in ("de", "/", "-") and numero(i - 2) or n(i + 1) in ("de", "del", "/", "-") and numero(i + 2):
            return True
        return n(i - 1) in ("en", "desde", "hasta", "durante") and not Motor._sigue_mayuscula(toks, i)

    def _pegada_a_un_nombre(self, toks: list[Token], i: int) -> bool:
        """Al lado hay un nombre del diccionario, o una palabra con mayúscula que no está en ningún vocabulario:
        «Marta Cabello» es una persona aunque «cabello» esté en la CIE-10."""
        voc = self.voc
        for j in (i - 1, i + 1):
            if not 0 <= j < len(toks) or not toks[j].es_palabra or len(toks[j].texto) < 3:
                continue
            v = toks[j]
            if toks[i].sin_caja:
                if voc.es_nombre_inequivoco(v.norm):
                    return True
            elif v.capital and (voc.es_nombre(v.norm) or voc.nivel(v.norm) == DESCONOCIDA and not (
                    voc.en("farmacos", v.norm) or v.norm in voc.diagnosticos or v.norm in voc.nunca_nombre or v.texto.isupper())):
                return True
        return False

    def _decidir(self, t: Token) -> None:
        u = self.config["umbral"]
        t.decision = "nombre" if t.puntaje >= u["nombre"] else "comun" if t.puntaje <= u["comun"] else "duda"
        # Ser desconocida y llevar mayúscula no basta: sin una pista de persona queda en duda.
        if t.decision == "nombre" and not t.hay_pista("cadena", "memoria", "diccionario"):
            t.decision = "duda"

    # ================================================================================= reglas de contexto
    def _encaja(self, elemento: str, t: Token) -> bool:
        if elemento == "#puntos":                                    # el puntaje de una escala: «EVA 7/10»
            return t.texto[0].isdecimal() and float(t.texto.replace(",", ".")) <= 10
        if elemento == "#desconocida":
            return self._podria_ser_apellido(t)
        if elemento[0] == "#":
            return (t.texto[0].isdecimal() if elemento == "#num" else t.es_palabra and
                    (elemento == "#palabra" or self.voc.es_nombre(t.norm)))
        if elemento[0] == "@":
            return self.voc.en(elemento[1:], t.norm)
        return t.norm == normalizar(elemento)

    def _podria_ser_apellido(self, t: Token) -> bool:
        """No está en ningún vocabulario y tampoco tiene forma de remedio, de término técnico ni de adjetivo."""
        voc, n = self.voc, t.norm
        return (t.es_palabra and len(n) > 3 and not t.fija and voc.nivel(n) == DESCONOCIDA
                and (n not in voc.nunca_nombre or voc.en("nunca_lugares", n))
                and n not in voc.diagnosticos and not voc.en("farmacos", n)
                and not any(f.search(n) for f in (_SUFIJO_FARMACO, _SUFIJO_DE_COSA, _SUFIJO_TECNICO, ADJETIVO))
                and not _PREFIJO_TECNICO.match(n))

    def _secuencia(self, seq: list[str], toks: list[Token], desde: int) -> list[int] | None:
        if desde < 0 or desde + len(seq) > len(toks):
            return None
        return list(range(desde, desde + len(seq))) if all(self._encaja(e, toks[desde + k]) for k, e in enumerate(seq)) \
            else None

    def _cumple(self, regla: dict, toks: list[Token], i: int) -> list[int] | None:
        """Posiciones de las vecinas que activan la regla, o None si no se cumple."""
        antes, despues = regla.get("antes") or [], regla.get("despues") or []
        if (regla.get("solo_sin_mayusculas") or regla.get("misma_caja")) and (
                toks[i].inicio_oracion if antes else i + 1 < len(toks) and toks[i + 1].inicio_oracion):
            return None                                   # «…con Rosa», y en la línea siguiente «Campos visuales normales»
        if regla.get("misma_caja") and not toks[i].sin_caja and not (toks[i].capital and all(
                toks[j].capital for j in (i - 1 if antes else i + 1,) if 0 <= j < len(toks))):
            return None                                   # «Luz Llanquinco», pero no «Luz pulsada» ni «luz Llanquinco»
        a = self._secuencia(antes, toks, i - len(antes)) if antes else []
        if a is None:
            return None
        d = self._secuencia(despues, toks, i + 1) if despues else []
        if d is None and regla.get("salta_adverbio") and i + 1 < len(toks) and toks[i + 1].norm in _ADVERBIO:
            d = self._secuencia(despues, toks, i + 2)                    # «Rosa no refiere», «Paz ya le explicó»
        if d is None and regla.get("salta_inciso"):
            d = self._tras_inciso(despues, toks, i)
        return None if d is None else a + d

    def _tras_inciso(self, despues: list[str], toks: list[Token], i: int) -> list[int] | None:
        """«Dolores, la cuidadora, refiere»; «Dolores (cuidadora) refiere»."""
        abre = toks[i + 1].texto if i + 1 < len(toks) else ""
        cierra = {",": ",", "(": ")"}.get(abre)
        for j in range(i + 2, min(len(toks), i + 12)) if cierra else ():
            if toks[j].texto == cierra:
                return self._secuencia(despues, toks, j + 1)
            if abre == "," and toks[j].texto in _CIERRA_INCISO:
                return None
        return None

    # ================================================================================= capa 6: las vecinas
    def _proteger_eponimos(self, toks: list[Token]) -> None:
        """Un epónimo o una institución protege las palabras con mayúscula que siguen en la misma línea: «Clínica San
        Carlos de Apoquindo». Si la nota no usa mayúsculas, protege solo una: no se sabe dónde termina."""
        c = self.config["cadena_negativa"]
        for i, t in enumerate(toks):
            sig = toks[i + 1] if i + 1 < len(toks) else None
            compuesto = self.voc.en("eponimos", t.norm) and sig and sig.texto == "-"              # «Kimmelstiel-Wilson»
            institucion = self.voc.en("institucion", t.norm) and sig and self.voc.en("tipo_de_institucion", sig.norm)
            if not (compuesto or institucion or any(r in c["desde"] for r in t.pistas)):   # «Hospital Clínico San Borja»
                continue
            de_al_lado = sum(t.pistas.get(r, 0) for r in self.por_vecina)
            if de_al_lado and t.pistas.keys() & set(c["desde"]):          # «Hospital Barros Luco», «Clínica Dávila Vespucio»
                t.sumar("institucion", "En el nombre de una institución, la palabra de al lado no dice nada", -de_al_lado)
                self._decidir(t)
            j, saltos = i + 1, 0
            while j < len(toks) and saltos < 4:
                k = toks[j]
                if k.norm in _CONECTA_EPONIMO and (k.texto == "-" or not k.capital):
                    j += 1
                    continue
                if not k.es_palabra or k.inicio_oracion or not (k.capital or k.sin_caja) or k.sin_caja and (
                        k.norm in _TERMINA_INSTITUCION or any(self.voc.en(c, k.norm) for c in ("verbo_persona", "verbo_dicendi", "pariente"))):
                    break
                if k.candidata and "cadena-" not in k.pistas:
                    # Dentro de «Hospital San Borja Arriarán», que la palabra de al lado sea un nombre no dice nada.
                    k.sumar("cadena-", "Sigue a un epónimo o a una institución",
                            c["peso"] - sum(k.pistas.get(r, 0) for r in self.por_vecina), [i])
                    self._decidir(k)
                    if k.sin_caja:
                        break
                j, saltos = j + 1, saltos + 1

    def _unir_nombre_y_apellido(self, toks: list[Token]) -> None:
        """Nombre y apellido se arrastran entre sí: «Rosa Leal», «Juan Pablo de la Fuente», «Pedro, Ana o Esteban»."""
        peso, base = self.config["cadena"]["peso"], self.config["base"]
        for _ in range(4):
            cambio = False
            for i, t in enumerate(toks):
                if not t.es_palabra or t.decision == "nombre":
                    continue
                vecinos = [v for v in (self._vecino_nombre(toks, i, -1), self._vecino_nombre(toks, i, +1)) if v]
                if any(cruza for _, cruza in vecinos) and "R12" in t.pistas and "articulo" not in t.pistas and t.candidata:
                    t.sumar("articulo", "«la», «los», «del» es parte del nombre", -t.pistas["R12"])      # «Juan de la Fuente»
                    self._decidir(t)
                    cambio = True
                if not vecinos or "cadena" in t.pistas:
                    continue
                mayuscula = t.capital or t.sin_caja
                # «doctora andrea kowalewski», «josefa vega»: quien escribe el nombre en minúscula también escribe así el apellido.
                en_minuscula = "minuscula" in t.pistas and any(not toks[j].capital for j, _ in vecinos)
                if t.sin_caja and t.nivel == COMUN and not self.voc.es_nombre(t.norm) and not self._cierra_un_nombre(toks, i):
                    continue
                if not t.candidata:
                    # Palabra común al inicio, pegada a un nombre («Esteban Bravo refiere»). Si tiene una función
                    # gramatical conocida no se arrastra: «Refiere Rosa» no convierte a «Refiere» en nombre.
                    if (not mayuscula or t.nivel != COMUN or len(t.texto) < 3 or t.fija or self.voc.clases_de(t.norm)
                            or t.norm in self.voc.nunca_nombre or t.norm in self.voc.diagnosticos):
                        continue
                    t.candidata = True
                    t.sumar("nivel", "Palabra común del español", base[COMUN])
                    t.sumar("mayuscula", "Mayúscula pegada a un nombre", base["mayuscula_en_medio"])
                elif not (mayuscula or t.nivel == DESCONOCIDA or en_minuscula and self.voc.es_nombre(t.norm)):
                    continue
                t.sumar("cadena", "Va pegada a un nombre", peso, [j for j, _ in vecinos])
                if en_minuscula:
                    t.sumar("cadena", "El nombre de al lado también va en minúscula", -t.pistas["minuscula"])
                self._decidir(t)
                cambio = True
            if not cambio:
                break

    def _cierra_un_nombre(self, toks: list[Token], i: int) -> bool:
        """Sin mayúsculas, una palabra común pegada a un nombre solo es su apellido si ahí se cierra («rosa cabello
        refiere», «rosa cabello, hija») o si le sigue otro («juan banda soto»). En «juan controla sus glicemias» es un verbo."""
        n = toks[i].norm
        if (not i or toks[i - 1].decision != "nombre" or toks[i].inicio_oracion or n in _SUJETO_COMUN or ADJETIVO.search(n)
                or gramatica.es_verbo_en_plural(n, self.voc)):
            return False
        sig = toks[i + 1] if i + 1 < len(toks) else None
        if sig is None or not sig.es_palabra and not sig.texto[0].isdecimal() or self.voc.en("verbo_persona", sig.norm):
            return True
        tras_trato = i > 1 and toks[i - 2].norm in TRATOS and not self.voc.clases_de(toks[i].norm)
        return (sig.decision == "nombre" and not sig.inicio_oracion or tras_trato and sig.norm in _COORDINA      # «sr. carlos hincha y…»
                or toks[i].gritada and not sig.gritada)                                                         # «CARLOS HINCHA revisa…»

    def _apellido_que_parece_otra_cosa(self, toks: list[Token]) -> None:
        """«Atendida por Paula Insulina», «vecina Glargina Soto»: una palabra protegida es parte del nombre de una persona
        distinta del paciente si va con mayúscula, pegada a ese nombre, y ahí se cierra. Con el paciente no se aplica: en
        «Paciente Rosa Soto Insulina, metformina» lo más probable es que falte un punto."""
        def es_nombre(j: int) -> bool:
            return 0 <= j < len(toks) and toks[j].decision == "nombre"

        for i, t in enumerate(toks):
            if (not i or t.decision == "nombre" or not t.es_palabra or not t.capital or t.sin_caja or t.texto.isupper() or not (
                    _CRITERIOS.search(t.texto) or self.voc.en("farmacos", t.norm) or t.norm in self.voc.diagnosticos)):
                continue
            j = i
            while es_nombre(j - 1) or j < i and toks[j - 1].norm in TRATOS:
                j -= 1
            antes = toks[j - 1].norm if j else ""
            if not (antes == "por" or toks[j].norm in TRATOS or self.voc.en("rol", antes) and antes not in _EL_PACIENTE):
                continue
            sig = toks[i + 1] if i + 1 < len(toks) else None
            cierra = sig is None or sig.texto in {".", ",", ";", ")"} or self.voc.en("verbo_persona", sig.norm)
            if (es_nombre(i - 1) and t.inicio - toks[i - 1].fin == 1 and cierra
                    or es_nombre(i + 1) and sig.inicio - t.fin == 1 and antes != "por"):
                t.candidata, t.decision = True, "nombre"
                t.sumar("apellido", "Es parte del nombre de otra persona: va pegada a él y ahí se cierra",
                        self.config["umbral"]["nombre"] - t.puntaje)

    def _vecino_nombre(self, toks: list[Token], i: int, paso: int) -> tuple[int, bool] | None:
        """Nombre ya decidido al lado, saltando hasta 2 partículas («María de los Ángeles»). → (posición, si las cruzó)"""
        j = i + paso
        if 0 <= j < len(toks) and toks[max(i, j)].inicio_oracion and toks[i].pistas.keys() & set(self.config["cadena_negativa"]["desde"]):
            return None                                                  # «…Puerto Montt», y en la línea siguiente un nombre
        if 0 <= j + paso < len(toks) and toks[j].texto == "-" and abs(toks[j + paso].inicio - toks[i].inicio) - 1 == \
                len(toks[min(i, j + paso)].texto):
            j += paso                                                    # «Jean-Pierre», «Pérez-Cotapos»
            return (j, False) if toks[j].decision == "nombre" else None
        while 0 <= j < len(toks) and toks[j].norm in _PARTICULAS and abs(j - i) <= 2:
            j += paso
        if 0 <= j < len(toks) and toks[j].decision == "nombre":
            return j, j != i + paso
        # Coordinación («avisar a Pedro, Ana o Esteban», «mora campos, rosa»): solo si lleva mayúscula fuera del inicio, o si
        # la nota no usa mayúsculas.
        k = i + paso
        if 0 <= k < len(toks) and toks[k].norm in _COORDINA and (toks[i].capital or toks[i].sin_caja) and not toks[i].inicio_oracion:
            k += paso
            if 0 <= k + paso < len(toks) and toks[k].norm == "a":        # «a Rosa o a Paz»
                k += paso
            if 0 <= k < len(toks) and toks[k].decision == "nombre":
                return k, False
        return None

    def _recordar(self, toks: list[Token], memoria: dict[str, str]) -> dict[str, Token]:
        """Un nombre visto con evidencia fuerte resuelve las otras apariciones de la misma palabra en la nota, salvo que
        ahí la gramática diga claramente que es otra cosa. Una palabra desconocida que ya se tapó una vez también se tapa en
        el resto de la nota, aunque la evidencia fuera poca: a medias no protege."""
        m = self.config["memoria"]
        seguros: dict[str, Token] = {}
        vistos: dict[str, Token] = {}
        grupo: list[Token] = []
        for t in [*toks, None]:                    # «Paz Rojas» es seguro si alguna de sus partes pegadas lo es
            if t is not None and t.candidata and t.decision == "nombre":
                grupo.append(t)
                continue
            fuerte = any(g.puntaje >= m["nombre_seguro_desde"] or self.voc.es_nombre_inequivoco(g.norm) for g in grupo)
            for g in grupo:
                if fuerte:
                    seguros.setdefault(g.norm, g)
                if fuerte or g.nivel == DESCONOCIDA:
                    vistos.setdefault(g.norm, g)
            grupo = []
        for i, t in enumerate(toks):
            ref = vistos.get(t.norm)
            forma = ref.texto if ref else memoria.get(t.norm)
            if ref and "nunca_nombre" in t.pistas and self.voc.en("nunca_lugares", t.norm) and (
                    t.hay_pista() or (t.inicio_oracion or toks[i - 1].norm in ("que", ",")) and not any(c[0] == "R" for c in t.pistas)):
                t.sumar("lugar", "En esta nota es un apellido", -t.pistas.pop("nunca_nombre"))      # «Luz Paine… Paine presenta»
            if (not forma or ref is t or not t.candidata or t.decision == "nombre" or "memoria" in t.pistas
                    or t.puntaje <= m["no_contradice_si_menor_o_igual"]
                    or not t.sin_caja and t.capital != _lleva_mayuscula(forma)):
                continue
            donde = "en esta nota" if ref else "en otra nota del paciente"
            t.sumar("memoria", f"La misma palabra ya apareció como nombre {donde}", m["peso"],
                    [toks.index(ref)] if ref else [])
            self._decidir(t)
        return seguros

    # ================================================================================= capa 7: desempate
    def _desempatar(self, toks: list[Token]) -> None:
        d = self.config["diccionario_nombres"]
        for t in toks:
            if not t.candidata or t.decision == "nombre" or "diccionario" in t.pistas:
                continue
            if self.voc.es_nombre_inequivoco(t.norm):
                # Un nombre sin otro significado («Andrés») basta por sí solo, aunque abra la oración o vaya en minúscula.
                # No pasa por encima de un epónimo, una institución o una dosis: «enfermedad de Wilson».
                if not (t.pistas.keys() & set(d["no_contradice"]) or "R14" in t.pistas):
                    t.sumar("diccionario", "Es un nombre que no tiene otro significado", d["peso_inequivoco"])
                    self._decidir(t)
            elif t.decision != "duda":
                continue
            elif self.voc.en("nivel3_ambiguas", t.norm):
                # Una palabra ambigua («Dolores») necesita además una pista de persona si abre la oración o si la nota no
                # distingue mayúsculas.
                if not (t.inicio_oracion or t.sin_caja) or t.hay_pista("cadena", "memoria"):
                    t.sumar("diccionario", "Está en el diccionario de nombres", d["peso"])
                    self._decidir(t)
            elif self.voc.en("farmacos", t.norm) and "diccionario_farmacos" not in t.pistas:
                t.sumar("diccionario_farmacos", "Está en la lista de fármacos", self.config["diccionario_farmacos"]["peso"])
                self._decidir(t)
