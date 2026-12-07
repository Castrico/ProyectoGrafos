# Manual técnico – parte de Samuel

Tareas cubiertas (plan del equipo, sección 2): **A2** estructuras propias, **A4** reloj lógico y
cola de eventos, **B1** grafos G_E y G_M, **B2** conectividad, **B4** Dijkstra y ruta con primer
paso distinto, **C1** convoy y navegación reactiva, **C2** peligro y peso w(e), **C3** combate,
**C4** finalización, **C5** puentes dinámicos. Este texto se integra luego al manual técnico del
equipo (F3) junto con la parte de Yeferson.

Todo el código de esta parte se prueba sin Pygame:

```bash
python -m unittest discover -s tests -v
```

---

## 1. Mapa de archivos

| Archivo | Tarea | Qué contiene |
|---|---|---|
| `grafos/min_heap.py` | A2 | `MinHeap`: montículo binario mínimo sobre un arreglo. |
| `grafos/cola.py` | A2 | `Cola`: cola FIFO con lista enlazada simple. |
| `grafos/union_find.py` | A2 | `UnionFind`: conjuntos disjuntos con compresión de caminos y unión por rango. |
| `grafos/grafo.py` | A2, B1 | `Grafo`, `Vertice`, `Arista`: multigrafo no dirigido con listas de adyacencia y aristas con identidad. |
| `grafos/grafo_elevado.py` | B1 | `GrafoElevado` (G_E): base única, candidatos, puentes, tiempos a pie y en moto. |
| `grafos/grafo_laberinto.py` | B1 | `GrafoLaberinto` (G_M): entrada, salida, t(e) = l(e)/v(e), interpolación. |
| `algoritmos/conectividad.py` | B2 | `componente_conexa` y `existe_camino` (BFS). |
| `algoritmos/dijkstra.py` | B4 | `dijkstra`, `dijkstra_arbol`, `mejor_ruta_con_primer_paso_distinto`, `Ruta`. |
| `algoritmos/peligro.py` | C2 | `alcance_efectivo`, `tasa_dano` D(q), `peligro_corredor` P(e), `calcular_pesos` w(e). |
| `dominio/maquina.py` | C1 | `Maquina` y `crear_maquinas` (IDs TQ-001, CA-001, RB-001…). |
| `dominio/constantes.py` | C1–C5 | Tablas del enunciado (daño, alcance, frecuencia, HP, recompensas, 300 s, capacidad 3). |
| `simulacion/reloj.py` | A4 | `RelojLogico`, `ColaEventos` (MinHeap de eventos programados). |
| `simulacion/convoy.py` | C1 | `Convoy`: formación compacta, decisión en cada intersección, regla de retroceso. |
| `simulacion/combate.py` | C3 | `Defensor`, `resolver_combate`, selección de objetivo, recompensas. |
| `simulacion/puentes.py` | C5 | `GestorPuentes`: desgaste, colapso, reconstrucción, aviso de cambio de conectividad. |
| `simulacion/motor.py` | A4, C4 | `MotorSimulacion`: une reloj, convoy, combate, puentes y condiciones de fin. |
| `simulacion/bitacora.py` | E4 (mensajes) | `EventoBitacora`: "qué pasó y por qué". |
| `tests/test_*.py` | F2 | 57 pruebas de esta parte (estructuras, grafos, Dijkstra, peligro, convoy, combate, puentes, partidas completas). |
| `tests/datos/ejemplo_contrato.json` | F1 | El ejemplo de `docs/CONTRATO_JSON.md` §7, usado por las pruebas. |

Separación de capas: `grafos/` no conoce la simulación; `algoritmos/` solo lee grafos; `simulacion/`
usa ambos. Ningún archivo fuera de `gui/` importa Pygame.

---

## 2. Representación de los grafos (A2, B1)

**Decisión: listas de adyacencia con aristas como objetos con identidad.**

```
_vertices   = { "B": Vertice, "T1": Vertice, ... }          # búsqueda O(1) por id
_aristas    = { "e1": Arista, "e3": Arista, ... }           # búsqueda O(1) por id
_adyacencia = { "B": ["e1", "e2"], "T1": ["e1", "e3"], ... } # ids de aristas incidentes
```

- Cada `Arista` guarda `id`, `u`, `v`, `props` (diccionario con los datos del JSON) y `habilitada`.
- Se guardan **ids de arista** en la lista de adyacencia, no ids de vecinos, para que dos aristas
  paralelas entre el mismo par (un camino y un puente) sigan siendo distintas.
- **Las aristas nunca se borran.** Un puente destruido se marca `habilitada = False`; conserva sus
  datos (resistencia máxima, tiempo de reconstrucción) y `vecinos()` lo salta. Así se cumple "dejará
  de participar en búsquedas, pero conservará sus datos" (sección 3).

