"""Escudo de privacidad: formatos de datos personales fuera del paquete y ausencia de falsos positivos clínicos."""
from __future__ import annotations

import pytest

from asistente.privacidad import detectar, sanitizar


NOTAS_CON_DATOS_PERSONALES = {"NOTA-009", "NOTA-016", "NOTA-019", "NOTA-030", "NOTA-035",
                              "NOTA-041", "NOTA-046", "NOTA-047", "NOTA-050", "NOTA-055"}


def tipos(texto: str) -> list[tuple[str, str]]:
    return [(s.tipo, texto[s.inicio:s.fin]) for s in detectar(texto)]


@pytest.mark.parametrize("texto, esperado", [
    # RUT/RUN con dígito verificador inválido (como en el paquete): se ocultan igual.
    ("RUT 12.345.678-0, control.", ("RUT", "12.345.678-0")),
    ("RUN: 9.876.543-K.", ("RUT", "9.876.543-K")),
    ("identificado con 12345678-9 en ficha", ("RUT", "12345678-9")),
    ("RUT 123456785 sin guion", ("RUT", "123456785")),
    # Teléfonos chilenos en distintos formatos.
    ("teléfono +56 9 5555 0123.", ("TELEFONO", "+56 9 5555 0123")),
    ("fono +56955550123.", ("TELEFONO", "+56955550123")),
    ("cel. 9 8765 4321.", ("TELEFONO", "9 8765 4321")),
    ("llamar al 987654321.", ("TELEFONO", "987654321")),
    ("fijo (2) 2345 6789.", ("TELEFONO", "(2) 2345 6789")),
    ("fono 5555-0123.", ("TELEFONO", "5555-0123")),
    # Correos.
    ("correo maria.soto@correo-ficticio.cl.", ("CORREO", "maria.soto@correo-ficticio.cl")),
    ("escribir a j_perez+1@hospital.example.org hoy", ("CORREO", "j_perez+1@hospital.example.org")),
    # Nombres después de disparadores y nombres sueltos frecuentes en Chile.
    ("Datos de contacto: Loreto Vergara Catrileo, teléfono", ("NOMBRE", "Loreto Vergara Catrileo")),
    ("Acude acompañada de su hija Daniela.", ("NOMBRE", "Daniela")),
    ("Sra. Muñoz refiere dolor.", ("NOMBRE", "Muñoz")),
    ("Evaluado por Dr. Ramírez.", ("NOMBRE", "Ramírez")),
    ("Paciente: José Miguel Carrasco Soto.", ("NOMBRE", "José Miguel Carrasco Soto")),
    ("Contacto de emergencia: esposo Pedro.", ("NOMBRE", "Pedro")),
    ("Se conversa con Ana María de la Fuente sobre la dieta.", ("NOMBRE", "Ana María de la Fuente")),
    # Fecha de nacimiento y dirección.
    ("Fecha de nacimiento: 03/05/1960.", ("FECHA_NACIMIENTO", "03/05/1960")),
    ("nacida el 3 de mayo de 1960 en Talca", ("FECHA_NACIMIENTO", "3 de mayo de 1960")),
    ("Domicilio: Av. Matta 1234, depto 5", ("DIRECCION", "Av. Matta 1234, depto 5")),
    # Hallazgos de la Ronda 1 a ciegas (redactados aquí con otros valores, todos ficticios).
    ("Fono casa 2 2777 0311, correo x@ejemplo.cl.", ("TELEFONO", "2 2777 0311")),     # fijo seguido de coma
    ("teléfonos 9 8123 4567, 2 2345 6789.", ("TELEFONO", "9 8123 4567")),
    ("Si no asiste, llamar a Eleuterio Quispecahuana al 2 2555 1111.", ("NOMBRE", "Eleuterio Quispecahuana")),
    ("Ante dudas contactar a Wenceslao Huenchumilla.", ("NOMBRE", "Wenceslao Huenchumilla")),
    ("Preguntar por Rosalinda en recepción.", ("NOMBRE", "Rosalinda")),
])
def test_detecta_formatos_variados(texto, esperado):
    assert esperado in tipos(texto)


@pytest.mark.parametrize("texto", [
    "Control ambulatorio del 2 de diciembre de 2026. Paciente hombre de 71 años.",
    "Exámenes recientes: HbA1c 7,6 %, colesterol LDL 86 mg/dL.",
    "Función renal: creatinina 1,2 mg/dL, VFG estimada 91 mL/min.",
    "Medicamentos: metformina 1000 mg cada 12 horas, insulina glargina 20 UI cada noche, losartán 50 mg diarios.",
    "Participó en un estudio que terminó en enero de 2025. Participa actualmente en el estudio ABC-12.",
    "Presión arterial 130/80 mmHg, peso 82,5 kg, talla 1,68 m. Diabetes mellitus tipo 2 diagnosticada entre 2019-2020.",
    "Vive en Santiago con su familia. Paciente refiere buena adherencia al tratamiento.",
    "Diabetes mellitus tipo 2 diagnosticada hace 10 años. HbA1c 64 mmol/mol.",
    "HbA1c 2 2555 0198,5 no es un teléfono: el número sigue con decimales.",
    "Si empeora, contactar a Urgencias. Avisar a Nefrología del resultado. Comunicarse con Secretaría.",
])
def test_no_marca_texto_clinico(texto):
    assert detectar(texto) == []


def test_las_50_notas_sin_datos_personales_no_tienen_falsos_positivos(notas):
    falsos = {n.nota_id: tipos(n.texto) for n in notas
              if n.nota_id not in NOTAS_CON_DATOS_PERSONALES and detectar(n.texto)}
    assert falsos == {}


def test_sanitizado_reemplaza_por_marcadores_y_conserva_posiciones():
    texto = "Paciente mujer de 50 años. Datos de contacto: Loreto Catrileo Catrileo, correo loreto.catrileo9@correo-ficticio.cl."
    s = sanitizar(texto)
    assert s.texto == "Paciente mujer de 50 años. Datos de contacto: [NOMBRE], correo [CORREO]."
    assert [x.tipo for x in s.spans] == ["NOMBRE", "CORREO"]
    i = s.texto.index("mujer de 50")
    assert s.a_original(i, i + 11) == (texto.index("mujer de 50"), texto.index("mujer de 50") + 11)
    j = s.texto.index("[NOMBRE]")
    assert s.a_original(j - 3, j + 2) is None  # un tramo que toca un dato personal no se puede citar


def test_posiciones_de_todo_tramo_libre_son_exactas(notas):
    for n in notas:
        s = sanitizar(n.texto)
        for inicio in range(0, len(s.texto), 7):
            fin = min(len(s.texto), inicio + 15)
            o = s.a_original(inicio, fin)
            if o is not None:
                assert n.texto[o[0]:o[1]] == s.texto[inicio:fin]
