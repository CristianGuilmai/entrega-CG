# Uso: comandos, opciones, salidas y mapa del código

Todo se ejecuta desde la carpeta del proyecto. Requiere Python 3.10 o superior (probado en 3.13).

## Comandos

| Comando | Para qué |
|---|---|
| `python -m asistente procesar` | Evalúa las 60 notas y escribe `outputs/` |
| `python -m asistente evaluar` | Compara con las 30 etiquetas, con cada lector por separado y con las reglas simples; escribe `outputs/metricas.md` |
| `python -m asistente aviso PAC-313` (o `NOTA-013`) | Aviso y evidencia de un paciente, con lo que leyó cada lector |
| `python -m asistente registrar PAC-313 visto --medico MED-03` | R7: el médico vio el aviso |
| `python -m asistente registrar PAC-313 descarto --medico MED-03 --motivo "..."` | R7: descartó; el motivo es obligatorio y no puede traer datos personales |
| `python -m asistente registrar PAC-313 acepto_evaluar --medico MED-03` | R7: aceptó evaluar |
| `python -m asistente estado` | Estado de cada aviso: `pendiente`, `visto`, `acepto_evaluar` o `descarto` |
| `python -m asistente verificar` | Rehace la corrida desde la caché, sin Ollama, y comprueba que reproduce byte a byte las salidas guardadas |
| `python -m asistente comparar-modelos` | Corre cada modelo candidato con el mismo arnés y escribe `outputs/comparacion_modelos.md` |
| `python -m asistente abrir` | Lo mismo que `abrir.bat`: enciende Ollama si está cerrado, abre [la pantalla](#la-pantalla) en el navegador y, al terminar, apaga lo que encendió |
| `python -m asistente pantalla` | Solo la pantalla, en `http://127.0.0.1:8790`, sin encender Ollama. Los dos comandos aceptan `--puerto` y `--registro`, el archivo donde anota |
| `python -m asistente publicar` | Rehace `demo/`, [la pantalla en línea](#la-demo-en-línea) |

## La pantalla

**La señal de arriba** dice si la IA está leyendo. Cambia sola, sin recargar la página, y al tocarla explica qué hacer:

| Señal | Qué significa |
|---|---|
| Funcionando con LLM local | Ollama está abierto y tiene el modelo: la IA lee en vivo cada nota nueva |
| Falta descargar el LLM local | Ollama está abierto, pero sin el modelo |
| LLM local apagado | Ollama está cerrado: una nota nueva la leen solo las reglas |
| IA: lecturas grabadas | Es [la demo en línea](#la-demo-en-línea) |

**Pestaña «Médico».** Parte con los avisos de `MED-03`; en «Médico tratante» se elige otro, o todos.

- El cuadro «La IA leyó esta nota» dice cuántas de sus citas se comprobaron, qué entendió que las reglas no y, si cambia, en qué habría quedado el paciente sin ella. «Ver qué respondió la IA» muestra su respuesta completa.
- Junto a cada criterio, una marca dice si la IA coincidió con las reglas (`IA ✓`), lo leyó sola, no coincidió o no aportó.
- Al tocar un criterio se marca su frase en la nota.
- «Acepto evaluar», «Descartar» y «Visto» anotan en `registro/acciones_medico.csv`, el mismo archivo que usa el comando `registrar` y con las mismas reglas: el motivo de un descarte no puede traer datos personales, y un cambio de decisión queda como corrección. Para empezar de cero, borra ese archivo.
- «¿Cómo se decidió?» abre la misma nota en la otra pestaña.

**Pestaña «Cómo funciona».** Procesa una nota y muestra cada etapa en un árbol, a la velocidad que elijas. Al hacer clic en una caja, el inspector muestra sus datos: por qué se tapó cada nombre, qué dijo cada lector, qué controles pasó la cita. También deja comparar los 3 modelos.

**Nota nueva**, en las dos pestañas, tiene cuatro formas de llenarse:

| Forma | Qué trae |
|---|---|
| Un caso elegido | 9 notas que muestran algo: frases que solo entiende la IA, nombres raros, un dato que falta, una contradicción, una orden escondida |
| Una nota de las bases | Cualquiera de las 60, con los datos personales ya ocultos, para cambiarle algo y evaluarla otra vez |
| Al azar | Una nota inventada. El generador sabe la respuesta y la pantalla dice si el asistente acertó |
| A mano | La que escribas |

- Al quitar la marca «Con la IA», la misma nota la leen solo las reglas. Así se ve la diferencia.
- La respuesta a una nota de prueba no se guarda en el registro.
- Los casos y las notas de las bases ya traen la lectura del modelo. Las demás las lee Ollama si está encendido; si no, solo las reglas, y la pantalla lo dice.
- La pantalla solo se puede abrir desde este equipo, y otra página web no puede hablar con ella. Lo que el modelo lee en vivo se guarda, con los datos personales ya ocultos, en una carpeta temporal (`asistente_flujo_cache`) y no en `cache_llm/`.
- Si cambias un caso de [`ejemplos.py`](../asistente/ejemplos.py), rehaz su lectura con Ollama encendido: `python -m asistente.ejemplos`.

## La demo en línea

Está en [entrega-cg.vercel.app](https://entrega-cg.vercel.app). Es la misma pantalla como página estática, sin servidor: lo publicado es la carpeta [`demo/`](../demo/). La arma `python -m asistente publicar`, y un test avisa si quedó vieja.

| Nota | Quién la lee en la demo |
|---|---|
| Las 60 de las bases, las 7 variantes y los 9 casos | Las reglas y la IA, que ya las leyó antes en un equipo local |
| Al azar o escrita a mano | Solo las reglas, dentro del navegador. La página enlaza los pasos para que [la lea la IA en su equipo](../README.md#pruebe-la-ia-en-su-equipo) |

- **La nota no sale del navegador.** La lee este mismo código Python, que ahí corre con [Pyodide](https://pyodide.org). De internet solo se baja el programa: unos 5 MB, una vez.
- **Las notas originales del paquete no se publican,** porque traen datos personales. Se muestran con los datos ya ocultos.
- **Las respuestas del médico no se guardan.** Se validan con las mismas reglas y se pierden al recargar.
- **Si una red bloquea la descarga de Python,** la página lo dice y las notas de las bases se siguen viendo.

**Para verla en tu equipo,** corre esto y abre `http://127.0.0.1:8792`:

```powershell
python -m http.server 8792 --bind 127.0.0.1 --directory demo
```

**Para publicar una copia en Vercel,** importa el repositorio y pulsa «Deploy». No hay nada que configurar: [`vercel.json`](../vercel.json) indica que se publica solo `demo/` y agrega las cabeceras de seguridad. La dirección del repositorio va en [`config/demo.json`](../config/demo.json); después hay que correr `publicar` otra vez, para que la página enlace estas instrucciones.

**Por qué la demo no usa un modelo en la nube,** como los que ofrece gratis Groq. Las bases lo permiten si la nota va sin datos personales. Se descartó por tres razones:

- **Privacidad.** Ningún detector ve todos los nombres, y con un modelo externo el que se escape sale del equipo.
- **La clave.** En una página pública quedaría a la vista de cualquiera, o cada visitante tendría que poner la suya.
- **La medición.** Groq no ofrece `gemma4:12b` (revisado el 22-12-2026). Leería otro modelo, y las cifras de este proyecto no valdrían para él.

## Opciones globales

Van antes del comando, por ejemplo `python -m asistente --lector reglas procesar`.

| Opción | Para qué |
|---|---|
| `--lector reglas` | Solo reglas, sin modelo (unos 4 ms por nota) |
| `--llm replay` | Solo caché: nunca llama al modelo y falla si falta una lectura |
| `--cache CARPETA` | Guarda la caché del modelo en otra carpeta. El *stress-test* usa `stress/cache_ronda1/` para no tocar `cache_llm/` |
| `--llm live` | Vuelve a llamar al modelo y actualiza la caché |
| `--modelo NOMBRE` | Otro modelo de Ollama (por defecto, el de [`config/llm.json`](../config/llm.json)) |

## Leer notas nuevas con la IA

Las lecturas de las 60 notas ya están en `cache_llm/`, así que **para revisar la entrega no hace falta instalar nada**. La IA solo se llama si falta una lectura, por ejemplo con notas nuevas.

**Una nota, en la pantalla.** Es lo más simple: [`abrir.bat`](../README.md#pruebe-la-ia-en-su-equipo) deja todo listo.

**Un archivo de notas, en la consola.** Tiene que tener las mismas columnas que las notas del paquete, y Ollama tiene que estar abierto (probado con 0.40.25) y con el modelo:

```powershell
ollama pull gemma4:12b
```

```powershell
python -m asistente --notas mis_notas.csv --salida outputs/mis_notas --cache cache_mis_notas procesar
```

## Salidas

Están en [`outputs/`](../outputs/), ya generadas.

| Archivo | Contenido |
|---|---|
| [`avisos.md`](../outputs/avisos.md) | Avisos por prioridad con su tabla de evidencia (qué leyó cada lector), más la auditoría de los no candidatos |
| [`resultados.csv`](../outputs/resultados.csv) | Una fila por nota: resultado, prioridad, los 7 estados, CIE-10, códigos N°231, alertas y desacuerdos entre lectores |
| [`evidencia.jsonl`](../outputs/evidencia.jsonl) | Por nota y criterio: estado, motivo, citas `{texto, inicio, fin}` y la lectura de cada lector; de los datos personales solo `{tipo, inicio, fin}` |
| [`metricas.md`](../outputs/metricas.md) | Evaluación completa, con cada lector por separado |
| [`comparacion_modelos.md`](../outputs/comparacion_modelos.md) | Los 3 modelos candidatos con el mismo arnés |
| [`redacciones/`](../outputs/redacciones/) | Evaluación sobre 55 notas con frases que nadie previó: [cuánto aporta la IA](validacion.md#redacciones-que-nadie-previó) |
| [`variantes_ia2/`](../outputs/variantes_ia2/) | Evaluación sobre 7 variantes difíciles que el paquete no trae |
| [`stress_ronda1/`](../outputs/stress_ronda1/) | Avisos y evaluación de las 25 notas a ciegas, después de corregir |
| [`manifest.json`](../outputs/manifest.json) | sha256 de entradas y salidas, y el modelo exacto que leyó: digest, versión del prompt y huella de sus respuestas |

## Mapa del código

| Módulo | Qué hace |
|---|---|
| [`privacidad.py`](../asistente/privacidad.py) | Busca correos, RUT/RUN (sin exigir dígito verificador válido), teléfonos chilenos, fecha de nacimiento, direcciones y nombres. Los nombres se buscan de tres formas que se suman: tras un disparador («Datos de contacto:», «Sra.», «hija», «Dr.»), en una lista local de nombres frecuentes y con el motor de nombres |
| [`nombres/`](../asistente/nombres/) | Motor de nombres: reconoce un nombre que ninguna lista trae por cómo se comporta la palabra en la oración. Suma y resta puntos en 7 capas, y cada decisión se puede explicar. Cómo funciona, en breve: [`docs/motor_de_nombres.md`](motor_de_nombres.md). De dónde salió cada lista de palabras, y su licencia: [`FUENTES.md`](../asistente/nombres/lexico/FUENTES.md) |
| [`extractor.py`](../asistente/extractor.py) | Lector A: lee los 7 criterios con reglas de contexto al estilo ConText. Detalle más abajo |
| [`llm.py`](../asistente/llm.py) | Lector B: cliente de Ollama que solo habla con este equipo, prompt, esquema JSON y caché grabada |
| [`lector_modelo.py`](../asistente/lector_modelo.py) | Verifica cada lectura del modelo (cita, tema, número, fecha) y aplica los umbrales |
| [`adjudicacion.py`](../asistente/adjudicacion.py) | Une las dos lecturas de cada criterio según la tabla de [doble_lectura.md](doble_lectura.md) |
| [`decision.py`](../asistente/decision.py) | Aplica R4/R5. Una exclusión cierta descarta aunque falten otros datos; `no_aplica` nunca bloquea |
| [`aviso.py`](../asistente/aviso.py) | Arma el aviso con lo que se cumple y lo que falta. Cuenta las palabras de dos formas y aplica la más estricta; si no cabe, usa una versión más breve sin cortar frases |
| [`registro.py`](../asistente/registro.py) | Bitácora R7 que solo se anexa: `pendiente → visto → acepto_evaluar \| descarto` |
| [`traza.py`](../asistente/traza.py) | Cuenta el recorrido de una nota etapa por etapa, con las mismas funciones que la corrida normal |
| [`ficha.py`](../asistente/ficha.py) | Resume esa traza en la ficha que ve el médico |
| [`pantalla.py`](../asistente/pantalla.py) y [`web/`](../asistente/web/) | El servidor local y la página, sin dependencias |
| [`abrir.py`](../asistente/abrir.py) y [`abrir.bat`](../abrir.bat) | Encienden Ollama si hace falta, cargan el modelo, abren la pantalla y al final apagan lo que encendieron |
| [`en_linea.py`](../asistente/en_linea.py) | Arma `demo/` y contesta dentro del navegador lo que en el equipo contesta `pantalla.py` |
| [`ejemplos.py`](../asistente/ejemplos.py) | Los casos elegidos y el generador de notas al azar |
| [`evaluacion.py`](../asistente/evaluacion.py) | Métricas, reglas B0 y B1, exactitud por criterio y por lector, y comparación de modelos |
| [`config/EST-01.json`](../config/EST-01.json) | Umbrales, fecha de referencia y CIE-10, fuera del código |
| [`config/llm.json`](../config/llm.json) | Modelo, candidatos y opciones (temperatura 0, semilla 42) |

Qué cubren las reglas de contexto del lector A:
- **negación** («Sin insulina», «Test de embarazo negativo»), con pseudo-negaciones como «sin cambios en dosis de insulina»;
- **temporalidad**: valores «previos», insulina «suspendida» y fechas relativas («hace 3 años», «de 6 meses de evolución»);
- **hipótesis**: «sospecha de DM2», «evaluar iniciar insulina»;
- **experienciador**: «madre con DM2» no es el paciente;
- **mención**: nombrar algo no es afirmarlo. «Tiene miedo a la insulina» no dice si la usa: queda sin información.
