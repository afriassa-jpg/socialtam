"""Árbol AVL propio: árbol binario de búsqueda autobalanceado.

Invariante: en cada nodo, |altura(izq) − altura(der)| ≤ 1. Con eso, un árbol de
altura h tiene al menos F(h+2) − 1 nodos (Fibonacci), así que h ≤ 1.44·log₂(n+2):
insertar, eliminar y buscar cuestan O(log n). Tras cada inserción o eliminación
se recalculan alturas en el camino de regreso y se aplica una rotación simple
(casos LL, RR) o doble (LR, RL) donde el balance llega a ±2.

Las claves solo necesitan compararse con <. El ranking usa (−grado, id): el
recorrido en orden ya es el ranking con desempate por menor id.

Insertar y eliminar son recursivos: la profundidad de la recursión es la altura,
≤ 1.44·log₂(n+2) ≈ 17 con n = 3000 y ≈ 29 con n = 10⁶, lejos del límite de 1000.
El recorrido en orden (top-k) es iterativo con pila explícita y se detiene en k.
"""
from __future__ import annotations

from typing import Any


class _Nodo:
    __slots__ = ("clave", "izq", "der", "altura")

    def __init__(self, clave: Any) -> None:
        self.clave = clave
        self.izq: _Nodo | None = None
        self.der: _Nodo | None = None
        self.altura = 1             # una hoja mide 1; el árbol vacío, 0


def _h(n: _Nodo | None) -> int:
    return n.altura if n is not None else 0


def _actualizar(n: _Nodo) -> None:
    n.altura = 1 + max(_h(n.izq), _h(n.der))


def _rotar_der(y: _Nodo) -> _Nodo:
    """    y            x
          / \\          / \\
         x   C   →    A   y
        / \\              / \\
       A   B            B   C      O(1): solo cambian dos punteros y dos alturas."""
    x = y.izq
    y.izq = x.der
    x.der = y
    _actualizar(y)
    _actualizar(x)
    return x


def _rotar_izq(x: _Nodo) -> _Nodo:
    """Espejo de _rotar_der. O(1)."""
    y = x.der
    x.der = y.izq
    y.izq = x
    _actualizar(x)
    _actualizar(y)
    return y


def _balancear(n: _Nodo) -> _Nodo:
    """Recalcula la altura de n y, si su balance es ±2, rota. Devuelve la nueva raíz del subárbol. O(1).

    Si el hijo pesado está cargado hacia adentro (LR o RL) primero se rota el
    hijo y luego n (rotación doble). Con empate en el hijo, caso que solo ocurre
    al eliminar, basta la rotación simple.
    """
    _actualizar(n)
    balance = _h(n.izq) - _h(n.der)
    if balance > 1:
        if _h(n.izq.izq) < _h(n.izq.der):       # LR
            n.izq = _rotar_izq(n.izq)
        return _rotar_der(n)                    # LL
    if balance < -1:
        if _h(n.der.der) < _h(n.der.izq):       # RL
            n.der = _rotar_der(n.der)
        return _rotar_izq(n)                    # RR
    return n


