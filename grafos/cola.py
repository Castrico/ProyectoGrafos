"""FIFO queue implemented as a singly linked list (task A2).

The project avoids the standard double-ended queue; BFS and the soldier waiting lists use this class.
Complexity: encolar O(1), desencolar O(1), len O(1).
"""


class _Nodo:
    __slots__ = ("valor", "siguiente")

    def __init__(self, valor):
        self.valor = valor
        self.siguiente = None


class Cola:
    """Queue with head and tail pointers, so both ends are O(1)."""

    def __init__(self, elementos=()):
        self._cabeza = None
        self._cola = None
        self._tamano = 0
        for elemento in elementos:
            self.encolar(elemento)

    def __len__(self):
        return self._tamano

    def esta_vacia(self):
        return self._tamano == 0

    def encolar(self, valor):
        """Append at the tail."""
        nodo = _Nodo(valor)
        if self._cola is None:
            self._cabeza = nodo
        else:
            self._cola.siguiente = nodo
        self._cola = nodo
        self._tamano += 1

    def desencolar(self):
        """Remove and return the head element."""
        if self._cabeza is None:
            raise IndexError("desencolar from empty queue")
        nodo = self._cabeza
        self._cabeza = nodo.siguiente
        if self._cabeza is None:
            self._cola = None
        self._tamano -= 1
        return nodo.valor

    def frente(self):
        """Return the head element without removing it."""
        if self._cabeza is None:
            raise IndexError("frente of empty queue")
        return self._cabeza.valor

    def __iter__(self):
        nodo = self._cabeza
        while nodo is not None:
            yield nodo.valor
            nodo = nodo.siguiente
