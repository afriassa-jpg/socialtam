"""Genera el reporte técnico: python reporte/generar_reporte.py [--sin-tests]

Escribe reporte/reporte_tecnico.docx y, si encuentra LibreOffice, reporte/reporte_tecnico.pdf;
después cuenta las páginas del PDF y revisa que ningún carácter mida menos de 11 pt.

Ningún número del reporte se escribe a mano. Fuentes:
  - resultados/tiempos.csv           (python bench.py datos/grande)
  - resultados/pares_pequeno.txt     (python analisis/pares_reporte.py datos/pequeno)
  - resultados/extra_grande.md       (python analisis/extra_reporte.py datos/grande)
  - resultados/tests.txt             (este script ejecuta python -m unittest y lo guarda;
                                      con --sin-tests reutiliza el archivo existente)
  - los conjuntos datos/pequeno y datos/grande, cargados aquí con el código del proyecto
    (conteos, K, bosque troncal, puentes, p(e)).
Si un archivo de resultados/ no tiene el formato esperado, el script se detiene con un error
en lugar de inventar un valor.

Dependencias solo para generar el reporte (el programa sigue sin dependencias):
python-docx; LibreOffice (soffice) para el PDF; pypdf y pdfplumber, opcionales, para contar
páginas y medir la letra (sin ellos, el conteo de páginas se hace leyendo el PDF a mano).
"""
from __future__ import annotations

import csv
import math
import os
import platform
import re
import shutil
import subprocess
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from busqueda import grados_separacion      # noqa: E402
from criticas import puentes                # noqa: E402
from grafo import Grafo                     # noqa: E402
from solidez import probabilidad            # noqa: E402
from troncal import red_troncal             # noqa: E402

RES = os.path.join(RAIZ, "resultados")
SALIDA = os.path.join(RAIZ, "reporte")
DOCX = os.path.join(SALIDA, "reporte_tecnico.docx")
PDF = os.path.join(SALIDA, "reporte_tecnico.pdf")
EQUIPO = "Jorge Ruvalcaba y Ángel Frías"
LETRA = 11          # pt: mínimo del enunciado; todo el documento usa este tamaño
MAX_PAGINAS = 3


# ---------------------------------------------------------------- utilidades de números
def miles(x: int) -> str:
    return f"{x:,}"


def ms(x: float) -> str:
    """Milisegundos con 2 cifras significativas como mínimo."""
    if x >= 10:
        return f"{x:.1f}"
    if x >= 1:
        return f"{x:.2f}"
    if x >= 0.01:
        return f"{x:.3f}"
    return f"{x:.4f}"


def falla(msg: str) -> None:
    print(f"Error: {msg}")
    sys.exit(1)


def buscar(patron: str, texto: str, fuente: str, flags: int = re.M) -> re.Match:
    m = re.search(patron, texto, flags)
    if not m:
        falla(f"no encontré /{patron}/ en {fuente}; regenera ese archivo")
    return m


def leer(nombre: str) -> str:
    ruta = os.path.join(RES, nombre)
    if not os.path.exists(ruta):
        falla(f"falta resultados/{nombre}; genéralo con el script indicado en el README")
    with open(ruta, encoding="utf-8") as f:
        return f.read()


