# SocialTAM

Motor de consultas sobre una red social universitaria (grafo no dirigido, ponderado por `interacciones_mes`).
Python 3.10+, solo biblioteca estándar: no hay nada que instalar.

## Ejecutar

    python socialtam.py <carpeta>      # la carpeta contiene usuarios.csv y amistades.csv

Ejemplo, desde la raíz del repositorio: `python socialtam.py datos/grande`.
Funciona desde cualquier directorio y con cualquier nombre de carpeta: `python ruta/a/socialtam.py "otra carpeta/sorpresa"`.
Si falta un archivo o una columna, imprime el motivo y termina con código 1.

Después del resumen abre una consola que lee comandos. Para leerlos de un archivo en UTF-8 (con o sin BOM):

    python socialtam.py datos/grande --script demo.txt

En Linux y macOS también funciona `python socialtam.py datos/grande < demo.txt`. Comandos:

    separacion a b        saltos de amistad entre a y b, o "sin camino"
    ksaltos u k           conteo y lista ascendente de usuarios a k saltos o menos de u (sin u)
    sugerir u [limite]    pares (id, amigos_en_comun); limite solo recorta lo que se muestra
    solida a b [-v]       cadena de máxima solidez Π p(e) con 4 decimales y sus ids, o "sin camino";
                          -v muestra cada salto con nombres, interacciones y p(e)
    troncal [--archivo ruta]  bosque de peso máximo: peso total, amistades, árboles y lista (a, b, interacciones);
                          en pantalla se muestran 30, --archivo guarda la lista completa en CSV
    buscar texto          conteo y lista ascendente de ids cuyo nombre completo empieza con texto,
                          sin importar mayúsculas ni acentos (buscar osc encuentra a Óscar)
    ranking k             los k usuarios con más amigos como (id, número_de_amigos); empate: menor id
    agregar a b interacciones   agrega la amistad y actualiza el ranking en la misma operación
    eliminar a b          elimina la amistad y actualiza el ranking
    info u                nombre, carrera, semestre y amigos (id, interacciones) de u
    ejemplos              elige del conjunto cargado: el usuario de mayor grado, un aislado, un par en
                          componentes distintas, un par cuya cadena más sólida tiene más saltos que la
                          más corta, el puente que más usuarios separa y un prefijo con acento
    ayuda | salir         (# inicia un comentario; los comandos aceptan acentos: «separación»)

Funcionalidad extra («el temario aplicado a la red»; las salidas obligatorias no cambian):

    comunidades           propagación de etiquetas (aleatorizado, semilla 2026): grupos de 5 o más,
                          periferia, modularidad Q, carrera dominante y estabilidad con las semillas
                          2026, 2027 y 2028 (índice de Rand ajustado); O(n + m) por iteración, ≤ 100
    criticas [limite]     puentes con cuántos usuarios separan (★ si unen comunidades) y puntos de
                          articulación con en cuántas piezas queda su componente; Tarjan iterativo O(n + m)
    descartar u v         u rechaza la sugerencia v; se guarda en un Bloom Filter propio, O(k)
    sugerir_nuevas u [limite]   como sugerir, sin las que u descartó; sugerir no cambia
    separacion a b -v     además de los saltos, cuántas cadenas mínimas distintas hay
                          (programación dinámica sobre las capas del BFS), O(n + m)

Ninguna entrada inválida muestra un traceback: cada comando responde con `Error: ...` y la consola sigue.

### `ejemplos` y `$variables`: la demo con cualquier conjunto

`ejemplos` guarda cada elección como variable: `$hub`, `$aislado`, `$sep_a $sep_b`, `$solida_a $solida_b`,
`$puente_a $puente_b`, `$prefijo` y `$sugerido` (primera sugerencia del hub, para la demo de `descartar`). Cualquier comando puede usarlas (`solida $solida_a $solida_b -v`), así
`demo.txt` no depende de los ids de un conjunto. Al leer de un archivo, el eco muestra el comando ya
sustituido: `> separacion $sep_a $sep_b   [separacion 1 341]`. Si el conjunto no tiene ese caso (por
ejemplo, ningún aislado), el comando que la usa responde con un error claro y la demo continúa.

## Demo

`demo.txt` cubre las 8 operaciones con un caso borde cada una, `info`, `ejemplos`, agregar y eliminar
(incluido quitar un puente y volver a ponerlo), las 4 piezas del extra y entradas inválidas. Escribe `troncal_demo.csv` en el
directorio actual. Con el conjunto sorpresa en otra carpeta (Windows, desde la carpeta del repositorio):

    py -3 socialtam.py "C:\ruta\a\sorpresa" --script demo.txt

## Windows (terminal de VS Code)

La terminal de VS Code en Windows abre PowerShell. Desde la carpeta del repositorio:

    py -3 socialtam.py datos\grande
    py -3 socialtam.py datos\grande --script demo.txt
    py -3 socialtam.py "C:\ruta\a\sorpresa" --script demo.txt
    py -3 -m unittest -v
    py -3 analisis\extra_reporte.py datos\grande

Si `py` no existe, usa `python`. Usa `--script` en lugar de redirigir la entrada: PowerShell no acepta
`< demo.txt`, y `Get-Content demo.txt | python ...` convierte los acentos en `?` antes de que Python los
lea. El programa configura entrada y salida en UTF-8 al arrancar, así que «Óscar» se lee y se imprime
bien en la consola. Guarda `demo.txt` en UTF-8 (la opción por omisión de VS Code; el BOM que agrega el
Bloc de notas también se acepta).

Para guardar la salida en un archivo desde PowerShell, primero indica que Python escribe UTF-8
(PowerShell vuelve a codificar lo que redirige con `>` según esa variable):

    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
    py -3 socialtam.py datos\grande --script demo.txt > salida.txt

## Resultados para el reporte

Todo número o ejemplo del reporte sale de un script y se guarda en `resultados/`:

    python analisis/pares_reporte.py datos/pequeno    # → resultados/pares_pequeno.txt
    python analisis/extra_reporte.py datos/grande     # ≈ 6 s → resultados/extra_grande.md

En Windows (PowerShell, desde la carpeta del repositorio):

    py -3 analisis\pares_reporte.py datos\pequeno
    py -3 analisis\extra_reporte.py datos\grande

`extra_reporte.py` mide el extra: comunidades con las 3 semillas (Q, iteraciones, ARI, carrera
dominante), puentes y articulaciones, tasa de falsos positivos del Bloom medida contra
(1 − e^(−kn/m))^k en 6 niveles de llenado, memoria de un set de tuplas contra el Bloom
(tracemalloc) y ejemplos del conteo de cadenas mínimas.

## Reporte técnico (`reporte/`)

    python reporte/generar_reporte.py            # ≈ 30 s: corre los tests y escribe reporte/reporte_tecnico.docx y .pdf
    python reporte/generar_reporte.py --sin-tests   # reutiliza resultados/tests.txt

Toma cada número de `resultados/` (tiempos.csv, pares_pequeno.txt, extra_grande.md, tests.txt) y de cargar
`datos/pequeno` y `datos/grande` con el código del proyecto; si un archivo no tiene el formato esperado, se
detiene en lugar de inventar un valor. Al final cuenta las páginas del PDF y revisa que la letra mínima sea 11 pt
(falla si pasa de 3 páginas). Solo este script necesita dependencias externas: `pip install python-docx`
(y `pypdf` y `pdfplumber`, opcionales, para contar páginas y medir la letra) y LibreOffice para el PDF; sin
LibreOffice, abre el .docx en Word y guárdalo como PDF. Usa Calibri (LibreOffice la sustituye por Carlito,
con las mismas medidas), así que el número de páginas coincide en Word.

## Presentación (`presentacion/`)

    python presentacion/generar_presentacion.py    # ≈ 2 s

Corre `demo.txt` con una copia renombrada de `datos/grande` desde otro directorio (falla si hay un traceback;
la salida queda en `resultados/salida_demo_ensayo.txt`) y escribe, sin números a mano:
`presentacion/diapositivas.pptx` (portada y 3 diapositivas de diseño con notas del orador),
`presentacion/guion_demo.md` (10 minutos, comandos exactos de PowerShell) y `presentacion/banco_preguntas.md`.
El texto se edita en `presentacion/plantillas/`; los números salen de `resultados/` y de los datos
(`presentacion/datos_presentacion.py`). Necesita `pip install python-pptx`. En Windows:

    py -3 presentacion\generar_presentacion.py

## Medición de tiempos (`bench.py`)

    python bench.py datos/grande        # ≈ 25 s; escribe resultados/tiempos.md y resultados/tiempos.csv

En Windows (terminal de VS Code, PowerShell), desde la carpeta del repositorio:

    py -3 bench.py datos\grande

Mide con `time.perf_counter` (calentamiento previo, recolector de basura apagado al medir) y reporta
mediana y p95 en ms. Secciones: (1) cada operación con consultas aleatorias (`random.Random(2026)`) y
casos fijos tomados de los datos (hub, aislado, extremos de la cadena larga, par entre componentes);
(2) alternativas: ranking AVL vs Skip List vs reordenar, búsqueda Trie vs bisect vs lineal, adyacencia
dict vs matriz n×n (memoria con `tracemalloc`); (3) escalamiento de BFS, Dijkstra y Prim en subgrafos de
750, 1500, 2250 y 3000 usuarios con las razones t/(n+m) y t/((n+m)·log₂ n); (4) experimento de K:
agregar una amistad de 2000 interacciones entre los extremos de la cadena larga y contar cuántas cadenas
que no la usan cambian con K = mediana fija y con K = máximo. Los archivos incluyen la CPU y la versión de
Python; cada máquina da tiempos distintos, así que el reporte cita el archivo generado, no números a mano.
Cada alternativa se verifica contra la implementación del proyecto antes de medirla.

## Tests

    python -m unittest -v               # desde la raíz del repositorio

Los tests usan `datos/pequeno` y `datos/grande`; otra ubicación se indica con la variable `SOCIALTAM_DATOS`.

## Módulos

| Archivo | Responsabilidad |
|---|---|
| `carga.py` | Lectura robusta de los CSV con `csv.DictReader` (BOM, CRLF, columnas por nombre); las filas inválidas se omiten y se cuentan como advertencia |
| `grafo.py` | Clase `Grafo`: adyacencia `dict[int, dict[int, int]]`, Trie y ranking; `agregar_amistad` y `eliminar_amistad` actualizan grafo y ranking juntos; componentes, resumen, K fijo |
| `busqueda.py` | 3.1: BFS con parada temprana (separación) y BFS con límite de profundidad (k saltos), O(n + m); extra 4: conteo de cadenas mínimas por programación dinámica sobre el BFS |
| `sugerencias.py` | 3.4: contador hash sobre amigos de amigos, O(Σ grado(v) + c log c) |
| `solidez.py` | 3.2: p(e) = (w+1)/(w+1+K), Dijkstra con costos −ln p(e) y heapq perezoso, O((n + m) log n) |
| `troncal.py` | 3.3: Prim con clave −w reiniciado por componente (bosque de peso máximo), O(m log m) |
| `trie.py` | 3.5: Trie sobre el nombre normalizado (casefold, sin acentos); cada nodo guarda sus ids ascendentes, consulta O(p + r) |
| `avl.py` | Árbol AVL propio: insertar y eliminar O(log n) con rotaciones, top-k en orden iterativo O(log n + k) |
| `skiplist.py` | Skip List propia con la misma interfaz que el AVL (O(log n) esperado), para comparar tiempos |
| `ranking.py` | 3.6: claves (−grado, id) en el AVL; un cambio de grado borra y reinserta, O(log n) |
| `analisis/pares_reporte.py` | Genera los pares de pequeño del reporte (producto contra cuello de botella contra menos saltos) en `resultados/` |
| `criticas.py` | Extra 2: puentes y puntos de articulación con Tarjan iterativo (low-link) en una pasada, O(n + m); cuántos usuarios separa cada puente y cuáles unen comunidades; `ejemplos` usa los puentes |
| `comunidades.py` | Extra 1: propagación de etiquetas con semilla, modularidad Q, índice de Rand ajustado entre semillas, carrera dominante; O(n + m) por iteración |
| `bloom.py` | Extra 3: Bloom Filter propio (m y k óptimos, doble hashing con blake2b) y `Descartes` para `descartar` y `sugerir_nuevas` |
| `analisis/extra_reporte.py` | Genera los resultados del extra para el reporte en `resultados/extra_<conjunto>.md` |
| `ejemplos.py` | Comando `ejemplos`: elige casos del conjunto cargado (BFS y Dijkstra completos desde pocas fuentes, puentes) |
| `reporte/generar_reporte.py` | Genera el reporte técnico (.docx y .pdf) desde `resultados/`, sin números escritos a mano |
| `presentacion/` | Diapositivas, guion de la demo y banco de preguntas, generados desde `resultados/` |
| `bench.py` | Medición: operaciones, alternativas, escalamiento y experimento de K → `resultados/tiempos.md` y `.csv` |
| `socialtam.py` | Punto de entrada, consola de comandos, `$variables`, `--script` y configuración UTF-8 |
| `demo.txt` | Guion de la demo; funciona con cualquier conjunto gracias a `ejemplos` |
| `tests/` | `python -m unittest`: hechos verificados de los datos, conjunto sintético, oráculos de fuerza bruta |
| `datos/` | Conjuntos `pequeno` (30 usuarios) y `grande` (3000 usuarios) |
