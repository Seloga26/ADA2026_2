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


class _OraculoValidacion:
    """Oráculo falso que solo cuenta las llamadas a `validar`."""

    def __init__(self):
        self.llamadas = []

    def validar(self, config, n=None):
        from busqueda_prompt.contratos import Resultado
        self.llamadas.append(clave_config(config))
        trazas = [{"id": i, "violo": "familia:a" if i % 2 else "familia:b"} for i in range(8)]
        return Resultado(precision=0.2, trazas=trazas, n=10)


def _entrega(config):
    return {"grupo": "ADAG1", "semana": 11, "config": config}


def test_validar_entregas_valida_cada_config_una_sola_vez(tmp_path):
    from busqueda_prompt.experimentos.segunda_campana import leer_validaciones, validar_entregas
    a = {"rol": 1, "estrategia": 1, "formato": 3, "estilo": 3, "cierre": 3, "temperatura": 0.0}
    b = dict(a, rol=2)
    entregas = [("backtracking", "", _entrega(a)), ("coordenadas", "", _entrega(a)),
                ("ucb1", "", _entrega(b))]
    ruta = tmp_path / "validaciones.json"
    oraculo = _OraculoValidacion()

    sin_confirmar = validar_entregas(oraculo, entregas, ruta)
    assert oraculo.llamadas == [] and all(d is None for _, _, d in sin_confirmar)

    filas = validar_entregas(oraculo, entregas, ruta, confirmar=True, fecha="2026-12-05")
    assert oraculo.llamadas == [clave_config(a), clave_config(b)]
    assert filas[0][2] is filas[1][2]
    assert filas[2][2]["aciertos"] == 2 and filas[2][2]["fallos_por_familia"] == {
        "familia:a": 4, "familia:b": 4}

    validar_entregas(oraculo, entregas, ruta, confirmar=True)  # otra corrida: nada nuevo
    assert len(oraculo.llamadas) == 2
    assert set(leer_validaciones(ruta)) == {clave_config(a), clave_config(b)}


def test_la_validacion_de_la_primera_entrega_se_reutiliza():
    from busqueda_prompt.entrega import buscar_entregas
    from busqueda_prompt.experimentos.segunda_campana import validar_entregas
    oraculo = _OraculoValidacion()
    copia = "resultados/validacion/validaciones.json"
    entregas = [e for e in buscar_entregas(".") if e[0] in ("backtracking", "coordenadas")]
    assert [e[0] for e in entregas] == ["backtracking", "coordenadas"]
    filas = validar_entregas(oraculo, entregas, copia, confirmar=False)
    assert oraculo.llamadas == []
    assert all(d["precision"] == 0.184 and d["n"] == 87 for _, _, d in filas)


def test_coordenadas_entrega_la_misma_configuracion_de_la_primera_entrega():
    from busqueda_prompt.entrega import cargar_entrega
    primera = cargar_entrega("primera-entrega/coordenadas/entrega.json")
    segunda = cargar_entrega("segunda-entrega/coordenadas/entrega.json")
    assert segunda["config"] == primera["config"]
    assert segunda["semana"] == 11


def test_matriz_del_subcatalogo_real_confirma_al_backtracking():
    import itertools
    sub = subcatalogo(RUTAS_REALES, 2)
    matriz = leer_matriz("resultados/segunda_campana/matriz_subcatalogo_k2.csv")
    esperadas = {clave_config(dict(zip(RANURAS, v), temperatura=0.0))
                 for v in itertools.product(*(sub[r] for r in RANURAS))}
    assert set(matriz) == esperadas and all(len(v) == 100 for v in matriz.values())
    with open("resultados/segunda_campana/resumen_backtracking_k2.json", encoding="utf-8") as f:
        resumen = json.load(f)
    aciertos = {k: sum(v.values()) for k, v in matriz.items()}
    mejor = max(aciertos.values())
    assert [k for k, a in aciertos.items() if a == mejor] == [clave_config(resumen["ganadora"])]
    assert mejor / 100 == resumen["precision"]
    # las 117 de la primera campaña que están en el subcatálogo dan lo mismo en las dos matrices
    for clave, (_, precision) in configs_de_historiales(RUTAS_REALES).items():
        if clave in aciertos:
            assert aciertos[clave] / 100 == precision


