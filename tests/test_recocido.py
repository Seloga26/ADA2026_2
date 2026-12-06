import pytest

from busqueda_prompt.algoritmos import coordenadas, recocido
from busqueda_prompt.contratos import PresupuestoAgotado
from busqueda_prompt.experimentos import comparar_recocido as cr
from busqueda_prompt.sintetico import generar

OPCIONES = (8,) * 5
PARAMETROS = {"reglas": 12, "reglas_por_instancia": 3, "densidad": 0.2, "conflictos": 3}


def test_contraejemplo_coordenadas_se_queda_en_1():
    ranuras, opciones, oraculo, instancias, inicio = cr.contraejemplo()
    r = coordenadas.resolver(oraculo, ranuras, opciones, instancias, inicio=inicio, max_pasadas=3)
    assert r.ganadora == {"A": 1, "B": 1, "temperatura": 0.0}
    assert round(r.precision * 3) == 1
    # Óptimo local por ranura: los cuatro vecinos de (A1, B1) tienen 0 aciertos.
    assert r.consultas == 5 * 3


def test_contraejemplo_el_recocido_llega_al_optimo():
    _, _, a_co, a_re = cr.correr_contraejemplo(1)
    assert (a_co, a_re) == (1, 2)
    llegan = sum(cr.correr_contraejemplo(s)[3] == 2 for s in range(100))
    assert llegan >= 95


def test_el_optimo_del_contraejemplo_es_2_y_esta_a_dos_cambios():
    ranuras, opciones, oraculo, instancias, _ = cr.contraejemplo()
    aciertos = {(a, b): round(3 * oraculo.evaluar({"A": a, "B": b, "temperatura": 0.0},
                                                  instancias).precision)
                for a in range(3) for b in range(3)}
    assert aciertos[(2, 2)] == 2 and aciertos[(1, 1)] == 1
    assert sum(aciertos.values()) == 3


def test_misma_semilla_mismo_resultado_y_mejor_vista():
    ranuras, oraculo, instancias = generar(OPCIONES, n=20, semilla=3, **PARAMETROS)
    historial = []
    a = recocido.resolver(oraculo, ranuras, OPCIONES, instancias, iteraciones=200,
                          semilla_busqueda=7, historial=historial)
    b = recocido.resolver(oraculo, ranuras, OPCIONES, instancias, iteraciones=200,
                          semilla_busqueda=7)
    assert a.ganadora == b.ganadora and a.consultas == b.consultas
    # Devuelve la mejor configuración vista, aunque la actual haya empeorado después.
    assert round(a.precision * 20) == max(f["aciertos"] for f in historial)
    assert a.estadisticas["iteraciones"] == 200


def test_no_pasa_de_b_y_cobra_solo_configuraciones_nuevas():
    ranuras, oraculo, instancias = generar(OPCIONES, n=10, semilla=1, **PARAMETROS)
    r = recocido.resolver(oraculo, ranuras, OPCIONES, instancias, presupuesto=95,
                          iteraciones=10_000, semilla_busqueda=2)
    assert r.consultas <= 95
    assert r.consultas == 10 * r.estadisticas["configuraciones_distintas"]
    with pytest.raises(PresupuestoAgotado):
        recocido.resolver(oraculo, ranuras, OPCIONES, instancias, presupuesto=5)


def test_con_temperatura_cero_solo_acepta_mejoras_o_empates():
    ranuras, oraculo, instancias = generar(OPCIONES, n=20, semilla=4, **PARAMETROS)
    historial = []
    recocido.resolver(oraculo, ranuras, OPCIONES, instancias, iteraciones=300, t0=0.0,
                      semilla_busqueda=1, historial=historial)
    actual = historial[0]["aciertos"]
    for f in historial[1:]:
        if f["decision"] == "acepta":
            assert f["aciertos"] >= actual
            actual = f["aciertos"]


def test_entradas_invalidas():
    ranuras, oraculo, instancias = generar(OPCIONES, n=5, semilla=1, **PARAMETROS)
    with pytest.raises(ValueError):
        recocido.resolver(oraculo, ranuras, OPCIONES, instancias, alfa=0)
    with pytest.raises(ValueError):
        recocido.resolver(oraculo, ranuras, OPCIONES, instancias, inicio={"r0": 9})
    with pytest.raises(ValueError):
        recocido.resolver(oraculo, ("a",), (1,), instancias)


def test_inicio_fijo_en_coordenadas_valida_las_opciones():
    ranuras, opciones, oraculo, instancias, _ = cr.contraejemplo()
    with pytest.raises(ValueError):
        coordenadas.resolver(oraculo, ranuras, opciones, instancias, inicio={"A": 5, "B": 1})
