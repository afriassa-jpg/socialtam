# Funcionalidad extra: resultados en «grande»

Generado por `python analisis/extra_reporte.py datos/grande`. Python 3.13.18, Linux 6.18.44-fc-v1098. 3,000 usuarios, 19,345 amistades.

## 1. Comunidades (propagación de etiquetas)

Pesos w + 1, máximo 100 iteraciones; grupos de menos de 5 → periferia.

| semilla | grupos ≥ 5 | tamaños de los grupos ≥ 100 | periferia | Q | iteraciones | convergió | ms |
|---|---|---|---|---|---|---|---|
| 2026 | 17 | [357, 355, 355, 355, 355, 354, 354, 354] | 104 | 0.8747 | 8 | sí | 64 |
| 2027 | 18 | [357, 355, 355, 355, 355, 354, 354, 354] | 101 | 0.8747 | 6 | sí | 52 |
| 2028 | 18 | [357, 355, 355, 355, 355, 354, 354, 354] | 98 | 0.8748 | 6 | sí | 75 |

Estabilidad, índice de Rand ajustado (1 = misma partición):

- 2026–2027: 0.999970
- 2026–2028: 0.999990
- 2027–2028: 0.999980

Grupos con la semilla 2026:

| tamaño | menor id | carrera dominante | proporción |
|---|---|---|---|
| 357 | 10 | Relaciones Internacionales | 144/357 = 40% |
| 355 | 1 | Ingeniería Industrial | 139/355 = 39% |
| 355 | 2 | Derecho | 135/355 = 38% |
| 355 | 3 | Contaduría | 131/355 = 37% |
| 355 | 6 | Administración | 143/355 = 40% |
| 354 | 7 | Ingeniería Industrial | 142/354 = 40% |
| 354 | 17 | Ingeniería en Negocios | 134/354 = 38% |
| 354 | 27 | Ciencia de Datos | 145/354 = 41% |
| 9 | 353 | Ciencia Política | 2/9 = 22% |
| 8 | 134 | Derecho | 2/8 = 25% |
| 7 | 216 | Actuaría | 2/7 = 29% |
| 7 | 295 | Ciencia Política | 2/7 = 29% |
| 6 | 144 | Actuaría | 2/6 = 33% |
| 5 | 183 | Actuaría | 1/5 = 20% |
| 5 | 305 | Administración | 1/5 = 20% |
| 5 | 365 | Contaduría | 2/5 = 40% |
| 5 | 953 | Ciencia de Datos | 2/5 = 40% |

## 2. Críticas (Tarjan iterativo)

- Puentes: 157; con 0 interacciones: 5; unen comunidades distintas: 41; separan a 1 solo usuario: 50
- Puntos de articulación: 111; tiempo de una pasada (puentes y articulaciones): 5.9 ms

Los 10 puentes que más usuarios separan (a, b, interacciones, separados; ★ une comunidades):

- (630, 1376, 18, 150)
- (18, 1376, 14, 149)
- ★ (18, 2575, 10, 148)
- (2110, 2575, 10, 147)
- ★ (2057, 2110, 4, 144)
- (1724, 2057, 12, 142)
- (1724, 2685, 12, 137)
- (134, 2685, 8, 136)
- (134, 1844, 5, 132)
- (398, 1844, 4, 131)

Articulaciones con más piezas (id, piezas): [(302, 4), (479, 4), (561, 4), (1311, 4), (1516, 4), (1538, 4), (1734, 4), (2110, 4), (134, 3), (305, 3)]

## 3. Bloom Filter de descartes

n = 50 × 3,000 usuarios = 150,000 descartes, p = 1%: m = 1,437,759 bits (176 KB), k = 7.
Tasa medida con 100,000 pares nunca insertados:

| insertados | llenado | teórica (1 − e^(−kn/m))^k | medida | falsos negativos |
|---|---|---|---|---|
| 15,000 | 10% | 0.00000 | 0.00000 | 0 |
| 37,500 | 25% | 0.00000 | 0.00003 | 0 |
| 75,000 | 50% | 0.00025 | 0.00027 | 0 |
| 112,500 | 75% | 0.00237 | 0.00233 | 0 |
| 150,000 | 100% | 0.01004 | 0.00975 | 0 |
| 225,000 | 150% | 0.05788 | 0.05816 | 0 |

Memoria de un set de tuplas (a, b), medida con tracemalloc sobre 150,000 pares: 147 bytes por descarte con ints propios en cada tupla, 84 si las tuplas comparten ints ya existentes.
Extrapolación lineal a 10⁶ usuarios × 50 = 5×10⁷ descartes: set ≈ 7.4 GB (≈ 4.2 GB compartiendo ints); Bloom con p = 1 %: m = 479,252,919 bits = 59.9 MB, k = 7 (exacto por la fórmula).

## 4. Conteo de cadenas mínimas (programación dinámica sobre el BFS)

| a | b | saltos | cadenas mínimas | nota |
|---|---|---|---|---|
| 2666 | 52 | 2 | 16 | primera sugerencia del hub (16 amigos en común) |
| 488 | 1309 | 4 | 2 | al azar (semilla 2026) |
| 2059 | 2097 | 5 | 10 | al azar (semilla 2026) |
| 2651 | 421 | 6 | 5 | al azar (semilla 2026) |
| 915 | 2462 | 14 | 18 | al azar (semilla 2026) |

Tiempo para (915, 2462): conteo 0.49 ms contra BFS solo 0.19 ms (mediana de 21).
