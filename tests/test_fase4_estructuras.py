"""Fase 4: Trie, AVL, Skip List, ranking y actualizaciones contra oráculos de fuerza bruta."""
from __future__ import annotations

import os
import random
import subprocess
import sys
import tempfile
import unittest

import socialtam
from avl import AVL
from ranking import Ranking
from skiplist import SkipList
from tests import apoyo
from trie import Trie, normalizar


# ---------- oráculos ----------
def buscar_lineal(g, prefijo: str) -> list[int]:
    """Recorrido lineal O(n·p): compara el prefijo con cada nombre normalizado."""
    p = normalizar(prefijo)
    return sorted(u for u, us in g.usuarios.items() if normalizar(us.nombre).startswith(p))


def ranking_fuerza_bruta(g) -> list[tuple[int, int]]:
    """Ordenar a todos por (−grado, id): O(n log n)."""
    return sorted(((u, len(v)) for u, v in g.adj.items()), key=lambda p: (-p[1], p[0]))


# ---------- Trie ----------
class Normalizar(unittest.TestCase):
    def test_acentos_mayusculas_y_espacios(self):
        self.assertEqual(normalizar("Óscar Gómez Medina"), "oscar gomez medina")
        self.assertEqual(normalizar("ÁNGEL"), "angel")
        self.assertEqual(normalizar("Ñandú  Peña "), "nandu pena")
        self.assertEqual(normalizar("  MAR\t"), "mar")
        self.assertEqual(normalizar("   "), "")


class BusquedaPrefijo(unittest.TestCase):
    def comparar_todos_los_prefijos(self, g):
        nombres = [normalizar(us.nombre) for us in g.usuarios.values()]
        prefijos = {n[:3] for n in nombres if len(n) >= 3}
        for p in sorted(prefijos):
            esperado = buscar_lineal(g, p)
            self.assertEqual(g.trie.buscar(p), esperado, p)
            self.assertEqual(g.trie.buscar(p.upper()), esperado, p.upper())
        return prefijos

    def test_pequeno_todos_los_prefijos_de_3(self):
        self.comparar_todos_los_prefijos(apoyo.pequeno())

    def test_grande_todos_los_prefijos_de_3(self):
        prefijos = self.comparar_todos_los_prefijos(apoyo.grande())
        self.assertGreater(len(prefijos), 50)

    def test_prefijos_de_toda_longitud_en_pequeno(self):
        g = apoyo.pequeno()
        for us in g.usuarios.values():
            n = normalizar(us.nombre)
            for i in range(1, len(n) + 1):
                self.assertEqual(g.trie.buscar(n[:i]), buscar_lineal(g, n[:i]), n[:i])

    def test_aislado_con_acento(self):
        g = apoyo.pequeno()
        for consulta in ("osc", "OSC", "Ósc", "óSC", "  osc  ", "oscar gomez", "Óscar  Gómez Medina"):
            self.assertIn(11, g.trie.buscar(consulta), consulta)
        self.assertEqual(g.trie.buscar("oscar gomez"), [11])

    def test_mar_en_grande(self):
        self.assertEqual(len(apoyo.grande().trie.buscar("mar")), 155)

    def test_82_nombres_con_vocal_acentuada(self):
        g = apoyo.grande()
        acentuados = [u for u, us in g.usuarios.items() if us.nombre[:1] in "ÁÉÍÓÚáéíóú"]
        self.assertEqual(len(acentuados), 82)
        for u in acentuados:
            nombre = g.usuarios[u].nombre
            self.assertIn(u, g.trie.buscar(nombre[:3]))                  # con acento
            self.assertIn(u, g.trie.buscar(normalizar(nombre)[:3]))      # sin acento

    def test_compara_contra_el_inicio_del_nombre_completo(self):
        g = apoyo.grande()
        for u in g.trie.buscar("mar"):
            self.assertTrue(normalizar(g.nombre(u)).startswith("mar"))
        # Hay apellidos Martínez que no empiezan el nombre: no deben aparecer.
        con_apellido = [u for u, us in g.usuarios.items()
                        if "martinez" in normalizar(us.nombre) and not normalizar(us.nombre).startswith("mar")]
        self.assertTrue(con_apellido)
        self.assertFalse(set(con_apellido) & set(g.trie.buscar("mar")))

    def test_sin_resultados(self):
        g = apoyo.grande()
        for p in ("zzz", "xq", "qqq", "mariana zzz", "a" * 200, "1"):
            self.assertEqual(g.trie.buscar(p), buscar_lineal(g, p))
            self.assertEqual(g.trie.buscar(p), [])

    def test_vacio_es_error(self):
        g = apoyo.pequeno()
        for p in ("", "   ", "\t"):
            with self.assertRaises(ValueError):
                g.trie.buscar(p)

    def test_resultado_es_copia(self):
        g = apoyo.pequeno()
        r = g.trie.buscar("osc")
        r.append(-1)
        self.assertNotIn(-1, g.trie.buscar("osc"))

    def test_ids_no_consecutivos_y_orden_de_insercion(self):
        t = Trie()
        for uid, nombre in ((7, "Mariana Ruiz"), (42, "marco Pérez"), (1000, "MARCELA Díaz"), (1001, "Ana Mar")):
            t.insertar(nombre, uid)
        self.assertEqual(t.buscar("mar"), [7, 42, 1000])
        self.assertEqual(t.buscar("marc"), [42, 1000])
        # Insertar un id menor después mantiene el orden ascendente y evita duplicados
        t.insertar("María López", 5)
        t.insertar("María López", 5)
        self.assertEqual(t.buscar("mar"), [5, 7, 42, 1000])
        # Eliminar quita el id de todos sus prefijos
        t.eliminar("marco Pérez", 42)
        self.assertEqual(t.buscar("mar"), [5, 7, 1000])
        self.assertEqual(t.buscar("marc"), [1000])


