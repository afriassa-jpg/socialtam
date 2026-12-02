# SocialTAM

Motor de consultas sobre una red social universitaria (grafo no dirigido, ponderado por `interacciones_mes`).
Python 3.10+, solo biblioteca estándar: no hay nada que instalar.

## Ejecutar

    python socialtam.py <carpeta>      # la carpeta contiene usuarios.csv y amistades.csv

Ejemplo, desde la raíz del repositorio: `python socialtam.py datos/grande`.
Funciona desde cualquier directorio y con cualquier nombre de carpeta: `python ruta/a/socialtam.py "otra carpeta/sorpresa"`.
Si falta un archivo o una columna, imprime el motivo y termina con código 1.

Después del resumen abre una consola que lee comandos (también de un archivo: `python socialtam.py datos/grande < demo.txt`):

    separacion a b        saltos de amistad entre a y b, o "sin camino"
    ksaltos u k           conteo y lista ascendente de usuarios a k saltos o menos de u (sin u)
    sugerir u [limite]    pares (id, amigos_en_comun); limite solo recorta lo que se muestra
    ayuda | salir

Estado: fases 1 y 2. La consola completa llega en la fase 5.

## Tests

    python -m unittest -v               # desde la raíz del repositorio

Los tests usan `datos/pequeno` y `datos/grande`; otra ubicación se indica con la variable `SOCIALTAM_DATOS`.

## Módulos

| Archivo | Responsabilidad |
|---|---|
| `carga.py` | Lectura robusta de los CSV con `csv.DictReader` (BOM, CRLF, columnas por nombre); las filas inválidas se omiten y se cuentan como advertencia |
| `grafo.py` | Clase `Grafo`: adyacencia `dict[int, dict[int, int]]`, `agregar_amistad`, `eliminar_amistad`, componentes, resumen, K fijo |
| `busqueda.py` | 3.1: BFS con parada temprana (separación) y BFS con límite de profundidad (k saltos), O(n + m) |
| `sugerencias.py` | 3.4: contador hash sobre amigos de amigos, O(Σ grado(v) + c log c) |
| `socialtam.py` | Punto de entrada y consola de comandos |
| `tests/` | `python -m unittest`: hechos verificados de los datos, conjunto sintético, oráculos de fuerza bruta |
| `datos/` | Conjuntos `pequeno` (30 usuarios) y `grande` (3000 usuarios) |