# ---------------------------------------------------------------- fuentes de datos
def correr_tests(reusar: bool) -> dict:
    ruta = os.path.join(RES, "tests.txt")
    if not reusar:
        print("Ejecutando python -m unittest (≈ 25 s)...")
        t0 = time.perf_counter()
        r = subprocess.run([sys.executable, "-m", "unittest"], cwd=RAIZ, capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        cola = (r.stderr or "").strip().splitlines()[-3:]
        with open(ruta, "w", encoding="utf-8", newline="\n") as f:
            f.write(f"# Generado por reporte/generar_reporte.py: python -m unittest, "
                    f"Python {platform.python_version()}, {time.perf_counter() - t0:.0f} s de reloj\n")
            f.write("\n".join(cola) + "\n")
    texto = leer("tests.txt")
    m = buscar(r"Ran (\d+) tests? in ([\d.]+)s", texto, "resultados/tests.txt")
    ok = re.search(r"^OK\b", texto, re.M) is not None
    if not ok:
        falla("los tests no están en verde (resultados/tests.txt); el reporte no se genera")
    return {"n": int(m.group(1)), "s": float(m.group(2))}


def tiempos() -> dict:
    """(seccion, operacion, variante) → fila de resultados/tiempos.csv."""
    leer("tiempos.csv")
    with open(os.path.join(RES, "tiempos.csv"), encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    return {(r["seccion"], r["operacion"], r["variante"]): r for r in filas}


def cabecera_tiempos() -> dict:
    md = leer("tiempos.md")
    m = buscar(r"Python ([\d.]+) \((\w+)\), CPU: (.+?), sistema", md, "resultados/tiempos.md")
    return {"python": m.group(1), "cpu": m.group(3)}


def pares() -> dict:
    """Cadenas por producto, cuello y saltos para los pares del archivo de pequeño."""
    txt = leer("pares_pequeno.txt")
    K = int(buscar(r"^K = (\d+)", txt, "pares_pequeno.txt").group(1))
    out: dict = {"K": K}
    for linea_par in re.finditer(r"^(\d+) -> (\d+)\n((?:  .*\n){3})", txt, re.M):
        par = (int(linea_par.group(1)), int(linea_par.group(2)))
        if par in out:
            continue
        crit = {}
        for m in re.finditer(r"^\s+(producto|cuello|saltos)\s+([\d-]+)\s+saltos=(\d+) producto=([\d.]+) "
                             r"cuello=(\d+) interacciones=\[([\d, ]*)\]", linea_par.group(3), re.M):
            crit[m.group(1)] = {"cadena": m.group(2).replace("-", "–"), "saltos": int(m.group(3)),
                                "producto": m.group(4), "cuello": int(m.group(5)),
                                "w": m.group(6)}
        out[par] = crit
    out["conectados"] = int(buscar(r"pares conectados: (\d+)", txt, "pares_pequeno.txt").group(1))
    out["mas_saltos"] = int(buscar(r"más saltos que el camino más corto: (\d+)", txt, "pares_pequeno.txt").group(1))
    out["disjuntos"] = int(buscar(r"óptimos disjuntos: (\d+)", txt, "pares_pequeno.txt").group(1))
    for par in ((1, 4), (19, 29)):
        if par not in out:
            falla(f"resultados/pares_pequeno.txt ya no contiene el par {par}; revisa la sección 2")
    return out


def extra() -> dict:
    md = leer("extra_grande.md")
    f = "resultados/extra_grande.md"
    e: dict = {}
    filas = re.findall(r"^\| (\d{4}) \| (\d+) \| \[([\d, ]*)\] \| (\d+) \| ([\d.]+) \| (\d+) \| (sí|no) \| (\d+) \|$",
                       md, re.M)
    if len(filas) != 3:
        falla(f"esperaba 3 semillas en {f}")
    e["semillas"] = [x[0] for x in filas]
    e["grupos"] = int(filas[0][1])
    tam = [int(x) for x in filas[0][2].split(",")]
    e["grandes"], e["tam_min"], e["tam_max"] = len(tam), min(tam), max(tam)
    e["periferia"] = int(filas[0][3])
    e["Q"] = [x[4] for x in filas]
    e["iter"] = [int(x[5]) for x in filas]
    e["ms_com"] = int(filas[0][7])
    e["ari_min"] = min(re.findall(r"^- \d{4}–\d{4}: ([\d.]+)$", md, re.M), key=float)
    m = buscar(r"Puentes: (\d+); con 0 interacciones: (\d+); unen comunidades distintas: (\d+); "
               r"separan a 1 solo usuario: (\d+)", md, f)
    e["puentes"], e["puentes0"], e["unen"], e["separan1"] = map(int, m.groups())
    m = buscar(r"Puntos de articulación: (\d+); tiempo de una pasada.*?: ([\d.]+) ms", md, f)
    e["arts"], e["ms_tarjan"] = int(m.group(1)), m.group(2)
    m = buscar(r"^- (★ )?\((\d+), (\d+), (\d+), (\d+)\)$", md, f)
    e["top_puente"] = (int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5)))
    m = buscar(r"n = (\d+) × ([\d,]+) usuarios = ([\d,]+) descartes, p = (\d+)%: m = ([\d,]+) bits \((\d+) KB\), k = (\d+)",
               md, f)
    e["bloom_por"] = m.group(1)
    e["bloom_n"], e["bloom_m"], e["bloom_kb"], e["bloom_k"] = m.group(3), m.group(5), m.group(6), m.group(7)
    m = buscar(r"^\| ([\d,]+) \| 100% \| ([\d.]+) \| ([\d.]+) \| (\d+) \|$", md, f)
    e["fp_teo"], e["fp_med"], e["fn"] = m.group(2), m.group(3), m.group(4)
    m = buscar(r"Tasa medida con ([\d,]+) pares", md, f)
    e["fp_pruebas"] = m.group(1)
    m = buscar(r"set ≈ ([\d.]+) GB.*?Bloom con p = 1 %: m = [\d,]+ bits = ([\d.]+) MB", md, f, re.S)
    e["set_gb"], e["bloom_mb"] = m.group(1), m.group(2)
    m = buscar(r"Tiempo para \((\d+), (\d+)\): conteo ([\d.]+) ms contra BFS solo ([\d.]+) ms", md, f)
    a, b = m.group(1), m.group(2)
    e["dp_par"], e["dp_ms"], e["bfs_ms"] = (int(a), int(b)), m.group(3), m.group(4)
    m = buscar(rf"^\| {a} \| {b} \| (\d+) \| (\d+) \|", md, f)
    e["dp_saltos"], e["dp_cadenas"] = int(m.group(1)), int(m.group(2))
    return e


