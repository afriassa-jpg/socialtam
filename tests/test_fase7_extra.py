"""Fase 7: funcionalidad extra contra oráculos de fuerza bruta.

1. comunidades (aleatorizado): Q y ARI contra sus definiciones O(n²), criterio de
   paro, independencia del orden de filas, estabilidad con 3 semillas en grande.
2. criticas (DFS): puntos de articulación contra quitar cada usuario y contar piezas.
3. Bloom Filter: sin falsos negativos y tasa medida contra (1 − e^(−kn/m))^k.
4. Conteo de cadenas mínimas (programación dinámica) contra enumerar caminos simples.
Y que ninguna salida obligatoria cambie.
"""
from __future__ import annotations

import math
import random
import unittest

import comunidades as C
import socialtam
from bloom import BloomFilter, Descartes
from busqueda import contar_cadenas_minimas, grados_separacion
from carga import DatosCrudos
from criticas import articulaciones, puentes, puentes_entre_comunidades, tarjan
from grafo import Grafo
from sugerencias import sugerir_amigos
from tests import apoyo
from tests.test_fase5_cli import grafo_aleatorio, grafo_de, puentes_fuerza_bruta


def reordenado(g: Grafo, rnd: random.Random) -> Grafo:
    """El mismo grafo con las filas barajadas y la mitad de los pares invertidos."""
    filas = g.amistades()
    rnd.shuffle(filas)
    return Grafo(DatosCrudos(dict(g.usuarios), [(b, a, w) if rnd.random() < .5 else (a, b, w) for a, b, w in filas]))


# ---------- 1. comunidades ----------
def modularidad_fuerza_bruta(g: Grafo, etiqueta: dict[int, int]) -> float:
    """Q = (1/2W) Σ_{i,j} [A_ij − k_i k_j / 2W] δ(c_i, c_j) sobre todos los pares ordenados. O(n²)."""
    A = lambda i, j: g.adj[i][j] + 1 if j in g.adj[i] else 0
    k = {u: sum(w + 1 for w in g.adj[u].values()) for u in g.adj}
    dosW = sum(k.values())
    return sum(A(i, j) - k[i] * k[j] / dosW for i in g.adj for j in g.adj if etiqueta[i] == etiqueta[j]) / dosW


def ari_fuerza_bruta(x: dict[int, int], y: dict[int, int]) -> float:
    """ARI recorriendo todos los pares de usuarios. O(n²)."""
    us = sorted(x)
    n11 = n10 = n01 = n00 = 0
    for i in range(len(us)):
        for j in range(i + 1, len(us)):
            a, b = x[us[i]] == x[us[j]], y[us[i]] == y[us[j]]
            n11 += a and b
            n10 += a and not b
            n01 += b and not a
            n00 += not a and not b
    total = n11 + n10 + n01 + n00
    esperado = (n11 + n10) * (n11 + n01) / total
    maximo = ((n11 + n10) + (n11 + n01)) / 2
    return 1.0 if maximo == esperado else (n11 - esperado) / (maximo - esperado)


