"""Tests for the GUI's pure helpers (task E1). They import nothing from pygame."""

import sys
import unittest

from gui.coordenadas import Transformacion, mas_cercano, partir_texto


class TestTransformacion(unittest.TestCase):
    def test_uniform_scale_and_centering(self):
        tr = Transformacion([(0, 0), (100, 50)], (0, 0, 520, 520), margen=10)
        self.assertAlmostEqual(tr.escala, 5.0)            # limited by the width: 500 / 100
        self.assertEqual(tr.a_pantalla(0, 0), (10, 135))  # vertically centred: (500 - 250) / 2
        self.assertEqual(tr.a_pantalla(100, 50), (510, 385))
        self.assertEqual(tr.longitud(3), 15)

    def test_round_trip(self):
        tr = Transformacion([(3, 7), (40, 90)], (100, 50, 800, 600))
        x, y = tr.a_mundo(*tr.a_pantalla(20, 30))
        self.assertAlmostEqual(x, 20, delta=1 / tr.escala)
        self.assertAlmostEqual(y, 30, delta=1 / tr.escala)

    def test_degenerate_inputs(self):
        tr = Transformacion([(5, 5)], (0, 0, 100, 100))
        self.assertEqual(tr.escala, 1.0)
        self.assertEqual(Transformacion([], (0, 0, 100, 100)).escala, 1.0)


class TestAyudas(unittest.TestCase):
    def test_nearest_point_with_tie_by_id(self):
        puntos = [("B", 10, 10), ("A", 10, 10), ("C", 50, 50)]
        self.assertEqual(mas_cercano(puntos, 11, 11, 5), "A")
        self.assertIsNone(mas_cercano(puntos, 30, 30, 5))

    def test_wrap_text(self):
        self.assertEqual(partir_texto("uno dos tres", 7), ["uno dos", "tres"])
        self.assertEqual(partir_texto("abcdefghij", 4), ["abcd", "efgh", "ij"])
        self.assertEqual(partir_texto("", 10), [""])

    def test_no_pygame_needed(self):
        self.assertNotIn("pygame", sys.modules.get("gui.coordenadas").__dict__)


if __name__ == "__main__":
    unittest.main()
