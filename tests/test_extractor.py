"""Variantes que el paquete oficial no trae: abreviaturas, negaciones, fechas relativas, límites, familiares,
contradicciones. Son pruebas de desarrollo; la prueba a ciegas de stress/ es la medición honesta."""
from __future__ import annotations

import pytest

from asistente.configuracion import cargar_estudio
from asistente.datos import Nota
from asistente.extractor import evaluar_criterios
from asistente.privacidad import sanitizar

ESTUDIO = cargar_estudio()
FECHA = "Control ambulatorio del 1 de diciembre de 2026. "


def evaluar(texto: str, sexo: str = "2"):
    nota = Nota("T-001", "PAC-999", "7", sexo, "MED-01", FECHA + texto)
    criterios, alertas = evaluar_criterios(nota, sanitizar(nota.texto), ESTUDIO)
    for e in criterios.values():
        for q in e.citas:
            assert nota.texto[q.inicio:q.fin] == q.texto
    return criterios, alertas


def estado(criterio: str, texto: str, sexo: str = "2") -> str:
    return evaluar(texto, sexo)[0][criterio].estado


@pytest.mark.parametrize("texto, esperado", [
    ("Mujer de 58 años.", "cumple"),
    ("Paciente de 40 años.", "cumple"),
    ("Paciente de 75 años.", "cumple"),
    ("Paciente de 39 años.", "no_cumple"),
    ("Paciente de 76 años.", "no_cumple"),
    ("Edad: 62.", "cumple"),
    ("Paciente hombre de 71 anos.", "cumple"),
    ("Hombre, 66 años, en control.", "cumple"),
    ("Vive con su hija de 35 años.", "sin_info"),
    ("Mujer de 45 años con 3 hijos.", "cumple"),
    ("DM2 de 10 años de evolución.", "sin_info"),
])
def test_edad(texto, esperado):
    assert estado("edad", texto) == esperado


@pytest.mark.parametrize("texto, esperado", [
    ("Diabetes mellitus tipo 2 diagnosticada en marzo de 2020.", "cumple"),
    ("DM2 desde 2018.", "cumple"),
    ("DM tipo 2 dg 2015.", "cumple"),
    ("Diabetes tipo II diagnosticada hace 3 años.", "cumple"),
    ("Diabetes mellitus tipo 2, diagnosticada en 2019, hipertensión.", "cumple"),
    ("E11 desde 2015.", "cumple"),
    ("Diabetes mellitus tipo 2 diagnosticada en octubre de 2026.", "no_cumple"),
    ("Diabetes tipo 2 de 6 meses de evolución.", "no_cumple"),
    ("Diabetes mellitus tipo 2 diagnosticada el 10 de diciembre de 2025.", "cumple"),
    ("Diabetes mellitus tipo 2 diagnosticada el 20 de diciembre de 2025.", "no_cumple"),
    ("Diabetes mellitus tipo 2 diagnosticada en diciembre de 2025.", "sin_info"),
    ("Diabetes mellitus tipo 2 en control regular.", "sin_info"),
    ("DM2 de diagnóstico reciente.", "sin_info"),
    ("Diabetes mellitus tipo 1 desde 2009.", "no_cumple"),
    ("DM1 desde la infancia.", "no_cumple"),
    ("Antecedentes familiares: madre con DM2.", "sin_info"),
    ("Antecedentes familiares: HTA, DM2.", "sin_info"),
    ("Sospecha de DM2, en estudio.", "sin_info"),
    ("Diabetes sin especificar tipo.", "sin_info"),
    ("HTA, DM2 desde 2016.", "cumple"),
    ("DM2, HTA desde 2010.", "sin_info"),
    ("Sin antecedentes de DM2.", "no_cumple"),
    ("Se descarta DM2.", "no_cumple"),
])
def test_diagnostico(texto, esperado):
    assert estado("diagnostico", texto) == esperado


