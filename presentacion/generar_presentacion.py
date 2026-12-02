"""Genera la presentación (fase 9) sin escribir números a mano.

    python presentacion/generar_presentacion.py

1. Corre demo.txt con una copia renombrada de datos/grande desde otro directorio
   (como el día de la presentación) y guarda la salida en resultados/salida_demo_ensayo.txt.
   Falla si aparece un traceback.
2. Toma cada número de resultados/ y de los datos (datos_presentacion.py).
3. Escribe presentacion/diapositivas.pptx (portada + 3 de diseño, con notas del orador),
   presentacion/guion_demo.md y presentacion/banco_preguntas.md a partir de presentacion/plantillas/.

Dependencia solo de este script: pip install python-pptx (el programa sigue siendo solo biblioteca estándar).
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import datos_presentacion as DP     # noqa: E402

from pptx import Presentation                       # noqa: E402
from pptx.chart.data import CategoryChartData       # noqa: E402
from pptx.dml.color import RGBColor                 # noqa: E402
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_MARKER_STYLE   # noqa: E402
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE   # noqa: E402
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN     # noqa: E402
from pptx.util import Inches, Pt                    # noqa: E402

RAIZ = DP.RAIZ
SALIDA_DEMO = os.path.join(RAIZ, "resultados", "salida_demo_ensayo.txt")
PPTX = os.path.join(AQUI, "diapositivas.pptx")
CARPETA_ENSAYO = "sorpresa_ensayo"

# Paleta: tinta verde oscuro (dominante), menta (apoyo), coral (acento)
TINTA = RGBColor(0x1B, 0x3A, 0x34)
MENTA = RGBColor(0xE6, 0xF0, 0xEC)
MENTA_OSC = RGBColor(0x9C, 0xC9, 0xB8)
CORAL = RGBColor(0xD9, 0x48, 0x2B)
GRIS = RGBColor(0x5F, 0x6B, 0x68)
BLANCO = RGBColor(0xFF, 0xFF, 0xFF)
NEGRO = RGBColor(0x1E, 0x24, 0x23)
TITULO, CUERPO = "Cambria", "Calibri"


# ---------------------------------------------------------------- 1. ensayo de la demo
def ensayar_demo() -> dict[str, str]:
    """Copia datos/grande con otro nombre a un directorio temporal y corre demo.txt desde ahí."""
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(RAIZ, "datos", "grande"), os.path.join(tmp, CARPETA_ENSAYO))
        r = subprocess.run([sys.executable, os.path.join(RAIZ, "socialtam.py"), CARPETA_ENSAYO,
                            "--script", os.path.join(RAIZ, "demo.txt")],
                           cwd=tmp, capture_output=True, text=True, encoding="utf-8", errors="replace")
    salida = r.stdout + r.stderr
    if r.returncode != 0 or "Traceback" in salida:
        DP.R.falla(f"demo.txt falló con la copia renombrada (código {r.returncode}):\n{salida[-2000:]}")
    with open(SALIDA_DEMO, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# Generado por presentacion/generar_presentacion.py: socialtam.py {CARPETA_ENSAYO} "
                f"--script demo.txt, corrido desde otro directorio con una copia renombrada de datos/grande\n")
        f.write(salida)
    m = DP.R.buscar(r"semilla 2026\): (\d+) grupos de 5 o más usuarios; periferia: (\d+) usuarios\n"
                    r"Iteraciones: (\d+) .*?Modularidad Q = ([\d.]+)", salida, "la salida de la demo")
    return {"demo_com_grupos": m.group(1), "demo_com_periferia": m.group(2), "demo_com_Q": m.group(4),
            "ensayo_carpeta": f"`{CARPETA_ENSAYO}`"}


# ---------------------------------------------------------------- utilidades de diapositivas
def caja(sl, x, y, w, h, texto="", tam=16, color=NEGRO, negrita=False, fuente=CUERPO, alin=PP_ALIGN.LEFT,
         anclaje=MSO_ANCHOR.TOP, italica=False, nombre=None):
    tb = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if nombre:
        tb.name = nombre
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anclaje
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    parrafos = texto if isinstance(texto, list) else [texto]
    for i, par in enumerate(parrafos):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = alin
        runs = par if isinstance(par, list) else [(par, {})]
        for t, op in runs:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = op.get("fuente", fuente)
            f.size = Pt(op.get("tam", tam))
            f.bold = op.get("negrita", negrita)
            f.italic = op.get("italica", italica)
            f.color.rgb = op.get("color", color)
        if isinstance(par, list) or i < len(parrafos) - 1:
            p.space_after = Pt(op.get("despues", 6) if runs else 6)
    return tb


def rect(sl, x, y, w, h, relleno, redondo=True, nombre=None):
    s = sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if redondo else MSO_SHAPE.RECTANGLE,
                            Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = relleno
    s.line.fill.background()
    s.shadow.inherit = False
    if redondo:
        s.adjustments[0] = 0.08
    if nombre:
        s.name = nombre
    return s


def fondo(sl, color):
    f = sl.background.fill
    f.solid()
    f.fore_color.rgb = color


def titulo(sl, texto, color=TINTA):
    caja(sl, 0.6, 0.45, 12.1, 0.8, texto, tam=34, color=color, negrita=True, fuente=TITULO, nombre="Título")


def pie(sl, texto, num):
    caja(sl, 0.6, 7.0, 11.0, 0.3, texto, tam=10, color=GRIS, nombre="Fuente")
    caja(sl, 12.2, 7.0, 0.5, 0.3, str(num), tam=10, color=GRIS, alin=PP_ALIGN.RIGHT, nombre="Número")


def nodo(sl, x, y, d, color):
    s = sl.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x - d / 2), Inches(y - d / 2), Inches(d), Inches(d))
    s.fill.solid()
    s.fill.fore_color.rgb = color
    s.line.fill.background()
    s.shadow.inherit = False
    return s


def arista(sl, a, b, color, ancho=1.5):
    c = sl.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(a[0]), Inches(a[1]), Inches(b[0]), Inches(b[1]))
    c.line.color.rgb = color
    c.line.width = Pt(ancho)
    return c


def tabla(sl, x, y, w, filas, anchos, tam=12, alto=0.34, resaltar=None, nombre=None):
    """filas[0] es el encabezado. resaltar: índice de fila con fondo menta."""
    t = sl.shapes.add_table(len(filas), len(filas[0]), Inches(x), Inches(y), Inches(w),
                            Inches(alto * len(filas)))
    if nombre:
        t.name = nombre
    tb = t.table
    tb.first_row = True
    for j, a in enumerate(anchos):
        tb.columns[j].width = Inches(a)
    for i, fila in enumerate(filas):
        tb.rows[i].height = Inches(alto)
        for j, val in enumerate(fila):
            c = tb.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.08)
            c.margin_top = c.margin_bottom = Inches(0.03)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid()
            if i == 0:
                c.fill.fore_color.rgb = TINTA
            elif i == resaltar:
                c.fill.fore_color.rgb = MENTA
            else:
                c.fill.fore_color.rgb = BLANCO if i % 2 else RGBColor(0xF5, 0xF8, 0xF7)
            tf = c.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.text = ""
            r = p.add_run()
            r.text = val
            r.font.name = CUERPO
            r.font.size = Pt(tam)
            r.font.bold = i == 0 or (j == 0 and i == resaltar)
            r.font.color.rgb = BLANCO if i == 0 else NEGRO
    return t


def cifra(sl, x, y, w, numero, etiqueta, color=CORAL, tam=40, fondo_=MENTA, alto=1.45, nombre=None):
    rect(sl, x, y, w, alto, fondo_, nombre=nombre)
    caja(sl, x + 0.25, y + 0.15, w - 0.5, 0.7, numero, tam=tam, color=color, negrita=True, fuente=TITULO)
    caja(sl, x + 0.25, y + 0.15 + tam / 72 + 0.12, w - 0.5, alto - tam / 72 - 0.3, etiqueta, tam=13, color=NEGRO)


# ---------------------------------------------------------------- 2. diapositivas
def portada(prs, D):
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    fondo(sl, TINTA)
    caja(sl, 0.7, 1.3, 7.2, 1.1, "SocialTAM", tam=60, color=BLANCO, negrita=True, fuente=TITULO, nombre="Título")
    caja(sl, 0.7, 2.45, 7.0, 0.9, "Motor de consultas sobre una red social universitaria", tam=22,
         color=MENTA_OSC, nombre="Subtítulo")
    caja(sl, 0.7, 3.45, 7.0, 0.8, ["Jorge Ruvalcaba y Ángel Frías",
                                    "Análisis de Algoritmos y Complejidad · 9 de diciembre de 2026"],
         tam=16, color=BLANCO, nombre="Equipo")
    for i, (num, et) in enumerate(((D["n_g"], "usuarios"), (D["m_g"], "amistades"),
                                   (D["tests"], "tests en verde"))):
        x = 0.7 + i * 2.35
        caja(sl, x, 5.0, 2.2, 0.7, num, tam=36, color=BLANCO, negrita=True, fuente=TITULO)
        caja(sl, x, 5.72, 2.2, 0.4, et, tam=14, color=MENTA_OSC)
    # motivo: una red pequeña
    pts = [(9.4, 1.6), (11.6, 1.3), (12.4, 2.9), (10.6, 2.6), (9.0, 3.6), (11.4, 4.2), (10.2, 5.2), (12.3, 5.4),
           (8.6, 5.6)]
    aristas = [(0, 1), (0, 3), (1, 2), (1, 3), (2, 3), (3, 4), (3, 5), (4, 6), (5, 6), (5, 7), (6, 8), (2, 5)]
    for a, b in aristas:
        arista(sl, pts[a], pts[b], MENTA_OSC, 2.25 if (a, b) in ((3, 5), (5, 6)) else 1.25)
    for i, p in enumerate(pts):
        nodo(sl, *p, 0.42 if i == 3 else 0.28, CORAL if i in (3, 5, 6) else MENTA)
    sl.notes_slide.notes_text_frame.text = (
        "Sin diapositiva de agenda: el título se dice en 10 segundos y se pasa a la 2.\n"
        "«Somos Jorge y Ángel. SocialTAM responde 8 consultas sobre una red de "
        f"{D['n_g']} usuarios y {D['m_g']} amistades, en Python con solo la biblioteca estándar; "
        f"{D['tests']} tests contra oráculos de fuerza bruta. 3 minutos de diseño, 4 de demo con su conjunto "
        "sorpresa y 3 de preguntas.»")


def diapo_estructuras(prs, D):
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    fondo(sl, BLANCO)
    titulo(sl, "El grafo y sus estructuras: el temario aplicado")
    # izquierda: representación
    rect(sl, 0.6, 1.5, 4.5, 5.25, MENTA, nombre="Tarjeta representación")
    caja(sl, 0.85, 1.7, 4.0, 0.45, "adj: dict[int, dict[int, int]]", tam=16, negrita=True, color=TINTA,
         fuente="Courier New")
    caja(sl, 0.85, 2.15, 4.0, 0.7, "vecino → interacciones; «¿son amigos?» = v in adj[u], O(1) esperado",
         tam=14, color=NEGRO)
    caja(sl, 0.85, 2.95, 4.0, 0.3, "Contra matriz n×n, medido en grande:", tam=14, color=GRIS)
    for k, (num, et) in enumerate(((f"{D['mem_x']}×", f"menos memoria ({D['mem_dict']} contra {D['mem_mat']} MB)"),
                                   (f"{D['bfs_x']}×", f"BFS más rápido ({D['bfs_dict']} contra {D['bfs_mat']} ms)"))):
        y = 3.35 + k * 1.05
        caja(sl, 0.85, y, 1.45, 0.8, num, tam=40, color=CORAL, negrita=True, fuente=TITULO)
        caja(sl, 2.35, y + 0.12, 2.55, 0.8, et, tam=14, color=NEGRO, anclaje=MSO_ANCHOR.MIDDLE)
    caja(sl, 0.85, 5.55, 4.0, 1.1,
         f"Solo el {D['dens_g']} % de los pares son amigos: la matriz recorre n celdas por vértice, "
         f"O(n²) contra O(n + m).", tam=13, color=GRIS)
    # derecha: mapa del temario
    caja(sl, 5.5, 1.5, 7.2, 0.35, "Mapa del temario", tam=18, negrita=True, color=TINTA)
    filas = [["Tema", "Dónde se usa"],
             ["Tablas hash (dict, set)", "adyacencia, visitados, contador de sugerencias"],
             ["Heap binario (heapq)", "Dijkstra y Prim, con inserción perezosa"],
             ["Árbol balanceado: AVL propio", "ranking con clave (−grado, id)"],
             ["Trie propio", "búsqueda por prefijo, O(p + r)"],
             ["BFS y DFS iterativos", "separación, k saltos, Tarjan (puentes)"],
             ["Voraces", "Dijkstra (−ln p) y Prim máximo (propiedad del corte)"],
             ["Programación dinámica", "conteo de cadenas mínimas; Floyd–Warshall en tests"],
             ["Aleatorizados", "comunidades (propagación de etiquetas), Skip List"],
             ["Probabilísticos", "Bloom Filter de sugerencias descartadas"],
             ["Clases de problemas", "por qué no sumar: camino más largo, NP-difícil"],
             ["No aplican", "Árbol B (índices en disco); k-d tree (sin datos geométricos)"]]
    tabla(sl, 5.5, 1.95, 7.2, filas, [2.55, 4.65], tam=12, alto=0.4, nombre="Mapa del temario")
    pie(sl, "Fuente: resultados/tiempos.md (§2, adyacencia), generado por bench.py", 2)
    sl.notes_slide.notes_text_frame.text = (
        "≈ 1 minuto (Ángel).\n"
        "«El grafo es un diccionario de diccionarios: para cada usuario, sus amigos y las interacciones. "
        f"En grande solo el {D['dens_g']} % de los pares son amigos, así que una matriz desperdicia casi todo: "
        f"medimos {D['mem_x']} veces más memoria y un BFS {D['bfs_x']} veces más lento, porque cada vértice recorre "
        "n celdas.\n"
        "A la derecha, el temario: cada tema tiene un lugar. Hash en la adyacencia; heap en Dijkstra y Prim, con "
        "inserción perezosa porque heapq no tiene decrease-key; AVL para el ranking; Trie para el prefijo; "
        "BFS y DFS iterativos porque grande ya tiene una cadena de "
        f"{D['cad_saltos']} saltos y la recursión de Python se corta en 1000. "
        "Lo aleatorizado, lo probabilístico y la programación dinámica van en el extra. Árbol B y k-d tree no "
        "aplican, y sabemos por qué.»\n"
        "Si preguntan: banco 1–7, 32–33.")


def diapo_solidez(prs, D):
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    fondo(sl, BLANCO)
    titulo(sl, "Cadena más sólida: producto de probabilidades")
    rect(sl, 0.6, 1.5, 6.6, 2.0, TINTA, nombre="Tarjeta fórmula")
    caja(sl, 0.9, 1.65, 6.1, 0.6, "p(e) = (w+1) / (w+1+K)     solidez = Π p(e)", tam=20,
         color=BLANCO, negrita=True, fuente=TITULO)
    caja(sl, 0.9, 2.3, 6.1, 1.15,
         [f"K = mediana de interacciones, fija al cargar (K = {D['K_g']} en grande). Π p = probabilidad de que "
          f"la presentación llegue. Una amistad con 0 vale {D['p0']}: penalizada, no inexistente.",
          "max Π p  ⇔  min Σ −ln p, con costos > 0  ⇒  Dijkstra, O((n + m) log n)"],
         tam=14, color=MENTA)
    caja(sl, 0.6, 3.75, 6.6, 0.35, "Tres criterios, tres cadenas (pequeño, 1 → 4)", tam=16, negrita=True,
         color=TINTA)
    filas = [["Criterio", "Cadena", "Saltos", "Π p"],
             ["Π p (nuestro)", D["p14_producto_cad"], D["p14_producto_saltos"], D["p14_producto_prod"]],
             ["Cuello máx-mín", D["p14_cuello_cad"], D["p14_cuello_saltos"], D["p14_cuello_prod"]],
             ["Menos saltos", D["p14_saltos_cad"], D["p14_saltos_saltos"], D["p14_saltos_prod"]]]
    tabla(sl, 0.6, 4.2, 6.6, filas, [1.65, 3.25, 0.8, 0.9], tam=13, alto=0.42, resaltar=1, nombre="Criterios")
    caja(sl, 0.6, 6.0, 6.6, 0.85,
         [[("Descartadas. ", {"negrita": True, "color": TINTA}),
           ("Suma de interacciones: camino más largo, NP-difícil. Máx-mín: depende de una sola amistad.", {})]],
         tam=14)
    cifra(sl, 7.7, 1.5, 5.0, f"{D['expK_max_cambian']} de {D['expK_no_usan']}",
          f"cadenas que no usan una amistad nueva cambiaron con K = máximo; con K = mediana fija, "
          f"{D['expK_med_cambian']}.", alto=1.75, nombre="Experimento K")
    cifra(sl, 7.7, 3.5, 5.0, f"{D['pares_mas_saltos']} de {D['pares_conectados']}",
          "pares de pequeño cuya cadena más sólida es más larga que la más corta.", alto=1.5,
          nombre="Más saltos")
    cifra(sl, 7.7, 5.25, 5.0, f"{D['p60_2']} > {D['p0']}",
          "dos amistades de 60 superan a una de 0: la cadena larga gana si es fuerte.", alto=1.5,
          color=TINTA, nombre="Larga gana")
    pie(sl, "Fuentes: resultados/pares_pequeno.txt y resultados/tiempos.md (§4, experimento de K)", 3)
    sl.notes_slide.notes_text_frame.text = (
        "≈ 1 minuto (Jorge).\n"
        "«Cada amistad es la probabilidad de que un amigo reenvíe la presentación: (w+1)/(w+1+K), con K la mediana. "
        "La solidez es el producto: toda amistad cuenta y una débil hunde la cadena. Maximizar el producto es "
        "minimizar la suma de −ln p; como p < 1 los costos son positivos y Dijkstra es correcto.\n"
        f"La tabla: para 1 → 4 los tres criterios eligen cadenas distintas; nosotros {D['p14_producto_saltos']} saltos "
        f"con {D['p14_producto_prod']}, el cuello {D['p14_cuello_saltos']} saltos, el más corto {D['p14_saltos_saltos']}.\n"
        "¿Por qué K fija? Agregamos una amistad de "
        f"{D['expK_max_despues']} interacciones: con K = máximo cambiaron {D['expK_max_cambian']} de "
        f"{D['expK_no_usan']} cadenas que ni la usan; con la mediana fija, {D['expK_med_cambian']}. "
        "Sumar interacciones es el camino más largo, NP-difícil.»\n"
        "Si preguntan: banco 12–20 y 24.")


def diapo_complejidad(prs, D):
    sl = prs.slides.add_slide(prs.slide_layouts[6])
    fondo(sl, BLANCO)
    titulo(sl, "Complejidad contra tiempos medidos")
    filas = [["Operación", "Nuestra", "Alternativa", "ms"],
             ["separacion", "BFS, O(n+m)", "Floyd–Warshall, O(n³)", D["t_sep"]],
             ["solida", "Dijkstra, O((n+m) log n)", "enumerar caminos", D["t_solida"]],
             ["troncal", "Prim, O(m log m)", "Kruskal, O(m log m)", D["t_troncal"]],
             ["sugerir (hub)", "contador hash", "fila de A², O(n²)", D["t_sug_hub"]],
             ["buscar «mar»", "Trie, O(p + r)", "lineal, O(n·p)", D["t_mar"]],
             ["ranking top 10", "AVL, O(log n + k)", "reordenar, O(n log n)", D["t_rank10"]],
             ["agregar", "dict + AVL, O(log n)", "heap: no borra claves", D["t_agregar"]]]
    tabla(sl, 0.6, 1.5, 6.6, filas, [1.55, 2.25, 2.1, 0.7], tam=13, alto=0.47, nombre="Complejidad")
    rect(sl, 0.6, 5.55, 6.6, 1.15, MENTA, nombre="Tarjeta AVL")
    caja(sl, 0.85, 5.68, 6.1, 0.95,
         [[("Skip List más rápida, AVL elegido. ", {"negrita": True, "color": TINTA}),
           (f"Cambiar un grado: Skip List {D['skip_cambio']} ms, AVL {D['avl_cambio']} ms (constantes de Python). "
            "El AVL garantiza O(log n) en el peor caso; la Skip List, solo esperado.", {})]], tam=14)
    # gráfica: razón del análisis normalizada a N = 750
    Ns = (750, 1500, 2250, 3000)
    cd = CategoryChartData()
    cd.categories = [f"{n:,}" for n in Ns]
    for alg, razon, nom in (("BFS", "lin", "BFS"), ("Dijkstra", "log", "Dijkstra"), ("Prim", "log", "Prim")):
        base = float(D[f"esc_{alg}_750_{razon}"])
        cd.add_series(nom, [round(float(D[f"esc_{alg}_{n}_{razon}"]) / base, 2) for n in Ns])
    gx, gy, gw, gh = 7.6, 1.5, 5.1, 3.55
    ch = sl.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(gx), Inches(gy), Inches(gw), Inches(gh), cd).chart
    ch.has_title = True
    ch.chart_title.text_frame.text = "Tiempo ÷ predicción del análisis (N = 750 → 1)"
    tr = ch.chart_title.text_frame.paragraphs[0].runs[0].font
    tr.size, tr.bold, tr.name, tr.color.rgb = Pt(14), True, CUERPO, TINTA
    ch.has_legend = True
    ch.legend.position = XL_LEGEND_POSITION.BOTTOM
    ch.legend.include_in_layout = False
    ch.legend.font.size = Pt(11)
    ch.legend.font.name = CUERPO
    va = ch.value_axis
    va.minimum_scale, va.maximum_scale, va.major_unit = 0.5, 1.5, 0.25
    va.tick_labels.font.size = Pt(11)
    va.tick_labels.font.color.rgb = GRIS
    va.major_gridlines.format.line.color.rgb = RGBColor(0xDD, 0xE3, 0xE1)
    va.format.line.fill.background()
    ca = ch.category_axis
    ca.tick_labels.font.size = Pt(11)
    ca.tick_labels.font.color.rgb = GRIS
    ca.has_title = True
    ca.axis_title.text_frame.text = "usuarios en el subgrafo (N)"
    at = ca.axis_title.text_frame.paragraphs[0].runs[0].font
    at.size, at.bold, at.color.rgb = Pt(11), False, GRIS
    for s, col in zip(ch.plots[0].series, (TINTA, CORAL, MENTA_OSC)):
        s.format.line.color.rgb = col
        s.format.line.width = Pt(2.5)
        s.smooth = False
        s.marker.style = XL_MARKER_STYLE.CIRCLE
        s.marker.size = 7
        s.marker.format.fill.solid()
        s.marker.format.fill.fore_color.rgb = col
        s.marker.format.line.color.rgb = col
    caja(sl, gx, 5.2, gw, 1.6,
         [f"Predicción: n + m para BFS, (n + m) log n para Dijkstra y Prim. "
          f"Cerca de 1 = el análisis explica el tiempo. BFS varía {D['esc_BFS_lin_x']}× y Prim "
          f"{D['esc_Prim_log_x']}×.",
          f"Dijkstra: n + m crece {D['esc_nm_x']}× pero log₂ n solo {D['esc_log_x']}×; en este rango el log n "
          "no se distingue del ruido."], tam=13, color=NEGRO)
    pie(sl, f"Fuente: resultados/tiempos.md, mediana en «grande» (n = {D['n_g']}, m = {D['m_g']}), "
            f"Python {D['python']}", 4)
    sl.notes_slide.notes_text_frame.text = (
        "≈ 1 minuto (Jorge).\n"
        "«Cada operación contra su alternativa, con la mediana medida en grande. Todo está por debajo de "
        f"{D['t_troncal']} ms.\n"
        "La gráfica es el contraste: medimos BFS, Dijkstra y Prim en subgrafos de 750 a 3000 usuarios y dividimos "
        "el tiempo entre lo que predice el análisis. Si la línea es plana, el análisis explica el tiempo. "
        f"BFS y Prim confirman. En Dijkstra somos honestos: log₂ n solo crece {D['esc_log_x']}× en ese rango y no "
        "se distingue del ruido.\n"
        f"Y un resultado que no esperábamos: la Skip List fue más rápida que el AVL ({D['skip_cambio']} contra "
        f"{D['avl_cambio']} ms). Nos quedamos con el AVL porque garantiza el peor caso. Pasamos a la demo.»\n"
        "Si preguntan: banco 23, 25–31.")


def construir_pptx(D):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    prs.core_properties.title = "SocialTAM: diseño"
    prs.core_properties.author = "Jorge Ruvalcaba y Ángel Frías"
    portada(prs, D)
    diapo_estructuras(prs, D)
    diapo_solidez(prs, D)
    diapo_complejidad(prs, D)
    prs.save(PPTX)


# ---------------------------------------------------------------- main
def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    D = DP.datos()
    D.update(ensayar_demo())
    print(f"Escrito {os.path.relpath(SALIDA_DEMO, RAIZ)} (demo con copia renombrada, sin tracebacks)")
    construir_pptx(D)
    print(f"Escrito {os.path.relpath(PPTX, RAIZ)}")
    for nombre in ("guion_demo.md", "banco_preguntas.md"):
        with open(os.path.join(AQUI, "plantillas", nombre), encoding="utf-8") as f:
            texto = DP.rellenar(f.read(), D)
        with open(os.path.join(AQUI, nombre), "w", encoding="utf-8", newline="\n") as f:
            f.write(texto)
        print(f"Escrito presentacion/{nombre}")
    n = len(re.findall(r"^\*\*\d+\. ", open(os.path.join(AQUI, "banco_preguntas.md"), encoding="utf-8").read(), re.M))
    print(f"Banco: {n} preguntas")


if __name__ == "__main__":
    main()