**¿Por qué no matriz de adyacencia?** Los grafos del escenario son dispersos (E ≈ V). La matriz
ocupa O(V²) y recorrer vecinos cuesta O(V); con listas la memoria es O(V + E) y recorrer vecinos
cuesta O(grado). Además, la matriz no permite aristas paralelas con identidad propia sin trucos.

| Operación | Costo |
|---|---|
| `agregar_vertice`, `agregar_arista` | O(1) |
| `vertice(id)`, `arista(id)` | O(1) |
| `vecinos(u)` | O(grado(u)) |
| `set_habilitada(id, bool)` | O(1) |
| Memoria | O(V + E) |

**G_E** (`GrafoElevado`): valida que haya una sola base, guarda el tipo de posición en
`props["tipo"]` y al crear un puente inicia `resistencia_actual = resistencia_max`.
`peso_medio("pie" | "moto")` devuelve la función de peso para Dijkstra; si la arista no tiene ese
medio devuelve `None` y Dijkstra no la usa.

**G_M** (`GrafoLaberinto`): guarda `entrada` y `salida`, exige longitud y velocidad positivas y
calcula `t(e) = l(e) / v(e)`. Sus corredores nunca se inhabilitan; solo cambia su costo w(e).

---

## 3. Estructuras auxiliares (A2)

| Estructura | Implementación | Operaciones | Dónde se usa |
|---|---|---|---|
| `MinHeap` | Arreglo; padre de i = (i−1)//2; hijos 2i+1 y 2i+2 | push/pop O(log n), peek O(1) | Dijkstra, cola de eventos (y Prim de Yeferson) |
| `Cola` | Lista enlazada con cabeza y cola | encolar/desencolar O(1) | BFS de conectividad |
| `UnionFind` | Diccionario padre + rango | encontrar/unir O(α(n)) amortizado | Disponible para Kruskal o verificación de componentes |
| `ColaEventos` | MinHeap de `(tiempo, prioridad, secuencia)` | programar/extraer O(log n) | Reconstrucción de puentes y eventos futuros |

La prohibición del enunciado se cumple: no se usan `heapq`, `collections.deque`, NetworkX ni
otras bibliotecas de grafos.

---

## 4. Conectividad (B2)

`componente_conexa(grafo, origen, filtro=None)` hace un **BFS** con la `Cola` propia y solo sigue
aristas habilitadas. Costo O(V + E).

Usos:
- Verificar que existe camino entrada → salida en G_M al cargar (D1).
- Componente de la base en G_E para el MST (B3).
- Saber si un soldado detenido puede reanudar su viaje cuando cambia la conectividad (D3).

---

## 5. Dijkstra genérico (B4)

```python
dijkstra(grafo, origen, destino, peso, filtro=None) -> Ruta | None
```

- `peso(arista)` devuelve un número ≥ 0 o `None` (arista no utilizable con ese medio).
- Usa el `MinHeap` con **borrado perezoso**: cuando una distancia mejora se inserta una nueva
  entrada y la vieja se ignora al sacarla (si el vértice ya está cerrado).
- **Desempate determinista:** el heap ordena por `(distancia, id de vértice)` y una etiqueta solo
  cambia con una mejora estricta, así que ante dos caminos del mismo costo siempre gana el mismo.
- Complejidad: **O((V + E) log V)** tiempo, O(V + E) memoria.

Una misma función sirve para tres búsquedas cambiando solo el peso:

| Quién | Peso |
|---|---|
| Soldado a pie | `tiempo_pie` (None si no existe) |
| Soldado en moto | `tiempo_moto` (None si no existe) |
| Convoy | w(e) = t(e) + α·P(e) |

### Ruta con primer paso distinto

```python
mejor_ruta_con_primer_paso_distinto(grafo, origen, destino, peso, evitar) -> Ruta | None
```

1. Un solo Dijkstra **desde el destino** con `origen` excluido: `dist_t[v]` es el costo mínimo de v
   a la salida sin volver a pasar por el vértice actual (el grafo es no dirigido y los pesos son
   simétricos, por eso se puede correr al revés).
2. Para cada arista `origen → v` con `v ≠ evitar`: costo = peso(e) + dist_t[v]. Se elige el mínimo,
   desempate por `(costo, id de arista)`.
3. La ruta se reconstruye con el árbol de predecesores del Dijkstra inverso.

Costo: un Dijkstra más O(grado(origen)) → **O((V + E) log V)**. Se excluye el origen para que la
"alternativa" no sea un rodeo que vuelve al mismo vértice y luego retrocede.

---

## 6. Peligro y peso del convoy (C2)

Para cada soldado activo (en torre):

- Alcance efectivo: **R_ef = R_base · (1 + β·z)**, con z la altura de la torre.
- Un punto q está a su alcance si la distancia euclidiana torre–q ≤ R_ef.

