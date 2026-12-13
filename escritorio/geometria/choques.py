"""Choques del lienzo y búsqueda geométrica de sitio libre."""
import copy
from fractions import Fraction
from heapq import heappop, heappush
from math import ceil
from typing import Any, NamedTuple

from .acciones import acciones_etapa, colocadas, firma, geometria_acciones, grupos_sueltos, rect_marca_accion
from .acciones import situacion
from .base import ACT_MIN, EVOLUCION_HORIZONTAL, H, REJILLA, SX, TB, VACIO_H, VACIO_W
from .base import Rect, ajustar, barra, caja_barra, caja_etapa, cruza, orientaciones, posiciones, rect_marco
from .enlaces import cajas_simultaneidad
from .textos import hay_comentarios_anclados, rects_comentarios, rects_textos_t, textos_transiciones

MARGEN_SOLAPE = 2
MARGEN_DISTRIBUCION = 8
BARRA_ALTO_MIN = 4
DESPLAZA_MAX = 600
DESPLAZA_PASADAS = 4
EXP_DX, EXP_DY, EXP_PASO, EXP_INTENTOS = 280, 320, 160, 40
RADIO_HUECO_ARRASTRE = 120
TEXTO_W, TEXTO_H = 200, 100  # la caja con que nace un texto (`Editor.add_annotation`)


class Desplazamiento(NamedTuple):
    nodos: dict[str, tuple[float, float]]
    barras: list[tuple[str, Fraction, Fraction]]
    estilos: dict[str, dict[str, Any]]


def anclas_desplazamiento(M):
    anclas = posiciones(M)
    for parcial in M["partials"]:
        if parcial.get("vacio"):
            anclas[parcial["id"]] = parcial["x"] + SX, parcial["y"]
    for coleccion in ("bars", "annotations", "draftActions"):
        for pieza in M.get(coleccion, ()):
            if not pieza.get("etapa"):
                pos = float(pieza["x"]) + SX, float(pieza["y"])
                anclas[pieza["id"]] = pos
                if grupo := pieza.get("grupo"):
                    anclas.setdefault(grupo, pos)
    return anclas


def plan_desplazamiento(M, visibles, estilos, corte, d, excluidos, eje):
    """Desplaza un lado del corte. Con un corte vertical, las barras que lo cruzan se ensanchan."""
    from .enlaces import rutas_con_grupo, sumar_coordenada

    anclas = anclas_desplazamiento(M)
    grupos = {b["id"]: b["grupo"] for b in M.get("draftActions", ()) if b.get("grupo")}
    ficticios = set(grupos.values()) - grupos.keys()
    nodos = {}
    for ident, (x, y) in anclas.items():
        if ident in excluidos or grupos.get(ident) in excluidos or ident in ficticios:
            continue
        if visibles.get(ident, (x, y))[eje] >= corte:
            nodos[ident] = (x - SX, y + d) if eje else (x - SX + d, y)
    barras = []
    for b in M.get("bars", ()):
        ident = b["id"]
        x = Fraction(str(b["x"]))
        ancho = Fraction(str(b["ancho"]))
        vx = visibles.get(ident, (float(x) + SX, 0))[0]
        extremos = b["arriba"] + b["abajo"]
        if eje == 0 and ident not in excluidos and vx < corte < vx + ancho:
            if not extremos or any(i in nodos for i in extremos):
                barras.append((ident, x, ancho + d))
    carriles = rutas_con_grupo(estilos, set(nodos), 0, d) if eje else {}
    if eje == 0:
        for lid, estilo in estilos.items():
            via = estilo.get("route", {}).get("laneX")
            if via is not None and float(via) + SX >= corte:
                nuevo = copy.deepcopy(estilo)
                nuevo["route"]["laneX"] = sumar_coordenada(via, d)
                carriles[lid] = nuevo
    return Desplazamiento(nodos, barras, carriles)


def proximo_desplazamiento(choques, limite, total, maximo=DESPLAZA_MAX):
    """Corte y desplazamiento en pasos de rejilla, o None si sobrepasa el límite."""
    if min(izq for _, _, izq, _ in choques) < limite:
        return None
    corte = min(ancla for _, ancla, _, _ in choques)
    d = ceil(max(derecha - izq_caja for izq_caja, _, _, derecha in choques) / REJILLA) * REJILLA
    return (corte, d) if total + d <= maximo else None


