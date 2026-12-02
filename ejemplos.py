"""Comando ejemplos: elige, del conjunto cargado, usuarios y pares que ilustran cada operación.

Así la demo funciona con el conjunto sorpresa sin conocer sus ids: la CLI guarda
cada elección como variable ($hub, $aislado, ...) que demo.txt usa.
Todo es determinista: se recorre en orden de id y los empates se rompen por id.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from busqueda import distancias_desde
from criticas import puentes
from grafo import Grafo
from solidez import arbol_mas_solido
from sugerencias import sugerir_amigos
from trie import normalizar

MAX_FUENTES = 20    # fuentes que se prueban para el par «más sólida con más saltos» (cada una O((n+m) log n))


@dataclass
class Ejemplos:
    """Elecciones de ejemplos(); None cuando el conjunto no tiene ese caso."""
    hub: int | None = None
    aislado: int | None = None
    sep: tuple[int, int] | None = None              # par en componentes distintas
    solida: tuple[int, int] | None = None           # cadena más sólida con más saltos que la más corta
    puente: tuple[int, int, int, int] | None = None  # (a, b, interacciones, separados)
    prefijo: str | None = None
    sugerido: int | None = None                     # primera sugerencia del hub (demo de descartar)
    notas: dict[str, str] = field(default_factory=dict)

    def variables(self) -> dict[str, str]:
        """Variables para la CLI: nombre → texto que sustituye a $nombre."""
        v: dict[str, str] = {}
        if self.hub is not None:
            v["hub"] = str(self.hub)
        if self.aislado is not None:
            v["aislado"] = str(self.aislado)
        if self.sep is not None:
            v["sep_a"], v["sep_b"] = map(str, self.sep)
        if self.solida is not None:
            v["solida_a"], v["solida_b"] = map(str, self.solida)
        if self.puente is not None:
            v["puente_a"], v["puente_b"] = map(str, self.puente[:2])
        if self.prefijo:
            v["prefijo"] = self.prefijo
        if self.sugerido is not None:
            v["sugerido"] = str(self.sugerido)
        return v


def _saltos(k: int) -> str:
    return f"{k} salto{'' if k == 1 else 's'}"


def par_solida_con_mas_saltos(g: Grafo, fuentes: list[int]) -> tuple[int, int, int, int] | None:
    """Primer par (s, t, saltos_bfs, saltos_solida) con saltos_solida > saltos_bfs.

    Para cada fuente s (en el orden dado): un BFS (saltos mínimos) y un Dijkstra
    completo (saltos de la cadena más sólida) desde s, O((n + m) log n). Entre
    los t de s que cumplen, elige el de menor distancia BFS (la cadena es corta
    y se lee en la demo), luego el de mayor diferencia y luego el menor id.
    Peor caso O(F (n + m) log n) con F = len(fuentes).
    """
    for s in fuentes:
        dist = distancias_desde(g, s)
        etiqueta = arbol_mas_solido(g, s)
        candidatos = [(d, -(etiqueta[t][1] - d), t) for t, d in dist.items() if etiqueta[t][1] > d]
        if candidatos:
            d, menos_dif, t = min(candidatos)
            return s, t, d, d - menos_dif
    return None


def elegir(g: Grafo) -> Ejemplos:
    """Elige los ejemplos del conjunto actual (refleja agregar y eliminar).

    - hub: primero del ranking (más amigos, empate menor id), O(log n).
    - aislado: menor id sin amigos.
    - sep: menor id de la componente mayor y de la segunda (si hay más de una).
    - solida: ver par_solida_con_mas_saltos; fuentes: el hub y luego ids ascendentes,
      a lo sumo MAX_FUENTES con al menos un amigo.
    - puente: el que más usuarios separa (criticas.puentes), O(n + m).
    - prefijo: 3 primeras letras normalizadas del menor id cuyo nombre empieza con
      letra acentuada (muestra que «osc» encuentra a «Óscar»); si no hay, del hub.
    - sugerido: primera sugerencia del hub (para la demo de descartar), O(Σ grado de sus amigos).
    Tiempo O(MAX_FUENTES (n + m) log n); en grande, del orden de décimas de segundo.
    """
    e = Ejemplos()
    if g.n == 0:
        return e
    e.hub = g.ranking.top(1)[0][0]
    e.aislado = min((u for u in g.adj if not g.adj[u]), default=None)
    comps = g.componentes()
    if len(comps) > 1:
        e.sep = (comps[0][0], comps[1][0])
    fuentes = [e.hub] + [u for u in sorted(g.adj) if g.adj[u] and u != e.hub][:MAX_FUENTES - 1]
    r = par_solida_con_mas_saltos(g, fuentes)
    if r is not None:
        s, t, d, h = r
        e.solida = (s, t)
        e.notas["solida"] = f"{_saltos(d)} como mínimo, {_saltos(h)} por la cadena más sólida"
    ps = puentes(g)
    if ps:
        e.puente = ps[0]
    acentuado = next((u for u in sorted(g.usuarios)
                      if g.nombre(u)[:1].casefold() != normalizar(g.nombre(u))[:1]), None)
    base = acentuado if acentuado is not None else e.hub
    e.prefijo = normalizar(g.nombre(base))[:3] or None
    sugerencias = sugerir_amigos(g, e.hub)
    if sugerencias:
        e.sugerido = sugerencias[0][0]
    return e
