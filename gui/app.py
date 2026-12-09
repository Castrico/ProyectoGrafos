"""Pygame application: main loop, input, panels and log (tasks E1, E4).

Architecture
------------
- The GUI keeps only presentation state (selection, chosen means, visible layers, speed,
  scroll). The game state lives in simulacion.escenario.Escenario and is changed ONLY through
  its methods (comprar_soldado, ordenar_traslado, ordenar_vuelo, planificar, avanzar).
- Every frame: process input -> advance the logical clock by (real dt x speed) when running ->
  take a fresh read-only vista() -> draw.
- Buttons are "immediate mode": each frame registers the clickable zones it drew; the next
  click is checked against them.

How to give orders: select soldiers in the right panel (or click a position on the map with
no selection to take every free soldier standing there), choose the means (on foot, moto or
a helicopter) and click the destination position on the map. Right click clears the selection.
"""

import os
import sys

import pygame

from gui import estilo as E
from gui.coordenadas import mas_cercano, partir_texto
from gui.mapa import dibujar_mapa, transformacion_para
from simulacion.carga import formatear_errores
from simulacion.escenario import Escenario

MEDIOS = ("pie", "moto", "helicoptero")
NOMBRE_MEDIO = {"pie": "A pie", "moto": "Moto", "helicoptero": "Helicóptero"}
MAX_POR_MEDIO = {"pie": 1, "moto": 2, "helicoptero": 4}


class Zona:
    __slots__ = ("rect", "accion")

    def __init__(self, rect, accion):
        self.rect = pygame.Rect(rect)
        self.accion = accion


