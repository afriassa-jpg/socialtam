# Banco de preguntas: SocialTAM

Jorge Ruvalcaba y Ángel Frías · generado por `python presentacion/generar_presentacion.py` desde `resultados/`
y desde los datos (no editar los números a mano: edita `presentacion/plantillas/banco_preguntas.md`).

Cada respuesta cabe en 2 o 3 líneas dichas en voz alta. Entre corchetes, de dónde sale el número.
Regla para contestar: primero la decisión, luego la complejidad contra la alternativa, luego el dato medido.

## A. Estructuras del lenguaje

**1. ¿Cómo está hecho un `dict` de Python por dentro y cuánto cuesta buscar?**
Tabla hash con direccionamiento abierto: un arreglo de índices y otro denso de entradas (hash, clave, valor) en
orden de inserción. Las colisiones se resuelven sondeando otras casillas con una secuencia pseudoaleatoria
(«perturbación»); al llenarse a 2/3 se redimensiona y se reinsertan todas: costo amortizado O(1). Búsqueda O(1)
esperado, O(n) en el peor caso si todas las claves colisionan.

**2. ¿Y un `set`? ¿Por qué `visitados` es un set y no una lista?**
Es la misma idea sin valores: tabla hash con direccionamiento abierto (sondeo lineal corto y luego perturbación) que
crece al pasar de ≈60 % de ocupación. `v in visitados` es O(1) esperado; en una lista sería O(n) y el BFS pasaría
a O(n·(n+m)).

**3. ¿Qué es `heapq` y por qué hablan de «inserción perezosa»?**
Un heap binario mínimo guardado en una lista: los hijos de i están en 2i+1 y 2i+2; `heappush` sube el elemento y
`heappop` baja la raíz, ambos O(log n). No tiene *decrease-key* porque no sabe en qué posición está cada vértice.
Por eso, al mejorar una distancia insertamos otra tupla y, al sacar una entrada de un vértice ya cerrado, la
ignoramos. El heap llega a O(m) entradas y log m ≤ 2 log n, así que el costo sigue siendo O((n+m) log n).

**4. ¿Por qué la cola del BFS es `deque` y no `list`?**
`list.pop(0)` recorre toda la lista: O(n) por extracción y O(n²) el BFS. `deque` es una lista doblemente ligada de
bloques: `popleft` es O(1).

## B. Representación del grafo

**5. ¿Por qué diccionario de diccionarios y no matriz de adyacencia?**
Con n = 3,000 la matriz tiene 9,000,000 celdas y solo el 0.43 % son amistades. Medido: matriz 69.1 MB
contra 1.8 MB (39×), y su BFS 191.0 ms contra 2.39 ms (80×), porque visitar un vértice
recorre n celdas: O(n²) contra O(n+m). [resultados/tiempos.md, §2]

**6. ¿Y por qué no lista de adyacencia simple (lista de vecinos sin hash)?**
«¿Son amigos?» costaría O(grado), hasta 240 con el hub 2666; con el dict interno es O(1) esperado, y
además guardamos las interacciones como valor. Recorrer vecinos cuesta lo mismo en ambas.

**7. ¿Por qué no usar un Bloom Filter para «¿son amigos?», si en descartes sí lo usan?**
Las 19,345 amistades caben en memoria en una estructura exacta con consulta O(1). Un falso positivo declararía amigas a
dos personas que no lo son: un resultado incorrecto de BFS, Dijkstra o Prim. En descartes un falso positivo solo
esconde una sugerencia válida y nunca reaparece una descartada; ahí el ahorro (≈7.4 GB contra 59.9 MB
con 5×10⁷ descartes) sí paga el error. [resultados/extra_grande.md, §3]

## C. Grados de separación y k saltos

**8. ¿Por qué BFS da el número mínimo de saltos?**
Visita por capas: todos los vértices a distancia d salen de la cola antes que cualquiera a distancia d+1. Cuando b
se descubre por primera vez, se descubre desde la capa más cercana posible; por eso paramos ahí. O(n+m).

**9. ¿Por qué no calcular todas las distancias una vez con Floyd–Warshall?**
Es O(n³) = 2.7×10¹⁰ operaciones con n = 3000 y O(n²) de memoria, y cualquier `agregar` o `eliminar` lo invalida.
Lo usamos como oráculo en los tests sobre pequeño (30 usuarios), donde sí es barato.

