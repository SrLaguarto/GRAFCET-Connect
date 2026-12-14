"""Terminales de los enlaces cortados entre hojas de Planos."""
from collections import defaultdict

from PySide6.QtCore import QRectF

from grafcet.routing import NORMAL, SENTIDO, orientacion, punto_t

from .diagrama import Z_LINK, _Pintor, rects_textos_t
from .geometria.acciones import acciones_etapa, geometria_acciones, rect_marca_accion
from .geometria.base import BARRA_GROSOR, H, barra, posiciones
from .geometria.enlaces import _otros_t, enlaces, simul_d

ETIQUETA_LLEGADA = "{prefijo} {etapas}\nPágina {pagina}"
LARGO_LLEGADA = 34
LARGO_SALIDA = LARGO_LLEGADA
TAMANO_ROTULO = 12
PASO_LINEA = 14
PASO_ROTULOS = 22


def terminales_entre_hojas(modelo, capas_por_hoja):
    """Resuelve los destinos por hoja y por capa en el orden del cajetín."""
    sitios = defaultdict(lambda: defaultdict(set))
    for numero, capas in enumerate(capas_por_hoja, 1):
        for indice, capa in enumerate(capas):
            for ref in capa["refs"]:
                sitios[ref][numero].add(indice)
    nodos = {
        n["id"]: n
        for clave in ("steps", "macros", "transitions", "bars")
        for n in modelo.get(clave, [])
    }
    trans_ids = {t["id"] for t in modelo.get("transitions", [])}
    pos = posiciones(modelo)

    def etiqueta(refs):
        return ", ".join(nodos.get(r, {}).get("label", r) for r in refs)

    def info_rama(pts):
        if len(pts) >= 3 and pts[2][0] != pts[1][0]:
            dx = 1 if pts[2][0] > pts[1][0] else -1
            return ("rama", dx, 0, pts[1][1])
        return ("rama", 0, 1, None)

    terminales = defaultdict(list)
    for enlace in modelo.get("links", []):
        rol = enlace["rol"]
        tid, sid = enlace["tid"], enlace["sid"]
        if tid not in sitios or sid not in sitios or tid not in nodos or sid not in nodos:
            continue
        if rol == "post":
            origenes, destinos = sitios[tid], sitios[sid]
            etapa = nodos[sid].get("label", sid)
            transicion = nodos[tid]
            anteriores = etiqueta(transicion["pre"])
            extra = ("simul", pos[sid][0]) if transicion.get("simulPost") and sid in pos else None
            for pagina, capas in origenes.items():
                _anotar_terminales(terminales, pagina, capas, destinos, tid, True, etapa, extra)
            for pagina, capas in destinos.items():
                _anotar_terminales(terminales, pagina, capas, origenes, sid, False, anteriores)
        elif rol == "pre":
            origenes, destinos = sitios[sid], sitios[tid]
            transicion = nodos[tid]
            siguientes = etiqueta(transicion["post"])
            origen = nodos[sid].get("label", sid)
            extra = info_rama(enlace["pts"])
            for pagina, capas in origenes.items():
                _anotar_terminales(terminales, pagina, capas, destinos, sid, True, siguientes, extra)
            for pagina, capas in destinos.items():
                _anotar_terminales(terminales, pagina, capas, origenes, tid, False, origen)
        elif rol == "barra":
            bar = nodos[tid]
            bx, _by, w, _h = barra(bar)
            cx = min(max(pos[sid][0], bx), bx + w) if sid in pos else bx + w / 2
            if sid in bar.get("abajo", ()):
                origenes, destinos = sitios[tid], sitios[sid]
                dest_lbl = etiqueta(nodos[sid]["post"]) if sid in trans_ids else nodos[sid].get("label", sid)
                arriba_ids = [
                    r for a in bar.get("arriba", ())
                    for r in (nodos[a]["pre"] if a in trans_ids else (a,))
                ]
                orig_lbl = etiqueta(arriba_ids)
                for pagina, capas in origenes.items():
                    _anotar_terminales(terminales, pagina, capas, destinos, tid, True, dest_lbl, ("barra_sal", cx))
                for pagina, capas in destinos.items():
                    _anotar_terminales(terminales, pagina, capas, origenes, sid, False, orig_lbl)
            elif sid in bar.get("arriba", ()):
                origenes, destinos = sitios[sid], sitios[tid]
                abajo_ids = [
                    r for z in bar.get("abajo", ())
                    for r in (nodos[z]["post"] if z in trans_ids else (z,))
                ]
                dest_lbl = etiqueta(abajo_ids)
                orig_lbl = etiqueta(nodos[sid]["pre"]) if sid in trans_ids else nodos[sid].get("label", sid)
                extra_sal = info_rama(enlace["pts"]) if sid not in trans_ids else None
                for pagina, capas in origenes.items():
                    _anotar_terminales(terminales, pagina, capas, destinos, sid, True, dest_lbl, extra_sal)
                for pagina, capas in destinos.items():
                    _anotar_terminales(terminales, pagina, capas, origenes, tid, False, orig_lbl, ("barra_ll", cx))
    return terminales


