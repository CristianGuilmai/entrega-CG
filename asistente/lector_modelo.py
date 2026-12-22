"""Del JSON del modelo a evaluaciones verificadas: el modelo lee, el código comprueba y calcula (R2, R3).

Una lectura del modelo se usa solo si pasa tres pruebas:
1. La cita aparece en la nota. Para ubicarla se toleran diferencias de espacios, mayúsculas y tildes, pero lo que
   se muestra es siempre el texto literal de la nota, tomado por posición. Si toca un dato personal oculto, se
   descarta.
2. La cita habla del tema: una cita de insulina nombra la insulina, un análogo o una bomba; una de HbA1c nombra la
   HbA1c; una de otro estudio nombra un estudio o ensayo; etc.
3. El número o la fecha que informa el modelo está dentro de la cita.
Los umbrales (edad 40–75, HbA1c 7,5–10,0 %, VFG < 30, diagnóstico ≥ 1 año, otro estudio en 6 meses) los aplica el
código con config/EST-01.json, igual que en el lector de reglas: el modelo nunca los ve.
"""
from __future__ import annotations

import re
import unicodedata
from decimal import Decimal

from .configuracion import Estudio
from .datos import Nota
from .extractor import (CRITERIOS, Cita, Contexto, Evaluacion, _primera_fecha, _texto_fecha, posible, sexo_de_la_nota,
                        un_decimal)
from .llm import LecturaModelo
from .privacidad import NotaSanitizada
from .texto import anios_cumplidos, decimal_es, fecha_de_la_nota, formato_es, lecturas, restar_meses

MAX_CITA = 300
MIN_CITA = 4

# Prueba 2: de qué tiene que hablar la cita de cada tema (vocabulario amplio, no reglas de decisión).
_TEMA = {
    "edad": re.compile(r"a[ñn]os|\bedad\b|\ba\.", re.I),
    "diagnostico": re.compile(r"diab[eé]t|\bDM|\bDBT|\bE1[01]\b", re.I),
    "hba1c": re.compile(r"a1c|gl[iu]cosilad|glicohemoglobina", re.I),
    "embarazo": re.compile(r"embaraz|gesta|gr[aá]vid|encinta|\bb?hcg\b|beta|menopaus|histerectom", re.I),
    "renal": re.compile(r"\b(?:VFG|TFG|eGFR|FGe|ERC|IRC|CKD|MDRD|ClCr)|filtra|renal|ri[ñn][oó]n|di[aá]lisis|dializ|creatinin|"
                        r"aclaramiento|clearance|trasplant", re.I),
    "insulina": re.compile(r"insul[ií]n|glargina|detemir|degludec|lispro|aspart|glulisina|\bNPH\b|lantus|toujeo|levemir|"
                           r"tresiba|novorapid|novomix|humalog|apidra|humulin|insulatard|ryzodeg|xultophy|soliqua|"
                           r"basaglar|semglee|fiasp|lyumjev|bomba", re.I),
    "otro_estudio": re.compile(r"estudio|ensayo|protocolo|investigaci|trial", re.I),
}

_UNIFICAR = str.maketrans({"«": '"', "»": '"', "“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-",
                           "\u00a0": " "})


class _Rechazo(Exception):
    """La lectura del modelo no pasa la verificación: no se usa."""


# ======================================================================================= ubicar la cita
def _plano(texto: str) -> str:
    base = unicodedata.normalize("NFD", texto)
    base = "".join(c for c in base if unicodedata.category(c) != "Mn").lower().translate(_UNIFICAR)
    return re.sub(r"\s+", " ", base).strip()


def _normalizar_con_mapa(texto: str) -> tuple[str, list[int]]:
    """Texto plano (minúsculas, sin tildes, espacios colapsados) y la posición original de cada carácter."""
    salida, mapa, previo_espacio = [], [], False
    for i, ch in enumerate(texto):
        base = unicodedata.normalize("NFD", ch)
        base = "".join(c for c in base if unicodedata.category(c) != "Mn").lower().translate(_UNIFICAR)
        for c in base:
            if c.isspace():
                if previo_espacio:
                    continue
                c, previo_espacio = " ", True
            else:
                previo_espacio = False
            salida.append(c)
            mapa.append(i)
    return "".join(salida), mapa


