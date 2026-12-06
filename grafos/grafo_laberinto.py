"""Maze graph G_M: corridors used by the enemy convoy (task B1).

Edge props: ``longitud`` l(e) and ``velocidad`` v(e). Travel time t(e) = l(e) / v(e).
Corridors are never destroyed (statement, section 3); only their *cost* changes with danger.
"""

from grafos.grafo import Grafo


class GrafoLaberinto(Grafo):
    def __init__(self, entrada=None, salida=None):
        super().__init__("G_M")
        self.entrada = entrada
        self.salida = salida

    def agregar_arista(self, id_arista, u, v, **props):
        if props.get("longitud", 0) <= 0 or props.get("velocidad", 0) <= 0:
            raise ValueError(f"corridor {id_arista!r} needs positive longitud and velocidad")
        return super().agregar_arista(id_arista, u, v, **props)

    @staticmethod
    def tiempo(arista):
        """t(e) = l(e) / v(e)."""
        return arista.props["longitud"] / arista.props["velocidad"]

    def posicion_en(self, id_arista, desde, fraccion):
        """Point at ``fraccion`` (0..1) of a corridor, walking from vertex ``desde``."""
        arista = self.arista(id_arista)
        hasta = arista.otro_extremo(desde)
        a = self.vertice(desde)
        b = self.vertice(hasta)
        return (a.x + (b.x - a.x) * fraccion, a.y + (b.y - a.y) * fraccion)
