# Manual técnico

**La derrota del dictador General P. Tardo** – Estructuras de Datos, segundo proyecto.
Integrantes: Samuel Castro y Yeferson Castro.

Este documento reúne el modelo de dominio, los grafos, las responsabilidades, el formato JSON,
los algoritmos, las invariantes, las decisiones, el análisis de complejidad y el reporte de uso
de inteligencia artificial (sección 14 del enunciado). El manual de usuario está en
[`docs/MANUAL_USUARIO.md`](MANUAL_USUARIO.md).

Todo el código, salvo `gui/`, se prueba sin Pygame:

```bash
python -m unittest discover -s tests -v
```

---

## 1. Modelo de dominio

El sistema separa **datos del dominio**, **estructuras de grafos**, **algoritmos**, **simulación**
e **interfaz**. La fachada `Escenario` es dueña de todos los objetos de una partida:

```
Escenario (fachada; lo único que usa la GUI)
├── GrafoElevado G_E ──── Vertice (base, candidato, transito, helipuerto) / Arista (camino o puente)
├── GrafoLaberinto G_M ── Vertice / Arista (corredor con longitud y velocidad)
├── Presupuesto ───────── Reserva*                    (dinero disponible vs reservado)
├── soldados {id: Soldado}     helicopteros {id: Helicoptero}
├── ArbolExpansion (MST) ──→ SeleccionTorres (torres elegidas + traza por iteración)
├── OcupacionTorre ─────── ocupantes y reservas de cada torre seleccionada
├── MotorSimulacion
│   ├── RelojLogico + ColaEventos (MinHeap de EventoProgramado)
│   ├── Convoy ─────────── Maquina*                  (formación compacta: una posición y una ruta)
│   ├── defensores {id: Defensor}                    (soldados que atacan desde una torre)
│   └── GestorPuentes ──── personal (PersonalEnBase)  (obreros = soldados libres en la base)
├── GestorTraslados ────── Viaje*                    (órdenes a pie o en moto)
├── GestorHelicopteros ─── Vuelo*                    (operaciones de helicóptero)
└── bitacora [EventoBitacora]                        ("qué pasó y por qué")
```

| Entidad | Datos principales | Relaciones y reglas |
|---|---|---|
| `Vertice`, `Arista` | id, coordenadas, `props`; la arista además u, v y `habilitada` | Una arista nunca se borra: un puente caído solo cambia `habilitada`. |
| `Soldado` | id (`S-001`), tipo, posición, estado, tramo | Estados: `en_posicion`, `en_camino`, `detenido`, `en_vuelo`. Pertenece a lo sumo a un viaje o vuelo activo. |
| `Defensor` | id del soldado, torre, alcance efectivo, próximo ataque | Existe solo mientras el soldado ocupa una torre seleccionada; los soldados en tránsito no tienen defensor. |
| `Helicoptero` | velocidad, costo, usos restantes, posición, en vuelo | Una operación (`Vuelo`) a la vez. |
| `Maquina` | id (`TQ-001`, `CA-001`, `RB-001`), tipo, resistencia, recompensa | Todas las vivas forman un `Convoy`; una muerta no revive ni paga dos veces. |
| `Presupuesto`, `Reserva` | disponible, reservado | Ninguna operación deja saldo negativo. |
| `OcupacionTorre` | ocupantes y reservas por torre | ocupantes + reservas ≤ 3. |
| `ArbolExpansion`, `SeleccionTorres`, `Ruta` | Resultados de algoritmos | Se calculan sin modificar los grafos. |
| `Resultado`, `ErrorValidacion`, `EventoBitacora` | ok/mensaje/datos; código/ruta/mensaje; tiempo/categoría/mensaje | Toda operación responde con `Resultado`; la carga con todos los `ErrorValidacion`. |

Ciclo de una partida: **cargar** (validación atómica) → **planificar** (MST y torres, se crea el
motor) → **comprar y ordenar** traslados o vuelos (con el reloj detenido o en marcha) →
**avanzar** el reloj lógico → **resultado** (eliminación, resistencia o derrota).

---

## 2. Responsabilidades del equipo

Reparto acordado en `docs/PLAN_EQUIPO.md` (sección 2); cada uno responde por su código en la
sustentación y debe poder explicar también la parte del otro.

