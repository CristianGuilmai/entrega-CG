"""Orquestación: nota -> escudo de privacidad -> doble lectura (reglas + modelo local) -> adjudicación ->
decisión -> aviso, y escritura de salidas.

Las salidas nunca contienen el texto de la nota ni valores de datos personales: solo estados, motivos,
citas literales (que por construcción no tocan datos personales) y posiciones {tipo, inicio, fin}.
Son deterministas (sin fecha de ejecución) para que dos corridas den bytes idénticos; las lecturas del
modelo salen de cache_llm/, así que también se reproducen sin Ollama.
"""
from __future__ import annotations

import csv
import hashlib
import hmac
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import __version__
from .adjudicacion import adjudicar
from .aviso import Aviso, generar_aviso
from .configuracion import RAIZ, RUTA_DATOS, Estudio
from .datos import Nota, codigos_n231
from .decision import ETIQUETA_RESULTADO, Decision, decidir
from .extractor import CRITERIOS, NOMBRE_CRITERIO, Evaluacion, evaluar_criterios
from .lector_modelo import interpretar
from .llm import LectorModelo
from .privacidad import SpanPII, sanitizar

_CODIGO_PAC = re.compile(r"^PAC-\d{3,6}$")
_TIPO_HISTORIA_CLINICA = "7"


@dataclass
class ResultadoNota:
    nota_id: str
    paciente: str
    medico_id: str
    sexo_n231: str
    tipo_identificador_n231: str
    criterios: dict[str, Evaluacion]          # evaluación final (adjudicada)
    decision: Decision
    aviso: Aviso | None
    alertas: list[str]
    datos_personales: list[SpanPII]
    reglas: dict[str, Evaluacion] = field(default_factory=dict)     # lector A
    modelo: dict[str, Evaluacion] | None = None                     # lector B (None con --lector reglas)
    vias: dict[str, str] | None = None                              # cómo se adjudicó cada criterio
    rechazos_modelo: list[str] = field(default_factory=list)        # lecturas de B que no pasaron la verificación
    segundos_modelo: float | None = None

    @property
    def cie10(self) -> str:
        return self.criterios["diagnostico"].cie10 or ""


def identificador_seguro(nota: Nota, tipos: dict[str, str]) -> tuple[str, str | None]:
    """El aviso usa el código PAC-### (número de historia clínica, tipo N°231 = 7).
    Si el identificador fuera un RUN, pasaporte u otro documento personal, se reemplaza por un seudónimo."""
    if nota.tipo_identificador == _TIPO_HISTORIA_CLINICA and _CODIGO_PAC.match(nota.paciente_id):
        return nota.paciente_id, None
    clave = os.environ.get("ASISTENTE_CLAVE_SEUDONIMO", "clave-de-desarrollo-EST-01").encode()
    huella = hmac.new(clave, f"{nota.tipo_identificador}:{nota.paciente_id}".encode(), hashlib.sha256).hexdigest()
    tipo = tipos.get(nota.tipo_identificador, "desconocido")
    return (f"PAC-S{huella[:8].upper()}",
            f"El identificador es de tipo «{tipo}» (N°231 código {nota.tipo_identificador}); se reemplazó por un seudónimo.")


_ALERTA_VIA = {
    "discrepan": "Doble lectura: reglas y modelo no coinciden en {c}; queda para revisar.",
    "modelo_no_descarta_solo": "Doble lectura: el modelo ve una posible exclusión en {c} que las reglas no confirman.",
    "completa_modelo": "Doble lectura: el dato de {c} lo leyó solo el modelo; conviene mirar su cita.",
}