Fórmulas del enunciado:

```
D(q) = Σ d_s · f_s           (soldados que alcanzan q; el artillero cuenta una vez)
P(e) = promedio(D(inicio), D(medio), D(fin)) · t(e)
w(e) = t(e) + α · P(e)
```

`calcular_pesos` calcula w(e) de todos los corredores una vez por decisión: **O(E · S)** con S
soldados activos. Devuelve también t y P de cada corredor para que la interfaz explique la decisión.

**Ejemplo verificado en `tests/test_peligro.py`.** Infantería en T1 (35, 20), z = 5, β = 0,05 →
R_ef = 6,25. Corredor c2 de M2 (25, 25) a M3 (45, 25), t = 5 s:

| Punto | Distancia a T1 | ¿Alcanza? | D(q) |
|---|---|---|---|
| inicio (25, 25) | 11,18 | no | 0 |
| medio (35, 25) | 5,00 | sí | 10 · 1 = 10 |
| fin (45, 25) | 11,18 | no | 0 |

P(c2) = (0 + 10 + 0)/3 · 5 = 16,67 y con α = 1, w(c2) = 5 + 16,67 = 21,67.

---

## 7. Convoy y navegación reactiva (C1)

- `crear_maquinas({"tanques": 1, "camiones": 1, "robots": 2})` → TQ-001 (200 HP, 150),
  CA-001 (100 HP, 100), RB-001 y RB-002 (50 HP, 50). IDs con 3 dígitos para que el orden de cadenas
  sea el orden numérico.
- Todas las máquinas vivas comparten **una posición y una ruta** (formación compacta).
- Estado del convoy: `vertice` (actual u origen del corredor), `anterior`, `corredor`,
  `inicio_corredor`, `duracion_corredor`, `en_salida`.

**Decisión en cada intersección (`Convoy.decidir`):**

1. Recalcular w(e) con las defensas activas en ese instante.
2. Dijkstra desde el vértice actual hasta la salida.
3. Si el primer paso vuelve a `anterior`, buscar `mejor_ruta_con_primer_paso_distinto`. Si existe
   se usa; si no, se permite el retroceso.
4. Entrar al primer corredor. **No cambia de dirección dentro del corredor**: la siguiente decisión
   es al llegar al otro extremo.

La velocidad dentro del corredor es la del corredor (duración t(e)); el peligro solo cambia la
elección. La posición se interpola linealmente para el combate y el dibujo.

Costo por decisión: O(E · S) pesos + O((V + E) log V) Dijkstra (+ otro Dijkstra si hay riesgo de
retroceso).

---

## 8. Combate (C3)

| Unidad | Daño | Alcance base | Frecuencia | Objetivo |
|---|---|---|---|---|
| Infantería | 10 | 5 | 1/s | Viva de menor resistencia actual; empate por id |
| Francotirador | 50 | 20 | 0,5/s | Igual |
| Artillero | 100 | 15 | 0,2/s | Todas las vivas a su alcance |

Reglas implementadas en `resolver_combate`:

- Solo atacan los soldados registrados en una **torre seleccionada** (`colocar_defensor`).
  Los soldados en tránsito no están registrados, por eso no atacan.
- **Primer ataque**: en la siguiente actualización de combate estrictamente posterior a la llegada
  (`primer_tick_despues`). Ej.: llega en 0,25 s con paso 0,1 → puede atacar desde 0,3 s.
- Cada soldado tiene su `proximo_ataque`. Tras atacar: `proximo = t + 1/frecuencia`.
  Si el convoy está fuera de alcance el soldado **queda listo** y dispara en cuanto entra.
- Los soldados actúan en orden de id dentro de una actualización; cada uno ve la resistencia ya
  actualizada por los anteriores (determinista).
- Una máquina con 0 HP no recibe ataques (`vivas()` la excluye) y su recompensa se paga una sola
  vez (`recompensa_pagada` + `Presupuesto.acreditar` que también rechaza repetidos).

Costo por actualización: O(S · M) en el peor caso (artillero sobre M máquinas).

---

## 9. Puentes dinámicos (C5)

```
HABILITADO --(moto termina de cruzar y resistencia llega a 0)--> DESTRUIDO
DESTRUIDO  --(hay N personas libres)--> RECONSTRUYENDO
RECONSTRUYENDO --(pasa tiempo_reconstruccion)--> HABILITADO con resistencia máxima
```

- Solo las motos desgastan (1 punto por moto, sin importar pasajeros). A pie no desgasta.
- Destruido = `set_habilitada(False)`: no se inician cruces nuevos; los ya iniciados terminan.
- **Decisión 6 del equipo**: las N personas son soldados libres en la base (`PersonalEnBase`). Si no
  hay N libres, la reconstrucción espera y se reintenta en cada paso. Para pruebas existe
  `PersonalIlimitado`.
