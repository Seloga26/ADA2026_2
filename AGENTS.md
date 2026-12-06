# Proyecto Oráculo: guía del equipo

> Aquí está lo acordado para el proyecto. Si algo no coincide con el código,
> vale el código: revisa `git status` y `git log` antes de seguir.

---

## 0. Uso de esta guía

- Las decisiones de la sección 5 ya están cerradas; solo se reabren con evidencia nueva.
- Antes de proponer un cambio, revisa si la sección 5 ya lo resuelve.
- El plan completo está en `docs/plan.md`.
- El reparto de la primera entrega está en `docs/reparto_primera_entrega.md`.
- Anota cada sesión importante en `docs/bitacora/`.
- Forma de trabajo: se propone, se aprueba y se ejecuta.

---

## 1. Identidad del proyecto

| Campo | Valor |
| --- | --- |
| Materia | Análisis y Diseño de Algoritmos |
| Período | 2026-2 |
| Nombre del proyecto | Proyecto Oráculo |
| Repositorio remoto | `https://github.com/Seloga26/ADA2026_2.git` (`origin`) |
| Repositorio base indicado | `https://github.com/JuManoel/ADA-2026-2-GP01` |
| Enunciado | `Proyecto_ADAG1.docx` |
| Guía de la primera entrega | `Guia_Primera_Entrega_ADAG_2026B_Actualizada_Grupo1.pdf` |

**Problema.** Encontrar la mejor configuración de prompt para un modelo de lenguaje
gastando el menor número de consultas. Salida: consultas m_j por configuración y una
configuración ganadora c*. Objetivo: maximizar Acc(c*) sujeto a Σ m_j ≤ B.

| Componente de la nota | Peso |
| --- | --- |
| Formalización | 10 % |
| Reducción | 10 % |
| T(n) del exacto | 10 % |
| Aproximado (diseño, T(n) y cota) | 15 % |
| Validación experimental | 10 % |
| Sustentación | 45 % |

Cronograma del enunciado, sin fechas: S1-2 formalización, S3-4 reducción, S5-6 exacto,
S7-8 aproximado, S9-10 experimentación, S11 entrega final y sustentaciones.

---

## 2. Equipo y reparto

Los dos integrantes deben poder sustentar el proyecto completo: el revisor de un
bloque teórico lo rederiva solo antes de aprobar.

| Bloque | Principal | Revisor |
| --- | --- | --- |
| B0. Contratos, `pyproject.toml`, README | Sebastián López | Dylber Cabrera |
| B1. Formalización de las dos partes | Dylber Cabrera | Sebastián López |
| B2. `OraculoContado`, `OraculoSintetico`, fuerza bruta, velocidad real en Colab | Sebastián López | Dylber Cabrera |
| B3. Reducción desde 3-SAT y análisis de muestreo | Sebastián López | Dylber Cabrera |
| B4. Medición y gráficas (`medir.py`, `graficar.py`, ajuste log-log) | Dylber Cabrera | Sebastián López |
| B5. Backtracking con cota, sintético y subcatálogo | Sebastián López | Dylber Cabrera |
| B6. Búsqueda por coordenadas | Dylber Cabrera | Sebastián López |
| B7. Reparto uniforme frente a UCB1 | Dylber Cabrera | Sebastián López |
| B8. Experimentación final, validación y `entrega.json` | Los dos | Cruzado |
| B9. Informe | Sebastián López integra; cada uno redacta lo suyo | Cruzado |
| B10. Sustentación, demo y simulacros | Los dos | — |
| B11. Notebook de búsqueda y `entrega.json` | Dylber Cabrera | Sebastián López |
| B12. Notebook de evaluación | Sebastián López | Dylber Cabrera |
| B13. Manual técnico | Dylber Cabrera integra; cada uno documenta lo suyo | Sebastián López |

---

## 3. Reglas del equipo

- `main` siempre ejecutable; se integra solo por pull request aprobado por el otro integrante.
- Ramas cortas: `feat/<bloque>`, `docs/<tema>`, `fix/<tema>`, `exp/<barrido>`.
- Commits en Conventional Commits, en español, sin emojis y sin pies de herramienta.
  El mensaje termina en la descripción.
