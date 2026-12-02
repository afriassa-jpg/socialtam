"""Extra 2 (DFS): amistades críticas (puentes) y usuarios críticos (puntos de articulación).

Tarjan con DFS iterativo, una sola pasada O(n + m) para ambos.

Un puente es una amistad cuya eliminación desconecta su componente. En el DFS,
disc[u] es el orden de descubrimiento y low[u] el menor disc alcanzable desde
el subárbol de u usando a lo sumo una arista de retroceso. La arista de árbol
p → u es puente si y solo si low[u] > disc[p]: ningún vértice del subárbol de u
tiene otra forma de volver a p o más arriba.
Un usuario p que no es raíz del DFS es punto de articulación si y solo si tiene
un hijo u con low[u] ≥ disc[p] (el subárbol de u solo llega a p, no más
arriba); la raíz lo es si y solo si tiene 2 o más hijos en el árbol DFS.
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
    return tarjan(g)[0]


def articulaciones(g: Grafo) -> list[tuple[int, int]]:
    """Puntos de articulación como (id, piezas), de más piezas a menos; empate, menor id.

    piezas = en cuántas partes queda su componente si se quita al usuario
    (sin contarlo a él): número de hijos u con low[u] ≥ disc[p], más 1 si no es
    la raíz (la parte de «arriba»). Siempre ≥ 2.
    Tiempo O(n + m + A log A); espacio O(n). Sin articulaciones → [].
    """
    return tarjan(g)[1]


def tarjan(g: Grafo) -> tuple[list[tuple[int, int, int, int]], list[tuple[int, int]]]:
    """Una pasada de DFS iterativo: (puentes, articulaciones) con el formato de arriba. O(n + m)."""
    disc: dict[int, int] = {}
    low: dict[int, int] = {}
    tam: dict[int, int] = {}
    cortes: dict[int, int] = {}                     # p → hijos u con low[u] ≥ disc[p]
    reloj = 0
    resultado: list[tuple[int, int, int, int]] = []
    arts: list[tuple[int, int]] = []
    for s in sorted(g.adj):
        if s in disc:
            continue
        disc[s] = low[s] = reloj
        reloj += 1
        tam[s] = 1
        hallados: list[tuple[int, int]] = []        # (padre, hijo) de los puentes de esta componente
        hijos_raiz = 0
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
                    if p == s:
                        hijos_raiz += 1
                    elif low[u] >= disc[p]:
                        cortes[p] = cortes.get(p, 0) + 1
        if hijos_raiz >= 2:
            arts.append((s, hijos_raiz))
        total = tam[s]
        for p, u in hallados:
            a, b = min(p, u), max(p, u)
            resultado.append((a, b, g.adj[a][b], min(tam[u], total - tam[u])))
    arts += [(p, c + 1) for p, c in cortes.items()]
    resultado.sort(key=lambda t: (-t[3], t[0], t[1]))
    arts.sort(key=lambda t: (-t[1], t[0]))
    return resultado, arts


def puentes_entre_comunidades(ps: list[tuple[int, int, int, int]],
                              etiqueta: dict[int, int]) -> set[tuple[int, int]]:
    """Pares (a, b) de los puentes cuyos extremos están en comunidades distintas. O(B)."""
    return {(a, b) for a, b, _, _ in ps if etiqueta[a] != etiqueta[b]}
