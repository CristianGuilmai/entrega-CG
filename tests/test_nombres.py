"""Motor de nombres (asistente/nombres/): qué tapa, qué no tapa y que solo agrega a lo que ya veía el escudo.

Las frases son inventadas y no repiten los ejemplos de las reglas. La medición con notas que el motor no había visto está
en test_examen_de_nombres.py.
"""
from __future__ import annotations

import csv
import json
import re

import pytest

from asistente import privacidad
from asistente.configuracion import RAIZ, cargar_estudio
from asistente.datos import Nota
from asistente.extractor import evaluar_criterios
from asistente.nombres import cargar_motor, sellar
from asistente.nombres.motor import RUTA_REGLAS
from asistente.nombres.vocabulario import DESCONOCIDA, RUTA_CLASES, RUTA_NOMBRES, _palabras, normalizar, variantes
from asistente.privacidad import detectar, sanitizar


def tapado(texto: str) -> str:
    return sanitizar(texto).texto


def notas_guardadas() -> list[str]:
    rutas = ("data/03_estudios_clinicos/notas_clinicas.csv", "stress/variantes_ia2_notas.csv", "stress/ronda1_notas.csv")
    return [f["texto"] for r in rutas for f in csv.DictReader((RAIZ / r).open(encoding="utf-8-sig", newline=""))]


# ======================================================================================= lo que se tapa
NADIE_LOS_CONOCE = ("Maikelys", "Dainner", "Painevilu", "Zuleyda", "Yorleny", "Kayrin", "Yulkin", "Llanquinco")


def test_los_nombres_desconocidos_de_estas_pruebas_no_estan_en_el_diccionario():
    """Si alguien los agrega a nombres.txt, hay que cambiarlos aquí: estas pruebas miran lo que hace el resto del motor."""
    assert not [n for n in NADIE_LOS_CONOCE if cargar_motor().voc.es_nombre(normalizar(n))]


@pytest.mark.parametrize("texto, esperado", [
    # Nadie los conoce y no traen «paciente», «hija» ni «Sra.» delante.
    ("Maikelys olvidó la libreta de glicemias.", "[NOMBRE] olvidó la libreta de glicemias."),
    ("Queda citada con Dainner Painevilu el lunes.", "Queda citada con [NOMBRE] el lunes."),
    ("Los exámenes los retira Zuleyda.", "Los exámenes los retira [NOMBRE]."),
    ("Llegó tarde porque Yorleny no pudo traerla.", "Llegó tarde porque [NOMBRE] no pudo traerla."),
    # Palabras que también son una cosa: decide lo que tienen al lado.
    ("Soledad no recuerda cuándo tomó la última dosis.", "[NOMBRE] no recuerda cuándo tomó la última dosis."),
    ("Se explica la pauta a Consuelo Toro.", "Se explica la pauta a [NOMBRE]."),
    ("Rosa, 71 años, controlada en CESFAM.", "[NOMBRE], 71 años, controlada en CESFAM."),
    ("Pilar (nuera) prepara las comidas.", "[NOMBRE] (nuera) prepara las comidas."),
    ("Bravo, su cuidador, insiste en el dolor.", "[NOMBRE], su cuidador, insiste en el dolor."),
    # Una sola marca por persona, con partículas y guiones; las iniciales no cortan.
    ("Visita de María de los Ángeles Curín.", "Visita de [NOMBRE]."),
    ("Marie-Ange Toussaint entiende español.", "[NOMBRE] entiende español."),
    ("Interconsulta a Dr. E. Painevilu.", "Interconsulta a Dr. E. [NOMBRE]."),
    ("Avisar a Nayareth, Brayan o Ailín.", "Avisar a [NOMBRE], [NOMBRE] o [NOMBRE]."),
    # Diminutivos y apóstrofos.
    ("Danielita trae la libreta.", "[NOMBRE] trae la libreta."),
    ("La Sra. D'Alessio refiere tos.", "La Sra. [NOMBRE] refiere tos."),
    # Un lugar pegado a un nombre es un apellido.
    ("Trae los exámenes Ernestina Paine.", "Trae los exámenes [NOMBRE]."),
])
def test_tapa_nombres_que_ninguna_lista_conoce(texto, esperado):
    assert tapado(texto) == esperado


