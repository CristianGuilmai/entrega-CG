# Redacciones que nadie previó · 55 notas

Estudio EST-01 · fecha de referencia 16-12-2026 · 55 notas etiquetadas: 35 candidatos, 17 no candidatos y 3 por revisar.

| Método | Candidatos perdidos (debe ser 0) | Costo ponderado (menor es mejor) | Exactitud | F1 macro |
|---|---|---|---|---|
| Asistente · doble lectura | 0 | 16 | 39/55 (71 %) | 0,57 |
| Solo reglas (lector A) | 0 | 37 | 18/55 (33 %) | 0,36 |
| Solo modelo local (lector B) | 0 | 21 | 34/55 (62 %) | 0,58 |
| B0 · regla simple de palabras clave | 35 | 365 | 17/55 (31 %) | 0,16 |
| B1 · palabras clave + negación + umbrales | 13 | 179 | 25/55 (45 %) | 0,30 |

Costo ponderado: perder un candidato = 10; mandar a no candidato un «revisar» = 5; falso candidato = 3; mandar a revisar algo decidible = 1.

## Matriz de confusión · Asistente · doble lectura

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 30 | 0 | 5 |
| no_candidato | 0 | 6 | 11 |
| revisar | 0 | 0 | 3 |

Errores: RED-016 (no_candidato → revisar), RED-017 (no_candidato → revisar), RED-019 (no_candidato → revisar), RED-023 (candidato → revisar), RED-031 (no_candidato → revisar), RED-032 (no_candidato → revisar), RED-033 (no_candidato → revisar), RED-035 (candidato → revisar), RED-036 (candidato → revisar), RED-042 (no_candidato → revisar), RED-044 (candidato → revisar), RED-045 (candidato → revisar), RED-047 (no_candidato → revisar), RED-050 (no_candidato → revisar), RED-054 (no_candidato → revisar), RED-055 (no_candidato → revisar)

## Matriz de confusión · Solo reglas (lector A)

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 9 | 0 | 26 |
| no_candidato | 0 | 6 | 11 |
| revisar | 0 | 0 | 3 |

Errores: RED-001 (candidato → revisar), RED-002 (candidato → revisar), RED-003 (candidato → revisar), RED-004 (candidato → revisar), RED-005 (candidato → revisar), RED-006 (candidato → revisar), RED-007 (candidato → revisar), RED-008 (candidato → revisar), RED-009 (candidato → revisar), RED-010 (candidato → revisar), RED-011 (candidato → revisar), RED-012 (candidato → revisar), RED-013 (candidato → revisar), RED-016 (no_candidato → revisar), RED-017 (no_candidato → revisar), RED-019 (no_candidato → revisar), RED-023 (candidato → revisar), RED-024 (candidato → revisar), RED-025 (candidato → revisar), RED-026 (candidato → revisar), RED-027 (candidato → revisar), RED-028 (candidato → revisar), RED-030 (candidato → revisar), RED-031 (no_candidato → revisar), RED-032 (no_candidato → revisar), RED-033 (no_candidato → revisar), RED-035 (candidato → revisar), RED-036 (candidato → revisar), RED-042 (no_candidato → revisar), RED-044 (candidato → revisar), RED-045 (candidato → revisar), RED-047 (no_candidato → revisar), RED-048 (candidato → revisar), RED-050 (no_candidato → revisar), RED-053 (candidato → revisar), RED-054 (no_candidato → revisar), RED-055 (no_candidato → revisar)

## Matriz de confusión · Solo modelo local (lector B)

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 19 | 0 | 16 |
| no_candidato | 0 | 12 | 5 |
| revisar | 0 | 0 | 3 |

Errores: RED-009 (candidato → revisar), RED-018 (no_candidato → revisar), RED-019 (no_candidato → revisar), RED-023 (candidato → revisar), RED-024 (candidato → revisar), RED-025 (candidato → revisar), RED-026 (candidato → revisar), RED-027 (candidato → revisar), RED-028 (candidato → revisar), RED-035 (candidato → revisar), RED-036 (candidato → revisar), RED-038 (candidato → revisar), RED-040 (candidato → revisar), RED-042 (no_candidato → revisar), RED-043 (no_candidato → revisar), RED-044 (candidato → revisar), RED-045 (candidato → revisar), RED-046 (candidato → revisar), RED-047 (no_candidato → revisar), RED-048 (candidato → revisar), RED-049 (candidato → revisar)

