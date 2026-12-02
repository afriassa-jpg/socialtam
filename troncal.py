"""3.3 Red troncal: bosque generador de peso máximo con Prim adaptado.

Prim normal construye un árbol de peso mínimo desde un vértice. Dos cambios:
  1. Peso máximo: el heap (mínimo) usa la clave −w, así sale primero la amistad
     con más interacciones que cruza el corte (árbol, resto).
  2. Bosque: la red no es conexa (3 componentes en pequeño y en grande). Cuando
     el heap se vacía, Prim se reinicia desde el siguiente usuario no visitado
     en orden ascendente de id: un árbol por componente; un aislado es un árbol
     sin amistades.
Correcto por la propiedad del corte aplicada al máximo: para cualquier corte
de una componente, la amistad más pesada que lo cruza pertenece a algún árbol
generador de peso máximo. Prim siempre toma justo esa amistad.
"""
from __future__ import annotations

import csv
import heapq
from dataclasses import dataclass

from grafo import Grafo


@dataclass
class Troncal:
    """Resultado de red_troncal."""
    peso_total: int
    amistades: list[tuple[int, int, int]]     # (a, b, interacciones) con a < b, ordenadas
    arboles: int                              # = número de componentes, aislados incluidos


def red_troncal(g: Grafo) -> Troncal:
    """Bosque generador de peso máximo de la red actual.

    Heap de tuplas (−w, u, v): u en el árbol, v candidato. Una entrada se
    descarta al sacarla si v ya fue visitado (inserción perezosa, sin
    decrease-key). El orden total de las tuplas hace que, con empates de peso,
    la elección dependa solo de los ids, no del orden de las filas.
    Tiempo O(n log n + m log m): cada amistad entra al heap a lo sumo dos veces
    (una por extremo), el n log n es por recorrer los ids en orden. Espacio O(n + m).
    Número de amistades del bosque = n − componentes. Con empates el bosque
    puede no ser único, pero su peso total sí lo es.
    No se guarda en caché: se calcula sobre el grafo actual, así refleja cada
    agregar_amistad o eliminar_amistad.
    Casos borde: red sin amistades → n árboles, peso 0, lista vacía; amistades
    con 0 interacciones sí entran si son la única forma de conectar (un puente).
    """
    visitado: set[int] = set()
    elegidas: list[tuple[int, int, int]] = []
    arboles = 0
    for s in sorted(g.adj):
        if s in visitado:
            continue
        arboles += 1
        visitado.add(s)
        heap = [(-w, s, v) for v, w in g.adj[s].items()]
        heapq.heapify(heap)
        while heap:
            mw, u, v = heapq.heappop(heap)
            if v in visitado:
                continue                    # entrada obsoleta: v ya está en el árbol
            visitado.add(v)
            elegidas.append((min(u, v), max(u, v), -mw))
            for x, w in g.adj[v].items():
                if x not in visitado:
                    heapq.heappush(heap, (-w, v, x))
    elegidas.sort()
    return Troncal(sum(w for _, _, w in elegidas), elegidas, arboles)


def guardar_csv(t: Troncal, ruta: str) -> None:
    """Escribe las amistades del bosque en CSV (usuario_a, usuario_b, interacciones_mes).

    Mismo encabezado que amistades.csv, así el archivo se puede volver a cargar.
    UTF-8, newline="" (el módulo csv pone los fines de línea). O(m').
    Lanza OSError si la ruta no se puede escribir.
    """
    with open(ruta, "w", encoding="utf-8", newline="") as f:
        esc = csv.writer(f)
        esc.writerow(["usuario_a", "usuario_b", "interacciones_mes"])
        esc.writerows(t.amistades)