# ---------- AVL y Skip List ----------
class ConjuntosOrdenados(unittest.TestCase):
    OPERACIONES = 10_000

    def ejercitar(self, estructura, verificar_cada: int):
        """10⁴ inserciones y eliminaciones aleatorias contra sorted() de un set."""
        rnd = random.Random(2026)
        referencia: set[tuple[int, int]] = set()
        universo = [(-g, u) for g in range(25) for u in range(20)]     # 500 claves como las del ranking
        for i in range(self.OPERACIONES):
            clave = rnd.choice(universo)
            if clave in referencia:
                estructura.eliminar(clave)
                referencia.remove(clave)
            else:
                estructura.insertar(clave)
                referencia.add(clave)
            esperado = sorted(referencia)
            self.assertEqual(len(estructura), len(referencia))
            k = rnd.randint(0, 30)
            self.assertEqual(estructura.primeros(k), esperado[:k])
            self.assertEqual(clave in estructura, clave in referencia)
            if i % verificar_cada == 0:
                self.assertEqual(estructura.en_orden(), esperado)
                estructura.verificar()
        self.assertEqual(estructura.en_orden(), sorted(referencia))
        estructura.verificar()

    def test_avl_contra_sorted_verificando_cada_operacion(self):
        # Orden BST, |balance| ≤ 1 y alturas después de cada una de las 10⁴ operaciones.
        self.ejercitar(AVL(), verificar_cada=1)

    def test_skiplist_contra_sorted(self):
        self.ejercitar(SkipList(), verificar_cada=1)

    def test_avl_altura_logaritmica_con_insercion_ordenada(self):
        # Insertar en orden es el peor caso de un BST sin balancear (altura n).
        a = AVL()
        for i in range(4096):
            a.insertar(i)
        a.verificar()
        self.assertLessEqual(a.altura(), 1.4405 * 13)       # 1.44·log₂(n + 2)
        for i in range(0, 4096, 2):
            a.eliminar(i)
        a.verificar()
        self.assertEqual(a.en_orden(), list(range(1, 4096, 2)))

    def test_errores_no_modifican(self):
        for e in (AVL(), SkipList()):
            for c in (5, 1, 9):
                e.insertar(c)
            with self.assertRaises(KeyError):
                e.insertar(5)
            with self.assertRaises(KeyError):
                e.eliminar(7)
            with self.assertRaises(ValueError):
                e.primeros(-1)
            self.assertEqual((e.en_orden(), len(e)), ([1, 5, 9], 3))
            e.verificar()

    def test_vacios(self):
        for e in (AVL(), SkipList()):
            self.assertEqual((e.en_orden(), e.primeros(5), len(e)), ([], [], 0))
            with self.assertRaises(KeyError):
                e.eliminar(1)
            e.verificar()


