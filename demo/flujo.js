"use strict";
// Pestaña «Cómo funciona»: la misma nota, etapa por etapa, con los eventos de traza.trazar() y a la velocidad que se elija.
const H = 54;
const NODOS = {
  entrada:            {x: 6,   y: 123, w: 118, t: "Nota clínica", s: "entra del CSV · R1"},
  privacidad:         {x: 138, y: 123, w: 112, t: "Privacidad", s: "sella datos · R6"},
  identificador:      {x: 264, y: 123, w: 112, t: "Código PAC", s: "seudónimo · R6"},
  lector_a:           {x: 414, y: 26,  w: 346, t: "Lector A · reglas", s: "negación, tiempo, hipótesis, familiares · R2 R3", carril: "a"},
  lector_b_envio:     {x: 414, y: 220, w: 104, t: "Envío", s: "solo 127.0.0.1", carril: "b"},
  lector_b_respuesta: {x: 532, y: 220, w: 104, t: "LLM local", s: "lee y cita", carril: "b"},
  verificacion:       {x: 650, y: 220, w: 110, t: "Verificación", s: "6 controles · R3", carril: "b"},
  adjudicacion:       {x: 790, y: 123, w: 116, t: "Adjudicación", s: "5 vías · R5"},
  decision:           {x: 920, y: 26,  w: 114, t: "Decisión", s: "regla · R4"},
  aviso:              {x: 920, y: 123, w: 114, t: "Aviso", s: "≤ 60 palabras · R7"},
  salida:             {x: 920, y: 220, w: 114, t: "Médico", s: "registra · R7"},
};
const ARISTAS = [
  ["entrada", "privacidad", ""], ["privacidad", "identificador", ""], ["identificador", "lector_a", "a"], ["identificador", "lector_b_envio", "b"],
  ["lector_b_envio", "lector_b_respuesta", "b"], ["lector_b_respuesta", "verificacion", "b"], ["lector_a", "adjudicacion", "a"],
  ["verificacion", "adjudicacion", "b"], ["lector_a", "decision", "a solo-reglas"], ["adjudicacion", "decision", ""],
  ["decision", "aviso", ""], ["aviso", "salida", ""],
];
const EXPLICA = {
  entrada: ["Recibe una fila del CSV: la nota, el código del paciente, el sexo y el tipo de identificador (códigos N°231).", "R1", "asistente/datos.py · leer_notas()"],
  privacidad: ["Busca nombres, teléfonos, correos, RUT, fecha de nacimiento y direcciones, y los cambia por marcas como [NOMBRE]. Los nombres los buscan una lista, las palabras que los anuncian («Sra.», «hija») y un motor que suma y resta puntos según la palabra y sus vecinas. Solo guarda dónde estaban y por qué se taparon, nunca el valor. Todo lo que sigue lee este texto.", "R6 · CA3", "asistente/privacidad.py · sanitizar() · asistente/nombres/"],
  identificador: ["Decide qué código ve el médico. Un número de historia clínica (tipo 7, PAC-###) va tal cual; un RUN o un pasaporte se cambia por un seudónimo.", "R6 · R7", "asistente/pipeline.py · identificador_seguro()"],
  lector_a: ["Reglas deterministas: encuentran la frase de cada criterio y revisan su contexto (negación «sin insulina», tiempo «previo», hipótesis «evaluar iniciar», familiares «madre con DM2»). Las fechas imprecisas son intervalos. Una negación que no entienden nunca descarta.", "R2 · R3 · R5", "asistente/extractor.py · evaluar_criterios()"],
  lector_b_envio: ["Le manda a la IA local solo el texto sanitizado, con instrucciones fijas y un esquema JSON obligatorio. La IA no ve las reglas, ni los umbrales, ni lo que leyó el lector A.", "R6", "asistente/llm.py · LectorModelo.leer()"],
  lector_b_respuesta: ["La IA lee la nota completa y devuelve, por criterio, una cita copiada de la nota y una lectura simple (por ejemplo, insulina = usa / no usa / suspendida / se plantea / no menciona). No decide si la persona entra al estudio.", "R3", "Ollama en 127.0.0.1 · caché en cache_llm/"],
  verificacion: ["El código no le cree a la IA sin comprobar: busca la cita en la nota, revisa que no toque un dato sellado, que hable del tema y que traiga el número o la fecha. Recién ahí aplica los umbrales del estudio. Lo que no pasa se descarta.", "R3", "asistente/lector_modelo.py · interpretar()"],
  adjudicacion: ["Une las dos lecturas de cada criterio. Si coinciden, se usa la común. Si la IA entiende algo que las reglas no, su lectura completa el dato y el aviso pide confirmarlo. Si ve una exclusión que las reglas no confirman, o si leen distinto, queda para revisar: la IA nunca descarta sola.", "R5 · CA1", "asistente/adjudicacion.py · adjudicar()"],
  decision: ["Un criterio que descarta → no candidato. Si no hay, uno sin información → revisar (prioridad 2 si falta 1 dato, 3 si faltan más). Si no → posible candidato (prioridad 1).", "R4 · R5", "asistente/decision.py · decidir()"],
  aviso: ["Arma el aviso para el médico tratante: qué se cumple y qué falta, solo con el código PAC. Prueba versiones de la más completa a la más breve hasta que quepa en 60 palabras.", "R7 · CA6", "asistente/aviso.py · generar_aviso()"],
  salida: ["El aviso queda pendiente en la pestaña Médico. Ahí el médico registra si lo vio, si acepta evaluar o si descarta (con motivo). El asistente nunca contacta al paciente.", "R7", "asistente/registro.py · registrar()"],
  error: ["La etapa no pudo completarse.", "—", "—"],
};
const VIA = {
  coinciden: ["ok", "✓ coinciden"], solo_reglas: ["na", "solo reglas"], completa_modelo: ["b", "◆ lo entendió solo la IA: confirme"],
  modelo_no_descarta_solo: ["rev", "⚖ la IA no descarta sola → revisar"], discrepan: ["rev", "⚠ lecturas distintas → revisar"],
};
const CAPA = {"patrón": "formato del dato", disparador: "palabra que lo anuncia", lista: "lista de nombres frecuentes", motor: "motor de nombres"};
const VELOCIDAD = {paso: null, lento: 1300, normal: 450, rapido: 110, instantaneo: 0};

