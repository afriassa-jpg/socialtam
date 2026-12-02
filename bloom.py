"""Extra 3 (estructura probabilística): Bloom Filter propio y descartes de sugerencias.

Un Bloom Filter es un arreglo de m bits y k funciones hash. insertar(x) prende
los k bits h_1(x) … h_k(x); contiene(x) responde True si los k están prendidos.
  - Nunca hay falsos negativos: lo insertado siempre responde True.
  - Puede haber falsos positivos: bits prendidos por otros elementos. Con n
    elementos la probabilidad es ≈ (1 − e^(−kn/m))^k.
Tamaño óptimo para n elementos y tasa p: m = −n ln p / (ln 2)² bits y
k = (m/n) ln 2 funciones (≈ 9.6 bits y 7 funciones por elemento con p = 1 %).

Doble hashing (Kirsch y Mitzenmacher, 2006): h_i(x) = (h1 + i·h2) mod m, con h1 y
h2 tomados de un solo resumen blake2b de 16 bytes: k posiciones con un cálculo
de hash y la misma tasa asintótica que k funciones independientes. blake2b (de
hashlib, biblioteca estándar) no depende de PYTHONHASHSEED: el filtro es igual
en cada ejecución y en cada máquina.

Por qué aquí sí y en «¿son amigos?» no: un falso positivo en descartes solo
oculta una sugerencia válida (y una descartada nunca reaparece, porque no hay
falsos negativos); en amistades declararía amigas a dos personas que no lo son,
y además las amistades ya caben en un conjunto exacto con verificación O(1).
"""
from __future__ import annotations

import hashlib
import math

from grafo import Grafo
from sugerencias import sugerir_amigos

DESCARTES_POR_USUARIO = 50
TASA_OBJETIVO = 0.01


class BloomFilter:
    """Bloom Filter sobre enteros o tuplas de enteros, con bits en un bytearray."""

    def __init__(self, n_esperado: int, p: float = TASA_OBJETIVO) -> None:
        """Dimensiona para n_esperado elementos con tasa de falsos positivos p.

        m = ⌈−n ln p / (ln 2)²⌉ bits, k = max(1, round((m/n) ln 2)).
        Tiempo O(m / 8) para crear el arreglo; espacio m/8 bytes.
        ValueError si n_esperado < 1 o p no está en (0, 1).
        """
        if n_esperado < 1:
            raise ValueError("n_esperado debe ser al menos 1")
        if not 0 < p < 1:
            raise ValueError("p debe estar entre 0 y 1")
        self.n_esperado = n_esperado
        self.p_objetivo = p
        self.m = math.ceil(-n_esperado * math.log(p) / math.log(2) ** 2)
        self.k = max(1, round(self.m / n_esperado * math.log(2)))
        self.bits = bytearray((self.m + 7) // 8)
        self.insertados = 0

    def _posiciones(self, x: int | tuple[int, ...]) -> list[int]:
        """Las k posiciones de x por doble hashing. O(k) más un hash del tamaño de x."""
        clave = repr(x).encode()
        d = hashlib.blake2b(clave, digest_size=16).digest()
        h1 = int.from_bytes(d[:8], "little")
        h2 = int.from_bytes(d[8:], "little") % (self.m - 1) + 1 if self.m > 1 else 1   # h2 ≠ 0 mod m
        return [(h1 + i * h2) % self.m for i in range(self.k)]

    def insertar(self, x: int | tuple[int, ...]) -> bool:
        """Prende los k bits de x. Devuelve True si alguno estaba apagado (x era nuevo seguro).

        False significa «ya parecía estar»: x ya se había insertado o es un falso
        positivo; no se puede distinguir. O(k).
        """
        nuevo = False
        for i in self._posiciones(x):
            byte, bit = divmod(i, 8)
            if not self.bits[byte] >> bit & 1:
                nuevo = True
                self.bits[byte] |= 1 << bit
        if nuevo:
            self.insertados += 1
        return nuevo

    def __contains__(self, x: int | tuple[int, ...]) -> bool:
        """True si los k bits de x están prendidos (puede ser falso positivo). O(k)."""
        return all(self.bits[i >> 3] >> (i & 7) & 1 for i in self._posiciones(x))

    def tasa_teorica(self, n: int | None = None) -> float:
        """(1 − e^(−kn/m))^k con n insertados (por omisión, los insertados hasta ahora). O(1)."""
        n = self.insertados if n is None else n
        return (1 - math.exp(-self.k * n / self.m)) ** self.k

    def bytes(self) -> int:
        """Memoria del arreglo de bits en bytes, m/8. O(1)."""
        return len(self.bits)


class Descartes:
    """Sugerencias que cada usuario rechazó, en un Bloom Filter con claves (u, v).

    Dimensionado para DESCARTES_POR_USUARIO × usuarios descartes con p = 1 %.
    Vive en la sesión de la CLI, no en Grafo: no es un resultado derivado del
    grafo sino una preferencia del usuario, y no cambia ninguna salida obligatoria
    (sugerir sigue mostrando todo; solo sugerir_nuevas filtra).
    """

    def __init__(self, g: Grafo) -> None:
        self.g = g
        self.filtro = BloomFilter(max(1, DESCARTES_POR_USUARIO * g.n), TASA_OBJETIVO)

    def descartar(self, u: int, v: int) -> bool:
        """u rechaza la sugerencia v. True si es nuevo; False si ya figuraba (o falso positivo). O(k).

        ValueError si algún id no existe, u == v o ya son amigos (no sería una
        sugerencia). Se permite descartar a quien todavía no es candidato: si
        más adelante lo fuera, no aparece. La clave es el par ordenado (u, v):
        que u descarte a v no oculta a u en las sugerencias de v.
        """
        self.g.validar_id(u)
        self.g.validar_id(v)
        if u == v:
            raise ValueError("un usuario no puede descartarse a sí mismo")
        if self.g.son_amigos(u, v):
            raise ValueError(f"{u} y {v} ya son amigos: no es una sugerencia")
        return self.filtro.insertar((u, v))

    def sugerir_nuevas(self, u: int) -> list[tuple[int, int]]:
        """sugerir_amigos(u) sin los candidatos que u descartó, en el mismo orden.

        Tiempo O(Σ_{v∈N(u)} grado(v) + c log c + c·k), c = candidatos. Un falso
        positivo oculta una sugerencia válida con probabilidad ≈ tasa_teorica();
        una descartada nunca reaparece. ValueError si u no existe.
        """
        return [(v, c) for v, c in sugerir_amigos(self.g, u) if (u, v) not in self.filtro]