**10. ¿Qué devuelven k = 0, k negativo y k ≥ n en `ksaltos`?**
k = 0: lista vacía (u no se cuenta). k < 0: error con mensaje. k ≥ n: toda la componente de u sin u. El BFS no
expande la capa k, así que el costo es O(n+m) en el peor caso y mucho menos con k chico
(0.286 ms con k = 3). [tiempos.md, §1]

**11. ¿Por qué todos los recorridos son iterativos? Pero el AVL sí es recursivo, ¿no es contradictorio?**
La recursión de Python se corta en 1000 marcos y grande ya tiene una cadena de 88 saltos (2967–151);
un conjunto sorpresa con una cadena más larga tumbaría un DFS recursivo. En el AVL la profundidad es la altura del
árbol: 13 con 3,000 usuarios (cota 1.44·log₂(n+2) = 16.6), y con 10⁹ usuarios no pasaría de 43.

## D. Cadena más sólida

**12. ¿Qué es exactamente la solidez y por qué esa fórmula?**
p(e) = (w+1)/(w+1+K) con K = max(1, mediana de interacciones) = 19 en grande. Solidez = Π p(e): la probabilidad
de que una presentación llegue si cada amigo la reenvía con probabilidad p(e). Toda amistad cuenta (una débil hunde
la cadena) y una amistad típica vale ≈ 0.5 (con w = K, p = 0.5128).

**13. ¿Por qué no sumar las interacciones y quedarse con la cadena de suma máxima?**
Maximizar una suma en caminos simples es el problema del camino más largo, NP-difícil: con todos los pesos 1
decide si hay camino hamiltoniano. Dijkstra con pesos negados no es correcto porque hay pesos negativos. Además,
una cadena más larga siempre sumaría más aunque tenga una amistad débil.

**14. ¿Por qué no el cuello de botella (la cadena cuya amistad más débil sea lo más fuerte posible)?**
Depende de una sola amistad e ignora las demás, y el enunciado pide considerarlas todas. En pequeño, para 1 → 4 el
cuello elige 1–14–10–30–8–27–17–4 (7 saltos, Π p = 0.0262) y nosotros 1–28–2–17–4
(4 saltos, Π p = 0.0885). [resultados/pares_pequeno.txt]

**15. ¿Cómo usan Dijkstra si quieren un máximo de un producto?**
Maximizar Π p(e) es minimizar −ln Π p(e) = Σ −ln p(e), porque −ln es decreciente. Como 0 < p(e) < 1 (K ≥ 1), cada
costo −ln p(e) es > 0, y Dijkstra es correcto con costos no negativos. O((n+m) log n): 7.01 ms por consulta.

**16. Demuestren en una frase por qué Dijkstra es correcto aquí.**
Cuando un vértice sale del heap con costo c, cualquier otro camino hacia él pasa por un vértice aún en el heap con
costo ≥ c y luego suma costos ≥ 0, así que no puede ser menor: c es definitivo. Con un costo negativo esto falla.

**17. ¿Qué pasa con las amistades de 0 interacciones?**
p = 1/(1+K) = 0.05 > 0: siguen siendo amistad, muy penalizada. Hay 387 en grande y 5 son puentes;
si valieran 0 (o se borraran), pares conectados darían «sin camino».

**18. ¿Por qué K es la mediana fija al cargar y no el máximo de interacciones?**
Con K = máximo, agregar una amistad muy fuerte cambia K y con ello cadenas que no la usan. Medido: agregando
2967–151 con 2,000 interacciones, de 382 cadenas que no la usan cambiaron
89 con K = máximo y 0 con K = mediana fija. [tiempos.md, §4]

**19. ¿Por qué la cadena más sólida puede tener más saltos que la más corta? Den un ejemplo.**
Porque cada amistad débil multiplica por un factor chico. En grande, 2666 → 714: el camino más corto es de
1 salto y la cadena más sólida de 4 (solidez 0.3332). En pequeño, 115 de
328 pares conectados tienen una cadena más sólida más larga que la más corta.

**20. ¿Cómo desempatan dos cadenas con la misma solidez?**
La tupla del heap es (costo, saltos, id): gana la de menos saltos y luego el menor id. Así el resultado no depende
del orden de las filas del CSV.

## E. Red troncal

