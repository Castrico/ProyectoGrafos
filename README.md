# ProyectoGrafos

Estructuras de Datos – Segundo proyecto: **"La derrota del dictador General P. Tardo"**.
Simulación de la defensa de un corredor con dos grafos independientes (red elevada G_E y
laberinto G_M), planificación de torres con árbol de expansión mínima, búsqueda de caminos,
transporte de soldados y combate contra un convoy, con interfaz gráfica en Pygame.

Integrantes: Samuel y Yeferson Castro.

> **Estado:** estructura inicial (tarea A1). La organización de carpetas es una **propuesta
> pendiente de aprobación por ambos integrantes**.

## Requisitos

- Python 3.10 o superior.
- Pygame 2.6 o superior (solo lo usa la interfaz, carpeta `gui/`).

## Instalación

```bash
git clone https://github.com/Castrico/ProyectoGrafos.git
cd ProyectoGrafos
python -m venv venv
```

Activar el entorno virtual:

- Windows (PowerShell): `venv\Scripts\Activate.ps1`
- Linux / macOS: `source venv/bin/activate`

Instalar dependencias:

```bash
pip install -r requirements.txt
```

## Ejecución

La aplicación se iniciará con:

```bash
python main.py
```

> `main.py` se agregará con la tarea E1 (esqueleto Pygame). El escenario JSON se elige desde la
> interfaz; no hay rutas de entrada fijas.

## Pruebas

Las pruebas usan `unittest` y no necesitan Pygame:

```bash
python -m unittest discover -s tests -v
```

## Estructura del proyecto (propuesta A1)

```
dominio/      Domain entities and constants (no pygame)
grafos/       Custom structures: Grafo (adjacency lists), MinHeap, UnionFind, Cola
algoritmos/   Connectivity, Dijkstra, MST (Prim), greedy tower selection
simulacion/   Escenario facade, logical clock, convoy, combat, bridges, resources, transport
gui/          Pygame interface (the only package that imports pygame)
tests/        unittest suites, runnable without pygame
escenarios/   Scenario JSON files
docs/         Statement, team plan, JSON contract, AI usage report, manuals
```

## Reglas del proyecto

- Solo biblioteca estándar de Python; Pygame únicamente dentro de `gui/`.
- Prohibido NetworkX o cualquier biblioteca que resuelva caminos mínimos, MST u otros algoritmos
  de grafos. Por regla del equipo tampoco se usan `heapq` ni `collections.deque`: el heap y la cola
  son propios.
- La interfaz solo llama a la fachada `Escenario` y lee vistas de solo lectura.
- Reloj lógico en segundos, independiente de los FPS.
- Toda operación que falle una validación no modifica el estado.
- Comentarios del código en inglés.

## Documentación

- [Enunciado](docs/ProyectoGrafos.pdf)
- [Plan de trabajo del equipo](docs/PLAN_EQUIPO.md)
- [Contrato JSON del escenario](docs/CONTRATO_JSON.md) (tarea A3)
- [Reporte de uso de IA](docs/USO_IA.md)
