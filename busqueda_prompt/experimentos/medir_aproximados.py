"""Generaciones y tiempo frente a n de coordenadas, uniforme y UCB1, con el sintético.

Uso: `uv run python -m busqueda_prompt.experimentos.medir_aproximados`

5 ranuras de 8 opciones y n en {10, 25, 50, 75, 100}; cada punto promedia 5 semillas.
- Coordenadas: un arranque con P = 3.
- Uniforme y UCB1: K = 117 brazos al azar y B = K·n/5, un quinto de evaluarlo todo, para
  que B crezca con n.
Los tiempos se miden como en `medir.py`. Escribe `resultados/coordenadas/barrido_n.csv` y
`resultados/reparto/barrido_n.csv`.
"""

import os
import random

from busqueda_prompt.algoritmos import coordenadas, reparto_uniforme, ucb1
from busqueda_prompt.contratos import configuraciones
from busqueda_prompt.experimentos.medir import (PARAMETROS, SEMILLAS, TAMANOS_N, _ajuste_lineal,
                                                _cronometrar, _escribir)
from busqueda_prompt.sintetico import generar

OPCIONES = (8,) * 5
K = 117
MAX_PASADAS = 3


def _punto(n):
    co = {"n": n, "generaciones": 0.0, "cota": n * (1 + MAX_PASADAS * sum(OPCIONES)),
          "segundos": 0.0}
    re = {"n": n, "B": K * n // 5, "generaciones_uniforme": 0.0, "generaciones_ucb1": 0.0,
          "segundos_uniforme": 0.0, "segundos_ucb1": 0.0}
    for semilla in SEMILLAS:
        ranuras, oraculo, instancias = generar(OPCIONES, n=n, semilla=semilla, **PARAMETROS)
        r, seg = _cronometrar(lambda: coordenadas.resolver(
            oraculo, ranuras, OPCIONES, instancias, max_pasadas=MAX_PASADAS))
        co["generaciones"] += r.consultas / len(SEMILLAS)
        co["segundos"] += seg / len(SEMILLAS)
        brazos = random.Random(semilla).sample(list(configuraciones(ranuras, OPCIONES)), K)
        for nombre, algoritmo in (("uniforme", reparto_uniforme), ("ucb1", ucb1)):
            r, seg = _cronometrar(lambda: algoritmo.resolver(
                oraculo, brazos, instancias, re["B"], semilla_orden=semilla))
            re[f"generaciones_{nombre}"] += r.consultas / len(SEMILLAS)
            re[f"segundos_{nombre}"] += seg / len(SEMILLAS)
    return co, re


def main():
    puntos = [_punto(n) for n in TAMANOS_N]
    for carpeta, filas in (("coordenadas", [p[0] for p in puntos]),
                           ("reparto", [p[1] for p in puntos])):
        salida = os.path.join("resultados", carpeta)
        os.makedirs(salida, exist_ok=True)
        _escribir(os.path.join(salida, "barrido_n.csv"), filas)
        print(carpeta)
        for fila in filas:
            print("  ", fila)
        for columna in filas[0]:
            if columna.startswith(("segundos", "generaciones")):
                print("  ", columna, _ajuste_lineal(list(TAMANOS_N), [f[columna] for f in filas]))


if __name__ == "__main__":
    main()
