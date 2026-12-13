"""Plan de apertura de huecos a partir de las piezas y los trazos visibles."""
from math import ceil
from typing import NamedTuple

from .base import REJILLA, Punto, Rect
from .choques import MARGEN_SOLAPE
from .indice_filas import IndiceFilas
from .obstaculos import cajas_diagonales, cruces_trazos


class Pieza(NamedTuple):
    id: str
    rect: Rect
    duenos: frozenset[str]
    diagonal: tuple[Punto, Punto] | None = None
    es_trazo: bool = False


class Choque(NamedTuple):
    a: Pieza
    b: Pieza

    def clave(self):
        return tuple(sorted((self.a.id, self.b.id)))


def _pieza(ident, rect, dueno):
    return Pieza(ident, rect, frozenset((dueno or ident,)))


def choques(solidos, trazos, cruces_de_marco=None):
    """Devuelve las dos huellas de cada cruce; los enlaces pueden cruzarse entre sí."""
    filas = IndiceFilas()
    for ident, r, dueno in solidos:
        if not (r.w and r.h):
            continue
        a = _pieza(ident, r, dueno)
        m = MARGEN_SOLAPE
        for _, b in filas.buscar(r.top() - m, r.bottom() + m):
            if a.duenos.isdisjoint(b.duenos) and r.adjusted(-m, -m, m, m).intersects(b.rect):
                yield Choque(a, b)
        filas.agregar(r.top(), r.bottom(), a)
    cruces_de_marco = cruces_de_marco or {}
    for trazo, ident, r, dueno, cajas in cruces_trazos(solidos, trazos):
        if ident in cruces_de_marco.get(trazo.id, ()):
            continue
        diagonales = dict(cajas_diagonales(trazo, r))
        for caja in cajas:
            trazo_visible = Pieza(trazo.id, caja, trazo.extremos, diagonales.get(caja), es_trazo=True)
            yield Choque(_pieza(ident, r, dueno), trazo_visible)


def nuevos_choques(choques_anteriores, actuales):
    """Un solape heredado puede seguir igual, pero el gesto no puede ampliar su intersección."""
    por_pareja = {}
    for choque in choques_anteriores:
        por_pareja.setdefault(choque.clave(), []).append(choque)
    return [
        choque for choque in actuales
        if not any(_mismo_solape(anterior, choque) for anterior in por_pareja.get(choque.clave(), ()))
    ]


def _mismo_solape(anterior, actual):
    r, s = _interseccion(anterior), _interseccion(actual)
    if _contiene(r, s):
        return True
    a, b = anterior if anterior.a.id == actual.a.id else anterior[::-1]
    for vieja, nueva in ((a, actual.a), (b, actual.b)):
        dx = nueva.rect.x - vieja.rect.x
        dy = nueva.rect.y - vieja.rect.y
        if _contiene(r, (s[0] - dx, s[1] - dy, s[2] - dx, s[3] - dy)):
            return True
    return False


def _interseccion(choque):
    a, b = choque.a.rect, choque.b.rect
    if not (choque.a.es_trazo or choque.b.es_trazo):
        m = MARGEN_SOLAPE / 2
        a, b = a.adjusted(-m, -m, m, m), b.adjusted(-m, -m, m, m)
    return max(a.left(), b.left()), max(a.top(), b.top()), min(a.right(), b.right()), min(a.bottom(), b.bottom())


def _contiene(a, b):
    return a[0] <= b[0] and a[1] <= b[1] and a[2] >= b[2] and a[3] >= b[3]


def _puntos(pieza, anclas):
    return [anclas[i] for i in pieza.duenos if i in anclas]


def _intervalo(pieza, ajena, eje):
    """Extremos dentro de la franja perpendicular al desplazamiento."""
    if pieza.diagonal is None:
        r = pieza.rect
        return (r.top(), r.bottom()) if eje else (r.left(), r.right())
    a, b = pieza.diagonal
    l, t, r, f = ajena.rect.limites()
    bajo, alto = (l, r) if eje else (t, f)
    fijo = 1 - eje
    p, q = sorted((a, b), key=lambda punto: punto[fijo])
    pendiente = (q[eje] - p[eje]) / (q[fijo] - p[fijo])
    extremos = [p[eje] + pendiente * (x - p[fijo]) for x in
                (max(p[fijo], bajo - 1), min(q[fijo], alto + 1))]
    return min(extremos) - 1, max(extremos) + 1


def _distancia(fija, movil, eje, piezas):
    """Primera distancia en la rejilla que libera las huellas enfrentadas del mismo bloque."""
    if fija.es_trazo or movil.es_trazo:
        d = _intervalo(fija, movil, eje)[1] - _intervalo(movil, fija, eje)[0]
        return ceil((d + MARGEN_SOLAPE) / REJILLA) * REJILLA
    zonas = []
    m = MARGEN_SOLAPE
    for a in piezas[next(iter(fija.duenos))]:
        for b in piezas[next(iter(movil.duenos))]:
            a0, a1 = _intervalo(a, b, 1 - eje)
            b0, b1 = _intervalo(b, a, 1 - eje)
            if a0 >= b1 + m or b0 >= a1 + m:
                continue
            a0, a1 = _intervalo(a, b, eje)
            b0, b1 = _intervalo(b, a, eje)
            zonas.append((a0 - b1 - m, a1 - b0 + m))
    d = 0
    for desde, hasta in sorted(zonas):
        if desde < d < hasta:
            d = ceil(hasta / REJILLA) * REJILLA
    return d


