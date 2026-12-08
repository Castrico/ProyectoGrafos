"""Minimum spanning tree of the base component of G_E with Prim's algorithm (task B3).

Statement, section 4: the tree is built only on the connected component of G_E that
contains the base, using the walking time as weight. Positions outside that component cannot
be selected as towers. The tree is a planning reference: it NEVER removes edges from the graph.

Decisions (contract D-1, D-7):
- Prim from the base with the project's MinHeap (no heapq).
- Only enabled edges with ``tiempo_pie`` take part (an edge without walking time does not
  allow walking, so it has no MST weight). Vertices reachable only by motorbike are outside.
- Tie-break between equal weights: (weight, edge id). With unique edge ids the order is
  total, so equivalent minimum trees always produce the same tree.

D_T(B, p) is the sum of walking times from the base to p following the tree (not the shortest
path of G_E: the tree path can be longer than Dijkstra's path).

Complexity: every enabled edge enters the heap at most twice -> O(E log E) = O(E log V) time,
O(V + E) memory.
"""

from grafos.grafo_elevado import GrafoElevado, PIE
from grafos.min_heap import MinHeap


class ArbolExpansion:
    """Result of Prim: the tree edges, the parent of each vertex and D_T(root, v).

    raiz       -- root vertex (the base).
    aristas    -- edge ids in the order Prim added them.
    padre      -- {vertex: (parent vertex, edge id)}; the root maps to None.
    dist_arbol -- {vertex: D_T(root, vertex)}; the root is 0.
    peso_total -- sum of the weights of the tree edges.
    """

    def __init__(self, raiz):
        self.raiz = raiz
        self.aristas = []
        self.padre = {raiz: None}
        self.dist_arbol = {raiz: 0.0}
        self.peso_total = 0.0

    @property
    def vertices(self):
        """Vertices of the base component (every vertex the tree reaches)."""
        return set(self.padre)

    def contiene(self, v):
        return v in self.padre

    def camino_desde_raiz(self, v):
        """Vertices from the root to v following the tree, or None if v is outside. O(depth)."""
        if v not in self.padre:
            return None
        camino = [v]
        while self.padre[camino[-1]] is not None:
            camino.append(self.padre[camino[-1]][0])
        camino.reverse()
        return camino

    def __repr__(self):
        return f"ArbolExpansion(raiz={self.raiz!r}, V={len(self.padre)}, peso={self.peso_total:.2f})"


def mst(grafo, origen, peso):
    """Prim's MST of the component of ``origen``.

    ``peso(arista)`` returns a non-negative number, or None when the edge cannot be used.
    Disabled edges are skipped by Grafo.vecinos. The graph is not modified.
    """
    if not grafo.tiene_vertice(origen):
        raise KeyError(origen)
    arbol = ArbolExpansion(origen)
    heap = MinHeap()
    _empujar_vecinos(grafo, origen, peso, arbol, heap)
    while not heap.esta_vacio():
        w, id_arista, u, v = heap.pop()
        if v in arbol.padre:
            continue  # both ends already in the tree: this edge would close a cycle
        arbol.padre[v] = (u, id_arista)
        arbol.dist_arbol[v] = arbol.dist_arbol[u] + w
        arbol.aristas.append(id_arista)
        arbol.peso_total += w
        _empujar_vecinos(grafo, v, peso, arbol, heap)
    return arbol


def _empujar_vecinos(grafo, u, peso, arbol, heap):
    for v, arista in grafo.vecinos(u):
        if v in arbol.padre:
            continue
        w = peso(arista)
        if w is None:
            continue
        if w < 0:
            raise ValueError(f"negative weight on edge {arista.id!r}")
        # Heap entries: (weight, edge id, from, to). The edge id breaks ties deterministically.
        heap.push((w, arista.id, u, v))


def mst_elevado(ge):
    """MST of G_E from its base, weighted by walking time (the planning tree T_E)."""
    return mst(ge, ge.base, GrafoElevado.peso_medio(PIE))
