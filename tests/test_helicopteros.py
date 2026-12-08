"""Tests for helicopter operations and distribution among towers (task D4). No pygame needed."""

import math
import unittest

from dominio.helicoptero import Helicoptero
from dominio.maquina import crear_maquinas
from dominio.soldado import EN_POSICION, EN_VUELO, Soldado
from simulacion.helicopteros import GestorHelicopteros
from simulacion.motor import MotorSimulacion
from simulacion.ocupacion import OcupacionTorre
from simulacion.puentes import PersonalEnBase
from simulacion.recursos import Presupuesto
from simulacion.traslado import GestorTraslados
from tests.utilidades import cargar_dict, construir

D_B_T1 = math.hypot(25, 10)   # B (10, 10) -> T1 (35, 20)
D_T1_T2 = 25.0                # T1 -> T2 (50, 40)


class Mundo:
    """Contract example (helicopter H-1: speed 10, cost 150, 2 uses) with a slow convoy."""

    def __init__(self, n_soldados=4, torres=("T1", "T2"), extra=(), helicopteros=None,
                 presupuesto=1200):
        datos = cargar_dict("ejemplo_contrato.json")
        for c in datos["grafo_laberinto"]["corredores"]:
            c["velocidad"] = c["velocidad"] / 100
        for id_v, x, y in extra:
            datos["grafo_elevado"]["vertices"].append(
                {"id": id_v, "x": x, "y": y, "tipo": "candidato", "radio_vigilancia": 5, "altura_z": 0})
        self.ge, gm = construir(datos)
        self.soldados = {f"S-00{i}": Soldado(f"S-00{i}", "infanteria", "B")
                         for i in range(1, n_soldados + 1)}
        self.personal = PersonalEnBase(self.soldados, "B")
        self.presupuesto = Presupuesto(presupuesto)
        self.motor = MotorSimulacion(self.ge, gm, crear_maquinas(datos["convoy"]), list(torres),
                                     datos["parametros"], self.presupuesto, self.personal)
        self.ocupacion = OcupacionTorre(torres)
        helicopteros = helicopteros or [("H-1", 10, 150, 2)]
        self.helis = {h[0]: Helicoptero(*h, posicion="B") for h in helicopteros}
        self.vuelos = GestorHelicopteros(self.ge, self.motor, self.soldados, self.helis,
                                         self.ocupacion, self.presupuesto, self.personal)
        self.traslados = GestorTraslados(self.ge, self.motor, self.soldados, self.ocupacion,
                                         self.personal)

    def hasta(self, t):
        eventos = []
        while self.motor.tiempo < t - 1e-9:
            eventos += self.motor.avanzar(self.motor.paso)
        return eventos

    def todos(self):
        return sorted(self.soldados)


class TestOperacion(unittest.TestCase):
    def test_four_soldiers_three_unload_and_one_goes_to_the_next_tower(self):
        m = Mundo()
        r = m.vuelos.ordenar("H-1", m.todos(), "T1", 0.0)
        self.assertTrue(r.ok, r.mensaje)
        # Money reserved, not spent yet; one use consumed.
        self.assertEqual(m.presupuesto.saldos(), {"disponible": 1050, "reservado": 150})
        self.assertEqual(m.helis["H-1"].usos_restantes, 1)
        self.assertEqual(m.soldados["S-001"].estado, EN_VUELO)
        self.assertEqual(m.ocupacion.reservas("T1"), 3)
        m.hasta(D_B_T1 / 10 + 0.1)
        self.assertEqual(m.ocupacion.ocupantes("T1"), ["S-001", "S-002", "S-003"])
        self.assertEqual(m.ocupacion.reservas("T2"), 1)  # reserved when heading there
        self.assertEqual(m.soldados["S-004"].estado, EN_VUELO)
        eventos = m.hasta((D_B_T1 + D_T1_T2) / 10 + 0.1)
        self.assertEqual(m.ocupacion.ocupantes("T2"), ["S-004"])
        self.assertEqual(m.soldados["S-004"].posicion, "T2")
        self.assertEqual(m.soldados["S-004"].estado, EN_POSICION)
        self.assertEqual(sorted(m.motor.defensores), m.todos())
        self.assertEqual(m.presupuesto.saldos(), {"disponible": 1050, "reservado": 0})
        self.assertFalse(m.helis["H-1"].en_vuelo)
        self.assertEqual(m.helis["H-1"].posicion, "T2")
        self.assertEqual(m.vuelos.vuelos[r.datos["vuelo"]].recorrido, ["B", "T1", "T2"])
        self.assertTrue(any("terminó la operación" in e.mensaje for e in eventos))

    def test_leftovers_return_to_the_base_in_the_same_operation(self):
        m = Mundo()
        m.ocupacion.reservar("T1", 2)   # T1 admits only one more
        m.ocupacion.reservar("T2", 3)   # T2 full
        r = m.vuelos.ordenar("H-1", ["S-001", "S-002", "S-003"], "T1", 0.0)
        self.assertTrue(r.ok, r.mensaje)
        eventos = m.hasta(2 * D_B_T1 / 10 + 0.1)
        self.assertEqual(m.soldados["S-001"].posicion, "T1")
        for id_s in ("S-002", "S-003"):
            self.assertEqual(m.soldados[id_s].posicion, "B")
            self.assertEqual(m.soldados[id_s].estado, EN_POSICION)
        self.assertEqual(m.helis["H-1"].posicion, "B")
        self.assertEqual(m.helis["H-1"].usos_restantes, 1)  # still one use for the whole operation
        self.assertTrue(any("regresa a la base" in e.mensaje for e in eventos))

    def test_next_tower_is_the_nearest_one(self):
        # From T1 (35, 20): T3 at (35, 30) is 10 away, T2 is 25 away.
        m = Mundo(n_soldados=4, torres=("T1", "T2", "T3"), extra=[("T3", 35, 30)])
        m.vuelos.ordenar("H-1", m.todos(), "T1", 0.0)
        m.hasta((D_B_T1 + 10) / 10 + 0.1)
        self.assertEqual(m.ocupacion.ocupantes("T3"), ["S-004"])

    def test_equal_distance_is_resolved_by_id(self):
        # T3 at (35, 45) is exactly 25 away from T1, like T2 -> T2 wins by id.
        m = Mundo(n_soldados=4, torres=("T1", "T2", "T3"), extra=[("T3", 35, 45)])
        self.assertAlmostEqual(m.vuelos.distancia("T1", "T3"), m.vuelos.distancia("T1", "T2"))
        m.vuelos.ordenar("H-1", m.todos(), "T1", 0.0)
        m.hasta((D_B_T1 + 25) / 10 + 0.1)
        self.assertEqual(m.ocupacion.ocupantes("T2"), ["S-004"])
        self.assertEqual(m.ocupacion.ocupantes("T3"), [])

    def test_empty_positioning_leg_to_a_heliport(self):
        m = Mundo(n_soldados=2)
        for s in m.soldados.values():
            s.posicion = "H1"
        r = m.vuelos.ordenar("H-1", ["S-001", "S-002"], "T2", 0.0)
        self.assertTrue(r.ok, r.mensaje)
        self.assertIn("vacío", r.mensaje)
        m.hasta(3.0 + 3.9)  # B -> H1 = 30 u (3 s), H1 -> T2 = 40 u (4 s)
        self.assertEqual(m.ocupacion.ocupantes("T2"), [])
        m.hasta(7.0)
        self.assertEqual(m.ocupacion.ocupantes("T2"), ["S-001", "S-002"])

    def test_simultaneous_flights_cannot_overfill_a_tower(self):
        m = Mundo(n_soldados=5, helicopteros=[("H-1", 10, 150, 2), ("H-2", 10, 0, 1)])
        self.assertTrue(m.vuelos.ordenar("H-1", ["S-001", "S-002", "S-003"], "T1", 0.0).ok)
        r = m.vuelos.ordenar("H-2", ["S-004"], "T1", 0.0)
        self.assertFalse(r.ok)
        self.assertIn("lugares libres", r.mensaje)
        self.assertFalse(m.traslados.ordenar(["S-005"], "T1", "pie", 0.0).ok)
        # Zero cost flights are allowed (contract I-9).
        self.assertTrue(m.vuelos.ordenar("H-2", ["S-004"], "T2", 0.0).ok)


