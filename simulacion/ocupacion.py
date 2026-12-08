"""Tower occupation with reservations (task D3, statement sections 5, 7, 9 and 11).

Each selected tower holds at most CAPACIDAD_TORRE soldiers counting BOTH the soldiers present
and the confirmed reservations of soldiers on their way. Reserving when an order is accepted
(and not when the soldier arrives) is what prevents two trips or two flights from overfilling
the same tower: the second order already sees the first one's reservation.

Invariant: 0 <= ocupantes + reservas <= CAPACIDAD_TORRE for every tower.
All operations are O(1) (set and counter per tower).
"""

from dominio.constantes import CAPACIDAD_TORRE


class OcupacionTorre:
    """Occupants and reservations of every selected tower."""

    def __init__(self, torres):
        self._ocupantes = {t: set() for t in torres}
        self._reservas = {t: 0 for t in torres}

    def es_torre(self, vertice):
        return vertice in self._ocupantes

    def torres(self):
        return sorted(self._ocupantes)

    def ocupantes(self, torre):
        return sorted(self._ocupantes[torre])

    def reservas(self, torre):
        return self._reservas[torre]

    def capacidad_libre(self, torre):
        """CAPACIDAD_TORRE - present soldiers - reserved places."""
        return CAPACIDAD_TORRE - len(self._ocupantes[torre]) - self._reservas[torre]

    def reservar(self, torre, n):
        """Reserve n places. Returns False (and changes nothing) if they do not fit."""
        if n <= 0 or self.capacidad_libre(torre) < n:
            return False
        self._reservas[torre] += n
        return True

    def cancelar(self, torre, n):
        """Release n reserved places (e.g. a trip that changes destination)."""
        if n > self._reservas[torre]:
            raise ValueError(f"cannot cancel {n} reservations in {torre}")
        self._reservas[torre] -= n

    def confirmar_llegada(self, torre, ids_soldados):
        """Turn reservations into occupants when the soldiers arrive."""
        n = len(ids_soldados)
        if n > self._reservas[torre]:
            raise ValueError(f"{torre} has fewer reservations than arriving soldiers")
        self._reservas[torre] -= n
        self._ocupantes[torre].update(ids_soldados)

    def salir(self, torre, id_soldado):
        """A soldier leaves the tower (its place becomes free)."""
        self._ocupantes[torre].discard(id_soldado)

    def torre_de(self, id_soldado):
        """Tower where the soldier is an occupant, or None. O(T)."""
        for torre, ocupantes in self._ocupantes.items():
            if id_soldado in ocupantes:
                return torre
        return None
