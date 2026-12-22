"""Traza paso a paso: el mismo recorrido de pipeline.procesar_nota, pero contado etapa por etapa.

Sirve para ver «el corazón» del asistente con datos reales: qué entra, qué se oculta, qué lee cada lector, cómo
se verifica la lectura del modelo, cómo se adjudica cada criterio, qué se decide y qué aviso sale.

Es un generador: cada etapa se entrega apenas se calcula, así que la llamada al modelo (si no está en la caché)
se ve en tiempo real. Usa las mismas funciones que el pipeline, no una copia; un test comprueba que la decisión
final coincide con procesar_nota en todas las notas.

Privacidad (R6): ningún evento trae el valor de un dato personal. La nota se muestra «tapada»: cada carácter de un
dato personal se reemplaza por █, así las posiciones de las citas siguen sirviendo para resaltar.
"""
from __future__ import annotations

import time
from collections.abc import Iterator

from .adjudicacion import DESCRIPCION_VIA, adjudicar, desfavorable, favorable
from .aviso import _versiones, contar_palabras, generar_aviso
from .configuracion import Estudio
from .datos import Nota
from .decision import ETIQUETA_RESULTADO, decidir
from .extractor import CRITERIOS, NOMBRE_CRITERIO, Evaluacion, evaluar_criterios
from .lector_modelo import _TEMA, MAX_CITA, MIN_CITA, interpretar, localizar
from .llm import ESQUEMA, SISTEMA, VERSION_PROMPT, ErrorModelo, LectorModelo
from .nombres import cargar_motor
from .pipeline import _ALERTA_VIA, _relativa, identificador_seguro, presentar
from .privacidad import NotaSanitizada, sanitizar

ETAPAS = ("entrada", "privacidad", "identificador", "lector_a", "lector_b_envio", "lector_b_respuesta",
          "verificacion", "adjudicacion", "decision", "aviso", "salida")


def tapar(texto: str, san: NotaSanitizada) -> str:
    """La nota con cada carácter de un dato personal cambiado por █ (mismo largo: las posiciones no cambian)."""
    letras = list(texto)
    for s in san.spans:
        for i in range(s.inicio, s.fin):
            if not letras[i].isspace():
                letras[i] = "█"
    return "".join(letras)


def _dejadas_a_la_vista(texto: str, san: NotaSanitizada) -> list[dict]:
    """Palabras que el motor de nombres puntuó y no tapó, con sus motivos. No agregan nada a lo que ya se lee en el
    texto sanitizado; sirven para entender por qué «Wilson» quedó a la vista en «enfermedad de Wilson»."""
    return [{"palabra": t.texto, "puntos": t.puntaje, "por_que": t.motivos} for t in cargar_motor().analizar(texto).tokens
            if t.candidata and not any(t.inicio < s.fin and s.inicio < t.fin for s in san.spans)]


def _eval(e: Evaluacion) -> dict:
    return {"criterio": e.criterio, "nombre": NOMBRE_CRITERIO[e.criterio], "tipo": e.tipo, "estado": e.estado,
            "presentacion": presentar(e), "motivo": e.motivo, "valor": e.valor, "cie10": e.cie10,
            "citas": [{"texto": q.texto, "inicio": q.inicio, "fin": q.fin} for q in e.citas]}


def _controles(criterio: str, cita: str, nota: Nota, san: NotaSanitizada) -> list[dict]:
    """Los controles de lector_modelo._Verificador.cita, uno por uno, para mostrarlos (el veredicto real lo da
    interpretar(); esto solo explica en qué paso pasó o se cayó)."""
    pasos = []

    def paso(nombre: str, ok: bool, detalle: str) -> bool:
        pasos.append({"control": nombre, "ok": ok, "detalle": detalle})
        return ok

    cita = (cita or "").strip()
    if not paso("trae cita", bool(cita), "el modelo copió un fragmento" if cita else "cita vacía: el modelo dice que no lo menciona"):
        return pasos
    if not paso("largo ≤ 300", len(cita) <= MAX_CITA, f"{len(cita)} caracteres"):
        return pasos
    tramo = localizar(cita, san)
    if not paso("aparece en la nota", tramo is not None,
                "encontrada (exacta o con diferencias de espacios, mayúsculas o tildes)" if tramo else "no está en la nota: inventada o parafraseada"):
        return pasos
    original = san.a_original(*tramo)
    if not paso("no toca un dato personal", original is not None,
                "no se cruza con ninguna marca de dato oculto" if original else "se cruza con un dato oculto"):
        return pasos
    i, f = original
    literal = nota.texto[i:f]
    if not paso("largo ≥ 4", len(literal.strip()) >= MIN_CITA, f"«{literal}» en [{i}:{f}]"):
        return pasos
    paso("habla del tema", bool(_TEMA[criterio].search(literal)), f"regla de tema de «{criterio}»")
    return pasos


