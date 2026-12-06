"""Consultas y tiempo de la eliminación sucesiva frente a n y a |C|, con el sintético.

Uso: `uv run python -m busqueda_prompt.experimentos.medir_eliminacion`

Escribe en `resultados/eliminacion/`:
- `barrido_n.csv`: |C| = 32 768 (5 ranuras de 8), n en {10, 25, 50, 75, 100}, n0 = 1.
- `barrido_c.csv`: n = 100, 5 ranuras de k opciones con k en {2, 3, 4, 6, 8}
  (|C| = 32, 243, 1 024, 7 776 y 32 768), sin temperatura y con las 3 temperaturas
  (|C| se triplica: hasta 98 304).
- `ajuste.json`: ajuste lineal del tiempo frente a las consultas de la fórmula, y pendientes
  log-log frente a n y a |C|.

Cada punto promedia las semillas de SEMILLAS. Las consultas medidas deben ser iguales a las de
la fórmula (`consultas_teoricas`): la tabla trae las dos. El tiempo se mide como `timeit`
(`medir._cronometrar`), con menos bloques en los puntos grandes para que el barrido termine
en minutos.
"""

import json
import math
import os
import time

from busqueda_prompt.algoritmos import eliminacion_sucesiva as es
from busqueda_prompt.contratos import TEMPERATURAS
from busqueda_prompt.experimentos.medir import (PARAMETROS, TAMANOS_N, _ajuste_lineal, _escribir,
                                                _pendiente)
from busqueda_prompt.sintetico import RUIDO_TEMPERATURA, generar

SALIDA = os.path.join("resultados", "eliminacion")
SEMILLAS = (1, 2, 3)
OPCIONES_FIJAS = (8,) * 5
K_POR_RANURA = (2, 3, 4, 6, 8)
N_FIJO = 100
BLOQUES = 3


def _cronometrar(funcion):
    """Menor tiempo de BLOQUES ejecuciones: cada una dura al menos un segundo en los puntos
    grandes, así que no hace falta repetirla dentro de un bloque como en `medir`."""
    mejor, resultado = math.inf, None
    for _ in range(BLOQUES):
        inicio = time.perf_counter()
        resultado = funcion()
        mejor = min(mejor, time.perf_counter() - inicio)
    return resultado, mejor


def _punto(opciones, n, temperaturas):
    ruido = RUIDO_TEMPERATURA if len(temperaturas) > 1 else None
    fila = {"C": math.prod(opciones) * len(temperaturas), "n": n,
            "temperaturas": len(temperaturas),
            "consultas_formula": es.consultas_teoricas(math.prod(opciones) * len(temperaturas), 1, n),
            "generaciones_formula": es.generaciones_teoricas(math.prod(opciones) * len(temperaturas), 1, n),
            "consultas": 0.0, "generaciones_nuevas": 0.0, "segundos": 0.0}
    for semilla in SEMILLAS:
        ranuras, oraculo, instancias = generar(opciones, n=n, semilla=semilla,
                                               ruido_por_temperatura=ruido, **PARAMETROS)
        configs = es.espacio(ranuras, opciones, temperaturas)
        r, seg = _cronometrar(lambda: es.resolver(oraculo, configs, instancias, n0=1,
                                                  semilla_orden=semilla))
        fila["consultas"] += r.consultas / len(SEMILLAS)
        fila["generaciones_nuevas"] += r.estadisticas["generaciones_nuevas"] / len(SEMILLAS)
        fila["segundos"] += seg / len(SEMILLAS)
    fila["segundos"] = round(fila["segundos"], 6)
    print(fila)
    return fila


def main():
    os.makedirs(SALIDA, exist_ok=True)
    barrido_n = [_punto(OPCIONES_FIJAS, n, (0.0,)) for n in TAMANOS_N]
    barrido_c = [_punto((k,) * 5, N_FIJO, temps)
                 for temps in ((0.0,), TEMPERATURAS) for k in K_POR_RANURA]
    _escribir(os.path.join(SALIDA, "barrido_n.csv"), barrido_n)
    _escribir(os.path.join(SALIDA, "barrido_c.csv"), barrido_c)

    ajuste = {"semillas": list(SEMILLAS), "parametros": PARAMETROS,
              "ruido_por_temperatura": {str(k): v for k, v in RUIDO_TEMPERATURA.items()},
              "consultas_iguales_a_la_formula": all(
                  f["consultas"] == f["consultas_formula"] for f in barrido_n + barrido_c)}
    xs = [f["n"] for f in barrido_n]
    ajuste["frente_a_n"] = {"pendiente_consultas": round(_pendiente(xs, [f["consultas"] for f in barrido_n]), 3),
                            "pendiente_segundos": round(_pendiente(xs, [f["segundos"] for f in barrido_n]), 3)}
    for nombre, t in (("frente_a_C", 1), ("frente_a_C_con_temperatura", 3)):
        filas = [f for f in barrido_c if f["temperaturas"] == t]
        xs = [f["C"] for f in filas]
        ajuste[nombre] = {"pendiente_consultas": round(_pendiente(xs, [f["consultas"] for f in filas]), 3),
                          "pendiente_segundos": round(_pendiente(xs, [f["segundos"] for f in filas]), 3)}
    # Tiempo = a·consultas + b: si T(n) cuenta bien el trabajo, la recta explica casi todo.
    for nombre, filas in (("tiempo_frente_a_consultas_n", barrido_n),
                          ("tiempo_frente_a_consultas_C", [f for f in barrido_c if f["temperaturas"] == 1]),
                          ("tiempo_frente_a_consultas_C_temperatura",
                           [f for f in barrido_c if f["temperaturas"] == 3])):
        r = _ajuste_lineal([f["consultas_formula"] for f in filas], [f["segundos"] for f in filas])
        ajuste[nombre] = {"a": round(r["a"], 10), "b": round(r["b"], 6), "r2": r["r2"]}
    with open(os.path.join(SALIDA, "ajuste.json"), "w", encoding="utf-8") as f:
        json.dump(ajuste, f, indent=1)
        f.write("\n")
    print(json.dumps(ajuste, indent=1))


if __name__ == "__main__":
    main()
