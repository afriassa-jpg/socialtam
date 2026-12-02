"""Medición de tiempos de SocialTAM: python bench.py <carpeta>   (p. ej. datos/grande)

Genera resultados/tiempos.md y resultados/tiempos.csv (en la raíz del
repositorio) con la CPU y la versión de Python. Ningún número del reporte se
escribe a mano: todos salen de este script.

Secciones:
  1. Operaciones: mediana y p95 en ms de cada operación (carga, separación,
     k saltos, cadena más sólida, troncal, sugerencias, búsqueda, ranking,
     agregar y eliminar), con consultas aleatorias (random.Random(2026)) y casos
     fijos que se eligen de los datos: el usuario de mayor grado, un aislado,
     los extremos de la cadena más larga y pares en componentes distintas.
  2. Alternativas: ranking AVL vs Skip List vs reordenar; búsqueda Trie vs
     bisect vs recorrido lineal; adyacencia dict vs matriz n×n (memoria con
     tracemalloc y tiempo de BFS). Cada alternativa se compara contra la
     implementación del proyecto: deben dar el mismo resultado.
  3. Escalamiento: BFS, Dijkstra y Prim en subgrafos inducidos de 750, 1500,
     2250 y n usuarios; razón t/(n+m) para BFS y t/((n+m)·log₂ n) para Dijkstra
     y Prim. Si la razón es casi constante, el análisis se confirma.
  4. Experimento de K: agregar una amistad muy pesada entre los extremos de la
     cadena más larga y contar cuántas cadenas más sólidas que NO la usan
     cambian, con K = mediana fija contra K = máximo de interacciones
     (normalizar por el peso máximo, recalculado tras agregar).

Método: time.perf_counter, una ronda de calentamiento antes de medir y el
recolector de basura apagado durante cada medición (lo mismo que hace timeit),
para que una pausa del gc no caiga al azar dentro de una consulta.
p95 = percentil 95 por rango más cercano: el valor en la posición ⌈0.95·N⌉ de
los tiempos ordenados.
"""
from __future__ import annotations

import bisect
import csv
import gc
import math
import os
import platform
import random
import statistics
import sys
import time
import tracemalloc
from collections import deque
from typing import Any, Callable, Iterable

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RAIZ)

from busqueda import distancias_desde, grados_separacion, usuarios_a_k_saltos  # noqa: E402
from carga import DatosCrudos, ErrorCarga, leer_carpeta  # noqa: E402
from grafo import Grafo  # noqa: E402
from ranking import Ranking  # noqa: E402
from solidez import arbol_mas_solido, cadena_mas_solida  # noqa: E402
from sugerencias import sugerir_amigos  # noqa: E402
from trie import Trie, normalizar  # noqa: E402
from troncal import red_troncal  # noqa: E402

SEMILLA = 2026
TAMANOS = (750, 1500, 2250)          # más el n completo del conjunto
COLUMNAS = ["seccion", "operacion", "variante", "repeticiones", "mediana_ms", "p95_ms",
            "n", "m", "razon_lineal_ns", "razon_log_ns", "memoria_mb", "valor"]


# ---------------------------------------------------------------- medición
def percentil95(xs: list[float]) -> float:
    """Percentil 95 por rango más cercano: el elemento ⌈0.95·N⌉ (base 1) de xs ordenada. O(N log N)."""
    if not xs:
        raise ValueError("lista vacía")
    s = sorted(xs)
    return s[math.ceil(0.95 * len(s)) - 1]


def medir(fn: Callable[..., Any], entradas: list[tuple], repetir: int = 1) -> list[float]:
    """Tiempos en ms de fn(*e) para cada entrada e, cada una repetida `repetir` veces.

    Calentamiento: una ejecución de las primeras entradas (hasta 5) antes de
    medir, para que cachés del intérprete y del procesador no cuenten en la
    primera medición. gc apagado durante la medición.
    """
    for e in entradas[:5]:
        fn(*e)
    tiempos: list[float] = []
    gc.disable()
    try:
        for e in entradas:
            for _ in range(repetir):
                t0 = time.perf_counter()
                fn(*e)
                tiempos.append((time.perf_counter() - t0) * 1000)
    finally:
        gc.enable()
    return tiempos


def memoria_mb(construir: Callable[[], Any]) -> tuple[float, Any]:
    """Memoria (MB) que retiene el objeto que devuelve construir(), medida con tracemalloc."""
    gc.collect()
    tracemalloc.start()
    antes = tracemalloc.get_traced_memory()[0]
    obj = construir()
    despues = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    return (despues - antes) / 2**20, obj