def _anotar_terminales(terminales, pagina, capas, vecinas, ident, salida, nombre, extra=None):
    # Si hay una copia del otro extremo en la propia hoja, el enlace no es entre hojas.
    if pagina in vecinas:
        return
    otra = min(vecinas)
    if nombre:
        prefijo = "Etapas" if "," in nombre else "Etapa"
        texto = ETIQUETA_LLEGADA.format(prefijo=prefijo, etapas=nombre, pagina=otra)
    else:
        texto = f"Página {otra}"
    dato = (ident, salida, texto) if extra is None else (ident, salida, texto, extra)
    for indice in capas:
        terminales[pagina, indice].append(dato)


def dibujar_terminales(escena, modelo):
    terminales = modelo.get("_terminales", ())
    if not terminales:
        return
    grupos = defaultdict(list)
    for item in terminales:
        ident, salida, texto = item[:3]
        extra = item[3] if len(item) > 3 else None
        grupos[ident, salida].append((texto, extra))

    pos = posiciones(modelo)
    transiciones = {t["id"]: t for t in modelo.get("transitions", [])}
    barras = {b["id"]: b for b in modelo.get("bars", [])}
    enlaces_capa = enlaces(modelo)
    obstaculos = _obstaculos_modelo(modelo, pos)
    pintor = _Pintor(escena)
    ocupados = []

    for (ident, salida), items in grupos.items():
        if ident in transiciones:
            _dibujar_en_transicion(
                pintor, transiciones[ident], pos, salida, items, enlaces_capa, obstaculos, ocupados
            )
        elif ident in barras:
            _dibujar_en_barra(pintor, barras[ident], salida, items, enlaces_capa, obstaculos, ocupados)
        elif ident in pos:
            x, y = pos[ident]
            if salida:
                _dibujar_salidas_etapa(pintor, ident, x, y + H, items, enlaces_capa, obstaculos, ocupados)
            else:
                _dibujar_llegadas_vertical(pintor, x, y - H, [t for t, _ in items], obstaculos, ocupados)


def _obstaculos_modelo(modelo, pos):
    obstaculos = []
    for coll in ("steps", "macros"):
        for n in modelo.get(coll, []):
            if n["id"] in pos:
                x, y = pos[n["id"]]
                obstaculos.append(QRectF(x - H, y - H, 2 * H, 2 * H))
    for s in modelo.get("steps", []):
        if s["id"] not in pos:
            continue
        x, y = pos[s["id"]]
        acciones = acciones_etapa(modelo, s)
        if not acciones:
            continue
        cajas, _ = geometria_acciones(x, y, acciones, s.get("actionLayout", "fila"), medir=_Pintor.ancho)
        for a, ax, cy, w in cajas:
            obstaculos.append(QRectF(ax, cy - H, w, 2 * H))
            marca = rect_marca_accion(ax, cy, a, _Pintor.ancho)
            if marca is not None:
                obstaculos.append(QRectF(*marca))
    for t in modelo.get("transitions", []):
        if t["id"] not in pos:
            continue
        tx, ty = pos[t["id"]]
        for r in rects_textos_t(t, tx, ty):
            if r is not None:
                obstaculos.append(r)
    for b in modelo.get("bars", []):
        bx, by, w, h = barra(b)
        obstaculos.append(QRectF(bx, by, w, max(float(h), 4.0)))
    return obstaculos