def _corte(fija, movil, eje, anclas, excluidos, piezas):
    puntos = _puntos(movil, anclas)
    if len(puntos) != len(movil.duenos) or excluidos & movil.duenos:
        return None
    d = _distancia(fija, movil, eje, piezas)
    if not d:
        return None
    corte = min(p[eje] for p in puntos)
    if movil.es_trazo and eje == 0 and movil.rect.w <= 2:
        corte = max(p[0] for p in puntos)
    return eje, corte, d, frozenset(excluidos | fija.duenos)


def cortes(choque, anclas, propios, antes, solidos, barras_fijas):
    """Aparta el obstáculo abajo o a la derecha, o baja la pieza cuando el obstáculo está encima."""
    piezas = {}
    for ident, r, dueno in solidos:
        piezas.setdefault(dueno or ident, []).append(_pieza(ident, r, dueno))
    origen, otro = choque
    if origen.duenos.isdisjoint(propios):
        origen, otro = otro, origen
    p, q = _puntos(origen, anclas), _puntos(otro, anclas)
    if not p:
        p = [(origen.rect.left(), origen.rect.top())]
    if not q:
        q = [(otro.rect.left(), otro.rect.top())]
    x, y = min(x for x, _ in p), min(y for _, y in p)
    ox, oy = min(x for x, _ in q), min(y for _, y in q)
    if otro.es_trazo:
        ox = max(ox, otro.rect.left())
        oy = max(oy, otro.rect.top())
    previas = [r for i in origen.duenos for r in antes.get(i, ())]
    if not previas:
        if ox > x and oy <= y:
            yield _corte(origen, otro, 0, anclas, propios, piezas)
        yield _corte(origen, otro, 1, anclas, propios, piezas)
        yield _corte(origen, otro, 0, anclas, propios, piezas)
        return
    crece_abajo = origen.rect.bottom() > max(r.bottom() for r in previas) and oy > y
    crece_derecha = origen.rect.right() > max(r.right() for r in previas)
    baja_origen = oy <= y and (
        ox < x or (oy < y and origen.rect.top() < min(r.top() for r in previas))
    )
    if origen.es_trazo and origen.rect.w <= 2:
        yield _corte(origen, otro, 0, anclas, propios, piezas)
        if len(origen.duenos) > 1:
            # Al sacar el enlace por el lado derecho no se ensanchan las barras que está esquivando.
            yield _corte(otro, origen, 0, anclas, (propios - origen.duenos) | barras_fijas, piezas)
    if baja_origen:
        yield _corte(otro, origen, 1, anclas, propios - origen.duenos, piezas)
    if ox > x and not crece_abajo and not baja_origen and (crece_derecha or oy <= y + REJILLA):
        yield _corte(origen, otro, 0, anclas, propios, piezas)
    if oy >= y or not baja_origen:
        yield _corte(origen, otro, 1, anclas, propios, piezas)
    if ox >= x:
        yield _corte(origen, otro, 0, anclas, propios, piezas)
    if not baja_origen and oy <= y:
        yield _corte(otro, origen, 1, anclas, propios - origen.duenos, piezas)


def _alineados_conectados(M, anclas, eje):
    """Adyacencia entre elementos enlazados por transiciones que comparten coordenada en `eje`."""
    ady = {}
    for t in M.get("transitions", ()):
        tid = t["id"]
        if tid not in anclas:
            continue
        x0 = anclas[tid][eje]
        for nid in t.get("pre", ()) + t.get("post", ()):
            if nid in anclas and abs(x0 - anclas[nid][eje]) <= 1:
                ady.setdefault(tid, set()).add(nid)
                ady.setdefault(nid, set()).add(tid)
    return ady


def rompe_cadena(M, anclas, eje, corte, excluidos):
    """Cierto si el corte deja fijo algún elemento alineado y conectado con piezas que sí desplaza."""
    movidos = {i for i, p in anclas.items() if i not in excluidos and p[eje] >= corte}
    fijos = {i for i in excluidos if i in anclas and anclas[i][eje] >= corte}
    if not movidos or not fijos:
        return False
    ady = _alineados_conectados(M, anclas, eje)
    for origen in fijos:
        if origen not in ady:
            continue
        x0 = anclas[origen][eje]
        vistos = {origen}
        cola = [origen]
        while cola:
            actual = cola.pop()
            for vecino in ady.get(actual, ()):
                if vecino in vistos or abs(anclas[vecino][eje] - x0) > 1:
                    continue
                if vecino in movidos:
                    return True
                vistos.add(vecino)
                cola.append(vecino)
    return False
