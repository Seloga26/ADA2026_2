# Copia ejecutada del notebook de evaluación

`evaluacion_ejecutado_2026-12-06.ipynb` es `notebooks/evaluacion.ipynb` ejecutado el
2026-12-06 en Colab (T4), desde un clon de `main`, sin editar ninguna celda.

Como no se tienen los datos privados, el archivo subido como `datos_privados.json` fueron las
**100 instancias de búsqueda** de `datos_visibles.json` (no las 87 de validación, D21, ni las
263 descartadas, D22). Por eso sus cifras se pueden contrastar con
`resultados/segunda_campana/matriz_por_instancia.csv`:

| Configuración | Matriz (generaciones de la campaña) | Esta corrida (generación nueva) |
|---|---|---|
| Estilo 3 (backtracking, coordenadas) | 20 de 100 | 16 de 100 |
| Estilo 5 (reparto uniforme, UCB1) | 17 de 100 | 17 de 100 |

La diferencia de estilo 3 muestra que, con temperatura 0, el resultado no se repite
exactamente entre sesiones. La causa probable (inferencia, no comprobada) es que la celda 1
instala la última versión de `transformers`, `accelerate` y `bitsandbytes`, distinta de la de
la campaña. Se discute en el informe (sección de discrepancias y limitaciones).