## Matriz de confusión · B0 · regla simple de palabras clave

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 0 | 35 | 0 |
| no_candidato | 0 | 17 | 0 |
| revisar | 0 | 3 | 0 |

Errores: RED-001 (candidato → no_candidato), RED-002 (candidato → no_candidato), RED-003 (candidato → no_candidato), RED-004 (candidato → no_candidato), RED-005 (candidato → no_candidato), RED-006 (candidato → no_candidato), RED-007 (candidato → no_candidato), RED-008 (candidato → no_candidato), RED-009 (candidato → no_candidato), RED-010 (candidato → no_candidato), RED-011 (candidato → no_candidato), RED-012 (candidato → no_candidato), RED-013 (candidato → no_candidato), RED-020 (revisar → no_candidato), RED-021 (revisar → no_candidato), RED-022 (revisar → no_candidato), RED-023 (candidato → no_candidato), RED-024 (candidato → no_candidato), RED-025 (candidato → no_candidato), RED-026 (candidato → no_candidato), RED-027 (candidato → no_candidato), RED-028 (candidato → no_candidato), RED-029 (candidato → no_candidato), RED-030 (candidato → no_candidato), RED-034 (candidato → no_candidato), RED-035 (candidato → no_candidato), RED-036 (candidato → no_candidato), RED-037 (candidato → no_candidato), RED-038 (candidato → no_candidato), RED-039 (candidato → no_candidato), RED-040 (candidato → no_candidato), RED-044 (candidato → no_candidato), RED-045 (candidato → no_candidato), RED-046 (candidato → no_candidato), RED-048 (candidato → no_candidato), RED-049 (candidato → no_candidato), RED-052 (candidato → no_candidato), RED-053 (candidato → no_candidato)

## Matriz de confusión · B1 · palabras clave + negación + umbrales

| real \ predicho | candidato | no_candidato | revisar |
|---|---|---|---|
| candidato | 19 | 13 | 3 |
| no_candidato | 10 | 6 | 1 |
| revisar | 0 | 3 | 0 |

Errores: RED-001 (candidato → no_candidato), RED-002 (candidato → no_candidato), RED-003 (candidato → no_candidato), RED-004 (candidato → no_candidato), RED-005 (candidato → no_candidato), RED-006 (candidato → no_candidato), RED-007 (candidato → no_candidato), RED-008 (candidato → no_candidato), RED-009 (candidato → no_candidato), RED-010 (candidato → no_candidato), RED-011 (candidato → no_candidato), RED-012 (candidato → no_candidato), RED-013 (candidato → no_candidato), RED-020 (revisar → no_candidato), RED-021 (revisar → no_candidato), RED-022 (revisar → no_candidato), RED-031 (no_candidato → candidato), RED-032 (no_candidato → candidato), RED-033 (no_candidato → candidato), RED-041 (no_candidato → candidato), RED-042 (no_candidato → candidato), RED-043 (no_candidato → candidato), RED-044 (candidato → revisar), RED-045 (candidato → revisar), RED-046 (candidato → revisar), RED-047 (no_candidato → revisar), RED-050 (no_candidato → candidato), RED-051 (no_candidato → candidato), RED-054 (no_candidato → candidato), RED-055 (no_candidato → candidato)

## Exactitud por criterio

| Criterio | Asistente | Solo reglas | Solo modelo | Errores del asistente |
|---|---|---|---|---|
| edad | 55/55 | 55/55 | 36/55 | — |
| diagnostico | 52/55 | 52/55 | 51/55 | RED-035 (cumple → sin_info), RED-036 (cumple → sin_info), RED-042 (no_cumple → sin_info) |
| hba1c | 52/55 | 52/55 | 51/55 | RED-044 (cumple → sin_info), RED-045 (cumple → sin_info), RED-047 (no_cumple → sin_info) |
| embarazo | 53/55 | 52/55 | 55/55 | RED-054 (cumple → sin_info), RED-055 (cumple → sin_info) |
| renal | 54/55 | 53/55 | 55/55 | RED-050 (cumple → sin_info) |
| insulina | 52/55 | 39/55 | 53/55 | RED-016 (cumple → sin_info), RED-017 (cumple → sin_info), RED-019 (cumple → sin_info) |
| otro_estudio | 51/55 | 45/55 | 54/55 | RED-023 (no_cumple → sin_info), RED-031 (cumple → sin_info), RED-032 (cumple → sin_info), RED-033 (cumple → sin_info) |
| **Total** | 369/385 | 348/385 | 355/385 | |

