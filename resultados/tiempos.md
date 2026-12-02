# Tiempos de SocialTAM

Generado por `python bench.py grande` (no editar a mano). Python 3.13.18 (CPython), CPU: Intel(R) Xeon(R) Processor @ 2.10GHz, sistema: Linux 6.18.44-fc-v1098.
Conjunto: 3,000 usuarios, 19,345 amistades, K = 19. Semilla 2026. Tiempo total de la medición: 20.6 s.

Método: `time.perf_counter`, calentamiento antes de medir, recolector de basura apagado durante cada medición. Mediana y p95 (rango más cercano) en milisegundos.

## 1. Operaciones

Casos fijos tomados de los datos: hub = 2666 (mayor grado, 240 amigos), aislado = 1064, extremos de la cadena larga = 2967 y 151 (88 saltos, doble barrido BFS), par entre componentes = (1, 341). Consultas aleatorias con random.Random(2026).

| operación | caso | repeticiones | mediana (ms) | p95 (ms) |
|---|---|---|---|---|
| carga | Grafo.desde_carpeta (lectura + adj + Trie + AVL) | 10 | 104.0700 | 161.4074 |
| separacion | 300 pares aleatorios | 300 | 0.5710 | 2.3220 |
| separacion | extremos de la cadena larga 2967–151 | 30 | 2.2407 | 2.4362 |
| separacion | componentes distintas 1–341 (sin camino) | 30 | 2.4314 | 3.5295 |
| ksaltos | 300 usuarios aleatorios, k = 1 | 300 | 0.0028 | 0.0040 |
| ksaltos | 300 usuarios aleatorios, k = 2 | 300 | 0.0551 | 0.0821 |
| ksaltos | 300 usuarios aleatorios, k = 3 | 300 | 0.2863 | 0.3982 |
| ksaltos | hub 2666, k = 2 | 30 | 0.2331 | 0.2878 |
| ksaltos | extremo 2967, k = n (toda la componente) | 30 | 2.9081 | 3.0191 |
| ksaltos | aislado 1064, k = 3 | 30 | 0.0007 | 0.0012 |
| solida | 100 pares aleatorios | 100 | 7.0071 | 14.8432 |
| solida | extremos de la cadena larga 2967–151 | 20 | 10.7983 | 11.3935 |
| solida | componentes distintas 1–341 (sin camino) | 20 | 10.9761 | 16.2256 |
| troncal | bosque completo | 20 | 18.6317 | 25.8300 |
| sugerir | 300 usuarios aleatorios | 300 | 0.1090 | 0.1633 |
| sugerir | hub 2666 (240 amigos) | 30 | 0.3817 | 0.4605 |
| sugerir | aislado 1064 | 30 | 0.0005 | 0.0008 |
| buscar | los 55 prefijos de 3 letras presentes | 55 | 0.0021 | 0.0039 |
| buscar | «mar» | 100 | 0.0012 | 0.0014 |
| buscar | «ÓSC» (mayúsculas y acento) | 100 | 0.0011 | 0.0012 |
| buscar | «zzq» (sin resultados) | 100 | 0.0007 | 0.0008 |
| ranking | top k = 10 | 100 | 0.0017 | 0.0021 |
| ranking | top k = 100 | 100 | 0.0133 | 0.0142 |
| ranking | top k = 3000 | 100 | 0.4049 | 0.4667 |
| agregar_amistad | 300 pares aleatorios (incluye actualizar ranking) | 300 | 0.0176 | 0.0238 |
| eliminar_amistad | los mismos 300 pares | 300 | 0.0160 | 0.0231 |

## 2. Alternativas medidas

### Ranking: AVL vs Skip List vs reordenar

Las tres estructuras reciben los mismos 5000 cambios de grado de ±1 y dan el mismo top 100 (verificado).

| estructura | operación | mediana (ms) | p95 (ms) |
|---|---|---|---|
| AVL | construir con los n usuarios | 13.0003 | 13.3366 |
| AVL | cambiar grado (5000 cambios) | 0.0084 | 0.0120 |
| AVL | top 10 | 0.0017 | 0.0025 |
| AVL | top 100 | 0.0134 | 0.0181 |
| Skip List | construir con los n usuarios | 8.3662 | 9.6339 |
| Skip List | cambiar grado (5000 cambios) | 0.0057 | 0.0091 |
| Skip List | top 10 | 0.0013 | 0.0022 |
| Skip List | top 100 | 0.0094 | 0.0111 |
| reordenar | construir con los n usuarios | 0.0150 | 0.0225 |
| reordenar | cambiar grado (5000 cambios) | 0.0002 | 0.0004 |
| reordenar | top 10 | 0.8583 | 0.9419 |
| reordenar | top 100 | 0.8410 | 0.9099 |

### Búsqueda por prefijo: Trie vs bisect vs lineal

Las tres devuelven los mismos ids para cada consulta (verificado). r = resultados promedio por consulta.

