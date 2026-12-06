# Manual técnico: Proyecto Oráculo

> Lo marcado *inferencia* no está comprobado. La configuración que se reporta es la **mejor encontrada**; no se afirma que
> sea óptima.

Materia: Análisis y Diseño de Algoritmos, 2026-2. Grupo `ADAG1`. Integrantes: Sebastián
López y Dylber Cabrera. Las decisiones citadas (D1 a D32) están en
`AGENTS.md`, sección 5. El análisis teórico (formalización, reducción, costo y cotas) está
en el informe, `informe/main.tex`.

## 1. Qué hace el proyecto

Dado un modelo de lenguaje y un catálogo de opciones de prompt, busca la configuración
que maximiza la precisión gastando pocas generaciones. Una configuración elige una
opción en cada una de 5 ranuras (`rol`, `estrategia`, `formato`, `estilo`, `cierre`),
con 8 opciones por ranura y una temperatura. Hay 32 768 configuraciones con temperatura
fija (98 304 con las 3 temperaturas). La precisión es la fracción de instancias cuyas
restricciones se cumplen todas (puntaje todo-o-nada).

Salida del proyecto: una configuración por algoritmo y el historial de cómo se halló. Hay
un `entrega.json` por algoritmo, que guarda esa configuración para el notebook de
evaluación (sección 5.4).

## 2. Entorno

| Pieza | Detalle |
|---|---|
| Local | Python 3.12 con `uv`, `pytest` y `matplotlib`. Sin GPU. Solo se usan el oráculo sintético y las pruebas. |
| Colab | GPU T4, modelo `qwen17b`. |
| Restricción | `oraculo.py` importa `torch` y verificadores de `/content/open-instruct`; **no corre en local**. |

Instalación y pruebas locales:

```
uv sync
uv run pytest
```

Ejemplo pequeño con oráculo sintético:

```
uv run python -m busqueda_prompt.ejemplo
```

Resultado esperado (el mismo que está en `README.md`, comprobado el 2026-11-02):

```
ganadora: {'r0': 1, 'r1': 1, 'r2': 0, 'temperatura': 0.0}
precision: 0.80
consultas: 160
```

Datos del repositorio base (`datos_visibles.json`): 100 instancias de búsqueda, 87 de
validación y 263 descartadas. Parámetros fijados: temperatura 0.0, semilla 1 (D2).

## 3. Arquitectura

```
busqueda_prompt/
  contratos.py        tipos y constantes comunes
  contado.py          OraculoContado: cuenta generaciones y aplica B
  sintetico.py        OraculoSintetico: oráculo sin modelo, para pruebas
  entrega.py          lectura y validación de entrega.json y de datos
  ejemplo.py          ejemplo pequeño
  algoritmos/
    fuerza_bruta.py   referencia exacta para espacios pequeños
    backtracking.py   exacto con cota D5 y cota estructural opcional
    coordenadas.py    búsqueda por coordenadas (aproximado)
    recocido.py       recocido simulado, variante de coordenadas (D31)
    eliminacion_sucesiva.py  eliminación sucesiva y espacio con temperatura (D27)
    reparto_uniforme.py  reparto uniforme de B entre K brazos
    ucb1.py           UCB1 sobre los mismos brazos
  experimentos/
    medir.py          barridos del exacto con el oráculo sintético
    medir_aproximados.py  barridos de coordenadas, uniforme y UCB1
    alcance_optimo.py     cuántas veces coordenadas llega al óptimo plantado
    comparar_reparto.py   uniforme frente a UCB1 con los aciertos guardados
    segunda_campana.py    subcatálogo, matriz, validaciones y escritura de entregas
    controles.py          casos de control de la guía de la segunda entrega
    medir_eliminacion.py  barridos de la eliminación sucesiva, con y sin temperatura
    comparar_recocido.py  recocido frente a coordenadas, contraejemplo y barrido
    teorema_voraz.py      teorema 2.3.1 de la guía: voraz frente al backtracking
    cota_reparto.py       proposición 2.4.1 y cota de Karnin frente a lo observado
notebooks/            medicion_velocidad, busqueda, busqueda_segunda_entrega, evaluacion
primera-entrega/      coordenadas/entrega.json
segunda-entrega/      un entrega.json por algoritmo
resultados/           busqueda/ (historiales y análisis), validacion/, velocidad.json,
                      controles/, eliminacion/, recocido/ (segunda entrega)
tests/                pruebas automáticas
informe/              fuente LaTeX del informe
```

