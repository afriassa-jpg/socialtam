"""Números de la presentación, el guion y el banco de preguntas.

Nada se escribe a mano: cada valor sale de resultados/ (con los mismos lectores que
reporte/generar_reporte.py, que fallan si un archivo no tiene el formato esperado)
o de cargar datos/pequeno y datos/grande con el código del proyecto.
"""
from __future__ import annotations

import math
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "reporte"))

import generar_reporte as R                  # noqa: E402  lectores de resultados/
import ejemplos                              # noqa: E402
from busqueda import distancias_desde       # noqa: E402
from solidez import cadena_mas_solida, probabilidad   # noqa: E402
from troncal import red_troncal             # noqa: E402


def _num(x: float) -> str:
    return str(int(x)) if x == int(x) else str(x)


def _buscar_altura(rk) -> int:
    for v in vars(rk).values():
        if hasattr(v, "altura"):
            return v.altura()
    R.falla("no encontré el AVL dentro del ranking")


def _maxmin_es_troncal(g) -> tuple[int, int]:
    """Para todos los pares conectados: ¿el mejor cuello de botella (máx-mín) es el
    mínimo del camino en el bosque troncal? Cuello óptimo por fuerza bruta: Dijkstra
    «ancho» (máx-mín) desde cada fuente. Devuelve (pares que cumplen, pares)."""
    import heapq
    t = red_troncal(g)
    arbol: dict[int, dict[int, int]] = {u: {} for u in g.adj}
    for a, b, w in t.amistades:
        arbol[a][b] = arbol[b][a] = w
    ok = total = 0
    for s in g.adj:
        ancho = {s: math.inf}
        heap = [(-math.inf, s)]
        hecho = set()
        while heap:
            negw, u = heapq.heappop(heap)
            if u in hecho:
                continue
            hecho.add(u)
            for v, w in g.adj[u].items():
                c = min(-negw, w)
                if c > ancho.get(v, -1):
                    ancho[v] = c
                    heapq.heappush(heap, (-c, v))
        # mínimo sobre el camino del árbol, por DFS iterativo
        minimo = {s: math.inf}
        pila = [s]
        while pila:
            u = pila.pop()
            for v, w in arbol[u].items():
                if v not in minimo:
                    minimo[v] = min(minimo[u], w)
                    pila.append(v)
        for v in ancho:
            if v != s:
                total += 1
                ok += ancho[v] == minimo.get(v)
    return ok, total


