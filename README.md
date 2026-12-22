# Asistente de prescreening para EST-01

**UC CHRISTUS · PRISMA IA · Problema 3: aviso al médico de un posible candidato**

- **[Abrir la demo en línea](https://entrega-cg.vercel.app)**, sin instalar nada.
- **[Probar la IA en su equipo](#pruebe-la-ia-en-su-equipo)**, abriendo un solo archivo.

> **Datos 100 % ficticios.** EST-01 es un estudio de ejemplo del desafío, no un protocolo real.

El asistente lee notas clínicas, las compara con los 7 criterios del estudio y avisa al médico tratante cuando un paciente podría ser candidato, con la frase exacta de la nota que respalda cada criterio. Nunca contacta al paciente y nunca toma la decisión final.

- **En las 30 notas etiquetadas no pierde a ningún candidato** y acierta 30/30. La regla simple de palabras clave acierta 14/30 y pierde a los 10 candidatos.
- **Una IA local lee cada nota.** Es `gemma4:12b`, un modelo de lenguaje (LLM) que corre en el mismo equipo. En 55 notas con frases que nadie previó, el asistente acierta 18 sin la IA y 39 con ella, y no pierde candidatos ([cuánto aporta](#qué-aporta-la-ia)).
- **Toda cita es literal.** El código comprueba cada una contra la nota; una inventada se descarta.
- **Los datos personales se ocultan antes de leer la nota**, y nada sale del equipo.
- **Reconoce nombres por la gramática, no solo por una lista.** En pruebas a ciegas ocultó el 97,4 % de las palabras de nombre; con lista y avisos como «Sra.», el 39,4 % ([cómo](#reconocer-nombres-por-la-gramática)).
- **Cuesta $0 por nota.** La IA es gratuita y no usa ningún servicio de internet. Para revisar los resultados no hace falta instalarla: sus lecturas están grabadas.
- **No es infalible.** Qué falló y por qué: [errores explicados](#3-errores-explicados-ca7) y [límites](#límites).

## Un aviso de ejemplo

El médico `MED-03` recibe esto:

> EST-01: PAC-313 para revisar, falta 1 dato. Cumple: edad 46, DM2 desde nov-2019, HbA1c 7,8 %, sin embarazo, VFG 72, sin insulina. Falta: participación en otro estudio (6 meses). Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

Y con el aviso, la evidencia de cada criterio:

| Criterio | Estado | Cita literal de la nota |
|---|---|---|
| Edad de 40 a 75 años | ✔ cumple | «Paciente mujer de 46 años» |
| DM2 hace 1 año o más | ✔ cumple | «Diabetes mellitus tipo 2 diagnosticada en noviembre de 2019» |
| HbA1c de 7,5 a 10,0 % | ✔ cumple | «HbA1c 7,8 %» |
| Embarazo | ✔ sin exclusión | «Test de embarazo negativo» |
| VFG menor de 30 | ✔ sin exclusión | «VFG estimada 72 mL/min» |
| Uso de insulina | ✔ sin exclusión | «Sin insulina» |
| Otro estudio en los últimos 6 meses | ? sin información | La nota no lo dice: es el dato que pide el aviso |

Los 32 avisos, con lo que leyó cada lector, están en [`outputs/avisos.md`](outputs/avisos.md).

## Qué aporta la IA

Las reglas leen bien las frases que alguien previó. La IA entiende las que nadie previó:

| La nota dice | Solo reglas | Con la IA |
|---|---|---|
| «la insulina no ha sido necesaria» | Sin información | No usa insulina |
| «Nunca ha sido voluntario en investigaciones» | Sin información | No está en otro estudio |
| «Los riñones filtran a 62 mL/min» | Sin información | VFG 62, sin exclusión |
| «Ya pasó la menopausia» | Sin información | Sin embarazo |

**Cuánto aporta.** Se escribieron 55 notas iguales salvo en una frase, dicha cada vez de otra manera. Se corrieron una vez y no se ajustó nada después:

| Quién lee | Aciertos | Candidatos reconocidos, de 35 | Candidatos perdidos |
|---|---|---|---|
| Regla simple de palabras clave (B0) | 17/55 | 0 | 35 |
| Solo las reglas del asistente | 18/55 | 9 | 0 |
| Solo la IA | 34/55 | 19 | 0 |
| **Las reglas y la IA juntas** | **39/55** | **30** | **0** |

- **Los 16 errores que quedan van a revisar.** Ninguno descarta a un candidato ni avisa uno falso.
- **Juntas aciertan más que por separado.** Si la IA copia muy poco, por ejemplo solo «59» para la edad, el código no puede comprobar la cita y no la usa. Ahí responden las reglas.
- **Qué no mide.** Las frases las escribió Claude, que también programó las reglas. Muestra cuánto agrega la IA cuando cambia la redacción, no cuánto acertaría en un hospital ([detalle](docs/validacion.md#redacciones-que-nadie-previó)).

**Cómo se controla lo que lee:**

1. Recibe la nota ya sin datos personales, y la nota no sale del equipo.
2. No decide. Por cada criterio copia una frase y dice qué entendió.
3. El código comprueba que esa frase esté en la nota, hable del tema y traiga el número. Si no, no la usa.
4. Nunca descarta a un paciente por sí sola. Si completa un dato, el aviso pide confirmarlo.

**Por qué `gemma4:12b`.** Se midieron 3 modelos locales con las mismas notas. Dos acertaron los 210 criterios etiquetados, y este fue el más rápido de esos dos ([comparación](docs/doble_lectura.md#elección-del-modelo)).

## Pruebe la IA en su equipo

1. Instale [Python](https://www.python.org/downloads/) 3.10 o superior y [Ollama](https://ollama.com/download), el programa gratuito que corre la IA.
2. [Descargue el proyecto](https://github.com/CristianGuilmai/entrega-CG/archive/refs/heads/main.zip) y descomprímalo.
3. Abra **`abrir.bat`** con doble clic.

Ese archivo enciende Ollama y abre la pantalla en el navegador. La primera vez pregunta antes si descarga el modelo (8 GB). Cuando arriba aparece **«Funcionando con LLM local»**, la IA lee en vivo cualquier nota que usted escriba:

![Una nota escrita a mano, leída en vivo. Arriba a la derecha, la señal «Funcionando con LLM local»; abajo, el cuadro que dice qué entendió la IA y que sin ella la nota quedaba en «revisar»](docs/ia_en_vivo.jpg)

**Qué probar**

- **Con y sin la IA.** En «Nota nueva» elija «La IA entiende lo que las reglas no». Al quitar la marca «Con la IA», el mismo paciente pasa de posible candidato a revisar.
- **Una nota suya**, con sus palabras y hasta con un nombre. «Ver qué respondió la IA» muestra la frase que copió para cada criterio y qué entendió.

**Qué conviene saber**

- **Tiempo:** de 5 a 7 s por nota con una tarjeta gráfica GTX 1080 Ti. Sin tarjeta gráfica también funciona, pero tarda unos 40 s por nota y 70 s la primera (medido en un Core i9-9900KF).
- **Memoria:** unos 7 GB libres.
- **Sin Ollama** la pantalla se abre igual, con las lecturas grabadas, y la señal dice «LLM local apagado».
- **Al cerrar la ventana** se apaga todo lo que ese archivo encendió.
- **Si Windows no deja abrir el archivo, o en Mac o Linux,** este comando hace lo mismo desde la carpeta del proyecto. En Mac y Linux es `python3`, y no se probó ahí:

```powershell
python -m asistente abrir
```

## La pantalla

![La pantalla del médico: a la izquierda, sus pacientes con aviso; a la derecha, el aviso, los botones para responder, los 7 criterios con su cita y la nota](docs/pantalla_medico.jpg)

Se abre con `abrir.bat`, en `http://127.0.0.1:8790`. Tiene dos pestañas:

- **Médico.** Sus avisos por prioridad, cada uno con su evidencia y con lo que hizo la IA. Los botones «Acepto evaluar», «Descartar» y «Visto» dejan la respuesta en el registro (R7).
- **Cómo funciona.** La misma nota, etapa por etapa, con los datos reales de cada paso.

Con **Nota nueva** se pone a prueba: un caso elegido, una nota de las bases, una inventada al azar (la pantalla dice si acertó) o una escrita a mano.

**En línea.** La misma pantalla está en [entrega-cg.vercel.app](https://entrega-cg.vercel.app), para probarla sin instalar nada; sus archivos son los de [`demo/`](demo/). Las 60 notas de las bases y los casos elegidos muestran lo que leyó la IA, grabado antes en un equipo propio. Esa página no tiene servidor donde correr el modelo, así que una nota propia la leen solo las reglas, dentro del navegador y sin enviarla a ninguna parte. Para que la lea la IA, [abra el proyecto en su equipo](#pruebe-la-ia-en-su-equipo) ([detalle](docs/uso.md#la-demo-en-línea)).

## Reconocer nombres por la gramática

**El problema.** Una lista de nombres siempre queda corta: se le escapan apellidos mapuches, nombres venezolanos o cualquiera que nadie anotó. Y confunde «Dolores» con «dolores».

**La idea, de Cristian.** Las notas clínicas son cortas, en español y siempre del mismo tema. Ahí las palabras vecinas delatan a un nombre aunque nadie lo haya visto antes. Él razonó las primeras reglas sobre oraciones hechas para confundir, y de ahí salió el [motor de nombres](docs/motor_de_nombres.md):

| En la nota | Qué dice la gramática | Resultado |
|---|---|---|
| «su hija **Taihuel** la acompaña» | Después de «hija» va una persona | Se oculta, aunque no está en ninguna lista |
| «**Dolores** refiere dolores lumbares» | Solo una persona «refiere» | Se oculta |
| «Dolores refiere **dolores** lumbares» | «lumbares» describe una cosa | Se deja |

**Cuánto aporta.** Se midió con 295 notas ficticias que suman 1.971 palabras de nombre:

| Prueba | Nombres ocultos |
|---|---|
| Antes: una lista corta y avisos como «Sra.» o «hija» | 39,4 % |
| **Con el motor: gramática y diccionarios** (a ciegas) | **97,4 %** |
| Solo gramática y contexto, sin ningún diccionario de nombres (hoy, ya no a ciegas) | 83,6 % |

La última fila muestra la idea: sin conocer un solo nombre, el motor oculta más de 8 de cada 10 palabras de nombre. El diccionario completa el resto.

**Y no tapa lo que el médico necesita leer.** El motor protege un vocabulario médico amplio:

- **5.257 palabras de diagnósticos**, tomadas de la lista oficial CIE-10 del Ministerio de Salud;
- **558 remedios**, entre principios activos y marcas, y otras 1.861 palabras de ficha clínica;
- **los verbos en sus distintas formas, también en gerundio:** «suspender», «suspendió», «suspendiendo».

Se probó cada palabra dentro de una frase clínica, escrita en minúscula: quedaron a la vista los 558 remedios y todas las palabras de diagnóstico menos una («grafito»). En las 295 notas a ciegas tapó de más el 0,72 % de las otras palabras; hoy, en esas mismas notas, el 0,26 %, en buena parte faltas de tipeo y marcas que no están en la lista. Si se tapa un dato que un criterio necesita, ese criterio queda «sin información»: nunca sirve para descartar al paciente.

## Arquitectura

```
                               ┌─► A: reglas con contexto ──────┐
nota ─► ocultar datos ─► texto ┤                                ├─► unir ─► decidir ─► aviso ─► registro
        personales             └─► B: IA local, verificada ─────┘
```

1. **Oculta los datos personales.** Nombres, teléfonos, correos, RUT, fechas de nacimiento y direcciones se cambian por marcas como `[NOMBRE]`. Los nombres que ninguna lista trae los reconoce un [motor propio](docs/motor_de_nombres.md), por cómo se comporta la palabra en la oración: tapa «Dolores refiere…» y deja «dolores lumbares».
2. **Lee la nota dos veces**, con lectores que no se ven entre sí:
   - **Reglas con contexto.** Distinguen negaciones, fechas, sospechas y familiares: «madre con DM2» no es el paciente.
   - **La IA**, un modelo de lenguaje local (`gemma4:12b`). Da una cita y una lectura por criterio, y [el código las comprueba](#qué-aporta-la-ia). Los umbrales también los aplica el código.
3. **Une las lecturas.** Si coinciden, esa vale. Si discrepan, el criterio va a *revisar*. La IA puede completar un dato a favor del paciente, y el aviso lo dice, pero **nunca descarta a nadie por sí sola**.
4. **Decide.** Si incumple una inclusión o se da una exclusión, no candidato. Si falta un dato, revisar. Si cumple todo, posible candidato.
5. **Avisa y registra.** El aviso tiene 60 palabras o menos y usa solo el código PAC-###. Se anota si el médico lo vio, aceptó evaluar o descartó.

**Por qué dos lectores.** Las reglas solas no entienden una frase que nadie previó. Una IA por sí sola puede inventar una cita (R3) o descartar mal a un candidato (R5). Con los dos, un desacuerdo se vuelve una revisión y no un error callado. El detalle está en [doble_lectura.md](docs/doble_lectura.md).

**Modelo de priorización.** Es el orden de la bandeja del médico:

| Prioridad | Resultado | Acción |
|---|---|---|
| 1 | Posible candidato | Aviso: cumple todo y no falta nada |
| 2 | Revisar, falta 1 dato | Aviso que pide ese dato: es el caso más cercano a ser candidato |
| 3 | Revisar, faltan 2 o más datos | Aviso con la lista de lo que falta |
| 4 | No candidato | Sin aviso; queda en la auditoría con su motivo y su cita |

## Dónde se cumple cada regla

| Bases | Cómo se cumple | Dónde comprobarlo |
|---|---|---|
| **R1** · criterios del estudio | Umbrales y fecha de referencia (16-12-2026) fuera del código | [`config/EST-01.json`](config/EST-01.json) |
| **R2, R3, CA2** · estado y cita literal | Cada cita se guarda con su posición en la nota; una que no calza se descarta | [`evidencia.jsonl`](outputs/evidencia.jsonl), [`test_aceptacion.py`](tests/test_aceptacion.py) |
| **R4, R5, CA1** · decisión; ante la duda, revisar | 0 de 10 candidatos perdidos | [`metricas.md`](outputs/metricas.md), [`decision.py`](asistente/decision.py) |
| **R6, CA3** · datos personales | Ningún dato de las 10 notas aparece en las salidas, en lo enviado al modelo ni en la demo | [`cache_llm/`](cache_llm/) guarda todo lo enviado; [`test_aceptacion.py`](tests/test_aceptacion.py) y [`test_en_linea.py`](tests/test_en_linea.py) lo recorren |
| **R7, CA6** · aviso y registro | 32 avisos de 60 palabras o menos, solo con PAC-###; el médico anota si lo vio, aceptó evaluar o descartó, desde la pantalla o la consola | [`avisos.md`](outputs/avisos.md), [`registro.py`](asistente/registro.py), [`test_pantalla.py`](tests/test_pantalla.py) |
| **R8, CA7** · medición | Métrica justificada, dos reglas simples y errores explicados | [Resultados](#resultados-ca1-ca7) y [errores](#3-errores-explicados-ca7) |
| **CA4** · nota sin HbA1c | HbA1c sin información, paciente en revisar | `python -m asistente aviso NOTA-025` |
| **CA5** · nota con insulina | Exclusión marcada con su frase, no candidato | `python -m asistente aviso NOTA-028` |
| **Suma:** CIE-10 | E11 (tipo 2) y E10 (tipo 1), más los códigos N°231 de sexo e identificador | [`resultados.csv`](outputs/resultados.csv) |
| **Suma:** errores por criterio | 0 de 210 en el paquete; los 30 de fuera del paquete, analizados | [validacion.md](docs/validacion.md#errores-por-criterio) |
| **Suma:** notas ambiguas, abreviadas o con negaciones | Tests con otras redacciones, 204 frases sueltas y 87 notas de fuera del paquete | [`test_extractor.py`](tests/test_extractor.py), [`test_frases.py`](tests/test_frases.py), [`stress/`](stress/) |
| **Suma:** sin servicios pagados | La IA es local y todo corre en el mismo equipo | [Pruebe la IA en su equipo](#pruebe-la-ia-en-su-equipo), [costo](#costo) |

## Cómo correrlo

Requiere Python 3.10 o superior (probado en 3.13) y no usa dependencias externas. **Para repetir los resultados no hace falta instalar el modelo:** sus lecturas de las 60 notas están grabadas en [`cache_llm/`](cache_llm/). Desde esta carpeta:

```powershell
python -m asistente procesar
```

```powershell
python -m asistente evaluar
```

| Comando | Qué hace |
|---|---|
| `procesar` | Evalúa las 60 notas y escribe [`outputs/`](outputs/) |
| `evaluar` | Compara con las 30 etiquetas y con las reglas simples; escribe [`metricas.md`](outputs/metricas.md) |
| `verificar` | Rehace la corrida y comprueba que reproduce byte a byte las salidas guardadas |
| `aviso PAC-313` | Muestra el aviso y la evidencia de un paciente |
| `registrar PAC-313 visto --medico MED-03` | Anota la acción del médico: `visto`, `acepto_evaluar` o `descarto` (con `--motivo`) |
| `abrir` | Lo mismo que `abrir.bat`: enciende la IA y abre [la pantalla](#la-pantalla) |
| `publicar` | Rehace [`demo/`](demo/), la pantalla en línea |

Los tests (809) necesitan `pytest`:

```powershell
python -m pip install -r requirements.txt
```

```powershell
python -m pytest
```

Todas las opciones y el mapa del código están en [uso.md](docs/uso.md).

## Resultados (CA1, CA7)

Sobre las 30 notas etiquetadas:

| Método | Candidatos perdidos (debe ser 0) | Costo ponderado | Exactitud | F1 macro |
|---|---|---|---|---|
| **Asistente** (doble lectura) | **0** | **0** | **30/30 (100 %)** | **1,00** |
| Solo reglas (lector A) | 0 | 0 | 30/30 (100 %) | 1,00 |
| Solo la IA, `gemma4:12b` (lector B) | 0 | 0 | 30/30 (100 %) | 1,00 |
| B0 · regla simple de palabras clave | 10 | 130 | 14/30 (47 %) | 0,21 |
| B1 · palabras clave + negación + umbrales | 0 | 21 | 23/30 (77 %) | 0,65 |

- **Por criterio** acierta 210/210 (7 criterios × 30 notas).
- **Carga del médico:** 16 de las 30 notas generan aviso; las otras 14 quedan solo en la auditoría.
- **En las 60 notas:** 20 posibles candidatos, 12 por revisar y 28 no candidatos.

**Por qué esta métrica.** Los errores no cuestan lo mismo, así que se informan en este orden:

1. **Candidatos perdidos.** Tiene que ser 0 (R5, CA1): es el único error que nadie puede corregir después, porque el paciente nunca llega al médico.
2. **Costo ponderado.** Candidato perdido, 10. Descartar un caso que era para revisar, 5. Falso candidato, 3. Mandar a revisar algo que se podía decidir, 1.
3. **Exactitud y F1 macro**, como medidas generales. Las matrices de confusión están en [`metricas.md`](outputs/metricas.md).

**30/30 no prueba que el asistente generalice.** Las 60 notas siguen pocas plantillas (unas 31 frases distintas), y las reglas y el prompt se escribieron mirándolas. Por eso se probó también con notas de fuera del paquete:

| Prueba | Regla simple (B0) | Solo reglas | Doble lectura |
|---|---|---|---|
| 7 variantes escritas para hacerlo fallar | 3/7, pierde 4 candidatos | 1/7, no pierde | 3/7, no pierde |
| 55 notas con frases que nadie previó | 17/55, pierde 35 | 18/55, no pierde | 39/55, no pierde |
| 25 notas a ciegas, antes de corregir | 8/25, pierde 9 | 20/25, pierde 1 | no se corrió |
| Las mismas 25, después de corregir | 8/25, pierde 9 | 25/25, no pierde | 25/25, no pierde |

- En las 7 variantes, las reglas solas aciertan 1 y la doble lectura 3. Las otras 4 quedan en revisar, con la cita a la vista cuando la hay.
- Las 55 notas miden [cuánto aporta la IA](#qué-aporta-la-ia). No son a ciegas para las reglas: las frases las escribió quien las programó.
- Las 25 notas las escribió otra IA sin mirar el código. **La última fila ya no es una prueba a ciegas**, porque se corrigió mirando esas notas. No hubo una segunda ronda con notas nuevas: falta una cifra a ciegas del asistente ya corregido.

El detalle está en [validacion.md](docs/validacion.md).

## 3 errores explicados (CA7)

En las 30 notas oficiales el asistente no se equivoca. Estos son los 3 errores más graves que cometió en las notas a ciegas, ya corregidos, y otros 3 de las reglas simples en el paquete oficial.

**Del asistente**

**1. STR-006: candidato → no candidato.** «Gestación previa en 2016; test de embarazo actual negativo.» Las reglas leyeron «embarazo actual» como un embarazo en curso y descartaron a la paciente. Es el error más grave, un candidato perdido. Ahora un test de embarazo se lee como test, positivo o negativo.

**2. STR-021: revisar → no candidato.** «Refiere no usar insulina; sin embargo en receta electrónica figura insulina NPH 14 UI.» No reconocían «no usar» como negación y tomaban la receta como uso. Ahora un uso junto a una negación es una contradicción: va a revisar con las dos citas.

**3. STR-002: no candidato → posible candidato.** «Mantiene esquema sin suspender insulina basal Lantus 16 UI nocturna.» Veían «sin … insulina» y concluían que no la usa. Ahora «sin suspender» afirma que sigue con ella.

**De las reglas simples**

**4. B0 · NOTA-003: candidato → no candidato.** «Sin insulina.» y «No participa en otros estudios clínicos.» B0 ve las palabras «insulina» y «estudio» y descarta, sin leer la negación. Así pierde a los 10 candidatos.

**5. B1 · NOTA-020: no candidato → posible candidato.** «Diabetes mellitus tipo 2 diagnosticada en septiembre de 2026.» B1 no lee fechas y no ve que el diagnóstico tiene menos de 1 año. El asistente sí.

**6. B1 · NOTA-017: revisar → posible candidato.** Es una mujer de 42 años sin test de embarazo en la nota. B1 confunde «no dice nada» con «no hay exclusión». El asistente la deja en revisar y pide ese dato.

## Cómo se validaron los casos límite

- **Bordes:** edades 39, 40, 75 y 76; HbA1c 7,4, 7,5, 10,0 y 10,1; VFG 29 y 30; mujeres de 50 y 51 años.
- **Fechas imprecisas.** «Marzo de 2020» es un intervalo de días. Si el resultado depende del día, como «diciembre de 2025», va a revisar.
- **Otras redacciones:** abreviaturas, negaciones, valores previos, contradicciones, familiares, mmol/mol, marcas de insulina.
- **Ante la duda no se descarta.** Van a revisar una negación que no se entiende, un número partido («HbA1c 7 ,8 %»), un valor imposible («150 años») y una pregunta («¿usa insulina? no»).
- **Notas al azar.** Un generador escribe notas cuya respuesta ya sabe. Destapó un error que las notas anteriores no mostraban: «Hace años le propusieron insulina, pero nunca la inició» se leía como uso. En 3.000 notas, las reglas solas fallaban en 423; ahora, en ninguna. Es una prueba de consistencia, porque las frases son de este proyecto ([detalle](docs/validacion.md#notas-al-azar-y-frases-sueltas)).
- **Un modelo que se porta mal.** Con un modelo simulado que inventa citas, cambia números u obedece una instrucción escondida en la nota, nada de eso llega a la decisión.
- **Privacidad.** Un test busca los datos personales de las 10 notas, y sus variantes, en todas las salidas y en todo lo enviado al modelo. Otro corre el asistente con la red bloqueada.
- **Nombres.** En cinco exámenes a ciegas (295 notas ficticias), sin el motor quedaba a la vista el 60,6 % de las palabras de nombre; con él, el 2,6 %.
- **Reproducibilidad.** `data/` tiene el mismo sha256 que el paquete oficial, y dos corridas dan bytes idénticos.

## Supuestos

- Todo se calcula al **16-12-2026**. Lo relativo («hace 3 años») se cuenta desde la fecha de la nota.
- La edad (40 a 75) y la HbA1c (7,5 a 10,0) incluyen sus bordes. La VFG excluye solo si es **menor** que 30.
- «Más de 50 años» es 51 o más: a los 50 el criterio de embarazo sí aplica.
- «Últimos 6 meses» es desde el 16-06-2026. Un estudio que terminó dentro de ese plazo excluye.
- La insulina suspendida no excluye. Si solo se plantea usarla, va a revisar.
- Lo que la nota no dice queda **sin información**; nunca se da por ausente.
- La lectura del modelo es un indicio que el código verifica, no un hecho.

## Resguardos de privacidad

1. **Primero se oculta, después se lee.** Los dos lectores reciben solo el texto con marcas. Ante la duda se tapa: es peor dejar un nombre a la vista que ocultar una palabra de más.
2. **Las salidas no contienen la nota ni datos personales**, solo su tipo y su posición. Ninguna cita puede tocar un dato oculto.
3. **El aviso usa solo PAC-###.** Si el identificador fuera un RUN o un pasaporte, se reemplaza por un seudónimo.
4. **El motivo de descarte** que escribe el médico pasa por el mismo control: si trae un nombre o un teléfono, se rechaza.
5. **El modelo es local.** El programa solo se conecta a este mismo equipo, ignora los proxies del sistema y rechaza los modelos «cloud» de Ollama, que enviarían el texto afuera. Todo lo enviado al leer las 60 notas queda grabado en `cache_llm/`; lo que se prueba en la pantalla, en una carpeta temporal del equipo, también con los datos ya ocultos.
6. **En la demo en línea la nota no sale del navegador.** La página solo puede conectarse a su propio sitio y al de donde baja Python ([`vercel.json`](vercel.json)). Las notas del paquete se muestran con los datos personales ya ocultos.

## Límites

- **Una frase no prevista puede leerse mal.** El diseño la manda a revisar, pero no siempre funcionó: «test de embarazo actual negativo» y «le propusieron insulina, pero nunca la inició» descartaban a un candidato hasta que se corrigieron. Puede haber otras.
- **El modelo puede entender mal una cita real.** Si choca con las reglas, el caso va a revisar. Si completa un dato que las reglas no resolvieron, el riesgo es un falso candidato, y el aviso lo marca.
- **Se diseñó mirando el paquete.** Las reglas y el prompt se ajustaron con esas notas y sus etiquetas.
- **Ningún detector ve todos los nombres.** Lo que más se escapa son apodos que son palabras corrientes («el chino», «el flaco»). Tapar nombres tampoco es anonimizar: quedan la edad, la comuna y las enfermedades.
- **Los RUT, teléfonos y direcciones se buscan con patrones:** un formato nuevo puede escaparse. Al revés, en «Vive en Maipú 1234, usa insulina» el sello de la dirección tapa también la insulina; el caso queda en revisar.
- **No calcula** la edad desde la fecha de nacimiento, que se oculta antes de leer, ni la VFG desde la creatinina.
- **Lee una nota a la vez.** No cruza varias notas del mismo paciente ni consulta el laboratorio.
- **La igualdad byte a byte vale desde las lecturas grabadas.** Al releer las 60 notas en vivo, los resultados y los avisos fueron idénticos, pero en 9 el modelo copió una cita sin su punto final.
- **No reemplaza al médico.** Es prescreening: el aviso es una sugerencia con evidencia.

## Costo

- **$0 por nota.** No usa servicios pagados: el modelo es de pesos abiertos y corre en el mismo equipo.
- **Tiempo por nota:** 5,2 s la IA, en una tarjeta gráfica de escritorio (GTX 1080 Ti), o unos 40 s sin tarjeta gráfica; unos 4 ms ocultar los datos y aplicar las reglas.
- **Disco:** 8 GB, solo si se quiere que la IA lea notas nuevas.
- **Demo en línea:** $0, porque es una página estática, sin servidor. Quien la abre baja Python una vez (unos 5 MB).

## Uso de IA y correcciones manuales

**Quién hizo qué**
- **Claude** (Claude Code) escribió el código, los tests y la documentación.
- **Gemini** (Antigravity) revisó el plan y escribió las 25 notas a ciegas.
- **Cristian** dirigió el trabajo: redactó el plan inicial, ideó el reconocimiento de nombres por la gramática, decidió qué construir, pidió sumar un modelo local, eligió `gemma4:12b` entre tres que se midieron y cuestionó los resultados. No escribió código a mano: los errores los corrigió Claude y cada uno quedó con su test.

**Qué salió de las preguntas de Cristian**

- **¿Y si el médico escribe mal?** Al probarlo, «HbA1c 7 ,8 %» se leía como 7 y descartaba a un candidato, «150 años» descartaba en vez de avisar un error de tipeo y «¿usa insulina? no» se leía como que la usa. Los tres van ahora a revisar.
- **¿Y los apellidos mapuches y los nombres venezolanos?** Sin una palabra como «Sra.» delante, quedaban a la vista. Propuso [reconocerlos por la gramática](#reconocer-nombres-por-la-gramática), razonó las primeras reglas y con Claude armó un prototipo de gramática más diccionarios, que terminó en el motor de nombres.
- **¿Se nota que hay una IA?** En la pantalla del médico casi no se veía que una IA había leído la nota, y probarla en vivo exigía varios pasos a mano. Ahora cada ficha dice qué hizo la IA, la prueba local se abre con un archivo y se midió cuánto aporta: de 18 a 39 aciertos en 55 notas.

**Qué se corrigió durante el trabajo**
- **El alcance.** El plan inicial traía RAG, base de datos y una aplicación web para un trabajo de 4 a 6 horas. Se recortó a lo que piden las bases. La pantalla local se agregó después, sin dependencias: el médico responde ahí el aviso, y el jurado puede probar notas propias.
- **Una cifra falsa.** Gemini afirmó que un error afectaba a 22 de las 30 notas; contra los datos eran 7.
- **Una negación que perdía a un candidato.** «No se ha indicado nunca tratamiento alguno con insulina» se leía como uso. De ahí salió la regla «si no se entiende, revisar».
- **Una mención leída como un hecho.** «Le propusieron insulina, pero nunca la inició» contaba como uso. Apareció al construir el generador de notas al azar que pidió Cristian. Ahora nombrar algo no basta para descartar.
- **El sentido de «cumple».** En una exclusión significa que excluye. Para el médico se muestra como «✔ sin exclusión» o «✖ excluye».
- **Modelos «cloud» en la dirección local.** Ollama los ofrece por la misma vía que los locales y habrían enviado las notas afuera. Ahora se rechazan.