| Integrante | Tareas | Responsabilidad |
|---|---|---|
| Samuel | A2, A4, B1, B2, B4, C1–C5 | Estructuras propias (MinHeap, Cola, UnionFind), grafos G_E y G_M, conectividad (BFS), Dijkstra y ruta con primer paso distinto, peligro y w(e), convoy, combate, puentes, reloj lógico, motor y finalización. Revisión de la GUI (E5). |
| Yeferson | A1, A3, B3, B5, D1–D4, E1–E4, F1 | Estructura del proyecto, contrato JSON, MST, selección de torres, carga atómica, presupuesto y compras, traslados, helicópteros, fachada `Escenario`, interfaz Pygame y escenarios. |
| Ambos | F2–F7 | Pruebas de su parte, este manual, análisis de complejidad, videos y sustentación. |

Integración: los módulos de Yeferson usan solo la API pública del motor de Samuel
(`colocar_defensor`, `retirar_defensor`, `eventos.programar`, `puentes.registrar_cruce_moto`,
`puentes.suscribir`); ninguno modifica el código del otro.

---

## 3. Mapa de archivos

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
| `dominio/constantes.py` | C1–C5, D2–D4 | Tablas del enunciado (daño, alcance, frecuencia, HP, recompensas, 300 s, capacidad 3), costos de soldados, prefijos de IDs y máximos por medio de transporte (1, 2 y 4). |
| `simulacion/reloj.py` | A4 | `RelojLogico`, `ColaEventos` (MinHeap de eventos programados). |
| `simulacion/convoy.py` | C1 | `Convoy`: formación compacta, decisión en cada intersección, regla de retroceso. |
| `simulacion/combate.py` | C3 | `Defensor`, `resolver_combate`, selección de objetivo, recompensas. |
| `simulacion/puentes.py` | C5 | `GestorPuentes`: desgaste, colapso, reconstrucción, aviso de cambio de conectividad. |
| `simulacion/motor.py` | A4, C4 | `MotorSimulacion`: une reloj, convoy, combate, puentes y condiciones de fin. |
| `simulacion/bitacora.py` | E4 (mensajes) | `EventoBitacora`: "qué pasó y por qué". |
| `tests/test_*.py` | F2 | Pruebas `unittest` de todo el proyecto (171), ejecutables sin Pygame: estructuras, grafos, algoritmos, reglas de simulación, carga, transporte, escenarios y partidas completas. |
| `tests/datos/ejemplo_contrato.json` | F1 | El ejemplo de `docs/CONTRATO_JSON.md` §7, usado por las pruebas. |
| `docs/CONTRATO_JSON.md` | A3 | Esquema del escenario, constantes, tabla de errores, decisiones D-1…D-10 e I-1…I-11. |
| `dominio/identificadores.py` | D2 | `GeneradorIds`: IDs con ceros (`S-001`) para que el orden de cadenas coincida con el numérico. |
| `dominio/resultado.py` | D2 | `Resultado(ok, mensaje, datos)`: respuesta uniforme de toda operación. |
| `dominio/error_validacion.py` | D1 | `ErrorValidacion(codigo, ruta, mensaje)` y la fase de cada código. |
| `dominio/soldado.py` | D2, D3 | `Soldado` con estado `en_posicion`, `en_camino`, `detenido`, `en_vuelo` y tramo actual. |
| `dominio/helicoptero.py` | D1, D4 | `Helicoptero` con usos restantes, `en_vuelo` y tramo actual. |
| `algoritmos/mst.py` | B3 | `mst`, `mst_elevado`, `ArbolExpansion` (aristas, padre, D_T). |
| `algoritmos/torres.py` | B5 | `seleccionar_torres`, `SeleccionTorres`, `IteracionTorres` (traza). |
| `simulacion/recursos.py` | D2 | `Presupuesto` (disponible/reservado) y `Reserva`. |
| `simulacion/compras.py` | D2 | `comprar_soldado`. |
| `simulacion/carga.py` | D1 | `leer_json`, `validar_y_construir`, `SesionEscenario`. |
| `simulacion/ocupacion.py` | D3 | `OcupacionTorre`: ocupantes y reservas por torre. |
| `simulacion/traslado.py` | D3 | `GestorTraslados`, `Viaje`: órdenes a pie y en moto, recálculo, detención y reanudación. |
| `simulacion/helicopteros.py` | D4 | `GestorHelicopteros`, `Vuelo`: autorización, tramos, reparto entre torres y retorno. |
| `simulacion/escenario.py` | Integración | Fachada `Escenario` y vista de solo lectura `VistaEscenario`. |
| `gui/coordenadas.py` | E1 | Conversión mundo ↔ pantalla, punto más cercano y corte de texto (sin Pygame, con pruebas). |
| `gui/estilo.py` | E1 | Disposición de la ventana y colores. |
| `gui/mapa.py` | E2, E3 | Dibujo de G_E, G_M, MST, cobertura, alcances, soldados, helicópteros y convoy. |
| `gui/app.py` | E1, E4 | Bucle principal, entrada, paneles, bitácora, resultado y diálogo de carga. |
| `gui/selector_archivo.py` | D1 | Selector de archivo del sistema (tkinter importado solo al usarlo). |
| `main.py` | E1 | Punto de entrada. |
| `escenarios/` | F1 | Dos escenarios completos y JSON pequeños de prueba (`docs/ESCENARIOS.md`). |

