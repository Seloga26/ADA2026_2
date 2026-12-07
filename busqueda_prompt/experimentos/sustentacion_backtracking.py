"""SUSTENTACIÓN individual: backtracking con temperatura y las reglas 0 a 3, con los datos que ya tenemos.

Uso (desde la raíz del repositorio, sin GPU):

    uv run python -m busqueda_prompt.experimentos.sustentacion_backtracking
    uv run python -m busqueda_prompt.experimentos.sustentacion_backtracking --regla 1 --temperatura 0.3
    uv run python -m busqueda_prompt.experimentos.sustentacion_backtracking --datos real --regla 3

Opciones:
  --regla        0 (entregada), 1, 2, 3 o `todas` (por defecto).
  --temperatura  0.0, 0.3 o 0.7 (por defecto 0.3 en el sintético, porque con 0.0 el árbol ya da el
                 máximo y la regla 1 no tiene nada que mejorar; 0.0 con datos reales).
  --datos        `sintetico` (por defecto) o `real`.
  --con-cota     usa la cota estructural del sintético (D6); solo con --datos sintetico y
                 temperatura 0.0, porque con ruido la cota deja de valer.

Datos (no se genera nada nuevo):
- `sintetico`: el mismo problema de los controles de la guía: 5 ranuras de 8 opciones (32 768
  configuraciones), las 100 instancias, semilla 1, temperatura como ruido (D30).
- `real`: los aciertos guardados del modelo real sobre las 100 instancias de búsqueda, para el
  subcatálogo de 32 configuraciones (D24, `matriz_subcatalogo_k2.csv`). Solo hay datos con
  temperatura 0.0, así que la regla 1 (que prueba otras temperaturas) no se puede correr.

Cada corrida imprime la configuración elegida y su precisión sobre las 100 instancias, y guarda
la misma salida en `resultados/sustentacion/`.
"""

import argparse
import json
import os
import time

from busqueda_prompt.algoritmos import backtracking
from busqueda_prompt.contratos import TEMPERATURAS, clave_config
from busqueda_prompt.experimentos.comparar_reparto import OraculoRepetido
from busqueda_prompt.experimentos.medir import PARAMETROS
from busqueda_prompt.experimentos.segunda_campana import leer_matriz
from busqueda_prompt.sintetico import RUIDO_TEMPERATURA, cota_estructural, generar

SALIDA = os.path.join("resultados", "sustentacion")
MATRIZ_SUBCATALOGO = os.path.join("resultados", "segunda_campana", "matriz_subcatalogo_k2.csv")
OPCIONES = (8,) * 5
N = 100
SEMILLA = 1  # del problema sintético, igual que en los controles de la guía


def problema_sintetico():
    """SUSTENTACIÓN: el problema de los controles (semilla 1) con la temperatura modelada como ruido."""
    ranuras, oraculo, instancias = generar(OPCIONES, n=N, semilla=SEMILLA,
                                           ruido_por_temperatura=RUIDO_TEMPERATURA, **PARAMETROS)
    return ranuras, OPCIONES, oraculo, instancias


def problema_real():
    """SUSTENTACIÓN: aciertos reales guardados del subcatálogo de 32 configuraciones (2 opciones por ranura)."""
    matriz = leer_matriz(MATRIZ_SUBCATALOGO)
    configs = [json.loads(clave) for clave in matriz]
    ranuras = tuple(c for c in configs[0] if c != "temperatura")
    opciones = tuple(sorted({cfg[r] for cfg in configs}) for r in ranuras)  # las opciones del subcatálogo, en orden
    instancias = [{"id": i} for i in sorted(next(iter(matriz.values())))]
    return ranuras, opciones, OraculoRepetido(matriz), instancias


def correr(regla, temperatura, datos, con_cota, salida):
    """SUSTENTACIÓN: corre el backtracking con la regla dada e imprime la configuración elegida
    y su precisión sobre las 100 instancias (la hoja pide ver exactamente eso)."""
    ranuras, opciones, oraculo, instancias = problema_real() if datos == "real" else problema_sintetico()
    cota = cota_estructural(oraculo, ranuras, opciones, instancias) if con_cota else None
    t0 = time.perf_counter()
    r = backtracking.resolver(oraculo, ranuras, opciones, instancias, temperatura=temperatura,
                              cota_parcial=cota, regla=regla)
    segundos = time.perf_counter() - t0
    precision = oraculo.evaluar(r.ganadora, instancias, 1).precision  # se mide de nuevo sobre las 100
    lineas = [
        f"=== Backtracking, regla {regla}, temperatura {temperatura}, datos {datos}"
        f"{', con cota estructural' if con_cota else ''}",
        f"configuración elegida: {clave_config(r.ganadora)}",
        f"precisión sobre las {len(instancias)} instancias: {precision:.0%} "
        f"({round(precision * len(instancias))} aciertos)",
        f"consultas contadas: {r.consultas:,} | tiempo: {segundos:.1f} s",
        f"estadísticas: {r.estadisticas}",
    ]
    texto = "\n".join(lineas)
    print(texto + "\n")
    if salida:
        os.makedirs(SALIDA, exist_ok=True)
        ruta = os.path.join(SALIDA, f"backtracking_{datos}_regla{regla}_T{temperatura}.txt")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(texto + "\n")
    return r, precision


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--regla", default="todas", choices=("0", "1", "2", "3", "todas"))
    p.add_argument("--temperatura", type=float, default=None, choices=TEMPERATURAS)
    p.add_argument("--datos", default="sintetico", choices=("sintetico", "real"))
    p.add_argument("--con-cota", action="store_true")
    p.add_argument("--no-guardar", action="store_true", help="solo imprime, no escribe en resultados/")
    a = p.parse_args()
    if a.temperatura is None:  # SUSTENTACIÓN: por defecto 0.3 en el sintético y 0.0 con datos reales (solo hay esa)
        a.temperatura = 0.0 if a.datos == "real" else 0.3
    if a.con_cota and (a.datos != "sintetico" or a.temperatura != 0.0):
        p.error("--con-cota solo vale con --datos sintetico y --temperatura 0.0")
    reglas = backtracking.REGLAS if a.regla == "todas" else (int(a.regla),)
    for regla in reglas:
        if a.datos == "real" and regla == 1:
            print("=== regla 1 con datos reales: no se puede correr, no hay aciertos guardados con "
                  "temperatura 0.3 o 0.7 (use --datos sintetico)\n")
            continue
        if a.datos == "real" and a.temperatura != 0.0:
            p.error("con --datos real solo hay temperatura 0.0")
        correr(regla, a.temperatura, a.datos, a.con_cota, not a.no_guardar)


if __name__ == "__main__":
    main()
