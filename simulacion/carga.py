"""Scenario loading from JSON: read, validate and build atomically (task D1).

Contract: docs/CONTRATO_JSON.md. Three pieces:

1. leer_json(ruta)             file -> dict, or phase 1 errors (file, encoding, syntax).
2. validar_y_construir(datos)  dict -> brand-new scenario objects, or ALL the errors found.
3. SesionEscenario.cargar      replaces the current scenario only if 1 and 2 succeed.

Atomicity: graphs, machines and budget are built in new temporary objects, and only when
there is not a single error. The current scenario is swapped in one assignment at the end,
so a bad file can never leave a half-loaded scenario.

Cost: O(V + E + H + M) time and memory, where V/E are the vertices/edges of both graphs,
H the helicopters and M the machines; the entry->exit check is Samuel's BFS, also O(V + E).
"""

import json
import math
import os
from dataclasses import dataclass

from algoritmos.conectividad import existe_camino
from dominio.constantes import ORDEN_TIPOS_MAQUINA
from dominio.error_validacion import ErrorValidacion
from dominio.helicoptero import Helicoptero
from dominio.maquina import crear_maquinas
from dominio.resultado import Resultado
from grafos.grafo_elevado import BASE, CANDIDATO, TIPOS_POSICION, GrafoElevado
from grafos.grafo_laberinto import GrafoLaberinto
from simulacion.recursos import Presupuesto

VERSION_SOPORTADA = 1
NOMBRE_POR_DEFECTO = "Escenario sin nombre"

# Allowed keys of every JSON object (contract sections 1-5). Unknown keys are rejected (I-5).
CLAVES_RAIZ_OBLIGATORIAS = ("version", "parametros", "recursos", "convoy",
                            "grafo_elevado", "grafo_laberinto")
CLAVES_RAIZ_OPCIONALES = ("nombre",)
CLAVES_PARAMETROS = ("K", "D0", "alfa", "beta", "paso_combate")
CLAVES_RECURSOS = ("presupuesto", "helicopteros")
CLAVES_HELICOPTERO = ("id", "velocidad", "costo", "usos_max")
CLAVES_VERTICE = ("id", "x", "y")
CLAVES_VERTICE_GE = ("id", "x", "y", "tipo")
CLAVES_CANDIDATO = ("radio_vigilancia", "altura_z")
CLAVES_ARISTA_GE_OBLIGATORIAS = ("id", "u", "v")
CLAVES_ARISTA_GE_OPCIONALES = ("tiempo_pie", "tiempo_moto", "es_puente")
CLAVES_PUENTE = ("resistencia_max", "tiempo_reconstruccion", "personas_reconstruccion")
CLAVES_GM = ("vertices", "entrada", "salida", "corredores")
CLAVES_CORREDOR = ("id", "u", "v", "longitud", "velocidad")


# ----- results ---------------------------------------------------------------


@dataclass
class EscenarioCargado:
    """Everything built from a valid JSON file. Every object is new (nothing is shared)."""

    nombre: str
    ge: GrafoElevado
    gm: GrafoLaberinto
    maquinas: list          # dominio.maquina.Maquina, TQ-001.., CA-001.., RB-001..
    presupuesto: Presupuesto
    helicopteros: list      # dominio.helicoptero.Helicoptero, in JSON order
    parametros: dict        # K, D0, alfa, beta, paso_combate (format used by MotorSimulacion)


@dataclass(frozen=True)
class ResultadoCarga:
    """Either a scenario (errores empty) or the list of errors (escenario None)."""

    escenario: object
    errores: tuple

    @property
    def ok(self):
        return not self.errores


# ----- piece 1: reading --------------------------------------------------------


class _NoFinito:
    """Placeholder for NaN/Infinity so the validator can report them with their JSON path.

    Python's json module accepts these non-standard literals by default; parse_constant
    replaces them with this marker instead.
    """

    __slots__ = ("texto",)

    def __init__(self, texto):
        self.texto = texto

    def __repr__(self):
        return self.texto


class _ClaveDuplicada(Exception):
    def __init__(self, clave):
        super().__init__(clave)
        self.clave = clave


