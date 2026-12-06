# Proyecto Oráculo

Proyecto de Análisis y Diseño de Algoritmos, 2026-2, grupo ADAG1. Busca una configuración de
prompt (rol, estrategia, formato, estilo, cierre y temperatura) que maximice la precisión de
un modelo de lenguaje, controlando el número de generaciones que se gastan en buscarla.

**Integrantes:** Sebastián López y Dylber Cabrera.
**Versión:** entrega final (semana 11), etiqueta `entrega-final`. La primera entrega queda en la
etiqueta `primera-entrega`.

| Documento | Ubicación |
|---|---|
| Informe técnico (formalización, reducción, algoritmos, T(n), experimentos) | `informe/` (fuente LaTeX); PDF en `informe/informe_entrega_final.pdf` |
| Manual técnico (entorno, arquitectura, uso, validación y límites) | [`docs/manual_tecnico.md`](docs/manual_tecnico.md); PDF en `docs/manual_tecnico.pdf` |
| Diapositivas de la sustentación | `informe/sustentacion.pdf` (fuente `informe/sustentacion.tex`) |
| Decisiones del proyecto (D1 a D32) | Anexo del informe y `AGENTS.md`, sección 5 |
| Bitácora de las sesiones | `docs/bitacora/` |

## Entregas

Una carpeta por entrega y un `entrega.json` por algoritmo (D19). El notebook de evaluación
encuentra y evalúa todas las de `segunda-entrega/`.

| Algoritmo | `entrega.json` | Configuración (rol, estrategia, formato, estilo, cierre) | Búsqueda (100) | Validación (87) |
|---|---|---|---|---|
| Backtracking con cota (exacto) | `segunda-entrega/backtracking/` | (1, 1, 3, 3, 3), temperatura 0.0 | 20 % | 18,4 % |
| Búsqueda por coordenadas | `segunda-entrega/coordenadas/` | (1, 1, 3, 3, 3), temperatura 0.0 | 20 % | 18,4 % |
| Reparto uniforme | `segunda-entrega/reparto_uniforme/` | (1, 1, 3, 5, 3), temperatura 0.0 | 17 % | 14,9 % |
| UCB1 | `segunda-entrega/ucb1/` | (1, 1, 3, 5, 3), temperatura 0.0 | 17 % | 14,9 % |
| Primera entrega (coordenadas) | `primera-entrega/coordenadas/` | (1, 1, 3, 3, 3), temperatura 0.0 | 20 % | 18,4 % |

Cada configuración se validó con `oraculo.validar` una sola vez, después de congelarla, y la
validación no se usó para elegir (D21). El backtracking es exacto sobre un subcatálogo de 32
configuraciones, no sobre las 32 768; ninguna cifra es un óptimo global.

La eliminación sucesiva (con la variante de temperatura) y el recocido simulado, que pide
la guía de la segunda entrega, se ejecutan con el oráculo sintético y no tienen
`entrega.json`: con el modelo real la eliminación sucesiva costaría 140 288 generaciones.
Sus resultados están en la sección «Casos de control» y en el informe.

## Notebooks

En Colab: elija una GPU T4 y ejecute todas las celdas. La primera vez el entorno se instala y
se reinicia; después, ejecútelas otra vez.

| Notebook | Uso | GPU |
|---|---|---|
| `notebooks/evaluacion.ipynb` | Evalúa sobre los datos de prueba la configuración de cada algoritmo, sin editar nada; pide `datos_privados.json` | Sí |
| `notebooks/busqueda.ipynb` | Primera campaña: búsqueda por coordenadas, registro, análisis de fallos y validación. Copia ejecutada: `resultados/validacion/busqueda_validado_2026-11-01.ipynb` | Sí |
| `notebooks/busqueda_segunda_entrega.ipynb` | Segunda campaña: exacto sobre el subcatálogo, coordenadas con el contador persistente, matriz por instancia, validación y evidencia. Copia ejecutada: `resultados/segunda_campana/busqueda_segunda_entrega_evidencia.ipynb` | Sí |
| `notebooks/busqueda_reparto.ipynb` | Reparto uniforme frente a UCB1 sobre los aciertos reales guardados; queda guardado con sus salidas | No |
| `notebooks/medicion_velocidad.ipynb` | Mide cuánto tarda una generación del modelo real | Sí |

## Requisitos

