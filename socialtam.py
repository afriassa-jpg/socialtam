"""Punto de entrada: python socialtam.py <carpeta> [--script archivo]

Carga la red, imprime el resumen y abre una REPL que lee comandos de stdin, o del
archivo de --script (UTF-8, con o sin BOM). Entrada y salida se configuran en
UTF-8 para que los acentos funcionen igual en Windows que en Linux.
Fases 2 a 4: separacion, ksaltos, sugerir, solida, troncal, buscar, ranking,
agregar, eliminar. La REPL completa llega en la fase 5.
"""
from __future__ import annotations

import sys
from typing import Callable, Iterable

from busqueda import grados_separacion, usuarios_a_k_saltos
from carga import ErrorCarga
from grafo import Grafo
from solidez import cadena_mas_solida, probabilidad
from sugerencias import sugerir_amigos
from troncal import guardar_csv, red_troncal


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


def cmd_solida(g: Grafo, args: list[str]) -> str:
    verbose = "-v" in args
    args = [x for x in args if x != "-v"]
    _args(args, 2, 2, "solida a b [-v]")
    a, b = _entero(args[0], "a"), _entero(args[1], "b")
    r = cadena_mas_solida(g, a, b)
    if r is None:
        return f"Cadena más sólida entre {a} y {b}: sin camino"
    s, cadena = r
    lineas = [f"Cadena más sólida entre {a} y {b}: solidez {s:.4f}, {len(cadena) - 1} saltos", str(cadena)]
    if verbose:
        for x, y in zip(cadena, cadena[1:]):
            w = g.adj[x][y]
            lineas.append(f"  {x} {g.nombre(x)} → {y} {g.nombre(y)}: "
                          f"{w} interacciones, p = {probabilidad(w, g.K):.4f}")
    return "\n".join(lineas)


MOSTRAR_TRONCAL = 30    # la lista completa puede tener miles de amistades: --archivo la guarda toda


def cmd_troncal(g: Grafo, args: list[str]) -> str:
    ruta = None
    if args:
        if len(args) != 2 or args[0] != "--archivo":
            raise ValueError("uso: troncal [--archivo ruta]")
        ruta = args[1]
    t = red_troncal(g)
    lineas = [f"Red troncal: peso total {t.peso_total:,}, {len(t.amistades):,} amistades, {t.arboles} árboles",
              "(a, b, interacciones):"]
    lineas += [str(e) for e in t.amistades[:MOSTRAR_TRONCAL]]
    if len(t.amistades) > MOSTRAR_TRONCAL:
        lineas.append(f"… se muestran {MOSTRAR_TRONCAL} de {len(t.amistades):,}; "
                      "usa «troncal --archivo ruta» para guardar la lista completa")
    if ruta is not None:
        try:
            guardar_csv(t, ruta)
        except OSError as e:
            raise ValueError(f"no se pudo escribir {ruta}: {e.strerror}") from None
        lineas.append(f"Lista completa guardada en {ruta}")
    return "\n".join(lineas)


MOSTRAR_NOMBRES = 10    # buscar imprime todos los ids y los nombres de los primeros


def cmd_buscar(g: Grafo, args: list[str]) -> str:
    if not args:
        raise ValueError("uso: buscar texto")
    texto = " ".join(args)
    ids = g.trie.buscar(texto)
    lineas = [f"Usuarios cuyo nombre empieza con «{texto}»: {len(ids)}", str(ids)]
    lineas += [f"  {u} {g.nombre(u)}" for u in ids[:MOSTRAR_NOMBRES]]
    if len(ids) > MOSTRAR_NOMBRES:
        lineas.append(f"  … nombres de {MOSTRAR_NOMBRES} de {len(ids)}")
    return "\n".join(lineas)


def cmd_ranking(g: Grafo, args: list[str]) -> str:
    _args(args, 1, 1, "ranking k")
    k = _entero(args[0], "k")
    pares = g.ranking.top(k)
    return f"Top {k} por número de amigos, como (id, número_de_amigos): {len(pares)}\n{pares}"


def _amigos(g: Grafo, u: int) -> str:
    d = g.grado(u)
    return f"{u} tiene {d} amigo{'' if d == 1 else 's'}"


def _grados(g: Grafo, a: int, b: int) -> str:
    return f"ahora {_amigos(g, a)} y {_amigos(g, b)}"


def cmd_agregar(g: Grafo, args: list[str]) -> str:
    _args(args, 3, 3, "agregar a b interacciones")
    a, b = _entero(args[0], "a"), _entero(args[1], "b")
    w = _entero(args[2], "interacciones")
    g.agregar_amistad(a, b, w)
    return f"Amistad {a}–{b} agregada con {w} interacciones; {_grados(g, a, b)}"


def cmd_eliminar(g: Grafo, args: list[str]) -> str:
    _args(args, 2, 2, "eliminar a b")
    a, b = _entero(args[0], "a"), _entero(args[1], "b")
    w = g.eliminar_amistad(a, b)
    return f"Amistad {a}–{b} eliminada (tenía {w} interacciones); {_grados(g, a, b)}"


