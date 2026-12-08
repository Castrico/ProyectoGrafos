# Contrato JSON del escenario (tarea A3)

> **Estado: BORRADOR para revisión.** Lo redacta Yeferson y lo aprueba Samuel (plan del equipo,
> tarea A3). Las preguntas marcadas con **❓** no están cerradas: hay que decidirlas en equipo
> antes de implementar la carga (tarea D1). Cuando se cierren, se actualiza este documento y se
> copia la decisión al manual técnico.

Referencias: enunciado (`docs/ProyectoGrafos.pdf`) secciones 3, 4, 5, 6, 9, 10, 11 y 12; plan del
equipo (`docs/PLAN_EQUIPO.md`) secciones 4 y 6. Ante una contradicción, manda el enunciado.

---

## 0. Convenciones generales

| Aspecto | Regla |
|---|---|
| Codificación | Archivo UTF-8, un único objeto JSON en la raíz. |
| Claves | Español, minúsculas, sin tildes, `snake_case` (`tiempo_pie`, `radio_vigilancia`). |
| Identificadores | Cadenas no vacías. Se comparan tal cual (sensible a mayúsculas). El orden "lexicográfico" de los desempates es el orden de cadenas de Python. |
| Números | Enteros o reales JSON. `true`/`false` **no** cuentan como número aunque Python trate `bool` como `int`. `NaN`, `Infinity` y `-Infinity` se rechazan (ver nota de implementación en §9). |
| Unidades | Tiempo en **segundos (s)**. Distancias y coordenadas en una única **unidad de distancia (u)** compartida por G_E, G_M, radios de vigilancia y alcances de combate. Velocidades en **u/s**. Dinero en **unidades monetarias** enteras. |
| Plano | G_E y G_M comparten el mismo sistema de coordenadas (sección 3), pero no hay aristas entre ellos. |
| IDs generados por el código | Prefijo + guion + número de **3 dígitos rellenado con ceros**: soldados `S-001`, `S-002`…; tanques `TQ-001`, camiones `CA-001`, robots `RB-001`. |

> **Por qué rellenar con ceros.** Los desempates "por identificador" del enunciado (objetivo de
> infantería y francotirador, sección 5) comparan cadenas. Sin relleno, `"TQ-10" < "TQ-2"` y
> `"S-10" < "S-2"`, así que la máquina 10 se atacaría antes que la 2. Con 3 dígitos el orden de
> cadenas coincide con el orden numérico hasta 999 elementos por prefijo, mucho más de lo que tendrá
> un escenario. Los IDs que escribe el usuario en el JSON (vértices, aristas, helicópteros) son
> libres; se recomienda el mismo criterio (`T01`, `T02`… en vez de `T1`…`T10`) para que los
> desempates de MST y torres coincidan con lo que el usuario espera.

> **⚠ Advertencia de escala.** Los alcances base del enunciado son constantes: **5 u**
> (infantería), **15 u** (artillero) y **20 u** (francotirador), en la **misma unidad que las
> coordenadas** de G_E y G_M. Con β·z el alcance efectivo crece poco (p. ej. ×1,25 con β = 0,05 y
> z = 5). Por eso los escenarios deben usar una escala coherente, por ejemplo **coordenadas entre 0
> y 100**, con torres candidatas a pocas unidades de los corredores que deben defender. Si las
> coordenadas están en cientos o miles (p. ej. píxeles de pantalla), ninguna torre alcanzará el
> convoy y la partida se reducirá a esperar la llegada a la salida. La conversión a píxeles la
> hace la interfaz (E1), no el JSON. Los radios de vigilancia R_V también deben ser de ese orden.

---

## 1. Estructura de la raíz

```json
{
  "version": 1,
  "nombre": "texto libre",
  "parametros":      { ... },
  "recursos":        { ... },
  "convoy":          { ... },
  "grafo_elevado":   { ... },
  "grafo_laberinto": { ... }
}
```

| Clave | Tipo | Obligatoria | Descripción |
|---|---|---|---|
| `version` | entero | sí | Versión del contrato. Hoy solo se acepta `1`. |
| `nombre` | cadena | no | Nombre para mostrar en la interfaz. Si falta, se usa el nombre del archivo. |
| `parametros` | objeto | sí | §5 |
| `recursos` | objeto | sí | §4 |
| `convoy` | objeto | sí | §3 |
| `grafo_elevado` | objeto | sí | §1.1 (G_E) |
| `grafo_laberinto` | objeto | sí | §2 (G_M) |