- `git push` y el borrado de ramas los hace cada integrante manualmente.
- Código e identificadores en español y `snake_case`. Sin rutas absolutas. Semillas explícitas.
- Ningún dato inventado: lo que no esté comprobado se marca como inferencia.

### Límites de integridad

- `oraculo.py` **se consulta, no se abre**. No usar `LIMPIA`, `PESADA` ni los
  comentarios del catálogo. Las opciones se leen imprimiendo `CATALOGO`.
- No abrir los notebooks de solución del commit `0db1c26` del repositorio base.
- La configuración ganadora sale de una ejecución reproducible, con su historial guardado.

---

## 4. Entorno técnico

- Python 3.12 con `uv`, `pytest` y `matplotlib`.
- Modelo real: Colab con GPU T4, modelo `qwen17b`. `oraculo.py` importa `torch` y
  verificadores desde `/content/open-instruct`, así que **no corre en local**.
- Pruebas y barridos de tiempo: oráculo sintético en local.
- Informe: PDF desde LaTeX, en `informe/`. Se compila con `latexmk main.tex`; ver `informe/README.md`.

Datos comprobados del repositorio base:

- 5 ranuras (`rol`, `estrategia`, `formato`, `estilo`, `cierre`) con 8 opciones cada una.
- `espacio()` da 32 768 configuraciones; con 3 temperaturas, 98 304.
- `datos_visibles.json`: 100 de búsqueda, 87 de validación, 263 descartadas. El
  notebook dice 150 y 300, pero está desactualizado.
- Puntaje todo-o-nada; 2.45 restricciones por instancia en búsqueda.
- El caché no cobra lo ya generado para (modelo, config, instancia, semilla).
- El parámetro `presupuesto=` del oráculo es un tope de memoria de GPU, **no es B**.
- La nota de `entrega.json` sale de un test privado con familias de restricciones
  que no están en los datos visibles.

---

## 5. Decisiones del proyecto

Se tomaron sin posibilidad de nueva consulta a la docente.