def test_diagnostico_codifica_cie10():
    c, _ = evaluar("DM2 desde 2018.")
    assert c["diagnostico"].cie10 == "E11"
    c, _ = evaluar("DM1 desde 2018.")
    assert c["diagnostico"].cie10 == "E10"


@pytest.mark.parametrize("texto, esperado", [
    ("HbA1c: 8.2%.", "cumple"),
    ("hemoglobina glicosilada 8,4.", "cumple"),
    ("Hb glicosilada de 9,1 %.", "cumple"),
    ("HbA1c 7,5 %.", "cumple"),
    ("HbA1c 10,0 %.", "cumple"),
    ("HbA1c 7,4 %.", "no_cumple"),
    ("HbA1c 10,1 %.", "no_cumple"),
    ("HbA1c 64 mmol/mol.", "cumple"),
    ("HbA1c pendiente.", "sin_info"),
    ("Glicemia en ayunas 171 mg/dL.", "sin_info"),
    ("HbA1c 8,1 % (previa 10,5 %).", "cumple"),
    ("HbA1c previa 9,2 %.", "sin_info"),
    ("HbA1c 8,1 %. Nueva HbA1c 11,2 %.", "sin_info"),
    ("HbA1c de noviembre 2026: 8,2 %.", "cumple"),
    ("HbA1c (15/11/2026) 9,9 %.", "cumple"),
])
def test_hba1c(texto, esperado):
    assert estado("hba1c", texto) == esperado


@pytest.mark.parametrize("texto, sexo, esperado", [
    ("Mujer de 45 años. Test de embarazo negativo.", "2", "no_cumple"),
    ("Mujer de 45 años. Cursa embarazo de 10 semanas.", "2", "cumple"),
    ("Mujer de 38 años. Embarazada de 8 semanas.", "2", "cumple"),
    ("Mujer de 45 años. Beta-hCG negativa.", "2", "no_cumple"),
    ("Mujer de 45 años. Niega embarazo.", "2", "no_cumple"),
    ("Mujer de 45 años. Posmenopáusica.", "2", "no_cumple"),
    ("Mujer de 45 años. Dos embarazos previos.", "2", "sin_info"),
    ("Mujer de 45 años.", "2", "sin_info"),
    ("Mujer de 50 años.", "2", "sin_info"),
    ("Mujer de 51 años.", "2", "no_aplica"),
    ("Hombre de 45 años.", "1", "no_aplica"),
    ("Paciente de 45 años.", "93", "sin_info"),
    ("Mujer de 45 años. Test de embarazo negativo. Cursa embarazo de 6 semanas.", "2", "sin_info"),
])
def test_embarazo(texto, sexo, esperado):
    assert estado("embarazo", texto, sexo) == esperado


def test_sexo_contradictorio_no_aplica_el_atajo_y_alerta():
    criterios, alertas = evaluar("Paciente hombre de 45 años.", sexo="2")
    assert criterios["embarazo"].estado == "sin_info"
    assert any("N°231" in a for a in alertas)


@pytest.mark.parametrize("texto, esperado", [
    ("VFG 25 mL/min.", "cumple"),
    ("TFG 29.", "cumple"),
    ("VFG estimada 30 mL/min.", "no_cumple"),
    ("eGFR 45 mL/min/1,73 m2.", "no_cumple"),
    ("VFG < 30.", "cumple"),
    ("VFG > 60.", "no_cumple"),
    ("VFG < 60.", "sin_info"),
    ("ERC etapa 4.", "cumple"),
    ("ERC etapa 3b.", "no_cumple"),
    ("En hemodiálisis trisemanal.", "cumple"),
    ("No requiere diálisis.", "sin_info"),
    ("Creatinina 1,1 mg/dL.", "sin_info"),
    ("Función renal normal.", "no_cumple"),
    ("VFG 25 (previa 45).", "cumple"),
    ("VFG 25. VFG 70.", "sin_info"),
    ("No ha requerido hasta ahora diálisis.", "sin_info"),
])
def test_renal(texto, esperado):
    assert estado("renal", texto) == esperado


