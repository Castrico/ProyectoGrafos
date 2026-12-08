# Manual técnico – parte de Yeferson

Tareas cubiertas (plan del equipo, sección 2):

| Tarea | Contenido |
|---|---|
| **A1** | Estructura del proyecto |
| **A3** | Contrato JSON |
| **B3** | MST con Prim |
| **B5** | Selección voraz de torres |
| **D1** | Carga JSON atómica |
| **D2** | Presupuesto y compras |
| **D3** | Traslado terrestre |
| **D4** | Helicópteros |
| — | Fachada `Escenario` (integración) |
| **E1–E4** | Interfaz Pygame |
| **F1** | Escenarios |

Este texto se integra al manual del equipo (F3) junto con `docs/MANUAL_TECNICO_SAMUEL.md`.

Todo, salvo `gui/`, se prueba sin Pygame:

```bash
python -m unittest discover -s tests -v
```

---

## 1. Mapa de archivos

| Archivo | Tarea | Qué contiene |
|---|---|---|
| `docs/CONTRATO_JSON.md` | A3 | Esquema del escenario, constantes, tabla de errores, decisiones D-1…D-10 e I-1…I-11. |
| `dominio/constantes.py` | D2–D4 | Costos de soldados, prefijos de IDs y máximos por medio de transporte (1, 2 y 4). |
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

---

## 2. Árbol de expansión mínima (B3)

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

## 3. Selección voraz de torres (B5)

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

## 4. Carga JSON atómica (D1)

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

## 5. Presupuesto y compras (D2)

`Presupuesto` distingue el dinero **disponible** del **reservado**:

| Operación | Efecto |
|---|---|
| `reservar(monto)` | Pasa el monto de disponible a reservado. Falla sin cambiar nada si no alcanza. Monto 0 permitido (helicópteros de costo 0, I-9). |
| `confirmar(reserva)` | El gasto sale de reservado para siempre. |
| `liberar(reserva)` | El monto vuelve a disponible. |
| `acreditar(monto, id_maquina)` | Suma la recompensa una sola vez por máquina. |

Nunca hay saldo negativo. `comprar_soldado` valida el tipo, reserva y confirma; el soldado
aparece en la base con el siguiente ID. Todas las operaciones son **O(1)**.

## 6. Ocupación de torres con reservas (D3, D4)

`OcupacionTorre` guarda, por torre, el conjunto de ocupantes y un contador de reservas.

**Invariante:** `0 ≤ ocupantes + reservas ≤ 3`.

La reserva se toma **al aceptar** la orden, no al llegar. Así, dos traslados o vuelos
simultáneos no pueden sobrepasar la capacidad: el segundo ya ve la reserva del primero. Al
llegar, `confirmar_llegada` convierte las reservas en ocupantes.

**Complejidad:** todas las operaciones son **O(1)**, salvo `torre_de`, que es O(T).

## 7. Traslado terrestre (D3)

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

## 8. Helicópteros (D4)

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

## 9. Fachada `Escenario` y vista de solo lectura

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

## 10. Interfaz Pygame (E1–E4)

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

**Carga sin rutas fijas.** Hay tres formas:

- el selector del sistema (tkinter);
- si no existe, un diálogo propio para escribir la ruta o elegir un `.json` encontrado en la
  carpeta actual;
- la ruta pasada al iniciar.

**Complejidad por cuadro:**

- dibujo: O(V + E + C + S + H + D);
- detectar la posición bajo el ratón: O(V);
- vista previa de ruta: un Dijkstra, O((V + E) log V).

## 11. Invariantes de esta parte

1. Una operación rechazada no cambia nada: presupuesto, usos, reservas, soldados, viajes e IDs
   quedan iguales. Hay pruebas que comparan el estado antes y después.
2. `0 ≤ ocupantes + reservas ≤ 3` en toda torre.
3. `disponible ≥ 0` y `reservado ≥ 0`; el dinero de un vuelo está reservado mientras dura la
   operación y confirmado al final.
4. Un soldado en tránsito (en camino, detenido o en vuelo) no ataca, no recibe órdenes y no
   trabaja en puentes.
5. Un soldado con una orden aceptada termina en una torre, en el destino pedido o en la base;
   nunca queda "perdido". Un detenido conserva su reserva y espera la reconstrucción.
6. El MST nunca elimina aristas del grafo; solo se usa para planificar.

## 12. Decisiones de esta parte

| # | Decisión | Justificación |
|---|---|---|
| D-1 | Prim desde la base; desempate (peso, id). | D_T sale de paso; árbol único. |
| D-2 | R_V contra el punto medio del corredor, euclidiano, borde incluido. | Simple y explicable. |
| D-3 | Desempate de torres: menor D_T, luego menor id. | El enunciado pide distancia sobre T_E. |
| D-9 | Helicóptero: recogida en base o helipuerto; destino, una torre seleccionada; empieza en la base. Si no está en la recogida, vuela vacío primero dentro de la misma operación. | Los soldados pueden estar en helipuertos lejanos. |
| D-10 | Motos ilimitadas que parten con el soldado. | El enunciado no las cuenta. |
| T-1 | La reserva de lugar se toma al aceptar la orden. | Evita la sobreocupación con órdenes simultáneas. |
| T-2 | El recálculo por puente caído ocurre en el siguiente vértice, no a mitad de arista. | Un cruce iniciado puede terminar (C5). |
| T-3 | Un viaje detenido conserva su reserva. | Cuando vuelva el puente, el lugar sigue disponible. |
| T-4 | El costo del helicóptero se reserva al autorizar y se confirma al terminar. | Distingue disponible y reservado (sección 10). |
| T-5 | `paso_combate ≤ 1`. | No perder ataques. |

## 13. Resumen de complejidad

| Algoritmo / operación | Tiempo | Memoria |
|---|---|---|
| MST (Prim con MinHeap) | O(E log V) | O(V + E) |
| Selección voraz de torres | O(K · P · C) | O(P · C) |
| Carga y validación JSON | O(V + E + H + M) | O(V + E + H + M) |
| Presupuesto, compra, ocupación | O(1) | O(1) |
| Orden de traslado (validación) | O((V + E) log V) | O(V) |
| Llegada a un vértice (traslado) | O(1), o O((V + E) log V) si recalcula | O(V) |
| Operación de helicóptero completa | O(T²) | O(T) |
| `Escenario.vista()` / dibujo por cuadro | O(V + E + C + S + H + D) | O(V + E + C + S) |
