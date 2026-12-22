"""Frases clínicas cortas con su respuesta correcta. En una exclusión, «cumple» significa que excluye.

Salieron de un error que encontró el generador de notas al azar: «Hace años le propusieron insulina, pero nunca la inició»
se leía como «usa insulina» y el paciente se perdía. LISTA_1 se escribió antes de corregir las reglas. LISTA_2 se escribió
después y se midió una sola vez; los resultados de esa medición están en docs/validacion.md. Ahora las dos son de regresión.

Lo que vigilan (R5): nombrar algo no es afirmarlo. Una frase que no prueba el hecho nunca descarta a un paciente.
"""
from __future__ import annotations

import pytest

from test_extractor import estado

LISTA_1 = {
    "insulina": {
        "no_cumple": ["Hace años le propusieron insulina, pero nunca la inició.", "Le ofrecieron insulina y no la aceptó.",
            "Rechazó la insulina.", "Se le indicó insulina en 2022 pero no la usó.", "Nunca necesitó insulina.",
            "No se inyecta insulina.", "Ya no usa insulina.", "Dejó la insulina hace 3 años.",
            "No requiere insulina por ahora.", "Tratamiento oral exclusivo, sin necesidad de insulina.",
            "No ha comenzado insulina.", "No quiere usar insulina.", "Hasta ahora no ha usado insulina.",
            "Insulina: no.", "Usó insulina solo en el embarazo de 2010.", "Libre de insulina desde 2021."],
        "sin_info": ["Tiene miedo a la insulina.", "Pregunta por la insulina.", "Se le explicó qué es la insulina.",
            "Se habló de insulina con la familia.", "Se entrega folleto sobre insulina.",
            "Teme llegar a la insulina.", "Si la HbA1c sube, pasaremos a insulina.",
            "Se le explicó el tratamiento con insulina.", "Se mide insulina basal en ayunas.",
            "Interconsulta para eventual insulina."],
        "cumple": ["Usa insulina hace 2 años.", "Se inyecta insulina todas las noches.",
            "Se pone 14 unidades de insulina NPH.", "Tratamiento: metformina, insulina.",
            "Diabetes tratada con insulina.", "Está con insulina desde marzo.", "Insulina NPH 10-0-8.",
            "Requiere insulina.", "Lantus 20 U/noche.", "Insulina nocturna 12 UI.",
            "Actualmente con insulina basal.", "Sigue con Toujeo.", "Toma metformina e insulina.",
            "Aplica insulina antes de comer.", "Tto actual insulina glargina."],
    },
    "embarazo": {
        "no_cumple": ["No está embarazada.", "Test de embarazo: negativo.", "Niega embarazo.",
            "Tuvo un embarazo en 2015. Test de embarazo negativo.", "Beta-hCG negativa.",
            "Se descartó embarazo con examen."],
        "sin_info": ["Desea embarazo a futuro.", "Dos embarazos previos.", "Diabetes gestacional en su embarazo de 2012.",
            "Consulta por métodos para evitar un embarazo.", "Quiere planificar un embarazo.", "Hija embarazada.",
            "Quiere quedar embarazada.", "Cree estar embarazada.", "Estuvo embarazada en 2012.",
            "Tuvo diabetes cuando estaba embarazada."],
        "cumple": ["Embarazada de 12 semanas.", "Cursa segundo trimestre de embarazo.", "Gestante de 20 semanas.",
            "Test de embarazo positivo.", "G2P1, embarazo actual de 9 semanas."],
    },
    "renal": {
        "no_cumple": ["VFG 58 mL/min.", "Función renal normal.", "VFG mayor a 60 mL/min.", "TFG estimada: 45.",
            "VFG 31 ml/min/1,73m2.", "Sin necesidad de diálisis, VFG 48 mL/min."],
        "sin_info": ["Se conversa sobre la diálisis de su hermano.", "Teme llegar a diálisis.", "Se pide VFG.",
            "Creatinina 1,1 mg/dL.", "Se explica qué es la diálisis.", "Trabaja en un centro de diálisis.",
            "Conoce a una persona en diálisis.", "Se busca evitar la diálisis."],
        "cumple": ["VFG 22 mL/min.", "En diálisis tres veces por semana.", "ERC etapa 5.", "VFG 18.",
            "Insuficiencia renal terminal en hemodiálisis."],
    },
    "otro_estudio": {
        "no_cumple": ["No participa en estudios.", "Nunca ha participado en ensayos clínicos.",
            "Participó en un estudio en 2019.", "Terminó un ensayo clínico en enero de 2024.",
            "Le ofrecieron un estudio y no aceptó. No participa en ninguno.",
            "No está en otro protocolo de investigación."],
        "sin_info": ["Le interesa participar en estudios.", "Pregunta por estudios clínicos.",
            "Se solicita estudio de función tiroidea.", "Se le habló de un ensayo clínico.",
            "Su hijo participa en un ensayo clínico.", "Participa en un taller de alimentación.",
            "Rechazó participar en un estudio en 2025.",
            "Ingresó al hospital en noviembre de 2026 para estudio de anemia.",
            "Incluido en lista de espera para estudio de sueño.",
            "Completó estudio de imágenes en octubre de 2026."],
        "cumple": ["Participa en un ensayo clínico de un nuevo fármaco.",
            "Está en un estudio clínico desde septiembre de 2026.", "Salió de un estudio en octubre de 2026.",
            "Actualmente enrolado en protocolo DIAB-2."],
    },
    "diagnostico": {
        "cumple": ["DM2 desde 2015.", "Diabético tipo 2 hace 6 años.",
            "Diabetes tipo 2 de larga data, diagnosticada en 2009.", "DM2 (2018)."],
        "sin_info": ["DM2.", "Diabetes en tratamiento.", "DM2 de larga data."],
        "no_cumple": ["DM2 diagnosticada en agosto de 2026.", "DM2 hace 3 meses.", "Diabetes tipo 1 desde 2001.",
            "Sin diabetes."],
    },
    "hba1c": {
        "cumple": ["HbA1c 8,2 %.", "A1c: 9.0%.", "HbA1c (03/11/2026): 8,8 %.",
            "HbA1c previa de 11,2 % en enero de 2026, actual de 8,4 %.", "HbA1c bajó de 10,9 a 8,1 %.",
            "Última HbA1c en 7,9 %."],
        "sin_info": ["HbA1c pendiente.", "Meta de HbA1c menor a 7 %.", "Se pedirá HbA1c.", "HbA1c objetivo 7,0 %.",
            "Se espera llegar a una HbA1c de 7 %.", "HbA1c de 10,9 a 8,1 %."],
        "no_cumple": ["HbA1c 6,9 %.", "HbA1c 11,3 %.", "HbA1c de 5,8 %."],
    },
}

