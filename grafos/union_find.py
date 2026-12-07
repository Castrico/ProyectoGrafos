"""Disjoint-set union (Union-Find) with path compression and union by rank (task A2).

Used to check connectivity or by a Kruskal MST. With both optimisations every
operation costs O(alpha(n)) amortised, where alpha is the inverse Ackermann function
(at most 4 for any practical n).
"""


class UnionFind:
    def __init__(self, elementos=()):
        self._padre = {}
        self._rango = {}
        self._componentes = 0
        for elemento in elementos:
            self.agregar(elemento)

    @property
    def componentes(self):
        """Number of disjoint sets."""
        return self._componentes

    def agregar(self, x):
        """Create the singleton set {x}; ignored if x already exists."""
        if x not in self._padre:
            self._padre[x] = x
            self._rango[x] = 0
            self._componentes += 1

    def encontrar(self, x):
        """Return the representative of x's set, compressing the path on the way."""
        raiz = x
        while self._padre[raiz] != raiz:
            raiz = self._padre[raiz]
        # Second pass: point every visited node straight at the root.
        while self._padre[x] != raiz:
            siguiente = self._padre[x]
            self._padre[x] = raiz
            x = siguiente
        return raiz

    def unir(self, a, b):
        """Merge the sets of a and b. Return False if they were already together."""
        ra = self.encontrar(a)
        rb = self.encontrar(b)
        if ra == rb:
            return False
        # Union by rank: hang the shorter tree below the taller one.
        if self._rango[ra] < self._rango[rb]:
            ra, rb = rb, ra
        self._padre[rb] = ra
        if self._rango[ra] == self._rango[rb]:
            self._rango[ra] += 1
        self._componentes -= 1
        return True

    def conectados(self, a, b):
        return self.encontrar(a) == self.encontrar(b)
