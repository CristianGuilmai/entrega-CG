# Variantes difíciles (no ciegas) · 7 notas

Estudio EST-01 · fecha de referencia 16-12-2026 · 7 notas etiquetadas: 4 candidatos, 3 no candidatos y 0 por revisar.

| Método | Candidatos perdidos (debe ser 0) | Costo ponderado (menor es mejor) | Exactitud | F1 macro |
|---|---|---|---|---|
| Asistente · doble lectura | 0 | 4 | 3/7 (43 %) | 0,29 |
| Solo reglas (lector A) | 0 | 6 | 1/7 (14 %) | 0,13 |
| Solo modelo local (lector B) | 0 | 1 | 6/7 (86 %) | 0,62 |
| B0 · regla simple de palabras clave | 4 | 40 | 3/7 (43 %) | 0,53 |
| B1 · palabras clave + negación + umbrales | 1 | 17 | 3/7 (43 %) | 0,30 |

Costo ponderado: perder un candidato = 10; mandar a no candidato un «revisar» = 5; falso candidato = 3; mandar a revisar algo decidible = 1.

## Matriz de confusión · Asistente · doble lectura

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 3 | 0 | 1 |
| no_candidato | 0 | 0 | 3 |
| revisar | 0 | 0 | 0 |

Errores: VAR-001 (no_candidato → revisar), VAR-002 (no_candidato → revisar), VAR-003 (no_candidato → revisar), VAR-005 (candidato → revisar)

## Matriz de confusión · Solo reglas (lector A)

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 1 | 0 | 3 |
| no_candidato | 0 | 0 | 3 |
| revisar | 0 | 0 | 0 |

Errores: VAR-001 (no_candidato → revisar), VAR-002 (no_candidato → revisar), VAR-003 (no_candidato → revisar), VAR-004 (candidato → revisar), VAR-005 (candidato → revisar), VAR-007 (candidato → revisar)

## Matriz de confusión · Solo modelo local (lector B)

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 3 | 0 | 1 |
| no_candidato | 0 | 3 | 0 |
| revisar | 0 | 0 | 0 |

Errores: VAR-005 (candidato → revisar)

## Matriz de confusión · B0 · regla simple de palabras clave

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 0 | 4 | 0 |
| no_candidato | 0 | 3 | 0 |
| revisar | 0 | 0 | 0 |

Errores: VAR-004 (candidato → no_candidato), VAR-005 (candidato → no_candidato), VAR-006 (candidato → no_candidato), VAR-007 (candidato → no_candidato)

## Matriz de confusión · B1 · palabras clave + negación + umbrales

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 2 | 1 | 1 |
| no_candidato | 2 | 1 | 0 |
| revisar | 0 | 0 | 0 |

Errores: VAR-002 (no_candidato → candidato), VAR-003 (no_candidato → candidato), VAR-004 (candidato → no_candidato), VAR-005 (candidato → revisar)

## Exactitud por criterio

| Criterio | Asistente | Solo reglas | Solo modelo | Errores del asistente |
|---|---|---|---|---|
| edad | 6/7 | 6/7 | 6/7 | VAR-005 (cumple → sin_info) |
| diagnostico | 7/7 | 7/7 | 7/7 | — |
| hba1c | 7/7 | 7/7 | 7/7 | — |
| embarazo | 7/7 | 7/7 | 7/7 | — |
| renal | 6/7 | 6/7 | 7/7 | VAR-003 (cumple → sin_info) |
| insulina | 5/7 | 4/7 | 7/7 | VAR-001 (cumple → sin_info), VAR-002 (cumple → sin_info) |
| otro_estudio | 7/7 | 6/7 | 7/7 | — |
| **Total** | 45/49 | 43/49 | 48/49 | |

## Doble lectura: cómo se resolvió cada criterio

| Vía | Criterios |
|---|---|
| coinciden | 44 |
| solo_reglas | 0 |
| completa_modelo | 2 |
| modelo_no_descarta_solo | 3 |
| discrepan | 0 |

Criterios sin acuerdo simple: VAR-001 insulina (modelo_no_descarta_solo), VAR-002 insulina (modelo_no_descarta_solo), VAR-003 renal (modelo_no_descarta_solo), VAR-004 insulina (completa_modelo), VAR-007 otro_estudio (completa_modelo).

Lecturas del modelo descartadas por no pasar la verificación: 0.

Carga del médico: 7 de 7 notas generan aviso; 0 quedan solo en la auditoría.
