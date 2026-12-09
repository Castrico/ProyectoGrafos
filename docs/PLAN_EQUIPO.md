# Plan de trabajo – Proyecto Grafos (General P. Tardo)

_Nov 17, 2026 · Yeferson Castro_ — transcripción en Markdown del plan del equipo.

## 1. Notas iniciales y reglas no negociables

Este documento reúne lo que todo el equipo necesita saber para empezar: reglas del enunciado,
reparto de tareas, orden de trabajo, contrato de APIs y decisiones abiertas. Cada integrante
prepara aparte sus propios prompts o forma de trabajo.

- **Comentarios en inglés** (sección 14): las explicaciones pueden ser en español, pero los
  comentarios dentro de los `.py` quedan en inglés.
- **Grafos propios** (sección 2): GE y GM con estructuras propias. Prohibido NetworkX o cualquier
  biblioteca que entregue caminos mínimos, MST u otros algoritmos de grafos. Dijkstra,
  Prim/Kruskal, BFS/DFS, heap de prioridad y Union-Find se implementan a mano.
- **Lógica separada de Pygame**: todos los algoritmos deben poder probarse con `unittest` sin
  abrir Pygame.
- **Reloj lógico en segundos**, independiente de los FPS del dibujo (sección 11).
- **Operaciones atómicas**: si falla una validación (compra, traslado, vuelo, carga JSON), el
  estado no cambia (secciones 7, 9, 10, 12).
- **Sin rutas fijas**: el JSON se elige desde la interfaz (sección 12).
- **Desempates deterministas** documentados: MST equivalentes, selección de torres, objetivo de
  ataque, excedentes del helicóptero.

Nota: el PDF del enunciado trae el pie de página "SismoLab AVL" por error de copia; el proyecto es
el de grafos.

## 2. Reparto del equipo (Samuel y Yeferson)

El equipo pasó de tres a dos integrantes, así que las tareas de Juan José se reparten por afinidad.
**Samuel** queda con el motor de grafos y la simulación del convoy y el combate. **Yeferson** queda
con planificación de torres, JSON, recursos, movimiento de soldados e interfaz. Ambos deben aprobar
el reparto antes de empezar.

| ID | Tarea | Responsable | Sección del PDF |
|---|---|---|---|
| A1 | Modelo de dominio y estructura de carpetas (`dominio/`, `grafos/`, `algoritmos/`, `simulacion/`, `gui/`, `tests/`) | Ambos, en la primera sesión | 2 |
| A2 | Estructuras propias: `Grafo` con lista de adyacencia, `MinHeap`, `UnionFind`, `Cola` | Samuel | 2, 3 |
| A3 | Esquema JSON del escenario y mensajes de error | Yeferson; Samuel aprueba | 12 |
| A4 | Reloj lógico y cola de eventos temporales | Samuel | 11 |
| B1 | GE y GM: vértices, aristas con identidad, habilitar/inhabilitar | Samuel | 3 |
| B2 | Conectividad: componente de la base y camino entrada→salida | Samuel | 3, 4 |
| B3 | MST sobre la componente de la base (peso a pie), desempate y D_T(B,p) | Yeferson | 4 |
| B4 | Dijkstra genérico con función de peso y ruta alternativa con primer paso distinto | Samuel | 3, 6, 7 |
| B5 | Selección voraz de torres con S(p), cobertura y desempates | Yeferson | 4 |
| C1 | Convoy: unidades, formación, navegación reactiva, regla de retroceso | Samuel | 6 |
| C2 | Peligro D(q), P(e) y peso w(e) = t(e) + α·P(e) | Samuel | 6 |
| C3 | Combate: alcance efectivo, objetivos, artillero en área, recompensas | Samuel | 5 |
| C4 | Finalización (300 s) y orden de resolución en empates de tiempo | Samuel | 11 |
| C5 | Puentes: desgaste por moto, destrucción, reconstrucción y aviso de cambio de conectividad | Samuel | 8 |
| D1 | Carga JSON validada y atómica con selector de archivo | Yeferson | 12 |
| D2 | Presupuesto: disponible vs reservado, compras, recompensas | Yeferson | 10 |
| D3 | Traslado terrestre a pie/moto, reservas en torres, recálculo y reintento de detenidos | Yeferson | 7, 8 |
| D4 | Helicópteros: autorización, vuelo, excedentes y retorno | Yeferson | 9 |
| E1 | Arquitectura Pygame: bucle, escenas, coordenadas | Yeferson | 13 |
| E2 | Dibujo de GE, GM, MST, torres y cobertura | Yeferson | 4, 13 |
| E3 | Animación de soldados, convoy, puentes y vuelos | Yeferson | 13 |
| E4 | Paneles, indicadores, bitácora "qué pasó y por qué" y resultado | Yeferson; Samuel define los mensajes del convoy y combate | 13 |
| E5 | Revisar que la GUI no mute estado | Samuel revisa el código de Yeferson | 2 |
| F1 | Dos escenarios JSON + JSON pequeños de prueba | Yeferson archivos; Samuel casos de convoy y combate | 14 |
| F2 | Pruebas `unittest` de cada algoritmo y regla | Cada uno lo suyo | 2 |
| F3 | Manual técnico (cada uno su parte), manual de usuario y reporte de uso de IA | Ambos; Yeferson el de usuario | 14 |
| F4 | Análisis de complejidad | Cada uno de sus algoritmos | 14 |
| F5 | Video en segunda lengua y videotutorial | Ambos | 14 |
| F6, F7 | Commits propios y ensayo de sustentación | Individual | 14 |

