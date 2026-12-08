"""Tests for the atomic scenario loader (task D1). No pygame needed.

The valid base scenario is Samuel's fixture tests/datos/ejemplo_contrato.json, which is the
example of docs/CONTRATO_JSON.md section 7. Each test mutates a deep copy of it.
"""

import copy
import json
import os
import tempfile
import unittest

from grafos.grafo_elevado import GrafoElevado
from grafos.grafo_laberinto import GrafoLaberinto
from simulacion.carga import (
    SesionEscenario,
    formatear_errores,
    leer_json,
    leer_texto_json,
    validar_y_construir,
)
from tests.utilidades import cargar_dict


def ejemplo():
    return copy.deepcopy(cargar_dict("ejemplo_contrato.json"))


def codigos(resultado):
    return [e.codigo for e in resultado.errores]


class ConArchivos(unittest.TestCase):
    """Writes scenario files in a temporary folder that is deleted after each test."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

    def archivo(self, contenido, nombre="escenario.json"):
        ruta = os.path.join(self._tmp.name, nombre)
        if isinstance(contenido, dict):
            contenido = json.dumps(contenido)
        if isinstance(contenido, str):
            contenido = contenido.encode("utf-8")
        with open(ruta, "wb") as f:
            f.write(contenido)
        return ruta


class TestEscenarioValido(ConArchivos):
    def test_contract_example_builds_every_object(self):
        sesion = SesionEscenario()
        r = sesion.cargar(self.archivo(ejemplo()))
        self.assertTrue(r.ok, formatear_errores(r.datos) if not r.ok else "")
        esc = sesion.actual
        self.assertIs(r.datos, esc)
        self.assertIsInstance(esc.ge, GrafoElevado)
        self.assertIsInstance(esc.gm, GrafoLaberinto)
        self.assertEqual(esc.nombre, "Ejemplo minimo (docs/CONTRATO_JSON.md, seccion 7)")
        self.assertEqual((esc.ge.num_vertices(), esc.ge.num_aristas()), (5, 5))
        self.assertEqual((esc.gm.num_vertices(), esc.gm.num_aristas()), (5, 5))
        self.assertEqual(esc.ge.base, "B")
        self.assertEqual((esc.gm.entrada, esc.gm.salida), ("M1", "M4"))
        self.assertEqual([m.id for m in esc.maquinas], ["TQ-001", "CA-001", "RB-001", "RB-002"])
        self.assertEqual(esc.presupuesto.saldos(), {"disponible": 1200, "reservado": 0})
        heli = esc.helicopteros[0]
        self.assertEqual((heli.id, heli.posicion, heli.usos_restantes), ("H-1", "B", 2))
        self.assertEqual(esc.parametros["paso_combate"], 0.1)

    def test_props_match_samuels_graph_api(self):
        esc = validar_y_construir(ejemplo()).escenario
        self.assertEqual(esc.ge.candidatos(), ["T1", "T2"])
        t1 = esc.ge.vertice("T1")
        self.assertEqual((t1.props["radio_vigilancia"], t1.props["altura_z"]), (16, 5))
        puente = esc.ge.arista("e3")
        self.assertEqual(puente.props["resistencia_actual"], 3)   # set by GrafoElevado
        self.assertFalse(esc.ge.arista("e1").props["es_puente"])  # default of GrafoElevado
        self.assertIsNone(GrafoElevado.tiempo(esc.ge.arista("e2"), "moto"))
        self.assertAlmostEqual(GrafoLaberinto.tiempo(esc.gm.arista("c2")), 5.0)

    def test_name_defaults_to_file_name(self):
        datos = ejemplo()
        del datos["nombre"]
        sesion = SesionEscenario()
        sesion.cargar(self.archivo(datos, "mapa_norte.json"))
        self.assertEqual(sesion.actual.nombre, "mapa_norte")

    def test_input_dict_is_not_modified(self):
        datos = ejemplo()
        copia = copy.deepcopy(datos)
        validar_y_construir(datos)
        self.assertEqual(datos, copia)

    def test_two_loads_share_no_objects(self):
        a = validar_y_construir(ejemplo()).escenario
        b = validar_y_construir(ejemplo()).escenario
        self.assertIsNot(a.ge, b.ge)
        self.assertIsNot(a.presupuesto, b.presupuesto)
        self.assertIsNot(a.parametros, b.parametros)

    def test_utf8_bom_is_accepted(self):
        ruta = self.archivo(b"\xef\xbb\xbf" + json.dumps(ejemplo()).encode("utf-8"))
        self.assertTrue(SesionEscenario().cargar(ruta).ok)

    def test_g_m_accepts_zero_and_negative_coordinates(self):
        datos = ejemplo()
        datos["grafo_laberinto"]["vertices"][0]["x"] = -5
        datos["grafo_laberinto"]["vertices"][1]["y"] = 0
        self.assertTrue(validar_y_construir(datos).ok)

    def test_helicopter_cost_zero_and_empty_helicopter_list(self):
        datos = ejemplo()
        datos["recursos"]["helicopteros"][0]["costo"] = 0
        self.assertTrue(validar_y_construir(datos).ok)
        datos["recursos"]["helicopteros"] = []
        self.assertTrue(validar_y_construir(datos).ok)

    def test_missing_convoy_counts_default_to_zero(self):
        datos = ejemplo()
        datos["convoy"] = {"robots": 3}
        esc = validar_y_construir(datos).escenario
        self.assertEqual([m.id for m in esc.maquinas], ["RB-001", "RB-002", "RB-003"])


class TestCargaAtomica(ConArchivos):
    """A rejected file must leave the previous scenario exactly as it was."""

    def setUp(self):
        super().setUp()
        self.sesion = SesionEscenario()
        self.assertTrue(self.sesion.cargar(self.archivo(ejemplo(), "anterior.json")).ok)
        self.anterior = self.sesion.actual
        self.huella = self.foto(self.anterior)

    @staticmethod
    def foto(esc):
        """Plain snapshot of the scenario data, to detect any change."""
        return (
            esc.nombre,
            [(v.id, v.x, v.y, dict(v.props)) for v in esc.ge.vertices()],
            [(a.id, a.u, a.v, dict(a.props), a.habilitada) for a in esc.ge.aristas()],
            [(v.id, v.x, v.y) for v in esc.gm.vertices()],
            [(a.id, a.u, a.v, dict(a.props)) for a in esc.gm.aristas()],
            [(m.id, m.resistencia) for m in esc.maquinas],
            esc.presupuesto.saldos(),
            dict(esc.parametros),
        )

    def rechazado(self, contenido, codigo):
        r = self.sesion.cargar(self.archivo(contenido))
        self.assertFalse(r.ok)
        self.assertIn(codigo, [e.codigo for e in r.datos], formatear_errores(r.datos))
        self.assertIn("Se conserva el escenario anterior", r.mensaje)
        self.assertIs(self.sesion.actual, self.anterior)
        self.assertEqual(self.foto(self.sesion.actual), self.huella)
        return r

    def test_duplicated_id(self):
        datos = ejemplo()
        datos["grafo_elevado"]["vertices"][1]["id"] = "B"
        r = self.rechazado(datos, "ID_DUPLICADO")
        error = next(e for e in r.datos if e.codigo == "ID_DUPLICADO")
        self.assertEqual(error.ruta, "grafo_elevado.vertices[1].id")

    def test_edge_to_missing_vertex(self):
        datos = ejemplo()
        datos["grafo_elevado"]["aristas"][3]["v"] = "X9"
        r = self.rechazado(datos, "ARISTA_VERTICE_INEXISTENTE")
        self.assertEqual(
            str(r.datos[0]),
            "grafo_elevado.aristas[3].v: La arista 'e4' de G_E apunta al vértice 'X9', que no existe.",
        )

    def test_two_bases(self):
        datos = ejemplo()
        datos["grafo_elevado"]["vertices"][3]["tipo"] = "base"
        self.rechazado(datos, "VARIAS_BASES")

    def test_entry_equals_exit(self):
        datos = ejemplo()
        datos["grafo_laberinto"]["salida"] = "M1"
        self.rechazado(datos, "ENTRADA_IGUAL_SALIDA")

    def test_maze_without_path(self):
        datos = ejemplo()
        # Remove both corridors that reach M4: c3 (M3-M4) and c5 (M5-M4).
        datos["grafo_laberinto"]["corredores"] = [
            c for c in datos["grafo_laberinto"]["corredores"] if c["id"] not in ("c3", "c5")
        ]
        self.rechazado(datos, "SIN_CAMINO_ENTRADA_SALIDA")

    def test_malformed_json(self):
        r = self.rechazado('{"version": 1, "nombre": "roto",\n  "parametros": }', "JSON_MAL_FORMADO")
        self.assertIn("línea 2", r.datos[0].mensaje)

    def test_not_utf8(self):
        self.rechazado('{"nombre": "Montaña"}'.encode("latin-1"), "CODIFICACION_INVALIDA")

    def test_missing_file(self):
        r = self.sesion.cargar(os.path.join(self._tmp.name, "no_existe.json"))
        self.assertEqual([e.codigo for e in r.datos], ["ARCHIVO_ILEGIBLE"])
        self.assertIs(self.sesion.actual, self.anterior)

    def test_no_file_selected(self):
        for ruta in (None, ""):
            self.assertFalse(self.sesion.cargar(ruta).ok)
        self.assertIs(self.sesion.actual, self.anterior)

    def test_first_failed_load_leaves_session_empty(self):
        sesion = SesionEscenario()
        r = sesion.cargar(self.archivo("[]"))
        self.assertIn("No hay escenario cargado", r.mensaje)
        self.assertIsNone(sesion.actual)


class TestLectura(unittest.TestCase):
    def test_nan_and_infinity_are_reported_with_their_path(self):
        datos, errores = leer_texto_json('{"a": NaN, "b": -Infinity}')
        self.assertEqual(errores, ())
        texto = json.dumps(ejemplo()).replace('"D0": 30', '"D0": NaN')
        datos, _ = leer_texto_json(texto)
        r = validar_y_construir(datos)
        self.assertEqual(codigos(r), ["NUMERO_NO_FINITO"])
        self.assertEqual(r.errores[0].ruta, "parametros.D0")

    def test_overflowing_number_is_not_finite(self):
        texto = json.dumps(ejemplo()).replace('"alfa": 1.0', '"alfa": 1e400')
        datos, _ = leer_texto_json(texto)
        self.assertEqual(codigos(validar_y_construir(datos)), ["NUMERO_NO_FINITO"])

    def test_duplicated_key_is_rejected(self):
        datos, errores = leer_texto_json('{"version": 1, "version": 2}')
        self.assertIsNone(datos)
        self.assertEqual([e.codigo for e in errores], ["CLAVE_DUPLICADA"])
        self.assertIn("'version'", errores[0].mensaje)

    def test_leer_json_returns_dict(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "e.json")
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump(ejemplo(), f)
            datos, errores = leer_json(ruta)
        self.assertEqual(errores, ())
        self.assertEqual(datos["version"], 1)


class TestTablaDeErrores(unittest.TestCase):
    """One mutation of the valid example per error code of the contract (section 8.2)."""

    CASOS = [
        # (description, mutation, expected codes exactly)
        ("raiz no objeto", lambda d: [], ["RAIZ_NO_OBJETO"]),
        ("version 2", lambda d: d.update(version=2), ["VERSION_NO_SOPORTADA"]),
        ("version true", lambda d: d.update(version=True), ["VERSION_NO_SOPORTADA"]),
        ("falta convoy", lambda d: d.pop("convoy"), ["CAMPO_FALTANTE"]),
        ("clave desconocida", lambda d: d["parametros"].update(duracion_maxima=600), ["CAMPO_NO_PERMITIDO"]),
        ("bool como numero", lambda d: d["parametros"].update(D0=True), ["TIPO_INVALIDO"]),
        ("null como numero", lambda d: d["parametros"].update(K=None), ["TIPO_INVALIDO"]),
        # X1 loses its id, so the edges e3 and e4 that use "X1" really point to a missing vertex.
        ("id numerico", lambda d: d["grafo_elevado"]["vertices"][3].update(id=7),
         ["TIPO_INVALIDO", "ARISTA_VERTICE_INEXISTENTE", "ARISTA_VERTICE_INEXISTENTE"]),
        ("id vacio", lambda d: d["recursos"]["helicopteros"][0].update(id=""), ["ID_VACIO"]),
        ("tipo con mayuscula", lambda d: d["grafo_elevado"]["vertices"][3].update(tipo="Transito"),
         ["TIPO_POSICION_INVALIDO"]),
        ("radio en no candidato", lambda d: d["grafo_elevado"]["vertices"][3].update(radio_vigilancia=5),
         ["CAMPO_NO_PERMITIDO"]),
        ("datos de puente sin es_puente",
         lambda d: d["grafo_elevado"]["aristas"][0].update(resistencia_max=2), ["CAMPO_NO_PERMITIDO"]),
        ("coordenada cero en G_E", lambda d: d["grafo_elevado"]["vertices"][0].update(x=0),
         ["COORDENADA_NO_POSITIVA_GE"]),
        ("tiempo a pie negativo", lambda d: d["grafo_elevado"]["aristas"][0].update(tiempo_pie=-1),
         ["TIEMPO_NO_POSITIVO"]),
        ("arista sin medio", lambda d: [d["grafo_elevado"]["aristas"][1].pop("tiempo_pie")],
         ["ARISTA_SIN_MEDIO"]),
        ("resistencia no entera", lambda d: d["grafo_elevado"]["aristas"][2].update(resistencia_max=2.5),
         ["RESISTENCIA_INVALIDA"]),
        ("puente incompleto", lambda d: d["grafo_elevado"]["aristas"][2].pop("tiempo_reconstruccion"),
         ["PUENTE_INCOMPLETO"]),
        ("personas cero", lambda d: d["grafo_elevado"]["aristas"][2].update(personas_reconstruccion=0),
         ["PERSONAS_RECONSTRUCCION_INVALIDAS"]),
        ("candidato sin altura", lambda d: d["grafo_elevado"]["vertices"][1].pop("altura_z"),
         ["CANDIDATO_INCOMPLETO"]),
        ("radio cero", lambda d: d["grafo_elevado"]["vertices"][1].update(radio_vigilancia=0),
         ["RADIO_VIGILANCIA_NO_POSITIVO"]),
        ("altura negativa", lambda d: d["grafo_elevado"]["vertices"][1].update(altura_z=-1),
         ["ALTURA_NEGATIVA"]),
        ("longitud cero", lambda d: d["grafo_laberinto"]["corredores"][0].update(longitud=0),
         ["LONGITUD_NO_POSITIVA"]),
        ("velocidad helicoptero cero", lambda d: d["recursos"]["helicopteros"][0].update(velocidad=0),
         ["VELOCIDAD_NO_POSITIVA"]),
        ("K cero", lambda d: d["parametros"].update(K=0), ["K_NO_POSITIVO"]),
        ("K no entero", lambda d: d["parametros"].update(K=2.0), ["K_NO_POSITIVO"]),
        ("D0 cero", lambda d: d["parametros"].update(D0=0), ["D0_NO_POSITIVO"]),
        ("alfa negativo", lambda d: d["parametros"].update(alfa=-0.5), ["ALFA_NEGATIVO"]),
        ("beta negativo", lambda d: d["parametros"].update(beta=-1), ["BETA_NEGATIVO"]),
        ("paso cero", lambda d: d["parametros"].update(paso_combate=0), ["PASO_COMBATE_NO_POSITIVO"]),
        ("paso mayor a 1", lambda d: d["parametros"].update(paso_combate=1.5), ["PASO_COMBATE_MAYOR_A_1"]),
        ("presupuesto negativo", lambda d: d["recursos"].update(presupuesto=-100), ["PRESUPUESTO_NEGATIVO"]),
        ("presupuesto no entero", lambda d: d["recursos"].update(presupuesto=99.5), ["TIPO_INVALIDO"]),
        ("costo negativo", lambda d: d["recursos"]["helicopteros"][0].update(costo=-1),
         ["COSTO_HELICOPTERO_INVALIDO"]),
        ("usos cero", lambda d: d["recursos"]["helicopteros"][0].update(usos_max=0),
         ["USOS_HELICOPTERO_INVALIDOS"]),
        ("cantidad negativa", lambda d: d["convoy"].update(tanques=-1), ["CANTIDAD_CONVOY_INVALIDA"]),
        ("convoy vacio", lambda d: d.update(convoy={"tanques": 0, "camiones": 0, "robots": 0}),
         ["CONVOY_VACIO"]),
        ("lazo", lambda d: d["grafo_elevado"]["aristas"][0].update(v="B"), ["ARISTA_LAZO"]),
        ("salida inexistente", lambda d: d["grafo_laberinto"].update(salida="M9"),
         ["ENTRADA_SALIDA_INEXISTENTE"]),
        ("sin base", lambda d: d["grafo_elevado"]["vertices"][0].update(tipo="transito"), ["SIN_BASE"]),
        ("corredor duplicado", lambda d: d["grafo_laberinto"]["corredores"][1].update(id="c1"),
         ["ID_DUPLICADO"]),
    ]

    def test_each_error_code(self):
        for descripcion, mutar, esperados in self.CASOS:
            with self.subTest(descripcion):
                datos = ejemplo()
                resultado = mutar(datos)
                if isinstance(resultado, list) and resultado == []:
                    datos = []  # the "root is not an object" case
                r = validar_y_construir(datos)
                self.assertIsNone(r.escenario)
                self.assertEqual(codigos(r), esperados, formatear_errores(r.errores))

    def test_parallel_edges_and_bridge_without_moto_are_valid(self):
        datos = ejemplo()
        datos["grafo_elevado"]["aristas"].append(
            {"id": "e6", "u": "B", "v": "T1", "tiempo_pie": 30, "es_puente": True,
             "resistencia_max": 1, "tiempo_reconstruccion": 10, "personas_reconstruccion": 1})
        self.assertTrue(validar_y_construir(datos).ok)


class TestAcumulacion(unittest.TestCase):
    def test_all_errors_are_reported_sorted_by_phase(self):
        datos = ejemplo()
        datos["grafo_laberinto"]["salida"] = "M1"           # phase 5
        datos["grafo_elevado"]["aristas"][0]["v"] = "Z"      # phase 4
        datos["parametros"]["K"] = -3                        # phase 3
        datos["convoy"]["aviones"] = 2                       # phase 2
        r = validar_y_construir(datos)
        self.assertEqual(codigos(r), ["CAMPO_NO_PERMITIDO", "K_NO_POSITIVO",
                                      "ARISTA_VERTICE_INEXISTENTE", "ENTRADA_IGUAL_SALIDA"])
        self.assertEqual([e.fase for e in r.errores], [2, 3, 4, 5])

    def test_path_is_not_checked_when_g_m_has_errors(self):
        datos = ejemplo()
        datos["grafo_laberinto"]["corredores"] = [
            c for c in datos["grafo_laberinto"]["corredores"] if c["id"] not in ("c3", "c5")
        ]
        datos["grafo_laberinto"]["corredores"][0]["velocidad"] = 0
        self.assertEqual(codigos(validar_y_construir(datos)), ["VELOCIDAD_NO_POSITIVA"])

    def test_version_error_stops_validation(self):
        datos = ejemplo()
        datos["version"] = 3
        datos["parametros"]["K"] = 0
        self.assertEqual(codigos(validar_y_construir(datos)), ["VERSION_NO_SOPORTADA"])


if __name__ == "__main__":
    unittest.main()