Los módulos propios no importan `oraculo.py`; los notebooks de Colab sí lo usan.

### 3.1 Contratos (`contratos.py`)

- `RANURAS`, `OPCIONES_POR_RANURA = 8`, `TEMPERATURAS = (0.0, 0.3, 0.7)`.
- `Config` es un diccionario con una opción por ranura más `temperatura`.
- `Oraculo.evaluar(config, instancias, semilla) -> Resultado`, con `precision`, `trazas` y `n`.
- `ResultadoBusqueda`: `ganadora`, `precision`, `consultas`, `asignacion` (consultas por config) y `estadisticas` (contadores propios de cada algoritmo, como nodos y podas).
- `clave_config`: texto estable de una config, independiente del orden de las llaves.
- `PresupuestoAgotado`: se lanza cuando un lote superaría B.

### 3.2 `OraculoContado` (`contado.py`)

Envuelve cualquier oráculo sin tocar su interior. Una generación es **nueva** si la
tupla (config, instancia, semilla) no se había pedido; solo esas se cobran, igual que el
caché del oráculo real. Si el lote completo no cabe en el presupuesto restante, lanza
`PresupuestoAgotado` antes de consultar. Con `presupuesto=None` cuenta sin limitar.

**Registro persistente (D23).** Con `ruta_registro=`, el contador deja de vivir solo en la
memoria del proceso y se vuelve persistente y compartido:

- El registro es un archivo de texto con una línea JSON por terna cobrada:
  `[clave_config, id_instancia, semilla]`. En Colab vive en Drive, junto al caché.
- Al crearse, `OraculoContado` lee el archivo; `consultas` es el total de ternas registradas,
  de todas las sesiones anteriores.
- Antes de cada consulta calcula las ternas nuevas. Si no caben en `presupuesto`, lanza
  `PresupuestoAgotado` sin escribir nada. Si caben, las agrega al archivo y fuerza la escritura
  a disco (`flush` y `os.fsync`), y **solo después** consulta al oráculo. Así, un corte de
  Colab en cualquier momento puede dejar una terna cobrada y no generada (contar de más), pero
  nunca una generada y no cobrada.
- `leer_registro` ignora una última línea cortada a la mitad, y `escribir_registro` la cierra
  con un salto de línea antes de agregar ternas nuevas, para que la primera no se le pegue y
  se pierda al releer (lo detectó Dylber en la revisión del 2026-12-04). La terna de la línea
  cortada nunca se generó: la escritura se interrumpió antes de consultar. `sembrar_registro` agrega las
  ternas de historiales anteriores sin duplicar, y se puede llamar las veces que sea.
- Todas las sesiones y todos los arranques que usan el mismo archivo comparten el mismo B,
  con una condición: **una sola sesión a la vez**. El archivo no tiene bloqueo entre procesos.

En la segunda campaña el registro de coordenadas se sembró con las 11 700 ternas de la
primera y se usó con `presupuesto = 11 700 + B₂`. Los dos arranques nuevos, repartidos en tres
sesiones de Colab, terminaron con 26 100 ternas: el tope exacto (informe, sección 6.5).
Pruebas: `tests/test_contado_persistente.py`.

El parámetro `presupuesto=` del oráculo real es un tope de memoria de GPU y **no es B**.
B se aplica aquí (D11).

### 3.3 `OraculoSintetico` (`sintetico.py`)

Una instancia se cumple si la config cubre todas sus reglas. Admite conflictos entre
opciones y ruido determinista por (semilla, config, instancia). Sirve para pruebas y
barridos de tiempo en local (D7). Los resultados de precisión salen del modelo real.
`generar_con_solucion` planta una config que cumple todas las instancias, así que el
óptimo se conoce sin recorrer el espacio. `ruido_por_temperatura` (D30) suma ruido según
la temperatura de la config (`RUIDO_TEMPERATURA`: 0.0 → 0; 0.3 → 0,1; 0.7 → 0,25); sin él,
o con temperatura 0.0, el oráculo se comporta igual que antes.

### 3.4 Fuerza bruta (`algoritmos/fuerza_bruta.py`)

Evalúa todas las configuraciones recibidas y devuelve la primera de mayor precisión.
Peor caso O(|C|·n) generaciones. Con el modelo real no se ejecuta completa (3 276 800
generaciones, D7).