def posiciones_hueco(punto, *, ancla=None, radio=None, paso=REJILLA):
    """Desplazamientos candidatos del pegado, en el orden de distancia del editor."""
    px, py = punto
    px -= SX
    base_x, base_y = ancla if ancla is not None else (ajustar(px), ajustar(py))
    primero = (round((px - base_x) / paso), round((py - base_y) / paso))
    cola, vistos = [(0, *primero)], {primero}
    while cola:
        _, ix, iy = heappop(cola)
        dx, dy = ix * paso, iy * paso
        if radio is not None and (base_x + dx - px) ** 2 + (base_y + dy - py) ** 2 > radio ** 2:
            break
        for nx, ny in ((ix + 1, iy), (ix - 1, iy), (ix, iy + 1), (ix, iy - 1)):
            if (nx, ny) not in vistos:
                vistos.add((nx, ny))
                distancia = (base_x + nx * paso - px) ** 2 + (base_y + ny * paso - py) ** 2
                heappush(cola, (distancia, nx, ny))
        yield dx, dy


def solapa_marcos(huella, marcos, excluir=(), margen=0):
    otros = [rect_marco(b) for pid, b in marcos.items() if pid not in excluir]
    return [h for h in huella if any(toca(h.adjusted(-margen, -margen, margen, margen), o) for o in otros)]


def columna_expansion(x: int, y: int, libre) -> int | None:
    """Primera columna libre para la expansión, a la derecha de la macroetapa."""
    m = MARGEN_DISTRIBUCION
    for k in range(EXP_INTENTOS):
        xe = x + EXP_DX + k * EXP_PASO
        zona = Rect(xe + SX - H - 26, y - H - 22, 2 * H + 96, EXP_DY + 2 * H + 44)
        if libre(zona.adjusted(-m, -m, m, m)):
            return xe
    return None


def huella_ficha(tipo, x, y):
    if tipo in ("etapa", "etapa_inicial", "encapsulante", "macroetapa"):
        return caja_etapa(x + SX, y)
    if tipo == "transicion":
        return Rect(x + SX - TB, y - 2, 2 * TB, 4)
    if tipo in ("simultaneidad", "simultaneidad:apertura", "simultaneidad:cierre"):
        return Rect(ajustar(x - 60) + SX, y, 120, 4)
    if tipo == "parcial":
        return Rect(x + SX, y, VACIO_W, VACIO_H + 20)
    if tipo == "accion" or tipo.startswith("accion:") or tipo == "forzado":
        return Rect(x + SX, y - H, ACT_MIN, 2 * H)
    if tipo == "texto":  # la caja con que nace un texto (la de una imagen se conoce al elegirla)
        return Rect(x + SX, y, TEXTO_W, TEXTO_H)
    return None


def cajas_accion(caja):
    yield Rect(*caja["rect"])
    if marca := caja.get("marca"):
        yield Rect(*marca)


def comentarios_dibujados(M, medir, medir_comentario):
    if not (hay_comentarios_anclados(M) or any(t.get("comment") for t in M["transitions"])):
        return ()
    from .marcos import _comentarios_vigentes

    rects = _comentarios_vigentes(M, medir, medir_comentario)
    return rects if rects is not None else rects_comentarios(M, medir, medir_comentario)


def marca_activacion(x, y, medir):
    ancho = medir([{"t": "*"}], 18, True)
    return Rect(x - H - 5 - ancho, y - 14, ancho, 24)


def elementos(M, acciones, medir, medir_comentario, alto_barra=BARRA_ALTO_MIN) -> list[tuple[str, Rect, str]]:
    """Piezas sólidas visibles: ID, huella y elemento que la lleva (si tiene otro ID)."""
    pos = posiciones(M)
    trans = orientaciones(M)
    out = [(i, caja_barra(trans[i], x, y) if i in trans else caja_etapa(x, y), "")
           for i, (x, y) in pos.items()]
    out.extend((b["id"], caja_obstaculo_barra(*barra(b), alto_barra), "") for b in M.get("bars", []))
    out.extend((c["id"], r, c["etapa"] or c.get("grupo", "")) for c in acciones for r in cajas_accion(c))
    out.extend((f"texto:{ident}", r, ident) for r, ident in textos_transiciones(M, medir))
    out.extend((f"coment:{i}", r, i) for i, r in comentarios_dibujados(M, medir, medir_comentario))
    out.extend((n["id"], Rect(n["x"] + SX, n["y"], n["width"], n["height"]), "")
               for n in M.get("annotations", ()))
    out.extend((s["id"], marca_activacion(*pos[s["id"]], medir), "") for s in M["steps"] if s.get("activation"))
    for t in M["transitions"]:
        pre = t.get("preDib", t["pre"])
        if t.get("simulPre") or t.get("simulPost") or len(pre) > 1:
            post = t.get("postDib", t["post"])
            tid = t["id"]
            anteriores = [pos[p] for p in pre if p in pos]
            siguientes = [pos[p] for p in post if p in pos]
            out.extend((tid, r, "") for r in cajas_simultaneidad(t, *pos[tid], anteriores, siguientes))
    return out