def hechos(carpeta: str) -> dict:
    """Conteos de un conjunto, calculados con el código del proyecto."""
    g = Grafo.desde_carpeta(carpeta)
    r = g.resumen()
    t = red_troncal(g)
    ps = puentes(g)
    n, m = g.n, g.m
    return {"g": g, "n": n, "m": m, "comp": r["componentes"], "mayores": r["mayores"],
            "aislados": r["aislados"], "ceros": r["ceros"], "hub": r["grado_max"],
            "mediano": r["grado_mediano"], "K": g.K, "dens": 100 * m / (n * (n - 1) / 2),
            "troncal_peso": t.peso_total, "troncal_m": len(t.amistades), "arboles": t.arboles,
            "puentes": len(ps), "puentes0": sum(1 for p in ps if p[2] == 0)}


# ---------------------------------------------------------------- contenido
def contenido(T: dict, cab: dict, P: dict, E: dict, G: dict, Pq: dict, tests: dict) -> list:
    def t(sec: str, op: str, var: str, campo: str = "mediana_ms") -> float:
        k = (sec, op, var)
        if k not in T:
            falla(f"resultados/tiempos.csv no tiene la fila {k}; vuelve a correr bench.py")
        return float(T[k][campo])

    op = lambda o, v: t("operaciones", o, v)                     # noqa: E731
    alt = lambda o, v, c="mediana_ms": t("alternativas", o, v, c)  # noqa: E731
    esc = lambda a, v, c: t("escalamiento", a, v, c)             # noqa: E731

    K = G["K"]
    p0, p60 = probabilidad(0, K), probabilidad(60, K)
    hub, grado_hub = G["hub"]
    largo_a, largo_b = 2967, 151
    largo = grados_separacion(G["g"], largo_a, largo_b)
    mem_dict = alt("adyacencia: BFS completo", "dict de dicts", "memoria_mb")
    mem_mat = alt("adyacencia: BFS completo", "matriz n×n", "memoria_mb")
    bfs_dict = alt("adyacencia: BFS completo", "dict de dicts")
    bfs_mat = alt("adyacencia: BFS completo", "matriz n×n")
    trie_mb = alt("buscar: memoria", "Trie", "memoria_mb")
    bis_mb = alt("buscar: memoria", "bisect", "memoria_mb")
    kexp = {r["operacion"]: int(r["valor"]) for k, r in T.items()
            if k[0] == "experimento_K" and k[2] == "no la usan y cambiaron"}
    k_med, k_max = kexp["K = mediana (fija al cargar)"], kexp["K = máximo de interacciones (recalculado)"]
    md = leer("tiempos.md")
    m = buscar(r"\| K = mediana \(fija al cargar\) \| \d+ \| \d+ \| (\d+) \| (\d+) \| \d+ \|", md, "tiempos.md")
    k_usan, k_no_usan = int(m.group(1)), int(m.group(2))
    k_pares = int(buscar(r"cadenas más sólidas de (\d+) pares aleatorios", md, "tiempos.md").group(1))
    k_w = buscar(r"con ([\d,]+) interacciones \(une los extremos de la cadena larga; el máximo previo era (\d+)\)",
                 md, "tiempos.md")
    p14, p1929 = P[(1, 4)], P[(19, 29)]

    def razon(alg: str, col: str) -> tuple[float, float]:
        filas = sorted((int(r["n"]), float(r[col])) for k, r in T.items()
                       if k[0] == "escalamiento" and k[1] == alg and r["n"])
        return filas[0][1], filas[-1][1]

    def maxmin(alg: str, cual: str) -> float:
        return t("escalamiento", alg, cual, "valor")

    lin, log = "max/min de t/(n+m)", "max/min de t/((n+m)·log2 n)"
    D = []
    D.append(("titulo", "SocialTAM: reporte técnico"))
    D.append(("sub", f"{EQUIPO} · Análisis de Algoritmos y Complejidad"))
    D.append(("p", f"Cada número de este reporte lo produce un script (bench.py, analisis/*.py y los tests, en "
                   f"resultados/) y reporte/generar_reporte.py lo copia; nada se escribe a mano. Tiempos: "
                   f"mediana de bench.py en «grande» ({miles(G['n'])} usuarios, {miles(G['m'])} amistades), "
                   f"Python {cab['python']}, {cab['cpu']}. Verificación: **{tests['n']} tests en verde** "
                   f"(python -m unittest), cada operación contra un oráculo de fuerza bruta."))

    # 1 -------------------------------------------------------------------------------
    D.append(("h", "1. Representación y estructuras"))
    D.append(("p", f"Grafo no dirigido adj: dict[int, dict[int, int]] (vecino → interacciones). En grande solo el "
                   f"{G['dens']:.2f} % de los pares son amigos y el grado mediano es {G['mediano']:g}: la matriz "
                   f"n×n midió {mem_mat:.1f} MB contra {mem_dict:.1f} MB y su BFS fue {bfs_mat / bfs_dict:.0f}× "
                   f"más lento ({ms(bfs_mat)} contra {ms(bfs_dict)} ms), porque recorre n celdas por vértice."))
    D.append(("tabla", ["Estructura", "Dónde", "Por qué", "Alternativa", "Costo"], [
        ["dict de dicts", "adyacencia", "¿son amigos? y vecinos sin recorrer ceros", "matriz n×n; lista sin hash O(grado)", "O(1) esp.; O(n+m) mem."],
        ["dict, set", "visitados, distancias, contador", "ids no consecutivos", "arreglo indexado por id", "O(1) esperado"],
        ["deque", "BFS", "cola FIFO", "list.pop(0), O(n)", "O(1)"],
        ["heapq", "Dijkstra, Prim", "extraer el mínimo", "buscar mínimo lineal, O(n²) total", "O(log n)"],
        ["Trie propio", "buscar", "ids ordenados en cada nodo", "bisect; recorrido lineal", "O(p + r)"],
        ["AVL propio", "ranking", "borra claves arbitrarias, top-k en orden", "heap; reordenar; Skip List", "O(log n), O(log n + k)"],
        ["Bloom propio", "descartes (extra)", "memoria fija, sin falsos negativos", "set de tuplas", "O(k) por consulta"],
    ], [2.6, 3.4, 4.6, 4.4, 3.2]))
    D.append(("p", "dict y set son tablas hash con direccionamiento abierto que crecen al superar su factor de "
                   "carga: O(1) esperado, O(n) en el peor caso por colisiones. heapq es un heap binario mínimo "
                   "sobre una lista (push y pop O(log n)) sin decrease-key: insertamos de nuevo y descartamos las "
                   "entradas obsoletas al sacarlas (inserción perezosa). BFS, DFS y Tarjan usan pila o cola "
                   f"explícita: grande ya tiene una cadena de {largo} saltos ({largo_a}–{largo_b}) y la recursión "
                   "de Python se corta en 1000."))

    # 2 -------------------------------------------------------------------------------
    D.append(("h", "2. Cadena más sólida"))
    D.append(("p", f"Cada amistad e con w interacciones tiene p(e) = (w+1)/(w+1+K), con K = max(1, mediana de w) "
                   f"fijado al cargar (K = {K} en grande, {Pq['K']} en pequeño). La solidez de una cadena es Π p(e) ∈ (0, 1]: "
                   f"la probabilidad de que una presentación llegue si cada amigo la reenvía con probabilidad p(e). "
                   f"Toda amistad multiplica, así que una débil hunde la cadena (w = 0 da {p0:.2f}) y una cadena "
                   f"larga gana si es fuerte (dos amistades de 60 dan {p60:.4f}² = {p60 ** 2:.2f}). Con w = 0, "
                   f"p = 1/(1+K) > 0: sigue siendo amistad, y los {G['puentes0']} puentes con 0 de grande no "
                   f"vuelven «sin camino» a pares conectados. Maximizar Π p equivale a minimizar Σ −ln p, con costos > 0: Dijkstra es correcto."))
    D.append(("p", f"**Descartadas.** Sumar interacciones: maximizar la suma en caminos simples es el camino más "
                   f"largo, NP-difícil (con pesos 1 decide camino hamiltoniano), y Dijkstra con pesos negados no es "
                   f"correcto. Cuello de botella (máx-mín): depende de una sola amistad. Normalizar por el máximo: "
                   f"al agregar {largo_a}–{largo_b} con {k_w.group(1)} interacciones (máximo previo {k_w.group(2)}), "
                   f"de {k_no_usan} cadenas que no la usan (entre {k_pares} pares) cambiaron **{k_max}** con K = máximo "
                   f"y **{k_med}** con K = mediana fija. En pequeño, para el par 1 → 4 los tres criterios eligen "
                   f"cadenas distintas, y en 19 → 29 la más sólida usa {p1929['producto']['saltos']} saltos contra "
                   f"{p1929['saltos']['saltos']} del camino más corto ({P['mas_saltos']} de {P['conectados']} pares "
                   f"conectados tienen una cadena más sólida más larga que la más corta):"))
    filas = []
    for nombre, clave in (("Π p (nuestra)", "producto"), ("Cuello máx-mín", "cuello"), ("Menos saltos", "saltos")):
        c = p14[clave]
        filas.append([nombre, c["cadena"], str(c["saltos"]), c["producto"], str(c["cuello"]), c["w"]])
    D.append(("tabla", ["Criterio (1 → 4)", "Cadena", "Saltos", "Π p", "Mín. w", "Interacciones"], filas,
              [3.4, 4.6, 1.5, 1.6, 1.6, 5.5]))

    # 3 -------------------------------------------------------------------------------
    D.append(("h", "3. Adaptaciones de los algoritmos"))
    D.append(("lista", [
        "**BFS con parada temprana y con límite.** separacion revisa b al descubrirlo; ksaltos registra los "
        "vértices de la capa k sin expandirlos, excluye a u y devuelve ids ascendentes. BFS da distancias "
        "mínimas porque visita por capas.",
        "**Dijkstra con −ln p.** Heap de tuplas (costo, saltos, id): con solidez empatada gana la cadena de menos "
        "saltos y luego el menor id, sin depender del orden de las filas. Para al sacar b del heap.",
        f"**Prim máximo como bosque.** Clave −w y reinicio desde cada usuario no visitado en orden de id: un árbol "
        f"por componente, aislados incluidos. Correcto por la propiedad del corte aplicada al máximo. Grande: "
        f"peso {miles(G['troncal_peso'])}, {miles(G['troncal_m'])} amistades = n − {G['arboles']} componentes; "
        f"pequeño: {miles(Pq['troncal_peso'])} y {Pq['troncal_m']}. Con m ≈ {G['m'] / G['n']:.1f}n, Prim y Kruskal "
        f"cuestan O(m log m); los tests comparan Prim contra Kruskal + Union-Find por peso, porque con empates el "
        f"bosque no es único y su peso sí.",
    ]))

    # 4 -------------------------------------------------------------------------------
    D.append(("h", "4. Complejidad contra la alternativa"))
    D.append(("tabla", ["Operación", "Nuestra", "Alternativa", "Mediana (ms)"], [
        ["separacion", "BFS, O(n+m)", "Floyd–Warshall O(n³), inválido tras cada cambio", ms(op("separacion", "300 pares aleatorios"))],
        ["ksaltos (k = 3)", "BFS con límite, O(n+m)", "Floyd–Warshall O(n³)", ms(op("ksaltos", "300 usuarios aleatorios, k = 3"))],
        ["solida", "Dijkstra, O((n+m) log n)", "enumerar caminos simples, exponencial", ms(op("solida", "100 pares aleatorios"))],
        ["troncal", "Prim, O(m log m)", "Kruskal + Union-Find, O(m log m)", ms(op("troncal", "bosque completo"))],
        [f"sugerir (hub {hub})", "contador hash, O(Σ grado(v) + c log c)", "fila de A² con matriz, O(n²)",
         ms(op("sugerir", f"hub {hub} ({grado_hub} amigos)"))],
        ["buscar «mar»", "Trie, O(p + r)", "recorrido lineal, O(n·p)", ms(op("buscar", "«mar»"))],
        ["ranking (k = 10)", "AVL, O(log n + k)", "reordenar, O(n log n)", ms(op("ranking", "top k = 10"))],
        ["agregar / eliminar", "dict + AVL, O(log n)", "heap: no borra claves arbitrarias",
         f"{ms(op('agregar_amistad', '300 pares aleatorios (incluye actualizar ranking)'))} / "
         f"{ms(op('eliminar_amistad', 'los mismos 300 pares'))}"],
        ["carga", "O(n + m + Σ|nombre|)", "—", ms(op("carga", "Grafo.desde_carpeta (lectura + adj + Trie + AVL)"))],
    ], [3.6, 5.4, 6.6, 2.6]))

    # 5 -------------------------------------------------------------------------------
    D.append(("h", "5. Tiempos medidos y contraste con el análisis"))
    cg = "ranking: cambiar grado"
    D.append(("p", f"**Alternativas (mediana, ms).** Ranking, cambiar un grado: AVL {ms(alt(cg, 'AVL'))}, Skip List "
                   f"{ms(alt(cg, 'Skip List'))}; top 10: AVL {ms(alt('ranking: top 10', 'AVL'))}, Skip List "
                   f"{ms(alt('ranking: top 10', 'Skip List'))}, reordenar {ms(alt('ranking: top 10', 'reordenar'))}. "
                   f"La Skip List midió más rápida por las constantes de Python, pero su "
                   f"O(log n) es esperado; el AVL garantiza O(log n) en el peor caso, y por eso lo conservamos. "
                   f"Prefijo de 3 letras: Trie {ms(alt('buscar: prefijo de 3', 'Trie'))}, bisect "
                   f"{ms(alt('buscar: prefijo de 3', 'bisect'))}, lineal {ms(alt('buscar: prefijo de 3', 'lineal'))}."))
    filas = []
    for alg, col, nombre, otra in (("BFS", "razon_lineal_ns", "t/(n+m)", log),
                                   ("Dijkstra", "razon_log_ns", "t/((n+m)·log₂ n)", lin),
                                   ("Prim", "razon_log_ns", "t/((n+m)·log₂ n)", lin)):
        a, b = razon(alg, col)
        propia = lin if col == "razon_lineal_ns" else log
        filas.append([alg, nombre, f"{a:.1f}", f"{b:.1f}", f"{maxmin(alg, propia):.2f}", f"{maxmin(alg, otra):.2f}"])
    D.append(("p", "**Escalamiento** en subgrafos inducidos de 750 a 3000 usuarios (razones en ns; casi constante "
                   "confirma el análisis):"))
    D.append(("tabla", ["Algoritmo", "Razón del análisis", "N = 750", "N = 3000", "máx/mín", "máx/mín de la otra"],
              filas, [2.4, 4.2, 2.2, 2.2, 2.2, 3.6]))
    sub = sorted((int(r["n"]) + int(r["m"]), int(k[2].split()[-1])) for k, r in T.items()
                 if k[0] == "escalamiento" and k[1] == "Dijkstra" and r["n"])
    (nm0, n0), (nm1, n1) = sub[0], sub[-1]
    D.append(("p", f"BFS y Prim confirman su análisis: su razón varía menos que la otra. En Dijkstra ambas son casi "
                   f"constantes: de N = {n0} a {n1}, n+m crece {nm1 / nm0:.1f}× y log₂ n solo "
                   f"{math.log2(n1) / math.log2(n0):.2f}×, así que en este rango el factor log n no se distingue "
                   f"del ruido de la medición; el análisis no queda refutado, pero tampoco confirmado."))

    # 6 -------------------------------------------------------------------------------
    D.append(("h", "6. Casos borde"))
    D.append(("tabla", ["Caso", "Decisión"], [
        ["a == b", "separacion 0; solida 1.0 y [a]"],
        [f"Componentes distintas, aislado ({Pq['aislados'][0]} en pequeño, {G['aislados'][0]} en grande)",
         "sin camino; ksaltos y sugerir devuelven lista vacía; en el ranking con grado 0"],
        ["k = 0, k < 0, k ≥ n", "lista vacía; error; toda la componente sin u"],
        ["Id inexistente o no entero", "mensaje de error, nunca traceback"],
        ["agregar: a == b, ya amigos, id inexistente, w negativo o no entero", "rechazo sin modificar grafo ni ranking"],
        ["eliminar amistad inexistente", "rechazo; agregar y luego eliminar deja el ranking idéntico"],
        [f"0 interacciones ({G['ceros']} en grande)", "p = 1/(1+K) > 0: amistad penalizada, no inexistente"],
        ["Empates", "ranking (−grado, id); sugerir (−en común, id); Dijkstra (costo, saltos, id)"],
        ["CSV con BOM, CRLF, filas desordenadas, ids no consecutivos",
         "DictReader utf-8-sig; columnas por nombre; nada depende del orden ni de ids consecutivos"],
        ["Fila inválida, duplicada, autoamistad, id desconocido", "se omite y se cuenta como advertencia; archivo o columna faltante: código 1"],
        ["Mayúsculas y acentos en buscar", "casefold y NFD sin marcas: «ÓSC» encuentra a Óscar"],
    ], [7.6, 10.6]))

    # 7 -------------------------------------------------------------------------------
    D.append(("h", "7. Funcionalidad extra: el temario aplicado a la red"))
    D.append(("lista", [
        f"**comunidades (aleatorizado).** Propagación de etiquetas, O(m) por iteración: {E['grandes']} comunidades "
        f"de {E['tam_min']} a {E['tam_max']} usuarios, Q = {E['Q'][0]} en {E['iter'][0]} iteraciones "
        f"({E['ms_com']} ms); con las semillas {', '.join(E['semillas'])} el índice de Rand ajustado es ≥ {E['ari_min']}.",
        f"**criticas (DFS).** Tarjan iterativo, O(n+m), {E['ms_tarjan']} ms: {E['puentes']} puentes y {E['arts']} "
        f"puntos de articulación; el puente {E['top_puente'][0]}–{E['top_puente'][1]} separa a "
        f"{E['top_puente'][3]} usuarios y {E['unen']} puentes unen comunidades.",
        f"**descartar y sugerir_nuevas (probabilístico).** Bloom Filter para n = {E['bloom_n']} descartes ({E['bloom_por']} por usuario), p = 1 %: "
        f"m = {E['bloom_m']} bits ({E['bloom_kb']} KB), k = {E['bloom_k']}. Falsos positivos medidos "
        f"{E['fp_med']} contra {E['fp_teo']} teóricos, {E['fn']} falsos negativos. Con 5×10⁷ descartes: set ≈ "
        f"{E['set_gb']} GB contra Bloom {E['bloom_mb']} MB. Un falso positivo solo oculta una sugerencia; en "
        f"«¿son amigos?» declararía amigas a dos personas, por eso ahí usamos el set exacto.",
        f"**separacion a b -v (programación dinámica).** caminos[v] = Σ caminos[u] sobre los predecesores del BFS, "
        f"O(n+m): {E['dp_par'][0]} → {E['dp_par'][1]} tiene {E['dp_saltos']} saltos y {E['dp_cadenas']} cadenas "
        f"mínimas ({E['dp_ms']} ms contra {E['bfs_ms']} ms del BFS simple).",
    ]))

    # 8 -------------------------------------------------------------------------------
    D.append(("h", "8. Limitaciones"))
    D.append(("p", f"K queda fijo tras cargar: si la red cambia mucho, deja de ser la mediana (a cambio, una amistad "
                   f"nueva no altera cadenas ajenas). Con empates el bosque troncal no es único. Las comunidades "
                   f"dependen de la semilla en la periferia ({E['periferia']} usuarios en grupos de menos de 5). "
                   f"El Trie ocupa {trie_mb:.1f} MB contra {bis_mb:.2f} MB del arreglo para bisect "
                   f"({trie_mb / bis_mb:.0f}×). Las constantes de Python pesan: la Skip List supera al AVL y las "
                   f"razones del análisis en §5 varían hasta {max(maxmin('BFS', lin), maxmin('Dijkstra', log), maxmin('Prim', log)):.2f}×."))

    # 9 -------------------------------------------------------------------------------
    D.append(("h", "9. Mapa del temario"))
    D.append(("tabla", ["Tema", "Dónde se usa, o por qué no aplica"], [
        ["Análisis asintótico y empírico", "§4 y §5: complejidad contra razones t/(n+m) medidas"],
        ["Tablas hash", "adyacencia, visitados, contador de sugerencias"],
        ["Heap binario", "Dijkstra y Prim con inserción perezosa"],
        ["Árboles balanceados (AVL)", "ranking con clave (−grado, id)"],
        ["Trie", "búsqueda por prefijo"],
        ["BFS y DFS", "separación, k saltos, conteo de cadenas; Tarjan para puentes"],
        ["Voraces", "Dijkstra y Prim (propiedad del corte)"],
        ["Programación dinámica", "Floyd–Warshall (oráculo de tests), conteo de cadenas mínimas"],
        ["Aleatorizados", "propagación de etiquetas, Skip List"],
        ["Probabilísticos", "Bloom Filter de descartes"],
        ["Union-Find", "Kruskal, oráculo de Prim"],
        ["Clases de problemas (P, NP)", "descartar la suma: camino más largo, NP-difícil"],
        ["Árbol B", "no aplica: índice en disco; reemplazaría al AVL con 10⁸ usuarios en disco"],
        ["k-d tree", "no aplica: rangos en k dimensiones; aquí no hay datos geométricos"],
    ], [6.0, 12.2]))
    return D


