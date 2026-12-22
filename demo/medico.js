"use strict";
// Pestaña «Médico»: sus pacientes con aviso, la evidencia de cada uno y los botones que registran su decisión (R7).
const M = {pacientes: [], registro: {}, motivos: [], pruebas: [], sel: null, previo: null, filtro: "aviso", foco: null, cambiando: false, descartando: false};
const ESTADO = {pendiente: "Pendiente", visto: "Visto", acepto_evaluar: "Aceptó evaluar", descarto: "Descartado"};
const ICONO = {ok: "✓", mal: "✗", rev: "?", na: "–"};
const VIA_MEDICO = {
  completa_modelo: "Este dato lo leyó solo el modelo: confírmelo con la cita.",
  modelo_no_descarta_solo: "El modelo ve una posible exclusión que las reglas no confirman.",
  discrepan: "Las reglas y el modelo no leyeron lo mismo.",
};
const accionDe = (f) => (f.prueba ? f.accion : M.registro[f.paciente]) || null;
const cuando = (iso) => { const [f, h] = iso.split("T"); return `${f.split("-").reverse().join("-")} ${h.slice(0, 5)}`; };

async function cargarPacientes() {
  const d = await pedir("/api/pacientes");
  M.pacientes = d.pacientes; M.registro = d.registro; M.motivos = d.motivos;
  const medicos = [...new Set(M.pacientes.map((p) => p.medico_id))].sort();
  $("medico").innerHTML = medicos.map((m) => `<option value="${esc(m)}">${esc(m)}</option>`).join("") + '<option value="">Todos los médicos</option>';
  $("medico").value = medicos.includes("MED-03") ? "MED-03" : "";
  elegirPrimero();
}

// ======================================================================= lista
const visibles = () => M.pacientes.filter((p) => (!$("medico").value || p.medico_id === $("medico").value) && !!p.aviso === (M.filtro === "aviso"));
function elegirPrimero() { abrirPaciente(visibles()[0] || null); }
function resumen(f) {
  if (f.resultado === "no_candidato") return `${f.descartan.some((c) => INCLUSIONES.includes(c)) ? "No cumple" : "Excluye"}: ${nombres(f.descartan)}`;
  if (f.resultado === "revisar") return `Falta: ${nombres(f.faltan)}`;
  return f.criterios.filter((e) => ["hba1c", "renal"].includes(e.criterio)).map((e) => e.valor).filter(Boolean).join(" · ") || "Cumple los criterios";
}
function filaPaciente(f) {
  const a = accionDe(f), estado = !f.aviso ? "" : `<span class="chip ${a ? a.accion : "pendiente"}">${ESTADO[a ? a.accion : "pendiente"].replace(" evaluar", "")}</span>`;
  return `<button class="paciente ${f.resultado}" data-id="${esc(f.nota_id)}" aria-current="${f === M.sel}">
    <span class="fila1"><b>${esc(f.paciente)}</b>${estado}</span>
    <span>${esc(f.sexo)}, ${esc(f.edad || "sin edad")}</span><span class="meta">${esc(resumen(f))}</span></button>`;
}
function pintarLista() {
  const grupos = [["Notas de prueba", M.pruebas]], lista = visibles();
  if (M.filtro === "aviso") for (const [n, t] of [[1, "Posibles candidatos"], [2, "Revisar · falta 1 dato"], [3, "Revisar · faltan 2 o más"]]) grupos.push([t, lista.filter((p) => p.prioridad === n)]);
  else grupos.push(["No candidatos", lista]);
  const pendientes = lista.filter((p) => p.aviso && !accionDe(p)).length;
  $("cuenta").textContent = M.filtro === "aviso" ? `${lista.length} avisos, ${pendientes} sin responder` : `${lista.length} notas sin aviso`;
  $("lista").innerHTML = grupos.filter(([, fs]) => fs.length).map(([t, fs]) => `<h3>${esc(t)} <span>${fs.length}</span></h3>${fs.map(filaPaciente).join("")}`).join("");
}
const buscar = (nota_id) => M.pruebas.find((p) => p.nota_id === nota_id) || M.pacientes.find((p) => p.nota_id === nota_id);
function abrirPaciente(f) {
  Object.assign(M, {sel: f, foco: null, cambiando: false, descartando: false});
  pintarLista(); pintarFicha();
}

