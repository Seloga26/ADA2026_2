"""Eliminación sucesiva (Successive Halving) sobre una lista de configuraciones (D27).

Ronda r: cada una de las m_r supervivientes se evalúa sobre las primeras
k_r = min(n0·2^r, n_max) instancias de un orden al azar fijo (el mismo para todas), y pasan
a la ronda siguiente las floor(m_r / 2) con más aciertos. Termina cuando queda una sola, que
no se vuelve a evaluar: su precisión es la de su última ronda.

Conteo (D29). La guía de la segunda entrega cuenta **consultas**: todas las evaluaciones
(configuración, instancia) de cada ronda, aunque se repitan de una ronda a la siguiente.
Con n0 = 1 y n_max = 100 da 280 376 sobre 32 768 configuraciones y 841 428 sobre 98 304.
Como las instancias de una ronda son un prefijo de las de la siguiente, el caché no cobra
lo ya evaluado: las **generaciones nuevas** de D11 son menos (140 288 sobre 32 768). Las dos
cifras se reportan por separado; el presupuesto B, si se da, limita las generaciones nuevas.

Desempate dentro de una ronda: más aciertos y, si empatan, el primero en un orden al azar
fijado por `semilla_orden`. El desempate no cambia el número de consultas.
"""

import random
import time

from busqueda_prompt.contado import OraculoContado
from busqueda_prompt.contratos import TEMPERATURAS, ResultadoBusqueda, configuraciones


def instancias_por_ronda(m, n0=1, n_max=100):
    """Lista de (supervivientes, instancias) de cada ronda, sin evaluar nada."""
    if m < 2:
        raise ValueError("hacen falta al menos dos configuraciones")
    if n0 < 1 or n_max < n0:
        raise ValueError("debe cumplirse 1 <= n0 <= n_max")
    rondas = []
    r = 0
    while m > 1:
        rondas.append((m, min(n0 * 2 ** r, n_max)))
        m //= 2
        r += 1
    return rondas


def consultas_teoricas(m, n0=1, n_max=100):
    """Consultas de la guía: suma de m_r · k_r sobre las rondas."""
    return sum(m_r * k_r for m_r, k_r in instancias_por_ronda(m, n0, n_max))


def generaciones_teoricas(m, n0=1, n_max=100):
    """Generaciones nuevas con caché: cada ronda solo paga las instancias que agrega."""
    total, anterior = 0, 0
    for m_r, k_r in instancias_por_ronda(m, n0, n_max):
        total += m_r * (k_r - anterior)
        anterior = k_r
    return total


def espacio(ranuras, opciones, temperaturas=(0.0,)):
    """Configuraciones del catálogo para cada temperatura (variante de temperatura, D28).

    Con `temperaturas=TEMPERATURAS` el espacio del proyecto pasa de 32 768 a 98 304.
    """
    return [c for t in temperaturas for c in configuraciones(ranuras, opciones, t)]


def resolver(oraculo, configs, instancias, n0=1, n_max=None, semilla=1, semilla_orden=0,
             presupuesto=None, ruta_registro=None, mostrar=None):
    """Ejecuta la eliminación sucesiva y devuelve un `ResultadoBusqueda`.

    `consultas` es el conteo de la guía; `estadisticas` trae las generaciones nuevas y la
    traza por ronda (supervivientes, instancias, consultas, generaciones nuevas, mejor
    número de aciertos y segundos).
    """
    configs = list(configs)
    n_max = len(instancias) if n_max is None else n_max
    if n_max > len(instancias):
        raise ValueError("n_max no puede superar el número de instancias")
    rondas_previstas = instancias_por_ronda(len(configs), n0, n_max)
    rng = random.Random(semilla_orden)
    orden_instancias = rng.sample(list(instancias), len(instancias))
    desempate = rng.sample(range(len(configs)), len(configs))  # posición de cada config
    contado = OraculoContado(oraculo, None, ruta_registro)
    if presupuesto is not None:
        contado.presupuesto = contado.consultas + presupuesto
    inicio_generaciones = contado.consultas

    vivas = list(range(len(configs)))
    traza = []
    consultas = 0
    aciertos = {}
    for r, (m_r, k_r) in enumerate(rondas_previstas):
        t0 = time.perf_counter()
        antes = contado.consultas
        lote = orden_instancias[:k_r]
        for j in vivas:
            res = contado.evaluar(configs[j], lote, semilla)
            aciertos[j] = k_r - len(res.trazas)
        consultas += m_r * k_r
        vivas.sort(key=lambda j: (-aciertos[j], desempate[j]))
        fila = {"ronda": r, "supervivientes": m_r, "instancias": k_r, "consultas": m_r * k_r,
                "generaciones_nuevas": contado.consultas - antes,
                "mejor_aciertos": aciertos[vivas[0]],
                "segundos": round(time.perf_counter() - t0, 6)}
        traza.append(fila)
        if mostrar is not None:
            mostrar(fila)
        vivas = vivas[: m_r // 2]

    ganadora = vivas[0]
    k_final = rondas_previstas[-1][1]
    return ResultadoBusqueda(
        configs[ganadora], aciertos[ganadora] / k_final, consultas, dict(contado.asignacion),
        {"generaciones_nuevas": contado.consultas - inicio_generaciones,
         "rondas": len(traza), "instancias_ultima_ronda": k_final,
         "indice_ganador": ganadora, "traza": traza},
    )


__all__ = ["TEMPERATURAS", "consultas_teoricas", "espacio", "generaciones_teoricas",
           "instancias_por_ronda", "resolver"]
