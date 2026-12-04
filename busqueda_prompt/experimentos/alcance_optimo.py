"""Cuántas veces coordenadas alcanza el óptimo conocido, con el oráculo sintético.

Uso: `uv run python -m busqueda_prompt.experimentos.alcance_optimo`

Cada problema trae una solución plantada (`generar_con_solucion`), así que el óptimo es 1,0
y se conoce sin recorrer el espacio. Para cada número de arranques se cuenta en cuántos
problemas la búsqueda por coordenadas llega a 1,0. Escribe `resultados/coordenadas/alcance_optimo.csv`.

Las semillas cuya solución plantada cubre menos reglas de las que exige una instancia no
generan problema y se omiten; la columna `omitidas` las cuenta. Es un resultado con el modelo
sintético: no dice nada sobre la precisión que se logre con el modelo real.
"""

import csv
import os

from busqueda_prompt.algoritmos import coordenadas
from busqueda_prompt.sintetico import generar_con_solucion

SEMILLAS = range(100)
ARRANQUES = (1, 3, 5)
MAX_PASADAS = 3
N_INSTANCIAS = 30
CASOS = (
    ("pequeno", (4, 3, 3), {"reglas": 6, "reglas_por_instancia": 2, "densidad": 0.3, "conflictos": 2}),
    ("proyecto", (8, 8, 8, 8, 8), {"reglas": 12, "reglas_por_instancia": 3, "densidad": 0.2, "conflictos": 3}),
)
COLUMNAS = ("caso", "arranques", "problemas", "omitidas", "alcanzan_optimo", "precision_media")
SALIDA = os.path.join("resultados", "coordenadas")


def medir(opciones, parametros, arranques):
    """Devuelve (problemas, omitidas, alcanzan el óptimo, precisión media) para un caso."""
    problemas = omitidas = alcanzan = 0
    suma = 0.0
    for semilla in SEMILLAS:
        try:
            ranuras, oraculo, instancias, _ = generar_con_solucion(
                opciones, N_INSTANCIAS, semilla=semilla, **parametros)
        except ValueError:
            omitidas += 1
            continue
        r = coordenadas.resolver(oraculo, ranuras, opciones, instancias,
                                 arranques=arranques, max_pasadas=MAX_PASADAS)
        problemas += 1
        alcanzan += r.precision == 1.0
        suma += r.precision
    return problemas, omitidas, alcanzan, suma / problemas


def main():
    os.makedirs(SALIDA, exist_ok=True)
    ruta = os.path.join(SALIDA, "alcance_optimo.csv")
    with open(ruta, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(COLUMNAS)
        for nombre, opciones, parametros in CASOS:
            for arranques in ARRANQUES:
                problemas, omitidas, alcanzan, media = medir(opciones, parametros, arranques)
                escritor.writerow((nombre, arranques, problemas, omitidas, alcanzan, f"{media:.3f}"))
                print(f"{nombre:>8} arranques={arranques}: óptimo en {alcanzan}/{problemas} "
                      f"(omitidas {omitidas}), precisión media {media:.3f}")
    print("escrito", ruta)


if __name__ == "__main__":
    main()
