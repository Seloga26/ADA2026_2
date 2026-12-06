import pytest

from busqueda_prompt.algoritmos import backtracking, coordenadas
from busqueda_prompt.experimentos import teorema_voraz as tv
from busqueda_prompt.sintetico import OraculoSintetico, generar


def test_ejemplo_ajustado_da_la_mitad_del_optimo():
    ranuras, opciones, oraculo, instancias = tv.ejemplo_ajustado()
    vo = coordenadas.voraz(oraculo, ranuras, opciones, instancias)
    ex = backtracking.resolver(oraculo, ranuras, opciones, instancias)
    assert vo.ganadora == {"A": 0, "B": 0, "temperatura": 0.0}
    assert round(vo.precision * 2) == 1 and round(ex.precision * 2) == 2


@pytest.mark.parametrize("L", [2, 3, 4])
def test_voraz_cumple_la_mitad_con_una_regla_por_instancia(L):
    opciones = (4,) * L
    for s in range(15):
        ranuras, oraculo, instancias = generar(opciones, n=30, semilla=s, reglas=20,
                                               reglas_por_instancia=1, densidad=0.1)
        vo = coordenadas.voraz(oraculo, ranuras, opciones, instancias)
        ex = backtracking.resolver(oraculo, ranuras, opciones, instancias)
        assert 2 * vo.precision >= ex.precision - 1e-12
        assert vo.precision <= ex.precision + 1e-12


def test_voraz_cuesta_la_suma_de_opciones_por_n():
    opciones = (3, 5, 2)
    ranuras, oraculo, instancias = generar(opciones, n=10, semilla=1, reglas=8,
                                           reglas_por_instancia=1)
    historial = []
    r = coordenadas.voraz(oraculo, ranuras, opciones, instancias, historial=historial)
    assert len(historial) == sum(opciones) == r.estadisticas["evaluaciones"]
    assert r.consultas == 10 * sum(opciones)
    assert set(r.ganadora) == set(ranuras) | {"temperatura"}


def test_voraz_elige_la_de_mayor_ganancia_y_en_empate_la_menor():
    reglas = {("A", 0): frozenset(), ("A", 1): frozenset({"x"}), ("A", 2): frozenset({"x"})}
    instancias = [{"id": 0, "reglas": frozenset({"x"})}]
    r = coordenadas.voraz(OraculoSintetico(reglas), ("A",), (3,), instancias)
    assert r.ganadora["A"] == 1 and r.precision == 1.0


def test_voraz_valida_las_entradas():
    with pytest.raises(ValueError):
        coordenadas.voraz(OraculoSintetico({}), ("A",), (0,), [{"id": 0, "reglas": frozenset()}])
