import ast
import glob
import json

import pytest

NOTEBOOKS = sorted(glob.glob("notebooks/*.ipynb"))


def _codigo(celda):
    """Código de la celda, con las líneas de IPython (`!` y `%`) cambiadas por `pass`."""
    lineas = []
    for linea in "".join(celda["source"]).splitlines():
        sin_sangria = linea.lstrip()
        if sin_sangria.startswith(("!", "%")):
            linea = linea[: len(linea) - len(sin_sangria)] + "pass"
        lineas.append(linea)
    return "\n".join(lineas)


def test_hay_notebooks():
    assert "notebooks/evaluacion.ipynb" in [n.replace("\\", "/") for n in NOTEBOOKS]


@pytest.mark.parametrize("ruta", NOTEBOOKS)
def test_las_celdas_de_codigo_no_tienen_errores_de_sintaxis(ruta):
    with open(ruta, encoding="utf-8") as archivo:
        celdas = json.load(archivo)["cells"]
    for i, celda in enumerate(celdas):
        if celda["cell_type"] == "code":
            try:
                ast.parse(_codigo(celda))
            except SyntaxError as error:
                pytest.fail(f"{ruta}, celda {i}: {error}")


def _salidas(celda):
    """Texto de las salidas de una celda ejecutada."""
    partes = []
    for salida in celda.get("outputs", []):
        if salida["output_type"] == "stream":
            partes.append("".join(salida["text"]))
        elif salida["output_type"] == "error":
            partes.append(f"{salida['ename']}: {salida['evalue']}")
    return "".join(partes)


def test_la_copia_ejecutada_de_la_evidencia_coincide_con_el_notebook_y_termino_bien():
    with open("notebooks/busqueda_segunda_entrega.ipynb", encoding="utf-8") as archivo:
        original = json.load(archivo)["cells"]
    with open("resultados/segunda_campana/busqueda_segunda_entrega_evidencia.ipynb", encoding="utf-8") as archivo:
        ejecutada = json.load(archivo)["cells"]
    assert len(ejecutada) == len(original)
    # El código es el del repositorio; solo cambia la tarea elegida en S1.
    for celda_o, celda_e in zip(original, ejecutada):
        lineas_o = "".join(celda_o["source"]).splitlines()
        lineas_e = "".join(celda_e["source"]).splitlines()
        distintas = [(a, b) for a, b in zip(lineas_o, lineas_e) if a != b]
        assert len(lineas_o) == len(lineas_e)
        assert all(a.startswith("TAREA = ") and b.startswith('TAREA = "evidencia"') for a, b in distintas)
    texto = "".join(_salidas(c) for c in ejecutada if c["cell_type"] == "code")
    assert not [s for c in ejecutada for s in c.get("outputs", []) if s["output_type"] == "error"]
    assert "generaciones nuevas: 0 (debe ser 0)" in texto
    assert "EVIDENCIA COMPLETA" in texto
    assert "AVISO" not in texto
