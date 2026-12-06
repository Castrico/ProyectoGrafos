"""Generic undirected graph with identified edges, built on adjacency lists (tasks A2, B1).

Representation
--------------
- ``_vertices``: dict {vertex_id: Vertice}            -> O(1) lookup by id.
- ``_aristas``:  dict {edge_id: Arista}               -> O(1) lookup by id.
- ``_adyacencia``: dict {vertex_id: [edge_id, ...]}   -> adjacency list per vertex.

Each edge is an object with its own identity, so two parallel edges between the same
pair of vertices (e.g. a road and a bridge) are different edges. Edges are never removed:
a destroyed bridge is only *disabled* (``habilitada = False``) and keeps all its data so it
can be rebuilt later (statement, section 3). Searches only see enabled edges.

Memory O(V + E). Adjacency lists are preferred to a matrix because the scenario graphs are
sparse (E is close to V) and the algorithms iterate neighbours, which costs O(deg(u)) here
instead of O(V) with a matrix.
"""

import math


class Vertice:
    """A position of the plane. ``props`` keeps scenario-specific data (type, radius...)."""

    __slots__ = ("id", "x", "y", "props")

    def __init__(self, id_vertice, x, y, props=None):
        self.id = id_vertice
        self.x = x
        self.y = y
        self.props = dict(props or {})

    @property
    def posicion(self):
        return (self.x, self.y)

    def __repr__(self):
        return f"Vertice({self.id!r}, {self.x}, {self.y})"


class Arista:
    """Undirected edge u--v with its own id, properties and an enabled flag."""

    __slots__ = ("id", "u", "v", "props", "habilitada")

    def __init__(self, id_arista, u, v, props=None):
        self.id = id_arista
        self.u = u
        self.v = v
        self.props = dict(props or {})
        self.habilitada = True

    def otro_extremo(self, w):
        """Return the endpoint that is not ``w``."""
        if w == self.u:
            return self.v
        if w == self.v:
            return self.u
        raise ValueError(f"vertex {w!r} is not an endpoint of edge {self.id!r}")

    def __repr__(self):
        estado = "on" if self.habilitada else "off"
        return f"Arista({self.id!r}, {self.u!r}-{self.v!r}, {estado})"


class Grafo:
    """Undirected multi-graph with identified edges."""

    def __init__(self, nombre="G"):
        self.nombre = nombre
        self._vertices = {}
        self._aristas = {}
        self._adyacencia = {}

    # ----- construction ------------------------------------------------------

    def agregar_vertice(self, id_vertice, x, y, **props):
        """Add a vertex. Raises ValueError if the id already exists. O(1)."""
        if id_vertice in self._vertices:
            raise ValueError(f"duplicated vertex id {id_vertice!r} in {self.nombre}")
        vertice = Vertice(id_vertice, x, y, props)
        self._vertices[id_vertice] = vertice
        self._adyacencia[id_vertice] = []
        return vertice

    def agregar_arista(self, id_arista, u, v, **props):
        """Add an undirected edge between existing vertices. O(1).

        Raises ValueError on a duplicated id, a missing endpoint or a self-loop.
        The JSON loader validates these cases first; the exceptions guard programming errors.
        """
        if id_arista in self._aristas:
            raise ValueError(f"duplicated edge id {id_arista!r} in {self.nombre}")
        for extremo in (u, v):
            if extremo not in self._vertices:
                raise ValueError(f"edge {id_arista!r} uses unknown vertex {extremo!r}")
        if u == v:
            raise ValueError(f"edge {id_arista!r} is a self-loop on {u!r}")
        arista = Arista(id_arista, u, v, props)
        self._aristas[id_arista] = arista
        self._adyacencia[u].append(id_arista)
        self._adyacencia[v].append(id_arista)
        return arista

    # ----- queries -----------------------------------------------------------

    def vertice(self, id_vertice):
        return self._vertices[id_vertice]

    def arista(self, id_arista):
        return self._aristas[id_arista]

    def tiene_vertice(self, id_vertice):
        return id_vertice in self._vertices

    def tiene_arista(self, id_arista):
        return id_arista in self._aristas

    def vertices(self):
        """All vertices in insertion order."""
        return list(self._vertices.values())

    def aristas(self):
        """All edges (enabled or not) in insertion order."""
        return list(self._aristas.values())

    def ids_vertices(self):
        return list(self._vertices.keys())

    def num_vertices(self):
        return len(self._vertices)

    def num_aristas(self):
        return len(self._aristas)

    def vecinos(self, u, filtro=None, incluir_inhabilitadas=False):
        """Return [(v, arista)] for the edges incident to ``u``. O(deg(u)).

        Disabled edges are skipped unless ``incluir_inhabilitadas`` is True.
        ``filtro(arista) -> bool`` can drop more edges (e.g. edges without motorbike time).
        """
        resultado = []
        for id_arista in self._adyacencia[u]:
            arista = self._aristas[id_arista]
            if not arista.habilitada and not incluir_inhabilitadas:
                continue
            if filtro is not None and not filtro(arista):
                continue
            resultado.append((arista.otro_extremo(u), arista))
        return resultado

    def grado(self, u):
        return len(self._adyacencia[u])

    # ----- updates -----------------------------------------------------------

    def set_habilitada(self, id_arista, habilitada):
        """Enable or disable an edge without losing its data. Returns True if it changed."""
        arista = self._aristas[id_arista]
        cambio = arista.habilitada != bool(habilitada)
        arista.habilitada = bool(habilitada)
        return cambio

    # ----- geometry ----------------------------------------------------------

    def distancia(self, a, b):
        """Euclidean distance between two vertices of this graph."""
        va = self._vertices[a]
        vb = self._vertices[b]
        return math.hypot(va.x - vb.x, va.y - vb.y)

    def punto_medio(self, id_arista):
        arista = self._aristas[id_arista]
        vu = self._vertices[arista.u]
        vv = self._vertices[arista.v]
        return ((vu.x + vv.x) / 2.0, (vu.y + vv.y) / 2.0)

    def __repr__(self):
        return f"Grafo({self.nombre!r}, V={len(self._vertices)}, E={len(self._aristas)})"
