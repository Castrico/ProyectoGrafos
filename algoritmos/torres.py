"""Greedy tower selection with the score S(p) (task B5, statement section 4).

    S(p) = C(p) / (1 + D_T(B, p) / D0)

- C(p): total length of the G_M corridors that p watches and that are NOT covered yet.
  p watches a corridor when the Euclidean distance from p to the corridor's midpoint is at
  most p's surveillance radius R_V (contract D-2; a corridor exactly on the border counts).
- D_T(B, p): tree distance from the base (B3).
- Only candidates inside the base component (the MST) can be chosen.

Each iteration picks the highest positive score and marks its corridors as covered. It stops
after K towers or when no candidate adds new coverage. Ties: lower D_T, then lower id
(contract D-3). Every iteration is recorded so the GUI can explain the choice.

Why greedy is not optimal: choosing the best tower now can make later towers useless (they
overlap with it), while two "second best" towers could cover more together. This is a
maximum coverage problem (NP-hard); the greedy rule is a fast, explainable approximation.

Complexity: precomputing the watched corridors costs O(P * C) for P candidates and C
corridors; each of the at most K iterations rescans them, O(P * C). Total O(K * P * C) time,
O(P * C) memory.
"""

import math

# Tolerance for comparing distances and scores computed with floats.
EPSILON = 1e-9


class IteracionTorres:
    """One greedy step: the score of every remaining candidate and the decision taken."""

    __slots__ = ("numero", "puntajes", "elegido", "motivo")

    def __init__(self, numero, puntajes, elegido, motivo):
        self.numero = numero
        self.puntajes = puntajes   # {candidate: (S, C, D_T)}
        self.elegido = elegido     # candidate id or None when the selection stops
        self.motivo = motivo       # Spanish explanation for the GUI log


class SeleccionTorres:
    """Result of the greedy selection."""

    def __init__(self, torres, traza, vigila, cubiertos, longitud_cubierta, longitud_total):
        self.torres = torres                        # chosen ids in selection order
        self.traza = traza                          # [IteracionTorres]
        self.vigila = vigila                        # {candidate: frozenset(corridor ids)}
        self.corredores_vigilados = cubiertos       # frozenset of covered corridor ids
        self.longitud_cubierta = longitud_cubierta
        self.longitud_total = longitud_total

    @property
    def porcentaje_cobertura(self):
        if self.longitud_total == 0:
            return 0.0
        return 100.0 * self.longitud_cubierta / self.longitud_total

    def puntaje_al_elegir(self, torre):
        """(S, C, D_T) of a tower at the iteration in which it was chosen."""
        for it in self.traza:
            if it.elegido == torre:
                return it.puntajes[torre]
        return None


def corredores_vigilados_por(ge, gm, candidato):
    """Corridor ids whose midpoint is within the candidate's R_V. O(C)."""
    v = ge.vertice(candidato)
    radio = v.props["radio_vigilancia"]
    vigilados = set()
    for corredor in gm.aristas():
        mx, my = gm.punto_medio(corredor.id)
        if math.hypot(mx - v.x, my - v.y) <= radio + EPSILON:
            vigilados.add(corredor.id)
    return frozenset(vigilados)


def _es_mejor(puntaje, candidato, mejor):
    """Compare (S, D_T, id) with tolerance on floats: higher S, then lower D_T, then lower id."""
    if mejor is None:
        return True
    (s, _, d), (ms, _, md) = puntaje, mejor[1]
    if s > ms + EPSILON:
        return True
    if s < ms - EPSILON:
        return False
    if d < md - EPSILON:
        return True
    if d > md + EPSILON:
        return False
    return candidato < mejor[0]


def seleccionar_torres(ge, gm, arbol, K, D0):
    """Greedy selection of at most K towers among the candidates of the base component."""
    if K <= 0 or D0 <= 0:
        raise ValueError("K and D0 must be positive")
    longitud = {c.id: c.props["longitud"] for c in gm.aristas()}
    candidatos = [p for p in ge.candidatos() if arbol.contiene(p)]  # sorted by id
    vigila = {p: corredores_vigilados_por(ge, gm, p) for p in candidatos}

    cubiertos = set()
    elegidas = []
    traza = []
    pendientes = list(candidatos)
    while True:
        numero = len(traza) + 1
        if len(elegidas) >= K:
            traza.append(IteracionTorres(numero, {}, None, f"Se alcanzó el máximo K = {K} torres."))
            break
        puntajes = {}
        mejor = None
        for p in pendientes:
            nueva = vigila[p] - cubiertos
            c = sum(longitud[e] for e in nueva)
            d = arbol.dist_arbol[p]
            s = c / (1.0 + d / D0)
            puntajes[p] = (s, c, d)
            if s > EPSILON and _es_mejor((s, c, d), p, mejor):
                mejor = (p, (s, c, d))
        if mejor is None:
            motivo = ("No quedan candidatos en la componente de la base." if not pendientes
                      else "Ninguna posición aporta cobertura nueva (todas tienen S(p) = 0).")
            traza.append(IteracionTorres(numero, puntajes, None, motivo))
            break
        p, (s, c, d) = mejor
        empatados = [q for q in puntajes if q != p and abs(puntajes[q][0] - s) <= EPSILON]
        motivo = f"Se elige {p}: S = {s:.2f} (C = {c:.2f}, D_T = {d:.2f}) es la mayor puntuación"
        if empatados:
            motivo += f"; empate con {', '.join(sorted(empatados))} resuelto por menor D_T y luego por identificador"
        nuevos = sorted(vigila[p] - cubiertos)
        motivo += f". Cubre {', '.join(nuevos)}."
        traza.append(IteracionTorres(numero, puntajes, p, motivo))
        elegidas.append(p)
        cubiertos |= vigila[p]
        pendientes.remove(p)

    return SeleccionTorres(
        elegidas,
        traza,
        vigila,
        frozenset(cubiertos),
        sum(longitud[e] for e in cubiertos),
        sum(longitud.values()),
    )