class Tabla:
    """Acumula filas para el CSV y bloques de texto para el Markdown."""

    def __init__(self) -> None:
        self.filas: list[dict[str, Any]] = []
        self.md: list[str] = []

    def fila(self, seccion: str, operacion: str, variante: str = "", tiempos: list[float] | None = None,
             **extra: Any) -> dict[str, Any]:
        f: dict[str, Any] = {c: "" for c in COLUMNAS}
        f.update(seccion=seccion, operacion=operacion, variante=variante)
        if tiempos:
            f.update(repeticiones=len(tiempos), mediana_ms=statistics.median(tiempos),
                     p95_ms=percentil95(tiempos))
        f.update(extra)
        self.filas.append(f)
        return f


def fmt(x: Any, dec: int = 4) -> str:
    if isinstance(x, float):
        return f"{x:,.{dec}f}"
    if isinstance(x, int):
        return f"{x:,}"
    return str(x)


def tabla_md(encabezado: list[str], filas: Iterable[list[Any]]) -> str:
    lineas = ["| " + " | ".join(encabezado) + " |", "|" + "---|" * len(encabezado)]
    lineas += ["| " + " | ".join(fmt(x) for x in f) + " |" for f in filas]
    return "\n".join(lineas)


# ---------------------------------------------------------------- casos fijos
def extremos_cadena_larga(g: Grafo, inicio: int) -> tuple[int, int, int]:
    """Doble barrido BFS: x = más lejano de inicio, y = más lejano de x. Devuelve (x, y, d(x, y)).

    O(n + m). d(x, y) es una cota inferior del diámetro de la componente (en
    árboles es exacto); aquí sirve para ubicar los extremos de la cadena larga.
    Empates: menor id.
    """
    d = distancias_desde(g, inicio)
    x = max(d, key=lambda v: (d[v], -v))
    d2 = distancias_desde(g, x)
    y = max(d2, key=lambda v: (d2[v], -v))
    return x, y, d2[y]


def casos_fijos(g: Grafo) -> dict[str, Any]:
    """Usuarios y pares que estresan cada operación, elegidos de los datos (no escritos a mano)."""
    comps = g.componentes()
    hub = g.ranking.top(1)[0][0]
    aislados = [c[0] for c in comps if len(c) == 1]
    x, y, d = extremos_cadena_larga(g, hub)
    return {
        "hub": hub,
        "aislado": aislados[0] if aislados else None,
        "extremos": (x, y),
        "diametro_aprox": d,
        "entre_componentes": (comps[0][0], comps[1][0]) if len(comps) > 1 else None,
        "componentes": comps,
    }


