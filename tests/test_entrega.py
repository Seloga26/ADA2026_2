import json

import pytest

from busqueda_prompt.entrega import cargar_entrega, cargar_instancias, validar_entrega


def entrega_valida():
    config = {"rol": 0, "estrategia": 1, "formato": 2, "estilo": 3, "cierre": 7, "temperatura": 0.0}
    return {"grupo": "G00", "config": config, "semana": 1}


def test_acepta_entrega_valida():
    assert validar_entrega(entrega_valida())


@pytest.mark.parametrize(
    "cambio",
    [
        {"grupo": ""},
        {"grupo": 1},
        {"semana": 0},
        {"semana": "3"},
        {"semana": True},
    ],
)
def test_rechaza_campos_invalidos(cambio):
    with pytest.raises(ValueError):
        validar_entrega(entrega_valida() | cambio)


@pytest.mark.parametrize(
    "cambio",
    [{"rol": 8}, {"rol": -1}, {"rol": 1.0}, {"rol": True}, {"temperatura": 0.5}],
)
def test_rechaza_config_invalida(cambio):
    entrega = entrega_valida()
    entrega["config"] |= cambio
    with pytest.raises(ValueError):
        validar_entrega(entrega)


def test_rechaza_ranura_faltante():
    entrega = entrega_valida()
    del entrega["config"]["cierre"]
    with pytest.raises(ValueError):
        validar_entrega(entrega)


def test_rechaza_campo_faltante():
    entrega = entrega_valida()
    del entrega["semana"]
    with pytest.raises(ValueError):
        validar_entrega(entrega)


def test_cargar_entrega(tmp_path):
    ruta = tmp_path / "entrega.json"
    ruta.write_text(json.dumps(entrega_valida()), encoding="utf-8")
    assert cargar_entrega(ruta) == entrega_valida()


def test_datos_visibles_tienen_formato_de_instancias():
    assert len(cargar_instancias("datos_visibles.json")) == 450


def test_rechaza_instancias_sin_campos(tmp_path):
    ruta = tmp_path / "datos.json"
    ruta.write_text(json.dumps([{"id": 1}]), encoding="utf-8")
    with pytest.raises(ValueError):
        cargar_instancias(ruta)


def test_buscar_entregas_por_algoritmo(tmp_path):
    from busqueda_prompt.entrega import buscar_entregas

    for algoritmo in ("ucb1", "backtracking"):
        carpeta = tmp_path / "segunda-entrega" / algoritmo
        carpeta.mkdir(parents=True)
        (carpeta / "entrega.json").write_text(json.dumps(entrega_valida()), encoding="utf-8")
    (tmp_path / "segunda-entrega" / "notas").mkdir()  # carpeta sin entrega: se ignora
    encontradas = buscar_entregas(tmp_path)
    assert [a for a, _, _ in encontradas] == ["backtracking", "ucb1"]
    assert buscar_entregas(tmp_path, "primera-entrega") == []


def test_buscar_entregas_rechaza_una_invalida(tmp_path):
    from busqueda_prompt.entrega import buscar_entregas

    carpeta = tmp_path / "segunda-entrega" / "coordenadas"
    carpeta.mkdir(parents=True)
    (carpeta / "entrega.json").write_text(json.dumps({"grupo": "G"}), encoding="utf-8")
    with pytest.raises(ValueError, match="coordenadas"):
        buscar_entregas(tmp_path)


def test_entrega_de_la_primera_entrega_es_valida():
    from busqueda_prompt.entrega import buscar_entregas

    encontradas = buscar_entregas(".", "primera-entrega")
    assert [a for a, _, _ in encontradas] == ["coordenadas"]
    config = encontradas[0][2]["config"]
    assert config == {"rol": 1, "estrategia": 1, "formato": 3, "estilo": 3, "cierre": 3,
                      "temperatura": 0.0}
