"""Tests for Grafo, GrafoElevado and GrafoLaberinto (tasks A2, B1)."""

import unittest

from grafos.grafo import Grafo
from grafos.grafo_elevado import MOTO, PIE, GrafoElevado
from grafos.grafo_laberinto import GrafoLaberinto
from tests.utilidades import cargar_dict, construir


class TestGrafo(unittest.TestCase):
    def setUp(self):
        self.g = Grafo()
        for i, nombre in enumerate("ABC"):
            self.g.agregar_vertice(nombre, i, 0)

    def test_edges_are_undirected_and_identified(self):
        self.g.agregar_arista("e1", "A", "B", peso=3)
        self.g.agregar_arista("e2", "A", "B", peso=5)  # parallel edge, different identity
        vecinos_a = [(v, a.id) for v, a in self.g.vecinos("A")]
        vecinos_b = [(v, a.id) for v, a in self.g.vecinos("B")]
        self.assertEqual(vecinos_a, [("B", "e1"), ("B", "e2")])
        self.assertEqual(vecinos_b, [("A", "e1"), ("A", "e2")])

    def test_disabled_edge_keeps_data_and_is_hidden(self):
        self.g.agregar_arista("e1", "A", "B", peso=3)
        self.assertTrue(self.g.set_habilitada("e1", False))
        self.assertEqual(self.g.vecinos("A"), [])
        self.assertEqual(len(self.g.vecinos("A", incluir_inhabilitadas=True)), 1)
        self.assertEqual(self.g.arista("e1").props["peso"], 3)
        self.assertFalse(self.g.set_habilitada("e1", False))  # no change
        self.g.set_habilitada("e1", True)
        self.assertEqual(len(self.g.vecinos("A")), 1)

    def test_invalid_edges_raise(self):
        self.g.agregar_arista("e1", "A", "B")
        with self.assertRaises(ValueError):
            self.g.agregar_arista("e1", "B", "C")
        with self.assertRaises(ValueError):
            self.g.agregar_arista("e2", "A", "Z")
        with self.assertRaises(ValueError):
            self.g.agregar_arista("e3", "A", "A")
        with self.assertRaises(ValueError):
            self.g.agregar_vertice("A", 9, 9)

    def test_filter_and_geometry(self):
        self.g.agregar_arista("e1", "A", "C", tipo="x")
        self.g.agregar_arista("e2", "A", "B", tipo="y")
        solo_y = self.g.vecinos("A", filtro=lambda a: a.props["tipo"] == "y")
        self.assertEqual([v for v, _ in solo_y], ["B"])
        self.assertEqual(self.g.distancia("A", "C"), 2.0)
        self.assertEqual(self.g.punto_medio("e1"), (1.0, 0.0))


class TestGrafosDelEscenario(unittest.TestCase):
    def setUp(self):
        self.ge, self.gm = construir(cargar_dict("ejemplo_contrato.json"))

    def test_elevated_graph(self):
        self.assertEqual(self.ge.base, "B")
        self.assertEqual(self.ge.candidatos(), ["T1", "T2"])
        puente = self.ge.arista("e3")
        self.assertEqual(puente.props["resistencia_actual"], 3)
        self.assertEqual([a.id for a in self.ge.puentes()], ["e3"])
        self.assertEqual(GrafoElevado.tiempo(self.ge.arista("e2"), PIE), 25)
        self.assertIsNone(GrafoElevado.tiempo(self.ge.arista("e2"), MOTO))

    def test_only_one_base(self):
        with self.assertRaises(ValueError):
            self.ge.agregar_vertice("B2", 1, 1, tipo="base")

    def test_maze_time_is_length_over_speed(self):
        self.assertEqual(GrafoLaberinto.tiempo(self.gm.arista("c2")), 5.0)
        self.assertEqual(GrafoLaberinto.tiempo(self.gm.arista("c5")), 6.0)
        self.assertEqual(self.gm.posicion_en("c1", "M2", 0.2), (20.0, 25.0))
        with self.assertRaises(ValueError):
            self.gm.agregar_arista("cx", "M1", "M3", longitud=0, velocidad=1)


if __name__ == "__main__":
    unittest.main()