# ---------------------------------------------------------------- Word
def construir_docx(D: list) -> None:
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.59), Cm(27.94)            # carta
    for lado in ("left_margin", "right_margin"):
        setattr(sec, lado, Cm(1.7))
    sec.top_margin = sec.bottom_margin = Cm(1.5)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(LETRA)
    rpr = normal.element.get_or_add_rPr()
    fuentes = rpr.find(qn("w:rFonts"))
    if fuentes is None:
        fuentes = OxmlElement("w:rFonts")
        rpr.append(fuentes)
    for atributo in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fuentes.set(qn(atributo), "Calibri")
    pf = normal.paragraph_format
    pf.space_before, pf.space_after, pf.line_spacing = Pt(0), Pt(2), 1.0

    def texto(par, s: str, negrita: bool = False) -> None:
        for i, trozo in enumerate(re.split(r"\*\*", s)):
            if trozo:
                r = par.add_run(trozo)
                r.font.size = Pt(LETRA)
                r.bold = negrita or (i % 2 == 1)

    def margen_celdas(tabla) -> None:
        tblPr = tabla._tbl.tblPr
        mar = OxmlElement("w:tblCellMar")
        for lado, v in (("top", 0), ("bottom", 0), ("left", 55), ("right", 55)):
            e = OxmlElement(f"w:{lado}")
            e.set(qn("w:w"), str(v))
            e.set(qn("w:type"), "dxa")
            mar.append(e)
        tblPr.append(mar)

    for item in D:
        tipo = item[0]
        if tipo == "titulo":
            p = doc.add_paragraph()
            texto(p, item[1], negrita=True)
            p.runs[0].font.size = Pt(14)
        elif tipo == "sub":
            p = doc.add_paragraph()
            texto(p, item[1])
        elif tipo == "h":
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.keep_with_next = True
            texto(p, item[1], negrita=True)
        elif tipo == "p":
            p = doc.add_paragraph()
            p.paragraph_format.alignment = 3                     # justificado
            texto(p, item[1])
        elif tipo == "lista":
            for s in item[1]:
                p = doc.add_paragraph(style="List Bullet")
                p.paragraph_format.space_after = Pt(1)
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.left_indent = Cm(0.5)
                p.paragraph_format.first_line_indent = Cm(-0.35)
                p.paragraph_format.alignment = 3
                texto(p, s)
        elif tipo == "tabla":
            _, cab, filas, anchos = item
            tabla = doc.add_table(rows=1 + len(filas), cols=len(cab))
            tabla.style = "Table Grid"
            tabla.alignment = WD_TABLE_ALIGNMENT.CENTER
            tabla.autofit = False
            margen_celdas(tabla)
            fijo = OxmlElement("w:tblLayout")
            fijo.set(qn("w:type"), "fixed")
            tabla._tbl.tblPr.append(fijo)
            for j, ancho in enumerate(anchos):
                tabla.columns[j].width = Cm(ancho)
            for i, fila in enumerate([cab] + filas):
                for j, valor in enumerate(fila):
                    celda = tabla.cell(i, j)
                    celda.width = Cm(anchos[j])
                    p = celda.paragraphs[0]
                    p.paragraph_format.space_after = Pt(0)
                    texto(p, valor, negrita=(i == 0))
            doc.add_paragraph().paragraph_format.space_after = Pt(0)
            ultimo = doc.paragraphs[-1]
            ultimo.paragraph_format.line_spacing = Pt(4)        # separación mínima tras la tabla
    os.makedirs(SALIDA, exist_ok=True)
    doc.save(DOCX)


