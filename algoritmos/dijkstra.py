"""Shortest paths with Dijkstra and a generic weight function (task B4).

The same code serves every search of the project by changing the weight function:
- soldiers on foot:   peso = edge.tiempo_pie        (None when walking is not allowed)
- soldiers by moto:   peso = edge.tiempo_moto
- enemy convoy:       peso = w(e) = t(e) + alpha * P(e)   (see algoritmos/peligro.py)

``peso(arista)`` must return a non-negative number, or None to mark the edge as unusable.
Disabled edges are never used (Grafo.vecinos skips them).

Complexity with the binary MinHeap and lazy deletion: O((V + E) log V) time, O(V + E) memory.

Determinism: the heap orders entries by (distance, vertex id) and a label only changes on a
strict improvement, so equal-cost paths are always resolved the same way.
"""

from grafos.min_heap import MinHeap


class Ruta:
    """A path: ordered vertex ids, the edge ids between them and the total cost."""

    __slots__ = ("vertices", "aristas", "costo")

    def __init__(self, vertices, aristas, costo):
        self.vertices = list(vertices)
        self.aristas = list(aristas)
        self.costo = costo

    @property
    def origen(self):
        return self.vertices[0]

    @property
    def destino(self):
        return self.vertices[-1]

    def primer_paso(self):
        """(next vertex, edge id) of the first move, or None for an empty route."""
        if len(self.vertices) < 2:
            return None
        return self.vertices[1], self.aristas[0]

    def __repr__(self):
        return f"Ruta({' -> '.join(map(str, self.vertices))}, costo={self.costo:.3f})"


def dijkstra_arbol(grafo, origen, peso, filtro=None, excluidos=()):
    """Run Dijkstra from ``origen`` over the whole reachable graph.

    Returns (dist, previo): ``dist[v]`` is the minimum cost from origen to v and
    ``previo[v] = (u, edge_id)`` is the last step of that path (shortest-path tree).
    Vertices in ``excluidos`` are treated as if they did not exist.
    """
    if not grafo.tiene_vertice(origen):
        raise KeyError(origen)
    excluidos = set(excluidos)
    dist = {origen: 0.0}
    previo = {origen: None}
    cerrados = set()
    heap = MinHeap()
    heap.push((0.0, origen))
    while not heap.esta_vacio():
        d, u = heap.pop()
        if u in cerrados:
            continue  # stale entry left by lazy deletion
        cerrados.add(u)
        for v, arista in grafo.vecinos(u, filtro):
            if v in excluidos or v in cerrados:
                continue
            w = peso(arista)
            if w is None:
                continue
            if w < 0:
                raise ValueError(f"negative weight on edge {arista.id!r}")
            nueva = d + w
            if v not in dist or nueva < dist[v]:
                dist[v] = nueva
                previo[v] = (u, arista.id)
                heap.push((nueva, v))
    return dist, previo


def reconstruir_ruta(previo, dist, origen, destino):
    """Walk the predecessor tree back from destino. O(path length)."""
    if destino not in dist:
        return None
    vertices = [destino]
    aristas = []
    actual = destino
    while actual != origen:
        u, id_arista = previo[actual]
        aristas.append(id_arista)
        vertices.append(u)
        actual = u
    vertices.reverse()
    aristas.reverse()
    return Ruta(vertices, aristas, dist[destino])


def dijkstra(grafo, origen, destino, peso, filtro=None):
    """Minimum-cost route from origen to destino, or None if unreachable."""
    if not grafo.tiene_vertice(destino):
        return None
    dist, previo = dijkstra_arbol(grafo, origen, peso, filtro)
    return reconstruir_ruta(previo, dist, origen, destino)


def mejor_ruta_con_primer_paso_distinto(grafo, origen, destino, peso, evitar, filtro=None):
    """Best route from origen to destino whose first move does NOT go to vertex ``evitar``.

    Used by the convoy's no-backtracking rule (statement, section 6). Idea:
    1. Run ONE Dijkstra from ``destino`` with ``origen`` excluded. Because the graph is
       undirected and weights are symmetric, dist_t[v] is the cheapest cost from v to the
       exit without passing again through the current vertex (so the alternative cannot
       sneak back through it).
    2. For every usable edge origen -> v with v != evitar, the candidate cost is
       peso(e) + dist_t[v]. Pick the minimum; ties by (cost, edge id).
    Complexity: one Dijkstra plus O(deg(origen)) => O((V + E) log V).
    Returns a Ruta or None if no such alternative exists.
    """
    if origen == destino:
        return None
    dist_t, previo_t = dijkstra_arbol(grafo, destino, peso, filtro, excluidos={origen})
    mejor = None
    for v, arista in grafo.vecinos(origen, filtro):
        if v == evitar or v not in dist_t:
            continue
        w = peso(arista)
        if w is None:
            continue
        clave = (w + dist_t[v], arista.id)
        if mejor is None or clave < mejor[0]:
            mejor = (clave, v, arista.id)
    if mejor is None:
        return None
    (costo, _), v, id_arista = mejor
    # previo_t is a tree rooted at destino: following it from v walks towards the exit.
    vertices = [origen, v]
    aristas = [id_arista]
    actual = v
    while actual != destino:
        siguiente, id_e = previo_t[actual]
        vertices.append(siguiente)
        aristas.append(id_e)
        actual = siguiente
    return Ruta(vertices, aristas, costo)
