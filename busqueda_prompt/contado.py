"""Cuenta las generaciones nuevas de un oráculo y aplica el presupuesto B."""

import csv
import json
import os
from collections import Counter

from busqueda_prompt.contratos import PresupuestoAgotado, Resultado, clave_config


class OraculoContado:
    """Envuelve un oráculo sin tocar su interior.

    Una generación es nueva si (config, instancia, semilla) no se había pedido.
    Las repetidas no se cobran, igual que en el caché del oráculo real.
    `presupuesto=None` cuenta sin limitar.

    Con `ruta_registro`, el registro de lo ya cobrado vive en un archivo (una línea JSON
    por generación) y no solo en memoria. Varias ejecuciones, arranques o sesiones que
    usan el mismo archivo comparten un único contador, y el límite B se aplica sobre el
    total. Las generaciones se anotan y se fuerzan a disco *antes* de consultar al
    oráculo: si la sesión se corta a mitad de un lote, lo pedido ya quedó cobrado. El
    error posible es cobrar de más, nunca de menos.
    """

    def __init__(self, oraculo, presupuesto=None, ruta_registro=None):
        if presupuesto is not None and presupuesto < 0:
            raise ValueError("el presupuesto no puede ser negativo")
        self.oraculo = oraculo
        self.presupuesto = presupuesto
        self.ruta_registro = ruta_registro
        self.consultas = 0
        self.asignacion = Counter()
        self._vistas = set()
        if ruta_registro is not None:
            for clave, instancia, semilla in leer_registro(ruta_registro):
                self._anotar_en_memoria({(clave, instancia, semilla)})

    def _anotar_en_memoria(self, nuevas):
        nuevas = set(nuevas) - self._vistas
        self._vistas |= nuevas
        self.consultas += len(nuevas)
        for clave, _, _ in nuevas:
            self.asignacion[clave] += 1

    def evaluar(self, config, instancias, semilla=1) -> Resultado:
        """Evalúa solo si todo el lote cabe en el presupuesto restante."""
        clave = clave_config(config)
        nuevas = {(clave, x["id"], semilla) for x in instancias} - self._vistas
        if self.presupuesto is not None and self.consultas + len(nuevas) > self.presupuesto:
            raise PresupuestoAgotado(
                f"faltan {self.consultas + len(nuevas) - self.presupuesto} consultas"
            )
        if self.ruta_registro is not None and nuevas:
            escribir_registro(self.ruta_registro, nuevas)
        self._anotar_en_memoria(nuevas)
        return self.oraculo.evaluar(config, instancias, semilla)


def leer_registro(ruta):
    """Ternas (clave, instancia, semilla) de un registro; ignora una última línea cortada."""
    if not os.path.exists(ruta):
        return []
    ternas = []
    with open(ruta, encoding="utf-8") as archivo:
        for linea in archivo:
            try:
                clave, instancia, semilla = json.loads(linea)
            except (ValueError, TypeError):
                continue  # línea incompleta: la sesión se cortó mientras se escribía
            ternas.append((clave, instancia, semilla))
    return ternas


def escribir_registro(ruta, ternas):
    """Agrega las ternas al registro y fuerza la escritura a disco.

    Si un corte dejó la última línea sin terminar, primero cierra esa línea: así queda sola,
    `leer_registro` la ignora y la primera terna nueva no se pega a ella. Ignorarla es lo
    correcto, porque la escritura se cortó antes de consultar al oráculo y esa terna nunca
    se generó.
    """
    cortada = False
    if os.path.exists(ruta) and os.path.getsize(ruta) > 0:
        with open(ruta, "rb") as previo:
            previo.seek(-1, os.SEEK_END)
            cortada = previo.read(1) != b"\n"
    with open(ruta, "a", encoding="utf-8") as archivo:
        if cortada:
            archivo.write("\n")
        for terna in sorted(ternas, key=lambda t: (t[0], str(t[1]), t[2])):
            archivo.write(json.dumps(list(terna), ensure_ascii=False) + "\n")
        archivo.flush()
        os.fsync(archivo.fileno())


def sembrar_registro(ruta, rutas_historial, ids_instancias, semilla):
    """Anota en el registro lo que ya generó una campaña anterior, según sus historiales.

    Cada configuración de los historiales (CSV de `coordenadas`) se evaluó sobre todas las
    instancias de `ids_instancias` con `semilla`. Devuelve cuántas ternas nuevas anotó;
    las que ya estaban en el registro no se repiten.
    """
    ya = set(leer_registro(ruta))
    ternas = set()
    for ruta_csv in rutas_historial:
        with open(ruta_csv, encoding="utf-8", newline="") as archivo:
            for fila in csv.DictReader(archivo):
                if fila["config"]:
                    clave = clave_config(json.loads(fila["config"]))
                    ternas |= {(clave, i, semilla) for i in ids_instancias}
    nuevas = ternas - ya
    if nuevas:
        escribir_registro(ruta, nuevas)
    return len(nuevas)