### 1.1 Grafo elevado G_E (`grafo_elevado`)

```json
"grafo_elevado": {
  "vertices": [ { "id": "B", "x": 10, "y": 10, "tipo": "base" }, ... ],
  "aristas":  [ { "id": "e1", "u": "B", "v": "T1", "tiempo_pie": 20, "tiempo_moto": 8 }, ... ]
}
```

**Vértices** (enunciado, tabla G_E):

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| `id` | cadena | sí | Único entre los vértices de G_E; inmutable. |
| `x`, `y` | número | sí | Finitos y **positivos** (> 0). |
| `tipo` | cadena | sí | Uno de `base`, `candidato`, `transito`, `helipuerto`. Exactamente un vértice `base`. |
| `radio_vigilancia` | número | solo en `candidato` | R_V, positivo. Independiente del alcance de los soldados. |
| `altura_z` | número | solo en `candidato` | z ≥ 0. Se usa en R_ef = R_base · (1 + β·z). |

**Aristas** (caminos y puentes, no dirigidas):

| Campo | Tipo | Obligatorio | Regla |
|---|---|---|---|
| `id` | cadena | sí | Único entre las aristas de G_E; la arista conserva su identidad toda la simulación. |
| `u`, `v` | cadena | sí | IDs de vértices existentes de G_E. |
| `tiempo_pie` | número | no | Si está, positivo. Si falta, el medio a pie **no** está permitido en esa arista. |
| `tiempo_moto` | número | no | Si está, positivo. Si falta, la moto **no** está permitida. |
| `es_puente` | booleano | no | Por defecto `false`. |
| `resistencia_max` | entero | solo si `es_puente` | Entero positivo. La resistencia actual inicia igual a la máxima. |
| `tiempo_reconstruccion` | número | solo si `es_puente` | Segundos, positivo. |
| `personas_reconstruccion` | entero | solo si `es_puente` | N personas que ocupa la reconstrucción; entero positivo. |

Al menos uno de `tiempo_pie` o `tiempo_moto` debe existir. Todas las aristas de G_E inician
habilitadas (ver ❓ I-8).

El peso del MST (B3) es `tiempo_pie`. Las aristas sin `tiempo_pie` no participan en el MST ni en
D_T(B,p) (ver ❓ D-7).

---

## 2. Grafo del laberinto G_M (`grafo_laberinto`)

```json
"grafo_laberinto": {
  "vertices":   [ { "id": "M1", "x": 0, "y": 25 }, ... ],
  "entrada":    "M1",
  "salida":     "M4",
  "corredores": [ { "id": "c1", "u": "M1", "v": "M2", "longitud": 25, "velocidad": 5 }, ... ]
}
```

| Elemento | Campo | Regla |
|---|---|---|
| Vértice | `id` | Cadena, única entre los vértices de G_M. |
| Vértice | `x`, `y` | Finitos (pueden ser 0 o negativos: la tabla de G_M dice solo "finitos"). |
| Especiales | `entrada`, `salida` | IDs de vértices existentes de G_M y **distintos**. |
| Corredor | `id` | Cadena, única entre los corredores de G_M. |
| Corredor | `u`, `v` | IDs de vértices existentes de G_M. |
| Corredor | `longitud` | l(e), positiva. |
| Corredor | `velocidad` | v(e), positiva. t(e) = l(e) / v(e). |

Todos los corredores inician habilitados y nunca se destruyen (sección 3). Debe existir un camino
de `entrada` a `salida`.

---

## 3. Convoy (`convoy`)

```json
"convoy": { "tanques": 1, "camiones": 1, "robots": 2 }
```

| Campo | Tipo | Regla |
|---|---|---|
| `tanques` | entero | ≥ 0 |
| `camiones` | entero | ≥ 0 |
| `robots` | entero | ≥ 0 |

La suma debe ser al menos 1 (ver ❓ I-7). Resistencia y recompensa de cada tipo son **constantes**
(§6). Cada máquina recibe una identidad propia al cargar: `TQ-001`, `TQ-002`…, luego `CA-001`…,
luego `RB-001`…, con números de 3 dígitos rellenados con ceros (ver §0). La asigna el código, no el
JSON.

---

## 4. Recursos (`recursos`)

```json
"recursos": {
  "presupuesto": 1200,
  "helicopteros": [ { "id": "H-1", "velocidad": 10, "costo": 150, "usos_max": 2 } ]
}
```