def localizar(cita: str, san: NotaSanitizada) -> tuple[int, int] | None:
    """Posición [inicio, fin) de la cita en el texto sanitizado, o None si no aparece."""
    limpia = cita.strip().strip('"«»“”').strip()
    limpia = re.sub(r"(?:\.\.\.|…)+$", "", limpia).strip()
    for candidata in (limpia, limpia.rstrip(".;, ")):
        if candidata:
            i = san.texto.find(candidata)
            if i >= 0:
                return i, i + len(candidata)
    objetivo = _plano(limpia.rstrip(".;, "))
    if not objetivo:
        return None
    plano, mapa = _normalizar_con_mapa(san.texto)
    j = plano.find(objetivo)
    if j < 0:
        return None
    return mapa[j], mapa[j + len(objetivo) - 1] + 1


def _contiene(texto: str, fragmento: str) -> bool:
    return _plano(fragmento).strip(" .,;") in _plano(texto)


# ======================================================================================= números
_UNIDADES = {"cero": 0, "un": 1, "uno": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6,
             "siete": 7, "ocho": 8, "nueve": 9}
_ESPECIALES = {"diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15, "dieciseis": 16,
               "diecisiete": 17, "dieciocho": 18, "diecinueve": 19, "veinte": 20, "veintiun": 21, "veintiuno": 21,
               "veintiuna": 21, "veintidos": 22, "veintitres": 23, "veinticuatro": 24, "veinticinco": 25,
               "veintiseis": 26, "veintisiete": 27, "veintiocho": 28, "veintinueve": 29}
