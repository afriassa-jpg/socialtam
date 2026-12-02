"""Punto de entrada: python socialtam.py <carpeta> [--script archivo]

Carga la red, imprime el resumen y abre una REPL que lee comandos de stdin, o del
archivo de --script (UTF-8, con o sin BOM). Entrada y salida se configuran en
UTF-8 para que los acentos funcionen igual en Windows que en Linux.
Comandos: separacion, ksaltos, solida, troncal, sugerir, buscar, ranking,
agregar, eliminar, info, ejemplos, ayuda y salir; extra: comunidades, criticas,
descartar, sugerir_nuevas y separacion -v. «ejemplos» guarda sus
elecciones como variables ($hub, $aislado, ...) que se pueden usar en cualquier
comando: así demo.txt funciona con un conjunto cuyos ids no conocemos.
"""
from __future__ import annotations

import re
import sys
from typing import Callable, Iterable

import comunidades
import ejemplos
from bloom import Descartes
from busqueda import contar_cadenas_minimas, grados_separacion, usuarios_a_k_saltos
from carga import ErrorCarga
from criticas import puentes_entre_comunidades, tarjan
from grafo import Grafo
from solidez import cadena_mas_solida, probabilidad
from sugerencias import sugerir_amigos
from trie import normalizar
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
    verbose = "-v" in args
    args = [x for x in args if x != "-v"]
    _args(args, 2, 2, "separacion a b [-v]")
    a, b = _entero(args[0], "a"), _entero(args[1], "b")
    d = grados_separacion(g, a, b)
    linea = f"Grados de separación entre {a} y {b}: {'sin camino' if d is None else d}"
    if verbose and d is not None:       # extra 4: la línea obligatoria no cambia, -v agrega el conteo
        _, cuantas = contar_cadenas_minimas(g, a, b)
        linea += f"\nCadenas mínimas distintas (de {d} salto{'' if d == 1 else 's'}): {cuantas:,}"
    return linea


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


MOSTRAR_AMIGOS = 20     # info imprime los primeros amigos por id; el conteo siempre es completo


def cmd_info(g: Grafo, args: list[str]) -> str:
    _args(args, 1, 1, "info u")
    u = _entero(args[0], "u")
    g.validar_id(u)
    us = g.usuarios[u]
    amigos = sorted(g.adj[u].items())
    lineas = [f"Usuario {u}: {us.nombre}",
              f"  Carrera: {us.carrera}   Semestre: {us.semestre}",
              f"  Amigos: {len(amigos)}" + (" (aislado)" if not amigos else "")]
    if amigos:
        lineas.append("  (id, interacciones): " + str(amigos[:MOSTRAR_AMIGOS])
                      + (f" … {MOSTRAR_AMIGOS} de {len(amigos)}" if len(amigos) > MOSTRAR_AMIGOS else ""))
    return "\n".join(lineas)


# ---------- funcionalidad extra ----------
MOSTRAR_GRUPOS = 20


def cmd_comunidades(g: Grafo, args: list[str]) -> str:
    """Extra 1: propagación de etiquetas con la semilla 2026 y estabilidad con 2026, 2027 y 2028."""
    _args(args, 0, 0, "comunidades")
    ps, pares = comunidades.estabilidad(g)
    p = ps[0]
    principales, periferia = comunidades.principales_y_periferia(p)
    q = lambda x: "no definida (sin amistades)" if x.modularidad is None else f"{x.modularidad:.4f}"
    lineas = [f"Comunidades (propagación de etiquetas, semilla {comunidades.SEMILLAS_ESTABILIDAD[0]}): "
              f"{len(principales)} grupos de {comunidades.MIN_TAMANO} o más usuarios; "
              f"periferia: {len(periferia)} usuarios",
              f"Iteraciones: {p.iteraciones} ({'convergió' if p.convergio else 'tope alcanzado'})   "
              f"Modularidad Q = {q(p)} (pesos w + 1)",
              "  tamaño  menor id  carrera dominante"]
    for c in principales[:MOSTRAR_GRUPOS]:
        carrera, k = comunidades.carrera_dominante(g, c)
        lineas.append(f"  {len(c):>6}  {c[0]:>8}  {carrera} ({k} de {len(c)}, {k / len(c):.0%})")
    if len(principales) > MOSTRAR_GRUPOS:
        lineas.append(f"  … se muestran {MOSTRAR_GRUPOS} de {len(principales)} grupos")
    lineas.append(f"Estabilidad con {len(ps)} semillas:")
    for semilla, x in zip(comunidades.SEMILLAS_ESTABILIDAD, ps):
        pr, pe = comunidades.principales_y_periferia(x)
        lineas.append(f"  semilla {semilla}: {len(pr)} grupos, periferia {len(pe)}, Q = {q(x)}, "
                      f"{x.iteraciones} iteraciones")
    lineas += [f"  Rand ajustado {s1}–{s2}: {ari:.4f}" for s1, s2, ari in pares]
    return "\n".join(lineas)