# ---------------------------------------------------------------- 1. operaciones
def seccion_operaciones(carpeta: str, g: Grafo, fijos: dict[str, Any], t: Tabla) -> None:
    ids = sorted(g.adj)
    hub, aislado = fijos["hub"], fijos["aislado"]
    x, y = fijos["extremos"]
    entre = fijos["entre_componentes"]
    filas_md: list[list[Any]] = []

    def registrar(op: str, caso: str, tiempos: list[float]) -> None:
        t.fila("operaciones", op, caso, tiempos)
        filas_md.append([op, caso, len(tiempos), statistics.median(tiempos), percentil95(tiempos)])

    def pares(k: int) -> list[tuple[int, int]]:
        rng = random.Random(SEMILLA)
        return [(rng.choice(ids), rng.choice(ids)) for _ in range(k)]

    def usuarios(k: int) -> list[int]:
        rng = random.Random(SEMILLA)
        return [rng.choice(ids) for _ in range(k)]

    registrar("carga", "Grafo.desde_carpeta (lectura + adj + Trie + AVL)",
              medir(Grafo.desde_carpeta, [(carpeta,)], repetir=10))

    registrar("separacion", "300 pares aleatorios", medir(lambda a, b: grados_separacion(g, a, b),
                                                         pares(300)))
    registrar("separacion", f"extremos de la cadena larga {x}–{y}",
              medir(lambda a, b: grados_separacion(g, a, b), [(x, y)], repetir=30))
    if entre:
        registrar("separacion", f"componentes distintas {entre[0]}–{entre[1]} (sin camino)",
                  medir(lambda a, b: grados_separacion(g, a, b), [entre], repetir=30))

    for k in (1, 2, 3):
        registrar("ksaltos", f"300 usuarios aleatorios, k = {k}",
                  medir(lambda u, kk: usuarios_a_k_saltos(g, u, kk), [(u, k) for u in usuarios(300)]))
    registrar("ksaltos", f"hub {hub}, k = 2", medir(lambda: usuarios_a_k_saltos(g, hub, 2), [()], repetir=30))
    registrar("ksaltos", f"extremo {x}, k = n (toda la componente)",
              medir(lambda: usuarios_a_k_saltos(g, x, g.n), [()], repetir=30))
    if aislado is not None:
        registrar("ksaltos", f"aislado {aislado}, k = 3",
                  medir(lambda: usuarios_a_k_saltos(g, aislado, 3), [()], repetir=30))

    registrar("solida", "100 pares aleatorios", medir(lambda a, b: cadena_mas_solida(g, a, b), pares(100)))
    registrar("solida", f"extremos de la cadena larga {x}–{y}",
              medir(lambda: cadena_mas_solida(g, x, y), [()], repetir=20))
    if entre:
        registrar("solida", f"componentes distintas {entre[0]}–{entre[1]} (sin camino)",
                  medir(lambda: cadena_mas_solida(g, *entre), [()], repetir=20))

    registrar("troncal", "bosque completo", medir(lambda: red_troncal(g), [()], repetir=20))

    registrar("sugerir", "300 usuarios aleatorios", medir(lambda u: sugerir_amigos(g, u),
                                                          [(u,) for u in usuarios(300)]))
    registrar("sugerir", f"hub {hub} ({g.grado(hub)} amigos)",
              medir(lambda: sugerir_amigos(g, hub), [()], repetir=30))
    if aislado is not None:
        registrar("sugerir", f"aislado {aislado}", medir(lambda: sugerir_amigos(g, aislado), [()], repetir=30))

    prefijos3 = sorted({p for p in (normalizar(us.nombre)[:3] for us in g.usuarios.values()) if len(p) == 3})
    registrar("buscar", f"los {len(prefijos3)} prefijos de 3 letras presentes",
              medir(g.trie.buscar, [(p,) for p in prefijos3]))
    registrar("buscar", "«mar»", medir(g.trie.buscar, [("mar",)], repetir=100))
    registrar("buscar", "«ÓSC» (mayúsculas y acento)", medir(g.trie.buscar, [("ÓSC",)], repetir=100))
    registrar("buscar", "«zzq» (sin resultados)", medir(g.trie.buscar, [("zzq",)], repetir=100))

    for k in (10, 100, g.n):
        registrar("ranking", f"top k = {k}", medir(g.ranking.top, [(k,)], repetir=100))

    # agregar y eliminar: pares que no son amigos; se elimina justo después, así el grafo queda igual
    rng = random.Random(SEMILLA)
    nuevos: list[tuple[int, int, int]] = []
    while len(nuevos) < 300:
        a, b = rng.choice(ids), rng.choice(ids)
        if a != b and not g.son_amigos(a, b) and (a, b) not in {(p, q) for p, q, _ in nuevos}:
            nuevos.append((a, b, rng.randint(0, 100)))
    ranking_antes = g.ranking.top(g.n)
    t_ag, t_el = [], []
    for a, b, w in nuevos[:5]:                         # calentamiento
        g.agregar_amistad(a, b, w)
        g.eliminar_amistad(a, b)
    gc.disable()
    for a, b, w in nuevos:
        t0 = time.perf_counter()
        g.agregar_amistad(a, b, w)
        t1 = time.perf_counter()
        g.eliminar_amistad(a, b)
        t2 = time.perf_counter()
        t_ag.append((t1 - t0) * 1000)
        t_el.append((t2 - t1) * 1000)
    gc.enable()
    assert g.ranking.top(g.n) == ranking_antes, "agregar y eliminar no dejaron el ranking igual"
    registrar("agregar_amistad", "300 pares aleatorios (incluye actualizar ranking)", t_ag)
    registrar("eliminar_amistad", "los mismos 300 pares", t_el)

    t.md.append("## 1. Operaciones\n\n"
                f"Casos fijos tomados de los datos: hub = {hub} (mayor grado, {g.grado(hub)} amigos), "
                f"aislado = {aislado}, extremos de la cadena larga = {x} y {y} "
                f"({fijos['diametro_aprox']} saltos, doble barrido BFS), "
                f"par entre componentes = {entre}. Consultas aleatorias con random.Random({SEMILLA}).\n\n"
                + tabla_md(["operación", "caso", "repeticiones", "mediana (ms)", "p95 (ms)"], filas_md))


# ---------------------------------------------------------------- 2. alternativas
class RankingReordenar:
    """Alternativa al AVL: guarda solo los grados y ordena en cada consulta.

    cambiar_grado O(1) esperado; top(k) O(n log n): ordena a todos por (−grado, id).
    """

    def __init__(self, grados: dict[int, int]) -> None:
        self.grados = dict(grados)

    def cambiar_grado(self, u: int, viejo: int, nuevo: int) -> None:
        self.grados[u] = nuevo

    def top(self, k: int) -> list[tuple[int, int]]:
        return sorted(self.grados.items(), key=lambda p: (-p[1], p[0]))[:k]


