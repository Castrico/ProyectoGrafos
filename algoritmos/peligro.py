"""Danger estimation and convoy edge weight w(e) (task C2, statement section 6).

    D(q) = sum(d_s * f_s) for every soldier s whose effective range reaches point q
    P(e) = mean(D(start), D(middle), D(end)) * t(e)
    w(e) = t(e) + alpha * P(e)

The artillery counts once per soldier here even though its real attack hits several
machines. All functions are pure: they read the graph and the active defences and never
modify them, so they are tested without Pygame.
"""

import math

from dominio.constantes import ALCANCE_BASE, DANO_SOLDADO, FRECUENCIA_ATAQUE


def alcance_efectivo(tipo, altura_z, beta):
    """R_ef = R_base * (1 + beta * z)."""
    return ALCANCE_BASE[tipo] * (1.0 + beta * altura_z)


class DefensaActiva:
    """Read-only view of a soldier that can attack: where it is and what it does."""

    __slots__ = ("id", "tipo", "x", "y", "alcance", "dano", "frecuencia")

    def __init__(self, id_soldado, tipo, x, y, alcance):
        self.id = id_soldado
        self.tipo = tipo
        self.x = x
        self.y = y
        self.alcance = alcance
        self.dano = DANO_SOLDADO[tipo]
        self.frecuencia = FRECUENCIA_ATAQUE[tipo]

    def alcanza(self, punto):
        return math.hypot(punto[0] - self.x, punto[1] - self.y) <= self.alcance + 1e-9


def tasa_dano(punto, defensas):
    """D(q): estimated damage per second at point q. O(S) with S active soldiers."""
    return sum(d.dano * d.frecuencia for d in defensas if d.alcanza(punto))


def peligro_corredor(grafo_m, arista, defensas):
    """P(e) for one corridor. Returns (P, [D_start, D_mid, D_end])."""
    a = grafo_m.vertice(arista.u)
    b = grafo_m.vertice(arista.v)
    puntos = ((a.x, a.y), ((a.x + b.x) / 2.0, (a.y + b.y) / 2.0), (b.x, b.y))
    tasas = [tasa_dano(p, defensas) for p in puntos]
    promedio = sum(tasas) / 3.0
    return promedio * grafo_m.tiempo(arista), tasas


def calcular_pesos(grafo_m, defensas, alfa):
    """Compute w(e) for every corridor at once. O(E * S).

    Returns {edge_id: (w, t, P)} so the GUI can explain why a route was chosen.
    """
    pesos = {}
    for arista in grafo_m.aristas():
        t = grafo_m.tiempo(arista)
        p, _ = peligro_corredor(grafo_m, arista, defensas)
        pesos[arista.id] = (t + alfa * p, t, p)
    return pesos


def funcion_peso_convoy(grafo_m, defensas, alfa):
    """Weight function for Dijkstra, computed once per decision (cached dict lookup)."""
    pesos = calcular_pesos(grafo_m, defensas, alfa)
    return (lambda arista: pesos[arista.id][0]), pesos
