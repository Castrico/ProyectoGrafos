# Reporte de uso de inteligencia artificial

La sección 14 del enunciado exige un reporte de uso de inteligencia artificial dentro del manual
técnico. Este archivo se lleva al día, tarea por tarea, y al final se integra al manual.

## Herramientas utilizadas

| Integrante | Herramienta | Para qué se usó en general |
|---|---|---|
| Yeferson Castro | Claude Code (asistente de programación) | Generó código, pruebas y documentación de sus tareas a partir de las decisiones del equipo; explicó algoritmos (Prim, cobertura voraz, carga atómica) y propuso alternativas para decidir |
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
| 2026-11-24 | Yeferson | A1 (propuesta) | Claude Code | Propuso la estructura de carpetas, `requirements.txt`, README y esta plantilla; transcribió el plan del equipo a `docs/PLAN_EQUIPO.md` | Fijé `pygame>=2.6`; pedí trabajar con una rama por tarea; decidí no subir mi plan personal al repositorio y que todos mis commits llevaran solo mi autoría | Revisión manual de archivos |
| 2026-11-24 | Yeferson | A3 (borrador) | Claude Code | Redactó `docs/CONTRATO_JSON.md`: esquema, constantes, ejemplo, tabla de errores, regla de carga atómica y preguntas abiertas | Decidí que 300 s, las tablas de unidades y convoy y la capacidad 3 son constantes en código; aprobé las decisiones D-1…D-10 e I-1…I-11 propuestas; acepté la advertencia de escala, que obligó a mover T1 y T2 en el ejemplo porque T1 no cubría ningún corredor | Ejemplo del contrato verificado como JSON válido; PR fusionado |
| 2026-12-06 | Samuel | A2, A4, B1, B2, B4, C1–C5 | Claude Code | Propuso estructuras (MinHeap, Cola, UnionFind), Grafo con listas de adyacencia, BFS, Dijkstra, peligro w(e), convoy, combate, puentes, motor de simulación, pruebas y `docs/MANUAL_TECNICO_SAMUEL.md`  | `python -m unittest discover -s tests -v` | cree el codigo base de cada grafo, y le fui añadiendo las funciones necesarias para el correcto funcionamiento de cada una, claude ayudo al control de errores
| 2026-11-24 | Yeferson | D2 | Claude Code | Implementó `Presupuesto` (disponible/reservado, reservas, recompensas únicas), `comprar_soldado`, IDs con ceros y sus pruebas | Decidí IDs de 3 dígitos (`S-001`) y actualizar el contrato con ese formato; que `reservar(0)` sea válido para helicópteros de costo 0; que una recompensa repetida se rechace; y no crear aún la fachada `Escenario` | `python -m unittest discover -s tests -v`; PR fusionado |
| 2026-12-07 | Yeferson | D1 | Claude Code | Implementó la carga JSON validada y atómica (`simulacion/carga.py`), el selector de archivo y 28 pruebas | Pedí que fuera coherente con el código de Samuel (usa su BFS y sus clases de grafo); revisé el PR de Samuel y coordiné con él la corrección de sus commits; las pruebas detectaron que un `null` explícito se trataba como clave faltante y se corrigió | `python -m unittest discover -s tests -v` (114 pruebas); PR fusionado |
| 2026-12-08 | Yeferson | B3, B5 | Claude Code | Implementó Prim con MinHeap y D_T, la selección voraz con traza por iteración y sus pruebas | Aprobé Prim desde la base con desempate (peso, id), R_V contra el punto medio del corredor y desempate de torres por D_T y luego por id; al probar se corrigieron expectativas mal planteadas (MST del ejemplo: e1, e3, e4, e5 con peso 75; caso de empate por D_T rediseñado) | Pruebas con valores calculados a mano, p. ej. S(T1) = 28,8 en el ejemplo del contrato |
| 2026-12-08 | Yeferson | D3, D4 | Claude Code | Implementó ocupación con reservas, traslado a pie/moto con recálculo, detención y reanudación por puentes, y helicópteros con reparto entre torres y retorno; pruebas de cada regla | Aprobé que los obreros sean soldados libres en la base, motos ilimitadas y recogida del helicóptero en base o helipuerto; pedí respetar la API del motor de Samuel sin modificar su código; decidí trabajar directo en `main` para terminar | `python -m unittest discover -s tests -v` |
| 2026-12-08 | Yeferson | Fachada `Escenario`, E1–E4 | Claude Code | Implementó la fachada con vista de solo lectura, la interfaz Pygame (mapa, animación, paneles, bitácora, diálogo de carga) y las pruebas de partidas completas | Decidí que la GUI solo llame a la fachada y nunca modifique el estado; pendiente: jugar una partida completa con ventana real antes del video | Pruebas sin Pygame + ejecución con `SDL_VIDEODRIVER=dummy` y capturas |
| 2026-12-08 | Yeferson | F1, F3, F4 | Claude Code | Diseñó los dos escenarios y los JSON de prueba, verificó estrategias ganadoras y redactó `ESCENARIOS.md`, `MANUAL_USUARIO.md` y `MANUAL_TECNICO_YEFERSON.md` | Pendiente: leer los manuales y probar los escenarios jugando antes de la entrega | `tests/test_escenarios.py` |

<!-- Plantilla para nuevas filas:
| AAAA-MM-DD | Nombre | ID tarea | Herramienta | Qué hizo la IA | Qué revisé o corregí | Pruebas / verificación |
-->
