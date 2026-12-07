"""Logical clock and timed event queue (task A4, statement section 11).

The clock measures simulated seconds and is independent of the drawing frame rate:
the GUI calls Motor.avanzar(dt) with real elapsed time (possibly scaled) and the engine
advances in fixed logical steps.

ColaEventos is a priority queue on a MinHeap ordered by (time, priority, sequence):
- time      -- when the event fires;
- priority  -- resolves events at the same instant (lower first);
- sequence  -- insertion counter, makes the order total and deterministic (FIFO).
Insert and extract cost O(log n).
"""

from dominio.constantes import EPSILON_TIEMPO
from grafos.min_heap import MinHeap

# Priorities for simultaneous events. Rebuilt bridges and arrivals go first so the
# combat and the convoy decision of that same instant already see the new state.
PRIORIDAD_INFRAESTRUCTURA = 0
PRIORIDAD_LLEGADA = 1
PRIORIDAD_GENERAL = 5


class RelojLogico:
    def __init__(self):
        self._tiempo = 0.0

    @property
    def tiempo(self):
        return self._tiempo

    def avanzar_a(self, tiempo):
        if tiempo + EPSILON_TIEMPO < self._tiempo:
            raise ValueError("the logical clock cannot go backwards")
        self._tiempo = tiempo


class EventoProgramado:
    """A callback that must run at a given logical time."""

    __slots__ = ("tiempo", "prioridad", "secuencia", "accion", "descripcion", "cancelado")

    def __init__(self, tiempo, prioridad, secuencia, accion, descripcion):
        self.tiempo = tiempo
        self.prioridad = prioridad
        self.secuencia = secuencia
        self.accion = accion
        self.descripcion = descripcion
        self.cancelado = False

    def __lt__(self, otro):
        return (self.tiempo, self.prioridad, self.secuencia) < (
            otro.tiempo,
            otro.prioridad,
            otro.secuencia,
        )

    def __repr__(self):
        return f"EventoProgramado({self.tiempo:.2f}s, {self.descripcion!r})"


class ColaEventos:
    def __init__(self):
        self._heap = MinHeap()
        self._secuencia = 0

    def __len__(self):
        return len(self._heap)

    def programar(self, tiempo, accion, descripcion="", prioridad=PRIORIDAD_GENERAL):
        """Schedule ``accion(tiempo)`` to run at ``tiempo``. Returns the event (to cancel it)."""
        evento = EventoProgramado(tiempo, prioridad, self._secuencia, accion, descripcion)
        self._secuencia += 1
        self._heap.push(evento)
        return evento

    def proximo_tiempo(self):
        while not self._heap.esta_vacio() and self._heap.peek().cancelado:
            self._heap.pop()
        return None if self._heap.esta_vacio() else self._heap.peek().tiempo

    def extraer_hasta(self, tiempo):
        """Yield, in order, every non-cancelled event with time <= ``tiempo``.

        It is a generator on purpose: an action may schedule a new event for the same
        instant and it will still be returned in this same pass.
        """
        while True:
            siguiente = self.proximo_tiempo()
            if siguiente is None or siguiente > tiempo + EPSILON_TIEMPO:
                return
            yield self._heap.pop()