| Campo | Tipo | Regla |
|---|---|---|
| `presupuesto` | entero | ≥ 0. Presupuesto inicial disponible. |
| `helicopteros` | lista | Puede estar vacía. |
| `helicopteros[].id` | cadena | Único entre helicópteros. |
| `helicopteros[].velocidad` | número | Positiva (u/s). Duración del vuelo = distancia euclidiana / velocidad. |
| `helicopteros[].costo` | entero | ≥ 0 (ver ❓ I-9). Se cobra una vez por operación. |
| `helicopteros[].usos_max` | entero | Positivo. |

Los helicópteros empiezan en la base (ver ❓ D-9).

---

## 5. Parámetros (`parametros`)

```json
"parametros": { "K": 2, "D0": 30, "alfa": 1.0, "beta": 0.05, "paso_combate": 0.1 }
```

| Campo | Tipo | Regla | Uso |
|---|---|---|---|
| `K` | entero | Positivo | Máximo de torres a seleccionar (sección 4). |
| `D0` | número | Positivo | Tiempo de referencia en S(p) = C(p) / (1 + D_T(B,p)/D0). |
| `alfa` | número | ≥ 0 | w(e) = t(e) + α·P(e). |
| `beta` | número | ≥ 0 | R_ef = R_base · (1 + β·z). |
| `paso_combate` | número | 0 < paso ≤ 1 | Intervalo en segundos de la actualización de combate (ver ❓ D-4). Como máximo 1 s: un soldado ataca a lo sumo una vez por actualización y la infantería ataca 1 vez/s, así que un paso mayor perdería ataques. |

**No van en el JSON** (son constantes del enunciado, §6): duración máxima de 300 s, capacidad de 3
soldados por torre, tabla de unidades defensivas, tabla del convoy, máximo de 4 soldados por
helicóptero y de 1 (pie) o 2 (moto) soldados por traslado.

---

## 6. Constantes en código (no configurables)

Decisión del equipo: los valores que el enunciado fija en tablas o en el texto **no** se leen del
JSON; vivirán en `dominio/constantes.py` cuando exista código.

**Justificación.** El enunciado los da como reglas, no como parámetros. Si fueran configurables, un
escenario podría contradecir el enunciado (p. ej. torres de 5 soldados o partidas de 600 s), y
habría que validar además cada valor. Como constantes, todas las pruebas y escenarios juegan con
las mismas reglas y el JSON solo describe lo que el enunciado deja abierto ("presupuesto inicial se
define en JSON", "velocidad, costo y usos configurables", "K configurable", "D0 configurable",
"β se define por escenario", "α configurable", "tiempo de reconstrucción configurable").

Propuesta de contenido (nombres a acordar con Samuel):

| Constante | Valor | Fuente |
|---|---|---|
| `DURACION_MAXIMA` | 300 s | Sección 11 |
| `CAPACIDAD_TORRE` | 3 soldados (ocupantes + reservas) | Secciones 5 y 11 |
| `MAX_SOLDADOS_PIE` | 1 por operación | Sección 7 |
| `MAX_SOLDADOS_MOTO` | 2 por operación | Sección 7 |
| `MAX_SOLDADOS_HELICOPTERO` | 4 | Sección 9 |
| `DESGASTE_MOTO_PUENTE` | 1 de resistencia por moto que termina de cruzar | Sección 8 |

Unidades defensivas (sección 5):

| Tipo (`tipo` en compras) | Costo | Daño | Alcance base | Frecuencia | Objetivo |
|---|---|---|---|---|---|
| `infanteria` | 100 | 10 | 5 u | 1 ataque/s | Máquina viva de menor resistencia actual; empate por ID |
| `francotirador` | 300 | 50 | 20 u | 0,5 ataques/s | Igual que infantería |
| `artillero` | 500 | 100 | 15 u | 0,2 ataques/s | Todas las máquinas vivas a su alcance |

Convoy (sección 6):

| Tipo | Resistencia máxima | Recompensa |
|---|---|---|
| Tanque | 200 HP | 150 |
| Camión | 100 HP | 100 |
| Soldado robot | 50 HP | 50 |

Si el JSON trae alguna de estas claves (p. ej. `duracion_maxima`), se aplica ❓ I-5.

---

## 7. Ejemplo pequeño, válido y completo

