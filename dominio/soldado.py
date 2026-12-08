"""Defensive soldier entity (D2) with its movement state (D3, D4)."""

from dataclasses import dataclass

# Movement states.
EN_POSICION = "en_posicion"   # standing at ``posicion`` (base, tower or any G_E vertex)
EN_CAMINO = "en_camino"       # walking or riding along a G_E edge
DETENIDO = "detenido"         # trip paused at ``posicion``: no route until connectivity changes
EN_VUELO = "en_vuelo"         # inside a helicopter


@dataclass
class Soldado:
    """A purchased soldier.

    id       -- generated identifier (S-001, S-002, ...), immutable by convention.
    tipo     -- one of dominio.constantes.TIPOS_SOLDADO.
    posicion -- G_E vertex where the soldier is, or the vertex it left while travelling.
    estado   -- EN_POSICION, EN_CAMINO, DETENIDO or EN_VUELO.
    tramo    -- while EN_CAMINO: (from vertex, to vertex, start time, end time) for drawing.
    """

    id: str
    tipo: str
    posicion: str
    estado: str = EN_POSICION
    tramo: tuple = None

    @property
    def en_transito(self):
        """True while the soldier belongs to an unfinished trip or flight (it cannot attack,
        be ordered again or work on a bridge)."""
        return self.estado != EN_POSICION