### 3.5 Backtracking (`algoritmos/backtracking.py`)

`resolver(oraculo, ranuras, opciones, instancias, semilla=1, presupuesto=None,
cota_parcial=None)` recorre el árbol de configuraciones, una ranura por nivel, en el mismo
orden que la fuerza bruta. En cada hoja evalúa instancia por instancia y abandona la
configuración cuando sus aciertos más las instancias restantes no superan a la mejor
conocida (cota D5, vale con cualquier oráculo). Devuelve la misma ganadora que la fuerza
bruta. Peor caso |C|·n generaciones (oráculo sin aciertos); mejor caso n.

`cota_parcial` poda subárboles enteros. `sintetico.cota_estructural(oraculo, ranuras,
opciones, instancias)` construye una cota válida para el oráculo sintético sin ruido; con
ruido lanza `ValueError`. Con el modelo real no se usa (D6).

`estadisticas` del resultado trae `nodos`, `hojas`, `abandonos` (cota D5) y
`podas_parciales` (cota estructural).

Barridos (D7, D10), unos 10 s en local:

```
uv run python -m busqueda_prompt.experimentos.medir
```

Escribe `resultados/exacto/barrido_n.csv` (|C| = 256, n de 10 a 100),
`barrido_c.csv` (n = 50, |C| = 2^L con L de 4 a 10) y `ajuste.json` (pendientes
log-log). Las gráficas del informe (sección 3) las dibuja LaTeX con pgfplots a partir de
esos CSV, sin matplotlib. Pendientes obtenidas: fuerza bruta 1,00 en los dos ejes; cota D5
1,03 frente a n y 0,52 frente a |C|.

### 3.6 Búsqueda por coordenadas (`algoritmos/coordenadas.py`)

`inicio` ({ranura: opción}) fija el punto de partida del primer arranque; lo usa el
contraejemplo del recocido. Sin él, el comportamiento es el de siempre.

Cada arranque parte de una config al azar (generador con semilla `semilla_busqueda|a`,
reproducible; las opciones excluidas nunca salen como punto de partida). En una pasada
recorre las ranuras en `orden_ranuras`; en cada una prueba las demás opciones permitidas
con el resto fijo, y cambia solo si la precisión **sube estrictamente**. Por eso la
precisión de un arranque no baja. Termina cuando una pasada no mejora nada (óptimo local
por ranura), al llegar a `max_pasadas` o al agotarse B; en este último caso devuelve lo
mejor visto.

Parámetros principales de `resolver`:

| Parámetro | Efecto |
|---|---|
| `arranques` | Número de puntos de partida distintos. |
| `max_pasadas` | Tope de pasadas por arranque. |
| `presupuesto` | B; compartido por todos los arranques. Si se agota, devuelve lo mejor visto. |
| `orden_ranuras` | Orden de las ranuras en cada pasada. |
| `opciones_excluidas` | `{ranura: opciones}` que no se prueban ni se usan al partir. |
| `motivo` | Texto de esa decisión; queda en la columna `decision` del historial. |
| `ruta_historial` | CSV donde se agrega cada paso. |
| `ruta_registro` | Registro persistente de B (sección 3.2). Sin él, el conteo vive solo en memoria. |

Dos detalles de la implementación: la comparación `opción != actual` usa la opción
*actual en ese momento*, así que tras aceptar un cambio la opción anterior se vuelve a
probar más adelante en la misma ranura (sale del caché, sin generaciones nuevas); y el
punto de partida depende de las opciones permitidas, por lo que quitar exclusiones **cambia
el recorrido**, no lo completa.

Costo (informe, sección 4, teorema de costo): una pasada hace como máximo
Σ|O_i| evaluaciones, es decir 40 con 5 ranuras de 8 opciones, y cada evaluación cuesta
n = 100 generaciones. Cota por pasada: 4 000 generaciones, y por arranque con 3 pasadas,
100·(1 + 3·40) = 12 100. En general T = O(p·L·k_max·n), con p pasadas realizadas
(p ≤ min(P, n + 1)). El caché solo puede bajar esas cifras. Lo observado fue menor: 9 200
generaciones en el arranque 0 y 2 800 en el 1.

Garantías demostradas en el informe: la precisión no baja, hay a lo sumo n cambios y, si
para por convergencia, la config es un óptimo local por ranura (si el oráculo es
determinista). **No hay razón de aproximación**: un contraejemplo construido lo
muestra, y el riesgo de óptimos locales se mide con varios arranques.

