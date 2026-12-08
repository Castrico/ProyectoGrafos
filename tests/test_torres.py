"""Tests for the greedy tower selection S(p) (task B5). No pygame needed."""

import unittest

from algoritmos.mst import mst_elevado
from algoritmos.torres import seleccionar_torres
from grafos.grafo_elevado import GrafoElevado
from grafos.grafo_laberinto import GrafoLaberinto
from tests.utilidades import cargar_dict, construir


def laberinto(corredores):
    """corredores: [(id, (x1, y1), (x2, y2), longitud)] -> GrafoLaberinto with velocity 1."""
    gm = GrafoLaberinto()
    for id_c, a, b, longitud in corredores:
        for nombre, (x, y) in ((f"{id_c}a", a), (f"{id_c}b", b)):
            gm.agregar_vertice(nombre, x, y)
        gm.agregar_arista(id_c, f"{id_c}a", f"{id_c}b", longitud=longitud, velocidad=1)
    gm.entrada, gm.salida = f"{corredores[0][0]}a", f"{corredores[0][0]}b"
    return gm


def elevado(candidatos, aristas):
    """candidatos: [(id, x, y, rv)]; aristas: [(id, u, v, tiempo_pie)]. Base B at (1, 1)."""
    ge = GrafoElevado()
    ge.agregar_vertice("B", 1, 1, tipo="base")
    for id_p, x, y, rv in candidatos:
        ge.agregar_vertice(id_p, x, y, tipo="candidato", radio_vigilancia=rv, altura_z=0)
    for id_a, u, v, t in aristas:
        ge.agregar_arista(id_a, u, v, tiempo_pie=t)
    return ge


class TestSeleccion(unittest.TestCase):
    def test_hand_computed_three_candidates(self):
        # Corridors (midpoints): c1 at (10, 50) L=40, c2 at (50, 50) L=30, c3 at (90, 50) L=20.
        gm = laberinto([("c1", (5, 50), (15, 50), 40), ("c2", (45, 50), (55, 50), 30),
                        ("c3", (85, 50), (95, 50), 20)])
        # P1 watches c1 and c2; P2 watches c2 and c3; P3 watches c3 only.
        ge = elevado([("P1", 30, 50, 21), ("P2", 70, 50, 21), ("P3", 90, 40, 11)],
                     [("a", "B", "P1", 10), ("b", "B", "P2", 10), ("c", "B", "P3", 30)])
        sel = seleccionar_torres(ge, gm, mst_elevado(ge), K=3, D0=10)
        # It 1 (D0 = 10): S(P1) = 70/2 = 35, S(P2) = 50/2 = 25, S(P3) = 20/4 = 5 -> P1.
        primera = sel.traza[0].puntajes
        self.assertAlmostEqual(primera["P1"][0], 35.0)
        self.assertAlmostEqual(primera["P2"][0], 25.0)
        self.assertAlmostEqual(primera["P3"][0], 5.0)
        # It 2: c1, c2 covered. S(P2) = 20/2 = 10, S(P3) = 20/4 = 5 -> P2.
        self.assertAlmostEqual(sel.traza[1].puntajes["P2"][0], 10.0)
        # It 3: everything covered, S(P3) = 0 -> stop before K.
        self.assertEqual(sel.torres, ["P1", "P2"])
        self.assertIsNone(sel.traza[2].elegido)
        self.assertIn("cobertura nueva", sel.traza[2].motivo)
        self.assertEqual(sel.longitud_cubierta, 90)
        self.assertAlmostEqual(sel.porcentaje_cobertura, 100.0)

    def test_tie_resolved_by_tree_distance(self):
        # Same S with different D_T (D0 = 10):
        #   Z1: C = 10, D_T = 10 -> 10 / 2 = 5
        #   A1: C = 15, D_T = 20 -> 15 / 3 = 5
        # By id A1 would win, so choosing Z1 proves the D_T rule is applied first.
        gm = laberinto([("c1", (5, 50), (15, 50), 10), ("c2", (85, 50), (95, 50), 15)])
        ge = elevado([("A1", 90, 50, 5), ("Z1", 10, 50, 5)],
                     [("a", "B", "Z1", 10), ("b", "B", "A1", 20)])
        sel = seleccionar_torres(ge, gm, mst_elevado(ge), K=1, D0=10)
        self.assertAlmostEqual(sel.traza[0].puntajes["Z1"][0], sel.traza[0].puntajes["A1"][0])
        self.assertEqual(sel.torres, ["Z1"])
        self.assertIn("empate", sel.traza[0].motivo)

    def test_tie_resolved_by_id(self):
        gm = laberinto([("c1", (5, 50), (15, 50), 10), ("c2", (85, 50), (95, 50), 10)])
        ge = elevado([("T9", 10, 50, 5), ("T2", 90, 50, 5)],
                     [("a", "B", "T9", 10), ("b", "B", "T2", 10)])
        sel = seleccionar_torres(ge, gm, mst_elevado(ge), K=1, D0=10)
        self.assertEqual(sel.torres, ["T2"])

    def test_candidate_outside_component_is_never_chosen(self):
        gm = laberinto([("c1", (5, 50), (15, 50), 100), ("c2", (85, 50), (95, 50), 1)])
        # Z watches the long corridor but is not connected to the base.
        ge = elevado([("Z", 10, 50, 5), ("A", 90, 50, 5)], [("a", "B", "A", 1)])
        sel = seleccionar_torres(ge, gm, mst_elevado(ge), K=2, D0=10)
        self.assertEqual(sel.torres, ["A"])
        self.assertNotIn("Z", sel.traza[0].puntajes)

    def test_stops_at_k(self):
        gm = laberinto([("c1", (5, 50), (15, 50), 10), ("c2", (85, 50), (95, 50), 10)])
        ge = elevado([("A", 10, 50, 5), ("C", 90, 50, 5)], [("a", "B", "A", 1), ("b", "B", "C", 1)])
        sel = seleccionar_torres(ge, gm, mst_elevado(ge), K=1, D0=10)
        self.assertEqual(len(sel.torres), 1)
        self.assertIn("K = 1", sel.traza[-1].motivo)

    def test_corridor_exactly_on_the_radius_border_is_watched(self):
        gm = laberinto([("c1", (40, 50), (60, 50), 10)])        # midpoint (50, 50)
        ge = elevado([("P", 50, 38, 12)], [("a", "B", "P", 1)])  # distance exactly 12
        sel = seleccionar_torres(ge, gm, mst_elevado(ge), K=1, D0=10)
        self.assertEqual(sel.torres, ["P"])
        self.assertEqual(sel.corredores_vigilados, {"c1"})

    def test_contract_example(self):
        ge, gm = construir(cargar_dict("ejemplo_contrato.json"))
        sel = seleccionar_torres(ge, gm, mst_elevado(ge), K=2, D0=30)
        # T1 watches c2 (20) and c4 (28), D_T = 20 -> S = 48 / (1 + 20/30) = 28.8.
        # T2 watches c5 (33), D_T = 53 -> S = 33 / (1 + 53/30) = 11.93.
        self.assertAlmostEqual(sel.traza[0].puntajes["T1"][0], 28.8)
        self.assertEqual(sel.torres, ["T1", "T2"])
        self.assertEqual(sel.corredores_vigilados, {"c2", "c4", "c5"})
        self.assertEqual(sel.puntaje_al_elegir("T1")[1], 48)


if __name__ == "__main__":
    unittest.main()
