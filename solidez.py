"""3.2 Cadena más sólida: Dijkstra sobre costos −ln p(e).

Modelo: si cada amigo reenvía una presentación con probabilidad
p(e) = (w+1)/(w+1+K), la probabilidad de que llegue por una cadena es Π p(e).
K = max(1, mediana de interacciones_mes), calculado al cargar y fijo (Grafo.K).

Maximizar Π p(e) equivale a minimizar Σ −ln p(e) porque ln es creciente y
convierte productos en sumas. Como 0 < p(e) < 1, cada costo −ln p(e) es > 0,
que es justo lo que Dijkstra necesita para ser correcto (pesos no negativos).
"""
from __future__ import annotations

import heapq
import math

from grafo import Grafo


def probabilidad(w: int, K: float) -> float:
    """p(e) = (w+1)/(w+1+K) ∈ (0, 1). O(1).

    w = 0 da 1/(1+K) > 0: la amistad existe pero pesa poco; w = K−1 da 0.5.
    """
    return (w + 1) / (w + 1 + K)


def costo(w: int, K: float) -> float:
    """−ln p(e) = ln(1 + K/(w+1)) > 0. O(1).

    Se calcula con log1p para no perder precisión cuando p(e) está cerca de 1.
    """
    return math.log1p(K / (w + 1))


def cadena_mas_solida(g: Grafo, a: int, b: int) -> tuple[float, list[int]] | None:
    """Cadena a → b que maximiza la solidez Π p(e); devuelve (solidez, ids) o None.

    Dijkstra (ver arbol_mas_solido) con parada temprana: cuando b sale del heap
    su costo ya es definitivo. Tiempo O((n + m) log n), espacio O(n + m).
    La solidez devuelta se recalcula como producto sobre la cadena (no como
    exp(−costo)) para que coincida exactamente con Π p(e).
    Casos borde: a == b → (1.0, [a]); componentes distintas o aislado → None
    (la CLI imprime "sin camino"); id inexistente o no entero → ValueError.
    """
    g.validar_id(a)
    g.validar_id(b)
    if a == b:
        return 1.0, [a]
    etiqueta = arbol_mas_solido(g, a, b)
    if b not in etiqueta:
        return None                         # b no es alcanzable desde a
    cadena = [b]
    while cadena[-1] != a:
        cadena.append(etiqueta[cadena[-1]][2])
    cadena.reverse()
    return solidez_de(g, cadena), cadena


def arbol_mas_solido(g: Grafo, a: int, b: int | None = None) -> dict[int, tuple[float, int, int]]:
    """Dijkstra desde a sobre costos −ln p(e): etiqueta[v] = (costo, saltos, predecesor).

    Heapq con inserción perezosa: heapq no tiene decrease-key, así que al
    mejorar v se inserta una entrada nueva y las viejas se descartan al sacarlas
    (están "obsoletas" si no coinciden con la mejor etiqueta de v). Las
    etiquetas se comparan como tuplas: con igual solidez gana la cadena de menos
    saltos y luego el menor predecesor; el heap guarda (costo, saltos, id). Así
    el resultado no depende del orden de las filas ni del orden de los dicts.
    Con b, se detiene cuando b sale del heap (su etiqueta ya es definitiva);
    sin b, calcula el árbol completo de cadenas más sólidas desde a (lo usa el
    comando ejemplos). Las etiquetas de vértices no cerrados (solo posibles con
    parada temprana) pueden no ser definitivas; las de b y su cadena sí.
    Tiempo O((n + m) log n): cada amistad inserta a lo sumo una entrada
    (≤ 2m entradas, log(2m) = O(log n)). Espacio O(n + m).
    Precondición: a existe (lo valida quien llama).
    """
    K = g.K
    etiqueta: dict[int, tuple[float, int, int]] = {a: (0.0, 0, a)}
    cerrado: set[int] = set()
    heap: list[tuple[float, int, int]] = [(0.0, 0, a)]
    while heap:
        c, h, u = heapq.heappop(heap)
        if u in cerrado or (c, h) != etiqueta[u][:2]:
            continue                        # entrada obsoleta (inserción perezosa)
        if u == b:
            break
        cerrado.add(u)
        for v, w in g.adj[u].items():
            if v in cerrado:
                continue
            nueva = (c + costo(w, K), h + 1, u)
            if v not in etiqueta or nueva < etiqueta[v]:
                etiqueta[v] = nueva
                heapq.heappush(heap, nueva[:2] + (v,))
    return etiqueta


def solidez_de(g: Grafo, cadena: list[int]) -> float:
    """Π p(e) sobre las amistades consecutivas de la cadena. O(len(cadena)).

    Lanza KeyError si dos usuarios consecutivos no son amigos. Cadena de un
    solo usuario → 1.0 (producto vacío).
    """
    s = 1.0
    for x, y in zip(cadena, cadena[1:]):
        s *= probabilidad(g.adj[x][y], g.K)
    return s
