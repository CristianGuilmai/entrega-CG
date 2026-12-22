# Evaluación sobre las 30 notas etiquetadas

Estudio EST-01 · fecha de referencia 16-12-2026 · 30 notas etiquetadas: 10 candidatos, 14 no candidatos y 6 por revisar.

| Método | Candidatos perdidos (debe ser 0) | Costo ponderado (menor es mejor) | Exactitud | F1 macro |
|---|---|---|---|---|
| Asistente · doble lectura | 0 | 0 | 30/30 (100 %) | 1,00 |
| Solo reglas (lector A) | 0 | 0 | 30/30 (100 %) | 1,00 |
| Solo modelo local (lector B) | 0 | 0 | 30/30 (100 %) | 1,00 |
| B0 · regla simple de palabras clave | 10 | 130 | 14/30 (47 %) | 0,21 |
| B1 · palabras clave + negación + umbrales | 0 | 21 | 23/30 (77 %) | 0,65 |

Costo ponderado: perder un candidato = 10; mandar a no candidato un «revisar» = 5; falso candidato = 3; mandar a revisar algo decidible = 1.

## Matriz de confusión · Asistente · doble lectura

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 10 | 0 | 0 |
| no_candidato | 0 | 14 | 0 |
| revisar | 0 | 0 | 6 |

## Matriz de confusión · Solo reglas (lector A)

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 10 | 0 | 0 |
| no_candidato | 0 | 14 | 0 |
| revisar | 0 | 0 | 6 |

## Matriz de confusión · Solo modelo local (lector B)

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 10 | 0 | 0 |
| no_candidato | 0 | 14 | 0 |
| revisar | 0 | 0 | 6 |

## Matriz de confusión · B0 · regla simple de palabras clave

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 0 | 10 | 0 |
| no_candidato | 0 | 14 | 0 |
| revisar | 0 | 6 | 0 |

Errores: NOTA-003 (candidato → no_candidato), NOTA-006 (candidato → no_candidato), NOTA-010 (candidato → no_candidato), NOTA-015 (revisar → no_candidato), NOTA-017 (revisar → no_candidato), NOTA-019 (revisar → no_candidato), NOTA-022 (candidato → no_candidato), NOTA-024 (revisar → no_candidato), NOTA-025 (revisar → no_candidato), NOTA-032 (candidato → no_candidato), NOTA-035 (candidato → no_candidato), NOTA-038 (candidato → no_candidato), NOTA-045 (revisar → no_candidato), NOTA-049 (candidato → no_candidato), NOTA-051 (candidato → no_candidato), NOTA-052 (candidato → no_candidato)

## Matriz de confusión · B1 · palabras clave + negación + umbrales

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 10 | 0 | 0 |
| no_candidato | 2 | 12 | 0 |
| revisar | 5 | 0 | 1 |

Errores: NOTA-015 (revisar → candidato), NOTA-017 (revisar → candidato), NOTA-019 (revisar → candidato), NOTA-020 (no_candidato → candidato), NOTA-024 (revisar → candidato), NOTA-045 (revisar → candidato), NOTA-060 (no_candidato → candidato)

## Exactitud por criterio

| Criterio | Asistente | Solo reglas | Solo modelo | Errores del asistente |
|---|---|---|---|---|
| edad | 30/30 | 30/30 | 30/30 | — |
| diagnostico | 30/30 | 30/30 | 30/30 | — |
| hba1c | 30/30 | 30/30 | 30/30 | — |
| embarazo | 30/30 | 30/30 | 30/30 | — |
| renal | 30/30 | 30/30 | 30/30 | — |
| insulina | 30/30 | 30/30 | 30/30 | — |
| otro_estudio | 30/30 | 30/30 | 30/30 | — |
| **Total** | 210/210 | 210/210 | 210/210 | |

## Doble lectura: cómo se resolvió cada criterio

| Vía | Criterios |
|---|---|
| coinciden | 210 |
| solo_reglas | 0 |
| completa_modelo | 0 |
| modelo_no_descarta_solo | 0 |
| discrepan | 0 |

Lecturas del modelo descartadas por no pasar la verificación: 0.

Carga del médico: 16 de 30 notas generan aviso; 14 quedan solo en la auditoría.