- Cada cambio de conectividad se avisa a los suscriptores (`GestorPuentes.suscribir`) para que el
  movimiento de soldados (D3) recalcule rutas o reintente los detenidos.

---

## 10. Reloj lógico, motor y finalización (A4, C4)

`MotorSimulacion.avanzar(dt)` acumula tiempo y ejecuta **pasos fijos** de `paso_combate` segundos,
independientes de los FPS. El tiempo de cada paso se calcula como `n · paso` (no sumando 0,1 muchas
veces) para no acumular error de punto flotante.

Orden dentro de un paso en el tiempo t:

1. Eventos programados con tiempo ≤ t (p. ej. fin de reconstrucción).
2. Movimiento del convoy hasta t (puede cruzar varias intersecciones; cada decisión usa su hora
   exacta de llegada).
3. Actualización de combate en t.
4. Reconstrucciones pendientes que ya tienen personal.
5. Condiciones de fin **en el orden del enunciado**: primero ya se resolvieron los ataques; luego,
   si todas murieron → *victoria por eliminación*; si hay máquinas vivas en la salida → *derrota*;
   si t ≥ 300 s → *victoria por resistencia*.

Al terminar, `avanzar` no cambia nada más. `ejecutar_hasta_el_final()` corre la partida completa sin
interfaz (punto de sincronización de la fase 3).

**API para la parte de Yeferson (D3, D4, E):**

| Llamada | Cuándo |
|---|---|
| `motor.colocar_defensor(id, tipo, torre)` | Un soldado llegó a una torre seleccionada. |
| `motor.retirar_defensor(id)` | Un soldado sale de la torre. |
| `motor.registrar_cruce_moto(id_arista)` | Una moto terminó de cruzar una arista. |
| `motor.puentes.puede_iniciar_cruce(id_arista)` | Antes de empezar a cruzar. |
| `motor.puentes.suscribir(cb)` | Recibir `cb(t, id_puente, habilitado)` al cambiar la conectividad. |
| `motor.programar(t, accion)` | Programar llegadas u otros eventos con el mismo reloj. |
| `motor.indicadores()`, `motor.resultado`, `motor.posicion_convoy()` | Lectura para la GUI. |

---

## 11. Invariantes

1. Cada arista conserva su id y sus datos toda la partida; solo cambia `habilitada`.
2. Las búsquedas (BFS, Dijkstra) nunca usan aristas inhabilitadas.
3. `0 ≤ resistencia_actual ≤ resistencia_max` en todo puente.
4. Ningún corredor de G_M se inhabilita.
5. `0 ≤ resistencia ≤ resistencia_max` en toda máquina; una máquina muerta no revive ni paga dos veces.
6. Un soldado está a lo sumo en una torre; una torre tiene a lo sumo 3 defensores.
7. El reloj nunca retrocede; después del resultado final no hay más cambios.
8. Todas las máquinas vivas están en la misma posición.

---

## 12. Decisiones tomadas (para cerrar en el manual del equipo)

| # | Decisión | Justificación |
|---|---|---|
| D-4 | Actualización de combate cada `paso_combate` s; cada soldado con su `proximo_ataque`. | Discreto, simple de probar, independiente de los FPS. |
| D-5 | Distancia torre–convoy euclidiana a la posición interpolada. | Coherente con "distancia horizontal" de R_V. |
| D-6 | Obreros = soldados libres en la base; si faltan, se espera. | Propuesta del plan; configurable cambiando el objeto `personal`. |
| R-1 | Alternativa al retroceso calculada excluyendo el vértice actual. | Evita rodeos que vuelven al mismo punto; un solo Dijkstra. |
| R-2 | Empates de Dijkstra por (distancia, id) y mejora estricta. | Resultados repetibles en pruebas y sustentación. |
| R-3 | Soldados atacan en orden de id dentro de un paso. | Determinismo en el objetivo de infantería y francotirador. |
| R-4 | Llegada a la salida a mitad de paso se comprueba al final de ese paso, después de los ataques. | Respeta el orden "ataques → salida → tiempo". |

---

## 13. Resumen de complejidad

| Algoritmo | Tiempo | Memoria |
|---|---|---|
| BFS componente conexa | O(V + E) | O(V) |
| Dijkstra con MinHeap | O((V + E) log V) | O(V + E) |
| Ruta con primer paso distinto | O((V + E) log V) | O(V) |
| Pesos w(e) del convoy | O(E · S) | O(E) |
| Decisión del convoy | O(E · S + (V + E) log V) | O(V + E) |
| Actualización de combate | O(S · M) | O(1) extra |
| Desgaste de puente | O(1) | O(1) |
| Programar/extraer evento | O(log n) | O(n) |