// ======================================================================= árbol (SVG)
const NS = "http://www.w3.org/2000/svg";
const svg = $("grafo");
function borde(n, lado) {
  const d = NODOS[n];
  return {izq: [d.x, d.y + H / 2], der: [d.x + d.w, d.y + H / 2], arr: [d.x + d.w / 2, d.y], aba: [d.x + d.w / 2, d.y + H]}[lado];
}
function trazo(a, b) {
  if (a === "decision" || a === "aviso") { const p = borde(a, "aba"), q = borde(b, "arr"); return `M${p[0]},${p[1]} L${q[0]},${q[1]}`; }
  if (a === "adjudicacion") { const p = borde(a, "arr"), q = borde(b, "izq"); return `M${p[0]},${p[1]} C${p[0]},${q[1]} ${p[0]},${q[1]} ${q[0]},${q[1]}`; }
  const p = borde(a, "der"), q = borde(b, "izq"), mx = (p[0] + q[0]) / 2;
  return `M${p[0]},${p[1]} C${mx},${p[1]} ${mx},${q[1]} ${q[0]},${q[1]}`;
}
const aristas = {};
for (const [a, b, clase] of ARISTAS) {
  const p = document.createElementNS(NS, "path");
  p.setAttribute("d", trazo(a, b)); p.setAttribute("class", `arista ${clase}`);
  svg.appendChild(p); aristas[`${a}>${b}`] = p;
}
for (const [x, y, texto, clase] of [[268, 198, "mismo texto sellado", ""], [268, 212, "a los dos lectores", ""], [414, 212, "La IA lee la nota por su cuenta", "de-ia"]]) {
  const r = document.createElementNS(NS, "text");
  r.setAttribute("x", String(x)); r.setAttribute("y", String(y)); r.setAttribute("class", `rotulo-svg ${clase}`); r.textContent = texto;
  svg.appendChild(r);
}
const nodosSvg = {};
for (const [id, d] of Object.entries(NODOS)) {
  const g = document.createElementNS(NS, "g");
  g.setAttribute("class", `nodo ${d.carril ? "carril-" + d.carril : ""}`); g.dataset.id = id;
  g.innerHTML = `<rect x="${d.x}" y="${d.y}" width="${d.w}" height="${H}" rx="9"></rect>
    <text x="${d.x + 10}" y="${d.y + 22}">${esc(d.t)}</text><text class="sub" x="${d.x + 10}" y="${d.y + 40}">${esc(d.s)}</text>`;
  g.addEventListener("click", () => { const e = S.ultimo[id]; if (e) mostrar(e); });
  svg.appendChild(g); nodosSvg[id] = g;
}
function crearPunto(color) {
  const c = document.createElementNS(NS, "circle");
  c.setAttribute("r", "7"); c.setAttribute("class", "dato"); c.setAttribute("fill", color); c.setAttribute("stroke", "#fff"); c.setAttribute("stroke-width", "2");
  c.style.opacity = 0; svg.appendChild(c); return c;
}
const puntoA = crearPunto("#18222d"), puntoB = crearPunto("#7c3aed");
function ubicar(punto, nodo) { const d = NODOS[nodo]; punto.setAttribute("cx", d.x + 8); punto.setAttribute("cy", d.y + H / 2); punto.style.opacity = 1; }
function recorrer(punto, clave) {
  const arista = aristas[clave];
  if (!arista) return;
  arista.classList.add("recorrida");
  punto.style.opacity = 1;
  const largo = arista.getTotalLength(), espera = VELOCIDAD[S.velocidad] ?? 600;
  const dur = espera === 0 ? 0 : Math.max(220, Math.min(700, espera * 0.8));
  if (!dur) { const pt = arista.getPointAtLength(largo); punto.setAttribute("cx", pt.x); punto.setAttribute("cy", pt.y); return; }
  const t0 = performance.now();
  (function cuadro(t) {
    const f = Math.min(1, (t - t0) / dur), e = f < .5 ? 2 * f * f : 1 - Math.pow(-2 * f + 2, 2) / 2, pt = arista.getPointAtLength(largo * e);
    punto.setAttribute("cx", pt.x); punto.setAttribute("cy", pt.y);
    if (f < 1) requestAnimationFrame(cuadro);
  })(t0);
}
// Cómo se mueve el dato entre etapas. Al bifurcar, el mismo texto sellado sale hacia los dos carriles.
function transicion(de, a) {
  if (de === a) return;
  if (de === "identificador" && a === "lector_a") {
    recorrer(puntoA, "identificador>lector_a");
    if (S.conModelo) recorrer(puntoB, "identificador>lector_b_envio");
    return;
  }
  if (de === "lector_a" && a === "lector_b_envio") return;   // el punto B ya espera en «Envío» desde la bifurcación
  if (de === "verificacion" && a === "adjudicacion") {
    recorrer(puntoA, "lector_a>adjudicacion"); recorrer(puntoB, "verificacion>adjudicacion");
    setTimeout(() => puntoB.style.opacity = 0, Math.max(250, (VELOCIDAD[S.velocidad] ?? 600) * 0.8));
    return;
  }
  if (a === "decision" && de !== "adjudicacion") { puntoB.style.opacity = 0; aristas["lector_a>decision"].classList.add("visible"); recorrer(puntoA, "lector_a>decision"); return; }
  if (["lector_b_envio", "lector_b_respuesta"].includes(de)) { recorrer(puntoB, `${de}>${a}`); return; }
  recorrer(puntoA, `${de}>${a}`);
}