```json
{
  "version": 1,
  "nombre": "Ejemplo minimo",
  "parametros": { "K": 2, "D0": 30, "alfa": 1.0, "beta": 0.05, "paso_combate": 0.1 },
  "recursos": {
    "presupuesto": 1200,
    "helicopteros": [
      { "id": "H-1", "velocidad": 10, "costo": 150, "usos_max": 2 }
    ]
  },
  "convoy": { "tanques": 1, "camiones": 1, "robots": 2 },
  "grafo_elevado": {
    "vertices": [
      { "id": "B",  "x": 10, "y": 10, "tipo": "base" },
      { "id": "T1", "x": 35, "y": 20, "tipo": "candidato", "radio_vigilancia": 16, "altura_z": 5 },
      { "id": "T2", "x": 50, "y": 40, "tipo": "candidato", "radio_vigilancia": 12, "altura_z": 0 },
      { "id": "X1", "x": 50, "y": 25, "tipo": "transito" },
      { "id": "H1", "x": 10, "y": 40, "tipo": "helipuerto" }
    ],
    "aristas": [
      { "id": "e1", "u": "B",  "v": "T1", "tiempo_pie": 20, "tiempo_moto": 8 },
      { "id": "e2", "u": "B",  "v": "H1", "tiempo_pie": 25 },
      { "id": "e3", "u": "T1", "v": "X1", "tiempo_pie": 15, "tiempo_moto": 6,
        "es_puente": true, "resistencia_max": 3,
        "tiempo_reconstruccion": 30, "personas_reconstruccion": 2 },
      { "id": "e4", "u": "X1", "v": "T2", "tiempo_pie": 18, "tiempo_moto": 7 },
      { "id": "e5", "u": "H1", "v": "T2", "tiempo_pie": 22, "tiempo_moto": 9 }
    ]
  },
  "grafo_laberinto": {
    "vertices": [
      { "id": "M1", "x": 0,  "y": 25 },
      { "id": "M2", "x": 25, "y": 25 },
      { "id": "M3", "x": 45, "y": 25 },
      { "id": "M4", "x": 70, "y": 25 },
      { "id": "M5", "x": 45, "y": 45 }
    ],
    "entrada": "M1",
    "salida": "M4",
    "corredores": [
      { "id": "c1", "u": "M1", "v": "M2", "longitud": 25, "velocidad": 5 },
      { "id": "c2", "u": "M2", "v": "M3", "longitud": 20, "velocidad": 4 },
      { "id": "c3", "u": "M3", "v": "M4", "longitud": 25, "velocidad": 5 },
      { "id": "c4", "u": "M2", "v": "M5", "longitud": 28, "velocidad": 7 },
      { "id": "c5", "u": "M5", "v": "M4", "longitud": 33, "velocidad": 5.5 }
    ]
  }
}
```

Qué ejercita: una base; dos candidatos con R_V y z; un vértice de tránsito y un helipuerto; una
arista solo a pie (`e2`); un puente (`e3`); G_M con dos rutas de M1 a M4 (por M3 y por M5); un
helicóptero. Este archivo se copiará a `escenarios/` en la tarea F1.

**Verificación de escala** (§0). Coordenadas entre 0 y 70; con β = 0,05:

| Candidato | R_V | Corredores vigilados (distancia al punto medio) | R_ef infantería / francotirador / artillero | Alcance sobre los corredores (distancia mínima al corredor) |
|---|---|---|---|---|
| T1 (35, 20), z = 5 | 16 | c2 (5,00), c4 (15,00) | 6,25 / 25 / 18,75 | Infantería: c2 (5,00). Francotirador y artillero: c1, c2, c3, c4 (≤ 11,18) |
| T2 (50, 40), z = 0 | 12 | c5 (9,01) | 5 / 20 / 15 | Infantería: c5 (0,78). Francotirador: c3, c4, c5, c2 (≤ 15,81). Artillero: c3, c4, c5 (≤ 15) |

Así ambas torres aportan cobertura a S(p) (T1 cubre c2 y c4; T2 cubre c5) y todas las unidades
pueden atacar algún corredor. c4 queda a exactamente 15,00 del punto medio con R_V = 16, dentro
del radio sin estar en el borde.

---

## 8. Errores de validación

### 8.1 Formato de un error

Cada error que devuelve la carga (D1) tiene tres partes:

| Parte | Ejemplo |
|---|---|
| `codigo` | `ARISTA_VERTICE_INEXISTENTE` |
| `ruta` | `grafo_elevado.aristas[3].v` (posición en el JSON; índice desde 0) |
| `mensaje` | `La arista 'e4' de G_E apunta al vértice 'X9', que no existe.` |

