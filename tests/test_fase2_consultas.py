"""Fase 2: grados de separación, k saltos y sugerencias contra oráculos de fuerza bruta."""
from __future__ import annotations

import os
import random
import subprocess
import sys
import unittest

import socialtam
from busqueda import grados_separacion, usuarios_a_k_saltos
from carga import DatosCrudos, Usuario
from grafo import Grafo
from sugerencias import sugerir_amigos
from tests import apoyo

INF = float("inf")


# ---------- oráculos ----------
def floyd_warshall(g: Grafo) -> dict[int, dict[int, float]]:
    """Distancias en saltos entre todos los pares, O(n³). Independiente del BFS.

    Programación dinámica: d_k[i][j] = min(d_{k-1}[i][j], d_{k-1}[i][k] + d_{k-1}[k][j]).
    """
    ids = sorted(g.adj)
    d = {i: {j: (0 if i == j else 1 if j in g.adj[i] else INF) for j in ids} for i in ids}
    for k in ids:
        dk = d[k]
        for i in ids:
            dik = d[i][k]
            if dik == INF:
                continue
            di = d[i]
            for j in ids:
                if dik + dk[j] < di[j]:
                    di[j] = dik + dk[j]
    return d


def sugerencias_fuerza_bruta(g: Grafo, u: int) -> list[tuple[int, int]]:
    """Recorre todos los usuarios w y cuenta |N(u) ∩ N(w)| con intersección de conjuntos. O(n·grado)."""
    nu = set(g.adj[u])
    pares = []
    for w in g.adj:
        if w == u or w in nu:
            continue
        comunes = len(nu & set(g.adj[w]))
        if comunes > 0:
            pares.append((w, comunes))
    pares.sort(key=lambda p: (-p[1], p[0]))
    return pares


def grafo_aleatorio(rnd: random.Random, n: int, p: float) -> Grafo:
    """Grafo G(n, p) con ids no consecutivos (muestreados de 1..10⁶)."""
    ids = rnd.sample(range(1, 10**6), n)
    usuarios = {u: Usuario(u, f"U{u}", "", "") for u in ids}
    amistades = [(a, b, rnd.randint(0, 100)) for i, a in enumerate(ids) for b in ids[i + 1:]
                 if rnd.random() < p]
    return Grafo(DatosCrudos(usuarios, amistades))


# ---------- 3.1 contra Floyd–Warshall ----------
class SeparacionYKSaltosContraFloydWarshall(unittest.TestCase):
    def comparar(self, g: Grafo) -> None:
        d = floyd_warshall(g)
        ids = sorted(g.adj)
        for a in ids:
            for b in ids:
                esperado = None if d[a][b] == INF else d[a][b]
                self.assertEqual(grados_separacion(g, a, b), esperado, (a, b))
            # k desde 0 hasta n + 1: cubre k = 0, k intermedios y k ≥ n
            for k in range(len(ids) + 2):
                esperado = [v for v in ids if v != a and d[a][v] <= k]
                self.assertEqual(usuarios_a_k_saltos(g, a, k), esperado, (a, k))

    def test_pequeno_todos_los_pares(self):
        self.comparar(apoyo.pequeno())

    def test_grafos_aleatorios(self):
        rnd = random.Random(2026)
        for _ in range(60):
            n = rnd.randint(1, 14)
            self.comparar(grafo_aleatorio(rnd, n, rnd.choice([0.1, 0.2, 0.4, 0.7])))


# ---------- 3.1 casos borde y hechos de los datos ----------
class SeparacionCasosBorde(unittest.TestCase):
    def setUp(self):
        self.g = apoyo.pequeno()

    def test_mismo_usuario(self):
        for u in self.g.adj:
            self.assertEqual(grados_separacion(self.g, u, u), 0)
        self.assertEqual(grados_separacion(self.g, 11, 11), 0)   # aislado consigo mismo

    def test_aislado_y_componentes_distintas(self):
        comps = self.g.componentes()
        self.assertEqual([len(c) for c in comps], [26, 3, 1])
        for a in comps[0]:
            self.assertIsNone(grados_separacion(self.g, a, 11))
            self.assertIsNone(grados_separacion(self.g, 11, a))
            for b in comps[1]:
                self.assertIsNone(grados_separacion(self.g, a, b))

    def test_simetria(self):
        ids = sorted(self.g.adj)
        for a in ids:
            for b in ids:
                self.assertEqual(grados_separacion(self.g, a, b), grados_separacion(self.g, b, a))

    def test_amigos_a_un_salto(self):
        for a, b, _ in self.g.amistades():
            self.assertEqual(grados_separacion(self.g, a, b), 1)

    def test_ids_invalidos(self):
        for a, b in ((1, 999), (999, 1), (999, 999), (0, 1), (-1, 1), ("1", 2), (1, 2.0), (True, 2), (None, 1)):
            with self.assertRaises(ValueError, msg=(a, b)):
                grados_separacion(self.g, a, b)