**21. ¿Por qué Prim con −w da el bosque de peso máximo? (propiedad del corte)**
Para cualquier corte, la amistad más pesada que lo cruza pertenece a algún bosque de peso máximo: si un bosque no la
tuviera, al agregarla y quitar la otra arista del ciclo que cruza el corte el peso no baja. Prim siempre toma la más
pesada del corte entre «visitados» y «no visitados»; con −w el heap mínimo la saca primero.

**22. ¿Por qué un bosque y no un árbol? ¿Cuántas amistades tiene?**
La red no es conexa (3 componentes en grande, incluido el aislado 1064). Reiniciamos Prim desde cada
usuario no visitado en orden de id: un árbol por componente. Amistades = n − componentes = 2,997; peso
172,175. Con empates el bosque puede no ser único, pero su peso sí: por eso los tests comparan pesos.

**23. ¿Prim o Kruskal, si m ≈ 6.4n?**
Ambos son O(m log m) con heap binario y Union-Find: el grafo es disperso y ninguno gana asintóticamente. Prim
recorre la adyacencia que ya tenemos y arma un árbol por componente sin ordenar todas las aristas; Kruskal + Union-Find
es nuestro oráculo en los tests (mismo peso en pequeño, grande y aleatorios).

**24. ¿Qué relación hay entre el cuello de botella y la red troncal?**
El camino entre a y b dentro del bosque de peso máximo es una cadena máx-mín: su amistad más débil es la más fuerte
posible. Si e es la más débil del camino en el bosque, quitarla define un corte; toda cadena de a a b lo cruza con
una amistad ≤ w(e) por la propiedad del corte. Lo verificamos en los 328 pares conectados de pequeño.

## F. Sugerencias, búsqueda y ranking

**25. ¿Cuánto cuesta `sugerir` y qué pasa con los hubs?**
O(Σ_{v∈N(u)} grado(v) + c log c): recorremos los amigos de cada amigo con un contador hash y ordenamos los c
candidatos por (−en común, id). Para el hub 2666 son 3,399 visitas y 382 candidatos:
0.382 ms contra 0.109 ms de un usuario típico. La alternativa, una fila de A² con matriz, es O(n²).

**26. ¿Por qué un Trie y no ordenar los nombres y usar `bisect`?**
El Trie guarda en cada nodo los ids que pasan por él, ya ordenados: consulta O(p + r) sin comparar cadenas. bisect es
O(p log n + r). Medido con prefijos de 3 letras: Trie 0.0010 ms, bisect 0.0085 ms, lineal 0.079 ms. El costo es
memoria: 9.5 MB contra 0.36 MB (26×). [tiempos.md, §2]

**27. ¿Cómo encuentran a «Óscar» con `osc`?**
Normalizamos nombre y consulta igual: casefold, descomposición NFD y quitamos las marcas diacríticas (Ó → o, ñ → n), y
colapsamos espacios. El prefijo se compara con el inicio del nombre completo: `mar` encuentra a Mariana, no a
Martínez.

**28. Explíquenme una rotación del AVL y por qué la altura es O(log n).**
Si un nodo queda con factor de balance ±2, se rota: caso izquierda-izquierda, una rotación derecha; caso
izquierda-derecha, rotación izquierda en el hijo y luego derecha (y simétricos). Cada rotación es O(1). El AVL más
chico de altura h tiene N(h) = N(h−1) + N(h−2) + 1 nodos, que crece como Fibonacci, así que h ≤ 1.44·log₂(n+2).

**29. ¿Por qué AVL y no un heap para el ranking?**
El heap solo da el máximo; no puede borrar una clave arbitraria en O(log n) sin saber su posición, y el top-k exige
copiarlo y extraer k veces, O(n + k log n). El AVL con clave (−grado, id) borra y reinserta en O(log n), y su
recorrido en orden ya es el ranking: top-k en O(log n + k) (0.0017 ms con k = 10).

**30. La Skip List les salió más rápida que el AVL. ¿Por qué se quedaron con el AVL?**
Es cierto: cambiar un grado, Skip List 0.0057 ms contra AVL 0.0084 ms; top 10, 0.0013 contra
0.0017 ms. Son constantes de Python (la Skip List hace menos trabajo por nivel). Pero su O(log n) es esperado, con
peor caso O(n) si los niveles salen mal; el AVL garantiza O(log n) en el peor caso. [tiempos.md, §2]

## G. Contraste con los tiempos

