"""Simulation engine: logical clock, convoy, combat, bridges and end of game (tasks A4, C1-C5).

The future Escenario facade (plan, section 4) owns one MotorSimulacion and delegates
``Escenario.avanzar(dt)`` to ``MotorSimulacion.avanzar(dt)``. Soldier purchase and movement
(D2, D3, D4) live elsewhere and talk to the engine through three calls:

    colocar_defensor(id_soldado, tipo, id_torre)   -- a soldier arrived at a tower
    retirar_defensor(id_soldado)                   -- a soldier left the tower
    registrar_cruce_moto(id_arista)                -- a motorbike finished crossing an edge

and they can subscribe to bridge connectivity changes with ``puentes.suscribir(callback)``.

Time model
----------
The clock advances in fixed steps of ``paso_combate`` seconds (team decision 4), whatever
the frame rate. ``avanzar(dt)`` accumulates real time and runs as many whole steps as fit.
Within one step at time t the order is:

1. scheduled events with time <= t (bridge rebuilds, arrivals programmed by others);
2. convoy movement up to t (it may cross several intersections; each decision uses its
   exact arrival time and the defences active at that moment);
3. combat update at t (convoy position interpolated at t);
4. pending bridge reconstructions that now have workers;
5. end conditions in the order required by the statement (section 11):
   attacks were already resolved -> living machine at the exit -> 300 s limit.
"""

from dataclasses import dataclass

from dominio.constantes import CAPACIDAD_TORRE, DURACION_MAXIMA, EPSILON_TIEMPO
from dominio.resultado import Resultado
from simulacion.bitacora import EventoBitacora
from simulacion.combate import crear_defensor, resolver_combate
from simulacion.convoy import Convoy
from simulacion.puentes import GestorPuentes
from simulacion.reloj import ColaEventos, RelojLogico

VICTORIA_ELIMINACION = "victoria_eliminacion"
DERROTA = "derrota"
VICTORIA_RESISTENCIA = "victoria_resistencia"


@dataclass(frozen=True)
class ResultadoFinal:
    tipo: str
    tiempo: float
    mensaje: str
    destruidas: int
    total: int


