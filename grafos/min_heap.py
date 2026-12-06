"""Binary min-heap written from scratch (task A2).

The project forbids the standard heap module, so priority queues (Dijkstra, Prim, event queue) use this class.
Items are compared with the normal Python ordering, so callers push tuples such as
(cost, tie_break, payload) to get deterministic tie-breaking.

Complexity: push O(log n), pop O(log n), peek O(1), len O(1).
"""


class MinHeap:
    """Array-backed binary heap: the parent of index i is (i - 1) // 2."""

    def __init__(self):
        self._datos = []

    def __len__(self):
        return len(self._datos)

    def esta_vacio(self):
        return not self._datos

    def push(self, item):
        """Insert an item and restore the heap property by sifting it up."""
        self._datos.append(item)
        self._subir(len(self._datos) - 1)

    def peek(self):
        """Return the smallest item without removing it."""
        if not self._datos:
            raise IndexError("peek from empty heap")
        return self._datos[0]

    def pop(self):
        """Remove and return the smallest item."""
        if not self._datos:
            raise IndexError("pop from empty heap")
        raiz = self._datos[0]
        ultimo = self._datos.pop()
        if self._datos:
            # Move the last leaf to the root and sift it down.
            self._datos[0] = ultimo
            self._bajar(0)
        return raiz

    def _subir(self, i):
        datos = self._datos
        while i > 0:
            padre = (i - 1) // 2
            if datos[i] < datos[padre]:
                datos[i], datos[padre] = datos[padre], datos[i]
                i = padre
            else:
                break

    def _bajar(self, i):
        datos = self._datos
        n = len(datos)
        while True:
            izq = 2 * i + 1
            der = izq + 1
            menor = i
            if izq < n and datos[izq] < datos[menor]:
                menor = izq
            if der < n and datos[der] < datos[menor]:
                menor = der
            if menor == i:
                return
            datos[i], datos[menor] = datos[menor], datos[i]
            i = menor