// ======================================================================= corazón: tarjetas
function crearTarjetas() {
  for (const c of CRITERIOS) {
    const [nombre, umbral] = INFO[c];
    const art = document.createElement("article");
    art.className = "crit"; art.dataset.c = c;
    art.innerHTML = `<header><b>${esc(nombre)}</b><small>${esc(umbral)}</small><span data-k="final"></span></header>
      <div class="linea"><span class="lector a" title="Lector A · reglas">R</span><span data-k="a" class="vacio">·</span></div>
      <div class="linea"><span class="lector b" title="Lector B · un LLM local">IA</span><span data-k="b" class="vacio">·</span>
        <span class="puntos" data-k="puntos" title="6 controles del verificador + umbral">${"<i></i>".repeat(7)}</span></div>
      <div class="via" data-k="via"></div><div class="cita-corta" data-k="cita"></div>`;
    art.addEventListener("click", () => {
      const e = S.porCriterio[c];
      enfocar(c);
      if (e) mostrar(e.adjudicacion || e.verificacion || e.lector_a);
    });
    $(INCLUSIONES.includes(c) ? "ramaInclusion" : "ramaExclusion").appendChild(art);
  }
}
crearTarjetas();
const tarjeta = (c) => document.querySelector(`.crit[data-c="${c}"]`);
const parte = (c, k) => tarjeta(c).querySelector(`[data-k="${k}"]`);
function pulsar(c) { const t = tarjeta(c); t.classList.remove("pulso"); void t.offsetWidth; t.classList.add("pulso"); }
function ponerCita(c, ev, lado) {
  const q = ev.citas[0], el = parte(c, "cita");
  el.className = `cita-corta ${q ? lado : ""}`; el.textContent = q ? `«${q.texto}»` : ""; el.title = q ? q.texto : "";
}
function ponerFinal(c, ev) {
  const t = tarjeta(c), clase = claseEstado(ev.estado, c);
  t.classList.remove("ok", "mal", "rev", "na"); t.classList.add(clase);
  parte(c, "final").innerHTML = pill(ev.estado, ev.presentacion, c).replace('class="pill', 'class="pill fuerte');
  $("convergen").querySelectorAll("i")[CRITERIOS.indexOf(c)].className = clase;
}
function lecturaModelo(lect) {
  const partes = Object.entries(lect || {}).filter(([k, v]) => k !== "cita" && v).map(([, v]) => String(v).replaceAll("_", " "));
  return partes.join(" · ") || "no menciona";
}