Dentro de una llamada a `resolver`, el conteo de B usa un único `OraculoContado` para
todos sus arranques: una (config, instancia, semilla) repetida entre ellos **no se cobra
dos veces**. Con `ruta_registro=` ese conteo se guarda en un archivo y lo comparten todas
las sesiones (sección 3.2), así que B se cumple también entre arranques corridos en sesiones
de Colab distintas y al reanudar tras un corte.

Historia: en la primera campaña cada arranque corrió en su propia sesión con un contador en
memoria, que volvía a cero al reanudar; el total frente a B = 14 400 se comprobó después con
`resumir.py` (sección 6). La retroalimentación de la primera entrega lo señaló y la segunda
campaña usa el registro persistente (D23).

### 3.7 Reparto uniforme y UCB1 (`algoritmos/reparto_uniforme.py`, `ucb1.py`)

`resolver(oraculo, configs, instancias, presupuesto, semilla=1, semilla_orden=0,
ruta_registro=None)`, igual en los dos. `configs` es la lista explícita de brazos (sin
repetidas). Tirar un brazo es evaluarlo en una instancia que aún no tiene (sin reposición).
`semilla` es la del modelo; `semilla_orden` fija el orden de brazos e instancias.

- **Uniforme:** una instancia a cada brazo por rondas.
- **UCB1:** una tirada a cada brazo y después el de mayor `media + sqrt(2 ln t / m)`.
- **Ganadora (D26):** mayor precisión observada; en empate, más muestras; si persiste, el
  orden al azar de `semilla_orden`.

Gastan `min(B, K·n)` generaciones. Costo sin el oráculo: uniforme O(K·n + K·L + B·L) y UCB1
O(K·n + K·L + B·(K + L)). La cota de Auer et al. se cita como aproximación porque aquí no hay
independencia (informe, sección 5). Pruebas: `tests/test_reparto.py`.

Reproducir sin GPU:

```
uv run python -m busqueda_prompt.experimentos.comparar_reparto
uv run python -m busqueda_prompt.experimentos.medir_aproximados
uv run python -m busqueda_prompt.experimentos.alcance_optimo
```

El primero usa `resultados/segunda_campana/matriz_por_instancia.csv` (117 × 100), escribe
`resultados/reparto/` y **reescribe** los `entrega.json` de `reparto_uniforme` y `ucb1` (B =
2 340, semilla 1; el resultado es determinista).

### 3.8 Eliminación sucesiva (`algoritmos/eliminacion_sucesiva.py`)

`resolver(oraculo, configs, instancias, n0=1, n_max=None, semilla=1, semilla_orden=0,
presupuesto=None, ruta_registro=None, mostrar=None)`. Ronda r: las supervivientes se evalúan
sobre las primeras `min(n0·2^r, n_max)` instancias de un orden al azar (`semilla_orden`), el
mismo para todas, y pasan las `floor(m_r / 2)` con más aciertos (desempate al azar con
`semilla_orden`). Termina cuando queda una.

- `consultas` del resultado es el conteo de la guía (D29): todas las evaluaciones de cada
  ronda. `estadisticas["generaciones_nuevas"]` es lo que cobra el contador de B (D11); con
  caché es cerca de la mitad. `estadisticas["traza"]` tiene una fila por ronda.
- `consultas_teoricas(m, n0, n_max)` y `generaciones_teoricas(...)` dan las cifras sin
  ejecutar nada: 280 376 y 140 288 con m = 32 768; 841 428 y 420 864 con 98 304.
- `espacio(ranuras, opciones, temperaturas)` arma la lista; con `TEMPERATURAS` pasa a 98 304
  (variante de temperatura, D28).

Pruebas: `tests/test_eliminacion_sucesiva.py`.

### 3.9 Recocido simulado (`algoritmos/recocido.py`)

`resolver(oraculo, ranuras, opciones, instancias, semilla=1, presupuesto=None,
iteraciones=1000, t0=2.0, alfa=0.99, temperatura=0.0, semilla_busqueda=0, inicio=None,
historial=None, mostrar=None, ruta_registro=None)`. Vecino: cambiar una ranura al azar. Acepta
si mejora o, si empeora en Δ aciertos, con probabilidad e^(Δ/T), con T = t0·alfa^(i-1).
Devuelve la mejor configuración vista; se detiene al cumplir las iteraciones o al agotarse B.
Las configuraciones repetidas salen del caché sin generaciones nuevas. `historial` recibe una
fila por iteración (`COLUMNAS`). Pruebas: `tests/test_recocido.py`.

