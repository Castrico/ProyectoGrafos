"""Tests for tower combat (task C3)."""

import unittest

from dominio.maquina import crear_maquinas
from simulacion.combate import Defensor, primer_tick_despues, resolver_combate
from simulacion.convoy import Convoy
from simulacion.recursos import Presupuesto

POS = (0.0, 0.0)  # convoy position used in these tests


def defensor(id_s, tipo, alcance=100.0, proximo=0.0, x=0.0, y=0.0):
    return Defensor(id_s, tipo, "T1", x, y, alcance, proximo)


class TestCombate(unittest.TestCase):
    def setUp(self):
        self.convoy = Convoy(crear_maquinas({"tanques": 1, "camiones": 1, "robots": 2}), "M1")
        self.presupuesto = Presupuesto(0)
        self.m = {m.id: m for m in self.convoy.maquinas}

    def test_infantry_hits_lowest_hp_then_lowest_id(self):
        d = defensor("S-001", "infanteria")
        resolver_combate([d], self.convoy, POS, self.presupuesto, 0.0)
        self.assertEqual(self.m["RB-001"].resistencia, 40)  # RB-001 and RB-002 tie at 50
        self.assertEqual(self.m["RB-002"].resistencia, 50)
        resolver_combate([d], self.convoy, POS, self.presupuesto, 1.0)
        self.assertEqual(self.m["RB-001"].resistencia, 30)  # still the lowest

    def test_frequency_controls_next_attack(self):
        d = defensor("S-001", "francotirador")
        resolver_combate([d], self.convoy, POS, self.presupuesto, 0.0)
        self.assertEqual(d.proximo_ataque, 2.0)  # 0.5 attacks per second
        resolver_combate([d], self.convoy, POS, self.presupuesto, 1.0)  # not ready
        self.assertEqual(self.m["RB-001"].resistencia, 0)
        self.assertEqual(self.m["RB-002"].resistencia, 50)

    def test_artillery_hits_everyone_and_rewards_once(self):
        d = defensor("S-001", "artillero")
        eventos = resolver_combate([d], self.convoy, POS, self.presupuesto, 0.0)
        self.assertEqual([m.resistencia for m in self.convoy.maquinas], [0, 0, 0, 100])  # sorted by id: CA, RB, RB, TQ
        self.assertEqual(self.presupuesto.disponible, 100 + 50 + 50)
        self.assertEqual(sum(1 for e in eventos if "destruida" in e.mensaje), 3)
        resolver_combate([d], self.convoy, POS, self.presupuesto, 5.0)
        self.assertEqual(self.presupuesto.disponible, 200 + 150)
        # Nothing alive: further updates do nothing and pay nothing.
        d.proximo_ataque = 0
        self.assertEqual(resolver_combate([d], self.convoy, POS, self.presupuesto, 10.0), [])
        self.assertEqual(self.presupuesto.disponible, 350)

    def test_out_of_range_keeps_soldier_ready(self):
        d = defensor("S-001", "infanteria", alcance=5.0, x=10.0)
        self.assertEqual(resolver_combate([d], self.convoy, POS, self.presupuesto, 0.0), [])
        self.assertEqual(d.proximo_ataque, 0.0)
        resolver_combate([d], self.convoy, (6.0, 0.0), self.presupuesto, 0.3)
        self.assertEqual(self.m["RB-001"].resistencia, 40)

    def test_soldiers_act_in_id_order_and_see_updated_hp(self):
        a = defensor("S-002", "francotirador")
        b = defensor("S-001", "francotirador")
        resolver_combate([a, b], self.convoy, POS, self.presupuesto, 0.0)
        # S-001 kills RB-001 first, so S-002 targets RB-002.
        self.assertFalse(self.m["RB-001"].viva)
        self.assertFalse(self.m["RB-002"].viva)

    def test_first_attack_on_next_update_after_arrival(self):
        self.assertAlmostEqual(primer_tick_despues(0.25, 0.1), 0.3)
        self.assertAlmostEqual(primer_tick_despues(0.3, 0.1), 0.4)
        self.assertAlmostEqual(primer_tick_despues(0.0, 0.1), 0.1)


if __name__ == "__main__":
    unittest.main()
