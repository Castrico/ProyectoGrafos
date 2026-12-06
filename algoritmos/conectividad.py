"""Connectivity queries with breadth-first search (task B2).

Only enabled edges are followed (Grafo.vecinos skips disabled ones), so a destroyed bridge
splits a component until it is rebuilt.
"""

from grafos.cola import Cola


def componente_conexa(grafo, origen, filtro=None):
    """Return the set of vertex ids reachable from ``origen``. O(V + E).

    ``filtro(arista) -> bool`` restricts the edges, e.g. only edges with walking time.
    """
    if not grafo.tiene_vertice(origen):
        raise KeyError(origen)
    visitados = {origen}
    pendientes = Cola([origen])
    while not pendientes.esta_vacia():
        u = pendientes.desencolar()
        for v, _arista in grafo.vecinos(u, filtro):
            if v not in visitados:
                visitados.add(v)
                pendientes.encolar(v)
    return visitados


def existe_camino(grafo, origen, destino, filtro=None):
    """True if ``destino`` is reachable from ``origen``. O(V + E)."""
    if not grafo.tiene_vertice(destino):
        return False
    return destino in componente_conexa(grafo, origen, filtro)