La interfaz muestra `ruta: mensaje`. Los mensajes van en español (los ve el usuario); el código y
los comentarios van en inglés. Se acumulan todos los errores posibles en una sola pasada; solo se
corta antes en los casos de la fase 1 y cuando una fase depende de otra (§8.3).

### 8.2 Tabla mensaje → condición exacta

`{...}` indica un valor que se inserta en el mensaje.

**Fase 1 – Lectura** (si falla, no se sigue validando)

| Código | Condición exacta | Mensaje |
|---|---|---|
| `ARCHIVO_ILEGIBLE` | No se puede abrir o leer el archivo. | `No se pudo leer el archivo '{ruta}': {detalle}.` |
| `CODIFICACION_INVALIDA` | El contenido no es UTF-8 válido. | `El archivo no está codificado en UTF-8.` |
| `JSON_MAL_FORMADO` | El texto no es JSON válido. | `JSON mal formado en la línea {linea}, columna {columna}: {detalle}.` |
| `CLAVE_DUPLICADA` | Un mismo objeto JSON repite una clave. | `La clave '{clave}' aparece más de una vez en {ruta}.` |
| `RAIZ_NO_OBJETO` | La raíz no es un objeto. | `El escenario debe ser un objeto JSON.` |
| `VERSION_NO_SOPORTADA` | `version` falta o es distinta de 1. | `Versión de escenario no soportada: {valor}. Se espera 1.` |

**Fase 2 – Estructura y tipos**

| Código | Condición exacta | Mensaje |
|---|---|---|
| `CAMPO_FALTANTE` | Falta un campo obligatorio. | `Falta el campo obligatorio '{campo}' en {ruta}.` |
| `TIPO_INVALIDO` | El valor no es del tipo esperado (objeto, lista, cadena, número, entero, booleano). `bool` no cuenta como número. | `'{ruta}' debe ser {tipo_esperado}; se recibió {tipo_recibido}.` |
| `NUMERO_NO_FINITO` | Número `NaN`, `Infinity` o `-Infinity`. | `'{ruta}' debe ser un número finito.` |
| `ID_VACIO` | `id` es cadena vacía. | `El identificador en {ruta} no puede estar vacío.` |
| `TIPO_POSICION_INVALIDO` | `tipo` de un vértice de G_E no es `base`, `candidato`, `transito` ni `helipuerto`. | `Tipo de posición '{valor}' inválido en {ruta}. Use base, candidato, transito o helipuerto.` |
| `CAMPO_NO_PERMITIDO` | Clave desconocida o campo que no aplica a ese elemento (p. ej. `radio_vigilancia` en un vértice `transito`, `resistencia_max` en una arista que no es puente). Ver ❓ I-5 e I-6. | `El campo '{campo}' no está permitido en {ruta}.` |

**Fase 3 – Valores**