class BusquedaBisect:
    """Alternativa al Trie: arreglo ordenado de (nombre normalizado, id) y búsqueda binaria.

    Consulta O(p log n + r log r): bisect_left ubica el primer nombre ≥ prefijo
    (cada comparación cuesta hasta p caracteres), se avanza mientras el nombre
    empiece con el prefijo y los r ids se ordenan (el arreglo está ordenado por
    nombre, no por id). Memoria O(n) entradas.
    """

    def __init__(self, nombres: dict[int, str]) -> None:
        self.lista = sorted((normalizar(nom), u) for u, nom in nombres.items())

    def buscar(self, prefijo: str) -> list[int]:
        clave = normalizar(prefijo)
        i = bisect.bisect_left(self.lista, (clave,))   # (clave,) < (clave, id) para todo id
        res = []
        while i < len(self.lista) and self.lista[i][0].startswith(clave):
            res.append(self.lista[i][1])
            i += 1
        return sorted(res)


class BusquedaLineal:
    """Alternativa prohibida por el enunciado, solo para medir: recorrer a todos, O(n·p) por consulta.

    Los nombres ya normalizados se calculan una vez (ventaja para esta alternativa).
    """

    def __init__(self, nombres: dict[int, str]) -> None:
        self.nombres = [(u, normalizar(nombres[u])) for u in sorted(nombres)]

    def buscar(self, prefijo: str) -> list[int]:
        clave = normalizar(prefijo)
        return [u for u, nom in self.nombres if nom.startswith(clave)]


def matriz_adyacencia(g: Grafo) -> tuple[list[int], dict[int, int], list[list[int | None]]]:
    """Matriz n×n: mat[i][j] = interacciones o None (no amigos; 0 interacciones sí es amistad).

    Los ids se mapean a posiciones 0..n−1 porque no tienen que ser consecutivos.
    Memoria Θ(n²) referencias, sin importar cuántas amistades haya.
    """
    ids = sorted(g.adj)
    pos = {u: i for i, u in enumerate(ids)}
    mat: list[list[int | None]] = [[None] * len(ids) for _ in ids]
    for u, vec in g.adj.items():
        fila = mat[pos[u]]
        for v, w in vec.items():
            fila[pos[v]] = w
    return ids, pos, mat


def bfs_matriz(ids: list[int], pos: dict[int, int], mat: list[list[int | None]], s: int) -> dict[int, int]:
    """BFS sobre la matriz: para cada vértice sacado se revisa su fila completa, Θ(n²) en total."""
    n = len(ids)
    dist = [-1] * n
    i0 = pos[s]
    dist[i0] = 0
    cola = deque([i0])
    while cola:
        i = cola.popleft()
        fila = mat[i]
        for j in range(n):
            if fila[j] is not None and dist[j] < 0:
                dist[j] = dist[i] + 1
                cola.append(j)
    return {ids[j]: d for j, d in enumerate(dist) if d >= 0}


def adj_desde_amistades(usuarios: Iterable[int], amistades: list[tuple[int, int, int]]) -> dict[int, dict[int, int]]:
    """La misma construcción que Grafo.__init__, aislada para medir su memoria. O(n + m)."""
    adj: dict[int, dict[int, int]] = {u: {} for u in usuarios}
    for a, b, w in amistades:
        adj[a][b] = w
        adj[b][a] = w
    return adj


