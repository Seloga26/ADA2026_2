"""Oráculo sintético: mismo contrato que el real, sin modelo ni GPU."""

import hashlib
import random

from busqueda_prompt.contratos import Resultado, clave_config


class OraculoSintetico:
    """Una instancia se cumple si la config cubre todas sus reglas.

    `reglas_por_opcion` mapea (ranura, opción) a las reglas que satisface.
    `conflictos` lista (opción_a, opción_b, reglas): si la config elige ambas
    opciones, esas reglas dejan de contar. Con `ruido`, el resultado se invierte
    con esa probabilidad, de forma determinista por (semilla, config, instancia).

    `ruido_por_temperatura` modela la variante de temperatura (D30): mapea cada temperatura
    a un ruido que se suma a `ruido` cuando la config la elige. Sin él, o con temperatura
    0.0 y valor 0, el oráculo se comporta igual que antes.
    """

    def __init__(self, reglas_por_opcion, conflictos=(), ruido=0.0, semilla_ruido=0,
                 ruido_por_temperatura=None):
        if not 0.0 <= ruido <= 1.0:
            raise ValueError("el ruido debe estar entre 0 y 1")
        self.ruido_por_temperatura = dict(ruido_por_temperatura or {})
        if any(not 0.0 <= v <= 1.0 for v in self.ruido_por_temperatura.values()):
            raise ValueError("el ruido de cada temperatura debe estar entre 0 y 1")
        self.reglas_por_opcion = reglas_por_opcion
        self.conflictos = tuple(conflictos)
        self.ruido = ruido
        self.semilla_ruido = semilla_ruido

    def _cubiertas(self, config):
        elegidas = {(r, o) for r, o in config.items() if r != "temperatura"}
        cubiertas = set()
        for opcion in elegidas:
            cubiertas |= self.reglas_por_opcion.get(opcion, frozenset())
        for a, b, reglas in self.conflictos:
            if a in elegidas and b in elegidas:
                cubiertas -= reglas
        return cubiertas

    def _invierte(self, config, instancia_id, semilla):
        ruido = min(1.0, self.ruido + self.ruido_por_temperatura.get(config.get("temperatura", 0.0), 0.0))
        if ruido == 0.0:
            return False
        texto = f"{self.semilla_ruido}|{semilla}|{clave_config(config)}|{instancia_id}"
        huella = hashlib.sha256(texto.encode()).digest()
        return int.from_bytes(huella[:8], "big") / 2**64 < ruido

    def evaluar(self, config, instancias, semilla=1) -> Resultado:
        cubiertas = self._cubiertas(config)
        aciertos = 0
        trazas = []
        for x in instancias:
            faltan = sorted(x["reglas"] - cubiertas)
            exito = not faltan
            if self._invierte(config, x["id"], semilla):
                exito = not exito
            if exito:
                aciertos += 1
            else:
                violo = f"regla:{faltan[0]}" if faltan else "ruido"
                trazas.append({"id": x["id"], "violo": violo, "salida": ""})
        return Resultado(aciertos / len(instancias), trazas, len(instancias))


def cota_estructural(oraculo, ranuras, opciones, instancias):
    """Cota por estructura de reglas para el backtracking; solo en el modelo sintético (D6).

    Para una asignación parcial, las reglas alcanzables son las de las opciones elegidas
    más todas las de las ranuras libres. Una instancia que exige una regla fuera de ese
    conjunto no la cumple ninguna configuración que complete la parcial, y los conflictos
    solo quitan reglas, así que contar las demás da una cota superior de los aciertos.
    Con ruido la cota dejaría de valer, por eso se rechaza.
    """
    if oraculo.ruido > 0.0:
        raise ValueError("la cota estructural no vale con ruido")
    libres_por_nivel = []
    for nivel in range(len(ranuras) + 1):
        alcanzables = set()
        for r, k in zip(ranuras[nivel:], opciones[nivel:]):
            for o in range(k):
                alcanzables |= oraculo.reglas_por_opcion.get((r, o), frozenset())
        libres_por_nivel.append(frozenset(alcanzables))

    def cota(parcial):
        alcanzables = set(libres_por_nivel[len(parcial)])
        for opcion in parcial.items():
            alcanzables |= oraculo.reglas_por_opcion.get(opcion, frozenset())
        return sum(1 for x in instancias if x["reglas"] <= alcanzables)

    return cota


# Ruido de la variante de temperatura en el sintético (D30): 0.0 es determinista, como en
# el modelo real con temperatura 0.0; 0.3 y 0.7 invierten cada vez más respuestas.
RUIDO_TEMPERATURA = {0.0: 0.0, 0.3: 0.1, 0.7: 0.25}


