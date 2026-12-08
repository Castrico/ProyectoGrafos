# Escenarios de prueba (tarea F1)

Todos los archivos siguen `docs/CONTRATO_JSON.md`. Se cargan desde la interfaz (botón **Cargar**
o tecla **L**) o pasando la ruta al iniciar: `python main.py escenarios/01_valle_de_los_puentes.json`.
Las pruebas automáticas de este documento están en `tests/test_escenarios.py`.

Coordenadas entre 0 y 100 en ambos grafos (advertencia de escala del contrato, §0): los alcances
de 5, 15 y 20 u y los radios R_V son del mismo orden que la distancia entre torres y corredores.

---

## 1. `escenarios/01_valle_de_los_puentes.json`

**Idea:** un laberinto con un camino central y dos desvíos largos (por arriba y por abajo), y una
red elevada con tres puentes. Sirve para ver cómo el convoy cambia de ruta cuando aparecen
defensas y cómo se rompen y reconstruyen los puentes.

| Elemento | Contenido |
|---|---|
| G_E | 11 posiciones: base `B`, 6 candidatos `P1`–`P6`, 3 de tránsito `X1`–`X3`, helipuerto `H1`; 12 conexiones, 3 puentes (`e04`, `e07`, `e10`); `e09` solo a pie |
| G_M | 10 vértices, 12 corredores; entrada `M01` (0, 50), salida `M08` (100, 50) |
| Parámetros | K = 4, D0 = 40, α = 1, β = 0,05, paso 0,1 s |
| Recursos | 2000; helicópteros `H-1` (8 u/s, 200, 2 usos) y `H-2` (5 u/s, 100, 3 usos) |
| Convoy | 2 tanques, 2 camiones, 3 robots (750 HP en total) |

**Planificación esperada** (la bitácora la muestra al pulsar *Planificar*):

| Iteración | Elegida | S(p) | C(p) | D_T | Cubre |
|---|---|---|---|---|---|
| 1 | P3 | 35,07 | 64 | 33 | c05, c11, c12 |
| 2 | P6 | 9,36 | 44 | 148 | c09, c10 |
| 3 | P4 | 7,09 | 25 | 101 | c06 |
| 4 | P5 | 6,61 | 20 | 81 | c08 |

Se detiene por K = 4; cobertura 57,1 % de la longitud de G_M. `P1` (c02, S = 5,24) y `P2`
(c04, S = 4,91) quedan fuera: están lejos de la base en el árbol (D_T = 151 y 123, porque
solo se llega por puentes largos) y vigilan un único corredor cada uno.

Es un buen ejemplo de por qué el método voraz no es óptimo: el camino central M02 → M03 → M05
(c02, c04) queda sin vigilar.

**Partidas de referencia:**

- Sin defensa: el convoy toma M01 → M02 → M03 → M05 → M07 → M08 y gana en t = 103,4 s.
- Estrategia ganadora: comprar 2 artilleros y 2 francotiradores (1600). Llevar `S-001`, `S-002`
  y `S-003` en `H-1` a `P4` (200). Llevar `S-004` en moto a `P3`. Resultado: victoria por
  eliminación en t ≈ 59,8 s.
- Alternativa: 3 artilleros en `H-1` a `P5`, con victoria en t ≈ 80,7 s.

**Qué observar:**

1. Al colocar defensas en `P4`, el peso w(e) del corredor c06 sube y el convoy busca el desvío
   inferior (c09, c10).
2. Varias motos por `e04` (resistencia 2) lo destruyen. Los soldados libres en la base lo
   reconstruyen en 25 s.

---

## 2. `escenarios/02_fortaleza_dividida.json`

**Idea:** un laberinto en cuadrícula 4 × 3 con muchas rutas equivalentes, y un candidato aislado.
Tiene conexiones solo a pie, un puente frágil (resistencia 1) y un helicóptero de costo 0 con
un único uso.