### 3.10 Casos de control (`experimentos/controles.py`)

`python -m busqueda_prompt.experimentos.controles <caso>` con `eliminacion`,
`eliminacion_temperatura`, `recocido_contraejemplo`, `ucb1` o `todos`. Devuelve 0 si todo
coincide, 1 si alguno no y 2 si el caso no existe. Cada caso escribe en `resultados/controles/`:

- `<caso>.json`: parámetros, semilla, resultado, valor esperado, `coincide` y `segundos`;
- `<caso>_traza.csv`: una fila por ronda (eliminación sucesiva), por paso de cada algoritmo
  (recocido) o por B y algoritmo (UCB1).

El caso `ucb1` compara sus cifras con `resultados/reparto/comparacion_*.csv` y tarda unos
2 minutos; los demás, segundos. Pruebas: `tests/test_controles.py`.

Barridos y comparaciones, sin GPU:

```
uv run python -m busqueda_prompt.experimentos.medir_eliminacion
uv run python -m busqueda_prompt.experimentos.comparar_recocido
```

El primero escribe `resultados/eliminacion/` (5 tamaños de n y 5 de |C|, con y sin
temperatura, y `ajuste.json`); el segundo, `resultados/recocido/` (contraejemplo con 100
semillas, comparación con coordenadas con el mismo B en 60 problemas y barrido de n). La
familia difícil calcula el óptimo por fuerza bruta sobre las 32 768 y tarda unos minutos.

Teorema 2.3.1 de la guía y cotas del reparto:

```
uv run python -m busqueda_prompt.experimentos.teorema_voraz
uv run python -m busqueda_prompt.experimentos.cota_reparto
```

`coordenadas.voraz(oraculo, ranuras, opciones, instancias, semilla=1, presupuesto=None,
temperatura=0.0, historial=None)` hace una pasada voraz desde ninguna opción elegida: en cada
ranura, la opción que más instancias resuelve con las ya elegidas (en empate, la de menor
índice). Evalúa configuraciones parciales, así que solo sirve con el oráculo sintético.
`teorema_voraz` la compara con el backtracking con una regla por instancia (L de 2 a 6, K = 6,
n = 60, 30 problemas por tamaño) y escribe `resultados/voraz/` (`problemas.csv`,
`resumen.csv`, `ajustado.csv`); tarda unos minutos por el exacto con L = 6. `cota_reparto`
usa los 117 brazos reales y escribe `resultados/reparto/cotas.csv` y
`presupuesto_necesario.csv`; no genera nada. Pruebas: `tests/test_voraz.py`.

## 4. Historial de la búsqueda (CSV)

Cada paso se agrega al CSV abriéndolo y cerrándolo en cada fila, de modo que Drive lo
sincroniza y, si Colab se corta, el historial ya quedó guardado. Columnas, en orden:
`paso`, `arranque`, `ranura`, `opcion`, `config`, `precision`, `mejor_precision`,
`consultas`, `decision`. La decisión es `inicio`, `acepta` o `descarta`; una fila inicial
`decide: ...` documenta las exclusiones del arranque cuando las hay.

Particularidades comprobadas en los archivos reales (`resultados/busqueda/`):

- Una reanudación sin borrar el CSV **agrega otra ejecución** al mismo archivo; cada
  ejecución empieza con una fila de paso 1. `historial_arranque_1.csv` trae tres
  ejecuciones, de antes de que el notebook pidiera borrar el CSV al reanudar (sección 5.1);
  las dos primeras son prefijos de la tercera.
- La columna `arranque` es el índice interno de la ejecución, no el número de arranque.
- La pasada no es una columna: `resumir.py` la infiere.

Para una ejecución limpia se toma la última (ver `historial_arranque_1_limpio.csv`). El
original no se modifica.

## 5. Uso

### 5.1 Notebooks en Colab

Elegir GPU T4 y ejecutar las celdas en orden. La primera vez el entorno se instala y se
reinicia; después se ejecutan otra vez.