def solapa(elementos, huella: list[Rect], propios: set[str], margen: float = MARGEN_SOLAPE) -> list[Rect]:
    """Las cajas de `huella` que cruzan el margen de otro elemento (no cuentan los `propios`, ni las
    acciones de una etapa que se mueve)."""
    otros = [(r.limites(), i.startswith("texto:")) for i, r, dueno in elementos
             if i not in propios and dueno not in propios and r.w and r.h]
    malas = []
    for h in huella:
        limites = h.limites()
        ampliada = h.adjusted(-margen, -margen, margen, margen).limites()
        # Los textos de transición son obstáculos por su huella visible. El margen sigue siendo el de las cajas.
        if any(cruza(limites if texto else ampliada, r) for r, texto in otros):
            malas.append(h)
    return malas


def _limites_zona(rects: list[Rect]) -> tuple[float, float, float, float]:
    l0 = min(r.left() for r in rects)
    t0 = min(r.top() for r in rects)
    r0 = max(r.right() for r in rects)
    b0 = max(r.bottom() for r in rects)
    return l0, t0, r0, b0


def _obstaculos_acciones_en_zona(
    M: dict[str, Any],
    clave: str,
    pos: dict[str, tuple[float, float]],
    medir,
    zona: tuple[float, float, float, float],
    obstaculos: list[tuple[Rect, float, float]],
) -> None:
    hx0, hy0, hx1, hy1 = zona
    borr_con_etapa = {d["etapa"] for d in M.get("draftActions", []) if d.get("etapa")}
    orden_acc = M.get("actionOrder") or {}
    for s in M["steps"]:
        sid = s["id"]
        if sid == clave:
            continue
        px, py = pos[sid]
        if px + H >= hx1 or py - H - 20 >= hy1:
            continue
        acciones = s["actions"] if (sid not in borr_con_etapa and sid not in orden_acc) else acciones_etapa(M, s)
        if not acciones or py + H + 20 + (len(acciones) - 1) * 132 <= hy0:
            continue
        cajas = geometria_acciones(px, py, acciones, s.get("actionLayout", "fila"), medir=medir)[0]
        for a, ax, cy, w in cajas:
            for r in _cuerpo_y_marca(a, ax, cy, w, medir):
                if cruza(r.limites(), zona):
                    obstaculos.append((r, px, px - H))
    for g, miembros in grupos_sueltos(M).items():
        if g == clave:
            continue
        disp = (M.get("actionLayouts") or {}).get(g, "fila")
        cajas_g = geometria_acciones(miembros[0]["x"] + SX, miembros[0]["y"], miembros, disp, True, medir=medir)[0]
        if not cajas_g:
            continue
        izq_g = min(ax for _a, ax, _cy, _w in cajas_g)
        for a, ax, cy, w in cajas_g:
            for r in _cuerpo_y_marca(a, ax, cy, w, medir):
                if cruza(r.limites(), zona):
                    obstaculos.append((r, izq_g, izq_g))


