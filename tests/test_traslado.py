"""Tests for ground transport, tower reservations and bridge reactions (task D3). No pygame."""

import unittest

from dominio.maquina import crear_maquinas
from dominio.soldado import DETENIDO, EN_CAMINO, EN_POSICION, Soldado
from simulacion.motor import MotorSimulacion
from simulacion.ocupacion import OcupacionTorre
from simulacion.puentes import PersonalEnBase, PersonalIlimitado
from simulacion.traslado import VIAJE_DETENIDO, VIAJE_TERMINADO, GestorTraslados
from tests.utilidades import cargar_dict, construir


def arista(datos, id_arista):
    return next(a for a in datos["grafo_elevado"]["aristas"] if a["id"] == id_arista)


class Mundo:
    """Contract example with a very slow convoy so the game lasts the whole test.

    Ground edges: e1 B-T1 (pie 20, moto 8), e2 B-H1 (pie 25), e3 T1-X1 bridge (pie 15, moto 6,
    strength 3, 2 workers, 30 s), e4 X1-T2 (pie 18, moto 7), e5 H1-T2 (pie 22, moto 9).
    """

    def __init__(self, n_soldados=4, personal="base", ajustar=None):
        datos = cargar_dict("ejemplo_contrato.json")
        for c in datos["grafo_laberinto"]["corredores"]:
            c["velocidad"] = c["velocidad"] / 100
        if ajustar:
            ajustar(datos)
        self.ge, gm = construir(datos)
        self.soldados = {
            f"S-00{i}": Soldado(f"S-00{i}", "infanteria", "B") for i in range(1, n_soldados + 1)
        }
        self.personal = (PersonalEnBase(self.soldados, "B") if personal == "base"
                         else PersonalIlimitado())
        self.motor = MotorSimulacion(self.ge, gm, crear_maquinas(datos["convoy"]), ["T1", "T2"],
                                     datos["parametros"], personal=self.personal)
        self.ocupacion = OcupacionTorre(["T1", "T2"])
        self.traslados = GestorTraslados(self.ge, self.motor, self.soldados, self.ocupacion,
                                         self.personal)

    def hasta(self, t):
        eventos = []
        while self.motor.tiempo < t - 1e-9:
            eventos += self.motor.avanzar(self.motor.paso)
            eventos += self.traslados.tomar_pendientes()
        return eventos

    def derrumbar_e3(self, t):
        """Three motorbike crossings reported by another rider collapse the bridge."""
        for _ in range(3):
            self.motor.puentes.registrar_cruce_moto("e3", t)


class TestOrdenes(unittest.TestCase):
    def test_walking_trip_arrives_and_occupies_the_tower(self):
        m = Mundo()
        r = m.traslados.ordenar(["S-001"], "T1", "pie", 0.0)
        self.assertTrue(r.ok, r.mensaje)
        self.assertEqual(m.soldados["S-001"].estado, EN_CAMINO)
        self.assertEqual(m.ocupacion.reservas("T1"), 1)
        m.hasta(19.9)
        self.assertNotIn("S-001", m.motor.defensores)  # in transit: never attacks
        eventos = m.hasta(20.0)
        self.assertEqual(m.soldados["S-001"].posicion, "T1")
        self.assertEqual(m.soldados["S-001"].estado, EN_POSICION)
        self.assertEqual(m.ocupacion.ocupantes("T1"), ["S-001"])
        self.assertEqual(m.ocupacion.reservas("T1"), 0)
        self.assertIn("S-001", m.motor.defensores)
        self.assertTrue(any("ocupa(n) la torre" in e.mensaje for e in eventos))

    def test_moto_with_two_soldiers_wears_the_bridge(self):
        m = Mundo()
        r = m.traslados.ordenar(["S-001", "S-002"], "T2", "moto", 0.0)
        self.assertTrue(r.ok, r.mensaje)
        self.assertEqual(r.datos["ruta"].vertices, ["B", "T1", "X1", "T2"])
        m.hasta(14.0)  # 8 + 6: the bike finished the bridge
        self.assertEqual(arista_ge(m, "e3").props["resistencia_actual"], 2)  # one bike, one point
        m.hasta(21.0)
        self.assertEqual(m.ocupacion.ocupantes("T2"), ["S-001", "S-002"])
        # The soldiers only passed through T1: they never occupied it.
        self.assertEqual(m.ocupacion.ocupantes("T1"), [])

    def test_three_soldiers_on_a_moto_are_rejected(self):
        m = Mundo()
        r = m.traslados.ordenar(["S-001", "S-002", "S-003"], "T1", "moto", 0.0)
        self.assertFalse(r.ok)
        self.assertIn("máximo 2", r.mensaje)
        self.assertEqual(m.traslados.viajes, {})
        self.assertEqual(m.ocupacion.reservas("T1"), 0)

    def test_two_soldiers_on_foot_are_rejected(self):
        r = Mundo().traslados.ordenar(["S-001", "S-002"], "T1", "pie", 0.0)
        self.assertFalse(r.ok)
        self.assertIn("máximo 1", r.mensaje)

    def test_full_tower_counting_reservations(self):
        m = Mundo()
        self.assertTrue(m.traslados.ordenar(["S-001", "S-002"], "T1", "moto", 0.0).ok)
        self.assertTrue(m.traslados.ordenar(["S-003"], "T1", "pie", 0.0).ok)
        r = m.traslados.ordenar(["S-004"], "T1", "pie", 0.0)  # 0 present, 3 reserved
        self.assertFalse(r.ok)
        self.assertIn("capacidad", r.mensaje)
        self.assertEqual(m.soldados["S-004"].estado, EN_POSICION)  # nothing changed
        self.assertEqual(len(m.traslados.viajes), 2)
        m.hasta(20.0)
        self.assertEqual(m.ocupacion.ocupantes("T1"), ["S-001", "S-002", "S-003"])

    def test_soldier_in_transit_cannot_be_ordered(self):
        m = Mundo()
        m.traslados.ordenar(["S-001"], "T1", "pie", 0.0)
        r = m.traslados.ordenar(["S-001"], "T2", "pie", 1.0)
        self.assertFalse(r.ok)
        self.assertIn("tránsito", r.mensaje)

    def test_other_rejections(self):
        m = Mundo()
        m.soldados["S-002"].posicion = "H1"
        m.ge.set_habilitada("e3", False)
        casos = [
            ((["S-001"], "B", "pie"), "ya están"),
            ((["S-001"], "ZZ", "pie"), "no existe"),
            ((["S-009"], "T1", "pie"), "no existe"),
            ((["S-001"], "T1", "avion"), "Medio inválido"),
            ((["S-001", "S-002"], "T1", "moto"), "misma posición"),
            ((["S-001"], "X1", "moto"), "No hay ruta"),  # e3 off and e2 has no tiempo_moto
            (([], "T1", "pie"), "al menos"),
        ]
        for args, texto in casos:
            r = m.traslados.ordenar(*args, 0.0)
            self.assertFalse(r.ok, args)
            self.assertIn(texto, r.mensaje, args)
        self.assertEqual(m.traslados.viajes, {})

    def test_worker_soldier_cannot_move(self):
        m = Mundo()
        m.personal.ocupados.add("S-001")
        r = m.traslados.ordenar(["S-001"], "T1", "pie", 0.0)
        self.assertFalse(r.ok)
        self.assertIn("reconstruyendo", r.mensaje)

    def test_leaving_a_tower_frees_the_place_and_stops_attacking(self):
        m = Mundo()
        m.traslados.ordenar(["S-001"], "T1", "moto", 0.0)
        m.hasta(8.0)
        self.assertIn("S-001", m.motor.defensores)
        self.assertTrue(m.traslados.ordenar(["S-001"], "B", "moto", m.motor.tiempo).ok)
        self.assertNotIn("S-001", m.motor.defensores)
        self.assertEqual(m.ocupacion.capacidad_libre("T1"), 3)


