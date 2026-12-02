"""Fase 1: carga robusta y clase Grafo, contra los hechos verificados de los datos."""
from __future__ import annotations

import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

import carga
from grafo import Grafo
from tests import apoyo


def componentes_fuerza_bruta(g: Grafo) -> list[list[int]]:
    """Oráculo: Union-Find ingenuo sin compresión, independiente del BFS."""
    padre = {u: u for u in g.adj}

    def raiz(x):
        while padre[x] != x:
            x = padre[x]
        return x
    for a, b, _ in g.amistades():
        ra, rb = raiz(a), raiz(b)
        if ra != rb:
            padre[ra] = rb
    grupos: dict[int, list[int]] = {}
    for u in g.adj:
        grupos.setdefault(raiz(u), []).append(u)
    return sorted((sorted(c) for c in grupos.values()), key=lambda c: (-len(c), c[0]))


class HechosPequeno(unittest.TestCase):
    def setUp(self):
        self.g = apoyo.pequeno()
        self.r = self.g.resumen()

    def test_conteos(self):
        self.assertEqual(self.r["usuarios"], 30)
        self.assertEqual(self.r["amistades"], 71)
        self.assertEqual(self.r["componentes"], 3)
        self.assertEqual(self.r["mayores"], [26, 3, 1])
        self.assertEqual(self.r["aislados"], [11])
        self.assertEqual(self.r["ceros"], 3)
        self.assertEqual(self.r["grado_max"], (27, 10))
        self.assertEqual(self.g.K, 20)
        self.assertEqual(self.r["advertencias"], {})

    def test_acentos_y_aislado(self):
        self.assertEqual(self.g.nombre(11), "Óscar Gómez Medina")
        self.assertEqual(self.g.grado(11), 0)

    def test_componentes_contra_union_find(self):
        self.assertEqual(self.g.componentes(), componentes_fuerza_bruta(self.g))

    def test_simetria(self):
        for a, vec in self.g.adj.items():
            for b, w in vec.items():
                self.assertEqual(self.g.adj[b][a], w)