def seccion_alternativas(g: Grafo, t: Tabla) -> None:
    ids = sorted(g.adj)
    bloques: list[str] = ["## 2. Alternativas medidas"]

    # --- ranking: AVL vs Skip List vs reordenar
    grados = {u: len(v) for u, v in g.adj.items()}
    estructuras = {
        "AVL": Ranking(grados, "avl"),
        "Skip List": Ranking(grados, "skiplist"),
        "reordenar": RankingReordenar(grados),
    }
    construccion = {nombre: medir(f, [()], repetir=5) for nombre, f in (
        ("AVL", lambda: Ranking(grados, "avl")),
        ("Skip List", lambda: Ranking(grados, "skiplist")),
        ("reordenar", lambda: RankingReordenar(grados)))}
    rng = random.Random(SEMILLA)
    actual = dict(grados)
    cambios: list[tuple[int, int, int]] = []
    for _ in range(5000):                              # cambios de grado de ±1 como los de agregar/eliminar
        u = rng.choice(ids)
        nuevo = actual[u] + (1 if actual[u] == 0 or rng.random() < 0.5 else -1)
        cambios.append((u, actual[u], nuevo))
        actual[u] = nuevo
    filas_r: list[list[Any]] = []
    for nombre, e in estructuras.items():
        t_upd: list[float] = []      # cada cambio se aplica una sola vez: no se repite ni se calienta
        gc.disable()
        for c in cambios:
            t0 = time.perf_counter()
            e.cambiar_grado(*c)
            t_upd.append((time.perf_counter() - t0) * 1000)
        gc.enable()
        t.fila("alternativas", "ranking: construir", nombre, construccion[nombre])
        t.fila("alternativas", "ranking: cambiar grado", nombre, t_upd)
        filas_r.append([nombre, "construir con los n usuarios", statistics.median(construccion[nombre]),
                        percentil95(construccion[nombre])])
        filas_r.append([nombre, "cambiar grado (5000 cambios)", statistics.median(t_upd), percentil95(t_upd)])
        for k in (10, 100):
            tk = medir(e.top, [(k,)], repetir=50)
            t.fila("alternativas", f"ranking: top {k}", nombre, tk)
            filas_r.append([nombre, f"top {k}", statistics.median(tk), percentil95(tk)])
    esperado = sorted(actual.items(), key=lambda p: (-p[1], p[0]))[:100]
    for nombre, e in estructuras.items():
        assert e.top(100) == esperado, f"ranking {nombre} distinto"
    bloques.append("### Ranking: AVL vs Skip List vs reordenar\n\n"
                   "Las tres estructuras reciben los mismos 5000 cambios de grado de ±1 y dan el mismo "
                   "top 100 (verificado).\n\n"
                   + tabla_md(["estructura", "operación", "mediana (ms)", "p95 (ms)"], filas_r))

    # --- búsqueda por prefijo: Trie vs bisect vs lineal
    nombres = {u: us.nombre for u, us in g.usuarios.items()}
    norm = sorted({normalizar(n) for n in nombres.values()})
    mem_trie, _ = memoria_mb(lambda: _construir_trie(nombres))
    mem_bis, bis = memoria_mb(lambda: BusquedaBisect(nombres))
    lin = BusquedaLineal(nombres)
    filas_b: list[list[Any]] = []
    for largo in (1, 3, 8):
        consultas = sorted({n[:largo] for n in norm if len(n) >= largo})
        rng = random.Random(SEMILLA)
        if len(consultas) > 300:
            consultas = sorted(rng.sample(consultas, 300))
        for p in consultas:
            esperado_p = g.trie.buscar(p)
            assert bis.buscar(p) == esperado_p == lin.buscar(p), f"búsqueda distinta con {p!r}"
        r_medio = statistics.mean(len(g.trie.buscar(p)) for p in consultas)
        for nombre, f in (("Trie", g.trie.buscar), ("bisect", bis.buscar), ("lineal", lin.buscar)):
            tb = medir(f, [(p,) for p in consultas], repetir=3)
            t.fila("alternativas", f"buscar: prefijo de {largo}", nombre, tb, valor=round(r_medio, 1))
            filas_b.append([nombre, largo, len(consultas), round(r_medio, 1),
                            statistics.median(tb), percentil95(tb)])
    t.fila("alternativas", "buscar: memoria", "Trie", memoria_mb=mem_trie)
    t.fila("alternativas", "buscar: memoria", "bisect", memoria_mb=mem_bis)
    bloques.append("### Búsqueda por prefijo: Trie vs bisect vs lineal\n\n"
                   "Las tres devuelven los mismos ids para cada consulta (verificado). r = resultados "
                   "promedio por consulta.\n\n"
                   + tabla_md(["estructura", "largo del prefijo", "consultas", "r promedio",
                               "mediana (ms)", "p95 (ms)"], filas_b)
                   + f"\n\nMemoria (tracemalloc): Trie {mem_trie:.2f} MB ({_construir_trie(nombres).nodos:,} nodos) "
                     f"contra arreglo para bisect {mem_bis:.2f} MB.")

    # --- adyacencia: dict vs matriz n×n
    amistades = g.amistades()
    mem_dict, _ = memoria_mb(lambda: adj_desde_amistades(ids, amistades))
    mem_mat, _ = memoria_mb(lambda: matriz_adyacencia(g))
    mids, mpos, mat = matriz_adyacencia(g)
    rng = random.Random(SEMILLA)
    fuentes = [rng.choice(ids) for _ in range(5)]
    for s in fuentes:
        assert bfs_matriz(mids, mpos, mat, s) == distancias_desde(g, s), "BFS en matriz distinto"
    t_bd = medir(lambda s: distancias_desde(g, s), [(s,) for s in fuentes], repetir=4)
    t_bm = medir(lambda s: bfs_matriz(mids, mpos, mat, s), [(s,) for s in fuentes])
    t_vd = medir(lambda a, b: b in g.adj[a], [(a, b) for a, b, _ in amistades[:2000]])
    t_vm = medir(lambda a, b: mat[mpos[a]][mpos[b]] is not None, [(a, b) for a, b, _ in amistades[:2000]])
    del mat
    ocupacion = 2 * g.m / (g.n * g.n) * 100
    for nombre, mem, tb, tv in (("dict de dicts", mem_dict, t_bd, t_vd), ("matriz n×n", mem_mat, t_bm, t_vm)):
        t.fila("alternativas", "adyacencia: BFS completo", nombre, tb, memoria_mb=mem)
        t.fila("alternativas", "adyacencia: ¿son amigos?", nombre, tv)
    bloques.append("### Adyacencia: dict de dicts vs matriz n×n\n\n"
                   f"n = {g.n:,}, m = {g.m:,}: la matriz tiene {g.n * g.n:,} celdas y solo el "
                   f"{ocupacion:.2f} % son amistades. BFS completo desde {len(fuentes)} fuentes aleatorias "
                   "(mismas distancias en ambas, verificado); «¿son amigos?» sobre 2000 amistades.\n\n"
                   + tabla_md(["representación", "memoria (MB)", "BFS mediana (ms)", "BFS p95 (ms)",
                               "¿son amigos? mediana (ms)"],
                              [["dict de dicts", mem_dict, statistics.median(t_bd), percentil95(t_bd),
                                statistics.median(t_vd)],
                               ["matriz n×n", mem_mat, statistics.median(t_bm), percentil95(t_bm),
                                statistics.median(t_vm)]])
                   + f"\n\nBFS en matriz / BFS en dict = {statistics.median(t_bm) / statistics.median(t_bd):,.1f}×; "
                     f"memoria matriz / dict = {mem_mat / mem_dict:,.1f}×.")
    t.md.append("\n\n".join(bloques))


