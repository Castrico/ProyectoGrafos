"""Tests for Prim's MST over the base component of G_E (task B3). No pygame needed."""

import unittest

from algoritmos.conectividad import componente_conexa
from algoritmos.mst import mst_elevado
from grafos.grafo_elevado import GrafoElevado
from tests.utilidades import cargar_dict, construir


def grafo(vertices, aristas):
    """vertices: [(id, tipo)], aristas: [(id, u, v, tiempo_pie or None, tiempo_moto or None)]."""
    ge = GrafoElevado()
    for i, (id_v, tipo) in enumerate(vertices):
        ge.agregar_vertice(id_v, 10 + i, 10, tipo=tipo)
    for id_a, u, v, pie, moto in aristas:
        props = {}
        if pie is not None:
            props["tiempo_pie"] = pie
        if moto is not None:
            props["tiempo_moto"] = moto
        ge.agregar_arista(id_a, u, v, **props)
    return ge


class TestMST(unittest.TestCase):
    def test_known_tree_by_hand(self):
        # Square B-A-C-D with a diagonal. By hand: take a1 (1), a3 (2), a4 (3); skip a2 (4), a5 (5).
        ge = grafo(
            [("B", "base"), ("A", "candidato"), ("C", "transito"), ("D", "candidato")],
            [("a1", "B", "A", 1, None), ("a2", "A", "C", 4, None), ("a3", "B", "C", 2, None),
             ("a4", "C", "D", 3, None), ("a5", "A", "D", 5, None)],
        )
        arbol = mst_elevado(ge)
        self.assertEqual(arbol.aristas, ["a1", "a3", "a4"])
        self.assertEqual(arbol.peso_total, 6)
        self.assertEqual(arbol.padre["D"], ("C", "a4"))
        self.assertEqual(ge.num_aristas(), 5)  # the tree never removes edges

    def test_equal_weights_resolved_by_edge_id(self):
        # Two edges of weight 2 reach X: "e2" must win over "e9" whatever the insertion order.
        ge = grafo(
            [("B", "base"), ("X", "transito")],
            [("e9", "B", "X", 2, None), ("e2", "B", "X", 2, None)],
        )
        self.assertEqual(mst_elevado(ge).aristas, ["e2"])

    def test_equal_weights_on_different_vertices(self):
        ge = grafo(
            [("B", "base"), ("P", "candidato"), ("Q", "candidato"), ("R", "transito")],
            [("b", "B", "Q", 1, None), ("a", "B", "P", 1, None), ("c", "P", "R", 5, None),
             ("d", "Q", "R", 5, None)],
        )
        # Ties at weight 1 -> "a" then "b"; ties at weight 5 -> "c" (before "d").
        self.assertEqual(mst_elevado(ge).aristas, ["a", "b", "c"])

    def test_vertex_in_other_component_is_excluded(self):
        ge = grafo(
            [("B", "base"), ("A", "candidato"), ("Z", "candidato"), ("Y", "transito")],
            [("a1", "B", "A", 1, None), ("z1", "Z", "Y", 1, None)],
        )
        arbol = mst_elevado(ge)
        self.assertEqual(arbol.vertices, {"B", "A"})
        self.assertFalse(arbol.contiene("Z"))
        self.assertIsNone(arbol.camino_desde_raiz("Z"))

    def test_edge_without_walking_time_is_ignored(self):
        ge = grafo(
            [("B", "base"), ("A", "candidato"), ("M", "candidato")],
            [("a1", "B", "A", 5, 2), ("m1", "A", "M", None, 1)],
        )
        arbol = mst_elevado(ge)
        self.assertEqual(arbol.aristas, ["a1"])
        self.assertNotIn("M", arbol.vertices)  # reachable only by motorbike

    def test_disabled_edge_is_ignored(self):
        ge = grafo(
            [("B", "base"), ("A", "candidato"), ("C", "candidato")],
            [("a1", "B", "A", 1, None), ("a2", "A", "C", 1, None), ("a3", "B", "C", 9, None)],
        )
        ge.set_habilitada("a2", False)
        arbol = mst_elevado(ge)
        self.assertEqual(arbol.aristas, ["a1", "a3"])
        self.assertTrue(ge.arista("a2").props is not None)  # data kept

    def test_tree_distance_three_levels(self):
        # Path B -1- A -2- C -4- D plus a shortcut B-D of 10 that the MST does not use.
        ge = grafo(
            [("B", "base"), ("A", "transito"), ("C", "transito"), ("D", "candidato")],
            [("x1", "B", "A", 1, None), ("x2", "A", "C", 2, None), ("x3", "C", "D", 4, None),
             ("x4", "B", "D", 10, None)],
        )
        arbol = mst_elevado(ge)
        self.assertEqual(arbol.dist_arbol, {"B": 0.0, "A": 1.0, "C": 3.0, "D": 7.0})
        self.assertEqual(arbol.camino_desde_raiz("D"), ["B", "A", "C", "D"])

    def test_tree_distance_differs_from_dijkstra(self):
        # MST keeps B-A (1), A-C (1) and drops B-C (1.5): D_T(B, C) = 2 but the shortest path is 1.5.
        ge = grafo(
            [("B", "base"), ("A", "transito"), ("C", "candidato")],
            [("p", "B", "A", 1, None), ("q", "A", "C", 1, None), ("r", "B", "C", 1.5, None)],
        )
        self.assertEqual(mst_elevado(ge).dist_arbol["C"], 2.0)

    def test_contract_example(self):
        ge, _ = construir(cargar_dict("ejemplo_contrato.json"))
        arbol = mst_elevado(ge)
        # From B: e1 (20) -> T1, e3 (15) -> X1, e4 (18) -> T2, then e5 T2-H1 (22) beats
        # e2 B-H1 (25), so e2 is the edge left out.
        self.assertEqual(arbol.aristas, ["e1", "e3", "e4", "e5"])
        self.assertEqual(arbol.peso_total, 75)
        self.assertEqual(arbol.dist_arbol["H1"], 75)
        self.assertEqual(arbol.dist_arbol["T2"], 53)
        self.assertEqual(arbol.vertices, componente_conexa(ge, "B"))


if __name__ == "__main__":
    unittest.main()
