"""Fase 3: cadena más sólida (Dijkstra) y red troncal (Prim) contra oráculos de fuerza bruta."""
from __future__ import annotations

import csv
import math
import os
import random
import tempfile
import unittest

import socialtam
from busqueda import grados_separacion
from carga import DatosCrudos, Usuario, leer_carpeta
from grafo import Grafo
from solidez import cadena_mas_solida, costo, probabilidad, solidez_de
from troncal import red_troncal
from tests import apoyo


# ---------- oráculos ----------
def caminos_simples(g: Grafo, a: int, b: int) -> list[list[int]]:
    """Todos los caminos simples a → b, con DFS de pila explícita. Exponencial: solo grafos chicos."""
    if a == b:
        return [[a]]
    caminos, pila = [], [[a]]
    while pila:
        c = pila.pop()
        for v in g.adj[c[-1]]:
            if v == b:
                caminos.append(c + [v])
            elif v not in c:
                pila.append(c + [v])
    return caminos


def kruskal(g: Grafo) -> tuple[int, list[tuple[int, int, int]], int]:
    """Bosque de peso máximo con Kruskal + Union-Find: (peso, amistades, componentes).

    Ordena las amistades de mayor a menor y toma cada una si une dos conjuntos
    distintos. Union-Find con compresión de caminos y unión por rango: casi O(1)
    amortizado por operación, O(m log m) en total por el ordenamiento.
    """
    padre = {u: u for u in g.adj}
    rango = {u: 0 for u in g.adj}

    def raiz(x: int) -> int:
        r = x
        while padre[r] != r:
            r = padre[r]
        while padre[x] != r:                 # compresión de caminos
            padre[x], x = r, padre[x]
        return r

    elegidas = []
    for a, b, w in sorted(g.amistades(), key=lambda e: -e[2]):
        ra, rb = raiz(a), raiz(b)
        if ra == rb:
            continue
        if rango[ra] < rango[rb]:
            ra, rb = rb, ra
        padre[rb] = ra
        rango[ra] += rango[ra] == rango[rb]
        elegidas.append((a, b, w))
    return sum(w for *_, w in elegidas), elegidas, len({raiz(u) for u in g.adj})


def grafo_aleatorio(rnd: random.Random, n: int, p: float, wmax: int = 100) -> Grafo:
    """Grafo G(n, p) con ids no consecutivos y pesos 0..wmax."""
    ids = rnd.sample(range(1, 10**6), n)
    usuarios = {u: Usuario(u, f"U{u}", "", "") for u in ids}
    amistades = [(a, b, rnd.randint(0, wmax)) for i, a in enumerate(ids) for b in ids[i + 1:]
                 if rnd.random() < p]
    return Grafo(DatosCrudos(usuarios, amistades))


def grafo_filas_invertidas(carpeta: str) -> Grafo:
    """Mismo conjunto con las filas de amistades en orden inverso y cada par volteado."""
    d = leer_carpeta(carpeta)
    d.amistades = [(b, a, w) for a, b, w in reversed(d.amistades)]
    return Grafo(d)


def es_cadena_valida(g: Grafo, c: list[int], a: int, b: int) -> bool:
    return (c[0] == a and c[-1] == b and len(set(c)) == len(c)
            and all(y in g.adj[x] for x, y in zip(c, c[1:])))


