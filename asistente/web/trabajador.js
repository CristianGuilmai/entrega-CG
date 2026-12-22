"use strict";
// Demo en línea: el asistente, el mismo código Python, corriendo dentro del navegador con Pyodide.
// Aquí llegan las notas al azar o propias. De la red solo se baja el programa; la nota no se envía a ninguna parte.
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.29.5/full/";
importScripts(`${PYODIDE}pyodide.js`);

// Si una de estas descargas falla, Pyodide se queda esperando sin avisar. Por eso se bajan antes: él las toma de la caché.
const PARTES = ["asistente.zip", ...["pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"].map((parte) => PYODIDE + parte)];
async function bajar(ruta) {
  const r = await fetch(ruta);
  if (!r.ok) throw new Error(`No se pudo bajar ${ruta}`);
  return r.arrayBuffer();
}
const asistente = (async () => {
  const [zip] = await Promise.all(PARTES.map(bajar));
  const py = await loadPyodide({indexURL: PYODIDE});
  py.unpackArchive(zip, "zip", {extractDir: "/proyecto"});
  py.runPython("import sys; sys.path.insert(0, '/proyecto'); from asistente.en_linea import atender");
  return py.globals.get("atender");
})();
asistente.then(() => postMessage({cargado: true}), (error) => { console.error(error); postMessage({cargado: false}); });

onmessage = async ({data: {id, ruta, cuerpo}}) => {
  let atender;
  try { atender = await asistente; } catch { return; }            // la página ya lo sabe, por cargado: false
  try {
    const par = atender(ruta, cuerpo), [codigo, texto] = par.toJs();
    par.destroy();
    postMessage({id, codigo, texto});
  } catch (error) { console.error(error); postMessage({id, codigo: 500, texto: '{"error": "El asistente falló al leer esta nota."}'}); }
};