| ID | Decisión | Justificación |
| --- | --- | --- |
| **D1** | El repositorio base manda en datos y ejecución; el enunciado, en entregables, pesos y rigor. El informe lleva una tabla de discrepancias. | Es la base indicada y lo único ejecutable. |
| **D2** | L = 5, k_i = 8, \|C\| = 32 768, n = 100, validación con 87, temperatura 0.0, `qwen17b`, semilla 1. | Valores comprobados; con temperatura 0.0 la generación es determinista. |
| **D3** | Técnicas: 1 backtracking, 3 coordenadas y 4 uniforme frente a UCB1. UCB1 también es la variante de §4.5. | El enunciado pide 3 de 4. |
| **D4** | Successive Halving no se implementa; el informe justifica el descarte. | 983 040 consultas por fórmula, 247 808 con tope n = 100 y caché, y con n₀ = 2 casi todo daría 0 %. |
| **D5** | Cota del exacto: `aciertos + instancias restantes`. Si no alcanza al mejor, se abandona la configuración. | Vale con cualquier oráculo. El peor caso sigue siendo O(\|C\|·n). |
| **D6** | Las cotas por estructura de reglas solo se usan en el modelo sintético. Con el modelo real no se poda con supuestos. | Una poda no demostrada deja de ser exacta. |
| **D7** | El modelo sintético mide el exacto con al menos 5 tamaños; el real da los resultados de precisión. | El exacto completo real serían 3 276 800 generaciones. |
| **D8** | Con el modelo real, el exacto corre en un subcatálogo: 3 mejores opciones por ranura (243 configuraciones) o 2 (32) según la velocidad medida. Se reporta "óptimo del subcatálogo". | Nunca se afirma óptimo global. |
| **D9** | Reducción desde 3-SAT, versión de decisión, con L y k_i como parte de la entrada; el proyecto es el caso L = 5. | Lo indica la guía para ADAG1. Con L fijo, \|C\| es constante. |
| **D10** | Dos barridos: n ∈ {10, 25, 50, 75, 100} con \|C\| fijo, y \|C\| = 2^L con n fijo. | T depende de ambas variables. |
| **D11** | B se fija y se cuenta aquí: generaciones nuevas por (config, instancia, semilla). | El oráculo no limita consultas. |
| **D12** | `validar` con n = 87 se usa una sola vez, sobre la configuración ya elegida. | Si se elige con validación, deja de ser prueba. |
| **D13** | La guía de la primera entrega manda sobre el enunciado en esa entrega y en la reducción. El informe registra la discrepancia con Cobertura Máxima. | Es más reciente y específica de ADAG1. |
| **D14** | Se prepara la primera entrega consolidada: informe, repositorio, manual técnico y los tres archivos de ADAG1. | La guía aclara que es una propuesta por confirmar; cumplirla completa es lo más seguro. |
| **D15** | La NP-dureza cubre solo la parte 1, configuración óptima con oráculo exacto. La parte 2, consultas ruidosas o limitadas, se analiza por complejidad de muestreo. | La guía prohíbe trasladar la demostración sin justificarla. |
| **D16** | Rutas: `entrega.json` en la raíz, `notebooks/busqueda.ipynb`, `notebooks/evaluacion.ipynb` y `docs/manual_tecnico.md`. La configuración debe ser la misma en los tres primeros. | La guía exige coherencia entre ellos. |
| **D17** | Búsqueda real: `B = 14 400` generaciones, con dos arranques de hasta 2 pasadas cada uno. Un tercer arranque solo si sobra GPU antes del congelamiento. | Medido: 1,99 s por generación en T4, unas 4 h por arranque. El subcatálogo no entra en esta entrega. |
| **D18** | Tope de 3 pasadas por arranque (`MAX_PASADAS = 3`) en los dos arranques. Aprobada el 2026-11-05, después de ejecutarlos. | El arranque 0 usó una tercera pasada como verificación y quedó dentro de B; D17 decía hasta 2. No cambió ninguna corrida. |
| **D19** | Carpetas de entrega, según el monitor (2026-11-28): `primera-entrega/coordenadas/entrega.json` (el de la primera entrega, sin cambiar su contenido) y `segunda-entrega/<algoritmo>/entrega.json`. `notebooks/evaluacion.ipynb` encuentra y evalúa todas las de `segunda-entrega/`, sin editar celdas. Reemplaza la ruta de `entrega.json` fijada en D16. | Lo pidió el monitor: una carpeta por entrega y un `entrega.json` por algoritmo. |
| **D20** | `segunda-entrega/` lleva cuatro algoritmos: `backtracking`, `coordenadas`, `reparto_uniforme` y `ucb1`. | Cada uno elige su configuración; juntar uniforme y UCB1 escondería la comparación que exige el enunciado (Algoritmo 4). |
| **D21** | Cada configuración congelada se valida con `validar` una sola vez, después de congelarla, y la validación nunca se usa para elegir entre algoritmos. Si una configuración ya se validó, se reutiliza ese resultado. | Extiende D12 a varias entregas sin desgastar la validación. |
| **D22** | Las 263 instancias "descartadas" de `datos_visibles.json` no se usan. | El repositorio base las separa a propósito y nadie autorizó usarlas. |
| **D23** | Contador de B persistente y compartido (`OraculoContado(..., ruta_registro=...)`): un archivo en Drive, cobra cada terna antes de consultar y se siembra con lo generado en la primera campaña. Segunda campaña de coordenadas: `B₂ = 14 400` generaciones nuevas, arranques nuevos al azar y sin exclusiones, `MAX_PASADAS = 3`. | Corrige la observación de la primera entrega sobre el contador por arranque, con una ejecución real. Los arranques independientes miden el riesgo de óptimos locales. |
| **D24** | Backtracking con el modelo real sobre el subcatálogo de las 3 mejores opciones por ranura según la mayor precisión observada en la primera campaña (243 configuraciones); si la GPU no alcanza, 2 por ranura (32). Se reporta como "óptimo del subcatálogo". | Concreta D8; el caché hace gratis lo ya evaluado. |
| **D25** | Uniforme frente a UCB1: los brazos son las 117 configuraciones evaluadas en la primera campaña (lista explícita). La comparación con datos reales repite los resultados por instancia ya guardados, sin generaciones nuevas; el barrido de tamaños se hace con el oráculo sintético. | Muchas repeticiones reales a costo cero de GPU, y conecta con la observación sobre la representación de C. |
| **D26** | Reparto: B en {234, 585, 1 170, 2 340, 2 925, 5 850, 11 700} con 100 semillas de orden; gana la mayor precisión observada, luego más muestras, luego orden al azar con semilla. La entrega usa B = 2 340 y semilla 1, fijados antes de ver resultados. Aprobada por Dylber el 2026-12-04. | D25 no fijaba B, semillas ni desempate. 2 340 son 20 muestras por brazo en promedio. |
| **D27** | Se reabre D4: la eliminación sucesiva se implementa (`algoritmos/eliminacion_sucesiva.py`), con n₀ = 1, n = 100 y la mitad redondeada hacia abajo en cada ronda. Aprobada el 2026-12-06. | La guía de la segunda entrega (monitor) la exige como uno de los tres algoritmos de G1. |
| **D28** | Emparejamiento de variantes: eliminación sucesiva + temperatura, coordenadas + recocido simulado, reparto uniforme + UCB1. El backtracking queda como referencia exacta. | Cada algoritmo recibe exactamente una variante; es el emparejamiento que suponen los controles de la guía (841 428 y el contraejemplo de búsqueda local). |
| **D29** | Conteo de la guía: "consultas" son todas las evaluaciones (configuración, instancia) de cada ronda, sin descontar el caché (280 376 y 841 428). Se reportan aparte las generaciones nuevas de D11 (140 288 y 420 864). B limita las generaciones nuevas. | Reproduce exactamente las cifras de control sin mezclarlas con el contador de B. |
| **D30** | Temperatura en el sintético: ruido que se suma por temperatura (0.0: 0; 0.3: 0,1; 0.7: 0,25). Con 0.0 el oráculo no cambia. | El sintético no tenía temperatura; 0.0 determinista, como el modelo real con temperatura 0.0 (D2). |
| **D31** | Recocido simulado (`algoritmos/recocido.py`): mismo vecindario que coordenadas, Δ en aciertos, enfriamiento geométrico t0 = 2 y alfa = 0,99, devuelve la mejor vista. Se compara con coordenadas con el mismo B. El contraejemplo es el de la guía completa (sección 2.3): A = {A₁, A₂}, B = {B₁, B₂}, una instancia exige {a₁, b₁} y q exigen {a₂, b₂}; se corre con q ∈ {2, 3, 5, 10, 20} (2026-12-06; reemplaza la construcción propia anterior). | La guía pide comparar la metaheurística con el algoritmo que la recibe y correr ese contraejemplo para varios q. |
| **D32** | Teorema 2.3.1 de la guía completa (una regla por instancia): pasada voraz desde ninguna opción elegida (`coordenadas.voraz`, en empate la de menor índice), comparada con el backtracking con L de 2 a 6, K = 6, n = 60 y 30 problemas por tamaño (`experimentos/teorema_voraz.py`). Solo con el sintético. Aprobada el 2026-12-06. | La guía lo exige; el voraz evalúa configuraciones parciales, que el modelo real no admite, y el exacto termina en esos tamaños. |

