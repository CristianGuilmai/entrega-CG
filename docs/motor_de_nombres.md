# Motor de nombres: cómo funciona

**La idea.** Una lista de nombres siempre queda corta: nadie puede escribirlos todos. El motor no pregunta «¿está este nombre en mi lista?», sino «¿cómo se comporta esta palabra en la oración?». Por eso tapa «Taihuel» en «su hija Taihuel la acompaña» sin conocer ese nombre, y deja «dolores» en «dolores lumbares» aunque Dolores también sea un nombre.

Son reglas y listas de palabras. No usa un modelo de IA ni internet, tarda 2 a 3 milésimas de segundo por nota y siempre responde lo mismo.

**Dónde entra.** Es el último paso del escudo de privacidad ([privacidad.py](../asistente/privacidad.py)), antes de que cualquier otra parte lea la nota:

> nota → RUT, teléfono, correo, dirección → listas y avisos como «Sra.» o «hija» → **motor de nombres** → texto con `[NOMBRE]`

Solo agrega: nunca destapa lo que ya vieron los pasos anteriores.

## Las 7 capas

Cada palabra parte en 0. Cada capa suma puntos si parece una persona y resta si parece otra cosa.

| Capa | Qué se pregunta | Ejemplos | Puntos |
|---|---|---|---|
| **1. Vocabulario** | ¿La conozco? | «diabetes» es clínica · «mesa» es común · «Taihuel» no está en ninguna lista | −3 · −1 · +1 |
| **2. Forma** | ¿Cómo está escrita? | mayúscula en medio de la oración · minúscula en una nota que usa mayúsculas · sigla · termina como cosa («‑ectomía») · termina como remedio («‑gliptina») | +1 · −2 · −4 · −4 · −5 |
| **3. Contexto** | ¿Qué palabras tiene al lado? Son 62 reglas | «su nieta X», «X refiere», «vive con X» · «enfermedad de X», «X 20 UI», «Clínica X» | +1 a +5 · −2 a −5 |
| **4. Gramática** | ¿Qué función cumple? (se explica abajo) | «X le recetó» · «suspender X», «paciente X» | +3 · −2 a −8 |
| **5. Protegidas** | ¿Es algo que el médico necesita leer? | palabras de los 7 criterios, remedios, diagnósticos, lugares, meses | −3 a −12 |
| **6. Vecinas** | ¿Va pegada a un nombre o a una institución? ¿Ya apareció como nombre en la nota? | «Rosa **Campos**» · «Hospital Barros **Luco**» · segunda mención | +2 · −5 · +3 |
| **7. Desempate** | ¿Está en el diccionario de nombres? | «Andrés», que no significa otra cosa · «Dolores», solo si seguía en duda | +8 · +3 |

**Cómo decide**

- **+2 o más:** es un nombre y se tapa. Necesita al menos una pista de persona: ser desconocida y llevar mayúscula no basta.
- **−2 o menos:** es una palabra común y se deja.
- **Entre medio:** hay duda. Se tapa si lleva mayúscula, porque es peor dejar un nombre a la vista que tapar una palabra de más.

**Un ejemplo.** «Dolores refiere dolores lumbares.»

| Palabra | Cuenta | Resultado |
|---|---|---|
| Dolores | palabra común −1 · después viene un verbo de persona +3 | **+2: se tapa** |
| dolores | palabra común −1 · va en minúscula −2 · después viene un adjetivo de cosa −3 | **−6: se deja** |

## El algoritmo gramatical (capa 4)

Reconoce la función de la palabra aunque nunca la haya visto. Hace cuatro preguntas ([gramatica.py](../asistente/nombres/gramatica.py)):

1. **¿Describe al paciente?** (−8) Después de «paciente» o «usuaria», una palabra en minúscula que termina como adjetivo (‑ada, ‑osa, ‑ica, ‑ente…) lo describe, no lo nombra: «paciente **normotensa**».
2. **¿Es algo que se usa o se toma?** (−6) Lo es en tres casos:
   - es lo que se toma o se suspende, y la frase termina ahí: «suspender **Zolifir**», «se inicia **Zolifir** hoy»;
   - es lo que da alergia: «alergia a **Zolifir**»;
   - es lo que hace efecto: «**Zolifir** le produce náuseas».

   Con «con» cabe una persona o un remedio («se combina con **Zolifir**»): resta solo 2 y queda en duda.
3. **¿Es un verbo?** (−4) «**Reinicia** tratamiento», «**Reagendar** control».
4. **¿Hace algo por el paciente?** (+3) Solo las personas hacen eso, así que cuenta incluso con palabras comunes: «**Pinto** le recetó reposo», «**Leal** ya lo vio». No cuenta si el verbo se dice de cosas («la rodilla le duele») o está en plural («dolores le impiden caminar»).

Los verbos se reconocen por raíz más terminación («suspend» + er, ió, ido, a…), no por una lista de formas. Las tres primeras preguntas nunca destapan un nombre del diccionario.

## Por qué está la CIE-10