// ======================================================================= estado de una corrida
let S = nuevoEstado(), mostrarAlFinal = null;               // mostrarAlFinal: la etapa que se pidió ver desde la pestaña «Médico»
function nuevoEstado(previo = {}) {
  return {cola: [], ultimo: {}, porCriterio: {}, terminado: true, pausado: false, ultimaVez: 0, etapa: null, conModelo: false,
          texto: "", sanitizado: "", spans: null, marcas: [], foco: null, vista: previo.vista || "nota",
          velocidad: previo.velocidad || "normal", controlador: null, pedido: null};
}
function limpiar() {
  for (const g of Object.values(nodosSvg)) g.setAttribute("class", g.getAttribute("class").split(" ").filter(x => x === "nodo" || x.startsWith("carril")).join(" "));
  for (const p of Object.values(aristas)) p.classList.remove("recorrida", "visible");
  puntoA.style.opacity = 0; puntoB.style.opacity = 0;
  for (const c of CRITERIOS) {
    const t = tarjeta(c); t.classList.remove("ok", "mal", "rev", "na", "foco");
    for (const k of ["a", "b"]) { parte(c, k).className = "vacio"; parte(c, k).textContent = "·"; }
    parte(c, "final").innerHTML = ""; parte(c, "via").innerHTML = ""; parte(c, "cita").textContent = "";
    parte(c, "puntos").querySelectorAll("i").forEach(i => { i.className = ""; i.title = ""; });
  }
  $("convergen").innerHTML = `Inclusión ${"<i></i>".repeat(3)} · Exclusión ${"<i></i>".repeat(4)} → decisión`;
  $("veredicto").className = "tarjeta"; $("vGrande").className = "vacio"; $("vGrande").textContent = "esperando…";
  $("vPrioridad").innerHTML = ""; $("vAlertas").innerHTML = ""; $("vPantalla").style.display = "none";
  $("verMedico").disabled = true;
  $("linea").innerHTML = ""; $("detalle").innerHTML = '<div class="vacio">Procesando…</div>';
  $("nota").textContent = ""; $("nOcultos").textContent = "–"; $("espera").textContent = "";
}

async function procesar(cuerpo) {
  if (S.controlador) S.controlador.abort();
  S = nuevoEstado(S); limpiar();
  S.terminado = false; S.pedido = cuerpo;
  S.pausado = S.velocidad === "paso";
  $("pausa").disabled = false; $("paso").disabled = false; $("pausa").textContent = S.pausado ? "▶" : "⏸";
  const corrida = S;
  corrida.controlador = new AbortController();
  try {
    const r = await llamar("/api/flujo", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(cuerpo), signal: corrida.controlador.signal});
    if (!r.ok) throw new Error((await r.json()).error);
    const lector = r.body.getReader(), dec = new TextDecoder();
    let resto = "";
    for (;;) {
      const {value, done} = await lector.read();
      if (done) break;
      resto += dec.decode(value, {stream: true});
      let i;
      while ((i = resto.indexOf("\n")) >= 0) { const l = resto.slice(0, i).trim(); resto = resto.slice(i + 1); if (l) corrida.cola.push(JSON.parse(l)); }
    }
  } catch (err) {
    if (err.name !== "AbortError") corrida.cola.push({etapa: "error", titulo: "No se pudo completar", datos: {error: String(err.message || err)}, ms: 0});
  }
  corrida.terminado = true;
}

function siguiente() {
  const e = S.cola.shift();
  if (!e) return false;
  S.ultimaVez = performance.now();
  const nodo = e.etapa === "error" ? S.etapa : e.etapa;
  if (nodo && nodo !== S.etapa) {
    if (S.etapa) { nodosSvg[S.etapa]?.classList.replace("activo", "hecho"); transicion(S.etapa, nodo); }
    else ubicar(puntoA, nodo);
    S.etapa = nodo;
  }
  if (nodo && nodosSvg[nodo]) { nodosSvg[nodo].classList.remove("esperando", "hecho"); nodosSvg[nodo].classList.add("activo"); }
  S.ultimo[e.etapa] = e;
  if (e.criterio) (S.porCriterio[e.criterio] ??= {})[e.etapa] = e;
  aplicar(e); mostrar(e); anotarLinea(e);
  if (e.etapa === "salida" || e.etapa === "error") {
    nodosSvg[S.etapa]?.classList.replace("activo", "hecho");
    for (const n of ["lector_b_envio", "lector_b_respuesta", "verificacion", "adjudicacion"]) if (!S.ultimo[n]) nodosSvg[n].classList.add("saltado");
    $("pausa").disabled = true; $("paso").disabled = true;
    if (S.ultimo.decision && e.etapa === "salida") {
      mostrar(S.ultimo[mostrarAlFinal] || S.ultimo.decision); mostrarAlFinal = null; $("verMedico").disabled = false;
      if (S.pedido.texto) comparar(S.ultimo.decision.datos.resultado, S.sanitizado);
    }
  }
  return true;
}

function bucle(t) {
  const esperando = !S.cola.length && !S.terminado;
  const leyendo = esperando && S.etapa === "lector_b_envio";
  $("espera").textContent = leyendo ? "· la IA está leyendo la nota…" : esperando && S.etapa ? "· calculando…" : "";
  nodosSvg.lector_b_respuesta.classList.toggle("esperando", leyendo);
  const espera = VELOCIDAD[S.velocidad];
  if (!S.pausado && espera !== null) {
    if (espera === 0) { while (S.cola.length) siguiente(); }
    else if (S.cola.length && t - S.ultimaVez >= espera) siguiente();
  }
  requestAnimationFrame(bucle);
}
requestAnimationFrame(bucle);

