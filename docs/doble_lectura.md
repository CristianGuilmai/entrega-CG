# Doble lectura: reglas y modelo local

Cada nota la leen dos lectores que no se ven entre sí. El modelo lee; el código verifica y calcula.

## Por qué dos lectores

Las bases piden cosas que un solo lector no garantiza a la vez:

- **R3, evidencia literal.** Un LLM solo puede inventar o parafrasear una cita.
- **R5, nunca perder un candidato y, ante la duda, revisar.** Las reglas solas no entienden redacciones no previstas, como «No se ha indicado nunca tratamiento alguno con insulina».
- **R6, nada personal hacia un modelo.** El modelo es local y ve solo el texto sanitizado.
- **Reproducibilidad.** Un LLM puede leer distinto entre versiones; la caché grabada no.

## Cómo funciona

```
                 ┌─► lector A: reglas con contexto ─────────────────────────────────────────────┐
texto sanitizado ┤                                                                              ▼
                 └─► lector B: LLM local ─► verificación en código ─► adjudicación por criterio ─► decisión
                     (solo 127.0.0.1;       ¿la cita está en la nota?      el modelo nunca
                      JSON con esquema:     ¿habla del tema? ¿trae el      descarta solo
                      cita + lectura)       número? umbrales en código
```

1. El modelo recibe solo la nota sanitizada. No ve las reglas, los umbrales ni lo que leyó el lector A.
2. Responde un JSON con esquema fijo. Para cada tema da primero la cita y después una lectura categórica, por ejemplo insulina = usa / no usa / suspendida / se plantea / no menciona. No decide la elegibilidad.
3. El código verifica cada lectura antes de usarla:
   - la cita existe en la nota, exacta o con diferencias solo de espacios, mayúsculas o tildes; lo que se muestra es siempre el texto original;
   - no toca un dato personal oculto;
   - habla del tema: una cita de insulina nombra la insulina, un análogo o una bomba;
   - el número o la fecha que informa el modelo está dentro de la cita, incluso escrito con palabras («veinticinco»);
   - los umbrales (40–75 años, HbA1c 7,5–10,0 %, VFG < 30, 1 año, 6 meses) los aplica el código.

   Una lectura que no pasa se descarta y queda registrada con su motivo.
4. Adjudicación, criterio por criterio:

   | Situación | Resultado | Vía |
   |---|---|---|
   | Los dos lectores coinciden | Lo que dicen | `coinciden` |
   | El modelo no lo menciona o su lectura no se pudo verificar | Lo que dicen las reglas | `solo_reglas` |
   | Las reglas no lo resuelven y el modelo, con cita verificada, lee algo a favor del paciente | Lo que lee el modelo, marcado «lo leyó la IA» | `completa_modelo` |
   | Las reglas no lo resuelven y el modelo lee una exclusión | *Revisar*, con la cita del modelo | `modelo_no_descarta_solo` |
   | Los dos lectores leen cosas distintas | *Revisar*, con las dos citas | `discrepan` |

   Si ninguno resuelve el criterio pero el modelo encontró la frase, la evidencia la muestra en vez de decir que la nota no habla del tema.

**Consecuencia: el modelo nunca descarta a nadie por sí solo.** Puede confirmar a las reglas, completar un dato a favor o mandar a revisar. Cuando completa un dato, el aviso mismo lo dice («Confirme insulina: lo leyó solo la IA»), no solo la tabla de evidencia. Un test lo comprueba para toda combinación de lecturas y otro sobre las 60 notas.

## Cuánto aporta cada lector

En las notas del paquete los dos leen igual de bien: 30/30 cada uno. La diferencia aparece cuando cambia la redacción. En [55 notas con frases que nadie previó](validacion.md#redacciones-que-nadie-previó), las reglas solas aciertan 18, el modelo solo 34 y los dos juntos 39, sin perder candidatos.

## Elección del modelo

Se probaron 3 modelos actuales que caben en 11 GB de VRAM, con el mismo prompt, las mismas notas y la misma verificación. Detalle en [`outputs/comparacion_modelos.md`](../outputs/comparacion_modelos.md).

| Modelo | Licencia | Solo modelo: exactitud | Criterios (solo modelo) | Lecturas descartadas por la verificación | Doble lectura | Segundos por nota |
|---|---|---|---|---|---|---|
| `gemma4:12b` **(elegido)** | Apache 2.0 | 30/30 | 210/210 | 0 | 30/30 | 5,2 |
| `ministral-3:8b` | Apache 2.0 | 30/30 | 210/210 | 0 | 30/30 | 7,1 |
| `medgemma2:e4b` | Health AI Developer Foundations | 16/30 | 141/210 | 59 | 30/30 | 4,8 |

- `gemma4:12b` y `ministral-3:8b` leen igual de bien el paquete. Gana `gemma4:12b` por velocidad, y en las [variantes difíciles](validacion.md) la verificación no le descartó ninguna lectura (a `ministral-3:8b`, una).
- `medgemma2:e4b`, la versión médica, copia solo el valor («50», «9,0 %») en vez de la frase, así que la verificación descarta 59 de sus lecturas. Aun así, la doble lectura queda en 30/30: lo que el modelo no respalda con una cita verificable no se usa.
- El modelo queda fijado por su digest en el manifest. Las tres cachés están versionadas, así que la comparación también se reproduce sin Ollama.