// ======================================================================= ficha
function accionesHtml(f) {
  const a = accionDe(f), final = a && a.accion !== "visto";
  const hecho = a ? `<p class="hecho"><b>${final ? "✓ " : ""}${ESTADO[a.accion]}</b> el ${cuando(a.fecha_hora)}${a.motivo ? `. Motivo: ${esc(a.motivo)}` : ""}${a.correccion ? " (corregido)" : ""}</p>` : "";
  if (final && !M.cambiando) return `${hecho}<button data-hacer="cambiar">Cambiar</button>`;
  if (M.descartando) return `${hecho}<form id="descarte"><label for="motivo">¿Por qué lo descarta? Sin nombres ni teléfonos.</label>
      <div class="fila"><input id="motivo" autocomplete="off" maxlength="200"><button class="principal">Descartar</button><button type="button" data-hacer="cancelar">Cancelar</button></div>
      <div class="sugerencias">${M.motivos.map((m) => `<button type="button" data-motivo="${esc(m)}">${esc(m)}</button>`).join("")}</div></form>`;
  return `${hecho}<div class="fila"><button class="principal" data-hacer="acepto_evaluar">Acepto evaluar</button><button data-hacer="descartar">Descartar…</button>
    ${a ? "" : '<button data-hacer="visto">Visto, decido después</button>'}${final ? '<button data-hacer="cancelar">Cancelar</button><span class="meta">El cambio queda anotado como corrección.</span>' : ""}</div>`;
}
function citasHtml(citas) { return citas.map((q) => `<q>${esc(q.texto)}</q>`).join(" "); }
function criterioHtml(e) {
  const clase = claseEstado(e.estado, e.criterio), falta = e.estado === "sin_info";
  const dudosa = VIA_MEDICO[e.via] ? `<div class="dudosa">${esc(VIA_MEDICO[e.via])}</div>` : "";
  return `<li class="${clase}" data-c="${e.criterio}" tabindex="0"><span class="icono" aria-hidden="true">${ICONO[clase]}</span><div>
    <div><b>${esc(INFO[e.criterio][0])}</b> <span class="meta">${esc(INFO[e.criterio][1])}</span></div>
    <div>${esc(e.motivo)}${falta && !e.citas.length ? " <b>Pida este dato.</b>" : ""}</div>${dudosa}${e.citas.length ? `<div class="citas">${citasHtml(e.citas)}</div>` : ""}</div></li>`;
}
function pintarNotaMedico() {
  const f = M.sel, marcas = f.criterios.flatMap((e) => e.citas.map((q) => ({...q, l: e.via === "completa_modelo" ? "b" : "a", c: e.criterio})));
  $("notaMedico").innerHTML = notaHtml(f.texto_tapado, f.datos_ocultos, marcas, M.foco);
  document.querySelectorAll("#ficha li[data-c]").forEach((li) => li.classList.toggle("foco", li.dataset.c === M.foco));
}
function pintarFicha() {
  const f = M.sel, caja = $("ficha");
  if (!f) { caja.innerHTML = `<p class="vacio">${E.abierto.medico ? "Elija un caso, pida una nota al azar o escriba la suya." : "No hay pacientes en esta lista."}</p>`; return; }
  const n = f.datos_ocultos.length, grupo = (t, pide, cs) => `<section><h3>${t} <small>${pide}</small></h3><ul class="criterios">${f.criterios.filter((e) => cs(e)).map(criterioHtml).join("")}</ul></section>`;
  const demo = !!catalogo.en_linea;
  const leida = f.modelo ? `Leída por las reglas y por ${esc(f.modelo)}, ${demo ? "que corrió antes en un equipo local" : "en este equipo"}.` :
    `Leída solo por las reglas${demo ? `, dentro de su navegador. Para leerla también con el modelo local, ${enSuEquipo()}` : ""}. ${f.error_modelo ? "El modelo local no respondió." : demo || catalogo.ollama || f.pedido?.modo === "reglas" ? "" : "El modelo local está apagado."}`;
  caja.innerHTML = `
    <header><div><h2>${esc(f.paciente)}</h2><p>${esc(f.sexo)}, ${esc(f.edad || "edad sin informar")}${f.cie10 ? ` · CIE-10 ${esc(f.cie10)}` : ""}</p>
      <p class="meta">${esc(f.nota_id)} · ${f.prueba ? "nota de prueba, sus respuestas no se guardan" : `médico tratante ${esc(f.medico_id)}${demo ? " · demo: su respuesta no se guarda" : ""}`} · ${n === 0 ? "no traía datos personales" : n === 1 ? "1 dato personal oculto" : `${n} datos personales ocultos`}</p></div>
      <button data-hacer="flujo">¿Cómo se decidió? →</button></header>
    <section class="alerta ${f.resultado}"><h3>${ETIQUETA[f.resultado]} <small>${f.aviso ? `aviso de ${f.aviso.palabras} palabras, máximo ${f.aviso.limite}` : "no se envía aviso"}</small></h3>
      <p>${f.aviso ? esc(f.aviso.texto) : `${f.criterios.filter((e) => f.descartan.includes(e.criterio)).map((e) => esc(e.motivo)).join(" ")} Queda en la auditoría con su cita.`}</p>
      ${f.aviso ? `<div id="acciones">${accionesHtml(f)}</div><p id="errorAccion" class="error" role="alert"></p>` : ""}</section>
    ${f.alertas.length ? `<ul class="alertas">${f.alertas.map((a) => `<li>${esc(a)}</li>`).join("")}</ul>` : ""}
    <div class="grupos">${grupo("Inclusión", "debe cumplir las 3", (e) => INCLUSIONES.includes(e.criterio))}${grupo("Exclusión", "no puede tener ninguna", (e) => !INCLUSIONES.includes(e.criterio))}</div>
    <section><h3>Nota clínica <small>toque un criterio para ver su frase</small></h3><div id="notaMedico"></div><p class="meta">${leida}</p></section>`;
  pintarNotaMedico();
}