def _objeto_sin_claves_duplicadas(pares):
    """object_pairs_hook: json silently keeps the last repeated key; we reject it instead."""
    objeto = {}
    for clave, valor in pares:
        if clave in objeto:
            raise _ClaveDuplicada(clave)
        objeto[clave] = valor
    return objeto


def leer_texto_json(texto):
    """Parse JSON text. Returns (datos, errores); datos is None when there are errors."""
    try:
        datos = json.loads(
            texto,
            parse_constant=_NoFinito,
            object_pairs_hook=_objeto_sin_claves_duplicadas,
        )
    except _ClaveDuplicada as e:
        return None, (ErrorValidacion(
            "CLAVE_DUPLICADA", "",
            f"La clave '{e.clave}' aparece más de una vez en un mismo objeto del archivo."),)
    except json.JSONDecodeError as e:
        return None, (ErrorValidacion(
            "JSON_MAL_FORMADO", "",
            f"JSON mal formado en la línea {e.lineno}, columna {e.colno}: {e.msg}."),)
    except RecursionError:
        return None, (ErrorValidacion(
            "JSON_MAL_FORMADO", "", "JSON mal formado: demasiados niveles anidados."),)
    return datos, ()


def leer_json(ruta):
    """Read a UTF-8 JSON file chosen by the user. Returns (datos, errores).

    A UTF-8 byte order mark (added by some Windows editors) is accepted.
    """
    try:
        with open(ruta, "rb") as archivo:
            crudo = archivo.read()
    except OSError as e:
        detalle = e.strerror or str(e)
        return None, (ErrorValidacion(
            "ARCHIVO_ILEGIBLE", "", f"No se pudo leer el archivo '{ruta}': {detalle}."),)
    try:
        texto = crudo.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None, (ErrorValidacion(
            "CODIFICACION_INVALIDA", "", "El archivo no está codificado en UTF-8."),)
    return leer_texto_json(texto)


# ----- piece 2: validation ----------------------------------------------------------


def _es_entero(valor):
    return isinstance(valor, int) and not isinstance(valor, bool)


def _es_numero(valor):
    """Finite int or float; bool and the NaN/Infinity marker are not numbers here."""
    if isinstance(valor, bool):
        return False
    if isinstance(valor, int):
        return True
    return isinstance(valor, float) and math.isfinite(valor)


def _nombre_tipo(valor):
    """Spanish name of the JSON type actually received, for TIPO_INVALIDO messages."""
    if valor is None:
        return "null"
    if isinstance(valor, bool):
        return "un booleano"
    if isinstance(valor, (int, float)):
        return "un número"
    if isinstance(valor, _NoFinito):
        return "un número no finito"
    if isinstance(valor, str):
        return "una cadena"
    if isinstance(valor, list):
        return "una lista"
    if isinstance(valor, dict):
        return "un objeto"
    return type(valor).__name__


def _hijo(ruta, clave):
    """Path of a child key: '' + 'K' -> 'K', 'parametros' + 'K' -> 'parametros.K'."""
    return f"{ruta}.{clave}" if ruta else clave


