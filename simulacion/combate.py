"""Tower combat (task C3, statement section 5).

Rules implemented:
- Only soldiers standing in a selected tower attack; soldiers in transit never attack.
- A soldier that arrives at a tower may attack from the NEXT combat update after its arrival.
- Effective range R_ef = R_base * (1 + beta * z); distance = Euclidean distance from the
  tower to the interpolated position of the convoy.
- Infantry and sniper hit the living machine with the lowest current HP (tie: lowest id).
- Artillery hits every living machine in range (all share the convoy position).
- After an attack the soldier waits 1 / frequency seconds before the next one. If the convoy
  is out of range the soldier stays ready and fires as soon as it enters the range.
- A dead machine receives no more attacks and pays its reward exactly once.
Soldiers act in id order inside one update, so the result is deterministic.
"""

import math

from algoritmos.peligro import DefensaActiva, alcance_efectivo
from dominio.constantes import DANO_SOLDADO, EPSILON_TIEMPO, FRECUENCIA_ATAQUE, TIPOS_ATAQUE_AREA
from simulacion.bitacora import EventoBitacora


class Defensor:
    """A soldier placed in a tower, with its own attack timer."""

    __slots__ = ("id", "tipo", "torre", "x", "y", "alcance", "proximo_ataque")

    def __init__(self, id_soldado, tipo, torre, x, y, alcance, proximo_ataque):
        self.id = id_soldado
        self.tipo = tipo
        self.torre = torre
        self.x = x
        self.y = y
        self.alcance = alcance
        self.proximo_ataque = proximo_ataque

    def como_defensa(self):
        return DefensaActiva(self.id, self.tipo, self.x, self.y, self.alcance)


def primer_tick_despues(tiempo, paso):
    """Smallest multiple of ``paso`` strictly greater than ``tiempo``."""
    k = math.floor(tiempo / paso + EPSILON_TIEMPO) + 1
    return k * paso


def crear_defensor(id_soldado, tipo, torre_vertice, beta, tiempo_llegada, paso_combate):
    """Build a Defensor for a soldier that arrived at ``torre_vertice`` (a G_E vertex)."""
    alcance = alcance_efectivo(tipo, torre_vertice.props.get("altura_z", 0), beta)
    return Defensor(
        id_soldado,
        tipo,
        torre_vertice.id,
        torre_vertice.x,
        torre_vertice.y,
        alcance,
        primer_tick_despues(tiempo_llegada, paso_combate),
    )


def elegir_objetivo(vivas):
    """Living machine with lowest current HP; ties by id. ``vivas`` is already sorted by id."""
    mejor = None
    for m in vivas:
        if mejor is None or m.resistencia < mejor.resistencia:
            mejor = m
    return mejor


def resolver_combate(defensores, convoy, posicion_convoy, presupuesto, tiempo):
    """Run one combat update at ``tiempo``. Returns a list of EventoBitacora."""
    eventos = []
    for d in sorted(defensores, key=lambda x: x.id):
        if d.proximo_ataque > tiempo + EPSILON_TIEMPO:
            continue
        vivas = convoy.vivas()
        if not vivas:
            break
        distancia = math.hypot(posicion_convoy[0] - d.x, posicion_convoy[1] - d.y)
        if distancia > d.alcance + EPSILON_TIEMPO:
            continue  # stays ready until the convoy enters its range
        dano = DANO_SOLDADO[d.tipo]
        objetivos = vivas if d.tipo in TIPOS_ATAQUE_AREA else [elegir_objetivo(vivas)]
        golpes = []
        muertas = []
        for m in objetivos:
            if m.recibir_dano(dano):
                muertas.append(m)
            golpes.append(f"{m.id} -{dano} ({m.resistencia} HP)")
        d.proximo_ataque = tiempo + 1.0 / FRECUENCIA_ATAQUE[d.tipo]
        eventos.append(
            EventoBitacora(
                tiempo,
                "combate",
                f"{d.id} ({d.tipo}) desde {d.torre} a distancia {distancia:.2f} "
                f"(alcance {d.alcance:.2f}) ataca: {', '.join(golpes)}.",
                {"soldado": d.id, "objetivos": [m.id for m in objetivos], "dano": dano},
            )
        )
        for m in muertas:
            eventos.append(_pagar_recompensa(m, presupuesto, tiempo, d))
    return eventos


def _pagar_recompensa(maquina, presupuesto, tiempo, defensor):
    """Pay the reward of a machine once; the budget also refuses a second payment."""
    texto = f"{maquina.id} destruida por {defensor.id}"
    if not maquina.recompensa_pagada:
        maquina.recompensa_pagada = True
        if presupuesto is not None:
            presupuesto.acreditar(maquina.recompensa, maquina.id)
        texto += f"; recompensa +{maquina.recompensa}"
    return EventoBitacora(tiempo, "combate", texto + ".", {"maquina": maquina.id})