def procesar_nota(nota: Nota, estudio: Estudio, sexos: dict[str, str], tipos: dict[str, str],
                  lector: LectorModelo | None = None) -> ResultadoNota:
    san = sanitizar(nota.texto)                                  # R6: nada se lee antes de ocultar los datos personales
    reglas, alertas = evaluar_criterios(nota, san, estudio)      # lector A
    criterios, modelo, vias, rechazos, segundos = dict(reglas), None, None, [], None
    if lector is not None:                                       # lector B: solo recibe el texto sanitizado
        lectura = lector.leer(san.texto, nota.nota_id)
        segundos = lectura.segundos
        modelo, rechazos = interpretar(lectura, nota, san, estudio)
        vias = {}
        for c in CRITERIOS:
            criterios[c], vias[c] = adjudicar(reglas[c], modelo[c])
        if lectura.respuesta is None:
            alertas.append("El modelo no entregó una lectura válida para esta nota; decidieron solo las reglas.")
        alertas += [_ALERTA_VIA[v].format(c=NOMBRE_CRITERIO[c]) for c, v in vias.items() if v in _ALERTA_VIA]
    paciente, alerta_id = identificador_seguro(nota, tipos)
    if alerta_id:
        alertas.insert(0, alerta_id)
    decision = decidir(criterios)
    por_modelo = tuple(c for c in CRITERIOS if vias and vias[c] == "completa_modelo")
    aviso = generar_aviso(paciente, nota.medico_id, estudio.codigo, decision, criterios, estudio.aviso_max_palabras,
                          por_modelo)
    return ResultadoNota(
        nota_id=nota.nota_id, paciente=paciente, medico_id=nota.medico_id,
        sexo_n231=sexos.get(nota.sexo_biologico_codigo, f"código {nota.sexo_biologico_codigo} no válido"),
        tipo_identificador_n231=tipos.get(nota.tipo_identificador, f"código {nota.tipo_identificador} no válido"),
        criterios=criterios, decision=decision, aviso=aviso, alertas=list(dict.fromkeys(alertas)),
        datos_personales=san.spans, reglas=reglas, modelo=modelo, vias=vias, rechazos_modelo=rechazos,
        segundos_modelo=segundos,
    )


def procesar(notas: list[Nota], estudio: Estudio, ruta_datos: Path = RUTA_DATOS,
             lector: LectorModelo | None = None) -> list[ResultadoNota]:
    sexos, tipos = codigos_n231(ruta_datos)
    try:
        resultados = [procesar_nota(n, estudio, sexos, tipos, lector) for n in notas]
    finally:
        if lector is not None:
            lector.cerrar()
    return sorted(resultados, key=lambda r: r.nota_id)


def ordenar_avisos(resultados: list[ResultadoNota]) -> list[ResultadoNota]:
    con_aviso = [r for r in resultados if r.aviso]
    return sorted(con_aviso, key=lambda r: (r.decision.prioridad, len(r.decision.faltan), r.nota_id))


# =========================================================================================== salidas
def _json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True)


def _citas(e: Evaluacion) -> list[dict]:
    return [{"texto": q.texto, "inicio": q.inicio, "fin": q.fin} for q in e.citas]


def a_dict(r: ResultadoNota) -> dict:
    criterios = {}
    for c, e in r.criterios.items():
        d = {"tipo": e.tipo, "estado": e.estado, "motivo": e.motivo, "valor": e.valor, "citas": _citas(e)}
        if r.vias is not None:
            a, b = r.reglas[c], r.modelo[c]
            d["doble_lectura"] = {"via": r.vias[c],
                                  "reglas": {"estado": a.estado, "motivo": a.motivo, "citas": _citas(a)},
                                  "modelo": {"estado": b.estado, "motivo": b.motivo, "citas": _citas(b)}}
        criterios[c] = d
    return {
        "nota_id": r.nota_id, "paciente": r.paciente, "medico_id": r.medico_id,
        "resultado": r.decision.resultado, "prioridad": r.decision.prioridad,
        "descartan": list(r.decision.descartan), "faltan": list(r.decision.faltan),
        "cie10": r.cie10, "sexo_n231": r.sexo_n231, "tipo_identificador_n231": r.tipo_identificador_n231,
        "criterios": criterios,
        "modelo_lecturas_descartadas": r.rechazos_modelo,
        "datos_personales_ocultos": [{"tipo": s.tipo, "inicio": s.inicio, "fin": s.fin} for s in r.datos_personales],
        "alertas": r.alertas,
        "aviso": {"texto": r.aviso.texto, "palabras": r.aviso.palabras} if r.aviso else None,
    }