def _ancho_rotulo(pintor, lineas):
    return max((pintor.ancho(pintor.seg(linea), TAMANO_ROTULO) for linea in lineas), default=0.0)


def _dibujar_lineas(pintor, x, y_primera, lineas, anchor="middle"):
    for i, linea in enumerate(lineas):
        pintor.text(
            x,
            y_primera + i * PASO_LINEA,
            pintor.seg(linea),
            TAMANO_ROTULO,
            "text",
            Z_LINK + 0.1,
            anchor=anchor,
        )


def _rect_rotulo(x_anchor, y_primera, anchor, ancho, n_lineas, ascenso):
    x0 = x_anchor - ancho if anchor == "end" else x_anchor - ancho / 2 if anchor == "middle" else x_anchor
    top = y_primera - ascenso
    alto = ascenso + (n_lineas - 1) * PASO_LINEA + 3
    return QRectF(x0, top, ancho, alto)


def _posicionar_rotulo(pintor, px, py, ux, uy, lineas, obstaculos, ocupados):
    ascenso = pintor.ascenso(TAMANO_ROTULO)
    ancho = _ancho_rotulo(pintor, lineas)
    n = len(lineas)
    if uy > 0:
        anchor, x0, y0 = "middle", px, py + 4 + ascenso
        deltas = ((0, 0), (16, 0), (-16, 0), (0, 14))
    elif uy < 0:
        anchor, x0, y0 = "middle", px, py - 5 - (n - 1) * PASO_LINEA
        deltas = ((0, 0), (-16, 0), (16, 0), (0, -14))
    elif ux < 0:
        anchor, x0, y0 = "end", px - 5, py + (ascenso - (n - 1) * PASO_LINEA) / 2
        deltas = ((0, 0), (0, 6), (0, -6), (0, 14), (0, -14), (-16, 0))
    else:
        anchor, x0, y0 = "start", px + 5, py + (ascenso - (n - 1) * PASO_LINEA) / 2
        deltas = ((0, 0), (0, 6), (0, -6), (0, 14), (0, -14), (16, 0))

    todos = obstaculos + ocupados
    for dx, dy in deltas:
        rect = _rect_rotulo(x0 + dx, y0 + dy, anchor, ancho, n, ascenso)
        if not any(rect.intersects(o) for o in todos):
            ocupados.append(rect)
            return x0 + dx, y0 + dy, anchor, rect
    rect = _rect_rotulo(x0, y0, anchor, ancho, n, ascenso)
    ocupados.append(rect)
    return x0, y0, anchor, rect


def _flecha(pintor, x, y, ux=0.0, uy=1.0):
    pintor.poly(
        [
            (x, y),
            (x - 11 * ux - 5 * uy, y - 11 * uy + 5 * ux),
            (x - 11 * ux + 5 * uy, y - 11 * uy - 5 * ux),
        ],
        None,
        Z_LINK + 0.1,
        fill="text",
    )


def _hay_enlace_vertical_en(enlaces_capa, x, y, abajo=True):
    for e in enlaces_capa:
        for a, b in zip(e["pts"], e["pts"][1:]):
            if abs(a[0] - x) <= 1.0 and abs(b[0] - x) <= 1.0:
                if abajo and min(a[1], b[1]) <= y + 2 and max(a[1], b[1]) > y + 2:
                    return True
                if not abajo and max(a[1], b[1]) >= y - 2 and min(a[1], b[1]) < y - 2:
                    return True
    return False