| Elemento | Contenido |
|---|---|
| G_E | 12 posiciones: base `B`, 7 candidatos `C1`–`C7`, tránsito `X1`, `X2`, helipuertos `H1`, `H2`; 11 conexiones; puentes `f06` (resistencia 2) y `f09` (resistencia 1); `f05`, `f08` y `f10` solo a pie |
| Candidato aislado | `C6` no tiene conexiones: queda fuera de la componente de la base y **nunca** se elige, aunque vigile un corredor |
| G_M | 12 vértices en cuadrícula, 17 corredores; entrada `N12`, salida `N42` |
| Parámetros | K = 5, D0 = 30, α = 1,5, β = 0,05, paso 0,1 s |
| Recursos | 1500; `H-A` (6 u/s, costo 0, 1 uso) y `H-B` (10 u/s, 250, 2 usos) |
| Convoy | 3 tanques, 2 camiones, 4 robots (1000 HP) |

**Planificación esperada:**

| Iteración | Elegida | S(p) | Cubre |
|---|---|---|---|
| 1 | C2 | 37,50 | h22, v22, v32 |
| 2 | C4 | 13,04 | h33 |
| 3 | C3 | 10,00 | h32 |
| 4 | C1 | 9,78 | h12 |
| 5 | C5 | 7,76 | h21 |

Se detiene por K = 5; `C6` no aparece en la tabla de puntajes porque está fuera del MST.

**Partidas de referencia:**

- Sin defensa: el convoy recorre la fila central (h12, h22, h32) y gana en t = 90 s.
- Estrategia ganadora: comprar 2 artilleros, 1 francotirador y 2 infantes (1500, todo el
  presupuesto) y llevar `S-001`…`S-004` en `H-A` (costo 0) a `C3`.
  - `C3` admite 3 soldados; el cuarto sigue a la torre con lugar más cercana, `C2` (36,06 u).
  - Todo ocurre en la misma operación y sin gastar otro uso.
  - El convoy evita la fila central defendida: baja por v22 y recorre la fila inferior. Al final
    debe entrar por v42 al alcance de `C3` y es destruido en t = 114,5 s.

---

## 3. JSON pequeños (`escenarios/pruebas/`)

| Archivo | ¿Carga? | Para qué sirve |
|---|---|---|
| `ejemplo_minimo.json` | Sí | El ejemplo del contrato (§7): 5 posiciones, 5 corredores, 1 helicóptero. Partida corta (el convoy llega en 15 s). |
| `puente_fragil.json` | Sí | El mismo mapa con el puente `e3` de resistencia 1, sin helicópteros y con un convoy 10 veces más lento. Sirve para ver un soldado **detenido** que se **reanuda** al reconstruirse el puente (ver el caso abajo). |
| `errores_varios.json` | No | Cinco errores de fases distintas: clave desconocida en el convoy, K = 0, presupuesto negativo, id de vértice repetido y una arista hacia un vértice inexistente. La interfaz muestra los cinco a la vez y conserva el escenario anterior. |
| `salida_inalcanzable.json` | No | G_M sin camino de la entrada a la salida. |
| `sintaxis_invalida.json` | No | JSON mal formado; se informa la línea y la columna. |

**Caso del puente frágil:**

1. Comprar 4 infantes.
2. Mandar `S-001` en moto a `T2`: termina de cruzar `e3` en t = 14 y el puente colapsa.
3. Los dos soldados que quedan en la base, `S-003` y `S-004`, empiezan a reconstruirlo (listo
   en t = 44).
4. En t = 10, mandar `S-002` en moto a `T2`. Llega a `T1` en t = 18, no hay otra ruta en moto y
   queda **detenido**.
5. En t = 44 el puente vuelve, `S-002` **reanuda** el viaje y llega a `T2` en t = 57.
6. Su propio cruce vuelve a romper el puente (resistencia 1).
