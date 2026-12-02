"""Busca en un conjunto los pares para el reporte (sección 2): python analisis/pares_reporte.py <carpeta>

Compara tres criterios para elegir la cadena entre a y b:
  - producto:  cadena_mas_solida (máximo Π p(e)), Dijkstra con −ln p.
  - cuello:    máximo de la amistad más débil (máx-mín). Se usa el camino en el
               bosque troncal: en un árbol generador de peso máximo, el camino
               entre a y b maximiza el mínimo (propiedad del corte).
  - saltos:    menos amistades (BFS).
Un par es "fuerte" si los tres conjuntos de cadenas óptimas son disjuntos:
  la cadena por producto no es máx-mín ni de menos saltos, y ninguna cadena de
  menos saltos alcanza el cuello óptimo (DP por capas del BFS).
Fuerza bruta O(n² (n + m) log n): solo para conjuntos chicos.
"""
from __future__ import annotations

import os
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from grafo import Grafo                      # noqa: E402
from solidez import cadena_mas_solida, solidez_de  # noqa: E402
from troncal import red_troncal              # noqa: E402

INF = float("inf")


def camino_en_bosque(bosque: dict[int, dict[int, int]], a: int, b: int) -> list[int] | None:
    prev = {a: a}
    cola = deque([a])
    while cola:
        u = cola.popleft()
        for v in sorted(bosque[u]):
            if v not in prev:
                prev[v] = u
                cola.append(v)
    if b not in prev:
        return None
    c = [b]
    while c[-1] != a:
        c.append(prev[c[-1]])
    return c[::-1]


def bfs_menos_saltos(g: Grafo, a: int, b: int) -> tuple[int, int, list[int]] | None:
    """(saltos, mejor cuello entre las cadenas de menos saltos, una de ellas con ese cuello)."""
    dist, mejor, prev = {a: 0}, {a: INF}, {a: a}
    cola = deque([a])
    while cola:
        u = cola.popleft()
        for v in sorted(g.adj[u]):
            w = g.adj[u][v]
            if v not in dist:
                dist[v] = dist[u] + 1
                mejor[v], prev[v] = min(mejor[u], w), u
                cola.append(v)
            elif dist[v] == dist[u] + 1 and min(mejor[u], w) > mejor[v]:
                mejor[v], prev[v] = min(mejor[u], w), u
    if b not in dist:
        return None
    c = [b]
    while c[-1] != a:
        c.append(prev[c[-1]])
    return dist[b], mejor[b], c[::-1]


def cuello(g: Grafo, c: list[int]) -> int:
    return min(g.adj[x][y] for x, y in zip(c, c[1:]))


def describir(g: Grafo, nombre: str, c: list[int]) -> str:
    pesos = [g.adj[x][y] for x, y in zip(c, c[1:])]
    return (f"  {nombre:9} {'-'.join(map(str, c))}  saltos={len(c) - 1} "
            f"producto={solidez_de(g, c):.4f} cuello={min(pesos)} interacciones={pesos}")


def main(carpeta: str) -> None:
    g = Grafo.desde_carpeta(carpeta)
    t = red_troncal(g)
    bosque: dict[int, dict[int, int]] = {u: {} for u in g.adj}
    for a, b, w in t.amistades:
        bosque[a][b] = bosque[b][a] = w
    print(f"K = {g.K}")
    mas_saltos, fuertes, conectados = [], [], 0
    ids = sorted(g.adj)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            r = cadena_mas_solida(g, a, b)
            if r is None:
                continue
            conectados += 1
            _, P = r
            h, cuello_corto, H = bfs_menos_saltos(g, a, b)
            B = camino_en_bosque(bosque, a, b)
            cuello_opt = cuello(g, B)
            if len(P) - 1 > h:
                mas_saltos.append((len(P) - 1 - h, a, b, P, H, B))
                if cuello(g, P) < cuello_opt and cuello_corto < cuello_opt:
                    fuertes.append((len(P) - 1 - h, a, b, P, H, B))
    print(f"pares conectados: {conectados}")
    print(f"producto con más saltos que el camino más corto: {len(mas_saltos)}")
    print(f"producto, cuello y saltos con óptimos disjuntos: {len(fuertes)}")
    for titulo, lista in (("Más saltos (mayor diferencia)", mas_saltos), ("Tres criterios distintos", fuertes)):
        lista.sort(key=lambda e: (-e[0], e[1], e[2]))
        print(f"\n{titulo}:")
        for _, a, b, P, H, B in lista[:3]:
            print(f"{a} -> {b}")
            print(describir(g, "producto", P))
            print(describir(g, "cuello", B))
            print(describir(g, "saltos", H))


if __name__ == "__main__":
    main(sys.argv[1])