def trazar(nota: Nota, estudio: Estudio, sexos: dict[str, str], tipos: dict[str, str],
           lector: LectorModelo | None = None) -> Iterator[dict]:
    inicio = time.perf_counter()

    def ev(etapa: str, titulo: str, datos: dict, criterio: str | None = None) -> dict:
        return {"etapa": etapa, "criterio": criterio, "titulo": titulo, "datos": datos,
                "ms": round((time.perf_counter() - inicio) * 1000, 1)}

    # 1. Entrada ---------------------------------------------------------------------------------------------
    san = sanitizar(nota.texto)
    yield ev("entrada", "Entra una nota clínica", {
        "nota_id": nota.nota_id, "medico_id": nota.medico_id,
        "sexo": f"{nota.sexo_biologico_codigo} = {sexos.get(nota.sexo_biologico_codigo, 'código no válido')}",
        "tipo_identificador": f"{nota.tipo_identificador} = {tipos.get(nota.tipo_identificador, 'código no válido')}",
        "caracteres": len(nota.texto), "palabras": contar_palabras(nota.texto), "texto_tapado": tapar(nota.texto, san),
        "doble_lectura": lector is not None})

    # 2. Privacidad ------------------------------------------------------------------------------------------
    yield ev("privacidad", "Se ocultan los datos personales antes de leer", {
        "datos_ocultos": [{"tipo": s.tipo, "inicio": s.inicio, "fin": s.fin, "largo": s.fin - s.inicio, "capa": s.capa,
                           "por_que": s.por_que} for s in san.spans],
        "dejadas_a_la_vista": _dejadas_a_la_vista(nota.texto, san), "texto_sanitizado": san.texto})

    paciente, alerta_id = identificador_seguro(nota, tipos)
    yield ev("identificador", "Código del paciente para el aviso", {
        "paciente": paciente, "alerta": alerta_id,
        "regla": "Solo PAC-### de historia clínica (tipo 7) se muestra tal cual; un RUN o pasaporte se cambia por un seudónimo."})

    # 3. Lector A: reglas ------------------------------------------------------------------------------------
    reglas, alertas = evaluar_criterios(nota, san, estudio)
    for c in CRITERIOS:
        yield ev("lector_a", f"Reglas · {NOMBRE_CRITERIO[c]}", _eval(reglas[c]), c)

    # 4. Lector B: modelo local ------------------------------------------------------------------------------
    criterios, vias, rechazos, modelo = dict(reglas), {}, [], None
    if lector is not None:
        clave = lector.clave(san.texto)
        en_cache = lector.modo != "live" and lector.cache.obtener(clave) is not None
        yield ev("lector_b_envio", "Se le envía a la IA local solo el texto sanitizado", {
            "modelo": lector.modelo, "servidor": lector.config.url, "modo": lector.modo,
            "origen": f"caché ({_relativa(lector.carpeta_cache)}/)" if en_cache else "llamada en vivo a Ollama",
            "version_prompt": VERSION_PROMPT, "opciones": lector.config.opciones,
            "instrucciones": SISTEMA, "temas_del_esquema": list(ESQUEMA["properties"]), "texto_enviado": san.texto})
        try:
            lectura = lector.leer(san.texto, nota.nota_id)
        except ErrorModelo as error:
            yield ev("lector_b_respuesta", "La IA no respondió: deciden solo las reglas", {"error": str(error)})
            lector = None
        else:
            yield ev("lector_b_respuesta", "La IA responde: una cita y una lectura por criterio", {
                "respuesta": lectura.respuesta, "error": lectura.error, "segundos": lectura.segundos,
                "origen": "caché" if en_cache else "en vivo"})
            modelo, rechazos = interpretar(lectura, nota, san, estudio)
            respuesta = lectura.respuesta or {}
            for c in CRITERIOS:
                tema = respuesta.get(c) or {}
                rechazo = next((x.split(": ", 1)[1] for x in rechazos if x.startswith(f"{c}:")), None)
                # La cita solo se verifica cuando el código la usa. No la usa si decide él mismo (embarazo en un hombre
                # o en alguien de más de 50) ni si el modelo dice que la nota no lo menciona.
                if c == "embarazo" and modelo[c].estado == "no_aplica":
                    nota_uso = "El código decidió «no aplica» por sexo o edad: la lectura del modelo no se usa."
                elif rechazo is None and not modelo[c].citas:
                    nota_uso = "El modelo dice que la nota no lo menciona: no hay cita que verificar."
                else:
                    nota_uso = None
                yield ev("verificacion", f"Verificación · {NOMBRE_CRITERIO[c]}", {
                    "lectura_modelo": tema, "usada": nota_uso is None, "nota": nota_uso,
                    "controles": _controles(c, tema.get("cita", ""), nota, san) if nota_uso is None else [],
                    "rechazo": rechazo,
                    "evaluacion": _eval(modelo[c])}, c)
            # 5. Adjudicación ------------------------------------------------------------------------------------
            for c in CRITERIOS:
                criterios[c], vias[c] = adjudicar(reglas[c], modelo[c])
                yield ev("adjudicacion", f"Adjudicación · {NOMBRE_CRITERIO[c]}", {
                    "reglas": reglas[c].estado, "modelo": modelo[c].estado,
                    "reglas_favorable": favorable(reglas[c]), "reglas_desfavorable": desfavorable(reglas[c]),
                    "modelo_favorable": favorable(modelo[c]), "modelo_desfavorable": desfavorable(modelo[c]),
                    "via": vias[c], "descripcion_via": DESCRIPCION_VIA[vias[c]], "final": _eval(criterios[c])}, c)
            if lectura.respuesta is None:
                alertas.append("El modelo no entregó una lectura válida para esta nota; decidieron solo las reglas.")
            alertas += [_ALERTA_VIA[v].format(c=NOMBRE_CRITERIO[c]) for c, v in vias.items() if v in _ALERTA_VIA]
    if alerta_id:
        alertas.insert(0, alerta_id)

    # 6. Decisión --------------------------------------------------------------------------------------------
    decision = decidir(criterios)
    yield ev("decision", f"Decisión: {ETIQUETA_RESULTADO[decision.resultado]}", {
        "resultado": decision.resultado, "etiqueta": ETIQUETA_RESULTADO[decision.resultado],
        "prioridad": decision.prioridad, "descartan": list(decision.descartan), "faltan": list(decision.faltan),
        "estados": {c: criterios[c].estado for c in CRITERIOS}, "alertas": alertas,
        "sin_ia": decidir(reglas).resultado,                    # lo que habría salido con las reglas solas
        "regla": "Un criterio que descarta → no candidato. Si no, uno sin información → revisar. Si no → posible candidato. «No aplica» nunca bloquea."})

    # 7. Aviso -----------------------------------------------------------------------------------------------
    por_modelo = tuple(c for c in CRITERIOS if vias.get(c) == "completa_modelo")
    aviso = generar_aviso(paciente, nota.medico_id, estudio.codigo, decision, criterios, estudio.aviso_max_palabras,
                          por_modelo)
    versiones = []
    if decision.requiere_aviso:
        elegida = False
        for texto in _versiones(paciente, estudio.codigo, decision, criterios, por_modelo):
            n = contar_palabras(texto)
            usar = not elegida and n <= estudio.aviso_max_palabras
            elegida = elegida or usar
            versiones.append({"texto": texto, "palabras": n, "elegida": usar})
    yield ev("aviso", "Aviso al médico tratante" if aviso else "Sin aviso: queda en la auditoría", {
        "para": nota.medico_id, "texto": aviso.texto if aviso else None, "palabras": aviso.palabras if aviso else None,
        "limite": estudio.aviso_max_palabras, "versiones": versiones, "por_modelo": list(por_modelo)})

    # 8. Salida ----------------------------------------------------------------------------------------------
    yield ev("salida", "Queda registrado y espera la acción del médico", {
        "estado_registro": "pendiente" if aviso else "sin aviso (auditoría)",
        "acciones_posibles": ["visto", "acepto_evaluar", "descarto (con motivo)"] if aviso else [],
        "archivos": ["outputs/evidencia.jsonl", "outputs/resultados.csv"] + (["outputs/avisos.md", "outputs/avisos.csv"] if aviso else []),
        "lecturas_descartadas": rechazos, "doble_lectura": bool(vias), "total_ms": round((time.perf_counter() - inicio) * 1000, 1)})
