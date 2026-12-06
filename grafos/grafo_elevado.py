"""Elevated graph G_E: positions and roads/bridges used by the soldiers (task B1).

Vertex props (see docs/CONTRATO_JSON.md 1.1): ``tipo`` (base, candidato, transito,
helipuerto) and, for candidates, ``radio_vigilancia`` and ``altura_z``.
Edge props: ``tiempo_pie`` and/or ``tiempo_moto`` (missing = means not allowed),
``es_puente`` and, for bridges, ``resistencia_max``, ``resistencia_actual``,
``tiempo_reconstruccion`` and ``personas_reconstruccion``.
"""

from grafos.grafo import Grafo

BASE = "base"
CANDIDATO = "candidato"
TRANSITO = "transito"
HELIPUERTO = "helipuerto"
TIPOS_POSICION = (BASE, CANDIDATO, TRANSITO, HELIPUERTO)

PIE = "pie"
MOTO = "moto"


class GrafoElevado(Grafo):
    def __init__(self):
        super().__init__("G_E")
        self._base = None

    def agregar_vertice(self, id_vertice, x, y, **props):
        tipo = props.get("tipo")
        if tipo not in TIPOS_POSICION:
            raise ValueError(f"invalid position type {tipo!r}")
        if tipo == BASE:
            if self._base is not None:
                raise ValueError("G_E must have exactly one base")
            self._base = id_vertice
        return super().agregar_vertice(id_vertice, x, y, **props)

    def agregar_arista(self, id_arista, u, v, **props):
        props.setdefault("es_puente", False)
        if props["es_puente"]:
            # A bridge starts at full strength (statement, section 3).
            props.setdefault("resistencia_actual", props["resistencia_max"])
        return super().agregar_arista(id_arista, u, v, **props)

    @property
    def base(self):
        return self._base

    def candidatos(self):
        """IDs of candidate positions, sorted for deterministic iteration."""
        return sorted(v.id for v in self.vertices() if v.props.get("tipo") == CANDIDATO)

    def puentes(self):
        return [a for a in self.aristas() if a.props.get("es_puente")]

    @staticmethod
    def tiempo(arista, medio):
        """Travel time of an edge for a means of transport, or None if not allowed."""
        clave = "tiempo_pie" if medio == PIE else "tiempo_moto"
        return arista.props.get(clave)

    @staticmethod
    def peso_medio(medio):
        """Weight function for Dijkstra: time by ``medio``; None blocks the edge."""
        clave = "tiempo_pie" if medio == PIE else "tiempo_moto"
        return lambda arista: arista.props.get(clave)
