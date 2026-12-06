import pytest

from busqueda_prompt.algoritmos import coordenadas, recocido
from busqueda_prompt.contratos import PresupuestoAgotado
from busqueda_prompt.experimentos import comparar_recocido as cr
from busqueda_prompt.sintetico import generar

OPCIONES = (8,) * 5
PARAMETROS = {"reglas": 12, "reglas_por_instancia": 3, "densidad": 0.2, "conflictos": 3}


@pytest.mark.parametrize("q", [2, 3, 5, 10, 20])
def test_contraejemplo_coordenadas_se_queda_en_1(q):
    ranuras, opciones, oraculo, instancias, inicio = cr.contraejemplo(q)
    r = coordenadas.resolver(oraculo, ranuras, opciones, instancias, inicio=inicio, max_pasadas=3)
    assert r.ganadora == {"A": 0, "B": 0, "temperatura": 0.0}  # (A1, B1)
    assert round(r.precision * (q + 1)) == 1
    # Óptimo local por ranura: una pasada evalúa (A1, B1) y sus dos vecinos, que valen 0.
    assert r.consultas == 3 * (q + 1)


@pytest.mark.parametrize("q", [2, 5, 20])
def test_contraejemplo_el_recocido_llega_al_optimo(q):
    _, _, a_co, a_re = cr.correr_contraejemplo(1, q=q)
    assert (a_co, a_re) == (1, q)
    llegan = sum(cr.correr_contraejemplo(s, q=q)[3] == q for s in range(100))
    assert llegan >= 95


@pytest.mark.parametrize("q", [2, 7])
def test_el_contraejemplo_es_el_de_la_guia(q):
    ranuras, opciones, oraculo, instancias, inicio = cr.contraejemplo(q)
    assert opciones == (2, 2) and len(instancias) == q + 1
    aciertos = {(a, b): round((q + 1) * oraculo.evaluar({"A": a, "B": b, "temperatura": 0.0},
                                                        instancias).precision)
                for a in range(2) for b in range(2)}
    assert aciertos == {(0, 0): 1, (1, 1): q, (0, 1): 0, (1, 0): 0}
    with pytest.raises(ValueError):
        cr.contraejemplo(1)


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
        coordenadas.resolver(oraculo, ranuras, opciones, instancias, inicio={"A": 5, "B": 0})
