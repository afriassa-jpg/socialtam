"""Fase 5: CLI completa (info, ejemplos, $variables), puentes, demo.txt y entradas inválidas."""
from __future__ import annotations

import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

import ejemplos
import socialtam
from busqueda import distancias_desde, grados_separacion
from carga import DatosCrudos, Usuario
from criticas import puentes
from grafo import Grafo
from solidez import arbol_mas_solido, cadena_mas_solida
from tests import apoyo
from tests.test_fase1_carga import ConjuntoSintetico

DEMO = os.path.join(apoyo.RAIZ, "demo.txt")
SCRIPT = os.path.join(apoyo.RAIZ, "socialtam.py")


def grafo_de(n: int, aristas: list[tuple[int, int, int]], ids: list[int] | None = None) -> Grafo:
    ids = ids or list(range(1, n + 1))
    usuarios = {u: Usuario(u, f"Usuario {u}", "X", "1") for u in ids}
    return Grafo(DatosCrudos(usuarios, aristas))


def grafo_aleatorio(rnd: random.Random, n: int, p: float) -> Grafo:
    aristas = [(a, b, rnd.randint(0, 100)) for a in range(1, n + 1) for b in range(a + 1, n + 1) if rnd.random() < p]
    return grafo_de(n, aristas)


def puentes_fuerza_bruta(g: Grafo) -> list[tuple[int, int, int, int]]:
    """Quita cada amistad y revisa si sus extremos siguen conectados. O(m (n + m))."""
    res = []
    for a, b, w in g.amistades():
        lado_b = _alcanzables(g, b, sin=(a, b))
        if a in lado_b:
            continue                                # siguen conectados: no es puente
        res.append((a, b, w, min(len(lado_b), len(_alcanzables(g, a, sin=(a, b))))))
    return sorted(res, key=lambda t: (-t[3], t[0], t[1]))


def _alcanzables(g: Grafo, s: int, sin: tuple[int, int]) -> set[int]:
    visto, pila = {s}, [s]
    while pila:
        u = pila.pop()
        for v in g.adj[u]:
            if {u, v} != set(sin) and v not in visto:
                visto.add(v)
                pila.append(v)
    return visto


