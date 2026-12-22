"""Línea de comandos del asistente.

    python -m asistente procesar                 # procesa las 60 notas (doble lectura) y escribe outputs/
    python -m asistente evaluar                  # compara con las 30 etiquetas, con cada lector y con la regla simple
    python -m asistente aviso PAC-301            # muestra el aviso y la evidencia de un paciente
    python -m asistente registrar PAC-301 visto --medico MED-03
    python -m asistente registrar PAC-301 descarto --medico MED-03 --motivo "HbA1c reciente fuera de rango"
    python -m asistente estado                   # estado de cada aviso (pendiente, visto, acepto_evaluar, descarto)
    python -m asistente verificar                # vuelve a procesar (sin Ollama, desde la caché) y compara
    python -m asistente comparar-modelos         # mismo arnés para cada modelo candidato de config/llm.json
    python -m asistente abrir                    # enciende el LLM local y abre la pantalla en el navegador (abrir.bat)
    python -m asistente pantalla                 # solo la pantalla, en http://127.0.0.1:8790

Opciones globales:
    --lector doble|reglas    doble (por defecto) = reglas + modelo local con adjudicación; reglas = sin modelo
    --modelo NOMBRE          modelo de Ollama (por defecto, el de config/llm.json)
    --llm auto|replay|live   auto = usa la caché y llama al modelo solo si falta; replay = solo caché, sin Ollama;
                             live = vuelve a llamar al modelo y actualiza la caché
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from .configuracion import RUTA_ETIQUETAS, RUTA_NOTAS, RUTA_REGISTRO, RUTA_SALIDA, cargar_estudio
from .datos import leer_etiquetas, leer_notas
from .evaluacion import comparar_modelos, escribir_comparacion, escribir_evaluacion, evaluar
from .llm import RUTA_CACHE_LLM, MODOS, ErrorModelo, LectorModelo, cargar_config_llm
from .pipeline import escribir_salidas, ordenar_avisos, procesar, tarjeta_md
from .registro import ErrorRegistro, estados, registrar


def _lector(args, modelo: str | None = None, modo: str | None = None) -> LectorModelo | None:
    if args.lector == "reglas":
        return None
    cfg = cargar_config_llm()
    return LectorModelo(modelo or args.modelo or cfg.modelo, cfg, modo=modo or args.llm, carpeta_cache=Path(args.cache))


def _cargar(args, modelo: str | None = None, modo: str | None = None):
    estudio = cargar_estudio()
    notas = leer_notas(Path(args.notas))
    lector = _lector(args, modelo, modo)
    resultados = procesar(notas, estudio, lector=lector)
    return estudio, notas, resultados, (lector.info() if lector else None)


def cmd_procesar(args) -> int:
    estudio, notas, resultados, info = _cargar(args)
    escribir_salidas(resultados, Path(args.salida), estudio, [Path(args.notas)], info)
    cuenta = {k: sum(r.decision.resultado == k for r in resultados) for k in ("candidato", "revisar", "no_candidato")}
    print(f"{len(resultados)} notas procesadas · posibles candidatos {cuenta['candidato']} · revisar {cuenta['revisar']} · "
          f"no candidatos {cuenta['no_candidato']}")
    if info:
        no_coinciden = sum(v != "coinciden" for r in resultados for v in r.vias.values())
        print(f"Doble lectura con {info['modelo']}: {no_coinciden} criterios sin acuerdo simple · "
              f"{sum(len(r.rechazos_modelo) for r in resultados)} lecturas del modelo descartadas por no verificables")
    print(f"Avisos: {sum(r.aviso is not None for r in resultados)} · salidas en {args.salida}")
    return 0


def cmd_evaluar(args) -> int:
    estudio, notas, resultados, _ = _cargar(args)
    etiquetas = leer_etiquetas(Path(args.etiquetas))
    ev = evaluar(notas, resultados, etiquetas)
    titulo = args.titulo or f"Evaluación sobre las {ev['n_etiquetadas']} notas etiquetadas"
    escribir_evaluacion(ev, Path(args.salida), estudio, titulo)
    for clave in ("asistente", "reglas", "modelo", "b0", "b1"):
        if clave in ev:
            m = ev[clave]
            print(f"{m['nombre']:45} exactitud {m['aciertos']:>2}/{m['n']} · candidatos perdidos "
                  f"{len(m['candidatos_perdidos'])} · costo {m['costo_ponderado']} · F1 macro {m['f1_macro']:.2f}")
    total = sum(d["aciertos"] for d in ev["por_criterio"].values())
    print(f"Criterios del asistente: {total}/{sum(d['n'] for d in ev['por_criterio'].values())}")
    if "doble_lectura" in ev:
        print("Doble lectura: " + " · ".join(f"{v} {n}" for v, n in ev["doble_lectura"]["vias"].items()))
    print(f"Informe en {Path(args.salida) / 'metricas.md'}")
    return 0 if not ev["asistente"]["candidatos_perdidos"] else 1


def cmd_aviso(args) -> int:
    _, _, resultados, _ = _cargar(args)
    for r in resultados:
        if args.paciente in (r.paciente, r.nota_id):
            print("\n".join(tarjeta_md(r)))
            return 0
    print(f"No existe {args.paciente}.", file=sys.stderr)
    return 1


def _pacientes_con_aviso(args) -> list[str]:
    _, _, resultados, _ = _cargar(args)
    return [r.paciente for r in ordenar_avisos(resultados)]


def cmd_registrar(args) -> int:
    try:
        fila = registrar(Path(args.registro), args.paciente, args.accion, args.medico, args.motivo or "",
                         _pacientes_con_aviso(args), correccion=args.corregir)
    except ErrorRegistro as e:
        print(f"No se registró: {e}", file=sys.stderr)
        return 2
    print(f"Registrado: {fila.paciente} → {fila.accion} ({fila.medico_id}, {fila.fecha_hora})")
    return 0


def cmd_estado(args) -> int:
    pacientes = _pacientes_con_aviso(args)
    for paciente, estado in estados(Path(args.registro), pacientes).items():
        print(f"{paciente:12} {estado}")
    return 0


def cmd_verificar(args) -> int:
    """Rehace la corrida guardada con la misma configuración, sin Ollama (solo caché), y compara byte a byte."""
    manifiesto = json.loads((Path(args.salida) / "manifest.json").read_text(encoding="utf-8"))
    guardado, modelo = manifiesto["salidas"], manifiesto.get("modelo")
    args.lector = "doble" if modelo else "reglas"
    estudio, _, resultados, info = _cargar(args, modelo=modelo["modelo"] if modelo else None, modo="replay")
    with tempfile.TemporaryDirectory() as tmp:
        nuevo = escribir_salidas(resultados, Path(tmp), estudio, [Path(args.notas)], info)
    distintos = [k for k in sorted(set(guardado) | set(nuevo)) if guardado.get(k) != nuevo.get(k)]
    if distintos:
        print("Las salidas guardadas NO coinciden con una corrida nueva: " + ", ".join(distintos))
        return 1
    print(f"OK: una corrida nueva ({'reglas + ' + modelo['modelo'] + ' desde la caché' if modelo else 'solo reglas'}) "
          f"reproduce byte a byte las {len(nuevo)} salidas guardadas.")
    return 0


def cmd_comparar(args) -> int:
    estudio = cargar_estudio()
    notas = leer_notas(Path(args.notas))
    etiquetas = leer_etiquetas(Path(args.etiquetas))
    cfg = cargar_config_llm()
    comp = comparar_modelos(notas, estudio, etiquetas, args.modelos or list(cfg.candidatos), cfg, args.llm)
    escribir_comparacion(comp, Path(args.salida), estudio)
    for f in comp["modelos"]:
        s, d, t = f["solo_modelo"], f["doble"], f["segundos"]
        print(f"{f['modelo']:18} solo modelo {s['aciertos']}/{s['n']} (perdidos {len(s['candidatos_perdidos'])}) · "
              f"criterios {f['criterios_modelo']['aciertos']}/{f['criterios_modelo']['n']} · descartadas "
              f"{f['lecturas_descartadas']} · doble {d['aciertos']}/{d['n']} · {t['mediana']} s/nota")
    print("Orden: " + " > ".join(comp["ranking"]))
    print(f"Informe en {Path(args.salida) / 'comparacion_modelos.md'}")
    return 0


def cmd_abrir(args) -> int:
    from .abrir import abrir
    return abrir(args.puerto, Path(args.registro))


def cmd_pantalla(args) -> int:
    from .pantalla import servir
    return servir(args.puerto, Path(args.registro))


def cmd_publicar(args) -> int:
    from .en_linea import RUTA_DEMO, publicar
    publicar()
    print(f"Demo lista en {RUTA_DEMO.name}/ ({sum(r.stat().st_size for r in RUTA_DEMO.rglob('*') if r.is_file()) / 1e6:.1f} MB)")
    return 0


def main(argv: list[str] | None = None) -> int:
    for flujo in (sys.stdout, sys.stderr):
        if hasattr(flujo, "reconfigure"):
            flujo.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="python -m asistente", description="Asistente de prescreening para EST-01.")
    p.add_argument("--notas", default=str(RUTA_NOTAS), help="CSV de notas (por defecto, el paquete oficial)")
    p.add_argument("--salida", default=str(RUTA_SALIDA), help="carpeta de salidas")
    p.add_argument("--lector", choices=["doble", "reglas"], default="doble",
                   help="doble = reglas + modelo local con adjudicación (por defecto); reglas = sin modelo")
    p.add_argument("--modelo", help="modelo de Ollama (por defecto, el de config/llm.json)")
    p.add_argument("--cache", default=str(RUTA_CACHE_LLM),
                   help="carpeta de la caché del modelo (por defecto cache_llm/; el stress-test usa una aparte)")
    p.add_argument("--llm", choices=MODOS, default="auto",
                   help="auto = caché y modelo si falta; replay = solo caché (sin Ollama); live = vuelve a llamar")
    sub = p.add_subparsers(dest="comando", required=True)
    sub.add_parser("procesar", help="procesa las notas y escribe las salidas").set_defaults(f=cmd_procesar)
    e = sub.add_parser("evaluar", help="mide contra las etiquetas, por lector y contra la regla simple")
    e.add_argument("--etiquetas", default=str(RUTA_ETIQUETAS))
    e.add_argument("--titulo", help="título del informe")
    e.set_defaults(f=cmd_evaluar)
    a = sub.add_parser("aviso", help="muestra el aviso y la evidencia de un paciente")
    a.add_argument("paciente", help="código PAC-### o nota NOTA-###")
    a.set_defaults(f=cmd_aviso)
    r = sub.add_parser("registrar", help="registra la acción del médico sobre un aviso")
    r.add_argument("paciente")
    r.add_argument("accion", choices=["visto", "acepto_evaluar", "descarto"])
    r.add_argument("--medico", required=True, help="código del médico (MED-##)")
    r.add_argument("--motivo", help="obligatorio al descartar; sin datos personales")
    r.add_argument("--corregir", action="store_true", help="permite cambiar una acción final ya registrada")
    r.add_argument("--registro", default=str(RUTA_REGISTRO))
    r.set_defaults(f=cmd_registrar)
    s = sub.add_parser("estado", help="estado de cada aviso según el registro")
    s.add_argument("--registro", default=str(RUTA_REGISTRO))
    s.set_defaults(f=cmd_estado)
    sub.add_parser("verificar", help="comprueba que las salidas guardadas se reproducen").set_defaults(f=cmd_verificar)
    for nombre, alias, f, ayuda in (("abrir", [], cmd_abrir, "enciende el LLM local y abre la pantalla en el navegador"),
                                    ("pantalla", ["flujo"], cmd_pantalla, "solo la pantalla, en http://127.0.0.1:8790")):
        pa = sub.add_parser(nombre, aliases=alias, help=ayuda)
        pa.add_argument("--puerto", type=int, default=8790)
        pa.add_argument("--registro", default=str(RUTA_REGISTRO))
        pa.set_defaults(f=f)
    sub.add_parser("publicar", help="rehace demo/, la pantalla en línea que se sube a Vercel").set_defaults(f=cmd_publicar)
    c = sub.add_parser("comparar-modelos", help="mismo arnés para cada modelo candidato")
    c.add_argument("--modelos", nargs="*", help="por defecto, los candidatos de config/llm.json")
    c.add_argument("--etiquetas", default=str(RUTA_ETIQUETAS))
    c.set_defaults(f=cmd_comparar)
    args = p.parse_args(argv)
    try:
        return args.f(args)
    except ErrorModelo as error:
        print(f"Error del modelo local: {error}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