class AVL:
    """Conjunto ordenado de claves comparables sobre un árbol AVL."""

    def __init__(self) -> None:
        self.raiz: _Nodo | None = None
        self.n = 0

    def __len__(self) -> int:
        return self.n

    def altura(self) -> int:
        """Altura del árbol (0 si está vacío). O(1)."""
        return _h(self.raiz)

    def __contains__(self, clave: Any) -> bool:
        """Búsqueda binaria desde la raíz. O(log n), iterativa."""
        n = self.raiz
        while n is not None:
            if clave < n.clave:
                n = n.izq
            elif n.clave < clave:
                n = n.der
            else:
                return True
        return False

    def insertar(self, clave: Any) -> None:
        """Inserta una clave nueva. Tiempo O(log n), espacio O(log n) por la recursión.

        KeyError si la clave ya está (y el árbol no cambia).
        """
        self.raiz = self._insertar(self.raiz, clave)
        self.n += 1

    def _insertar(self, n: _Nodo | None, clave: Any) -> _Nodo:
        if n is None:
            return _Nodo(clave)
        if clave < n.clave:
            n.izq = self._insertar(n.izq, clave)
        elif n.clave < clave:
            n.der = self._insertar(n.der, clave)
        else:
            raise KeyError(f"la clave {clave!r} ya está en el árbol")
        return _balancear(n)

    def eliminar(self, clave: Any) -> None:
        """Elimina una clave. Tiempo O(log n), espacio O(log n) por la recursión.

        Nodo con dos hijos: se reemplaza su clave por la del sucesor (mínimo del
        subárbol derecho) y se elimina el sucesor. KeyError si la clave no está
        (y el árbol no cambia).
        """
        self.raiz = self._eliminar(self.raiz, clave)
        self.n -= 1

    def _eliminar(self, n: _Nodo | None, clave: Any) -> _Nodo | None:
        if n is None:
            raise KeyError(f"la clave {clave!r} no está en el árbol")
        if clave < n.clave:
            n.izq = self._eliminar(n.izq, clave)
        elif n.clave < clave:
            n.der = self._eliminar(n.der, clave)
        else:
            if n.izq is None:
                return n.der
            if n.der is None:
                return n.izq
            sucesor = n.der
            while sucesor.izq is not None:
                sucesor = sucesor.izq
            n.clave = sucesor.clave
            n.der = self._eliminar(n.der, sucesor.clave)
        return _balancear(n)

    def primeros(self, k: int) -> list[Any]:
        """Las k claves menores, en orden. Tiempo O(log n + k), espacio O(log n + k).

        Recorrido en orden iterativo: una pila con el camino izquierdo pendiente;
        se detiene al juntar k claves, sin tocar el resto del árbol.
        k ≥ n → todas las claves; k = 0 → []; k < 0 → ValueError.
        """
        if k < 0:
            raise ValueError("k no puede ser negativo")
        res: list[Any] = []
        pila: list[_Nodo] = []
        n = self.raiz
        while len(res) < k and (pila or n is not None):
            while n is not None:
                pila.append(n)
                n = n.izq
            n = pila.pop()
            res.append(n.clave)
            n = n.der
        return res

    def en_orden(self) -> list[Any]:
        """Todas las claves en orden ascendente. O(n)."""
        return self.primeros(self.n)

    def verificar(self) -> None:
        """Comprueba los invariantes; AssertionError si alguno falla. O(n). Solo para tests.

        Orden BST estricto (en orden creciente), alturas guardadas = alturas
        reales, |balance| ≤ 1 en cada nodo y n = número de nodos.
        """
        claves = self.en_orden()
        assert len(claves) == self.n, f"n = {self.n} pero hay {len(claves)} nodos"
        assert all(a < b for a, b in zip(claves, claves[1:])), "se rompió el orden BST"
        # Postorden iterativo: altura real de cada nodo a partir de las de sus hijos.
        real: dict[int, int] = {}
        pila: list[tuple[_Nodo, bool]] = [(self.raiz, False)] if self.raiz else []
        while pila:
            nodo, hijos_listos = pila.pop()
            if not hijos_listos:
                pila.append((nodo, True))
                for hijo in (nodo.izq, nodo.der):
                    if hijo is not None:
                        pila.append((hijo, False))
                continue
            hi = real[id(nodo.izq)] if nodo.izq else 0
            hd = real[id(nodo.der)] if nodo.der else 0
            assert abs(hi - hd) <= 1, f"balance {hi - hd} en la clave {nodo.clave!r}"
            real[id(nodo)] = 1 + max(hi, hd)
            assert nodo.altura == real[id(nodo)], f"altura guardada incorrecta en {nodo.clave!r}"
