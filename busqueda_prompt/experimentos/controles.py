"""Casos de control de la guía de la segunda entrega (G1), con semilla fija. Sin GPU.

Uso: `uv run python -m busqueda_prompt.experimentos.controles <caso>`, o `todos`.

| Caso | Qué reproduce |
|---|---|
| `eliminacion` | Eliminación sucesiva sobre 32 768 configuraciones, n0 = 1, n = 100: 280 376 consultas |
| `eliminacion_temperatura` | La misma con temperaturas 0.0, 0.3 y 0.7 (98 304 configuraciones): 841 428 consultas |
| `recocido_contraejemplo` | Coordenadas parte de (A1, B1) y se queda en 1 acierto; el recocido, con la misma partida y semilla 1, llega al óptimo (2) |
| `ucb1` | UCB1 frente al reparto uniforme con el mismo B, para 7 valores de B y 100 repeticiones; debe dar las tablas de `resultados/reparto/` |

Cada caso escribe en `resultados/controles/`:
- `<caso>.json`: parámetros, semilla, resultado, valor esperado, si coincide y tiempo;
- `<caso>_traza.csv`: la traza (una fila por ronda en la eliminación sucesiva; una por B y
  algoritmo en `ucb1`).

Las consultas no dependen del oráculo: se cuentan igual con el modelo real. Aquí se usa el
oráculo sintético (D7), con temperatura modelada como ruido (D30).
"""

import csv
import json
import os
import sys
import time

from busqueda_prompt.algoritmos import eliminacion_sucesiva
from busqueda_prompt.contratos import TEMPERATURAS
from busqueda_prompt.experimentos.medir import PARAMETROS, _escribir
from busqueda_prompt.sintetico import RUIDO_TEMPERATURA, generar

SALIDA = os.path.join("resultados", "controles")
OPCIONES = (8,) * 5
N = 100
SEMILLA = 1  # semilla del problema sintético, del orden de instancias y del desempate


