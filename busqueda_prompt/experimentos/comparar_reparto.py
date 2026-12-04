"""Uniforme frente a UCB1 repitiendo los aciertos reales ya guardados (D25). Sin GPU.

Uso: `uv run python -m busqueda_prompt.experimentos.comparar_reparto`

Los brazos son las 117 configuraciones de `matriz_por_instancia.csv`. Para cada B y cada
semilla de orden, los dos algoritmos reciben el mismo B. Escribe en `resultados/reparto/`:
- `comparacion_<algoritmo>.csv`: por B, promedios sobre las semillas.
- `entregas.json`: la corrida con B_ENTREGA y SEMILLA_ENTREGA, fijados antes de ver resultados.
y en `segunda-entrega/<algoritmo>/entrega.json` la ganadora de esa corrida.
"""

import csv
import json
import math
import os

from busqueda_prompt.algoritmos import reparto_uniforme, ucb1
from busqueda_prompt.contratos import Resultado, clave_config
from busqueda_prompt.experimentos.segunda_campana import escribir_entrega, leer_matriz

MATRIZ = os.path.join("resultados", "segunda_campana", "matriz_por_instancia.csv")
SALIDA = os.path.join("resultados", "reparto")
ALGORITMOS = {"reparto_uniforme": reparto_uniforme, "ucb1": ucb1}
PRESUPUESTOS = (234, 585, 1170, 2340, 2925, 5850, 11700)
SEMILLAS = range(100)
B_ENTREGA, SEMILLA_ENTREGA, SEMANA = 2340, 1, 11


class OraculoRepetido:
    """Devuelve los aciertos guardados; no genera nada."""

    def __init__(self, matriz):
        self.matriz = matriz

    def evaluar(self, config, instancias, semilla=1) -> Resultado:
        fila = self.matriz[clave_config(config)]
        trazas = [{"id": x["id"], "violo": "guardado", "salida": ""}
                  for x in instancias if not fila[x["id"]]]
        return Resultado(1 - len(trazas) / len(instancias), trazas, len(instancias))


def cargar():
    matriz = leer_matriz(MATRIZ)
    configs = [json.loads(clave) for clave in matriz]
    instancias = [{"id": i} for i in sorted(next(iter(matriz.values())))]
    reales = {clave: sum(f.values()) / len(f) for clave, f in matriz.items()}
    return OraculoRepetido(matriz), configs, instancias, reales


def arrepentimiento(asignacion, reales):
    """Arrepentimiento acumulado: suma de m_j · (mejor precisión − precisión del brazo j)."""
    mejor = max(reales.values())
    return sum(m * (mejor - reales[clave]) for clave, m in asignacion.items())


def cota_auer(t, reales):
    """Teorema 1 de Auer et al.: cota del arrepentimiento esperado de UCB1 tras t tiradas."""
    mejor = max(reales.values())
    brechas = [mejor - p for p in reales.values() if mejor - p > 1e-12]
    return (8 * sum(math.log(t) / d for d in brechas)
            + (1 + math.pi ** 2 / 3) * sum(brechas))


def comparar(oraculo, configs, instancias, reales, presupuestos=PRESUPUESTOS, semillas=SEMILLAS):
    mejor = max(reales.values())
    filas = []
    for B in presupuestos:
        for nombre, algoritmo in ALGORITMOS.items():
            precisiones, optimas, muestras, regret = [], 0, 0, 0.0
            for s in semillas:
                r = algoritmo.resolver(oraculo, configs, instancias, B, semilla_orden=s)
                real = reales[clave_config(r.ganadora)]
                precisiones.append(real)
                optimas += real == mejor
                muestras += r.estadisticas["muestras_ganador"]
                regret += arrepentimiento(r.asignacion, reales)
            R = len(precisiones)
            media = sum(precisiones) / R
            desv = math.sqrt(sum((p - media) ** 2 for p in precisiones) / max(R - 1, 1))
            filas.append({
                "B": B, "algoritmo": nombre, "repeticiones": R,
                "precision_media": round(100 * media, 2),
                "error_estandar": round(100 * desv / math.sqrt(R), 2),
                "fraccion_optimo": round(optimas / R, 3),
                "muestras_ganador": round(muestras / R, 1),
                "arrepentimiento": round(regret / R, 1),
                "cota_auer": round(cota_auer(B, reales)),
            })
    return filas


def _escribir(ruta, filas):
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)


def main():
    os.makedirs(SALIDA, exist_ok=True)
    oraculo, configs, instancias, reales = cargar()
    filas = comparar(oraculo, configs, instancias, reales)
    for nombre in ALGORITMOS:  # una tabla por algoritmo, para las gráficas del informe
        _escribir(os.path.join(SALIDA, f"comparacion_{nombre}.csv"),
                  [x for x in filas if x["algoritmo"] == nombre])

    entregas = {}
    for nombre, algoritmo in ALGORITMOS.items():
        r = algoritmo.resolver(oraculo, configs, instancias, B_ENTREGA,
                               semilla_orden=SEMILLA_ENTREGA)
        escribir_entrega("segunda-entrega", nombre, r.ganadora, SEMANA)
        entregas[nombre] = {
            "B": B_ENTREGA, "semilla_orden": SEMILLA_ENTREGA, "ganadora": r.ganadora,
            "precision_observada": round(r.precision, 4),
            "precision_en_las_100": reales[clave_config(r.ganadora)],
            "consultas": r.consultas, **r.estadisticas, "asignacion": r.asignacion,
        }
    with open(os.path.join(SALIDA, "entregas.json"), "w", encoding="utf-8") as f:
        json.dump(entregas, f, ensure_ascii=False, indent=1)
        f.write("\n")

    for fila in filas:
        print(fila)
    for nombre, e in entregas.items():
        print(nombre, {k: v for k, v in e.items() if k != "asignacion"})


if __name__ == "__main__":
    main()