class _Validador:
    """Walks the whole dict once and collects every error (it does not stop at the first)."""

    def __init__(self):
        self.errores = []

    def error(self, codigo, ruta, mensaje):
        self.errores.append(ErrorValidacion(codigo, ruta, mensaje))

    # ----- generic checks ------------------------------------------------------

    def tipo(self, valor, ruta, esperado, comprobar):
        """Report TIPO_INVALIDO unless comprobar(valor). Returns True if the type is right."""
        if comprobar(valor):
            return True
        self.error("TIPO_INVALIDO", ruta,
                   f"'{ruta}' debe ser {esperado}; se recibió {_nombre_tipo(valor)}.")
        return False

    def objeto(self, valor, ruta):
        return self.tipo(valor, ruta, "un objeto", lambda v: isinstance(v, dict))

    def lista(self, valor, ruta):
        return self.tipo(valor, ruta, "una lista", lambda v: isinstance(v, list))

    def numero(self, valor, ruta):
        """True for a finite number; reports NUMERO_NO_FINITO or TIPO_INVALIDO otherwise."""
        if isinstance(valor, _NoFinito) or (isinstance(valor, float) and not math.isfinite(valor)):
            self.error("NUMERO_NO_FINITO", ruta, f"'{ruta}' debe ser un número finito.")
            return False
        return self.tipo(valor, ruta, "un número", _es_numero)

    def rango(self, obj, clave, ruta, valido, codigo, mensaje):
        """obj[clave] must be a number satisfying valido(); codigo/mensaje describe the failure.

        Returns True only if the value is a number and valid. A missing key is reported by
        campos(), so it is skipped here; an explicit null is NOT missing and fails the type.
        """
        if clave not in obj:
            return False
        valor = obj[clave]
        ruta = _hijo(ruta, clave)
        if not self.numero(valor, ruta):
            return False
        if not valido(valor):
            self.error(codigo, ruta, mensaje)
            return False
        return True

    def campos(self, obj, ruta, obligatorios, permitidos, codigo_faltante="CAMPO_FALTANTE",
               mensaje_faltante=None):
        """Report missing mandatory keys and keys that are not allowed in this object."""
        contenedor = ruta or "la raíz del escenario"
        for clave in obligatorios:
            if clave not in obj:
                mensaje = (mensaje_faltante(clave) if mensaje_faltante
                           else f"Falta el campo obligatorio '{clave}' en {contenedor}.")
                self.error(codigo_faltante, _hijo(ruta, clave), mensaje)
        for clave in obj:
            if clave not in permitidos:
                self.error("CAMPO_NO_PERMITIDO", _hijo(ruta, clave),
                           f"El campo '{clave}' no está permitido en {contenedor}.")

    def identificador(self, obj, ruta):
        """Return the element id if it is a non-empty string, else None (after reporting)."""
        if "id" not in obj:
            return None
        valor = obj["id"]
        ruta_id = _hijo(ruta, "id")
        if not self.tipo(valor, ruta_id, "una cadena", lambda v: isinstance(v, str)):
            return None
        if not valor:
            self.error("ID_VACIO", ruta_id, f"El identificador en {ruta} no puede estar vacío.")
            return None
        return valor

    def unicos(self, ids_con_ruta, conjunto):
        """ID_DUPLICADO for repeated ids. ids_con_ruta: [(id or None, index, path)]."""
        vistos = {}
        for identificador, indice, ruta in ids_con_ruta:
            if identificador is None:
                continue
            if identificador in vistos:
                self.error("ID_DUPLICADO", _hijo(ruta, "id"),
                           f"El identificador '{identificador}' está repetido en {conjunto} "
                           f"(posiciones {vistos[identificador]} y {indice}).")
            else:
                vistos[identificador] = indice
        return set(vistos)

    def extremos(self, obj, ruta, nombre, ids_vertices, grafo):
        """Check u and v: strings, existing vertices and not a self-loop."""
        extremos_validos = []
        for clave in ("u", "v"):
            if clave not in obj:
                continue
            valor = obj[clave]
            ruta_extremo = _hijo(ruta, clave)
            if not self.tipo(valor, ruta_extremo, "una cadena", lambda v: isinstance(v, str)):
                continue
            if valor not in ids_vertices:
                self.error("ARISTA_VERTICE_INEXISTENTE", ruta_extremo,
                           f"La arista '{nombre}' de {grafo} apunta al vértice '{valor}', "
                           f"que no existe.")
                continue
            extremos_validos.append(valor)
        if len(extremos_validos) == 2 and extremos_validos[0] == extremos_validos[1]:
            self.error("ARISTA_LAZO", ruta,
                       f"La arista '{nombre}' de {grafo} une el vértice "
                       f"'{extremos_validos[0]}' consigo mismo.")

    # ----- sections ------------------------------------------------------------------

    def parametros(self, p, ruta):
        if not self.objeto(p, ruta):
            return
        self.campos(p, ruta, CLAVES_PARAMETROS, CLAVES_PARAMETROS)
        g = p.get
        self.rango(p, "K", ruta, lambda v: _es_entero(v) and v > 0,
                   "K_NO_POSITIVO", f"K debe ser un entero positivo; se recibió {g('K')!r}.")
        self.rango(p, "D0", ruta, lambda v: v > 0,
                   "D0_NO_POSITIVO", f"D0 debe ser positivo; se recibió {g('D0')!r}.")
        self.rango(p, "alfa", ruta, lambda v: v >= 0,
                   "ALFA_NEGATIVO", f"alfa no puede ser negativo; se recibió {g('alfa')!r}.")
        self.rango(p, "beta", ruta, lambda v: v >= 0,
                   "BETA_NEGATIVO", f"beta no puede ser negativo; se recibió {g('beta')!r}.")
        self.rango(p, "paso_combate", ruta, lambda v: v > 0,
                   "PASO_COMBATE_NO_POSITIVO",
                   f"paso_combate debe ser positivo; se recibió {g('paso_combate')!r}.")
        # A soldier attacks at most once per combat update and the fastest one attacks once
        # per second, so a step above 1 s would silently lose attacks.
        self.rango(p, "paso_combate", ruta, lambda v: v <= 1,
                   "PASO_COMBATE_MAYOR_A_1",
                   f"paso_combate no puede superar 1 s (la frecuencia máxima es 1 ataque/s); "
                   f"se recibió {g('paso_combate')!r}.")

    def recursos(self, r, ruta):
        if not self.objeto(r, ruta):
            return
        self.campos(r, ruta, CLAVES_RECURSOS, CLAVES_RECURSOS)
        if "presupuesto" in r:
            ruta_p = _hijo(ruta, "presupuesto")
            valor = r["presupuesto"]
            if self.numero(valor, ruta_p) and self.tipo(valor, ruta_p, "un entero", _es_entero):
                if valor < 0:
                    self.error("PRESUPUESTO_NEGATIVO", ruta_p,
                               f"El presupuesto inicial no puede ser negativo; se recibió {valor}.")
        if "helicopteros" not in r or not self.lista(r["helicopteros"], _hijo(ruta, "helicopteros")):
            return
        ids = []
        for i, h in enumerate(r["helicopteros"]):
            ruta_h = f"{ruta}.helicopteros[{i}]"
            if not self.objeto(h, ruta_h):
                continue
            self.campos(h, ruta_h, CLAVES_HELICOPTERO, CLAVES_HELICOPTERO)
            id_h = self.identificador(h, ruta_h)
            ids.append((id_h, i, ruta_h))
            nombre = id_h or ruta_h
            self.rango(h, "velocidad", ruta_h, lambda v: v > 0,
                       "VELOCIDAD_NO_POSITIVA",
                       f"La velocidad de '{nombre}' debe ser positiva; se recibió {h.get('velocidad')!r}.")
            self.rango(h, "costo", ruta_h, lambda v: _es_entero(v) and v >= 0,
                       "COSTO_HELICOPTERO_INVALIDO",
                       f"El costo del helicóptero '{nombre}' debe ser un entero no negativo; "
                       f"se recibió {h.get('costo')!r}.")
            self.rango(h, "usos_max", ruta_h, lambda v: _es_entero(v) and v > 0,
                       "USOS_HELICOPTERO_INVALIDOS",
                       f"Los usos máximos del helicóptero '{nombre}' deben ser un entero positivo; "
                       f"se recibió {h.get('usos_max')!r}.")
        self.unicos(ids, "los helicópteros")

    def convoy(self, c, ruta):
        if not self.objeto(c, ruta):
            return
        # Every count is optional and defaults to 0, like dominio.maquina.crear_maquinas.
        self.campos(c, ruta, (), ORDEN_TIPOS_MAQUINA)
        total = 0
        todas_validas = True
        for clave in ORDEN_TIPOS_MAQUINA:
            if clave not in c:
                continue
            valor = c[clave]
            if self.rango(c, clave, ruta, lambda v: _es_entero(v) and v >= 0,
                          "CANTIDAD_CONVOY_INVALIDA",
                          f"La cantidad de '{clave}' del convoy debe ser un entero no negativo; "
                          f"se recibió {valor!r}."):
                total += valor
            else:
                todas_validas = False
        if todas_validas and total == 0:
            self.error("CONVOY_VACIO", ruta, "El convoy debe tener al menos una máquina.")

    def grafo_elevado(self, ge, ruta):
        if not self.objeto(ge, ruta):
            return
        self.campos(ge, ruta, ("vertices", "aristas"), ("vertices", "aristas"))
        ids_vertices = set()
        bases = []
        if "vertices" in ge and self.lista(ge["vertices"], _hijo(ruta, "vertices")):
            ids = []
            for i, v in enumerate(ge["vertices"]):
                ruta_v = f"{ruta}.vertices[{i}]"
                if not self.objeto(v, ruta_v):
                    continue
                id_v = self.vertice_ge(v, ruta_v)
                ids.append((id_v, i, ruta_v))
                if v.get("tipo") == BASE:
                    bases.append(id_v or ruta_v)
            ids_vertices = self.unicos(ids, "los vértices de G_E")
        if "aristas" in ge and self.lista(ge["aristas"], _hijo(ruta, "aristas")):
            ids = []
            for i, a in enumerate(ge["aristas"]):
                ruta_a = f"{ruta}.aristas[{i}]"
                if not self.objeto(a, ruta_a):
                    continue
                ids.append((self.arista_ge(a, ruta_a, ids_vertices), i, ruta_a))
            self.unicos(ids, "las aristas de G_E")
        if "vertices" in ge and isinstance(ge["vertices"], list):
            if not bases:
                self.error("SIN_BASE", _hijo(ruta, "vertices"),
                           "G_E debe tener exactamente una base y no tiene ninguna.")
            elif len(bases) > 1:
                self.error("VARIAS_BASES", _hijo(ruta, "vertices"),
                           f"G_E debe tener exactamente una base y tiene {len(bases)}: "
                           f"{', '.join(bases)}.")

    def vertice_ge(self, v, ruta):
        tipo = v.get("tipo")
        tipo_conocido = isinstance(tipo, str) and tipo in TIPOS_POSICION
        # Candidate-only fields are allowed when the type is a candidate or unknown
        # (an unknown type is already an error; do not add noise on top of it).
        permitidos = CLAVES_VERTICE_GE + (CLAVES_CANDIDATO if tipo == CANDIDATO or not tipo_conocido else ())
        self.campos(v, ruta, CLAVES_VERTICE_GE, permitidos)
        id_v = self.identificador(v, ruta)
        nombre = id_v or ruta
        coordenadas_ok = all(c in v and self.numero(v[c], _hijo(ruta, c)) for c in ("x", "y"))
        if coordenadas_ok and (v["x"] <= 0 or v["y"] <= 0):
            self.error("COORDENADA_NO_POSITIVA_GE", ruta,
                       f"La posición '{nombre}' de G_E tiene coordenadas ({v['x']}, {v['y']}); "
                       f"deben ser positivas.")
        if "tipo" in v and self.tipo(tipo, _hijo(ruta, "tipo"), "una cadena", lambda t: isinstance(t, str)):
            if not tipo_conocido:
                self.error("TIPO_POSICION_INVALIDO", _hijo(ruta, "tipo"),
                           f"Tipo de posición '{tipo}' inválido en {ruta}. "
                           f"Use base, candidato, transito o helipuerto.")
        if tipo == CANDIDATO:
            for clave in CLAVES_CANDIDATO:
                if clave not in v:
                    self.error("CANDIDATO_INCOMPLETO", _hijo(ruta, clave),
                               f"El candidato '{nombre}' debe indicar '{clave}'.")
            rv, z = v.get("radio_vigilancia"), v.get("altura_z")
            self.rango(v, "radio_vigilancia", ruta, lambda r: r > 0,
                       "RADIO_VIGILANCIA_NO_POSITIVO",
                       f"El radio de vigilancia del candidato '{nombre}' debe ser positivo; "
                       f"se recibió {rv!r}.")
            self.rango(v, "altura_z", ruta, lambda h: h >= 0, "ALTURA_NEGATIVA",
                       f"La altura del candidato '{nombre}' no puede ser negativa; se recibió {z!r}.")
        return id_v

    def arista_ge(self, a, ruta, ids_vertices):
        es_puente = a.get("es_puente", False)
        puente_valido = True
        if "es_puente" in a:
            puente_valido = self.tipo(es_puente, _hijo(ruta, "es_puente"), "un booleano",
                                      lambda b: isinstance(b, bool))
        # Bridge fields are allowed on bridges, and also when es_puente itself is invalid
        # (already reported) to avoid a cascade of extra errors.
        permitidos = CLAVES_ARISTA_GE_OBLIGATORIAS + CLAVES_ARISTA_GE_OPCIONALES
        if es_puente is True or not puente_valido:
            permitidos += CLAVES_PUENTE
        self.campos(a, ruta, CLAVES_ARISTA_GE_OBLIGATORIAS, permitidos)
        id_a = self.identificador(a, ruta)
        nombre = id_a or ruta

        for clave in ("tiempo_pie", "tiempo_moto"):
            self.rango(a, clave, ruta, lambda t: t > 0, "TIEMPO_NO_POSITIVO",
                       f"'{clave}' de la arista '{nombre}' debe ser positivo; se recibió {a.get(clave)!r}.")
        if "tiempo_pie" not in a and "tiempo_moto" not in a:
            self.error("ARISTA_SIN_MEDIO", ruta,
                       f"La arista '{nombre}' de G_E no permite ningún medio: "
                       f"indique tiempo_pie, tiempo_moto o ambos.")

        if es_puente is True:
            for clave in CLAVES_PUENTE:
                if clave not in a:
                    self.error("PUENTE_INCOMPLETO", _hijo(ruta, clave),
                               f"El puente '{nombre}' debe indicar '{clave}'.")
            self.rango(a, "resistencia_max", ruta,
                       lambda r: _es_entero(r) and r > 0, "RESISTENCIA_INVALIDA",
                       f"La resistencia máxima del puente '{nombre}' debe ser un entero positivo; "
                       f"se recibió {a.get('resistencia_max')!r}.")
            self.rango(a, "tiempo_reconstruccion", ruta,
                       lambda t: t > 0, "TIEMPO_NO_POSITIVO",
                       f"'tiempo_reconstruccion' de la arista '{nombre}' debe ser positivo; "
                       f"se recibió {a.get('tiempo_reconstruccion')!r}.")
            self.rango(a, "personas_reconstruccion", ruta,
                       lambda n: _es_entero(n) and n > 0, "PERSONAS_RECONSTRUCCION_INVALIDAS",
                       f"Las personas de reconstrucción del puente '{nombre}' deben ser un entero "
                       f"positivo; se recibió {a.get('personas_reconstruccion')!r}.")

        self.extremos(a, ruta, nombre, ids_vertices, "G_E")
        return id_a

    def grafo_laberinto(self, gm, ruta):
        """Validate G_M. Returns True if it has no error at all (needed for the path check)."""
        antes = len(self.errores)
        if not self.objeto(gm, ruta):
            return False
        self.campos(gm, ruta, CLAVES_GM, CLAVES_GM)
        ids_vertices = set()
        if "vertices" in gm and self.lista(gm["vertices"], _hijo(ruta, "vertices")):
            ids = []
            for i, v in enumerate(gm["vertices"]):
                ruta_v = f"{ruta}.vertices[{i}]"
                if not self.objeto(v, ruta_v):
                    continue
                self.campos(v, ruta_v, CLAVES_VERTICE, CLAVES_VERTICE)
                ids.append((self.identificador(v, ruta_v), i, ruta_v))
                # G_M coordinates only need to be finite (statement, G_M table).
                for c in ("x", "y"):
                    if c in v:
                        self.numero(v[c], _hijo(ruta_v, c))
            ids_vertices = self.unicos(ids, "los vértices de G_M")

        especiales = {}
        for clave in ("entrada", "salida"):
            if clave not in gm:
                continue
            ruta_e = _hijo(ruta, clave)
            valor = gm[clave]
            if not self.tipo(valor, ruta_e, "una cadena", lambda v: isinstance(v, str)):
                continue
            if valor not in ids_vertices:
                self.error("ENTRADA_SALIDA_INEXISTENTE", ruta_e,
                           f"La {clave} '{valor}' no es un vértice de G_M.")
                continue
            especiales[clave] = valor
        if len(especiales) == 2 and especiales["entrada"] == especiales["salida"]:
            self.error("ENTRADA_IGUAL_SALIDA", ruta,
                       f"La entrada y la salida de G_M deben ser distintas "
                       f"(ambas son '{especiales['entrada']}').")

        if "corredores" in gm and self.lista(gm["corredores"], _hijo(ruta, "corredores")):
            ids = []
            for i, c in enumerate(gm["corredores"]):
                ruta_c = f"{ruta}.corredores[{i}]"
                if not self.objeto(c, ruta_c):
                    continue
                self.campos(c, ruta_c, CLAVES_CORREDOR, CLAVES_CORREDOR)
                id_c = self.identificador(c, ruta_c)
                ids.append((id_c, i, ruta_c))
                nombre = id_c or ruta_c
                self.rango(c, "longitud", ruta_c, lambda l: l > 0,
                           "LONGITUD_NO_POSITIVA",
                           f"La longitud del corredor '{nombre}' debe ser positiva; "
                           f"se recibió {c.get('longitud')!r}.")
                self.rango(c, "velocidad", ruta_c, lambda v: v > 0,
                           "VELOCIDAD_NO_POSITIVA",
                           f"La velocidad de '{nombre}' debe ser positiva; "
                           f"se recibió {c.get('velocidad')!r}.")
                self.extremos(c, ruta_c, nombre, ids_vertices, "G_M")
            self.unicos(ids, "los corredores de G_M")
        return len(self.errores) == antes


