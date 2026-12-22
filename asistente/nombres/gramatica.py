"""Capa 4 del motor de nombres: la función que cumple la palabra en la oración.

Reconoce lo que NO es una persona aunque la palabra sea desconocida, y al revés, a quien actúa aunque la palabra sea
común. Las dos primeras reglas solo destapan cuando ahí no cabe una persona:

1. «paciente» + adjetivo. «Paciente normotensa», «usuaria postrada»: tras un sustantivo de persona, una palabra en
   minúscula con terminación de adjetivo describe al paciente, no lo nombra.
2. Lo que se usa o se toma. Es un remedio (o un insumo) si es
   a) el objeto de un verbo de uso y la frase cierra ahí: «suspender X», «se inicia X», «toma X en la noche»;
   b) lo que da alergia: «alergia a X», «intolerante a X»;
   c) lo que hace efecto: «X le produce náuseas», «X le cae mal».
   Si después de X la frase sigue («inicia X la caminata»), X puede ser quien actúa: la regla no opina. Con «con»
   («se combina con X») cabe una persona o una cosa: solo resta un poco y la palabra queda en duda.
3. Quien actúa sobre el paciente: «X le recetó», «X ya lo vio», «que X lo ayude». Un sustantivo común en singular no puede
   ir ahí sin artículo, así que «pinto» o «pardo» son una persona. No cuenta si el verbo se dice de cosas («X le duele»)
   o si está en plural («dolores le impiden caminar»).

Además, una palabra que es en sí misma un verbo de uso («titula», «reinicia») o un infinitivo que abre la oración
(«Reagendar control») no es un nombre. Nunca destapa un nombre del diccionario. Los pesos están en reglas.json («gramatica»).
"""
from __future__ import annotations

import re

from .vocabulario import DESCONOCIDA, Vocabulario, normalizar


def _lista(texto: str) -> frozenset[str]:
    return frozenset(normalizar(p) for p in texto.split())


# Un verbo se reconoce por su raíz más una terminación («suspend» + «io», «ido», «er»), no por una lista de formas.
_TERMINACION = ("(?:o|a|as|an|e|es|en|io|ia|ian|aba|aban|ar|er|ir|ando|iendo|yendo|aron|ieron|ara|aran|era|eran|ira|iran|"
                "are|ere|ire|amos|emos|imos|aria|eria|iria|arle|erle|irle|arlo|arla|erlo|erla|irlo|irla|arse|erse|irse)")


def _verbos(raices: str) -> re.Pattern:
    return re.compile("^(?:" + "|".join(raices.split()) + ")" + _TERMINACION + "$")


TRATOS_CORTOS = _lista("sr sra srta dr dra don doña dña dª")
TRATOS = TRATOS_CORTOS | _lista("señor señora doctor doctora")
ADJETIVO = re.compile(r"(?:ad[oa]s?|id[oa]s?|[ie]ntes?|antes?|os[oa]s?|ic[oa]s?|iv[oa]s?|al(?:es)?|ar(?:es)?|ari[oa]s?|"
                      r"bles?|istas?|ens[oa]s?|es[oa]s?|patas?|para|il(?:es)?)$")

# En una nota sin mayúsculas no se cuentan las terminaciones que también son de apellido (Huaiquil, Paillal, Aguilar).
_ADJETIVO_CLARO = re.compile(r"(?:ad[oa]s?|id[oa]s?|[ie]ntes?|antes?|os[oa]s?|ic[oa]s?|iv[oa]s?|ari[oa]s?|bles?|istas?|"
                             r"ens[oa]s?)$")

_PERSONA = _lista("pacientes usuaria usuario persona mujer hombre varon adulto adulta")
_USO = _verbos("us tom inici suspend manten mantien mantuv recib agreg añad ajust titul reinici cambi reemplaz sustitu "
               "sustituy prescrib recet administr aplic inyect compr olvid toler consum ingier inger ingir aument reduc "
               "reduj continu segu sigu sig dej omit combin retir indic recomend recomiend solicit requier requir "
               "disminu disminuy sub baj necesit asoci abandon repon")