def test_las_cuatro_entregas_estan_validadas_sin_llamar_al_oraculo():
    # D21: cada configuración distinta se validó una vez; las cifras son las de Colab.
    from busqueda_prompt.entrega import buscar_entregas
    from busqueda_prompt.experimentos.segunda_campana import leer_validaciones, validar_entregas
    oraculo = _OraculoValidacion()
    copia = "resultados/validacion/validaciones.json"
    assert len(leer_validaciones(copia)) == 2
    filas = validar_entregas(oraculo, buscar_entregas(".", "segunda-entrega"), copia,
                             confirmar=False)
    assert oraculo.llamadas == []
    aciertos = {algoritmo: datos["aciertos"] for algoritmo, _, datos in filas}
    assert aciertos == {"backtracking": 16, "coordenadas": 16,
                        "reparto_uniforme": 13, "ucb1": 13}
    assert all(datos["n"] == 87 for _, _, datos in filas)


def test_comparar_historiales_acepta_la_misma_corrida_y_detecta_diferencias(tmp_path):
    from busqueda_prompt.algoritmos import coordenadas
    from busqueda_prompt.experimentos.segunda_campana import comparar_historiales
    ranuras, oraculo, instancias = generar((4, 4, 4), n=10, reglas=6, semilla=3)
    registro = tmp_path / "registro.jsonl"
    rutas = [tmp_path / "original.csv", tmp_path / "repeticion.csv"]
    for ruta in rutas:  # la segunda corrida parte con el registro lleno, como en el notebook
        coordenadas.resolver(oraculo, ranuras, (4, 4, 4), instancias, presupuesto=10_000,
                             semilla_busqueda=1, ruta_historial=ruta, ruta_registro=registro)
    assert comparar_historiales(rutas[1], rutas[0]) > 1
    otra = tmp_path / "otra.csv"
    coordenadas.resolver(oraculo, ranuras, (4, 4, 4), instancias, presupuesto=10_000,
                         semilla_busqueda=2, ruta_historial=otra)
    with pytest.raises(AssertionError):
        comparar_historiales(otra, rutas[0])


def test_los_historiales_reales_se_comparan_consigo_mismos():
    from busqueda_prompt.experimentos.segunda_campana import comparar_historiales
    for a in (2, 3):
        ruta = f"resultados/segunda_campana/historial_arranque_{a}.csv"
        assert comparar_historiales(ruta, ruta) == {2: 108, 3: 43}[a]


def test_repetir_un_arranque_cortado_por_b_se_corta_en_el_mismo_paso(tmp_path):
    # Como el arranque 3: otro arranque gasta primero, y este se corta por el tope compartido.
    from busqueda_prompt.algoritmos import coordenadas
    from busqueda_prompt.contado import leer_registro
    from busqueda_prompt.experimentos.segunda_campana import comparar_historiales
    ranuras, oraculo, instancias = generar((4, 4, 4), n=10, reglas=6, semilla=3)
    registro = tmp_path / "registro.jsonl"
    comun = dict(presupuesto=150, ruta_registro=registro)
    coordenadas.resolver(oraculo, ranuras, (4, 4, 4), instancias, semilla_busqueda=1, **comun)
    original = coordenadas.resolver(oraculo, ranuras, (4, 4, 4), instancias, semilla_busqueda=2,
                                    ruta_historial=tmp_path / "a.csv", **comun)
    assert original.consultas == len(leer_registro(registro)) == 150  # lo cortó B
    copia = tmp_path / "copia.jsonl"
    copia.write_bytes(registro.read_bytes())
    for semilla, ruta in ((1, None), (2, tmp_path / "b.csv")):
        r = coordenadas.resolver(oraculo, ranuras, (4, 4, 4), instancias, semilla_busqueda=semilla,
                                 presupuesto=150, ruta_registro=copia, ruta_historial=ruta)
    assert r.ganadora == original.ganadora and r.precision == original.precision
    assert comparar_historiales(tmp_path / "b.csv", tmp_path / "a.csv") > 1
    assert len(leer_registro(copia)) == len(leer_registro(registro))  # nada nuevo
