"""Recocido simulado frente a búsqueda por coordenadas (variante metaheurística, D31). Sin GPU.

Uso: `uv run python -m busqueda_prompt.experimentos.comparar_recocido`

Escribe en `resultados/recocido/`:
- `contraejemplo.csv`: el contraejemplo de la guía (sección 2.3) desde (A1, B1), para q en
  VALORES_Q. Coordenadas se queda en 1 acierto; el recocido, con 100 semillas, cuántas veces
  llega al óptimo (q aciertos).
- `comparacion.csv`: problemas sintéticos del tamaño del proyecto (5 ranuras de 8, n = 100)
  de dos familias, 30 de cada una: `plantado` (una solución de precisión 1 por construcción,
  fácil) y `dificil` (más reglas por instancia y más conflictos, con el óptimo calculado por
  fuerza bruta sobre las 32 768). Coordenadas hace un arranque con P = 3; el recocido recibe
  como presupuesto B las generaciones que gastó coordenadas en ese mismo problema. Se
  comparan la precisión alcanzada y si llegan al óptimo.
- `barrido_n.csv`: generaciones y tiempo del recocido con ITERACIONES fijas, n en
  {10, 25, 50, 75, 100}, para contrastar con T(n) = O(I·n).
"""

import os

from busqueda_prompt.algoritmos import coordenadas, recocido
from busqueda_prompt.contratos import configuraciones
from busqueda_prompt.experimentos.medir import (PARAMETROS, SEMILLAS, TAMANOS_N, _ajuste_lineal,
                                                _cronometrar, _escribir)
from busqueda_prompt.sintetico import OraculoSintetico, generar, generar_con_solucion

SALIDA = os.path.join("resultados", "recocido")
OPCIONES = (8,) * 5
MAX_PASADAS = 3
T0, ALFA = 2.0, 0.99
ITERACIONES = 300  # barrido de tiempo
PROBLEMAS = range(1, 31)
DIFICIL = {"reglas": 20, "reglas_por_instancia": 4, "densidad": 0.15, "conflictos": 10}
SEMILLAS_CONTRAEJEMPLO = range(100)
ITERACIONES_CONTRAEJEMPLO = 50
VALORES_Q = (2, 3, 5, 10, 20)


def contraejemplo(q=2):
    """Contraejemplo de la guía de la segunda entrega (sección 2.3), en el modelo de reglas.

    Dos categorías: A con opciones A1 y A2, y B con opciones B1 y B2; cada opción satisface
    una regla propia (a1, a2, b1, b2). Una instancia exige {a1, b1} y otras q exigen {a2, b2}.
    Desde (A1, B1) la búsqueda local se queda en 1 y el óptimo (A2, B2) vale q.
    En el código la opción A1 es el índice 0 y A2 el índice 1 (igual en B).
    Devuelve (ranuras, opciones, oráculo, instancias, inicio).
    """
    if q < 2:
        raise ValueError("q debe ser al menos 2 para que (A1, B1) no sea el óptimo")
    reglas = {("A", 0): frozenset({"a1"}), ("A", 1): frozenset({"a2"}),
              ("B", 0): frozenset({"b1"}), ("B", 1): frozenset({"b2"})}
    instancias = ([{"id": 0, "reglas": frozenset({"a1", "b1"})}]
                  + [{"id": i, "reglas": frozenset({"a2", "b2"})} for i in range(1, q + 1)])
    return ("A", "B"), (2, 2), OraculoSintetico(reglas), instancias, {"A": 0, "B": 0}


def correr_contraejemplo(semilla_busqueda=1, historial_co=None, historial_re=None, q=2):
    """Corre coordenadas y el recocido desde (A1, B1). Devuelve (co, re, aciertos_co, aciertos_re)."""
    ranuras, opciones, oraculo, instancias, inicio = contraejemplo(q)
    co = coordenadas.resolver(oraculo, ranuras, opciones, instancias, inicio=inicio,
                              max_pasadas=MAX_PASADAS, historial=historial_co)
    re = recocido.resolver(oraculo, ranuras, opciones, instancias, inicio=inicio,
                           iteraciones=ITERACIONES_CONTRAEJEMPLO, t0=T0, alfa=ALFA,
                           semilla_busqueda=semilla_busqueda, historial=historial_re)
    n = len(instancias)
    return co, re, round(co.precision * n), round(re.precision * n)


