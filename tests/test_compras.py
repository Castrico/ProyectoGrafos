"""Tests for soldier purchase and generated IDs (task D2). No pygame needed."""

import unittest

from dominio.identificadores import GeneradorIds, MAX_NUMERO_ID, formatear_id
from simulacion.compras import comprar_soldado
from simulacion.recursos import Presupuesto


class BaseCompra(unittest.TestCase):
    def nuevo_estado(self, saldo):
        self.presupuesto = Presupuesto(saldo)
        self.soldados = {}
        self.generador = GeneradorIds("S")

    def comprar(self, tipo):
        return comprar_soldado(self.presupuesto, self.soldados, "B", tipo, self.generador)


class TestCompraSoldado(BaseCompra):
    def test_purchase_with_exact_balance(self):
        self.nuevo_estado(500)
        r = self.comprar("artillero")
        self.assertTrue(r.ok)
        self.assertEqual(r.datos["disponible"], 0)
        self.assertEqual(self.presupuesto.saldos(), {"disponible": 0, "reservado": 0})
        soldado = r.datos["soldado"]
        self.assertEqual((soldado.id, soldado.tipo, soldado.posicion), ("S-001", "artillero", "B"))
        self.assertIs(self.soldados["S-001"], soldado)

    def test_costs_of_each_type(self):
        self.nuevo_estado(900)
        self.comprar("infanteria")
        self.assertEqual(self.presupuesto.disponible, 800)
        self.comprar("francotirador")
        self.assertEqual(self.presupuesto.disponible, 500)
        self.comprar("artillero")
        self.assertEqual(self.presupuesto.disponible, 0)

    def test_purchase_without_balance_changes_nothing(self):
        self.nuevo_estado(299)
        r = self.comprar("francotirador")
        self.assertFalse(r.ok)
        self.assertEqual(self.presupuesto.saldos(), {"disponible": 299, "reservado": 0})
        self.assertEqual(self.soldados, {})
        self.assertEqual(self.generador.ver_siguiente(), "S-001")

    def test_invalid_type_changes_nothing(self):
        self.nuevo_estado(1000)
        for tipo in ("tanque", "Infanteria", "", None, 3):
            with self.subTest(tipo=tipo):
                r = self.comprar(tipo)
                self.assertFalse(r.ok)
                self.assertEqual(self.presupuesto.disponible, 1000)
                self.assertEqual(self.soldados, {})
                self.assertEqual(self.generador.ver_siguiente(), "S-001")

    def test_failed_purchase_does_not_consume_an_id(self):
        self.nuevo_estado(150)
        self.assertTrue(self.comprar("infanteria").ok)      # S-001, 50 left
        self.assertFalse(self.comprar("infanteria").ok)     # rejected
        self.presupuesto.acreditar(50, "RB-001")             # 100 available again
        r = self.comprar("infanteria")
        self.assertEqual(r.datos["soldado"].id, "S-002")

    def test_reserved_money_cannot_be_used_for_purchases(self):
        self.nuevo_estado(500)
        self.presupuesto.reservar(450)                       # e.g. a pending flight
        self.assertFalse(self.comprar("infanteria").ok)
        self.assertEqual(self.presupuesto.saldos(), {"disponible": 50, "reservado": 450})

    def test_exhausted_ids_reject_purchase_without_charging(self):
        self.nuevo_estado(1000)
        self.generador._siguiente = MAX_NUMERO_ID + 1        # simulate 999 soldiers bought
        r = self.comprar("infanteria")
        self.assertFalse(r.ok)
        self.assertEqual(self.presupuesto.disponible, 1000)


class TestIdentificadores(unittest.TestCase):
    def test_zero_padded_format(self):
        self.assertEqual(formatear_id("S", 1), "S-001")
        self.assertEqual(formatear_id("TQ", 12), "TQ-012")
        self.assertEqual(formatear_id("RB", 999), "RB-999")

    def test_string_order_matches_numeric_order(self):
        ids = [formatear_id("S", n) for n in (10, 2, 100, 1)]
        self.assertEqual(sorted(ids), ["S-001", "S-002", "S-010", "S-100"])

    def test_out_of_range_numbers_raise(self):
        for numero in (0, -1, MAX_NUMERO_ID + 1):
            with self.subTest(numero=numero):
                with self.assertRaises(ValueError):
                    formatear_id("S", numero)
        with self.assertRaises(TypeError):
            formatear_id("S", True)

    def test_generator_is_consecutive_and_peek_does_not_consume(self):
        g = GeneradorIds("CA")
        self.assertEqual(g.ver_siguiente(), "CA-001")
        self.assertEqual(g.tomar(), "CA-001")
        self.assertEqual(g.tomar(), "CA-002")


if __name__ == "__main__":
    unittest.main()
