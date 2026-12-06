"""Result object returned by every operation the GUI can request.

PENDING APPROVAL BY SAMUEL: this is the minimal shape agreed in the team plan
(section 4: "Resultado always carries ok, mensaje and, when relevant, the route
or the rejection reason"). Field names may change once the Escenario facade exists.
"""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Resultado:
    """Outcome of an operation.

    ok      -- True if the operation was applied, False if it was rejected.
    mensaje -- human readable explanation (Spanish, shown in the GUI log).
    datos   -- optional payload (e.g. the created soldier, the reservation, balances).
    """

    ok: bool
    mensaje: str
    datos: Any = None

    @classmethod
    def exito(cls, mensaje, datos=None):
        """Build a successful result."""
        return cls(True, mensaje, datos)

    @classmethod
    def fallo(cls, mensaje, datos=None):
        """Build a rejected result. A rejected operation must not change any state."""
        return cls(False, mensaje, datos)
