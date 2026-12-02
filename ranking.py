"""3.6 Ranking de influencia: usuarios ordenados por número de amigos.

Cada usuario es una clave (−grado, id) en un árbol AVL. Comparar tuplas es
lexicográfico, así que el orden ascendente de claves es: más amigos primero y,
con empate, menor id primero; justo el ranking del enunciado. Están todos los
usuarios, también los de grado 0.
  - Cambio de grado de u: borrar (−viejo, u) e insertar (−nuevo, u), O(log n).
  - Top-k: recorrido en orden que se detiene en k, O(log n + k).
Alternativas: heap (no borra claves arbitrarias y el top-k exige copiarlo,
O(n + k log n)); reordenar en cada consulta, O(n log n); Skip List, O(log n)
solo esperado (misma interfaz, se mide en bench.py).
"""
from __future__ import annotations

from avl import AVL
from skiplist import SkipList


class Ranking:
    """Ranking por grado sobre un conjunto ordenado (AVL por omisión, o SkipList para comparar)."""

    def __init__(self, grados: dict[int, int], estructura: str = "avl") -> None:
        """Inserta (−grado, id) de cada usuario. Tiempo O(n log n), espacio O(n).

        estructura: "avl" o "skiplist"; otro valor → ValueError.
        """
        if estructura == "avl":
            self.arbol: AVL | SkipList = AVL()
        elif estructura == "skiplist":
            self.arbol = SkipList()
        else:
            raise ValueError(f"estructura desconocida: {estructura!r}")
        for u in sorted(grados):
            self.arbol.insertar((-grados[u], u))

    def __len__(self) -> int:
        return len(self.arbol)

    def cambiar_grado(self, u: int, viejo: int, nuevo: int) -> None:
        """Mueve a u de la clave (−viejo, u) a (−nuevo, u). O(log n).

        KeyError si (−viejo, u) no está: indicaría que el ranking y el grafo se desincronizaron.
        """
        self.arbol.eliminar((-viejo, u))
        self.arbol.insertar((-nuevo, u))

    def top(self, k: int) -> list[tuple[int, int]]:
        """Los k usuarios con más amigos como pares (id, número_de_amigos). O(log n + k).

        Empate de grado: primero el menor id. k = 0 → []; k > n → los n pares;
        k negativo o no entero → ValueError.
        """
        if not isinstance(k, int) or isinstance(k, bool):
            raise ValueError(f"k debe ser un entero, no {k!r}")
        if k < 0:
            raise ValueError("k no puede ser negativo")
        return [(u, -g) for g, u in self.arbol.primeros(k)]
