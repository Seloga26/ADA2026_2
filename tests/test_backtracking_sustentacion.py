"""SUSTENTACIÓN individual: pruebas de las reglas 0 a 3 del backtracking con temperatura.

Cada prueba dice, en su nombre, qué comprueba de qué regla. Se corren con
`.venv/Scripts/python.exe -m pytest tests/test_backtracking_sustentacion.py -q -p no:cacheprovider`.
"""

import pytest

from busqueda_prompt.algoritmos import backtracking
from busqueda_prompt.algoritmos.backtracking import (REGLAS, elegir_opciones, mejorar_una_ranura,
                                                      partir_en_dos_grupos)
from busqueda_prompt.sintetico import RUIDO_TEMPERATURA, cota_estructural, generar

OPCIONES = (3, 3, 2, 2)


def _problema(semilla, ruido_temperatura=False):
    """SUSTENTACIÓN: problema sintético pequeño y reproducible (mismas ideas que los controles)."""
    extra = {"ruido_por_temperatura": RUIDO_TEMPERATURA} if ruido_temperatura else {}
    return generar(OPCIONES, n=30, reglas=8, semilla=semilla, reglas_por_instancia=3,
                   densidad=0.2, conflictos=2, **extra)


# --- regla 0: lo entregado no cambia --------------------------------------------------------

@pytest.mark.parametrize("semilla", range(10))
def test_regla_0_es_el_comportamiento_entregado(semilla):
    ranuras, oraculo, instancias = _problema(semilla)
    sin_regla = backtracking.resolver(oraculo, ranuras, OPCIONES, instancias)
    con_regla_0 = backtracking.resolver(oraculo, ranuras, OPCIONES, instancias, regla=0)
    assert con_regla_0.ganadora == sin_regla.ganadora
    assert con_regla_0.precision == sin_regla.precision
    assert con_regla_0.consultas == sin_regla.consultas


def test_regla_desconocida_se_rechaza():
    ranuras, oraculo, instancias = _problema(0)
    with pytest.raises(ValueError):
        backtracking.resolver(oraculo, ranuras, OPCIONES, instancias, regla=4)
    assert REGLAS == (0, 1, 2, 3)


# --- regla 1: cambiar una ranura, temperatura incluida --------------------------------------

def test_regla_1_acepta_los_cambios_que_suben_y_cambia_la_temperatura():
    # Función de aciertos a mano: solo importa (a == 1) y (temperatura == 0.0).
    def aciertos_de(config):
        return 5 + 3 * (config["a"] == 1) + 2 * (config["temperatura"] == 0.0)

    config, aciertos, evaluaciones = mejorar_una_ranura(
        aciertos_de, {"a": 0, "temperatura": 0.7}, 5, ("a",), ([0, 1, 2],))
    assert config == {"a": 1, "temperatura": 0.0}
    assert aciertos == 10
    assert evaluaciones > 0


def test_regla_1_no_cambia_nada_si_ningun_cambio_sube():
    config, aciertos, _ = mejorar_una_ranura(
        lambda c: 7, {"a": 1, "temperatura": 0.0}, 7, ("a",), ([0, 1, 2],))
    assert config == {"a": 1, "temperatura": 0.0} and aciertos == 7  # empate: se conserva la actual


@pytest.mark.parametrize("semilla", range(10))
def test_regla_1_nunca_baja_la_precision(semilla):
    ranuras, oraculo, instancias = _problema(semilla, ruido_temperatura=True)
    base = backtracking.resolver(oraculo, ranuras, OPCIONES, instancias, temperatura=0.7, regla=0)
    mejorada = backtracking.resolver(oraculo, ranuras, OPCIONES, instancias, temperatura=0.7, regla=1)
    assert mejorada.precision >= base.precision
    assert mejorada.estadisticas["aciertos_despues"] >= mejorada.estadisticas["aciertos_antes"]
    assert mejorada.consultas >= base.consultas  # las evaluaciones extra también se cobran


def test_regla_1_con_ruido_alto_baja_la_temperatura():
    # Con temperatura 0.7 (ruido 0.25) alguna semilla debe mejorar al pasar a una temperatura menor.
    mejoras = 0
    for semilla in range(20):
        ranuras, oraculo, instancias = _problema(semilla, ruido_temperatura=True)
        r = backtracking.resolver(oraculo, ranuras, OPCIONES, instancias, temperatura=0.7, regla=1)
        mejoras += r.estadisticas["aciertos_despues"] > r.estadisticas["aciertos_antes"]
    assert mejoras > 0


# --- regla 2: las dos opciones de mejor cota ------------------------------------------------

def test_regla_2_elige_las_dos_de_mejor_cota_y_respeta_el_orden_en_empate():
    cotas = {0: 3, 1: 9, 2: 9, 3: 5}
    elegidas = elegir_opciones({}, "r0", [0, 1, 2, 3], lambda parcial: cotas[parcial["r0"]], regla=2)
    assert elegidas == [1, 2]  # 9 y 9; en empate, el orden de recorrido


def test_regla_2_sin_cota_toma_las_dos_primeras_y_con_dos_o_menos_no_recorta():
    assert elegir_opciones({}, "r0", [4, 5, 6, 7], None, regla=2) == [4, 5]
    assert elegir_opciones({}, "r0", [4, 5], None, regla=2) == [4, 5]
    assert elegir_opciones({}, "r0", [4, 5, 6, 7], None, regla=0) == [4, 5, 6, 7]  # regla 0: todas


@pytest.mark.parametrize("semilla", range(10))
def test_regla_2_visita_a_lo_sumo_dos_a_la_l_hojas_y_no_supera_al_exacto(semilla):
    ranuras, oraculo, instancias = _problema(semilla)
    cota = cota_estructural(oraculo, ranuras, OPCIONES, instancias)
    exacto = backtracking.resolver(oraculo, ranuras, OPCIONES, instancias, regla=0)
    ancho_2 = backtracking.resolver(oraculo, ranuras, OPCIONES, instancias, cota_parcial=cota, regla=2)
    assert ancho_2.estadisticas["hojas"] <= 2 ** len(ranuras)
    assert ancho_2.precision <= exacto.precision  # deja de ser exacto: nunca mejora al exacto
    assert ancho_2.consultas <= exacto.consultas


# --- regla 3: la primera categoría en dos grupos --------------------------------------------

def test_regla_3_parte_los_indices_en_dos_grupos():
    assert partir_en_dos_grupos([0, 1, 2]) == [[0, 1], [2]]
    assert partir_en_dos_grupos([0, 1, 2, 3]) == [[0, 1], [2, 3]]
    assert partir_en_dos_grupos([5]) == [[5]]  # un solo índice: el segundo grupo queda vacío y se descarta


@pytest.mark.parametrize("semilla", range(10))
def test_regla_3_devuelve_la_misma_ganadora_que_el_exacto(semilla):
    ranuras, oraculo, instancias = _problema(semilla)
    exacto = backtracking.resolver(oraculo, ranuras, OPCIONES, instancias, regla=0)
    dos_grupos = backtracking.resolver(oraculo, ranuras, OPCIONES, instancias, regla=3)
    assert dos_grupos.precision == exacto.precision
    assert dos_grupos.ganadora == exacto.ganadora  # en empate gana el primer grupo, como en el recorrido normal
    assert len(dos_grupos.estadisticas["aciertos_por_grupo"]) == 2
    assert dos_grupos.consultas >= exacto.consultas  # cada grupo parte sin mejor conocida: poda menos