# ---------- 3.2 Dijkstra contra enumeración ----------
class SolidaContraEnumeracion(unittest.TestCase):
    def comparar(self, g: Grafo) -> None:
        for a in g.adj:
            # Una sola enumeración desde a: todas las cadenas simples a → b, para todo b.
            por_destino: dict[int, list[list[int]]] = {}
            pila = [[a]]
            while pila:
                c = pila.pop()
                por_destino.setdefault(c[-1], []).append(c)
                for v in g.adj[c[-1]]:
                    if v not in c:
                        pila.append(c + [v])
            for b in g.adj:
                caminos = por_destino.get(b, [])
                r = cadena_mas_solida(g, a, b)
                if not caminos:
                    self.assertIsNone(r, (a, b))
                    continue
                s, c = r
                self.assertTrue(es_cadena_valida(g, c, a, b), (a, b, c))
                self.assertEqual(s, solidez_de(g, c))
                valores = [(solidez_de(g, x), len(x)) for x in caminos]
                mejor = max(v for v, _ in valores)
                self.assertTrue(math.isclose(s, mejor, rel_tol=1e-12), (a, b, s, mejor))
                # Desempate: entre las cadenas óptimas, la de menos saltos.
                self.assertEqual(len(c), min(n for v, n in valores if math.isclose(v, mejor, rel_tol=1e-12)))

    def test_200_grafos_aleatorios_hasta_9_nodos(self):
        rnd = random.Random(2026)
        for _ in range(200):
            self.comparar(grafo_aleatorio(rnd, rnd.randint(1, 9), rnd.choice([0.2, 0.35, 0.5, 0.65])))

    def test_empates_de_solidez_eligen_menos_saltos(self):
        # Pesos 0 o 1 generan muchas cadenas de igual solidez.
        rnd = random.Random(2026)
        for _ in range(100):
            g = grafo_aleatorio(rnd, rnd.randint(2, 8), 0.45, wmax=rnd.choice([0, 1]))
            self.comparar(g)

    def test_pequeno_contra_bellman_ford(self):
        # Oráculo independiente: Bellman–Ford con los mismos costos −ln p, O(n·m) por fuente.
        g = apoyo.pequeno()
        for a in g.adj:
            d = {u: math.inf for u in g.adj}
            d[a] = 0.0
            for _ in range(g.n - 1):
                for x, y, w in g.amistades():
                    for u, v in ((x, y), (y, x)):
                        if d[u] + costo(w, g.K) < d[v]:
                            d[v] = d[u] + costo(w, g.K)
            for b in g.adj:
                r = cadena_mas_solida(g, a, b)
                if d[b] == math.inf:
                    self.assertIsNone(r)
                else:
                    self.assertTrue(math.isclose(r[0], math.exp(-d[b]), rel_tol=1e-12), (a, b))


class SolidaPropiedades(unittest.TestCase):
    def setUp(self):
        self.g = apoyo.pequeno()

    def test_probabilidad_ejemplos_de_las_instrucciones(self):
        self.assertAlmostEqual(probabilidad(0, 19), 0.05)
        self.assertAlmostEqual(probabilidad(60, 19), 0.7625)
        self.assertAlmostEqual(probabilidad(18, 19), 0.5)          # amistad típica (w + 1 = K)
        for w in (0, 1, 19, 10**6):
            p = probabilidad(w, 19)
            self.assertTrue(0 < p < 1)
            self.assertGreater(costo(w, 19), 0)                     # Dijkstra exige costos ≥ 0
            self.assertAlmostEqual(costo(w, 19), -math.log(p))

    def test_mismo_usuario(self):
        for u in self.g.adj:
            self.assertEqual(cadena_mas_solida(self.g, u, u), (1.0, [u]))

    def test_aislado_y_componentes_distintas(self):
        comps = self.g.componentes()
        for a in comps[0]:
            self.assertIsNone(cadena_mas_solida(self.g, a, 11))
            self.assertIsNone(cadena_mas_solida(self.g, 11, a))
            for b in comps[1]:
                self.assertIsNone(cadena_mas_solida(self.g, a, b))

    def test_solidez_en_intervalo_y_simetrica(self):
        for a in self.g.adj:
            for b in self.g.adj:
                r = cadena_mas_solida(self.g, a, b)
                self.assertEqual(r is None, grados_separacion(self.g, a, b) is None)
                if r is not None:
                    self.assertTrue(0 < r[0] <= 1)
                    self.assertTrue(math.isclose(r[0], cadena_mas_solida(self.g, b, a)[0], rel_tol=1e-12))
                    # nunca peor que el camino de una sola amistad
                    if b in self.g.adj[a]:
                        self.assertGreaterEqual(r[0], probabilidad(self.g.adj[a][b], self.g.K) * (1 - 1e-12))

    def test_ids_invalidos(self):
        for a, b in ((1, 999), (999, 1), (0, 1), ("1", 2), (1, 2.0), (True, 2), (None, 1)):
            with self.assertRaises(ValueError, msg=(a, b)):
                cadena_mas_solida(self.g, a, b)

    def test_no_depende_del_orden_de_las_filas(self):
        g2 = grafo_filas_invertidas(apoyo.PEQUENO)
        for a in self.g.adj:
            for b in self.g.adj:
                self.assertEqual(cadena_mas_solida(self.g, a, b), cadena_mas_solida(g2, a, b), (a, b))


