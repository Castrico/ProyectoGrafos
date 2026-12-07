"""Enemy machine entity (task C1)."""

from dominio.constantes import ORDEN_TIPOS_MAQUINA, TIPOS_MAQUINA
from dominio.identificadores import formatear_id


class Maquina:
    """One machine of the convoy: own identity and own hit points.

    Invariants: 0 <= resistencia <= resistencia_max; once dead it never revives and its
    reward is paid at most once (``recompensa_pagada``).
    """

    __slots__ = ("id", "tipo", "resistencia_max", "resistencia", "recompensa", "recompensa_pagada")

    def __init__(self, id_maquina, tipo, resistencia_max, recompensa):
        self.id = id_maquina
        self.tipo = tipo
        self.resistencia_max = resistencia_max
        self.resistencia = resistencia_max
        self.recompensa = recompensa
        self.recompensa_pagada = False

    @property
    def viva(self):
        return self.resistencia > 0

    def recibir_dano(self, dano):
        """Apply damage. Returns True if this hit killed the machine."""
        if not self.viva:
            return False
        self.resistencia = max(0, self.resistencia - dano)
        return not self.viva

    def __repr__(self):
        return f"Maquina({self.id}, {self.resistencia}/{self.resistencia_max})"


def crear_maquinas(cantidades):
    """Build the machines from the JSON counts, e.g. {"tanques": 1, "robots": 2}.

    IDs: TQ-001.., CA-001.., RB-001.. (zero padded so string order == numeric order).
    """
    maquinas = []
    for clave in ORDEN_TIPOS_MAQUINA:
        prefijo, hp, recompensa = TIPOS_MAQUINA[clave]
        for i in range(1, cantidades.get(clave, 0) + 1):
            maquinas.append(Maquina(formatear_id(prefijo, i), clave, hp, recompensa))
    return maquinas