---

## 6. Algoritmos

**Coordenadas (aproximado principal).** Arranca al azar y mejora una ranura a la vez,
con el orden guiado por las familias de `violo`. Una pasada cuesta ≤ 40·100 = 4 000
generaciones; en general T = O(I·L·k_max·n). Se demuestra que la precisión no baja y
que termina en un óptimo local; un contraejemplo muestra que no hay razón de
aproximación general. El riesgo de óptimos locales se mide con varios arranques.

**Backtracking (exacto).** Peor caso O(\|C\|·n), comparado con fuerza bruta y midiendo
nodos y podas. Coincide con D5 a D8.

**Uniforme frente a UCB1.** Los brazos son las configuraciones finalistas; tirar un
brazo es evaluar una instancia aún no vista para esa configuración. Ambos usan el
mismo B. La cota de Auer, Cesa-Bianchi y Fischer (2002) supone muestras independientes;
aquí se muestrea sin reposición, lo que se declara como aproximación.

---

## 7. Estructura del repositorio

```
ADA2026_2/
  AGENTS.md, CLAUDE.md, README.md, pyproject.toml
  oraculo.py, ayudas.py, datos_visibles.json, proyecto_oraculo.ipynb   base, sin cambios
  busqueda_prompt/        paquete propio; `oraculo` ya es un módulo de la base
    contratos.py, sintetico.py, contado.py
    algoritmos/           fuerza_bruta, backtracking, coordenadas, reparto_uniforme, ucb1
    experimentos/         medir.py (las gráficas las dibuja LaTeX con pgfplots)
  primera-entrega/, segunda-entrega/   un entrega.json por algoritmo: <entrega>/<algoritmo>/entrega.json (D19)
  notebooks/              medicion_velocidad.ipynb, busqueda.ipynb, evaluacion.ipynb
  tests/
  resultados/
  informe/
  docs/                   plan.md, manual_tecnico.md, bitacora/
```

