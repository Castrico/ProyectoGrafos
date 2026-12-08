"""Drawing of both graphs, towers, coverage, soldiers, helicopters and convoy (tasks E2, E3).

Every function receives the read-only VistaEscenario and only draws: nothing here changes the
game. Positions of moving objects are already interpolated by the facade with the logical
clock, so the animation speed depends on the simulation time, not on the frame rate.
"""

import math

import pygame

from gui import estilo as E
from gui.coordenadas import Transformacion


def transformacion_para(vista):
    puntos = [(v.x, v.y) for v in vista.vertices_ge] + [(v.x, v.y) for v in vista.vertices_gm]
    return Transformacion(puntos, E.MAPA, margen=36)


def _linea_discontinua(sup, color, a, b, ancho=2, tramo=8):
    dx, dy = b[0] - a[0], b[1] - a[1]
    largo = math.hypot(dx, dy)
    if largo == 0:
        return
    n = max(1, int(largo // tramo))
    for i in range(0, n, 2):
        p = (a[0] + dx * i / n, a[1] + dy * i / n)
        q = (a[0] + dx * min(n, i + 1) / n, a[1] + dy * min(n, i + 1) / n)
        pygame.draw.line(sup, color, p, q, ancho)


def _texto(sup, fuente, texto, pos, color=E.TEXTO, centro=False):
    img = fuente.render(texto, True, color)
    rect = img.get_rect()
    if centro:
        rect.center = pos
    else:
        rect.topleft = pos
    # Keep labels inside the map: move them to the other side of the point if needed.
    area = pygame.Rect(E.MAPA)
    if rect.right > area.right - 2:
        rect.right = pos[0] - 22
    if rect.bottom > area.bottom - 2:
        rect.bottom = pos[1] - 4
    sup.blit(img, rect)


def dibujar_mapa(sup, fuentes, vista, tr, capas, seleccion=(), ruta_previa=None, hover=None):
    pygame.draw.rect(sup, E.FONDO_MAPA, E.MAPA)
    sup.set_clip(pygame.Rect(E.MAPA))
    pos_ge = {v.id: tr.a_pantalla(v.x, v.y) for v in vista.vertices_ge}
    pos_gm = {v.id: tr.a_pantalla(v.x, v.y) for v in vista.vertices_gm}
    vertices = {v.id: v for v in vista.vertices_ge}

    # ----- coverage radii (below everything) ---------------------------------
    if capas.get("cobertura"):
        for v in vista.vertices_ge:
            if v.es_torre:
                pygame.draw.circle(sup, E.RADIO_VIGILANCIA, pos_ge[v.id], tr.longitud(v.radio_vigilancia), 1)
    if capas.get("alcances"):
        for t in vista.torres:
            centro = pos_ge[t.id]
            for _, tipo, alcance in t.alcances:
                pygame.draw.circle(sup, E.SOLDADO.get(tipo, E.ALCANCE), centro, tr.longitud(alcance), 1)

    # ----- G_M: corridors, planned convoy route, entrance and exit ---------------
    for c in vista.corredores:
        color = E.CORREDOR_VIGILADO if (capas.get("cobertura") and c.vigilado) else E.CORREDOR
        pygame.draw.line(sup, color, pos_gm[c.u], pos_gm[c.v], 6 if c.vigilado and capas.get("cobertura") else 4)
    ruta = vista.convoy_ruta
    for a, b in zip(ruta, ruta[1:]):
        _linea_discontinua(sup, E.RUTA_CONVOY, pos_gm[a], pos_gm[b], 2, 10)
    for vid, color, etiqueta in ((vista.entrada, E.ENTRADA, "Entrada"), (vista.salida, E.SALIDA, "Salida")):
        pygame.draw.circle(sup, color, pos_gm[vid], 7)
        _texto(sup, fuentes["chica"], f"{etiqueta} {vid}", (pos_gm[vid][0] + 9, pos_gm[vid][1] + 6), color)
    for v in vista.vertices_gm:
        if v.id not in (vista.entrada, vista.salida):
            pygame.draw.circle(sup, E.CORREDOR, pos_gm[v.id], 3)

    # ----- G_E: edges, MST, bridges ----------------------------------------------
    for a in vista.aristas_ge:
        p, q = pos_ge[a.u], pos_ge[a.v]
        if a.es_puente:
            color = {"destruido": E.PUENTE_DESTRUIDO, "reconstruyendo": E.PUENTE_RECONSTRUYENDO}.get(
                a.estado_puente, E.PUENTE)
            if a.habilitada:
                pygame.draw.line(sup, color, p, q, 4)
            else:
                _linea_discontinua(sup, color, p, q, 3)
            medio = ((p[0] + q[0]) // 2, (p[1] + q[1]) // 2)
            _texto(sup, fuentes["chica"], f"{a.resistencia}/{a.resistencia_max}", medio, color, centro=True)
        elif not a.habilitada:
            _linea_discontinua(sup, E.INHABILITADA, p, q, 2)
        else:
            pygame.draw.line(sup, E.ARISTA, p, q, 2)
        if capas.get("mst") and a.en_mst:
            pygame.draw.line(sup, E.ARISTA_MST, p, q, 1 if a.es_puente else 3)
        if a.tiempo_moto is None:  # walking only: small mark in the middle
            m = ((p[0] + q[0]) // 2, (p[1] + q[1]) // 2)
            pygame.draw.circle(sup, E.TEXTO_SUAVE, m, 2)

    if ruta_previa is not None:
        for a, b in zip(ruta_previa, ruta_previa[1:]):
            pygame.draw.line(sup, E.RUTA_PREVIA, pos_ge[a], pos_ge[b], 3)

    # ----- G_E: positions ----------------------------------------------------------
    torres = {t.id: t for t in vista.torres}
    for v in vista.vertices_ge:
        x, y = pos_ge[v.id]
        if v.tipo == "base":
            pygame.draw.rect(sup, E.BASE, (x - 9, y - 9, 18, 18))
        elif v.tipo == "helipuerto":
            pygame.draw.circle(sup, E.HELIPUERTO, (x, y), 9, 2)
            _texto(sup, fuentes["chica"], "H", (x, y), E.HELIPUERTO, centro=True)
        elif v.tipo == "candidato":
            if v.es_torre:
                pygame.draw.polygon(sup, E.TORRE, [(x, y - 12), (x - 10, y + 8), (x + 10, y + 8)])
            else:
                pygame.draw.circle(sup, E.CANDIDATO, (x, y), 6, 2)
        else:
            pygame.draw.circle(sup, E.TRANSITO, (x, y), 4)
        etiqueta = v.id
        if v.id in torres:
            t = torres[v.id]
            etiqueta += f" {len(t.ocupantes)}/3" + (f" +{t.reservas}" if t.reservas else "")
        color = E.RUTA_PREVIA if v.id == hover else E.TEXTO
        _texto(sup, fuentes["chica"], etiqueta, (x + 11, y - 18), color)

    # ----- soldiers (grouped around their vertex when standing) ---------------------
    en_vertice = {}
    for s in vista.soldados:
        if s.destino is None:  # standing, or waiting for the helicopter at the pickup
            en_vertice.setdefault(s.posicion, []).append(s)
    for posicion, grupo in en_vertice.items():
        cx, cy = pos_ge[posicion]
        for i, s in enumerate(grupo):
            ang = 2 * math.pi * i / max(1, len(grupo)) + math.pi / 2
            _soldado(sup, s, (cx + round(16 * math.cos(ang)), cy + round(16 * math.sin(ang))), s.id in seleccion)
    for s in vista.soldados:
        if s.destino is not None and s.estado != "en_vuelo":
            _soldado(sup, s, tr.a_pantalla(s.x, s.y), s.id in seleccion)

    # ----- helicopters ---------------------------------------------------------------
    for h in vista.helicopteros:
        x, y = tr.a_pantalla(h.x, h.y)
        color = E.HELICOPTERO if h.estado == "en_vuelo" else E.TEXTO_SUAVE
        pygame.draw.polygon(sup, color, [(x, y - 9), (x - 9, y + 7), (x + 9, y + 7)], 0 if h.estado == "en_vuelo" else 2)
        a_bordo = sum(1 for s in vista.soldados if s.estado == "en_vuelo" and s.destino is not None
                      and abs(s.x - h.x) < 1e-6 and abs(s.y - h.y) < 1e-6)
        _texto(sup, fuentes["chica"], h.id + (f" ({a_bordo})" if a_bordo else ""), (x + 10, y + 2), color)

    # ----- convoy --------------------------------------------------------------------
    vivas = sum(1 for m in vista.maquinas if m.viva)
    if vivas:
        cx, cy = tr.a_pantalla(*vista.convoy_xy)
        pygame.draw.circle(sup, E.CONVOY, (cx, cy), 11)
        _texto(sup, fuentes["normal"], str(vivas), (cx, cy), (255, 255, 255), centro=True)
    sup.set_clip(None)
    return pos_ge


def _soldado(sup, s, pos, seleccionado):
    color = E.SOLDADO.get(s.tipo, E.TEXTO)
    pygame.draw.circle(sup, color, pos, 6)
    if s.estado == "detenido":
        pygame.draw.circle(sup, E.ERROR, pos, 9, 2)
    if seleccionado:
        pygame.draw.circle(sup, (255, 255, 255), pos, 9, 2)