Separación de capas: `grafos/` no conoce la simulación; `algoritmos/` solo lee grafos; `simulacion/`
usa ambos. Ningún archivo fuera de `gui/` importa Pygame.

---

## 4. Representación de los grafos (A2, B1 – Samuel)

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

## 5. Estructuras auxiliares (A2 – Samuel)

| Estructura | Implementación | Operaciones | Dónde se usa |
|---|---|---|---|
| `MinHeap` | Arreglo; padre de i = (i−1)//2; hijos 2i+1 y 2i+2 | push/pop O(log n), peek O(1) | Dijkstra, cola de eventos (y Prim de Yeferson) |
| `Cola` | Lista enlazada con cabeza y cola | encolar/desencolar O(1) | BFS de conectividad |
| `UnionFind` | Diccionario padre + rango | encontrar/unir O(α(n)) amortizado | Disponible para Kruskal o verificación de componentes |
| `ColaEventos` | MinHeap de `(tiempo, prioridad, secuencia)` | programar/extraer O(log n) | Reconstrucción de puentes y eventos futuros |

La prohibición del enunciado se cumple: no se usan `heapq`, `collections.deque`, NetworkX ni
otras bibliotecas de grafos.

---

## 6. Formato JSON del escenario (A3 – Yeferson)

El esquema completo, las constantes, el ejemplo y la tabla de errores están en
[`docs/CONTRATO_JSON.md`](CONTRATO_JSON.md). Resumen:

| Clave | Contenido |
|---|---|
| `version`, `nombre` | Versión del formato (1) y nombre opcional. |
| `parametros` | `K`, `D0`, `alfa`, `beta`, `paso_combate` (0 < paso ≤ 1 s). |
| `recursos` | `presupuesto` y lista de `helicopteros` (id, velocidad, costo, usos_max). |
| `convoy` | Cantidad de `tanques`, `camiones` y `robots`. |
| `grafo_elevado` | Vértices (`base`, `candidato` con R_V y z, `transito`, `helipuerto`) y aristas con `tiempo_pie` y/o `tiempo_moto`; los puentes con resistencia, tiempo y personas de reconstrucción. |
| `grafo_laberinto` | Vértices, `entrada`, `salida` y corredores con longitud y velocidad. |

Las tablas del enunciado (unidades, convoy, 300 s, capacidad 3, máximos por transporte) son
constantes en código, no campos del JSON. Los escenarios de ejemplo están en `escenarios/` y se
explican en [`docs/ESCENARIOS.md`](ESCENARIOS.md).

---

## 7. Conectividad (B2 – Samuel)

`componente_conexa(grafo, origen, filtro=None)` hace un **BFS** con la `Cola` propia y solo sigue
aristas habilitadas. Costo O(V + E).

Usos:
- Verificar que existe camino entrada → salida en G_M al cargar (D1).
- Componente de la base en G_E para el MST (B3).
- Saber si un soldado detenido puede reanudar su viaje cuando cambia la conectividad (D3).

---

## 8. Dijkstra genérico (B4 – Samuel)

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

## 9. Árbol de expansión mínima (B3 – Yeferson)

**Problema.** Unir con costo mínimo de caminata todas las posiciones de la componente conexa de
la base. Es la referencia de planificación de la sección 4 del enunciado.

**Algoritmo: Prim desde la base**, con el `MinHeap` propio:

1. Marcar la base. Insertar en el heap sus aristas habilitadas con `tiempo_pie`, con la clave
   `(peso, id_arista)`.
2. Extraer la mínima. Si su otro extremo ya está en el árbol, descartarla (se volvió interna).
3. Si no, agregar el vértice:
   - `padre[v] = (u, arista)`;
   - `D_T(v) = D_T(u) + peso`;
   - insertar sus aristas hacia vértices fuera del árbol.
4. Repetir hasta vaciar el heap.

**Decisiones:**

- **D-1:** Prim (no Kruskal), porque la raíz natural es la base y así se calcula D_T de paso. El
  desempate es por `(peso, id_arista)`: el orden es total y el árbol, único y repetible.
- **D-7:** una arista sin `tiempo_pie` no se puede caminar, así que no participa. Un vértice
  alcanzable solo en moto queda fuera del árbol y no puede ser torre.