def _obstaculos_en_zona(
    M: dict[str, Any],
    clave: str,
    medir,
    medir_comentario,
    alto_barra: float,
    zona: tuple[float, float, float, float],
) -> list[tuple[Rect, float, float]]:
    hx0, hy0, hx1, hy1 = zona
    trans = orientaciones(M)
    pos = posiciones(M)
    obstaculos: list[tuple[Rect, float, float]] = []
    for i, (px, py) in pos.items():
        if i == clave:
            continue
        if py + H <= hy0 or py - H >= hy1 or px + H <= hx0 or px - H >= hx1:
            continue
        r = caja_barra(trans[i], px, py) if i in trans else caja_etapa(px, py)
        if cruza(r.limites(), zona):
            obstaculos.append((r, px, r.left()))
    for b in M.get("bars", []):
        bx, by, bw, bh = barra(b)
        r = caja_obstaculo_barra(bx, by, bw, bh, alto_barra)
        if cruza(r.limites(), zona):
            obstaculos.append((r, bx, bx))
    _obstaculos_acciones_en_zona(M, clave, pos, medir, zona, obstaculos)
    for t in M["transitions"]:
        tid = t["id"]
        tx, ty = pos[tid]
        if ty - 50 >= hy1 or ty + 50 <= hy0:
            continue
        for r in rects_textos_t(t, tx, ty, medir):
            if r is not None and cruza(r.limites(), zona):
                obstaculos.append((r, tx, tx - TB))
    for i, r in comentarios_dibujados(M, medir, medir_comentario):
        if i != clave and cruza(r.limites(), zona):
            ancla = pos[i][0] if i in pos else r.left()
            obstaculos.append((r, ancla, ancla - (TB if i in trans else H)))
    return obstaculos

def choques(M, clave: str, disposicion: str, previas, medir,
            medir_comentario, alto_barra=BARRA_ALTO_MIN) -> list[tuple[Rect, float, float, float]]:
    """Con qué choca la colocación `disposicion` de las acciones de la etapa (o del grupo suelto) `clave`: las etapas,
    transiciones, barras, textos de transición y acciones de lo demás que quedan a menos de MARGEN_SOLAPE de sus
    cajas, o
    que sus trazos cruzan. Cada choque: (caja del obstáculo, `ancla`, `izq`, hasta dónde llega por la derecha lo
    suyo que
    toca, con el margen). `ancla` es la referencia con la que `_desplazar` decide qué se mueve: el centro x de la etapa
    o transición que lleva el obstáculo (una acción, el de su etapa; un texto, el de su transición), de modo que toda
    una columna se mueve junta; para una barra o un grupo suelto, su borde izquierdo (se mueven si ese borde llega al
    corte). `izq` es el borde izquierdo de ese mismo elemento, solo para saber si el obstáculo empieza antes que las
    acciones (`_despejar`). Las barras cuentan con un alto mínimo (BARRA_ALTO_MIN) aunque midan 0. Vacío: cabe. Con
    `_previas`
    (la firma de `_firmas` que tenía la etapa antes de la operación; solo lo pone `_asegurar_hueco` para el aviso de
    «quedan
    encima») no se cuenta lo que ya chocaba entonces (cajas con la misma firma), solo lo que la operación añade o
    mueve."""
    sit = situacion(M, clave)
    if sit is None:
        return []
    x, y, acciones, suelto = sit
    cajas, trazos = geometria_acciones(x, y, acciones, disposicion, suelto, medir=medir)
    huella, lineas = huella_acciones(cajas, trazos, previas, medir)
    todos = huella + lineas
    if not todos:
        return []
    zona = _limites_zona(todos)
    obstaculos = _obstaculos_en_zona(M, clave, medir, medir_comentario, alto_barra, zona)
    lims = [(r.limites(), r.right()) for r in todos if r.w and r.h]
    out = []
    for r, ancla, izq in obstaculos:
        if not r.w or not r.h:
            continue
        rl = r.limites()
        toca = [der for hl, der in lims if cruza(hl, rl)]
        if toca:
            out.append((r, ancla, izq, max(toca)))
    return out


def caja_trazo(puntos) -> Rect:
    """Caja de un tramo recto o una flecha, con una unidad de grosor por lado."""
    xs, ys = zip(*puntos)
    x, y = min(xs), min(ys)
    return Rect(x - 1, y - 1, max(xs) - x + 2, max(ys) - y + 2)


def _cuerpo_y_marca(a, ax, cy, w, medir):
    yield Rect(ax, cy - H, w, 2 * H)
    if marca := rect_marca_accion(ax, cy, a, medir):
        yield marca


def huella_acciones(cajas, trazos, previas, medir):
    m = MARGEN_SOLAPE
    huella = []
    for a, ax, cy, w in cajas:
        rects = tuple(_cuerpo_y_marca(a, ax, cy, w, medir))
        marca = rects[1] if len(rects) > 1 else None
        if firma(a.get("id", ""), rects[0], marca) not in previas:
            huella.extend(r.adjusted(-m, -m, m, m) for r in rects)
    lineas = [caja_trazo((a, b)).adjusted(0, 0, m, 0) for tramo in trazos for a, b in zip(tramo, tramo[1:])]
    return huella, lineas

