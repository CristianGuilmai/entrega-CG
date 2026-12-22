"""R7: registro de si el médico vio el aviso, aceptó evaluar o descartó."""
from __future__ import annotations

from datetime import datetime

import pytest

from asistente.registro import ErrorRegistro, estados, leer, registrar

AVISOS = ["PAC-301", "PAC-313"]
AHORA = datetime(2026, 12, 17, 9, 30)


def test_flujo_completo(tmp_path):
    ruta = tmp_path / "acciones.csv"
    assert estados(ruta, AVISOS) == {"PAC-301": "pendiente", "PAC-313": "pendiente"}
    registrar(ruta, "PAC-301", "visto", "MED-05", pacientes_con_aviso=AVISOS, ahora=AHORA)
    registrar(ruta, "PAC-301", "acepto_evaluar", "MED-05", pacientes_con_aviso=AVISOS, ahora=AHORA)
    registrar(ruta, "PAC-313", "descarto", "MED-03", motivo="Participó en un estudio hace 2 meses según ficha",
              pacientes_con_aviso=AVISOS, ahora=AHORA)
    assert estados(ruta, AVISOS) == {"PAC-301": "acepto_evaluar", "PAC-313": "descarto"}
    assert [a.accion for a in leer(ruta)] == ["visto", "acepto_evaluar", "descarto"]


def test_descartar_exige_motivo(tmp_path):
    with pytest.raises(ErrorRegistro, match="motivo"):
        registrar(tmp_path / "a.csv", "PAC-301", "descarto", "MED-05", pacientes_con_aviso=AVISOS)


def test_motivo_con_datos_personales_se_rechaza(tmp_path):
    ruta = tmp_path / "a.csv"
    with pytest.raises(ErrorRegistro, match="datos personales"):
        registrar(ruta, "PAC-301", "descarto", "MED-05", motivo="Se llamó al +56 9 5555 0123 y no quiere",
                  pacientes_con_aviso=AVISOS)
    assert not ruta.exists()


@pytest.mark.parametrize("motivo", [
    "Vive fuera de Santiago y no puede viajar", "Se trasladó a Concepción", "Comorbilidad grave (cirrosis)",
    "Ya participa en el ensayo SURMOUNT", "Hospitalizado en el Hospital Sótero del Río", "Inició Toujeo la semana pasada",
    "Deterioro cognitivo: no puede consentir", "Traslado a RedSalud",
])
def test_un_motivo_normal_no_se_rechaza(tmp_path, motivo):
    registrar(tmp_path / "a.csv", "PAC-301", "descarto", "MED-05", motivo=motivo, pacientes_con_aviso=AVISOS)


@pytest.mark.parametrize("motivo", ["Yusneidy dice que no quiere", "Lo conversé con su nieta Millaray", "No acepta. Avisó Wuilmer Chacón"])
def test_un_motivo_con_un_nombre_que_no_esta_en_ninguna_lista_se_rechaza(tmp_path, motivo):
    with pytest.raises(ErrorRegistro, match="datos personales"):
        registrar(tmp_path / "a.csv", "PAC-301", "descarto", "MED-05", motivo=motivo, pacientes_con_aviso=AVISOS)


def test_accion_final_no_se_cambia_sin_correccion(tmp_path):
    ruta = tmp_path / "a.csv"
    registrar(ruta, "PAC-301", "acepto_evaluar", "MED-05", pacientes_con_aviso=AVISOS, ahora=AHORA)
    with pytest.raises(ErrorRegistro, match="corregir"):
        registrar(ruta, "PAC-301", "descarto", "MED-05", motivo="HbA1c nueva fuera de rango", pacientes_con_aviso=AVISOS)
    registrar(ruta, "PAC-301", "descarto", "MED-05", motivo="HbA1c nueva fuera de rango", pacientes_con_aviso=AVISOS,
              correccion=True, ahora=AHORA)
    assert estados(ruta, AVISOS)["PAC-301"] == "descarto"
    assert leer(ruta)[-1].correccion is True


def test_solo_pacientes_con_aviso_y_acciones_validas(tmp_path):
    with pytest.raises(ErrorRegistro, match="no tiene un aviso"):
        registrar(tmp_path / "a.csv", "PAC-999", "visto", "MED-05", pacientes_con_aviso=AVISOS)
    with pytest.raises(ErrorRegistro, match="desconocida"):
        registrar(tmp_path / "a.csv", "PAC-301", "llamar_paciente", "MED-05", pacientes_con_aviso=AVISOS)


def test_el_registro_solo_se_anexa(tmp_path):
    ruta = tmp_path / "a.csv"
    registrar(ruta, "PAC-301", "visto", "MED-05", pacientes_con_aviso=AVISOS, ahora=AHORA)
    antes = ruta.read_bytes()
    registrar(ruta, "PAC-313", "visto", "MED-03", pacientes_con_aviso=AVISOS, ahora=AHORA)
    assert ruta.read_bytes().startswith(antes)