- **D_T(B, p)** es la distancia **en el árbol**, no la de Dijkstra. Ejemplo del contrato:
  - por el árbol, D_T(H1) = 20 + 15 + 18 + 22 = 75 s;
  - el camino directo `e2` tarda 25 s, pero `e2` no está en el árbol.

**Complejidad:** cada arista entra al heap a lo sumo dos veces:

- tiempo **O(E log E) = O(E log V)**;
- memoria **O(V + E)**.

---

## 10. Selección voraz de torres (B5 – Yeferson)

**Puntuación:** S(p) = C(p) / (1 + D_T(B,p) / D0).

- C(p) es la longitud de los corredores de G_M que p vigila y que **todavía no** están cubiertos.
- p vigila un corredor si la distancia euclidiana de p al punto medio del corredor es ≤ R_V(p),
  con tolerancia 1e-9 (decisión D-2).

**Algoritmo:**

1. Precalcular, para cada candidato de la componente de la base, qué corredores vigila.
2. En cada iteración, calcular S(p) de todos los candidatos que quedan.
3. Elegir el de mayor S > 0. Desempates (D-3): menor D_T y luego menor id. Las comparaciones
   usan tolerancia.
4. Marcar sus corredores como cubiertos.
5. Detenerse al llegar a K torres o cuando ningún candidato aporta cobertura nueva.

Cada iteración se guarda con todos sus puntajes y un texto que explica la elección; la
bitácora lo muestra.

**¿Por qué no es óptimo?** Es un problema de cobertura máxima, que es NP-difícil:

- Elegir la mejor torre ahora puede volver inútiles otras que se solapan con ella.
- Dos torres "segundas" pueden cubrir juntas más que la primera y cualquier otra.
- El escenario 1 lo muestra: el camino central queda sin vigilar (`docs/ESCENARIOS.md`).

**Complejidad:** con P candidatos y C corredores:

- precálculo O(P·C);
- cada una de las ≤ K iteraciones, O(P·C);
- total **O(K·P·C)** en tiempo y **O(P·C)** en memoria.

---

## 11. Carga JSON atómica (D1 – Yeferson)

Tres piezas:

1. `leer_json`: archivo → dict, o errores de fase 1:
   - archivo inexistente;
   - codificación;
   - sintaxis, con línea y columna;
   - claves duplicadas;
   - `NaN` o `Infinity`.
2. `validar_y_construir`: valida por fases y **acumula todos** los errores:
   1. estructura;
   2. tipos y campos permitidos;
   3. rangos;
   4. referencias e IDs;
   5. conectividad: camino entrada → salida en G_M, con el BFS de Samuel.

   Solo si no hay ningún error construye grafos, máquinas, presupuesto y helicópteros nuevos.
3. `SesionEscenario` / `Escenario.desde_archivo`: el escenario actual se reemplaza con una sola
   asignación al final. Un archivo malo nunca deja un escenario a medias, y la interfaz
   conserva el anterior.

Restricción agregada: `paso_combate ≤ 1 s` (`PASO_COMBATE_MAYOR_A_1`).

- La frecuencia máxima de ataque es 1/s y un soldado ataca a lo sumo una vez por actualización.
- Con un paso mayor se perderían ataques sin aviso.

**Complejidad:** **O(V + E + H + M)** en tiempo y memoria (vértices y aristas de ambos grafos,
helicópteros, máquinas). Los duplicados se detectan con conjuntos.

---

## 12. Presupuesto y compras (D2 – Yeferson)

`Presupuesto` distingue el dinero **disponible** del **reservado**:

| Operación | Efecto |
|---|---|
| `reservar(monto)` | Pasa el monto de disponible a reservado. Falla sin cambiar nada si no alcanza. Monto 0 permitido (helicópteros de costo 0, I-9). |
| `confirmar(reserva)` | El gasto sale de reservado para siempre. |
| `liberar(reserva)` | El monto vuelve a disponible. |
| `acreditar(monto, id_maquina)` | Suma la recompensa una sola vez por máquina. |

Nunca hay saldo negativo. `comprar_soldado` valida el tipo, reserva y confirma; el soldado
aparece en la base con el siguiente ID. Todas las operaciones son **O(1)**.

---

## 13. Peligro y peso del convoy (C2 – Samuel)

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

## 14. Convoy y navegación reactiva (C1 – Samuel)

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

## 15. Combate (C3 – Samuel)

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

## 16. Puentes dinámicos (C5 – Samuel)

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

## 17. Reloj lógico, motor y finalización (A4, C4 – Samuel)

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

## 18. Ocupación de torres con reservas (D3, D4 – Yeferson)

