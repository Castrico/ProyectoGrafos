# Reporte de uso de inteligencia artificial

La sección 14 del enunciado exige un reporte de uso de inteligencia artificial dentro del manual
técnico. Este archivo se lleva al día, tarea por tarea, y al final se integra al manual.

## Herramientas utilizadas

| Integrante | Herramienta | Para qué se usó en general |
|---|---|---|
| Yeferson Castro | Claude Code (asistente de programación) | Borradores de documentación, código y pruebas de sus tareas; explicación de algoritmos |
| Samuel | Claude Code (asistente de programación) | Borradores de código, pruebas y documentación de sus tareas (A2, A4, B1, B2, B4, C1–C5); explicación de algoritmos para la sustentación |

## Reglas que seguimos

1. Todo lo que produce la IA se revisa antes del commit: primero las pruebas, luego la
   implementación, y cada función se explica con un ejemplo concreto de valores.
2. Las pruebas las ejecuta el integrante (`python -m unittest discover -s tests -v`) y guarda la
   salida.
3. Las decisiones de diseño las toma el equipo; la IA solo propone.
4. Cada integrante responde por su código en la sustentación, lo haya escrito o no con ayuda.

## Registro por tarea

Una fila por sesión de trabajo o por tarea. "Qué revisé o corregí" es lo más importante: describe
qué cambiaste, rechazaste o verificaste tú.

| Fecha | Integrante | Tarea | Herramienta | Qué hizo la IA | Qué revisé o corregí | Pruebas / verificación |
|---|---|---|---|---|---|---|
| 2026-11-24 | Yeferson | A1 (propuesta) | Claude Code | Propuso la estructura de carpetas, `requirements.txt`, README y esta plantilla; transcribió el plan del equipo a `docs/PLAN_EQUIPO.md` | _(completar: p. ej. fijé `pygame>=2.6`, pedí ramas por tarea)_ | Revisión manual de archivos |
| 2026-11-24 | Yeferson | A3 (borrador) | Claude Code | Redactó el borrador de `docs/CONTRATO_JSON.md`: esquema, constantes, ejemplo, tabla de errores, regla de carga atómica y preguntas abiertas | _(completar: p. ej. decidí que 300 s, tablas de unidades/convoy y capacidad 3 son constantes en código)_ | Ejemplo del contrato verificado como JSON válido; revisión con Samuel _(pendiente)_ |
| 2026-12-06 | Samuel | A2, A4, B1, B2, B4, C1–C5 | Claude Code | Propuso estructuras (MinHeap, Cola, UnionFind), Grafo con listas de adyacencia, BFS, Dijkstra, peligro w(e), convoy, combate, puentes, motor de simulación, pruebas y `docs/MANUAL_TECNICO_SAMUEL.md` | _(completar: qué revisé, qué cambié, qué ejemplos verifiqué a mano)_ | `python -m unittest discover -s tests -v` |
| 2026-11-24 | Yeferson | D2 | Claude Code | Implementó `Presupuesto` (disponible/reservado, reservas, recompensas únicas), `comprar_soldado`, IDs con ceros y sus pruebas | _(completar: p. ej. pedí IDs de 3 dígitos, reservar(0) para helicópteros de costo 0, rechazar recompensa duplicada)_ | `python -m unittest discover -s tests -v` |
| 2026-12-07 | Yeferson | D1 | Claude Code | Implementó la carga JSON validada y atómica (`simulacion/carga.py`), el selector de archivo y 28 pruebas; revisó el PR de Samuel | _(completar: qué revisé, qué ejemplos verifiqué a mano)_ | `python -m unittest discover -s tests -v` (114 pruebas) |
| 2026-12-08 | Yeferson | B3, B5 | Claude Code | Implementó Prim con MinHeap y D_T, la selección voraz con traza por iteración y sus pruebas con valores calculados a mano | _(completar)_ | `python -m unittest discover -s tests -v` |
| 2026-12-08 | Yeferson | D3, D4 | Claude Code | Implementó ocupación con reservas, traslado a pie/moto con recálculo, detención y reanudación por puentes, y helicópteros con reparto entre torres y retorno; pruebas de cada regla | _(completar: qué casos verifiqué a mano, p. ej. tiempos del ejemplo del contrato)_ | `python -m unittest discover -s tests -v` |
| 2026-12-08 | Yeferson | Fachada `Escenario`, E1–E4 | Claude Code | Implementó la fachada con vista de solo lectura, la interfaz Pygame (mapa, animación, paneles, bitácora, diálogo de carga) y las pruebas de partidas completas | _(completar: qué probé jugando)_ | Pruebas sin Pygame + ejecución con `SDL_VIDEODRIVER=dummy` y capturas |
| 2026-12-08 | Yeferson | F1, F3, F4 | Claude Code | Diseñó los dos escenarios y los JSON de prueba, verificó estrategias ganadoras y redactó `ESCENARIOS.md`, `MANUAL_USUARIO.md` y `MANUAL_TECNICO_YEFERSON.md` | _(completar)_ | `tests/test_escenarios.py` |

<!-- Plantilla para nuevas filas:
| AAAA-MM-DD | Nombre | ID tarea | Herramienta | Qué hizo la IA | Qué revisé o corregí | Pruebas / verificación |
-->
