"""Ground transport of soldiers over G_E, on foot or by motorbike (task D3, sections 7 and 8).

Rules:
- On foot: one soldier per order. By motorbike: one or two soldiers riding together.
  Motorbikes are unlimited and leave with the soldier (contract D-10).
- Before accepting an order every check runs; if one fails nothing changes:
  existing origin/destination, valid means, soldiers present and not in transit (nor working
  on a bridge), a route with Dijkstra (B4) using the time of the chosen means and only enabled
  edges, and free capacity in the destination tower counting reservations.
- Ground trips are free (section 10).
- Arrivals at each vertex are events of the logical clock (A4), with PRIORIDAD_LLEGADA.
  Soldiers in transit never attack.
- When a motorbike FINISHES an edge it reports the crossing to the bridge manager (C5).
- Bridge collapse: a trip that has not entered the broken edge recomputes its route from the
  next vertex it reaches. With no alternative it is stopped there (DETENIDO) and retries on
  every connectivity change announced by C5 (a rebuilt bridge).

The bridge manager and the clock belong to Samuel's MotorSimulacion; this module only uses
its public API (motor.eventos.programar, motor.puentes.*, motor.colocar/retirar_defensor).
"""

from algoritmos.dijkstra import dijkstra
from dominio.constantes import MAX_SOLDADOS_MOTO, MAX_SOLDADOS_PIE
from dominio.identificadores import GeneradorIds
from dominio.resultado import Resultado
from dominio.soldado import DETENIDO, EN_CAMINO, EN_POSICION
from grafos.grafo_elevado import MOTO, PIE, GrafoElevado
from simulacion.bitacora import EventoBitacora
from simulacion.reloj import PRIORIDAD_LLEGADA

MAX_POR_MEDIO = {PIE: MAX_SOLDADOS_PIE, MOTO: MAX_SOLDADOS_MOTO}
NOMBRE_MEDIO = {PIE: "a pie", MOTO: "en moto"}

# Trip states.
VIAJE_EN_CAMINO = "en_camino"
VIAJE_DETENIDO = "detenido"
VIAJE_TERMINADO = "terminado"


class Viaje:
    """One accepted ground order: a group of soldiers moving together along a route."""

    def __init__(self, id_viaje, ids_soldados, medio, origen, destino, ruta, reserva):
        self.id = id_viaje
        self.soldados = list(ids_soldados)
        self.medio = medio
        self.origen = origen
        self.destino = destino
        self.ruta = ruta              # Ruta from the current vertex (replaced when recomputed)
        self.indice = 0               # index in ruta.aristas of the next edge to travel
        self.vertice = origen         # last vertex reached
        self.estado = VIAJE_EN_CAMINO
        self.reserva = reserva        # True if places were reserved in the destination tower
        self.tramo = None             # (edge id, from, to, start, end) while moving


