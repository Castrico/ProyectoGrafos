"""Helicopter flights with distribution of soldiers among towers (task D4, statement section 9).

One OPERATION (one use, one charge) is made of straight legs; each leg lasts
euclidean distance / helicopter speed:

1. positioning: if the helicopter is not at the pickup point it flies there empty;
2. the soldiers board and it flies to the requested tower;
3. at a tower it unloads as many soldiers as that tower admits (capacity minus reservations);
4. the rest are taken successively to the other selected towers with free capacity, nearest
   first by euclidean distance from where the helicopter is (ties by id);
5. if some soldiers cannot be placed anywhere, the helicopter takes them back to the base.

Authorization checks (atomic: a rejected order changes nothing): the helicopter exists, is not
flying and has uses left; 1-4 soldiers, all present (not in transit, not rebuilding a bridge) at
the same pickup point, which must be the base or a heliport (contract D-9); the destination is a
selected tower different from the pickup with at least one free place; the budget has the cost.

Money: the cost is RESERVED when the order is accepted (it stops being available, so it cannot
be spent twice) and CONFIRMED when the operation ends. The use is consumed at acceptance.
Places: at acceptance the destination reserves min(soldiers, free places); every later tower
reserves its share when the helicopter heads to it. Reservations stop simultaneous flights and
ground trips from overfilling a tower.

Flights ignore G_E edges and bridges (they fly), so collapses never affect them.
"""

import math

from dominio.constantes import MAX_SOLDADOS_HELICOPTERO
from dominio.identificadores import GeneradorIds
from dominio.resultado import Resultado
from dominio.soldado import EN_POSICION, EN_VUELO
from grafos.grafo_elevado import BASE, HELIPUERTO
from simulacion.bitacora import EventoBitacora
from simulacion.reloj import PRIORIDAD_LLEGADA

# Leg purposes.
POSICIONAR = "posicionar"
ENTREGAR = "entregar"
REGRESAR = "regresar"


class Vuelo:
    """State of one helicopter operation."""

    def __init__(self, id_vuelo, helicoptero, soldados, recogida, destino, reserva_dinero):
        self.id = id_vuelo
        self.helicoptero = helicoptero
        self.a_bordo = sorted(soldados)      # soldiers still in the helicopter
        self.soldados = sorted(soldados)
        self.recogida = recogida
        self.destino = destino
        self.reserva_dinero = reserva_dinero
        self.reservas = {}                   # tower -> places reserved for this flight
        self.visitadas = []                  # towers already visited, in order
        self.entregas = []                   # [(vertex, [soldier ids])]
        self.recorrido = [helicoptero.posicion]
        self.terminado = False


