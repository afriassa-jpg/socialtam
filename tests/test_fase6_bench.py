"""Fase 6: las alternativas que mide bench.py dan los mismos resultados que el proyecto, y el experimento de K."""
from __future__ import annotations

import random
import unittest

import bench
from busqueda import distancias_desde
from ranking import Ranking
from tests import apoyo
from trie import normalizar


class Percentil(unittest.TestCase):
    def test_rango_mas_cercano(self):
        self.assertEqual(bench.percentil95([5.0]), 5.0)
        self.assertEqual(bench.percentil95([float(i) for i in range(1, 101)]), 95.0)
        self.assertEqual(bench.percentil95([3.0, 1.0, 2.0]), 3.0)       # ⌈0.95·3⌉ = 3
        with self.assertRaises(ValueError):
            bench.percentil95([])


class AlternativasIguales(unittest.TestCase):
    def test_busqueda_bisect_y_lineal_igual_que_trie(self):
        for g in (apoyo.pequeno(), apoyo.grande()):
            nombres = {u: us.nombre for u, us in g.usuarios.items()}
            bis, lin = bench.BusquedaBisect(nombres), bench.BusquedaLineal(nombres)
            prefijos = {normalizar(n)[:k] for n in nombres.values() for k in (1, 3, 5)}
            prefijos |= {"zzq", "ÓSC", "MAR"}
            for p in sorted(prefijos):
                with self.subTest(prefijo=p):
                    esperado = g.trie.buscar(p)
                    self.assertEqual(bis.buscar(p), esperado)
                    self.assertEqual(lin.buscar(p), esperado)

    def test_bfs_matriz_igual_que_dict_desde_todos(self):
        g = apoyo.pequeno()
        ids, pos, mat = bench.matriz_adyacencia(g)
        for s in ids:
            self.assertEqual(bench.bfs_matriz(ids, pos, mat, s), distancias_desde(g, s))
        # 0 interacciones es amistad: en la matriz no puede confundirse con «no amigos»
        for a, b, w in g.amistades():
            self.assertIsNotNone(mat[pos[a]][pos[b]])

    def test_ranking_reordenar_avl_y_skiplist_iguales(self):
        g = apoyo.grande()
        grados = {u: len(v) for u, v in g.adj.items()}
        est = [Ranking(grados, "avl"), Ranking(grados, "skiplist"), bench.RankingReordenar(grados)]
        rng = random.Random(2026)
        actual = dict(grados)
        for _ in range(3000):
            u = rng.choice(list(actual))
            nuevo = actual[u] + (1 if actual[u] == 0 or rng.random() < 0.5 else -1)
            for e in est:
                e.cambiar_grado(u, actual[u], nuevo)
            actual[u] = nuevo
        esperado = sorted(actual.items(), key=lambda p: (-p[1], p[0]))
        for e in est:
            self.assertEqual(e.top(len(actual)), esperado)


class Subgrafos(unittest.TestCase):
    def test_prefijos_bfs_son_conexos_y_tienen_las_amistades_correctas(self):
        g = apoyo.grande()
        orden = bench.orden_bfs(g, 2666)
        self.assertEqual(sorted(orden), sorted(g.adj))
        for N in (750, 1500, 2250):
            h = bench.subgrafo_inducido(g, orden[:N])
            dentro = set(orden[:N])
            self.assertEqual(h.n, N)
            self.assertEqual(h.m, sum(1 for a, b, _ in g.amistades() if a in dentro and b in dentro))
            self.assertEqual(len(distancias_desde(h, 2666)), N)        # conexo
            self.assertEqual(h.K, g.K)

    def test_extremos_de_la_cadena_larga_en_grande(self):
        x, y, d = bench.extremos_cadena_larga(apoyo.grande(), 2666)
        self.assertEqual({x, y}, {2967, 151})
        self.assertGreaterEqual(d, 88)


class ExperimentoK(unittest.TestCase):
    def test_k_fijo_no_cambia_cadenas_que_no_usan_la_amistad_nueva(self):
        for carpeta in (apoyo.PEQUENO, apoyo.GRANDE):
            g = apoyo.cargar_nuevo(carpeta)
            antes = (g.amistades(), g.K, g.ranking.top(g.n))
            fijos = bench.casos_fijos(g)
            r = bench.experimento_k(g, fijos, bench.Tabla(), pares_n=60)
            usa, cambian = r["K = mediana (fija al cargar)"]
            self.assertEqual(cambian, 0, carpeta)
            self.assertEqual((g.amistades(), g.K, g.ranking.top(g.n)), antes, "el grafo no quedó igual")


if __name__ == "__main__":
    unittest.main()
