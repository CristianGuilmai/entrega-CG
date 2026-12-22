# Pruebas fuera del paquete oficial

Objetivo: medir si el asistente generaliza fuera de las plantillas del paquete. Los resultados están en [validacion.md](../docs/validacion.md).

| Archivo | Qué es |
|---|---|
| `ronda1_*.csv` | 25 notas a ciegas, con sus etiquetas |
| `cache_ronda1/` | Lo que leyó el modelo en esas 25 notas |
| `variantes_ia2_*.csv` | 7 notas difíciles escritas por Claude, que conocía los errores de las reglas (no son ciegas) |
| `redacciones_*.csv` | 55 notas con frases que nadie previó, para medir [cuánto aporta la IA](../docs/validacion.md#redacciones-que-nadie-previó) |
| `cache_redacciones/` | Lo que leyó la IA en esas 55 notas, en la primera y única corrida |
| `examen_nombres.json` | 295 notas para medir solo si se tapan los nombres |

## Prueba a ciegas

Las notas las escribe quien **no ha leído `asistente/`** (aquí, Gemini en Antigravity), y las etiquetas se fijan antes de correr el asistente.

### Formato

| Archivo | Columnas (mismo formato que el paquete) |
|---|---|
| `ronda1_notas.csv` | `nota_id,paciente_id,tipo_identificador,sexo_biologico_codigo,medico_id,texto` |
| `ronda1_etiquetas.csv` | `nota_id,resultado,edad,diagnostico,hba1c,embarazo,renal,insulina,otro_estudio,que_prueba` |

- `nota_id`: `STR-001`, `STR-002`, ... · `paciente_id`: `PAC-901`, `PAC-902`, ... · `medico_id`: `MED-##`.
- `tipo_identificador` y `sexo_biologico_codigo`: códigos N°231 (ver `data/03_estudios_clinicos/codigos_n231/`). Se pueden usar códigos distintos de 7, 1 y 2 a propósito.
- `resultado`: `candidato`, `no_candidato` o `revisar`. Cada criterio: `cumple`, `no_cumple`, `sin_info` o `no_aplica`, con la misma semántica que `etiquetas.csv` (en exclusiones, `cumple` = la exclusión se da).
- `que_prueba`: una frase sobre qué pone a prueba la nota.
- Fecha de referencia: 16-12-2026. Todos los datos deben ser inventados. Si incluyes datos personales, que sean ficticios y lo indiques en `que_prueba`.
- CSV en UTF-8, con el texto entre comillas dobles.

### Rondas

1. **Ronda 1 (desarrollo): hecha.** Sirve para encontrar y corregir errores. Sus resultados se informan antes y después de corregir.
2. **Ronda 2 (prueba): no se hizo para esta entrega.** Se escribe después de la Ronda 1 y se congela con su sha256 **antes** de correr el asistente. Es la que daría una cifra honesta de la versión corregida.

### Cómo se corre

Desde la carpeta del proyecto. Usa las lecturas grabadas, así que no necesita Ollama:

```powershell
python -m asistente --notas stress/ronda1_notas.csv --salida outputs/stress_ronda1 --cache stress/cache_ronda1 --llm replay evaluar --etiquetas stress/ronda1_etiquetas.csv --titulo "Ronda 1 a ciegas, después de corregir · 25 notas"
```

Con notas nuevas, quita `--llm replay` y usa otra carpeta en `--cache`, para no mezclar sus lecturas con las del paquete.

## Examen del motor de nombres

`examen_nombres.json` mide solo si se tapan los nombres. Son 295 notas ficticias en cinco exámenes, escritas por `gemma4:12b` y `ministral-3:8b`, con los nombres marcados a mano. Cada examen se corrió una sola vez con el motor congelado; esas cifras están en [`docs/motor_de_nombres.md`](../docs/motor_de_nombres.md). Desde entonces sirve como prueba permanente:

```powershell
python -m tests.test_examen_de_nombres
```

Quien escriba la Ronda 2 no debe leer `examen_nombres.json`, `redacciones_notas.csv` ni `docs/`: traen frases que el asistente ya vio.