def _dibujar_salidas_vertical(pintor, x, y, items, enlaces_capa, obstaculos, ocupados, ancho_extra=0.0):
    trazo = pintor.pen("text")
    cola = y + LARGO_SALIDA
    ocupado_centro = _hay_enlace_vertical_en(enlaces_capa, x, y, abajo=True)
    lateral = x
    ancho_prev = ancho_extra
    for indice, (texto, extra) in enumerate(items):
        lineas = texto.split("\n")
        ancho = _ancho_rotulo(pintor, lineas)
        if indice == 0 and not ocupado_centro:
            lateral = x
        else:
            paso = (ancho_prev + ancho) / 2 + 16
            if indice == 0 and isinstance(extra, tuple) and extra[0] == "simul" and extra[1] < x:
                lateral = x - paso
            else:
                lateral += paso
        recorrido = [(x, y), (lateral, cola)] if lateral == x else [(x, y), (x, y + 12), (lateral, y + 12), (lateral, cola)]
        pintor.poly(recorrido, trazo, Z_LINK)
        _flecha(pintor, lateral, cola, 0.0, 1.0)
        xr, yr, anchor, _ = _posicionar_rotulo(pintor, lateral, cola, 0.0, 1.0, lineas, obstaculos, ocupados)
        _dibujar_lineas(pintor, xr, yr, lineas, anchor)
        ancho_prev = ancho


def _dibujar_llegadas_vertical(pintor, x, y, textos, obstaculos, ocupados):
    trazo = pintor.pen("text")
    inicio = y - LARGO_LLEGADA
    lateral = x
    ancho_prev = 0.0
    for indice, texto in enumerate(textos):
        lineas = texto.split("\n")
        ancho = _ancho_rotulo(pintor, lineas)
        if indice > 0:
            lateral -= (ancho_prev + ancho) / 2 + 16
        recorrido = [(lateral, inicio), (lateral, y - 14), (x, y - 14), (x, y)]
        pintor.poly(recorrido, trazo, Z_LINK)
        xr, yr, anchor, _ = _posicionar_rotulo(pintor, lateral, inicio, 0.0, -1.0, lineas, obstaculos, ocupados)
        _dibujar_lineas(pintor, xr, yr, lineas, anchor)
        ancho_prev = ancho
    _flecha(pintor, x, y, 0.0, 1.0)


def _dibujar_salidas_etapa(pintor, _ident, x, y, items, enlaces_capa, obstaculos, ocupados):
    trazo = pintor.pen("text")
    verticales = []
    horizontales = []
    for texto, extra in items:
        if isinstance(extra, tuple) and extra[0] == "rama" and extra[1] != 0:
            horizontales.append((texto, extra[1], extra[3]))
        else:
            verticales.append((texto, extra))

    if verticales:
        _dibujar_salidas_vertical(pintor, x, y, verticales, enlaces_capa, obstaculos, ocupados)

    ascenso = pintor.ascenso(TAMANO_ROTULO)
    for texto, dx, y_drop in horizontales:
        lineas = texto.split("\n")
        ancho = _ancho_rotulo(pintor, lineas)
        y0 = y_drop if y_drop is not None else y + 20
        todos = obstaculos + ocupados
        while True:
            tip_x = x + dx * LARGO_SALIDA
            xr_test = tip_x + 5 if dx > 0 else tip_x - 5
            yr_test = y0 + (ascenso - (len(lineas) - 1) * PASO_LINEA) / 2
            rect = _rect_rotulo(xr_test, yr_test, "start" if dx > 0 else "end", ancho, len(lineas), ascenso)
            if not any(rect.intersects(o) for o in todos):
                break
            y0 += max(30.0, rect.height() + 6.0)
        tip_x = x + dx * LARGO_SALIDA
        pintor.poly([(x, y), (x, y0), (tip_x, y0)], trazo, Z_LINK)
        _flecha(pintor, tip_x, y0, float(dx), 0.0)
        xr, yr, anchor, _ = _posicionar_rotulo(pintor, tip_x, y0, float(dx), 0.0, lineas, obstaculos, ocupados)
        _dibujar_lineas(pintor, xr, yr, lineas, anchor)