class KSaltosCasosBorde(unittest.TestCase):
    def setUp(self):
        self.g = apoyo.pequeno()

    def test_k_cero_y_k_uno(self):
        for u in self.g.adj:
            self.assertEqual(usuarios_a_k_saltos(self.g, u, 0), [])
            self.assertEqual(usuarios_a_k_saltos(self.g, u, 1), sorted(self.g.adj[u]))

    def test_k_mayor_o_igual_que_n_da_la_componente(self):
        for comp in self.g.componentes():
            for u in comp:
                esperado = [v for v in comp if v != u]
                for k in (self.g.n, self.g.n + 1, 10**9):
                    self.assertEqual(usuarios_a_k_saltos(self.g, u, k), esperado)

    def test_aislado(self):
        for k in (0, 1, 5, 100):
            self.assertEqual(usuarios_a_k_saltos(self.g, 11, k), [])

    def test_monotono_en_k(self):
        for u in self.g.adj:
            previo: set[int] = set()
            for k in range(8):
                actual = set(usuarios_a_k_saltos(self.g, u, k))
                self.assertTrue(previo <= actual)
                self.assertNotIn(u, actual)
                previo = actual

    def test_invalidos(self):
        for u, k in ((1, -1), (1, -100), (999, 2), (1, 2.5), (1, "2"), (1, True), ("1", 2)):
            with self.assertRaises(ValueError, msg=(u, k)):
                usuarios_a_k_saltos(self.g, u, k)