`OcupacionTorre` guarda, por torre, el conjunto de ocupantes y un contador de reservas.

**Invariante:** `0 ≤ ocupantes + reservas ≤ 3`.

La reserva se toma **al aceptar** la orden, no al llegar. Así, dos traslados o vuelos
simultáneos no pueden sobrepasar la capacidad: el segundo ya ve la reserva del primero. Al
llegar, `confirmar_llegada` convierte las reservas en ocupantes.

**Complejidad:** todas las operaciones son **O(1)**, salvo `torre_de`, que es O(T).

---

## 19. Traslado terrestre (D3 – Yeferson)

**Validación atómica** de `ordenar(ids, destino, medio, t)`:

- medio `pie` (1 soldado) o `moto` (1–2);
- los soldados existen, no están en tránsito, no están reconstruyendo un puente y están todos
  en el mismo origen;
- el destino existe y es distinto del origen;
- Dijkstra de Samuel encuentra ruta con `peso_medio(medio)` y solo aristas habilitadas;
- si el destino es torre, tiene capacidad contando reservas.

Si todo pasa:

1. Se reserva lugar en la torre de destino.
2. Los soldados salen de su torre (liberan el lugar y dejan de atacar: `motor.retirar_defensor`).
3. Se programa la llegada al primer vértice en la cola de eventos del reloj
   (`PRIORIDAD_LLEGADA`).

Cada tramo es un evento. Al llegar a un vértice:

1. Si va en moto, se informa el cruce al gestor de puentes, que aplica el desgaste.
2. Se actualiza la posición.
3. En el destino, se confirma la reserva y se llama a `motor.colocar_defensor`; el soldado
   ataca desde la siguiente actualización.
4. Si alguna arista que falta está inhabilitada (un puente colapsó), se **recalcula** la ruta
   desde ese vértice:
   - Sin ruta, el viaje queda **detenido** y conserva su reserva.
   - Un oyente de conectividad (`puentes.suscribir`) lo **reanuda** cuando un puente se
     reconstruye.
5. Los cruces ya iniciados terminan, porque el puente solo deja de usarse para cruces nuevos.

Los soldados en tránsito no atacan ni pueden recibir otra orden. Los traslados terrestres no
cuestan dinero.

**Complejidad:**

- validación: O(k + (V + E) log V), con k ≤ 2 soldados;
- cada llegada: O(1), más un Dijkstra si hay que recalcular;
- cada cambio de conectividad: O(D·(V + E) log V), con D viajes detenidos.

---

## 20. Helicópteros (D4 – Yeferson)

**Autorización atómica:**

- el helicóptero existe, no está volando y le quedan usos;
- 1 a 4 soldados presentes en el mismo punto, que es la base o un helipuerto (D-9);
- el destino es una torre seleccionada con al menos un lugar libre;
- el presupuesto alcanza.

Se **reserva** el costo (se confirma al terminar) y se gasta **un** uso.

**Una operación** son tramos rectos, cada uno de duración = distancia euclidiana / velocidad:

1. Si el helicóptero no está en el punto de recogida, vuela vacío hasta allí.
2. Vuela a la torre pedida.
3. En cada torre desembarca tantos soldados como admite (capacidad − ocupantes − reservas).
   Lo reservó al dirigirse a ella.
4. Los que sobran van a la siguiente torre seleccionada con lugar: la más cercana por distancia
   euclidiana desde la posición actual, con desempate por id.
5. Si ninguna torre tiene lugar, regresan a la base.

Todos estos tramos pertenecen a la misma operación y no gastan usos adicionales. Los vuelos
ignoran las aristas de G_E, así que los puentes no los afectan.

**Complejidad:** con T torres:

- cada operación visita a lo sumo T torres más el retorno;
- buscar la siguiente torre cuesta O(T);
- en total, **O(T²)** por operación y **O(1)** por evento de llegada, aparte de esa búsqueda.

---

## 21. Fachada `Escenario` y vista de solo lectura (Yeferson)

`Escenario` es lo único que la interfaz llama:

```
desde_archivo / desde_json  planificar  comprar_soldado  consultar_ruta
ordenar_traslado  ordenar_vuelo  avanzar(dt)  vista()  indicadores()  resultado()
```

- `planificar()` calcula el MST y las torres, crea el `MotorSimulacion` de Samuel y los gestores
  de traslado y helicópteros. Anota en la bitácora la explicación de cada iteración.
- Toda orden queda en la bitácora, aceptada o rechazada, con el tiempo lógico actual.
- `vista()` copia el estado a dataclasses congeladas. La interfaz recibe solo números y cadenas,
  no puede modificar el juego y no necesita conocer las clases internas.
  - Las posiciones de soldados y helicópteros en movimiento se interpolan con el reloj lógico.