# ---------- ranking ----------
class RankingInicial(unittest.TestCase):
    def test_contra_fuerza_bruta(self):
        for g in (apoyo.pequeno(), apoyo.grande()):
            self.assertEqual(g.ranking.top(g.n), ranking_fuerza_bruta(g))
            g.ranking.arbol.verificar()

    def test_pequeno(self):
        g = apoyo.pequeno()
        self.assertEqual(g.ranking.top(1), [(27, 10)])
        self.assertEqual(g.ranking.top(g.n)[-1], (11, 0))           # el aislado sí está

    def test_hubs_y_empates_en_grande(self):
        g = apoyo.grande()
        top = g.ranking.top(10)
        self.assertEqual(top[0], (2666, 240))
        self.assertTrue(all(205 <= d <= 240 for _, d in top))
        self.assertLess(top.index((635, 220)), top.index((2827, 220)))     # empate: menor id primero
        self.assertLess(top.index((1482, 211)), top.index((2588, 211)))
        self.assertEqual(g.ranking.top(11)[-1][1], 26)                     # después de los 10 hubs
        self.assertEqual(g.ranking.top(g.n)[-1], (1064, 0))

    def test_k_borde(self):
        g = apoyo.pequeno()
        self.assertEqual(g.ranking.top(0), [])
        self.assertEqual(len(g.ranking.top(g.n + 100)), g.n)
        for k in (-1, 2.5, "3", True):
            with self.assertRaises(ValueError):
                g.ranking.top(k)

    def test_skiplist_da_el_mismo_ranking(self):
        g = apoyo.grande()
        r = Ranking({u: len(v) for u, v in g.adj.items()}, estructura="skiplist")
        self.assertEqual(r.top(g.n), g.ranking.top(g.n))
        with self.assertRaises(ValueError):
            Ranking({}, estructura="heap")


class RankingTrasActualizar(unittest.TestCase):
    def test_agregar_y_eliminar_deja_el_ranking_identico(self):
        for carpeta, a, b in ((apoyo.PEQUENO, 11, 1), (apoyo.GRANDE, 1064, 2666), (apoyo.GRANDE, 635, 1)):
            g = apoyo.cargar_nuevo(carpeta)
            antes = g.ranking.top(g.n)
            g.agregar_amistad(a, b, 7)
            self.assertNotEqual(g.ranking.top(g.n), antes)
            self.assertEqual(g.ranking.top(g.n), ranking_fuerza_bruta(g))
            g.eliminar_amistad(a, b)
            self.assertEqual(g.ranking.top(g.n), antes)
            g.ranking.arbol.verificar()

    def test_el_ranking_refleja_el_cambio(self):
        g = apoyo.cargar_nuevo(apoyo.GRANDE)
        g.agregar_amistad(2827, 1, 3)               # 2827 pasa a 221 y supera a 635 (220)
        top = g.ranking.top(5)
        self.assertLess(top.index((2827, 221)), top.index((635, 220)))
        g.eliminar_amistad(2666, next(iter(sorted(g.adj[2666]))))
        self.assertIn((2666, 239), g.ranking.top(1))
        g.agregar_amistad(1064, 2, 0)               # el aislado deja de tener 0 amigos
        self.assertNotIn((1064, 0), g.ranking.top(g.n))
        self.assertIn((1064, 1), g.ranking.top(g.n))

    def test_rechazos_no_modifican_el_ranking(self):
        g = apoyo.cargar_nuevo(apoyo.PEQUENO)
        a, b = next((a, b) for a in sorted(g.adj) for b in sorted(g.adj[a]))
        antes = g.ranking.top(g.n)
        for f in (lambda: g.agregar_amistad(5, 5, 1), lambda: g.agregar_amistad(5, 999, 1),
                  lambda: g.agregar_amistad(a, b, 3), lambda: g.agregar_amistad(11, 1, -1),
                  lambda: g.agregar_amistad(11, 1, 2.5), lambda: g.eliminar_amistad(11, 1),
                  lambda: g.eliminar_amistad(5, 999)):
            with self.assertRaises(ValueError):
                f()
            self.assertEqual(g.ranking.top(g.n), antes)
        g.ranking.arbol.verificar()

    def test_cambios_aleatorios_contra_fuerza_bruta(self):
        g = apoyo.cargar_nuevo(apoyo.GRANDE)
        rnd = random.Random(2026)
        ids = sorted(g.adj)
        hubs = [u for u, _ in g.ranking.top(10)]
        cambios = []
        for i in range(2000):
            a = rnd.choice(hubs) if i % 4 == 0 else rnd.choice(ids)    # mover también la cima
            b = rnd.choice(sorted(g.adj[a])) if g.adj[a] and rnd.random() < 0.5 else rnd.choice(ids)
            if a == b:
                continue
            if g.son_amigos(a, b):
                cambios.append(("eliminar", a, b, g.eliminar_amistad(a, b)))
            else:
                w = rnd.randint(0, 100)
                g.agregar_amistad(a, b, w)
                cambios.append(("agregar", a, b, w))
            if i % 100 == 0:
                self.assertEqual(g.ranking.top(g.n), ranking_fuerza_bruta(g))
                g.ranking.arbol.verificar()
        self.assertEqual(g.ranking.top(g.n), ranking_fuerza_bruta(g))
        # Deshacer todo en orden inverso devuelve el ranking original.
        for op, a, b, w in reversed(cambios):
            if op == "agregar":
                g.eliminar_amistad(a, b)
            else:
                g.agregar_amistad(a, b, w)
        self.assertEqual(g.ranking.top(g.n), apoyo.grande().ranking.top(g.n))
        g.ranking.arbol.verificar()