class TestPuentes(unittest.TestCase):
    def test_bridge_collapses_before_reaching_it_recomputes(self):
        def alternativa(datos):
            arista(datos, "e2")["tiempo_moto"] = 20  # B-H1-T2 by moto = 29 > 21

        m = Mundo(ajustar=alternativa)
        r = m.traslados.ordenar(["S-001"], "T2", "moto", 0.0)
        self.assertEqual(r.datos["ruta"].vertices, ["B", "T1", "X1", "T2"])
        m.hasta(1.0)
        m.derrumbar_e3(1.0)
        self.assertFalse(arista_ge(m, "e3").habilitada)
        eventos = m.hasta(8.0)  # reaches T1 and recomputes there
        self.assertTrue(any("recalcula" in e.mensaje for e in eventos))
        viaje = m.traslados.viajes[r.datos["viaje"]]
        self.assertEqual(viaje.ruta.vertices, ["T1", "B", "H1", "T2"])
        m.hasta(8.0 + 37.0)
        self.assertEqual(viaje.estado, VIAJE_TERMINADO)
        self.assertEqual(m.soldados["S-001"].posicion, "T2")

    def test_no_alternative_stops_the_trip(self):
        m = Mundo()  # by moto the only way to T2 uses the bridge
        r = m.traslados.ordenar(["S-001"], "T2", "moto", 0.0)
        m.hasta(1.0)
        m.derrumbar_e3(1.0)
        eventos = m.hasta(30.0)
        viaje = m.traslados.viajes[r.datos["viaje"]]
        self.assertEqual(viaje.estado, VIAJE_DETENIDO)
        self.assertEqual(m.soldados["S-001"].estado, DETENIDO)
        self.assertEqual(m.soldados["S-001"].posicion, "T1")
        self.assertTrue(any("detenido" in e.mensaje for e in eventos))
        # Reservation kept: the soldier is still heading to T2.
        self.assertEqual(m.ocupacion.reservas("T2"), 1)
        # A detained soldier cannot receive another order (it is still in transit).
        self.assertFalse(m.traslados.ordenar(["S-001"], "B", "moto", 30.0).ok)

    def test_reconstruction_resumes_the_trip(self):
        m = Mundo(personal="ilimitado")  # workers start rebuilding at once: ready at 1 + 30
        r = m.traslados.ordenar(["S-001"], "T2", "moto", 0.0)
        m.hasta(1.0)
        m.derrumbar_e3(1.0)
        m.hasta(10.0)
        viaje = m.traslados.viajes[r.datos["viaje"]]
        self.assertEqual(viaje.estado, VIAJE_DETENIDO)
        eventos = m.hasta(31.0)
        self.assertTrue(any("reanuda" in e.mensaje for e in eventos))
        self.assertEqual(m.soldados["S-001"].estado, EN_CAMINO)
        m.hasta(31.0 + 6 + 7)
        self.assertEqual(viaje.estado, VIAJE_TERMINADO)
        self.assertEqual(m.ocupacion.ocupantes("T2"), ["S-001"])


def arista_ge(m, id_arista):
    return m.ge.arista(id_arista)


if __name__ == "__main__":
    unittest.main()
