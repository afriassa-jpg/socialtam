"""Extra 1 (algoritmo aleatorizado): comunidades por propagación de etiquetas.

Idea (Raghavan, Albert y Kumara, 2007): cada usuario empieza con su propia
etiqueta; en cada iteración se recorren los usuarios en un orden aleatorio y
cada uno adopta la etiqueta con mayor peso entre sus vecinos, donde el peso de
una etiqueta es la suma de (w + 1) de las amistades que la tienen (+1: una
amistad con 0 interacciones sigue contando). Empates: al azar. Los grupos
densos se quedan con una sola etiqueta porque dentro de ellos cada usuario «ve»
más peso de su grupo que de afuera.

Paro: cuando todo usuario ya tiene una etiqueta de peso máximo entre sus
vecinos (nadie querría cambiar) o a las MAX_ITERACIONES. Con empates al azar,
«nadie cambió en la iteración» podría no ocurrir nunca (un usuario empatado
puede oscilar), por eso se usa el criterio de Raghavan et al.

Aleatoriedad controlada: random.Random(semilla) y el orden base es por id
ascendente antes de barajar, así el resultado no depende del orden de las filas
y se repite con la misma semilla.
Tiempo O(n + m) por iteración (cada amistad se mira dos veces), O(I (n + m)) en
total con I ≤ 100 iteraciones; espacio O(n).
"""
from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass

from grafo import Grafo

SEMILLA = 2026
SEMILLAS_ESTABILIDAD = (2026, 2027, 2028)
MAX_ITERACIONES = 100
MIN_TAMANO = 5      # grupos más chicos van a «periferia» al reportar (no cambia la partición ni Q)


@dataclass
class Particion:
    """Resultado de una corrida de propagación de etiquetas."""
    etiqueta: dict[int, int]        # usuario → etiqueta canónica (menor id de su grupo)
    grupos: list[list[int]]         # ids ascendentes; de mayor a menor tamaño, empate menor id
    iteraciones: int
    convergio: bool                 # False si se detuvo por MAX_ITERACIONES
    modularidad: float | None       # None si no hay amistades (Q no está definida)


def _peso_por_etiqueta(g: Grafo, u: int, etiqueta: dict[int, int]) -> dict[int, int]:
    """Suma de (w + 1) por etiqueta entre los vecinos de u. O(grado(u))."""
    peso: dict[int, int] = {}
    for v, w in g.adj[u].items():
        e = etiqueta[v]
        peso[e] = peso.get(e, 0) + w + 1
    return peso


def propagar_etiquetas(g: Grafo, semilla: int = SEMILLA,
                       max_iter: int = MAX_ITERACIONES) -> Particion:
    """Comunidades por propagación de etiquetas (asíncrona, orden aleatorio por iteración).

    Tiempo O(n log n + I (n + m)) con I ≤ max_iter (n log n: ordenar ids una vez
    para que el orden base no dependa de las filas); espacio O(n).
    Casos borde: aislados y usuarios sin cambios quedan con su propia etiqueta
    (grupo de 1 → periferia al reportar); grafo vacío → sin grupos;
    sin amistades → modularidad None.
    """
    rnd = random.Random(semilla)
    orden = sorted(g.adj)
    etiqueta = {u: u for u in orden}
    iteraciones, convergio = 0, False
    while iteraciones < max_iter:
        iteraciones += 1
        rnd.shuffle(orden)
        for u in orden:
            if not g.adj[u]:
                continue
            peso = _peso_por_etiqueta(g, u, etiqueta)
            mejor = max(peso.values())
            empatadas = sorted(e for e, p in peso.items() if p == mejor)   # ordenadas: elección reproducible
            etiqueta[u] = empatadas[0] if len(empatadas) == 1 else rnd.choice(empatadas)
        # Criterio de paro: cada usuario tiene una etiqueta de peso máximo entre sus vecinos. O(n + m).
        if all(not g.adj[u] or _es_maxima(g, u, etiqueta) for u in g.adj):
            convergio = True
            break
    return _canonica(g, etiqueta, iteraciones, convergio)


def _es_maxima(g: Grafo, u: int, etiqueta: dict[int, int]) -> bool:
    peso = _peso_por_etiqueta(g, u, etiqueta)
    return peso.get(etiqueta[u], 0) == max(peso.values())