| estructura | largo del prefijo | consultas | r promedio | mediana (ms) | p95 (ms) |
|---|---|---|---|---|---|
| Trie | 1 | 21 | 142.9000 | 0.0011 | 0.0017 |
| bisect | 1 | 21 | 142.9000 | 0.0218 | 0.0588 |
| lineal | 1 | 21 | 142.9000 | 0.0797 | 0.0936 |
| Trie | 3 | 55 | 54.5000 | 0.0010 | 0.0013 |
| bisect | 3 | 55 | 54.5000 | 0.0085 | 0.0151 |
| lineal | 3 | 55 | 54.5000 | 0.0794 | 0.0967 |
| Trie | 8 | 300 | 3.8000 | 0.0015 | 0.0018 |
| bisect | 8 | 300 | 3.8000 | 0.0019 | 0.0031 |
| lineal | 8 | 300 | 3.8000 | 0.0791 | 0.0978 |

Memoria (tracemalloc): Trie 9.49 MB (31,573 nodos) contra arreglo para bisect 0.36 MB.

### Adyacencia: dict de dicts vs matriz n×n

n = 3,000, m = 19,345: la matriz tiene 9,000,000 celdas y solo el 0.43 % son amistades. BFS completo desde 5 fuentes aleatorias (mismas distancias en ambas, verificado); «¿son amigos?» sobre 2000 amistades.

| representación | memoria (MB) | BFS mediana (ms) | BFS p95 (ms) | ¿son amigos? mediana (ms) |
|---|---|---|---|---|
| dict de dicts | 1.7822 | 2.3940 | 2.5624 | 0.0002 |
| matriz n×n | 69.0867 | 190.9578 | 207.6693 | 0.0003 |

BFS en matriz / BFS en dict = 79.8×; memoria matriz / dict = 38.8×.

## 3. Escalamiento en subgrafos inducidos

Subgrafos: los primeros N usuarios en orden BFS desde el hub 2666 (cada prefijo es conexo); el último es el conjunto completo. BFS y Dijkstra (árbol completo, sin parada temprana) recorren la componente del hub, con su n y su m; Prim recorre todo el subgrafo. K igual al del conjunto completo. 30 rondas intercaladas. Razones en nanosegundos: si el análisis es correcto, la razón que le corresponde a cada algoritmo es casi constante.

| algoritmo | N | n | m | mediana (ms) | p95 (ms) | t/(n+m) (ns) | t/((n+m)·log₂ n) (ns) |
|---|---|---|---|---|---|---|---|
| BFS | 750 | 750 | 4,301 | 0.8327 | 1.0408 | 164.8555 | 17.2610 |
| Dijkstra | 750 | 750 | 4,301 | 2.4156 | 3.3717 | 478.2511 | 50.0747 |
| Prim | 750 | 750 | 4,301 | 3.2808 | 5.0858 | 649.5294 | 68.0082 |
| BFS | 1,500 | 1,500 | 9,333 | 1.6853 | 2.2929 | 155.5740 | 14.7453 |
| Dijkstra | 1,500 | 1,500 | 9,333 | 5.4871 | 8.7059 | 506.5204 | 48.0080 |
| Prim | 1,500 | 1,500 | 9,333 | 7.6671 | 11.2147 | 707.7497 | 67.0805 |
| BFS | 2,250 | 2,250 | 14,376 | 2.5524 | 3.3723 | 153.5210 | 13.7864 |
| Dijkstra | 2,250 | 2,250 | 14,376 | 8.2260 | 12.4317 | 494.7684 | 44.4308 |
| Prim | 2,250 | 2,250 | 14,376 | 12.0069 | 16.9268 | 722.1756 | 64.8522 |
| BFS | 3,000 | 2,987 | 19,333 | 3.5221 | 4.1148 | 157.7987 | 13.6688 |
| Dijkstra | 3,000 | 2,987 | 19,333 | 11.1678 | 13.1278 | 500.3510 | 43.3411 |
| Prim | 3,000 | 3,000 | 19,345 | 16.9509 | 21.1177 | 758.5998 | 65.6754 |

| algoritmo | razón del análisis | máx/mín de esa razón | máx/mín de la otra |
|---|---|---|---|
| BFS | t/(n+m) | 1.0738 | 1.2628 |
| Dijkstra | t/((n+m)·log₂ n) | 1.1554 | 1.0591 |
| Prim | t/((n+m)·log₂ n) | 1.0487 | 1.1679 |

Entre N = 750 y N = 3,000, n+m crece 4.4× pero log₂ n solo 1.21×: en este rango el factor log n es difícil de distinguir del ruido.

## 4. Experimento: ¿por qué K = mediana fija y no normalizar por el máximo?

Se agrega la amistad 2967–151 con 2,000 interacciones (une los extremos de la cadena larga; el máximo previo era 265) y se recalculan las cadenas más sólidas de 400 pares aleatorios de la componente mayor. Una cadena que no usa la amistad nueva no debería cambiar: nada de ella cambió.

| modelo | K antes | K después | usan la nueva | no la usan | no la usan y cambiaron |
|---|---|---|---|---|---|
| K = mediana (fija al cargar) | 19 | 19 | 18 | 382 | 0 |
| K = máximo de interacciones (recalculado) | 265 | 2,000 | 18 | 382 | 89 |
