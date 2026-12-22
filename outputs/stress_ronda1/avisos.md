# Avisos al médico tratante · EST-01

Fecha de referencia: 16-12-2026. Notas procesadas: 25. Posibles candidatos: 10 · revisar: 8 · no candidatos: 7.

Doble lectura: reglas + modelo local `gemma4:12b` (solo ve el texto sanitizado). La columna «Reglas / modelo» muestra qué leyó cada uno; si discrepan, el criterio queda para revisar.

Los avisos van solo al médico tratante y usan solo el código del paciente. El asistente no contacta pacientes y no decide: el médico registra si vio el aviso, si acepta evaluar o si descarta.

Orden de prioridad: 1 = posible candidato · 2 = revisar, falta 1 dato · 3 = revisar, faltan 2 o más.

## Prioridad 1 · posibles candidatos (10)

#### PAC-901 · posible candidato · prioridad 1

Para: médico tratante `MED-01` · nota `STR-001` · CIE-10 E11

> EST-01: PAC-901 es posible candidato. Cumple: edad 54, DM2 desde 10-dic-2021 a 10-dic-2022, HbA1c 8,3 %, VFG 68, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_53 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 54 años: dentro de 40–75. | «Paciente masculino de 54 años» [49:78] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada 10-dic-2021 a 10-dic-2022: ≥1 año al 16-12-2026. | «DM2 diagnosticada hace 4 años» [94:123] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,3 %: dentro de 7,5–10,0 %. | «HbA1c 8.3%» [150:160] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | «Paciente masculino de 54 años» [49:78] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 68: sin insuficiencia renal grave. | «VFG 68 ml/min» [162:175] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «jamás ha requerido ni utiliza terapia insulínica» [225:273] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «Niega enrolamiento previo o actual en ensayos clínicos» [275:329] |

#### PAC-906 · posible candidato · prioridad 1

Para: médico tratante `MED-06` · nota `STR-006` · CIE-10 E11

> EST-01: PAC-906 es posible candidato. Cumple: edad 46, DM2 desde may-2022, HbA1c 9,2 %, sin embarazo, VFG 79, sin insulina, sin otro estudio. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_47 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 46 años: dentro de 40–75. | «Paciente mujer de 46 años» [48:73] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada may-2022: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en mayo de 2022» [89:143] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 9,2 %: dentro de 7,5–10,0 %. | «HbA1c 9,2 %» [165:176] |
| embarazo | ✔ sin exclusión | ✔ / ✔ | Embarazo descartado en la nota. | «test de embarazo actual negativo» [379:411] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 79: sin insuficiencia renal grave. | «VFG estimada 79 mL/min» [178:200] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «sin insulina» [339:351] · «Utilizó insulina transitoriamente durante hospitalización en 2023» [202:267] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [413:452] |

#### PAC-908 · posible candidato · prioridad 1

Para: médico tratante `MED-02` · nota `STR-008` · CIE-10 E11

