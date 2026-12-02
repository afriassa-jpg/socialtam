"""Clase Grafo: la red social como lista de adyacencia con tablas hash.

Representación: adj[u] = {v: interacciones_mes}. Grafo no dirigido: cada amistad
se guarda dos veces (adj[a][b] y adj[b][a]) con el mismo peso.
  - ¿Son amigos?  v in adj[u]           O(1) esperado (tabla hash)
  - Vecinos de u: adj[u]                O(grado(u)) para recorrerlos
  - Memoria:      O(n + m)              frente a O(n²) de una matriz
"""
from __future__ import annotations

import statistics
import time
from collections import Counter, deque

from carga import DatosCrudos, Usuario, leer_carpeta
from ranking import Ranking
from trie import Trie


class Grafo:
    """Red social no dirigida y ponderada por interacciones_mes."""

    def __init__(self, datos: DatosCrudos) -> None:
        """Construye el grafo con usuarios y amistades ya validados por carga.py.

        Tiempo O(n log n + m + Σ longitudes de nombres) esperado: adj O(n + m),
        Trie O(Σ L), ranking AVL O(n log n). Espacio O(n + m + Σ L).
        Todo usuario tiene entrada en adj, también los aislados (adj[u] == {}).
        K = max(1, mediana de interacciones_mes) se calcula aquí una sola vez y
        queda fijo: si cambiara con cada amistad agregada, la solidez de cadenas
        que no la usan cambiaría también.
        """
        self.usuarios: dict[int, Usuario] = datos.usuarios
        self.advertencias: Counter = datos.advertencias
        self.adj: dict[int, dict[int, int]] = {u: {} for u in datos.usuarios}
        for a, b, w in datos.amistades:
            self.adj[a][b] = w
            self.adj[b][a] = w
        self.m: int = len(datos.amistades)
        pesos = [w for _, _, w in datos.amistades]
        self.K: float = max(1, statistics.median(pesos)) if pesos else 1
        # Índices que se mantienen junto con adj (no son cachés: nunca quedan viejos).
        # El Trie solo depende de los nombres, que no cambian; el ranking se
        # actualiza en agregar_amistad y eliminar_amistad, en la misma operación.
        self.trie = Trie()
        for u in sorted(self.usuarios):                 # ascendente: listas de ids ya ordenadas
            self.trie.insertar(self.usuarios[u].nombre, u)
        self.ranking = Ranking({u: len(vec) for u, vec in self.adj.items()})
        self.tiempo_carga: float = 0.0

    @classmethod
    def desde_carpeta(cls, carpeta: str) -> "Grafo":
        """Lee la carpeta y construye el grafo; guarda el tiempo en tiempo_carga (s).

        O(n + m). Lanza carga.ErrorCarga si falta un archivo o una columna.
        """
        t0 = time.perf_counter()
        g = cls(leer_carpeta(carpeta))
        g.tiempo_carga = time.perf_counter() - t0
        return g

    # ---------- consultas básicas ----------
    @property
    def n(self) -> int:
        """Número de usuarios, incluidos los aislados. O(1)."""
        return len(self.adj)

    def existe(self, u: int) -> bool:
        """¿Existe el usuario u? O(1) esperado."""
        return u in self.adj

    def son_amigos(self, a: int, b: int) -> bool:
        """¿a y b son amigos? O(1) esperado: búsqueda en la tabla hash adj[a].

        Con una lista sin hash costaría O(grado(a)), hasta 240 en grande.
        Ids inexistentes → False.
        """
        return a in self.adj and b in self.adj[a]

    def grado(self, u: int) -> int:
        """Número de amigos de u. O(1). Lanza KeyError si u no existe."""
        return len(self.adj[u])

    def nombre(self, u: int) -> str:
        """Nombre completo de u (espacios ya colapsados). O(1) esperado. KeyError si no existe."""
        return self.usuarios[u].nombre

    # ---------- actualización ----------
    def validar_id(self, u: object) -> None:
        """Lanza ValueError si u no es un entero (bool no cuenta) o no existe. O(1) esperado."""
        if not isinstance(u, int) or isinstance(u, bool):
            raise ValueError(f"el id {u!r} no es un entero")
        if u not in self.adj:
            raise ValueError(f"no existe el usuario {u}")

    def agregar_amistad(self, a: int, b: int, interacciones: int) -> None:
        """Agrega la amistad a–b y actualiza el ranking en la misma operación. O(log n).

        Grafo O(1) esperado; ranking: a y b suben un grado, cada uno se borra y
        reinserta en el AVL, O(log n). Rechaza con ValueError (y sin modificar
        nada, ni grafo ni ranking): a == b, id inexistente, ya son amigos,
        interacciones negativas o no enteras. Todo se valida antes de modificar.
        """
        self.validar_id(a)
        self.validar_id(b)
        if a == b:
            raise ValueError("un usuario no puede ser amigo de sí mismo")
        if not isinstance(interacciones, int) or isinstance(interacciones, bool):
            raise ValueError("las interacciones deben ser un entero")
        if interacciones < 0:
            raise ValueError("las interacciones no pueden ser negativas")
        if b in self.adj[a]:
            raise ValueError(f"{a} y {b} ya son amigos")
        self.adj[a][b] = interacciones
        self.adj[b][a] = interacciones
        self.m += 1
        self.ranking.cambiar_grado(a, len(self.adj[a]) - 1, len(self.adj[a]))
        self.ranking.cambiar_grado(b, len(self.adj[b]) - 1, len(self.adj[b]))

    def eliminar_amistad(self, a: int, b: int) -> int:
        """Elimina la amistad a–b, actualiza el ranking y devuelve sus interacciones. O(log n).

        Grafo O(1) esperado; ranking O(log n) como en agregar_amistad.
        Rechaza con ValueError (sin modificar nada) si algún id no existe o si no son amigos.
        """
        self.validar_id(a)
        self.validar_id(b)
        if b not in self.adj[a]:
            raise ValueError(f"{a} y {b} no son amigos")
        w = self.adj[a].pop(b)
        del self.adj[b][a]
        self.m -= 1
        self.ranking.cambiar_grado(a, len(self.adj[a]) + 1, len(self.adj[a]))
        self.ranking.cambiar_grado(b, len(self.adj[b]) + 1, len(self.adj[b]))
        return w

    # ---------- estructura global ----------
    def componentes(self) -> list[list[int]]:
        """Componentes conexas, cada una con ids ascendentes.

        Ordenadas de mayor a menor tamaño; empate, por menor id. BFS iterativo
        (cola explícita, sin recursión) desde cada usuario no visitado en orden
        ascendente de id. Tiempo O(n log n + m) (el log n es por ordenar ids para
        que la salida sea determinista; el recorrido es O(n + m)); espacio O(n).
        Un aislado es una componente de tamaño 1.
        """
        visto: set[int] = set()
        comps: list[list[int]] = []
        for s in sorted(self.adj):
            if s in visto:
                continue
            visto.add(s)
            comp, cola = [s], deque([s])
            while cola:
                u = cola.popleft()
                for v in self.adj[u]:
                    if v not in visto:
                        visto.add(v)
                        comp.append(v)
                        cola.append(v)
            comp.sort()
            comps.append(comp)
        comps.sort(key=lambda c: (-len(c), c[0]))
        return comps

    def amistades(self) -> list[tuple[int, int, int]]:
        """Todas las amistades como (a, b, w) con a < b, ordenadas. O(m log m)."""
        return sorted((a, b, w) for a, vec in self.adj.items() for b, w in vec.items() if a < b)

    def resumen(self) -> dict:
        """Estadísticas de la red para imprimir al cargar. O(n log n + m)."""
        comps = self.componentes()
        grados = {u: len(v) for u, v in self.adj.items()}
        u_max = min(grados, key=lambda u: (-grados[u], u)) if grados else None
        return {
            "usuarios": self.n,
            "amistades": self.m,
            "componentes": len(comps),
            "mayores": [len(c) for c in comps[:3]],
            "aislados": sorted(u for u, d in grados.items() if d == 0),
            "ceros": sum(1 for a, vec in self.adj.items() for b, w in vec.items() if a < b and w == 0),
            "grado_max": (u_max, grados[u_max]) if grados else (None, 0),
            "grado_mediano": statistics.median(grados.values()) if grados else 0,
            "K": self.K,
            "advertencias": dict(self.advertencias),
            "tiempo_carga": self.tiempo_carga,
        }