class HechosGrande(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = apoyo.grande()
        cls.r = cls.g.resumen()

    def test_conteos(self):
        self.assertEqual(self.r["usuarios"], 3000)
        self.assertEqual(self.r["amistades"], 19345)
        self.assertEqual(self.r["componentes"], 3)
        self.assertEqual(self.r["mayores"], [2987, 12, 1])
        self.assertEqual(self.r["aislados"], [1064])
        self.assertEqual(self.r["ceros"], 387)
        self.assertEqual(self.r["grado_mediano"], 12)
        self.assertEqual(self.g.K, 19)

    def test_hubs(self):
        top = sorted(self.g.adj, key=lambda u: (-self.g.grado(u), u))[:10]
        self.assertEqual(top[0], 2666)
        self.assertEqual(self.g.grado(2666), 240)
        self.assertTrue(all(205 <= self.g.grado(u) <= 240 for u in top))
        self.assertEqual((self.g.grado(635), self.g.grado(2827)), (220, 220))
        self.assertEqual((self.g.grado(1482), self.g.grado(2588)), (211, 211))
        self.assertLess(self.g.grado(sorted(self.g.adj, key=lambda u: -self.g.grado(u))[10]), 205)

    def test_vocales_acentuadas(self):
        n = sum(1 for u in self.g.usuarios.values() if u.nombre[0] in "ÁÉÍÓÚ")
        self.assertEqual(n, 82)

    def test_componentes_contra_union_find(self):
        self.assertEqual(self.g.componentes(), componentes_fuerza_bruta(self.g))


class HechosArchivos(unittest.TestCase):
    """Hecho verificado: los CSV entregados son UTF-8 con fin de línea CRLF."""

    def test_utf8_crlf(self):
        for conjunto in (apoyo.PEQUENO, apoyo.GRANDE):
            for nombre in ("usuarios.csv", "amistades.csv"):
                with open(os.path.join(conjunto, nombre), "rb") as f:
                    crudo = f.read()
                crudo.decode("utf-8")                                   # no lanza
                self.assertEqual(crudo.count(b"\r\n"), crudo.count(b"\n"), nombre)
                self.assertGreater(crudo.count(b"\r\n"), 0)


class IndependenciaDeOrdenEIds(unittest.TestCase):
    """Barajar filas, invertir (a, b) y renombrar ids a valores no consecutivos
    no cambia ningún resultado (regla 4 del enunciado)."""

    def test_pequeno_barajado_y_renombrado(self):
        base = apoyo.pequeno()
        rnd = random.Random(2026)
        for _ in range(5):
            nuevos = rnd.sample(range(1, 10**6), base.n)
            mapa = dict(zip(sorted(base.adj), nuevos))
            usuarios = [f"{mapa[u.id]},{u.nombre},{u.carrera},{u.semestre}" for u in base.usuarios.values()]
            amistades = [(f"{mapa[a]},{mapa[b]},{w}" if rnd.random() < 0.5 else f"{mapa[b]},{mapa[a]},{w}")
                         for a, b, w in base.amistades()]
            rnd.shuffle(usuarios)
            rnd.shuffle(amistades)
            with tempfile.TemporaryDirectory() as d:
                with open(os.path.join(d, "usuarios.csv"), "w", encoding="utf-8", newline="") as f:
                    f.write("\r\n".join(["id,nombre,carrera,semestre"] + usuarios) + "\r\n")
                with open(os.path.join(d, "amistades.csv"), "w", encoding="utf-8", newline="") as f:
                    f.write("\r\n".join(["usuario_a,usuario_b,interacciones_mes"] + amistades) + "\r\n")
                g = Grafo.desde_carpeta(d)
            esperado = {mapa[u]: {mapa[v]: w for v, w in vec.items()} for u, vec in base.adj.items()}
            self.assertEqual(g.adj, esperado)
            self.assertEqual(g.K, base.K)
            r, rb = g.resumen(), base.resumen()
            for clave in ("usuarios", "amistades", "componentes", "mayores", "ceros", "grado_mediano"):
                self.assertEqual(r[clave], rb[clave], clave)
            self.assertEqual(r["aislados"], [mapa[11]])
            self.assertEqual(r["grado_max"][1], 10)


class ActualizarRed(unittest.TestCase):
    def setUp(self):
        self.g = apoyo.cargar_nuevo(apoyo.PEQUENO)

    def test_agregar_y_eliminar(self):
        self.assertFalse(self.g.son_amigos(11, 1))
        self.g.agregar_amistad(11, 1, 5)
        self.assertTrue(self.g.son_amigos(1, 11))
        self.assertEqual((self.g.m, self.g.grado(11)), (72, 1))
        self.assertEqual(self.g.eliminar_amistad(1, 11), 5)
        self.assertEqual((self.g.m, self.g.grado(11)), (71, 0))
        self.assertFalse(self.g.son_amigos(11, 1))

    def test_rechazos_no_modifican(self):
        antes = {u: dict(v) for u, v in self.g.adj.items()}
        a, b = next((a, b) for a, b, _ in self.g.amistades())
        casos = [
            lambda: self.g.agregar_amistad(5, 5, 1),        # autoamistad
            lambda: self.g.agregar_amistad(5, 999, 1),      # id inexistente
            lambda: self.g.agregar_amistad(a, b, 3),        # ya son amigos
            lambda: self.g.agregar_amistad(b, a, 3),        # ya son amigos, orden inverso
            lambda: self.g.agregar_amistad(11, 1, -1),      # negativo
            lambda: self.g.agregar_amistad(11, 1, 2.5),     # no entero
            lambda: self.g.agregar_amistad(11, 1, "3"),     # no entero
            lambda: self.g.agregar_amistad(11, 1, True),    # bool no cuenta como entero
            lambda: self.g.eliminar_amistad(11, 1),         # no son amigos
            lambda: self.g.eliminar_amistad(5, 999),        # id inexistente
            lambda: self.g.eliminar_amistad(5, 5),          # autoamistad
        ]
        for caso in casos:
            with self.assertRaises(ValueError):
                caso()
        self.assertEqual(self.g.adj, antes)
        self.assertEqual(self.g.m, 71)

    def test_k_fijo_tras_actualizar(self):
        # K se calcula al cargar y no cambia: si cambiara, la solidez de cadenas
        # que no usan la amistad nueva también cambiaría.
        k = self.g.K
        self.g.agregar_amistad(11, 1, 2000)
        self.assertEqual(self.g.K, k)
        self.g.eliminar_amistad(11, 1)
        self.assertEqual(self.g.K, k)

    def test_componentes_tras_cambios_aleatorios(self):
        rnd = random.Random(2026)
        ids = sorted(self.g.adj)
        for _ in range(300):
            a, b = rnd.sample(ids, 2)
            if self.g.son_amigos(a, b):
                self.g.eliminar_amistad(a, b)
            else:
                self.g.agregar_amistad(a, b, rnd.randint(0, 100))
            self.assertEqual(self.g.componentes(), componentes_fuerza_bruta(self.g))


class ConjuntoSintetico(unittest.TestCase):
    """BOM, CRLF, columnas desordenadas, ids no consecutivos y todas las filas malas."""

    USUARIOS = ("﻿nombre, id ,carrera,semestre\r\n"
                "Ángel Ruiz,42,Computación,3\r\n"
                "\r\n"
                "  Óscar   Pérez ,7,Actuaría,1\r\n"
                "Beto Luna,1000,Derecho,9\r\n"
                "Duplicado,42,Derecho,9\r\n"          # id repetido: se conserva el primero
                "Sin id,abc,Derecho,9\r\n"            # id no entero
                ",,,\r\n")                            # solo comas: se ignora
    AMISTADES = ("interacciones_mes,usuario_b,usuario_a\r\n"
                 "10,42,1000\r\n"
                 "0,7,42\r\n"
                 "5,1000,42\r\n"                       # duplicado invertido de 1000–42
                 "3,7,7\r\n"                           # autoamistad
                 "3,9999,7\r\n"                        # id desconocido
                 "-2,1000,7\r\n"                       # negativo
                 "1.5,1000,7\r\n"                      # no entero
                 "x,1000,7\r\n"                        # no entero
                 "4,,7\r\n"                            # id vacío
                 "\r\n")

    def escribir(self, d, usuarios=None, amistades=None):
        for nombre, texto in (("usuarios.csv", usuarios), ("amistades.csv", amistades)):
            if texto is not None:
                with open(os.path.join(d, nombre), "w", encoding="utf-8", newline="") as f:
                    f.write(texto)

    def test_carga_con_advertencias(self):
        with tempfile.TemporaryDirectory() as d:
            self.escribir(d, self.USUARIOS, self.AMISTADES)
            g = Grafo.desde_carpeta(d)
        self.assertEqual(sorted(g.adj), [7, 42, 1000])
        self.assertEqual(g.nombre(42), "Ángel Ruiz")
        self.assertEqual(g.nombre(7), "Óscar Pérez")
        self.assertEqual(g.amistades(), [(7, 42, 0), (42, 1000, 10)])
        self.assertEqual(g.advertencias, {
            carga.ADV_USUARIO_REPETIDO: 1, carga.ADV_ID_NO_ENTERO: 2,
            carga.ADV_PAR_REPETIDO: 1, carga.ADV_AUTOAMISTAD: 1,
            carga.ADV_ID_DESCONOCIDO: 1, carga.ADV_PESO_NEGATIVO: 1,
            carga.ADV_PESO_NO_ENTERO: 2})
        self.assertEqual(g.componentes(), [[7, 42, 1000]])

    def test_orden_de_filas_no_importa(self):
        lineas = self.AMISTADES.split("\r\n")
        cuerpo = [l for l in lineas[1:] if l]
        resultados = set()
        rnd = random.Random(2026)
        for _ in range(20):
            rnd.shuffle(cuerpo)
            sin_dup = [l for l in cuerpo if l != "5,1000,42"]   # el duplicado sí depende del orden (se conserva el primero)
            with tempfile.TemporaryDirectory() as d:
                self.escribir(d, self.USUARIOS, "\r\n".join([lineas[0]] + sin_dup) + "\r\n")
                g = Grafo.desde_carpeta(d)
                resultados.add((tuple(g.amistades()), tuple(map(tuple, g.componentes()))))
        self.assertEqual(len(resultados), 1)

    def test_archivo_o_columna_faltante(self):
        with tempfile.TemporaryDirectory() as d:
            self.escribir(d, self.USUARIOS, None)
            with self.assertRaises(carga.ErrorCarga):
                Grafo.desde_carpeta(d)
            self.escribir(d, self.USUARIOS, "usuario_a,usuario_b\r\n1,2\r\n")
            with self.assertRaises(carga.ErrorCarga):
                Grafo.desde_carpeta(d)
            self.escribir(d, "", self.AMISTADES)
            with self.assertRaises(carga.ErrorCarga):
                Grafo.desde_carpeta(d)

    def test_archivo_no_utf8_o_csv_invalido(self):
        with tempfile.TemporaryDirectory() as d:
            self.escribir(d, None, self.AMISTADES)
            with open(os.path.join(d, "usuarios.csv"), "wb") as f:
                f.write("id,nombre,carrera,semestre\r\n1,Óscar,X,1\r\n".encode("latin-1"))
            with self.assertRaises(carga.ErrorCarga):
                Grafo.desde_carpeta(d)
            with open(os.path.join(d, "usuarios.csv"), "wb") as f:
                # Campo de 200 000 caracteres: supera csv.field_size_limit() y csv lanza csv.Error.
                f.write(b"id,nombre,carrera,semestre\r\n1," + b"A" * 200_000 + b",X,1\r\n")
            with self.assertRaises(carga.ErrorCarga):
                Grafo.desde_carpeta(d)

    def test_fila_corta_y_campos_extra(self):
        with tempfile.TemporaryDirectory() as d:
            self.escribir(d, "id,nombre,carrera,semestre\r\n1,A,X,1,sobra\r\n2,B\r\n3,C,X,1\r\n",
                          "usuario_a,usuario_b,interacciones_mes\r\n1,2\r\n2,3,4,sobra\r\n")
            g = Grafo.desde_carpeta(d)
        self.assertEqual(sorted(g.adj), [1, 2, 3])
        self.assertEqual(g.amistades(), [(2, 3, 4)])
        self.assertEqual(g.advertencias, {carga.ADV_PESO_NO_ENTERO: 1})

    def test_sin_amistades(self):
        with tempfile.TemporaryDirectory() as d:
            self.escribir(d, "id,nombre,carrera,semestre\n1,A,X,1\n2,B,X,1\n",
                          "usuario_a,usuario_b,interacciones_mes\n")
            g = Grafo.desde_carpeta(d)
        self.assertEqual((g.n, g.m, g.K), (2, 0, 1))
        self.assertEqual(g.componentes(), [[1], [2]])

    def test_cli_codigo_de_salida(self):
        script = os.path.join(apoyo.RAIZ, "socialtam.py")
        with tempfile.TemporaryDirectory() as d:
            p = subprocess.run([sys.executable, script, d], capture_output=True, text=True, cwd=d, stdin=subprocess.DEVNULL)
            self.assertEqual(p.returncode, 1)
            self.assertIn("no existe el archivo", p.stdout)
            self.assertNotIn("Traceback", p.stdout + p.stderr)
            p = subprocess.run([sys.executable, script, apoyo.PEQUENO], capture_output=True, text=True, cwd=d, stdin=subprocess.DEVNULL)
            self.assertEqual(p.returncode, 0)
            self.assertIn("Componentes: 3 (mayores: 26, 3, 1)", p.stdout)

    def test_cli_copia_renombrada_desde_otro_directorio(self):
        # Así se cargará el conjunto sorpresa: otra carpeta, otro nombre, otro cwd.
        script = os.path.join(apoyo.RAIZ, "socialtam.py")
        with tempfile.TemporaryDirectory() as d:
            copia = os.path.join(d, "sorpresa con espacios")
            shutil.copytree(apoyo.GRANDE, copia)
            p = subprocess.run([sys.executable, script, copia], capture_output=True, text=True,
                               cwd=d, encoding="utf-8", stdin=subprocess.DEVNULL)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("Usuarios: 3,000   Amistades: 19,345", p.stdout)
        self.assertIn("Componentes: 3 (mayores: 2987, 12, 1)", p.stdout)
        self.assertIn("Aislados: 1 (1064)", p.stdout)
        self.assertIn("Amistades con 0 interacciones: 387", p.stdout)
        self.assertIn("Grado máximo: 240 (id 2666)   Grado mediano: 12\n", p.stdout)
        self.assertIn("K = max(1, mediana de interacciones) = 19\n", p.stdout)
        self.assertIn("Advertencias: ninguna", p.stdout)


if __name__ == "__main__":
    unittest.main()