class Comunidades(unittest.TestCase):
    def test_modularidad_contra_definicion(self):
        rnd = random.Random(2026)
        grafos = [apoyo.pequeno()] + [grafo_aleatorio(rnd, rnd.randint(2, 14), 0.3) for _ in range(60)]
        for g in grafos:
            if g.m == 0:
                self.assertIsNone(C.propagar_etiquetas(g).modularidad)
                continue
            p = C.propagar_etiquetas(g, rnd.randint(0, 10**6))
            self.assertAlmostEqual(p.modularidad, modularidad_fuerza_bruta(g, p.etiqueta), places=10)
            azar = {u: rnd.randint(1, 3) for u in g.adj}         # también con particiones arbitrarias
            self.assertAlmostEqual(C.modularidad(g, azar), modularidad_fuerza_bruta(g, azar), places=10)

    def test_rand_ajustado_contra_pares(self):
        rnd = random.Random(2026)
        for _ in range(200):
            n = rnd.randint(2, 25)
            x = {u: rnd.randint(1, rnd.randint(1, 5)) for u in range(n)}
            y = {u: rnd.randint(1, rnd.randint(1, 5)) for u in range(n)}
            self.assertAlmostEqual(C.rand_ajustado(x, y), ari_fuerza_bruta(x, y), places=10)
            self.assertAlmostEqual(C.rand_ajustado(x, {u: 7 * x[u] + 1 for u in x}), 1.0)   # renombrar: idéntica

    def test_criterio_de_paro_y_particion_valida(self):
        rnd = random.Random(7)
        for g in [apoyo.pequeno(), apoyo.grande()] + [grafo_aleatorio(rnd, 12, 0.25) for _ in range(30)]:
            p = C.propagar_etiquetas(g)
            self.assertEqual(sorted(u for c in p.grupos for u in c), sorted(g.adj))     # cada usuario en un grupo
            for c in p.grupos:
                self.assertEqual(c, sorted(c))
                self.assertTrue(all(p.etiqueta[u] == c[0] for u in c))                  # etiqueta = menor id
            if p.convergio:                     # nadie querría cambiar: su etiqueta tiene peso máximo
                for u in g.adj:
                    if g.adj[u]:
                        self.assertTrue(C._es_maxima(g, u, p.etiqueta), u)
            self.assertLessEqual(p.iteraciones, C.MAX_ITERACIONES)

    def test_dos_grupos_densos_unidos_por_una_amistad(self):
        clique = lambda ids: [(a, b, 10) for a in ids for b in ids if a < b]
        g = grafo_de(0, clique([1, 2, 3, 4, 5, 6]) + clique([7, 8, 9, 10, 11, 12]) + [(6, 7, 0)],
                     ids=list(range(1, 14)))                         # 13 aislado
        for semilla in C.SEMILLAS_ESTABILIDAD:
            p = C.propagar_etiquetas(g, semilla)
            self.assertEqual(p.grupos, [[1, 2, 3, 4, 5, 6], [7, 8, 9, 10, 11, 12], [13]])
            self.assertEqual(C.principales_y_periferia(p), ([[1, 2, 3, 4, 5, 6], [7, 8, 9, 10, 11, 12]], [13]))

    def test_determinista_y_no_depende_del_orden_de_filas(self):
        rnd = random.Random(2026)
        for g in [apoyo.pequeno()] + [grafo_aleatorio(rnd, rnd.randint(3, 15), 0.3) for _ in range(40)]:
            p = C.propagar_etiquetas(g)
            self.assertEqual(p.etiqueta, C.propagar_etiquetas(reordenado(g, rnd)).etiqueta)
            self.assertEqual(p.etiqueta, C.propagar_etiquetas(g).etiqueta)

    def test_casos_borde(self):
        self.assertEqual(C.propagar_etiquetas(grafo_de(0, [], ids=[])).grupos, [])
        p = C.propagar_etiquetas(grafo_de(3, []))
        self.assertEqual((p.grupos, p.modularidad, p.convergio), ([[1], [2], [3]], None, True))
        self.assertEqual(C.principales_y_periferia(p), ([], [1, 2, 3]))
        self.assertEqual(C.carrera_dominante(apoyo.pequeno(), [11]), (apoyo.pequeno().usuarios[11].carrera, 1))

    def test_grande_y_estabilidad_con_3_semillas(self):
        """Medido en grande: 8 grupos de 354 a 357, Q ≈ 0.875 y ARI ≥ 0.9999 entre las 3 semillas."""
        g = apoyo.grande()
        ps, pares = C.estabilidad(g)
        self.assertEqual([s for s, _, _ in pares], [2026, 2026, 2027])
        for p in ps:
            self.assertTrue(p.convergio)
            grandes = [len(c) for c in p.grupos if len(c) > 100]
            self.assertEqual(len(grandes), 8)
            self.assertTrue(all(350 <= t <= 360 for t in grandes), grandes)
            self.assertAlmostEqual(p.modularidad, 0.875, delta=0.005)
            self.assertIn([1064], p.grupos)                                         # el aislado
        for _, _, ari in pares:
            self.assertGreater(ari, 0.999)


# ---------- 2. criticas ----------
def piezas_fuerza_bruta(g: Grafo, u: int) -> int:
    """En cuántas partes queda la componente de u al quitarlo. O(n + m)."""
    visto, partes = {u}, 0
    for s in g.adj[u]:
        if s in visto:
            continue
        partes += 1
        visto.add(s)
        pila = [s]
        while pila:
            x = pila.pop()
            for v in g.adj[x]:
                if v not in visto:
                    visto.add(v)
                    pila.append(v)
    return partes


