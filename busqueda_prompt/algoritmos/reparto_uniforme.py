"""Reparto uniforme del presupuesto B entre K brazos (técnica 4, D25).

Un brazo es una configuración de una lista explícita; tirarlo es evaluarla en una instancia
que aún no tiene, en un orden al azar propio de cada brazo (muestreo sin reposición). El
reparto uniforme va por rondas: una instancia a cada brazo, y vuelve a empezar, hasta
gastar B o agotar las K·n generaciones posibles.

Gana la mayor precisión observada; en empate, el brazo con más muestras, y si persiste, el
que salga primero en un orden al azar fijado por `semilla_orden`.

Aquí están también las piezas que comparte con `ucb1`: así los dos difieren solo en la
regla que elige el siguiente brazo.
"""

import random

from busqueda_prompt.contado import OraculoContado
from busqueda_prompt.contratos import ResultadoBusqueda, clave_config


class Brazos:
    """Estado de los K brazos: instancias pendientes, muestras y aciertos de cada uno."""

    def __init__(self, oraculo, configs, instancias, presupuesto, semilla, semilla_orden,
                 ruta_registro=None):
        if not configs or not instancias:
            raise ValueError("hacen falta al menos un brazo y una instancia")
        if len({clave_config(c) for c in configs}) != len(configs):
            raise ValueError("hay configuraciones repetidas en la lista de brazos")
        if presupuesto < 1:
            raise ValueError("el presupuesto debe ser al menos 1")
        self.configs = list(configs)
        self.semilla = semilla
        rng = random.Random(semilla_orden)
        K = len(self.configs)
        self.orden = rng.sample(range(K), K)  # orden de recorrido y último desempate
        self.pendientes = [rng.sample(list(instancias), len(instancias)) for _ in range(K)]
        self.muestras = [0] * K
        self.aciertos = [0] * K
        self.tiradas = min(presupuesto, K * len(instancias))  # no hay más que generar
        # El contador hace cumplir B, contado a partir de lo ya cobrado en el registro.
        self.contado = OraculoContado(oraculo, None, ruta_registro)
        self.contado.presupuesto = self.contado.consultas + presupuesto

    def tirar(self, j):
        instancia = self.pendientes[j].pop()
        resultado = self.contado.evaluar(self.configs[j], [instancia], self.semilla)
        self.muestras[j] += 1
        self.aciertos[j] += 0 if resultado.trazas else 1

    def media(self, j):
        return self.aciertos[j] / self.muestras[j]

    def resultado(self):
        probados = [j for j in self.orden if self.muestras[j]]
        # max devuelve el primero de los empatados según `orden`.
        ganador = max(probados, key=lambda j: (self.media(j), self.muestras[j]))
        asignacion = {clave_config(c): m for c, m in zip(self.configs, self.muestras) if m}
        return ResultadoBusqueda(
            self.configs[ganador], self.media(ganador), sum(self.muestras), asignacion,
            {"indice_ganador": ganador, "muestras_ganador": self.muestras[ganador],
             "brazos_probados": len(probados)},
        )


def resolver(oraculo, configs, instancias, presupuesto, semilla=1, semilla_orden=0,
             ruta_registro=None):
    brazos = Brazos(oraculo, configs, instancias, presupuesto, semilla, semilla_orden,
                    ruta_registro)
    K = len(brazos.configs)
    # Todos los brazos tienen n instancias, así que la ronda nunca topa con uno agotado.
    for t in range(brazos.tiradas):
        brazos.tirar(brazos.orden[t % K])
    return brazos.resultado()
