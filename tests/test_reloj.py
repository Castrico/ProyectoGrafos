"""Tests for the logical clock and the timed event queue (task A4)."""

import unittest

from simulacion.reloj import PRIORIDAD_INFRAESTRUCTURA, ColaEventos, RelojLogico


class TestReloj(unittest.TestCase):
    def test_clock_never_goes_back(self):
        reloj = RelojLogico()
        reloj.avanzar_a(1.5)
        self.assertEqual(reloj.tiempo, 1.5)
        with self.assertRaises(ValueError):
            reloj.avanzar_a(1.0)

    def test_events_by_time_priority_and_insertion(self):
        cola = ColaEventos()
        orden = []
        cola.programar(2.0, lambda t: orden.append("b"))
        cola.programar(1.0, lambda t: orden.append("a2"))
        cola.programar(1.0, lambda t: orden.append("a1"), prioridad=PRIORIDAD_INFRAESTRUCTURA)
        cola.programar(1.0, lambda t: orden.append("a3"))
        for e in cola.extraer_hasta(1.0):
            e.accion(e.tiempo)
        self.assertEqual(orden, ["a1", "a2", "a3"])
        self.assertEqual(cola.proximo_tiempo(), 2.0)

    def test_cancelled_and_chained_events(self):
        cola = ColaEventos()
        orden = []
        cancelado = cola.programar(0.5, lambda t: orden.append("x"))
        cancelado.cancelado = True
        cola.programar(1.0, lambda t: cola.programar(1.0, lambda t2: orden.append("encadenado")))
        for e in cola.extraer_hasta(1.0):
            e.accion(e.tiempo)
        self.assertEqual(orden, ["encadenado"])
        self.assertIsNone(cola.proximo_tiempo())


if __name__ == "__main__":
    unittest.main()
