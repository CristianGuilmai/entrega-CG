"""Extractor determinista de los 7 criterios de EST-01 (el "modelo simulado" que acepta R8).

Trabaja SOLO sobre el texto sanitizado. Cada criterio devuelve un estado (cumple / no_cumple /
sin_info / no_aplica), un motivo legible y las citas que lo respaldan. Cada cita es un tramo
literal de la nota ORIGINAL ({texto, inicio, fin}) que nunca toca un dato personal.

Reglas de contexto (al estilo ConText):
- negación ("sin insulina", "no participa", "test de embarazo negativo");
- temporalidad (uso suspendido, valores previos, fechas relativas "hace N años");
- hipótesis o duda ("sospecha de DM2", "evaluar inicio de insulina");
- quién vive el hecho (la madre con DM2 no es el paciente).
Ante contradicción o duda, el criterio queda sin_info: R5 prefiere «revisar».
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from .configuracion import Estudio
from .datos import Nota
from .privacidad import NotaSanitizada
from .texto import (MESES, PATRON_CANTIDAD, PATRON_MES, Intervalo, Tramo, ambitos, anios_cumplidos,
                    cantidad, decimal_es, fecha_de_la_nota, formato_es, intervalo_anio, intervalo_hace,
                    intervalo_mes, lecturas, oraciones, restar_meses, sin_encabezado, tramo_que_contiene, unir)

INCLUSIONES = ("edad", "diagnostico", "hba1c")
EXCLUSIONES = ("embarazo", "renal", "insulina", "otro_estudio")
CRITERIOS = INCLUSIONES + EXCLUSIONES
# Fuera de estos rangos el número está mal escrito: se avisa y no se usa para descartar.
RANGO_POSIBLE = {"edad": (0, 120), "hba1c": (3, 20), "vfg": (0, 200)}
NOMBRE_CRITERIO = {
    "edad": "edad", "diagnostico": "diagnóstico DM2 ≥1 año", "hba1c": "HbA1c", "embarazo": "embarazo",
    "renal": "VFG", "insulina": "insulina", "otro_estudio": "otro estudio",
}


@dataclass(frozen=True)
class Cita:
    texto: str
    inicio: int
    fin: int


@dataclass(frozen=True)
class Evaluacion:
    criterio: str
    estado: str            # cumple | no_cumple | sin_info | no_aplica
    motivo: str
    citas: tuple[Cita, ...] = ()
    valor: str | None = None       # resumen corto y sin datos personales: "71 años", "7,6 %", "VFG 91"
    cie10: str | None = None
    conflicto: bool = False        # la nota se contradice o el número está dañado: el otro lector no lo resuelve solo

    @property
    def tipo(self) -> str:
        return "inclusion" if self.criterio in INCLUSIONES else "exclusion"


@dataclass
class Contexto:
    """Todo lo que un criterio necesita para leer una nota ya sanitizada."""
    nota: Nota
    san: NotaSanitizada
    estudio: Estudio
    alertas: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.t = self.san.texto
        self.ambitos = ambitos(self.t)
        self.oraciones = oraciones(self.t)
        self.fecha_nota = fecha_de_la_nota(self.t) or self.estudio.fecha_referencia

    # --------------------------------------------------------------- tramos y citas
    def ambito(self, inicio: int, fin: int | None = None) -> Tramo:
        a = tramo_que_contiene(self.ambitos, inicio) or Tramo(inicio, fin or inicio + 1)
        if fin is not None and fin - 1 > a.fin:
            b = tramo_que_contiene(self.ambitos, fin - 1)
            if b:
                a = unir(a, b)
        return a

    def oracion(self, pos: int) -> Tramo:
        return tramo_que_contiene(self.oraciones, pos) or Tramo(pos, pos + 1)

    def texto_de(self, t: Tramo) -> str:
        return self.t[t.inicio:t.fin]

    def cita(self, inicio: int, fin: int) -> Cita | None:
        """La cláusula que contiene el hallazgo, sin encabezado, como tramo literal de la nota original."""
        clausula = sin_encabezado(self.t, self.ambito(inicio, fin))
        if not (clausula.inicio <= inicio and fin <= clausula.fin):
            clausula = Tramo(inicio, fin)
        original = self.san.a_original(clausula.inicio, clausula.fin) or self.san.a_original(inicio, fin)
        if original is None:
            return None
        i, f = original
        return Cita(self.nota.texto[i:f], i, f)

    def citas(self, tramos: list[tuple[int, int]]) -> tuple[Cita, ...]:
        vistas, salida = set(), []
        for inicio, fin in tramos:
            c = self.cita(inicio, fin)
            if c and (c.inicio, c.fin) not in vistas:
                vistas.add((c.inicio, c.fin))
                salida.append(c)
        return tuple(salida)

    # --------------------------------------------------------------- modificadores de contexto
    def es_de_otra_persona(self, inicio: int, fin: int) -> bool:
        """El hecho pertenece a un familiar u otra persona ("madre con DM2", "Antecedentes familiares: ...")."""
        a = self.ambito(inicio, fin)
        if _OTRA_PERSONA.search(self.t[a.inicio:inicio]):
            return True
        if re.match(rf"\s*(?:\(\s*|en\s+(?:su\s+)?|de\s+(?:su\s+)?){_OTRA_PERSONA.pattern}", self.t[fin:a.fin], re.IGNORECASE):
            return True
        oracion = self.texto_de(self.oracion(inicio))
        encabezado = oracion.split(":", 1)[0] if ":" in oracion[:40] else ""
        return bool(re.search(r"familiar", encabezado, re.IGNORECASE))

    def antes_en_clausula(self, inicio: int, max_palabras: int = 6) -> str:
        a = self.ambito(inicio)
        previo = self.t[a.inicio:inicio]
        return " ".join(previo.split()[-max_palabras:])

    def zona_despues(self, fin: int) -> tuple[int, int]:
        a = self.ambito(fin - 1)
        hasta = a.fin
        o = self.oracion(fin - 1)
        siguiente = next((b for b in self.ambitos if b.inicio >= a.fin), None)
        if siguiente and siguiente.inicio < o.fin and _CONTINUA_FECHA.match(self.t, siguiente.inicio):
            hasta = siguiente.fin
        return fin, hasta

    def despues_en_clausula(self, fin: int, max_caracteres: int = 60) -> str:
        a = self.ambito(fin - 1)
        return self.t[fin:min(a.fin, fin + max_caracteres)]

    def es_pregunta(self, fin: int) -> bool:
        """«Usa insulina? no.»: la frase del hallazgo termina en signo de pregunta, así que no afirma nada."""
        return bool(re.match(r"[^.!?;\n]*\?", self.t[fin:fin + 80]))


_OTRA_PERSONA = re.compile(
    r"\b(?:madre|padre|mam[aá]|pap[aá]|herman[oa]s?|hij[oa]s?|abuel[oa]s?|t[ií][oa]s?|prim[oa]s?|"
    r"familiar(?:es)?|c[oó]nyuge|espos[oa]|pareja|marido|nieto|nieta|nuera|yerno|suegr[oa]s?|cu[ñn]ad[oa]s?|sobrin[oa]s?|"
    r"novi[oa]|vecin[oa]s?|amig[oa]s?|conviviente|cuidadora?)\b", re.IGNORECASE)
_CONTINUA_FECHA = re.compile(r"\s*(?:diagnosticad[oa]|diagn[oó]stico|dg\.?|dx\.?|desde|hace|en\s|el\s+[uú]ltimo|la\s+[uú]ltima|"
                             r"que\s|termin|finaliz|conclu|hasta|de\s+\d)", re.IGNORECASE)
_HIPOTESIS = re.compile(
    r"\b(?:sospecha|posible|probable|eventual(?:mente)?|evaluar\w*|consider\w*|plante\w*|propon\w*|propuest\w*|"
    r"sugier\w*|suger\w*|"
    r"descartar|en\s+estudio|a\s+confirmar|por\s+confirmar|pendiente|podr[ií]a|se\s+discute|discutir|"
    r"en\s+caso\s+de|si\s+no\s+mejora|educaci[oó]n\s+(?:sobre|en)|se\s+conversa)\b", re.IGNORECASE)
_PSEUDO_NEGACION = re.compile(
    r"\b(?:sin\s+cambios?|sin\s+variaci[oó]n|sin\s+modificaci[oó]n|sin\s+ajustes?|sin\s+embargo|no\s+obstante|"
    r"no\s+s[oó]lo|no\s+se\s+modific\w*|no\s+cambi\w*|sin\s+problemas|sin\s+incidentes|sin\s+complicaciones|"
    r"sin\s+hallazgos|sin\s+lesiones|sin\s+s[ií]ntomas|"
    r"(?:sin|no)\s+(?:se\s+)?(?:suspend|discontinu|interrump)\w*)\b", re.IGNORECASE)
_NEGACION = re.compile(r"\b(?:no|sin|nunca|jam[aá]s|niega|negativ\w*|ning[uú]n\w*|tampoco|descart\w*)\b", re.IGNORECASE)


def negacion_sin_resolver(texto: str) -> bool:
    """Hay una negación que no es pseudo-negación. Si el asistente no sabe a qué afecta, no descarta: pide revisar."""
    return bool(_NEGACION.search(_PSEUDO_NEGACION.sub(" ", texto)))


def posible(dato: str, valor: Decimal | int) -> bool:
    minimo, maximo = RANGO_POSIBLE[dato]
    return minimo <= valor <= maximo


_HISTORICO = re.compile(r"\b(?:previ[oa]s?|anterior(?:es)?|basal|al\s+diagn[oó]stico|inicial|antigu[oa])\b",
                        re.IGNORECASE)


def un_decimal(valor: Decimal) -> str:
    return f"{valor:.1f}".replace(".", ",")


def _texto_fecha(iv: Intervalo) -> str:
    abrev = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
    if iv.desde == iv.hasta:
        return f"{iv.desde.day}-{abrev[iv.desde.month - 1]}-{iv.desde.year}"
    if (iv.desde.year, iv.desde.month) == (iv.hasta.year, iv.hasta.month):
        return f"{abrev[iv.desde.month - 1]}-{iv.desde.year}"
    if iv.desde.year == iv.hasta.year and (iv.desde.month, iv.desde.day, iv.hasta.month, iv.hasta.day) == (1, 1, 12, 31):
        return str(iv.desde.year)
    return f"{_texto_fecha(Intervalo(iv.desde, iv.desde))} a {_texto_fecha(Intervalo(iv.hasta, iv.hasta))}"


# ======================================================================================= fechas
_FECHA_EXACTA = re.compile(rf"\b(?P<d>\d{{1,2}})\s+de\s+(?P<m>{PATRON_MES})\s+(?:de|del)\s+(?P<a>\d{{4}})\b", re.I)
_FECHA_NUM = re.compile(r"\b(?P<d>\d{1,2})[/-](?P<m>\d{1,2})[/-](?P<a>\d{4})\b")
_MES_ANIO = re.compile(rf"\b(?P<m>{PATRON_MES})\s+(?:de\s+|del\s+)?(?P<a>\d{{4}})\b", re.I)
_MES_ANIO_NUM = re.compile(r"\b(?P<m>\d{1,2})[/-](?P<a>\d{4})\b")
_ANIO = re.compile(r"\b(?P<a>(?:19|20)\d{2})\b")
_HACE = re.compile(rf"\bhace\s+(?:m[aá]s\s+de\s+|casi\s+|unos?\s+|aprox(?:imadamente|\.)?\s+)?(?P<n>{PATRON_CANTIDAD})\s+"
                   rf"(?P<u>a[ñn]os?|mes(?:es)?)\b", re.I)
_EVOLUCION = re.compile(rf"\b(?P<n>{PATRON_CANTIDAD})\s+(?P<u>a[ñn]os?|mes(?:es)?)\s+de\s+(?:evoluci[oó]n|diagn[oó]stico)\b", re.I)
_ESTE_ANIO = re.compile(r"\b(?:este|el\s+presente)\s+a[ñn]o\b", re.I)
_ANIO_PASADO = re.compile(r"\b(?:el\s+)?a[ñn]o\s+pasado\b", re.I)
_RECIENTE = re.compile(r"\b(?:reci[eé]n|recientemente|reciente|debut)\b", re.I)


def _primera_fecha(texto: str, ancla: date) -> tuple[Intervalo, int, int] | None:
    """Busca la expresión de fecha más precisa del texto. Devuelve (intervalo, inicio, fin)."""
    m = _FECHA_EXACTA.search(texto)
    if m:
        try:
            d = date(int(m["a"]), MESES[m["m"].lower()], int(m["d"]))
            return Intervalo(d, d), m.start(), m.end()
        except ValueError:
            pass
    m = _FECHA_NUM.search(texto)
    if m:
        try:
            d = date(int(m["a"]), int(m["m"]), int(m["d"]))
            return Intervalo(d, d), m.start(), m.end()
        except ValueError:
            pass
    m = _MES_ANIO.search(texto)
    if m:
        return intervalo_mes(MESES[m["m"].lower()], int(m["a"])), m.start(), m.end()
    m = _MES_ANIO_NUM.search(texto)
    if m and 1 <= int(m["m"]) <= 12:
        return intervalo_mes(int(m["m"]), int(m["a"])), m.start(), m.end()
    for patron in (_HACE, _EVOLUCION):
        m = patron.search(texto)
        if m:
            return intervalo_hace(cantidad(m["n"]), m["u"], ancla), m.start(), m.end()
    m = _ESTE_ANIO.search(texto)
    if m:
        return Intervalo(date(ancla.year, 1, 1), ancla), m.start(), m.end()
    m = _ANIO_PASADO.search(texto)
    if m:
        return intervalo_anio(ancla.year - 1), m.start(), m.end()
    m = _ANIO.search(texto)
    if m:
        return intervalo_anio(int(m["a"])), m.start(), m.end()
    return None


# ======================================================================================= 1. edad
_PACIENTE = r"(?:paciente|pcte\.?|pac\.|usuari[oa]|persona)"
_SEXO_TXT = r"(?:hombre|mujer|var[oó]n|masculino|femenin[oa]|de\s+sexo\s+(?:masculino|femenino)|fem\.?|masc\.?)"
_ANIOS = r"(?:a[ñn]os|a\.)"
_EDAD = [
    re.compile(rf"\b{_PACIENTE}(?:\s+{_SEXO_TXT})?\s*,?\s*(?:de\s+)?(?P<n>\d{{1,3}})\s*{_ANIOS}", re.I),
    re.compile(rf"\b{_SEXO_TXT}\s*,?\s*(?:de\s+)?(?P<n>\d{{1,3}})\s*{_ANIOS}", re.I),
    re.compile(r"\bedad\s*:?\s*(?:de\s+)?(?P<n>\d{1,3})\b", re.I),
    re.compile(rf"\b(?P<n>\d{{1,3}})\s*{_ANIOS}\s+de\s+edad\b", re.I),
]
_EDAD_LIBRE = re.compile(rf"\b(?P<n>\d{{2,3}})\s*a[ñn]os\b", re.I)
_NO_ES_EDAD = re.compile(r"\b(?:hace|desde|evoluci[oó]n|diagn|durante|por|tras|despu[eé]s|antes|hasta|dm|diabetes|"
                         r"tabaquismo|fuma|trabaj)\w*", re.I)


def evaluar_edad(ctx: Contexto) -> Evaluacion:
    hallazgos = []
    for patron in _EDAD:
        for m in patron.finditer(ctx.t):
            if not ctx.es_de_otra_persona(m.start(), m.end()):
                hallazgos.append((int(m["n"]), m.start(), m.end()))
    if not hallazgos:  # último recurso: "71 años" suelto, si la cláusula no habla de duración
        for m in _EDAD_LIBRE.finditer(ctx.t):
            clausula = ctx.texto_de(ctx.ambito(m.start(), m.end()))
            if not _NO_ES_EDAD.search(clausula) and not ctx.es_de_otra_persona(m.start(), m.end()):
                hallazgos.append((int(m["n"]), m.start(), m.end()))
    if not hallazgos:
        return Evaluacion("edad", "sin_info", "La nota no indica la edad.")
    partidas = [h for h in hallazgos if h[0] < 10 and re.match(r"\s\d\b(?![.,/]\d)", ctx.t[h[2]:])]    # «Edad: 5 8»
    imposibles = [h for h in hallazgos if not posible("edad", h[0])]
    if imposibles:
        ctx.alertas.append(f"Edad imposible en la nota ({imposibles[0][0]} años): hay que corregirla.")
        hallazgos = [h for h in hallazgos if h not in imposibles]
    if partidas or not hallazgos:
        motivo = "La edad parece un número partido." if partidas else f"La edad escrita ({imposibles[0][0]} años) no es posible."
        return Evaluacion("edad", "sin_info", motivo, ctx.citas([(i, f) for _, i, f in partidas or imposibles]), conflicto=True)
    e = ctx.estudio
    estados = {("cumple" if e.edad_min <= n <= e.edad_max else "no_cumple") for n, _, _ in hallazgos}
    edades = sorted({n for n, _, _ in hallazgos})
    citas = ctx.citas([(i, f) for _, i, f in hallazgos])
    if len(estados) > 1:
        ctx.alertas.append(f"Edades contradictorias en la nota: {edades}.")
        return Evaluacion("edad", "sin_info", f"La nota trae edades contradictorias ({edades}).", citas, conflicto=True)
    n = edades[0] if len(edades) == 1 else None
    valor = f"{n} años" if n is not None else "/".join(map(str, edades)) + " años"
    if estados == {"cumple"}:
        return Evaluacion("edad", "cumple", f"{valor}: dentro de {e.edad_min}–{e.edad_max}.", citas, valor)
    return Evaluacion("edad", "no_cumple", f"{valor}: fuera de {e.edad_min}–{e.edad_max}.", citas, valor)


# ======================================================================================= 2. diagnóstico
_DM2 = re.compile(
    r"(?:diabetes\s+(?:mellitus\s+)?(?:tipo\s*(?:2|II|dos)\b|no\s+insulino-?dependiente)|"
    r"\bDM\s*(?:tipo\s*)?(?:2|II)\b|\bDMT?2\b|\bDBT\s*(?:tipo\s*)?(?:2|II)\b|\bDM\s*II\b|\bE11(?:\.\d)?\b)", re.I)
_DM1 = re.compile(
    r"(?:diabetes\s+(?:mellitus\s+)?tipo\s*(?:1|I|uno)\b|\bDM\s*(?:tipo\s*)?(?:1|I)\b|\bDMT?1\b|"
    r"\bDBT\s*(?:tipo\s*)?(?:1|I)\b|\bE10(?:\.\d)?\b)", re.I)
_DM_SIN_TIPO = re.compile(r"\b(?:diabetes(?:\s+mellitus)?|DM|diab[eé]tic[oa])\b(?!\s*(?:tipo|gestacional|ins[ií]pida|\d|I\b))",
                          re.I)
_NO_DM = re.compile(r"\b(?:pre-?diabetes|diabetes\s+gestacional|diabetes\s+ins[ií]pida)\b", re.I)
_NEG_DX = re.compile(r"\b(?:sin|no|niega|descarta(?:da|do)?|se\s+descart[oó])\s+"
                     r"(?:(?:antecedentes?|historia|diagn[oó]stico|evidencia|signos)\s+(?:de\s+)?)?$", re.I)


def evaluar_diagnostico(ctx: Contexto) -> Evaluacion:
    dm2, dm1, dudosos, negados, sin_tipo = [], [], [], [], []
    for patron, destino in ((_DM2, dm2), (_DM1, dm1)):
        for m in patron.finditer(ctx.t):
            if ctx.es_de_otra_persona(m.start(), m.end()):
                continue
            previo = ctx.antes_en_clausula(m.start(), 4)
            if _NEG_DX.search(previo + " ") and not re.search(r"descartar", previo, re.I):
                negados.append(m)
            elif _HIPOTESIS.search(previo) or negacion_sin_resolver(previo) or re.match(r"\s*\(?\?", ctx.t[m.end():]):
                dudosos.append(m)                       # «DM2?» es una sospecha
            else:
                destino.append(m)
    if not dm2 and not dm1:
        for m in _DM_SIN_TIPO.finditer(ctx.t):
            clausula = ctx.texto_de(ctx.ambito(m.start(), m.end()))
            if not _NO_DM.search(clausula) and not ctx.es_de_otra_persona(m.start(), m.end()):
                sin_tipo.append(m)

    e = ctx.estudio
    if dm1 and dm2:
        ctx.alertas.append("La nota menciona diabetes tipo 1 y tipo 2.")
        return Evaluacion("diagnostico", "sin_info", "La nota menciona diabetes tipo 1 y tipo 2: hay que aclarar el tipo.",
                          ctx.citas([(m.start(), m.end()) for m in dm1 + dm2]), conflicto=True)
    if dm1:
        return Evaluacion("diagnostico", "no_cumple", "Diabetes tipo 1 (CIE-10 E10): el estudio busca tipo 2.",
                          ctx.citas([(m.start(), m.end()) for m in dm1]), "DM1", e.cie10_dm1)
    if not dm2:
        if dudosos:
            return Evaluacion("diagnostico", "sin_info", "Diabetes tipo 2 solo como sospecha o pendiente de confirmar.",
                              ctx.citas([(m.start(), m.end()) for m in dudosos]))
        if negados:
            return Evaluacion("diagnostico", "no_cumple", "La nota niega o descarta diabetes tipo 2.",
                              ctx.citas([(m.start(), m.end()) for m in negados]))
        if sin_tipo:
            return Evaluacion("diagnostico", "sin_info", "Menciona diabetes sin indicar el tipo.",
                              ctx.citas([(m.start(), m.end()) for m in sin_tipo]))
        return Evaluacion("diagnostico", "sin_info", "La nota no menciona diabetes tipo 2.")

    # Fecha del diagnóstico: en la misma cláusula, primero después de la mención y luego antes.
    resultados = []
    for m in dm2:
        a = ctx.ambito(m.start(), m.end())
        hallado = _primera_fecha(ctx.t[slice(*ctx.zona_despues(m.end()))], ctx.fecha_nota)
        desplazamiento = m.end()
        if hallado is None:
            hallado = _primera_fecha(ctx.t[a.inicio:m.start()], ctx.fecha_nota)
            desplazamiento = a.inicio
        reciente = _RECIENTE.search(ctx.t[a.inicio:a.fin])
        resultados.append((m, hallado, desplazamiento, reciente))

    citas = ctx.citas([(m.start(), m.end()) for m, *_ in resultados])
    con_fecha = [(m, h) for m, h, _, _ in resultados if h is not None]
    if not con_fecha:
        if any(r for *_, r in resultados):
            return Evaluacion("diagnostico", "sin_info", "Diagnóstico de DM2 descrito como reciente, sin fecha.",
                              citas, "DM2", e.cie10_dm2)
        return Evaluacion("diagnostico", "sin_info", "DM2 sin fecha de diagnóstico: no se puede saber si tiene ≥1 año.",
                          citas, "DM2", e.cie10_dm2)

    ref = e.fecha_referencia
    estados = set()
    detalle = []
    for _, (iv, _, _) in con_fecha:
        if iv.desde > ref:
            ctx.alertas.append("Fecha de diagnóstico posterior a la fecha de referencia.")
            estados.add("sin_info")
            continue
        peor = anios_cumplidos(iv.hasta, ref) >= e.diagnostico_min_anios
        mejor = anios_cumplidos(iv.desde, ref) >= e.diagnostico_min_anios
        estados.add("cumple" if peor else ("no_cumple" if not mejor else "sin_info"))
        detalle.append(_texto_fecha(iv))
    valor = "DM2 desde " + detalle[0] if detalle else "DM2"
    if len(estados) > 1:
        return Evaluacion("diagnostico", "sin_info", "Fechas de diagnóstico que no coinciden.", citas, valor, e.cie10_dm2)
    estado = estados.pop()
    motivo = {
        "cumple": f"DM2 (CIE-10 {e.cie10_dm2}) diagnosticada {detalle[0] if detalle else ''}: ≥1 año al {ref:%d-%m-%Y}.",
        "no_cumple": f"DM2 diagnosticada {detalle[0] if detalle else ''}: menos de 1 año al {ref:%d-%m-%Y}.",
        "sin_info": "La fecha del diagnóstico es imprecisa y queda justo en el límite de 1 año.",
    }[estado]
    return Evaluacion("diagnostico", estado, motivo, citas, valor, e.cie10_dm2)


# ======================================================================================= 3. HbA1c
_HBA1C = re.compile(r"(?:\bhb\s?a1c\b|\bhgb?\s?a1c\b|\ba1c\b|hemoglobina\s+gl[iu]c(?:osil|)ada|\bhb\s+glicosilada)", re.I)
_VALOR_TRAS = re.compile(rf"(?:\s*\([^)]{{0,30}}\))?(?:[^\d.,;]{{0,25}}?(?:{PATRON_MES}\s+(?:de\s+|del\s+)?\d{{4}}|"
                         r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{1,2}[/-]\d{4}))?"
                         r"[^\d.,;]{0,25}?(?P<cmp><|>|≤|≥)?\s*(?P<v>\d{1,3}(?:[.,]\d{1,2})?)(?!\d)"
                         r"\s*(?P<u>%|mmol\s*/\s*mol)?", re.I)
# «Meta de HbA1c menor a 7 %» es lo que se quiere lograr, no un resultado.
_META = re.compile(r"\b(?:metas?|objetivos?|ideal(?:mente)?|deseable|lograr|alcanzar|llegar\s+a|bajar\s+a|espera\w*|quisiera|quiere|gustar[ií]a|desea)\b", re.I)
_FUERA_DE_META = re.compile(r"\b(?:fuera|lejos|sobre|encima|sin\s+(?:lograr|alcanzar|llegar\s+a)|no\s+(?:logra|alcanza|cumple))\b"
                            r"[^.;,]{0,12}?\bmetas?\b", re.I)
# «HbA1c bajó de 10,9 a 8,1 %»: vale el segundo número. Sin el verbo no se sabe cuál es el actual.
_DE_A = re.compile(r"\s*(?P<cambio>(?:baj|sub|descend|aument|pas|mejor|empeor|cay)\w*\s+)?(?:de|desde)\s+\d{1,2}(?:[.,]\d{1,2})?\s*%?"
                   r"\s+(?:a|hasta)\s+(?P<v>\d{1,2}(?:[.,]\d{1,2})?)\s*%", re.I)
# «HbA1c previa de 11,2 %, actual de 8,4 %»: el segundo valor no repite la palabra HbA1c.
_ACTUAL_SIN_NOMBRE = re.compile(r"\b(?:actual(?:mente)?|hoy|ahora)\b[^\d.;]{0,20}?(?P<v>\d{1,2}(?:[.,]\d{1,2})?)\s*%", re.I)


def evaluar_hba1c(ctx: Contexto) -> Evaluacion:
    e = ctx.estudio
    actuales, historicos, menciones, partidos, imposibles, dos_valores = [], [], [], [], [], []

    def actual_sin_nombre(desde: int, inicio: int) -> None:
        """Agrega el valor «actual» que viene en la misma oración, si no hay otra HbA1c en el medio."""
        fin = ctx.oracion(inicio).fin
        x = _ACTUAL_SIN_NOMBRE.search(ctx.t, desde, fin)
        if x and not _HBA1C.search(ctx.t, desde, x.start("v")) and posible("hba1c", decimal_es(x["v"])):
            actuales.append((decimal_es(x["v"]), None, inicio, x.end(), x["v"].replace(".", ",")))

    for m in _HBA1C.finditer(ctx.t):
        if ctx.es_de_otra_persona(m.start(), m.end()):
            continue
        a = ctx.ambito(m.start(), m.end())
        cambio = _DE_A.match(ctx.t, m.end(), a.fin)
        if cambio and posible("hba1c", decimal_es(cambio["v"])):
            if cambio["cambio"]:
                actuales.append((decimal_es(cambio["v"]), None, m.start(), cambio.end(), cambio["v"].replace(".", ",")))
            else:
                dos_valores.append((m.start(), cambio.end()))
            continue
        v = _VALOR_TRAS.match(ctx.t, m.end(), a.fin)
        if not v:
            menciones.append((m.start(), m.end()))
            continue
        if _META.search(_FUERA_DE_META.sub(" ", ctx.t[a.inicio:v.start("v")])):
            menciones.append((m.start(), v.end()))
            actual_sin_nombre(v.end(), m.start())
            continue
        valor = decimal_es(v["v"])
        if valor is None:
            menciones.append((m.start(), m.end()))
            continue
        opciones, fin_numero = lecturas(ctx.t, v.start("v"), v.end("v"))
        if v["u"] and "mmol" in v["u"].lower():
            valor = (valor / Decimal("10.929") + Decimal("2.15")).quantize(Decimal("0.1"))
        elif len(opciones) > 1:                                   # «7 ,8 %»: ¿7 o 7,8?
            opciones = [o for o in opciones if posible("hba1c", decimal_es(o))]
            valor = decimal_es(opciones[-1]) if opciones else valor
        es_mmol = bool(v["u"]) and "mmol" in v["u"].lower()
        if not es_mmol and not posible("hba1c", valor):
            imposibles.append((m.start(), fin_numero, v["v"].replace(".", ",")))
            ctx.alertas.append("HbA1c con valor no interpretable como porcentaje.")
            continue
        historico = _HISTORICO.search(ctx.t[max(a.inicio, m.start() - 15):v.start("v")])
        if not es_mmol and not historico and len({e.hba1c_min <= decimal_es(o) <= e.hba1c_max for o in opciones}) > 1:
            partidos.append((m.start(), fin_numero, " o ".join(opciones)))
            continue
        literal = opciones[-1] if not es_mmol else f"≈{formato_es(valor)}"
        registro = (valor, v["cmp"], m.start(), max(v.end(), fin_numero), literal)
        (historicos if historico else actuales).append(registro)
        if historico:
            actual_sin_nombre(registro[3], m.start())

    if dos_valores and not actuales:
        return Evaluacion("hba1c", "sin_info", "La nota trae dos valores de HbA1c y no dice cuál es el actual.",
                          ctx.citas(dos_valores), conflicto=True)
    if partidos:
        ctx.alertas.append(f"HbA1c: número posiblemente partido ({partidos[0][2]}).")
        return Evaluacion("hba1c", "sin_info", f"El valor de HbA1c parece un número partido: puede ser {partidos[0][2]} %.",
                          ctx.citas([(i, f) for i, f, _ in partidos]), conflicto=True)
    usados = actuales or []
    if not usados:
        if historicos:
            return Evaluacion("hba1c", "sin_info", "Solo hay HbA1c previas o basales, no un valor actual.",
                              ctx.citas([(i, f) for _, _, i, f, _ in historicos]))
        if imposibles:
            return Evaluacion("hba1c", "sin_info", f"HbA1c {imposibles[0][2]}: no es un porcentaje posible.",
                              ctx.citas([(i, f) for i, f, _ in imposibles]))
        motivo = "Menciona la HbA1c pero sin valor." if menciones else "La nota no trae el valor de HbA1c."
        return Evaluacion("hba1c", "sin_info", motivo, ctx.citas(menciones))

    def estado_de(valor: Decimal, cmp: str | None) -> str:
        if cmp in ("<", "≤"):
            return "no_cumple" if valor <= e.hba1c_min else "sin_info"
        if cmp in (">", "≥"):
            return "no_cumple" if valor >= e.hba1c_max else "sin_info"
        return "cumple" if e.hba1c_min <= valor <= e.hba1c_max else "no_cumple"

    estados = {estado_de(v, c) for v, c, *_ in usados}
    citas = ctx.citas([(i, f) for _, _, i, f, _ in usados])
    texto_valor = " / ".join(f"{c}{lit} %" for c, lit in dict.fromkeys((c or "", lit) for _, c, _, _, lit in usados))
    rango = f"{un_decimal(e.hba1c_min)}–{un_decimal(e.hba1c_max)} %"
    if len(estados) > 1:
        return Evaluacion("hba1c", "sin_info", f"Valores de HbA1c que no coinciden ({texto_valor}).", citas, texto_valor)
    estado = estados.pop()
    motivo = {"cumple": f"HbA1c {texto_valor}: dentro de {rango}.",
              "no_cumple": f"HbA1c {texto_valor}: fuera de {rango}.",
              "sin_info": f"HbA1c informada solo como rango ({texto_valor})."}[estado]
    return Evaluacion("hba1c", estado, motivo, citas, f"HbA1c {texto_valor}")


# ======================================================================================= 4. embarazo
_EMB_SI = re.compile(
    r"\b(?:cursa(?:ndo)?\s+(?:un\s+|con\s+)?(?:embarazo|gestaci[oó]n)|embarazada|gestante|"
    r"embarazo\s+(?:en\s+curso|actual)|(?:embarazo|gestaci[oó]n)\s+de\s+\d+\s+semanas|(?:primer|segundo|tercer)\s+trimestre\s+(?:de\s+|del\s+)(?:embarazo|gestaci[oó]n)|"
    r"(?:test|prueba|examen)\s+de\s+embarazo:?\s+(?:(?:actual|reciente|de\s+hoy|en\s+orina|urinario|en\s+sangre|s[eé]rico):?\s+)?"
    r"(?:positiv[oa]|\(\s*\+\s*\))|"
    r"(?:β|beta)[\s-]?h?cg:?\s+(?:cuantitativa\s+)?positiv[oa]|\d+\s+semanas\s+de\s+(?:embarazo|gestaci[oó]n))", re.I)
_EMB_NO = re.compile(
    r"\b(?:(?:test|prueba|examen)\s+de\s+embarazo:?\s+(?:(?:actual|reciente|de\s+hoy|en\s+orina|urinario|en\s+sangre|"
    r"s[eé]rico):?\s+)?(?:negativ[oa]|\(\s*[-−]\s*\))|"
    r"(?:β|beta)[\s-]?h?cg:?\s+(?:cuantitativa\s+)?negativ[oa]|no\s+(?:est[aá]\s+)?embarazada|niega\s+embarazo|"
    r"sin\s+embarazo|embarazo\s+descartado|se\s+descart(?:a|[oó])\s+embarazo|"
    r"post?menop[aá]usica|en\s+menopausia|menopausia\s+(?:desde|hace)|histerectomizada|histerectom[ií]a\s+total)\b", re.I)
_ES_UN_TEST = re.compile(r"\b(?:test|prueba|examen)\s+de\s+$", re.I)
# «Quiere quedar embarazada», «cuando estaba embarazada»: no dice que hoy lo esté.
_NO_ES_HOY = re.compile(r"\b(?:dese|quier|quis|busc|plane|planific|intent|tem[eí]|cree|sospech|posible|estuvo|estaba|cuando|qued|"
                        r"evitar|durante|mientras|antes|si\b)\w*", re.I)
_SEXO_HOMBRE_TXT = re.compile(r"\b(?:hombre|var[oó]n|masculino)\b", re.I)
_SEXO_MUJER_TXT = re.compile(r"\b(?:mujer|femenin[oa])\b", re.I)


def sexo_de_la_nota(ctx: Contexto) -> tuple[str | None, str]:
    """('hombre'|'mujer'|None, origen). Usa el código N°231 y lo contrasta con el texto."""
    codigo = ctx.nota.sexo_biologico_codigo
    por_codigo = {"1": "hombre", "2": "mujer"}.get(codigo)
    primera = ctx.texto_de(ctx.oraciones[1]) if len(ctx.oraciones) > 1 else ctx.t[:200]
    zona = ctx.t[:400]
    por_texto = None
    for fragmento in (primera, zona):
        h, mu = _SEXO_HOMBRE_TXT.search(fragmento), _SEXO_MUJER_TXT.search(fragmento)
        if h and not mu:
            por_texto = "hombre"
            break
        if mu and not h:
            por_texto = "mujer"
            break
    if por_codigo and por_texto and por_codigo != por_texto:
        ctx.alertas.append(f"El código de sexo N°231 ({codigo}) no coincide con el texto de la nota.")
        return None, "contradicción entre código y texto"
    if por_codigo:
        return por_codigo, f"código N°231 sexo_biologico={codigo}"
    if por_texto:
        return por_texto, "texto de la nota"
    return None, "sin dato"


def evaluar_embarazo(ctx: Contexto, edad: Evaluacion) -> Evaluacion:
    e = ctx.estudio
    sexo, origen = sexo_de_la_nota(ctx)
    cita_persona = ()
    m = re.search(rf"\b{_PACIENTE}\b[^.]*", ctx.t, re.I)
    if m:
        cita_persona = ctx.citas([(m.start(), m.end())])
    if sexo == "hombre" and e.embarazo_no_aplica_si_hombre:
        return Evaluacion("embarazo", "no_aplica", f"Hombre ({origen}): el criterio no aplica.", cita_persona)
    n_edad = int(edad.valor.split()[0]) if edad.estado in ("cumple", "no_cumple") and edad.valor and \
        edad.valor.split()[0].isdigit() else None
    if n_edad is not None and n_edad > e.embarazo_no_aplica_sobre_edad:
        return Evaluacion("embarazo", "no_aplica",
                          f"{n_edad} años (más de {e.embarazo_no_aplica_sobre_edad}): el criterio no aplica.", edad.citas)

    si = [m for m in _EMB_SI.finditer(ctx.t) if not ctx.es_de_otra_persona(m.start(), m.end())
          and not negacion_sin_resolver(ctx.antes_en_clausula(m.start(), 8))
          and not _ES_UN_TEST.search(ctx.t[max(0, m.start() - 20):m.start()])]   # «test de embarazo actual …»
    pregunta = [m for m in si if ctx.es_pregunta(m.end())]
    otro_momento = [m for m in si if _NO_ES_HOY.search(ctx.antes_en_clausula(m.start(), 6))]
    si = [m for m in si if m not in pregunta and m not in otro_momento]
    no = [m for m in _EMB_NO.finditer(ctx.t) if not ctx.es_de_otra_persona(m.start(), m.end())]
    if si and no:
        ctx.alertas.append("Datos contradictorios sobre embarazo.")
        return Evaluacion("embarazo", "sin_info", "La nota dice a la vez que hay y que no hay embarazo.",
                          ctx.citas([(m.start(), m.end()) for m in si + no]), conflicto=True)
    if si:
        return Evaluacion("embarazo", "cumple", "Embarazo en curso: excluye.",
                          ctx.citas([(m.start(), m.end()) for m in si]), "embarazo")
    if no:
        return Evaluacion("embarazo", "no_cumple", "Embarazo descartado en la nota.",
                          ctx.citas([(m.start(), m.end()) for m in no]))
    if pregunta:
        return Evaluacion("embarazo", "sin_info", "El embarazo aparece en una pregunta: no queda claro.",
                          ctx.citas([(m.start(), m.end()) for m in pregunta]), conflicto=True)
    if otro_momento:
        return Evaluacion("embarazo", "sin_info", "Habla de un embarazo pasado, deseado o posible: no dice si hoy está embarazada.",
                          ctx.citas([(m.start(), m.end()) for m in otro_momento]))
    quien = "Mujer" if sexo == "mujer" else "Persona de sexo no informado"
    edad_txt = f" de {n_edad} años" if n_edad is not None else ""
    return Evaluacion("embarazo", "sin_info", f"{quien}{edad_txt}: la nota no informa embarazo ni test.")


# ======================================================================================= 5. función renal
_VFG = re.compile(r"(?:\b(?:VFGe?|TFGe?|eGFR|FGe)\b|filtraci[oó]n\s+glomerular(?:\s+estimada)?|\bCKD[\s-]?EPI\b|\bMDRD\b|"
                  r"(?:clearance|aclaramiento)\s+de\s+creatinina|\bClCr\b)", re.I)
_VALOR_VFG = re.compile(r"(?:\s*\([^)]{0,30}\))?[^\d.,;]{0,30}?(?P<cmp><|>|≤|≥|menor\s+(?:a|de|que)|mayor\s+(?:a|de|que))?"
                        r"\s*(?P<v>\d{1,3}(?:[.,]\d{1,2})?)(?!\d)", re.I)
_ERC_ETAPA = re.compile(r"\b(?:ERC|enfermedad\s+renal\s+cr[oó]nica|insuficiencia\s+renal\s+cr[oó]nica|IRC)\s*"
                        r"(?:en\s+)?(?:etapa|estadio|grado|E|G)\s*(?P<e>5|4|3a|3b|3|2|1|V|IV|III|II|I)\b", re.I)
_RENAL_GRAVE = re.compile(r"\b(?:hemodi[aá]lisis|di[aá]lisis(?:\s+peritoneal)?|peritoneodi[aá]lisis|"
                          r"(?:hemo|peritoneo)?dializad[oa]s?|se\s+dializ[aó]|HD\s+(?:trisemanal|cr[oó]nica)|"
                          r"(?:insuficiencia|enfermedad|falla)\s+renal\s+(?:cr[oó]nica\s+)?terminal|"
                          r"terapia\s+(?:de\s+)?(?:reemplazo|sustituci[oó]n|sustitutiva)\s+renal|"
                          r"(?:trasplante|trasplantad[oa]|injerto)\s+(?:renal|de\s+ri[ñn]([oó]n|ones)))\b", re.I)
# «Teme llegar a diálisis» no es estar en diálisis: tiene que decir que la recibe, cada cuánto, o venir sola en una lista.
_DIALISIS = re.compile(r"(?:hemo|peritoneo)?di[aá]lisis", re.I)
_DIALISIS_ANTES = re.compile(r"(?<!persona )(?<!personas )\b(?:en|recib\w+|realiz\w+|requier\w+|inici\w+|contin[uú]a(?:\s+con)?|mantiene|con|ingres[oó]\s+a|"
                             r"usuari[oa]\s+de|depende\s+de|programa\s+de)\s+(?:programa\s+de\s+|la\s+)?$", re.I)
_DIALISIS_DESPUES = re.compile(r"\s*(?:peritoneal\s*)?(?:$|trisemanal|bisemanal|cr[oó]nica|desde|hace|(?:\d|dos|tres)\s+veces|\(|los\s+(?:lunes|martes))", re.I)
_RENAL_NORMAL = re.compile(r"\bfunci[oó]n\s+renal\s+(?:normal|conservada|preservada)\b", re.I)
_CREATININA = re.compile(r"\bcreatinina(?:\s+(?:plasm[aá]tica|s[eé]rica))?\s*:?\s*\d", re.I)


def evaluar_renal(ctx: Contexto) -> Evaluacion:
    e = ctx.estudio
    limite = e.vfg_grave_menor_a
    actuales, historicos, danados, preguntas, nombrada = [], [], [], [], []
    for m in _VFG.finditer(ctx.t):
        if ctx.es_de_otra_persona(m.start(), m.end()):
            continue
        a = ctx.ambito(m.start(), m.end())
        v = _VALOR_VFG.match(ctx.t, m.end(), a.fin)
        if not v:
            continue
        valor = decimal_es(v["v"])
        if valor is None:
            continue
        opciones, fin_numero = lecturas(ctx.t, v.start("v"), v.end("v"))
        opciones = [o for o in opciones if posible("vfg", decimal_es(o))]
        if not opciones or len({decimal_es(o) < limite for o in opciones}) > 1:
            ctx.alertas.append(f"VFG: número posiblemente partido ({' o '.join(opciones)})." if opciones else
                               f"VFG con un valor imposible ({v['v']}): hay que corregirlo.")
            danados.append((m.start(), fin_numero))
            continue
        valor = decimal_es(opciones[-1])
        cmp = (v["cmp"] or "").lower()
        if cmp.startswith(("<", "≤", "menor")):
            estado = "cumple" if valor <= limite else "sin_info"
        elif cmp.startswith((">", "≥", "mayor")):
            estado = "no_cumple" if valor >= limite else "sin_info"
        else:
            estado = "cumple" if valor < limite else "no_cumple"
        registro = (estado, f"VFG {(v['cmp'] or '').strip() + ' ' if v['cmp'] else ''}{opciones[-1]}", m.start(), max(v.end(), fin_numero))
        (historicos if _HISTORICO.search(ctx.t[max(a.inicio, m.start() - 15):v.start("v")]) else actuales).append(registro)
    for m in _ERC_ETAPA.finditer(ctx.t):
        etapa = m["e"].upper()
        grave = etapa in ("4", "5", "IV", "V")
        actuales.append(("cumple" if grave else "no_cumple", f"ERC etapa {etapa}", m.start(), m.end()))
    for m in _RENAL_GRAVE.finditer(ctx.t):
        if negacion_sin_resolver(ctx.antes_en_clausula(m.start(), 8)) or ctx.es_de_otra_persona(m.start(), m.end()):
            continue
        a = ctx.ambito(m.start(), m.end())
        previo = ctx.t[sin_encabezado(ctx.t, a).inicio:m.start()]
        if ctx.es_pregunta(m.end()):
            preguntas.append((m.start(), m.end()))
        elif _DIALISIS.match(m.group()) and (_HIPOTESIS.search(previo) or not (
                _DIALISIS_ANTES.search(previo) or (not previo.strip() and _DIALISIS_DESPUES.match(ctx.t[m.end():a.fin])))):
            nombrada.append((m.start(), m.end()))
        else:
            actuales.append(("cumple", "falla renal grave", m.start(), m.end()))
    for m in _RENAL_NORMAL.finditer(ctx.t):
        actuales.append(("no_cumple", "función renal normal", m.start(), m.end()))

    if danados and not any(s == "cumple" for s, *_ in actuales):
        return Evaluacion("renal", "sin_info", "El valor de la VFG está mal escrito: no se puede usar.",
                          ctx.citas(danados), conflicto=True)
    usados = actuales or historicos
    if not usados and preguntas:
        return Evaluacion("renal", "sin_info", "La diálisis o el trasplante aparecen en una pregunta: no queda claro.",
                          ctx.citas(preguntas), conflicto=True)
    if not usados and nombrada:
        return Evaluacion("renal", "sin_info", "Nombra la diálisis, pero no dice que el paciente la reciba, y no hay VFG.",
                          ctx.citas(nombrada))
    if not usados:
        creat = _CREATININA.search(ctx.t)
        if creat:
            return Evaluacion("renal", "sin_info", "Hay creatinina pero no VFG: no se puede afirmar ni descartar VFG < 30.",
                              ctx.citas([(creat.start(), creat.end())]))
        return Evaluacion("renal", "sin_info", "La nota no informa VFG ni función renal.")
    estados = {s for s, *_ in usados}
    citas = ctx.citas([(i, f) for *_, i, f in usados])
    valor = " / ".join(dict.fromkeys(v for _, v, _, _ in usados))
    if len(estados) > 1:
        return Evaluacion("renal", "sin_info", f"Datos renales que no coinciden ({valor}).", citas, valor, conflicto=True)
    estado = estados.pop()
    motivo = {"cumple": f"{valor}: insuficiencia renal grave (VFG < {formato_es(limite)}), excluye.",
              "no_cumple": f"{valor}: sin insuficiencia renal grave.",
              "sin_info": f"{valor}: el dato no permite saber si la VFG es menor que {formato_es(limite)}."}[estado]
    if not actuales:
        motivo += " (solo hay valores previos)"
    return Evaluacion("renal", estado, motivo, citas, valor)


# ======================================================================================= 6. insulina
_INSULINA = re.compile(
    r"\b(?:insulin(?:a|as|oterapia|izad[oa]|o-?requiriente|orrequiriente|o-?requirente|o-?dependiente)|insul[ií]nic[oa]s?|"
    r"glargina|detemir|"
    r"degludec|lispro|aspart|glulisina|NPH|lantus|toujeo|levemir|tresiba|novorapid|novomix|humalog|apidra|humulin|"
    r"insulatard|ryzodeg|xultophy|soliqua|basaglar|abasaglar|semglee|fiasp|lyumjev)\b", re.I)
_NO_ES_USO = re.compile(r"(?:resistencia|sensibilidad|secreci[oó]n|producci[oó]n|niveles?)\s+(?:a\s+la\s+|de\s+)?$", re.I)
_VERBO_USO = (r"(?:usa|usar|utiliza|utilizar|requiere|requerir|recibe|recibir|tiene|necesita|est[aá]\s+(?:con|en)|"
              r"(?:ha\s+)?(?:usado|utilizado|requerido|recibido|necesitado|iniciado|comenzado)|insulinizad[oa]|"
              r"us[oó]|utiliz[oó]|requiri[oó]|recibi[oó]|necesit[oó]|toma|se\s+(?:inyecta|administra|aplica|coloca|pone))")
_INS_NEG = re.compile(
    rf"\b(?:sin|niega|rechaz(?:a|[oó])|libre\s+de|(?:no|nunca|jam[aá]s)\s+{_VERBO_USO}(?:\s+(?:ni|o)\s+{_VERBO_USO})*)"
    r"(?:\s+(?:uso|usar|tratamiento|terapia|indicaci[oó]n|necesidad|requerimientos?|actual|actualmente|a[uú]n|de|con|la|el|del|en))*\s*$", re.I)
_INS_NI = re.compile(r"\b(?:sin|no)\b[^.;,]*\bni\s*$", re.I)
_INS_PASADO = re.compile(r"\b(?:suspendi[oó]|suspendid[oa]|suspender|se\s+suspende|dej[oó]|discontinu\w*|retir[oó]|"
                         r"retirad[oa]|us[oó](?=\s+insulina\s+hasta)|usó|usaba|utilizó|utilizaba|uso\s+previo|previamente|"
                         r"antes\s+usaba)\b", re.I)
_INS_INICIO = re.compile(r"\b(?:inicia|se\s+inicia|comienza|se\s+agrega|agrega|se\s+indica|indica|inici[oó]|"
                         r"en\s+tratamiento\s+con|usuari[oa]\s+de|usa|utiliza|recibe|mantiene|contin[uú]a|sigue\s+con|"
                         r"figura|consta)\b", re.I)
# Qué prueba que hoy la usa: un verbo de uso, una dosis, un horario o ser un ítem de la lista de fármacos. Una mención sin
# nada de esto («tiene miedo a la insulina», «se le explicó el tratamiento con insulina») se manda a revisar (R5).
_DOSIS = r"\d+(?:[.,]\d+)?\s*(?:UI|U|unidades)\b"
_INS_PRUEBA_ANTES = re.compile(
    r"\b(?:(?:se\s+(?:administra|inyecta|coloca|aplica|pone)|administra|inyecta|aplica|requiere|necesita|tiene|toma|usando|utilizando|"
    r"agreg[oó]|pas[oó]\s+a|est[aá]\s+(?:con|en)|en\s+uso\s+de|dosis\s+de|(?:esquema|terapia|tratamiento|tto\.?)\s+actual(?:\s+(?:de|con))?|"
    r"(?:paciente|actualmente|hoy|ahora|tratad[oa]|manejad[oa]|controlad[oa]|compensad[oa]|queda)\s+con)"
    # entre el verbo y la insulina puede haber otros fármacos, pero no «miedo a» ni «información sobre»
    r"(?:\s+(?!(?:sobre|informaci|explica|educa|charla|taller|miedo|temor|duda|rechazo|alerg|curso|folleto))\S+){0,10}\s*$)|" + _DOSIS, re.I)
_INS_TIPO = r"(?:NPH|basal|glargina|detemir|degludec|lispro|aspart|glulisina|cristalina|r[aá]pida|ultrarr[aá]pida|lenta|prandial|humana|premezclada)"
_INS_PRUEBA_DESPUES = re.compile(_DOSIS + r"|\b\d+\s*-\s*\d+(?:\s*-\s*\d+)?\b|\bnocturna\b|\bdiaria\b|"
                                 r"\b(?:cada|todas?\s+las|por\s+la|en\s+la|antes\s+de|al)\s+(?:noches?|ma[ñn]anas?|dormir|acostarse|com\w+|\d+\s*h)", re.I)
_INS_ITEM = re.compile(rf"(?:\s+{_INS_TIPO})*\s*(?:$|desde\b|hace\b)", re.I)
_INS_PALABRA = re.compile(r"insulin(?:izad|o-?requir|orrequir|o-?depend)", re.I)
_LISTA_FARMACOS = re.compile(r"\b(?:medicamentos?|f[aá]rmacos?|tratamiento|tto|terapia|receta|toma|usa|mg)\b", re.I)
# «Le propusieron insulina, pero nunca la inició»: la negación viene después y se refiere a ella.
_INS_NO_LA_USO = re.compile(r"[^.;!?]{0,40}?\b(?:nunca|no|jam[aá]s)\s+(?:se\s+)?la\s+(?:ha\s+|lleg[oó]\s+a\s+)?"
                            r"(?:inici|us[aoó]|acept|comenz|empez|utiliz|quis|quier|puso|inyect)\w*", re.I)
# «sin suspender insulina», «no se suspende la insulina»: sigue usándola.
_INS_CONTINUA = re.compile(r"\b(?:sin|no)\s+(?:se\s+)?(?:suspend|discontinu|interrump)\w*", re.I)


def _ultima(patron: re.Pattern, texto: str) -> int:
    fin = -1
    for m in patron.finditer(texto):
        fin = m.end()
    return fin


def evaluar_insulina(ctx: Contexto) -> Evaluacion:
    usa, no_usa, pasado, hipotetico, dudoso, pregunta, nombrada = [], [], [], [], [], [], []

    def hay_prueba(m: re.Match, a: Tramo, previo: str) -> bool:
        posterior = ctx.t[m.end():a.fin]
        if _INS_PALABRA.match(m.group()) or _INS_PRUEBA_ANTES.search(previo) or _INS_PRUEBA_DESPUES.search(posterior):
            return True
        if ctx.t[sin_encabezado(ctx.t, a).inicio:m.start()].strip():      # hay algo antes que no se entiende
            return False
        antes = ctx.t[ctx.oracion(m.start()).inicio:a.inicio]             # es un ítem: «metformina 850 mg, insulina NPH»
        return not _HIPOTESIS.search(antes) and bool(_INS_ITEM.match(posterior) or _LISTA_FARMACOS.search(antes))

    for m in _INSULINA.finditer(ctx.t):
        if _NO_ES_USO.search(ctx.t[max(0, m.start() - 30):m.start()]) or ctx.es_de_otra_persona(m.start(), m.end()):
            continue
        a = ctx.ambito(m.start(), m.end())
        previo = _INS_CONTINUA.sub(" mantiene ", ctx.t[a.inicio:m.start()])
        posterior = ctx.despues_en_clausula(m.end(), 40)
        tramo = (m.start(), m.end())
        if ctx.es_pregunta(m.end()):
            pregunta.append(tramo)
            continue
        if _INS_NEG.search(previo) or _INS_NI.search(previo) or \
                re.match(r"\s*(?::\s*no\b|\(\s*[-−]\s*\)|:\s*negativ)", posterior, re.I):
            no_usa.append(tramo)
            continue
        if re.match(r"\s*(?:suspendid[oa]|discontinuad[oa]|retirad[oa])", posterior, re.I):
            pasado.append(tramo)
            continue
        pistas = {"inicio": _ultima(_INS_INICIO, previo), "pasado": _ultima(_INS_PASADO, previo),
                  "hipotesis": _ultima(_HIPOTESIS, previo)}
        cercana = max(pistas, key=pistas.get) if max(pistas.values()) >= 0 else None
        no_la_uso = _INS_NO_LA_USO.match(ctx.t, m.end(), ctx.oracion(m.start()).fin)
        if no_la_uso:
            no_usa.append((m.start(), no_la_uso.end()))
        if cercana is None and not negacion_sin_resolver(previo):
            if hay_prueba(m, a, previo):
                usa.append(tramo)
            elif not no_la_uso:
                nombrada.append(tramo)
            continue
        if cercana != "pasado" and negacion_sin_resolver(previo):
            dudoso.append(tramo)
            continue
        if not (no_la_uso and cercana == "hipotesis"):
            {"inicio": usa, "pasado": pasado, "hipotesis": hipotetico}[cercana].append(tramo)
    if usa and (no_usa or pasado or dudoso):
        ctx.alertas.append("Datos contradictorios sobre uso de insulina.")
        return Evaluacion("insulina", "sin_info", "La nota dice a la vez que usa y que no usa insulina.",
                          ctx.citas(usa + no_usa + pasado + dudoso), conflicto=True)
    if usa:
        return Evaluacion("insulina", "cumple", "Usa insulina: excluye.", ctx.citas(usa), "usa insulina")
    if no_usa or pasado:
        motivo = "No usa insulina." if no_usa else "Uso de insulina suspendido o pasado: hoy no la usa."
        return Evaluacion("insulina", "no_cumple", motivo, ctx.citas(no_usa + pasado), "sin insulina")
    if dudoso:
        return Evaluacion("insulina", "sin_info", "Hay una negación junto a la insulina que no se puede interpretar con "
                          "seguridad: revisar antes de descartar.", ctx.citas(dudoso + hipotetico))
    if pregunta:
        return Evaluacion("insulina", "sin_info", "La insulina aparece en una pregunta: no queda claro si la usa.",
                          ctx.citas(pregunta + hipotetico), conflicto=True)
    if hipotetico:
        return Evaluacion("insulina", "sin_info", "Solo se plantea la insulina como posibilidad; no dice si la usa hoy.",
                          ctx.citas(hipotetico))
    if nombrada:
        return Evaluacion("insulina", "sin_info", "Nombra la insulina, pero no queda claro si la usa hoy.", ctx.citas(nombrada))
    return Evaluacion("insulina", "sin_info", "La nota no dice si usa insulina.")


# ======================================================================================= 7. otro estudio
_PARTICIPA = re.compile(r"\b(?:particip\w*|enrol\w*|reclutad[oa]|randomizad[oa]|aleatorizad[oa]|"
                        r"incluid[oa]\s+en|forma\s+parte\s+de|ingres[oó]\s+a[l]?)\b|"
                        r"\b(?:est[aá]\s+en|sali[oó]\s+de|egres[oó]\s+de|termin[oó]|finaliz[oó]|complet[oó])"
                        r"(?=\s+(?:un\s+|otro\s+|el\s+)?(?:(?:estudio|ensayo)\s+cl[ií]nico|protocolo\s+de\s+investigaci[oó]n))", re.I)
# «Ingresó para estudio de anemia»: aquí «estudio» son exámenes, no investigación.
_ESTUDIO_MEDICO = re.compile(r"\b(?:para|en|de|complet[oó])\s+(?:el\s+|su\s+|un\s+)?estudios?\s+(?:de|del|por|con)\s+(?!investigaci|cohorte|un\b|f[aá]rmaco|"
                             r"nuev|medicament)\w+", re.I)
_ESTUDIO = re.compile(r"\b(?:estudios?|ensayos?|protocolos?|investigaci[oó]n)\b", re.I)
_PRESENTE = re.compile(r"\b(?:particip(?:a|an|ando)|actualmente|en\s+curso|vigente|est[aá]\s+(?:enrolad|reclutad|incluid|en\b)\w*|"
                       r"enrolad[oa]|reclutad[oa]|randomizad[oa]|aleatorizad[oa]|forma\s+parte)\b", re.I)
_PASADO = re.compile(r"\b(?:particip(?:[oó]|aba|aron)|ha\s+participado|hab[ií]a\s+participado|termin[oó]|finaliz[oó]|"
                     r"concluy[oó]|egres[oó]|sali[oó]|complet[oó]|hasta|fue|estuvo|previo|anterior)\b", re.I)
_NEG_ESTUDIO = re.compile(r"\b(?:no|sin|niega|nunca|ning[uú]n)\b", re.I)
# «Sin ensayos clínicos actuales ni recientes»: la negación va directo sobre el estudio. Exige «clínico» o «de
# investigación», porque «sin estudios» a secas suele hablar de exámenes.
_SIN_ESTUDIO = re.compile(r"\b(?:sin|niega|no\s+(?:tiene|registra|refiere))\s+(?:participaci[oó]n\s+en\s+)?"
                          r"(?:otros?\s+|ning[uú]n\s+)?(?:(?:estudios?|ensayos?)\s+cl[ií]nicos?|"
                          r"(?:estudios?|protocolos?)\s+de\s+investigaci[oó]n)\b", re.I)
_INVITACION = re.compile(r"\b(?:invit\w*|ofrec\w*|interesad[oa]|evaluar[aá]?|candidat[oa]|derivar|prop(?:on|us)\w*|"
                         r"rechaz\w*|declin\w*|podr[ií]a|eventual)\b", re.I)


def evaluar_otro_estudio(ctx: Contexto) -> Evaluacion:
    e = ctx.estudio
    corte = restar_meses(e.fecha_referencia, e.otro_estudio_meses)
    actual_si, actual_no, pasados_dentro, pasados_fuera, pasados_dudosos, sin_fecha, pregunta = [], [], [], [], [], [], []
    for m in _PARTICIPA.finditer(ctx.t):
        a = ctx.ambito(m.start(), m.end())
        clausula = ctx.texto_de(a)
        oracion = ctx.texto_de(ctx.oracion(m.start()))
        menciona_estudio = _ESTUDIO.search(clausula) or (
            re.search(r"\b(?:uno|otro|otra|ese|este|el\s+mismo)\b", clausula, re.I) and _ESTUDIO.search(oracion))
        if not menciona_estudio or ctx.es_de_otra_persona(m.start(), m.end()):
            continue
        if re.match(r"(?:ingres|inclu)", m.group(), re.I) and _ESTUDIO_MEDICO.search(clausula):
            continue
        if re.search(rf"\b{re.escape(e.codigo)}\b", clausula) or _INVITACION.search(clausula):
            continue  # habla de este mismo estudio o de una invitación, no de participación en otro
        tramo = (m.start(), m.end())
        if ctx.es_pregunta(m.end()):
            pregunta.append(tramo)
            continue
        previo = ctx.t[a.inicio:m.start()]
        cercano = " ".join(_PSEUDO_NEGACION.sub(" ", previo).split()[-3:])
        if _NEG_ESTUDIO.search(cercano):
            actual_no.append(tramo)
            continue
        if negacion_sin_resolver(previo):
            sin_fecha.append(tramo)
            continue
        fecha = _primera_fecha(ctx.t[slice(*ctx.zona_despues(m.end()))], ctx.fecha_nota)
        es_pasado = _PASADO.search(clausula) and not re.search(r"\bactualmente\b", clausula, re.I)
        if not es_pasado and _PRESENTE.search(clausula):
            actual_si.append(tramo)
        elif fecha:
            iv = fecha[0]
            if iv.hasta < corte:
                pasados_fuera.append((tramo, iv))
            elif iv.desde >= corte:
                pasados_dentro.append((tramo, iv))
            else:
                pasados_dudosos.append((tramo, iv))
        else:
            sin_fecha.append(tramo)

    for m in _SIN_ESTUDIO.finditer(ctx.t):
        if not ctx.es_de_otra_persona(m.start(), m.end()) and (m.start(), m.end()) not in actual_no:
            actual_no.append((m.start(), m.end()))
    ventana = f"{e.otro_estudio_meses} meses (desde el {corte:%d-%m-%Y})"
    if actual_si:
        return Evaluacion("otro_estudio", "cumple", "Participa actualmente en otro estudio: excluye.",
                          ctx.citas(actual_si), "en otro estudio")
    if pasados_dentro:
        iv = pasados_dentro[0][1]
        return Evaluacion("otro_estudio", "cumple", f"Estudio terminado en {_texto_fecha(iv)}: dentro de los últimos {ventana}.",
                          ctx.citas([t for t, _ in pasados_dentro]), "estudio reciente")
    if pasados_dudosos:
        iv = pasados_dudosos[0][1]
        return Evaluacion("otro_estudio", "sin_info",
                          f"Estudio terminado en {_texto_fecha(iv)}: la fecha no alcanza para saber si cae en los últimos {ventana}.",
                          ctx.citas([t for t, _ in pasados_dudosos]))
    if sin_fecha:
        return Evaluacion("otro_estudio", "sin_info", "Participó en otro estudio, pero la nota no dice cuándo terminó.",
                          ctx.citas(sin_fecha))
    if pasados_fuera:
        iv = pasados_fuera[0][1]
        return Evaluacion("otro_estudio", "no_cumple", f"Estudio terminado en {_texto_fecha(iv)}: fuera de los últimos {ventana}.",
                          ctx.citas([t for t, _ in pasados_fuera] + actual_no))
    if actual_no:
        return Evaluacion("otro_estudio", "no_cumple", "No participa en otros estudios.", ctx.citas(actual_no))
    if pregunta:
        return Evaluacion("otro_estudio", "sin_info", "El otro estudio aparece en una pregunta: no queda claro si participa.",
                          ctx.citas(pregunta), conflicto=True)
    return Evaluacion("otro_estudio", "sin_info", "La nota no dice si participa en otros estudios.")


# ======================================================================================= orquestación
def evaluar_criterios(nota: Nota, san: NotaSanitizada, estudio: Estudio) -> tuple[dict[str, Evaluacion], list[str]]:
    ctx = Contexto(nota, san, estudio)
    edad = evaluar_edad(ctx)
    resultado = {
        "edad": edad,
        "diagnostico": evaluar_diagnostico(ctx),
        "hba1c": evaluar_hba1c(ctx),
        "embarazo": evaluar_embarazo(ctx, edad),
        "renal": evaluar_renal(ctx),
        "insulina": evaluar_insulina(ctx),
        "otro_estudio": evaluar_otro_estudio(ctx),
    }
    if resultado["diagnostico"].valor == "DM1" and resultado["insulina"].estado != "cumple":
        ctx.alertas.append("Diabetes tipo 1 sin insulina registrada: conviene revisar el diagnóstico o la lista de fármacos.")
    if ctx.fecha_nota > estudio.fecha_referencia:
        ctx.alertas.append("La nota tiene fecha posterior a la fecha de referencia del estudio.")
    return resultado, list(dict.fromkeys(ctx.alertas))
