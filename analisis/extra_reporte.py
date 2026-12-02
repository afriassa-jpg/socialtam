"""Resultados del extra para el reporte: python analisis/extra_reporte.py <carpeta>

Guarda resultados/extra_<nombre de la carpeta>.md (en la raíz del repositorio):
    python analisis/extra_reporte.py datos/grande   →   resultados/extra_grande.md
Secciones:
  1. comunidades: por semilla (2026, 2027, 2028) grupos, periferia, Q, iteraciones
     y tiempo; ARI entre semillas; tamaños y carrera dominante con 2026.
  2. criticas: puentes, cuántos con 0 interacciones, cuántos unen comunidades,
     los 10 que más separan y los puntos de articulación.
  3. Bloom Filter: tasa de falsos positivos medida contra (1 − e^(−kn/m))^k en
     varios niveles de llenado, y memoria: bytes por descarte de un set de tuplas
     medidos con tracemalloc, contra m/8 bytes del filtro.
  4. Cadenas mínimas: ejemplos de conteo y tiempo contra BFS simple.
Todo número sale de ejecutar código; nada se escribe a mano.
"""
from __future__ import annotations

import math
import os
import platform
import random
import statistics
import sys
import time
import tracemalloc

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

import comunidades as C                                  # noqa: E402
from bloom import DESCARTES_POR_USUARIO, TASA_OBJETIVO, BloomFilter  # noqa: E402
from busqueda import contar_cadenas_minimas, grados_separacion  # noqa: E402
from criticas import puentes_entre_comunidades, tarjan   # noqa: E402
from grafo import Grafo                                  # noqa: E402
from sugerencias import sugerir_amigos                   # noqa: E402

SEMILLA = 2026


def ms(f, repeticiones: int = 5) -> float:
    """Mediana en ms de varias ejecuciones de f() (tras una de calentamiento)."""
    f()
    ts = []
    for _ in range(repeticiones):
        t0 = time.perf_counter()
        f()
        ts.append((time.perf_counter() - t0) * 1000)
    return statistics.median(ts)


def seccion_comunidades(g: Grafo) -> list[str]:
    ps, pares = C.estabilidad(g)
    l = ["## 1. Comunidades (propagación de etiquetas)", "",
         f"Pesos w + 1, máximo {C.MAX_ITERACIONES} iteraciones; grupos de menos de {C.MIN_TAMANO} → periferia.", "",
         "| semilla | grupos ≥ 5 | tamaños de los grupos ≥ 100 | periferia | Q | iteraciones | convergió | ms |",
         "|---|---|---|---|---|---|---|---|"]
    for s, p in zip(C.SEMILLAS_ESTABILIDAD, ps):
        pr, pe = C.principales_y_periferia(p)
        t = ms(lambda: C.propagar_etiquetas(g, s), 3)
        q = "—" if p.modularidad is None else f"{p.modularidad:.4f}"
        l.append(f"| {s} | {len(pr)} | {[len(c) for c in pr if len(c) >= 100]} | {len(pe)} | {q} | "
                 f"{p.iteraciones} | {'sí' if p.convergio else 'no'} | {t:.0f} |")
    l += ["", "Estabilidad, índice de Rand ajustado (1 = misma partición):", ""]
    l += [f"- {a}–{b}: {ari:.6f}" for a, b, ari in pares]
    pr, _ = C.principales_y_periferia(ps[0])
    l += ["", f"Grupos con la semilla {C.SEMILLAS_ESTABILIDAD[0]}:", "",
          "| tamaño | menor id | carrera dominante | proporción |", "|---|---|---|---|"]
    for c in pr:
        carrera, k = C.carrera_dominante(g, c)
        l.append(f"| {len(c)} | {c[0]} | {carrera} | {k}/{len(c)} = {k / len(c):.0%} |")
    return l


def seccion_criticas(g: Grafo) -> list[str]:
    ps, arts = tarjan(g)
    unen = puentes_entre_comunidades(ps, C.propagar_etiquetas(g, SEMILLA).etiqueta)
    t = ms(lambda: tarjan(g))
    l = ["## 2. Críticas (Tarjan iterativo)", "",
         f"- Puentes: {len(ps)}; con 0 interacciones: {sum(1 for p in ps if p[2] == 0)}; "
         f"unen comunidades distintas: {len(unen)}; separan a 1 solo usuario: {sum(1 for p in ps if p[3] == 1)}",
         f"- Puntos de articulación: {len(arts)}; tiempo de una pasada (puentes y articulaciones): {t:.1f} ms",
         "", "Los 10 puentes que más usuarios separan (a, b, interacciones, separados; ★ une comunidades):", ""]
    l += [f"- {'★ ' if (a, b) in unen else ''}({a}, {b}, {w}, {s})" for a, b, w, s in ps[:10]]
    l += ["", f"Articulaciones con más piezas (id, piezas): {arts[:10]}"]
    return l