# ---------- CLI ----------
class ComandosCLIFase4(unittest.TestCase):
    def test_buscar_y_ranking(self):
        g = apoyo.pequeno()
        e = lambda linea: socialtam.ejecutar(g, linea)
        self.assertTrue(e("buscar ÓSC").startswith("Usuarios cuyo nombre empieza con «ÓSC»: 2\n[11, 22]\n  11 Óscar Gómez Medina"))
        self.assertEqual(e("buscar zzz"), "Usuarios cuyo nombre empieza con «zzz»: 0\n[]")
        self.assertIn(str(g.trie.buscar("oscar gomez")), e("buscar Oscar   Gomez"))
        self.assertEqual(e("ranking 2"), f"Top 2 por número de amigos, como (id, número_de_amigos): 2\n{g.ranking.top(2)}")
        self.assertEqual(e("ranking 0"), "Top 0 por número de amigos, como (id, número_de_amigos): 0\n[]")
        self.assertTrue(e("ranking 1000").startswith("Top 1000 por número de amigos, como (id, número_de_amigos): 30\n"))

    def test_agregar_eliminar_actualizan_ranking(self):
        g = apoyo.cargar_nuevo(apoyo.PEQUENO)
        e = lambda linea: socialtam.ejecutar(g, linea)
        antes = e("ranking 30")
        self.assertEqual(e("agregar 11 27 4"), "Amistad 11–27 agregada con 4 interacciones; ahora 11 tiene 1 amigo y 27 tiene 11 amigos")
        self.assertTrue(e("ranking 1").endswith("[(27, 11)]"))
        self.assertEqual(e("eliminar 27 11"), "Amistad 27–11 eliminada (tenía 4 interacciones); ahora 27 tiene 10 amigos y 11 tiene 0 amigos")
        self.assertEqual(e("ranking 30"), antes)

    def test_entradas_invalidas_nunca_truenan(self):
        g = apoyo.cargar_nuevo(apoyo.PEQUENO)
        a, b = next((a, b) for a in sorted(g.adj) for b in sorted(g.adj[a]))
        malas = ["buscar", "buscar    ", "ranking", "ranking x", "ranking -1", "ranking 1 2", "ranking 2.5",
                 "agregar", "agregar 1 2", "agregar 1 2 x", "agregar 1 2 -3", "agregar 1 2 2.5", "agregar 5 5 1",
                 "agregar 1 999 3", f"agregar {a} {b} 3", f"agregar {b} {a} 3", "agregar a b c",
                 "eliminar", "eliminar 1", "eliminar 11 1", "eliminar 1 999", "eliminar x y", "eliminar 1 2 3"]
        antes = g.ranking.top(g.n)
        for linea in malas:
            salida = socialtam.ejecutar(g, linea)
            self.assertIsInstance(salida, str, linea)
            self.assertTrue(salida.startswith("Error"), (linea, salida))
        self.assertEqual(g.ranking.top(g.n), antes)