- Python 3.12 y [`uv`](https://docs.astral.sh/uv/).
- Google Colab con GPU T4 para el modelo real. `oraculo.py` importa `torch` y verificadores de
  `open-instruct`, así que no corre en local; los notebooks lo instalan.

## Instalación y pruebas

```
uv sync
uv run pytest
```

Si `uv run` falla en Windows, con el entorno ya creado:
`.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider --basetemp=<carpeta temporal>`.

**Sin `uv`.** El paquete `busqueda_prompt` solo usa la biblioteca estándar, así que todos los
comandos de este README funcionan con cualquier Python 3.12, ejecutados desde la raíz del
repositorio, quitando `uv run`. Por ejemplo,
`python -m busqueda_prompt.experimentos.controles todos`. Las pruebas necesitan además
`pytest` (`python -m pip install pytest` y luego `python -m pytest`).

## Ejemplo pequeño

Corre en local, con el oráculo sintético y semilla fija:

```
uv run python -m busqueda_prompt.ejemplo
```

Resultado esperado:

```
ganadora: {'r0': 1, 'r1': 1, 'r2': 0, 'temperatura': 0.0}
precision: 0.80
consultas: 160
```

Son 8 configuraciones por 20 instancias, por lo que la fuerza bruta gasta 160 consultas.

## Casos de control (guía de la segunda entrega, G1)

Emparejamiento de variantes (D28): eliminación sucesiva + temperatura, búsqueda por
coordenadas + recocido simulado, reparto uniforme + UCB1. El backtracking queda como
referencia exacta. Cada comando usa semilla fija, no necesita GPU y guarda el resultado, el
tiempo y la traza en `resultados/controles/<caso>.json` y `<caso>_traza.csv`. Termina con
`COINCIDE` o `NO COINCIDE`.

| Caso | Comando | Valor esperado |
|---|---|---|
| Eliminación sucesiva, 32 768 configuraciones, n₀ = 1, n = 100 | `uv run python -m busqueda_prompt.experimentos.controles eliminacion` | 280 376 consultas |
| Eliminación sucesiva con temperatura (0.0, 0.3, 0.7), 98 304 configuraciones | `uv run python -m busqueda_prompt.experimentos.controles eliminacion_temperatura` | 841 428 consultas |
| Recocido simulado frente a coordenadas, partiendo de (A₁, B₁) | `uv run python -m busqueda_prompt.experimentos.controles recocido_contraejemplo` | Contraejemplo de la guía (sección 2.3) con q ∈ {2, 3, 5, 10, 20}: coordenadas se queda en 1 acierto; el recocido llega al óptimo, q |
| UCB1 frente al reparto uniforme, 7 valores de B, 100 repeticiones | `uv run python -m busqueda_prompt.experimentos.controles ucb1` | Las tablas de `resultados/reparto/comparacion_*.csv` |
| Todos los anteriores | `uv run python -m busqueda_prompt.experimentos.controles todos` | |

"Consultas" son todas las evaluaciones (configuración, instancia) de cada ronda, como las
cuenta la guía; con caché, las generaciones nuevas son 140 288 y 420 864 (D29). Sin `uv`,
quite `uv run`: `python -m busqueda_prompt.experimentos.controles <caso>` desde la raíz del
repositorio.

## Reproducir los experimentos en local

Todos usan el oráculo sintético o los aciertos reales guardados, con semillas fijas, y no
necesitan GPU.

| Orden | Qué produce |
|---|---|
| `uv run python -m busqueda_prompt.experimentos.medir` | Generaciones y tiempo del exacto frente a n y a \|C\| (`resultados/exacto/`) |
| `uv run python -m busqueda_prompt.experimentos.medir_eliminacion` | Consultas y tiempo de la eliminación sucesiva frente a n y a \|C\|, con y sin temperatura (`resultados/eliminacion/`) |
| `uv run python -m busqueda_prompt.experimentos.comparar_recocido` | Recocido frente a coordenadas con el mismo B, el contraejemplo con 100 semillas y el tiempo del recocido frente a n (`resultados/recocido/`) |
| `uv run python -m busqueda_prompt.experimentos.medir_aproximados` | Generaciones y tiempo de coordenadas, uniforme y UCB1 frente a n (`resultados/coordenadas/`, `resultados/reparto/`) |
| `uv run python -m busqueda_prompt.experimentos.alcance_optimo` | Cuántas veces coordenadas alcanza el óptimo plantado (`resultados/coordenadas/alcance_optimo.csv`) |
| `uv run python -m busqueda_prompt.experimentos.comparar_reparto` | Uniforme frente a UCB1 con el mismo B y las entregas de los dos (`resultados/reparto/`) |
| `uv run python -m busqueda_prompt.experimentos.cota_reparto` | Proposición 2.4.1 de la guía y cota de Karnin frente a lo observado: frecuencia de elegir la óptima y arrepentimiento simple, por B (`resultados/reparto/cotas.csv`) |
| `uv run python -m busqueda_prompt.experimentos.teorema_voraz` | Teorema 2.3.1 de la guía: pasada voraz con una regla por instancia frente al backtracking, en 5 tamaños, y el caso en que da la mitad (`resultados/voraz/`) |

Las gráficas del informe las dibuja LaTeX (pgfplots) directamente desde esos CSV.

## Estructura

| Ruta | Contenido |
|---|---|
| `busqueda_prompt/` | Contratos, oráculo contado (contador persistente de B), modelo sintético |
| `busqueda_prompt/algoritmos/` | Fuerza bruta, backtracking, coordenadas, recocido simulado, reparto uniforme, UCB1 y eliminación sucesiva |
| `busqueda_prompt/experimentos/` | Barridos, comparaciones, casos de control y piezas de la segunda campaña |
| `primera-entrega/`, `segunda-entrega/` | Un `entrega.json` por algoritmo |
| `notebooks/` | Ejecución en Colab y notebook del reparto |
| `resultados/` | Historiales, registros de B, matrices, validaciones, barridos y casos de control (`controles/`) |
| `tests/` | Pruebas automáticas |
| `informe/` | Fuente LaTeX del informe |
| `docs/` | Manual técnico, plan, reparto y bitácora |

## Base del proyecto

`oraculo.py`, `ayudas.py`, `datos_visibles.json` y `proyecto_oraculo.ipynb` provienen sin
cambios de [JuManoel/ADA-2026-2-GP01](https://github.com/JuManoel/ADA-2026-2-GP01), commit
`4d8358d`.
