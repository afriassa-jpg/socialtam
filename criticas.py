"""Amistades críticas (puentes): Tarjan con DFS iterativo.

Un puente es una amistad cuya eliminación desconecta su componente. En el DFS,
disc[u] es el orden de descubrimiento y low[u] el menor disc alcanzable desde
el subárbol de u usando a lo sumo una arista de retroceso. La arista de árbol
p → u es puente si y solo si low[u] > disc[p]: ningún vértice del subárbol de u
tiene otra forma de volver a p o más arriba.
Pila explícita con iteradores (nunca recursión): la cadena larga de grande ya
mide ≥ 88 saltos y el límite de recursión de Python es 1000.
"""
from __future__ import annotations

from grafo import Grafo


def puentes(g: Grafo) -> list[tuple[int, int, int, int]]:
    """Todos los puentes como (a, b, interacciones, separados), con a < b.

    separados = usuarios del lado menor: cuántos quedarían desconectados del
    resto de su componente si se eliminara la amistad. Se obtiene del tamaño
    del subárbol DFS del hijo, tam[u], y del tamaño de la componente:
    min(tam[u], tamaño − tam[u]).
    Orden: más separados primero; empate, (a, b) ascendente. El conjunto de
    puentes y los tamaños no dependen del orden del DFS, así que el resultado
    tampoco depende del orden de las filas.
    Tiempo O(n + m) más O(B log B) para ordenar los B puentes; espacio O(n).
    Casos borde: grafo sin amistades o sin puentes → []; aislados se ignoran.
    """
    disc: dict[int, int] = {}
    low: dict[int, int] = {}
    tam: dict[int, int] = {}
    reloj = 0
    resultado: list[tuple[int, int, int, int]] = []
    for s in sorted(g.adj):
        if s in disc:
            continue
        disc[s] = low[s] = reloj
        reloj += 1
        tam[s] = 1
        hallados: list[tuple[int, int]] = []        # (padre, hijo) de los puentes de esta componente
        pila = [(s, None, iter(g.adj[s]))]
        while pila:
            u, p, vecinos = pila[-1]
            for v in vecinos:
                if v == p:
                    continue                        # la arista al padre no es de retroceso (grafo simple)
                if v in disc:
                    low[u] = min(low[u], disc[v])   # arista de retroceso
                else:
                    disc[v] = low[v] = reloj
                    reloj += 1
                    tam[v] = 1
                    pila.append((v, u, iter(g.adj[v])))
                    break                           # se continúa con el hijo; el iterador de u recuerda dónde iba
            else:                                   # u ya no tiene vecinos por revisar: se cierra
                pila.pop()
                if p is not None:
                    low[p] = min(low[p], low[u])
                    tam[p] += tam[u]
                    if low[u] > disc[p]:
                        hallados.append((p, u))
        total = tam[s]
        for p, u in hallados:
            a, b = min(p, u), max(p, u)
            resultado.append((a, b, g.adj[a][b], min(tam[u], total - tam[u])))
    resultado.sort(key=lambda t: (-t[3], t[0], t[1]))
    return resultado
