"""3.4 Sugerencias de amistad: amigos de amigos, ordenados por amigos en común."""
from __future__ import annotations

from grafo import Grafo


def sugerir_amigos(g: Grafo, u: int) -> list[tuple[int, int]]:
    """Lista completa de pares (id, amigos_en_comun) para u.

    Candidato: usuario a distancia exactamente 2 (ni u ni un amigo de u). Para
    cada amigo v de u y cada amigo w de v, cuenta[w] += 1: al terminar, cuenta[w]
    es |N(u) ∩ N(w)| porque cada amigo común v aporta exactamente un +1.
    Orden: más amigos en común primero; empate, menor id → clave (−en_común, id).
    Tiempo O(Σ_{v∈N(u)} grado(v) + c log c), c = candidatos; espacio O(c).
    Los hubs dominan el costo: si u es amigo de un hub de 240, ese amigo aporta
    240 pasos. Alternativa: fila u de A² con matriz de adyacencia, O(n²).
    Casos borde: u aislado o cuyos amigos de amigos ya son sus amigos → [];
    id inexistente o no entero → ValueError. Si u y w son amigos aunque tengan
    amigos en común, w no se sugiere.
    """
    g.validar_id(u)
    amigos = g.adj[u]
    cuenta: dict[int, int] = {}
    for v in amigos:
        for w in g.adj[v]:
            if w != u and w not in amigos:
                cuenta[w] = cuenta.get(w, 0) + 1
    return sorted(cuenta.items(), key=lambda p: (-p[1], p[0]))
