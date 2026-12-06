"""Recocido simulado: variante metaheurística de la búsqueda por coordenadas (D28, D31).

Usa el mismo vecindario que coordenadas: un vecino cambia una sola ranura. En cada iteración
elige al azar una ranura y otra opción para ella y evalúa la candidata. La acepta si mejora;
si empeora en Δ < 0 aciertos, la acepta con probabilidad e^(Δ/T). Δ se mide en aciertos
(no en precisión) para que la escala de T no dependa de n. La temperatura de recocido T
baja de forma geométrica, T_i = t0·alfa^i. No confundir con la temperatura de generación del
modelo, que sigue fija en la de `temperatura`.

Se detiene al cumplir `iteraciones` o al agotarse el presupuesto B, y devuelve la mejor
configuración vista. Volver a una configuración ya evaluada no cuesta generaciones nuevas
(el caché, D11), así que el costo es a lo sumo n por configuración distinta.
"""

import math
import random

from busqueda_prompt.contado import OraculoContado
from busqueda_prompt.contratos import PresupuestoAgotado, ResultadoBusqueda, clave_config

COLUMNAS = ("iteracion", "ranura", "opcion", "config", "aciertos", "mejor_aciertos",
            "temperatura_recocido", "probabilidad", "consultas", "decision")


def resolver(oraculo, ranuras, opciones, instancias, semilla=1, presupuesto=None,
             iteraciones=1000, t0=2.0, alfa=0.99, temperatura=0.0, semilla_busqueda=0,
             inicio=None, historial=None, mostrar=None, ruta_registro=None):
    """Devuelve un `ResultadoBusqueda` con la mejor configuración vista.

    `historial` (lista) recibe una fila por iteración con las columnas de `COLUMNAS`.
    `inicio` fija el punto de partida ({ranura: opción}); si no, se sortea.
    """
    if len(ranuras) != len(opciones):
        raise ValueError("ranuras y opciones deben tener la misma longitud")
    if iteraciones < 0 or t0 < 0 or not 0 < alfa <= 1:
        raise ValueError("hace falta iteraciones >= 0, t0 >= 0 y 0 < alfa <= 1")
    if all(k < 2 for k in opciones):
        raise ValueError("hace falta al menos una ranura con dos opciones")
    rng = random.Random(semilla_busqueda)
    tam = dict(zip(ranuras, opciones))
    if inicio is None:
        actual = {r: rng.randrange(tam[r]) for r in ranuras}
    else:
        if any(not 0 <= inicio.get(r, -1) < tam[r] for r in ranuras):
            raise ValueError("inicio debe dar una opción válida para cada ranura")
        actual = {r: inicio[r] for r in ranuras}
    actual["temperatura"] = temperatura
    contado = OraculoContado(oraculo, presupuesto, ruta_registro)
    filas = historial if historial is not None else []
    n = len(instancias)

    def aciertos(config):
        return n - len(contado.evaluar(config, instancias, semilla).trazas)

    def anotar(**campos):
        fila = {c: campos.get(c, "") for c in COLUMNAS}
        filas.append(fila)
        if mostrar is not None:
            mostrar(fila)

    a_actual = aciertos(actual)  # si el presupuesto no alcanza ni para esto, se propaga
    mejor = (a_actual, dict(actual))
    anotar(iteracion=0, config=clave_config(actual), aciertos=a_actual, mejor_aciertos=a_actual,
           temperatura_recocido=t0, consultas=contado.consultas, decision="inicio")
    ranuras_movibles = [r for r in ranuras if tam[r] >= 2]
    aceptadas = peores_aceptadas = hechas = 0
    try:
        for i in range(1, iteraciones + 1):
            T = t0 * alfa ** (i - 1)
            ranura = rng.choice(ranuras_movibles)
            opcion = rng.choice([o for o in range(tam[ranura]) if o != actual[ranura]])
            candidata = dict(actual, **{ranura: opcion})
            a = aciertos(candidata)
            hechas = i
            delta = a - a_actual
            if delta > 0:
                probabilidad, acepta = 1.0, True
            else:
                probabilidad = math.exp(delta / T) if T > 0 else (1.0 if delta == 0 else 0.0)
                acepta = rng.random() < probabilidad
            if acepta:
                aceptadas += 1
                peores_aceptadas += delta < 0
                actual, a_actual = candidata, a
                if a > mejor[0]:
                    mejor = (a, dict(actual))
            anotar(iteracion=i, ranura=ranura, opcion=opcion, config=clave_config(candidata),
                   aciertos=a, mejor_aciertos=mejor[0], temperatura_recocido=round(T, 6),
                   probabilidad=round(probabilidad, 6), consultas=contado.consultas,
                   decision="acepta" if acepta else "descarta")
    except PresupuestoAgotado:
        pass
    return ResultadoBusqueda(
        mejor[1], mejor[0] / n, contado.consultas, dict(contado.asignacion),
        {"iteraciones": hechas, "aceptadas": aceptadas, "peores_aceptadas": peores_aceptadas,
         "configuraciones_distintas": len(contado.asignacion)},
    )