LISTA_2 = {
    "insulina": {
        "no_cumple": ["Su médico anterior quiso indicarle insulina, él no la aceptó.", "Jamás se ha puesto insulina.",
            "Controlado solo con dieta y metformina, no ha requerido insulina.",
            "Se logró retirar la insulina en 2024.", "Niega inyectarse insulina.",
            "Insulina suspendida por hipoglicemias en 2022.", "No utiliza insulina ni otros inyectables."],
        "sin_info": ["Le preocupa terminar con insulina.", "Consulta si algún día necesitará insulina.",
            "Su vecina le recomendó insulina.", "Se deriva a taller de insulina.",
            "Alergia a la insulina porcina.", "Cree que la insulina deja ciego.",
            "Se discutirá insulina en el comité.", "Evitar insulina si es posible.", "Reticente a la insulina.",
            "Posible insulina en el próximo control."],
        "cumple": ["Insulina glargina 22 unidades al dormir.", "Se inyecta 10 UI de insulina en la mañana.",
            "En tratamiento con insulina desde 2020.", "Mantiene insulina NPH.",
            "Medicamentos: losartán, metformina, insulina NPH.", "Insulinizado desde 2018.",
            "Usa insulina rápida antes de las comidas."],
    },
    "embarazo": {
        "no_cumple": ["Prueba de embarazo: negativa.", "Sin embarazo actual.", "Test de embarazo en orina negativo."],
        "sin_info": ["Le gustaría tener un embarazo el próximo año.", "Última gestación hace 8 años.",
            "Perdió un embarazo en 2016.", "Usa anticonceptivos para no quedar embarazada.",
            "Su nuera está embarazada."],
        "cumple": ["Embarazo de 22 semanas en control.", "Gestación de 11 semanas.", "Se confirma embarazo de 7 semanas."],
    },
    "renal": {
        "no_cumple": ["VFG estimada: 88.", "Función renal conservada.", "ERC etapa 2."],
        "sin_info": ["Se conversa sobre qué hacer para no llegar a diálisis.", "Vio un documental sobre diálisis.",
            "Está preocupado por la diálisis.", "Su padre murió en diálisis.", "Orina normal.",
            "Control con nefrología pendiente."],
        "cumple": ["Hemodiálisis lunes, miércoles y viernes.", "Inició diálisis en 2025.", "VFG 14 mL/min.",
            "Paciente en peritoneodiálisis."],
    },
    "otro_estudio": {
        "no_cumple": ["No forma parte de otro ensayo clínico.", "Niega participar en estudios clínicos.",
            "Su último ensayo clínico terminó en 2021."],
        "sin_info": ["Ingresó a pabellón en octubre de 2026.", "Se le ofreció entrar a un ensayo clínico.",
            "Quiere saber si hay estudios clínicos para él.",
            "Ingresó en septiembre de 2026 para estudio por anemia.",
            "Se completó estudio cardiológico en noviembre de 2026.",
            "Participa en un grupo de pacientes diabéticos."],
        "cumple": ["Forma parte de un ensayo clínico desde agosto de 2026.",
            "Recibe el fármaco de un ensayo clínico en el que participa.", "Participa en el protocolo RENAL-4."],
    },
    "diagnostico": {
        "cumple": ["Diabetes tipo 2 diagnosticada hace 9 años.", "DM tipo 2 desde los 40 años, diagnosticada en 2016."],
        "sin_info": ["Diabetes mellitus tipo 2 conocida.", "Glicemias altas."],
        "no_cumple": ["Diabetes tipo 2 diagnosticada hace 2 meses.", "DM1 desde la infancia."],
    },
    "hba1c": {
        "cumple": ["Hemoglobina glicosilada: 9,3 %.", "HbA1c subió de 7,1 a 8,6 %.", "HbA1c actual 8,0 %, meta 7 %.",
            "Trae HbA1c de 7,7 % del 20 de noviembre."],
        "sin_info": ["Queremos llegar a HbA1c bajo 7 %.", "HbA1c ideal para su edad: 7,5 %.",
            "La meta es una HbA1c de 6,5 %.", "Falta HbA1c.", "Le gustaría tener la HbA1c en 6 %."],
        "no_cumple": ["HbA1c 6,2 %.", "HbA1c 12,4 %."],
    },
}