`proyecto_oraculo.ipynb` queda como referencia. Los notebooks propios importan `busqueda_prompt`.

Contratos:

```python
Config = dict   # {rol, estrategia, formato, estilo, cierre, temperatura}

class Oraculo(Protocol):
    def evaluar(self, config, instancias, semilla) -> Resultado: ...   # precision, trazas, n
```

`OraculoContado` envuelve al real o al sintético, cuenta generaciones nuevas sin tocar
su interior y lanza `PresupuestoAgotado`.

---

## 8. Estado actual del repositorio

Última actualización: domingo 2026-12-06.
Antes de seguir, ejecuta `git fetch origin`, `git log origin/main --oneline -5` y `git branch -r`:
el otro integrante pudo haber subido trabajo.

**Entrega final:** lunes 2026-12-07. Primera entrega: etiqueta `primera-entrega` (`ea7d479`),
score del test privado 0,139456. Hasta la entrega final, Sebastián integra en `main` sin PR por
la fecha (excepciones registradas en la bitácora); Dylber revisa los commits después.

**GPU:** todo lo que use GPU lo corre Sebastián, con unidades de Colab Pay As You Go de su
cuenta personal, sobre la carpeta de Drive `oraculo_ada` (caché, registros y salidas).

### Hecho y verificado

