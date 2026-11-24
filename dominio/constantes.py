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