def seccion_bloom(g: Grafo) -> list[str]:
    n = max(1, DESCARTES_POR_USUARIO * g.n)
    f = BloomFilter(n, TASA_OBJETIVO)
    rnd = random.Random(SEMILLA)
    insertados: set[tuple[int, int]] = set()
    while len(insertados) < int(1.5 * n):
        insertados.add((rnd.randrange(10**6), rnd.randrange(10**6)))
    orden = sorted(insertados)
    rnd.shuffle(orden)
    ajenos = [(rnd.randrange(10**6, 2 * 10**6), rnd.randrange(10**6)) for _ in range(100_000)]
    l = ["## 3. Bloom Filter de descartes", "",
         f"n = {DESCARTES_POR_USUARIO} × {g.n:,} usuarios = {n:,} descartes, p = {TASA_OBJETIVO:.0%}: "
         f"m = {f.m:,} bits ({f.bytes() / 1024:.0f} KB), k = {f.k}.",
         f"Tasa medida con {len(ajenos):,} pares nunca insertados:", "",
         "| insertados | llenado | teórica (1 − e^(−kn/m))^k | medida | falsos negativos |", "|---|---|---|---|---|"]
    for llenado in (0.1, 0.25, 0.5, 0.75, 1.0, 1.5):
        hasta = int(n * llenado)
        for x in orden[f.insertados:hasta]:
            f.insertar(x)
        medida = sum(x in f for x in ajenos) / len(ajenos)
        fn = sum(1 for x in orden[:hasta] if x not in f)
        l.append(f"| {hasta:,} | {llenado:.0%} | {f.tasa_teorica(hasta):.5f} | {medida:.5f} | {fn} |")
    # memoria: set de tuplas contra Bloom. Dos mediciones: tuplas que comparten los int
    # ya existentes, y tuplas con sus propios int (como al leer cada descarte de la entrada;
    # en CPython solo -5..256 son objetos compartidos y a + 1 - 1 crea un int nuevo).
    muestra = orden[:n]

    def bytes_por_elemento(construir) -> float:
        tracemalloc.start()
        antes = tracemalloc.get_traced_memory()[0]
        conjunto = construir()
        b = (tracemalloc.get_traced_memory()[0] - antes) / len(conjunto)
        tracemalloc.stop()
        return b

    compartidos = bytes_por_elemento(lambda: {(a, b) for a, b in muestra})
    propios = bytes_por_elemento(lambda: {(a + 1 - 1, b + 1 - 1) for a, b in muestra})
    escala = 50 * 10**6
    grande_bloom = BloomFilter(escala, TASA_OBJETIVO)
    l += ["", f"Memoria de un set de tuplas (a, b), medida con tracemalloc sobre {len(muestra):,} pares: "
              f"{propios:.0f} bytes por descarte con ints propios en cada tupla, "
              f"{compartidos:.0f} si las tuplas comparten ints ya existentes.",
          f"Extrapolación lineal a 10⁶ usuarios × 50 = 5×10⁷ descartes: set ≈ {propios * escala / 1e9:.1f} GB "
          f"(≈ {compartidos * escala / 1e9:.1f} GB compartiendo ints); Bloom con p = 1 %: "
          f"m = {grande_bloom.m:,} bits = {grande_bloom.bytes() / 1e6:.1f} MB, k = {grande_bloom.k} "
          f"(exacto por la fórmula)."]
    return l


def seccion_cadenas(g: Grafo) -> list[str]:
    hub = g.ranking.top(1)[0][0]
    l = ["## 4. Conteo de cadenas mínimas (programación dinámica sobre el BFS)", ""]
    sug = sugerir_amigos(g, hub)
    pares = []
    if sug:
        pares.append((hub, sug[0][0], f"primera sugerencia del hub ({sug[0][1]} amigos en común)"))
    rnd = random.Random(SEMILLA)
    ids = sorted(g.adj)
    for _ in range(4):
        pares.append((rnd.choice(ids), rnd.choice(ids), "al azar (semilla 2026)"))
    l += ["| a | b | saltos | cadenas mínimas | nota |", "|---|---|---|---|---|"]
    for a, b, nota in pares:
        r = contar_cadenas_minimas(g, a, b)
        l.append(f"| {a} | {b} | {'sin camino' if r is None else r[0]} | {'—' if r is None else f'{r[1]:,}'} | {nota} |")
    a, b = pares[-1][:2]
    t_dp, t_bfs = ms(lambda: contar_cadenas_minimas(g, a, b), 21), ms(lambda: grados_separacion(g, a, b), 21)
    l += ["", f"Tiempo para ({a}, {b}): conteo {t_dp:.2f} ms contra BFS solo {t_bfs:.2f} ms (mediana de 21)."]
    return l


def main(carpeta: str) -> str:
    g = Grafo.desde_carpeta(carpeta)
    nombre = os.path.basename(os.path.normpath(carpeta))
    l = [f"# Funcionalidad extra: resultados en «{nombre}»", "",
         f"Generado por `python analisis/extra_reporte.py {carpeta}`. Python {platform.python_version()}, "
         f"{platform.system()} {platform.release()}. {g.n:,} usuarios, {g.m:,} amistades.", ""]
    for seccion in (seccion_comunidades, seccion_criticas, seccion_bloom, seccion_cadenas):
        l += seccion(g) + [""]
    texto = "\n".join(l)
    os.makedirs(os.path.join(RAIZ, "resultados"), exist_ok=True)
    ruta = os.path.join(RAIZ, "resultados", f"extra_{nombre}.md")
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(texto)
    return ruta


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("uso: python analisis/extra_reporte.py <carpeta>")
        sys.exit(1)
    for flujo in (sys.stdout,):
        flujo.reconfigure(encoding="utf-8", errors="replace")
    ruta = main(sys.argv[1])
    with open(ruta, encoding="utf-8") as f:
        print(f.read())
    print(f"Guardado en {ruta}")
