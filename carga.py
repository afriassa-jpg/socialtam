"""Lectura robusta de usuarios.csv y amistades.csv.

Este módulo solo lee y valida filas; no construye el grafo (eso es grafo.py).
Nunca lanza excepción por una fila mala: la omite y la cuenta como advertencia.
Solo lanza ErrorCarga si falta un archivo o una columna obligatoria, o si el
archivo no se puede leer como UTF-8.
"""
from __future__ import annotations

import csv
import os
from collections import Counter
from dataclasses import dataclass, field
from typing import Iterator

COLUMNAS_USUARIOS = ("id", "nombre", "carrera", "semestre")
COLUMNAS_AMISTADES = ("usuario_a", "usuario_b", "interacciones_mes")

# Tipos de advertencia (claves del Counter); el texto es el que ve el usuario.
ADV_ID_NO_ENTERO = "id no entero"
ADV_USUARIO_REPETIDO = "id de usuario repetido"
ADV_PESO_NO_ENTERO = "interacciones no enteras"
ADV_PESO_NEGATIVO = "interacciones negativas"
ADV_AUTOAMISTAD = "autoamistad"
ADV_ID_DESCONOCIDO = "id que no está en usuarios"
ADV_PAR_REPETIDO = "amistad repetida"


class ErrorCarga(Exception):
    """Falta un archivo o una columna: no se puede construir la red."""


@dataclass(frozen=True)
class Usuario:
    id: int
    nombre: str
    carrera: str
    semestre: str


@dataclass
class DatosCrudos:
    """Resultado de la lectura: usuarios válidos, amistades válidas y advertencias."""
    usuarios: dict[int, Usuario] = field(default_factory=dict)
    amistades: list[tuple[int, int, int]] = field(default_factory=list)
    advertencias: Counter = field(default_factory=Counter)


def _entero(texto: str | None) -> int | None:
    """Convierte a int un campo ya sin espacios; None si no es un entero válido."""
    if texto is None:
        return None
    try:
        return int(texto)
    except ValueError:
        return None


def _leer_filas(ruta: str, columnas: tuple[str, ...]) -> Iterator[dict[str, str | None]]:
    """Itera las filas de un CSV como dicts {columna: valor sin espacios}.

    csv.DictReader con encoding="utf-8-sig" (tolera BOM) y newline="" (csv
    reconoce CRLF y LF). Las columnas se buscan por nombre de encabezado, sin
    importar orden, mayúsculas ni espacios. Omite líneas vacías (DictReader ya
    salta las totalmente vacías; aquí también las que solo tienen comas).
    Tiempo O(filas), espacio O(1) adicional: es un generador.
    Lanza ErrorCarga si el archivo no existe, no es UTF-8 o le falta una columna.
    """
    if not os.path.isfile(ruta):
        raise ErrorCarga(f"no existe el archivo {ruta}")
    try:
        with open(ruta, encoding="utf-8-sig", newline="") as f:
            lector = csv.DictReader(f)
            if lector.fieldnames is None:
                raise ErrorCarga(f"{ruta} está vacío (falta el encabezado)")
            # Normaliza los encabezados: " ID " y "id" son la misma columna.
            lector.fieldnames = [(c or "").strip().lower() for c in lector.fieldnames]
            faltan = [c for c in columnas if c not in lector.fieldnames]
            if faltan:
                raise ErrorCarga(f"a {ruta} le faltan las columnas: {', '.join(faltan)}")
            for fila in lector:
                # Fila corta: DictReader pone None en las columnas que faltan.
                valores = {c: (fila[c].strip() if fila[c] is not None else None) for c in columnas}
                if not any(valores.values()):   # línea de solo comas
                    continue
                yield valores
    except csv.Error as e:      # p. ej., un campo mayor que csv.field_size_limit()
        raise ErrorCarga(f"{ruta} no es un CSV válido: {e}") from None
    except UnicodeDecodeError:
        raise ErrorCarga(f"{ruta} no está codificado en UTF-8") from None
    except OSError as e:
        raise ErrorCarga(f"no se pudo leer {ruta}: {e.strerror}") from None


def leer_carpeta(carpeta: str) -> DatosCrudos:
    """Lee <carpeta>/usuarios.csv y <carpeta>/amistades.csv.

    Tiempo O(n + m) esperado (cada fila cuesta O(1) en dict/set); espacio O(n + m).
    Casos borde: BOM, CRLF, líneas vacías, columnas en otro orden; filas con id o
    peso no entero, peso negativo, autoamistad, id desconocido (no se crean
    usuarios fantasma), par repetido en cualquier orden o usuario repetido (se
    conserva el primero) se omiten y se cuentan en `advertencias`.
    Lanza ErrorCarga si falta un archivo o una columna, o si no es UTF-8.
    """
    datos = DatosCrudos()
    adv = datos.advertencias

    for fila in _leer_filas(os.path.join(carpeta, "usuarios.csv"), COLUMNAS_USUARIOS):
        uid = _entero(fila["id"])
        if uid is None:
            adv[ADV_ID_NO_ENTERO] += 1
        elif uid in datos.usuarios:
            adv[ADV_USUARIO_REPETIDO] += 1
        else:
            datos.usuarios[uid] = Usuario(uid, " ".join((fila["nombre"] or "").split()),
                                          fila["carrera"] or "", fila["semestre"] or "")

    vistos: set[tuple[int, int]] = set()
    for fila in _leer_filas(os.path.join(carpeta, "amistades.csv"), COLUMNAS_AMISTADES):
        a, b = _entero(fila["usuario_a"]), _entero(fila["usuario_b"])
        w = _entero(fila["interacciones_mes"])
        if a is None or b is None:
            adv[ADV_ID_NO_ENTERO] += 1
        elif w is None:
            adv[ADV_PESO_NO_ENTERO] += 1
        elif w < 0:
            adv[ADV_PESO_NEGATIVO] += 1
        elif a == b:
            adv[ADV_AUTOAMISTAD] += 1
        elif a not in datos.usuarios or b not in datos.usuarios:
            adv[ADV_ID_DESCONOCIDO] += 1
        else:
            par = (a, b) if a < b else (b, a)   # no dirigida: (23,27) == (27,23)
            if par in vistos:
                adv[ADV_PAR_REPETIDO] += 1
            else:
                vistos.add(par)
                datos.amistades.append((a, b, w))
    return datos
