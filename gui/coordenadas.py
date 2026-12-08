"""World <-> screen conversion (task E1). Pure Python: no pygame, so it is unit tested.

The scenario coordinates are abstract distance units (the same unit as the ranges and R_V,
contract section 0). The map area of the window is a rectangle in pixels. One uniform scale
keeps proportions (a circle of radius R stays a circle) and the drawing is centred with a
margin. The y axis keeps the screen orientation: larger y is drawn lower.
"""


class Transformacion:
    def __init__(self, puntos, area, margen=30):
        """
        puntos -- iterable of (x, y) world points that must be visible (both graphs).
        area   -- (left, top, width, height) of the map area in pixels.
        margen -- free pixels kept on every side.
        """
        puntos = list(puntos)
        if not puntos:
            puntos = [(0.0, 0.0)]
        xs = [p[0] for p in puntos]
        ys = [p[1] for p in puntos]
        self.min_x, self.max_x = min(xs), max(xs)
        self.min_y, self.max_y = min(ys), max(ys)
        izquierda, arriba, ancho, alto = area
        util_w = max(1.0, ancho - 2 * margen)
        util_h = max(1.0, alto - 2 * margen)
        rango_x = self.max_x - self.min_x
        rango_y = self.max_y - self.min_y
        candidatos = []
        if rango_x > 0:
            candidatos.append(util_w / rango_x)
        if rango_y > 0:
            candidatos.append(util_h / rango_y)
        # A single point (or a line) still gets a usable scale.
        self.escala = min(candidatos) if candidatos else 1.0
        # Centre the drawing inside the area.
        self.offset_x = izquierda + margen + (util_w - rango_x * self.escala) / 2.0
        self.offset_y = arriba + margen + (util_h - rango_y * self.escala) / 2.0

    def a_pantalla(self, x, y):
        """World point -> integer pixel."""
        return (round(self.offset_x + (x - self.min_x) * self.escala),
                round(self.offset_y + (y - self.min_y) * self.escala))

    def a_mundo(self, px, py):
        """Pixel -> world point (inverse of a_pantalla up to rounding)."""
        return (self.min_x + (px - self.offset_x) / self.escala,
                self.min_y + (py - self.offset_y) / self.escala)

    def longitud(self, distancia):
        """World distance -> pixels (for radii)."""
        return max(1, round(distancia * self.escala))


def mas_cercano(puntos, px, py, radio_px):
    """Id of the nearest (id, sx, sy) screen point within radio_px of (px, py), or None.

    Ties are resolved by id, the same rule used everywhere else in the project.
    """
    mejor = None
    for id_p, sx, sy in puntos:
        d2 = (sx - px) ** 2 + (sy - py) ** 2
        if d2 > radio_px * radio_px:
            continue
        clave = (d2, id_p)
        if mejor is None or clave < mejor:
            mejor = clave
    return None if mejor is None else mejor[1]


def partir_texto(texto, max_caracteres):
    """Split a log line into pieces of at most max_caracteres, breaking at spaces."""
    if max_caracteres <= 0:
        return [texto]
    lineas, actual = [], ""
    for palabra in texto.split(" "):
        while len(palabra) > max_caracteres:  # very long word: cut it
            if actual:
                lineas.append(actual)
                actual = ""
            lineas.append(palabra[:max_caracteres])
            palabra = palabra[max_caracteres:]
        candidato = palabra if not actual else actual + " " + palabra
        if len(candidato) <= max_caracteres:
            actual = candidato
        else:
            lineas.append(actual)
            actual = palabra
    if actual or not lineas:
        lineas.append(actual)
    return lineas
