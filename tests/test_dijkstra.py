"""Tests for Dijkstra and the alternative route with a different first step (task B4)."""

import unittest

from algoritmos.dijkstra import dijkstra, mejor_ruta_con_primer_paso_distinto
from grafos.grafo import Grafo
from grafos.grafo_elevado import MOTO, PIE, GrafoElevado
from grafos.grafo_laberinto import GrafoLaberinto
from tests.utilidades import cargar_dict, construir

PESO = lambda a: a.props["w"]


def grafo_rombo():
    """A-B-D and A-C-D plus a long direct edge A-D.

          B
       1 / \\ 1
        A   D      A-D direct: 5
       2 \\ / 2
          C
    """
    g = Grafo()
    for n, (x, y) in {"A": (0, 0), "B": (1, 1), "C": (1, -1), "D": (2, 0)}.items():
        g.agregar_vertice(n, x, y)
    g.agregar_arista("ab", "A", "B", w=1)
    g.agregar_arista("bd", "B", "D", w=1)
    g.agregar_arista("ac", "A", "C", w=2)
    g.agregar_arista("cd", "C", "D", w=2)
    g.agregar_arista("ad", "A", "D", w=5)
    return g


class TestDijkstra(unittest.TestCase):
    def test_shortest_route(self):
        ruta = dijkstra(grafo_rombo(), "A", "D", PESO)
        self.assertEqual(ruta.vertices, ["A", "B", "D"])
        self.assertEqual(ruta.aristas, ["ab", "bd"])
        self.assertEqual(ruta.costo, 2)
        self.assertEqual(ruta.primer_paso(), ("B", "ab"))

    def test_disabled_edges_change_the_route(self):
        g = grafo_rombo()
        g.set_habilitada("bd", False)
        self.assertEqual(dijkstra(g, "A", "D", PESO).vertices, ["A", "C", "D"])
        g.set_habilitada("cd", False)
        self.assertEqual(dijkstra(g, "A", "D", PESO).vertices, ["A", "D"])
        g.set_habilitada("ad", False)
        self.assertIsNone(dijkstra(g, "A", "D", PESO))

    def test_none_weight_blocks_edge(self):
        ge, _ = construir(cargar_dict("ejemplo_contrato.json"))
        a_pie = dijkstra(ge, "B", "T2", GrafoElevado.peso_medio(PIE))
        self.assertEqual(a_pie.vertices, ["B", "H1", "T2"])  # 25 + 22 = 47 < 20 + 15 + 18
        en_moto = dijkstra(ge, "B", "T2", GrafoElevado.peso_medio(MOTO))
        self.assertEqual(en_moto.vertices, ["B", "T1", "X1", "T2"])  # e2 has no moto time
        self.assertEqual(en_moto.costo, 21)

    def test_same_vertex_and_negative_weight(self):
        g = grafo_rombo()
        ruta = dijkstra(g, "A", "A", PESO)
        self.assertEqual((ruta.vertices, ruta.costo), (["A"], 0.0))
        g.arista("ab").props["w"] = -1
        with self.assertRaises(ValueError):
            dijkstra(g, "A", "D", PESO)

    def test_ties_are_deterministic(self):
        _, gm = construir(cargar_dict("ejemplo_contrato.json"))
        # Both M1-M2-M3-M4 and M1-M2-M5-M4 cost 15 s; repeated runs give the same answer.
        rutas = {tuple(dijkstra(gm, "M1", "M4", GrafoLaberinto.tiempo).vertices) for _ in range(5)}
        self.assertEqual(len(rutas), 1)


class TestPrimerPasoDistinto(unittest.TestCase):
    def test_avoids_given_vertex(self):
        ruta = mejor_ruta_con_primer_paso_distinto(grafo_rombo(), "A", "D", PESO, evitar="B")
        self.assertEqual(ruta.vertices, ["A", "C", "D"])
        self.assertEqual(ruta.costo, 4)

    def test_alternative_does_not_return_through_origin(self):
        # From B, avoiding D: B -> A -> C -> D (cost 1 + 2 + 2), never B -> A -> B -> D.
        ruta = mejor_ruta_con_primer_paso_distinto(grafo_rombo(), "B", "D", PESO, evitar="D")
        self.assertEqual(ruta.vertices, ["B", "A", "C", "D"])
        self.assertEqual(ruta.costo, 5)

    def test_no_alternative(self):
        g = Grafo()
        for n in "ABC":
            g.agregar_vertice(n, 0, 0)
        g.agregar_arista("ab", "A", "B", w=1)
        g.agregar_arista("bc", "B", "C", w=1)
        self.assertIsNone(mejor_ruta_con_primer_paso_distinto(g, "B", "A", PESO, evitar="A"))


if __name__ == "__main__":
    unittest.main()