**31. ¿Los tiempos confirman su análisis?**
En subgrafos de 750 a 3000 usuarios, BFS: t/(n+m) varía 1.07× (la otra razón 1.26×); Prim:
t/((n+m)·log n) varía 1.05× (la otra 1.17×). Razón casi constante = análisis confirmado.
Dijkstra: ambas razones son casi constantes (1.16× y 1.06×), porque n+m crece
4.4× y log₂ n solo 1.21×: el factor log n no se distingue del ruido en ese rango. No lo refuta ni lo
confirma.

## H. Lo que no usamos y lo que cambiaría

**32. ¿Por qué no usaron un Árbol B?**
Está hecho para índices en disco: nodos con cientos de claves por bloque para minimizar lecturas. Aquí todo cabe en
memoria y el AVL da O(log n). Con 10⁸ usuarios en disco, un Árbol B reemplazaría al AVL del ranking.

**33. ¿Y un k-d tree?**
Resuelve búsquedas por rango en k dimensiones (puntos geométricos). Nuestros datos no tienen coordenadas: las consultas
son de vecindad en un grafo y de prefijo en texto.

**34. ¿Qué cambia con 10⁶ usuarios?**
Los algoritmos no: BFS O(n+m) extrapola a ≈0.8 s en Python y la adyacencia a ≈0.6 GB (extrapolación
lineal de lo medido, con el mismo grado promedio). La matriz (10¹² celdas) y Floyd–Warshall quedan descartados. El
Trie extrapola a ≈3.2 GB: lo cambiaríamos por el arreglo ordenado con bisect (≈121 MB).

**35. ¿Y si el grafo fuera dirigido (seguidores)?**
Dos diccionarios (salientes y entrantes). BFS y Dijkstra siguen igual sobre las salientes, pero separación deja de ser
simétrica. Componentes pasan a ser fuertemente conexas (Tarjan o Kosaraju). Prim no aplica: el análogo es la
arborescencia de Chu-Liu/Edmonds. El ranking podría usar grado de entrada.

**36. ¿Y si hubiera alta de usuarios?**
No lo pide el enunciado y no lo implementamos. Costaría O(1) en la adyacencia, O(|nombre|) en el Trie y O(log n) en el
AVL con clave (0, id). K se queda fijo, igual que con agregar amistades.

## I. Extra y demo

**37. ¿Por qué en la demo `comunidades` da un resultado distinto al del reporte?**
Porque la demo modifica la red antes: elimina el puente 630–1376 (18 interacciones) y lo vuelve a
agregar con 0. Ese peso cambia la propagación de etiquetas y por eso cambian los grupos y las ★ de `criticas`. El
reporte usa grande sin cambios. No guardamos resultados en caché: todo se calcula sobre el grafo actual.

**38. ¿Qué mide la modularidad Q y qué tan estable es?**
Q = fracción de peso dentro de las comunidades menos la esperada al azar con los mismos grados. En grande,
8 comunidades de 354 a 357 usuarios, Q = 0.8747; con 3 semillas el índice de Rand ajustado es
≥ 0.999970. Es aleatorizado (orden aleatorio por iteración, empates al azar), con semilla fija para reproducir.

**39. ¿Cómo encuentra Tarjan los puentes sin quitar cada amistad?**
DFS iterativo que guarda disc[v] (orden de descubrimiento) y low[v] (el disc más bajo alcanzable desde el subárbol de v
con una arista de retroceso). La arista u–v del árbol es puente si low[v] > disc[u]. Una pasada O(n+m): 157
puentes y 111 articulaciones en 5.9 ms; quitar y probar cada amistad costaría O(m·(n+m)).

**40. ¿Cómo eligieron m y k del Bloom, y midieron el error?**
m = −n·ln p/(ln 2)² y k = (m/n)·ln 2: con n = 150,000 y p = 1 %, m = 1,437,759 bits (176 KB) y k = 7,
por doble hashing. Medida 0.00975 contra la teórica 0.01004, con 0 falsos negativos.

**41. ¿Cómo cuentan cadenas mínimas sin enumerarlas?**
Programación dinámica sobre las capas del BFS: caminos[a] = 1 y caminos[v] = Σ caminos[u] sobre los predecesores u
de v (vecinos en la capa anterior). O(n+m). 915 → 2462: 14 saltos y 18 cadenas mínimas.
Enumerarlas puede ser exponencial.