class TestRechazos(unittest.TestCase):
    def assertRechazo(self, m, args, texto):
        antes = (m.presupuesto.saldos(), {h.id: h.usos_restantes for h in m.helis.values()},
                 len(m.vuelos.vuelos), m.ocupacion.reservas("T1"), m.ocupacion.reservas("T2"))
        r = m.vuelos.ordenar(*args, m.motor.tiempo)
        self.assertFalse(r.ok, args)
        self.assertIn(texto, r.mensaje, args)
        despues = (m.presupuesto.saldos(), {h.id: h.usos_restantes for h in m.helis.values()},
                   len(m.vuelos.vuelos), m.ocupacion.reservas("T1"), m.ocupacion.reservas("T2"))
        self.assertEqual(antes, despues)

    def test_invalid_orders_change_nothing(self):
        m = Mundo(n_soldados=6)
        m.soldados["S-006"].posicion = "X1"
        self.assertRechazo(m, ("H-9", ["S-001"], "T1"), "no existe")
        self.assertRechazo(m, ("H-1", [f"S-00{i}" for i in range(1, 6)], "T1"), "máximo 4")
        self.assertRechazo(m, ("H-1", ["S-006"], "T1"), "helipuerto")
        self.assertRechazo(m, ("H-1", ["S-001", "S-006"], "T1"), "mismo punto")
        self.assertRechazo(m, ("H-1", ["S-001"], "X1"), "no es una torre")
        self.assertRechazo(m, ("H-1", [], "T1"), "al menos")

    def test_budget_and_uses(self):
        m = Mundo(n_soldados=3, presupuesto=100)
        self.assertRechazo(m, ("H-1", ["S-001"], "T1"), "Presupuesto insuficiente")
        m = Mundo(n_soldados=3)
        self.assertTrue(m.vuelos.ordenar("H-1", ["S-001"], "T1", 0.0).ok)
        self.assertRechazo(m, ("H-1", ["S-002"], "T1"), "en una operación")
        m.hasta(3.0)
        m.soldados["S-002"].posicion = "B"
        # Second use: the helicopter is at T1 and flies empty to the base first.
        self.assertTrue(m.vuelos.ordenar("H-1", ["S-002"], "T2", m.motor.tiempo).ok)
        m.hasta(20.0)
        self.assertRechazo(m, ("H-1", ["S-003"], "T1"), "agotó")

    def test_full_destination_and_soldiers_in_flight(self):
        m = Mundo(n_soldados=4)
        m.ocupacion.reservar("T2", 3)
        self.assertRechazo(m, ("H-1", ["S-001"], "T2"), "lugares libres")
        m.vuelos.ordenar("H-1", ["S-001"], "T1", 0.0)
        self.assertFalse(m.traslados.ordenar(["S-001"], "T2", "pie", 0.0).ok)


if __name__ == "__main__":
    unittest.main()