def cmd_criticas(g: Grafo, args: list[str]) -> str:
    """Extra 2: puentes (con usuarios separados) y puntos de articulación, Tarjan iterativo."""
    _args(args, 0, 1, "criticas [limite]")
    limite = _entero(args[0], "limite") if args else 10
    if limite < 0:
        raise ValueError("el límite no puede ser negativo")
    ps, arts = tarjan(g)
    unen = puentes_entre_comunidades(ps, comunidades.propagar_etiquetas(g).etiqueta)
    lineas = [f"Amistades críticas (puentes): {len(ps)}; {len(unen)} unen comunidades distintas (★)",
              "(a, b, interacciones, usuarios que quedarían separados), de más a menos separados:"]
    lineas += [f"  {'★' if (a, b) in unen else ' '} {(a, b, w, s)}" for a, b, w, s in ps[:limite]]
    if len(ps) > limite:
        lineas.append(f"  … se muestran {limite} de {len(ps)}")
    lineas.append(f"Usuarios críticos (puntos de articulación): {len(arts)}, como (id, piezas en que "
                  f"queda su componente sin él):")
    lineas.append(str(arts[:limite]) + (f" … {limite} de {len(arts)}" if len(arts) > limite else ""))
    return "\n".join(lineas)


def cmd_descartar(g: Grafo, args: list[str], d: Descartes) -> str:
    """Extra 3: u rechaza la sugerencia v (se guarda en el Bloom Filter)."""
    _args(args, 2, 2, "descartar u v")
    u, v = _entero(args[0], "u"), _entero(args[1], "v")
    nuevo = d.descartar(u, v)
    f = d.filtro
    estado = (f"Bloom: {f.insertados:,} descartes, m = {f.m:,} bits ({f.bytes() / 1024:.0f} KB), k = {f.k}, "
              f"falsos positivos esperados ≈ {f.tasa_teorica():.2e}")
    if nuevo:
        return f"{u} descartó la sugerencia {v}: sugerir_nuevas {u} ya no la mostrará\n{estado}"
    return f"{v} ya figuraba como descartada para {u} (o es un falso positivo del filtro)\n{estado}"


def cmd_sugerir_nuevas(g: Grafo, args: list[str], d: Descartes) -> str:
    """Extra 3: sugerencias de u sin las que u descartó."""
    _args(args, 1, 2, "sugerir_nuevas u [limite]")
    u = _entero(args[0], "u")
    limite = _entero(args[1], "limite") if len(args) == 2 else None
    if limite is not None and limite < 0:
        raise ValueError("el límite no puede ser negativo")
    pares = d.sugerir_nuevas(u)
    mostrados = pares if limite is None else pares[:limite]
    extra = f" (se muestran {len(mostrados)})" if len(mostrados) < len(pares) else ""
    return (f"Sugerencias nuevas para {u} (sin descartadas), como (id, amigos_en_comun): "
            f"{len(pares)}{extra}\n{mostrados}")


def _o_ninguno(x: object, texto: str) -> str:
    return texto if x is not None else "ninguno en este conjunto"


def texto_ejemplos(g: Grafo, e: ejemplos.Ejemplos) -> str:
    """Texto del comando ejemplos: qué eligió, por qué y con qué variable usarlo."""
    lineas = ["Ejemplos del conjunto cargado (variable → valor):"]
    if e.hub is not None:
        lineas.append(f"  $hub = {e.hub}: mayor número de amigos ({g.grado(e.hub)}), {g.nombre(e.hub)}")
    lineas.append("  $aislado = " + _o_ninguno(e.aislado, f"{e.aislado}: sin amigos, "
                                                         f"{g.nombre(e.aislado) if e.aislado is not None else ''}"))
    lineas.append("  $sep_a $sep_b = " + _o_ninguno(e.sep, f"{e.sep[0]} {e.sep[1]}: componentes distintas"
                                                     if e.sep else ""))
    lineas.append("  $solida_a $solida_b = " + _o_ninguno(
        e.solida, f"{e.solida[0]} {e.solida[1]}: {e.notas.get('solida', '')}" if e.solida else ""))
    lineas.append("  $puente_a $puente_b = " + _o_ninguno(
        e.puente, f"{e.puente[0]} {e.puente[1]}: amistad puente con {e.puente[2]} interacciones; "
                  f"eliminarla separa a {e.puente[3]} usuario{'' if e.puente[3] == 1 else 's'}" if e.puente else ""))
    lineas.append("  $prefijo = " + _o_ninguno(e.prefijo, f"{e.prefijo}: prefijo para buscar"))
    lineas.append("  $sugerido = " + _o_ninguno(e.sugerido, f"{e.sugerido}: primera sugerencia para $hub"))
    return "\n".join(lineas)


