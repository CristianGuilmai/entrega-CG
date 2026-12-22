"use strict";
// Demo en línea: esta página no tiene servidor. Lo que en la versión local contesta pantalla.py se contesta aquí.
// - Las notas de las bases y las variantes ya vienen evaluadas en datos/, sin datos personales.
// - Una nota al azar o propia la lee el asistente dentro del navegador (trabajador.js).
const bajados = {}, esperan = new Map();
let turno = 0, averiado = false;

const bajar = (nombre) => (bajados[nombre] ??= fetch(`datos/${nombre}.json`).then((r) => (r.ok ? r.json() : Promise.reject(new Error(nombre)))));
const contestar = (codigo, texto) => new Response(texto, {status: codigo});
const noCargo = () => contestar(503, JSON.stringify({error: "El asistente no pudo cargarse en este navegador. Las notas de las bases se pueden ver igual; para probar otra, corra el proyecto en su equipo."}));

// Arriba a la derecha se ve si el asistente ya cargó.
const estado = (texto) => { $("estadoOllama").textContent = `Demo en línea · datos ficticios · ${texto}`; };
estado("cargando el asistente…");

const trabajador = new Worker("trabajador.js");
trabajador.onmessage = ({data: {id, codigo, texto, cargado}}) => {
  if (cargado) estado("asistente listo");
  else if (cargado === false) trabajador.onerror();
  else { esperan.get(id)?.(contestar(codigo, texto)); esperan.delete(id); }
};
trabajador.onerror = () => { averiado = true; estado("el asistente no cargó"); for (const terminar of esperan.values()) terminar(noCargo()); esperan.clear(); };
const preguntar = (ruta, cuerpo) => (averiado ? noCargo() : new Promise((terminar) => { esperan.set(++turno, terminar); trabajador.postMessage({id: turno, ruta, cuerpo}); }));

llamar = async (ruta, opciones) => {
  const cuerpo = opciones?.body || "", pedido = cuerpo ? JSON.parse(cuerpo) : {};
  try {
    if (ruta === "/api/notas" || ruta === "/api/pacientes") return contestar(200, JSON.stringify(await bajar(ruta.slice(5))));
    if (pedido.nota_id) {
      const {eventos, ficha} = (await bajar("flujos"))[`${pedido.fuente}:${pedido.nota_id}`];
      return contestar(200, ruta === "/api/flujo" ? eventos.map((e) => `${JSON.stringify(e)}\n`).join("") : JSON.stringify(ficha));
    }
  } catch { return contestar(503, JSON.stringify({error: "No se pudieron bajar los datos de la demo. Revise su conexión y recargue la página."})); }
  return preguntar(ruta, cuerpo);
};
