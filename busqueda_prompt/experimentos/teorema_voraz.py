"""Teorema 2.3.1 de la guía de la segunda entrega: una regla por instancia. Sin GPU.

Uso: `uv run python -m busqueda_prompt.experimentos.teorema_voraz`

Si cada instancia exige una sola regla (y no hay conflictos), el número de instancias
resueltas es monótono y submodular, y elegir una opción por ranura es un matroide de
partición; una pasada voraz desde ninguna opción elegida vale al menos la mitad del óptimo
(Fisher, Nemhauser y Wolsey, 1978). Aquí se compara contra el backtracking (exacto) en
tamaños donde el exacto termina: L en {2, 3, 4, 5, 6} ranuras de K = 6 opciones, n = 60
instancias, 30 problemas por tamaño. También se corre la búsqueda por coordenadas desde un
arranque al azar, a la que el teorema no se aplica.

Escribe en `resultados/voraz/`:
- `problemas.csv`: una fila por problema (óptimo, voraz, coordenadas y razones);
- `resumen.csv`: por tamaño, razón mínima y media, problemas en el óptimo y tiempos;
- `ajustado.csv`: el ejemplo en el que el voraz da exactamente la mitad del óptimo.
"""

import os
import time

from busqueda_prompt.algoritmos import backtracking, coordenadas
from busqueda_prompt.experimentos.medir import _escribir
from busqueda_prompt.sintetico import OraculoSintetico, generar

SALIDA = os.path.join("resultados", "voraz")
TAMANOS_L = (2, 3, 4, 5, 6)
K = 6
N = 60
PARAMETROS = {"reglas": 40, "reglas_por_instancia": 1, "densidad": 0.06, "conflictos": 0}
PROBLEMAS = range(30)
MAX_PASADAS = 3


def ejemplo_ajustado():
    """Caso en que el voraz da la mitad del óptimo: la cota 1/2 no se puede mejorar.

    Ranuras A y B con dos opciones; dos instancias, una exige la regla x y la otra la y.
    A0 cubre x y A1 cubre y (empate: el voraz elige A0); B0 cubre x y B1 nada. El voraz
    elige A0 y luego ninguna opción de B suma: 1 instancia. El óptimo (A1, B0) resuelve 2.
    Devuelve (ranuras, opciones, oráculo, instancias).
    """
    reglas = {("A", 0): frozenset({"x"}), ("A", 1): frozenset({"y"}),
              ("B", 0): frozenset({"x"}), ("B", 1): frozenset()}
    instancias = [{"id": 0, "reglas": frozenset({"x"})}, {"id": 1, "reglas": frozenset({"y"})}]
    return ("A", "B"), (2, 2), OraculoSintetico(reglas), instancias


def _problema(L, s):
    opciones = (K,) * L
    ranuras, oraculo, instancias = generar(opciones, n=N, semilla=s, **PARAMETROS)
    t = time.perf_counter()
    exacto = backtracking.resolver(oraculo, ranuras, opciones, instancias)
    t_exacto = time.perf_counter() - t
    t = time.perf_counter()
    vo = coordenadas.voraz(oraculo, ranuras, opciones, instancias)
    t_voraz = time.perf_counter() - t
    co = coordenadas.resolver(oraculo, ranuras, opciones, instancias, max_pasadas=MAX_PASADAS,
                              semilla_busqueda=s)
    optimo = round(exacto.precision * N)
    a_vo, a_co = round(vo.precision * N), round(co.precision * N)
    return {"L": L, "K": K, "n": N, "problema": s, "optimo": optimo, "voraz": a_vo,
            "coordenadas": a_co, "razon_voraz": round(a_vo / optimo, 4) if optimo else 1.0,
            "razon_coordenadas": round(a_co / optimo, 4) if optimo else 1.0,
            "evaluaciones_voraz": vo.estadisticas["evaluaciones"],
            "segundos_exacto": round(t_exacto, 4), "segundos_voraz": round(t_voraz, 6)}


def resumen(filas):
    salida = []
    for L in sorted({f["L"] for f in filas}):
        fs = [f for f in filas if f["L"] == L]
        P = len(fs)
        salida.append({
            "L": L, "K": K, "C": K ** L, "n": N, "problemas": P,
            "razon_min_voraz": min(f["razon_voraz"] for f in fs),
            "razon_media_voraz": round(sum(f["razon_voraz"] for f in fs) / P, 4),
            "voraz_en_optimo": sum(f["voraz"] == f["optimo"] for f in fs),
            "razon_min_coordenadas": min(f["razon_coordenadas"] for f in fs),
            "razon_media_coordenadas": round(sum(f["razon_coordenadas"] for f in fs) / P, 4),
            "coordenadas_en_optimo": sum(f["coordenadas"] == f["optimo"] for f in fs),
            "segundos_exacto": round(sum(f["segundos_exacto"] for f in fs) / P, 4),
            "segundos_voraz": round(sum(f["segundos_voraz"] for f in fs) / P, 6),
            "cumple_cota": all(2 * f["voraz"] >= f["optimo"] for f in fs)})
    return salida


def main():
    os.makedirs(SALIDA, exist_ok=True)
    ranuras, opciones, oraculo, instancias = ejemplo_ajustado()
    vo = coordenadas.voraz(oraculo, ranuras, opciones, instancias)
    ex = backtracking.resolver(oraculo, ranuras, opciones, instancias)
    _escribir(os.path.join(SALIDA, "ajustado.csv"), [{
        "voraz": round(vo.precision * 2), "ganadora_voraz": str(vo.ganadora),
        "optimo": round(ex.precision * 2), "ganadora_exacto": str(ex.ganadora)}])
    print(f"ejemplo ajustado: voraz {round(vo.precision * 2)}, óptimo {round(ex.precision * 2)}")

    filas = []
    for L in TAMANOS_L:
        for s in PROBLEMAS:
            filas.append(_problema(L, s))
        print(f"L={L} listo")
    _escribir(os.path.join(SALIDA, "problemas.csv"), filas)
    res = resumen(filas)
    _escribir(os.path.join(SALIDA, "resumen.csv"), res)
    for r in res:
        print(r)


if __name__ == "__main__":
    main()
