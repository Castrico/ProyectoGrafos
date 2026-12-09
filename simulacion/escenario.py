"""Escenario: the single facade used by the GUI (plan, section 4).

It owns every piece of a game and is the ONLY way the interface changes the state:

    Escenario.desde_archivo(ruta) / Escenario.desde_json(datos) -> Resultado(datos=Escenario | errors)
    planificar()                         -> Resultado(datos=SeleccionTorres)   MST + towers (B3, B5)
    comprar_soldado(tipo)                -> Resultado                          (D2)
    consultar_ruta(origen, destino, medio) -> Resultado(datos=Ruta)            preview only (B4)
    ordenar_traslado(ids, destino, medio)  -> Resultado                        (D3)
    ordenar_vuelo(id_heli, ids, destino, recogida=None) -> Resultado           (D4)
    avanzar(dt)                          -> [EventoBitacora]                   logical clock (A4)
    vista()                              -> VistaEscenario                     plain read-only data
    indicadores()                        -> dict
    resultado()                          -> ResultadoFinal | None

Game phases: after loading, ``planificar()`` computes the tree and the towers and creates the
simulation engine. From then on the player may buy and move soldiers while the clock is
stopped (t = 0) and keep giving orders while it runs; orders are timestamped with the current
logical time. Nothing can be ordered after the end.

The view is rebuilt on every call from the live objects into frozen dataclasses, so the GUI
can never modify the game by accident (it only receives copies of numbers and strings).
"""

import os
from dataclasses import dataclass

from algoritmos.mst import mst_elevado
from algoritmos.torres import seleccionar_torres
from dominio.constantes import DURACION_MAXIMA, PREFIJO_SOLDADO
from dominio.identificadores import GeneradorIds
from dominio.resultado import Resultado
from dominio.soldado import EN_POSICION
from simulacion.bitacora import EventoBitacora
from simulacion.carga import leer_json, validar_y_construir
from simulacion.compras import comprar_soldado
from simulacion.helicopteros import GestorHelicopteros
from simulacion.motor import MotorSimulacion
from simulacion.ocupacion import OcupacionTorre
from simulacion.puentes import PersonalEnBase
from simulacion.traslado import GestorTraslados


# ----- read-only view ----------------------------------------------------------------


@dataclass(frozen=True)
class VistaVertice:
    id: str
    x: float
    y: float
    tipo: str              # G_E: base/candidato/transito/helipuerto; G_M: "laberinto"
    radio_vigilancia: float = 0.0
    altura_z: float = 0.0
    es_torre: bool = False


@dataclass(frozen=True)
class VistaArista:
    id: str
    u: str
    v: str
    habilitada: bool = True
    tiempo_pie: float = None
    tiempo_moto: float = None
    es_puente: bool = False
    estado_puente: str = None
    resistencia: int = 0
    resistencia_max: int = 0
    en_mst: bool = False
    vigilado: bool = False     # G_M corridor watched by a selected tower
    longitud: float = 0.0
    velocidad: float = 0.0


@dataclass(frozen=True)
class VistaMovil:
    """Something that may be moving along a straight segment (soldier or helicopter)."""

    id: str
    x: float
    y: float
    posicion: str              # last vertex reached
    estado: str
    tipo: str = ""
    destino: str = None        # vertex of the current leg
    usos_restantes: int = 0


@dataclass(frozen=True)
class VistaTorre:
    id: str
    x: float
    y: float
    ocupantes: tuple
    reservas: int
    alcances: tuple            # ((soldier id, type, effective range), ...)


@dataclass(frozen=True)
class VistaMaquina:
    id: str
    tipo: str
    resistencia: int
    resistencia_max: int
    viva: bool


@dataclass(frozen=True)
class VistaIteracion:
    """One greedy step of the tower selection (B5) for the scores panel."""

    numero: int
    elegido: str               # None when the selection stops
    motivo: str
    puntajes: tuple            # ((candidate, S, C, D_T), ...) sorted by candidate id