# ----- construction (only called on error-free data) ------------------------------------


def _props(elemento, excluir):
    return {k: v for k, v in elemento.items() if k not in excluir}


def _construir_ge(datos_ge):
    ge = GrafoElevado()
    for v in datos_ge["vertices"]:
        ge.agregar_vertice(v["id"], v["x"], v["y"], **_props(v, ("id", "x", "y")))
    for a in datos_ge["aristas"]:
        ge.agregar_arista(a["id"], a["u"], a["v"], **_props(a, ("id", "u", "v")))
    return ge


def _construir_gm(datos_gm):
    gm = GrafoLaberinto(datos_gm["entrada"], datos_gm["salida"])
    for v in datos_gm["vertices"]:
        gm.agregar_vertice(v["id"], v["x"], v["y"])
    for c in datos_gm["corredores"]:
        gm.agregar_arista(c["id"], c["u"], c["v"], longitud=c["longitud"], velocidad=c["velocidad"])
    return gm


def _ordenar(errores):
    """Sort by contract phase, keeping file order inside each phase (sorted() is stable)."""
    return tuple(sorted(errores, key=lambda e: e.fase))


def validar_y_construir(datos, nombre_por_defecto=NOMBRE_POR_DEFECTO):
    """Validate a scenario dict and build a NEW EscenarioCargado, or return every error.

    The input dict is never modified, and no object is built unless the data is fully valid.
    """
    v = _Validador()
    if not isinstance(datos, dict):
        v.error("RAIZ_NO_OBJETO", "", "El escenario debe ser un objeto JSON.")
        return ResultadoCarga(None, tuple(v.errores))
    version = datos.get("version")
    if not (_es_entero(version) and version == VERSION_SOPORTADA):
        v.error("VERSION_NO_SOPORTADA", "version",
                f"Versión de escenario no soportada: {version!r}. Se espera {VERSION_SOPORTADA}.")
        return ResultadoCarga(None, tuple(v.errores))

    v.campos(datos, "", CLAVES_RAIZ_OBLIGATORIAS, CLAVES_RAIZ_OBLIGATORIAS + CLAVES_RAIZ_OPCIONALES)
    if "nombre" in datos:
        v.tipo(datos["nombre"], "nombre", "una cadena", lambda n: isinstance(n, str))
    if "parametros" in datos:
        v.parametros(datos["parametros"], "parametros")
    if "recursos" in datos:
        v.recursos(datos["recursos"], "recursos")
    if "convoy" in datos:
        v.convoy(datos["convoy"], "convoy")
    if "grafo_elevado" in datos:
        v.grafo_elevado(datos["grafo_elevado"], "grafo_elevado")

    gm = None
    if "grafo_laberinto" in datos and v.grafo_laberinto(datos["grafo_laberinto"], "grafo_laberinto"):
        # Contract 8.3: the path check only makes sense on an error-free G_M.
        gm = _construir_gm(datos["grafo_laberinto"])
        if not existe_camino(gm, gm.entrada, gm.salida):
            v.error("SIN_CAMINO_ENTRADA_SALIDA", "grafo_laberinto",
                    f"No existe camino en G_M desde la entrada '{gm.entrada}' "
                    f"hasta la salida '{gm.salida}'.")

    if v.errores:
        return ResultadoCarga(None, _ordenar(v.errores))

    ge = _construir_ge(datos["grafo_elevado"])
    escenario = EscenarioCargado(
        nombre=datos.get("nombre") or nombre_por_defecto,
        ge=ge,
        gm=gm,
        maquinas=crear_maquinas(datos["convoy"]),
        presupuesto=Presupuesto(datos["recursos"]["presupuesto"]),
        helicopteros=[
            Helicoptero(h["id"], h["velocidad"], h["costo"], h["usos_max"], ge.base)
            for h in datos["recursos"]["helicopteros"]
        ],
        parametros=dict(datos["parametros"]),
    )
    return ResultadoCarga(escenario, ())


