import pytest

from busqueda_prompt.algoritmos import eliminacion_sucesiva as es
from busqueda_prompt.contratos import TEMPERATURAS, PresupuestoAgotado, Resultado
from busqueda_prompt.sintetico import RUIDO_TEMPERATURA, OraculoSintetico, generar

OPCIONES = (8,) * 5
PARAMETROS = {"reglas": 12, "reglas_por_instancia": 3, "densidad": 0.2, "conflictos": 3}


class OraculoTabla:
    """Acierta según una tabla {valor de "a": ids que cumple} y anota lo pedido."""

    def __init__(self, tabla):
        self.tabla = tabla
        self.pedidas = []

    def evaluar(self, config, instancias, semilla=1):
        self.pedidas += [(config["a"], x["id"]) for x in instancias]
        trazas = [{"id": x["id"], "violo": "regla", "salida": ""}
                  for x in instancias if x["id"] not in self.tabla[config["a"]]]
        return Resultado(1 - len(trazas) / len(instancias), trazas, len(instancias))


# Controles de la guía de la segunda entrega (G1): n0 = 1 y n = 100.

def test_formula_de_la_guia_32768_y_98304():
    assert es.consultas_teoricas(32_768) == 280_376
    assert es.consultas_teoricas(98_304) == 841_428


def test_generaciones_nuevas_con_cache():
    assert es.generaciones_teoricas(32_768) == 140_288
    assert es.generaciones_teoricas(98_304) == 420_864


def test_rondas_y_tope_de_instancias():
    rondas = es.instancias_por_ronda(32_768)
    assert len(rondas) == 15
    assert rondas[:3] == [(32_768, 1), (16_384, 2), (8_192, 4)]
    # Desde la ronda en que 2^r > 100 (r = 7) el consumo se topa en 100 instancias.
    assert [k for _, k in rondas[6:9]] == [64, 100, 100]
    assert rondas[-1] == (2, 100)


def test_espacio_con_temperatura():
    ranuras = tuple(f"r{i}" for i in range(5))
    assert len(es.espacio(ranuras, OPCIONES)) == 32_768
    espacio = es.espacio(ranuras, OPCIONES, TEMPERATURAS)
    assert len(espacio) == 98_304
    assert {c["temperatura"] for c in espacio} == set(TEMPERATURAS)


def test_ejecucion_real_reproduce_280376():
    ranuras, oraculo, instancias = generar(OPCIONES, n=100, semilla=1, **PARAMETROS)
    r = es.resolver(oraculo, es.espacio(ranuras, OPCIONES), instancias)
    assert r.consultas == 280_376
    assert sum(f["consultas"] for f in r.estadisticas["traza"]) == 280_376
    assert r.estadisticas["generaciones_nuevas"] == 140_288
    assert r.estadisticas["rondas"] == 15


def test_ejecucion_real_con_temperatura_reproduce_841428():
    ranuras, oraculo, instancias = generar(OPCIONES, n=100, semilla=1,
                                           ruido_por_temperatura=RUIDO_TEMPERATURA, **PARAMETROS)
    r = es.resolver(oraculo, es.espacio(ranuras, OPCIONES, TEMPERATURAS), instancias)
    assert r.consultas == 841_428
    assert r.estadisticas["generaciones_nuevas"] == 420_864
    assert r.ganadora["temperatura"] == 0.0


# Comportamiento del algoritmo.

def test_elige_la_mejor_cuando_domina_en_todas_las_instancias():
    n = 16
    tabla = {0: set(), 1: {0, 1}, 2: set(range(n)), 3: set(range(n // 2)), 4: {5}, 5: set(),
             6: {1, 2, 3}, 7: set()}
    oraculo = OraculoTabla(tabla)
    configs = [{"a": j} for j in range(8)]
    instancias = [{"id": i} for i in range(n)]
    r = es.resolver(oraculo, configs, instancias, n0=2)
    assert r.ganadora == {"a": 2} and r.precision == 1.0
    assert r.consultas == es.consultas_teoricas(8, 2, n) == 8 * 2 + 4 * 4 + 2 * 8
    # Con caché, cada ronda solo genera las instancias que agrega.
    assert r.estadisticas["generaciones_nuevas"] == len(set(oraculo.pedidas)) == es.generaciones_teoricas(8, 2, n)


def test_cada_ronda_usa_un_prefijo_del_mismo_orden():
    n = 8
    oraculo = OraculoTabla({j: set() for j in range(4)})
    instancias = [{"id": i} for i in range(n)]
    es.resolver(oraculo, [{"a": j} for j in range(4)], instancias, n0=2)
    primera = [i for a, i in oraculo.pedidas[:2]]
    segunda = {a: [i for b, i in oraculo.pedidas[8:] if b == a] for a, _ in oraculo.pedidas[8:]}
    assert all(ids[:2] == primera for ids in segunda.values())


def test_misma_semilla_mismo_resultado_y_desempate_por_semilla_orden():
    oraculo = OraculoTabla({j: set() for j in range(8)})  # todas empatan
    configs = [{"a": j} for j in range(8)]
    instancias = [{"id": i} for i in range(4)]
    a = es.resolver(oraculo, configs, instancias, semilla_orden=3)
    b = es.resolver(oraculo, configs, instancias, semilla_orden=3)
    assert a.ganadora == b.ganadora
    ganadoras = {es.resolver(oraculo, configs, instancias, semilla_orden=s).ganadora["a"]
                 for s in range(20)}
    assert len(ganadoras) > 1  # el empate lo resuelve el orden al azar, no la posición


def test_respeta_n_max_menor_que_las_instancias():
    oraculo = OraculoTabla({j: set() for j in range(16)})
    instancias = [{"id": i} for i in range(10)]
    r = es.resolver(oraculo, [{"a": j} for j in range(16)], instancias, n_max=3)
    assert max(f["instancias"] for f in r.estadisticas["traza"]) == 3
    assert r.consultas == es.consultas_teoricas(16, 1, 3)


def test_presupuesto_limita_las_generaciones_nuevas():
    oraculo = OraculoTabla({j: set() for j in range(8)})
    instancias = [{"id": i} for i in range(8)]
    configs = [{"a": j} for j in range(8)]
    necesarias = es.generaciones_teoricas(8, 1, 8)
    assert es.resolver(oraculo, configs, instancias, presupuesto=necesarias).consultas > 0
    with pytest.raises(PresupuestoAgotado):
        es.resolver(oraculo, configs, instancias, presupuesto=necesarias - 1)


def test_entradas_invalidas():
    with pytest.raises(ValueError):
        es.instancias_por_ronda(1)
    with pytest.raises(ValueError):
        es.instancias_por_ronda(8, n0=0)
    with pytest.raises(ValueError):
        es.resolver(OraculoTabla({0: set(), 1: set()}), [{"a": 0}, {"a": 1}], [{"id": 0}], n_max=2)


def test_sintetico_con_temperatura_cero_no_cambia():
    reglas = {("r0", 0): frozenset({0}), ("r0", 1): frozenset()}
    instancias = [{"id": i, "reglas": frozenset({0})} for i in range(50)]
    base = OraculoSintetico(reglas)
    con_t = OraculoSintetico(reglas, ruido_por_temperatura=RUIDO_TEMPERATURA)
    for opcion in (0, 1):
        config = {"r0": opcion, "temperatura": 0.0}
        assert base.evaluar(config, instancias).precision == con_t.evaluar(config, instancias).precision
    # Con 0.7, el ruido invierte parte de las respuestas.
    assert con_t.evaluar({"r0": 0, "temperatura": 0.7}, instancias).precision < 1.0