def _guardar(caso, datos, traza):
    os.makedirs(SALIDA, exist_ok=True)
    with open(os.path.join(SALIDA, f"{caso}.json"), "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=1)
        f.write("\n")
    _escribir(os.path.join(SALIDA, f"{caso}_traza.csv"), traza)


def _eliminacion(caso, temperaturas, esperado):
    ruido = RUIDO_TEMPERATURA if len(temperaturas) > 1 else None
    ranuras, oraculo, instancias = generar(OPCIONES, n=N, semilla=SEMILLA,
                                           ruido_por_temperatura=ruido, **PARAMETROS)
    configs = eliminacion_sucesiva.espacio(ranuras, OPCIONES, temperaturas)
    print(f"{caso}: {len(configs)} configuraciones, n0 = 1, n = {N}, semilla {SEMILLA}")
    print(f"{'ronda':>5} {'vivas':>6} {'inst':>4} {'consultas':>9} {'nuevas':>7} {'mejor':>5}")

    def mostrar(f):
        print(f"{f['ronda']:5d} {f['supervivientes']:6d} {f['instancias']:4d} {f['consultas']:9d} "
              f"{f['generaciones_nuevas']:7d} {f['mejor_aciertos']:5d}")

    t0 = time.perf_counter()
    r = eliminacion_sucesiva.resolver(oraculo, configs, instancias, n0=1, n_max=N,
                                      semilla_orden=SEMILLA, mostrar=mostrar)
    segundos = time.perf_counter() - t0
    datos = {
        "caso": caso, "configuraciones": len(configs), "temperaturas": list(temperaturas),
        "n0": 1, "n": N, "semilla": SEMILLA, "parametros_sintetico": PARAMETROS,
        "ruido_por_temperatura": ruido,
        "consultas": r.consultas, "esperado": esperado, "coincide": r.consultas == esperado,
        "consultas_formula": eliminacion_sucesiva.consultas_teoricas(len(configs), 1, N),
        "generaciones_nuevas": r.estadisticas["generaciones_nuevas"],
        "generaciones_formula": eliminacion_sucesiva.generaciones_teoricas(len(configs), 1, N),
        "rondas": r.estadisticas["rondas"], "ganadora": r.ganadora,
        "precision_ultima_ronda": r.precision, "segundos": round(segundos, 3),
    }
    _guardar(caso, datos, r.estadisticas["traza"])
    return datos


def control_eliminacion():
    return _eliminacion("eliminacion", (0.0,), 280_376)


def control_eliminacion_temperatura():
    return _eliminacion("eliminacion_temperatura", TEMPERATURAS, 841_428)


def control_ucb1():
    from busqueda_prompt.experimentos import comparar_reparto as cr

    oraculo, configs, instancias, reales = cr.cargar()
    print(f"ucb1: {len(configs)} brazos reales, B en {list(cr.PRESUPUESTOS)}, "
          f"{len(cr.SEMILLAS)} repeticiones por B")
    t0 = time.perf_counter()
    filas = cr.comparar(oraculo, configs, instancias, reales)
    segundos = time.perf_counter() - t0
    for f in filas:
        print({k: f[k] for k in ("algoritmo", "B", "precision_media") if k in f})
    por_b = {}
    for f in filas:
        por_b.setdefault(f["B"], {})[f["algoritmo"]] = f["precision_media"]
    # Se compara con las tablas del repositorio que cita el informe (sección 5).
    guardadas = {}
    for nombre in cr.ALGORITMOS:
        with open(os.path.join(cr.SALIDA, f"comparacion_{nombre}.csv"), encoding="utf-8") as f:
            for fila in csv.DictReader(f):
                guardadas.setdefault(int(fila["B"]), {})[nombre] = float(fila["precision_media"])
    datos = {
        "caso": "ucb1", "brazos": len(configs), "presupuestos": list(cr.PRESUPUESTOS),
        "repeticiones": len(cr.SEMILLAS), "semillas_de_orden": [min(cr.SEMILLAS), max(cr.SEMILLAS)],
        "precision_media": {str(b): v for b, v in por_b.items()},
        "coincide": por_b == guardadas and len(cr.SEMILLAS) >= 100,
        "comparado_con": [os.path.join(cr.SALIDA, f"comparacion_{n}.csv") for n in cr.ALGORITMOS],
        "segundos": round(segundos, 3),
    }
    _guardar("ucb1", datos, filas)
    return datos


def control_recocido_contraejemplo():
    from busqueda_prompt.experimentos import comparar_recocido as cr

    print("recocido_contraejemplo: guía, sección 2.3. A = {A1, A2}, B = {B1, B2}; una instancia "
          "exige {a1, b1} y q exigen {a2, b2}; partida (A1, B1); semilla 1")
    resultados, traza = [], []
    t0 = time.perf_counter()
    for q in cr.VALORES_Q:
        historial_co, historial_re = [], []
        co, re, a_co, a_re = cr.correr_contraejemplo(SEMILLA, historial_co, historial_re, q=q)
        print(f"q={q}: coordenadas {a_co} ({co.consultas} generaciones), recocido {a_re} "
              f"(óptimo {q})")
        for f in historial_re:
            if f["decision"] != "descarta":
                print(f"  recocido it {f['iteracion']:3d} {f['config']} aciertos {f['aciertos']} "
                      f"T {f['temperatura_recocido']} p {f['probabilidad']} {f['decision']}")
        resultados.append({"q": q, "aciertos_coordenadas": a_co, "ganadora_coordenadas": co.ganadora,
                           "generaciones_coordenadas": co.consultas, "aciertos_recocido": a_re,
                           "ganadora_recocido": re.ganadora, "generaciones_recocido": re.consultas,
                           "coincide": a_co == 1 and a_re == q})
        traza += ([{"q": q, "algoritmo": "coordenadas", **f} for f in historial_co]
                  + [{"q": q, "algoritmo": "recocido", **f} for f in historial_re])
    segundos = time.perf_counter() - t0
    datos = {
        "caso": "recocido_contraejemplo", "fuente": "guía de la segunda entrega, sección 2.3",
        "inicio": "(A1, B1); en el código, opción 0 = A1 y opción 1 = A2",
        "valores_q": list(cr.VALORES_Q), "semilla": SEMILLA,
        "iteraciones": cr.ITERACIONES_CONTRAEJEMPLO, "t0": cr.T0, "alfa": cr.ALFA,
        "resultados": resultados,
        "esperado": {"coordenadas": 1, "recocido": "q"},
        "coincide": all(r["coincide"] for r in resultados), "segundos": round(segundos, 4),
    }
    columnas = sorted({c for f in traza for c in f},
                      key=lambda c: (c != "q", c != "algoritmo", c))
    _guardar("recocido_contraejemplo", datos, [{c: f.get(c, "") for c in columnas} for f in traza])
    return datos


CASOS = {
    "eliminacion": control_eliminacion,
    "eliminacion_temperatura": control_eliminacion_temperatura,
    "recocido_contraejemplo": control_recocido_contraejemplo,
    "ucb1": control_ucb1,
}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1 or (argv[0] not in CASOS and argv[0] != "todos"):
        print("uso: python -m busqueda_prompt.experimentos.controles "
              f"{{{','.join(CASOS)},todos}}")
        return 2
    casos = list(CASOS) if argv[0] == "todos" else argv
    fallidos = []
    for caso in casos:
        datos = CASOS[caso]()
        estado = "COINCIDE" if datos["coincide"] else "NO COINCIDE"
        extra = f" ({datos['consultas']} de {datos['esperado']})" if "consultas" in datos else ""
        print(f"{caso}: {estado}{extra}, {datos['segundos']} s\n")
        if not datos["coincide"]:
            fallidos.append(caso)
    return 1 if fallidos else 0


if __name__ == "__main__":
    sys.exit(main())