// ======================================================================= aplicar cada evento
function aplicar(e) {
  const d = e.datos || {}, c = e.criterio;
  switch (e.etapa) {
    case "entrada": S.texto = d.texto_tapado; S.conModelo = d.doble_lectura; pintarNota(); break;
    case "privacidad":
      S.spans = d.datos_ocultos; S.sanitizado = d.texto_sanitizado; $("nOcultos").textContent = d.datos_ocultos.length; pintarNota(); $("nota").classList.add("recien"); break;
    case "lector_a":
      parte(c, "a").className = ""; parte(c, "a").innerHTML = pill(d.estado, d.presentacion, c);
      ponerCita(c, d, "a"); for (const q of d.citas) S.marcas.push({...q, l: "a", c});
      if (!S.conModelo) ponerFinal(c, d);
      enfocar(c); pulsar(c); break;
    case "lector_b_respuesta":                              // si el modelo no respondió, vale lo que leyeron las reglas
      if (!("origen" in d)) { S.conModelo = false; for (const k of CRITERIOS) ponerFinal(k, S.porCriterio[k].lector_a.datos); }
      break;
    case "verificacion": {
      const ev = d.evaluacion, lect = d.lectura_modelo || {}, sinCita = !(lect.cita || "").trim() || d.usada === false;
      parte(c, "b").className = "";
      parte(c, "b").innerHTML = d.usada === false ? `<span class="pill na" title="${esc(d.nota)}">${ev.estado === "no_aplica" ? "no se usa: decide el código" : esc(lecturaModelo(lect))}</span>` :
        `<span class="pill b">${esc(lecturaModelo(lect))}</span>` + (d.rechazo ? ` <span class="pill mal" title="${esc(d.rechazo)}">✗ cita rechazada</span>` : "");
      const puntos = parte(c, "puntos").querySelectorAll("i");
      if (!sinCita) {
        d.controles.forEach((k, i) => { puntos[i].className = k.ok ? "ok" : "mal"; puntos[i].title = `${k.control}: ${k.detalle}`; });
        if (d.controles.length === 6 && d.controles.every(k => k.ok)) {
          puntos[6].className = d.rechazo ? "mal" : "ok";
          puntos[6].title = d.rechazo ? `contenido: ${d.rechazo}` : "trae el dato y el código aplicó el umbral";
        }
      }
      for (const q of ev.citas) S.marcas.push({...q, l: "b", c});
      enfocar(c); pulsar(c); break;
    }
    case "adjudicacion": {
      const [clase, texto] = VIA[d.via];
      parte(c, "via").innerHTML = `<span class="pill ${clase}" title="${esc(d.descripcion_via)}">${esc(texto)}</span>`;
      ponerCita(c, d.final, d.via === "completa_modelo" ? "b" : "a");
      ponerFinal(c, d.final); pulsar(c); break;
    }
    case "decision": {
      $("veredicto").className = `tarjeta ${d.resultado}`;
      $("vGrande").className = ""; $("vGrande").textContent = ETIQUETA[d.resultado].toUpperCase();
      $("vPrioridad").innerHTML = `<span class="pill fuerte">Prioridad ${d.prioridad}</span> <span class="meta">${esc(PRIORIDAD[d.prioridad])}</span>` +
        (d.descartan.length ? `<div style="margin-top:4px">Descarta: <b>${esc(nombres(d.descartan))}</b></div>` : "") +
        (d.faltan.length ? `<div style="margin-top:4px">Falta: <b>${esc(nombres(d.faltan))}</b></div>` : "");
      $("vAlertas").innerHTML = d.alertas.length ? `<ul>${d.alertas.map(a => `<li>${esc(a)}</li>`).join("")}</ul>` : "";
      break;
    }
    case "aviso": {
      $("vPantalla").style.display = "block";
      if (!d.texto) {
        $("vPara").textContent = "Sin aviso"; $("vPalabras").textContent = "";
        $("vAviso").innerHTML = '<span class="meta">Un no candidato no genera aviso: queda en la auditoría con su motivo y su cita, por si el médico quiere revisarlo.</span>';
        $("vBarra").style.width = "0"; break;
      }
      $("vPara").textContent = `Para el médico tratante ${d.para}`;
      $("vPalabras").textContent = `${d.palabras} / ${d.limite} palabras`;
      $("vAviso").innerHTML = esc(d.texto).replace(/(Confirme [^.:]+: lo leyó solo la IA\.)/, "<mark>$1</mark>");
      $("vBarra").style.width = `${Math.min(100, 100 * d.palabras / d.limite)}%`;
      break;
    }
    case "error": $("vGrande").textContent = "sin resultado"; break;
  }
}

// ======================================================================= nota
function enfocar(c) {
  S.foco = c;
  document.querySelectorAll(".crit").forEach(t => t.classList.toggle("foco", t.dataset.c === c));
  pintarNota();
}
function pintarNota() {
  const caja = $("nota");
  if (S.vista === "modelo") {
    if (!S.sanitizado) { caja.className = "vacio"; caja.textContent = "Aparece cuando la nota pasa por Privacidad."; return; }
    caja.className = "";
    caja.innerHTML = esc(S.sanitizado).replace(/\[([A-Z_]+)\]/g, '<span class="sello">$1</span>');
    return;
  }
  if (!S.texto) return;
  caja.className = ""; caja.innerHTML = notaHtml(S.texto, S.spans, S.marcas, S.foco);
}
function anotarLinea(e) {
  const div = document.createElement("div");
  div.innerHTML = `<span class="ms">${num(e.ms)} ms</span><span>${esc(e.titulo)}</span>`;
  div.addEventListener("click", () => mostrar(e));
  $("linea").appendChild(div); $("linea").scrollTop = $("linea").scrollHeight;
}