class Aplicacion:
    def __init__(self, ruta_inicial=None):
        pygame.init()
        pygame.display.set_caption("La derrota del dictador General P. Tardo")
        self.pantalla = pygame.display.set_mode((E.ANCHO, E.ALTO))
        self.reloj = pygame.time.Clock()
        self.fuentes = {
            "chica": pygame.font.Font(None, 17),
            "normal": pygame.font.Font(None, 20),
            "titulo": pygame.font.Font(None, 26),
            "grande": pygame.font.Font(None, 40),
        }
        self.escenario = None
        self.tr = None
        self.corriendo = False
        self.indice_velocidad = 1
        self.seleccion = []
        self.medio = "pie"
        self.heli = None
        self.capas = {"mst": True, "cobertura": True, "alcances": True}
        self.ver_puntajes = False   # scores panel S(p) over the map
        self.mensaje = ("Cargue un escenario JSON para comenzar (botón 'Cargar' o tecla L).", E.TEXTO_SUAVE)
        self.lineas_extra = []      # load errors shown in the log when there is no scenario
        self.scroll_log = 0
        self.scroll_soldados = 0
        self.zonas = []
        self.hover = None
        self.dialogo = None         # in-window file dialog state when tkinter is missing
        self._inicio_dialogo = 0
        self.activa = True
        if ruta_inicial:
            self.cargar(ruta_inicial)

    # ----- scenario -----------------------------------------------------------------

    def cargar(self, ruta):
        r = Escenario.desde_archivo(ruta)
        if not r.ok:
            # Atomic load: the previous scenario (if any) stays untouched.
            self.mensaje = (r.mensaje + (" Se conserva el escenario anterior." if self.escenario else ""), E.ERROR)
            self.lineas_extra = [("error", linea) for linea in formatear_errores(r.datos).splitlines()]
            return False
        self.escenario = r.datos
        self.tr = transformacion_para(self.escenario.vista())
        self.corriendo = False
        self.seleccion = []
        self.lineas_extra = []
        self.scroll_log = 0
        self.heli = next(iter(sorted(self.escenario.helicopteros)), None)
        self.mensaje = (r.mensaje + " Pulse 'Planificar' (P) para calcular el MST y las torres.", E.OK)
        return True

    def pedir_archivo(self):
        try:
            from gui.selector_archivo import pedir_ruta_json
            ruta = pedir_ruta_json(os.getcwd())
        except Exception:  # no tkinter (or no display for it): use the in-window dialog
            self.abrir_dialogo()
            return
        if ruta:
            self.cargar(ruta)

    def abrir_dialogo(self):
        encontrados = []
        for raiz, carpetas, archivos in os.walk(os.getcwd()):
            carpetas[:] = [c for c in sorted(carpetas) if not c.startswith(".") and c not in ("venv", "__pycache__")]
            if raiz.count(os.sep) - os.getcwd().count(os.sep) > 2:
                continue
            encontrados += [os.path.relpath(os.path.join(raiz, a)) for a in sorted(archivos) if a.endswith(".json")]
        self.dialogo = {"texto": "", "archivos": encontrados[:14]}

    def planificar(self):
        if self.escenario is None:
            return
        r = self.escenario.planificar()
        self._resultado(r)

    def _resultado(self, r):
        self.mensaje = (r.mensaje, E.OK if r.ok else E.ERROR)
        self.scroll_log = 0
        return r.ok

    # ----- orders --------------------------------------------------------------------

    def comprar(self, tipo):
        if self.escenario:
            self._resultado(self.escenario.comprar_soldado(tipo))

    def alternar_soldado(self, id_s):
        if id_s in self.seleccion:
            self.seleccion.remove(id_s)
        else:
            self.seleccion.append(id_s)

    def clic_en_mapa(self, vertice):
        e = self.escenario
        if not self.seleccion:
            libres = [s.id for s in e.vista().soldados if s.posicion == vertice and s.estado == "en_posicion"]
            self.seleccion = libres[:MAX_POR_MEDIO[self.medio]]
            if not self.seleccion:
                self.mensaje = (f"No hay soldados libres en {vertice}.", E.AVISO)
            return
        if self.medio == "helicoptero":
            if self.heli is None:
                self.mensaje = ("El escenario no tiene helicópteros.", E.ERROR)
                return
            r = e.ordenar_vuelo(self.heli, list(self.seleccion), vertice)
        else:
            r = e.ordenar_traslado(list(self.seleccion), vertice, self.medio)
        if self._resultado(r):
            self.seleccion = []

    def ruta_previa(self):
        """Route preview from the first selected soldier to the hovered position."""
        if not (self.escenario and self.escenario.planificado and self.seleccion and self.hover):
            return None
        soldado = self.escenario.soldados.get(self.seleccion[0])
        if soldado is None or soldado.posicion == self.hover:
            return None
        if self.medio == "helicoptero":
            return [soldado.posicion, self.hover]
        r = self.escenario.consultar_ruta(soldado.posicion, self.hover, self.medio)
        return r.datos.vertices if r.ok else None

    # ----- loop -----------------------------------------------------------------------

    def ejecutar(self, max_cuadros=None):
        cuadros = 0
        while self.activa:
            dt = self.reloj.tick(E.FPS) / 1000.0
            for evento in pygame.event.get():
                self.manejar(evento)
            self.actualizar(dt)
            self.dibujar()
            pygame.display.flip()
            cuadros += 1
            if max_cuadros is not None and cuadros >= max_cuadros:
                break
        pygame.quit()

    def actualizar(self, dt):
        e = self.escenario
        if e and e.planificado and self.corriendo and not e.motor.terminado:
            # Real time x speed: the logical clock does not depend on the frame rate.
            nuevos = e.avanzar(min(dt, 0.25) * E.VELOCIDADES[self.indice_velocidad])
            if nuevos and self.scroll_log:
                self.scroll_log += sum(1 for _ in nuevos)
            if e.motor.terminado:
                self.corriendo = False
                self.seleccion = []
                self.mensaje = (e.resultado().mensaje, E.OK if "Victoria" in e.resultado().mensaje else E.ERROR)
        # Selected soldiers that started moving cannot be ordered again: drop them.
        if e:
            self.seleccion = [i for i in self.seleccion if i in e.soldados and not e.soldados[i].en_transito]

    def manejar(self, ev):
        if ev.type == pygame.QUIT:
            self.activa = False
            return
        if self.dialogo is not None:
            self._manejar_dialogo(ev)
            return
        if ev.type == pygame.KEYDOWN:
            teclas = {
                pygame.K_l: self.pedir_archivo,
                pygame.K_p: self.planificar,
                pygame.K_SPACE: self.alternar_pausa,
                pygame.K_m: lambda: self._capa("mst"),
                pygame.K_c: lambda: self._capa("cobertura"),
                pygame.K_a: lambda: self._capa("alcances"),
                pygame.K_1: lambda: self.comprar("infanteria"),
                pygame.K_2: lambda: self.comprar("francotirador"),
                pygame.K_3: lambda: self.comprar("artillero"),
                pygame.K_s: self.alternar_puntajes,
                pygame.K_ESCAPE: self._escape,
                pygame.K_PLUS: lambda: self._velocidad(1),
                pygame.K_KP_PLUS: lambda: self._velocidad(1),
                pygame.K_MINUS: lambda: self._velocidad(-1),
                pygame.K_KP_MINUS: lambda: self._velocidad(-1),
            }
            if ev.key in teclas:
                teclas[ev.key]()
        elif ev.type == pygame.MOUSEMOTION:
            self.hover = self._vertice_en(ev.pos)
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for zona in reversed(self.zonas):
                if zona.rect.collidepoint(ev.pos):
                    zona.accion()
                    return
            if self.ver_puntajes and pygame.Rect(E.MAPA).collidepoint(ev.pos):
                return  # the panel covers the map: no orders through it
            vertice = self._vertice_en(ev.pos)
            if vertice and self.escenario and self.escenario.planificado:
                self.clic_en_mapa(vertice)
            elif vertice and self.escenario:
                self.mensaje = ("Primero planifique el escenario (P).", E.AVISO)
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 3:
            self.seleccion = []
        elif ev.type == pygame.MOUSEWHEEL:
            x, y = pygame.mouse.get_pos()
            if pygame.Rect(E.BITACORA).collidepoint(x, y):
                self.scroll_log = max(0, self.scroll_log + ev.y * 3)
            elif pygame.Rect(E.PANEL).collidepoint(x, y):
                self.scroll_soldados = max(0, self.scroll_soldados - ev.y)

    def _manejar_dialogo(self, ev):
        d = self.dialogo
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_ESCAPE:
                self.dialogo = None
            elif ev.key == pygame.K_RETURN:
                ruta, self.dialogo = d["texto"].strip(), None
                if ruta:
                    self.cargar(ruta)
            elif ev.key == pygame.K_BACKSPACE:
                d["texto"] = d["texto"][:-1]
            elif ev.unicode and ev.unicode.isprintable():
                d["texto"] += ev.unicode
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for zona in reversed(self.zonas[self._inicio_dialogo:]):
                if zona.rect.collidepoint(ev.pos):
                    zona.accion()
                    return

    def alternar_pausa(self):
        if self.escenario is None:
            return
        if not self.escenario.planificado:
            self.planificar()
        if self.escenario.motor.terminado:
            return
        self.corriendo = not self.corriendo

    def alternar_puntajes(self):
        if self.escenario is None or not self.escenario.planificado:
            self.mensaje = ("Planifique primero (P) para ver los puntajes S(p).", E.AVISO)
            return
        self.ver_puntajes = not self.ver_puntajes

    def _escape(self):
        if self.ver_puntajes:
            self.ver_puntajes = False
        else:
            self.seleccion = []

    def _capa(self, nombre):
        self.capas[nombre] = not self.capas[nombre]

    def _velocidad(self, paso):
        self.indice_velocidad = min(len(E.VELOCIDADES) - 1, max(0, self.indice_velocidad + paso))

    def _vertice_en(self, pos):
        if not (self.escenario and self.tr and pygame.Rect(E.MAPA).collidepoint(pos)):
            return None
        puntos = [(v.id, *self.tr.a_pantalla(v.x, v.y)) for v in self.escenario.ge.vertices()]
        return mas_cercano(puntos, pos[0], pos[1], 16)

    # ----- drawing ----------------------------------------------------------------------

    def dibujar(self):
        self.zonas = []
        sup = self.pantalla
        sup.fill(E.FONDO)
        vista = self.escenario.vista() if self.escenario else None
        if vista:
            dibujar_mapa(sup, self.fuentes, vista, self.tr, self.capas, self.seleccion,
                         self.ruta_previa(), self.hover)
            self._leyenda(vista)
            if self.ver_puntajes and vista.planificacion is not None:
                self._puntajes(vista.planificacion)
        else:
            pygame.draw.rect(sup, E.FONDO_MAPA, E.MAPA)
            self._texto("Sin escenario cargado", (E.MAPA[2] // 2, E.MAPA[1] + E.MAPA[3] // 2),
                        "grande", E.TEXTO_SUAVE, centro=True)
        self._barra(vista)
        self._panel(vista)
        self._bitacora()
        if vista and vista.resultado is not None:
            self._resultado_final(vista)
        if self.dialogo is not None:
            self._inicio_dialogo = len(self.zonas)  # only the dialog's own buttons are clickable
            self._dialogo()

    def _texto(self, texto, pos, fuente="normal", color=E.TEXTO, centro=False):
        img = self.fuentes[fuente].render(texto, True, color)
        rect = img.get_rect(center=pos) if centro else img.get_rect(topleft=pos)
        self.pantalla.blit(img, rect)
        return rect

    def _boton(self, rect, texto, accion, activo=True, resaltado=False):
        color = E.BOTON_ACTIVO if resaltado else (E.BOTON if activo else E.BOTON_INACTIVO)
        pygame.draw.rect(self.pantalla, color, rect, border_radius=5)
        pygame.draw.rect(self.pantalla, E.BORDE, rect, 1, border_radius=5)
        r = pygame.Rect(rect)
        self._texto(texto, r.center, "normal", E.TEXTO if activo else E.TEXTO_SUAVE, centro=True)
        if activo:
            self.zonas.append(Zona(rect, accion))

    def _barra(self, vista):
        pygame.draw.rect(self.pantalla, E.FONDO_PANEL, E.BARRA)
        hay = self.escenario is not None
        plan = bool(vista and vista.planificado)
        fin = bool(vista and vista.terminado)
        x = 8
        for texto, accion, activo, resaltado, ancho in (
            ("Cargar (L)", self.pedir_archivo, True, False, 100),
            ("Planificar (P)", self.planificar, hay and not plan, False, 120),
            ("Pausa (Esp)" if self.corriendo else "Iniciar (Esp)", self.alternar_pausa, hay and not fin, self.corriendo, 120),
            ("-", lambda: self._velocidad(-1), hay, False, 28),
            (f"x{E.VELOCIDADES[self.indice_velocidad]:g}", lambda: None, hay, False, 50),
            ("+", lambda: self._velocidad(1), hay, False, 28),
            ("MST (M)", lambda: self._capa("mst"), hay, self.capas["mst"], 84),
            ("Cobertura (C)", lambda: self._capa("cobertura"), hay, self.capas["cobertura"], 116),
            ("Alcances (A)", lambda: self._capa("alcances"), hay, self.capas["alcances"], 108),
            ("Puntajes (S)", self.alternar_puntajes, plan, self.ver_puntajes, 108),
        ):
            self._boton((x, 8, ancho, 28), texto, accion, activo, resaltado)
            x += ancho + 6
        if vista:
            tiempo = f"t = {vista.tiempo:.1f} s / 300 s"
            ancho_libre = E.ANCHO - x - 24 - self.fuentes["normal"].size(tiempo)[0]
            nombre = vista.nombre
            while nombre and self.fuentes["normal"].size(nombre + "…  ")[0] > ancho_libre:
                nombre = nombre[:-1]
            if nombre != vista.nombre:
                nombre += "…"
            self._texto(f"{nombre}  {tiempo}", (x + 8, 14), "normal")

    def _leyenda(self, vista):
        x, y = E.MAPA[0] + 8, E.MAPA[1] + 6
        partes = [("Base", E.BASE), ("Torre", E.TORRE), ("Candidato", E.CANDIDATO), ("Helipuerto", E.HELIPUERTO),
                  ("MST", E.ARISTA_MST), ("Puente", E.PUENTE), ("Corredor vigilado", E.CORREDOR_VIGILADO),
                  ("Ruta convoy", E.RUTA_CONVOY)]
        for texto, color in partes:
            pygame.draw.circle(self.pantalla, color, (x + 5, y + 7), 5)
            x = self._texto(texto, (x + 13, y), "chica", E.TEXTO_SUAVE).right + 12

    def _panel(self, vista):
        sup = self.pantalla
        px, py, pw, ph = E.PANEL
        pygame.draw.rect(sup, E.FONDO_PANEL, E.PANEL)
        x, y = px + 12, py + 8
        texto, color = self.mensaje
        for linea in partir_texto(texto, 52)[:4]:
            self._texto(linea, (x, y), "chica", color)
            y += 16
        y = py + 74
        if vista is None:
            return
        ind = self.escenario.indicadores()
        self._texto("Indicadores", (x, y), "titulo")
        y += 24
        filas = [
            f"Presupuesto: {ind['presupuesto_disponible']} disponible, {ind['presupuesto_reservado']} reservado",
            f"Máquinas: {ind['maquinas_vivas']} vivas, {ind['maquinas_destruidas']} destruidas",
            f"Torres: {', '.join(ind['torres']) or '-'}  (cobertura {ind['cobertura']:.1f}%)",
            "Helicópteros: " + (", ".join(f"{h} {u} uso(s)" for h, u in ind["usos_helicopteros"].items()) or "ninguno"),
        ]
        for fila in filas:
            self._texto(fila, (x, y), "chica")
            y += 17
        # machines with HP bars
        for m in vista.maquinas:
            self._texto(m.id, (x, y), "chica", E.TEXTO if m.viva else E.TEXTO_SUAVE)
            barra = pygame.Rect(x + 60, y + 3, 200, 9)
            pygame.draw.rect(sup, E.BOTON_INACTIVO, barra)
            frac = m.resistencia / m.resistencia_max if m.resistencia_max else 0
            pygame.draw.rect(sup, E.CONVOY if m.viva else E.TEXTO_SUAVE, (barra.x, barra.y, round(200 * frac), 9))
            self._texto(f"{m.resistencia}/{m.resistencia_max}", (x + 268, y), "chica", E.TEXTO_SUAVE)
            y += 15
        y += 8

        plan, fin = vista.planificado, vista.terminado
        self._texto("Comprar soldados", (x, y), "titulo")
        y += 24
        for i, (tipo, costo) in enumerate((("infanteria", 100), ("francotirador", 300), ("artillero", 500))):
            self._boton((x + i * 126, y, 120, 26), f"{i + 1}) {tipo[:5].capitalize()}. {costo}",
                        lambda t=tipo: self.comprar(t), plan and not fin)
        y += 36

        self._texto("Medio de transporte", (x, y), "titulo")
        y += 24
        for i, medio in enumerate(MEDIOS):
            self._boton((x + i * 126, y, 120, 26), NOMBRE_MEDIO[medio], lambda m=medio: setattr(self, "medio", m),
                        plan and not fin, self.medio == medio)
        y += 32
        if self.medio == "helicoptero":
            for i, h in enumerate(sorted(self.escenario.helicopteros)):
                self._boton((x + (i % 3) * 126, y + (i // 3) * 30, 120, 26), h, lambda hh=h: setattr(self, "heli", hh),
                            plan and not fin, self.heli == h)
            y += 30 * ((len(self.escenario.helicopteros) + 2) // 3)
        self._texto(f"Seleccionados ({len(self.seleccion)}/{MAX_POR_MEDIO[self.medio]}): "
                    f"{', '.join(self.seleccion) or '-'}", (x, y), "chica", E.RUTA_PREVIA)
        y += 16
        self._texto("Clic en un soldado de la lista o en una posición; luego clic en el destino.",
                    (x, y), "chica", E.TEXTO_SUAVE)
        y += 20

        self._texto("Soldados", (x, y), "titulo")
        y += 24
        filas_max = max(1, (py + ph - 10 - y) // 22)
        soldados = vista.soldados
        self.scroll_soldados = min(self.scroll_soldados, max(0, len(soldados) - filas_max))
        for s in soldados[self.scroll_soldados:self.scroll_soldados + filas_max]:
            estado = {"en_posicion": "", "en_camino": f" -> {s.destino}", "detenido": " DETENIDO",
                      "en_vuelo": " en vuelo"}.get(s.estado, s.estado)
            texto = f"{s.id} {s.tipo:<13} en {s.posicion}{estado}"
            libre = s.estado == "en_posicion" and plan and not fin
            self._boton((x, y, pw - 24, 20), "", lambda i=s.id: self.alternar_soldado(i), libre, s.id in self.seleccion)
            pygame.draw.circle(sup, E.SOLDADO.get(s.tipo, E.TEXTO), (x + 10, y + 10), 5)
            self._texto(texto, (x + 20, y + 3), "chica", E.TEXTO if libre else E.TEXTO_SUAVE)
            y += 22
        if len(soldados) > filas_max:
            self._texto(f"(rueda del ratón: {self.scroll_soldados + 1}-"
                        f"{min(len(soldados), self.scroll_soldados + filas_max)} de {len(soldados)})",
                        (x, py + ph - 18), "chica", E.TEXTO_SUAVE)

    def _puntajes(self, plan):
        """Scores panel (B5): S(p) of every candidate at every greedy iteration, the chosen
        tower of each step and why. Read-only data from vista().planificacion."""
        sup = self.pantalla
        area = pygame.Rect(E.MAPA).inflate(-16, -16)
        pygame.draw.rect(sup, E.FONDO_PANEL, area, border_radius=8)
        pygame.draw.rect(sup, E.BORDE, area, 2, border_radius=8)
        x, y = area.x + 14, area.y + 10
        self._texto("Planificación: árbol mínimo y selección voraz de torres", (x, y), "titulo")
        self._boton((area.right - 112, area.y + 8, 100, 24), "Cerrar (S)", self.alternar_puntajes)
        y += 28
        self._texto(f"MST desde la base: {plan.aristas_mst} conexiones, peso total {plan.peso_mst:.2f} s a pie.   "
                    f"K = {plan.K}, D0 = {plan.D0:g}.   S(p) = C(p) / (1 + D_T / D0)", (x, y), "chica", E.TEXTO_SUAVE)
        y += 22

        # table: candidate | D_T | watched corridors | one column per iteration
        iteraciones = plan.iteraciones
        d_t, vigila = {}, dict(plan.vigila)
        for it in iteraciones:
            for p, _, _, d in it.puntajes:
                d_t.setdefault(p, d)
        eleccion = {it.elegido: it.numero for it in iteraciones if it.elegido}
        col_it = max(70, min(110, (area.w - 330) // max(1, len(iteraciones))))
        cabecera = [("Candidato", 0), ("D_T", 80), ("Vigila", 140)]
        for i, it in enumerate(iteraciones):
            cabecera.append((f"Iter. {it.numero}", 320 + i * col_it))
        for texto, dx in cabecera:
            self._texto(texto, (x + dx, y), "normal", E.TEXTO)
        y += 20
        pygame.draw.line(sup, E.BORDE, (x, y), (area.right - 14, y))
        y += 4
        alto = 19
        for p in plan.candidatos:
            color = E.OK if p in eleccion else E.TEXTO
            self._texto(p + ("  (torre)" if p in eleccion else ""), (x, y), "chica", color)
            self._texto(f"{d_t.get(p, 0):.1f}", (x + 80, y), "chica", E.TEXTO_SUAVE)
            self._texto(", ".join(vigila.get(p, ())) or "-", (x + 140, y), "chica", E.TEXTO_SUAVE)
            for i, it in enumerate(iteraciones):
                cx = x + 320 + i * col_it
                fila = next((f for f in it.puntajes if f[0] == p), None)
                if it.elegido == p:
                    pygame.draw.rect(sup, E.BOTON_ACTIVO, (cx - 4, y - 2, col_it - 6, alto - 1), border_radius=3)
                    texto = f"{fila[1]:.2f} (C {fila[2]:g})" if fila else "elegida"
                    self._texto(texto, (cx, y), "chica", (255, 255, 255))
                elif fila is not None:
                    s, c = fila[1], fila[2]
                    self._texto(f"{s:.2f} (C {c:g})", (cx, y), "chica", E.TEXTO if s > 0 else E.TEXTO_SUAVE)
                elif p in eleccion and it.numero > eleccion[p]:
                    self._texto("elegida", (cx, y), "chica", E.TEXTO_SUAVE)
            y += alto
        if plan.fuera_componente:
            y += 4
            self._texto(f"Fuera de la componente de la base (no elegibles): {', '.join(plan.fuera_componente)}",
                        (x, y), "chica", E.AVISO)
            y += alto
        y += 8
        self._texto(f"Torres elegidas: {', '.join(plan.torres) or 'ninguna'};  cobertura {plan.cobertura:.1f}% "
                    f"de la longitud de G_M.", (x, y), "normal", E.OK)
        y += 24
        self._texto("Por qué en cada iteración:", (x, y), "normal")
        y += 20
        for it in iteraciones:
            for j, linea in enumerate(partir_texto(f"{it.numero}. {it.motivo}", 125)):
                if y > area.bottom - 18:
                    return
                self._texto(linea if j == 0 else "   " + linea, (x, y), "chica", E.CATEGORIA["planificacion"])
                y += 16

    def _bitacora(self):
        bx, by, bw, bh = E.BITACORA
        pygame.draw.rect(self.pantalla, E.FONDO_PANEL, E.BITACORA)
        pygame.draw.line(self.pantalla, E.BORDE, (bx, by), (bx + bw, by))
        self._texto("Bitácora: qué pasó y por qué (rueda del ratón para desplazar)", (bx + 8, by + 4), "chica",
                    E.TEXTO_SUAVE)
        lineas = []
        if self.escenario:
            for ev in self.escenario.bitacora:
                color = E.CATEGORIA.get(ev.categoria, E.TEXTO)
                if ev.mensaje.startswith("Orden rechazada"):
                    color = E.ERROR
                for i, parte in enumerate(partir_texto(f"[{ev.tiempo:.1f} s] {ev.mensaje}", 128)):
                    lineas.append((color, parte if i == 0 else "      " + parte))
        lineas += [(E.ERROR, texto) for _, texto in self.lineas_extra]
        visibles = (bh - 24) // 15
        self.scroll_log = min(self.scroll_log, max(0, len(lineas) - visibles))
        fin = len(lineas) - self.scroll_log
        y = by + 22
        for color, texto in lineas[max(0, fin - visibles):fin]:
            self._texto(texto, (bx + 8, y), "chica", color)
            y += 15

    def _resultado_final(self, vista):
        caja = pygame.Rect(0, 0, 560, 150)
        caja.center = (E.MAPA[2] // 2, E.MAPA[1] + E.MAPA[3] // 2)
        pygame.draw.rect(self.pantalla, E.FONDO_PANEL, caja, border_radius=10)
        pygame.draw.rect(self.pantalla, E.BORDE, caja, 2, border_radius=10)
        r = vista.resultado
        color = E.OK if r.tipo.startswith("victoria") else E.ERROR
        titulo = {"victoria_eliminacion": "VICTORIA POR ELIMINACIÓN", "victoria_resistencia": "VICTORIA POR RESISTENCIA",
                  "derrota": "DERROTA"}.get(r.tipo, r.tipo)
        self._texto(titulo, (caja.centerx, caja.y + 32), "grande", color, centro=True)
        for i, linea in enumerate(partir_texto(r.mensaje, 70)[:2]):
            self._texto(linea, (caja.centerx, caja.y + 70 + 18 * i), "normal", E.TEXTO, centro=True)
        self._texto(f"t = {r.tiempo:.1f} s   máquinas destruidas: {r.destruidas}/{r.total}   "
                    f"presupuesto final: {vista.presupuesto['disponible']}",
                    (caja.centerx, caja.y + 120), "chica", E.TEXTO_SUAVE, centro=True)

    def _dialogo(self):
        caja = pygame.Rect(140, 120, 1000, 480)
        pygame.draw.rect(self.pantalla, E.FONDO_PANEL, caja, border_radius=8)
        pygame.draw.rect(self.pantalla, E.BORDE, caja, 2, border_radius=8)
        x, y = caja.x + 20, caja.y + 16
        self._texto("Cargar escenario JSON", (x, y), "titulo")
        self._texto("Escriba la ruta del archivo y pulse Enter (Esc cancela), o elija uno encontrado en la "
                    "carpeta actual:", (x, y + 28), "chica", E.TEXTO_SUAVE)
        entrada = pygame.Rect(x, y + 50, caja.w - 40, 30)
        pygame.draw.rect(self.pantalla, E.FONDO, entrada)
        pygame.draw.rect(self.pantalla, E.BOTON_ACTIVO, entrada, 1)
        self._texto(self.dialogo["texto"] + "|", (entrada.x + 6, entrada.y + 8), "normal")
        y += 94
        for ruta in self.dialogo["archivos"]:
            self._boton((x, y, caja.w - 40, 24), ruta, lambda r=ruta: self._elegir(r))
            y += 28
        if not self.dialogo["archivos"]:
            self._texto("(no se encontraron archivos .json)", (x, y), "chica", E.TEXTO_SUAVE)

    def _elegir(self, ruta):
        self.dialogo = None
        self.cargar(ruta)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    Aplicacion(argv[0] if argv else None).ejecutar()
