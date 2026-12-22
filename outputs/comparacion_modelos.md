# Comparación de modelos locales · EST-01

Mismo prompt (versión `8053bac27308`), mismas notas y misma verificación para cada modelo. Métricas sobre las 30 notas etiquetadas; la latencia es por nota, en este equipo (GTX 1080 Ti de 11 GB).

| Modelo | Solo modelo: candidatos perdidos | Solo modelo: exactitud | Criterios acertados (solo modelo) | Lecturas descartadas | Doble lectura: exactitud | Doble lectura: costo | Segundos por nota (mediana · p90) |
|---|---|---|---|---|---|---|---|
| `gemma4:12b` | 0 | 30/30 | 210/210 | 0 | 30/30 | 0 | 5,15 · 5,35 |
| `medgemma2:e4b` | 0 | 16/30 | 141/210 | 59 | 30/30 | 0 | 4,78 · 6,07 |
| `ministral-3:8b` | 0 | 30/30 | 210/210 | 0 | 30/30 | 0 | 7,13 · 7,52 |

Orden según el criterio de elección (el modelo solo no pierde candidatos → menos lecturas descartadas → más criterios acertados → menor costo de la doble lectura → menor latencia): `gemma4:12b` > `ministral-3:8b` > `medgemma2:e4b`.

## Aciertos por criterio (solo modelo)

| Modelo | edad | diagnostico | hba1c | embarazo | renal | insulina | otro_estudio |
|---|---|---|---|---|---|---|---|
| `gemma4:12b` | 30 | 30 | 30 | 30 | 30 | 30 | 30 |
| `medgemma2:e4b` | 0 | 30 | 1 | 20 | 30 | 30 | 30 |
| `ministral-3:8b` | 30 | 30 | 30 | 30 | 30 | 30 | 30 |

## Digest de cada modelo

- `gemma4:12b`: 6114515d63c17436a7c0417d82820ac65ad643e2806c5a3c89cb62846436ed0b (Ollama 0.40.25)
- `medgemma2:e4b`: a08adf230cf205b677ec3576a29975a94e3d0d5ddf449725cd3fec9bb5a8c987 (Ollama 0.40.25)
- `ministral-3:8b`: 1922accd5827ebe6829e536369195db25eaf664528dc66206d646ea3bb386b71 (Ollama 0.40.25)
