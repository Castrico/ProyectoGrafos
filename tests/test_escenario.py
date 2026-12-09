"""Whole games through the Escenario facade, exactly as the GUI uses it. No pygame needed."""

import dataclasses
import json
import os
import tempfile
import unittest

from simulacion.escenario import Escenario
from simulacion.motor import DERROTA, VICTORIA_ELIMINACION
from tests.utilidades import cargar_dict


def nuevo(datos=None):
    r = Escenario.desde_json(datos or cargar_dict("ejemplo_contrato.json"))
    assert r.ok, r.datos
    return r.datos


class TestFachada(unittest.TestCase):
    def test_orders_need_planning(self):
        e = nuevo()
        self.assertFalse(e.comprar_soldado("infanteria").ok)
        self.assertEqual(e.avanzar(1.0), [])
        self.assertFalse(e.vista().planificado)
        self.assertTrue(e.planificar().ok)
        self.assertEqual(e.seleccion.torres, ["T1", "T2"])
        self.assertTrue(any("Iteración 1" in b.mensaje for b in e.bitacora))

    def test_invalid_json_returns_errors(self):
        datos = cargar_dict("ejemplo_contrato.json")
        datos["parametros"]["K"] = 0
        r = Escenario.desde_json(datos)
        self.assertFalse(r.ok)
        self.assertEqual(r.datos[0].codigo, "K_NO_POSITIVO")

    def test_load_from_a_file_chosen_by_the_user(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "mi_mapa.json")
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(cargar_dict("ejemplo_contrato.json"), f)
            r = Escenario.desde_archivo(ruta)
        self.assertTrue(r.ok)
        self.assertFalse(Escenario.desde_archivo("").ok)

    def test_helicopter_defence_wins_by_elimination(self):
        e = nuevo()
        e.planificar()
        self.assertTrue(e.comprar_soldado("artillero").ok)
        self.assertTrue(e.comprar_soldado("artillero").ok)
        self.assertFalse(e.comprar_soldado("artillero").ok)  # 200 left
        r = e.ordenar_vuelo("H-1", ["S-001", "S-002"], "T1", recogida="B")
        self.assertTrue(r.ok, r.mensaje)
        self.assertEqual(e.indicadores()["presupuesto_reservado"], 150)
        # Halfway through the flight the soldiers are drawn between B and T1.
        e.avanzar(1.3)
        s1 = next(s for s in e.vista().soldados if s.id == "S-001")
        self.assertEqual(s1.estado, "en_vuelo")
        self.assertTrue(10 < s1.x < 35)
        e.ejecutar_hasta_el_final()
        final = e.resultado()
        self.assertEqual(final.tipo, VICTORIA_ELIMINACION)
        self.assertAlmostEqual(final.tiempo, 3.4)
        ind = e.indicadores()
        self.assertEqual(ind["presupuesto_disponible"], 1200 - 1000 - 150 + 350)
        self.assertEqual(ind["presupuesto_reservado"], 0)
        self.assertFalse(e.comprar_soldado("infanteria").ok)  # game over
        self.assertEqual(e.bitacora[-1].categoria, "fin")

    def test_without_defence_the_convoy_reaches_the_exit(self):
        e = nuevo()
        e.planificar()
        e.ejecutar_hasta_el_final()
        self.assertEqual(e.resultado().tipo, DERROTA)
        self.assertTrue(e.vista().terminado)

    def test_rejected_orders_are_logged_and_change_nothing(self):
        e = nuevo()
        e.planificar()
        e.comprar_soldado("infanteria")
        antes = e.vista()
        r = e.ordenar_traslado(["S-001"], "T2", "moto")  # only by moto via the bridge: fine
        self.assertTrue(r.ok)
        r = e.ordenar_traslado(["S-001"], "T1", "pie")
        self.assertFalse(r.ok)
        self.assertTrue(e.bitacora[-1].mensaje.startswith("Orden rechazada"))
        self.assertEqual(antes.presupuesto, e.vista().presupuesto)

    def test_route_preview_and_read_only_view(self):
        e = nuevo()
        e.planificar()
        r = e.consultar_ruta("B", "T2", "pie")
        self.assertEqual(r.datos.vertices, ["B", "H1", "T2"])  # 47 s vs 53 s through the bridge
        self.assertEqual(e.consultar_ruta("B", "H1", "moto").datos.vertices, ["B", "T1", "X1", "T2", "H1"])
        vista = e.vista()
        with self.assertRaises(dataclasses.FrozenInstanceError):
            vista.tiempo = 5
        self.assertEqual({a.id for a in vista.aristas_ge if a.en_mst}, {"e1", "e3", "e4", "e5"})
        self.assertEqual({c.id for c in vista.corredores if c.vigilado}, {"c2", "c4", "c5"})
        self.assertEqual([t.id for t in vista.torres], ["T1", "T2"])

    def test_planning_view_for_the_scores_panel(self):
        e = nuevo()
        self.assertIsNone(e.vista().planificacion)
        e.planificar()
        plan = e.vista().planificacion
        self.assertEqual(plan.torres, ("T1", "T2"))
        self.assertEqual((plan.aristas_mst, plan.peso_mst), (4, 75.0))
        primera = plan.iteraciones[0]
        self.assertEqual(primera.elegido, "T1")
        self.assertAlmostEqual(dict((p, s) for p, s, _, _ in primera.puntajes)["T1"], 28.8)
        self.assertIsNone(plan.iteraciones[-1].elegido)  # stopped by K
        self.assertEqual(dict(plan.vigila)["T1"], ("c2", "c4"))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            plan.torres = ()


if __name__ == "__main__":
    unittest.main()
