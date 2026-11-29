"""Backtracking con cota: algoritmo exacto sobre el contrato de `Oraculo`.

Recorre el árbol de configuraciones asignando una ranura por nivel, en el mismo orden
lexicográfico que `contratos.configuraciones`. En cada hoja evalúa la configuración
instancia por instancia y la abandona en cuanto sus aciertos más las instancias que
faltan no pueden superar a la mejor conocida (cota D5). Esa cota vale con cualquier
oráculo, porque una instancia aún no evaluada aporta a lo sumo un acierto.

`cota_parcial` es opcional: dada una asignación parcial, debe devolver una cota
superior de los aciertos de cualquier configuración que la complete. Solo se usa con el
modelo sintético, donde la estructura de reglas es conocida (D6); con el modelo real no
se poda con supuestos.

Devuelve la misma ganadora que `fuerza_bruta`: la primera del recorrido con la mayor
precisión. En el peor caso gasta |C|·n generaciones, igual que la fuerza bruta.
"""

from busqueda_prompt.contado import OraculoContado
from busqueda_prompt.contratos import ResultadoBusqueda


def resolver(oraculo, ranuras, opciones, instancias, semilla=1, presupuesto=None,
             cota_parcial=None, temperatura=0.0, ruta_registro=None, bloque=1):
    """`opciones[i]` es la cantidad de opciones de la ranura i (se recorren 0, 1, ...) o la
    lista de opciones permitidas, en el orden en que se recorren; así se expresa un
    subcatálogo. `bloque` evalúa las instancias de a varias, para aprovechar los lotes del
    modelo real: la cota D5 se revisa antes de cada bloque y sigue siendo válida.
    """
    valores = [list(range(o)) if isinstance(o, int) else list(o) for o in opciones]
    if len(ranuras) != len(valores) or not ranuras or any(not v for v in valores):
        raise ValueError("cada ranura necesita al menos una opción")
    if not instancias:
        raise ValueError("no hay instancias para evaluar")
    if bloque < 1:
        raise ValueError("bloque debe ser al menos 1")

    contado = OraculoContado(oraculo, presupuesto, ruta_registro)
    n = len(instancias)
    L = len(ranuras)
    estado = {"mejor": -1, "ganadora": None}
    est = {"nodos": 0, "hojas": 0, "podas_parciales": 0, "abandonos": 0}

    def evaluar_hoja(config):
        """Aciertos de `config`, o None si la cota D5 la descarta antes de terminar."""
        aciertos = 0
        for k in range(0, n, bloque):
            if aciertos + (n - k) <= estado["mejor"]:
                est["abandonos"] += 1
                return None
            parte = instancias[k:k + bloque]
            resultado = contado.evaluar(config, parte, semilla)
            aciertos += len(parte) - len(resultado.trazas)
        return aciertos

    def explorar(nivel, parcial):
        est["nodos"] += 1
        if nivel == L:
            est["hojas"] += 1
            config = dict(parcial, temperatura=temperatura)
            aciertos = evaluar_hoja(config)
            if aciertos is not None and aciertos > estado["mejor"]:
                estado["mejor"] = aciertos
                estado["ganadora"] = config
            return
        if cota_parcial is not None and nivel > 0 and estado["mejor"] >= 0:
            if cota_parcial(parcial) <= estado["mejor"]:
                est["podas_parciales"] += 1
                return
        ranura = ranuras[nivel]
        for opcion in valores[nivel]:
            parcial[ranura] = opcion
            explorar(nivel + 1, parcial)
            del parcial[ranura]

    explorar(0, {})
    return ResultadoBusqueda(
        estado["ganadora"],
        estado["mejor"] / n,
        contado.consultas,
        dict(contado.asignacion),
        est,
    )