class GestorHelicopteros:
    def __init__(self, ge, motor, soldados, helicopteros, ocupacion, presupuesto, personal):
        self._ge = ge
        self._motor = motor
        self._soldados = soldados
        self.helicopteros = helicopteros      # {id: Helicoptero}
        self._ocupacion = ocupacion
        self._presupuesto = presupuesto
        self._personal = personal
        self._ids = GeneradorIds("HV")
        self.vuelos = {}

    # ----- queries -------------------------------------------------------------

    def distancia(self, a, b):
        va, vb = self._ge.vertice(a), self._ge.vertice(b)
        return math.hypot(va.x - vb.x, va.y - vb.y)

    def duracion(self, helicoptero, a, b):
        return self.distancia(a, b) / helicoptero.velocidad

    def activos(self):
        return [v for v in self.vuelos.values() if not v.terminado]

    def siguiente_torre(self, desde, excluidas):
        """Nearest selected tower with free capacity, ties by id; None if there is none."""
        mejor = None
        for torre in self._ocupacion.torres():  # sorted by id: strict < keeps the lower id
            if torre in excluidas or self._ocupacion.capacidad_libre(torre) <= 0:
                continue
            d = self.distancia(desde, torre)
            if mejor is None or d < mejor[0] - 1e-9:
                mejor = (d, torre)
        return None if mejor is None else mejor[1]

    # ----- order -----------------------------------------------------------------

    def validar(self, id_helicoptero, ids_soldados, destino):
        """Run every authorization check. Returns (error message or None, pickup vertex)."""
        if self._motor.terminado:
            return "La partida terminó.", None
        heli = self.helicopteros.get(id_helicoptero)
        if heli is None:
            return f"El helicóptero {id_helicoptero} no existe.", None
        if heli.en_vuelo:
            return f"El helicóptero {heli.id} está en una operación.", None
        if heli.usos_restantes <= 0:
            return f"El helicóptero {heli.id} ya agotó sus {heli.usos_max} usos.", None
        ids = list(ids_soldados)
        if not ids:
            return "Seleccione al menos un soldado.", None
        if len(set(ids)) != len(ids):
            return "Hay soldados repetidos en la orden.", None
        if len(ids) > MAX_SOLDADOS_HELICOPTERO:
            return (f"Un helicóptero lleva como máximo {MAX_SOLDADOS_HELICOPTERO} soldados; "
                    f"se pidieron {len(ids)}."), None
        posiciones = set()
        for id_s in ids:
            soldado = self._soldados.get(id_s)
            if soldado is None:
                return f"El soldado {id_s} no existe.", None
            if soldado.en_transito:
                return f"{id_s} está en tránsito y no puede abordar.", None
            if id_s in getattr(self._personal, "ocupados", ()):
                return f"{id_s} está reconstruyendo un puente.", None
            posiciones.add(soldado.posicion)
        if len(posiciones) > 1:
            return "Todos los soldados deben estar en el mismo punto de recogida.", None
        recogida = posiciones.pop()
        if self._ge.vertice(recogida).props.get("tipo") not in (BASE, HELIPUERTO):
            return (f"Los soldados están en {recogida}; el helicóptero solo recoge en la base o en "
                    f"un helipuerto."), None
        if not self._ge.tiene_vertice(destino):
            return f"El destino {destino!r} no existe en G_E.", None
        if not self._ocupacion.es_torre(destino):
            return f"{destino} no es una torre seleccionada.", None
        if destino == recogida:
            return f"Los soldados ya están en {destino}.", None
        if self._ocupacion.capacidad_libre(destino) <= 0:
            return f"La torre {destino} no tiene lugares libres contando reservas.", None
        if heli.costo > self._presupuesto.disponible:
            return (f"Presupuesto insuficiente para el vuelo: cuesta {heli.costo} y hay "
                    f"{self._presupuesto.disponible} disponibles."), None
        return None, recogida

    def ordenar(self, id_helicoptero, ids_soldados, destino, tiempo):
        """Authorize and start an operation, or reject it without changing anything."""
        error, recogida = self.validar(id_helicoptero, ids_soldados, destino)
        if error is not None:
            return Resultado.fallo(error)
        heli = self.helicopteros[id_helicoptero]
        reserva = self._presupuesto.reservar(heli.costo).datos  # checked above: cannot fail
        heli.usos_restantes -= 1
        heli.en_vuelo = True
        vuelo = Vuelo(self._ids.tomar(), heli, ids_soldados, recogida, destino, reserva)
        self.vuelos[vuelo.id] = vuelo
        for id_s in vuelo.soldados:
            self._soldados[id_s].estado = EN_VUELO
        self._reservar(vuelo, destino)
        texto = (f"{heli.id} autorizado ({heli.costo} reservados, {heli.usos_restantes} uso(s) "
                 f"restante(s)): lleva {', '.join(vuelo.soldados)} de {recogida} a {destino}")
        if heli.posicion != recogida:
            texto += f"; primero vuela vacío de {heli.posicion} a {recogida}"
            self._volar(vuelo, recogida, POSICIONAR, tiempo)
        else:
            self._volar(vuelo, destino, ENTREGAR, tiempo)
        return Resultado.exito(texto + ".", {"vuelo": vuelo.id})

    # ----- legs ------------------------------------------------------------------

    def _reservar(self, vuelo, torre):
        n = min(len(vuelo.a_bordo), self._ocupacion.capacidad_libre(torre))
        if n > 0:
            self._ocupacion.reservar(torre, n)
        vuelo.reservas[torre] = n

    def _volar(self, vuelo, hasta, proposito, tiempo):
        heli = vuelo.helicoptero
        desde = heli.posicion
        fin = tiempo + self.duracion(heli, desde, hasta)
        heli.tramo = (desde, hasta, tiempo, fin)
        for id_s in vuelo.a_bordo if proposito != POSICIONAR else ():
            self._soldados[id_s].tramo = heli.tramo
        self._motor.eventos.programar(
            fin,
            lambda t, v=vuelo, h=hasta, p=proposito: self._llegar(v, h, p, t),
            f"{heli.id} llega a {hasta}",
            PRIORIDAD_LLEGADA,
        )

    def _llegar(self, vuelo, vertice, proposito, tiempo):
        heli = vuelo.helicoptero
        heli.posicion = vertice
        heli.tramo = None
        vuelo.recorrido.append(vertice)
        for id_s in vuelo.a_bordo:
            self._soldados[id_s].tramo = None
        if proposito == POSICIONAR:
            self._volar(vuelo, vuelo.destino, ENTREGAR, tiempo)
            return [EventoBitacora(tiempo, "helicoptero",
                                   f"{heli.id} llega a {vertice} y aborda(n) {', '.join(vuelo.a_bordo)}.",
                                   {"vuelo": vuelo.id})]
        if proposito == REGRESAR:
            self._bajar(vuelo, vertice, list(vuelo.a_bordo))
            return self._terminar(vuelo, tiempo, (
                f"{heli.id} regresa a la base {vertice} con {', '.join(vuelo.entregas[-1][1])}: "
                f"no quedaban torres con capacidad libre."))

        # Delivery at a tower: unload the places this flight reserved there.
        eventos = []
        vuelo.visitadas.append(vertice)
        n = vuelo.reservas.get(vertice, 0)
        bajan = vuelo.a_bordo[:n]
        if bajan:
            self._ocupacion.confirmar_llegada(vertice, bajan)
            self._bajar(vuelo, vertice, bajan)
            for id_s in bajan:
                self._motor.colocar_defensor(id_s, self._soldados[id_s].tipo, vertice)
            eventos.append(EventoBitacora(
                tiempo, "helicoptero",
                f"{heli.id} desembarca {', '.join(bajan)} en {vertice} "
                f"({len(self._ocupacion.ocupantes(vertice))}/3).",
                {"vuelo": vuelo.id}))
        if not vuelo.a_bordo:
            return eventos + self._terminar(vuelo, tiempo, f"{heli.id} terminó la operación en {vertice}.")
        siguiente = self.siguiente_torre(vertice, vuelo.visitadas)
        if siguiente is not None:
            self._reservar(vuelo, siguiente)
            eventos.append(EventoBitacora(
                tiempo, "helicoptero",
                f"{vertice} no admite a {', '.join(vuelo.a_bordo)}; {heli.id} sigue a {siguiente}, "
                f"la torre con lugar más cercana ({self.distancia(vertice, siguiente):.2f} u).",
                {"vuelo": vuelo.id}))
            self._volar(vuelo, siguiente, ENTREGAR, tiempo)
        else:
            base = self._ge.base
            eventos.append(EventoBitacora(
                tiempo, "helicoptero",
                f"Ninguna torre admite a {', '.join(vuelo.a_bordo)}; {heli.id} regresa a la base {base}.",
                {"vuelo": vuelo.id}))
            self._volar(vuelo, base, REGRESAR, tiempo)
        return eventos

    def _bajar(self, vuelo, vertice, ids):
        for id_s in ids:
            soldado = self._soldados[id_s]
            soldado.posicion = vertice
            soldado.estado = EN_POSICION
            soldado.tramo = None
            vuelo.a_bordo.remove(id_s)
        vuelo.entregas.append((vertice, list(ids)))

    def _terminar(self, vuelo, tiempo, texto):
        vuelo.terminado = True
        heli = vuelo.helicoptero
        heli.en_vuelo = False
        self._presupuesto.confirmar(vuelo.reserva_dinero)
        return [EventoBitacora(tiempo, "helicoptero",
                               f"{texto} Se confirma el gasto de {heli.costo}.",
                               {"vuelo": vuelo.id, "recorrido": list(vuelo.recorrido)})]
