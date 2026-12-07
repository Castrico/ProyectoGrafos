"""Tests for connectivity (task B2)."""

import unittest

from algoritmos.conectividad import componente_conexa, existe_camino
from grafos.grafo import Grafo
from tests.utilidades import cargar_dict, construir


class TestConectividad(unittest.TestCase):
    def setUp(self):
        self.ge, self.gm = construir(cargar_dict("ejemplo_contrato.json"))

    def test_whole_elevated_graph_is_connected(self):
        self.assertEqual(componente_conexa(self.ge, "B"), {"B", "T1", "T2", "X1", "H1"})

    def test_destroyed_bridge_splits_component(self):
        self.ge.set_habilitada("e3", False)
        self.ge.set_habilitada("e5", False)
        self.assertEqual(componente_conexa(self.ge, "B"), {"B", "T1", "H1"})
        self.assertFalse(existe_camino(self.ge, "B", "X1"))
        self.ge.set_habilitada("e3", True)
        self.assertTrue(existe_camino(self.ge, "B", "X1"))

    def test_filter_by_means_of_transport(self):
        # Edge e2 (B-H1) has no motorbike time.
        solo_moto = lambda a: a.props.get("tiempo_moto") is not None
        self.ge.set_habilitada("e5", False)
        # On foot H1 is still reachable through e2; by motorbike it is not.
        self.assertIn("H1", componente_conexa(self.ge, "B"))
        self.assertNotIn("H1", componente_conexa(self.ge, "B", solo_moto))

    def test_maze_entry_reaches_exit(self):
        self.assertTrue(existe_camino(self.gm, self.gm.entrada, self.gm.salida))

    def test_isolated_vertex(self):
        g = Grafo()
        g.agregar_vertice("A", 0, 0)
        g.agregar_vertice("B", 1, 0)
        self.assertEqual(componente_conexa(g, "A"), {"A"})
        self.assertFalse(existe_camino(g, "A", "B"))
        self.assertFalse(existe_camino(g, "A", "Z"))


if __name__ == "__main__":
    unittest.main()
