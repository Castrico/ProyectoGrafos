"""Fixed rules taken from the project statement.

These values are NOT read from the scenario JSON (see docs/CONTRATO_JSON.md, section 6):
the statement defines them as rules, so every scenario plays with the same ones.
Only the constants needed so far are defined here; each task adds the ones it uses.
"""

# Purchase cost of each defensive unit type (statement, section 5).
COSTO_SOLDADO = {
    "infanteria": 100,
    "francotirador": 300,
    "artillero": 500,
}

# Valid soldier types, in the order the statement lists them.
TIPOS_SOLDADO = ("infanteria", "francotirador", "artillero")

# Generated IDs use a zero-padded number so that string order matches numeric order
# ("S-002" < "S-010"), which the statement's tie-breaks "by identifier" rely on.
DIGITOS_ID = 3

# Prefix of generated soldier IDs (S-001, S-002, ...).
PREFIJO_SOLDADO = "S"

# ----- Combat, convoy and time rules (Samuel: C1-C5, A4) ---------------------

# Defensive units (statement, section 5): damage per attack, base range (distance units)
# and attack frequency (attacks per second).
DANO_SOLDADO = {"infanteria": 10, "francotirador": 50, "artillero": 100}
ALCANCE_BASE = {"infanteria": 5, "francotirador": 20, "artillero": 15}
FRECUENCIA_ATAQUE = {"infanteria": 1.0, "francotirador": 0.5, "artillero": 0.2}
# Types that hit every machine in range instead of a single target.
TIPOS_ATAQUE_AREA = ("artillero",)

# Maximum soldiers in one tower (present + confirmed reservations), sections 5 and 11.
CAPACIDAD_TORRE = 3

# Enemy machines (statement, section 6): JSON key -> (ID prefix, max HP, reward).
TIPOS_MAQUINA = {
    "tanques": ("TQ", 200, 150),
    "camiones": ("CA", 100, 100),
    "robots": ("RB", 50, 50),
}
# Order used to generate machine IDs: TQ-001..., then CA-001..., then RB-001...
ORDEN_TIPOS_MAQUINA = ("tanques", "camiones", "robots")

# Logical clock (section 11).
DURACION_MAXIMA = 300.0
# Tolerance when comparing float times (e.g. 0.1 * 3 != 0.3 exactly).
EPSILON_TIEMPO = 1e-9

# Bridges (section 8): each motorbike that finishes crossing removes this much strength.
DESGASTE_MOTO_PUENTE = 1

# ----- Soldier transport (Yeferson: D3, D4) ----------------------------------

# Soldiers per ground operation (section 7) and per helicopter flight (section 9).
MAX_SOLDADOS_PIE = 1
MAX_SOLDADOS_MOTO = 2
MAX_SOLDADOS_HELICOPTERO = 4
