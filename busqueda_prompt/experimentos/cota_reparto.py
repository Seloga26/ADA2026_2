"""Cotas del reparto uniforme y de la eliminación sucesiva frente a lo observado. Sin GPU.

Uso: `uv run python -m busqueda_prompt.experimentos.cota_reparto`

Usa los 117 brazos reales (`matriz_por_instancia.csv`): p_c es la precisión de cada uno sobre
las 100 instancias de búsqueda y Delta_c = p* - p_c. Para cada B de la comparación (D26):

- Proposición 2.4.1 de la guía: con m = floor(B / K) muestras por brazo,
  Pr[elegir c] <= exp(-m Delta_c^2), y por la unión Pr[c_hat no óptima] <= suma sobre las c
  no óptimas. La misma suma restringida a Delta_c >= d acota Pr[Delta_{c_hat} >= d].
- Karnin, Koren y Somekh (2013), teorema 4.1, para la eliminación sucesiva con presupuesto
  T = B: Pr[falla] <= 3 log2 K exp(-T / (8 H2 log2 K)), H2 = max_i i / Delta_(i)^2.
- Lo observado con 100 semillas de orden (las de `comparar_reparto`): frecuencia de elegir
  una configuración óptima, frecuencia de quedar a d o más puntos y arrepentimiento simple
  promedio p* - p_{c_hat}.

Escribe `resultados/reparto/cotas.csv` y `resultados/reparto/presupuesto_necesario.csv` (el B
con el que cada cota baja de 0,1).
"""

import math
import os

from busqueda_prompt.algoritmos import reparto_uniforme, ucb1
from busqueda_prompt.contratos import clave_config
from busqueda_prompt.experimentos.comparar_reparto import PRESUPUESTOS, SEMILLAS, _escribir, cargar

SALIDA = os.path.join("resultados", "reparto")
UMBRALES = (0.05, 0.10)
DELTA = 0.1  # probabilidad de error objetivo para el presupuesto necesario
ALGORITMOS = {"uniforme": reparto_uniforme, "ucb1": ucb1}


def brechas(reales):
    mejor = max(reales.values())
    return {c: mejor - p for c, p in reales.items()}


def cota_uniforme(m, dif, umbral=0.0):
    """Proposición 2.4.1: suma de exp(-m Delta_c^2) sobre las c con Delta_c > umbral (o >=)."""
    if umbral == 0.0:
        return sum(math.exp(-m * d * d) for d in dif.values() if d > 1e-12)
    return sum(math.exp(-m * d * d) for d in dif.values() if d >= umbral - 1e-12)


def h2(dif):
    orden = sorted(d for d in dif.values() if d > 1e-12)
    # i cuenta desde 2: el brazo 1 es el óptimo (si hay empates en la cima, H2 es infinito).
    return max((i + 2) / (d * d) for i, d in enumerate(orden))


def cota_karnin(T, dif):
    K = len(dif)
    lg = math.log2(K)
    return 3 * lg * math.exp(-T / (8 * h2(dif) * lg))


def presupuesto_necesario(dif, delta=DELTA):
    K = len(dif)
    m = 1
    while cota_uniforme(m, dif) > delta:
        m += 1
    lg = math.log2(K)
    T = math.ceil(8 * h2(dif) * lg * math.log(3 * lg / delta))
    return {"delta": delta, "K": K, "m_uniforme": m, "B_uniforme": m * K, "B_karnin": T,
            "H2": round(h2(dif), 1), "brecha_minima": round(min(d for d in dif.values() if d > 1e-12), 4)}


def observado(oraculo, configs, instancias, dif, algoritmo, B, semillas=SEMILLAS):
    optimas, regret = 0, 0.0
    lejos = {u: 0 for u in UMBRALES}
    for s in semillas:
        r = algoritmo.resolver(oraculo, configs, instancias, B, semilla_orden=s)
        d = dif[clave_config(r.ganadora)]
        optimas += d <= 1e-12
        regret += d
        for u in UMBRALES:
            lejos[u] += d >= u - 1e-12
    R = len(semillas)
    return optimas / R, regret / R, {u: v / R for u, v in lejos.items()}


def main():
    os.makedirs(SALIDA, exist_ok=True)
    oraculo, configs, instancias, reales = cargar()
    dif = brechas(reales)
    K = len(dif)
    filas = []
    for B in PRESUPUESTOS:
        m = B // K
        fila = {"B": B, "m": m, "cota_uniforme": round(cota_uniforme(m, dif), 3)}
        for u in UMBRALES:
            fila[f"cota_uniforme_{round(100 * u)}"] = round(cota_uniforme(m, dif, u), 3)
        fila["cota_karnin"] = round(cota_karnin(B, dif), 3)
        for nombre, alg in ALGORITMOS.items():
            opt, reg, lejos = observado(oraculo, configs, instancias, dif, alg, B)
            fila[f"optima_{nombre}"] = round(opt, 3)
            fila[f"arrepentimiento_simple_{nombre}"] = round(100 * reg, 2)
            for u in UMBRALES:
                fila[f"lejos_{round(100 * u)}_{nombre}"] = round(lejos[u], 3)
        filas.append(fila)
        print(fila)
    _escribir(os.path.join(SALIDA, "cotas.csv"), filas)
    nec = presupuesto_necesario(dif)
    _escribir(os.path.join(SALIDA, "presupuesto_necesario.csv"), [nec])
    print(nec)


if __name__ == "__main__":
    main()
