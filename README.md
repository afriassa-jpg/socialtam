# SocialTAM

Motor de consultas sobre una red social universitaria (grafo no dirigido, ponderado por `interacciones_mes`).
Python 3.10+, solo biblioteca estándar: no hay nada que instalar.

## Ejecutar

    python socialtam.py <carpeta>      # la carpeta contiene usuarios.csv y amistades.csv

Ejemplo, desde la raíz del repositorio: `python socialtam.py datos/grande`.
Funciona desde cualquier directorio y con cualquier nombre de carpeta: `python ruta/a/socialtam.py "otra carpeta/sorpresa"`.
Si falta un archivo o una columna, imprime el motivo y termina con código 1.

Estado: fase 1 (carga la red e imprime el resumen). La REPL llega en la fase 5.

## Tests

    python -m unittest -v               # desde la raíz del repositorio

Los tests usan `datos/pequeno` y `datos/grande`; otra ubicación se indica con la variable `SOCIALTAM_DATOS`.

## Módulos

| Archivo | Responsabilidad |
|---|---|
| `carga.py` | Lectura robusta de los CSV con `csv.DictReader` (BOM, CRLF, columnas por nombre); las filas inválidas se omiten y se cuentan como advertencia |
| `grafo.py` | Clase `Grafo`: adyacencia `dict[int, dict[int, int]]`, `agregar_amistad`, `eliminar_amistad`, componentes, resumen, K fijo |
| `socialtam.py` | Punto de entrada |
| `tests/` | `python -m unittest`: hechos verificados de los datos, conjunto sintético, oráculos de fuerza bruta |
| `datos/` | Conjuntos `pequeno` (30 usuarios) y `grande` (3000 usuarios) |