def datos() -> dict[str, str]:
    T, cab, P, E = R.tiempos(), R.cabecera_tiempos(), R.pares(), R.extra()
    tests = R.correr_tests(reusar=True)
    G = R.hechos(os.path.join(RAIZ, "datos", "grande"))
    Pq = R.hechos(os.path.join(RAIZ, "datos", "pequeno"))
    md = R.leer("tiempos.md")

    def t(sec: str, op: str, var: str, campo: str = "mediana_ms") -> float:
        fila = T.get((sec, op, var))
        if fila is None or fila[campo] == "":
            R.falla(f"falta ({sec}, {op}, {var}, {campo}) en resultados/tiempos.csv")
        return float(fila[campo])

    D: dict[str, str] = {}
    # ---- conjuntos
    for p, H in (("g", G), ("p", Pq)):
        D[f"n_{p}"] = R.miles(H["n"])
        D[f"m_{p}"] = R.miles(H["m"])
        D[f"comp_{p}"] = str(H["comp"])
        D[f"mayores_{p}"] = ", ".join(map(str, H["mayores"]))
        D[f"aislado_{p}"] = ", ".join(map(str, H["aislados"]))
        D[f"ceros_{p}"] = str(H["ceros"])
        D[f"hub_{p}"], D[f"hub_grado_{p}"] = map(str, H["hub"])
        D[f"mediano_{p}"] = _num(H["mediano"])
        D[f"K_{p}"] = _num(H["K"])
        D[f"troncal_peso_{p}"] = R.miles(H["troncal_peso"])
        D[f"troncal_m_{p}"] = R.miles(H["troncal_m"])
        D[f"arboles_{p}"] = str(H["arboles"])
        D[f"puentes_{p}"] = str(H["puentes"])
        D[f"puentes0_{p}"] = str(H["puentes0"])
    g = G["g"]
    D["dens_g"] = f"{G['dens']:.2f}"
    D["m_sobre_n"] = f"{G['m'] / G['n']:.1f}"
    D["tests"] = str(tests["n"])
    D["python"], D["cpu"] = cab["python"], cab["cpu"]
    K = G["K"]
    D["p0"] = f"{probabilidad(0, K):.2f}"
    D["p60"] = f"{probabilidad(60, K):.4f}"
    D["p60_2"] = f"{probabilidad(60, K) ** 2:.2f}"
    D["pK"] = f"{probabilidad(K, K):.4f}"
    # cadena de grande: extremos y saltos (doble barrido, como bench.py)
    m = R.buscar(r"extremos de la cadena larga = (\d+) y (\d+) \((\d+) saltos", md, "resultados/tiempos.md")
    D["cad_a"], D["cad_b"], D["cad_saltos"] = m.groups()
    D["matriz_celdas"] = R.miles(G["n"] * G["n"])

    # ---- tiempos (mediana, ms)
    op = "operaciones"
    D["t_carga"] = R.ms(t(op, "carga", "Grafo.desde_carpeta (lectura + adj + Trie + AVL)"))
    D["t_sep"] = R.ms(t(op, "separacion", "300 pares aleatorios"))
    D["t_sep_cad"] = R.ms(t(op, "separacion", f"extremos de la cadena larga {D['cad_a']}–{D['cad_b']}"))
    D["t_k3"] = R.ms(t(op, "ksaltos", "300 usuarios aleatorios, k = 3"))
    D["t_solida"] = R.ms(t(op, "solida", "100 pares aleatorios"))
    D["t_troncal"] = R.ms(t(op, "troncal", "bosque completo"))
    D["t_sug"] = R.ms(t(op, "sugerir", "300 usuarios aleatorios"))
    D["t_sug_hub"] = R.ms(t(op, "sugerir", f"hub {D['hub_g']} ({D['hub_grado_g']} amigos)"))
    D["t_mar"] = R.ms(t(op, "buscar", "«mar»"))
    D["t_rank10"] = R.ms(t(op, "ranking", "top k = 10"))
    D["t_rank_n"] = R.ms(t(op, "ranking", f"top k = {G['n']}"))
    D["t_agregar"] = R.ms(t(op, "agregar_amistad", "300 pares aleatorios (incluye actualizar ranking)"))
    D["t_eliminar"] = R.ms(t(op, "eliminar_amistad", "los mismos 300 pares"))
    al = "alternativas"
    D["avl_cambio"] = R.ms(t(al, "ranking: cambiar grado", "AVL"))
    D["skip_cambio"] = R.ms(t(al, "ranking: cambiar grado", "Skip List"))
    D["avl_top10"] = R.ms(t(al, "ranking: top 10", "AVL"))
    D["skip_top10"] = R.ms(t(al, "ranking: top 10", "Skip List"))
    D["reord_top10"] = R.ms(t(al, "ranking: top 10", "reordenar"))
    D["avl_constr"] = R.ms(t(al, "ranking: construir", "AVL"))
    D["skip_constr"] = R.ms(t(al, "ranking: construir", "Skip List"))
    D["trie3"] = R.ms(t(al, "buscar: prefijo de 3", "Trie"))
    D["bisect3"] = R.ms(t(al, "buscar: prefijo de 3", "bisect"))
    D["lineal3"] = R.ms(t(al, "buscar: prefijo de 3", "lineal"))
    D["trie8"] = R.ms(t(al, "buscar: prefijo de 8", "Trie"))
    D["bisect8"] = R.ms(t(al, "buscar: prefijo de 8", "bisect"))
    D["trie_mb"] = f"{t(al, 'buscar: memoria', 'Trie', 'memoria_mb'):.1f}"
    D["bisect_mb"] = f"{t(al, 'buscar: memoria', 'bisect', 'memoria_mb'):.2f}"
    D["trie_x"] = f"{t(al, 'buscar: memoria', 'Trie', 'memoria_mb') / t(al, 'buscar: memoria', 'bisect', 'memoria_mb'):.0f}"
    bd = t(al, "adyacencia: BFS completo", "dict de dicts")
    bm = t(al, "adyacencia: BFS completo", "matriz n×n")
    md_ = t(al, "adyacencia: BFS completo", "dict de dicts", "memoria_mb")
    mm = t(al, "adyacencia: BFS completo", "matriz n×n", "memoria_mb")
    D["bfs_dict"], D["bfs_mat"], D["bfs_x"] = R.ms(bd), R.ms(bm), f"{bm / bd:.0f}"
    D["mem_dict"], D["mem_mat"], D["mem_x"] = f"{md_:.1f}", f"{mm:.1f}", f"{mm / md_:.0f}"
    # escalamiento
    esc = "escalamiento"
    for alg in ("BFS", "Dijkstra", "Prim"):
        for N in (750, 1500, 2250, 3000):
            D[f"esc_{alg}_{N}_lin"] = f"{t(esc, alg, f'subgrafo de {N}', 'razon_lineal_ns'):.1f}"
            D[f"esc_{alg}_{N}_log"] = f"{t(esc, alg, f'subgrafo de {N}', 'razon_log_ns'):.1f}"
            D[f"esc_{alg}_{N}_ms"] = R.ms(t(esc, alg, f"subgrafo de {N}"))
        D[f"esc_{alg}_lin_x"] = f"{t(esc, alg, 'max/min de t/(n+m)', 'valor'):.2f}"
        D[f"esc_{alg}_log_x"] = f"{t(esc, alg, 'max/min de t/((n+m)·log2 n)', 'valor'):.2f}"
    m = R.buscar(r"n\+m crece ([\d.]+)× pero log₂ n solo ([\d.]+)×", md, "resultados/tiempos.md")
    D["esc_nm_x"], D["esc_log_x"] = m.groups()
    # experimento de K
    m = R.buscar(r"^\| K = mediana \(fija al cargar\) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|$", md,
                 "resultados/tiempos.md")
    D["expK_med_antes"], _, D["expK_usan"], D["expK_no_usan"], D["expK_med_cambian"] = m.groups()
    m = R.buscar(r"^\| K = máximo de interacciones \(recalculado\) \| ([\d,]+) \| ([\d,]+) \| (\d+) \| (\d+) \| (\d+) \|$",
                 md, "resultados/tiempos.md")
    D["expK_max_antes"], D["expK_max_despues"], _, _, D["expK_max_cambian"] = m.groups()
    m = R.buscar(r"recalculan las cadenas más sólidas de (\d+) pares", md, "resultados/tiempos.md")
    D["expK_pares"] = m.group(1)

    # ---- pares de pequeño
    D["Kp_archivo"] = str(P["K"])
    for (a, b), clave in (((1, 4), "p14"), ((19, 29), "p1929")):
        for crit in ("producto", "cuello", "saltos"):
            c = P[(a, b)][crit]
            D[f"{clave}_{crit}_cad"] = c["cadena"]
            D[f"{clave}_{crit}_saltos"] = str(c["saltos"])
            D[f"{clave}_{crit}_prod"] = c["producto"]
            D[f"{clave}_{crit}_min"] = str(c["cuello"])
            D[f"{clave}_{crit}_w"] = c["w"]
    D["pares_conectados"] = str(P["conectados"])
    D["pares_mas_saltos"] = str(P["mas_saltos"])

    # ---- extra
    D["com_grandes"], D["com_min"], D["com_max"] = str(E["grandes"]), str(E["tam_min"]), str(E["tam_max"])
    D["com_grupos"], D["com_periferia"] = str(E["grupos"]), str(E["periferia"])
    D["com_Q"], D["com_iter"], D["com_ms"] = E["Q"][0], str(E["iter"][0]), str(E["ms_com"])
    D["com_ari"] = E["ari_min"]
    D["crit_puentes"], D["crit_unen"], D["crit_arts"] = str(E["puentes"]), str(E["unen"]), str(E["arts"])
    D["crit_ms"] = E["ms_tarjan"]
    a, b, w, sep = E["top_puente"]
    D["crit_top"] = f"{a}–{b}"
    D["crit_top_sep"] = str(sep)
    D["bloom_n"], D["bloom_m"], D["bloom_kb"], D["bloom_k"] = E["bloom_n"], E["bloom_m"], E["bloom_kb"], E["bloom_k"]
    D["bloom_fp_med"], D["bloom_fp_teo"], D["bloom_fn"] = E["fp_med"], E["fp_teo"], E["fn"]
    D["bloom_set_gb"], D["bloom_mb"] = E["set_gb"], E["bloom_mb"]
    D["dp_a"], D["dp_b"] = map(str, E["dp_par"])
    D["dp_saltos"], D["dp_cadenas"] = str(E["dp_saltos"]), str(E["dp_cadenas"])

    # ---- calculados con el código del proyecto
    h = _buscar_altura(g.ranking)
    D["avl_altura"] = str(h)
    D["avl_cota"] = f"{1.44 * math.log2(G['n'] + 2):.1f}"
    D["avl_cota_1e9"] = f"{1.44 * math.log2(1e9 + 2):.0f}"
    D["log2n"] = f"{math.log2(G['n']):.1f}"
    ok, total = _maxmin_es_troncal(Pq["g"])
    if ok != total:
        R.falla(f"máx-mín contra bosque troncal: {ok} de {total} pares; revisa la pregunta del banco")
    D["maxmin_pares"] = R.miles(total // 2)
    e = ejemplos.elegir(g)
    D["ej_hub"], D["ej_aislado"] = str(e.hub), str(e.aislado)
    D["ej_sep_a"], D["ej_sep_b"] = map(str, e.sep)
    D["ej_sol_a"], D["ej_sol_b"] = map(str, e.solida)
    sa, sb = e.solida
    D["ej_sol_bfs"] = str(distancias_desde(g, sa)[sb])
    sol, cad = cadena_mas_solida(g, sa, sb)
    D["ej_sol_saltos"], D["ej_sol_val"] = str(len(cad) - 1), f"{sol:.4f}"
    D["ej_pte_a"], D["ej_pte_b"], D["ej_pte_w"], D["ej_pte_sep"] = map(str, e.puente)
    D["ej_prefijo"], D["ej_sugerido"] = e.prefijo, str(e.sugerido)
    D["ej_prefijo_r"] = str(len(g.trie.buscar(e.prefijo)))
    from sugerencias import sugerir_amigos
    D["ej_sug_hub_c"] = str(len(sugerir_amigos(g, e.hub)))
    D["ej_sug_hub_suma"] = R.miles(sum(len(g.adj[v]) for v in g.adj[e.hub]))
    # extrapolaciones lineales a 10⁶ usuarios (se presentan como tales)
    mb_por_usuario = t(al, "buscar: memoria", "Trie", "memoria_mb") / G["n"]
    D["trie_1e6_gb"] = f"{mb_por_usuario * 1e6 / 1000:.1f}"
    D["bisect_1e6_mb"] = f"{t(al, 'buscar: memoria', 'bisect', 'memoria_mb') / G['n'] * 1e6:.0f}"
    D["dict_1e6_gb"] = f"{md_ / (G['n'] + 2 * G['m']) * (1e6 + 2 * G['m'] / G['n'] * 1e6) / 1000:.1f}"
    D["bfs_1e6_s"] = f"{bd / (G['n'] + G['m']) * (1e6 + G['m'] / G['n'] * 1e6) / 1000:.1f}"
    return D


class Estricto(dict):
    def __missing__(self, clave: str) -> str:
        R.falla(f"la plantilla usa {{{clave}}}, que no está en datos_presentacion.py")


def rellenar(plantilla: str, D: dict[str, str]) -> str:
    return plantilla.format_map(Estricto(D))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for k, v in datos().items():
        print(f"{k} = {v}")