_DECENAS = {"treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90}


def numeros_en_palabras(texto: str) -> list[int]:
    """Números de 0 a 199 escritos con palabras ("veinticinco", "setenta y dos", "ciento diez")."""
    p = re.findall(r"[a-zñ]+", _plano(texto))
    salida, i = [], 0
    while i < len(p):
        total, j = 0, i
        if p[j] == "cien":
            salida.append(100)
            i += 1
            continue
        if p[j] == "ciento":
            total, j = 100, j + 1
        if j < len(p) and p[j] in _DECENAS:
            total += _DECENAS[p[j]]
            j += 1
            if j + 1 < len(p) and p[j] == "y" and _UNIDADES.get(p[j + 1], 0) > 0:
                total += _UNIDADES[p[j + 1]]
                j += 2
        elif j < len(p) and p[j] in _ESPECIALES:
            total += _ESPECIALES[p[j]]
            j += 1
        elif j < len(p) and p[j] in _UNIDADES:
            total += _UNIDADES[p[j]]
            j += 1
        if j > i:
            salida.append(total)
            i = j
        else:
            i += 1
    return salida


def _contiene_numero(texto: str, n: Decimal) -> bool:
    if any(decimal_es(m.group()) == n for m in re.finditer(r"\d+(?:[.,]\d+)?", texto)):
        return True
    return n == n.to_integral_value() and int(n) in numeros_en_palabras(texto)


def _numero_de(valor: str) -> tuple[Decimal, str] | None:
    """Primer número de un valor ('8,4 %', '< 7,0', 'veinticinco') → (número, cómo se muestra)."""
    m = re.search(r"\d+(?:[.,]\d+)?", valor)
    if m:
        v = decimal_es(m.group())
        return (v, m.group().replace(".", ",")) if v is not None else None
    palabras = numeros_en_palabras(valor)
    return (Decimal(palabras[0]), str(palabras[0])) if palabras else None


_COMPARADOR = r"(?P<c><|>|≤|≥|menor\s+(?:a|de|que)|mayor\s+(?:a|de|que)|inferior\s+a|superior\s+a)"


def _comparador(valor: str, cita: str, literal: str) -> str | None:
    """'<' o '>' si el valor viene como rango ("< 30", "mayor de 60"), en el valor o justo antes en la cita."""
    m = re.search(_COMPARADOR, valor, re.I)
    if not m:
        variantes = "|".join(re.escape(x) for x in {literal, literal.replace(",", ".")})
        m = re.search(rf"{_COMPARADOR}\s*(?:{variantes})", cita, re.I)
    if not m:
        return None
    return "<" if m["c"].lower().startswith(("<", "≤", "menor", "inferior")) else ">"


# ======================================================================================= verificador
class _Verificador:
    def __init__(self, nota: Nota, san: NotaSanitizada, estudio: Estudio):
        self.nota, self.san, self.estudio = nota, san, estudio
        self.fecha_nota = fecha_de_la_nota(san.texto) or estudio.fecha_referencia
        # Mismo contraste que las reglas: si el código N°231 y el texto se contradicen, el sexo queda sin dato y el
        # atajo «hombre → embarazo no aplica» no se usa.
        self.sexo, _ = sexo_de_la_nota(Contexto(nota, san, estudio))

    def cita(self, criterio: str, texto: str) -> Cita:
        texto = (texto or "").strip()
        if not texto:
            raise _Rechazo("no trae cita")
        if len(texto) > MAX_CITA:
            raise _Rechazo("la cita es demasiado larga")
        tramo = localizar(texto, self.san)
        if tramo is None:
            raise _Rechazo("la cita no aparece en la nota")
        original = self.san.a_original(*tramo)
        if original is None:
            raise _Rechazo("la cita toca un dato personal oculto")
        i, f = original
        literal = self.nota.texto[i:f]
        if len(literal.strip()) < MIN_CITA:
            raise _Rechazo("la cita es demasiado corta")
        if not _TEMA[criterio].search(literal):
            raise _Rechazo("la cita no habla del tema")
        return Cita(literal, i, f)


    def numero_entero(self, cita: Cita, literal: str) -> None:
        """El número que informa el modelo no puede ser un pedazo de otro: en «7 ,8 %», «7» no es el valor."""
        for m in re.finditer(rf"(?<![\d.,]){re.escape(literal)}(?!\d)", self.nota.texto[cita.inicio:cita.fin]):
            if len(lecturas(self.nota.texto, cita.inicio + m.start(), cita.inicio + m.end())[0]) > 1:
                raise _Rechazo(f"el número {literal} parece partido en la nota")


def _sin(criterio: str, motivo: str, citas: tuple[Cita, ...] = (), valor: str | None = None,
         cie10: str | None = None) -> Evaluacion:
    return Evaluacion(criterio, "sin_info", motivo, citas, valor, cie10)


# ======================================================================================= criterios
def _edad(v: _Verificador, r: dict) -> Evaluacion:
    anios = r["anios"].strip()
    if not anios:
        return _sin("edad", "El modelo no encuentra la edad.")
    if not anios.isdigit():
        raise _Rechazo(f"la edad «{anios}» no es un número")
    cita = v.cita("edad", r["cita"])
    n = int(anios)
    if not _contiene_numero(cita.texto, Decimal(n)):
        raise _Rechazo(f"la edad {n} no está en la cita")
    if not posible("edad", n):
        raise _Rechazo(f"la edad {n} no es posible")
    v.numero_entero(cita, anios)
    e, valor = v.estudio, f"{n} años"
    if e.edad_min <= n <= e.edad_max:
        return Evaluacion("edad", "cumple", f"{valor}: dentro de {e.edad_min}–{e.edad_max}.", (cita,), valor)
    return Evaluacion("edad", "no_cumple", f"{valor}: fuera de {e.edad_min}–{e.edad_max}.", (cita,), valor)


def _diagnostico(v: _Verificador, r: dict) -> Evaluacion:
    tipo, e = r["tipo"], v.estudio
    if tipo == "no_menciona":
        return _sin("diagnostico", "El modelo no encuentra el diagnóstico de diabetes.")
    cita = v.cita("diagnostico", r["cita"])
    if tipo == "tipo_1":
        return Evaluacion("diagnostico", "no_cumple", "Diabetes tipo 1 (CIE-10 E10): el estudio busca tipo 2.",
                          (cita,), "DM1", e.cie10_dm1)
    if tipo == "niega":
        return Evaluacion("diagnostico", "no_cumple", "La nota niega diabetes tipo 2.", (cita,))
    if tipo != "tipo_2":
        motivo = {"ambos": "La nota menciona diabetes tipo 1 y tipo 2: hay que aclarar el tipo.",
                  "sospecha": "Diabetes tipo 2 solo como sospecha o pendiente de confirmar.",
                  "sin_tipo": "Menciona diabetes sin indicar el tipo."}[tipo]
        return _sin("diagnostico", motivo, (cita,))
    fecha = r["fecha"].strip()
    if not fecha:
        return _sin("diagnostico", "DM2 sin fecha de diagnóstico: no se puede saber si tiene ≥1 año.", (cita,),
                    "DM2", e.cie10_dm2)
    if not _contiene(cita.texto, fecha):
        raise _Rechazo(f"la fecha «{fecha}» no está en la cita")
    hallado = _primera_fecha(fecha, v.fecha_nota)
    if hallado is None:
        return _sin("diagnostico", f"No se pudo interpretar la fecha del diagnóstico («{fecha}»).", (cita,),
                    "DM2", e.cie10_dm2)
    iv, ref = hallado[0], e.fecha_referencia
    if iv.desde > ref:
        return _sin("diagnostico", "Fecha de diagnóstico posterior a la fecha de referencia.", (cita,), "DM2", e.cie10_dm2)
    peor = anios_cumplidos(iv.hasta, ref) >= e.diagnostico_min_anios
    mejor = anios_cumplidos(iv.desde, ref) >= e.diagnostico_min_anios
    estado = "cumple" if peor else ("no_cumple" if not mejor else "sin_info")
    detalle = _texto_fecha(iv)
    motivo = {"cumple": f"DM2 (CIE-10 {e.cie10_dm2}) diagnosticada {detalle}: ≥1 año al {ref:%d-%m-%Y}.",
              "no_cumple": f"DM2 diagnosticada {detalle}: menos de 1 año al {ref:%d-%m-%Y}.",
              "sin_info": "La fecha del diagnóstico es imprecisa y queda justo en el límite de 1 año."}[estado]
    return Evaluacion("diagnostico", estado, motivo, (cita,), f"DM2 desde {detalle}", e.cie10_dm2)


def _hba1c(v: _Verificador, r: dict) -> Evaluacion:
    valor, e = r["valor"].strip(), v.estudio
    if not valor:
        return _sin("hba1c", "El modelo no encuentra un valor actual de HbA1c.")
    cita = v.cita("hba1c", r["cita"])
    hallado = _numero_de(valor)
    if hallado is None:
        raise _Rechazo(f"«{valor}» no es un número")
    numero, literal = hallado
    if not _contiene_numero(cita.texto, numero):
        raise _Rechazo(f"el valor {literal} no está en la cita")
    v.numero_entero(cita, literal)
    variantes = "|".join(re.escape(x) for x in {literal, literal.replace(",", ".")})
    en_porcentaje = re.search(rf"(?:{variantes})\s*%", cita.texto)
    if not en_porcentaje and ("mmol" in valor.lower() or re.search(rf"(?:{variantes})\s*mmol", cita.texto, re.I)):
        numero = (numero / Decimal("10.929") + Decimal("2.15")).quantize(Decimal("0.1"))
        literal = f"≈{formato_es(numero)}"
    elif not posible("hba1c", numero):
        raise _Rechazo(f"HbA1c {literal} no se puede leer como porcentaje")
    cmp = _comparador(valor, cita.texto, literal)
    if cmp == "<":
        estado = "no_cumple" if numero <= e.hba1c_min else "sin_info"
    elif cmp == ">":
        estado = "no_cumple" if numero >= e.hba1c_max else "sin_info"
    else:
        estado = "cumple" if e.hba1c_min <= numero <= e.hba1c_max else "no_cumple"
    texto_valor = f"{cmp or ''}{literal} %"
    rango = f"{un_decimal(e.hba1c_min)}–{un_decimal(e.hba1c_max)} %"
    motivo = {"cumple": f"HbA1c {texto_valor}: dentro de {rango}.", "no_cumple": f"HbA1c {texto_valor}: fuera de {rango}.",
              "sin_info": f"HbA1c informada solo como rango ({texto_valor})."}[estado]
    return Evaluacion("hba1c", estado, motivo, (cita,), f"HbA1c {texto_valor}")


def _embarazo(v: _Verificador, r: dict, edad: Evaluacion) -> Evaluacion:
    e = v.estudio
    if v.sexo == "hombre" and e.embarazo_no_aplica_si_hombre:
        return Evaluacion("embarazo", "no_aplica",
                          f"Hombre (código N°231 {v.nota.sexo_biologico_codigo}): el criterio no aplica.")
    n_edad = int(edad.valor.split()[0]) if edad.estado in ("cumple", "no_cumple") and edad.valor else None
    if n_edad is not None and n_edad > e.embarazo_no_aplica_sobre_edad:
        return Evaluacion("embarazo", "no_aplica",
                          f"{n_edad} años (más de {e.embarazo_no_aplica_sobre_edad}): el criterio no aplica.", edad.citas)
    estado = r["estado"]
    if estado == "no_menciona":
        return _sin("embarazo", "El modelo no encuentra datos de embarazo.")
    cita = v.cita("embarazo", r["cita"])
    if estado == "embarazada":
        return Evaluacion("embarazo", "cumple", "Embarazo en curso: excluye.", (cita,), "embarazo")
    if estado == "no_embarazada":
        return Evaluacion("embarazo", "no_cumple", "Embarazo descartado en la nota.", (cita,))
    return _sin("embarazo", "Embarazo posible o pendiente de confirmar.", (cita,))


def _renal(v: _Verificador, r: dict) -> Evaluacion:
    dato, e = r["dato"], v.estudio
    limite = e.vfg_grave_menor_a
    if dato == "no_menciona":
        return _sin("renal", "El modelo no encuentra datos de función renal.")
    cita = v.cita("renal", r["cita"])
    if dato == "solo_creatinina":
        return _sin("renal", "Hay creatinina pero no VFG: no se puede afirmar ni descartar VFG < 30.", (cita,))
    if dato == "normal":
        return Evaluacion("renal", "no_cumple", "Función renal normal: sin insuficiencia renal grave.", (cita,),
                          "función renal normal")
    if dato == "dialisis_o_trasplante":
        if not re.search(r"di[aá]lisis|dializ|trasplant|injerto|terminal|reemplazo\s+renal|sustituti|\bHD\b", cita.texto, re.I):
            raise _Rechazo("la cita no menciona diálisis, trasplante ni falla terminal")
        return Evaluacion("renal", "cumple", "Diálisis, trasplante o falla renal terminal: excluye.", (cita,),
                          "falla renal grave")
    valor = r["valor"].strip()
    if dato == "erc_etapa":
        m = re.search(r"\b(5|4|3a|3b|3|2|1|V|IV|III|II|I)\b", valor, re.I)
        if not m:
            raise _Rechazo(f"la etapa «{valor}» no se entiende")
        if not re.search(rf"\b{re.escape(m.group(1))}\b", cita.texto, re.I):
            raise _Rechazo(f"la etapa {m.group(1)} no está en la cita")
        etapa = m.group(1).upper()
        grave = etapa in ("4", "5", "IV", "V")
        return Evaluacion("renal", "cumple" if grave else "no_cumple",
                          f"ERC etapa {etapa}: {'insuficiencia renal grave, excluye' if grave else 'sin insuficiencia renal grave'}.",
                          (cita,), f"ERC etapa {etapa}")
    hallado = _numero_de(valor)
    if hallado is None:
        raise _Rechazo(f"la VFG «{valor}» no es un número")
    numero, literal = hallado
    if not _contiene_numero(cita.texto, numero):
        raise _Rechazo(f"la VFG {literal} no está en la cita")
    if not posible("vfg", numero):
        raise _Rechazo(f"la VFG {literal} no es posible")
    v.numero_entero(cita, literal)
    cmp = _comparador(valor, cita.texto, literal)
    if cmp == "<":
        estado = "cumple" if numero <= limite else "sin_info"
    elif cmp == ">":
        estado = "no_cumple" if numero >= limite else "sin_info"
    else:
        estado = "cumple" if numero < limite else "no_cumple"
    valor_txt = f"VFG {cmp + ' ' if cmp else ''}{literal}"
    motivo = {"cumple": f"{valor_txt}: insuficiencia renal grave (VFG < {formato_es(limite)}), excluye.",
              "no_cumple": f"{valor_txt}: sin insuficiencia renal grave.",
              "sin_info": f"{valor_txt}: el dato no permite saber si la VFG es menor que {formato_es(limite)}."}[estado]
    return Evaluacion("renal", estado, motivo, (cita,), valor_txt)


def _insulina(v: _Verificador, r: dict) -> Evaluacion:
    estado = r["estado"]
    if estado == "no_menciona":
        return _sin("insulina", "El modelo no encuentra datos sobre insulina.")
    cita = v.cita("insulina", r["cita"])
    if estado == "usa":
        return Evaluacion("insulina", "cumple", "Usa insulina: excluye.", (cita,), "usa insulina")
    if estado == "no_usa":
        return Evaluacion("insulina", "no_cumple", "No usa insulina.", (cita,), "sin insulina")
    if estado == "suspendida":
        return Evaluacion("insulina", "no_cumple", "Uso de insulina suspendido o pasado: hoy no la usa.", (cita,),
                          "sin insulina")
    return _sin("insulina", "Solo se plantea la insulina como posibilidad; no dice si la usa hoy.", (cita,))


def _otro_estudio(v: _Verificador, r: dict) -> Evaluacion:
    estado, e = r["estado"], v.estudio
    corte = restar_meses(e.fecha_referencia, e.otro_estudio_meses)
    ventana = f"{e.otro_estudio_meses} meses (desde el {corte:%d-%m-%Y})"
    if estado == "no_menciona":
        return _sin("otro_estudio", "El modelo no encuentra datos sobre otros estudios.")
    cita = v.cita("otro_estudio", r["cita"])
    if re.search(rf"\b{re.escape(e.codigo)}\b", cita.texto):
        raise _Rechazo(f"la cita habla de {e.codigo}, no de otro estudio")
    if estado == "participa_actualmente":
        return Evaluacion("otro_estudio", "cumple", "Participa actualmente en otro estudio: excluye.", (cita,),
                          "en otro estudio")
    if estado == "no_participa":
        return Evaluacion("otro_estudio", "no_cumple", "No participa en otros estudios.", (cita,))
    fecha = r["fecha_termino"].strip()
    if not fecha:
        return _sin("otro_estudio", "Participó en otro estudio, pero la nota no dice cuándo terminó.", (cita,))
    if not _contiene(cita.texto, fecha):
        raise _Rechazo(f"la fecha «{fecha}» no está en la cita")
    hallado = _primera_fecha(fecha, v.fecha_nota)
    if hallado is None:
        return _sin("otro_estudio", f"No se pudo interpretar cuándo terminó el estudio («{fecha}»).", (cita,))
    iv = hallado[0]
    if iv.hasta < corte:
        return Evaluacion("otro_estudio", "no_cumple",
                          f"Estudio terminado en {_texto_fecha(iv)}: fuera de los últimos {ventana}.", (cita,))
    if iv.desde >= corte:
        return Evaluacion("otro_estudio", "cumple",
                          f"Estudio terminado en {_texto_fecha(iv)}: dentro de los últimos {ventana}.", (cita,),
                          "estudio reciente")
    return _sin("otro_estudio",
                f"Estudio terminado en {_texto_fecha(iv)}: la fecha no alcanza para saber si cae en los últimos {ventana}.",
                (cita,))


_LECTORES = {"edad": _edad, "diagnostico": _diagnostico, "hba1c": _hba1c, "renal": _renal, "insulina": _insulina,
             "otro_estudio": _otro_estudio}


def interpretar(lectura: LecturaModelo, nota: Nota, san: NotaSanitizada,
                estudio: Estudio) -> tuple[dict[str, Evaluacion], list[str]]:
    """Evaluaciones del lector B (ya verificadas) y la lista de lecturas que se descartaron, con su motivo."""
    if lectura.respuesta is None:
        motivo = f"El modelo no entregó una lectura válida ({lectura.error})."
        return {c: _sin(c, motivo) for c in CRITERIOS}, [f"respuesta completa: {lectura.error}"]
    v = _Verificador(nota, san, estudio)
    salida: dict[str, Evaluacion] = {}
    rechazos: list[str] = []

    def seguro(criterio: str, funcion) -> Evaluacion:
        try:
            return funcion()
        except _Rechazo as error:
            rechazos.append(f"{criterio}: {error}")
            return _sin(criterio, f"La lectura del modelo no se pudo verificar ({error}); no se usa.")

    for c, funcion in _LECTORES.items():
        salida[c] = seguro(c, lambda f=funcion, c=c: f(v, lectura.respuesta[c]))
    salida["embarazo"] = seguro("embarazo", lambda: _embarazo(v, lectura.respuesta["embarazo"], salida["edad"]))
    return {c: salida[c] for c in CRITERIOS}, rechazos