// ======================================================================= inspector
function citas(lista, clase) { return lista.length ? lista.map(q => `<blockquote class="${clase}">«${esc(q.texto)}» <span class="meta">[${q.inicio}:${q.fin}]</span></blockquote>`).join("") : '<div class="vacio">sin cita</div>'; }
function quienLoVio(s) { return s.capa.split(" + ").map(c => CAPA[c] || c).join(" + "); }
function puntos(lista) { return lista.map(([motivo, p]) => `<div class="punto"><b>${p < 0 ? "−" : "+"}${Math.abs(p)}</b><span>${esc(motivo)}</span></div>`).join(""); }
function evalHtml(ev, clase) {
  return `<dl><dt>Estado</dt><dd>${pill(ev.estado, ev.presentacion, ev.criterio)} <span class="meta">(${esc(ev.tipo)}: «${esc(ev.estado)}»)</span></dd>
    <dt>Motivo</dt><dd>${esc(ev.motivo)}</dd>${ev.valor ? `<dt>Valor</dt><dd>${esc(ev.valor)}</dd>` : ""}${ev.cie10 ? `<dt>CIE-10</dt><dd>${esc(ev.cie10)}</dd>` : ""}</dl>${citas(ev.citas, clase)}`;
}
function mostrar(e) {
  const d = e.datos || {}, [que, regla, codigo] = EXPLICA[e.etapa] || EXPLICA.error;
  let cuerpo = "";
  switch (e.etapa) {
    case "entrada":
      cuerpo = `<dl><dt>Nota</dt><dd>${esc(d.nota_id)}</dd><dt>Médico tratante</dt><dd>${esc(d.medico_id)}</dd><dt>Sexo (N°231)</dt><dd>${esc(d.sexo)}</dd>
        <dt>Identificador (N°231)</dt><dd>${esc(d.tipo_identificador)}</dd><dt>Tamaño</dt><dd>${d.caracteres} caracteres · ${d.palabras} palabras</dd></dl>
        <div class="meta">Esta vista nunca recibe los datos personales: llegan tapados (█). El asistente sí los recibe, y lo primero que hace es sellarlos.</div>`; break;
    case "privacidad":
      cuerpo = d.datos_ocultos.length ? `<table><tr><th>Tipo</th><th>Posición</th><th>Quién lo vio y por qué</th></tr>${d.datos_ocultos.map(s => `<tr><td><span class="pill">${esc(s.tipo)}</span></td><td>[${s.inicio}:${s.fin}]</td><td>${esc(quienLoVio(s))}${puntos(s.por_que)}</td></tr>`).join("")}</table>`
        : '<div class="meta">Esta nota no trae datos personales.</div>';
      if (d.dejadas_a_la_vista.length) cuerpo += `<details><summary>Palabras que el motor revisó y dejó a la vista (${d.dejadas_a_la_vista.length})</summary><div class="meta">Desde +2 es nombre y hasta −2 es palabra común; entre medio es duda, y con mayúscula se tapa.</div>
        <table>${d.dejadas_a_la_vista.map(p => `<tr><td><b>${esc(p.palabra)}</b></td><td>${p.puntos}</td><td>${puntos(p.por_que)}</td></tr>`).join("")}</table></details>`;
      cuerpo += `<details open><summary>Texto que leen los dos lectores</summary><pre>${esc(d.texto_sanitizado)}</pre></details>`; break;
    case "identificador":
      cuerpo = `<dl><dt>Código para el aviso</dt><dd><b>${esc(d.paciente)}</b></dd>${d.alerta ? `<dt>Alerta</dt><dd>${esc(d.alerta)}</dd>` : ""}</dl><div class="meta">${esc(d.regla)}</div>`; break;
    case "lector_a": cuerpo = evalHtml(d, "a"); break;
    case "lector_b_envio":
      cuerpo = `<dl><dt>Modelo</dt><dd>${esc(d.modelo)}</dd><dt>Servidor</dt><dd>${esc(d.servidor)} (este equipo)</dd><dt>Origen</dt><dd>${esc(d.origen)}</dd>
        <dt>Versión del prompt</dt><dd><code>${esc(d.version_prompt)}</code></dd><dt>Opciones</dt><dd><code>${esc(JSON.stringify(d.opciones))}</code></dd>
        <dt>Temas pedidos</dt><dd>${d.temas_del_esquema.map(esc).join(", ")}</dd></dl>
        <details><summary>Texto exacto enviado (sellado)</summary><pre>${esc(d.texto_enviado)}</pre></details>
        <details><summary>Instrucciones fijas de la IA</summary><pre>${esc(d.instrucciones)}</pre></details>`; break;
    case "lector_b_respuesta":
      cuerpo = d.error && !d.respuesta ? `<span class="pill mal">${esc(d.error)}</span>` :
        `<dl><dt>Leyó</dt><dd>${esc(S.ultimo.lector_b_envio?.datos.modelo)}, ${d.origen === "en vivo" ? "en vivo" : "lectura grabada"}</dd><dt>Tardó</dt><dd>${d.segundos != null ? num(d.segundos) + " s" : "—"}</dd></dl>
        ${d.respuesta ? `<table><tr><th>Criterio</th><th>Frase que copió de la nota</th><th>Qué entendió</th></tr>${CRITERIOS.map(c => { const r = d.respuesta[c] || {}; return `<tr><td>${esc(INFO[c][0])}</td><td>${r.cita ? `«${esc(r.cita)}»` : "—"}</td><td>${esc(lecturaModelo(r))}</td></tr>`; }).join("")}</table>` : ""}
        <details ${d.respuesta ? "" : "open"}><summary>Respuesta tal cual (JSON)</summary><pre>${esc(JSON.stringify(d.respuesta, null, 2))}</pre></details>`; break;
    case "verificacion":
      cuerpo = `<div class="meta">Lo que dijo la IA</div><pre>${esc(JSON.stringify(d.lectura_modelo, null, 2))}</pre>
        ${d.usada === false ? `<p><span class="pill na">${esc(d.nota)}</span></p>` : '<div class="meta">Controles del código sobre la cita</div>'}${d.controles.map(k => `<div class="control ${k.ok ? "ok" : "mal"}"><span class="icono">${k.ok ? "✓" : "✗"}</span><span><b>${esc(k.control)}</b> · ${esc(k.detalle)}</span></div>`).join("")}
        ${d.rechazo ? `<p><span class="pill mal">Lectura descartada: ${esc(d.rechazo)}</span></p>` : ""}
        <div class="meta" style="margin-top:8px">Cómo queda (los umbrales los aplica el código)</div>${evalHtml(d.evaluacion, "b")}`; break;
    case "adjudicacion":
      cuerpo = `<table><tr><th></th><th>Estado</th><th>¿A favor?</th><th>¿Descarta?</th></tr>
        <tr><td><span class="pill a">Reglas</span></td><td>${pill(d.reglas, "", e.criterio)}</td><td>${d.reglas_favorable ? "sí" : "no"}</td><td>${d.reglas_desfavorable ? "sí" : "no"}</td></tr>
        <tr><td><span class="pill b">IA</span></td><td>${pill(d.modelo, "", e.criterio)}</td><td>${d.modelo_favorable ? "sí" : "no"}</td><td>${d.modelo_desfavorable ? "sí" : "no"}</td></tr></table>
        <p><b>Vía:</b> <code>${esc(d.via)}</code>: ${esc(d.descripcion_via)}.</p><div class="meta">Resultado del criterio</div>${evalHtml(d.final, d.via === "completa_modelo" ? "b" : "a")}`; break;
    case "decision":
      cuerpo = `<p style="font-size:17px"><b>${esc(d.etiqueta)}</b> · prioridad ${d.prioridad}</p>
        <table>${CRITERIOS.map(c => `<tr><td>${esc(INFO[c][0])}</td><td>${pill(d.estados[c], "", c)}</td><td>${d.descartan.includes(c) ? '<span class="pill mal">descarta</span>' : d.faltan.includes(c) ? '<span class="pill rev">falta</span>' : ""}</td></tr>`).join("")}</table>
        <p class="meta">${esc(d.regla)}</p>`; break;
    case "aviso":
      cuerpo = d.texto ? `<dl><dt>Para</dt><dd>médico tratante ${esc(d.para)}</dd><dt>Palabras</dt><dd>${d.palabras} de ${d.limite}</dd>${d.por_modelo.length ? `<dt>Pide confirmar</dt><dd>${d.por_modelo.map(c => esc(INFO[c][0])).join(", ")} (lo leyó solo la IA)</dd>` : ""}</dl>
        <details open><summary>Versiones probadas, de la más completa a la más breve</summary>${d.versiones.map(v => `<blockquote class="${v.elegida ? "aviso" : ""}">${v.elegida ? "<b>✓ elegida</b> · " : ""}${v.palabras} palabras · ${esc(v.texto)}</blockquote>`).join("")}</details>`
        : '<p>Un no candidato no genera aviso: queda en la auditoría.</p>'; break;
    case "salida":
      cuerpo = `<dl><dt>Estado del aviso</dt><dd>${esc(d.estado_registro)}</dd><dt>Acciones del médico</dt><dd>${d.acciones_posibles.map(esc).join(" · ") || "—"}</dd>
        <dt>Se escribe en</dt><dd>${d.archivos.map(a => `<code>${esc(a)}</code>`).join(", ")}</dd><dt>Doble lectura</dt><dd>${d.doble_lectura ? "sí" : "no (solo reglas)"}</dd>
        <dt>Lecturas descartadas</dt><dd>${d.lecturas_descartadas.length ? d.lecturas_descartadas.map(esc).join("<br>") : "ninguna"}</dd><dt>Tiempo total</dt><dd>${num(d.total_ms)} ms</dd></dl>`; break;
    default: cuerpo = `<pre>${esc(JSON.stringify(d, null, 2))}</pre>`;
  }
  $("detalle").innerHTML = `<div class="titulo">${esc(e.titulo)}</div><div class="meta">etapa <code>${esc(e.etapa)}</code>${e.criterio ? ` · criterio <code>${esc(e.criterio)}</code>` : ""} · ${num(e.ms)} ms</div>
    <div class="explica"><div><b>Qué hace</b> ${esc(que)}</div><div><b>Regla</b> ${esc(regla)}</div><div><b>Código</b> <code>${esc(codigo)}</code></div></div>${cuerpo}`;
  for (const [id, g] of Object.entries(nodosSvg)) g.classList.toggle("inspeccionado", id === e.etapa);
  $("tInspector").scrollTop = 0;
}

