"use strict";
// Lo que comparten las dos pestañas: textos fijos, ayudas y la nota con sus citas resaltadas.
const CRITERIOS = ["edad", "diagnostico", "hba1c", "embarazo", "renal", "insulina", "otro_estudio"];
const INCLUSIONES = ["edad", "diagnostico", "hba1c"];
const INFO = {
  edad: ["Edad", "entre 40 y 75 años"], diagnostico: ["DM2 ≥ 1 año", "CIE-10 E11, hace 1 año o más"],
  hba1c: ["HbA1c", "entre 7,5 y 10,0 %"], embarazo: ["Embarazo", "no aplica a hombres ni a mayores de 50"],
  renal: ["VFG < 30", "función renal muy baja"], insulina: ["Insulina", "uso actual"], otro_estudio: ["Otro estudio", "en los últimos 6 meses"],
};
const ETIQUETA = {candidato: "Posible candidato", revisar: "Revisar", no_candidato: "No candidato"};
const PRIORIDAD = {1: "avisar primero", 2: "falta 1 dato", 3: "faltan 2 o más datos", 4: "sin aviso, queda en la auditoría"};
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
const num = (x) => Number(x).toLocaleString("es-CL");
const nombres = (criterios) => criterios.map((c) => INFO[c][0]).join(", ");

let catalogo = {fuentes: {}, modelos: [], ejemplos: [], sexos: {}};

function claseEstado(estado, criterio) {
  if (estado === "sin_info") return "rev";
  if (estado === "no_aplica") return "na";
  return (estado === "cumple") === INCLUSIONES.includes(criterio) ? "ok" : "mal";
}
function pill(estado, texto = "", criterio = "") { return `<span class="pill ${criterio ? claseEstado(estado, criterio) : ""}">${esc(texto || estado)}</span>`; }

// Por dónde se le habla al asistente. En la demo en línea contesta el propio navegador (en_linea.js).
let llamar = (ruta, opciones) => fetch(ruta, opciones);
const enSuEquipo = () => { const r = catalogo.en_linea?.repositorio, t = "corra el proyecto en su equipo"; return r ? `<a href="${esc(r)}#cómo-correrlo" target="_blank" rel="noopener">${t}</a>` : t; };

// Pide algo al asistente. Si falla, el error trae un mensaje que se puede mostrar tal cual.
async function pedir(ruta, cuerpo) {
  let r;
  try {
    r = await llamar(ruta, cuerpo && {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(cuerpo)});
  } catch { throw new Error("El asistente no responde. Revise que siga abierto en la consola."); }
  const datos = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(datos.error || `El asistente respondió con el error ${r.status}.`);
  return datos;
}

// La nota con las citas resaltadas. De un dato personal sellado se muestra el tipo, nunca el valor.
// sellos: null mientras la nota no pasa por Privacidad. marcas: [{inicio, fin, l: lector "a" o "b", c: criterio}].
function notaHtml(texto, sellos, marcas, foco) {
  const n = texto.length, capa = new Array(n).fill(""), enFoco = new Array(n).fill(false), sello = new Array(n).fill(null);
  for (const m of marcas) for (let i = m.inicio; i < m.fin && i < n; i++) { capa[i] = capa[i] && capa[i] !== m.l ? "ab" : m.l; if (m.c === foco) enFoco[i] = true; }
  (sellos || []).forEach((s, k) => { for (let i = s.inicio; i < s.fin; i++) sello[i] = k; });
  let html = "", i = 0;
  while (i < n) {
    if (sello[i] !== null) {
      const s = sellos[sello[i]];
      html += `<span class="sello" title="dato personal oculto${s.capa ? ` en [${s.inicio}:${s.fin}] · lo vio: ${esc(quienLoVio(s))}` : ""}">🔒 ${esc(s.tipo)}</span>`; i = s.fin; continue;
    }
    const pend = texto[i] === "█", k = capa[i], f = enFoco[i];
    let j = i + 1;
    while (j < n && sello[j] === null && (texto[j] === "█") === pend && capa[j] === k && enFoco[j] === f) j++;
    const clases = [pend ? "pend" : "", k ? `m-${k}` : "", f && k ? "foco" : ""].filter(Boolean).join(" ");
    html += clases ? `<span class="${clases}">${esc(texto.slice(i, j))}</span>` : esc(texto.slice(i, j));
    i = j;
  }
  return html;
}

// ======================================================================= pestañas
const PESTANAS = {medico: ["tabMedico", "pMedico", "#medico"], flujo: ["tabFlujo", "pFlujo", "#como-funciona"]};
const pestana = () => document.body.dataset.pestana;
function cambiarPestana(nombre) {
  if (nombre !== pestana()) scrollTo(0, 0);
  document.body.dataset.pestana = nombre;
  for (const [id, [boton, panel]] of Object.entries(PESTANAS)) {
    $(boton).setAttribute("aria-selected", String(id === nombre)); $(boton).tabIndex = id === nombre ? 0 : -1;
    $(panel).hidden = id !== nombre;
  }
  // Al entrar sin #pestaña se reemplaza la dirección: si no, el botón «atrás» volvería siempre a esta misma página.
  if (location.hash !== PESTANAS[nombre][2]) history[location.hash ? "pushState" : "replaceState"](null, "", PESTANAS[nombre][2]);
  ubicarEditor();
}
const pestanaDelEnlace = () => (location.hash === PESTANAS.flujo[2] ? "flujo" : "medico");