| Código | Condición exacta | Mensaje |
|---|---|---|
| `COORDENADA_NO_POSITIVA_GE` | En G_E, `x <= 0` o `y <= 0`. | `La posición '{id}' de G_E tiene coordenadas ({x}, {y}); deben ser positivas.` |
| `TIEMPO_NO_POSITIVO` | `tiempo_pie`, `tiempo_moto` o `tiempo_reconstruccion` presente y `<= 0`. | `'{campo}' de la arista '{id}' debe ser positivo; se recibió {valor}.` |
| `ARISTA_SIN_MEDIO` | Arista de G_E sin `tiempo_pie` ni `tiempo_moto`. | `La arista '{id}' de G_E no permite ningún medio: indique tiempo_pie, tiempo_moto o ambos.` |
| `RESISTENCIA_INVALIDA` | Puente con `resistencia_max` que no es entero o es `<= 0`. | `La resistencia máxima del puente '{id}' debe ser un entero positivo; se recibió {valor}.` |
| `PUENTE_INCOMPLETO` | `es_puente` es `true` y falta `resistencia_max`, `tiempo_reconstruccion` o `personas_reconstruccion`. | `El puente '{id}' debe indicar '{campo}'.` |
| `PERSONAS_RECONSTRUCCION_INVALIDAS` | `personas_reconstruccion` no es entero positivo. | `Las personas de reconstrucción del puente '{id}' deben ser un entero positivo; se recibió {valor}.` |
| `CANDIDATO_INCOMPLETO` | Vértice `candidato` sin `radio_vigilancia` o sin `altura_z`. | `El candidato '{id}' debe indicar '{campo}'.` |
| `RADIO_VIGILANCIA_NO_POSITIVO` | `radio_vigilancia <= 0`. | `El radio de vigilancia del candidato '{id}' debe ser positivo; se recibió {valor}.` |
| `ALTURA_NEGATIVA` | `altura_z < 0`. | `La altura del candidato '{id}' no puede ser negativa; se recibió {valor}.` |
| `LONGITUD_NO_POSITIVA` | Corredor con `longitud <= 0`. | `La longitud del corredor '{id}' debe ser positiva; se recibió {valor}.` |
| `VELOCIDAD_NO_POSITIVA` | Corredor o helicóptero con `velocidad <= 0`. | `La velocidad de '{id}' debe ser positiva; se recibió {valor}.` |
| `K_NO_POSITIVO` | `K` no es entero o `K <= 0`. | `K debe ser un entero positivo; se recibió {valor}.` |
| `D0_NO_POSITIVO` | `D0 <= 0`. | `D0 debe ser positivo; se recibió {valor}.` |
| `ALFA_NEGATIVO` | `alfa < 0`. | `alfa no puede ser negativo; se recibió {valor}.` |
| `BETA_NEGATIVO` | `beta < 0`. | `beta no puede ser negativo; se recibió {valor}.` |
| `PASO_COMBATE_NO_POSITIVO` | `paso_combate <= 0`. | `paso_combate debe ser positivo; se recibió {valor}.` |
| `PASO_COMBATE_MAYOR_A_1` | `paso_combate > 1`. | `paso_combate no puede superar 1 s (la frecuencia máxima es 1 ataque/s); se recibió {valor}.` |
| `PRESUPUESTO_NEGATIVO` | `presupuesto < 0`. | `El presupuesto inicial no puede ser negativo; se recibió {valor}.` |
| `COSTO_HELICOPTERO_INVALIDO` | `costo` no es entero o es `< 0`. | `El costo del helicóptero '{id}' debe ser un entero no negativo; se recibió {valor}.` |
| `USOS_HELICOPTERO_INVALIDOS` | `usos_max` no es entero o es `<= 0`. | `Los usos máximos del helicóptero '{id}' deben ser un entero positivo; se recibió {valor}.` |
| `CANTIDAD_CONVOY_INVALIDA` | `tanques`, `camiones` o `robots` no es entero o es `< 0`. | `La cantidad de '{campo}' del convoy debe ser un entero no negativo; se recibió {valor}.` |
| `CONVOY_VACIO` | `tanques + camiones + robots == 0`. | `El convoy debe tener al menos una máquina.` |

**Fase 4 – Identidad y referencias**

| Código | Condición exacta | Mensaje |
|---|---|---|
| `ID_DUPLICADO` | Dos elementos del mismo conjunto con igual `id` (vértices de G_E, aristas de G_E, vértices de G_M, corredores de G_M, helicópteros). Ver ❓ I-1. | `El identificador '{id}' está repetido en {conjunto} (posiciones {i} y {j}).` |
| `ARISTA_VERTICE_INEXISTENTE` | `u` o `v` de una arista de G_E no es un vértice de G_E, o de un corredor de G_M no es un vértice de G_M. | `La arista '{id}' de {grafo} apunta al vértice '{vertice}', que no existe.` |
| `ARISTA_LAZO` | `u == v`. Ver ❓ I-4. | `La arista '{id}' de {grafo} une el vértice '{u}' consigo mismo.` |
| `ENTRADA_SALIDA_INEXISTENTE` | `entrada` o `salida` no es un vértice de G_M. | `La {entrada/salida} '{id}' no es un vértice de G_M.` |

**Fase 5 – Reglas globales**

| Código | Condición exacta | Mensaje |
|---|---|---|
| `SIN_BASE` | Cero vértices `base` en G_E. | `G_E debe tener exactamente una base y no tiene ninguna.` |
| `VARIAS_BASES` | Más de un vértice `base`. | `G_E debe tener exactamente una base y tiene {n}: {ids}.` |
| `ENTRADA_IGUAL_SALIDA` | `entrada == salida`. | `La entrada y la salida de G_M deben ser distintas (ambas son '{id}').` |
| `SIN_CAMINO_ENTRADA_SALIDA` | No hay camino de `entrada` a `salida` en G_M. | `No existe camino en G_M desde la entrada '{entrada}' hasta la salida '{salida}'.` |

Nota: no es error que G_E tenga vértices fuera de la componente de la base ni que no haya
candidatos en ella; la planificación (B3/B5) simplemente los excluye o elige cero torres. Ver
❓ I-10.

### 8.3 Dependencias entre fases