| Notebook | Uso |
|---|---|
| `notebooks/medicion_velocidad.ipynb` | Mide cuánto tarda una generación del modelo real. |
| `notebooks/busqueda.ipynb` | Búsqueda real por coordenadas, con registro, análisis de fallos y validación. |
| `notebooks/busqueda_segunda_entrega.ipynb` | Segunda campaña: exacto sobre el subcatálogo, coordenadas con B₂, matriz por instancia, validación y evidencia. Copia ejecutada: `resultados/segunda_campana/busqueda_segunda_entrega_evidencia.ipynb`. |
| `notebooks/busqueda_reparto.ipynb` | Uniforme frente a UCB1 sobre los aciertos reales guardados (sin GPU): parámetros, corrida de cada entrega, comparación con el mismo B y validación. Se guarda con sus salidas. |
| `notebooks/evaluacion.ipynb` | Evalúa todas las entregas de `segunda-entrega/` sobre datos de prueba, sin editar celdas. |

El notebook de la segunda campaña se maneja con la variable `TAREA`: `backtracking`,
`coordenadas`, `matriz`, `matriz_subcatalogo`, `validar` o `evidencia`. Usa la carpeta de
Drive `oraculo_ada` (caché y registros de B). `validar` no hace nada mientras
`CONFIRMO_VALIDAR = False` y reutiliza lo ya validado (D21). `evidencia` repite desde el
caché, sobre copias de los registros del repositorio, el exacto, los arranques 2 y 3, la
matriz del subcatálogo y la validación, y comprueba con `assert` que todo coincide con
`resultados/` y que no hubo generaciones nuevas (`comparar_historiales` compara los
historiales paso a paso).

Secciones de `notebooks/busqueda.ipynb` (los códigos se citan desde el informe):

| Sección | Contenido |
|---|---|
| B1 | Parámetros y selector único de arranque (`ARRANQUE` = 0 o 1). |
| B2 | Prueba corta del caché (10 generaciones); hacerla antes de lanzar la búsqueda. |
| B3 | Limpieza del historial del arranque 0, solo si hace falta. |
| B4 | Búsqueda por coordenadas y su condición de parada. |
| B5 | Análisis de fallos y decisiones derivadas de las trazas (D6). |
| B6 | Registro de la búsqueda real, leído del repositorio (sin GPU). |
| B7 | Validación final con `oraculo.validar` (D12). |

El notebook de búsqueda clona la rama indicada en `RAMA` (por defecto `main`) y en cada
ejecución de esa celda hace `fetch`, `checkout` y `pull`. **Si se reanuda una corrida,
antes hay que comprobar que la rama no cambió**: de lo contrario la reanudación usaría
código distinto con la misma caché y la corrida deja de ser reproducible.

El caché del oráculo y el historial se guardan en Drive (`CARPETA` en B1) para poder
reanudar. Para reanudar un arranque, se borra su CSV y se vuelve a ejecutar B4: los pasos
se repiten desde el caché sin costo de GPU.

**B7 no se ejecuta otra vez.** La celda trae `CONFIRMO_VALIDAR = False` y con "Ejecutar
todo" no hace nada; D12 permite una sola validación.

### 5.2 Búsqueda real (D17)

`B = 14 400` generaciones, con dos arranques. Medido en T4: 1,99 s por generación y unas
4 h por arranque (de una sola configuración; otras pueden tardar más). Esto describe la
primera campaña; el exacto sobre el subcatálogo (D8, D24) y los arranques 2 y 3 (D23) se
corrieron después con `notebooks/busqueda_segunda_entrega.ipynb`.

D17 decía hasta 2 pasadas por arranque; el notebook usa `MAX_PASADAS = 3` (D18, aprobada
el 2026-11-05, después de ejecutar los arranques), porque el arranque 0 usó una tercera como
verificación y quedó dentro de B.

Para reproducir cada arranque: en B1 poner `ARRANQUE = 0` o `1` y ejecutar B4. El
arranque 0 usa el orden natural y no excluye nada; el arranque 1 aplica el orden y las
exclusiones decididas con las trazas del arranque 0 (informe, sección 6).

### 5.3 Resumir los historiales

```
python resultados/busqueda/resumir.py \
    resultados/busqueda/historial_arranque_0.csv \
    resultados/busqueda/historial_arranque_1_limpio.csv \
    --presupuesto 14400 --esperado-cfg-0 92 --esperado-cfg-1 28 \
    --esperado-union 117 --esperado-generaciones 11700
```

