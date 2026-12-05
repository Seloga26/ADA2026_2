import csv
import json

import pytest

from busqueda_prompt.algoritmos import coordenadas
from busqueda_prompt.contado import OraculoContado, leer_registro, sembrar_registro
from busqueda_prompt.contratos import PresupuestoAgotado, clave_config
from busqueda_prompt.sintetico import generar


@pytest.fixture
def caso():
    ranuras, oraculo, instancias = generar((3, 3), n=4, reglas=3, semilla=1)
    return ranuras, oraculo, instancias


def _config(ranuras, *opciones):
    return dict(zip(ranuras, opciones)) | {"temperatura": 0.0}


def test_dos_sesiones_comparten_el_contador(caso, tmp_path):
    ranuras, oraculo, instancias = caso
    ruta = tmp_path / "registro.jsonl"
    primera = OraculoContado(oraculo, presupuesto=10, ruta_registro=ruta)
    primera.evaluar(_config(ranuras, 0, 0), instancias, 1)
    segunda = OraculoContado(oraculo, presupuesto=10, ruta_registro=ruta)
    assert segunda.consultas == 4
    segunda.evaluar(_config(ranuras, 0, 0), instancias, 1)  # ya cobrada en la otra sesión
    assert segunda.consultas == 4
    segunda.evaluar(_config(ranuras, 1, 0), instancias, 1)
    assert segunda.consultas == 8
    with pytest.raises(PresupuestoAgotado):
        segunda.evaluar(_config(ranuras, 2, 0), instancias, 1)  # 12 > 10, sumando las dos sesiones


def test_cobra_antes_de_consultar(caso, tmp_path):
    ranuras, _, instancias = caso

    class Falla:
        def evaluar(self, config, instancias, semilla):
            raise RuntimeError("se cortó la sesión")

    ruta = tmp_path / "registro.jsonl"
    contado = OraculoContado(Falla(), ruta_registro=ruta)
    with pytest.raises(RuntimeError):
        contado.evaluar(_config(ranuras, 0, 0), instancias, 1)
    assert len(leer_registro(ruta)) == 4  # lo pedido quedó cobrado aunque el oráculo falló


def test_presupuesto_agotado_no_escribe(caso, tmp_path):
    ranuras, oraculo, instancias = caso
    ruta = tmp_path / "registro.jsonl"
    contado = OraculoContado(oraculo, presupuesto=3, ruta_registro=ruta)
    with pytest.raises(PresupuestoAgotado):
        contado.evaluar(_config(ranuras, 0, 0), instancias, 1)
    assert leer_registro(ruta) == []


def test_ignora_una_linea_cortada(caso, tmp_path):
    ranuras, oraculo, instancias = caso
    ruta = tmp_path / "registro.jsonl"
    OraculoContado(oraculo, ruta_registro=ruta).evaluar(_config(ranuras, 0, 0), instancias, 1)
    with open(ruta, "a", encoding="utf-8") as f:
        f.write('["config", 3')  # escritura interrumpida
    assert OraculoContado(oraculo, ruta_registro=ruta).consultas == 4


def test_tras_una_linea_cortada_la_siguiente_escritura_no_se_pierde(caso, tmp_path):
    # Encontrado por Dylber: sin cerrar la línea cortada, la terna siguiente se le pegaba y
    # al releer se perdía, así que el contador cobraba de menos.
    ranuras, oraculo, instancias = caso
    ruta = tmp_path / "registro.jsonl"
    OraculoContado(oraculo, ruta_registro=ruta).evaluar(_config(ranuras, 0, 0), instancias, 1)
    with open(ruta, "a", encoding="utf-8") as f:
        f.write('["config", 3')  # escritura interrumpida
    reanudada = OraculoContado(oraculo, ruta_registro=ruta)
    reanudada.evaluar(_config(ranuras, 1, 0), instancias, 1)
    assert reanudada.consultas == 8
    assert len(leer_registro(ruta)) == 8  # las 4 nuevas se releen completas
    assert OraculoContado(oraculo, ruta_registro=ruta).consultas == 8


def test_asignacion_se_reconstruye(caso, tmp_path):
    ranuras, oraculo, instancias = caso
    ruta = tmp_path / "registro.jsonl"
    config = _config(ranuras, 2, 1)
    OraculoContado(oraculo, ruta_registro=ruta).evaluar(config, instancias[:3], 1)
    otra = OraculoContado(oraculo, ruta_registro=ruta)
    assert otra.asignacion[clave_config(config)] == 3


def test_coordenadas_con_registro_comparte_b_entre_corridas(tmp_path):
    ranuras, oraculo, instancias = generar((4, 4, 4), n=10, reglas=6, semilla=3)
    ruta = tmp_path / "registro.jsonl"
    r1 = coordenadas.resolver(oraculo, ranuras, (4, 4, 4), instancias, presupuesto=10_000,
                              semilla_busqueda=1, ruta_registro=ruta)
    r2 = coordenadas.resolver(oraculo, ranuras, (4, 4, 4), instancias, presupuesto=10_000,
                              semilla_busqueda=1, ruta_registro=ruta)
    assert r2.consultas == r1.consultas  # la segunda corrida repite pasos ya cobrados
    assert r2.ganadora == r1.ganadora


def test_coordenadas_respeta_b_sumando_corridas(tmp_path):
    ranuras, oraculo, instancias = generar((4, 4, 4), n=10, reglas=6, semilla=3)
    ruta = tmp_path / "registro.jsonl"
    r1 = coordenadas.resolver(oraculo, ranuras, (4, 4, 4), instancias, presupuesto=60,
                              semilla_busqueda=1, ruta_registro=ruta)
    assert r1.consultas == 60  # la primera corrida agota B
    # La segunda, con otro punto de partida, no cabe: el contador compartido lo impide
    # antes de consultar.
    with pytest.raises(PresupuestoAgotado):
        coordenadas.resolver(oraculo, ranuras, (4, 4, 4), instancias, presupuesto=60,
                             semilla_busqueda=2, ruta_registro=ruta)
    assert len(leer_registro(ruta)) == 60


def test_sembrar_desde_historiales(tmp_path):
    hist = tmp_path / "historial.csv"
    configs = [{"a": 0, "temperatura": 0.0}, {"a": 1, "temperatura": 0.0}]
    with open(hist, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["paso", "config"])
        w.writeheader()
        w.writerow({"paso": 1, "config": ""})  # fila de decisión, sin config
        for i, c in enumerate(configs, start=2):
            w.writerow({"paso": i, "config": json.dumps(c)})
        w.writerow({"paso": 4, "config": json.dumps(configs[0])})  # repetida
    ruta = tmp_path / "registro.jsonl"
    assert sembrar_registro(ruta, [hist], [10, 11, 12], 1) == 6
    assert sembrar_registro(ruta, [hist], [10, 11, 12], 1) == 0  # idempotente

    class Nada:
        def evaluar(self, config, instancias, semilla):
            raise AssertionError("no debería consultar")

    contado = OraculoContado(Nada(), presupuesto=6, ruta_registro=ruta)
    assert contado.consultas == 6
    ids = [{"id": i} for i in (10, 11, 12)]
    # Lo sembrado no se vuelve a cobrar: cabe aunque el presupuesto ya está lleno.
    with pytest.raises(AssertionError):
        contado.evaluar(configs[1], ids, 1)
    assert contado.consultas == 6
