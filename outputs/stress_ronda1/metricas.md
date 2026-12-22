# Ronda 1 a ciegas, después de corregir · 25 notas

Estudio EST-01 · fecha de referencia 16-12-2026 · 25 notas etiquetadas: 10 candidatos, 7 no candidatos y 8 por revisar.

| Método | Candidatos perdidos (debe ser 0) | Costo ponderado (menor es mejor) | Exactitud | F1 macro |
|---|---|---|---|---|
| Asistente · doble lectura | 0 | 0 | 25/25 (100 %) | 1,00 |
| Solo reglas (lector A) | 0 | 0 | 25/25 (100 %) | 1,00 |
| Solo modelo local (lector B) | 0 | 6 | 23/25 (92 %) | 0,92 |
| B0 · regla simple de palabras clave | 9 | 130 | 8/25 (32 %) | 0,21 |
| B1 · palabras clave + negación + umbrales | 0 | 35 | 14/25 (56 %) | 0,49 |

Costo ponderado: perder un candidato = 10; mandar a no candidato un «revisar» = 5; falso candidato = 3; mandar a revisar algo decidible = 1.

## Matriz de confusión · Asistente · doble lectura

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 10 | 0 | 0 |
| no_candidato | 0 | 7 | 0 |
| revisar | 0 | 0 | 8 |

## Matriz de confusión · Solo reglas (lector A)

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 10 | 0 | 0 |
| no_candidato | 0 | 7 | 0 |
| revisar | 0 | 0 | 8 |

## Matriz de confusión · Solo modelo local (lector B)

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 9 | 0 | 1 |
| no_candidato | 0 | 7 | 0 |
| revisar | 0 | 1 | 7 |

Errores: STR-021 (revisar → no_candidato), STR-022 (candidato → revisar)

## Matriz de confusión · B0 · regla simple de palabras clave

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 1 | 9 | 0 |
| no_candidato | 0 | 7 | 0 |
| revisar | 0 | 8 | 0 |

Errores: STR-005 (revisar → no_candidato), STR-006 (candidato → no_candidato), STR-007 (revisar → no_candidato), STR-008 (candidato → no_candidato), STR-010 (revisar → no_candidato), STR-011 (revisar → no_candidato), STR-012 (candidato → no_candidato), STR-014 (candidato → no_candidato), STR-015 (candidato → no_candidato), STR-016 (candidato → no_candidato), STR-017 (revisar → no_candidato), STR-018 (revisar → no_candidato), STR-020 (candidato → no_candidato), STR-021 (revisar → no_candidato), STR-022 (candidato → no_candidato), STR-024 (candidato → no_candidato), STR-025 (revisar → no_candidato)

## Matriz de confusión · B1 · palabras clave + negación + umbrales

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 9 | 0 | 1 |
| no_candidato | 3 | 4 | 0 |
| revisar | 5 | 2 | 1 |

Errores: STR-002 (no_candidato → candidato), STR-003 (no_candidato → candidato), STR-004 (no_candidato → candidato), STR-005 (revisar → candidato), STR-007 (revisar → no_candidato), STR-010 (revisar → candidato), STR-011 (revisar → candidato), STR-017 (revisar → candidato), STR-018 (revisar → candidato), STR-021 (revisar → no_candidato), STR-022 (candidato → revisar)

## Exactitud por criterio

| Criterio | Asistente | Solo reglas | Solo modelo | Errores del asistente |
|---|---|---|---|---|
| edad | 25/25 | 25/25 | 22/25 | — |
| diagnostico | 25/25 | 25/25 | 25/25 | — |
| hba1c | 25/25 | 25/25 | 25/25 | — |
| embarazo | 25/25 | 25/25 | 24/25 | — |
| renal | 25/25 | 25/25 | 25/25 | — |
| insulina | 25/25 | 25/25 | 24/25 | — |
| otro_estudio | 25/25 | 25/25 | 25/25 | — |
| **Total** | 175/175 | 175/175 | 170/175 | |

## Doble lectura: cómo se resolvió cada criterio

| Vía | Criterios |
|---|---|
| coinciden | 170 |
| solo_reglas | 4 |
| completa_modelo | 0 |
| modelo_no_descarta_solo | 1 |
| discrepan | 0 |

Criterios sin acuerdo simple: STR-017 edad (solo_reglas), STR-018 edad (solo_reglas), STR-021 insulina (modelo_no_descarta_solo), STR-022 edad (solo_reglas), STR-022 embarazo (solo_reglas).

Lecturas del modelo descartadas por no pasar la verificación: 3.
- STR-017 · edad: la cita es demasiado corta
- STR-018 · edad: la cita es demasiado corta
- STR-022 · edad: la cita es demasiado corta

Carga del médico: 18 de 25 notas generan aviso; 7 quedan solo en la auditoría.