@pytest.mark.parametrize("texto, esperado", [
    ("PACIENTE YUSNEIDY CHACON REFIERE MAREOS. USA METFORMINA.", "PACIENTE [NOMBRE] REFIERE MAREOS. USA METFORMINA."),
    ("paciente eleuterio mamani refiere mareos. usa metformina.", "paciente [NOMBRE] refiere mareos. usa metformina."),
    ("control. vive con su nieta ailín. dolores en rodillas.", "control. vive con su nieta [NOMBRE]. dolores en rodillas."),
    ("EVALUADA POR DRA. M. HUENCHUÑIR. EVA 4/10.", "EVALUADA POR DRA. M. [NOMBRE]. EVA 4/10."),
    # Lo que rodea al nombre basta, aunque sea una palabra corriente o nadie lo conozca.
    ("viuda de campos, vive sola. la cuida paz.", "viuda de [NOMBRE], vive sola. la cuida [NOMBRE]."),
    ("se cita a rosa para el lunes. le dicen lucho.", "se cita a [NOMBRE] para el lunes. le dicen [NOMBRE]."),
    ("ATENDIDO POR: PRADO MORA. FIRMA: LUZ PINO.", "ATENDIDO POR: [NOMBRE]. FIRMA: [NOMBRE]."),
    ("DAINNER PAINEVILU, 44 AÑOS, FUMADOR.", "[NOMBRE], 44 AÑOS, FUMADOR."),
    ("EL SR. JUAN BANDA Y LA DRA. INÉS CORREA REVISAN.", "EL SR. [NOMBRE] Y LA DRA. [NOMBRE] REVISAN."),
    ("TRASLADO A HOSPITAL REGIONAL POR BRUNO PAINEVILU.", "TRASLADO A HOSPITAL REGIONAL POR [NOMBRE]."),
    ("se cita a santiaguito el lunes.", "se cita a [NOMBRE] el lunes."),
    # En una nota escrita en minúsculas, una mayúscula es a propósito.
    ("hoy reviso a Kayrin. tiene poca fuerza.", "hoy reviso a [NOMBRE]. tiene poca fuerza."),
    # Quien le hace algo al paciente es una persona.
    ("se pide que pardo le explique la dieta.", "se pide que [NOMBRE] le explique la dieta."),
])
def test_notas_escritas_todas_en_mayusculas_o_en_minusculas(texto, esperado):
    """Ahí las listas y los disparadores no sirven: buscan una mayúscula inicial."""
    assert tapado(texto) == esperado


@pytest.mark.parametrize("texto, esperado", [
    ("PACIENTE: ROSA CAMPOS MORA\nEDAD: 56 AÑOS\nAcude a control, refiere mareos.",
     "PACIENTE: [NOMBRE]\nEDAD: 56 AÑOS\nAcude a control, refiere mareos."),
    ("MOTIVO DE CONSULTA: PRESIÓN ALTA Y MAREOS. Refiere cefalea.", "MOTIVO DE CONSULTA: PRESIÓN ALTA Y MAREOS. Refiere cefalea."),
    ("REPOSO RELATIVO, VOLVER SI EMPEORA. Se entrega receta.", "REPOSO RELATIVO, VOLVER SI EMPEORA. Se entrega receta."),
    ("Doctora andrea painevilu la controla.", "Doctora [NOMBRE] la controla."),            # nombre en minúscula, nota normal
    ("Acude pEREZ a control.", "Acude [NOMBRE] a control."),                             # con el bloqueo de mayúsculas puesto
])
def test_un_tramo_escrito_distinto_del_resto_de_la_nota(texto, esperado):
    assert tapado(texto) == esperado


@pytest.mark.parametrize("texto", [
    "Kayrin Llanquinco ingresa por disnea. Se explica a la familia que Llanquinco sigue estable.",
    "KAYRIN LLANQUINCO INGRESA POR DISNEA. SE EXPLICA QUE LLANQUINCO SIGUE ESTABLE.",
    "ingresa con yulkin llanquinco por uremia. se indica que yulkin controle la presión.",
    "Luz Limache en reposo. Limache presenta fiebre leve.",                             # un lugar que aquí es un apellido
])
def test_un_nombre_visto_una_vez_se_tapa_en_el_resto_de_la_nota(texto):
    assert not re.search("kayrin|yulkin|llanquinco|limache", tapado(texto), re.IGNORECASE)


