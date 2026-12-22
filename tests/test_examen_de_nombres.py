"""Examen del motor de nombres: 295 notas ficticias que escribieron modelos locales, con los nombres marcados a mano.

Son cinco exámenes. Cada uno se marcó y se corrió una sola vez, con el motor congelado, antes de corregir nada: esas cifras
(las honestas) están en docs/motor_de_nombres.md. Después de cada uno se corrigieron los errores, así que lo que mide esta prueba
ya no es a ciegas: sirve para que un cambio en las reglas o en el léxico no eche a perder lo que ya funciona.

Para ver la tabla y las palabras falladas:  python -m tests.test_examen_de_nombres
"""
from __future__ import annotations

import json
import re
from collections import Counter

import pytest

from asistente.configuracion import RAIZ
from asistente.privacidad import detectar

EXAMEN = json.loads((RAIZ / "stress/examen_nombres.json").read_text(encoding="utf-8"))
_PALABRA = re.compile(r"[^\W\d_]{2,}")
_PARTICULAS = {"de", "del", "la", "los"}


def _en_mayusculas(texto: str) -> str:
    return "".join(c.upper() if len(c.upper()) == 1 else c for c in texto)      # «ß» cambiaría el largo


FORMAS = {"como se escribió": str, "en MAYÚSCULAS": _en_mayusculas, "en minúsculas": str.lower}

# (examen, forma): (palabras de nombre a la vista, palabras tapadas de más) que se aceptan como máximo.
TOPES = {
    (1, "como se escribió"): (0, 9), (1, "en MAYÚSCULAS"): (0, 1), (1, "en minúsculas"): (0, 1),
    (2, "como se escribió"): (0, 5), (2, "en MAYÚSCULAS"): (0, 0), (2, "en minúsculas"): (0, 0),
    (3, "como se escribió"): (0, 13), (3, "en MAYÚSCULAS"): (0, 12), (3, "en minúsculas"): (0, 12),
    (4, "como se escribió"): (0, 9), (4, "en MAYÚSCULAS"): (0, 2), (4, "en minúsculas"): (0, 2),
    (5, "como se escribió"): (8, 6), (5, "en MAYÚSCULAS"): (13, 1), (5, "en minúsculas"): (13, 1),
}


def medir(examen: int, forma: str) -> tuple[Counter, Counter, int, int]:
    """→ (nombres a la vista, palabras tapadas de más, cuántas palabras de nombre hay, cuántas de las otras)."""
    a_la_vista, de_mas, nombres, otras = Counter(), Counter(), 0, 0
    neutras = set(EXAMEN["neutras"][str(examen)])
    for nota in EXAMEN["notas"]:
        if not nota["id"].startswith(f"E{examen}-"):
            continue
        texto = FORMAS[forma](nota["texto"])
        sellos = detectar(texto)
        for m in _PALABRA.finditer(texto):
            palabra = m[0].lower()
            es_nombre = palabra not in _PARTICULAS and any(a <= m.start() and m.end() <= b for a, b in nota["nombres"])
            tapada_por = {s.tipo for s in sellos if s.inicio <= m.start() and m.end() <= s.fin}
            nombres, otras = nombres + es_nombre, otras + (not es_nombre)
            if es_nombre and not tapada_por:
                a_la_vista[f"{m[0]} ({nota['id']})"] += 1
            elif not es_nombre and "NOMBRE" in tapada_por and palabra not in neutras | _PARTICULAS:
                de_mas[f"{m[0]} ({nota['id']})"] += 1
    return a_la_vista, de_mas, nombres, otras


def test_las_marcas_calzan_con_el_texto():
    for nota in EXAMEN["notas"]:
        for a, b in nota["nombres"]:
            assert 0 <= a < b <= len(nota["texto"]) and nota["texto"][a:b].strip() == nota["texto"][a:b], nota["id"]


@pytest.mark.parametrize("examen, forma", TOPES)
def test_examen(examen, forma):
    a_la_vista, de_mas, _, _ = medir(examen, forma)
    tope_vista, tope_mas = TOPES[examen, forma]
    assert a_la_vista.total() <= tope_vista, f"nombres a la vista: {dict(a_la_vista)}"
    assert de_mas.total() <= tope_mas, f"palabras tapadas de más: {dict(de_mas)}"


def test_la_gramatica_sola_encuentra_nombres_que_nadie_anoto(monkeypatch):
    """Sin ningún diccionario de nombres, la forma, el contexto y la gramática ocultan 83,6 % (la cifra del README)."""
    from asistente import nombres, privacidad
    motor = nombres.Motor()
    for clase in ("nombres_frecuentes", "nivel3_ambiguas", "lugar_y_nombre"):
        motor.voc.clases[clase] = set()
    monkeypatch.setattr(nombres, "cargar_motor", lambda: motor)
    monkeypatch.setitem(globals(), "detectar",
                        lambda t: [privacidad.SpanPII("NOMBRE", s.inicio, s.fin) for s in nombres.sellar(t)])
    a_la_vista = total = 0
    for examen in range(1, 6):
        vista, _, palabras, _ = medir(examen, "como se escribió")
        a_la_vista, total = a_la_vista + vista.total(), total + palabras
    assert (total - a_la_vista, total) == (1647, 1971)


def test_no_tapa_los_diagnosticos_ni_los_remedios_de_las_listas():
    """Cada palabra de la CIE-10 y cada remedio, en una frase clínica. Las cifras están en el README."""
    from asistente import nombres
    from asistente.nombres.vocabulario import RUTA_CIE10, _palabras

    def tapadas(palabras, frase):
        a = frase.index("{}")
        return {p for p in palabras if any(a <= s.inicio < a + len(p) for s in nombres.sellar(frase.format(p)))}

    remedios = nombres.cargar_motor().voc.clases["farmacos"]
    assert tapadas(_palabras(RUTA_CIE10), "Paciente de 60 años con {} en control.") == {"grafito"}
    assert not tapadas(remedios, "Paciente toma {} 10 mg al día.") | tapadas(remedios, "Se indica {} y control en un mes.")
    assert (len(_palabras(RUTA_CIE10)), len(remedios)) == (5257, 558)
    assert not tapadas(["suspender", "suspendió", "suspendiendo"], "Control. Paciente refiere {} metformina hace un mes.")


if __name__ == "__main__":
    for (examen, forma) in TOPES:
        v, m, n, o = medir(examen, forma)
        print(f"examen {examen} · {forma:17} {n:4} palabras de nombre, a la vista {v.total():3} ({100 * v.total() / n:.1f} %)"
              f" · otras {o}, tapadas de más {m.total():3} ({100 * m.total() / o:.2f} %)")
        if forma == "como se escribió":
            print("     a la vista:", ", ".join(v) or "ninguna", "\n     de más:", ", ".join(m) or "ninguna")