def _construir_trie(nombres: dict[int, str]) -> Trie:
    trie = Trie()
    for u in sorted(nombres):
        trie.insertar(nombres[u], u)
    return trie


# ---------------------------------------------------------------- 3. escalamiento
def orden_bfs(g: Grafo, s: int) -> list[int]:
    """Usuarios en el orden en que BFS los descubre desde s (vecinos en orden de id), y luego el resto por id.

    Cualquier prefijo del orden BFS induce un subgrafo conexo: el padre de cada
    usuario aparece antes que él. Así cada subgrafo de prueba es una sola
    componente y BFS o Dijkstra desde s la recorren completa.
    """
    visto = {s}
    orden, cola = [s], deque([s])
    while cola:
        u = cola.popleft()
        for v in sorted(g.adj[u]):
            if v not in visto:
                visto.add(v)
                orden.append(v)
                cola.append(v)
    orden += [u for u in sorted(g.adj) if u not in visto]
    return orden


def subgrafo_inducido(g: Grafo, usuarios: list[int]) -> Grafo:
    """Grafo con esos usuarios y las amistades entre ellos. K se copia de g, para no cambiar los costos."""
    dentro = set(usuarios)
    datos = DatosCrudos(usuarios={u: g.usuarios[u] for u in sorted(dentro)},
                        amistades=[(a, b, w) for a, b, w in g.amistades() if a in dentro and b in dentro])
    h = Grafo(datos)
    h.K = g.K
    return h