def caja_obstaculo_barra(bx, by, bw, bh, alto_minimo):
    if bh < alto_minimo:
        return Rect(bx, by - (alto_minimo - bh) / 2, bw, alto_minimo)
    return Rect(bx, by, bw, bh)


def obstaculos_acciones(M, clave, medir, medir_comentario, alto_barra):
    trans = orientaciones(M)
    pos = posiciones(M)
    obstaculos: list[tuple[Rect, float, float]] = []
    for i, (px, py) in pos.items():
        if i != clave:
            r = caja_barra(trans[i], px, py) if i in trans else caja_etapa(px, py)
            obstaculos.append((r, px, r.left()))
    for b in M.get("bars", []):
        bx, by, bw, bh = barra(b)
        r = caja_obstaculo_barra(bx, by, bw, bh, alto_barra)
        obstaculos.append((r, bx, bx))  # (Rect.intersects es falso con alto 0: una barra «O» nunca estorbaría)
    otras = [c for c in colocadas(M, medir) if clave not in (c["etapa"], c["grupo"])]
    izq_grupo: dict[str, float] = {}
    for c in otras:
        if not c["etapa"]:
            izq_grupo[c["grupo"]] = min(izq_grupo.get(c["grupo"], c["rect"][0]), c["rect"][0])
    for c in otras:
        if c["etapa"]:
            ancla = pos[c["etapa"]][0]
            izq = ancla - H
        else:
            izq = ancla = izq_grupo[c["grupo"]]
        obstaculos.extend((r, ancla, izq) for r in cajas_accion(c))
    obstaculos += [(r, pos[tid][0], pos[tid][0] - TB) for r, tid in textos_transiciones(M, medir)]
    # El comentario propio ya se coloca a la derecha de sus acciones.
    for i, r in comentarios_dibujados(M, medir, medir_comentario):
        if i != clave:
            ancla = pos[i][0] if i in pos else r.left()
            obstaculos.append((r, ancla, ancla - (TB if i in trans else H)))
    return obstaculos


def pares_solape(M, elementos_dibujo, propios: set[str], ajuste_vertical: bool,
                 marcas: set[Rect]) -> set[tuple[str, str]]:
    """Parejas de dueños visibles, con al menos uno de ellos en los elementos que se comprueban."""
    horizontales = {i for i, o in orientaciones(M).items() if o in EVOLUCION_HORIZONTAL} if ajuste_vertical else set()
    cajas = [(dueno or i, r) for i, r, dueno in elementos_dibujo]
    out: set[tuple[str, str]] = set()
    m = MARGEN_SOLAPE
    limites = [(i, r.limites(), r in marcas or i in horizontales) for i, r in cajas if r.w and r.h]
    for n, (i, r, exacta) in enumerate(limites):
        izq, sup, der, inf = r
        ampliada = (izq - m, sup - m, der + m, inf + m)
        for j, otro, otra_exacta in limites[n + 1:]:
            # Las marcas y los retornos respetan el paso vertical si sus huellas visibles quedan libres.
            if i != j and (i in propios or j in propios) and cruza(r if exacta or otra_exacta else ampliada, otro):
                out.add((min(i, j), max(i, j)))
    return out


def toca(a: Rect, b: Rect) -> bool:
    """Si dos rectángulos se tocan o se cruzan (también con alto 0, como una barra de alternativa)."""
    return a.left() <= b.right() and b.left() <= a.right() and a.top() <= b.bottom() and b.top() <= a.bottom()


def marcos_grupo(a: dict[str, Any]) -> list[Rect]:
    """Dónde quedan, en el dibujo, los marcos vacíos que se mueven con el grupo (con su nombre debajo)."""
    dx, dy = a["x"] - a["x0"], a["y"] - a["y0"]
    return [Rect(x + dx + SX, y + dy, VACIO_W, VACIO_H + 20)
            for i, (x, y) in a["inicio"].items() if a["tipos"][i] == "marco"]


def huella_arrastre(a: dict[str, Any], elementos, moviendo: set[str]) -> list[Rect]:
    """Piezas que lleva el arrastre, en su posición actual."""
    tipo = a.get("tipo")
    if tipo == "marco":
        return [Rect(a["x"] + SX, a["y"], VACIO_W, VACIO_H + 20)]
    huella = [r for i, r, dueno in elementos if i in moviendo or dueno in moviendo]
    return huella + marcos_grupo(a) if tipo == "grupo" else huella