def _canonica(g: Grafo, etiqueta: dict[int, int], iteraciones: int, convergio: bool) -> Particion:
    """Renombra cada grupo con su menor id y ordena grupos. O(n log n)."""
    por_etiqueta: dict[int, list[int]] = {}
    for u in sorted(etiqueta):
        por_etiqueta.setdefault(etiqueta[u], []).append(u)
    grupos = sorted(por_etiqueta.values(), key=lambda c: (-len(c), c[0]))
    canon = {u: c[0] for c in grupos for u in c}
    return Particion(canon, grupos, iteraciones, convergio, modularidad(g, canon))


def modularidad(g: Grafo, etiqueta: dict[int, int]) -> float | None:
    """Modularidad ponderada Q con pesos w + 1 (los mismos que usa la propagación).

    Q = Σ_c [ L_c / W − (D_c / 2W)² ], con W = peso total de amistades, L_c el
    peso de las amistades dentro de c y D_c la suma de grados ponderados de c.
    Mide cuánto peso queda dentro de los grupos por encima de lo esperado si las
    amistades se repartieran al azar conservando grados. Q ∈ [−1/2, 1).
    Tiempo O(n + m); espacio O(número de grupos). Sin amistades → None.
    """
    W = 0
    L: Counter = Counter()
    D: Counter = Counter()
    for u, vecinos in g.adj.items():
        cu = etiqueta[u]
        for v, w in vecinos.items():
            D[cu] += w + 1
            if u < v:
                W += w + 1
                if etiqueta[v] == cu:
                    L[cu] += w + 1
    if W == 0:
        return None
    return sum(L[c] / W - (D[c] / (2 * W)) ** 2 for c in D)


def rand_ajustado(x: dict[int, int], y: dict[int, int]) -> float:
    """Índice de Rand ajustado (ARI) entre dos particiones de los mismos usuarios.

    Cuenta pares de usuarios: ¿están juntos en x? ¿juntos en y? Con la tabla de
    contingencia n_ij = |grupo i de x ∩ grupo j de y|:
        índice = Σ C(n_ij, 2); esperado = Σ C(a_i, 2) Σ C(b_j, 2) / C(n, 2)
        ARI = (índice − esperado) / (½ (Σ C(a_i, 2) + Σ C(b_j, 2)) − esperado)
    1 = particiones idénticas (salvo nombres de grupo), ≈ 0 = como al azar.
    Tiempo O(n) esperado (tabla hash de pares de etiquetas), no O(n²) pares.
    Si ambas particiones son triviales (denominador 0) devuelve 1.0.
    """
    c2 = lambda k: k * (k - 1) // 2
    n = len(x)
    tabla = Counter((x[u], y[u]) for u in x)
    a = Counter(x.values())
    b = Counter(y[u] for u in x)
    indice = sum(c2(k) for k in tabla.values())
    sa, sb = sum(c2(k) for k in a.values()), sum(c2(k) for k in b.values())
    esperado = sa * sb / c2(n) if n > 1 else 0.0
    maximo = (sa + sb) / 2
    if maximo == esperado:
        return 1.0
    return (indice - esperado) / (maximo - esperado)


def carrera_dominante(g: Grafo, grupo: list[int]) -> tuple[str, int]:
    """(carrera más frecuente, cuántos la tienen); empate: orden alfabético. O(|grupo|)."""
    cuenta = Counter(g.usuarios[u].carrera for u in grupo)
    return min(cuenta.items(), key=lambda p: (-p[1], p[0]))


def principales_y_periferia(p: Particion) -> tuple[list[list[int]], list[int]]:
    """Grupos con al menos MIN_TAMANO usuarios y la periferia (ids ascendentes de los demás)."""
    principales = [c for c in p.grupos if len(c) >= MIN_TAMANO]
    periferia = sorted(u for c in p.grupos if len(c) < MIN_TAMANO for u in c)
    return principales, periferia


def estabilidad(g: Grafo, semillas: tuple[int, ...] = SEMILLAS_ESTABILIDAD) -> tuple[list[Particion], list[tuple[int, int, float]]]:
    """Corre la propagación con cada semilla y compara cada par con el ARI.

    Tiempo O(S · I (n + m) + S² n) con S semillas. Devuelve las particiones (en
    el orden de las semillas) y los (semilla_i, semilla_j, ARI).
    """
    ps = [propagar_etiquetas(g, s) for s in semillas]
    pares = [(semillas[i], semillas[j], rand_ajustado(ps[i].etiqueta, ps[j].etiqueta))
             for i in range(len(semillas)) for j in range(i + 1, len(semillas))]
    return ps, pares
