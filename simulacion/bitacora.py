"""Log entries that explain to the user what happened and why (tasks C1-C5 messages, E4)."""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class EventoBitacora:
    """One log line.

    tiempo    -- logical time in seconds.
    categoria -- 'convoy', 'combate', 'puente', 'fin', 'sistema'.
    mensaje   -- Spanish text shown in the GUI ("what happened and why").
    datos     -- optional plain data (route, damage, ids) for panels and tests.
    """

    tiempo: float
    categoria: str
    mensaje: str
    datos: Any = field(default=None, compare=False)

    def __str__(self):
        return f"[{self.tiempo:7.2f}s] {self.categoria}: {self.mensaje}"
