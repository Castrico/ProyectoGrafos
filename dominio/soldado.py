"""Defensive soldier entity (minimal version for D2; D3 adds transit state)."""

from dataclasses import dataclass


@dataclass
class Soldado:
    """A purchased soldier.

    id       -- generated identifier (S-001, S-002, ...), immutable by convention.
    tipo     -- one of dominio.constantes.TIPOS_SOLDADO.
    posicion -- ID of the G_E vertex where the soldier currently is.
    """

    id: str
    tipo: str
    posicion: str