@pytest.mark.parametrize("texto, esperado", [
    ("Sin insulina.", "no_cumple"),
    ("No usa insulina.", "no_cumple"),
    ("Niega uso de insulina.", "no_cumple"),
    ("No está en tratamiento con insulina.", "no_cumple"),
    ("No usa metformina ni insulina.", "no_cumple"),
    ("Insulina: no.", "no_cumple"),
    ("Medicamentos: metformina 850 mg, insulina glargina 20 UI cada noche.", "cumple"),
    ("Lantus 20 UI en la noche.", "cumple"),
    ("En tratamiento con insulina NPH.", "cumple"),
    ("En uso de insulina glargina.", "cumple"),
    ("Sin cambios en dosis de insulina glargina.", "cumple"),
    ("Suspendió metformina e inició insulina detemir.", "cumple"),
    ("Se inicia insulina glargina 10 UI.", "cumple"),
    ("DM2 insulinorrequiriente.", "cumple"),
    ("Suspendió insulina en 2020.", "no_cumple"),
    ("Insulina suspendida hace 2 años.", "no_cumple"),
    ("Se evaluará iniciar insulina si no mejora.", "sin_info"),
    ("Se sugiere insulina basal.", "sin_info"),
    ("Su madre usa insulina.", "sin_info"),
    ("Resistencia a la insulina.", "sin_info"),
    ("Sin insulina. Insulina glargina 10 UI.", "sin_info"),
    ("Metformina 850 mg.", "sin_info"),
    ("No se ha indicado nunca tratamiento alguno con insulina.", "sin_info"),
])
def test_insulina(texto, esperado):
    assert estado("insulina", texto) == esperado


@pytest.mark.parametrize("texto, esperado", [
    ("No participa en otros estudios clínicos.", "no_cumple"),
    ("Niega participación en ensayos clínicos.", "no_cumple"),
    ("No ha participado en estudios clínicos.", "no_cumple"),
    ("Participa actualmente en el estudio ABC-12.", "cumple"),
    ("Enrolado en el ensayo XYZ-3.", "cumple"),
    ("Participó en un estudio que terminó en enero de 2025.", "no_cumple"),
    ("Participó en un ensayo clínico que terminó en septiembre de 2026.", "cumple"),
    ("Participó en un estudio que terminó en junio de 2026.", "sin_info"),
    ("Participó en un estudio clínico hace 2 meses.", "cumple"),
    ("Ha participado en estudios, el último terminó hace 2 años.", "no_cumple"),
    ("No participa actualmente en estudios, participó en uno que terminó en mayo de 2026.", "no_cumple"),
    ("Participó en un estudio clínico.", "sin_info"),
    ("Se solicita estudio de fondo de ojo.", "sin_info"),
    ("Se invita a participar en EST-01.", "sin_info"),
    ("Su esposo participa en un estudio clínico.", "sin_info"),
    ("No hay registro de que participe en estudios clínicos.", "sin_info"),
    ("No obstante, participa actualmente en el estudio ABC-12.", "cumple"),
])
def test_otro_estudio(texto, esperado):
    assert estado("otro_estudio", texto) == esperado


@pytest.mark.parametrize("criterio, texto", [
    ("diagnostico", "Paciente sin controles previos de DM2 desde 2015."),
    ("insulina", "No tolera metformina y usa insulina."),
    ("renal", "No se ha planteado por ahora diálisis."),
    ("embarazo", "Mujer de 45 años. No se ha confirmado que esté embarazada."),
    ("otro_estudio", "No consta en la ficha que participe en ensayos clínicos."),
])
def test_una_negacion_que_no_se_entiende_nunca_descarta(criterio, texto):
    """R5: ante la duda, revisar. Una negación mal leída no puede sacar a un candidato."""
    descarta = "no_cumple" if criterio == "diagnostico" else "cumple"
    assert estado(criterio, texto) != descarta