class OpcionScript(unittest.TestCase):
    """--script archivo: comandos en UTF-8 (con BOM y CRLF, como los guarda el Bloc de notas)."""
    SCRIPT = os.path.join(apoyo.RAIZ, "socialtam.py")

    def correr(self, args, cwd, env_extra=None, entrada=None):
        env = dict(os.environ, **(env_extra or {}))
        p = subprocess.run([sys.executable, self.SCRIPT, *args], input=entrada, capture_output=True,
                           cwd=cwd, env=env, stdin=None if entrada is not None else subprocess.DEVNULL)
        return p.returncode, p.stdout.decode("utf-8").replace("\r\n", "\n"), p.stderr.decode("utf-8").replace("\r\n", "\n")

    def test_script_utf8_con_bom_y_crlf_desde_otro_directorio(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "mis comandos.txt")
            with open(ruta, "w", encoding="utf-8-sig", newline="\r\n") as f:
                f.write("buscar ÓSC\n\n# comentario\nranking 1\nagregar 11 27 4\nranking 1\neliminar 1 999\n"
                        "salir\nranking 2\n")
            # PYTHONIOENCODING=cp1252 simula la salida redirigida de Windows: igual debe salir UTF-8.
            code, out, err = self.correr([apoyo.PEQUENO, "--script", ruta], cwd=d,
                                         env_extra={"PYTHONIOENCODING": "cp1252"})
        self.assertEqual(code, 0, err)
        self.assertIn("> buscar ÓSC\nUsuarios cuyo nombre empieza con «ÓSC»: 2\n[11, 22]\n  11 Óscar Gómez Medina", out)
        self.assertIn("> ranking 1\nTop 1 por número de amigos, como (id, número_de_amigos): 1\n[(27, 10)]", out)
        self.assertIn("[(27, 11)]", out)
        self.assertIn("Error: no existe el usuario 999", out)
        self.assertNotIn("> ranking 2", out)            # nada después de «salir»
        self.assertNotIn("Traceback", out + err)

    def test_script_antes_de_la_carpeta(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "c.txt")
            with open(ruta, "w", encoding="utf-8") as f:
                f.write("ranking 1")                    # sin salto de línea final
            code, out, err = self.correr(["--script", ruta, apoyo.PEQUENO], cwd=d)
        self.assertEqual(code, 0, err)
        self.assertIn("[(27, 10)]", out)

    def test_stdin_utf8_aunque_la_consola_sea_cp1252(self):
        code, out, err = self.correr([apoyo.PEQUENO], cwd=apoyo.RAIZ, env_extra={"PYTHONIOENCODING": "cp1252"},
                                     entrada="﻿buscar óscar g\r\n".encode("utf-8"))
        self.assertEqual(code, 0, err)
        self.assertIn("> buscar óscar g\nUsuarios cuyo nombre empieza con «óscar g»: 1\n[11]", out)

    def test_errores_de_argumentos_y_script(self):
        with tempfile.TemporaryDirectory() as d:
            latin1 = os.path.join(d, "latin1.txt")
            with open(latin1, "w", encoding="latin-1") as f:
                f.write("buscar Óscar\n")
            casos = [([apoyo.PEQUENO, "--script"], "uso:"),
                     ([apoyo.PEQUENO, "--script", os.path.join(d, "no_existe.txt")], "Error en --script"),
                     ([apoyo.PEQUENO, "--script", latin1], "no está codificado en UTF-8"),
                     ([apoyo.PEQUENO, apoyo.GRANDE], "uso:"),
                     ([], "uso:")]
            for args, mensaje in casos:
                code, out, err = self.correr(args, cwd=d)
                self.assertEqual(code, 1, args)
                self.assertIn(mensaje, out, args)
                self.assertNotIn("Traceback", out + err)


if __name__ == "__main__":
    unittest.main()