def _escribir_csv(ruta: Path, columnas: list[str], filas: list[list]) -> None:
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(columnas)
        w.writerows(filas)


_ICONO = {("inclusion", "cumple"): "✔ cumple", ("inclusion", "no_cumple"): "✖ no cumple",
          ("exclusion", "cumple"): "✖ excluye", ("exclusion", "no_cumple"): "✔ sin exclusión",
          ("inclusion", "sin_info"): "? sin información", ("exclusion", "sin_info"): "? sin información",
          ("exclusion", "no_aplica"): "— no aplica", ("inclusion", "no_aplica"): "— no aplica"}


def presentar(e: Evaluacion) -> str:
    """Capa de presentación: en una exclusión «cumple» significa que excluye; se muestra sin ambigüedad."""
    return _ICONO[(e.tipo, e.estado)]


def icono(e: Evaluacion) -> str:
    return presentar(e).split()[0]


def _md(texto: str) -> str:
    return texto.replace("|", "\\|")


def doble_lectura_txt(r: ResultadoNota) -> str:
    """Criterios donde la doble lectura no fue un simple acuerdo (para resultados.csv)."""
    if r.vias is None:
        return ""
    return ";".join(f"{c}={v}" for c, v in r.vias.items() if v != "coinciden")


def tarjeta_md(r: ResultadoNota) -> list[str]:
    lineas = [f"#### {r.paciente} · {ETIQUETA_RESULTADO[r.decision.resultado]} · prioridad {r.decision.prioridad}", "",
              f"Para: médico tratante `{r.medico_id}` · nota `{r.nota_id}` · CIE-10 {r.cie10 or '—'}", ""]
    if r.aviso:
        lineas += [f"> {r.aviso.texto}", "", f"_{r.aviso.palabras} palabras._", ""]
    doble = r.vias is not None
    if doble:
        lineas += ["| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |", "|---|---|---|---|---|"]
    else:
        lineas += ["| Criterio | Estado | Motivo | Cita literal de la nota |", "|---|---|---|---|"]
    for c in CRITERIOS:
        e = r.criterios[c]
        citas = " · ".join(f"«{_md(q.texto)}» [{q.inicio}:{q.fin}]" for q in e.citas) or "—"
        lectores = f" {icono(r.reglas[c])} / {icono(r.modelo[c])} |" if doble else ""
        lineas.append(f"| {NOMBRE_CRITERIO[c]} | {presentar(e)} |{lectores} {_md(e.motivo)} | {citas} |")
    if r.alertas:
        lineas += [""] + [f"- ⚠️ {_md(a)}" for a in r.alertas]
    return lineas + [""]