def test_alerta_dm1_sin_insulina():
    _, alertas = evaluar("Diabetes mellitus tipo 1 desde 2009. Sin insulina.")
    assert any("tipo 1" in a for a in alertas)


def test_cita_no_incluye_encabezado_y_es_literal():
    c, _ = evaluar("Exámenes recientes: HbA1c 8,4 %, colesterol LDL 90 mg/dL.")
    assert [q.texto for q in c["hba1c"].citas] == ["HbA1c 8,4 %"]


# ------------------------------------------------------------------------------------------------------------
# Hallazgos de la Ronda 1 a ciegas (docs/validacion.md). Redactados aquí con otras palabras y valores, para
# corregir la causa y no la frase exacta. La Ronda 2 (congelada antes de correr) es la medición honesta.
@pytest.mark.parametrize("criterio, texto, sexo, esperado", [
    # Embarazo: un test «actual» negativo no es un embarazo actual; una gestación antigua tampoco.
    ("embarazo", "Mujer de 44 años. Embarazo previo en 2012; prueba de embarazo actual negativa.", "2", "no_cumple"),
    ("embarazo", "Mujer de 39 años. Test de embarazo reciente negativo.", "2", "no_cumple"),
    ("embarazo", "Mujer de 41 años. Test de embarazo actual positivo.", "2", "cumple"),
    # Insulina: «sin suspender» afirma que la sigue usando.
    ("insulina", "Continúa sin suspender la insulina glargina 12 UI.", "2", "cumple"),
    ("insulina", "No se suspende la insulina NPH durante la hospitalización.", "2", "cumple"),
    # Insulina: un uso afirmado junto a una negación es contradicción → revisar, nunca descartar a ciegas.
    ("insulina", "Refiere no usar insulina; en la receta aparece insulina detemir 10 UI.", "2", "sin_info"),
    # Insulina: negación coordinada con «ni» y el adjetivo «insulínica».
    ("insulina", "Nunca ha requerido ni recibe terapia insulínica.", "2", "no_cumple"),
    ("insulina", "Sin tratamiento insulínico.", "2", "no_cumple"),
    # Edad: «Persona de N años» y la abreviatura «Fem 68a.».
    ("edad", "Persona de 52 años con DM2.", "99", "cumple"),
    ("edad", "Ctrl. Fem 63a. DM2.", "2", "cumple"),
    ("edad", "Ctrl. Masc 81a. DM2.", "1", "no_cumple"),
    # Otro estudio: «enrolamiento» y la negación directa sobre «ensayos clínicos».
    ("otro_estudio", "Niega enrolamiento en ensayos clínicos.", "2", "no_cumple"),
    ("otro_estudio", "Sin estudios clínicos vigentes ni recientes.", "2", "no_cumple"),
    ("otro_estudio", "Sin estudios de imagen pendientes.", "2", "sin_info"),   # «estudios» a secas son exámenes
])
def test_hallazgos_de_la_ronda_1(criterio, texto, sexo, esperado):
    assert estado(criterio, texto, sexo) == esperado


# ======================================================================================= hallazgos de las pruebas a mano
def conflicto(criterio: str, texto: str, sexo: str = "2"):
    e = evaluar(texto, sexo)[0][criterio]
    return e.estado, e.conflicto


@pytest.mark.parametrize("texto, estado_, valor", [
    ("HbA1c 8 ,6 %.", "cumple", "HbA1c 8,6 %"),              # 8 y 8,6 caen en el rango: da lo mismo
    ("HbA1c de 9, 1 %.", "cumple", "HbA1c 9,1 %"),
    ("HbA1c 8'4 %.", "cumple", "HbA1c 8,4 %"),
    ("HbA1c 12 ,3 %.", "no_cumple", "HbA1c 12,3 %"),          # ninguna de las dos lecturas cae en el rango
    ("HbA1c 8, 3 controles al año.", "cumple", "HbA1c 8 %"),  # una coma de verdad
])
def test_h1_numero_partido_que_da_lo_mismo(texto, estado_, valor):
    e = evaluar(texto)[0]["hba1c"]
    assert (e.estado, e.valor, e.conflicto) == (estado_, valor, False)