**Por qué este corte:** Samuel tiene lo más algorítmico (estructuras, Dijkstra, convoy, combate);
Yeferson tiene más volumen (interfaz completa), así que recibe los algoritmos más acotados (MST y
selección de torres) y todo lo que mueve soldados. Si uno no puede avanzar porque espera una API
del otro, la pide y sigue con otra tarea de su lista.

## 3. Orden recomendado de trabajo

Son dos carriles paralelos que se sincronizan en cuatro puntos; la GUI se conecta solo a APIs que
ya pasen pruebas.

| Fase | Samuel | Yeferson | Punto de sincronización |
|---|---|---|---|
| 0 – Contrato | A1 juntos; firma de las APIs de la sección 4 | A1 juntos; A3 borrador del JSON | Ambos aprueban dominio, JSON y APIs |
| 1 – Núcleo | A2 estructuras → B1 grafos → B2 conectividad | D1 carga JSON (con stub de `Grafo` hasta que exista B1) y E1 esqueleto Pygame | `Grafo` de B1 reemplaza el stub; D1 construye GE y GM reales |
| 2 – Planificación | B4 Dijkstra; A4 reloj lógico | B3 MST → B5 selección de torres → E2 dibujo | Primer entregable visible: escenario cargado con MST, torres y cobertura |
| 3 – Simulación | C2 peligro → C1 convoy → C3 combate → C5 puentes → C4 finalización | D2 presupuesto → D3 traslado terrestre → D4 helicópteros | `Escenario.avanzar(dt)` corre una partida completa sin GUI en una prueba |
| 4 – Interfaz | E5 revisión; mensajes de bitácora del convoy y combate | E3 animaciones → E4 paneles | Partida jugable de punta a punta |
| 5 – Evidencia | F1 casos lógicos, F2, F3/F4 de su parte | F1 archivos, F2, F3 manual de usuario y su parte técnica | F5 videos juntos; F7 ensayo cruzado: cada uno explica la parte del otro |

Regla práctica: nadie integra en `main` sin que `python -m unittest discover -s tests -v` pase.

**Si el tiempo no alcanza**, este es el orden de prioridad para no quedar sin nada demostrable:
(1) carga JSON + MST + torres dibujados; (2) convoy con Dijkstra y w(e) + combate + finalización;
(3) compra y traslado terrestre; (4) puentes dinámicos; (5) helicópteros y excedentes. Todo es
obligatorio, pero así cada etapa deja algo que funciona.

## 4. Contrato de APIs antes de integrar

Acuerden nombres equivalentes a estos en la Fase 0; si el código ya usa otros, se respetan esos.

```
# grafos/grafo.py
Grafo.agregar_vertice(id, x, y, **props)
Grafo.agregar_arista(id, u, v, **props)        # arista con identidad propia
Grafo.vecinos(u, filtro=None) -> [(v, arista)]  # solo aristas habilitadas
Grafo.set_habilitada(id_arista, bool)

# algoritmos/
componente_conexa(grafo, origen) -> set[id]
mst(grafo, origen, peso) -> ArbolExpansion       # aristas, padre, D_T(B, p)
dijkstra(grafo, origen, destino, peso) -> Ruta | None
mejor_ruta_con_primer_paso_distinto(grafo, origen, destino, peso, evitar) -> Ruta | None
seleccionar_torres(ge, gm, te, K, D0) -> SeleccionTorres   # con trazas por iteración

# simulacion/escenario.py  (fachada única que usa la GUI)
Escenario.desde_json(datos) -> Escenario | ErrorValidacion
Escenario.planificar() -> SeleccionTorres
Escenario.comprar_soldado(tipo) -> Resultado
Escenario.ordenar_traslado(ids_soldados, destino, medio) -> Resultado
Escenario.ordenar_vuelo(id_heli, recogida, destino, ids_soldados) -> Resultado
Escenario.avanzar(dt) -> list[EventoBitacora]   # mueve el reloj lógico
Escenario.vista() -> VistaEscenario             # datos simples, solo lectura
Escenario.indicadores() -> dict
Escenario.resultado() -> None | ResultadoFinal
```

