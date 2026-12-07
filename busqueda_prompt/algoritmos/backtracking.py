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
from busqueda_prompt.contratos import TEMPERATURAS, PresupuestoAgotado, ResultadoBusqueda

# ---------------------------------------------------------------------------------------f
# SUSTENTACIÓN INDIVIDUAL (variante «backtracking con temperatura»), rama SustentacionDylber.
# Reglas que el sorteo puede asignar (se elige con `resolver(..., regla=N)`):
#   0  comportamiento entregado, sin cambios (es el de la sustentación grupal);
#   1  sobre la mejor configuración que devolvió el árbol, probar cambiar el índice de UNA
#      ranura, temperatura incluida; si la precisión sube, se acepta;
#   2  en cada categoría se siguen solo las dos opciones de mejor cota;
#   3  los índices de la primera categoría se parten en dos grupos, el backtracking corre en
#      cada grupo y se devuelve el mejor.
# La función que la hoja manda tocar es la que elige la opción de la categoría que el árbol
# está expandiendo: `elegir_opciones` (regla 2). Las reglas 1 y 3 se apoyan en
# `mejorar_una_ranura` y `partir_en_dos_grupos`.
# ---------------------------------------------------------------------------------------
REGLAS = (0, 1, 2, 3) # defino las reglas para despues hacer el condicional


def elegir_opciones(parcial, ranura, valores_nivel, cota_parcial, regla=0):
    """SUSTENTACIÓN: elige las opciones de la categoría que el árbol está expandiendo.

    Regla 0 (y 1 y 3): todas, en el orden en que se recorren (es el comportamiento entregado).
    Regla 2: solo las DOS de mejor cota. La cota de una opción es la que da `cota_parcial` a la
    asignación parcial con esa opción puesta; en empate se conserva el orden de recorrido. Sin
    `cota_parcial` (modelo real, D6) no hay otra cota válida que «todas valen n», así que todas
    empatan y se siguen las dos primeras. Con la regla 2 el árbol ya no es exhaustivo: deja de
    ser exacto y pasa a ser una heurística de ancho 2.
    """
    if regla != 2 or len(valores_nivel) <= 2:
        return list(valores_nivel)  # SUSTENTACIÓN: sin regla 2 (o con 2 opciones o menos) se siguen todas

    def cota(opcion):  # SUSTENTACIÓN: cota de la parcial con esta opción; constante si no hay cota
        return cota_parcial(dict(parcial, **{ranura: opcion})) if cota_parcial is not None else 0

    # SUSTENTACIÓN REGLA 2: se ordenan las opciones por cota (mayor primero) y se siguen solo las dos mejores
    return sorted(valores_nivel, key=lambda o: -cota(o))[:2]  # sorted es estable: empate = orden de recorrido


def partir_en_dos_grupos(indices):
    """SUSTENTACIÓN regla 3: parte los índices de la primera categoría en dos grupos.

    El primero lleva la mitad de arriba (si son impares, uno más) y el segundo el resto. Un
    grupo vacío (una sola opción) se descarta.
    """
    mitad = (len(indices) + 1) // 2
    return [g for g in (list(indices[:mitad]), list(indices[mitad:])) if g]


def mejorar_una_ranura(aciertos_de, config, aciertos, ranuras, valores):
    """SUSTENTACIÓN regla 1: cambia el índice de una sola ranura, temperatura incluida.

    Sobre la configuración que devolvió el árbol prueba, una por una, las demás opciones de cada
    ranura y los demás valores de `TEMPERATURAS`, dejando el resto fijo. Si los aciertos suben
    estrictamente acepta el cambio y vuelve a empezar; termina cuando ningún cambio sube. Termina
    porque los aciertos solo suben y están acotados por n. `aciertos_de(config)` mide una config
    sobre las n instancias. Devuelve (config, aciertos, evaluaciones).
    """
    evaluaciones = 0
    mejoro = True
    while mejoro:
        mejoro = False
        candidatos = [(r, v) for r, valores_r in zip(ranuras, valores) for v in valores_r]
        candidatos += [("temperatura", t) for t in TEMPERATURAS]  # la temperatura es una decisión más
        for ranura, valor in candidatos:
            if config[ranura] == valor:  # esa opción ya es la actual y ya se midió
                continue
            candidata = dict(config, **{ranura: valor})
            a = aciertos_de(candidata)
            evaluaciones += 1
            if a > aciertos:  # mejora estricta: en empate se conserva la actual
                config, aciertos, mejoro = candidata, a, True
    return config, aciertos, evaluaciones