class MotorSimulacion:
    def __init__(self, grafo_e, grafo_m, maquinas, torres, parametros, presupuesto=None, personal=None):
        """
        grafo_e, grafo_m -- GrafoElevado and GrafoLaberinto already built.
        maquinas         -- list of Maquina (dominio.maquina.crear_maquinas).
        torres           -- ids of the selected towers (fixed once the game starts).
        parametros       -- dict with 'alfa', 'beta' and 'paso_combate'.
        presupuesto      -- simulacion.recursos.Presupuesto that receives the rewards.
        personal         -- worker provider for bridge reconstruction.
        """
        self.ge = grafo_e
        self.gm = grafo_m
        self.torres = frozenset(torres)
        self.alfa = parametros["alfa"]
        self.beta = parametros["beta"]
        self.paso = parametros["paso_combate"]
        self.presupuesto = presupuesto
        self.reloj = RelojLogico()
        self.eventos = ColaEventos()
        self.convoy = Convoy(maquinas, grafo_m.entrada)
        self.puentes = GestorPuentes(grafo_e, self.eventos, personal)
        self.defensores = {}            # soldier id -> Defensor
        self.resultado = None
        self._ticks = 0
        self._acumulado = 0.0
        self._iniciado = False
        self._pendientes = []           # log events produced outside avanzar()

    # ----- read-only helpers -------------------------------------------------

    @property
    def tiempo(self):
        return self.reloj.tiempo

    @property
    def terminado(self):
        return self.resultado is not None

    def ocupantes(self, id_torre):
        return sorted(d.id for d in self.defensores.values() if d.torre == id_torre)

    def defensas_activas(self):
        return [d.como_defensa() for d in self.defensores.values()]

    def posicion_convoy(self):
        return self.convoy.posicion(self.gm, self.tiempo)

    def indicadores(self):
        maquinas = self.convoy.maquinas
        return {
            "tiempo": round(self.tiempo, 3),
            "maquinas_vivas": sum(1 for m in maquinas if m.viva),
            "maquinas_destruidas": sum(1 for m in maquinas if not m.viva),
            "resistencia_total": sum(m.resistencia for m in maquinas),
            "vertice_convoy": self.convoy.vertice,
            "corredor_convoy": self.convoy.corredor,
            "defensores": len(self.defensores),
            "puentes": dict(self.puentes.estado),
        }

    # ----- commands from the other modules ----------------------------------

    def colocar_defensor(self, id_soldado, tipo, id_torre):
        """Register a soldier that has just arrived at a selected tower."""
        if self.terminado:
            return Resultado.fallo("La partida terminó.")
        if id_torre not in self.torres:
            return Resultado.fallo(f"{id_torre} no es una torre seleccionada; {id_soldado} no puede atacar desde allí.")
        if id_soldado in self.defensores:
            return Resultado.fallo(f"{id_soldado} ya está en la torre {self.defensores[id_soldado].torre}.")
        if len(self.ocupantes(id_torre)) >= CAPACIDAD_TORRE:
            return Resultado.fallo(f"La torre {id_torre} ya tiene {CAPACIDAD_TORRE} soldados.")
        defensor = crear_defensor(id_soldado, tipo, self.ge.vertice(id_torre), self.beta, self.tiempo, self.paso)
        self.defensores[id_soldado] = defensor
        self._pendientes.append(
            EventoBitacora(
                self.tiempo,
                "combate",
                f"{id_soldado} ({tipo}) ocupa la torre {id_torre} con alcance {defensor.alcance:.2f}; "
                f"puede atacar desde t={defensor.proximo_ataque:.2f}s.",
            )
        )
        return Resultado.exito(f"{id_soldado} ocupa {id_torre}.", defensor)

    def retirar_defensor(self, id_soldado):
        if id_soldado not in self.defensores:
            return Resultado.fallo(f"{id_soldado} no está en ninguna torre.")
        defensor = self.defensores.pop(id_soldado)
        return Resultado.exito(f"{id_soldado} deja la torre {defensor.torre}.", defensor)

    def registrar_cruce_moto(self, id_arista):
        eventos = self.puentes.registrar_cruce_moto(id_arista, self.tiempo)
        self._pendientes += eventos
        return eventos

    def programar(self, tiempo, accion, descripcion=""):
        """Schedule ``accion(t) -> list[EventoBitacora] | None`` at logical time ``tiempo``."""
        return self.eventos.programar(tiempo, accion, descripcion)

    # ----- time --------------------------------------------------------------

    def avanzar(self, dt):
        """Advance the logical clock by ``dt`` seconds (in whole steps). Returns log events."""
        if dt < 0:
            raise ValueError("dt must be >= 0")
        salida = self._tomar_pendientes()
        if self.terminado:
            return salida
        self._acumulado += dt
        while self._acumulado + EPSILON_TIEMPO >= self.paso and not self.terminado:
            self._acumulado -= self.paso
            salida += self._paso()
        return salida

    def ejecutar_hasta_el_final(self, limite_pasos=10_000_000):
        """Run steps until the game ends (used by tests: a whole game without GUI)."""
        salida = self._tomar_pendientes()
        pasos = 0
        while not self.terminado and pasos < limite_pasos:
            salida += self._paso()
            pasos += 1
        return salida

    def _tomar_pendientes(self):
        salida, self._pendientes = self._pendientes, []
        return salida

    def _iniciar(self):
        self._iniciado = True
        eventos = [EventoBitacora(0.0, "sistema", f"Inicia la simulación; el convoy parte de {self.gm.entrada}.")]
        eventos += self.convoy.decidir(self.gm, self.defensas_activas(), self.alfa, 0.0)
        return eventos

    def _paso(self):
        eventos = [] if self._iniciado else self._iniciar()
        self._ticks += 1
        # Multiply instead of adding to avoid accumulating float error (0.1 + 0.1 + ...).
        t = self._ticks * self.paso
        self.reloj.avanzar_a(t)

        # 1. scheduled events
        for evento in self.eventos.extraer_hasta(t):
            producido = evento.accion(evento.tiempo)
            if producido:
                eventos += producido
        eventos += self._tomar_pendientes()

        # 2. convoy movement
        eventos += self.convoy.avanzar_hasta(self.gm, t, lambda _t: self.defensas_activas(), self.alfa)

        # 3. combat
        eventos += resolver_combate(
            self.defensores.values(), self.convoy, self.convoy.posicion(self.gm, t), self.presupuesto, t
        )

        # 4. bridges waiting for workers
        eventos += self.puentes.intentar_reconstrucciones(t)

        # 5. end conditions, in the statement's order
        self._verificar_fin(t, eventos)
        return eventos

    def _verificar_fin(self, t, eventos):
        total = len(self.convoy.maquinas)
        destruidas = sum(1 for m in self.convoy.maquinas if not m.viva)
        if destruidas == total:
            tipo, texto = VICTORIA_ELIMINACION, "Victoria por eliminación: todas las máquinas fueron destruidas."
        elif self.convoy.en_salida:
            tipo, texto = DERROTA, (
                f"Derrota: {total - destruidas} máquina(s) viva(s) llegaron a la salida {self.gm.salida}."
            )
        elif t + EPSILON_TIEMPO >= DURACION_MAXIMA:
            tipo, texto = VICTORIA_RESISTENCIA, (
                f"Victoria por resistencia: se alcanzaron {DURACION_MAXIMA:.0f} s sin llegada enemiga."
            )
        else:
            return
        self.resultado = ResultadoFinal(tipo, t, texto, destruidas, total)
        eventos.append(EventoBitacora(t, "fin", texto, self.resultado))
