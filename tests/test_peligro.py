"""Tests for D(q), P(e) and w(e) (task C2). Values checked by hand in docs/MANUAL_TECNICO_SAMUEL.md."""

import unittest

from algoritmos.peligro import DefensaActiva, alcance_efectivo, calcular_pesos, peligro_corredor, tasa_dano
from tests.utilidades import cargar_dict, construir


def defensa(tipo, x, y, z=0, beta=0.05, id_s="S-001"):
    return DefensaActiva(id_s, tipo, x, y, alcance_efectivo(tipo, z, beta))


class TestPeligro(unittest.TestCase):
    def setUp(self):
        self.ge, self.gm = construir(cargar_dict("ejemplo_contrato.json"))

    def test_effective_range(self):
        self.assertAlmostEqual(alcance_efectivo("infanteria", 5, 0.05), 6.25)
        self.assertAlmostEqual(alcance_efectivo("francotirador", 0, 0.05), 20)
        self.assertAlmostEqual(alcance_efectivo("artillero", 5, 0.0), 15)

    def test_damage_rate_sums_soldiers_in_range(self):
        defensas = [defensa("infanteria", 35, 20, 5), defensa("francotirador", 35, 20, 5, id_s="S-002")]
        self.assertEqual(tasa_dano((35, 25), defensas), 10 * 1 + 50 * 0.5)  # both reach
        self.assertEqual(tasa_dano((25, 25), defensas), 25)                 # only the sniper
        self.assertEqual(tasa_dano((90, 90), defensas), 0)

    def test_corridor_danger_infantry_on_c2(self):
        # Only the midpoint (35, 25) is within 6.25 of T1: D = [0, 10, 0], t = 5.
        p, tasas = peligro_corredor(self.gm, self.gm.arista("c2"), [defensa("infanteria", 35, 20, 5)])
        self.assertEqual(tasas, [0, 10, 0])
        self.assertAlmostEqual(p, 10 / 3 * 5)

    def test_artillery_counts_once_and_weight(self):
        # Artillery at T2 (50, 40), range 15: reaches start and middle of c5, not the end.
        art = [defensa("artillero", 50, 40, 0)]
        p, tasas = peligro_corredor(self.gm, self.gm.arista("c5"), art)
        self.assertEqual(tasas, [20, 20, 0])
        self.assertAlmostEqual(p, 80)
        pesos = calcular_pesos(self.gm, art, alfa=0.5)
        w, t, p = pesos["c5"]
        self.assertAlmostEqual(t, 6)
        self.assertAlmostEqual(w, 6 + 0.5 * 80)
        self.assertEqual(pesos["c1"], (5.0, 5.0, 0.0))

    def test_alpha_zero_means_pure_time(self):
        pesos = calcular_pesos(self.gm, [defensa("artillero", 50, 40)], alfa=0)
        self.assertEqual(pesos["c5"][0], 6.0)


if __name__ == "__main__":
    unittest.main()