def escribir_salidas(resultados: list[ResultadoNota], carpeta: Path, estudio: Estudio,
                     entradas: list[Path], lector: dict | None = None) -> dict[str, str]:
    """lector: None si solo hubo reglas; si hubo modelo, LectorModelo.info() (modelo, digest, huella de lecturas)."""
    carpeta.mkdir(parents=True, exist_ok=True)
    archivos: dict[str, Path] = {}

    archivos["resultados.csv"] = carpeta / "resultados.csv"
    _escribir_csv(archivos["resultados.csv"],
                  ["nota_id", "paciente", "medico_id", "resultado", "prioridad", *CRITERIOS, "descartan", "faltan",
                   "cie10", "sexo_n231", "tipo_identificador_n231", "datos_personales_ocultos", "doble_lectura",
                   "alertas"],
                  [[r.nota_id, r.paciente, r.medico_id, r.decision.resultado, r.decision.prioridad,
                    *(r.criterios[c].estado for c in CRITERIOS), ";".join(r.decision.descartan),
                    ";".join(r.decision.faltan), r.cie10, r.sexo_n231, r.tipo_identificador_n231,
                    ";".join(s.tipo for s in r.datos_personales), doble_lectura_txt(r), " | ".join(r.alertas)]
                   for r in resultados])

    archivos["evidencia.jsonl"] = carpeta / "evidencia.jsonl"
    with open(archivos["evidencia.jsonl"], "w", encoding="utf-8", newline="\n") as f:
        for r in resultados:
            f.write(_json(a_dict(r)) + "\n")

    ordenados = ordenar_avisos(resultados)
    archivos["avisos.csv"] = carpeta / "avisos.csv"
    _escribir_csv(archivos["avisos.csv"], ["prioridad", "paciente", "nota_id", "medico_id", "resultado", "palabras", "aviso"],
                  [[r.decision.prioridad, r.paciente, r.nota_id, r.medico_id, r.decision.resultado, r.aviso.palabras,
                    r.aviso.texto] for r in ordenados])

    archivos["avisos.md"] = carpeta / "avisos.md"
    cuenta = {k: sum(r.decision.resultado == k for r in resultados) for k in ("candidato", "revisar", "no_candidato")}
    lectura = (f"Doble lectura: reglas + modelo local `{lector['modelo']}` (solo ve el texto sanitizado). "
               "La columna «Reglas / modelo» muestra qué leyó cada uno; si discrepan, el criterio queda para revisar."
               if lector else "Lectura: solo reglas.")
    md = [f"# Avisos al médico tratante · {estudio.codigo}", "",
          f"Fecha de referencia: {estudio.fecha_referencia:%d-%m-%Y}. Notas procesadas: {len(resultados)}. "
          f"Posibles candidatos: {cuenta['candidato']} · revisar: {cuenta['revisar']} · no candidatos: {cuenta['no_candidato']}.",
          "", lectura, "",
          "Los avisos van solo al médico tratante y usan solo el código del paciente. El asistente no contacta "
          "pacientes y no decide: el médico registra si vio el aviso, si acepta evaluar o si descarta.", "",
          "Orden de prioridad: 1 = posible candidato · 2 = revisar, falta 1 dato · 3 = revisar, faltan 2 o más.", ""]
    for prioridad, titulo in ((1, "Prioridad 1 · posibles candidatos"), (2, "Prioridad 2 · revisar, falta 1 dato"),
                              (3, "Prioridad 3 · revisar, faltan 2 o más datos")):
        grupo = [r for r in ordenados if r.decision.prioridad == prioridad]
        md += [f"## {titulo} ({len(grupo)})", ""]
        for r in grupo:
            md += tarjeta_md(r)
    descartados = [r for r in resultados if r.decision.resultado == "no_candidato"]
    md += [f"## Auditoría · no candidatos, sin aviso ({len(descartados)})", "",
           "| Paciente | Nota | Motivo | Cita literal |", "|---|---|---|---|"]
    for r in descartados:
        c = r.decision.descartan[0]
        e = r.criterios[c]
        cita = f"«{_md(e.citas[0].texto)}»" if e.citas else "—"
        otros = f" (+{len(r.decision.descartan) - 1})" if len(r.decision.descartan) > 1 else ""
        md.append(f"| {r.paciente} | {r.nota_id} | {_md(e.motivo)}{otros} | {cita} |")
    archivos["avisos.md"].write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")

    hashes = {nombre: sha256(ruta) for nombre, ruta in sorted(archivos.items())}
    manifiesto = {
        "asistente_version": __version__, "estudio": estudio.codigo,
        "fecha_referencia": estudio.fecha_referencia.isoformat(),
        "lector": "doble (reglas + modelo)" if lector else "reglas",
        "modelo": lector,
        "entradas": {_relativa(p): sha256(p) for p in entradas},
        "salidas": hashes,
        "conteos": cuenta,
    }
    (carpeta / "manifest.json").write_text(json.dumps(manifiesto, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                           encoding="utf-8", newline="\n")
    return hashes


def sha256(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def _relativa(p: Path) -> str:
    try:
        return p.resolve().relative_to(RAIZ).as_posix()
    except ValueError:
        return p.name