Solo biblioteca estándar. Imprime configuraciones distintas por arranque y en la unión,
generaciones distintas de la unión frente a B, las 8 mejores y la precisión por opción,
ranura y pasada. Si se pasa un valor esperado y no coincide, termina con código 1.

### 5.4 Carpetas de entrega y `entrega.json`

Estructura pedida por el monitor (D19 y D20): `<entrega>/<algoritmo>/entrega.json`.

| Archivo | Config (rol, estrategia, formato, estilo, cierre) | Semana |
|---|---|---|
| `primera-entrega/coordenadas/entrega.json` | 1, 1, 3, 3, 3 | 6 |
| `segunda-entrega/coordenadas/entrega.json` | 1, 1, 3, 3, 3 | 11 |
| `segunda-entrega/backtracking/entrega.json` | 1, 1, 3, 3, 3 | 11 |
| `segunda-entrega/reparto_uniforme/entrega.json` | 1, 1, 3, 5, 3 | 11 |
| `segunda-entrega/ucb1/entrega.json` | 1, 1, 3, 5, 3 | 11 |

Todas usan temperatura 0.0 y grupo `ADAG1`. Campos obligatorios: `grupo` (texto no vacío),
`semana` (entero positivo) y `config` (las 5 ranuras con enteros de 0 a 7 y una
`temperatura` de `TEMPERATURAS`). `busqueda_prompt.entrega.validar_entrega` lanza
`ValueError` si algo no cumple; `buscar_entregas` recorre una carpeta de entrega y
`segunda_campana.escribir_entrega` escribe y valida un archivo.

## 6. Resultados de la búsqueda

Fuente y análisis: `resultados/busqueda/analisis_busqueda.md` y informe, sección 6.

| | Arranque 0 | Arranque 1 |
|---|---|---|
| Mejor encontrada (rol, estrategia, formato, estilo, cierre) | 1, 1, 3, 3, 3 | 1, 7, 3, 5, 3 |
| Precisión sobre 100 instancias de búsqueda | 0.20 | 0.17 |
| Configuraciones distintas | 92 | 28 |
| Generaciones (distintas × 100) | 9 200 | 2 800 |
| Pasadas | 3 (la tercera sin cambios) | 2 (la segunda sin cambios) |
| Parada | convergencia | convergencia |

Unión de los dos arranques: 117 configuraciones, 11 700 generaciones, el 81,25 % de
B = 14 400 (D11). La suma por sesión es 12 000; la diferencia son 3 configuraciones que
ambos evaluaron. Que el caché las haya evitado es *inferencia*: el CSV no registra aciertos
de caché.

**Configuración final** (congelada el 2026-11-01, 18:30; registro y huellas de los
archivos en `docs/bitacora/2026-10.md`; etiqueta `config-congelada`): rol 1, estrategia 1,
formato 3, estilo 3, cierre 3, temperatura 0.0. Regla de elección, fijada antes de
validar: la mayor precisión en búsqueda entre las mejores de cada arranque (0.20 frente a
0.17; la diferencia está dentro del ruido).

**Validación** (D12, una sola vez, el 2026-11-01 a las 21:07 según indicó Dylber): 18,4 %
sobre 87 instancias (16 aciertos, cálculo propio, porque la salida solo imprime el
porcentaje). Evidencia: `resultados/validacion/busqueda_validado_2026-11-01.ipynb`. La
diferencia con la búsqueda (1,6 puntos) está dentro del ruido; es coherente con que el
20 % fuera algo optimista, por ser el máximo entre 117 configuraciones, pero no lo prueba.

**Vecindad completa del arranque 1** (experimento posterior al congelamiento, en otra
cuenta de Colab con una copia del caché): se evaluaron los 35 vecinos por una ranura de su
mejor. Ninguno supera el 17 %; el máximo es 17 % (un empate con la estrategia 1, ya en el
historial). Así, el 17 % es un óptimo local por ranura completo. No cambia la
configuración entregada. La salida impresa de esa celda y su código están en
`resultados/busqueda/vecindad_arranque_1.txt`; se resumen en el informe (sección 6). La
fecha exacta de la ejecución no quedó registrada.

## 7. Validación

- Las pruebas automáticas están en `tests/`. Con `uv run pytest` o
  `.venv/Scripts/python.exe -m pytest` pasan **310 pruebas** (comprobado el 2026-12-06).
  En Windows puede fallar el directorio temporal de pytest con `PermissionError`; se
  resuelve con `--basetemp=<carpeta propia>`.