class GestorTraslados:
    def __init__(self, ge, motor, soldados, ocupacion, personal):
        self._ge = ge
        self._motor = motor
        self._soldados = soldados
        self._ocupacion = ocupacion
        self._personal = personal
        self._ids = GeneradorIds("V")
        self.viajes = {}
        self._pendientes = []
        motor.puentes.suscribir(self._conectividad_cambio)

    # ----- queries -------------------------------------------------------------

    def ruta(self, origen, destino, medio):
        """Best route for a means of transport with the current enabled edges, or None."""
        if medio not in MAX_POR_MEDIO:
            return None
        if not (self._ge.tiene_vertice(origen) and self._ge.tiene_vertice(destino)):
            return None
        return dijkstra(self._ge, origen, destino, GrafoElevado.peso_medio(medio))

    def activos(self):
        return [v for v in self.viajes.values() if v.estado != VIAJE_TERMINADO]

    def tomar_pendientes(self):
        """Log events produced outside the motor's step (e.g. a detained trip resuming)."""
        salida, self._pendientes = self._pendientes, []
        return salida

    # ----- order -----------------------------------------------------------------

    def validar(self, ids_soldados, destino, medio):
        """Run every check of an order. Returns (error message or None, origin, route)."""
        if self._motor.terminado:
            return "La partida terminó.", None, None
        if medio not in MAX_POR_MEDIO:
            return f"Medio inválido: {medio!r}. Use 'pie' o 'moto'.", None, None
        ids = list(ids_soldados)
        if not ids:
            return "Seleccione al menos un soldado.", None, None
        if len(set(ids)) != len(ids):
            return "Hay soldados repetidos en la orden.", None, None
        maximo = MAX_POR_MEDIO[medio]
        if len(ids) > maximo:
            return (f"{NOMBRE_MEDIO[medio].capitalize()} se trasladan como máximo {maximo} "
                    f"soldado(s) por operación; se pidieron {len(ids)}."), None, None
        origenes = set()
        for id_s in ids:
            soldado = self._soldados.get(id_s)
            if soldado is None:
                return f"El soldado {id_s} no existe.", None, None
            if soldado.en_transito:
                return f"{id_s} está en tránsito y no puede recibir otra orden.", None, None
            if id_s in getattr(self._personal, "ocupados", ()):
                return f"{id_s} está reconstruyendo un puente.", None, None
            origenes.add(soldado.posicion)
        if len(origenes) > 1:
            return "Los soldados de una moto deben estar en la misma posición.", None, None
        origen = origenes.pop()
        if not self._ge.tiene_vertice(destino):
            return f"El destino {destino!r} no existe en G_E.", None, None
        if destino == origen:
            return f"Los soldados ya están en {destino}.", None, None
        ruta = self.ruta(origen, destino, medio)
        if ruta is None:
            return (f"No hay ruta {NOMBRE_MEDIO[medio]} de {origen} a {destino} con las "
                    f"conexiones habilitadas."), None, None
        if self._ocupacion.es_torre(destino) and self._ocupacion.capacidad_libre(destino) < len(ids):
            return (f"La torre {destino} no tiene capacidad: {self._ocupacion.capacidad_libre(destino)} "
                    f"lugar(es) libre(s) contando reservas; se necesitan {len(ids)}."), None, None
        return None, origen, ruta

    def ordenar(self, ids_soldados, destino, medio, tiempo):
        """Accept and start a ground trip, or reject it without changing anything."""
        error, origen, ruta = self.validar(ids_soldados, destino, medio)
        if error is not None:
            return Resultado.fallo(error)
        ids = list(ids_soldados)
        reserva = self._ocupacion.es_torre(destino)
        if reserva:
            self._ocupacion.reservar(destino, len(ids))
        # Leaving a tower frees the place and stops the soldier from attacking.
        torre_origen = origen if self._ocupacion.es_torre(origen) else None
        for id_s in ids:
            if torre_origen is not None and id_s in self._ocupacion.ocupantes(torre_origen):
                self._ocupacion.salir(torre_origen, id_s)
                self._motor.retirar_defensor(id_s)
        viaje = Viaje(self._ids.tomar(), ids, medio, origen, destino, ruta, reserva)
        self.viajes[viaje.id] = viaje
        self._iniciar_tramo(viaje, tiempo)
        return Resultado.exito(
            f"{', '.join(ids)} sale(n) {NOMBRE_MEDIO[medio]} de {origen} hacia {destino}: "
            f"ruta {' -> '.join(ruta.vertices)}, {ruta.costo:.2f} s.",
            {"viaje": viaje.id, "ruta": ruta},
        )

    # ----- movement --------------------------------------------------------------

    def _iniciar_tramo(self, viaje, tiempo):
        id_arista = viaje.ruta.aristas[viaje.indice]
        arista = self._ge.arista(id_arista)
        desde = viaje.vertice
        hasta = arista.otro_extremo(desde)
        fin = tiempo + GrafoElevado.tiempo(arista, viaje.medio)
        viaje.tramo = (id_arista, desde, hasta, tiempo, fin)
        viaje.estado = VIAJE_EN_CAMINO
        for id_s in viaje.soldados:
            soldado = self._soldados[id_s]
            soldado.estado = EN_CAMINO
            soldado.tramo = (desde, hasta, tiempo, fin)
        self._motor.eventos.programar(
            fin,
            lambda t, v=viaje: self._llegar(v, t),
            f"{viaje.id} llega a {hasta}",
            PRIORIDAD_LLEGADA,
        )

    def _llegar(self, viaje, tiempo):
        """Arrival at the end of the current edge. Returns log events for the motor."""
        eventos = []
        id_arista, _, hasta, _, _ = viaje.tramo
        if viaje.medio == MOTO:
            # Wear the bridge with the exact arrival time (C5 ignores non-bridge edges).
            eventos += self._motor.puentes.registrar_cruce_moto(id_arista, tiempo)
        viaje.vertice = hasta
        viaje.indice += 1
        viaje.tramo = None
        for id_s in viaje.soldados:
            soldado = self._soldados[id_s]
            soldado.posicion = hasta
            soldado.tramo = None
        if hasta == viaje.destino:
            eventos += self._terminar(viaje, tiempo)
            return eventos
        restantes = viaje.ruta.aristas[viaje.indice:]
        if any(not self._ge.arista(e).habilitada for e in restantes):
            eventos += self._recalcular(viaje, tiempo)
        if viaje.estado == VIAJE_EN_CAMINO:
            self._iniciar_tramo(viaje, tiempo)
        return eventos

    def _recalcular(self, viaje, tiempo):
        """Route from the current vertex; stop the trip if there is none."""
        nueva = self.ruta(viaje.vertice, viaje.destino, viaje.medio)
        quienes = ", ".join(viaje.soldados)
        if nueva is None:
            viaje.estado = VIAJE_DETENIDO
            for id_s in viaje.soldados:
                self._soldados[id_s].estado = DETENIDO
            return [EventoBitacora(
                tiempo, "traslado",
                f"{quienes} queda(n) detenido(s) en {viaje.vertice}: un puente de su ruta cayó y no hay "
                f"otra ruta {NOMBRE_MEDIO[viaje.medio]} hacia {viaje.destino}. Reintentará(n) cuando "
                f"cambie la conectividad.",
                {"viaje": viaje.id},
            )]
        viaje.ruta = nueva
        viaje.indice = 0
        viaje.estado = VIAJE_EN_CAMINO
        return [EventoBitacora(
            tiempo, "traslado",
            f"{quienes} recalcula(n) la ruta en {viaje.vertice} porque un puente de su camino está "
            f"inhabilitado: {' -> '.join(nueva.vertices)} ({nueva.costo:.2f} s).",
            {"viaje": viaje.id, "ruta": nueva},
        )]

    def _terminar(self, viaje, tiempo):
        viaje.estado = VIAJE_TERMINADO
        for id_s in viaje.soldados:
            self._soldados[id_s].estado = EN_POSICION
        texto = f"{', '.join(viaje.soldados)} llega(n) a {viaje.destino}"
        if viaje.reserva:
            self._ocupacion.confirmar_llegada(viaje.destino, viaje.soldados)
            for id_s in viaje.soldados:
                self._motor.colocar_defensor(id_s, self._soldados[id_s].tipo, viaje.destino)
            texto += f" y ocupa(n) la torre ({len(self._ocupacion.ocupantes(viaje.destino))}/3)"
        return [EventoBitacora(tiempo, "traslado", texto + ".", {"viaje": viaje.id})]

    def _conectividad_cambio(self, tiempo, id_puente, habilitado):
        """C5 listener: detained trips retry when a bridge becomes usable again."""
        if not habilitado:
            return  # trips on the way recompute lazily at their next vertex
        for viaje in sorted(self.viajes.values(), key=lambda v: v.id):
            if viaje.estado != VIAJE_DETENIDO:
                continue
            nueva = self.ruta(viaje.vertice, viaje.destino, viaje.medio)
            if nueva is None:
                continue
            viaje.ruta = nueva
            viaje.indice = 0
            self._pendientes.append(EventoBitacora(
                tiempo, "traslado",
                f"{', '.join(viaje.soldados)} reanuda(n) el traslado desde {viaje.vertice}: el puente "
                f"{id_puente} volvió a estar habilitado. Ruta {' -> '.join(nueva.vertices)}.",
                {"viaje": viaje.id, "ruta": nueva},
            ))
            self._iniciar_tramo(viaje, tiempo)