class HechosGrande(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = apoyo.grande()
        cls.comps = cls.g.componentes()

    def test_aislado_1064(self):
        self.assertIsNone(grados_separacion(self.g, 2666, 1064))
        self.assertIsNone(grados_separacion(self.g, 1064, 2666))
        self.assertEqual(grados_separacion(self.g, 1064, 1064), 0)
        self.assertEqual(usuarios_a_k_saltos(self.g, 1064, 10**6), [])

    def test_componentes_distintas(self):
        self.assertEqual([len(c) for c in self.comps], [2987, 12, 1])
        rnd = random.Random(2026)
        for _ in range(50):
            a, b = rnd.choice(self.comps[0]), rnd.choice(self.comps[1])
            self.assertIsNone(grados_separacion(self.g, a, b))

    def test_k_grande_da_toda_la_componente(self):
        self.assertEqual(len(usuarios_a_k_saltos(self.g, 2666, self.g.n)), 2986)
        u = self.comps[1][0]
        self.assertEqual(usuarios_a_k_saltos(self.g, u, self.g.n), self.comps[1][1:])
        self.assertEqual(usuarios_a_k_saltos(self.g, 2666, 1), sorted(self.g.adj[2666]))
        self.assertEqual(len(usuarios_a_k_saltos(self.g, 2666, 1)), 240)

    def test_cadena_larga_diametro_al_menos_88(self):
        # Doble barrido: el más lejano de 2666 y luego el más lejano de ese da una
        # cota inferior del diámetro. Con 3000 usuarios, k = n cubre todo.
        def mas_lejano(s):
            k = 0
            alcanzados = usuarios_a_k_saltos(self.g, s, k)
            total = len(usuarios_a_k_saltos(self.g, s, self.g.n))
            while len(alcanzados) < total:
                k += 1
                previos = set(alcanzados)
                alcanzados = usuarios_a_k_saltos(self.g, s, k)
            return min(set(alcanzados) - previos), k
        x, _ = mas_lejano(2666)
        y, dx = mas_lejano(x)
        self.assertGreaterEqual(dx, 88)
        self.assertEqual(grados_separacion(self.g, x, y), dx)
        self.assertEqual(grados_separacion(self.g, y, x), dx)

    def test_parada_temprana_contra_bfs_completo(self):
        # Separación (parada temprana) contra la distancia que da k saltos sin parar.
        rnd = random.Random(2026)
        fuentes = [2666, 635, 2827] + rnd.sample(self.comps[0], 7)
        for s in fuentes:
            capas, previos = {}, set()
            for k in range(1, 200):
                actual = set(usuarios_a_k_saltos(self.g, s, k))
                for v in actual - previos:
                    capas[v] = k
                if actual == previos:
                    break
                previos = actual
            for b in rnd.sample(self.comps[0], 40):
                self.assertEqual(grados_separacion(self.g, s, b), capas.get(b, 0 if b == s else None))


# ---------- 3.4 sugerencias contra fuerza bruta ----------
class SugerenciasContraFuerzaBruta(unittest.TestCase):
    def test_pequeno_todos_los_usuarios(self):
        g = apoyo.pequeno()
        for u in g.adj:
            self.assertEqual(sugerir_amigos(g, u), sugerencias_fuerza_bruta(g, u), u)

    def test_grande_muestra_hubs_y_aislado(self):
        g = apoyo.grande()
        rnd = random.Random(2026)
        muestra = [2666, 635, 2827, 1482, 2588, 1064] + rnd.sample(sorted(g.adj), 150)
        for u in muestra:
            self.assertEqual(sugerir_amigos(g, u), sugerencias_fuerza_bruta(g, u), u)

    def test_grafos_aleatorios(self):
        rnd = random.Random(2026)
        for _ in range(100):
            g = grafo_aleatorio(rnd, rnd.randint(1, 15), rnd.choice([0.1, 0.3, 0.6, 0.9]))
            for u in g.adj:
                self.assertEqual(sugerir_amigos(g, u), sugerencias_fuerza_bruta(g, u))


class SugerenciasCasosBorde(unittest.TestCase):
    def setUp(self):
        self.g = apoyo.pequeno()

    def test_propiedades(self):
        for u in self.g.adj:
            pares = sugerir_amigos(self.g, u)
            ids = [w for w, _ in pares]
            self.assertEqual(len(ids), len(set(ids)))                   # sin repetidos
            self.assertNotIn(u, ids)                                    # nunca a sí mismo
            self.assertFalse(set(ids) & set(self.g.adj[u]))             # nunca a un amigo
            self.assertEqual(pares, sorted(pares, key=lambda p: (-p[1], p[0])))
            for w, c in pares:
                self.assertGreaterEqual(c, 1)
                self.assertEqual(grados_separacion(self.g, u, w), 2)    # amigo de amigo

    def test_aislado_sin_sugerencias(self):
        self.assertEqual(sugerir_amigos(self.g, 11), [])
        self.assertEqual(sugerir_amigos(apoyo.grande(), 1064), [])

    def test_clique_sin_sugerencias(self):
        rnd = random.Random(2026)
        g = grafo_aleatorio(rnd, 6, 1.0)
        for u in g.adj:
            self.assertEqual(sugerir_amigos(g, u), [])

    def test_empate_por_menor_id(self):
        # u=500 amigo de 10 y 20; 7 y 900 son amigos de ambos (2 en común), 3 solo de 10.
        usuarios = {i: Usuario(i, f"U{i}", "", "") for i in (3, 7, 10, 20, 500, 900)}
        amistades = [(500, 10, 1), (500, 20, 1), (10, 900, 1), (20, 900, 1), (10, 7, 1), (20, 7, 1), (10, 3, 1)]
        g = Grafo(DatosCrudos(usuarios, amistades))
        self.assertEqual(sugerir_amigos(g, 500), [(7, 2), (900, 2), (3, 1)])

    def test_ids_invalidos(self):
        for u in (999, 0, "1", 1.0, True, None):
            with self.assertRaises(ValueError, msg=u):
                sugerir_amigos(self.g, u)


# ---------- sin caché: reflejan agregar y eliminar ----------
class ReflejanActualizaciones(unittest.TestCase):
    def test_agregar_y_eliminar(self):
        g = apoyo.cargar_nuevo(apoyo.PEQUENO)
        antes_sep = {(a, b): grados_separacion(g, a, b) for a in g.adj for b in g.adj}
        antes_sug = {u: sugerir_amigos(g, u) for u in g.adj}
        antes_k = {u: usuarios_a_k_saltos(g, u, 2) for u in g.adj}

        g.agregar_amistad(27, 11, 5)            # el aislado entra a la componente grande
        self.assertEqual(grados_separacion(g, 27, 11), 1)
        self.assertEqual(usuarios_a_k_saltos(g, 11, 1), [27])
        self.assertEqual(sugerir_amigos(g, 11), [(v, 1) for v in sorted(g.adj[27]) if v != 11])
        self.assertIn((11, 1), sugerir_amigos(g, next(v for v in g.adj[27] if v != 11 and 11 not in g.adj[v])))
        d = floyd_warshall(g)
        for a in g.adj:
            for b in g.adj:
                self.assertEqual(grados_separacion(g, a, b), None if d[a][b] == INF else d[a][b])

        g.eliminar_amistad(27, 11)
        self.assertEqual({(a, b): grados_separacion(g, a, b) for a in g.adj for b in g.adj}, antes_sep)
        self.assertEqual({u: sugerir_amigos(g, u) for u in g.adj}, antes_sug)
        self.assertEqual({u: usuarios_a_k_saltos(g, u, 2) for u in g.adj}, antes_k)

    def test_cambios_aleatorios_contra_oraculos(self):
        g = apoyo.cargar_nuevo(apoyo.PEQUENO)
        rnd = random.Random(2026)
        ids = sorted(g.adj)
        for _ in range(40):
            a, b = rnd.sample(ids, 2)
            if g.son_amigos(a, b):
                g.eliminar_amistad(a, b)
            else:
                g.agregar_amistad(a, b, rnd.randint(0, 50))
            u = rnd.choice(ids)
            self.assertEqual(sugerir_amigos(g, u), sugerencias_fuerza_bruta(g, u))
        d = floyd_warshall(g)
        for a in ids:
            for b in ids:
                self.assertEqual(grados_separacion(g, a, b), None if d[a][b] == INF else d[a][b])


# ---------- CLI ----------
class ComandosCLI(unittest.TestCase):
    def setUp(self):
        self.g = apoyo.pequeno()

    def test_salidas(self):
        e = lambda linea: socialtam.ejecutar(self.g, linea)
        self.assertEqual(e("separacion 1 11"), "Grados de separación entre 1 y 11: sin camino")
        self.assertEqual(e("separacion 5 5"), "Grados de separación entre 5 y 5: 0")
        self.assertEqual(e("separacion 1 2"), f"Grados de separación entre 1 y 2: {grados_separacion(self.g, 1, 2)}")
        self.assertEqual(e("ksaltos 11 3"), "Usuarios a 3 saltos o menos de 11: 0\n[]")
        self.assertEqual(e("ksaltos 27 1"), f"Usuarios a 1 saltos o menos de 27: 10\n{sorted(self.g.adj[27])}")
        todas = sugerir_amigos(self.g, 27)
        self.assertEqual(e("sugerir 27"), f"Sugerencias para 27, como (id, amigos_en_comun): {len(todas)}\n{todas}")
        self.assertTrue(e("sugerir 27 3").endswith(f"(se muestran 3)\n{todas[:3]}"))
        self.assertIsNone(e("salir"))
        self.assertEqual(e("   "), "")

    def test_entradas_invalidas_nunca_truenan(self):
        malas = ["separacion", "separacion 1", "separacion 1 2 3", "separacion a b", "separacion 1 999",
                 "ksaltos 1", "ksaltos 1 -1", "ksaltos 1 x", "ksaltos 999 2", "ksaltos 1 2.5",
                 "sugerir", "sugerir x", "sugerir 999", "sugerir 1 -3", "sugerir 1 2 3", "comando_raro 1"]
        for linea in malas:
            salida = socialtam.ejecutar(self.g, linea)
            self.assertIsInstance(salida, str, linea)
            self.assertTrue(salida.startswith(("Error", "Comando desconocido")), (linea, salida))

    def test_repl_por_stdin_desde_otro_directorio(self):
        script = os.path.join(apoyo.RAIZ, "socialtam.py")
        entrada = "separacion 1 11\nksaltos 11 2\nsugerir 999\nsalir\nseparacion 1 2\n"
        p = subprocess.run([sys.executable, script, apoyo.PEQUENO], input=entrada, capture_output=True,
                           text=True, encoding="utf-8", cwd=os.path.dirname(apoyo.RAIZ))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("Grados de separación entre 1 y 11: sin camino", p.stdout)
        self.assertIn("Usuarios a 2 saltos o menos de 11: 0\n[]", p.stdout)
        self.assertIn("Error: no existe el usuario 999", p.stdout)
        self.assertNotIn("entre 1 y 2", p.stdout)       # nada se ejecuta después de «salir»
        self.assertNotIn("Traceback", p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main()