AYUDA = """Comandos:
  separacion a b [-v]   saltos de amistad entre a y b, o "sin camino"; -v cuenta las cadenas mínimas
  ksaltos u k           usuarios a k saltos o menos de u (sin incluir a u)
  sugerir u [limite]    amigos de amigos de u, por amigos en común (limite solo recorta lo mostrado)
  solida a b [-v]       cadena de máxima solidez Π p(e); -v muestra cada salto
  troncal [--archivo ruta]  bosque de peso máximo; --archivo guarda la lista en CSV
  buscar texto          ids cuyo nombre completo empieza con texto (sin importar mayúsculas ni acentos)
  ranking k             los k usuarios con más amigos, como (id, número_de_amigos)
  agregar a b interacciones   agrega la amistad a–b (actualiza grafo y ranking)
  eliminar a b          elimina la amistad a–b (actualiza grafo y ranking)
  info u                nombre, carrera, semestre y amigos de u
  ejemplos              elige del conjunto cargado un hub, un aislado, un par en componentes
                        distintas, un par cuya cadena más sólida tiene más saltos que la más
                        corta, un puente, un prefijo y una sugerencia del hub; guarda cada uno
                        como $variable
Extra:
  comunidades           propagación de etiquetas: grupos, modularidad Q, carrera dominante y
                        estabilidad con 3 semillas
  criticas [limite]     puentes (cuántos separan, ★ si unen comunidades) y puntos de articulación
  descartar u v         u rechaza la sugerencia v (Bloom Filter)
  sugerir_nuevas u [limite]   sugerencias de u sin las que descartó
  ayuda                 esta lista
  # texto               comentario (se ignora)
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
    "info": cmd_info,
    "comunidades": cmd_comunidades,
    "criticas": cmd_criticas,
}
CON_DESCARTES: dict[str, Callable[[Grafo, list[str], Descartes], str]] = {
    "descartar": cmd_descartar,
    "sugerir_nuevas": cmd_sugerir_nuevas,
}

_VARIABLE = re.compile(r"\$(\w+)")


def _sustituir(linea: str, variables: dict[str, str]) -> str:
    """Reemplaza cada $nombre por su valor; ValueError si no está definida. O(len(linea))."""
    def valor(m: re.Match) -> str:
        nombre = m.group(1)
        if nombre not in variables:
            if not variables:
                raise ValueError(f"${nombre} no está definida: ejecuta «ejemplos» primero")
            raise ValueError(f"${nombre} no está definida: este conjunto no tiene ese caso "
                             "(ver la salida de «ejemplos»)")
        return variables[nombre]
    return _VARIABLE.sub(valor, linea)


def ejecutar(g: Grafo, linea: str, variables: dict[str, str] | None = None,
             descartes: Descartes | None = None) -> str | None:
    """Ejecuta una línea de la REPL y devuelve el texto a imprimir; None = salir.

    variables: valores de $nombre; «ejemplos» los rellena (si se pasa un dict).
    descartes: el Bloom Filter de la sesión; si es None, descartar y
    sugerir_nuevas usan uno nuevo que se olvida al terminar la llamada.
    El nombre del comando se normaliza como los nombres de usuario: «Separación»
    funciona igual que «separacion».
    Nunca lanza: una entrada inválida produce un mensaje, no un traceback.
    """
    if variables is None:
        variables = {}
    if linea.lstrip().startswith("#"):
        return ""                   # comentario: no se sustituyen sus $variables
    try:
        partes = _sustituir(linea, variables).split() if "$" in linea else linea.split()
    except ValueError as e:
        return f"Error: {e}"
    if not partes:
        return ""
    cmd, args = normalizar(partes[0]), partes[1:]
    if cmd == "salir":
        return None
    if cmd == "ayuda":
        return AYUDA
    try:
        if cmd == "ejemplos":
            _args(args, 0, 0, "ejemplos")
            e = ejemplos.elegir(g)
            variables.clear()
            variables.update(e.variables())
            return texto_ejemplos(g, e)
        if cmd in CON_DESCARTES:
            return CON_DESCARTES[cmd](g, args, descartes if descartes is not None else Descartes(g))
        if cmd not in COMANDOS:
            return f"Comando desconocido: {partes[0]}. Escribe «ayuda»."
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
    con eco «> comando», para que la salida muestre qué se ejecutó; si usa
    $variables, el eco agrega entre corchetes el comando ya sustituido.
    Comentarios y líneas vacías del archivo se copian tal cual a la salida.
    Las variables viven durante toda la sesión; «ejemplos» las recalcula.
    """
    interactivo = lineas is None and sys.stdin.isatty()
    if interactivo:
        print("\nEscribe «ayuda» para ver los comandos.")
        lineas = _lineas_stdin()
    elif lineas is None:
        lineas = sys.stdin
    variables: dict[str, str] = {}
    descartes = Descartes(g)                    # los descartes duran toda la sesión
    for linea in lineas:
        linea = linea.rstrip("\r\n")
        if not interactivo:
            eco = linea.strip()
            if not eco or eco.startswith("#"):
                print(eco)                      # comentarios y líneas vacías dan estructura a la salida
                continue
            if "$" in eco:
                try:
                    eco += f"   [{' '.join(_sustituir(eco, variables).split())}]"
                except ValueError:
                    pass                        # ejecutar() reporta el error
            print(f"> {eco}")
        salida = ejecutar(g, linea, variables, descartes)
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
