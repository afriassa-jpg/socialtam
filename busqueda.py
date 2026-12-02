"""3.1 Grados de separación y usuarios a ≤ k saltos: BFS iterativo sobre el grafo.

BFS visita los vértices por capas de distancia (en saltos) creciente: cuando un
vértice entra a la cola por primera vez, su distancia ya es la mínima. Por eso
basta con detenerse al descubrir b (separación) o al terminar la capa k (k saltos).
Cola explícita (collections.deque, popleft O(1)), nunca recursión.
"""
from __future__ import annotations

from collections import deque

from grafo import Grafo


def grados_separacion(g: Grafo, a: int, b: int) -> int | None:
    """Mínimo número de saltos (amistades) entre a y b; None si no hay camino.

    BFS desde a con parada temprana: b se revisa al *descubrirlo* (al meterlo a
    la cola), no al sacarlo, lo que ahorra explorar toda la capa d(b).
    Tiempo O(n + m) en el peor caso (b en otra componente: se recorre toda la
    de a); espacio O(n) para dist y la cola.
    Casos borde: a == b → 0; componentes distintas o aislado → None (la CLI
    imprime "sin camino"); id inexistente o no entero → ValueError.
    Alternativa descartada: Floyd–Warshall O(n³) = 2.7×10¹⁰ en grande, y cada
    agregar/eliminar lo invalidaría.
    """
    g.validar_id(a)
    g.validar_id(b)
    if a == b:
        return 0
    dist: dict[int, int] = {a: 0}
    cola = deque([a])
    while cola:
        u = cola.popleft()
        du = dist[u] + 1
        for v in g.adj[u]:
            if v not in dist:
                if v == b:
                    return du
                dist[v] = du
                cola.append(v)
    return None


def usuarios_a_k_saltos(g: Grafo, u: int, k: int) -> list[int]:
    """Ids a distancia 1..k de u (sin incluir a u), en orden ascendente.

    BFS con límite de profundidad: un vértice a distancia k se registra pero
    no se expande. Tiempo O(n + m) en el peor caso más O(r log r) para ordenar
    los r resultados; espacio O(n).
    Casos borde: k = 0 → []; k ≥ diámetro (p. ej. k ≥ n) → toda la componente
    de u menos u; u aislado → []; k < 0 o no entero, id inexistente → ValueError.
    """
    g.validar_id(u)
    if not isinstance(k, int) or isinstance(k, bool):
        raise ValueError(f"k debe ser un entero, no {k!r}")
    if k < 0:
        raise ValueError("k no puede ser negativo")
    dist: dict[int, int] = {u: 0}
    cola = deque([u])
    while cola:
        x = cola.popleft()
        if dist[x] == k:        # capa k: no se expande (y todas las siguientes de la cola también son k)
            break
        dx = dist[x] + 1
        for v in g.adj[x]:
            if v not in dist:
                dist[v] = dx
                cola.append(v)
    del dist[u]
    return sorted(dist)


def distancias_desde(g: Grafo, s: int) -> dict[int, int]:
    """dist[v] = mínimo de saltos de s a v, para todo v alcanzable (incluido s con 0).

    BFS completo, sin parada temprana. Tiempo O(n + m), espacio O(n). Lo usa
    el comando ejemplos para comparar saltos mínimos contra los saltos de la
    cadena más sólida desde s. Precondición: s existe.
    """
    dist: dict[int, int] = {s: 0}
    cola = deque([s])
    while cola:
        u = cola.popleft()
        du = dist[u] + 1
        for v in g.adj[u]:
            if v not in dist:
                dist[v] = du
                cola.append(v)
    return dist


def contar_cadenas_minimas(g: Grafo, a: int, b: int) -> tuple[int, int] | None:
    """(saltos mínimos, número de cadenas mínimas distintas) entre a y b; None si no hay camino.

    Programación dinámica sobre las capas del BFS: caminos[v] = Σ caminos[u]
    sobre los predecesores u de v (vecinos con dist[u] = dist[v] − 1), con
    caminos[a] = 1. Es correcta porque toda cadena mínima a→v pasa justo antes
    por un predecesor y se divide así sin repetir ni omitir. El BFS saca los
    vértices por capas: cuando se saca u, ya sumaron todos sus predecesores (capa
    anterior completa), así que caminos[u] es final y se propaga a sus vecinos de
    la capa siguiente. Se detiene al sacar el primer vértice de la capa de b.
    Tiempo O(n + m); espacio O(n). Los conteos pueden crecer exponencialmente con
    los saltos; los enteros de Python no se desbordan.
    Casos borde: a == b → (0, 1) (la cadena vacía); componentes distintas → None;
    id inexistente → ValueError.
    """
    g.validar_id(a)
    g.validar_id(b)
    if a == b:
        return 0, 1
    dist: dict[int, int] = {a: 0}
    caminos: dict[int, int] = {a: 1}
    cola = deque([a])
    while cola:
        u = cola.popleft()
        if b in dist and dist[u] >= dist[b]:
            break                               # la capa anterior a b ya se procesó: caminos[b] es final
        du = dist[u] + 1
        for v in g.adj[u]:
            if v not in dist:
                dist[v] = du
                caminos[v] = caminos[u]
                cola.append(v)
            elif dist[v] == du:
                caminos[v] += caminos[u]
    return (dist[b], caminos[b]) if b in dist else None
