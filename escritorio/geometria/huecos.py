"""Plan de apertura de huecos a partir de las piezas y los trazos visibles."""
from math import ceil
from typing import NamedTuple

from grafcet.routing import TALLO_T, orientacion

from .base import ACT_LINK, BARRA_GROSOR, H, REJILLA, REJILLA_Y, Punto, Rect, posiciones
from .choques import MARGEN_SOLAPE
from .enlaces import enlaces, simul_d
from .indice_filas import IndiceFilas
from .obstaculos import cajas_diagonales, cruces_trazos
from .textos import ALTO_SUPERIOR_TEXTO_T, rects_textos_t

ALTO_TRAMO_RAMA = TALLO_T + 1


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


def _distancia(fija, movil, eje, piezas, rejilla):
    """Primera distancia en la rejilla que libera las huellas enfrentadas del mismo bloque."""
    if fija.es_trazo or movil.es_trazo:
        d = _intervalo(fija, movil, eje)[1] - _intervalo(movil, fija, eje)[0]
        return ceil((d + MARGEN_SOLAPE) / rejilla) * rejilla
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
            d = ceil(hasta / rejilla) * rejilla
    return d


def _corte(fija, movil, eje, anclas, excluidos, piezas, rejilla=REJILLA):
    puntos = _puntos(movil, anclas)
    if len(puntos) != len(movil.duenos) or excluidos & movil.duenos:
        return None
    d = _distancia(fija, movil, eje, piezas, rejilla)
    if not d:
        return None
    corte = min(p[eje] for p in puntos)
    if movil.es_trazo and eje == 0 and movil.rect.w <= 2:
        corte = max(p[0] for p in puntos)
    if movil.es_trazo and eje == 1 and movil.rect.h <= 2:
        # El tramo que llega por debajo a la etapa siguiente baja con ella, sin arrastrar lo que está encima de la pieza.
        debajo = [p[1] for p in puntos if p[1] >= movil.rect.bottom()]
        corte = min(debajo, default=corte)
    return eje, corte, d, frozenset(excluidos | fija.duenos)


def cortes(choque, anclas, propios, antes, solidos, barras_fijas, precedentes=()):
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
    if origen.id.startswith("texto:"):
        if otro.duenos.intersection(precedentes) and oy < y:
            yield _corte(otro, origen, 1, anclas, propios - origen.duenos, piezas, REJILLA_Y)
            return
        if origen.rect.right() < x and ox < x:
            yield _corte(otro, origen, 0, anclas, propios - origen.duenos, piezas)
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


def _borde_filas(firmas):
    if not firmas:
        return 0
    primera = min(r[1] for _, r, _ in firmas)
    if all(r[1] == primera for _, r, _ in firmas):
        return 0
    bordes = [r[1] + r[3] for _, r, _ in firmas]
    bordes.extend(marca[1] + marca[3] for _, _, marca in firmas if marca)
    return max(bordes) - primera - H


def filas_crecidas(antes, ahora, propios):
    """Extensión inferior de las filas que acaban de crecer, relativa al centro de su etapa."""
    out = {}
    for sid in propios & ahora.keys():
        borde = _borde_filas(ahora[sid])
        if borde and borde > _borde_filas(antes.get(sid, ())):
            out[sid] = borde
    return out


def ramas_derechas(M, pos, etapas):
    """Travesaños descendentes que cruzan el lado de las acciones de su etapa."""
    for t in M["transitions"]:
        if orientacion(t) != "abajo" or t.get("simulPre") or len(t["pre"]) != 1:
            continue
        sid, = t["pre"]
        if sid in etapas:
            tid = t["id"]
            x, y = pos[sid]
            tx, ty = pos[tid]
            if tx > x + H + ACT_LINK and ty > y:
                yield sid, tid


def filas_con_texto(M, textos, firmas, medir):
    """Filas de un dibujo anterior que llegan al texto recién ampliado de su propia transición."""
    pos = posiciones(M)
    filas = {}
    for t in M["transitions"]:
        if t["id"] not in textos or orientacion(t) != "abajo":
            continue
        _, condicion = rects_textos_t(t, *pos[t["id"]], medir)
        if condicion is None:
            continue
        huella = condicion.adjusted(-MARGEN_SOLAPE, -MARGEN_SOLAPE, MARGEN_SOLAPE, MARGEN_SOLAPE)
        for sid in t["pre"]:
            cajas = firmas.get(sid, ())
            if not cajas or sid not in pos or pos[sid][1] >= pos[t["id"]][1]:
                continue
            borde = _borde_filas(cajas)
            accion_en_texto = any(
                huella.intersects(Rect(*pieza)) for _, caja, marca in cajas for pieza in (caja, marca) if pieza
            )
            if borde and accion_en_texto:
                filas[sid] = borde
    return filas


def rutas_bajo_filas(M, filas):
    pos = posiciones(M)
    alturas = {
        f"{tid}|{sid}|pre": pos[sid][1] + filas[sid] + MARGEN_SOLAPE + 1
        for sid, tid in ramas_derechas(M, pos, filas)
    }
    if not alturas:
        return {}
    estilos = M.get("linkStyles", {})
    rutas = {}
    for enlace in enlaces(M):
        ident, pts = enlace["id"], enlace["pts"]
        if ident not in alturas or len(pts) != 4 or pts[1][1] >= alturas[ident]:
            continue
        estilo = estilos.get(ident, {})
        rutas[ident] = {**estilo, "route": {**estilo.get("route", {}), "middleY": str(alturas[ident])}}
    return rutas


def cortes_filas(M, filas):
    """Reserva la receptividad de debajo desde que crecen las filas, incluso vacía."""
    pos = posiciones(M)
    laterales = {tid for _, tid in ramas_derechas(M, pos, filas)}
    for t in M["transitions"]:
        if orientacion(t) != "abajo":
            continue
        x, y = pos[t["id"]]
        pre = [pos[sid] for sid in t["preDib"] if sid in pos]
        arriba = ALTO_TRAMO_RAMA if t["id"] in laterales else ALTO_SUPERIOR_TEXTO_T
        if t.get("simulPre") or len(pre) > 1:
            arriba = max(arriba, simul_d(t, x, y, pre, -1) + BARRA_GROSOR)
        for sid in t["pre"]:
            if sid in filas and pos[sid][1] < y:
                falta = pos[sid][1] + filas[sid] + MARGEN_SOLAPE + arriba - y
                if falta > 0:
                    yield y, ceil(falta / REJILLA_Y) * REJILLA_Y
    for b in M.get("bars", ()):
        y = b["y"]
        for sid in b["arriba"]:
            if sid in filas and pos[sid][1] < y:
                falta = pos[sid][1] + filas[sid] + MARGEN_SOLAPE - y
                if falta > 0:
                    yield y, ceil(falta / REJILLA_Y) * REJILLA_Y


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
