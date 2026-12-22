# Avisos al médico tratante · EST-01

Fecha de referencia: 16-12-2026. Notas procesadas: 60. Posibles candidatos: 20 · revisar: 12 · no candidatos: 28.

Doble lectura: reglas + modelo local `gemma4:12b` (solo ve el texto sanitizado). La columna «Reglas / modelo» muestra qué leyó cada uno; si discrepan, el criterio queda para revisar.

Los avisos van solo al médico tratante y usan solo el código del paciente. El asistente no contacta pacientes y no decide: el médico registra si vio el aviso, si acepta evaluar o si descarta.

Orden de prioridad: 1 = posible candidato · 2 = revisar, falta 1 dato · 3 = revisar, faltan 2 o más.

## Prioridad 1 · posibles candidatos (20)

#### PAC-301 · posible candidato · prioridad 1

Para: médico tratante `MED-05` · nota `NOTA-001` · CIE-10 E11

> EST-01: PAC-301 es posible candidato. Cumple: edad 71, DM2 desde ene-2019, HbA1c 7,6 %, VFG 91, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 71 años: dentro de 40–75. | «Paciente hombre de 71 años» [48:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada ene-2019: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en enero de 2019» [90:145] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 7,6 %: dentro de 7,5–10,0 %. | «HbA1c 7,6 %» [190:201] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | «Paciente hombre de 71 años» [48:74] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 91: sin insuficiencia renal grave. | «VFG estimada 91 mL/min» [265:287] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [388:400] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [402:441] |

#### PAC-302 · posible candidato · prioridad 1

Para: médico tratante `MED-01` · nota `NOTA-002` · CIE-10 E11

> EST-01: PAC-302 es posible candidato. Cumple: edad 59, DM2 desde nov-2023, HbA1c 8,6 %, VFG 80, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 59 años: dentro de 40–75. | «Paciente mujer de 59 años» [48:73] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada nov-2023: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en noviembre de 2023» [89:148] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,6 %: dentro de 7,5–10,0 %. | «HbA1c 8,6 %» [193:204] |
| embarazo | — no aplica | — / — | 59 años (más de 50): el criterio no aplica. | «Paciente mujer de 59 años» [48:73] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 80: sin insuficiencia renal grave. | «VFG estimada 80 mL/min» [269:291] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [392:404] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | Estudio terminado en ene-2025: fuera de los últimos 6 meses (desde el 16-06-2026). | «Participó en un estudio que terminó en enero de 2025» [406:458] |

#### PAC-303 · posible candidato · prioridad 1

Para: médico tratante `MED-04` · nota `NOTA-003` · CIE-10 E11

> EST-01: PAC-303 es posible candidato. Cumple: edad 50, DM2 desde abr-2019, HbA1c 9,1 %, VFG 93, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 50 años: dentro de 40–75. | «Paciente hombre de 50 años» [48:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada abr-2019: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en abril de 2019» [90:145] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 9,1 %: dentro de 7,5–10,0 %. | «HbA1c 9,1 %» [190:201] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | «Paciente hombre de 50 años» [48:74] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 93: sin insuficiencia renal grave. | «VFG estimada 93 mL/min» [266:288] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [389:401] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [403:442] |

#### PAC-306 · posible candidato · prioridad 1

Para: médico tratante `MED-03` · nota `NOTA-006` · CIE-10 E11

> EST-01: PAC-306 es posible candidato. Cumple: edad 70, DM2 desde nov-2024, HbA1c 7,8 %, VFG 75, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 70 años: dentro de 40–75. | «Paciente mujer de 70 años» [48:73] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada nov-2024: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en noviembre de 2024» [89:148] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 7,8 %: dentro de 7,5–10,0 %. | «HbA1c 7,8 %» [193:204] |
| embarazo | — no aplica | — / — | 70 años (más de 50): el criterio no aplica. | «Paciente mujer de 70 años» [48:73] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 75: sin insuficiencia renal grave. | «VFG estimada 75 mL/min» [269:291] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «No usa insulina» [391:406] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [408:447] |

#### PAC-307 · posible candidato · prioridad 1

Para: médico tratante `MED-02` · nota `NOTA-007` · CIE-10 E11

> EST-01: PAC-307 es posible candidato. Cumple: edad 57, DM2 desde nov-2021, HbA1c 9,0 %, VFG 73, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 57 años: dentro de 40–75. | «Paciente hombre de 57 años» [49:75] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada nov-2021: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en noviembre de 2021» [91:150] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 9,0 %: dentro de 7,5–10,0 %. | «HbA1c 9,0 %» [195:206] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | «Paciente hombre de 57 años» [49:75] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 73: sin insuficiencia renal grave. | «VFG estimada 73 mL/min» [271:293] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «No usa insulina» [393:408] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | Estudio terminado en ene-2025: fuera de los últimos 6 meses (desde el 16-06-2026). | «Participó en un estudio que terminó en enero de 2025» [410:462] |

#### PAC-310 · posible candidato · prioridad 1

Para: médico tratante `MED-05` · nota `NOTA-010` · CIE-10 E11

> EST-01: PAC-310 es posible candidato. Cumple: edad 67, DM2 desde jul-2023, HbA1c 8,2 %, VFG 90, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 67 años: dentro de 40–75. | «Paciente mujer de 67 años» [48:73] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada jul-2023: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en julio de 2023» [89:144] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,2 %: dentro de 7,5–10,0 %. | «HbA1c 8,2 %» [189:200] |
| embarazo | — no aplica | — / — | 67 años (más de 50): el criterio no aplica. | «Paciente mujer de 67 años» [48:73] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 90: sin insuficiencia renal grave. | «VFG estimada 90 mL/min» [265:287] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [388:400] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [402:441] |

#### PAC-311 · posible candidato · prioridad 1

Para: médico tratante `MED-03` · nota `NOTA-011` · CIE-10 E11

> EST-01: PAC-311 es posible candidato. Cumple: edad 45, DM2 desde jul-2023, HbA1c 9,0 %, VFG 102, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 45 años: dentro de 40–75. | «Paciente hombre de 45 años» [48:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada jul-2023: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en julio de 2023» [90:145] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 9,0 %: dentro de 7,5–10,0 %. | «HbA1c 9,0 %» [190:201] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | «Paciente hombre de 45 años» [48:74] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 102: sin insuficiencia renal grave. | «VFG estimada 102 mL/min» [266:289] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [390:402] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [404:443] |

#### PAC-322 · posible candidato · prioridad 1

Para: médico tratante `MED-02` · nota `NOTA-022` · CIE-10 E11

> EST-01: PAC-322 es posible candidato. Cumple: edad 56, DM2 desde abr-2024, HbA1c 8,9 %, VFG 68, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 56 años: dentro de 40–75. | «Paciente hombre de 56 años» [49:75] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada abr-2024: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en abril de 2024» [91:146] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,9 %: dentro de 7,5–10,0 %. | «HbA1c 8,9 %» [191:202] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | «Paciente hombre de 56 años» [49:75] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 68: sin insuficiencia renal grave. | «VFG estimada 68 mL/min» [267:289] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [390:402] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [404:443] |

#### PAC-323 · posible candidato · prioridad 1

Para: médico tratante `MED-03` · nota `NOTA-023` · CIE-10 E11

> EST-01: PAC-323 es posible candidato. Cumple: edad 50, DM2 desde sep-2021, HbA1c 9,5 %, sin embarazo, VFG 99, sin insulina, sin otro estudio. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_47 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 50 años: dentro de 40–75. | «Paciente mujer de 50 años» [49:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada sep-2021: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en septiembre de 2021» [90:150] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 9,5 %: dentro de 7,5–10,0 %. | «HbA1c 9,5 %» [195:206] |
| embarazo | ✔ sin exclusión | ✔ / ✔ | Embarazo descartado en la nota. | «Test de embarazo negativo» [408:433] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 99: sin insuficiencia renal grave. | «VFG estimada 99 mL/min» [271:293] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [394:406] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | Estudio terminado en ene-2025: fuera de los últimos 6 meses (desde el 16-06-2026). | «Participó en un estudio que terminó en enero de 2025» [435:487] |

#### PAC-329 · posible candidato · prioridad 1

Para: médico tratante `MED-01` · nota `NOTA-029` · CIE-10 E11

> EST-01: PAC-329 es posible candidato. Cumple: edad 43, DM2 desde sep-2019, HbA1c 8,3 %, sin embarazo, VFG 108, sin insulina, sin otro estudio. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_47 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 43 años: dentro de 40–75. | «Paciente mujer de 43 años» [48:73] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada sep-2019: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en septiembre de 2019» [89:149] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,3 %: dentro de 7,5–10,0 %. | «HbA1c 8,3 %» [194:205] |
| embarazo | ✔ sin exclusión | ✔ / ✔ | Embarazo descartado en la nota. | «Test de embarazo negativo» [410:435] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 108: sin insuficiencia renal grave. | «VFG estimada 108 mL/min» [270:293] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «No usa insulina» [393:408] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [437:476] |

#### PAC-331 · posible candidato · prioridad 1

Para: médico tratante `MED-06` · nota `NOTA-031` · CIE-10 E11

> EST-01: PAC-331 es posible candidato. Cumple: edad 48, DM2 desde nov-2024, HbA1c 9,8 %, VFG 73, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 48 años: dentro de 40–75. | «Paciente hombre de 48 años» [49:75] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada nov-2024: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en noviembre de 2024» [91:150] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 9,8 %: dentro de 7,5–10,0 %. | «HbA1c 9,8 %» [195:206] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | «Paciente hombre de 48 años» [49:75] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 73: sin insuficiencia renal grave. | «VFG estimada 73 mL/min» [271:293] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [394:406] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [408:447] |

#### PAC-332 · posible candidato · prioridad 1

Para: médico tratante `MED-01` · nota `NOTA-032` · CIE-10 E11

> EST-01: PAC-332 es posible candidato. Cumple: edad 43, DM2 desde ene-2024, HbA1c 9,7 %, sin embarazo, VFG 67, sin insulina, sin otro estudio. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_47 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 43 años: dentro de 40–75. | «Paciente mujer de 43 años» [48:73] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada ene-2024: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en enero de 2024» [89:144] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 9,7 %: dentro de 7,5–10,0 %. | «HbA1c 9,7 %» [189:200] |
| embarazo | ✔ sin exclusión | ✔ / ✔ | Embarazo descartado en la nota. | «Test de embarazo negativo» [402:427] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 67: sin insuficiencia renal grave. | «VFG estimada 67 mL/min» [265:287] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [388:400] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [429:468] |

#### PAC-335 · posible candidato · prioridad 1

Para: médico tratante `MED-02` · nota `NOTA-035` · CIE-10 E11

> EST-01: PAC-335 es posible candidato. Cumple: edad 43, DM2 desde nov-2022, HbA1c 7,9 %, VFG 108, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 43 años: dentro de 40–75. | «Paciente hombre de 43 años» [48:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada nov-2022: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en noviembre de 2022» [90:149] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 7,9 %: dentro de 7,5–10,0 %. | «HbA1c 7,9 %» [194:205] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | «Paciente hombre de 43 años» [48:74] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 108: sin insuficiencia renal grave. | «VFG estimada 108 mL/min» [269:292] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «No usa insulina» [392:407] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | Estudio terminado en ene-2025: fuera de los últimos 6 meses (desde el 16-06-2026). | «Participó en un estudio que terminó en enero de 2025» [409:461] |

#### PAC-338 · posible candidato · prioridad 1

Para: médico tratante `MED-03` · nota `NOTA-038` · CIE-10 E11

> EST-01: PAC-338 es posible candidato. Cumple: edad 44, DM2 desde jul-2023, HbA1c 8,0 %, sin embarazo, VFG 56, sin insulina, sin otro estudio. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_47 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 44 años: dentro de 40–75. | «Paciente mujer de 44 años» [48:73] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada jul-2023: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en julio de 2023» [89:144] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,0 %: dentro de 7,5–10,0 %. | «HbA1c 8,0 %» [189:200] |
| embarazo | ✔ sin exclusión | ✔ / ✔ | Embarazo descartado en la nota. | «Test de embarazo negativo» [402:427] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 56: sin insuficiencia renal grave. | «VFG estimada 56 mL/min» [265:287] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [388:400] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [429:468] |

#### PAC-341 · posible candidato · prioridad 1

Para: médico tratante `MED-02` · nota `NOTA-041` · CIE-10 E11

> EST-01: PAC-341 es posible candidato. Cumple: edad 49, DM2 desde jul-2020, HbA1c 8,5 %, VFG 88, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 49 años: dentro de 40–75. | «Paciente hombre de 49 años» [49:75] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada jul-2020: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en julio de 2020» [91:146] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,5 %: dentro de 7,5–10,0 %. | «HbA1c 8,5 %» [191:202] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | «Paciente hombre de 49 años» [49:75] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 88: sin insuficiencia renal grave. | «VFG estimada 88 mL/min» [266:288] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «No usa insulina» [388:403] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [405:444] |

#### PAC-349 · posible candidato · prioridad 1

Para: médico tratante `MED-03` · nota `NOTA-049` · CIE-10 E11

> EST-01: PAC-349 es posible candidato. Cumple: edad 48, DM2 desde mar-2022, HbA1c 8,8 %, sin embarazo, VFG 77, sin insulina, sin otro estudio. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_47 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 48 años: dentro de 40–75. | «Paciente mujer de 48 años» [48:73] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada mar-2022: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en marzo de 2022» [89:144] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,8 %: dentro de 7,5–10,0 %. | «HbA1c 8,8 %» [189:200] |
| embarazo | ✔ sin exclusión | ✔ / ✔ | Embarazo descartado en la nota. | «Test de embarazo negativo» [402:427] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 77: sin insuficiencia renal grave. | «VFG estimada 77 mL/min» [265:287] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [388:400] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [429:468] |

#### PAC-351 · posible candidato · prioridad 1

Para: médico tratante `MED-06` · nota `NOTA-051` · CIE-10 E11

> EST-01: PAC-351 es posible candidato. Cumple: edad 53, DM2 desde abr-2024, HbA1c 9,6 %, VFG 109, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 53 años: dentro de 40–75. | «Paciente mujer de 53 años» [49:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada abr-2024: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en abril de 2024» [90:145] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 9,6 %: dentro de 7,5–10,0 %. | «HbA1c 9,6 %» [190:201] |
| embarazo | — no aplica | — / — | 53 años (más de 50): el criterio no aplica. | «Paciente mujer de 53 años» [49:74] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 109: sin insuficiencia renal grave. | «VFG estimada 109 mL/min» [266:289] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «No usa insulina» [389:404] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [406:445] |

#### PAC-352 · posible candidato · prioridad 1

Para: médico tratante `MED-04` · nota `NOTA-052` · CIE-10 E11

> EST-01: PAC-352 es posible candidato. Cumple: edad 53, DM2 desde nov-2022, HbA1c 9,0 %, VFG 79, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 53 años: dentro de 40–75. | «Paciente mujer de 53 años» [49:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada nov-2022: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en noviembre de 2022» [90:149] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 9,0 %: dentro de 7,5–10,0 %. | «HbA1c 9,0 %» [194:205] |
| embarazo | — no aplica | — / — | 53 años (más de 50): el criterio no aplica. | «Paciente mujer de 53 años» [49:74] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 79: sin insuficiencia renal grave. | «VFG estimada 79 mL/min» [270:292] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [393:405] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | Estudio terminado en ene-2025: fuera de los últimos 6 meses (desde el 16-06-2026). | «Participó en un estudio que terminó en enero de 2025» [407:459] |

#### PAC-356 · posible candidato · prioridad 1

Para: médico tratante `MED-03` · nota `NOTA-056` · CIE-10 E11

> EST-01: PAC-356 es posible candidato. Cumple: edad 63, DM2 desde ago-2021, HbA1c 8,2 %, VFG 104, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 63 años: dentro de 40–75. | «Paciente hombre de 63 años» [49:75] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada ago-2021: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en agosto de 2021» [91:147] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,2 %: dentro de 7,5–10,0 %. | «HbA1c 8,2 %» [192:203] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | «Paciente hombre de 63 años» [49:75] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 104: sin insuficiencia renal grave. | «VFG estimada 104 mL/min» [268:291] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [392:404] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [406:445] |

#### PAC-357 · posible candidato · prioridad 1

Para: médico tratante `MED-01` · nota `NOTA-057` · CIE-10 E11

> EST-01: PAC-357 es posible candidato. Cumple: edad 52, DM2 desde ene-2020, HbA1c 9,8 %, VFG 62, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 52 años: dentro de 40–75. | «Paciente mujer de 52 años» [49:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada ene-2020: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en enero de 2020» [90:145] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 9,8 %: dentro de 7,5–10,0 %. | «HbA1c 9,8 %» [190:201] |
| embarazo | — no aplica | — / — | 52 años (más de 50): el criterio no aplica. | «Paciente mujer de 52 años» [49:74] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 62: sin insuficiencia renal grave. | «VFG estimada 62 mL/min» [266:288] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «No usa insulina» [388:403] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [405:444] |

## Prioridad 2 · revisar, falta 1 dato (12)

#### PAC-313 · revisar · prioridad 2

Para: médico tratante `MED-03` · nota `NOTA-013` · CIE-10 E11

> EST-01: PAC-313 para revisar, falta 1 dato. Cumple: edad 46, DM2 desde nov-2019, HbA1c 7,8 %, sin embarazo, VFG 72, sin insulina. Falta: participación en otro estudio (6 meses). Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_57 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 46 años: dentro de 40–75. | «Paciente mujer de 46 años» [49:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada nov-2019: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en noviembre de 2019» [90:149] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 7,8 %: dentro de 7,5–10,0 %. | «HbA1c 7,8 %» [194:205] |
| embarazo | ✔ sin exclusión | ✔ / ✔ | Embarazo descartado en la nota. | «Test de embarazo negativo» [406:431] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 72: sin insuficiencia renal grave. | «VFG estimada 72 mL/min» [269:291] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [392:404] |
| otro estudio | ? sin información | ? / ? | La nota no dice si participa en otros estudios. | — |

#### PAC-315 · revisar · prioridad 2

Para: médico tratante `MED-05` · nota `NOTA-015` · CIE-10 E11

> EST-01: PAC-315 para revisar, falta 1 dato. Cumple: edad 70, DM2 desde ago-2024, HbA1c 7,8 %, VFG 63, sin insulina; embarazo no aplica. Falta: participación en otro estudio (6 meses). Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_58 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 70 años: dentro de 40–75. | «Paciente mujer de 70 años» [49:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada ago-2024: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en agosto de 2024» [90:146] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 7,8 %: dentro de 7,5–10,0 %. | «HbA1c 7,8 %» [191:202] |
| embarazo | — no aplica | — / — | 70 años (más de 50): el criterio no aplica. | «Paciente mujer de 70 años» [49:74] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 63: sin insuficiencia renal grave. | «VFG estimada 63 mL/min» [266:288] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «No usa insulina» [388:403] |
| otro estudio | ? sin información | ? / ? | La nota no dice si participa en otros estudios. | — |

#### PAC-317 · revisar · prioridad 2

Para: médico tratante `MED-01` · nota `NOTA-017` · CIE-10 E11

> EST-01: PAC-317 para revisar, falta 1 dato. Cumple: edad 42, DM2 desde nov-2022, HbA1c 7,9 %, VFG 56, sin insulina, sin otro estudio. Falta: embarazo (test). Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_54 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 42 años: dentro de 40–75. | «Paciente mujer de 42 años» [49:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada nov-2022: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en noviembre de 2022» [90:149] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 7,9 %: dentro de 7,5–10,0 %. | «HbA1c 7,9 %» [194:205] |
| embarazo | ? sin información | ? / ? | Mujer de 42 años: la nota no informa embarazo ni test. | — |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 56: sin insuficiencia renal grave. | «VFG estimada 56 mL/min» [270:292] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [393:405] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [407:446] |

#### PAC-319 · revisar · prioridad 2

Para: médico tratante `MED-05` · nota `NOTA-019` · CIE-10 E11

> EST-01: PAC-319 para revisar, falta 1 dato. Cumple: edad 63, DM2 desde nov-2019, HbA1c 7,6 %, VFG 98, sin otro estudio; embarazo no aplica. Falta: uso de insulina. Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_56 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 63 años: dentro de 40–75. | «Paciente hombre de 63 años» [48:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada nov-2019: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en noviembre de 2019» [90:149] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 7,6 %: dentro de 7,5–10,0 %. | «HbA1c 7,6 %» [194:205] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | «Paciente hombre de 63 años» [48:74] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 98: sin insuficiencia renal grave. | «VFG estimada 98 mL/min» [269:291] |
| insulina | ? sin información | ? / ? | La nota no dice si usa insulina. | — |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [293:332] |

#### PAC-324 · revisar · prioridad 2

Para: médico tratante `MED-01` · nota `NOTA-024` · CIE-10 E11

> EST-01: PAC-324 para revisar, falta 1 dato. Cumple: edad 67, HbA1c 8,8 %, VFG 91, sin insulina, sin otro estudio; embarazo no aplica. Falta: fecha del diagnóstico de DM2. Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_56 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 67 años: dentro de 40–75. | «Paciente mujer de 67 años» [48:73] |
| diagnóstico DM2 ≥1 año | ? sin información | ? / ? | DM2 sin fecha de diagnóstico: no se puede saber si tiene ≥1 año. | «Diabetes mellitus tipo 2 en control regular» [89:132] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,8 %: dentro de 7,5–10,0 %. | «HbA1c 8,8 %» [177:188] |
| embarazo | — no aplica | — / — | 67 años (más de 50): el criterio no aplica. | «Paciente mujer de 67 años» [48:73] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 91: sin insuficiencia renal grave. | «VFG estimada 91 mL/min» [252:274] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [375:387] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [389:428] |

#### PAC-325 · revisar · prioridad 2

Para: médico tratante `MED-06` · nota `NOTA-025` · CIE-10 E11

> EST-01: PAC-325 para revisar, falta 1 dato. Cumple: edad 74, DM2 desde oct-2020, VFG 77, sin insulina, sin otro estudio; embarazo no aplica. Falta: valor de HbA1c. Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_55 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 74 años: dentro de 40–75. | «Paciente mujer de 74 años» [48:73] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada oct-2020: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en octubre de 2020» [89:146] |
| HbA1c | ? sin información | ? / ? | La nota no trae el valor de HbA1c. | — |
| embarazo | — no aplica | — / — | 74 años (más de 50): el criterio no aplica. | «Paciente mujer de 74 años» [48:73] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 77: sin insuficiencia renal grave. | «VFG estimada 77 mL/min» [283:305] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [406:418] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [420:459] |

#### PAC-336 · revisar · prioridad 2

Para: médico tratante `MED-05` · nota `NOTA-036` · CIE-10 E11

> EST-01: PAC-336 para revisar, falta 1 dato. Cumple: edad 55, DM2 desde nov-2019, HbA1c 9,6 %, sin insulina, sin otro estudio; embarazo no aplica. Falta: VFG. Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_54 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 55 años: dentro de 40–75. | «Paciente mujer de 55 años» [49:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada nov-2019: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en noviembre de 2019» [90:149] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 9,6 %: dentro de 7,5–10,0 %. | «HbA1c 9,6 %» [194:205] |
| embarazo | — no aplica | — / — | 55 años (más de 50): el criterio no aplica. | «Paciente mujer de 55 años» [49:74] |
| VFG | ? sin información | ? / ? | La nota no informa VFG ni función renal. | — |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «No usa insulina» [331:346] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [348:387] |

#### PAC-339 · revisar · prioridad 2

Para: médico tratante `MED-05` · nota `NOTA-039` · CIE-10 E11

> EST-01: PAC-339 para revisar, falta 1 dato. Cumple: edad 50, DM2 desde abr-2018, sin embarazo, VFG 97, sin insulina, sin otro estudio. Falta: valor de HbA1c. Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_54 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 50 años: dentro de 40–75. | «Paciente mujer de 50 años» [49:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada abr-2018: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en abril de 2018» [90:145] |
| HbA1c | ? sin información | ? / ? | La nota no trae el valor de HbA1c. | — |
| embarazo | ✔ sin exclusión | ✔ / ✔ | Embarazo descartado en la nota. | «Test de embarazo negativo» [422:447] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 97: sin insuficiencia renal grave. | «VFG estimada 97 mL/min» [283:305] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «No usa insulina» [405:420] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [449:488] |

#### PAC-340 · revisar · prioridad 2

Para: médico tratante `MED-06` · nota `NOTA-040` · CIE-10 E11

> EST-01: PAC-340 para revisar, falta 1 dato. Cumple: edad 47, DM2 desde mar-2023, HbA1c 7,7 %, sin embarazo, VFG 82, sin otro estudio. Falta: uso de insulina. Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_55 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 47 años: dentro de 40–75. | «Paciente mujer de 47 años» [49:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada mar-2023: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en marzo de 2023» [90:145] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 7,7 %: dentro de 7,5–10,0 %. | «HbA1c 7,7 %» [190:201] |
| embarazo | ✔ sin exclusión | ✔ / ✔ | Embarazo descartado en la nota. | «Test de embarazo negativo» [289:314] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 82: sin insuficiencia renal grave. | «VFG estimada 82 mL/min» [265:287] |
| insulina | ? sin información | ? / ? | La nota no dice si usa insulina. | — |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [316:355] |

#### PAC-343 · revisar · prioridad 2

Para: médico tratante `MED-05` · nota `NOTA-043` · CIE-10 E11

> EST-01: PAC-343 para revisar, falta 1 dato. Cumple: edad 41, DM2 desde abr-2024, HbA1c 9,4 %, VFG 106, sin insulina, sin otro estudio. Falta: embarazo (test). Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_54 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 41 años: dentro de 40–75. | «Paciente mujer de 41 años» [49:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada abr-2024: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en abril de 2024» [90:145] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 9,4 %: dentro de 7,5–10,0 %. | «HbA1c 9,4 %» [190:201] |
| embarazo | ? sin información | ? / ? | Mujer de 41 años: la nota no informa embarazo ni test. | — |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 106: sin insuficiencia renal grave. | «VFG estimada 106 mL/min» [265:288] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [389:401] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [403:442] |

#### PAC-345 · revisar · prioridad 2

Para: médico tratante `MED-05` · nota `NOTA-045` · CIE-10 E11

> EST-01: PAC-345 para revisar, falta 1 dato. Cumple: edad 72, DM2 desde ene-2022, HbA1c 8,8 %, sin insulina, sin otro estudio; embarazo no aplica. Falta: VFG. Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_54 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 72 años: dentro de 40–75. | «Paciente hombre de 72 años» [49:75] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada ene-2022: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en enero de 2022» [91:146] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,8 %: dentro de 7,5–10,0 %. | «HbA1c 8,8 %» [191:202] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | «Paciente hombre de 72 años» [49:75] |
| VFG | ? sin información | ? / ? | La nota no informa VFG ni función renal. | — |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [328:340] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [342:381] |

#### PAC-358 · revisar · prioridad 2

Para: médico tratante `MED-02` · nota `NOTA-058` · CIE-10 E11

> EST-01: PAC-358 para revisar, falta 1 dato. Cumple: edad 61, HbA1c 9,3 %, VFG 86, sin insulina, sin otro estudio; embarazo no aplica. Falta: fecha del diagnóstico de DM2. Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_56 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 61 años: dentro de 40–75. | «Paciente hombre de 61 años» [48:74] |
| diagnóstico DM2 ≥1 año | ? sin información | ? / ? | DM2 sin fecha de diagnóstico: no se puede saber si tiene ≥1 año. | «Diabetes mellitus tipo 2 en control regular» [90:133] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 9,3 %: dentro de 7,5–10,0 %. | «HbA1c 9,3 %» [178:189] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | «Paciente hombre de 61 años» [48:74] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 86: sin insuficiencia renal grave. | «VFG estimada 86 mL/min» [254:276] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [377:389] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [391:430] |

## Prioridad 3 · revisar, faltan 2 o más datos (0)

## Auditoría · no candidatos, sin aviso (28)

| Paciente | Nota | Motivo | Cita literal |
|---|---|---|---|
| PAC-304 | NOTA-004 | DM2 diagnosticada oct-2026: menos de 1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en octubre de 2026» |
| PAC-305 | NOTA-005 | HbA1c 10,8 %: fuera de 7,5–10,0 %. | «HbA1c 10,8 %» |
| PAC-308 | NOTA-008 | HbA1c 11,6 %: fuera de 7,5–10,0 %. | «HbA1c 11,6 %» |
| PAC-309 | NOTA-009 | HbA1c 6,8 %: fuera de 7,5–10,0 %. | «HbA1c 6,8 %» |
| PAC-312 | NOTA-012 | Participa actualmente en otro estudio: excluye. | «Participa actualmente en el estudio ABC-82» |
| PAC-314 | NOTA-014 | Diabetes tipo 1 (CIE-10 E10): el estudio busca tipo 2. | «Diabetes mellitus tipo 1 desde 2009» |
| PAC-316 | NOTA-016 | Usa insulina: excluye. | «insulina glargina 20 UI cada noche» |
| PAC-318 | NOTA-018 | HbA1c 6,1 %: fuera de 7,5–10,0 %. | «HbA1c 6,1 %» |
| PAC-320 | NOTA-020 | DM2 diagnosticada sep-2026: menos de 1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en septiembre de 2026» |
| PAC-321 | NOTA-021 | 31 años: fuera de 40–75. | «Paciente mujer de 31 años» |
| PAC-326 | NOTA-026 | Participa actualmente en otro estudio: excluye. | «Participa actualmente en el estudio ABC-45» |
| PAC-327 | NOTA-027 | 32 años: fuera de 40–75. (+1) | «Paciente mujer de 32 años» |
| PAC-328 | NOTA-028 | Usa insulina: excluye. | «insulina glargina 20 UI cada noche» |
| PAC-330 | NOTA-030 | Participa actualmente en otro estudio: excluye. | «Participa actualmente en el estudio ABC-75» |
| PAC-333 | NOTA-033 | Diabetes tipo 1 (CIE-10 E10): el estudio busca tipo 2. | «Diabetes mellitus tipo 1 desde 1995» |
| PAC-334 | NOTA-034 | Usa insulina: excluye. | «insulina NPH 18 UI en la mañana» |
| PAC-337 | NOTA-037 | 31 años: fuera de 40–75. | «Paciente mujer de 31 años» |
| PAC-342 | NOTA-042 | 38 años: fuera de 40–75. (+1) | «Paciente mujer de 38 años» |
| PAC-344 | NOTA-044 | VFG 15: insuficiencia renal grave (VFG < 30), excluye. | «VFG estimada 15 mL/min» |
| PAC-346 | NOTA-046 | Participa actualmente en otro estudio: excluye. | «Participa actualmente en el estudio ABC-17» |
| PAC-347 | NOTA-047 | VFG 28: insuficiencia renal grave (VFG < 30), excluye. | «VFG estimada 28 mL/min» |
| PAC-348 | NOTA-048 | VFG 19: insuficiencia renal grave (VFG < 30), excluye. | «VFG estimada 19 mL/min» |
| PAC-350 | NOTA-050 | DM2 diagnosticada sep-2026: menos de 1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en septiembre de 2026» |
| PAC-353 | NOTA-053 | VFG 14: insuficiencia renal grave (VFG < 30), excluye. | «VFG estimada 14 mL/min» |
| PAC-354 | NOTA-054 | 82 años: fuera de 40–75. | «Paciente mujer de 82 años» |
| PAC-355 | NOTA-055 | Usa insulina: excluye. | «insulina glargina 20 UI cada noche» |
| PAC-359 | NOTA-059 | 85 años: fuera de 40–75. | «Paciente hombre de 85 años» |
| PAC-360 | NOTA-060 | DM2 diagnosticada ago-2026: menos de 1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en agosto de 2026» |