# ---------------------------------------------------------------- PDF
def soffice() -> str | None:
    for nombre in ("soffice", "libreoffice"):
        ruta = shutil.which(nombre)
        if ruta:
            return ruta
    for ruta in (r"C:\Program Files\LibreOffice\program\soffice.exe",
                 r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
                 "/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        if os.path.exists(ruta):
            return ruta
    return None


def convertir_pdf() -> bool:
    exe = soffice()
    if exe is None:
        print("No encontré LibreOffice: abre reporte/reporte_tecnico.docx en Word y guárdalo como PDF.")
        return False
    subprocess.run([exe, "--headless", "--convert-to", "pdf", "--outdir", SALIDA, DOCX],
                   check=True, capture_output=True)
    return os.path.exists(PDF)


def paginas_pdf() -> int:
    try:
        from pypdf import PdfReader
        return len(PdfReader(PDF).pages)
    except ImportError:
        with open(PDF, "rb") as f:
            return len(re.findall(rb"/Type\s*/Page(?![s\w])", f.read()))


def letra_minima_pdf() -> float | None:
    try:
        import pdfplumber
    except ImportError:
        return None
    with pdfplumber.open(PDF) as pdf:
        tam = [c["size"] for pag in pdf.pages for c in pag.chars if c["text"].strip()]
    return min(tam) if tam else None


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    tests = correr_tests("--sin-tests" in sys.argv)
    T, cab, P, E = tiempos(), cabecera_tiempos(), pares(), extra()
    G = hechos(os.path.join(RAIZ, "datos", "grande"))
    Pq = hechos(os.path.join(RAIZ, "datos", "pequeno"))
    construir_docx(contenido(T, cab, P, E, G, Pq, tests))
    print(f"Escrito {os.path.relpath(DOCX, RAIZ)}")
    if not convertir_pdf():
        return
    n = paginas_pdf()
    letra = letra_minima_pdf()
    print(f"Escrito {os.path.relpath(PDF, RAIZ)}: {n} páginas"
          + ("" if letra is None else f", letra mínima {letra:.1f} pt"))
    if n > MAX_PAGINAS or (letra is not None and letra < LETRA - 0.05):
        falla(f"el reporte debe medir a lo sumo {MAX_PAGINAS} páginas con letra de {LETRA} pt o más")


if __name__ == "__main__":
    main()
