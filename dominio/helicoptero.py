"""Helicopter entity (minimal version for D1; D4 adds the flight state)."""

from dataclasses import dataclass, field


@dataclass
class Helicoptero:
    """A transport helicopter configured in the scenario JSON.

    velocidad      -- distance units per second; flight time = euclidean distance / velocidad.
    costo          -- money charged once per operation (it may be 0, contract I-9).
    usos_max       -- maximum number of operations.
    posicion       -- G_E vertex where it is parked; every helicopter starts at the base.
    usos_restantes -- starts equal to usos_max.
    """

    id: str
    velocidad: float
    costo: int
    usos_max: int
    posicion: str
    usos_restantes: int = field(init=False)

    def __post_init__(self):
        self.usos_restantes = self.usos_max
