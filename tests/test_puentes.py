"""Tests for dynamic bridges (task C5)."""

import unittest

from algoritmos.conectividad import existe_camino
from dominio.soldado import Soldado
from simulacion.puentes import DESTRUIDO, HABILITADO, RECONSTRUYENDO, GestorPuentes, PersonalEnBase
from simulacion.reloj import ColaEventos
from tests.utilidades import cargar_dict, construir


def ejecutar_eventos(cola, hasta):
    salida = []
    for e in cola.extraer_hasta(hasta):
        salida += e.accion(e.tiempo) or []
    return salida


class TestPuentes(unittest.TestCase):
    def setUp(self):
        self.ge, _ = construir(cargar_dict("ejemplo_contrato.json"))
        self.ge.set_habilitada("e5", False)  # make e3 the only way to X1 / T2
        self.cola = ColaEventos()
        self.gestor = GestorPuentes(self.ge, self.cola)
        self.cambios = []
        self.gestor.suscribir(lambda t, p, h: self.cambios.append((t, p, h)))

    def test_walking_does_not_wear_and_roads_are_ignored(self):
        self.assertEqual(self.gestor.registrar_cruce_moto("e1", 1.0), [])  # not a bridge
        self.assertEqual(self.ge.arista("e3").props["resistencia_actual"], 3)

    def test_collapse_and_rebuild(self):
        for t in (1.0, 2.0):
            self.gestor.registrar_cruce_moto("e3", t)
        self.assertEqual(self.ge.arista("e3").props["resistencia_actual"], 1)
        self.assertTrue(self.gestor.puede_iniciar_cruce("e3"))
        eventos = self.gestor.registrar_cruce_moto("e3", 3.0)
        self.assertTrue(any("colapsó" in e.mensaje for e in eventos))
        self.assertFalse(self.gestor.puede_iniciar_cruce("e3"))
        self.assertFalse(existe_camino(self.ge, "B", "X1"))
        self.assertEqual(self.cambios, [(3.0, "e3", False)])
        # A crossing that started before the collapse finishes without breaking anything.
        self.assertEqual(self.gestor.registrar_cruce_moto("e3", 3.5), [])
        # Unlimited workers: reconstruction started at t=3 and ends at t=33.
        self.assertEqual(self.gestor.estado["e3"], RECONSTRUYENDO)
        self.assertEqual(ejecutar_eventos(self.cola, 32.9), [])
        eventos = ejecutar_eventos(self.cola, 33.0)
        self.assertIn("reconstruido", eventos[0].mensaje)
        self.assertEqual(self.gestor.estado["e3"], HABILITADO)
        self.assertEqual(self.ge.arista("e3").props["resistencia_actual"], 3)
        self.assertTrue(existe_camino(self.ge, "B", "X1"))
        self.assertEqual(self.cambios[-1], (33.0, "e3", True))

    def test_reconstruction_waits_for_soldiers_at_base(self):
        soldados = {"S-001": Soldado("S-001", "infanteria", "B")}
        personal = PersonalEnBase(soldados, "B")
        gestor = GestorPuentes(self.ge, self.cola, personal)
        for t in (1.0, 2.0, 3.0):
            gestor.registrar_cruce_moto("e3", t)
        self.assertEqual(gestor.estado["e3"], DESTRUIDO)  # needs 2 workers, only 1
        soldados["S-002"] = Soldado("S-002", "artillero", "B")
        eventos = gestor.intentar_reconstrucciones(10.0)
        self.assertIn("S-001, S-002", eventos[0].mensaje)
        self.assertEqual(personal.ocupados, {"S-001", "S-002"})
        ejecutar_eventos(self.cola, 40.0)
        self.assertEqual(personal.ocupados, set())
        self.assertEqual(gestor.estado["e3"], HABILITADO)


if __name__ == "__main__":
    unittest.main()