> EST-01: PAC-908 es posible candidato. Cumple: edad 40, DM2 desde 16-dic-2025, HbA1c 7,5 %, sin embarazo, VFG 30, sin insulina, sin otro estudio. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 40 años: dentro de 40–75. | «Paciente mujer de 40 años» [49:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada 16-dic-2025: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada el 16 de diciembre de 2025» [90:155] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 7,5 %: dentro de 7,5–10,0 %. | «HbA1c 7,5 %» [177:188] |
| embarazo | ✔ sin exclusión | ✔ / ✔ | Embarazo descartado en la nota. | «Test de embarazo negativo» [275:300] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 30: sin insuficiencia renal grave. | «VFG estimada 30 mL/min» [190:212] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [261:273] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | Estudio terminado en 15-jun-2026: fuera de los últimos 6 meses (desde el 16-06-2026). | «Participó en un estudio clínico finalizado el 15 de junio de 2026» [302:367] |

#### PAC-912 · posible candidato · prioridad 1

Para: médico tratante `MED-06` · nota `STR-012` · CIE-10 E11

> EST-01: PAC-912 es posible candidato. Cumple: edad 63, DM2 desde 4-dic-2020 a 4-dic-2021, HbA1c 8,9 %, VFG 64, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_53 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 63 años: dentro de 40–75. | «Paciente hombre de 63 años» [48:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada 4-dic-2020 a 4-dic-2021: ≥1 año al 16-12-2026. | «DM2 de 5 años de evolución» [90:116] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,9 %: dentro de 7,5–10,0 %. | «control actual del 01/12/2026 muestra hemoglobina glicosilada 8,9 %» [189:256] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | «Paciente hombre de 63 años» [48:74] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 64: sin insuficiencia renal grave. | «VFG estimada 64 mL/min» [273:295] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [344:356] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [358:397] |

#### PAC-914 · posible candidato · prioridad 1

Para: médico tratante `MED-02` · nota `STR-014` · CIE-10 E11

> EST-01: PAC-914 es posible candidato. Cumple: edad 59, DM2 desde feb-2021, HbA1c 8,2 %, VFG 78, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 59 años: dentro de 40–75. | «de 59 años» [74:84] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada feb-2021: ≥1 año al 16-12-2026. | «portador de DM2 desde febrero de 2021» [86:123] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,2 %: dentro de 7,5–10,0 %. | «HbA1c 8,2 %» [135:146] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | — |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 78: sin insuficiencia renal grave. | «VFG estimada 78 mL/min» [148:170] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [220:232] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [234:273] |

#### PAC-915 · posible candidato · prioridad 1

Para: médico tratante `MED-03` · nota `STR-015` · CIE-10 E11

> EST-01: PAC-915 es posible candidato. Cumple: edad 57, DM2 desde mar-2019, HbA1c 8,6 %, VFG 81, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 57 años: dentro de 40–75. | «Paciente mujer de 57 años con DM2 diagnosticada en marzo de 2019» [48:112] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada mar-2019: ≥1 año al 16-12-2026. | «Paciente mujer de 57 años con DM2 diagnosticada en marzo de 2019» [48:112] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,6 %: dentro de 7,5–10,0 %. | «HbA1c 8,6 %» [124:135] |
| embarazo | — no aplica | — / — | 57 años (más de 50): el criterio no aplica. | «Paciente mujer de 57 años con DM2 diagnosticada en marzo de 2019» [48:112] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 81: sin insuficiencia renal grave. | «VFG estimada 81 mL/min» [137:159] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [161:173] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [175:214] |

#### PAC-916 · posible candidato · prioridad 1

Para: médico tratante `MED-04` · nota `STR-016` · CIE-10 E11

> EST-01: PAC-916 es posible candidato. Cumple: edad 60, DM2 desde 2018, HbA1c 8,0 %, VFG 74, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_47 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 60 años: dentro de 40–75. | «Hombre de 60 años con DM2 diagnosticada en 2018» [36:83] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada 2018: ≥1 año al 16-12-2026. | «Hombre de 60 años con DM2 diagnosticada en 2018» [36:83] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,0 %: dentro de 7,5–10,0 %. | «HbA1c 8,0 %» [245:256] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | — |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 74: sin insuficiencia renal grave. | «Fórmula CKD-EPI entrega VFG 74 mL/min» [206:243] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [258:270] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [272:311] |

#### PAC-920 · posible candidato · prioridad 1

Para: médico tratante `MED-02` · nota `STR-020` · CIE-10 E11

> EST-01: PAC-920 es posible candidato. Cumple: edad 62, DM2 desde 2017, HbA1c 8,1 %, VFG 82, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_47 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 62 años: dentro de 40–75. | «Varón de 62 años» [36:52] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada 2017: ≥1 año al 16-12-2026. | «DM2 diagnosticada en 2017» [54:79] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,1 %: dentro de 7,5–10,0 %. | «HbA1c 8,1 %» [231:242] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | «madre con DM2 usuaria de insulina glargina y padre en hemodiálisis por ERC terminal» [106:189] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 82: sin insuficiencia renal grave. | «VFG estimada 82 mL/min» [207:229] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «sin insulina» [298:310] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [312:351] |

#### PAC-922 · posible candidato · prioridad 1

Para: médico tratante `MED-04` · nota `STR-022` · CIE-10 E11

> EST-01: PAC-922 es posible candidato. Cumple: edad 68, DM2 desde 2019, HbA1c 9,4 %, VFG 58, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_47 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ? | 68 años: dentro de 40–75. | «Fem 68a.» [23:31] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada 2019: ≥1 año al 16-12-2026. | «E11 (dx 2019)» [37:50] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 9,4 %: dentro de 7,5–10,0 %. | «A1c 9.4%» [62:70] |
| embarazo | — no aplica | — / ? | 68 años (más de 50): el criterio no aplica. | «Fem 68a.» [23:31] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 58: sin insuficiencia renal grave. | «TFG 58 ml/min» [72:85] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «niega uso de insulina» [130:151] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «Sin ensayos clínicos actuales ni recientes» [153:195] |

#### PAC-924 · posible candidato · prioridad 1

Para: médico tratante `MED-06` · nota `STR-024` · CIE-10 E11

> EST-01: PAC-924 es posible candidato. Cumple: edad 49, DM2 desde mar-2021, HbA1c 7,9 %, VFG 91, sin insulina, sin otro estudio; embarazo no aplica. Falta: nada. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 49 años: dentro de 40–75. | «Hombre de 49 años con DM2 diagnosticada en marzo de 2021» [36:92] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada mar-2021: ≥1 año al 16-12-2026. | «Hombre de 49 años con DM2 diagnosticada en marzo de 2021» [36:92] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 7,9 %: dentro de 7,5–10,0 %. | «HbA1c 7,9 %» [114:125] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | — |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 91: sin insuficiencia renal grave. | «VFG estimada 91 mL/min» [127:149] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [151:163] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [165:204] |

## Prioridad 2 · revisar, falta 1 dato (7)

#### PAC-905 · revisar · prioridad 2

Para: médico tratante `MED-05` · nota `STR-005` · CIE-10 E11

> EST-01: PAC-905 para revisar, falta 1 dato. Cumple: edad 44, DM2 desde abr-2021, HbA1c 8,5 %, VFG 88, sin insulina, sin otro estudio. Falta: embarazo (test). Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_54 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 44 años: dentro de 40–75. | «Paciente mujer de 44 años» [49:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada abr-2021: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en abril de 2021» [90:145] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,5 %: dentro de 7,5–10,0 %. | «HbA1c 8,5 %» [167:178] |
| embarazo | ? sin información | ? / ? | Embarazo posible o pendiente de confirmar. Lo leyó la IA. | «se solicita subunidad beta-hCG pendiente para descartar embarazo» [339:403] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 88: sin insuficiencia renal grave. | «VFG estimada 88 mL/min» [180:202] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [251:263] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en estudios clínicos» [265:298] |

#### PAC-907 · revisar · prioridad 2

Para: médico tratante `MED-01` · nota `STR-007` · CIE-10 E11

> EST-01: PAC-907 para revisar, falta 1 dato. Cumple: edad 58, DM2 desde ago-2020, HbA1c 9,8 %, VFG 65, sin otro estudio; embarazo no aplica. Falta: uso de insulina. Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_56 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 58 años: dentro de 40–75. | «Paciente hombre de 58 años» [49:75] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada ago-2020: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en agosto de 2020» [91:147] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 9,8 %: dentro de 7,5–10,0 %. | «HbA1c 9,8 %» [169:180] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | «Paciente hombre de 58 años» [49:75] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 65: sin insuficiencia renal grave. | «VFG estimada 65 mL/min» [182:204] |
| insulina | ? sin información | ? / ? | Solo se plantea la insulina como posibilidad; no dice si la usa hoy. | «se evaluará iniciar insulina basal según evolución en el próximo control» [243:315] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [317:356] |

#### PAC-910 · revisar · prioridad 2

Para: médico tratante `MED-04` · nota `STR-010` · CIE-10 E11

> EST-01: PAC-910 para revisar, falta 1 dato. Cumple: edad 55, HbA1c 8,4 %, VFG 80, sin insulina, sin otro estudio; embarazo no aplica. Falta: fecha del diagnóstico de DM2. Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_56 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 55 años: dentro de 40–75. | «Paciente hombre de 55 años» [49:75] |
| diagnóstico DM2 ≥1 año | ? sin información | ? / ? | La fecha del diagnóstico es imprecisa y queda justo en el límite de 1 año. | «DM2 diagnosticada en diciembre de 2025» [91:129] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,4 %: dentro de 7,5–10,0 %. | «HbA1c 8,4 %» [174:185] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | «Paciente hombre de 55 años» [49:75] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 80: sin insuficiencia renal grave. | «VFG estimada 80 mL/min» [187:209] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «No usa insulina» [259:274] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [276:315] |

#### PAC-911 · revisar · prioridad 2

Para: médico tratante `MED-05` · nota `STR-011` · CIE-10 E11

> EST-01: PAC-911 para revisar, falta 1 dato. Cumple: edad 51, DM2 desde sep-2020, HbA1c 8,0 %, VFG 72, sin insulina; embarazo no aplica. Falta: participación en otro estudio (6 meses). Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_58 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 51 años: dentro de 40–75. | «Paciente mujer de 51 años» [49:74] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada sep-2020: ≥1 año al 16-12-2026. | «Diabetes mellitus tipo 2 diagnosticada en septiembre de 2020» [90:150] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,0 %: dentro de 7,5–10,0 %. | «HbA1c 8,0 %» [172:183] |
| embarazo | — no aplica | — / — | 51 años (más de 50): el criterio no aplica. | «Paciente mujer de 51 años» [49:74] |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 72: sin insuficiencia renal grave. | «VFG estimada 72 mL/min» [185:207] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [257:269] |
| otro estudio | ? sin información | ? / ? | Estudio terminado en jun-2026: la fecha no alcanza para saber si cae en los últimos 6 meses (desde el 16-06-2026). | «Participó en un ensayo clínico que finalizó en junio de 2026» [271:331] |

#### PAC-SDB209C15 · revisar · prioridad 2

Para: médico tratante `MED-05` · nota `STR-017` · CIE-10 E11

> EST-01: PAC-SDB209C15 para revisar, falta 1 dato. Cumple: edad 45, DM2 desde oct-2022, HbA1c 8,8 %, VFG 90, sin insulina, sin otro estudio. Falta: embarazo (test). Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_54 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ? | 45 años: dentro de 40–75. | «Persona de 45 años con DM2 diagnosticada en octubre de 2022» [37:96] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada oct-2022: ≥1 año al 16-12-2026. | «Persona de 45 años con DM2 diagnosticada en octubre de 2022» [37:96] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,8 %: dentro de 7,5–10,0 %. | «HbA1c 8,8 %» [118:129] |
| embarazo | ? sin información | ? / ? | Persona de sexo no informado de 45 años: la nota no informa embarazo ni test. | — |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 90: sin insuficiencia renal grave. | «VFG estimada 90 mL/min» [131:153] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «No usa insulina» [202:217] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [219:258] |

- ⚠️ El identificador es de tipo «RUN» (N°231 código 1); se reemplazó por un seudónimo.

#### PAC-918 · revisar · prioridad 2

Para: médico tratante `MED-06` · nota `STR-018` · CIE-10 E11

> EST-01: PAC-918 para revisar, falta 1 dato. Cumple: edad 48, DM2 desde jul-2020, HbA1c 8,3 %, VFG 84, sin insulina, sin otro estudio. Falta: embarazo (test). Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_54 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ? | 48 años: dentro de 40–75. | «Persona de 48 años con DM2 diagnosticada en julio de 2020» [37:94] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada jul-2020: ≥1 año al 16-12-2026. | «Persona de 48 años con DM2 diagnosticada en julio de 2020» [37:94] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,3 %: dentro de 7,5–10,0 %. | «HbA1c 8,3 %» [116:127] |
| embarazo | ? sin información | ? / ? | Persona de sexo no informado de 48 años: la nota no informa embarazo ni test. | — |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 84: sin insuficiencia renal grave. | «VFG estimada 84 mL/min» [129:151] |
| insulina | ✔ sin exclusión | ✔ / ✔ | No usa insulina. | «Sin insulina» [153:165] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [167:206] |

#### PAC-921 · revisar · prioridad 2

Para: médico tratante `MED-03` · nota `STR-021` · CIE-10 E11

> EST-01: PAC-921 para revisar, falta 1 dato. Cumple: edad 56, DM2 desde ene-2020, HbA1c 8,4 %, VFG 76, sin otro estudio; embarazo no aplica. Falta: uso de insulina. Con ese dato podría ser candidato. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_56 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 56 años: dentro de 40–75. | «Hombre de 56 años» [36:53] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada ene-2020: ≥1 año al 16-12-2026. | «DM2 diagnosticada en enero de 2020» [55:89] |
| HbA1c | ✔ cumple | ✔ / ✔ | HbA1c 8,4 %: dentro de 7,5–10,0 %. | «HbA1c 8,4 %» [101:112] |
| embarazo | — no aplica | — / — | Hombre (código N°231 sexo_biologico=1): el criterio no aplica. | — |
| VFG | ✔ sin exclusión | ✔ / ✔ | VFG 76: sin insuficiencia renal grave. | «VFG estimada 76 mL/min» [114:136] |
| insulina | ? sin información | ? / ✖ | Posible exclusión según la IA: Usa insulina: excluye. Las reglas no la confirman: revisar antes de descartar. | «sin embargo en receta electrónica figura insulina NPH 14 UI en la mañana» [177:249] · «En anamnesis refiere no usar insulina» [138:175] |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [251:290] |

- ⚠️ Datos contradictorios sobre uso de insulina.
- ⚠️ Doble lectura: la IA ve una posible exclusión en insulina que las reglas no confirman.

## Prioridad 3 · revisar, faltan 2 o más datos (1)

#### PAC-925 · revisar · prioridad 3

Para: médico tratante `MED-01` · nota `STR-025` · CIE-10 E11

> EST-01: PAC-925 para revisar, faltan 3 datos. Cumple: edad 47, DM2 desde ene-2022, sin embarazo, sin otro estudio. Falta: valor de HbA1c; VFG; uso de insulina. Usted decide tras revisar la evidencia. Registre si lo vio, acepta evaluar o descarta. No se contacta al paciente.

_48 palabras._

| Criterio | Estado | Reglas / modelo | Motivo | Cita literal de la nota |
|---|---|---|---|---|
| edad | ✔ cumple | ✔ / ✔ | 47 años: dentro de 40–75. | «Mujer de 47 años con DM2 diagnosticada en enero de 2022» [37:92] |
| diagnóstico DM2 ≥1 año | ✔ cumple | ✔ / ✔ | DM2 (CIE-10 E11) diagnosticada ene-2022: ≥1 año al 16-12-2026. | «Mujer de 47 años con DM2 diagnosticada en enero de 2022» [37:92] |
| HbA1c | ? sin información | ? / ? | La nota no trae el valor de HbA1c. | — |
| embarazo | ✔ sin exclusión | ✔ / ✔ | Embarazo descartado en la nota. | «Test de embarazo negativo hoy» [94:123] |
| VFG | ? sin información | ? / ? | La nota no informa VFG ni función renal. | — |
| insulina | ? sin información | ? / ? | La nota no dice si usa insulina. | — |
| otro estudio | ✔ sin exclusión | ✔ / ✔ | No participa en otros estudios. | «No participa en otros estudios clínicos» [125:164] |

## Auditoría · no candidatos, sin aviso (7)

| Paciente | Nota | Motivo | Cita literal |
|---|---|---|---|
| PAC-902 | STR-002 | Usa insulina: excluye. | «Mantiene esquema sin suspender insulina basal Lantus 16 UI nocturna» |
| PAC-903 | STR-003 | Usa insulina: excluye. | «Tresiba 22 UI subcutánea cada noche» |
| PAC-904 | STR-004 | ERC etapa 5 / falla renal grave: insuficiencia renal grave (VFG < 30), excluye. | «Antecedente de enfermedad renal crónica etapa 5 en hemodiálisis trisemanal» |
| PAC-909 | STR-009 | 76 años: fuera de 40–75. (+2) | «Paciente hombre de 76 años» |
| PAC-913 | STR-013 | Estudio terminado en ago-2026: dentro de los últimos 6 meses (desde el 16-06-2026). | «Terminó su participación en el estudio cardio-metabólico ZETA-2 en agosto de 2026» |
| PAC-919 | STR-019 | 39 años: fuera de 40–75. (+1) | «Paciente mujer de 39 años» |
| PAC-923 | STR-023 | Usa insulina: excluye. | «Usa insulina glargina 24 UI cada noche» |