def test_h5_un_apellido_que_parece_otra_cosa():
    """Hallazgo de las pruebas a mano: el apellido «Insulina» no se queda afuera y el tratamiento no se tapa."""
    assert tapado("Atendida por Mónica Insulina.") == "Atendida por [NOMBRE]."
    assert tapado("Vecina Glargina Rojas avisa que está sola.") == "Vecina [NOMBRE] avisa que está sola."
    for texto in ("Paciente Rosa Díaz Insulina, metformina.", "Hija Marta Insulina NPH 14 UI."):
        assert "Insulina" in tapado(texto)          # aquí lo más probable es que falte un punto


# ======================================================================================= lo que no se tapa
@pytest.mark.parametrize("texto", [
    # Remedios, conocidos o no: decide la dosis o lo que se hace con ellos.
    "Se agrega Forxiga 10 mg en la mañana.", "Suspender Brivoxen por náuseas.", "Se cambia a Lantus.",
    "Toma Kestrovil en la noche.", "Alergia a Penicilina.", "Zandrelix le produce mareos.", "Vacuna Prevenar® al día.",
    # Diagnósticos y epónimos.
    "Descartar enfermedad de Graves.", "Signo de Lasègue positivo.", "Secuelas de enfermedad de Parkinson.",
    "Retinopatía y nefropatía de Kimmelstiel-Wilson.", "Escala de Barthel 90 puntos.",
    # Instituciones y lugares.
    "Derivada a Clínica Dávila.", "Exámenes en RedSalud.", "Vive fuera de Concepción.", "Se trasladó a Valdivia.",
    "Atendido en Hospital Clínico San Borja Arriarán.", "Retira en Cruz Verde.", "Vive en Lo Espejo.",
    "Reside en Viña del Mar.", "Control en el Cesfam de Concepción.", "Vive en San Bernardo con su familia.",
    "Viene del Hospital Barros Luco Trudeau.", "Llegó desde la Región de O'Higgins.", "Vive en San Felipe.",
    "Derivado a Clínica San Carlos de Apoquindo.", "Control en UC CHRISTUS San Joaquín.", "Posta San Luis de Lampa.",
    # El nombre de un ensayo no es una persona: lo lee el criterio «otro estudio».
    "Participa en el ensayo clínico CORALREEF.", "Estuvo en el protocolo Orforglipron-3.",
    # Palabras de una ficha abriendo la oración o en una lista.
    "Afebril y eupneica.", "Normotenso, bien perfundido.", "- Hemograma normal\n- Uroanálisis pendiente",
    "Guagua en buenas condiciones.", "Ronchitas en la espalda.", "Zapatito ortopédico bien puesto.", "Me caí en la calle.",
    "Comorbilidad cardiovascular.", "Polimedicada, con mala adherencia.", "Reagendar para enero.", "ERC etapa IIIb.",
    # Palabras que además son un nombre, usadas como cosa.
    "Dolores en ambas rodillas.", "Remedios al día.", "Campos pulmonares limpios.", "Esperanza de vida reducida.",
    "Niega dolores articulares.", "La paciente queda en paz.", "Control en Abril.", "EVA 7/10 en reposo.",
    # Siglas que además son un nombre, y siglas que nadie conoce.
    "ANA positivo, anti-DNA negativo.", "Test de ELISA para VIH negativo.", "Solicito EKG y NT-proBNP.",
])
def test_no_tapa_lo_que_no_es_una_persona(texto):
    assert [texto[s.inicio:s.fin] for s in detectar(texto)] == []


CRITICAS = ("insulina", "insulinoterapia", "diálisis", "hemodiálisis", "dializada", "trasplante", "menopáusica",
            "histerectomía", "embarazada", "gestante", "puérpera", "glicosilada", "aleatorizada")


@pytest.mark.parametrize("palabra", CRITICAS)
def test_las_palabras_que_leen_los_criterios_nunca_se_tapan(palabra):
    P = palabra.capitalize()
    for texto in (f"{P} desde marzo.", f"Paciente {palabra}.", f"Con {P} actualmente.", f"Refiere {P}.", f"- {P} en 2024",
                  f"PACIENTE {palabra.upper()} DESDE MARZO.", f"Antecedentes: {P}, HTA."):
        assert palabra.lower() in tapado(texto).lower(), texto


