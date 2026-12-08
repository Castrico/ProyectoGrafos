# ProyectoGrafos

Estructuras de Datos – Segundo proyecto: **"La derrota del dictador General P. Tardo"**.
Simulación de la defensa de un corredor con dos grafos independientes (red elevada G_E y
laberinto G_M), planificación de torres con árbol de expansión mínima, búsqueda de caminos,
transporte de soldados y combate contra un convoy, con interfaz gráfica en Pygame.

Integrantes: Samuel y Yeferson Castro.

> **Estado:** juego completo. Incluye carga JSON validada, MST, selección de torres, convoy
> reactivo, combate, puentes dinámicos, traslados a pie y en moto, helicópteros, presupuesto e
> interfaz Pygame. Hay dos escenarios de ejemplo en `escenarios/`.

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

```bash
python main.py
```

El escenario JSON se elige desde la interfaz (botón **Cargar** o tecla **L**); no hay rutas de
entrada fijas. También se puede pasar uno al iniciar:

```bash
python main.py escenarios/01_valle_de_los_puentes.json
```

Las instrucciones de juego están en el [manual de usuario](docs/MANUAL_USUARIO.md).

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
- [Manual de usuario](docs/MANUAL_USUARIO.md)
- [Manual técnico – parte de Samuel](docs/MANUAL_TECNICO_SAMUEL.md)
- [Manual técnico – parte de Yeferson](docs/MANUAL_TECNICO_YEFERSON.md) (incluye complejidad)
- [Escenarios de prueba](docs/ESCENARIOS.md)
