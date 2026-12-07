# Sustentación individual: backtracking con temperatura (rama `SustentacionDylber`)

Variante: **backtracking con temperatura**, con las reglas 1, 2 y 3. Todo corre con los datos que ya
tenemos (sin GPU, sin generar nada nuevo). El código está en `busqueda_prompt/algoritmos/backtracking.py`;
cada función o cambio nuevo lleva el comentario `SUSTENTACIÓN` con una explicación corta.

## Qué hace cada regla

| Regla | Qué cambia | Dónde |
|---|---|---|
| 0 | Nada: es el backtracking entregado | `resolver(..., regla=0)` |
| 1 | Sobre la mejor configuración del árbol, cambia el índice de **una** ranura (temperatura incluida) y acepta si los aciertos suben | `mejorar_una_ranura` |
| 2 | En cada categoría sigue solo las **dos** opciones de mejor cota. Deja de ser exacto | `elegir_opciones` |
| 3 | Parte los índices de la **primera** categoría en dos grupos, corre el backtracking en cada uno y devuelve el mejor | `partir_en_dos_grupos` |

La función que se modifica para la hoja es `elegir_opciones` (la que escoge las opciones de la categoría
que el árbol expande); `resolver` solo la llama.

## Paso a paso

Desde la raíz del repositorio, en la rama `SustentacionDylber`:

1. Verificar la rama: `git branch --show-current` (debe decir `SustentacionDylber`).
2. Pruebas de las reglas: `.venv/Scripts/python.exe -m pytest tests/test_backtracking_sustentacion.py -q -p no:cacheprovider`
3. Todas las pruebas: `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` (esperado: 357 pasan).
4. Las cuatro reglas con el sintético (temperatura 0.3):
   `.venv/Scripts/python.exe -m busqueda_prompt.experimentos.sustentacion_backtracking`
5. Una sola regla o temperatura: `... --regla 1 --temperatura 0.7`
6. Con los aciertos reales guardados (subcatálogo de 32): `... --datos real`
   (la regla 1 no se puede: solo hay datos con temperatura 0.0).

Con `uv`, reemplazar `.venv/Scripts/python.exe` por `uv run python`. Cada corrida imprime la configuración
elegida y la precisión sobre las 100 instancias, y guarda lo mismo en `resultados/sustentacion/`
(`--no-guardar` para no escribir).

## Resultados esperados

Sintético, 5 ranuras de 8 opciones, 100 instancias, temperatura 0.3:

| Regla | Precisión | Consultas | Nota |
|---|---|---|---|
| 0 | 99 % | 142 250 | referencia |
| 1 | 100 % | 149 191 | baja la temperatura a 0.0 y sube 1 acierto |
| 2 | 46 % | 2 822 | muy barata, pero no es exacta |
| 3 | 99 % | 293 243 | misma ganadora que la 0; cada grupo parte sin mejor conocida, poda menos |

Datos reales (subcatálogo de 32, temperatura 0.0): las reglas 0, 2 y 3 dan la misma ganadora, 20 % (20 de
100), con 2 969 consultas contadas.

## Qué decir al sustentar

- Regla 1: nunca baja la precisión (solo acepta mejoras estrictas) y termina porque los aciertos están
  acotados por n. Cuesta evaluaciones extra, que se cobran en el contador.
- Regla 2: ancho 2, a lo sumo 2^L hojas; pierde la garantía de óptimo. Sin cota (modelo real, D6) todas
  las opciones empatan y se siguen las dos primeras.
- Regla 3: conserva el óptimo (cada grupo es exacto y se toma el mejor) a costa de más consultas.