def seccion_escalamiento(g: Grafo, fijos: dict[str, Any], t: Tabla, rondas: int = 30) -> None:
    """BFS, Dijkstra y Prim en subgrafos de tamaño creciente; razones t/(n+m) y t/((n+m)·log₂ n).

    Las mediciones se intercalan por rondas (en cada ronda, una ejecución de
    cada algoritmo en cada tamaño): así una racha lenta de la máquina afecta a
    todos los tamaños por igual en lugar de inflar solo uno.
    """
    hub = fijos["hub"]
    orden = orden_bfs(g, hub)
    casos: list[tuple[str, int, Callable[[], Any], int, int]] = []
    for N in [x for x in TAMANOS if x < g.n] + [g.n]:
        h = subgrafo_inducido(g, orden[:N])
        alcanzados = distancias_desde(h, hub)
        n_c = len(alcanzados)                                        # la componente de hub
        m_c = sum(len(h.adj[u]) for u in alcanzados) // 2
        casos += [
            ("BFS", N, (lambda h=h: distancias_desde(h, hub)), n_c, m_c),
            ("Dijkstra", N, (lambda h=h: arbol_mas_solido(h, hub)), n_c, m_c),
            ("Prim", N, (lambda h=h: red_troncal(h)), h.n, h.m),
        ]
    for _, _, f, _, _ in casos:                                      # calentamiento
        f()
    tiempos: list[list[float]] = [[] for _ in casos]
    gc.disable()
    try:
        for _ in range(rondas):
            for i, (_, _, f, _, _) in enumerate(casos):
                t0 = time.perf_counter()
                f()
                tiempos[i].append((time.perf_counter() - t0) * 1000)
    finally:
        gc.enable()
    filas: list[list[Any]] = []
    razones: dict[str, dict[str, list[float]]] = {}
    for (nombre, N, _, n, m), ts in zip(casos, tiempos):
        med_ns = statistics.median(ts) * 1e6
        lineal = med_ns / (n + m)
        con_log = med_ns / ((n + m) * math.log2(n))
        r = razones.setdefault(nombre, {"lineal": [], "log": []})
        r["lineal"].append(lineal)
        r["log"].append(con_log)
        t.fila("escalamiento", nombre, f"subgrafo de {N}", ts, n=n, m=m, razon_lineal_ns=lineal,
               razon_log_ns=con_log)
        filas.append([nombre, N, n, m, statistics.median(ts), percentil95(ts), lineal, con_log])
    resumen = []
    for nombre, r in razones.items():
        var_lin = max(r["lineal"]) / min(r["lineal"])
        var_log = max(r["log"]) / min(r["log"])
        t.fila("escalamiento", nombre, "max/min de t/(n+m)", valor=round(var_lin, 3))
        t.fila("escalamiento", nombre, "max/min de t/((n+m)·log2 n)", valor=round(var_log, 3))
        resumen.append([nombre, "t/(n+m)" if nombre == "BFS" else "t/((n+m)·log₂ n)",
                        var_lin if nombre == "BFS" else var_log, var_log if nombre == "BFS" else var_lin])
    tamanos = sorted({N for _, N, _, _, _ in casos})
    log_var = math.log2(tamanos[-1]) / math.log2(tamanos[0])
    t.md.append("## 3. Escalamiento en subgrafos inducidos\n\n"
                f"Subgrafos: los primeros N usuarios en orden BFS desde el hub {hub} (cada prefijo es "
                "conexo); el último es el conjunto completo. BFS y Dijkstra (árbol completo, sin parada "
                "temprana) recorren la componente del hub, con su n y su m; Prim recorre todo el subgrafo. "
                f"K igual al del conjunto completo. {rondas} rondas intercaladas. Razones en nanosegundos: "
                "si el análisis es correcto, la razón que le corresponde a cada algoritmo es casi constante.\n\n"
                + tabla_md(["algoritmo", "N", "n", "m", "mediana (ms)", "p95 (ms)", "t/(n+m) (ns)",
                            "t/((n+m)·log₂ n) (ns)"], filas)
                + "\n\n"
                + tabla_md(["algoritmo", "razón del análisis", "máx/mín de esa razón", "máx/mín de la otra"],
                           resumen)
                + f"\n\nEntre N = {tamanos[0]:,} y N = {tamanos[-1]:,}, n+m crece "
                  f"{(filas[-1][2] + filas[-1][3]) / (filas[0][2] + filas[0][3]):.1f}× pero log₂ n solo "
                  f"{log_var:.2f}×: en este rango el factor log n es difícil de distinguir del ruido.")