**Complejidad de `vista()`:** **O(V + E + C + S + H + D)** por llamada:

| Letra | Qué cuenta |
|---|---|
| V, E | Vértices y aristas de G_E |
| C | Corredores de G_M |
| S | Soldados |
| H | Helicópteros |
| D | Defensores |

---

## 22. Interfaz Pygame (E1–E4 – Yeferson)

**Bucle.** Cada cuadro:

1. Procesa eventos.
2. Si la simulación corre, llama a `avanzar(dt_real × velocidad)`. El reloj lógico avanza en
   pasos fijos de `paso_combate`, así que los resultados no dependen de los FPS. El `dt` real
   se limita a 0,25 s por cuadro para que una pausa del sistema no haga un salto enorme.
3. Toma una `vista()` nueva y dibuja.

**Estado propio de la interfaz:** selección, medio, helicóptero elegido, capas, velocidad y
desplazamiento. Nunca asigna atributos del juego: se puede comprobar buscando `habilitada =`,
`posicion =`, `ocupantes =` o `presupuesto =` dentro de `gui/`, y no aparece ninguno.

**Coordenadas.** `Transformacion` usa una escala uniforme para que los círculos de alcance sigan
siendo círculos, centra el dibujo y deja un margen. Es Python puro y tiene pruebas.

**Botones.** Son de "modo inmediato": cada cuadro registra las zonas que dibujó y el siguiente
clic se compara con ellas.

**Panel de puntajes (tecla S).** Muestra la planificación con datos congelados de
`vista().planificacion` (`VistaPlanificacion` y `VistaIteracion`), que se copian una sola vez al
planificar porque nunca cambian:

- tabla candidato × iteración con S(p) y C(p);
- D_T y corredores vigilados de cada candidato;
- elegida resaltada en cada iteración;
- candidatos fuera de la componente de la base;
- motivo de cada paso.

Cubre la petición del enunciado de "inspeccionar árbol mínimo y distribución propuesta" y
"consultar resultados algorítmicos". Dibujarlo cuesta O(P · K).

**Carga sin rutas fijas.** Hay tres formas:

- el selector del sistema (tkinter);
- si no existe, un diálogo propio para escribir la ruta o elegir un `.json` encontrado en la
  carpeta actual;
- la ruta pasada al iniciar.

**Complejidad por cuadro:**

- dibujo: O(V + E + C + S + H + D);
- detectar la posición bajo el ratón: O(V);
- vista previa de ruta: un Dijkstra, O((V + E) log V).

---

## 23. Invariantes

1. Cada arista conserva su id y sus datos toda la partida; solo cambia `habilitada`.
2. Las búsquedas (BFS, Dijkstra) nunca usan aristas inhabilitadas.
3. `0 ≤ resistencia_actual ≤ resistencia_max` en todo puente.
4. Ningún corredor de G_M se inhabilita.
5. `0 ≤ resistencia ≤ resistencia_max` en toda máquina; una máquina muerta no revive ni paga dos veces.
6. Un soldado está a lo sumo en una torre; una torre tiene a lo sumo 3 defensores.
7. El reloj nunca retrocede; después del resultado final no hay más cambios.
8. Todas las máquinas vivas están en la misma posición.
9. Una operación rechazada no cambia nada: presupuesto, usos, reservas, soldados, viajes e IDs quedan iguales. Hay pruebas que comparan el estado antes y después.
10. `0 ≤ ocupantes + reservas ≤ 3` en toda torre.
11. `disponible ≥ 0` y `reservado ≥ 0`; el dinero de un vuelo está reservado mientras dura la operación y confirmado al final.
12. Un soldado en tránsito (en camino, detenido o en vuelo) no ataca, no recibe órdenes y no trabaja en puentes.
13. Un soldado con una orden aceptada termina en una torre, en el destino pedido o en la base; nunca queda "perdido". Un detenido conserva su reserva y espera la reconstrucción.
14. El MST nunca elimina aristas del grafo; solo se usa para planificar.

---

## 24. Decisiones de diseño

