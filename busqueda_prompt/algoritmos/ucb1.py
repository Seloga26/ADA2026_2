"""UCB1 (Auer, Cesa-Bianchi y Fischer, 2002) sobre K brazos con presupuesto B (D25).

Primero tira una vez cada brazo. Después, con t tiradas hechas, elige el brazo con mayor

    media_j + sqrt(2·ln t / m_j)

entre los que aún tienen instancias sin ver, donde m_j son las muestras del brazo j. Los
empates los decide un orden al azar fijado por `semilla_orden`. La ganadora se elige igual
que en `reparto_uniforme`.

La cota de Auer et al. supone recompensas independientes; aquí cada brazo se muestrea sin
reposición sobre n instancias, así que se usa como aproximación.
"""

import math

from busqueda_prompt.algoritmos.reparto_uniforme import Brazos


def resolver(oraculo, configs, instancias, presupuesto, semilla=1, semilla_orden=0,
             ruta_registro=None):
    brazos = Brazos(oraculo, configs, instancias, presupuesto, semilla, semilla_orden,
                    ruta_registro)
    iniciales = min(len(brazos.configs), brazos.tiradas)
    for j in brazos.orden[:iniciales]:
        brazos.tirar(j)
    for t in range(iniciales, brazos.tiradas):
        bono = 2.0 * math.log(t)
        j = max((j for j in brazos.orden if brazos.pendientes[j]),
                key=lambda j: brazos.media(j) + math.sqrt(bono / brazos.muestras[j]))
        brazos.tirar(j)
    return brazos.resultado()
