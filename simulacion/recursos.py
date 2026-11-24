"""Budget management: available vs reserved money, reservations and rewards (task D2).

Invariant: disponible >= 0 and reservado >= 0 after every operation.
Every operation returns a Resultado; a rejected one leaves the budget unchanged.
"""

from dominio.resultado import Resultado

ACTIVA = "activa"
CONFIRMADA = "confirmada"
LIBERADA = "liberada"


def _es_entero(valor):
    """True for real ints; bool is excluded even though it subclasses int."""
    return isinstance(valor, int) and not isinstance(valor, bool)


class Reserva:
    """Money set aside for a pending operation (e.g. a helicopter flight).

    Its state is changed only by the Presupuesto that created it:
    activa -> confirmada (money spent) or activa -> liberada (money returned).
    """

    def __init__(self, id_reserva, monto):
        self._id = id_reserva
        self._monto = monto
        self._estado = ACTIVA

    @property
    def id(self):
        return self._id

    @property
    def monto(self):
        return self._monto

    @property
    def estado(self):
        return self._estado

    def __repr__(self):
        return f"Reserva(id={self._id}, monto={self._monto}, estado={self._estado!r})"


class Presupuesto:
    """Budget split into available money and money reserved for pending operations."""

    def __init__(self, inicial):
        # The JSON loader (D1) already rejects bad budgets; this guards programming errors.
        if not _es_entero(inicial) or inicial < 0:
            raise ValueError("initial budget must be an int >= 0")
        self._disponible = inicial
        self._reservado = 0
        self._siguiente_reserva = 1
        # Only active reservations are kept: O(1) ownership check, O(active) memory.
        self._reservas_activas = {}
        # Machine IDs already rewarded, so each machine pays out only once.
        self._maquinas_acreditadas = set()

    # ----- read-only views -------------------------------------------------

    @property
    def disponible(self):
        return self._disponible

    @property
    def reservado(self):
        return self._reservado

    def saldos(self):
        """Plain snapshot for results and GUI indicators."""
        return {"disponible": self._disponible, "reservado": self._reservado}

    def fue_acreditada(self, id_maquina):
        return id_maquina in self._maquinas_acreditadas

    # ----- operations --------------------------------------------------------

    def reservar(self, monto):
        """Move `monto` from available to reserved and return the Reserva in datos.

        A zero amount is valid (helicopters may cost 0) and changes no balance.
        """
        if not _es_entero(monto) or monto < 0:
            return Resultado.fallo(
                f"Monto inválido para reservar: {monto!r}. Debe ser un entero mayor o igual a 0.",
                self.saldos(),
            )
        if monto > self._disponible:
            return Resultado.fallo(
                f"Presupuesto insuficiente: se necesitan {monto} y hay {self._disponible} disponibles.",
                self.saldos(),
            )
        reserva = Reserva(self._siguiente_reserva, monto)
        self._siguiente_reserva += 1
        self._disponible -= monto
        self._reservado += monto
        self._reservas_activas[reserva.id] = reserva
        return Resultado.exito(f"Reservados {monto}.", reserva)

    def confirmar(self, reserva):
        """Spend a reserved amount for good: it leaves `reservado` and does not return."""
        error = self._validar_reserva_activa(reserva)
        if error is not None:
            return error
        del self._reservas_activas[reserva.id]
        self._reservado -= reserva.monto
        reserva._estado = CONFIRMADA  # state owned by this budget
        return Resultado.exito(f"Gasto confirmado de {reserva.monto}.", self.saldos())

    def liberar(self, reserva):
        """Cancel a reservation: its amount goes back to `disponible`."""
        error = self._validar_reserva_activa(reserva)
        if error is not None:
            return error
        del self._reservas_activas[reserva.id]
        self._reservado -= reserva.monto
        self._disponible += reserva.monto
        reserva._estado = LIBERADA  # state owned by this budget
        return Resultado.exito(f"Reserva liberada: vuelven {reserva.monto} al disponible.", self.saldos())

    def acreditar(self, monto, id_maquina):
        """Add the reward of a destroyed machine. A second reward for the same ID is rejected."""
        if not _es_entero(monto) or monto <= 0:
            return Resultado.fallo(
                f"Recompensa inválida: {monto!r}. Debe ser un entero positivo.", self.saldos()
            )
        if not isinstance(id_maquina, str) or not id_maquina:
            return Resultado.fallo(
                f"Identificador de máquina inválido: {id_maquina!r}.", self.saldos()
            )
        if id_maquina in self._maquinas_acreditadas:
            return Resultado.fallo(
                f"La máquina {id_maquina} ya generó su recompensa; no se acredita de nuevo.",
                self.saldos(),
            )
        self._maquinas_acreditadas.add(id_maquina)
        self._disponible += monto
        return Resultado.exito(f"Recompensa de {monto} por eliminar {id_maquina}.", self.saldos())

    # ----- helpers -----------------------------------------------------------

    def _validar_reserva_activa(self, reserva):
        """Return a failed Resultado if `reserva` cannot be confirmed/released, else None."""
        if not isinstance(reserva, Reserva):
            return Resultado.fallo(f"Reserva inválida: {reserva!r}.", self.saldos())
        if reserva.estado != ACTIVA:
            return Resultado.fallo(
                f"La reserva {reserva.id} ya fue {reserva.estado}; no se puede usar otra vez.",
                self.saldos(),
            )
        if self._reservas_activas.get(reserva.id) is not reserva:
            return Resultado.fallo(
                f"La reserva {reserva.id} no pertenece a este presupuesto.", self.saldos()
            )
        return None
