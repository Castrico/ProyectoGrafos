"""The scenario files of escenarios/ (task F1) load, plan and play as documented in
docs/ESCENARIOS.md. Whole games without pygame."""

import os
import unittest

from simulacion.escenario import Escenario
from simulacion.motor import DERROTA, VICTORIA_ELIMINACION

CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "escenarios")


def abrir(nombre):
    r = Escenario.desde_archivo(os.path.join(CARPETA, nombre))
    return r


def jugar(nombre, compras, ordenes):
    e = abrir(nombre).datos
    e.planificar()
    for tipo in compras:
        assert e.comprar_soldado(tipo).ok
    for orden in ordenes:
        r = orden(e)
        assert r.ok, r.mensaje
    e.ejecutar_hasta_el_final()
    return e


class TestEscenariosPrincipales(unittest.TestCase):
    def test_valle_de_los_puentes_planning(self):
        e = abrir("01_valle_de_los_puentes.json").datos
        e.planificar()
        self.assertEqual(e.seleccion.torres, ["P3", "P6", "P4", "P5"])
        self.assertEqual(len(e.arbol.aristas), 10)  # 11 positions, all connected

    def test_fortaleza_dividida_planning_skips_the_isolated_candidate(self):
        e = abrir("02_fortaleza_dividida.json").datos
        e.planificar()
        self.assertEqual(e.seleccion.torres, ["C2", "C4", "C3", "C1", "C5"])
        self.assertFalse(e.arbol.contiene("C6"))

    def test_without_defence_both_are_lost(self):
        for nombre in ("01_valle_de_los_puentes.json", "02_fortaleza_dividida.json"):
            e = jugar(nombre, [], [])
            self.assertEqual(e.resultado().tipo, DERROTA, nombre)

    def test_documented_strategies_win(self):
        e = jugar("01_valle_de_los_puentes.json",
                  ["artillero", "artillero", "francotirador", "francotirador"],
                  [lambda e: e.ordenar_vuelo("H-1", ["S-001", "S-002", "S-003"], "P4"),
                   lambda e: e.ordenar_traslado(["S-004"], "P3", "moto")])
        self.assertEqual(e.resultado().tipo, VICTORIA_ELIMINACION)
        e = jugar("02_fortaleza_dividida.json",
                  ["artillero", "artillero", "francotirador", "infanteria", "infanteria"],
                  [lambda e: e.ordenar_vuelo("H-A", ["S-001", "S-002", "S-003", "S-004"], "C3")])
        self.assertEqual(e.resultado().tipo, VICTORIA_ELIMINACION)
        self.assertTrue(any("sigue a C2" in b.mensaje for b in e.bitacora))  # the 4th goes to C2


class TestJsonDePrueba(unittest.TestCase):
    def test_valid_small_files(self):
        for nombre in ("ejemplo_minimo.json", "puente_fragil.json"):
            self.assertTrue(abrir(os.path.join("pruebas", nombre)).ok, nombre)

    def test_invalid_files_report_every_error(self):
        r = abrir(os.path.join("pruebas", "errores_varios.json"))
        self.assertFalse(r.ok)
        self.assertEqual(len(r.datos), 5)
        r = abrir(os.path.join("pruebas", "salida_inalcanzable.json"))
        self.assertFalse(r.ok)
        self.assertIn("No existe camino", r.datos[0].mensaje)
        r = abrir(os.path.join("pruebas", "sintaxis_invalida.json"))
        self.assertFalse(r.ok)
        self.assertIn("mal formado", r.datos[0].mensaje)

    def test_fragile_bridge_stops_a_rider_until_it_is_rebuilt(self):
        # The bridge e3 (strength 1) breaks when the first bike finishes it (t = 14). The two
        # soldiers left at the base are the workers (decision 6): rebuilt at 14 + 30 = 44.
        # A second rider reaches T1 at 18, finds it broken and waits there until 44.
        e = abrir(os.path.join("pruebas", "puente_fragil.json")).datos
        e.planificar()
        for _ in range(4):
            e.comprar_soldado("infanteria")
        self.assertTrue(e.ordenar_traslado(["S-001"], "T2", "moto").ok)  # crosses e3 at 8..14
        e.avanzar(10.0)
        self.assertTrue(e.ordenar_traslado(["S-002"], "T2", "moto").ok)  # will find it broken
        e.avanzar(10.0)
        self.assertEqual(e.soldados["S-002"].estado, "detenido")
        self.assertTrue(any("colapsó" in b.mensaje for b in e.bitacora))
        self.assertEqual(e.personal.ocupados, {"S-003", "S-004"})
        e.avanzar(24.5)                                   # t = 44.5
        self.assertEqual(e.soldados["S-002"].estado, "en_camino")
        e.avanzar(13.0)                                   # 44 + 6 + 7 = 57
        self.assertEqual(e.soldados["S-002"].posicion, "T2")
        # Its own crossing (finished at 50) broke the rebuilt bridge again: new reconstruction.
        self.assertEqual(sum("colapsó" in b.mensaje for b in e.bitacora), 2)
        self.assertEqual(e.personal.ocupados, {"S-003", "S-004"})


if __name__ == "__main__":
    unittest.main()
