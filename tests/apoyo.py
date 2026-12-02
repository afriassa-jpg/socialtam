"""Utilidades compartidas por los tests: rutas a los conjuntos y cargas en caché."""
from __future__ import annotations

import functools
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.environ.get("SOCIALTAM_DATOS", os.path.join(RAIZ, "datos"))
PEQUENO = os.path.join(DATOS, "pequeno")
GRANDE = os.path.join(DATOS, "grande")


@functools.lru_cache(maxsize=None)
def _cargar(carpeta: str):
    from grafo import Grafo
    return Grafo.desde_carpeta(carpeta)


def pequeno():
    """Grafo de pequeño compartido (solo lectura). Para modificarlo, usar cargar_nuevo."""
    return _cargar(PEQUENO)


def grande():
    return _cargar(GRANDE)


def cargar_nuevo(carpeta: str):
    from grafo import Grafo
    return Grafo.desde_carpeta(carpeta)
