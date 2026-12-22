"""Escudo de privacidad (R6 / CA3).

Detecta datos personales y los reemplaza por marcadores ([NOMBRE], [TELEFONO], ...) ANTES de que
cualquier otra parte del asistente lea la nota. De cada dato solo se conserva el tipo y la
posición en la nota original; el valor nunca se guarda ni se exporta.

Capas (todas locales y deterministas):
1. Patrones: correo, RUT/RUN (con o sin puntos; NO se exige dígito verificador válido, porque el
   enunciado dice que los RUT inventados lo tienen inválido), teléfonos chilenos, fecha de
   nacimiento y dirección.
2. Nombres después de un disparador ("Datos de contacto:", "Sra.", "hija", "Dr.", ...).
3. Nombres y apellidos frecuentes en Chile escritos con mayúscula inicial (lista local). Después de «San» o «Santa»
   no se usa: «San Felipe» es un lugar, y si fuera un apellido lo ve la capa 4.
4. Motor de nombres (asistente/nombres/): nombres que ninguna lista conoce o que no traen disparador
   ("Yusneidy trae los exámenes"). Solo agrega: nunca destapa lo que vieron las capas 1 a 3.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from .nombres import sellar
from .texto import PATRON_MES

TIPOS = ("CORREO", "RUT", "TELEFONO", "FECHA_NACIMIENTO", "DIRECCION", "NOMBRE")


@dataclass(frozen=True)
class SpanPII:
    tipo: str
    inicio: int  # posición en la nota ORIGINAL
    fin: int
    # Quién lo vio («patrón», «disparador», «lista», «motor») y por qué: [(motivo, puntos)]. Son textos fijos que nunca
    # citan la nota. No cuentan al comparar: dos detecciones del mismo tramo son iguales.
    capa: str = field(default="patrón", compare=False)
    por_que: tuple[tuple[str, int], ...] = field(default=(), compare=False)


@dataclass
class NotaSanitizada:
    texto: str                      # texto con marcadores; es lo único que procesa el asistente
    spans: list[SpanPII]            # dónde había datos personales (sin el valor)
    _tramos: list[tuple[int, int, int]] = field(repr=False)  # (inicio_san, fin_san, inicio_original)

    def a_original(self, inicio: int, fin: int) -> tuple[int, int] | None:
        """Traduce un tramo del texto sanitizado a la nota original.

        Devuelve None si el tramo toca un marcador de dato personal: esa cita no puede ser
        literal sin exponer el dato, así que no se cita."""
        for s, e, o in self._tramos:
            if s <= inicio and fin <= e:
                return o + inicio - s, o + fin - s
        return None


def _normalizar(palabra: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", palabra.lower()) if unicodedata.category(c) != "Mn")


_NOMBRES_PILA = {_normalizar(n) for n in """
Agustina Alejandra Alicia Amanda Ana Andrea Ángela Antonella Antonia Bárbara Beatriz Camila Carla Carmen
Carolina Catalina Cecilia Claudia Constanza Cristina Daniela Elena Elizabeth Emilia Fernanda Florencia
Francisca Gabriela Graciela Inés Isabel Isidora Javiera Josefa Josefina Juana Julia Karen Karina Laura
Lorena Lucía Magdalena Marcela Margarita María Mariana Marta Martina Matilde Mónica Natalia Nicole Olga
Pamela Patricia Paula Paulina Raquel Sandra Sara Silvia Sofía Susana Teresa Valentina Valeria Verónica
Viviana Ximena Yolanda Agustín Alberto Alejandro Alexis Alfredo Álvaro Andrés Antonio Arturo Bastián
Benjamín Carlos Cristián Cristian Daniel David Diego Eduardo Emilio Enrique Esteban Felipe Fernando
Francisco Gabriel Gonzalo Guillermo Gustavo Héctor Hernán Hugo Ignacio Iván Jaime Javier Joaquín Jorge
José Juan Julio Leonardo Luis Manuel Marcelo Marcos Mario Martín Matías Mauricio Maximiliano Miguel
Nicolás Óscar Pablo Patricio Pedro Rafael Ramón Raúl Ricardo Roberto Rodrigo Rubén Samuel Sebastián
Sergio Tomás Vicente Víctor
""".split()}

_APELLIDOS = {_normalizar(n) for n in """
González Muñoz Rojas Díaz Pérez Soto Contreras Silva Martínez Sepúlveda Morales Rodríguez López Araya
Fuentes Hernández Torres Espinoza Flores Castillo Valenzuela Ramírez Reyes Gutiérrez Castro Vargas
Álvarez Vásquez Tapia Fernández Sánchez Carrasco Gómez Cortés Herrera Núñez Jara Vergara Rivera Figueroa
Riquelme García Miranda Bravo Vera Molina Vega Campos Sandoval Orellana Zúñiga Olivares Alarcón Gallardo
Ortiz Garrido Salazar Guzmán Henríquez Saavedra Navarro Aguilera Parra Romero Aravena Pizarro Godoy Peña
Cáceres Leiva Escobar Yáñez Valdés Vidal Salinas Cárdenas Jiménez Ruiz Lagos Maldonado Bustos Medina Pino
Palma Moreno Sanhueza Carvajal Navarrete Sáez Alvarado Donoso Poblete Bustamante Toro Ortega Venegas
Guerrero Paredes Farías Mella Ulloa Ibáñez Acuña Lara Gajardo Rubio Cisternas Quezada Arias Mora Inostroza
""".split()}

# Palabras con mayúscula que pueden seguir a un disparador pero no son nombres.
_NO_NOMBRES = {_normalizar(n) for n in """
Hombre Mujer Paciente Diabetes Control Sin No Test Cursa Participa Participó Se Peso Presión Pies Examen
Exámenes Función Medicamentos Antecedentes Datos Hipertensión Insulina Metformina Refiere Acude Consulta
Diabético Diabética Con De Del En El La Los Las Un Una Y Por Para Su Sus Tipo Estudio Ensayo
Urgencia Urgencias Servicio Unidad Policlínico Cesfam Sapu Samu Farmacia Laboratorio Enfermería Enfermera Enfermero
Nefrología Endocrinología Diabetología Cardiología Medicina Médico Equipo Secretaría Agenda Hospital Clínica Centro
""".split()}

_PALABRA_NOMBRE = r"[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+(?:-[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+)?"
_SECUENCIA_NOMBRE = re.compile(
    rf"{_PALABRA_NOMBRE}(?:\s+(?:(?:de|del|de\s+la|de\s+los)\s+)?{_PALABRA_NOMBRE}){{0,4}}")
_TOKEN_MAYUSCULA = re.compile(rf"\b{_PALABRA_NOMBRE}\b")
# «San Felipe», «Clínica San Carlos»: ahí el nombre de pila es parte de un lugar. Si es un apellido («San Martín refiere…»)
# lo resuelve el motor de nombres, que mira lo que hay alrededor.
_TRAS_UN_SANTO = re.compile(r"\b(?:San|Santa|Santo)\s$")

_RE_CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_RE_RUT = re.compile(r"(?<![\w.])(?:\d{1,2}\.\d{3}\.\d{3}|\d{7,8})\s?-\s?[\dkK](?![\w-])")
_RE_RUT_ROTULADO = re.compile(
    r"\b(?:RUT|RUN|R\.U\.[TN]\.?)\s*(?:N[°º]\s*)?:?\s*(?P<v>\d{1,2}\.?\d{3}\.?\d{3}\s*-?\s*[\dkK])(?![\w])",
    re.IGNORECASE)
_RE_TELEFONOS = [
    re.compile(r"\+\s?56[\s.-]?\(?\d\)?(?:[\s.-]?\d){7,8}(?![\d])"),                       # +56 9 5555 0123
    re.compile(r"(?<![\w.,+])\(?\d{1,2}\)?[\s.-]?\d{3,4}[\s.-]?\d{4}(?!\w|,\d)"),        # 9 5555 0123 / (2) 2345 6789
    re.compile(r"(?<![\w.,+])9\d{8}(?!\w|,\d)"),                                           # 955550123
    re.compile(r"(?<![\w.,+])\d{4}[\s.-]\d{4}(?!\w|,\d)"),                                 # 5555 0123
]
_RE_RANGO_ANIOS = re.compile(r"(?:19|20)\d\d[\s.-](?:19|20)\d\d")  # "2019-2020" no es un teléfono
_RE_FECHA_NACIMIENTO = re.compile(
    rf"\b(?:fecha\s+de\s+nacimiento|fecha\s+nac\.?|f\.\s?n\.|nacid[oa]\s+(?:el|en))\s*:?\s*"
    rf"(?P<v>\d{{1,2}}[-/.]\d{{1,2}}[-/.]\d{{2,4}}|\d{{1,2}}\s+de\s+{PATRON_MES}\s+de\s+\d{{4}})",
    re.IGNORECASE)
_RE_DIRECCION = re.compile(
    r"\b(?:domicilio|direcci[oó]n|vive\s+en|reside\s+en|domiciliad[oa]\s+en)\s*:?\s*"
    r"(?P<v>(?:(?:av|avda|pje|pob|depto|dpto|n|nro)\.\s*|[^.;\n])+)", re.IGNORECASE)
_PISTA_DIRECCION = re.compile(r"\d|\b(?:calle|avenida|av\.|pasaje|pje\.|poblaci[oó]n|villa|block|depto|n[°º])",
                              re.IGNORECASE)
_RE_DISPARADOR_NOMBRE = re.compile(
    r"\b(?:(?:sr|sra|srta|dr|dra)\b\.?|(?:datos\s+de\s+contacto|contacto(?:\s+de\s+emergencia)?|"
    r"nombre(?:\s+completo)?|paciente|señor(?:a|ita)?|don|doña|doctor(?:a)?|acompañad[oa]\s+(?:por|de)|hij[oa]|"
    r"espos[oa]|madre|padre|herman[oa]|familiar|cuidador(?:a)?|tutor(?:a)?|apoderad[oa]|llamar\s+a|contactar\s+a|"
    r"avisar\s+a|comunicarse\s+con|preguntar\s+por)\b)\s*:?\s*",
    re.IGNORECASE)


def _digitos(s: str) -> int:
    return sum(c.isdigit() for c in s)


# Un marcador que ya está en el texto ([NOMBRE]) no se vuelve a leer: sanitizar dos veces da lo mismo que una.
_RE_MARCADOR = re.compile(r"\[(?:" + "|".join(TIPOS) + r")\]")
# Lo que puede ir entre dos partes del mismo nombre: «Ana María», «Rosa de la Fuente», «Jean-Pierre».
_ENTRE_PARTES = re.compile(r"[^\S\n]+(?:(?:de|del|la|las|los|san|santa|von|van|da|dos)[^\S\n]+){0,2}|-", re.IGNORECASE)


def _nombre_desde(texto: str, pos: int) -> tuple[int, int] | None:
    m = _SECUENCIA_NOMBRE.match(texto, pos)
    if not m:
        return None
    palabras = list(re.finditer(_PALABRA_NOMBRE, m.group(0)))
    while palabras and _normalizar(palabras[0].group(0)) in _NO_NOMBRES:
        palabras.pop(0)
    while palabras and _normalizar(palabras[-1].group(0)) in _NO_NOMBRES:
        palabras.pop()
    if not palabras:
        return None
    fin = m.start() + palabras[-1].end()
    while fin < len(texto) and (texto[fin].isalpha() or unicodedata.combining(texto[fin])):
        fin += 1                                            # «Nadège», «McDonald»: hasta el final de la palabra
    return m.start() + palabras[0].start(), fin


def _inicio_de_oracion(texto: str, pos: int) -> bool:
    i = pos - 1
    while i >= 0 and texto[i].isspace():
        i -= 1
    return i < 0 or texto[i] in ".!?:"


def _agregar_motor(texto: str, vistos: list[SpanPII]) -> list[SpanPII]:
    """Suma lo que encuentra el motor de nombres. Si una palabra ya está tapada a medias por otro nombre, se tapa entera."""
    spans = list(vistos)
    for s in sellar(_RE_MARCADOR.sub(lambda m: " " * len(m.group()), texto)):
        choca = [a for a in spans if s.inicio < a.fin and a.inicio < s.fin]
        if any(a.tipo != "NOMBRE" for a in choca):
            continue
        if not choca:
            spans.append(SpanPII("NOMBRE", s.inicio, s.fin, "motor", s.por_que))
        elif s.inicio < min(a.inicio for a in choca) or s.fin > max(a.fin for a in choca):
            spans = [a for a in spans if a not in choca]
            spans.append(SpanPII("NOMBRE", min(s.inicio, *(a.inicio for a in choca)), max(s.fin, *(a.fin for a in choca)),
                                 choca[0].capa, choca[0].por_que))
    return spans


def _unir_partes(texto: str, spans: list[SpanPII]) -> list[SpanPII]:
    """Nombre y apellido vistos por separado quedan en una sola marca."""
    unidos: list[SpanPII] = []
    for s in sorted(spans, key=lambda s: s.inicio):
        a = unidos[-1] if unidos else None
        if a and a.tipo == s.tipo == "NOMBRE" and _ENTRE_PARTES.fullmatch(texto, a.fin, s.inicio):
            capa = a.capa if s.capa in a.capa.split(" + ") else f"{a.capa} + {s.capa}"
            unidos[-1] = SpanPII("NOMBRE", a.inicio, s.fin, capa, tuple(dict.fromkeys(a.por_que + s.por_que)))
        else:
            unidos.append(s)
    return unidos


def detectar(texto: str) -> list[SpanPII]:
    """Encuentra los datos personales. Los detectores van en orden de prioridad y un tramo
    que se solapa con otro ya aceptado se descarta."""
    candidatos: list[SpanPII] = []
    candidatos += [SpanPII("CORREO", m.start(), m.end()) for m in _RE_CORREO.finditer(texto)]
    candidatos += [SpanPII("RUT", m.start("v"), m.end("v")) for m in _RE_RUT_ROTULADO.finditer(texto)]
    candidatos += [SpanPII("RUT", m.start(), m.end()) for m in _RE_RUT.finditer(texto)]
    for patron in _RE_TELEFONOS:
        candidatos += [SpanPII("TELEFONO", m.start(), m.end()) for m in patron.finditer(texto)
                       if 8 <= _digitos(m.group(0)) <= 11 and not _RE_RANGO_ANIOS.fullmatch(m.group(0))]
    candidatos += [SpanPII("FECHA_NACIMIENTO", m.start("v"), m.end("v")) for m in _RE_FECHA_NACIMIENTO.finditer(texto)]
    candidatos += [SpanPII("DIRECCION", m.start("v"), m.end("v")) for m in _RE_DIRECCION.finditer(texto)
                   if _PISTA_DIRECCION.search(m.group("v"))]
    for m in _RE_DISPARADOR_NOMBRE.finditer(texto):
        tramo = _nombre_desde(texto, m.end())
        if tramo:
            candidatos.append(SpanPII("NOMBRE", *tramo, "disparador"))
    for m in _TOKEN_MAYUSCULA.finditer(texto):
        clave = _normalizar(m.group(0))
        if _TRAS_UN_SANTO.search(texto[max(0, m.start() - 8):m.start()]):
            continue
        if clave in _NOMBRES_PILA or (clave in _APELLIDOS and not _inicio_de_oracion(texto, m.start())):
            tramo = _nombre_desde(texto, m.start())
            if tramo:
                candidatos.append(SpanPII("NOMBRE", *tramo, "lista"))

    aceptados: list[SpanPII] = []
    for c in candidatos:
        if not any(c.inicio < a.fin and a.inicio < c.fin for a in aceptados):
            aceptados.append(c)
    return _unir_partes(texto, _agregar_motor(texto, aceptados))


def sanitizar(texto: str) -> NotaSanitizada:
    spans = detectar(texto)
    partes, tramos = [], []
    pos_original, pos_sanitizado = 0, 0
    for s in spans:
        libre = texto[pos_original:s.inicio]
        partes.append(libre)
        tramos.append((pos_sanitizado, pos_sanitizado + len(libre), pos_original))
        pos_sanitizado += len(libre)
        marcador = f"[{s.tipo}]"
        partes.append(marcador)
        pos_sanitizado += len(marcador)
        pos_original = s.fin
    libre = texto[pos_original:]
    partes.append(libre)
    tramos.append((pos_sanitizado, pos_sanitizado + len(libre), pos_original))
    return NotaSanitizada(texto="".join(partes), spans=spans, _tramos=tramos)