// ======================================================================= acciones del médico
async function registrar(accion, motivo = "") {
  const f = M.sel, previa = accionDe(f);
  try {
    const fila = await pedir("/api/registrar", {paciente: f.paciente, accion, motivo, corregir: !!previa && previa.accion !== "visto", prueba: !!f.prueba});
    if (f.prueba) f.accion = fila; else M.registro[f.paciente] = fila;
    M.cambiando = M.descartando = false; pintarLista(); pintarFicha();
  } catch (error) { $("errorAccion").textContent = error.message; }
}
function verComoFunciona(f) {
  E.abierto.flujo = !!f.prueba; cambiarPestana("flujo");
  if (f.prueba) procesar(f.pedido);
  else {
    $("fuente").value = "oficial"; llenarNotas(); $("nota_id").value = f.nota_id; $("modelo").value = catalogo.modelo; $("modo").value = "replay";
    procesar({fuente: "oficial", nota_id: f.nota_id, modelo: catalogo.modelo, modo: "replay"});
  }
  $("tArbol").scrollIntoView({block: "start"});
}
// Una nota que no está en la lista (de prueba o una variante). Si ya se evaluó con el mismo número, se reemplaza.
async function evaluarEnMedico(pedido) {
  $("evaluar").disabled = true; M.sel = null; pintarLista();
  $("ficha").innerHTML = `<p class="vacio">Leyendo la nota${catalogo.ollama ? ". El modelo local puede tardar unos segundos" : catalogo.en_linea ? ". La primera vez, el asistente se carga en su navegador" : ""}…</p>`;
  try {
    const f = Object.assign(await pedir("/api/evaluar", pedido), {prueba: true, pedido, accion: null});
    M.pruebas = [f, ...M.pruebas.filter((p) => p.nota_id !== f.nota_id)].slice(0, 12);
    abrirPaciente(f);
    if (pedido.texto) comparar(f.resultado, f.texto_sanitizado);
  } catch (error) { $("ficha").innerHTML = `<p class="error" role="alert">${esc(error.message)}</p>`; }
  $("evaluar").disabled = false;
}
function verEnMedico(pedido) {
  cambiarPestana("medico");
  const f = pedido.texto ? null : buscar(pedido.nota_id);
  if (!f) return evaluarEnMedico(pedido);
  if (!f.prueba) { M.filtro = f.aviso ? "aviso" : "sin"; $("medico").value = f.medico_id; pintarFiltro(); }
  abrirPaciente(f);
}

// ======================================================================= controles
function pintarFiltro() { document.querySelectorAll("#filtro button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.v === M.filtro))); }
$("filtro").addEventListener("click", (ev) => { const v = ev.target.dataset.v; if (v) { M.filtro = v; pintarFiltro(); elegirPrimero(); } });
$("medico").addEventListener("change", elegirPrimero);
$("lista").addEventListener("click", (ev) => {
  const b = ev.target.closest("button[data-id]"); if (!b) return;
  abrirPaciente(buscar(b.dataset.id));
  if (matchMedia("(max-width: 560px)").matches) $("ficha").scrollIntoView({block: "start"});
});
$("nueva").addEventListener("click", () => { M.previo = M.sel || M.previo; abrirEditor(true); M.sel = null; pintarLista(); pintarFicha(); });
// Al cerrar el editor sin haber evaluado nada, vuelve el paciente que estaba abierto.
function volverAlPaciente() {
  if (M.sel || $("evaluar").disabled) return;
  abrirPaciente([...M.pruebas, ...visibles()].includes(M.previo) ? M.previo : visibles()[0] || null);
}
$("ficha").addEventListener("click", (ev) => {
  const li = ev.target.closest("li[data-c]"), motivo = ev.target.dataset.motivo, hacer = ev.target.dataset.hacer;
  if (li) { M.foco = M.foco === li.dataset.c ? null : li.dataset.c; pintarNotaMedico(); }
  if (motivo) { $("motivo").value = motivo; $("motivo").focus(); }
  if (hacer === "flujo") verComoFunciona(M.sel);
  else if (hacer === "acepto_evaluar" || hacer === "visto") registrar(hacer);
  else if (hacer) {
    M.descartando = hacer === "descartar"; if (hacer !== "descartar") M.cambiando = hacer === "cambiar";
    $("acciones").innerHTML = accionesHtml(M.sel); $("errorAccion").textContent = "";
    if (M.descartando) $("motivo").focus();
  }
});
$("ficha").addEventListener("submit", (ev) => { ev.preventDefault(); registrar("descarto", $("motivo").value); });
$("ficha").addEventListener("keydown", (ev) => { if (ev.key === "Enter" && ev.target.matches("li[data-c]")) ev.target.click(); });