def resolver(oraculo, ranuras, opciones, instancias, semilla=1, presupuesto=None,
             cota_parcial=None, temperatura=0.0, ruta_registro=None, bloque=1, regla=0):
    """`opciones[i]` es la cantidad de opciones de la ranura i (se recorren 0, 1, ...) o la
    lista de opciones permitidas, en el orden en que se recorren; así se expresa un
    subcatálogo. `bloque` evalúa las instancias de a varias, para aprovechar los lotes del
    modelo real: la cota D5 se revisa antes de cada bloque y sigue siendo válida.

    `regla` es la de la sustentación individual (ver `REGLAS`); con 0 el resultado es el de
    siempre. Las reglas 1, 2 y 3 dejan en `estadisticas` lo que hicieron.
    """
    if regla not in REGLAS:  # SUSTENTACIÓN: solo existen las reglas 0 a 3
        raise ValueError(f"regla debe ser una de {REGLAS}")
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
        # SUSTENTACIÓN: la elección de las opciones de este nivel vive en `elegir_opciones`;
        # en el nivel 0 se usa el grupo que toque (regla 3), si no, todas las opciones.
        base = raiz["opciones"] if nivel == 0 else valores[nivel]
        # SUSTENTACIÓN REGLA 2: el árbol ya no recorre todas las opciones de la categoría, sino las que elige esta función
        for opcion in elegir_opciones(parcial, ranura, base, cota_parcial, regla):
            parcial[ranura] = opcion
            explorar(nivel + 1, parcial)
            del parcial[ranura]

    # SUSTENTACIÓN regla 3: el backtracking corre una vez por cada grupo de la primera categoría
    # (cada corrida parte sin mejor conocida) y se conserva el mejor; en empate, el primer grupo,
    # que es el que habría ganado en el recorrido normal. Con las demás reglas hay un solo grupo.
    grupos = partir_en_dos_grupos(valores[0]) if regla == 3 else [valores[0]]
    por_grupo = []
    for grupo in grupos:
        raiz = {"opciones": grupo}
        estado["mejor"], estado["ganadora"] = -1, None
        explorar(0, {})
        por_grupo.append((estado["mejor"], estado["ganadora"]))
    estado["mejor"], estado["ganadora"] = max(por_grupo, key=lambda par: par[0])  # max conserva el primero en empate
    est["regla"] = regla
    if regla == 3:
        est["aciertos_por_grupo"] = [a for a, _ in por_grupo]

    if regla == 1:
        # SUSTENTACIÓN regla 1: sobre la mejor configuración del árbol, cambiar el índice de una
        # sola ranura (temperatura incluida) y aceptar si los aciertos suben. Las evaluaciones
        # extra pasan por el contador, así que cuentan contra B; si B se agota, queda la del árbol.
        def aciertos_de(config):
            return n - len(contado.evaluar(config, instancias, semilla).trazas)

        antes = estado["mejor"]
        try:
            config, despues, evaluaciones = mejorar_una_ranura(
                aciertos_de, estado["ganadora"], antes, ranuras, valores)
            estado["ganadora"], estado["mejor"] = config, despues
            est.update(aciertos_antes=antes, aciertos_despues=despues, evaluaciones_extra=evaluaciones)
        except PresupuestoAgotado:
            est.update(aciertos_antes=antes, aciertos_despues=antes, evaluaciones_extra=0)
    return ResultadoBusqueda(
        estado["ganadora"],
        estado["mejor"] / n,
        contado.consultas,
        dict(contado.asignacion),
        est,
    )