| Tarea | Evidencia |
|---|---|
| Retroalimentación, observación 1 (catálogo implícito frente a lista explícita) | Secciones 01 y 02 del informe; tabla de la página 3 |
| Retroalimentación, observación 2 (contador persistente y compartido) | `contado.py` con `ruta_registro`, 8 pruebas; segunda campaña: 14 400 de 14 400 en 3 sesiones y 2 cuentas; sección 6.5 con proposición; manual 3.2 |
| Carpetas de entrega (D19) | `primera-entrega/coordenadas/`, `segunda-entrega/{backtracking,coordenadas,reparto_uniforme,ucb1}/`; el notebook de evaluación evalúa todas |
| Exacto con el modelo real (D24) | Subcatálogo de 32: ganadora la congelada, 20 %, 2 200 generaciones, 0 abandonos (`resultados/segunda_campana/resumen_backtracking_k2.json`) |
| Tiempo real frente a n del exacto | `medir.py` (como `timeit`), R² de 0,995 a 0,999; sección 03 con la proposición del límite de la cota D5 |
| Segunda campaña de coordenadas (D23) | Arranque 2: 18 % (paró por el tope de pasadas); arranque 3: 14 % (cortado por B₂); `resultados/segunda_campana/` |
| Matriz por instancia (D25) | `matriz_por_instancia.csv`: 117 × 100, coincide con los historiales |
| Validación D21 de las cuatro entregas | `resultados/validacion/validaciones.json`: estilo 3 (backtracking y coordenadas) 18,4 %, 16 de 87; estilo 5 (uniforme y UCB1) 14,9 %, 13 de 87, validada el 2026-12-05; sección 6.6 |
| Uniforme y UCB1 (B7), barrido de coordenadas (B6), manual (B13) | Integrados por Dylber (PR #20 a #22) y revisados por Sebastián el 2026-12-05; secciones 04 y 05 |
| Línea cortada del registro de B | `escribir_registro` cierra la línea antes de agregar; prueba que lo reproduce; registro real intacto |
| Notebook de evaluación desde un clon limpio | 2026-12-05, Colab: 4 entregas, sin errores; coincide con `matriz_por_instancia.csv` en 10 instancias de búsqueda |
| Conclusiones del informe | `informe/secciones/09_conclusiones.tex` (sección 9 del PDF; informe de 42 páginas el 2026-12-06) |
| Informe y manual cerrados tras la lectura completa | `informe/informe_entrega_final.pdf` (42 páginas, regenerado el 2026-12-06), `docs/manual_tecnico.pdf`; T(n) deducido en 3.4 |
| Notebook de uniforme y UCB1 ejecutado | `notebooks/busqueda_reparto.ipynb` |
| Diapositivas de la sustentación | `informe/sustentacion.pdf` |
| Evidencia ejecutada de la segunda campaña | `resultados/segunda_campana/busqueda_segunda_entrega_evidencia.ipynb` (2026-12-05): todo coincide con el repositorio, 0 generaciones nuevas; prueba en `tests/test_notebooks.py` |
| Guía de la segunda entrega (G1): eliminación sucesiva con temperatura, recocido y casos de control (D27 a D31) | `resultados/controles/` (280 376, 841 428, contraejemplo 1 frente a q con q ∈ {2, 3, 5, 10, 20}, UCB1 coincide); `resultados/eliminacion/`, `resultados/recocido/`; informe: subsección del recocido, sección de la eliminación sucesiva y tabla de requisitos; README «Casos de control» |
| Guía completa de la segunda entrega: contraejemplo oficial con varios q, teorema 2.3.1 (voraz), factibilidad y tablas 2.1 y 2.2, proposición 2.4.1 y cotas frente a lo observado (D32) | `resultados/voraz/`, `resultados/reparto/cotas.csv`; informe 4.5, 5 y 6 |
| Copia ejecutada del notebook de evaluación | `resultados/evaluacion/evaluacion_ejecutado_2026-12-06.ipynb` (clon de `main`, sin editar celdas, 100 instancias de búsqueda): 16 % y 17 %; prueba en `tests/test_notebooks.py`; informe, subsección de reproducibilidad |
| Pruebas | 310 pasan con `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider` (en la máquina de Sebastián `uv run` falla) |

### Pendiente

| Tarea | Responsable | Fecha |
|---|---|---|
| Regenerar `informe/informe_entrega_final.pdf` y `docs/manual_tecnico.pdf` si cambia algo | Sebastián | domingo 6 |
| Revisar el informe y los commits del 5 y el 6 de diciembre (eliminación sucesiva, recocido, controles) | Dylber | domingo 6 |
| `git push` y etiqueta `entrega-final` | Sebastián (manual) | domingo 6 |
| Sustentación: reducción y T(n) sin notas, simulacro cronometrado | Los dos | domingo 6 |

### Riesgos abiertos

- Datos privados con familias fuera de IFEvalG: `oraculo.py` lanzaría `KeyError`. No se ha podido confirmar.
- `notebooks/evaluacion.ipynb` clona `main`: cualquier cambio posterior a la etiqueta `entrega-final` lo vería la docente.
- Colab gratuito y Pay As You Go cortan sesiones inactivas: pestaña visible y equipo sin suspenderse.
- Reproducibilidad entre sesiones: con generación nueva (2026-12-06) estilo 3 dio 16 de 100 frente a 20 en la campaña; estilo 5, 17 frente a 17. Causa probable: versiones de las bibliotecas sin fijar en la celda 1 (inferencia). Documentado en el informe; las entregas no se cambian (D21).

## 9. Mantenimiento de esta guía

- Actualiza la sección 8 al cerrar cada sesión: es el punto de partida de la siguiente.
- Una decisión nueva entra en la sección 5 con ID estable y en la bitácora.
