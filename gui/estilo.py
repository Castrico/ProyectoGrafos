"""Colours, sizes and layout of the window (task E1). Plain constants, no pygame import."""

ANCHO, ALTO = 1280, 800
BARRA = (0, 0, ANCHO, 44)                 # top button bar
MAPA = (0, 44, 880, 556)                  # map area
BITACORA = (0, 600, 880, 200)             # log
PANEL = (880, 44, 400, 756)               # right panel
FPS = 60
VELOCIDADES = (0.5, 1.0, 2.0, 4.0, 8.0)

FONDO = (24, 27, 33)
FONDO_MAPA = (32, 36, 44)
FONDO_PANEL = (40, 44, 54)
BORDE = (70, 76, 90)
TEXTO = (230, 232, 236)
TEXTO_SUAVE = (150, 156, 170)
OK = (110, 200, 120)
ERROR = (240, 110, 100)
AVISO = (240, 190, 90)

BOTON = (62, 68, 84)
BOTON_ACTIVO = (70, 120, 190)
BOTON_INACTIVO = (48, 52, 62)

# G_M (maze)
CORREDOR = (95, 100, 112)
CORREDOR_VIGILADO = (90, 170, 230)
RUTA_CONVOY = (240, 120, 90)
CONVOY = (225, 60, 60)
ENTRADA = (235, 200, 80)
SALIDA = (235, 90, 200)

# G_E (elevated network)
ARISTA = (85, 92, 70)
ARISTA_MST = (130, 210, 110)
PUENTE = (200, 150, 80)
PUENTE_DESTRUIDO = (230, 70, 60)
PUENTE_RECONSTRUYENDO = (240, 170, 60)
INHABILITADA = (120, 60, 60)
RUTA_PREVIA = (255, 255, 140)

BASE = (240, 210, 90)
CANDIDATO = (150, 150, 165)
TORRE = (240, 240, 250)
TRANSITO = (120, 120, 130)
HELIPUERTO = (120, 200, 220)
RADIO_VIGILANCIA = (90, 170, 230)
ALCANCE = (230, 90, 90)

SOLDADO = {"infanteria": (110, 200, 120), "francotirador": (100, 160, 240), "artillero": (200, 120, 230)}
HELICOPTERO = (120, 220, 230)

CATEGORIA = {
    "sistema": TEXTO_SUAVE,
    "planificacion": (150, 210, 140),
    "compra": (210, 210, 140),
    "traslado": (140, 200, 230),
    "helicoptero": (120, 220, 230),
    "convoy": (240, 150, 120),
    "combate": (240, 110, 110),
    "puente": (230, 180, 90),
    "fin": (255, 255, 255),
}