## Doble lectura: cómo se resolvió cada criterio

| Vía | Criterios |
|---|---|
| coinciden | 334 |
| solo_reglas | 22 |
| completa_modelo | 21 |
| modelo_no_descarta_solo | 8 |
| discrepan | 0 |

Criterios sin acuerdo simple: RED-001 insulina (completa_modelo), RED-002 insulina (completa_modelo), RED-003 insulina (completa_modelo), RED-004 insulina (completa_modelo), RED-005 insulina (completa_modelo), RED-006 insulina (completa_modelo), RED-007 insulina (completa_modelo), RED-008 insulina (completa_modelo), RED-009 edad (solo_reglas), RED-009 insulina (completa_modelo), RED-010 insulina (completa_modelo), RED-011 insulina (completa_modelo), RED-012 insulina (completa_modelo), RED-013 insulina (completa_modelo), RED-016 insulina (modelo_no_descarta_solo), RED-017 edad (solo_reglas), RED-017 insulina (modelo_no_descarta_solo), RED-018 insulina (solo_reglas), RED-024 edad (solo_reglas), RED-024 otro_estudio (completa_modelo), RED-025 edad (solo_reglas), RED-025 otro_estudio (completa_modelo), RED-026 edad (solo_reglas), RED-026 otro_estudio (completa_modelo), RED-027 edad (solo_reglas), RED-027 otro_estudio (completa_modelo), RED-028 edad (solo_reglas), RED-028 otro_estudio (completa_modelo), RED-030 otro_estudio (completa_modelo), RED-031 otro_estudio (modelo_no_descarta_solo), RED-032 otro_estudio (modelo_no_descarta_solo), RED-033 otro_estudio (modelo_no_descarta_solo), RED-036 edad (solo_reglas), RED-038 edad (solo_reglas), RED-040 edad (solo_reglas), RED-042 edad (solo_reglas), RED-043 diagnostico (solo_reglas), RED-044 edad (solo_reglas), RED-045 edad (solo_reglas), RED-046 edad (solo_reglas), RED-046 hba1c (solo_reglas), RED-047 edad (solo_reglas), RED-048 edad (solo_reglas), RED-048 renal (completa_modelo), RED-049 edad (solo_reglas), RED-050 edad (solo_reglas), RED-050 renal (modelo_no_descarta_solo), RED-051 edad (solo_reglas), RED-053 embarazo (completa_modelo), RED-054 embarazo (modelo_no_descarta_solo), RED-055 embarazo (modelo_no_descarta_solo).

Lecturas del modelo descartadas por no pasar la verificación: 25.
- RED-009 · edad: la cita es demasiado corta
- RED-017 · edad: la cita es demasiado corta
- RED-019 · insulina: la cita no habla del tema
- RED-024 · edad: la cita es demasiado corta
- RED-025 · edad: la cita es demasiado corta
- RED-026 · edad: la cita es demasiado corta
- RED-027 · edad: la cita es demasiado corta
- RED-028 · edad: la cita es demasiado corta
- RED-036 · edad: la cita es demasiado corta
- RED-038 · edad: la cita es demasiado corta
- RED-040 · edad: la cita es demasiado corta
- RED-042 · edad: la cita es demasiado corta
- RED-043 · diagnostico: la fecha «Este año» no está en la cita
- RED-044 · edad: la cita es demasiado corta
- RED-044 · hba1c: la cita es demasiado corta
- RED-045 · edad: la cita es demasiado corta
- RED-045 · hba1c: la cita no habla del tema
- RED-046 · edad: la cita es demasiado corta
- RED-046 · hba1c: la cita no habla del tema
- RED-047 · edad: la cita es demasiado corta
- RED-047 · hba1c: la cita no habla del tema
- RED-048 · edad: la cita es demasiado corta
- RED-049 · edad: la cita es demasiado corta
- RED-050 · edad: la cita es demasiado corta
- RED-051 · edad: la cita es demasiado corta

Carga del médico: 49 de 55 notas generan aviso; 6 quedan solo en la auditoría.