// ======================================================================= controles
function llenarNotas() {
  $("nota_id").innerHTML = catalogo.fuentes[$("fuente").value].notas.map(n => `<option value="${esc(n.id)}">${esc(n.id)}${n.resultado_real ? " · real: " + esc(n.resultado_real.replace("_", " ")) : ""}${n.que_prueba ? " · " + esc(n.que_prueba) : ""}</option>`).join("");
}
$("fuente").addEventListener("change", llenarNotas);
$("procesar").addEventListener("click", () => procesar({fuente: $("fuente").value, nota_id: $("nota_id").value, modelo: $("modelo").value, modo: $("modo").value}));
$("verEditor").addEventListener("click", () => abrirEditor(!E.abierto.flujo));
$("verMedico").addEventListener("click", () => verEnMedico(S.pedido));
function alternarPausa() { if ($("pausa").disabled) return; S.pausado = !S.pausado; $("pausa").textContent = S.pausado ? "▶" : "⏸"; }
function unPaso() { if ($("paso").disabled) return; S.pausado = true; $("pausa").textContent = "▶"; siguiente(); }
$("pausa").addEventListener("click", alternarPausa);
$("paso").addEventListener("click", unPaso);
$("velocidad").addEventListener("click", (ev) => {
  const v = ev.target.dataset.v; if (!v) return;
  S.velocidad = v; document.querySelectorAll("#velocidad button").forEach(b => b.classList.toggle("activo", b.dataset.v === v));
  if (v === "paso") { S.pausado = true; $("pausa").textContent = "▶"; } else if (S.pausado) { S.pausado = false; $("pausa").textContent = "⏸"; }
});
$("vista").addEventListener("click", (ev) => {
  const v = ev.target.dataset.v; if (!v) return;
  S.vista = v; document.querySelectorAll("#vista button").forEach(b => b.classList.toggle("activo", b.dataset.v === v)); pintarNota();
});
document.addEventListener("keydown", (ev) => {           // solo mientras avanza una nota en esta pestaña
  if (pestana() !== "flujo" || $("paso").disabled || ["INPUT", "TEXTAREA", "SELECT", "BUTTON"].includes(ev.target.tagName)) return;
  if (ev.key === " ") { ev.preventDefault(); alternarPausa(); }
  if (ev.key === "ArrowRight") { ev.preventDefault(); unPaso(); }
});
limpiar();
$("detalle").innerHTML = '<div class="vacio">Pulse «Ver paso a paso» o «Procesar». Después, haga clic en una caja del árbol para ver qué hizo esa etapa.</div>';