class SolidaParesDelReporte(unittest.TestCase):
    """Pares de pequeño citados en el reporte (los genera analisis/pares_reporte.py)."""

    def setUp(self):
        self.g = apoyo.pequeno()

    def test_K_de_pequeno(self):
        self.assertEqual(self.g.K, 20)

    def test_15_24(self):
        s, c = cadena_mas_solida(self.g, 15, 24)
        self.assertEqual(c, [15, 12, 26, 28, 1, 23, 27, 24])
        self.assertEqual(round(s, 4), 0.0125)
        self.assertEqual(grados_separacion(self.g, 15, 24), 6)
        self.assertEqual(round(solidez_de(self.g, [15, 12, 26, 28, 1, 19, 24]), 4), 0.0045)

    def test_19_29_mas_saltos_que_el_camino_mas_corto(self):
        s, c = cadena_mas_solida(self.g, 19, 29)
        self.assertEqual(c, [19, 17, 27, 8, 30, 29])
        self.assertEqual(grados_separacion(self.g, 19, 29), 2)
        self.assertGreater(s, solidez_de(self.g, [19, 1, 29]) * 2.9)     # 0.0897 contra 0.0301

    def test_1_4_tres_criterios_distintos(self):
        s, c = cadena_mas_solida(self.g, 1, 4)
        self.assertEqual(c, [1, 28, 2, 17, 4])
        self.assertEqual(round(s, 4), 0.0885)
        self.assertEqual(grados_separacion(self.g, 1, 4), 2)
        cuello = lambda x: min(self.g.adj[u][v] for u, v in zip(x, x[1:]))
        # Mejor cuello posible: el mayor t tal que 1 y 4 siguen conectados usando
        # solo amistades con ≥ t interacciones (sin enumerar caminos: pequeño tiene demasiados).
        def conectados(t: int) -> bool:
            h = Grafo(DatosCrudos(self.g.usuarios, [e for e in self.g.amistades() if e[2] >= t]))
            return grados_separacion(h, 1, 4) is not None
        mejor_cuello = max(t for t in range(0, 101) if conectados(t))
        self.assertEqual(mejor_cuello, 11)
        self.assertEqual(cuello(c), 6)                                      # el producto no es máx-mín
        # Las cadenas de 2 saltos son 1-x-4 con x amigo común: ninguna llega a 11.
        cortos = [[1, x, 4] for x in self.g.adj[1] if x in self.g.adj[4]]
        self.assertTrue(cortos)
        self.assertLess(max(cuello(x) for x in cortos), mejor_cuello)


