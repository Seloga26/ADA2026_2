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
