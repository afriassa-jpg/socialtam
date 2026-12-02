"""Skip List propia con la misma interfaz que AVL (solo para comparar tiempos en bench.py).

Una lista enlazada ordenada con niveles "exprés": cada nodo sube un nivel más con
probabilidad 1/2. El nivel i tiene ≈ n/2^i nodos, así que una búsqueda baja
≈ log₂ n niveles y avanza ≈ 2 nodos por nivel: O(log n) *esperado* (aleatorizado),
O(n) en el peor caso (todos los nodos con nivel 1). Espacio esperado 2n punteros.
El ranking usa el AVL porque garantiza O(log n) en el peor caso; esta estructura
se mide contra él. Semilla fija (2026): mismos niveles en cada ejecución.
"""
from __future__ import annotations

import random
from typing import Any

MAX_NIVEL = 32          # 2^32 claves antes de que el tope importe
P = 0.5


class _Nodo:
    __slots__ = ("clave", "sig")

    def __init__(self, clave: Any, nivel: int) -> None:
        self.clave = clave
        self.sig: list[_Nodo | None] = [None] * nivel   # sig[i] = siguiente en el nivel i


class SkipList:
    """Conjunto ordenado de claves comparables sobre una Skip List."""

    def __init__(self, semilla: int = 2026) -> None:
        self.rnd = random.Random(semilla)
        self.cabeza = _Nodo(None, MAX_NIVEL)    # centinela: precede a todas las claves
        self.nivel = 1                          # niveles en uso
        self.n = 0

    def __len__(self) -> int:
        return self.n

    def _nivel_aleatorio(self) -> int:
        """Número de "monedas" seguidas: P(nivel ≥ i) = 1/2^(i−1). O(1) esperado."""
        nivel = 1
        while nivel < MAX_NIVEL and self.rnd.random() < P:
            nivel += 1
        return nivel

    def _predecesores(self, clave: Any) -> list[_Nodo]:
        """Por nivel, el último nodo con clave < clave. O(log n) esperado."""
        pred = [self.cabeza] * MAX_NIVEL
        x = self.cabeza
        for i in range(self.nivel - 1, -1, -1):
            while x.sig[i] is not None and x.sig[i].clave < clave:
                x = x.sig[i]
            pred[i] = x
        return pred

    def __contains__(self, clave: Any) -> bool:
        """O(log n) esperado."""
        x = self._predecesores(clave)[0].sig[0]
        return x is not None and not (clave < x.clave) and not (x.clave < clave)

    def insertar(self, clave: Any) -> None:
        """Inserta una clave nueva. O(log n) esperado. KeyError si ya está (no cambia nada)."""
        pred = self._predecesores(clave)
        x = pred[0].sig[0]
        if x is not None and not (clave < x.clave) and not (x.clave < clave):
            raise KeyError(f"la clave {clave!r} ya está en la lista")
        nivel = self._nivel_aleatorio()
        self.nivel = max(self.nivel, nivel)
        nuevo = _Nodo(clave, nivel)
        for i in range(nivel):
            nuevo.sig[i] = pred[i].sig[i]
            pred[i].sig[i] = nuevo
        self.n += 1

    def eliminar(self, clave: Any) -> None:
        """Elimina una clave. O(log n) esperado. KeyError si no está (no cambia nada)."""
        pred = self._predecesores(clave)
        x = pred[0].sig[0]
        if x is None or clave < x.clave or x.clave < clave:
            raise KeyError(f"la clave {clave!r} no está en la lista")
        for i in range(len(x.sig)):
            pred[i].sig[i] = x.sig[i]
        while self.nivel > 1 and self.cabeza.sig[self.nivel - 1] is None:
            self.nivel -= 1
        self.n -= 1

    def primeros(self, k: int) -> list[Any]:
        """Las k claves menores, en orden: se camina el nivel 0. O(k). k < 0 → ValueError."""
        if k < 0:
            raise ValueError("k no puede ser negativo")
        res: list[Any] = []
        x = self.cabeza.sig[0]
        while x is not None and len(res) < k:
            res.append(x.clave)
            x = x.sig[0]
        return res

    def en_orden(self) -> list[Any]:
        """Todas las claves en orden ascendente. O(n)."""
        return self.primeros(self.n)

    def verificar(self) -> None:
        """Cada nivel está ordenado y es sublista del nivel de abajo; n es correcto. O(n · niveles). Solo tests."""
        abajo = None
        for i in range(self.nivel):
            claves, x = [], self.cabeza.sig[i]
            while x is not None:
                claves.append(x.clave)
                x = x.sig[i]
            assert all(a < b for a, b in zip(claves, claves[1:])), f"nivel {i} desordenado"
            if abajo is not None:
                assert set(claves) <= set(abajo), f"el nivel {i} tiene claves que no están abajo"
            else:
                assert len(claves) == self.n, f"n = {self.n} pero el nivel 0 tiene {len(claves)}"
            abajo = claves
        assert all(self.cabeza.sig[i] is None for i in range(self.nivel, MAX_NIVEL)), "nivel en uso mal contado"