@dataclass(frozen=True)
class VistaPlanificacion:
    """MST + tower selection results, fixed once planned."""

    iteraciones: tuple         # VistaIteracion
    candidatos: tuple          # every candidate of the base component, sorted
    fuera_componente: tuple    # candidates outside the base component (never eligible)
    vigila: tuple              # ((candidate, (corridor ids...)), ...)
    torres: tuple
    peso_mst: float
    aristas_mst: int
    cobertura: float           # percentage of G_M length watched
    K: int
    D0: float


@dataclass(frozen=True)
class VistaEscenario:
    nombre: str
    tiempo: float
    planificado: bool
    terminado: bool
    vertices_ge: tuple
    aristas_ge: tuple
    vertices_gm: tuple
    corredores: tuple
    entrada: str
    salida: str
    base: str
    torres: tuple              # VistaTorre of the selected towers
    soldados: tuple            # VistaMovil
    helicopteros: tuple        # VistaMovil
    convoy_xy: tuple
    convoy_ruta: tuple         # vertices of the route the convoy plans to follow
    maquinas: tuple
    presupuesto: dict
    resultado: object
    planificacion: VistaPlanificacion = None


# ----- facade --------------------------------------------------------------------------


class Escenario:
    def __init__(self, cargado):
        """Use desde_json / desde_archivo; ``cargado`` is a valid simulacion.carga.EscenarioCargado."""
        self.nombre = cargado.nombre
        self.ge = cargado.ge
        self.gm = cargado.gm
        self.parametros = cargado.parametros
        self.presupuesto = cargado.presupuesto
        self._maquinas = cargado.maquinas
        self.helicopteros = {h.id: h for h in cargado.helicopteros}
        self.soldados = {}
        self._ids_soldados = GeneradorIds(PREFIJO_SOLDADO)
        self.personal = PersonalEnBase(self.soldados, self.ge.base)
        self.arbol = None
        self.seleccion = None
        self.motor = None
        self.ocupacion = None
        self.traslados = None
        self.vuelos = None
        self._vista_plan = None
        self.bitacora = []

    # ----- creation -------------------------------------------------------------

    @classmethod
    def desde_json(cls, datos, nombre_por_defecto="Escenario"):
        """Validate a parsed JSON dict. Resultado.datos = Escenario, or the tuple of errors."""
        carga = validar_y_construir(datos, nombre_por_defecto)
        if not carga.ok:
            return Resultado.fallo(f"El escenario tiene {len(carga.errores)} error(es).", carga.errores)
        escenario = cls(carga.escenario)
        escenario._anotar(0.0, "sistema",
                          f"Escenario '{escenario.nombre}' cargado: {escenario.ge.num_vertices()} posiciones, "
                          f"{escenario.gm.num_aristas()} corredores y {len(escenario._maquinas)} máquinas.")
        return Resultado.exito(f"Escenario '{escenario.nombre}' cargado.", escenario)

    @classmethod
    def desde_archivo(cls, ruta):
        """Read and validate a JSON file chosen by the user (never a fixed path)."""
        if not isinstance(ruta, str) or not ruta:
            return Resultado.fallo("No se seleccionó ningún archivo.", ())
        datos, errores = leer_json(ruta)
        if errores:
            return Resultado.fallo(f"No se pudo leer el archivo ({len(errores)} error(es)).", tuple(errores))
        nombre = os.path.splitext(os.path.basename(ruta))[0] or "Escenario"
        return cls.desde_json(datos, nombre)

    # ----- planning -------------------------------------------------------------

    @property
    def planificado(self):
        return self.motor is not None

    def planificar(self):
        """MST from the base (B3) + greedy towers (B5); then the game can start. Idempotent."""
        if self.planificado:
            return Resultado.exito("El escenario ya está planificado.", self.seleccion)
        self.arbol = mst_elevado(self.ge)
        self.seleccion = seleccionar_torres(self.ge, self.gm, self.arbol,
                                            self.parametros["K"], self.parametros["D0"])
        torres = self.seleccion.torres
        self.motor = MotorSimulacion(self.ge, self.gm, self._maquinas, torres, self.parametros,
                                     self.presupuesto, self.personal)
        self.ocupacion = OcupacionTorre(torres)
        self.traslados = GestorTraslados(self.ge, self.motor, self.soldados, self.ocupacion,
                                         self.personal)
        self.vuelos = GestorHelicopteros(self.ge, self.motor, self.soldados, self.helicopteros,
                                         self.ocupacion, self.presupuesto, self.personal)
        fuera = sorted(set(self.ge.candidatos()) - set(self.arbol.vertices))
        self._vista_plan = self._crear_vista_plan(fuera)
        self._anotar(0.0, "planificacion",
                     f"Árbol de expansión mínima desde {self.ge.base}: {len(self.arbol.aristas)} "
                     f"conexiones, peso total {self.arbol.peso_total:.2f} s a pie."
                     + (f" Candidatos fuera de la componente de la base: {', '.join(fuera)}." if fuera else ""))
        for it in self.seleccion.traza:
            self._anotar(0.0, "planificacion", f"Iteración {it.numero}: {it.motivo}")
        self._anotar(0.0, "planificacion",
                     f"Torres seleccionadas: {', '.join(torres) if torres else 'ninguna'}; "
                     f"cobertura {self.seleccion.porcentaje_cobertura:.1f}% de la longitud de G_M.")
        return Resultado.exito(
            f"Planificación lista: {len(torres)} torre(s) ({', '.join(torres) or 'ninguna'}), "
            f"cobertura {self.seleccion.porcentaje_cobertura:.1f}%.", self.seleccion)

    # ----- orders ---------------------------------------------------------------

    @property
    def tiempo(self):
        return self.motor.tiempo if self.motor else 0.0

    def _bloqueo(self):
        if not self.planificado:
            return Resultado.fallo("Primero planifique el escenario (MST y torres).")
        if self.motor.terminado:
            return Resultado.fallo("La partida terminó; no se aceptan más órdenes.")
        return None

    def comprar_soldado(self, tipo):
        bloqueo = self._bloqueo()
        if bloqueo:
            return bloqueo
        r = comprar_soldado(self.presupuesto, self.soldados, self.ge.base, tipo, self._ids_soldados)
        return self._registrar(r, "compra")

    def consultar_ruta(self, origen, destino, medio):
        """Best ground route with the current enabled edges, without moving anybody."""
        if not (self.ge.tiene_vertice(origen) and self.ge.tiene_vertice(destino)):
            return Resultado.fallo("Origen o destino inexistente en G_E.")
        if self.traslados is None:
            return Resultado.fallo("Primero planifique el escenario.")
        ruta = self.traslados.ruta(origen, destino, medio)
        if ruta is None:
            return Resultado.fallo(f"No hay ruta {medio} de {origen} a {destino} con las conexiones habilitadas.")
        return Resultado.exito(f"Ruta {medio}: {' -> '.join(ruta.vertices)} ({ruta.costo:.2f} s).", ruta)

    def ordenar_traslado(self, ids_soldados, destino, medio):
        bloqueo = self._bloqueo()
        if bloqueo:
            return bloqueo
        return self._registrar(self.traslados.ordenar(ids_soldados, destino, medio, self.tiempo), "traslado")

    def ordenar_vuelo(self, id_helicoptero, ids_soldados, destino, recogida=None):
        bloqueo = self._bloqueo()
        if bloqueo:
            return bloqueo
        if recogida is not None:
            fuera = [i for i in ids_soldados if i in self.soldados and self.soldados[i].posicion != recogida]
            if fuera:
                return self._registrar(Resultado.fallo(
                    f"{', '.join(fuera)} no está(n) en el punto de recogida {recogida}."), "helicoptero")
        return self._registrar(
            self.vuelos.ordenar(id_helicoptero, ids_soldados, destino, self.tiempo), "helicoptero")

    # ----- time -----------------------------------------------------------------

    def avanzar(self, dt):
        """Advance the logical clock dt seconds (whole combat steps). Returns the new log lines."""
        if not self.planificado:
            return []
        eventos = self.motor.avanzar(dt) + self.traslados.tomar_pendientes()
        eventos.sort(key=lambda e: e.tiempo)  # stable: same-time lines keep their order
        self.bitacora += eventos
        return eventos

    def ejecutar_hasta_el_final(self):
        """Run the rest of the game without GUI (tests and console)."""
        eventos = []
        while self.planificado and not self.motor.terminado:
            eventos += self.avanzar(self.parametros["paso_combate"] * 100)
        return eventos

    def resultado(self):
        return self.motor.resultado if self.motor else None

    # ----- read-only data -------------------------------------------------------

    def indicadores(self):
        base = self.motor.indicadores() if self.motor else {
            "tiempo": 0.0, "maquinas_vivas": len(self._maquinas), "maquinas_destruidas": 0,
            "resistencia_total": sum(m.resistencia for m in self._maquinas)}
        estados = {}
        for s in self.soldados.values():
            estados[s.estado] = estados.get(s.estado, 0) + 1
        return {
            **base,
            "tiempo_restante": max(0.0, DURACION_MAXIMA - base["tiempo"]),
            "presupuesto_disponible": self.presupuesto.disponible,
            "presupuesto_reservado": self.presupuesto.reservado,
            "soldados": len(self.soldados),
            "soldados_por_estado": estados,
            "torres": list(self.seleccion.torres) if self.seleccion else [],
            "cobertura": round(self.seleccion.porcentaje_cobertura, 2) if self.seleccion else 0.0,
            "usos_helicopteros": {h.id: h.usos_restantes for h in self.helicopteros.values()},
        }

    def vista(self):
        t = self.tiempo
        torres = set(self.seleccion.torres) if self.seleccion else set()
        mst = set(self.arbol.aristas) if self.arbol else set()
        vigilados = self.seleccion.corredores_vigilados if self.seleccion else frozenset()
        estado_puentes = self.motor.puentes.estado if self.motor else {}

        vertices_ge = tuple(
            VistaVertice(v.id, v.x, v.y, v.props.get("tipo"), v.props.get("radio_vigilancia", 0.0),
                         v.props.get("altura_z", 0.0), v.id in torres)
            for v in self.ge.vertices())
        aristas_ge = tuple(
            VistaArista(a.id, a.u, a.v, a.habilitada, a.props.get("tiempo_pie"), a.props.get("tiempo_moto"),
                        bool(a.props.get("es_puente")), estado_puentes.get(a.id),
                        a.props.get("resistencia_actual", 0), a.props.get("resistencia_max", 0),
                        a.id in mst)
            for a in self.ge.aristas())
        vertices_gm = tuple(VistaVertice(v.id, v.x, v.y, "laberinto") for v in self.gm.vertices())
        corredores = tuple(
            VistaArista(c.id, c.u, c.v, vigilado=c.id in vigilados, longitud=c.props["longitud"],
                        velocidad=c.props["velocidad"])
            for c in self.gm.aristas())

        vista_torres = ()
        if self.ocupacion is not None:
            defensores = self.motor.defensores
            vista_torres = tuple(
                VistaTorre(tid, self.ge.vertice(tid).x, self.ge.vertice(tid).y,
                           tuple(self.ocupacion.ocupantes(tid)), self.ocupacion.reservas(tid),
                           tuple((d.id, d.tipo, d.alcance) for d in sorted(defensores.values(), key=lambda d: d.id)
                                 if d.torre == tid))
                for tid in self.ocupacion.torres())

        soldados = tuple(
            VistaMovil(s.id, *self._xy(s.posicion, s.tramo, t), s.posicion, s.estado, s.tipo,
                       s.tramo[1] if s.tramo else None)
            for s in sorted(self.soldados.values(), key=lambda s: s.id))
        helicopteros = tuple(
            VistaMovil(h.id, *self._xy(h.posicion, h.tramo, t), h.posicion,
                       "en_vuelo" if h.en_vuelo else EN_POSICION, "helicoptero",
                       h.tramo[1] if h.tramo else None, h.usos_restantes)
            for h in sorted(self.helicopteros.values(), key=lambda h: h.id))

        if self.motor:
            convoy = self.motor.convoy
            convoy_xy = tuple(convoy.posicion(self.gm, t))
            ruta = tuple(convoy.ruta_planeada.vertices) if convoy.ruta_planeada else ()
            maquinas = convoy.maquinas
        else:
            e = self.gm.vertice(self.gm.entrada)
            convoy_xy, ruta, maquinas = (e.x, e.y), (), sorted(self._maquinas, key=lambda m: m.id)

        return VistaEscenario(
            nombre=self.nombre, tiempo=t, planificado=self.planificado,
            terminado=bool(self.motor and self.motor.terminado),
            vertices_ge=vertices_ge, aristas_ge=aristas_ge, vertices_gm=vertices_gm,
            corredores=corredores, entrada=self.gm.entrada, salida=self.gm.salida, base=self.ge.base,
            torres=vista_torres, soldados=soldados, helicopteros=helicopteros,
            convoy_xy=convoy_xy, convoy_ruta=ruta,
            maquinas=tuple(VistaMaquina(m.id, m.tipo, m.resistencia, m.resistencia_max, m.viva)
                           for m in maquinas),
            presupuesto=self.presupuesto.saldos(), resultado=self.resultado(),
            planificacion=self._vista_plan,
        )

    # ----- helpers --------------------------------------------------------------

    def _crear_vista_plan(self, fuera):
        """Copy the MST and greedy trace into frozen data (computed once: it never changes)."""
        sel = self.seleccion
        iteraciones = tuple(
            VistaIteracion(it.numero, it.elegido, it.motivo,
                           tuple((p, s, c, d) for p, (s, c, d) in sorted(it.puntajes.items())))
            for it in sel.traza)
        candidatos = tuple(sorted(sel.vigila))
        return VistaPlanificacion(
            iteraciones=iteraciones,
            candidatos=candidatos,
            fuera_componente=tuple(fuera),
            vigila=tuple((p, tuple(sorted(sel.vigila[p]))) for p in candidatos),
            torres=tuple(sel.torres),
            peso_mst=self.arbol.peso_total,
            aristas_mst=len(self.arbol.aristas),
            cobertura=sel.porcentaje_cobertura,
            K=self.parametros["K"],
            D0=self.parametros["D0"],
        )

    def _xy(self, posicion, tramo, t):
        """Coordinates of a mobile: its vertex, or interpolated inside its current leg."""
        if tramo is None:
            v = self.ge.vertice(posicion)
            return v.x, v.y
        desde, hasta, t0, t1 = tramo
        a, b = self.ge.vertice(desde), self.ge.vertice(hasta)
        f = 1.0 if t1 <= t0 else min(1.0, max(0.0, (t - t0) / (t1 - t0)))
        return a.x + (b.x - a.x) * f, a.y + (b.y - a.y) * f

    def _anotar(self, tiempo, categoria, mensaje):
        evento = EventoBitacora(tiempo, categoria, mensaje)
        self.bitacora.append(evento)
        return evento

    def _registrar(self, resultado, categoria):
        prefijo = "" if resultado.ok else "Orden rechazada: "
        self._anotar(self.tiempo, categoria, prefijo + resultado.mensaje)
        return resultado