class SolidaGrande(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = apoyo.grande()

    def test_K_es_la_mediana(self):
        self.assertEqual(self.g.K, 19)

    def test_ceros_puente_no_desconectan(self):
        g = apoyo.cargar_nuevo(apoyo.GRANDE)
        ceros = [(a, b) for a, b, w in g.amistades() if w == 0]
        self.assertEqual(len(ceros), 387)
        puentes = []
        for a, b in ceros:
            w = g.eliminar_amistad(a, b)
            if grados_separacion(g, a, b) is None:
                puentes.append((a, b))
            g.agregar_amistad(a, b, w)
        self.assertEqual(len(puentes), 5)
        for a, b in puentes:
            s, c = cadena_mas_solida(g, a, b)
            self.assertEqual(c, [a, b])                     # la única cadena usa la amistad con 0
            self.assertAlmostEqual(s, 1 / (1 + g.K))

    def test_K_fijo_amistad_nueva_no_cambia_cadenas_que_no_la_usan(self):
        g = apoyo.cargar_nuevo(apoyo.GRANDE)
        comp = g.componentes()[0]
        rnd = random.Random(2026)
        pares = [tuple(rnd.sample(comp, 2)) for _ in range(400)]
        antes = {p: cadena_mas_solida(g, *p) for p in pares}
        K = g.K
        self.assertFalse(g.son_amigos(2967, 151))
        g.agregar_amistad(2967, 151, 2000)
        self.assertEqual(g.K, K)
        sin_usarla = 0
        for p in pares:
            s, c = cadena_mas_solida(g, *p)
            usa = any({x, y} == {2967, 151} for x, y in zip(c, c[1:]))
            if not usa:
                sin_usarla += 1
                self.assertEqual((s, c), antes[p], p)
            else:
                self.assertGreaterEqual(s, antes[p][0])
        self.assertGreater(sin_usarla, 0)
        g.eliminar_amistad(2967, 151)
        self.assertEqual({p: cadena_mas_solida(g, *p) for p in pares}, antes)


# ---------- 3.3 Prim contra Kruskal + Union-Find ----------
class TroncalContraKruskal(unittest.TestCase):
    def comparar(self, g: Grafo) -> None:
        t = red_troncal(g)
        peso, elegidas, comps = kruskal(g)
        self.assertEqual(t.peso_total, peso)
        self.assertEqual(t.peso_total, sum(w for *_, w in t.amistades))
        self.assertEqual(len(t.amistades), g.n - comps)
        self.assertEqual(t.arboles, comps)
        self.assertEqual(t.arboles, len(g.componentes()))
        # Es un bosque generador: amistades reales, sin ciclos, mismas componentes que la red.
        h = Grafo(DatosCrudos(g.usuarios, [(a, b, w) for a, b, w in t.amistades]))
        for a, b, w in t.amistades:
            self.assertLess(a, b)
            self.assertEqual(g.adj[a][b], w)
        self.assertEqual(h.componentes(), g.componentes())
        self.assertEqual(t.amistades, sorted(t.amistades))

    def test_pequeno(self):
        g = apoyo.pequeno()
        self.comparar(g)
        t = red_troncal(g)
        self.assertEqual((t.peso_total, len(t.amistades), t.arboles), (929, 27, 3))

    def test_grande(self):
        g = apoyo.grande()
        self.comparar(g)
        t = red_troncal(g)
        self.assertEqual((t.peso_total, len(t.amistades), t.arboles), (172175, 2997, 3))

    def test_200_grafos_aleatorios(self):
        rnd = random.Random(2026)
        for _ in range(200):
            self.comparar(grafo_aleatorio(rnd, rnd.randint(0, 25), rnd.choice([0.05, 0.15, 0.3, 0.7]),
                                          wmax=rnd.choice([0, 3, 100])))

    def test_camino_en_el_bosque_es_maxmin(self):
        # Propiedad usada en el reporte: el camino entre a y b dentro del bosque de
        # peso máximo maximiza la amistad más débil (cuello de botella).
        rnd = random.Random(2026)
        for _ in range(100):
            g = grafo_aleatorio(rnd, rnd.randint(2, 8), rnd.choice([0.3, 0.6, 0.9]))
            bosque = Grafo(DatosCrudos(g.usuarios, red_troncal(g).amistades))
            for a in g.adj:
                for b in g.adj:
                    if a == b or not caminos_simples(g, a, b):
                        continue
                    (c,) = caminos_simples(bosque, a, b)            # en un árbol el camino es único
                    cuello = lambda x: min(g.adj[u][v] for u, v in zip(x, x[1:]))
                    self.assertEqual(cuello(c), max(cuello(x) for x in caminos_simples(g, a, b)))

    def test_sin_amistades(self):
        usuarios = {i: Usuario(i, f"U{i}", "", "") for i in (5, 9, 100)}
        t = red_troncal(Grafo(DatosCrudos(usuarios, [])))
        self.assertEqual((t.peso_total, t.amistades, t.arboles), (0, [], 3))
        self.assertEqual(red_troncal(Grafo(DatosCrudos({}, []))).arboles, 0)

    def test_no_depende_del_orden_de_las_filas(self):
        for carpeta in (apoyo.PEQUENO, apoyo.GRANDE):
            self.assertEqual(red_troncal(grafo_filas_invertidas(carpeta)),
                             red_troncal(apoyo.cargar_nuevo(carpeta)))

    def test_refleja_agregar_y_eliminar(self):
        g = apoyo.cargar_nuevo(apoyo.PEQUENO)
        antes = red_troncal(g)
        g.agregar_amistad(27, 11, 5)                 # el aislado se une: un árbol menos
        t = red_troncal(g)
        self.assertEqual((t.peso_total, len(t.amistades), t.arboles), (934, 28, 2))
        self.assertIn((11, 27, 5), t.amistades)
        g.eliminar_amistad(27, 11)
        self.assertEqual(red_troncal(g), antes)
        w = g.eliminar_amistad(12, 18)               # puente con 0 interacciones
        self.assertEqual(w, 0)
        t = red_troncal(g)
        self.assertEqual((t.peso_total, len(t.amistades), t.arboles), (929, 26, 4))
        g.agregar_amistad(12, 18, 0)
        self.assertEqual(red_troncal(g), antes)


# ---------- CLI ----------
class ComandosCLIFase3(unittest.TestCase):
    def setUp(self):
        self.g = apoyo.pequeno()

    def e(self, linea: str) -> str:
        return socialtam.ejecutar(self.g, linea)

    def test_solida(self):
        self.assertEqual(self.e("solida 15 24"), "Cadena más sólida entre 15 y 24: solidez 0.0125, 7 saltos\n"
                                                  "[15, 12, 26, 28, 1, 23, 27, 24]")
        self.assertEqual(self.e("solida 1 11"), "Cadena más sólida entre 1 y 11: sin camino")
        self.assertEqual(self.e("solida 5 5"), "Cadena más sólida entre 5 y 5: solidez 1.0000, 0 saltos\n[5]")
        v = self.e("solida 15 24 -v").splitlines()
        self.assertEqual(len(v), 2 + 7)
        self.assertIn("Natalia Herrera Sánchez", v[2])
        self.assertIn("33 interacciones, p = 0.6296", v[2])
        self.assertEqual(self.e("solida -v 15 24"), self.e("solida 15 24 -v"))

    def test_troncal(self):
        salida = self.e("troncal").splitlines()
        self.assertEqual(salida[0], "Red troncal: peso total 929, 27 amistades, 3 árboles")
        self.assertEqual(len(salida), 2 + 27)
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "t.csv")
            self.assertTrue(self.e(f"troncal --archivo {ruta}").endswith(f"Lista completa guardada en {ruta}"))
            with open(os.path.join(d, "t.csv"), encoding="utf-8", newline="") as f:
                filas = list(csv.reader(f))
            self.assertEqual(filas[0], ["usuario_a", "usuario_b", "interacciones_mes"])
            self.assertEqual([tuple(map(int, r)) for r in filas[1:]], red_troncal(self.g).amistades)

    def test_troncal_grande_recorta_lo_mostrado(self):
        salida = socialtam.ejecutar(apoyo.grande(), "troncal").splitlines()
        self.assertEqual(salida[0], "Red troncal: peso total 172,175, 2,997 amistades, 3 árboles")
        self.assertIn("usa «troncal --archivo ruta»", salida[-1])

    def test_entradas_invalidas_nunca_truenan(self):
        malas = ["solida", "solida 1", "solida 1 2 3", "solida a b", "solida 1 999", "solida 1 2 -x",
                 "troncal x", "troncal --archivo", "troncal --archivo a b",
                 "troncal --archivo /no/existe/dir/t.csv"]
        for linea in malas:
            salida = self.e(linea)
            self.assertTrue(salida.startswith("Error"), (linea, salida))


if __name__ == "__main__":
    unittest.main()