- Fase 1 falla → solo se reporta ese error.
- Fases 2 y 3 se reportan completas.
- Fase 4 se evalúa solo sobre los elementos que tienen `id` válido.
- `SIN_CAMINO_ENTRADA_SALIDA` se evalúa solo si G_M no tiene errores en las fases 2–4 y
  `entrada`/`salida` son válidas y distintas (si no, el resultado no tendría sentido).

---

## 9. Regla de carga atómica

1. La interfaz pide el archivo con un selector (no hay rutas fijas) y entrega la ruta a la carga.
2. Se lee y decodifica todo el archivo **antes** de tocar nada.
3. Se valida el diccionario completo y se construyen G_E, G_M, convoy, recursos y parámetros en
   **objetos nuevos y temporales**, usando la clase `Grafo` del equipo (nunca NetworkX).
4. Si hay **al menos un error**, se descartan los objetos temporales y se devuelve la lista de
   errores. El escenario actual (si había uno) queda **exactamente igual**: mismos grafos, mismo
   presupuesto, mismo reloj, mismas torres.
5. Solo si no hay errores, el nuevo `Escenario` **reemplaza** al anterior en una única asignación.
   El reloj lógico arranca en 0 y la planificación de torres se calcula después de cargar.

Por qué en un objeto temporal: si se construyera sobre el escenario actual y el error apareciera a
mitad de camino (por ejemplo en el corredor número 40), quedaría un escenario mezclado entre el
viejo y el nuevo. Validando aparte, el reemplazo es "todo o nada".

**Notas de implementación para D1** (no cambian el contrato):
- `json.loads` de Python acepta `NaN` e `Infinity` por defecto: hay que pasar `parse_constant` que
  los convierta en error `NUMERO_NO_FINITO`.
- `json.loads` se queda en silencio con la última clave repetida: hay que usar `object_pairs_hook`
  para detectar `CLAVE_DUPLICADA`.
- Comprobar `isinstance(valor, bool)` antes que `isinstance(valor, (int, float))`.
- Para `SIN_CAMINO_ENTRADA_SALIDA` se usa la función de conectividad de Samuel (B2,
  `componente_conexa(grafo, origen)`): hay camino si `salida` pertenece a la componente de
  `entrada`. Mientras B2 no exista, las pruebas de D1 usan un stub con esa firma.

---

## 10. Preguntas de integración con el código existente

Hoy el repositorio no tiene clases (`Grafo`, `MinHeap`, `Escenario`), así que no hay diferencias
que reportar. Lo que este contrato **espera** de las APIs del plan del equipo (sección 4):

| API esperada | Uso en la carga | Pregunta para Samuel |
|---|---|---|
| `Grafo.agregar_vertice(id, x, y, **props)` | `props` = `tipo`, `radio_vigilancia`, `altura_z` | ¿`props` se guarda en un diccionario del vértice o en atributos? |
| `Grafo.agregar_arista(id, u, v, **props)` | `props` = `tiempo_pie`, `tiempo_moto`, `es_puente`, `resistencia_max`, … / `longitud`, `velocidad` | ¿`agregar_arista` lanza excepción si `u`/`v` no existen o si el `id` está repetido? (La carga lo valida antes; así no dependemos de la excepción.) |
| `componente_conexa(grafo, origen) -> set[id]` | Verificar camino entrada→salida | ¿Ignora aristas inhabilitadas? En la carga todas están habilitadas, así que da igual aquí, pero importa en B3. |

---

## 11. Decisiones abiertas (❓ para Samuel y Yeferson)

### 11.1 Las 10 decisiones de la Fase 0 (plan del equipo, sección 6)

Se copian sin cerrar. "Propuesta inicial" es la del plan del equipo; "Efecto en el JSON" dice qué
cambia en este contrato según la respuesta.