| # | Decisión | Justificación |
|---|---|---|
| D-1 | Prim desde la base; desempate (peso, id). | D_T sale de paso; árbol único. |
| D-2 | R_V contra el punto medio del corredor, euclidiano, borde incluido. | Simple y explicable. |
| D-3 | Desempate de torres: menor D_T, luego menor id. | El enunciado pide distancia sobre T_E. |
| D-4 | Actualización de combate cada `paso_combate` s; cada soldado con su `proximo_ataque`. | Discreto, simple de probar, independiente de los FPS. |
| D-5 | Distancia torre–convoy euclidiana a la posición interpolada. | Coherente con "distancia horizontal" de R_V. |
| D-6 | Obreros = soldados libres en la base; si faltan, se espera. | Propuesta del plan; configurable cambiando el objeto `personal`. |
| D-7 | Campos opcionales `tiempo_pie` y `tiempo_moto`; si falta, ese medio no puede usar la arista. | Permite caminos solo peatonales y puentes solo para motos sin inventar valores. |
| D-8 | Los soldados pueden quedarse en cualquier posición, pero solo atacan desde torres seleccionadas. | Es lo que pide el enunciado y evita torres improvisadas. |
| D-9 | Helicóptero: recogida en base o helipuerto; destino, una torre seleccionada; empieza en la base. Si no está en la recogida, vuela vacío primero dentro de la misma operación. | Los soldados pueden estar en helipuertos lejanos. |
| D-10 | Motos ilimitadas que parten con el soldado. | El enunciado no las cuenta. |
| R-1 | Alternativa al retroceso calculada excluyendo el vértice actual. | Evita rodeos que vuelven al mismo punto; un solo Dijkstra. |
| R-2 | Empates de Dijkstra por (distancia, id) y mejora estricta. | Resultados repetibles en pruebas y sustentación. |
| R-3 | Soldados atacan en orden de id dentro de un paso. | Determinismo en el objetivo de infantería y francotirador. |
| R-4 | Llegada a la salida a mitad de paso se comprueba al final de ese paso, después de los ataques. | Respeta el orden "ataques → salida → tiempo". |
| T-1 | La reserva de lugar se toma al aceptar la orden. | Evita la sobreocupación con órdenes simultáneas. |
| T-2 | El recálculo por puente caído ocurre en el siguiente vértice, no a mitad de arista. | Un cruce iniciado puede terminar (C5). |
| T-3 | Un viaje detenido conserva su reserva. | Cuando vuelva el puente, el lugar sigue disponible. |
| T-4 | El costo del helicóptero se reserva al autorizar y se confirma al terminar. | Distingue disponible y reservado (sección 10). |
| T-5 | `paso_combate ≤ 1`. | No perder ataques. |

Las preguntas abiertas originales y su resolución están en `docs/CONTRATO_JSON.md` (D-1…D-10, I-1…I-11).

---

## 25. Análisis de complejidad

V y E: vértices y aristas del grafo usado; C: corredores; P: candidatos; K: máximo de torres; T: torres seleccionadas; S: soldados activos; M: máquinas; H: helicópteros; D: defensores o viajes detenidos, según la fila.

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
| MST (Prim con MinHeap) | O(E log V) | O(V + E) |
| Selección voraz de torres | O(K · P · C) | O(P · C) |
| Carga y validación JSON | O(V + E + H + M) | O(V + E + H + M) |
| Presupuesto, compra, ocupación | O(1) | O(1) |
| Orden de traslado (validación) | O((V + E) log V) | O(V) |
| Llegada a un vértice (traslado) | O(1), o O((V + E) log V) si recalcula | O(V) |
| Operación de helicóptero completa | O(T²) | O(T) |
| `Escenario.vista()` / dibujo por cuadro | O(V + E + C + S + H + D) | O(V + E + C + S) |

---

## 26. Reporte de uso de inteligencia artificial

### Herramientas utilizadas

| Integrante | Herramienta | Para qué se usó en general |
|---|---|---|
| Yeferson Castro | Claude Code (asistente de programación) | Generó código, pruebas y documentación de sus tareas a partir de las decisiones del equipo; explicó algoritmos (Prim, cobertura voraz, carga atómica) y propuso alternativas para decidir |
| Samuel | Claude Code (asistente de programación) | Borradores de código, pruebas y documentación de sus tareas (A2, A4, B1, B2, B4, C1–C5); explicación de algoritmos para la sustentación |

### Reglas que seguimos

1. Todo lo que produce la IA se revisa antes del commit: primero las pruebas, luego la
   implementación, y cada función se explica con un ejemplo concreto de valores.
2. Las pruebas las ejecuta el integrante (`python -m unittest discover -s tests -v`) y guarda la
   salida.
3. Las decisiones de diseño las toma el equipo; la IA solo propone.
4. Cada integrante responde por su código en la sustentación, lo haya escrito o no con ayuda.

### Registro por tarea

Una fila por sesión de trabajo o por tarea. "Qué revisé o corregí" es lo más importante: describe
qué cambiaste, rechazaste o verificaste tú.