# ---------- puentes (Tarjan iterativo) ----------
class Puentes(unittest.TestCase):
    def test_hechos_grande(self):
        p = puentes(apoyo.grande())
        self.assertEqual(len(p), 157)
        self.assertEqual(sum(1 for t in p if t[2] == 0), 5)

    def test_contra_fuerza_bruta(self):
        self.assertEqual(puentes(apoyo.pequeno()), puentes_fuerza_bruta(apoyo.pequeno()))
        rnd = random.Random(2026)
        for _ in range(150):
            g = grafo_aleatorio(rnd, rnd.randint(1, 12), rnd.choice([0.1, 0.2, 0.35, 0.6]))
            self.assertEqual(puentes(g), puentes_fuerza_bruta(g))

    def test_cadena_larga_sin_recursion(self):
        n = 5000                                    # 5000 > límite de recursión de Python (1000)
        g = grafo_de(n, [(i, i + 1, 1) for i in range(1, n)])
        p = puentes(g)
        self.assertEqual(len(p), n - 1)
        self.assertEqual(p[0][3], n // 2)           # la amistad del centro separa a la mitad

    def test_ciclo_y_sin_amistades(self):
        self.assertEqual(puentes(grafo_de(4, [(1, 2, 1), (2, 3, 1), (3, 4, 1), (4, 1, 1)])), [])
        self.assertEqual(puentes(grafo_de(3, [])), [])


# ---------- piezas de ejemplos ----------
class ArbolYDistancias(unittest.TestCase):
    def test_arbol_completo_coincide_con_cadena(self):
        g = apoyo.pequeno()
        for s in sorted(g.adj):
            et = arbol_mas_solido(g, s)
            dist = distancias_desde(g, s)
            for t in sorted(g.adj):
                r = cadena_mas_solida(g, s, t)
                self.assertEqual(t in et, r is not None)
                self.assertEqual(dist.get(t), grados_separacion(g, s, t))
                if r is not None:
                    self.assertEqual(et[t][1], len(r[1]) - 1)


class EjemplosElegidos(unittest.TestCase):
    def revisar(self, g: Grafo) -> ejemplos.Ejemplos:
        e = ejemplos.elegir(g)
        self.assertEqual(e.hub, g.ranking.top(1)[0][0])
        if e.aislado is not None:
            self.assertEqual(g.grado(e.aislado), 0)
            self.assertEqual(e.aislado, min(u for u in g.adj if not g.adj[u]))
        self.assertEqual(e.sep is None, len(g.componentes()) == 1)
        if e.sep:
            self.assertIsNone(grados_separacion(g, *e.sep))
        if e.solida:
            self.assertGreater(len(cadena_mas_solida(g, *e.solida)[1]) - 1, grados_separacion(g, *e.solida))
        if e.puente:
            a, b, w, sep = e.puente
            self.assertEqual(g.adj[a][b], w)
            self.assertNotIn(a, _alcanzables(g, b, sin=(a, b)))
            if g.m < 200:
                self.assertEqual(e.puente, puentes_fuerza_bruta(g)[0])
        if e.prefijo:
            self.assertTrue(g.trie.buscar(e.prefijo))
        return e

    def test_pequeno_y_grande(self):
        e = self.revisar(apoyo.pequeno())
        self.assertEqual((e.hub, e.aislado, e.prefijo), (27, 11, "osc"))
        self.assertIn(11, apoyo.pequeno().trie.buscar(e.prefijo))
        e = self.revisar(apoyo.grande())
        self.assertEqual((e.hub, e.aislado), (2666, 1064))
        self.assertEqual(len(puentes(apoyo.grande())), 157)

    def test_conjunto_sintetico_y_casos_sin_ejemplo(self):
        with tempfile.TemporaryDirectory() as d:
            ConjuntoSintetico.escribir(None, d, ConjuntoSintetico.USUARIOS, ConjuntoSintetico.AMISTADES)
            e = self.revisar(Grafo.desde_carpeta(d))
        self.assertEqual((e.hub, e.aislado, e.sep, e.solida, e.prefijo), (42, None, None, None, "osc"))
        e = self.revisar(grafo_de(3, []))                       # sin amistades: todos aislados
        self.assertEqual((e.hub, e.aislado, e.sep, e.solida, e.puente), (1, 1, (1, 2), None, None))
        self.assertEqual(ejemplos.elegir(grafo_de(0, [], ids=[])).variables(), {})

    def test_no_depende_del_orden_de_filas(self):
        rnd = random.Random(2026)
        for _ in range(40):
            g = grafo_aleatorio(rnd, rnd.randint(2, 12), 0.3)
            filas = g.amistades()
            rnd.shuffle(filas)
            g2 = Grafo(DatosCrudos(dict(g.usuarios), [(b, a, w) if rnd.random() < .5 else (a, b, w) for a, b, w in filas]))
            self.assertEqual(ejemplos.elegir(g).variables(), ejemplos.elegir(g2).variables())
            self.revisar(g)


# ---------- comandos de la CLI ----------
class ComandosFase5(unittest.TestCase):
    def test_info(self):
        g = apoyo.pequeno()
        e = lambda linea: socialtam.ejecutar(g, linea)
        self.assertEqual(e("info 11"), "Usuario 11: Óscar Gómez Medina\n  Carrera: Ingeniería en Negocios   "
                                       "Semestre: 5\n  Amigos: 0 (aislado)")
        self.assertIn(f"Amigos: 10\n  (id, interacciones): {sorted(g.adj[27].items())}", e("info 27"))
        for mala in ["info", "info x", "info 999", "info 1 2"]:
            self.assertTrue(e(mala).startswith("Error"), mala)

    def test_variables_y_comentarios(self):
        g = apoyo.cargar_nuevo(apoyo.PEQUENO)
        v: dict[str, str] = {}
        self.assertIn("ejecuta «ejemplos» primero", socialtam.ejecutar(g, "info $hub", v))
        self.assertEqual(socialtam.ejecutar(g, "# comentario con $hub", v), "")
        self.assertTrue(socialtam.ejecutar(g, "ejemplos", v).startswith("Ejemplos del conjunto cargado"))
        self.assertEqual(v["hub"], "27")
        self.assertEqual(socialtam.ejecutar(g, "separacion $sep_a $sep_b", v),
                         "Grados de separación entre 1 y 13: sin camino")
        self.assertEqual(socialtam.ejecutar(g, "Separación $hub $hub", v), "Grados de separación entre 27 y 27: 0")
        self.assertIn("no está definida", socialtam.ejecutar(g, "info $nada", v))
        self.assertTrue(socialtam.ejecutar(g, "ejemplos 3", v).startswith("Error"))

    def test_entradas_aleatorias_nunca_truenan(self):
        """10⁴ líneas aleatorias: siempre un texto; nunca «Error inesperado» (excepción no prevista)."""
        g = apoyo.cargar_nuevo(apoyo.PEQUENO)
        comandos = ["separacion", "ksaltos", "solida", "troncal", "sugerir", "buscar", "ranking", "agregar",
                    "eliminar", "info", "ejemplos", "SOLIDA", "Separación", "volar", "", "#"]
        fichas = ["1", "11", "27", "0", "-1", "999", "2.5", "x", "", "-v", "--archivo", "Óscar", "１２",
                  "99999999999999999999999", "$hub", "$nada", "'", "\"", "\\", "1e3", "None", "\t", "∞",
                  os.devnull]
        rnd = random.Random(2026)
        v: dict[str, str] = {}
        antes = os.getcwd()
        with tempfile.TemporaryDirectory() as d:
            os.chdir(d)                     # «troncal --archivo x» escribe archivos: que no caigan en el repo
            try:
                for _ in range(10_000):
                    linea = " ".join([rnd.choice(comandos)] + [rnd.choice(fichas) for _ in range(rnd.randint(0, 4))])
                    salida = socialtam.ejecutar(g, linea, v)
                    self.assertTrue(salida is None or isinstance(salida, str), linea)
                    if salida:
                        self.assertNotIn("Error inesperado", salida, linea)
            finally:
                os.chdir(antes)
        g.ranking.arbol.verificar()
        self.assertEqual(sorted(g.ranking.top(g.n)), sorted((u, len(a)) for u, a in g.adj.items()))

    def test_troncal_a_ruta_invalida(self):
        with tempfile.TemporaryDirectory() as d:
            salida = socialtam.ejecutar(apoyo.pequeno(), f"troncal --archivo {d}")
        self.assertTrue(salida.startswith("Error: no se pudo escribir"), salida)


# ---------- demo.txt de punta a punta ----------
def correr(args: list[str], cwd: str, entrada: bytes | None = None) -> tuple[int, str]:
    p = subprocess.run([sys.executable, SCRIPT, *args], input=entrada, capture_output=True, cwd=cwd,
                       stdin=None if entrada is not None else subprocess.DEVNULL)
    # En Windows la salida en modo texto escribe "\r\n"; los tests comparan contra "\n".
    return p.returncode, (p.stdout + p.stderr).decode("utf-8").replace("\r\n", "\n")


class Demo(unittest.TestCase):
    ERRORES_A_PROPOSITO = 8         # bordes de agregar/eliminar (5) y entradas inválidas (3)

    def revisar_sin_fallas(self, code: int, out: str) -> None:
        self.assertEqual(code, 0, out)
        self.assertNotIn("Traceback", out)
        self.assertNotIn("Error inesperado", out)

    def test_demo_con_copia_renombrada_de_grande_desde_otro_directorio(self):
        with tempfile.TemporaryDirectory() as d:
            copia = os.path.join(d, "Conjunto Sorpresa")
            shutil.copytree(apoyo.GRANDE, copia)
            code, out = correr(["Conjunto Sorpresa", "--script", DEMO], cwd=d)
            self.assertTrue(os.path.exists(os.path.join(d, "troncal_demo.csv")))
        self.revisar_sin_fallas(code, out)
        self.assertNotIn("no está definida", out)
        self.assertEqual(sum(1 for l in out.splitlines() if l.startswith(("Error", "Comando desconocido"))),
                         self.ERRORES_A_PROPOSITO, out)
        for esperado in ["$hub = 2666: mayor número de amigos (240)",
                         "> separacion $sep_a $sep_b   [separacion 1 341]\nGrados de separación entre 1 y 341: sin camino",
                         "Cadena más sólida entre 1 y 341: sin camino",
                         "Red troncal: peso total 172,175, 2,997 amistades, 3 árboles",
                         "Usuarios a 3 saltos o menos de 1064: 0\n[]",
                         "Sugerencias para 1064, como (id, amigos_en_comun): 0\n[]",
                         "Usuarios cuyo nombre empieza con «osc»:",
                         "Error: un usuario no puede ser amigo de sí mismo"]:
            self.assertIn(esperado, out)

    def test_demo_por_stdin(self):
        with open(DEMO, "rb") as f:
            entrada = f.read()
        with tempfile.TemporaryDirectory() as d:
            code, out = correr([apoyo.PEQUENO], cwd=d, entrada=entrada)
        self.revisar_sin_fallas(code, out)
        self.assertIn("$aislado = 11: sin amigos, Óscar Gómez Medina", out)

    def test_demo_con_conjunto_sintetico(self):
        with tempfile.TemporaryDirectory() as d:
            ConjuntoSintetico.escribir(None, d, ConjuntoSintetico.USUARIOS, ConjuntoSintetico.AMISTADES)
            code, out = correr([d, "--script", DEMO], cwd=d)
        self.revisar_sin_fallas(code, out)
        self.assertIn("Advertencias: amistad repetida: 1", out)
        self.assertIn("$aislado = ninguno en este conjunto", out)
        self.assertIn("Error: $aislado no está definida: este conjunto no tiene ese caso", out)


if __name__ == "__main__":
    unittest.main()