AYUDA = """Comandos:
  separacion a b        saltos de amistad entre a y b, o "sin camino"
  ksaltos u k           usuarios a k saltos o menos de u (sin incluir a u)
  sugerir u [limite]    amigos de amigos de u, por amigos en común (limite solo recorta lo mostrado)
  solida a b [-v]       cadena de máxima solidez Π p(e); -v muestra cada salto
  troncal [--archivo ruta]  bosque de peso máximo; --archivo guarda la lista en CSV
  buscar texto          ids cuyo nombre completo empieza con texto (sin importar mayúsculas ni acentos)
  ranking k             los k usuarios con más amigos, como (id, número_de_amigos)
  agregar a b interacciones   agrega la amistad a–b (actualiza grafo y ranking)
  eliminar a b          elimina la amistad a–b (actualiza grafo y ranking)
  ayuda                 esta lista
  salir                 termina"""

COMANDOS: dict[str, Callable[[Grafo, list[str]], str]] = {
    "separacion": cmd_separacion,
    "ksaltos": cmd_ksaltos,
    "sugerir": cmd_sugerir,
    "solida": cmd_solida,
    "troncal": cmd_troncal,
    "buscar": cmd_buscar,
    "ranking": cmd_ranking,
    "agregar": cmd_agregar,
    "eliminar": cmd_eliminar,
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


def _lineas_stdin() -> Iterable[str]:
    """Líneas de la consola con prompt «> »; termina en fin de archivo o Ctrl+C."""
    while True:
        try:
            yield input("> ")
        except (EOFError, KeyboardInterrupt):
            print()
            return


def repl(g: Grafo, lineas: Iterable[str] | None = None) -> None:
    """Ejecuta comandos hasta «salir» o hasta que se acaben las líneas.

    lineas = None: lee de stdin (con prompt si es una consola). Si las líneas
    vienen de un archivo (--script o stdin redirigido) cada comando se imprime
    con eco «> comando», para que la salida muestre qué se ejecutó.
    """
    interactivo = lineas is None and sys.stdin.isatty()
    if interactivo:
        print("\nEscribe «ayuda» para ver los comandos.")
        lineas = _lineas_stdin()
    elif lineas is None:
        lineas = sys.stdin
    for linea in lineas:
        linea = linea.rstrip("\r\n")
        if not interactivo and linea.strip():
            print(f"> {linea.strip()}")
        salida = ejecutar(g, linea)
        if salida is None:
            break
        if salida:
            print(salida)


USO = "uso: python socialtam.py <carpeta con usuarios.csv y amistades.csv> [--script archivo]"


def leer_script(ruta: str) -> list[str]:
    """Líneas de un archivo de comandos en UTF-8 (tolera BOM y CRLF). ValueError si no se puede leer."""
    try:
        with open(ruta, encoding="utf-8-sig") as f:
            return f.read().splitlines()
    except UnicodeDecodeError:
        raise ValueError(f"{ruta} no está codificado en UTF-8") from None
    except OSError as e:
        raise ValueError(f"no se pudo leer {ruta}: {e.strerror}") from None


def main(argv: list[str]) -> int:
    """python socialtam.py <carpeta> [--script archivo]. Devuelve el código de salida.

    Código 1 (con mensaje, sin traceback) si los argumentos son incorrectos, si
    falta un archivo o columna de datos o si el script no se puede leer.
    """
    args = argv[1:]
    script = None
    if "--script" in args:
        i = args.index("--script")
        if i + 1 >= len(args):
            print(USO)
            return 1
        script = args[i + 1]
        del args[i:i + 2]
    if len(args) != 1:
        print(USO)
        return 1
    lineas = None
    if script is not None:
        try:
            lineas = leer_script(script)    # antes de cargar: un script ausente falla rápido
        except ValueError as e:
            print(f"Error en --script: {e}")
            return 1
    try:
        g = Grafo.desde_carpeta(args[0])
    except ErrorCarga as e:
        print(f"Error al cargar: {e}")
        return 1
    print(texto_resumen(g))
    repl(g, lineas)
    return 0


def configurar_utf8() -> None:
    """Entrada y salida en UTF-8, sin importar la página de códigos de la consola.

    En Windows, Python usa cp1252 cuando la salida se redirige a un archivo o a
    otro programa, y stdin redirigido también se decodifica con cp1252: «Óscar»
    se leería mal. utf-8-sig en stdin además descarta un BOM al inicio (el Bloc
    de notas lo agrega). errors="replace" en la salida: un carácter que la
    terminal no pueda mostrar se reemplaza en vez de tumbar la demo.
    """
    if sys.stdin is not None:
        sys.stdin.reconfigure(encoding="utf-8-sig", errors="replace")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


if __name__ == "__main__":
    configurar_utf8()
    sys.exit(main(sys.argv))
