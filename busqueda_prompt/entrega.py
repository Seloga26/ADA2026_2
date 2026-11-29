"""Lectura y validación de `entrega.json` y de los datos de evaluación."""

import json

from busqueda_prompt.contratos import OPCIONES_POR_RANURA, RANURAS, TEMPERATURAS


def validar_entrega(entrega):
    """Lanza ValueError si `entrega.json` no cumple el formato del proyecto."""
    faltan = {"grupo", "config", "semana"} - set(entrega)
    if faltan:
        raise ValueError(f"faltan campos: {sorted(faltan)}")
    if not isinstance(entrega["grupo"], str) or not entrega["grupo"]:
        raise ValueError("grupo debe ser un texto no vacío")
    semana = entrega["semana"]
    if not isinstance(semana, int) or isinstance(semana, bool) or semana <= 0:
        raise ValueError("semana debe ser un entero positivo")

    config = entrega["config"]
    esperadas = {*RANURAS, "temperatura"}
    if not isinstance(config, dict) or set(config) != esperadas:
        raise ValueError(f"config debe traer exactamente {sorted(esperadas)}")
    for ranura in RANURAS:
        indice = config[ranura]
        if not isinstance(indice, int) or isinstance(indice, bool):
            raise ValueError(f"{ranura} debe ser un entero")
        if not 0 <= indice < OPCIONES_POR_RANURA:
            raise ValueError(f"{ranura} fuera de rango: {indice}")
    if config["temperatura"] not in TEMPERATURAS:
        raise ValueError(f"temperatura no admitida: {config['temperatura']}")
    return entrega


def cargar_entrega(ruta):
    with open(ruta, encoding="utf-8") as archivo:
        return validar_entrega(json.load(archivo))


def cargar_instancias(ruta):
    """Lee una lista JSON de instancias, con el formato de `datos_visibles.json`."""
    with open(ruta, encoding="utf-8") as archivo:
        instancias = json.load(archivo)
    if not isinstance(instancias, list) or not instancias:
        raise ValueError("el archivo debe traer una lista de instancias")
    for campo in ("id", "prompt", "ids", "kwargs"):
        if any(campo not in x for x in instancias):
            raise ValueError(f"hay instancias sin el campo {campo!r}")
    return instancias


CARPETAS_ENTREGA = ("primera-entrega", "segunda-entrega")


def buscar_entregas(raiz, carpeta="segunda-entrega"):
    """Entregas de una carpeta, una por algoritmo: `<carpeta>/<algoritmo>/entrega.json` (D19).

    Devuelve una lista de (algoritmo, ruta, entrega) ordenada por algoritmo. Cada archivo
    se valida; uno inválido lanza ValueError con su ruta.
    """
    import os

    base = os.path.join(raiz, carpeta)
    if not os.path.isdir(base):
        return []
    entregas = []
    for algoritmo in sorted(os.listdir(base)):
        ruta = os.path.join(base, algoritmo, "entrega.json")
        if os.path.isfile(ruta):
            try:
                entregas.append((algoritmo, ruta, cargar_entrega(ruta)))
            except ValueError as error:
                raise ValueError(f"{ruta}: {error}") from error
    return entregas