_INFINITIVO = re.compile("(?:ar|er|ir)(?:l[eoa]s?|se)?$")
_PLURAL = re.compile("(?:[ae]n|[ai]ban|ian|aron|ieron)$")
_PRONOMBRE_FINAL = re.compile("(?:l[eoa]s?|se)$")
_PREFIJOS = ("re", "des", "pre", "sobre", "auto", "anti", "inter")
# Con «se», estos verbos también los hace una persona: «se retira Rosa», «se mantiene Rosa en control».
_REFLEXIVO = _verbos("retir manten mantien mantuv dej sub baj segu sigu sig continu contin abandon olvid recib solicit")
# Sin «se», su objeto solo puede ser lo que el paciente usa.
_DEL_PACIENTE = _verbos("us tom consum ingier inger ingir inyect toler suspend inici")
_COSA_DE_REMEDIO = _lista("""
    dosis uso toma tomas receta recetas caja cajas comprimido comprimidos ampolla ampollas tableta tabletas suspensión
    inicio efecto efectos nivel niveles administración aplicación adherencia consumo ingesta titulación aumento ajuste
    reducción cambio cambios retiro frasco parche parches inhalador jarabe unidades gotas alergia alérgico alérgica
    intolerancia intolerante reacción rotación resistencia falta stock horario pauta esquema tratamiento terapia tto
    manejo monoterapia asociación combinación prescripción olvido olvidos omisión compra tratada tratado asociado
    asociada combinado cápsula cápsulas reinicio renovación refuerzo frecuencia vía interacción interacciones
    sobremedicación sobredosis abuso dependencia mantención mantenimiento reposición disponibilidad alergias alérgicos
    reacciones combinaciones tratamientos esquemas suspensiones titulaciones presentación concentración""")
_ADVERBIO = _lista("solo solamente también además bien mal ya aún todavía siempre nunca hoy ayer no más muy")
_CIERRE = _lista("""
    en por para desde hace hasta cada hoy ayer y o e pero porque ya sin con según a durante tras antes después cuando
    si solo como de del más diario diaria diariamente nuevamente actualmente definitivamente inmediatamente
    temporalmente permanentemente""")
_TIEMPO = _lista("mes semana día noche mañana tarde año lunes martes miércoles jueves viernes sábado domingo fin último "
                 "última próximo próxima pasado pasada mismo misma")
_ALERGIA = _lista("alergia alergias alérgico alérgica alérgicos intolerancia intolerante hipersensibilidad")
_MOLESTIA = _lista("""
    mareo mareos náusea náuseas sueño somnolencia dolor dolores vómito vómitos diarrea acidez alergia picazón tos hambre
    sed insomnio asco reflujo gases temblor temblores palpitaciones cefalea cansancio cólicos hinchazón estreñimiento
    constipación hipoglicemia hipoglicemias ronchas urticaria rash efecto efectos fatiga ansiedad sequedad""")
_CUANTO = _lista("mucha mucho muchas muchos algo de poca poco cierta cierto bastante tanta tanto más")
_ENTREMEDIO = _lista("ya no también tb tmb hoy ayer nunca siempre solo aún todavía después luego")
_A_QUIEN = _lista("le les lo me nos")
# «Lo mejor», «lo que»: ahí «lo» no es un pronombre. El resto son verbos que se dicen de un síntoma o de un remedio.
_NO_ACTUA = re.compile(r"(?:que|de|del|cual|mas|menos|mejor|peor|mismo|unico|ultimo|antes|posible|anterior|siguiente)$|"
                       r"(?:duel|dol|molest|impid|baj|sub|quit|calm|alivi|afect|falt|qued|sirv|sirvi|funcion|da|di|provoc|caus|"
                       r"produc|produj|hac|hiz|cuest|cost|cae|cay|pic|ard|pas|apriet|control|mejor|empeor|aument|disminu|dur|"
                       r"apareci|aparec|comenz|comienz|empez|empiez|inici|gust|sient|asient|correspond|toc)"
                       r"(?:o|a|e|io|ia|aba|ye|yo|en|an|n)?$")
_PROVOCA = _lista("da dio daba produce produjo causa causó provoca provocó")


def paciente_mas_adjetivo(toks: list, i: int, voc: Vocabulario, sin_caja: bool = False) -> bool:
    """Regla 1: «paciente normotensa». En una nota con mayúsculas, solo se pregunta por palabras en minúscula."""
    antes = toks[i - 1].norm if i else ""
    if antes in TRATOS or antes == "contacto" or not (voc.en("rol", antes) or antes in _PERSONA):
        return False
    if not (_ADJETIVO_CLARO if sin_caja else ADJETIVO).search(toks[i].norm):
        return False
    # Si detrás viene otra palabra desconocida puede ser nombre y apellido: «paciente olegario soto».
    sig = toks[i + 1] if i + 1 < len(toks) else None
    return sig is None or not sig.es_palabra or not (voc.nivel(sig.norm) == DESCONOCIDA or voc.es_nombre(sig.norm))


