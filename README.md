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
    ayuda | salir

Estado: fases 1 a 4. La consola completa llega en la fase 5.

## Windows (terminal de VS Code)

La terminal de VS Code en Windows abre PowerShell. Desde la carpeta del repositorio:

    py -3 socialtam.py datos\grande
    py -3 socialtam.py datos\grande --script demo.txt
    py -3 socialtam.py "C:\ruta\a\sorpresa" --script demo.txt
    py -3 -m unittest -v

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

## Tests

    python -m unittest -v               # desde la raíz del repositorio

Los tests usan `datos/pequeno` y `datos/grande`; otra ubicación se indica con la variable `SOCIALTAM_DATOS`.

## Módulos

| Archivo | Responsabilidad |
|---|---|
| `carga.py` | Lectura robusta de los CSV con `csv.DictReader` (BOM, CRLF, columnas por nombre); las filas inválidas se omiten y se cuentan como advertencia |
| `grafo.py` | Clase `Grafo`: adyacencia `dict[int, dict[int, int]]`, Trie y ranking; `agregar_amistad` y `eliminar_amistad` actualizan grafo y ranking juntos; componentes, resumen, K fijo |
| `busqueda.py` | 3.1: BFS con parada temprana (separación) y BFS con límite de profundidad (k saltos), O(n + m) |
| `sugerencias.py` | 3.4: contador hash sobre amigos de amigos, O(Σ grado(v) + c log c) |
| `solidez.py` | 3.2: p(e) = (w+1)/(w+1+K), Dijkstra con costos −ln p(e) y heapq perezoso, O((n + m) log n) |
| `troncal.py` | 3.3: Prim con clave −w reiniciado por componente (bosque de peso máximo), O(m log m) |
| `trie.py` | 3.5: Trie sobre el nombre normalizado (casefold, sin acentos); cada nodo guarda sus ids ascendentes, consulta O(p + r) |
| `avl.py` | Árbol AVL propio: insertar y eliminar O(log n) con rotaciones, top-k en orden iterativo O(log n + k) |
| `skiplist.py` | Skip List propia con la misma interfaz que el AVL (O(log n) esperado), para comparar tiempos |
| `ranking.py` | 3.6: claves (−grado, id) en el AVL; un cambio de grado borra y reinserta, O(log n) |
| `analisis/pares_reporte.py` | Genera los pares de pequeño del reporte (producto contra cuello de botella contra menos saltos) en `resultados/` |
| `socialtam.py` | Punto de entrada, consola de comandos, `--script` y configuración UTF-8 |
| `tests/` | `python -m unittest`: hechos verificados de los datos, conjunto sintético, oráculos de fuerza bruta |
| `datos/` | Conjuntos `pequeno` (30 usuarios) y `grande` (3000 usuarios) |
