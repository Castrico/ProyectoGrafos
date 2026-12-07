"""Enemy convoy: compact formation and reactive navigation (task C1, statement section 6).

All living machines share ONE position and ONE route. At every intersection the convoy:
1. recomputes w(e) = t(e) + alpha * P(e) with the defences active at that instant;
2. runs Dijkstra to the exit;
3. if the first move would go back to the vertex it just came from, it looks for the best
   route whose first move is different (mejor_ruta_con_primer_paso_distinto); it backtracks
   only when no such route exists;
4. travels the first corridor of the chosen route and does not change direction inside it.

Corridor travel time is t(e) = l(e) / v(e) (danger changes the *choice*, not the speed).
"""

from algoritmos.dijkstra import dijkstra, mejor_ruta_con_primer_paso_distinto
from algoritmos.peligro import funcion_peso_convoy
from dominio.constantes import EPSILON_TIEMPO
from simulacion.bitacora import EventoBitacora


class Convoy:
    def __init__(self, maquinas, entrada):
        # Sorted by id so tie-breaks "by identification order" are a simple scan.
        self.maquinas = sorted(maquinas, key=lambda m: m.id)
        self.vertice = entrada          # current vertex, or the origin of the corridor in use
        self.anterior = None            # vertex visited immediately before ``vertice``
        self.corredor = None            # id of the corridor being travelled, or None
        self.destino_corredor = None
        self.inicio_corredor = 0.0      # logical time when the corridor was entered
        self.duracion_corredor = 0.0
        self.ruta_planeada = None       # last Ruta chosen (for the GUI)
        self.en_salida = False
        self.tiempo_en_vertice = 0.0    # logical time when it reached ``vertice``

    # ----- state -------------------------------------------------------------

    def vivas(self):
        return [m for m in self.maquinas if m.viva]

    def hay_vivas(self):
        return any(m.viva for m in self.maquinas)

    def en_transito(self):
        return self.corredor is not None

    def posicion(self, grafo_m, tiempo):
        """(x, y) of the formation at ``tiempo``, interpolated inside the corridor."""
        if self.corredor is None:
            v = grafo_m.vertice(self.vertice)
            return (v.x, v.y)
        fraccion = (tiempo - self.inicio_corredor) / self.duracion_corredor
        fraccion = min(1.0, max(0.0, fraccion))
        return grafo_m.posicion_en(self.corredor, self.vertice, fraccion)

    # ----- decisions ---------------------------------------------------------

    def decidir(self, grafo_m, defensas, alfa, tiempo):
        """Choose and enter the next corridor from the current vertex.

        Returns a list of EventoBitacora explaining the decision.
        """
        peso, tabla = funcion_peso_convoy(grafo_m, defensas, alfa)
        ruta = dijkstra(grafo_m, self.vertice, grafo_m.salida, peso)
        if ruta is None:
            # Cannot happen with a valid scenario (corridors are never destroyed).
            return [EventoBitacora(tiempo, "convoy", f"El convoy en {self.vertice} no tiene ruta a la salida.")]
        motivo = "ruta de menor costo w(e)"
        siguiente, _ = ruta.primer_paso()
        if self.anterior is not None and siguiente == self.anterior:
            alternativa = mejor_ruta_con_primer_paso_distinto(
                grafo_m, self.vertice, grafo_m.salida, peso, evitar=self.anterior
            )
            if alternativa is not None:
                motivo = (
                    f"la mejor ruta regresaba a {self.anterior} (costo {ruta.costo:.2f}); "
                    f"se usa la alternativa con primer paso distinto (costo {alternativa.costo:.2f})"
                )
                ruta = alternativa
            else:
                motivo = f"no hay alternativa sin regresar a {self.anterior}; se permite el retroceso"
        self._entrar(grafo_m, ruta, tiempo)
        id_e = ruta.aristas[0]
        w, t, p = tabla[id_e]
        mensaje = (
            f"En {ruta.origen} el convoy toma {id_e} hacia {ruta.vertices[1]} "
            f"(t={t:.2f}s, P={p:.1f}, w={w:.2f}). Ruta {' -> '.join(ruta.vertices)}, "
            f"costo total {ruta.costo:.2f}; motivo: {motivo}."
        )
        return [EventoBitacora(tiempo, "convoy", mensaje, {"ruta": ruta, "pesos": tabla})]

    def _entrar(self, grafo_m, ruta, tiempo):
        siguiente, id_e = ruta.primer_paso()
        self.ruta_planeada = ruta
        self.corredor = id_e
        self.destino_corredor = siguiente
        self.inicio_corredor = tiempo
        self.duracion_corredor = grafo_m.tiempo(grafo_m.arista(id_e))

    # ----- movement ----------------------------------------------------------

    def avanzar_hasta(self, grafo_m, tiempo, defensas_en, alfa):
        """Move the convoy up to logical time ``tiempo``.

        ``defensas_en(t)`` returns the active defences at time t (needed when the convoy
        reaches an intersection in the middle of the interval). Several short corridors
        can be completed inside one step; each arrival keeps its exact time.
        """
        eventos = []
        if self.en_salida or not self.hay_vivas():
            return eventos
        if self.corredor is None:
            # Not decided yet (start of the game): decide at the time it reached the vertex.
            t0 = self.tiempo_en_vertice
            eventos += self.decidir(grafo_m, defensas_en(t0), alfa, t0)
        while self.corredor is not None:
            llegada = self.inicio_corredor + self.duracion_corredor
            if llegada > tiempo + EPSILON_TIEMPO:
                break
            self.anterior = self.vertice
            self.vertice = self.destino_corredor
            self.corredor = None
            self.destino_corredor = None
            self.tiempo_en_vertice = llegada
            if self.vertice == grafo_m.salida:
                self.en_salida = True
                eventos.append(EventoBitacora(llegada, "convoy", f"El convoy llegó a la salida {self.vertice}."))
                break
            eventos += self.decidir(grafo_m, defensas_en(llegada), alfa, llegada)
        return eventos