- La validación con `oraculo.validar` (87 instancias) se usa **una sola vez por
  configuración**, sobre la configuración ya elegida (D12, D21). Si se eligiera con
  validación, dejaría de ser prueba.
- La nota final sale de un test privado con familias de restricciones que no están en
  los datos visibles. Si traen familias que no están en IFEvalG, `oraculo.py` lanza
  `KeyError` y el notebook de evaluación no carga verificadores extra; no se ha podido
  confirmar.
- `notebooks/evaluacion.ipynb` clona `main`. Se probó desde un clon limpio el 2026-12-05,
  con las cuatro entregas y un archivo de prueba de 10 instancias de búsqueda: corre sin
  editar nada y sus resultados coinciden con `matriz_por_instancia.csv`. La prueba encontró
  un error de sintaxis en la celda 5, ya corregido; `tests/test_notebooks.py` revisa ahora la
  sintaxis de todas las celdas de todos los notebooks.
- **Reproducibilidad entre sesiones.** El 2026-12-06 se ejecutó el notebook de evaluación
  sin caché con las 100 instancias de búsqueda (copia en `resultados/evaluacion/`, con su
  `LEEME.md`): estilo 3 dio 16 de 100 (20 en la campaña) y estilo 5, 17 de 100 (17). Con
  temperatura 0 el resultado no se repite exactamente entre sesiones; la causa probable,
  sin comprobar, es que la celda 1 instala la última versión de `transformers`, `accelerate`
  y `bitsandbytes`. Dentro de una búsqueda el caché fija cada respuesta. Las entregas no se
  cambiaron (D21).
- Validación de las entregas de `segunda-entrega/` (D21), en
  `resultados/validacion/validaciones.json`: backtracking y coordenadas (estilo 3), 18,4 %
  (16 de 87), reutilizada de la primera entrega; uniforme y UCB1 (estilo 5), 14,9 % (13 de
  87), validada una sola vez el 2026-12-05 con la tarea `validar`. La diferencia está dentro
  del ruido y no se usa para elegir.

## 8. Límites y lo no desarrollado

- **No se afirma óptimo global.** La configuración es la mejor encontrada (D8, D17). El
  exacto demostró que es el óptimo único del subcatálogo de 32 configuraciones (D24).
- **Exacto con el modelo real:** solo sobre un subcatálogo de 32 configuraciones (D24).
- **Uniforme frente a UCB1** se compara repitiendo aciertos guardados de 117
  configuraciones (D25), no con generaciones nuevas.
- **Eliminación sucesiva y recocido** se ejecutan solo con el modelo sintético: con caché,
  la eliminación sucesiva costaría 140 288 generaciones reales (unas 78 h de T4). No tienen
  `entrega.json`.
- **Contraejemplo del recocido:** el de la guía (sección 2.3), con q ∈ {2, 3, 5, 10, 20}. En
  el código la opción A1 es el índice 0 y A2 el 1 (igual en B) (D31).
- **Temperatura en el sintético:** modelada como ruido (D30), no medida con el modelo real.
- **Óptimos locales:** la búsqueda por coordenadas puede quedar en un óptimo local; con
  cuatro arranques solo se muestrea ese riesgo. Los de la primera campaña pararon por
  convergencia (el 0 en su pasada 3 y el 1 en la 2); en la segunda, el 2 paró por el tope
  de pasadas y el 3 por el presupuesto B₂, así que sus resultados no son óptimos locales
  verificados.
- **El arranque 1 no es independiente:** usó exclusiones derivadas de las trazas del
  arranque 0. La premisa de excluir la estrategia 3 resultó falsa (15 % en la pasada 3 del
  arranque 0 y 12 % como vecino del arranque 1), sin cambiar ninguna ganadora.
- **Ruido de medición:** unos 4 puntos con 100 instancias (estimación teórica, no medida
  entre semillas).
- **Hipótesis sin comprobar:** los vínculos entre opciones y familias que fallan (por
  ejemplo, que la frase de `estrategia 7` cause fallos) son hipótesis; el detalle está en
  `analisis_busqueda.md`, sección 6.
- **Velocidad:** medida con una sola configuración.
- **Colab puede cortar la sesión.** Se reanuda con el CSV y la caché de Drive.
- **Datos privados:** quedan fuera del alcance del equipo.
