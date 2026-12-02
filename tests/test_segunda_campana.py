import csv
import json

import pytest

from busqueda_prompt.algoritmos import backtracking
from busqueda_prompt.contratos import RANURAS, clave_config
from busqueda_prompt.experimentos.segunda_campana import (
    configs_de_historiales, escribir_entrega, leer_matriz, matriz_por_instancia, subcatalogo)
from busqueda_prompt.sintetico import generar

RUTAS_REALES = ["resultados/busqueda/historial_arranque_0.csv",
                "resultados/busqueda/historial_arranque_1_limpio.csv"]


def test_configs_de_la_primera_campana_son_117():
    assert len(configs_de_historiales(RUTAS_REALES)) == 117


def test_subcatalogo_real_de_2_y_3_por_ranura():
    sub2 = subcatalogo(RUTAS_REALES, 2)
    sub3 = subcatalogo(RUTAS_REALES, 3)
    assert sub2 == {"rol": [1, 2], "estrategia": [1, 4], "formato": [3, 6],
                    "estilo": [3, 7], "cierre": [3, 1]}
    assert sub3 == {"rol": [1, 2, 5], "estrategia": [1, 4, 7], "formato": [3, 6, 7],
                    "estilo": [3, 7, 0], "cierre": [3, 1, 6]}
    for r in RANURAS:  # el de 2 es prefijo del de 3: lo ya evaluado se reutiliza
        assert sub3[r][:2] == sub2[r]


def test_la_configuracion_congelada_esta_en_el_subcatalogo():
    sub = subcatalogo(RUTAS_REALES, 2)
    congelada = {"rol": 1, "estrategia": 1, "formato": 3, "estilo": 3, "cierre": 3}
    assert all(congelada[r] == sub[r][0] for r in RANURAS)


def test_subcatalogo_rechaza_pedir_mas_de_lo_observado(tmp_path):
    ruta = tmp_path / "h.csv"
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["config", "precision"])
        w.writeheader()
        w.writerow({"config": json.dumps({"a": 0}), "precision": 0.1})
    with pytest.raises(ValueError):
        subcatalogo([ruta], 2, ranuras=("a",))


def test_matriz_por_instancia_coincide_con_la_precision(tmp_path):
    ranuras, oraculo, instancias = generar((3, 3), n=8, reglas=4, semilla=2)
    configs = [dict(zip(ranuras, (a, b)), temperatura=0.0) for a in range(3) for b in range(3)]
    ruta = tmp_path / "matriz.csv"
    assert matriz_por_instancia(oraculo, configs, instancias, 1, ruta) == 9 * 8
    matriz = leer_matriz(ruta)
    for config in configs:
        aciertos = sum(matriz[clave_config(config)].values())
        assert aciertos / 8 == oraculo.evaluar(config, instancias, 1).precision


def test_backtracking_sobre_subcatalogo_por_bloques():
    opciones = (4, 4, 4)
    ranuras, oraculo, instancias = generar(opciones, n=20, reglas=6, semilla=4)
    sub = ([3, 1], [0, 2], [1, 3])
    por_bloques = backtracking.resolver(oraculo, ranuras, sub, instancias, bloque=16)
    de_a_uno = backtracking.resolver(oraculo, ranuras, sub, instancias)
    assert por_bloques.ganadora == de_a_uno.ganadora


def test_escribir_entrega_valida(tmp_path):
    config = {"rol": 1, "estrategia": 1, "formato": 3, "estilo": 3, "cierre": 3,
              "temperatura": 0.0, "extra": 9}
    entrega = escribir_entrega(tmp_path, "backtracking", config, semana=11)
    assert entrega["config"] == {k: v for k, v in config.items() if k != "extra"}
    assert (tmp_path / "backtracking" / "entrega.json").exists()