@pytest.mark.parametrize("palabra", ["Insulna", "Inuslina", "Dialsis", "Embarzada", "Transplante", "Diabetis"])
def test_tampoco_se_tapan_si_estan_mal_tipeadas(palabra):
    for texto in (f"{palabra} desde marzo.", f"Con {palabra} actualmente.", f"PACIENTE CON {palabra.upper()} DESDE MARZO."):
        assert palabra.lower() in tapado(texto).lower(), texto


@pytest.mark.parametrize("texto, tapa", [
    ("Vive en Santiago.", False), ("Santiago refiere mareos.", True), ("Vuelve a Valdivia.", False), ("Bruno Valdivia la acompaña.", True),
    ("EVA 7 al mover el brazo.", False), ("Eva, 7 años, trae fiebre.", True), ("Juana de la Cruz trae sus exámenes.", True),
    ("Derivada a la Cruz Roja.", False), ("Se confirma según Wells.", False), ("Según Paz, no toma nada.", True),
    ("Vive sin dolores.", False), ("Vive sola, sin Dolores ni Luz.", True),
    ("Vuelve a San Miguel.", False), ("La Sra. San Miguel no asiste.", True), ("San Martín refiere tos.", True),
])
def test_la_misma_palabra_es_persona_o_no_segun_lo_que_la_rodea(texto, tapa):
    assert ("[NOMBRE]" in tapado(texto)) is tapa


def test_el_nombre_de_un_ensayo_sigue_excluyendo():
    texto = "Control del 9 de diciembre de 2026. Mujer de 60 años. Participa actualmente en el estudio SURPASS."
    nota = Nota("T-1", "PAC-9", "7", "2", "MED-01", texto)
    e = evaluar_criterios(nota, sanitizar(texto), cargar_estudio())[0]["otro_estudio"]
    assert e.estado == "cumple" and "estudio" in e.citas[0].texto


# ======================================================================================= capa 4: gramática
@pytest.mark.parametrize("texto", [
    "La paciente deshidratada ingresa a observación.", "Usuaria oxigenodependiente en domicilio.",
    "paciente hipercifótica con dolor.", "Paciente multimorbida y frágil.",
])
def test_regla_1_paciente_mas_adjetivo_no_es_un_nombre(texto):
    assert detectar(texto) == []


@pytest.mark.parametrize("texto, tapa", [
    ("Se decide suspender Vontrexal por alza de presión.", False),       # la frase cierra: es lo que se suspende
    ("Usa Mirtaxon hace dos años.", False),
    ("Intolerante a Dromexina.", False),
    ("Quelvarix le hace efecto rápido.", False),
    ("Inicia Yorlandys la caminata diaria.", True),                      # la frase sigue: es quien la inicia
    ("Se retira Yorlandys antes del examen.", True),                     # con «se», también lo hace una persona
    ("Suspende Yorlandys su tratamiento.", True),
])
def test_regla_2_lo_que_se_usa_no_es_un_nombre_salvo_que_quepa_una_persona(texto, tapa):
    assert ("[NOMBRE]" in tapado(texto)) is tapa


def test_la_gramatica_nunca_destapa_un_nombre_conocido():
    for texto in ("Suspender Wilfredo por ahora.", "Usa Wilfredo en la noche.", "Alergia a Wilfredo."):
        assert "Wilfredo" not in tapado(texto)


# ======================================================================================= unión con las otras capas
def _cubierto(texto: str) -> set[int]:
    return {i for s in detectar(texto) for i in range(s.inicio, s.fin)}


def test_el_motor_solo_agrega(monkeypatch):
    """Todo lo que tapaban los patrones, los disparadores y las listas sigue tapado."""
    textos = notas_guardadas() + ["Sra. Muñoz, fono 9 8765 4321. Yusneidy la acompaña.", "Hospital San José. Dra. Paz Soto."]
    con_motor = [_cubierto(t) for t in textos]
    monkeypatch.setattr(privacidad, "sellar", lambda texto: [])
    for texto, cubierto in zip(textos, con_motor):
        assert _cubierto(texto) <= cubierto