def _dibujar_en_transicion(pintor, t, pos, salida, items, enlaces_capa, obstaculos, ocupados):
    tx, ty = pos[t["id"]]
    ori = orientacion(t)
    ux, uy = SENTIDO[ori]
    nx, ny = NORMAL[ori]
    if salida:
        if t.get("simulPost"):
            d_sim = simul_d(t, tx, ty, _otros_t(t, pos, 1), 1)
            base = punto_t(t, tx, ty, d_sim + BARRA_GROSOR)
        else:
            base = (tx, ty)
        if (ux, uy) == (0, 1):
            _dibujar_salidas_vertical(pintor, base[0], base[1], items, enlaces_capa, obstaculos, ocupados)
            return
        trazo = pintor.pen("text")
        off = 0.0
        for indice, (texto, _extra) in enumerate(items):
            lineas = texto.split("\n")
            if indice > 0:
                off += PASO_ROTULOS + (len(lineas) - 1) * PASO_LINEA
            tip = (base[0] + ux * LARGO_SALIDA + nx * off, base[1] + uy * LARGO_SALIDA + ny * off)
            if off == 0.0:
                recorrido = [base, tip]
            else:
                codo = (base[0] + ux * 12, base[1] + uy * 12)
                recorrido = [base, codo, (codo[0] + nx * off, codo[1] + ny * off), tip]
            pintor.poly(recorrido, trazo, Z_LINK)
            _flecha(pintor, tip[0], tip[1], float(ux), float(uy))
            xr, yr, anchor, _ = _posicionar_rotulo(pintor, tip[0], tip[1], float(ux), float(uy), lineas, obstaculos, ocupados)
            _dibujar_lineas(pintor, xr, yr, lineas, anchor)
        return

    # Llegada a una transición (enlace etapa -> transición cortado).
    if t.get("simulPre"):
        d_sim = simul_d(t, tx, ty, _otros_t(t, pos, -1), -1)
        end = punto_t(t, tx, ty, -(d_sim + BARRA_GROSOR))
    else:
        end = (tx, ty)
    if (ux, uy) == (0, 1):
        _dibujar_llegadas_vertical(pintor, end[0], end[1], [t_txt for t_txt, _ in items], obstaculos, ocupados)
        return
    trazo = pintor.pen("text")
    off = 0.0
    for indice, (texto, _extra) in enumerate(items):
        lineas = texto.split("\n")
        if indice > 0:
            off += PASO_ROTULOS + (len(lineas) - 1) * PASO_LINEA
        ini = (end[0] - ux * LARGO_LLEGADA + nx * off, end[1] - uy * LARGO_LLEGADA + ny * off)
        if off == 0.0:
            recorrido = [ini, end]
        else:
            codo = (end[0] - ux * 14, end[1] - uy * 14)
            recorrido = [ini, (codo[0] + nx * off, codo[1] + ny * off), codo, end]
        pintor.poly(recorrido, trazo, Z_LINK)
        xr, yr, anchor, _ = _posicionar_rotulo(
            pintor, ini[0], ini[1], float(-ux), float(-uy), lineas, obstaculos, ocupados
        )
        _dibujar_lineas(pintor, xr, yr, lineas, anchor)
    _flecha(pintor, end[0], end[1], float(ux), float(uy))


def _dibujar_en_barra(pintor, b, salida, items, enlaces_capa, obstaculos, ocupados):
    bx, by, w, h = barra(b)
    por_x = defaultdict(list)
    for texto, extra in items:
        cx = extra[1] if isinstance(extra, tuple) and len(extra) > 1 else bx + w / 2
        por_x[cx].append((texto, extra))
    for cx, sub in por_x.items():
        if salida:
            _dibujar_salidas_vertical(pintor, cx, by + h, sub, enlaces_capa, obstaculos, ocupados)
        else:
            _dibujar_llegadas_vertical(pintor, cx, by, [t for t, _ in sub], obstaculos, ocupados)