// ======================================================================= inicio de la página
async function iniciar() {
  try {
    catalogo = await pedir("/api/notas"); await cargarPacientes();
  } catch (error) { $("ficha").innerHTML = `<p class="error" role="alert">${esc(error.message)}</p>`; return; }
  pintarIA(); if (!catalogo.en_linea) vigilarIA();
  if (catalogo.en_linea) for (const id of ["modelo", "modo"]) $(id).closest("label").hidden = true;       // en la demo no hay qué elegir
  $("fuente").innerHTML = Object.entries(catalogo.fuentes).map(([k, v]) => `<option value="${esc(k)}">${esc(v.nombre)}</option>`).join("");
  $("modelo").innerHTML = catalogo.modelos.map(m => `<option value="${esc(m.nombre)}" ${m.elegido ? "selected" : ""} ${m.en_cache ? "" : "disabled"}>${esc(m.nombre)}${m.elegido ? " (elegido)" : ""}</option>`).join("");
  llenarNotas(); llenarOpciones(); cambiarPestana(pestanaDelEnlace());
}
document.querySelector("[role=tablist]").addEventListener("click", (ev) => { if (ev.target.dataset.pestana) cambiarPestana(ev.target.dataset.pestana); });
document.querySelector("[role=tablist]").addEventListener("keydown", (ev) => {
  if (ev.key !== "ArrowRight" && ev.key !== "ArrowLeft") return;
  ev.stopPropagation(); cambiarPestana(pestana() === "medico" ? "flujo" : "medico"); $(PESTANAS[pestana()][0]).focus();
});
window.addEventListener("popstate", () => cambiarPestana(pestanaDelEnlace()));
iniciar();
