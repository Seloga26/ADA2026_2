import json

from busqueda_prompt.experimentos import controles, medir_eliminacion


def test_control_eliminacion_coincide_y_guarda_evidencia(tmp_path, monkeypatch):
    monkeypatch.setattr(controles, "SALIDA", str(tmp_path))
    datos = controles.control_eliminacion()
    assert datos["coincide"] and datos["consultas"] == 280_376
    guardado = json.loads((tmp_path / "eliminacion.json").read_text(encoding="utf-8"))
    assert guardado["consultas"] == 280_376 and guardado["semilla"] == controles.SEMILLA
    traza = (tmp_path / "eliminacion_traza.csv").read_text(encoding="utf-8").splitlines()
    assert traza[0].startswith("ronda,supervivientes,instancias,consultas")
    assert len(traza) == 1 + 15


def test_la_evidencia_del_repositorio_coincide_con_la_guia():
    for caso, esperado in (("eliminacion", 280_376), ("eliminacion_temperatura", 841_428)):
        with open(f"resultados/controles/{caso}.json", encoding="utf-8") as f:
            datos = json.load(f)
        assert datos["coincide"] and datos["consultas"] == esperado == datos["consultas_formula"]
    with open("resultados/controles/recocido_contraejemplo.json", encoding="utf-8") as f:
        datos = json.load(f)
    assert datos["coincide"] and len(datos["resultados"]) >= 5
    assert all((r["aciertos_coordenadas"], r["aciertos_recocido"]) == (1, r["q"])
               for r in datos["resultados"])
    with open("resultados/controles/ucb1.json", encoding="utf-8") as f:
        datos = json.load(f)
    assert datos["coincide"] and datos["repeticiones"] >= 100 and len(datos["presupuestos"]) >= 2


def test_caso_desconocido_devuelve_error_de_uso(capsys):
    assert controles.main(["no_existe"]) == 2
    assert "uso:" in capsys.readouterr().out


def test_barrido_de_eliminacion_cuenta_lo_mismo_que_la_formula(monkeypatch):
    monkeypatch.setattr(medir_eliminacion, "SEMILLAS", (1,))
    monkeypatch.setattr(medir_eliminacion, "BLOQUES", 1)
    fila = medir_eliminacion._punto((3,) * 5, 20, (0.0, 0.3, 0.7))
    assert fila["C"] == 729 and fila["consultas"] == fila["consultas_formula"]
    assert fila["generaciones_nuevas"] == fila["generaciones_formula"]