`Resultado` siempre trae `ok`, `mensaje` y, si aplica, la ruta o el motivo del rechazo. La GUI solo
llama a `Escenario`; nunca asigna `arista.habilitada`, `torre.ocupantes`, `presupuesto` ni
posiciones directamente.

## 5. Reglas de trabajo para todo el equipo

1. **Una rama por tarea** (`feat/B3-mst`, `feat/D1-carga-json`) y merge a `main` solo con pruebas
   pasando.
2. **Commits pequeños por responsabilidad:** no mezclar en un commit cambios de dos integrantes ni
   de dos bloques (por ejemplo, persistencia y GUI).
3. **Revisión cruzada:** cada uno revisa los PR del otro antes del merge (Yeferson revisa la
   fachada `Escenario`; Samuel revisa que la GUI no reimplemente algoritmos fuera de
   `algoritmos/`).
4. **Antes de aceptar código generado con IA:** leer primero las pruebas, luego la implementación;
   poder explicar cada función con un ejemplo; ejecutar las pruebas uno mismo.
5. **Chequeos que cualquiera puede correr:**
   - Buscar `networkx`, `heapq`, `deque`, `scipy`, `igraph` en el código: el resultado esperado es
     cero (o solo lo que el equipo aprobó).
   - En `gui/`, buscar asignaciones a `habilitada`, `resistencia`, `ocupantes`, `presupuesto`,
     `posicion`: deben ser cero.
   - Buscar `import pygame` fuera de `gui/`: debe ser cero.
6. **Reporte de uso de IA (sección 14):** cada integrante registra qué herramienta usó, para qué
   tareas y qué revisó o corrigió. Conviene llevarlo al día en `docs/MANUAL_TECNICO.md` (sección "Reporte de uso de inteligencia artificial") en vez de
   reconstruirlo al final.
7. **Sustentación:** con dos integrantes, cada uno será preguntado por la mitad del otro. Ambos
   deben poder explicar MST, Dijkstra con w(e), la selección de torres, la navegación del convoy y
   la carga atómica.

## 6. Decisiones abiertas para cerrar en la Fase 0

El enunciado deja estos puntos al equipo; deben decidirse, documentarse en el manual técnico y
aplicarse igual en código y JSON.

| # | Pregunta | Propuesta inicial |
|---|---|---|
| 1 | ¿Prim o Kruskal para el MST? ¿Qué desempate entre aristas de igual peso? | Prim desde la base con MinHeap; desempate por (peso, id de arista) |
| 2 | ¿Qué "distancia horizontal" usa RV para vigilar un corredor? | Euclidiana en el plano (x, y) hasta el punto medio del corredor |
| 3 | Empates de torres "por menor distancia sobre TE": ¿distancia en tiempo o en metros? | D_T(B,p) en tiempo a pie, igual que la puntuación |
| 4 | ¿Cada cuánto ocurre la "actualización de combate"? | Paso fijo configurable (por ejemplo 0,1 s) y cada soldado con su propio próximo ataque |
| 5 | ¿Cómo se mide la distancia soldado–convoy para el alcance? | Euclidiana desde la torre a la posición interpolada del convoy en su corredor |
| 6 | Al reconstruir un puente, ¿quiénes son las N personas y qué pasa si no hay? | Soldados en la base; si no hay N libres, la reconstrucción espera |
| 7 | ¿Qué aristas permiten pie, moto o ambos? | Campos opcionales `tiempo_pie` y `tiempo_moto`; ausente = no permitido |
| 8 | ¿Los soldados pueden quedarse en vértices que no son torre? | Sí, pero no atacan; solo atacan desde torres seleccionadas |
| 9 | ¿El helicóptero necesita helipuerto en origen y destino? | Recogida en helipuerto o base; destino cualquier torre habilitada |
| 10 | ¿Cuántas motos hay y dónde están? | Definir en el JSON; propuesta: motos ilimitadas que parten con el soldado |

Nota: la tabla de la sección 3 del enunciado (GE) pide coordenadas "finitas positivas" y la de GM
solo "finitas"; la validación debe respetar esa diferencia.