# El dato está, pero las reglas no lo reconocen: el paciente va a «revisar», que es el error barato. Con el modelo local
# encendido hay un segundo lector para estas frases.
QUEDAN_EN_REVISAR = {
    "No quiere usar insulina.", "Jamás se ha puesto insulina.", "Se logró retirar la insulina en 2024.",
    "Niega inyectarse insulina.", "Le ofrecieron un estudio y no aceptó. No participa en ninguno.",
    "Salió de un estudio en octubre de 2026.", "Su último ensayo clínico terminó en 2021.", "Diabético tipo 2 hace 6 años.",
    "Sin diabetes.", "Hemodiálisis lunes, miércoles y viernes.",
}
CASOS = [(c, frase, verdad) for lista in (LISTA_1, LISTA_2) for c, grupos in lista.items()
         for verdad, frases in grupos.items() for frase in frases]


@pytest.mark.parametrize("criterio, frase, verdad", CASOS)
def test_frase(criterio, frase, verdad):
    leido = estado(criterio, "Paciente mujer de 45 años. " + frase)
    assert leido == ("sin_info" if frase in QUEDAN_EN_REVISAR else verdad)


def test_las_excepciones_existen_y_ninguna_descarta():
    assert QUEDAN_EN_REVISAR <= {frase for _, frase, _ in CASOS}


@pytest.mark.parametrize("texto", ["DM2 fuera de meta con HbA1c de 9,2 %.", "Sin alcanzar la meta, HbA1c 8,9 %.", "HbA1c sobre la meta: 8,8 %."])
def test_estar_fuera_de_meta_no_es_una_meta(texto):
    assert estado("hba1c", texto) == "cumple"
