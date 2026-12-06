"""Tests for the convoy: reactive navigation and the no-backtracking rule (task C1)."""

import unittest

from algoritmos.peligro import DefensaActiva, alcance_efectivo
from dominio.maquina import crear_maquinas
from grafos.grafo_laberinto import GrafoLaberinto
from simulacion.convoy import Convoy
from tests.utilidades import cargar_dict, construir


def artillero_en_t2():
    return [DefensaActiva("S-001", "artillero", 50, 40, alcance_efectivo("artillero", 0, 0.05))]


class TestCreacionConvoy(unittest.TestCase):
    def test_machine_ids_and_hp(self):
        maquinas = crear_maquinas({"tanques": 1, "camiones": 1, "robots": 2})
        self.assertEqual([m.id for m in maquinas], ["TQ-001", "CA-001", "RB-001", "RB-002"])
        self.assertEqual([m.resistencia for m in maquinas], [200, 100, 50, 50])
        self.assertEqual(sum(m.recompensa for m in maquinas), 350)


class TestNavegacion(unittest.TestCase):
    def setUp(self):
        _, self.gm = construir(cargar_dict("ejemplo_contrato.json"))
        self.convoy = Convoy(crear_maquinas({"robots": 1}), "M1")

    def test_avoids_dangerous_route(self):
        # Without defences both routes cost 15. With artillery at T2 the M5 route costs
        # 5 + (4 + 26.67) + (6 + 80) while the M3 route stays at 15.
        self.convoy.vertice = "M2"
        self.convoy.decidir(self.gm, artillero_en_t2(), alfa=1.0, tiempo=0.0)
        self.assertEqual(self.convoy.ruta_planeada.vertices, ["M2", "M3", "M4"])
        self.assertEqual(self.convoy.corredor, "c2")

    def test_alpha_zero_ignores_danger(self):
        self.convoy.vertice = "M2"
        self.convoy.decidir(self.gm, artillero_en_t2(), alfa=0.0, tiempo=0.0)
        self.assertAlmostEqual(self.convoy.ruta_planeada.costo, 10.0)

    def test_moves_through_corridors_and_reaches_exit(self):
        defensas = lambda t: []
        eventos = self.convoy.avanzar_hasta(self.gm, 4.0, defensas, 1.0)
        self.assertEqual(self.convoy.corredor, "c1")
        self.assertEqual(self.convoy.posicion(self.gm, 4.0), (20.0, 25.0))
        eventos += self.convoy.avanzar_hasta(self.gm, 15.0, defensas, 1.0)
        self.assertTrue(self.convoy.en_salida)
        self.assertEqual(self.convoy.vertice, "M4")
        self.assertIn("llegó a la salida", eventos[-1].mensaje)


def grafo_retroceso(con_alternativa=True):
    """S is the entry, X the exit. The convoy is at A, coming from S.

    S --1-- X        From A, going back to S costs 1 + 1 = 2.
    |                Going forward through Q costs 10 + 10 = 20.
    1
    |
    A --10-- Q --10-- X
    """
    gm = GrafoLaberinto("S", "X")
    for n, (x, y) in {"S": (0, 0), "A": (0, 1), "Q": (1, 1), "X": (1, 0)}.items():
        gm.agregar_vertice(n, x, y)
    gm.agregar_arista("sx", "S", "X", longitud=1, velocidad=1)
    gm.agregar_arista("sa", "S", "A", longitud=1, velocidad=1)
    if con_alternativa:
        gm.agregar_arista("aq", "A", "Q", longitud=10, velocidad=1)
        gm.agregar_arista("qx", "Q", "X", longitud=10, velocidad=1)
    return gm


class TestReglaRetroceso(unittest.TestCase):
    def convoy_en_a(self):
        convoy = Convoy(crear_maquinas({"robots": 1}), "S")
        convoy.vertice, convoy.anterior = "A", "S"
        return convoy

    def test_uses_alternative_instead_of_going_back(self):
        convoy = self.convoy_en_a()
        eventos = convoy.decidir(grafo_retroceso(), [], 1.0, 0.0)
        self.assertEqual(convoy.ruta_planeada.vertices, ["A", "Q", "X"])
        self.assertIn("alternativa", eventos[0].mensaje)

    def test_backtracks_when_there_is_no_alternative(self):
        convoy = self.convoy_en_a()
        eventos = convoy.decidir(grafo_retroceso(con_alternativa=False), [], 1.0, 0.0)
        self.assertEqual(convoy.ruta_planeada.vertices, ["A", "S", "X"])
        self.assertIn("retroceso", eventos[0].mensaje)


if __name__ == "__main__":
    unittest.main()
