"use strict";
// Nota nueva: elegir un caso, pedir una al azar o escribirla. Es un solo editor y se muda a la pestaña que está abierta.
const E = {abierto: {medico: false, flujo: true}, origen: null, numero: 0, usados: 0, bien: 0, total: 0, sexoElegido: false};

function ubicarEditor() {
  const p = pestana();
  $(p === "flujo" ? "anclaFlujo" : "anclaMedico").append($("editor"));
  $("editor").hidden = !E.abierto[p];
  $("evaluar").textContent = p === "flujo" ? "▶ Ver paso a paso" : "Evaluar esta nota";
  if (p === "flujo" && !$("texto").value && catalogo.ejemplos.length) ponerCaso(catalogo.ejemplos[0].clave);
}
function abrirEditor(si) { E.abierto[pestana()] = si; ubicarEditor(); if (si) $("editor").scrollIntoView({block: "nearest"}); }

function llenarOpciones() {
  const opcion = (valor, texto) => `<option value="${esc(valor)}">${esc(texto)}</option>`;
  const reales = Object.fromEntries((catalogo.fuentes.oficial?.notas || []).map((n) => [n.id, n.resultado_real]));
  const bases = [...M.pacientes].sort((a, b) => a.nota_id.localeCompare(b.nota_id));
  $("elegir").innerHTML = opcion("", "Elegir un caso…") +
    `<optgroup label="Casos que muestran algo">${catalogo.ejemplos.map((c) => opcion(`caso:${c.clave}`, c.titulo)).join("")}</optgroup>` +
    `<optgroup label="Notas de las bases (datos personales ya ocultos)">${bases.map((p) => opcion(`bases:${p.nota_id}`, `${p.nota_id} · ${p.sexo}, ${p.edad || "sin edad"}${reales[p.nota_id] ? " · etiquetada" : ""}`)).join("")}</optgroup>`;
  $("sexo").innerHTML = Object.entries(catalogo.sexos).map(([k, v]) => opcion(k, `${k} = ${v.toLowerCase()}`)).join("");
  $("sexo").value = "2";
}

// origen: de dónde salió el texto y cuál es su respuesta correcta. Es null si la nota es propia o si se cambió.
function poner(texto, sexo, origen, ayuda) {
  $("texto").value = texto; $("sexo").value = sexo;
  E.origen = origen; E.numero = 0; E.sexoElegido = false;
  $("queMuestra").textContent = ayuda; $("comparacion").innerHTML = "";
}
function ponerCaso(clave) {
  const c = catalogo.ejemplos.find((x) => x.clave === clave);
  poner(c.texto, c.sexo, {esperado: c.esperado}, c.muestra);
  $("elegir").value = `caso:${clave}`;
}
function ponerDeLasBases(id) {
  const f = M.pacientes.find((p) => p.nota_id === id), real = catalogo.fuentes.oficial.notas.find((n) => n.id === id).resultado_real;
  poner(f.texto_sanitizado, f.sexo_codigo, real ? {esperado: real} : null,
        (real ? "Las bases traen su respuesta. " : "Las bases no traen su respuesta. ") + "Cambie un dato, por ejemplo la HbA1c, y evalúela otra vez.");
  $("elegir").value = `bases:${id}`;
}
async function ponerAlAzar() {
  const n = await pedir("/api/azar");
  poner(n.texto, n.sexo, {esperado: n.esperado, porque: n.porque, semilla: n.semilla, personales: n.datos_personales},
        `Nota inventada n.º ${num(n.semilla)}. El generador sabe la respuesta correcta; el asistente no la ve.`);
  $("elegir").value = "";
}

async function evaluarNota() {
  const texto = $("texto").value.trim();
  if (!texto) { $("queMuestra").textContent = "Escriba una nota, elija un caso o pida una al azar."; $("texto").focus(); return; }
  if (!E.numero) E.numero = (E.usados++ % 299) + 1;                    // la misma nota, corregida, conserva su número
  const flujo = pestana() === "flujo", enVivo = flujo && $("modo").value === "live";
  const pedido = {texto, sexo: $("sexo").value, numero: E.numero, modo: !$("conIA").checked ? "reglas" : enVivo ? "live" : "auto"};
  $("comparacion").innerHTML = "";
  if (flujo) procesar({...pedido, modelo: $("modelo").value}); else await evaluarEnMedico(pedido);
}
// La respuesta del asistente frente a la correcta, y si quedó algún dato personal a la vista.
function comparar(resultado, sanitizado) {
  const o = E.origen, partes = [];
  if (o?.esperado) {
    const bien = o.esperado === resultado;
    if (o.semilla && !o.contada) { o.contada = true; E.total++; if (bien) E.bien++; }
    partes.push(`<b class="${bien ? "ok" : "mal"}">${bien ? "✓ Acertó" : "✗ No acertó"}</b> La respuesta correcta es «${esc(ETIQUETA[o.esperado].toLowerCase())}»${o.porque ? `: ${esc(o.porque)}` : ""}.`);
  }
  if (o?.personales?.length) {
    const quedan = o.personales.some((p) => sanitizado.includes(p));
    partes.push(quedan ? '<b class="mal">Un dato personal quedó a la vista.</b>' : "Traía datos personales y ninguno quedó a la vista.");
  }
  if (o?.semilla) partes.push(`<span class="meta">Van ${E.bien} de ${E.total} al azar.</span>`);
  $("comparacion").innerHTML = partes.join(" ");
}
function notaCambiada() {
  if (E.origen) $("queMuestra").textContent = "Cambió la nota: la respuesta correcta puede ser otra, así que ya no se compara.";
  E.origen = null; $("comparacion").innerHTML = ""; $("elegir").value = "";
}

$("elegir").addEventListener("change", async () => {
  const [tipo, id] = $("elegir").value.split(":");
  if (!tipo) return;
  (tipo === "caso" ? ponerCaso : ponerDeLasBases)(id); await evaluarNota();
});
$("alAzar").addEventListener("click", async () => {
  $("queMuestra").textContent = "Inventando una nota…";
  try { await ponerAlAzar(); await evaluarNota(); } catch (error) { $("queMuestra").textContent = error.message; }
});
$("vaciar").addEventListener("click", () => { poner("", "2", null, ""); $("elegir").value = ""; $("texto").focus(); });
// En la ficha real el sexo viene en su propio campo (N°231). Al escribir a mano se propone el que dice el texto.
$("texto").addEventListener("input", () => {
  const t = $("texto").value, mujer = /\b(mujer|femenin[ao]|sra|srta|embarazada)\b/i.test(t), hombre = /\b(hombre|var[oó]n|masculino|sr)\b/i.test(t);
  if (!E.sexoElegido && mujer !== hombre) $("sexo").value = mujer ? "2" : "1";
  notaCambiada();
});
$("sexo").addEventListener("change", () => { E.sexoElegido = true; notaCambiada(); });
$("evaluar").addEventListener("click", evaluarNota);
$("conIA").addEventListener("change", () => { pintarIA(); if ($("texto").value.trim()) evaluarNota(); });      // la misma nota, con y sin la IA
$("cerrarEditor").addEventListener("click", () => { abrirEditor(false); if (pestana() === "medico") volverAlPaciente(); });
