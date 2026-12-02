"""Punto de entrada: python socialtam.py <carpeta>

Carga la red, imprime el resumen y abre una REPL que lee comandos de stdin
(funciona también con `python socialtam.py <carpeta> < demo.txt`).
Fase 2: separacion, ksaltos, sugerir. La REPL completa llega en la fase 5.
"""
from __future__ import annotations

import sys

from typing import Callable

from busqueda import grados_separacion, usuarios_a_k_saltos
from carga import ErrorCarga
from grafo import Grafo
from sugerencias import sugerir_amigos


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


# ---------- REPL ----------
def _entero(tok: str, que: str) -> int:
    try:
        return int(tok)
    except ValueError:
        raise ValueError(f"{que} debe ser un entero, no {tok!r}") from None


def _args(args: list[str], minimo: int, maximo: int, uso: str) -> None:
    if not minimo <= len(args) <= maximo:
        raise ValueError(f"uso: {uso}")


def cmd_separacion(g: Grafo, args: list[str]) -> str:
    _args(args, 2, 2, "separacion a b")
    a, b = _entero(args[0], "a"), _entero(args[1], "b")
    d = grados_separacion(g, a, b)
    return f"Grados de separación entre {a} y {b}: {'sin camino' if d is None else d}"


def cmd_ksaltos(g: Grafo, args: list[str]) -> str:
    _args(args, 2, 2, "ksaltos u k")
    u, k = _entero(args[0], "u"), _entero(args[1], "k")
    ids = usuarios_a_k_saltos(g, u, k)
    return f"Usuarios a {k} saltos o menos de {u}: {len(ids)}\n{ids}"


def cmd_sugerir(g: Grafo, args: list[str]) -> str:
    _args(args, 1, 2, "sugerir u [limite]")
    u = _entero(args[0], "u")
    limite = _entero(args[1], "limite") if len(args) == 2 else None
    if limite is not None and limite < 0:
        raise ValueError("el límite no puede ser negativo")
    pares = sugerir_amigos(g, u)
    mostrados = pares if limite is None else pares[:limite]
    extra = f" (se muestran {len(mostrados)})" if len(mostrados) < len(pares) else ""
    return f"Sugerencias para {u}, como (id, amigos_en_comun): {len(pares)}{extra}\n{mostrados}"


AYUDA = """Comandos:
  separacion a b        saltos de amistad entre a y b, o "sin camino"
  ksaltos u k           usuarios a k saltos o menos de u (sin incluir a u)
  sugerir u [limite]    amigos de amigos de u, por amigos en común (limite solo recorta lo mostrado)
  ayuda                 esta lista
  salir                 termina"""

COMANDOS: dict[str, Callable[[Grafo, list[str]], str]] = {
    "separacion": cmd_separacion,
    "ksaltos": cmd_ksaltos,
    "sugerir": cmd_sugerir,
}


def ejecutar(g: Grafo, linea: str) -> str | None:
    """Ejecuta una línea de la REPL y devuelve el texto a imprimir; None = salir.

    Nunca lanza: una entrada inválida produce un mensaje, no un traceback.
    """
    partes = linea.split()
    if not partes or partes[0].startswith("#"):
        return ""
    cmd, args = partes[0].lower(), partes[1:]
    if cmd == "salir":
        return None
    if cmd == "ayuda":
        return AYUDA
    if cmd not in COMANDOS:
        return f"Comando desconocido: {cmd}. Escribe «ayuda»."
    try:
        return COMANDOS[cmd](g, args)
    except ValueError as e:
        return f"Error: {e}"
    except Exception as e:      # último recurso: la demo no debe caerse
        return f"Error inesperado ({type(e).__name__}): {e}"


def repl(g: Grafo) -> None:
    """Lee comandos de stdin hasta «salir» o fin de archivo."""
    interactivo = sys.stdin.isatty()
    if interactivo:
        print("\nEscribe «ayuda» para ver los comandos.")
    while True:
        try:
            linea = input("> " if interactivo else "")
        except EOFError:
            break
        except KeyboardInterrupt:
            print()
            break
        if not interactivo and linea.strip():
            print(f"> {linea.strip()}")     # eco: con < demo.txt se ve qué se ejecutó
        salida = ejecutar(g, linea)
        if salida is None:
            break
        if salida:
            print(salida)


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
    repl(g)
    return 0


if __name__ == "__main__":
    # En una consola de Windows (cp1252) un carácter no representable no debe tumbar la demo.
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv))