def generar(opciones, n, reglas, semilla, reglas_por_instancia=2, densidad=0.3,
            conflictos=0, ruido=0.0, ruido_por_temperatura=None):
    """Crea (ranuras, oráculo, instancias) reproducibles para una semilla."""
    if n <= 0 or reglas <= 0 or not opciones or min(opciones) <= 0:
        raise ValueError("opciones, n y reglas deben ser positivos")
    rng = random.Random(semilla)
    ranuras = tuple(f"r{i}" for i in range(len(opciones)))
    universo = range(reglas)
    reglas_por_opcion = {
        (r, o): frozenset(x for x in universo if rng.random() < densidad)
        for r, k in zip(ranuras, opciones)
        for o in range(k)
    }
    lista_conflictos = []
    if len(ranuras) >= 2:
        for _ in range(conflictos):
            r_a, r_b = rng.sample(ranuras, 2)
            a = (r_a, rng.randrange(opciones[ranuras.index(r_a)]))
            b = (r_b, rng.randrange(opciones[ranuras.index(r_b)]))
            lista_conflictos.append((a, b, frozenset(rng.sample(universo, 1))))
    tamano = min(reglas_por_instancia, reglas)
    instancias = [
        {"id": i, "reglas": frozenset(rng.sample(universo, tamano))} for i in range(n)
    ]
    oraculo = OraculoSintetico(reglas_por_opcion, lista_conflictos, ruido, semilla,
                               ruido_por_temperatura)
    return ranuras, oraculo, instancias


def generar_con_solucion(opciones, n, reglas, semilla, reglas_por_instancia=2, densidad=0.3,
                         conflictos=0):
    """Como `generar`, pero con una solución plantada: una config que cumple todas las instancias.

    Se elige una config `solucion` al azar y cada instancia exige solo reglas que ella cubre,
    así que su precisión es 1,0 y el óptimo se conoce sin recorrer el espacio. Los conflictos
    que afectarían a la solución (ambas opciones dentro de ella) se descartan, para que siga
    cubriendo todas sus reglas. No admite ruido, que podría invertir un acierto.
    Devuelve (ranuras, oráculo, instancias, solución); la solución es un dict ranura -> opción.
    """
    if n <= 0 or reglas <= 0 or not opciones or min(opciones) <= 0:
        raise ValueError("opciones, n y reglas deben ser positivos")
    rng = random.Random(semilla)
    ranuras = tuple(f"r{i}" for i in range(len(opciones)))
    universo = range(reglas)
    reglas_por_opcion = {
        (r, o): frozenset(x for x in universo if rng.random() < densidad)
        for r, k in zip(ranuras, opciones)
        for o in range(k)
    }
    solucion = {r: rng.randrange(k) for r, k in zip(ranuras, opciones)}
    cubiertas = sorted(frozenset().union(
        *(reglas_por_opcion[(r, o)] for r, o in solucion.items())))
    tamano = min(reglas_por_instancia, reglas)
    if len(cubiertas) < tamano:
        raise ValueError("la solución plantada cubre menos reglas de las que exige una instancia")
    lista_conflictos = []
    if len(ranuras) >= 2:
        intentos = 0
        while len(lista_conflictos) < conflictos and intentos < 100 * max(conflictos, 1):
            intentos += 1
            r_a, r_b = rng.sample(ranuras, 2)
            a = (r_a, rng.randrange(opciones[ranuras.index(r_a)]))
            b = (r_b, rng.randrange(opciones[ranuras.index(r_b)]))
            if solucion[r_a] == a[1] and solucion[r_b] == b[1]:
                continue  # afectaría a la solución plantada
            lista_conflictos.append((a, b, frozenset(rng.sample(universo, 1))))
    instancias = [
        {"id": i, "reglas": frozenset(rng.sample(cubiertas, tamano))} for i in range(n)
    ]
    return ranuras, OraculoSintetico(reglas_por_opcion, lista_conflictos, 0.0, semilla), instancias, solucion


def desde_3sat(clausulas, variables):
    """Construcción de la reducción: cláusulas con literales ±i, de 1 a `variables`.

    Cada variable es una categoría con opciones 0 (falso) y 1 (verdadero). Cada
    cláusula es una instancia que exige su regla. Devuelve (ranuras, oráculo,
    instancias).
    """
    ranuras = tuple(f"x{i}" for i in range(1, variables + 1))
    reglas_por_opcion = {}
    for i, ranura in enumerate(ranuras, start=1):
        for opcion, signo in ((0, -1), (1, 1)):
            reglas_por_opcion[(ranura, opcion)] = frozenset(
                j for j, clausula in enumerate(clausulas) if signo * i in clausula
            )
    instancias = [{"id": j, "reglas": frozenset({j})} for j in range(len(clausulas))]
    return ranuras, OraculoSintetico(reglas_por_opcion), instancias
