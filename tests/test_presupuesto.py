"""Tests for simulacion.recursos.Presupuesto (task D2). No pygame needed."""

import unittest

from simulacion.recursos import CONFIRMADA, LIBERADA, Presupuesto


class TestReservas(unittest.TestCase):
    def setUp(self):
        self.p = Presupuesto(1000)

    def test_reserve_moves_money_from_available_to_reserved(self):
        r = self.p.reservar(300)
        self.assertTrue(r.ok)
        self.assertEqual((self.p.disponible, self.p.reservado), (700, 300))

    def test_reserve_more_than_available_is_rejected_without_changes(self):
        self.p.reservar(800)
        r = self.p.reservar(300)  # only 200 available, 800 already reserved
        self.assertFalse(r.ok)
        self.assertEqual((self.p.disponible, self.p.reservado), (200, 800))

    def test_released_reservation_returns_money(self):
        reserva = self.p.reservar(400).datos
        r = self.p.liberar(reserva)
        self.assertTrue(r.ok)
        self.assertEqual(reserva.estado, LIBERADA)
        self.assertEqual((self.p.disponible, self.p.reservado), (1000, 0))

    def test_confirmed_reservation_is_spent(self):
        reserva = self.p.reservar(400).datos
        r = self.p.confirmar(reserva)
        self.assertTrue(r.ok)
        self.assertEqual(reserva.estado, CONFIRMADA)
        self.assertEqual((self.p.disponible, self.p.reservado), (600, 0))

    def test_reservation_cannot_be_used_twice(self):
        reserva = self.p.reservar(400).datos
        self.p.confirmar(reserva)
        for operacion in (self.p.confirmar, self.p.liberar):
            r = operacion(reserva)
            self.assertFalse(r.ok)
            self.assertEqual((self.p.disponible, self.p.reservado), (600, 0))

    def test_release_then_confirm_is_rejected(self):
        reserva = self.p.reservar(400).datos
        self.p.liberar(reserva)
        self.assertFalse(self.p.confirmar(reserva).ok)
        self.assertEqual((self.p.disponible, self.p.reservado), (1000, 0))

    def test_reservation_from_another_budget_is_rejected(self):
        otro = Presupuesto(1000)
        ajena = otro.reservar(100).datos
        r = self.p.liberar(ajena)
        self.assertFalse(r.ok)
        self.assertEqual((self.p.disponible, self.p.reservado), (1000, 0))
        self.assertEqual((otro.disponible, otro.reservado), (900, 100))

    def test_zero_reservation_is_valid_and_changes_nothing(self):
        # Helicopters may cost 0 (contract I-9).
        r = self.p.reservar(0)
        self.assertTrue(r.ok)
        self.assertEqual(r.datos.monto, 0)
        self.assertEqual((self.p.disponible, self.p.reservado), (1000, 0))
        self.assertTrue(self.p.confirmar(r.datos).ok)
        self.assertEqual((self.p.disponible, self.p.reservado), (1000, 0))
        otra = self.p.reservar(0).datos
        self.assertTrue(self.p.liberar(otra).ok)
        self.assertEqual((self.p.disponible, self.p.reservado), (1000, 0))

    def test_zero_reservation_allowed_with_empty_budget(self):
        p = Presupuesto(0)
        self.assertTrue(p.reservar(0).ok)

    def test_invalid_amounts_are_rejected(self):
        for monto in (-1, 1.5, True, "100", None):
            with self.subTest(monto=monto):
                self.assertFalse(self.p.reservar(monto).ok)
                self.assertEqual((self.p.disponible, self.p.reservado), (1000, 0))

    def test_invalid_reservation_object_is_rejected(self):
        self.assertFalse(self.p.confirmar("no es reserva").ok)


class TestRecompensas(unittest.TestCase):
    def setUp(self):
        self.p = Presupuesto(100)

    def test_reward_is_added_once(self):
        self.assertTrue(self.p.acreditar(150, "TQ-001").ok)
        self.assertEqual(self.p.disponible, 250)
        self.assertTrue(self.p.fue_acreditada("TQ-001"))

    def test_duplicate_reward_is_rejected(self):
        self.p.acreditar(150, "TQ-001")
        r = self.p.acreditar(150, "TQ-001")
        self.assertFalse(r.ok)
        self.assertEqual(self.p.disponible, 250)

    def test_different_machines_both_pay(self):
        self.p.acreditar(150, "TQ-001")
        self.p.acreditar(50, "RB-001")
        self.assertEqual(self.p.disponible, 300)

    def test_invalid_reward_is_rejected_and_machine_not_marked(self):
        for monto in (0, -50, 1.5, True):
            with self.subTest(monto=monto):
                self.assertFalse(self.p.acreditar(monto, "CA-001").ok)
        self.assertEqual(self.p.disponible, 100)
        self.assertFalse(self.p.fue_acreditada("CA-001"))
        self.assertTrue(self.p.acreditar(100, "CA-001").ok)

    def test_invalid_machine_id_is_rejected(self):
        for id_maquina in ("", None, 7):
            with self.subTest(id_maquina=id_maquina):
                self.assertFalse(self.p.acreditar(50, id_maquina).ok)
        self.assertEqual(self.p.disponible, 100)


class TestConstruccion(unittest.TestCase):
    def test_invalid_initial_budget_raises(self):
        for inicial in (-1, 1.5, True, None):
            with self.subTest(inicial=inicial):
                with self.assertRaises(ValueError):
                    Presupuesto(inicial)

    def test_zero_initial_budget_is_valid(self):
        self.assertEqual(Presupuesto(0).saldos(), {"disponible": 0, "reservado": 0})


if __name__ == "__main__":
    unittest.main()