| # | ❓ Pregunta | Propuesta inicial | Efecto en el JSON |
|---|---|---|---|
| D-1 | ¿Prim o Kruskal para el MST? ¿Qué desempate entre aristas de igual peso? | Prim desde la base con MinHeap; desempate por (peso, id de arista) | Ninguno (solo exige IDs de arista comparables: cadenas). |
| D-2 | ¿Qué "distancia horizontal" usa R_V para vigilar un corredor? | Euclidiana en el plano (x, y) hasta el punto medio del corredor | Ninguno. |
| D-3 | Empates de torres "por menor distancia sobre T_E": ¿tiempo o metros? | D_T(B,p) en tiempo a pie | Ninguno. |
| D-4 | ¿Cada cuánto ocurre la "actualización de combate"? | Paso fijo configurable (p. ej. 0,1 s) y cada soldado con su propio próximo ataque | Si se acepta, se mantiene `parametros.paso_combate`. Si no, se elimina. |
| D-5 | ¿Cómo se mide la distancia soldado–convoy para el alcance? | Euclidiana desde la torre a la posición interpolada del convoy | Ninguno. |
| D-6 | Al reconstruir un puente, ¿quiénes son las N personas y qué pasa si no hay? | Soldados en la base; si no hay N libres, la reconstrucción espera | `personas_reconstruccion` por puente ya está en el contrato. |
| D-7 | ¿Qué aristas permiten pie, moto o ambos? | Campos opcionales `tiempo_pie` y `tiempo_moto`; ausente = no permitido | Ya reflejado en §1.1 y en `ARISTA_SIN_MEDIO`. |
| D-8 | ¿Los soldados pueden quedarse en vértices que no son torre? | Sí, pero no atacan; solo atacan desde torres seleccionadas | Ninguno. |
| D-9 | ¿El helicóptero necesita helipuerto en origen y destino? | Recogida en helipuerto o base; destino cualquier torre habilitada | Ninguno; se asume que los helicópteros empiezan en la base. |
| D-10 | ¿Cuántas motos hay y dónde están? | Definir en el JSON; propuesta: motos ilimitadas que parten con el soldado | Si se aceptan motos ilimitadas, no hay campo. Si se limitan, hay que agregar un campo (p. ej. `recursos.motos`) y su validación. |

### 11.2 Preguntas de integración surgidas al redactar el contrato

| # | ❓ Pregunta | Recomendación (una línea) |
|---|---|---|
| I-1 | ¿Los IDs de aristas comparten espacio de nombres con los de vértices? ¿Y G_E con G_M? | Espacios separados: únicos entre vértices de G_E, entre aristas de G_E, entre vértices de G_M y entre corredores de G_M, como dice el enunciado ("único dentro de G_E"). |
| I-2 | ¿Se permite un puente sin `tiempo_moto`? | Sí: es un puente solo peatonal que nunca se desgasta; es válido y no merece error. |
| I-3 | ¿`tipo` se acepta con mayúsculas o tildes (`Base`, `tránsito`)? | No: exactamente `base`, `candidato`, `transito`, `helipuerto`; cualquier otra forma es `TIPO_POSICION_INVALIDO` (evita normalizaciones ocultas). |
| I-4 | ¿Se permiten aristas paralelas (mismo par u–v) o lazos (u = v)? | Paralelas sí, porque cada arista tiene identidad propia (p. ej. camino y puente entre las mismas posiciones); lazos no (`ARISTA_LAZO`). |
| I-5 | ¿Qué se hace con claves desconocidas (p. ej. `tiempo_pei` o `duracion_maxima`)? | Rechazarlas con `CAMPO_NO_PERMITIDO`: detecta errores de tipeo y evita creer que una constante es configurable. |
| I-6 | ¿Qué pasa si un vértice no candidato trae `radio_vigilancia`/`altura_z`, o una arista no puente trae datos de puente? | Error `CAMPO_NO_PERMITIDO`, por la misma razón que I-5. |
| I-7 | ¿Se acepta un convoy con 0 máquinas? | No (`CONVOY_VACIO`): la partida terminaría en el segundo 0 con victoria por eliminación sin simular nada. |
| I-8 | ¿Puede una arista de G_E empezar inhabilitada (p. ej. un puente ya destruido)? | No por ahora: todas inician habilitadas y no hay campo `habilitada`; simplifica la carga y el enunciado no lo pide. |
| I-9 | ¿El costo del helicóptero puede ser 0? | Sí (entero ≥ 0): no rompe ninguna regla y sirve para escenarios de prueba. |
| I-10 | ¿Es error que la base no tenga ningún candidato en su componente? | No: es un escenario válido (cero torres); la GUI lo muestra y la bitácora lo explica. |
| I-11 | ¿Los identificadores pueden ser números en el JSON (`"id": 3`)? | No: solo cadenas, para que el desempate lexicográfico sea único y no mezcle `3 < "10"`. |

---

## 12. Historial

| Fecha | Cambio | Autor |
|---|---|---|
| 2026-11-24 | Borrador inicial | Yeferson |
| 2026-11-24 | IDs generados con 3 dígitos rellenados con ceros (§0, §3) | Yeferson |
