"""Piezas de la segunda campaña con el modelo real (D23 a D25), probadas en local.

El notebook `notebooks/busqueda_segunda_entrega.ipynb` solo las llama.
"""

import csv
import json
import os

from busqueda_prompt.contratos import RANURAS, clave_config


def configs_de_historiales(rutas_historial):
    """Configuraciones distintas evaluadas en los historiales, con la primera precisión vista.

    Devuelve un dict {clave_config: (config, precision)} en el orden en que aparecen.
    """
    vistas = {}
    for ruta in rutas_historial:
        with open(ruta, encoding="utf-8", newline="") as archivo:
            for fila in csv.DictReader(archivo):
                if fila["config"]:
                    config = json.loads(fila["config"])
                    vistas.setdefault(clave_config(config), (config, float(fila["precision"])))
    return vistas


def subcatalogo(rutas_historial, por_ranura, ranuras=RANURAS):
    """Las `por_ranura` mejores opciones de cada ranura según la mayor precisión observada (D24).

    Un empate se rompe a favor del índice menor. Cada lista queda ordenada de mejor a peor,
    que es el orden en que la recorre el backtracking: así encuentra pronto una buena cota.
    """
    mejor = {r: {} for r in ranuras}
    for config, precision in configs_de_historiales(rutas_historial).values():
        for r in ranuras:
            opcion = config[r]
            mejor[r][opcion] = max(mejor[r].get(opcion, 0.0), precision)
    resultado = {}
    for r in ranuras:
        orden = sorted(mejor[r].items(), key=lambda t: (-t[1], t[0]))
        if len(orden) < por_ranura:
            raise ValueError(f"la ranura {r} solo tiene {len(orden)} opciones observadas")
        resultado[r] = [opcion for opcion, _ in orden[:por_ranura]]
    return resultado


def matriz_por_instancia(oraculo, configs, instancias, semilla, ruta_salida):
    """Escribe un CSV con el acierto (0 o 1) de cada configuración en cada instancia.

    Usa `oraculo.evaluar`: con configuraciones ya evaluadas, sale del caché sin generar.
    Una fila por (config, instancia). Devuelve cuántas filas escribió.
    """
    filas = 0
    with open(ruta_salida, "w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(["config", "id", "acierto"])
        for config in configs:
            resultado = oraculo.evaluar(config, instancias, semilla)
            fallidas = {t["id"] for t in resultado.trazas}
            for instancia in instancias:
                escritor.writerow([clave_config(config), instancia["id"],
                                   0 if instancia["id"] in fallidas else 1])
                filas += 1
    return filas


def leer_matriz(ruta):
    """Lee el CSV de `matriz_por_instancia`: {clave_config: {id: acierto}}."""
    matriz = {}
    with open(ruta, encoding="utf-8", newline="") as archivo:
        for fila in csv.DictReader(archivo):
            instancia = fila["id"]
            instancia = int(instancia) if instancia.lstrip("-").isdigit() else instancia
            matriz.setdefault(fila["config"], {})[instancia] = int(fila["acierto"])
    return matriz


def escribir_entrega(carpeta, algoritmo, config, semana, grupo="ADAG1"):
    """Escribe `<carpeta>/<algoritmo>/entrega.json` (D19) y lo valida al releerlo."""
    from busqueda_prompt.entrega import cargar_entrega

    destino = os.path.join(carpeta, algoritmo)
    os.makedirs(destino, exist_ok=True)
    ruta = os.path.join(destino, "entrega.json")
    entrega = {"grupo": grupo, "semana": semana,
               "config": {r: config[r] for r in (*RANURAS, "temperatura")}}
    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump(entrega, archivo, ensure_ascii=False)
        archivo.write("\n")
    return cargar_entrega(ruta)