# ----- piece 3: atomic replacement ---------------------------------------------------


class SesionEscenario:
    """Holds the current scenario and swaps it only after a fully valid load.

    The future Escenario facade will own this behaviour; until then the GUI uses it directly.
    """

    def __init__(self):
        self._actual = None

    @property
    def actual(self):
        """The current EscenarioCargado, or None before the first valid load."""
        return self._actual

    def cargar(self, ruta):
        """Load the JSON file at `ruta` (chosen by the user). Returns a Resultado."""
        if not isinstance(ruta, str) or not ruta:
            return Resultado.fallo("No se seleccionó ningún archivo.", ())
        datos, errores = leer_json(ruta)
        if errores:
            return self._rechazo(errores)
        nombre_archivo = os.path.splitext(os.path.basename(ruta))[0]
        return self.cargar_datos(datos, nombre_archivo or NOMBRE_POR_DEFECTO)

    def cargar_datos(self, datos, nombre_por_defecto=NOMBRE_POR_DEFECTO):
        """Load an already parsed dict. Returns a Resultado; datos = scenario or errors."""
        resultado = validar_y_construir(datos, nombre_por_defecto)
        if not resultado.ok:
            return self._rechazo(resultado.errores)
        escenario = resultado.escenario
        self._actual = escenario  # the only state change: one assignment, after full validation
        return Resultado.exito(
            f"Escenario '{escenario.nombre}' cargado: {escenario.ge.num_vertices()} posiciones y "
            f"{escenario.ge.num_aristas()} conexiones en G_E, {escenario.gm.num_vertices()} "
            f"vértices y {escenario.gm.num_aristas()} corredores en G_M, "
            f"{len(escenario.maquinas)} máquinas enemigas.",
            escenario,
        )

    def _rechazo(self, errores):
        conserva = ("Se conserva el escenario anterior." if self._actual is not None
                    else "No hay escenario cargado.")
        cantidad = len(errores)
        texto = "1 error" if cantidad == 1 else f"{cantidad} errores"
        return Resultado.fallo(f"No se cargó el escenario ({texto}). {conserva}", tuple(errores))


def formatear_errores(errores):
    """One line per error ('ruta: mensaje') for the GUI or the console."""
    return "\n".join(str(e) for e in errores)
