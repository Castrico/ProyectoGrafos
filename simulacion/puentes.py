"""Dynamic bridges: wear, destruction and reconstruction (task C5, statement section 8).

Life cycle of a bridge edge of G_E:

    ENABLED --(moto finishes crossing, strength reaches 0)--> DESTROYED (edge disabled)
    DESTROYED --(N workers available)--> REBUILDING (workers busy for tiempo_reconstruccion)
    REBUILDING --(time elapsed)--> ENABLED with resistencia_actual = resistencia_max

- Only motorbikes wear a bridge (one point per bike, whatever its passengers); walking does not.
- A destroyed bridge cannot START new crossings, but crossings already started may finish
  (the edge data is kept; only ``habilitada`` changes, so searches ignore it).
- Every connectivity change is announced to the listeners (e.g. soldier movement, D3) so
  stopped soldiers retry their trips.

Who are the N workers? Team decision 6 (plan, section 6): soldiers idle at the base. The
manager does not know soldiers directly; it asks a "personal" object (see below), so the
rule can be changed without touching this file.
"""

from dominio.constantes import DESGASTE_MOTO_PUENTE
from simulacion.bitacora import EventoBitacora
from simulacion.reloj import PRIORIDAD_INFRAESTRUCTURA

HABILITADO = "habilitado"
DESTRUIDO = "destruido"
RECONSTRUYENDO = "reconstruyendo"


class PersonalIlimitado:
    """Workers always available (useful for tests and scenarios without soldiers)."""

    def tomar(self, n):
        return [f"OBRERO-{i + 1}" for i in range(n)]

    def liberar(self, ids):
        pass


class PersonalEnBase:
    """Workers are soldiers idle at the base (team decision 6).

    ``soldados`` -- dict {id: Soldado} owned by the scenario.
    A soldier is free if it is at the base, not in transit and not already busy.
    Busy soldiers are kept in ``ocupados``; the movement code (D3) must not move them.
    """

    def __init__(self, soldados, id_base):
        self._soldados = soldados
        self._base = id_base
        self.ocupados = set()

    def tomar(self, n):
        libres = sorted(
            s.id
            for s in self._soldados.values()
            if s.posicion == self._base
            and not getattr(s, "en_transito", False)
            and s.id not in self.ocupados
        )
        if len(libres) < n:
            return None
        elegidos = libres[:n]
        self.ocupados.update(elegidos)
        return elegidos

    def liberar(self, ids):
        self.ocupados.difference_update(ids)


class GestorPuentes:
    def __init__(self, grafo_e, cola_eventos, personal=None):
        self._ge = grafo_e
        self._cola = cola_eventos
        self.personal = personal if personal is not None else PersonalIlimitado()
        self.estado = {a.id: HABILITADO for a in grafo_e.puentes()}
        self.trabajadores = {}          # bridge id -> worker ids while rebuilding
        self.fin_reconstruccion = {}    # bridge id -> logical time when it is enabled again
        self._oyentes = []

    def suscribir(self, oyente):
        """Register ``oyente(tiempo, id_puente, habilitado)`` for connectivity changes."""
        self._oyentes.append(oyente)

    def _avisar(self, tiempo, id_puente, habilitado):
        for oyente in self._oyentes:
            oyente(tiempo, id_puente, habilitado)

    def puede_iniciar_cruce(self, id_arista):
        """A crossing may start only on an enabled edge."""
        return self._ge.arista(id_arista).habilitada

    def registrar_cruce_moto(self, id_arista, tiempo):
        """Call when a motorbike FINISHES crossing ``id_arista``. Returns log events."""
        arista = self._ge.arista(id_arista)
        if not arista.props.get("es_puente"):
            return []
        if arista.props["resistencia_actual"] <= 0:
            # A crossing started before the collapse is finishing: nothing more to wear.
            return []
        arista.props["resistencia_actual"] -= DESGASTE_MOTO_PUENTE
        restante = max(0, arista.props["resistencia_actual"])
        arista.props["resistencia_actual"] = restante
        eventos = [
            EventoBitacora(
                tiempo,
                "puente",
                f"Una moto terminó de cruzar el puente {id_arista}: resistencia "
                f"{restante}/{arista.props['resistencia_max']}.",
            )
        ]
        if restante == 0:
            eventos += self._destruir(arista, tiempo)
        return eventos

    def _destruir(self, arista, tiempo):
        self._ge.set_habilitada(arista.id, False)
        self.estado[arista.id] = DESTRUIDO
        eventos = [
            EventoBitacora(
                tiempo,
                "puente",
                f"El puente {arista.id} ({arista.u}-{arista.v}) colapsó: deja de usarse en las "
                f"búsquedas; los cruces ya iniciados pueden terminar.",
                {"puente": arista.id, "habilitado": False},
            )
        ]
        self._avisar(tiempo, arista.id, False)
        eventos += self.intentar_reconstrucciones(tiempo)
        return eventos

    def intentar_reconstrucciones(self, tiempo):
        """Start every pending reconstruction that has enough free workers.

        Called after a collapse and on every simulation step (workers may become free).
        """
        eventos = []
        for id_puente in sorted(self.estado):
            if self.estado[id_puente] != DESTRUIDO:
                continue
            arista = self._ge.arista(id_puente)
            n = arista.props["personas_reconstruccion"]
            ids = self.personal.tomar(n)
            if ids is None:
                continue
            fin = tiempo + arista.props["tiempo_reconstruccion"]
            self.estado[id_puente] = RECONSTRUYENDO
            self.trabajadores[id_puente] = ids
            self.fin_reconstruccion[id_puente] = fin
            self._cola.programar(
                fin,
                lambda t, a=arista: self._terminar(a, t),
                f"reconstruir {id_puente}",
                PRIORIDAD_INFRAESTRUCTURA,
            )
            eventos.append(
                EventoBitacora(
                    tiempo,
                    "puente",
                    f"Inicia la reconstrucción de {id_puente} con {', '.join(ids)}; "
                    f"termina en t={fin:.2f}s.",
                )
            )
        return eventos

    def _terminar(self, arista, tiempo):
        arista.props["resistencia_actual"] = arista.props["resistencia_max"]
        self._ge.set_habilitada(arista.id, True)
        self.estado[arista.id] = HABILITADO
        self.personal.liberar(self.trabajadores.pop(arista.id, []))
        self.fin_reconstruccion.pop(arista.id, None)
        self._avisar(tiempo, arista.id, True)
        return [
            EventoBitacora(
                tiempo,
                "puente",
                f"El puente {arista.id} fue reconstruido: resistencia "
                f"{arista.props['resistencia_max']} y vuelve a estar habilitado.",
                {"puente": arista.id, "habilitado": True},
            )
        ]
