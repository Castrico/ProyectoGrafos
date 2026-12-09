# Manual de usuario

**La derrota del dictador General P. Tardo.** Usted defiende un corredor: un convoy enemigo de
tanques, camiones y robots atraviesa un laberinto (G_M) desde la entrada hasta la salida. Usted
compra soldados, los lleva a las torres de la red elevada (G_E) y desde allí atacan al convoy.

- **Gana** si destruye todas las máquinas, o si resiste 300 s sin que ninguna llegue a la salida.
- **Pierde** si una máquina viva llega a la salida.

## 1. Instalación y ejecución

Necesita Python 3.10 o superior y Pygame 2.6 o superior.

```bash
pip install -r requirements.txt
```

Para abrir el programa:

```bash
python main.py
```

También puede abrirlo con un escenario ya cargado:

```bash
python main.py escenarios/01_valle_de_los_puentes.json
```

## 2. La ventana

```
+-------------------------------- barra de botones --------------------------------+
|                                                    |  mensaje de la última acción  |
|                    MAPA                            |  Indicadores y máquinas       |
|   (G_E y G_M en las mismas coordenadas)            |  Comprar soldados             |
|                                                    |  Medio de transporte          |
+----------------------------------------------------+  Lista de soldados            |
|      BITÁCORA: qué pasó y por qué                  |                               |
+----------------------------------------------------+-------------------------------+
```

### Símbolos del mapa

| Símbolo | Significado |
|---|---|
| Cuadrado amarillo | Base (aparecen los soldados comprados) |
| Triángulo blanco con `n/3 +r` | Torre seleccionada: `n` soldados presentes, `r` lugares reservados por soldados en camino |
| Círculo gris hueco | Candidato no seleccionado |
| Círculo con `H` | Helipuerto |
| Punto gris pequeño | Posición de tránsito |
| Línea verde | Conexión que forma parte del árbol de expansión mínima (MST) |
| Línea marrón con `r/R` | Puente con su resistencia actual y máxima (naranja: en reconstrucción; rojo discontinuo: destruido) |
| Punto en la mitad de una conexión | Esa conexión solo se puede recorrer a pie |
| Corredor azul grueso | Corredor de G_M vigilado por alguna torre (cobertura) |
| Círculo azul fino | Radio de vigilancia R_V de una torre |
| Círculos de color alrededor de una torre | Alcance efectivo de cada soldado en ella |
| Línea discontinua naranja | Ruta que el convoy planea seguir |
| Círculo rojo con número | El convoy (número = máquinas vivas) |
| Puntos verde, azul, morado | Soldados: infantería, francotirador, artillero (borde blanco = seleccionado; borde rojo = detenido) |
| Triángulo cian | Helicóptero (relleno mientras vuela; entre paréntesis, soldados a bordo) |
| Línea amarilla | Vista previa de la ruta hacia la posición bajo el ratón |

## 3. Cómo jugar

1. **Cargar** (botón o tecla **L**). Se abre el selector de archivos del sistema. Si no está
   disponible (sin tkinter), aparece un cuadro donde puede escribir la ruta o elegir un `.json`
   encontrado en la carpeta actual.
   - Si el archivo tiene errores, la bitácora los muestra todos (campo y motivo) y se conserva el
     escenario anterior.
2. **Planificar** (tecla **P**). Calcula el MST desde la base y elige las torres con la puntuación
   S(p) = C(p) / (1 + D_T/D0).
   - La bitácora explica cada iteración: puntaje, cobertura nueva y desempates.
3. **Comprar soldados** (botones o teclas **1**, **2**, **3**):
   - infantería, 100;
   - francotirador, 300;
   - artillero, 500.

   Aparecen en la base. No puede gastar más de lo disponible.
4. **Mover soldados.**
   1. Elija el medio: **A pie** (1 soldado), **Moto** (hasta 2) o **Helicóptero** (hasta 4).
      Para el helicóptero, elija también cuál usar.
   2. Seleccione soldados haciendo clic en la lista de la derecha. También puede hacer clic en
      una posición del mapa sin nada seleccionado: se seleccionan los soldados libres que estén
      allí.
   3. Pase el ratón sobre el destino para ver la ruta propuesta, y haga clic para dar la orden.
   4. Clic derecho o **Esc** limpia la selección.

   Reglas que conviene recordar:
   - Una torre admite 3 soldados contando los que ya van en camino (reservas).
   - El helicóptero recoge solo en la base o en un helipuerto. Cobra su costo una vez por
     operación y gasta un uso.
   - Si la torre de destino del helicóptero se llena, los soldados que sobran van a la torre con
     lugar más cercana. Si no hay ninguna, vuelven a la base.
   - Una moto que termina de cruzar un puente le quita 1 de resistencia. En 0 el puente colapsa:
     los soldados libres en la base lo reconstruyen cuando hay suficientes.
   - Un soldado cuyo camino queda cortado recalcula la ruta. Si no hay otra, queda **detenido**
     y sigue solo cuando el puente se reconstruye.
5. **Iniciar / Pausa** (tecla **Espacio**). El reloj avanza en segundos lógicos.
   - **+** y **−** cambian la velocidad (×0,5 a ×8).
   - Puede comprar y dar órdenes con el juego en pausa o en marcha.
6. **Capas:** **M** muestra u oculta el MST, **C** la cobertura y **A** los alcances.
   **Puntajes (S)** abre, sobre el mapa, la tabla de la planificación:
   - D_T y corredores vigilados de cada candidato;
   - S(p) y C(p) de cada candidato en cada iteración, con la torre elegida resaltada;
   - los candidatos fuera de la componente de la base y el motivo de cada elección.
7. **Bitácora:** use la rueda del ratón sobre ella para leer eventos anteriores. Cada línea
   explica qué pasó y por qué, por ejemplo:
   - por qué el convoy eligió un corredor (t, P y w de cada opción);
   - quién atacó a quién;
   - qué puente colapsó;
   - por qué se rechazó una orden (en rojo).
8. **Resultado:** al terminar, un cuadro muestra el tipo de victoria o derrota, el tiempo, las
   máquinas destruidas y el presupuesto final.

## 4. Atajos de teclado

| Tecla | Acción |
|---|---|
| L | Cargar escenario |
| P | Planificar (MST y torres) |
| Espacio | Iniciar / pausar |
| + / − | Velocidad de la simulación |
| 1 / 2 / 3 | Comprar infantería / francotirador / artillero |
| M / C / A | Capas: MST / cobertura / alcances |
| S | Panel de puntajes S(p) de la selección de torres (Esc también lo cierra) |
| Esc / clic derecho | Limpiar la selección |

## 5. Escribir sus propios escenarios

El formato está en `docs/CONTRATO_JSON.md`, y hay ejemplos comentados en `docs/ESCENARIOS.md`.

Consejo: use coordenadas entre 0 y 100 y ponga los candidatos a pocas unidades de los
corredores. Los alcances son de 5, 15 y 20 unidades.