def lo_que_se_usa(toks: list, i: int, voc: Vocabulario) -> str | None:
    """Regla 2: motivo por el que la palabra i es algo que se usa o se toma; None si ahí cabría una persona."""
    def n(j: int) -> str:
        return toks[j].norm if 0 <= j < len(toks) else ""

    verbo = _saltar_atras(toks, i - 1)
    if verbo >= 0 and n(i - 1) not in ("con", "el", "la", "su", "de", "a") and not voc.es_nombre(n(verbo)) and _cierra(toks, i, voc):
        v, previo = n(verbo), n(verbo - 1)
        infinitivo = _USO.match(v) and _INFINITIVO.search(v) and not _REFLEXIVO.match(_PRONOMBRE_FINAL.sub("", v))
        pasiva = previo == "se" and _USO.match(v) and not _REFLEXIVO.match(v)
        if infinitivo or pasiva or _DEL_PACIENTE.match(v) and previo not in ("que", "le", "les"):
            return "Objeto de un verbo de uso, y la frase cierra ahí"
    if n(i - 1) == "a" and n(_saltar_atras(toks, i - 2)) in _ALERGIA:
        return "Lo que da alergia o intolerancia"

    # Lo que sigue: «X no le produce mucha náusea», «X le hace efecto», «X le cae mal».
    j = i + 1 + (n(i + 1) in ("no", "ya", "tambien"))
    con_pronombre = n(j) in ("le", "les", "me")
    j += con_pronombre
    k = j + 1
    while n(k) in _CUANTO:
        k += 1
    if (n(j) in _PROVOCA and n(k) in _MOLESTIA or n(j) in ("hace", "hizo", "hacia") and n(k) == "efecto"
            or con_pronombre and n(j) in ("cae", "cayo") and n(k) in ("mal", "pesado")):
        return "Lo que sigue solo se dice de un remedio"
    return None


def actua_sobre_el_paciente(toks: list, i: int) -> bool:
    """Regla 3: «pinto ya le saco sangre», «se pide que pardo lo ayude»."""
    j = i + 1
    while j < len(toks) and j <= i + 2 and toks[j].norm in _ENTREMEDIO:
        j += 1
    if j + 1 >= len(toks) or toks[j].norm not in _A_QUIEN or not toks[j + 1].es_palabra:
        return False
    verbo = toks[j + 1].norm
    return len(verbo) > 2 and not verbo.endswith("n") and not _NO_ACTUA.match(verbo)


def es_verbo_de_uso(norm: str) -> bool:
    """«Titula», «omite», «reinicia»: verbos de uso que no están en el vocabulario."""
    return bool(_USO.match(norm))


def es_verbo_en_plural(norm: str, voc: Vocabulario) -> bool:
    """«Revisan», «acudieron»: lo que hacen dos o más personas no es un apellido. Tiene que ser de un verbo conocido."""
    m = _PLURAL.search(norm)
    return bool(m) and m.start() > 2 and any(voc.nivel(norm[:m.start()] + f) != DESCONOCIDA for f in ("ar", "er", "ir"))


def es_infinitivo(norm: str, voc: Vocabulario) -> bool:
    """«Reagendar control», «Rehidratar»: un infinitivo que abre la oración es una indicación. Tiene que ser de un verbo
    conocido («hidratado», «agenda»), porque muchos nombres terminan igual: «Leidimar», «Wilmer», «Yamir»."""
    if len(norm) <= 5 or not _INFINITIVO.search(norm):
        return False
    return any(voc.nivel(x) != DESCONOCIDA and not voc.es_nombre(x)
               for x in (norm, *(norm[len(p):] for p in _PREFIJOS if norm.startswith(p) and len(norm) - len(p) > 5)))


def con_ambiguo(toks: list, i: int) -> bool:
    """«Se combina con X», «tratamiento con X»: puede ser un remedio o una persona."""
    if not i or toks[i - 1].norm != "con":
        return False
    j = _saltar_atras(toks, i - 2)
    return j >= 0 and bool(_USO.match(toks[j].norm) or toks[j].norm in _COSA_DE_REMEDIO)


def _saltar_atras(toks: list, j: int) -> int:
    """Retrocede sobre hasta dos adverbios o adjetivos: «alergia conocida a», «suspender definitivamente»."""
    for _ in range(2):
        if j < 0 or not toks[j].es_palabra or toks[j].norm in _COSA_DE_REMEDIO or _USO.match(toks[j].norm):
            break
        n = toks[j].norm
        if not (n in _ADVERBIO or n.endswith("mente") or not toks[j].capital and ADJETIVO.search(n)):
            break
        j -= 1
    return j


def _cierra(toks: list, i: int, voc: Vocabulario) -> bool:
    """Después de la palabra i la frase termina o pasa a un complemento: no viene lo que «X» estaría haciendo."""
    if i + 1 >= len(toks) or not toks[i + 1].es_palabra:
        return True
    d1, d2 = toks[i + 1].norm, toks[i + 2].norm if i + 2 < len(toks) else ""
    if d1 in _CIERRE:
        return not (d1 == "como" or d1 == "a" and d2 in ("cargo", "su", "la", "el"))
    return voc.en("determinante", d1) and d2 in _TIEMPO