def _problema(familia, s):
    if familia == "plantado":
        ranuras, oraculo, instancias, _ = generar_con_solucion(OPCIONES, n=100, semilla=s,
                                                               **PARAMETROS)
        return ranuras, oraculo, instancias, 1.0
    ranuras, oraculo, instancias = generar(OPCIONES, n=100, semilla=s, **DIFICIL)
    optimo = max(oraculo.evaluar(c, instancias).precision
                 for c in configuraciones(ranuras, OPCIONES))
    return ranuras, oraculo, instancias, optimo


def comparar(familias=("plantado", "dificil"), problemas=PROBLEMAS):
    filas = []
    for familia, s in ((f, s) for f in familias for s in problemas):
        ranuras, oraculo, instancias, optimo = _problema(familia, s)
        co = coordenadas.resolver(oraculo, ranuras, OPCIONES, instancias,
                                  max_pasadas=MAX_PASADAS, semilla_busqueda=s)
        re = recocido.resolver(oraculo, ranuras, OPCIONES, instancias, presupuesto=co.consultas,
                               iteraciones=50 * co.consultas // len(instancias), t0=T0, alfa=ALFA,
                               semilla_busqueda=s)
        filas.append({"familia": familia, "problema": s, "optimo": optimo, "B": co.consultas,
                      "precision_coordenadas": co.precision, "precision_recocido": re.precision,
                      "generaciones_recocido": re.consultas,
                      "iteraciones_recocido": re.estadisticas["iteraciones"],
                      "peores_aceptadas": re.estadisticas["peores_aceptadas"]})
    return filas


def _punto(n):
    fila = {"n": n, "iteraciones": ITERACIONES, "generaciones": 0.0, "cota": n * (ITERACIONES + 1),
            "segundos": 0.0}
    for semilla in SEMILLAS:
        ranuras, oraculo, instancias = generar(OPCIONES, n=n, semilla=semilla, **PARAMETROS)
        r, seg = _cronometrar(lambda: recocido.resolver(
            oraculo, ranuras, OPCIONES, instancias, iteraciones=ITERACIONES, t0=T0, alfa=ALFA,
            semilla_busqueda=semilla))
        fila["generaciones"] += r.consultas / len(SEMILLAS)
        fila["segundos"] += seg / len(SEMILLAS)
    fila["segundos"] = round(fila["segundos"], 6)
    return fila


def main():
    os.makedirs(SALIDA, exist_ok=True)
    filas_q = []
    for q in VALORES_Q:
        co, _, a_co, a_re = correr_contraejemplo(q=q)
        llegan = sum(correr_contraejemplo(s, q=q)[3] == q for s in SEMILLAS_CONTRAEJEMPLO)
        filas_q.append({"q": q, "inicio": "(A1, B1)", "aciertos_coordenadas": a_co,
                        "generaciones_coordenadas": co.consultas,
                        "aciertos_recocido_semilla_1": a_re, "optimo": q,
                        "iteraciones": ITERACIONES_CONTRAEJEMPLO,
                        "semillas": len(SEMILLAS_CONTRAEJEMPLO),
                        "semillas_que_llegan_al_optimo": llegan})
        print(f"contraejemplo q={q}: coordenadas {a_co}, recocido (semilla 1) {a_re}, "
              f"llegan al óptimo {llegan} de {len(SEMILLAS_CONTRAEJEMPLO)}")
    _escribir(os.path.join(SALIDA, "contraejemplo.csv"), filas_q)

    filas = comparar()
    _escribir(os.path.join(SALIDA, "comparacion.csv"), filas)
    for familia in ("plantado", "dificil"):
        fs = [f for f in filas if f["familia"] == familia]
        P = len(fs)
        gana = sum(f["precision_recocido"] > f["precision_coordenadas"] for f in fs)
        pierde = sum(f["precision_recocido"] < f["precision_coordenadas"] for f in fs)
        print(f"{familia}, mismo B, {P} problemas: precisión media coordenadas "
              f"{sum(f['precision_coordenadas'] for f in fs) / P:.3f}, recocido "
              f"{sum(f['precision_recocido'] for f in fs) / P:.3f}; llegan al óptimo "
              f"{sum(f['precision_coordenadas'] == f['optimo'] for f in fs)} y "
              f"{sum(f['precision_recocido'] == f['optimo'] for f in fs)}; el recocido gana "
              f"{gana}, empata {P - gana - pierde} y pierde {pierde}")

    barrido = [_punto(n) for n in TAMANOS_N]
    _escribir(os.path.join(SALIDA, "barrido_n.csv"), barrido)
    ajuste = _ajuste_lineal([f["n"] for f in barrido], [f["segundos"] for f in barrido])
    for f in barrido:
        print(f)
    print("tiempo = a·n + b:", ajuste)


if __name__ == "__main__":
    main()
