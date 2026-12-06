"""Whole games without GUI: clock, convoy, combat, bridges and end conditions (A4, C1-C5)."""

import copy
import unittest

from dominio.maquina import crear_maquinas
from grafos.grafo_elevado import GrafoElevado
from grafos.grafo_laberinto import GrafoLaberinto
from simulacion.motor import DERROTA, VICTORIA_ELIMINACION, VICTORIA_RESISTENCIA, MotorSimulacion
from simulacion.recursos import Presupuesto
from tests.utilidades import cargar_dict, construir


def motor_ejemplo(datos=None, presupuesto=None):
    datos = datos or cargar_dict("ejemplo_contrato.json")
    ge, gm = construir(datos)
    return MotorSimulacion(
        ge, gm, crear_maquinas(datos["convoy"]), ["T1", "T2"], datos["parametros"], presupuesto
    )


class TestPartidas(unittest.TestCase):
    def test_without_defence_the_convoy_wins(self):
        motor = motor_ejemplo()
        eventos = motor.ejecutar_hasta_el_final()
        self.assertEqual(motor.resultado.tipo, DERROTA)
        self.assertAlmostEqual(motor.resultado.tiempo, 15.0)
        self.assertEqual(eventos[-1].categoria, "fin")
        # After the end nothing changes any more.
        self.assertEqual(motor.avanzar(5.0), [])
        self.assertAlmostEqual(motor.tiempo, 15.0)

    def test_three_artillery_destroy_the_convoy(self):
        presupuesto = Presupuesto(1200)
        motor = motor_ejemplo(presupuesto=presupuesto)
        for i in (1, 2, 3):
            self.assertTrue(motor.colocar_defensor(f"S-00{i}", "artillero", "T1").ok)
        self.assertFalse(motor.colocar_defensor("S-004", "infanteria", "T1").ok)  # tower full
        motor.ejecutar_hasta_el_final()
        self.assertEqual(motor.resultado.tipo, VICTORIA_ELIMINACION)
        self.assertEqual(motor.resultado.destruidas, 4)
        self.assertEqual(presupuesto.disponible, 1200 + 350)  # each reward once
        # Range 18.75 around T1 (35, 20) is first reached on c1 at x ~ 16.93 -> t ~ 3.39 s.
        self.assertAlmostEqual(motor.resultado.tiempo, 3.4)

    def test_resistance_victory_at_300_seconds(self):
        datos = cargar_dict("ejemplo_contrato.json")
        for c in datos["grafo_laberinto"]["corredores"]:
            c["velocidad"] = c["velocidad"] / 100  # every route now takes 1500 s
        motor = motor_ejemplo(datos)
        motor.ejecutar_hasta_el_final()
        self.assertEqual(motor.resultado.tipo, VICTORIA_RESISTENCIA)
        self.assertAlmostEqual(motor.resultado.tiempo, 300.0)

    def test_avanzar_uses_fixed_logical_steps(self):
        motor = motor_ejemplo()
        motor.avanzar(0.25)  # two steps of 0.1, 0.05 s stays accumulated
        self.assertAlmostEqual(motor.tiempo, 0.2)
        motor.avanzar(0.05)
        self.assertAlmostEqual(motor.tiempo, 0.3)

    def test_convoy_reacts_to_new_defences(self):
        motor = motor_ejemplo()
        motor.avanzar(2.0)
        self.assertEqual(motor.convoy.corredor, "c1")
        # An artillery soldier reaches T2 while the convoy is still on c1.
        motor.colocar_defensor("S-001", "artillero", "T2")
        motor.avanzar(3.0)  # convoy reaches M2 at t = 5 and decides again
        self.assertEqual(motor.convoy.corredor, "c2")
        self.assertEqual(motor.convoy.ruta_planeada.vertices, ["M2", "M3", "M4"])

    def test_attack_resolved_before_exit_check(self):
        # One robot (50 HP) reaches the exit at t = 10 exactly. A sniper (range 20) at
        # (100, 5) can only reach the exit point (100, 25) and fires at t = 10:
        # the attack goes first, so the result is victory, not defeat.
        ge = GrafoElevado()
        ge.agregar_vertice("B", 1, 1, tipo="base")
        ge.agregar_vertice("T", 100, 5, tipo="candidato", radio_vigilancia=10, altura_z=0)
        ge.agregar_arista("e", "B", "T", tiempo_pie=1)
        gm = GrafoLaberinto("A", "Z")
        gm.agregar_vertice("A", 0, 25)
        gm.agregar_vertice("Z", 100, 25)
        gm.agregar_arista("c", "A", "Z", longitud=100, velocidad=10)
        motor = MotorSimulacion(
            ge, gm, crear_maquinas({"robots": 1}), ["T"], {"alfa": 0, "beta": 0, "paso_combate": 0.1}
        )
        motor.colocar_defensor("S-001", "francotirador", "T")
        motor.ejecutar_hasta_el_final()
        self.assertEqual(motor.resultado.tipo, VICTORIA_ELIMINACION)
        self.assertAlmostEqual(motor.resultado.tiempo, 10.0)

    def test_soldier_only_attacks_from_selected_tower(self):
        motor = motor_ejemplo()
        self.assertFalse(motor.colocar_defensor("S-001", "artillero", "X1").ok)
        self.assertTrue(motor.colocar_defensor("S-001", "artillero", "T1").ok)
        self.assertFalse(motor.colocar_defensor("S-001", "artillero", "T2").ok)  # one place only
        self.assertTrue(motor.retirar_defensor("S-001").ok)
        self.assertEqual(motor.ocupantes("T1"), [])

    def test_bridge_wear_through_engine(self):
        motor = motor_ejemplo()
        for _ in range(3):
            motor.registrar_cruce_moto("e3")
        self.assertFalse(motor.ge.arista("e3").habilitada)
        # Unlimited workers by default: the rebuild starts at t = 0 and ends at t = 30.
        self.assertEqual(motor.puentes.fin_reconstruccion["e3"], 30.0)
        self.assertEqual(motor.indicadores()["puentes"], {"e3": "reconstruyendo"})


if __name__ == "__main__":
    unittest.main()