# ---------------------------------------------------------------- 4. experimento de K
def experimento_k(g: Grafo, fijos: dict[str, Any], t: Tabla, pares_n: int = 400,
                  peso: int = 2000) -> dict[str, Any]:
    """¿Una amistad nueva cambia cadenas que no la usan? K = mediana fija contra K = máximo.

    Se eligen `pares_n` pares aleatorios de la componente mayor (random.Random(2026)).
    Para cada modelo: cadenas antes; se agrega la amistad (extremos de la cadena
    larga, `peso` interacciones); cadenas después. Se cuentan las cadenas que
    no usan la amistad nueva y aun así cambiaron.
      - K = mediana, fijo al cargar (lo que implementa el proyecto): el costo de
        cada amistad vieja no cambia, así que una cadena que no usa la nueva ya
        era la mejor antes; se espera 0.
      - K = máximo de interacciones, recalculado tras agregar: todos los costos
        cambian aunque la cadena no use la amistad nueva.
    Al final se elimina la amistad y se restaura K: g queda como estaba.
    """
    a, b = fijos["extremos"]
    mayor = fijos["componentes"][0]
    rng = random.Random(SEMILLA)
    pares = []
    while len(pares) < pares_n:
        p, q = rng.choice(mayor), rng.choice(mayor)
        if p != q:
            pares.append((p, q))
    K_original = g.K
    max_antes = max(w for vec in g.adj.values() for w in vec.values())
    modelos = (("K = mediana (fija al cargar)", lambda: K_original, lambda: K_original),
               ("K = máximo de interacciones (recalculado)", lambda: max_antes, lambda: max(max_antes, peso)))
    resultado: dict[str, Any] = {"amistad": (a, b, peso), "pares": pares_n}
    filas: list[list[Any]] = []
    try:
        for nombre, k_antes, k_despues in modelos:
            g.K = k_antes()
            antes = [cadena_mas_solida(g, p, q) for p, q in pares]
            g.agregar_amistad(a, b, peso)
            g.K = k_despues()
            despues = [cadena_mas_solida(g, p, q) for p, q in pares]
            g.eliminar_amistad(a, b)
            usa = cambian = 0
            for c0, c1 in zip(antes, despues):
                cad = c1[1]
                usa_nueva = any({x, y} == {a, b} for x, y in zip(cad, cad[1:]))
                if usa_nueva:
                    usa += 1
                elif cad != c0[1]:
                    cambian += 1
            filas.append([nombre, fmt(k_antes()), fmt(k_despues()), usa, pares_n - usa, cambian])
            t.fila("experimento_K", nombre, "usan la amistad nueva", valor=usa)
            t.fila("experimento_K", nombre, "no la usan y cambiaron", valor=cambian)
            resultado[nombre] = (usa, cambian)
    finally:
        g.K = K_original
        if g.son_amigos(a, b):
            g.eliminar_amistad(a, b)
    t.md.append("## 4. Experimento: ¿por qué K = mediana fija y no normalizar por el máximo?\n\n"
                f"Se agrega la amistad {a}–{b} con {peso:,} interacciones (une los extremos de la cadena "
                f"larga; el máximo previo era {max_antes:,}) y se recalculan las cadenas más sólidas de "
                f"{pares_n} pares aleatorios de la componente mayor. Una cadena que no usa la amistad "
                "nueva no debería cambiar: nada de ella cambió.\n\n"
                + tabla_md(["modelo", "K antes", "K después", "usan la nueva", "no la usan",
                            "no la usan y cambiaron"], filas))
    return resultado


# ---------------------------------------------------------------- principal
def cpu() -> str:
    """Nombre de la CPU: platform.processor() (Windows) o /proc/cpuinfo (Linux)."""
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f:
            for linea in f:
                if linea.startswith("model name"):
                    return linea.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine() or "desconocida"


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Uso: python bench.py <carpeta con usuarios.csv y amistades.csv>")
        return 1
    carpeta = argv[1]
    try:
        g = Grafo.desde_carpeta(carpeta)
    except ErrorCarga as e:
        print(f"Error: {e}")
        return 1
    inicio = time.perf_counter()
    t = Tabla()
    fijos = casos_fijos(g)
    pasos = (("operaciones", lambda: seccion_operaciones(carpeta, g, fijos, t)),
             ("alternativas", lambda: seccion_alternativas(g, t)),
             ("escalamiento", lambda: seccion_escalamiento(g, fijos, t)),
             ("experimento de K", lambda: experimento_k(g, fijos, t)))
    for nombre, paso in pasos:
        t0 = time.perf_counter()
        print(f"Midiendo {nombre}...", flush=True)
        paso()
        print(f"  listo en {time.perf_counter() - t0:.1f} s", flush=True)
    total = time.perf_counter() - inicio

    salida = os.path.join(RAIZ, "resultados")
    os.makedirs(salida, exist_ok=True)
    entorno = (f"Python {platform.python_version()} ({platform.python_implementation()}), "
               f"CPU: {cpu()}, sistema: {platform.system()} {platform.release()}")
    with open(os.path.join(salida, "tiempos.csv"), "w", encoding="utf-8", newline="") as f:
        esc = csv.DictWriter(f, fieldnames=COLUMNAS)
        esc.writeheader()
        for fila in t.filas:
            esc.writerow({k: (round(v, 6) if isinstance(v, float) else v) for k, v in fila.items()})
    encabezado = ("# Tiempos de SocialTAM\n\n"
                  f"Generado por `python bench.py {os.path.basename(os.path.normpath(carpeta))}` "
                  f"(no editar a mano). {entorno}.\n"
                  f"Conjunto: {g.n:,} usuarios, {g.m:,} amistades, K = {fmt(g.K)}. "
                  f"Semilla {SEMILLA}. Tiempo total de la medición: {total:.1f} s.\n\n"
                  "Método: `time.perf_counter`, calentamiento antes de medir, recolector de basura "
                  "apagado durante cada medición. Mediana y p95 (rango más cercano) en milisegundos.")
    with open(os.path.join(salida, "tiempos.md"), "w", encoding="utf-8") as f:
        f.write("\n\n".join([encabezado] + t.md) + "\n")
    print(f"Guardado: resultados/tiempos.md y resultados/tiempos.csv ({total:.1f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
