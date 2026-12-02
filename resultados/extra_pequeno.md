# Funcionalidad extra: resultados en «pequeno»

Generado por `python analisis/extra_reporte.py datos/pequeno`. Python 3.13.18, Linux 6.18.44-fc-v1098. 30 usuarios, 71 amistades.

## 1. Comunidades (propagación de etiquetas)

Pesos w + 1, máximo 100 iteraciones; grupos de menos de 5 → periferia.

| semilla | grupos ≥ 5 | tamaños de los grupos ≥ 100 | periferia | Q | iteraciones | convergió | ms |
|---|---|---|---|---|---|---|---|
| 2026 | 2 | [] | 11 | 0.5140 | 3 | sí | 0 |
| 2027 | 2 | [] | 7 | 0.5104 | 3 | sí | 0 |
| 2028 | 2 | [] | 11 | 0.5140 | 3 | sí | 0 |

Estabilidad, índice de Rand ajustado (1 = misma partición):

- 2026–2027: 0.807841
- 2026–2028: 1.000000
- 2027–2028: 0.807841

Grupos con la semilla 2026:

| tamaño | menor id | carrera dominante | proporción |
|---|---|---|---|
| 11 | 2 | Computación | 3/11 = 27% |
| 8 | 3 | Actuaría | 4/8 = 50% |

## 2. Críticas (Tarjan iterativo)

- Puentes: 6; con 0 interacciones: 1; unen comunidades distintas: 1; separan a 1 solo usuario: 4
- Puntos de articulación: 4; tiempo de una pasada (puentes y articulaciones): 0.0 ms

Los 10 puentes que más usuarios separan (a, b, interacciones, separados; ★ une comunidades):

- (26, 28, 39, 4)
- ★ (12, 26, 8, 3)
- (12, 15, 33, 1)
- (12, 18, 0, 1)
- (13, 22, 4, 1)
- (22, 25, 27, 1)

Articulaciones con más piezas (id, piezas): [(12, 3), (22, 2), (26, 2), (28, 2)]

## 3. Bloom Filter de descartes

n = 50 × 30 usuarios = 1,500 descartes, p = 1%: m = 14,378 bits (2 KB), k = 7.
Tasa medida con 100,000 pares nunca insertados:

| insertados | llenado | teórica (1 − e^(−kn/m))^k | medida | falsos negativos |
|---|---|---|---|---|
| 150 | 10% | 0.00000 | 0.00000 | 0 |
| 375 | 25% | 0.00000 | 0.00001 | 0 |
| 750 | 50% | 0.00025 | 0.00027 | 0 |
| 1,125 | 75% | 0.00237 | 0.00247 | 0 |
| 1,500 | 100% | 0.01004 | 0.01011 | 0 |
| 2,250 | 150% | 0.05788 | 0.05541 | 0 |

Memoria de un set de tuplas (a, b), medida con tracemalloc sobre 1,500 pares: 152 bytes por descarte con ints propios en cada tupla, 143 si las tuplas comparten ints ya existentes.
Extrapolación lineal a 10⁶ usuarios × 50 = 5×10⁷ descartes: set ≈ 7.6 GB (≈ 7.2 GB compartiendo ints); Bloom con p = 1 %: m = 479,252,919 bits = 59.9 MB, k = 7 (exacto por la fórmula).

## 4. Conteo de cadenas mínimas (programación dinámica sobre el BFS)

| a | b | saltos | cadenas mínimas | nota |
|---|---|---|---|---|
| 27 | 19 | 2 | 5 | primera sugerencia del hub (5 amigos en común) |
| 4 | 11 | sin camino | — | al azar (semilla 2026) |
| 17 | 17 | 0 | 1 | al azar (semilla 2026) |
| 21 | 28 | 3 | 1 | al azar (semilla 2026) |
| 4 | 29 | 3 | 1 | al azar (semilla 2026) |

Tiempo para (4, 29): conteo 0.01 ms contra BFS solo 0.00 ms (mediana de 21).