def test_en_las_notas_guardadas_no_agrega_nada(monkeypatch):
    """60 oficiales, 7 variantes y 25 de la Ronda 1: el texto que ve el modelo no cambia y su caché sigue valiendo."""
    con_motor = [tapado(t) for t in notas_guardadas()]
    assert len(con_motor) == 92
    monkeypatch.setattr(privacidad, "sellar", lambda texto: [])
    assert con_motor == [tapado(t) for t in notas_guardadas()]


def test_sanitizar_dos_veces_es_lo_mismo_que_una():
    for t in notas_guardadas() + ["Yusneidy Chacón trae a Rosa.", "Contacto: Eva Paine, 9 8765 4321, eva@correo.cl."]:
        una = tapado(t)
        assert tapado(una) == una


def test_posiciones_exactas_y_una_marca_por_persona():
    texto = "Hoy Yusneidy de la Cruz Chacón y Jean-Pierre traen la receta."
    assert [texto[s.inicio:s.fin] for s in detectar(texto)] == ["Yusneidy de la Cruz Chacón", "Jean-Pierre"]
    s = sanitizar(texto)
    i = s.texto.index("traen la receta")
    a, b = s.a_original(i, i + 15)
    assert texto[a:b] == "traen la receta"


def test_cada_sello_dice_por_que_sin_citar_la_nota():
    texto = "Yusneidy refiere mareos. Se conversa con Millaray Curín."
    sellos = sellar(texto)
    assert len(sellos) == 3 and all(s.por_que for s in sellos)
    explicado = " ".join(m for s in sellos for m, _ in s.por_que)
    assert not re.search("Yusneidy|Millaray|Curín", explicado)
    assert {s.capa for s in detectar(texto)} == {"motor"}


def test_un_texto_raro_no_rompe_el_motor():
    for texto in ("", " \n", "¿?", "Dr. Dr.", "EVA ²", "eva ½", "José\u0301 Mora", "\ufeffRosa\u00a0Mora acude", "-Pérez-", "A" * 3000):
        assert all(0 <= s.inicio < s.fin <= len(texto) for s in detectar(texto))


# ======================================================================================= reglas y vocabulario
def test_cada_regla_se_activa_en_su_ejemplo():
    """Los ejemplos de reglas.json son la documentación de cada regla: tienen que ser ciertos."""
    motor = cargar_motor()
    for r in motor.config["reglas"]:
        for ejemplo in r["ejemplo"].split("·"):
            textos = (ejemplo.strip(), f"Hoy se ve bien. {ejemplo.strip()}.")
            assert any(r["id"] in t.pistas for x in textos for t in motor.analizar(x).tokens), (r["id"], ejemplo)


def test_el_lexico_y_las_reglas_calzan():
    clases = json.loads(RUTA_CLASES.read_text(encoding="utf-8"))
    config = json.loads(RUTA_REGLAS.read_text(encoding="utf-8"))
    usadas = {e[1:] for r in config["reglas"] for e in (r.get("antes") or []) + (r.get("despues") or []) if e.startswith("@")}
    assert usadas <= clases.keys()
    ids = [r["id"] for r in config["reglas"]]
    assert len(ids) == len(set(ids))
    assert set(config["cadena_negativa"]["desde"]) <= set(ids)
    assert {x for x in config["diccionario_nombres"]["no_contradice"] if x[0] == "R"} <= set(ids)
    # Un nombre con otro significado va en las ambiguas, no en el diccionario: ahí bastaría la palabra sola.
    voc = cargar_motor().voc
    nombres = _palabras(RUTA_NOMBRES)
    ambiguas = {normalizar(p) for p in clases["nivel3_ambiguas"]}
    assert not nombres & ambiguas
    assert not (nombres | ambiguas) & voc.nunca_nombre
    # Una ambigua sí puede ser además una palabra clínica («puente», «tránsito»): entonces necesita una pista de persona.
    assert not nombres & voc.clases["nivel1_clinico"]


def test_otra_forma_de_una_palabra_conocida_tambien_es_conocida():
    voc = cargar_motor().voc
    for palabra in ("eupneicas", "cooperadora", "hidratada", "tibiales", "legumbres", "persistiendo"):
        assert voc.nivel(palabra) != DESCONOCIDA, palabra
    for nombre in ("yusneidy", "wuilmer", "leidimar", "huenchumilla", "millaray"):
        assert voc.nivel(nombre) == DESCONOCIDA, nombre
    assert "postrado" in variantes("postrada") and variantes("ana") == set()
