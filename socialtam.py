"""Punto de entrada: python socialtam.py <carpeta>

Fase 1: carga la red e imprime el resumen. La REPL llega en la fase 5.
"""
from __future__ import annotations

import sys

from carga import ErrorCarga
from grafo import Grafo


def _num(x: float) -> str:
    """12.0 → "12"; 19.5 → "19.5". Las medianas con n par salen como float."""
    return str(int(x)) if x == int(x) else str(x)


def texto_resumen(g: Grafo) -> str:
    """Texto del resumen que se imprime al cargar. O(n log n + m)."""
    r = g.resumen()
    u, d = r["grado_max"]
    adv = r["advertencias"]
    lineas = [
        f"Usuarios: {r['usuarios']:,}   Amistades: {r['amistades']:,}",
        f"Componentes: {r['componentes']} (mayores: {', '.join(map(str, r['mayores']))})",
        f"Aislados: {len(r['aislados'])}" + (f" ({', '.join(map(str, r['aislados'][:10]))}"
                                              f"{'…' if len(r['aislados']) > 10 else ''})" if r['aislados'] else ""),
        f"Amistades con 0 interacciones: {r['ceros']}",
        f"Grado máximo: {d} (id {u})   Grado mediano: {_num(r['grado_mediano'])}",
        f"K = max(1, mediana de interacciones) = {_num(r['K'])}",
        "Advertencias: " + (", ".join(f"{k}: {v}" for k, v in sorted(adv.items())) if adv else "ninguna"),
        f"Tiempo de carga: {r['tiempo_carga'] * 1000:.1f} ms",
    ]
    return "\n".join(lineas)


def main(argv: list[str]) -> int:
    """Carga la carpeta de argv[1] e imprime el resumen. Devuelve el código de salida."""
    if len(argv) != 2:
        print("uso: python socialtam.py <carpeta con usuarios.csv y amistades.csv>")
        return 1
    try:
        g = Grafo.desde_carpeta(argv[1])
    except ErrorCarga as e:
        print(f"Error al cargar: {e}")
        return 1
    print(texto_resumen(g))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