@pytest.mark.parametrize("texto", ["HbA1c 7 ,9 %.", "HbA1c 7, 6 %.", "HbA1c 10 ,4 %.", "HbA1c 10´3 %.", "HbA1c 7 9 %."])
def test_h1_numero_partido_que_cambia_el_resultado_se_revisa(texto):
    """7 no entra en el rango y 7,9 sí: no se elige una mitad, se avisa."""
    criterios, alertas = evaluar(texto)
    assert (criterios["hba1c"].estado, criterios["hba1c"].conflicto) == ("sin_info", True)
    assert any("partido" in a for a in alertas)
    assert criterios["hba1c"].citas                               # la cita muestra el número dañado


@pytest.mark.parametrize("criterio, texto", [
    ("edad", "Paciente de 190 años."), ("edad", "Paciente mujer. Edad: 6 1."),
    ("renal", "VFG 910 mL/min."), ("renal", "VFG 6 4 mL/min."), ("hba1c", "HbA1c 84 %."), ("hba1c", "HbA1c 0,9 %."),
])
def test_h2_un_valor_imposible_no_descarta_ni_aprueba(criterio, texto):
    criterios, alertas = evaluar(texto)
    assert criterios[criterio].estado == "sin_info" and criterios[criterio].citas
    assert "número partido" in criterios[criterio].motivo or alertas


@pytest.mark.parametrize("criterio, texto", [
    ("insulina", "Usa insulina? no."), ("insulina", "¿Insulina en casa? No sabe."), ("insulina", "Insulina NPH?"),
    ("otro_estudio", "Participa en otro ensayo clínico? no."), ("renal", "¿En diálisis? no."),
    ("embarazo", "Paciente de 41 años. ¿Embarazada? no."),
])
def test_h3_una_pregunta_no_afirma_nada(criterio, texto):
    assert conflicto(criterio, texto) == ("sin_info", True)


def test_h3_un_dato_claro_vale_mas_que_la_pregunta():
    assert estado("insulina", "¿Usa insulina? Sí, glargina 18 UI.") == "cumple"
    assert estado("renal", "¿En diálisis? no. VFG 72 mL/min.") == "no_cumple"
    assert evaluar("VFG 2 8 mL/min.")[0]["renal"].valor == "VFG 28"      # 2, 2,8 o 28: todas son menores que 30


@pytest.mark.parametrize("texto, estado_", [
    ("Dializada hace dos años.", "cumple"), ("Paciente hemodializado trisemanal.", "cumple"), ("Se dializa los martes.", "cumple"),
    ("Trasplantada renal en 2020.", "cumple"), ("Injerto renal funcionante.", "cumple"),
    ("En terapia de reemplazo renal.", "cumple"), ("VFG 55 mL/min, nunca dializada.", "no_cumple"),
    ("VFG 61 mL/min. Trasplantada de hígado en 2018.", "no_cumple"),
])
def test_otras_formas_de_decir_falla_renal_grave(texto, estado_):
    assert estado("renal", texto) == estado_


@pytest.mark.parametrize("criterio, texto", [
    ("renal", "VFG 41 mL/min en marzo. Hemodializada desde octubre."),
    ("insulina", "No usa insulina cristalina; se agrega Toujeo 12 UI."),
    ("edad", "Paciente de 58 años. Mujer de 85 años en control."),
    ("diagnostico", "DM2 desde 2015. Diabetes mellitus tipo 1 desde 2010."),
])
def test_una_contradiccion_queda_marcada(criterio, texto):
    """La marca impide que el segundo lector la resuelva solo (adjudicacion.py)."""
    assert conflicto(criterio, texto) == ("sin_info", True)