La capa 5 usa las palabras de la lista oficial de diagnósticos del MINSAL. Se probó con y sin ella: no deja ningún nombre más a la vista y evita tapar enfermedades poco corrientes. Con el motor de hoy, en «Paciente de 60 años con … en control» se tapa 1 de las 5.257 palabras de la lista escritas en minúscula («grafito») y 9 con mayúscula inicial, casi todas palabras que también son apellidos («Espina», «Cabello»). De los 558 remedios, en «Paciente toma … 10 mg al día» y «Se indica … y control en un mes», ninguno. De 400 palabras de diagnóstico poco comunes, escritas con mayúscula, sin la lista se tapaban 295; con ella, ninguna.

## Notas sin mayúsculas

En una nota escrita TODA EN MAYÚSCULAS o toda en minúsculas la mayúscula no informa nada. Ahí el motor la ignora, se apoya en otras pistas (dos nombres seguidos, «Paz y Luz», «PACIENTE:») y no tapa las dudas, porque taparía media nota. Si solo una línea va en mayúsculas, hace esto solo con esa línea.

## Qué tan bien funciona

Se midió con cinco exámenes a ciegas, es decir, con notas que el motor no había visto: 295 notas ficticias que escribieron dos modelos locales, con los nombres marcados a mano. En cada examen el motor estaba congelado y se corrió una sola vez.

| Examen | Notas | Palabras de nombre | A la vista sin el motor | A la vista con el motor | Tapadas de más |
|---|---|---|---|---|---|
| 1 | 64 | 291 | 73 (25,1 %) | 0 | 33 de 2.816 (1,17 %) |
| 2 | 52 | 300 | 58 (19,3 %) | 0 | 35 de 2.619 (1,34 %) |
| 3 (muchos nombres en minúscula) | 54 | 363 | 326 (89,8 %) | 21 (5,8 %) | 13 de 3.108 (0,42 %) |
| 4 (un tercio en mayúsculas, un tercio en minúsculas) | 60 | 601 | 440 (73,2 %) | 14 (2,3 %) | 25 de 3.689 (0,68 %) |
| 5 (igual que el 4, con temas nuevos) | 65 | 416 | 297 (71,4 %) | 16 (3,8 %) | 10 de 3.772 (0,27 %) |
| **Total** | **295** | **1.971** | **1.194 (60,6 %)** | **51 (2,6 %)** | **116 de 16.004 (0,72 %)** |

Después de cada examen se corrigieron los errores. Por eso las notas quedaron en [stress/examen_nombres.json](../stress/examen_nombres.json) como prueba permanente, pero lo que sale hoy con ellas ya no es a ciegas: la cifra honesta es la de la tabla.

**Cuánto aporta la gramática.** Se vació el diccionario de nombres completo y se repitieron los cinco exámenes con el motor de hoy. Solo con forma, contexto y gramática oculta 1.647 de 1.971 palabras de nombre (83,6 %). Al revés, buscar solo en ese diccionario oculta entre 81,3 % (nombres sin otro significado) y 91,2 % (si también tapa los ambiguos, como «rosa»). Con todo junto oculta 99,5 %. Estas cifras no son a ciegas: el diccionario y las reglas se ampliaron después de cada examen. La primera la reproduce `test_la_gramatica_sola_encuentra_nombres_que_nadie_anoto`.

En las notas del proyecto (60 oficiales, 7 variantes y 25 del stress-test) el motor no cambia ninguna palabra ni ningún resultado.

## Límites conocidos

- **Apodos que son palabras corrientes:** «el chino», «el flaco». Fueron la mayor parte de lo que quedó a la vista en el último examen.
- **Marcas de remedio que ninguna lista conoce, con mayúscula:** se tapan en cerca de 2 de cada 3 frases. Con una dosis, una vía o un verbo como «suspender» al lado, no.
- **Solo ve nombres.** RUT, teléfonos y direcciones los buscan los patrones de `privacidad.py`, que se revisan aparte. Uno ya conocido: en «Vive en Maipú 1234, usa insulina» el sello de la dirección tapa también la insulina. El caso termina en «revisar», no en una decisión equivocada.
- **Tapar nombres no es anonimizar.** La nota sigue teniendo edad, comuna y enfermedades.
- **Todo se midió con notas ficticias.** Antes de usarlo con notas reales hay que repetir el examen con ellas.

## Cómo cambiarlo

| Quiero… | Archivo en `asistente/nombres/` |
|---|---|
| que deje de tapar una palabra corriente o clínica | `lexico/clinicas.txt` |
| que reconozca un nombre o un apellido | `lexico/nombres.txt` |
| agregar un remedio, un lugar, un parentesco o un verbo | `lexico/clases.json` |
| cambiar un peso o agregar una regla de contexto | `reglas.json` (cada regla trae un ejemplo, y una prueba revisa que funcione) |

De dónde salió cada lista está en [FUENTES.md](../asistente/nombres/lexico/FUENTES.md). Para ver por qué se tapó o no una palabra, abre la pantalla (`python -m asistente pantalla`), entra a «Cómo funciona», procesa una nota y haz clic en la caja «Privacidad» del árbol. Después de cualquier cambio:

```powershell
python -m pytest tests/test_nombres.py tests/test_examen_de_nombres.py
```
