"""Helpers shared by Samuel's tests: build graphs straight from a scenario dict.

This is NOT the JSON loader (D1, Yeferson): it does no validation and exists only so the
algorithm tests can use the same dict format described in docs/CONTRATO_JSON.md.
"""

import json
import os

from grafos.grafo_elevado import GrafoElevado
from grafos.grafo_laberinto import GrafoLaberinto

DATOS = os.path.join(os.path.dirname(__file__), "datos")


def cargar_dict(nombre):
    with open(os.path.join(DATOS, nombre), encoding="utf-8") as f:
        return json.load(f)


def construir_ge(datos_ge):
    ge = GrafoElevado()
    for v in datos_ge["vertices"]:
        props = {k: val for k, val in v.items() if k not in ("id", "x", "y")}
        ge.agregar_vertice(v["id"], v["x"], v["y"], **props)
    for a in datos_ge["aristas"]:
        props = {k: val for k, val in a.items() if k not in ("id", "u", "v")}
        ge.agregar_arista(a["id"], a["u"], a["v"], **props)
    return ge


def construir_gm(datos_gm):
    gm = GrafoLaberinto(datos_gm["entrada"], datos_gm["salida"])
    for v in datos_gm["vertices"]:
        gm.agregar_vertice(v["id"], v["x"], v["y"])
    for c in datos_gm["corredores"]:
        gm.agregar_arista(c["id"], c["u"], c["v"], longitud=c["longitud"], velocidad=c["velocidad"])
    return gm


def construir(datos):
    return construir_ge(datos["grafo_elevado"]), construir_gm(datos["grafo_laberinto"])
