"""Soldier purchase (task D2).

Business logic only; the future Escenario facade will delegate
Escenario.comprar_soldado(tipo) to comprar_soldado() below.
"""

from dominio.constantes import COSTO_SOLDADO, TIPOS_SOLDADO
from dominio.resultado import Resultado
from dominio.soldado import Soldado


def comprar_soldado(presupuesto, soldados, id_base, tipo, generador_ids):
    """Buy one soldier of `tipo` and place it at the base.

    presupuesto   -- simulacion.recursos.Presupuesto
    soldados      -- dict {soldier_id: Soldado}, owned by the scenario; updated on success
    id_base       -- ID of the base vertex in G_E
    tipo          -- requested type (see TIPOS_SOLDADO)
    generador_ids -- dominio.identificadores.GeneradorIds for prefix "S"

    All checks run before any change, so a rejected purchase leaves budget,
    soldier dict and ID counter exactly as they were.
    """
    if not isinstance(tipo, str) or tipo not in COSTO_SOLDADO:
        return Resultado.fallo(
            f"Tipo de soldado inválido: {tipo!r}. Use {', '.join(TIPOS_SOLDADO)}.",
            presupuesto.saldos(),
        )
    if not generador_ids.hay_disponibles():
        return Resultado.fallo(
            "No se pueden crear más soldados: se agotaron los identificadores.",
            presupuesto.saldos(),
        )

    costo = COSTO_SOLDADO[tipo]
    reserva_resultado = presupuesto.reservar(costo)
    if not reserva_resultado.ok:
        return Resultado.fallo(
            f"No se pudo comprar {tipo} (costo {costo}): {reserva_resultado.mensaje}",
            presupuesto.saldos(),
        )

    # From here nothing can fail: the reservation is active and an ID is available.
    presupuesto.confirmar(reserva_resultado.datos)
    soldado = Soldado(generador_ids.tomar(), tipo, id_base)
    soldados[soldado.id] = soldado
    saldos = presupuesto.saldos()
    return Resultado.exito(
        f"Comprado {tipo} {soldado.id} por {costo}; aparece en la base {id_base}. "
        f"Disponible: {saldos['disponible']}.",
        {"soldado": soldado, **saldos},
    )