| Fecha | Integrante | Tarea | Herramienta | Qué hizo la IA | Qué revisé o corregí | Pruebas / verificación |
|---|---|---|---|---|---|---|
| 2026-11-24 | Yeferson | A1 (propuesta) | Claude Code | Propuso la estructura de carpetas, `requirements.txt`, README y esta plantilla; transcribió el plan del equipo a `docs/PLAN_EQUIPO.md` | Fijé `pygame>=2.6`; pedí trabajar con una rama por tarea; decidí no subir mi plan personal al repositorio y que todos mis commits llevaran solo mi autoría | Revisión manual de archivos |
| 2026-11-24 | Yeferson | A3 (borrador) | Claude Code | Redactó `docs/CONTRATO_JSON.md`: esquema, constantes, ejemplo, tabla de errores, regla de carga atómica y preguntas abiertas | Decidí que 300 s, las tablas de unidades y convoy y la capacidad 3 son constantes en código; aprobé las decisiones D-1…D-10 e I-1…I-11 propuestas; acepté la advertencia de escala, que obligó a mover T1 y T2 en el ejemplo porque T1 no cubría ningún corredor | Ejemplo del contrato verificado como JSON válido; PR fusionado |
| 2026-12-06 | Samuel | A2, A4, B1, B2, B4, C1–C5 | Claude Code | Propuso estructuras (MinHeap, Cola, UnionFind), Grafo con listas de adyacencia, BFS, Dijkstra, peligro w(e), convoy, combate, puentes, motor de simulación, pruebas y su parte del manual técnico | cree el codigo base de cada grafo, y le fui añadiendo las funciones necesarias para el correcto funcionamiento de cada una, claude ayudo al control de errores | `python -m unittest discover -s tests -v` |
| 2026-11-24 | Yeferson | D2 | Claude Code | Implementó `Presupuesto` (disponible/reservado, reservas, recompensas únicas), `comprar_soldado`, IDs con ceros y sus pruebas | Decidí IDs de 3 dígitos (`S-001`) y actualizar el contrato con ese formato; que `reservar(0)` sea válido para helicópteros de costo 0; que una recompensa repetida se rechace; y no crear aún la fachada `Escenario` | `python -m unittest discover -s tests -v`; PR fusionado |
| 2026-12-07 | Yeferson | D1 | Claude Code | Implementó la carga JSON validada y atómica (`simulacion/carga.py`), el selector de archivo y 28 pruebas | Pedí que fuera coherente con el código de Samuel (usa su BFS y sus clases de grafo); revisé el PR de Samuel y coordiné con él la corrección de sus commits; las pruebas detectaron que un `null` explícito se trataba como clave faltante y se corrigió | `python -m unittest discover -s tests -v` (114 pruebas); PR fusionado |
| 2026-12-08 | Yeferson | B3, B5 | Claude Code | Implementó Prim con MinHeap y D_T, la selección voraz con traza por iteración y sus pruebas | Aprobé Prim desde la base con desempate (peso, id), R_V contra el punto medio del corredor y desempate de torres por D_T y luego por id; al probar se corrigieron expectativas mal planteadas (MST del ejemplo: e1, e3, e4, e5 con peso 75; caso de empate por D_T rediseñado) | Pruebas con valores calculados a mano, p. ej. S(T1) = 28,8 en el ejemplo del contrato |
| 2026-12-08 | Yeferson | D3, D4 | Claude Code | Implementó ocupación con reservas, traslado a pie/moto con recálculo, detención y reanudación por puentes, y helicópteros con reparto entre torres y retorno; pruebas de cada regla | Aprobé que los obreros sean soldados libres en la base, motos ilimitadas y recogida del helicóptero en base o helipuerto; pedí respetar la API del motor de Samuel sin modificar su código; decidí trabajar directo en `main` para terminar | `python -m unittest discover -s tests -v` |
| 2026-12-08 | Yeferson | Fachada `Escenario`, E1–E4 | Claude Code | Implementó la fachada con vista de solo lectura, la interfaz Pygame (mapa, animación, paneles, bitácora, diálogo de carga) y las pruebas de partidas completas | Decidí que la GUI solo llame a la fachada y nunca modifique el estado; jugué partidas completas con ventana real | Pruebas sin Pygame + ejecución con `SDL_VIDEODRIVER=dummy` y capturas |
| 2026-12-08 | Yeferson | F1, F3, F4 | Claude Code | Diseñó los dos escenarios y los JSON de prueba, verificó estrategias ganadoras y redactó `ESCENARIOS.md`, `MANUAL_USUARIO.md` y su parte del manual técnico | Leí los manuales y probé los escenarios jugando con la interfaz | `tests/test_escenarios.py` |
