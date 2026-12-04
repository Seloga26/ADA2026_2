import pytest

from busqueda_prompt.algoritmos import reparto_uniforme, ucb1
from busqueda_prompt.contratos import Resultado, clave_config

ALGORITMOS = (reparto_uniforme, ucb1)


class OraculoTabla:
    """Acierta según una tabla {opción: ids que cumple} y anota lo pedido."""

    def __init__(self, tabla):
        self.tabla = tabla
        self.pedidas = []

    def evaluar(self, config, instancias, semilla=1):
        self.pedidas += [(config["a"], x["id"]) for x in instancias]
        trazas = [{"id": x["id"], "violo": "regla", "salida": ""}
                  for x in instancias if x["id"] not in self.tabla[config["a"]]]
        return Resultado(1 - len(trazas) / len(instancias), trazas, len(instancias))


def problema(n=10):
    instancias = [{"id": i} for i in range(n)]
    configs = [{"a": j} for j in range(4)]
    tabla = {0: set(), 1: {0}, 2: set(range(n)), 3: {1, 2}}
    return OraculoTabla(tabla), configs, instancias


@pytest.mark.parametrize("algoritmo", ALGORITMOS)
def test_gasta_exactamente_b_sin_repetir_instancias(algoritmo):
    oraculo, configs, instancias = problema()
    r = algoritmo.resolver(oraculo, configs, instancias, 23)
    assert r.consultas == 23 == len(oraculo.pedidas) == len(set(oraculo.pedidas))
    assert sum(r.asignacion.values()) == 23


@pytest.mark.parametrize("algoritmo", ALGORITMOS)
def test_b_mayor_que_todo_se_detiene_en_k_por_n(algoritmo):
    oraculo, configs, instancias = problema()
    r = algoritmo.resolver(oraculo, configs, instancias, 1000)
    assert r.consultas == 40
    assert r.ganadora == {"a": 2} and r.precision == 1.0


@pytest.mark.parametrize("algoritmo", ALGORITMOS)
def test_b_menor_que_k_prueba_solo_b_brazos(algoritmo):
    oraculo, configs, instancias = problema()
    r = algoritmo.resolver(oraculo, configs, instancias, 3)
    assert r.consultas == 3 and r.estadisticas["brazos_probados"] == 3


@pytest.mark.parametrize("algoritmo", ALGORITMOS)
def test_un_brazo_y_una_instancia(algoritmo):
    oraculo, configs, instancias = problema(n=1)
    r = algoritmo.resolver(oraculo, configs[:1], instancias, 5)
    assert r.consultas == 1 and r.ganadora == {"a": 0} and r.precision == 0.0


@pytest.mark.parametrize("algoritmo", ALGORITMOS)
def test_reproducible_con_la_misma_semilla(algoritmo):
    corridas = []
    for _ in range(2):
        oraculo, configs, instancias = problema()
        r = algoritmo.resolver(oraculo, configs, instancias, 17, semilla_orden=5)
        corridas.append((r.ganadora, r.asignacion, oraculo.pedidas))
    assert corridas[0] == corridas[1]


@pytest.mark.parametrize("algoritmo", ALGORITMOS)
def test_rechaza_argumentos_invalidos(algoritmo):
    oraculo, configs, instancias = problema()
    for brazos, datos, b in (([], instancias, 5), (configs, [], 5), (configs, instancias, 0),
                             (configs + configs[:1], instancias, 5)):
        with pytest.raises(ValueError):
            algoritmo.resolver(oraculo, brazos, datos, b)


@pytest.mark.parametrize("algoritmo", ALGORITMOS)
def test_b_se_cuenta_sobre_un_registro_ya_usado(algoritmo, tmp_path):
    ruta = str(tmp_path / "r.jsonl")
    oraculo, configs, instancias = problema()
    algoritmo.resolver(oraculo, configs, instancias, 8, semilla=1, ruta_registro=ruta)
    r = algoritmo.resolver(oraculo, configs, instancias, 8, semilla=2, ruta_registro=ruta)
    assert sum(r.asignacion.values()) == 8


def test_uniforme_reparte_con_diferencia_de_a_lo_sumo_una():
    oraculo, configs, instancias = problema()
    r = reparto_uniforme.resolver(oraculo, configs, instancias, 23)
    assert sorted(r.asignacion.values()) == [5, 6, 6, 6]


def test_ucb1_da_mas_muestras_al_mejor_brazo():
    oraculo, configs, instancias = problema(n=100)
    r = ucb1.resolver(oraculo, configs, instancias, 120)
    assert max(r.asignacion, key=r.asignacion.get) == clave_config({"a": 2})
