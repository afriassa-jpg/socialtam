"""3.5 Búsqueda por prefijo: Trie propio sobre el nombre completo normalizado.

Cada nodo representa un prefijo y guarda, en orden ascendente, los ids de los
usuarios cuyo nombre normalizado empieza con ese prefijo. Como los usuarios se
insertan en orden ascendente de id, cada lista queda ordenada sin ordenar nada.
  - Consulta de un prefijo de longitud p con r resultados: O(p + r). No recorre
    usuarios: baja p nodos y copia la lista del último.
  - Memoria: O(Σ longitudes de los nombres) nodos e ids guardados.
Alternativas: arreglo ordenado de nombres con bisect, O(p log n + r); recorrido
lineal comparando cada nombre, O(n·p) por consulta (lo prohíbe el enunciado).
"""
from __future__ import annotations

import bisect
import unicodedata


def normalizar(texto: str) -> str:
    """Forma canónica para comparar nombres: casefold, sin acentos y espacios colapsados.

    casefold() es la versión agresiva de lower() (p. ej. "ß" → "ss"). NFD separa
    cada letra acentuada en letra base + marca combinante ("Ó" → "O" + "◌́"); las
    marcas se descartan, así Ó → o y ñ → n. Tiempo y espacio O(len(texto)).
    Casos borde: solo espacios → ""; espacios repetidos o en los extremos se colapsan.
    """
    descompuesto = unicodedata.normalize("NFD", texto.casefold())
    sin_marcas = "".join(c for c in descompuesto if not unicodedata.combining(c))
    return " ".join(sin_marcas.split())


class _Nodo:
    __slots__ = ("hijos", "ids")

    def __init__(self) -> None:
        self.hijos: dict[str, _Nodo] = {}   # carácter → hijo; dict porque el alfabeto no es fijo
        self.ids: list[int] = []            # ids cuyo nombre pasa por este nodo, ascendentes


class Trie:
    """Trie de nombres normalizados → ids, con resultados ya ordenados por id."""

    def __init__(self) -> None:
        self.raiz = _Nodo()
        self.nodos = 1

    def insertar(self, nombre: str, uid: int) -> None:
        """Inserta el nombre de uid manteniendo cada lista de ids en orden ascendente.

        Usa bisect para insertar en orden (sin duplicados), de modo que los ids
        pueden llegar en cualquier orden. La raíz no guarda ids (el prefijo vacío
        no es una consulta válida). Un nombre vacío solo se registra.
        """
        nodo = self.raiz
        for c in normalizar(nombre):
            hijo = nodo.hijos.get(c)
            if hijo is None:
                hijo = nodo.hijos[c] = _Nodo()
                self.nodos += 1
            pos = bisect.bisect_left(hijo.ids, uid)
            if pos == len(hijo.ids) or hijo.ids[pos] != uid:
                hijo.ids.insert(pos, uid)
            nodo = hijo

    def eliminar(self, nombre: str, uid: int) -> None:
        """Elimina a uid de todos los prefijos de nombre, si estaba presente."""
        nodo = self.raiz
        for c in normalizar(nombre):
            nodo = nodo.hijos.get(c)
            if nodo is None:
                return
            pos = bisect.bisect_left(nodo.ids, uid)
            if pos < len(nodo.ids) and nodo.ids[pos] == uid:
                nodo.ids.pop(pos)

    def buscar(self, prefijo: str) -> list[int]:
        """Ids (ascendentes) cuyo nombre completo normalizado empieza con el prefijo normalizado.

        Tiempo O(p + r): p pasos para bajar y r para copiar la lista (la copia
        evita que quien llama modifique el Trie). Espacio O(r).
        Casos borde: mayúsculas y acentos no importan ("ÓSC" = "osc"); el prefijo
        se compara contra el inicio del nombre completo ("mar" encuentra a Mariana,
        no a "Ana Martínez"); sin coincidencias → []; prefijo vacío o de solo
        espacios → ValueError.
        """
        clave = normalizar(prefijo)
        if not clave:
            raise ValueError("el texto de búsqueda está vacío")
        nodo = self.raiz
        for c in clave:
            nodo = nodo.hijos.get(c)
            if nodo is None:
                return []
        return list(nodo.ids)