def articulaciones_fuerza_bruta(g: Grafo) -> list[tuple[int, int]]:
    res = [(u, p) for u in g.adj if (p := piezas_fuerza_bruta(g, u)) >= 2]
    return sorted(res, key=lambda t: (-t[1], t[0]))


class Criticas(unittest.TestCase):
    def test_articulaciones_contra_fuerza_bruta(self):
        rnd = random.Random(2026)
        grafos = [apoyo.pequeno()] + [grafo_aleatorio(rnd, rnd.randint(1, 14), rnd.choice([0.15, 0.25, 0.4]))
                                      for _ in range(200)]
        for g in grafos:
            ps, arts = tarjan(g)
            self.assertEqual(arts, articulaciones_fuerza_bruta(g))
            self.assertEqual(ps, puentes_fuerza_bruta(g))
            self.assertEqual(arts, articulaciones(g))
            self.assertEqual(ps, puentes(g))
            self.assertEqual(arts, articulaciones(reordenado(g, rnd)))

    def test_grande_y_pequeno(self):
        g = apoyo.pequeno()
        self.assertEqual(articulaciones(g), articulaciones_fuerza_bruta(g))
        g = apoyo.grande()
        ps, arts = tarjan(g)
        self.assertEqual((len(ps), sum(1 for p in ps if p[2] == 0)), (157, 5))
        for u, piezas in arts[:15] + arts[-15:]:            # muestra: fuerza bruta completa costaría n BFS
            self.assertEqual(piezas, piezas_fuerza_bruta(g, u))
        no_arts = set(g.adj) - {u for u, _ in arts}
        for u in sorted(no_arts)[:50]:
            self.assertLess(piezas_fuerza_bruta(g, u), 2)

    def test_cadena_larga_sin_recursion(self):
        n = 5000                                            # 5 veces el límite de recursión de Python
        g = grafo_de(n, [(i, i + 1, 1) for i in range(1, n)])
        ps, arts = tarjan(g)
        self.assertEqual(len(ps), n - 1)
        self.assertEqual(len(arts), n - 2)
        self.assertEqual(ps[0][3], n // 2)

    def test_puentes_entre_comunidades(self):
        ps = [(1, 2, 0, 1), (2, 3, 5, 1)]
        self.assertEqual(puentes_entre_comunidades(ps, {1: 1, 2: 1, 3: 3}), {(2, 3)})


# ---------- 3. Bloom Filter ----------
class Bloom(unittest.TestCase):
    def test_dimensiones(self):
        f = BloomFilter(150_000, 0.01)                      # 50 × 3000 usuarios de grande
        self.assertEqual(f.m, math.ceil(-150_000 * math.log(0.01) / math.log(2) ** 2))
        self.assertEqual(f.k, 7)
        self.assertEqual(f.bytes(), (f.m + 7) // 8)
        f = BloomFilter(50_000_000, 0.01)                   # escala del enunciado: 10⁶ usuarios × 50
        self.assertAlmostEqual(f.bytes() / 1e6, 59.9, delta=0.1)
        for malo in [(0, 0.01), (10, 0), (10, 1)]:
            with self.assertRaises(ValueError):
                BloomFilter(*malo)

    def test_tasa_medida_contra_formula(self):
        """Sin falsos negativos y, en cada nivel de llenado, tasa medida ≈ (1 − e^(−kn/m))^k.

        Con N consultas ajenas, la tasa medida es binomial: se acepta una
        diferencia de hasta 4 desviaciones estándar, √(p(1 − p)/N).
        """
        n, N = 150_000, 100_000
        f = BloomFilter(n, 0.01)
        rnd = random.Random(2026)
        insertados = set()
        while len(insertados) < n:
            insertados.add((rnd.randrange(10**6), rnd.randrange(10**6)))
        ajenos = []
        while len(ajenos) < N:
            x = (rnd.randrange(10**6, 2 * 10**6), rnd.randrange(10**6))     # nunca insertados
            ajenos.append(x)
        orden = sorted(insertados)
        for llenado in (0.25, 0.5, 1.0):
            hasta = int(n * llenado)
            for x in orden[f.insertados:hasta]:
                f.insertar(x)
            teorica = f.tasa_teorica(hasta)
            medida = sum(x in f for x in ajenos) / N
            margen = 4 * math.sqrt(teorica * (1 - teorica) / N)
            self.assertAlmostEqual(medida, teorica, delta=margen, msg=f"llenado {llenado}")
        self.assertAlmostEqual(f.tasa_teorica(n), 0.01, delta=0.001)
        self.assertTrue(all(x in f for x in orden))                         # nunca falsos negativos

    def test_insertar_reporta_si_era_nuevo(self):
        f = BloomFilter(100, 0.01)
        self.assertTrue(f.insertar((1, 2)))
        self.assertFalse(f.insertar((1, 2)))
        self.assertEqual(f.insertados, 1)
        self.assertIn((1, 2), f)
        self.assertNotIn((2, 1), f)                         # par ordenado (con 1 elemento, FP ≈ 10⁻¹⁴)

    def test_descartes(self):
        g = apoyo.grande()
        d = Descartes(g)
        antes = sugerir_amigos(g, 2666)
        quitados = {antes[0][0], antes[5][0], antes[-1][0]}
        for v in quitados:
            self.assertTrue(d.descartar(2666, v))
        self.assertFalse(d.descartar(2666, antes[0][0]))
        self.assertEqual(d.sugerir_nuevas(2666), [p for p in antes if p[0] not in quitados])
        self.assertEqual(sugerir_amigos(g, 2666), antes)                    # la salida obligatoria no cambia
        v = antes[0][0]
        self.assertEqual(d.sugerir_nuevas(v), sugerir_amigos(g, v))         # que 2666 descarte a v no oculta a 2666
        self.assertEqual(d.sugerir_nuevas(1064), [])
        amigo = next(iter(g.adj[2666]))
        for u, w in [(2666, 2666), (2666, amigo), (2666, 99999999), (99999999, 1)]:
            with self.assertRaises(ValueError):
                d.descartar(u, w)
        with self.assertRaises(ValueError):
            d.sugerir_nuevas(99999999)


# ---------- 4. conteo de cadenas mínimas ----------
def cadenas_minimas_fuerza_bruta(g: Grafo, a: int, b: int) -> tuple[int, int] | None:
    """Enumera todos los caminos simples a → b (DFS) y cuenta los de menor longitud."""
    if a == b:
        return 0, 1
    longitudes: list[int] = []
    pila = [(a, [a])]
    while pila:
        u, camino = pila.pop()
        for v in g.adj[u]:
            if v == b:
                longitudes.append(len(camino))
            elif v not in camino:
                pila.append((v, camino + [v]))
    if not longitudes:
        return None
    d = min(longitudes)
    return d, longitudes.count(d)


class CadenasMinimas(unittest.TestCase):
    def test_contra_enumeracion_en_200_grafos(self):
        rnd = random.Random(2026)
        for _ in range(200):
            g = grafo_aleatorio(rnd, rnd.randint(1, 9), rnd.choice([0.2, 0.4, 0.7]))
            for a in g.adj:
                for b in g.adj:
                    self.assertEqual(contar_cadenas_minimas(g, a, b), cadenas_minimas_fuerza_bruta(g, a, b))

    def test_casos_conocidos(self):
        n = 30                                  # escalera de diamantes: 2^d cadenas mínimas
        aristas, d = [], 0
        for i in range(0, n, 3):
            aristas += [(i + 1, i + 2, 1), (i + 1, i + 3, 1), (i + 2, i + 4, 1), (i + 3, i + 4, 1)]
            d += 1
        g = grafo_de(n + 1, aristas)
        self.assertEqual(contar_cadenas_minimas(g, 1, n + 1), (2 * d, 2 ** d))
        g = apoyo.grande()
        for u, comunes in sugerir_amigos(g, 2666)[:20]:  # a 2 saltos: una cadena por amigo en común
            self.assertEqual(contar_cadenas_minimas(g, 2666, u), (2, comunes))
        rnd = random.Random(2026)
        for _ in range(50):
            a, b = rnd.choice(sorted(g.adj)), rnd.choice(sorted(g.adj))
            r = contar_cadenas_minimas(g, a, b)
            self.assertEqual(None if r is None else r[0], grados_separacion(g, a, b))
            if r:
                self.assertGreaterEqual(r[1], 1)
        self.assertIsNone(contar_cadenas_minimas(g, 1064, 2666))
        self.assertEqual(contar_cadenas_minimas(g, 1064, 1064), (0, 1))
        with self.assertRaises(ValueError):
            contar_cadenas_minimas(g, 1, 99999999)


# ---------- CLI: comandos del extra y salidas obligatorias intactas ----------
class ComandosExtra(unittest.TestCase):
    def test_separacion_sin_v_no_cambia(self):
        g = apoyo.pequeno()
        e = lambda linea: socialtam.ejecutar(g, linea)
        self.assertEqual(e("separacion 11 27"), "Grados de separación entre 11 y 27: sin camino")
        self.assertEqual(e("separacion 11 27 -v"), "Grados de separación entre 11 y 27: sin camino")
        self.assertEqual(e("separacion 5 5 -v"), "Grados de separación entre 5 y 5: 0\n"
                                                 "Cadenas mínimas distintas (de 0 saltos): 1")
        d, c = contar_cadenas_minimas(g, 1, 27)
        self.assertEqual(e("separacion 1 27"), f"Grados de separación entre 1 y 27: {d}")
        self.assertTrue(e("separacion 1 27 -v").startswith(e("separacion 1 27") + "\n"))
        self.assertTrue(e("separacion 1 -v").startswith("Error: uso: separacion a b [-v]"))

    def test_comandos_extra(self):
        g = apoyo.grande()
        e = lambda linea, d=None: socialtam.ejecutar(g, linea, {}, d)
        salida = e("comunidades")
        self.assertIn("Modularidad Q = 0.87", salida)
        self.assertIn("Rand ajustado 2026–2027", salida)
        salida = e("criticas 3")
        self.assertTrue(salida.startswith("Amistades críticas (puentes): 157;"), salida)
        self.assertIn("(630, 1376, 18, 150)", salida)
        d = Descartes(g)
        primera = sugerir_amigos(g, 2666)[0][0]
        self.assertIn("descartó la sugerencia", e(f"descartar 2666 {primera}", d))
        self.assertIn("ya figuraba", e(f"descartar 2666 {primera}", d))
        self.assertNotIn(f"({primera},", e("sugerir_nuevas 2666 3", d))
        self.assertIn(f"({primera},", e("sugerir 2666 3", d))
        for mala in ["comunidades 3", "criticas -1", "criticas x", "descartar 1", "descartar 1 1",
                     "sugerir_nuevas", "sugerir_nuevas 1 -2", "sugerir_nuevas 99999999"]:
            self.assertTrue(e(mala).startswith("Error"), mala)

    def test_entradas_aleatorias_del_extra_nunca_truenan(self):
        g = apoyo.cargar_nuevo(apoyo.PEQUENO)
        d = Descartes(g)
        comandos = ["comunidades", "criticas", "descartar", "sugerir_nuevas", "separacion", "Críticas"]
        fichas = ["1", "11", "27", "0", "-1", "999", "x", "-v", "2.5", "99999999999999999999999", "$hub"]
        rnd = random.Random(2026)
        for _ in range(500):
            linea = " ".join([rnd.choice(comandos)] + [rnd.choice(fichas) for _ in range(rnd.randint(0, 3))])
            salida = socialtam.ejecutar(g, linea, {}, d)
            self.assertIsInstance(salida, str, linea)
            self.assertNotIn("Error inesperado", salida, linea)


class DemoExtra(unittest.TestCase):
    def test_demo_muestra_el_extra(self):
        from tests.test_fase5_cli import DEMO, correr
        with open(DEMO, "rb") as f:
            entrada = f.read()
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            code, out = correr([apoyo.PEQUENO], cwd=d, entrada=entrada)
        self.assertEqual(code, 0, out)
        self.assertNotIn("Traceback", out)
        for esperado in ["$sugerido = 19: primera sugerencia para $hub",
                         "> comunidades\nComunidades (propagación de etiquetas, semilla 2026)",
                         "> criticas 5\nAmistades críticas (puentes): 6;",
                         "27 descartó la sugerencia 19",
                         "Sugerencias para 27, como (id, amigos_en_comun): 10 (se muestran 3)\n[(19, 5),",
                         "Sugerencias nuevas para 27 (sin descartadas), como (id, amigos_en_comun): 9",
                         "19 ya figuraba como descartada para 27",
                         "Grados de separación entre 27 y 19: 2\nCadenas mínimas distintas (de 2 saltos): 5"]:
            self.assertIn(esperado, out)


if __name__ == "__main__":
    unittest.main()
