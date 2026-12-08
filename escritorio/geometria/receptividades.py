"""Colocación de la única transición cuya receptividad se está editando."""
from dataclasses import dataclass, field
from math import ceil, floor

from grafcet.routing import TALLO_T, _limpia, enlaces as recorridos, orientacion

from .acciones import acciones_etapa, geometria_acciones, grupos_sueltos, rect_marca_accion
from .base import (
    ACT_BUS, ACT_LINK, EVOLUCION_HORIZONTAL, H, SX, TB, Punto, Rect, barra, caja_barra, caja_etapa, posiciones,
)
from .comentarios import distribuir
from .enlaces import enlaces, recalcular
from .indice_filas import IndiceFilas
from .textos import (
    MARGEN_COMENTARIO, _obstaculos_etiquetas_comentarios, pos_comentario_e, pos_comentario_t, rects_comentarios,
    rects_textos_t,
)

MARGEN = 4


@dataclass
class Colocacion:
    centro: Punto
    sentido: str
    estilos: dict = field(default_factory=dict)
    trazado: dict = field(default_factory=dict)


def segmentos(puntos):
    """Tramos con el grosor del trazo, para detectar también los enlaces verticales u horizontales."""
    return [
        Rect(min(x, u) - 1, min(y, v) - 1, abs(u - x) + 2, abs(v - y) + 2)
        for (x, y), (u, v) in zip(puntos, puntos[1:]) if (x, y) != (u, v)
    ]


def _trazos_acciones(M, medir):
    for etapa in M["steps"]:
        acciones = acciones_etapa(M, etapa)
        if not acciones:
            continue
        x = etapa["x"] + SX
        y = etapa["y"]
        disp = etapa.get("actionLayout", "fila")
        if disp not in ("columna", "matriz-2", "fila-separada"):
            yield Rect(x + H - 1, y - 1, ACT_LINK + 2, 2)
            continue
        _, trazos = geometria_acciones(x, y, acciones, disp, medir=medir)
        for puntos in trazos:
            yield from segmentos(puntos)


def _libre(huella, obstaculos, margen=0):
    zonas = [
        r.adjusted(-margen, -margen, margen, margen) if margen else r
        for r in huella if r is not None
    ]
    return not any(z.intersects(o) for z in zonas for o in obstaculos)


def _choca_rect(comprobar, rect):
    return any(r.intersects(rect) for r in comprobar)


def _choca_cajas_acciones(cajas, comprobar, medir):
    for a, ax, cy, w in cajas:
        if _choca_rect(comprobar, Rect(ax, cy - H, w, 2 * H)):
            return True
        marca = rect_marca_accion(ax, cy, a, medir)
        if marca is not None and _choca_rect(comprobar, marca):
            return True
    return False


def _choca_nodos(anterior, tid, comprobar, limites, medir):
    cx0, cy0, cx1, cy1 = limites
    for otra in anterior.get("transitions", []):
        if otra["id"] == tid:
            continue
        tx = otra["x"] + SX
        ty = otra["y"]
        if ty + 31 <= cy0 or ty - 34 >= cy1:
            continue
        if _choca_rect(comprobar, caja_barra(orientacion(otra), tx, ty)):
            return True
        for rect in rects_textos_t(otra, tx, ty, medir):
            if rect is not None and _choca_rect(comprobar, rect):
                return True
    for s in anterior.get("steps", []):
        if s["id"] == tid:
            continue
        x = s["x"] + SX
        y = s["y"]
        if x + H > cx0 and x - H < cx1 and y + H > cy0 and y - H < cy1:
            if _choca_rect(comprobar, caja_etapa(x, y)):
                return True
        acciones = acciones_etapa(anterior, s)
        if not acciones or x + H + ACT_LINK >= cx1 or y - 42 >= cy1:
            continue
        disp = s.get("actionLayout", "fila")
        if disp not in ("columna", "matriz-2") and y + 42 <= cy0:
            continue
        cajas = geometria_acciones(x, y, acciones, disp, medir=medir)[0]
        if _choca_cajas_acciones(cajas, comprobar, medir):
            return True
    return False


def _choca_otros_obstaculos(anterior, tid, comprobar, limites, medir):
    cx0, cy0, cx1, cy1 = limites
    for m in anterior.get("macros", []):
        if m["id"] == tid:
            continue
        x = m["x"] + SX
        y = m["y"]
        if x + H > cx0 and x - H < cx1 and y + H > cy0 and y - H < cy1:
            if _choca_rect(comprobar, caja_etapa(x, y)):
                return True
    for g, miembros in grupos_sueltos(anterior).items():
        if g == tid:
            continue
        disp = (anterior.get("actionLayouts") or {}).get(g, "fila")
        cajas = geometria_acciones(miembros[0]["x"] + SX, miembros[0]["y"], miembros, disp, True, medir=medir)[0]
        if _choca_cajas_acciones(cajas, comprobar, medir):
            return True
    for b in anterior.get("bars", []):
        if b["id"] == tid:
            continue
        bx, by, bw, bh = barra(b)
        if _choca_rect(comprobar, Rect(bx, by, bw, max(float(bh), 4.0))):
            return True
    for n in anterior.get("annotations", []):
        if n["id"] == tid:
            continue
        if _choca_rect(comprobar, Rect(n["x"] + SX, n["y"], n["width"], n["height"])):
            return True
    return False


def _choca_obstaculos(anterior, tid, comprobar, limites, medir, medir_comentario):
    if _choca_nodos(anterior, tid, comprobar, limites, medir):
        return True
    if _choca_otros_obstaculos(anterior, tid, comprobar, limites, medir):
        return True
    return _choca_comentarios(anterior, tid, comprobar, limites, medir, medir_comentario)


def _choca_comentarios(anterior, tid, comprobar, limites, medir, medir_comentario):
    _, cy0, cx1, cy1 = limites
    for otra in anterior.get("transitions", []):
        if otra["id"] == tid or not otra.get("comment"):
            continue
        yc = otra["y"] - TB - 14 if orientacion(otra) in EVOLUCION_HORIZONTAL else otra["y"]
        cw, ch = medir_comentario(otra["comment"])
        if yc + ch / 2 <= cy0 or yc - ch / 2 >= cy1:
            continue
        w = medir(otra["cond"], 14) if otra.get("cond") else 0.0
        x, yc = pos_comentario_t(otra, otra["x"] + SX, otra["y"], w)
        if _choca_rect(comprobar, Rect(x, yc - ch / 2, cw, ch)):
            return True
    for s in anterior.get("steps", []):
        if s["id"] == tid or not s.get("comment"):
            continue
        x = s["x"] + SX
        y = s["y"]
        if x + H + 10 >= cx1:
            continue
        cw, ch = medir_comentario(s["comment"])
        if y + ch / 2 <= cy0 or y - ch / 2 >= cy1:
            continue
        cajas = geometria_acciones(x, y, acciones_etapa(anterior, s), s.get("actionLayout", "fila"), medir=medir)[0]
        xc, yc = pos_comentario_e(x, y, max([ax + w for _, ax, _, w in cajas] + [x + H]))
        if _choca_rect(comprobar, Rect(xc, yc - ch / 2, cw, ch)):
            return True
    return False


def _choca_lineas(vista, comprobar, limites, medir):
    cx0, cy0, cx1, cy1 = limites
    for e in enlaces(vista):
        pts = e["pts"]
        for (x, y), (u, v) in zip(pts, pts[1:]):
            if (x, y) == (u, v):
                continue
            x0, x1 = (x - 1, u + 1) if x <= u else (u - 1, x + 1)
            y0, y1 = (y - 1, v + 1) if y <= v else (v - 1, y + 1)
            if x0 < cx1 and cx0 < x1 and y0 < cy1 and cy0 < y1:
                if _choca_rect(comprobar, Rect(x0, y0, x1 - x0, y1 - y0)):
                    return True
    for s in vista["steps"]:
        acciones = acciones_etapa(vista, s)
        if not acciones:
            continue
        x = s["x"] + SX
        y = s["y"]
        if x + H - 1 >= cx1 or y - 1 >= cy1:
            continue
        disp = s.get("actionLayout", "fila")
        if disp not in ("columna", "matriz-2", "fila-separada"):
            if y + 1 > cy0 and x + H + ACT_LINK + 1 > cx0:
                if _choca_rect(comprobar, Rect(x + H - 1, y - 1, ACT_LINK + 2, 2)):
                    return True
            continue
        if disp == "fila-separada" and y + H + ACT_BUS + 1 <= cy0:
            continue
        _, trazos = geometria_acciones(x, y, acciones, disp, medir=medir)
        for puntos in trazos:
            for r in segmentos(puntos):
                if _choca_rect(comprobar, r):
                    return True
    return False


def _cabe_en_sitio(anterior, vista, tid, comprobar, medir, medir_comentario):
    cajas = [r.limites() for r in comprobar if r.w and r.h]
    if not cajas:
        return True
    limites = (
        min(b[0] for b in cajas),
        min(b[1] for b in cajas),
        max(b[2] for b in cajas),
        max(b[3] for b in cajas),
    )
    if _choca_obstaculos(anterior, tid, comprobar, limites, medir, medir_comentario):
        return False
    return not _choca_lineas(vista, comprobar, limites, medir)


def _indice(rectangulos):
    indice = IndiceFilas[Rect]()
    for r in rectangulos:
        indice.agregar(r.top(), r.bottom(), r)
    return indice


@dataclass
class _Vuelta:
    pre: dict
    post: dict
    carril: float
    techo: float
    suelo: float

    @classmethod
    def desde(cls, propios):
        pre = [e for e in propios if e["rol"] == "pre"]
        post = [e for e in propios if e["rol"] == "post"]
        if len(pre) != 1 or len(post) != 1 or len(propios) != 2:
            return None
        a, b = pre[0]["pts"], post[0]["pts"]
        if len(a) < 3 or len(b) < 3 or a[0][1] <= b[-1][1]:
            return None
        suelo = a[1][1]
        if len(b) == 6 and not post[0].get("orient"):
            suelo = max(suelo, b[1][1])
        techo = b[-2][1]
        if len(a) == 6 and not pre[0].get("orient"):
            techo = min(techo, a[-2][1])
        lados = sorted((a[0][0], b[-1][0]))
        subidas = [
            (y - v, x) for pts in (a, b) for (x, y), (u, v) in zip(pts, pts[1:])
            if x == u and y > v and (x < lados[0] or x > lados[1])
        ]
        if not subidas or suelo <= techo:
            return None
        return cls(pre[0], post[0], max(subidas)[1], techo, suelo)

    def _con_trazado(self, centro, sentido, pre, post):
        return Colocacion(centro, sentido, trazado={
            self.pre["id"]: pre, self.post["id"]: post,
        })

    def verticales(self, centro, limite, sentido):
        lo, hi = self.techo + TALLO_T, self.suelo - TALLO_T
        if lo > hi:
            return
        y = min(max(centro[1], lo), hi)
        origen = self.pre["pts"][0]
        destino = self.post["pts"][-1]
        for x in _cercanos(self.carril - limite, self.carril, self.carril):
            p = (x, y)
            pre = [origen, (origen[0], self.suelo), (x, self.suelo), p]
            post = [p, (x, self.techo), (destino[0], self.techo), destino]
            yield self._con_trazado(p, sentido, pre, post)


def _cercanos(lo, hi, x):
    """Posiciones enteras de dibujo, ordenadas por distancia a x."""
    inicio, fin = ceil(lo), floor(hi)
    if inicio > fin:
        return
    preferido = min(max(round(x), inicio), fin)
    yield preferido
    for d in range(1, max(preferido - inicio, fin - preferido) + 1):
        if preferido - d >= inicio:
            yield preferido - d
        if preferido + d <= fin:
            yield preferido + d


def _mover(M, t, candidato):
    x, y = candidato.centro
    nueva = {**t, "x": x - SX, "y": y, "orient": candidato.sentido}
    ts = [nueva if otra["id"] == t["id"] else otra for otra in M["transitions"]]
    return {**M, "transitions": ts}, nueva


def _estilos_vuelta(M, candidato):
    """Traduce la vuelta a ajustes de tramo del enrutador ya guardables en el proyecto."""
    estilos = dict(M.get("linkStyles", {}))
    for ident in candidato.trazado:
        estilo = dict(estilos.get(ident, {}))
        estilo.pop("route", None)
        estilos[ident] = estilo
    for e in recorridos({**M, "linkStyles": estilos}):
        deseado = candidato.trazado.get(e["id"])
        if deseado is None:
            continue
        actual = e["pts"]
        if len(actual) != len(deseado):
            return None
        tramos = {"n": str(len(actual))}
        for i in range(1, len(actual) - 2):
            vertical = actual[i][0] == actual[i + 1][0]
            eje = 0 if vertical else 1
            if actual[i][eje] != deseado[i][eje]:
                tramos[str(i)] = str(deseado[i][eje] - actual[i][eje])
        if len(tramos) > 1:
            estilos[e["id"]]["route"] = {"tramos": tramos}
    return estilos


def _quiebros(pts):
    return max(0, len(_limpia(pts)) - 2)


def _rect_comentario_t(t, medir, medir_comentario):
    if not t.get("comment") or medir_comentario is None:
        return None
    w = medir(t["cond"], 14) if t.get("cond") else 0.0
    x, yc = pos_comentario_t(t, t["x"] + SX, t["y"], w)
    cw, ch = medir_comentario(t["comment"])
    return Rect(x, yc - ch / 2, cw, ch)


def _huella(t, medir, medir_comentario=None):
    x, y = t["x"] + SX, t["y"]
    etq, cond = rects_textos_t(t, x, y, medir)
    barra = caja_barra(orientacion(t), x, y)
    com = _rect_comentario_t(t, medir, medir_comentario) if orientacion(t) in EVOLUCION_HORIZONTAL else None
    return etq, cond, barra, com


def _ajenas(M, tid):
    return {e["id"]: e for e in enlaces(M) if e.get("tid") != tid}


def _lineas(M, medir):
    return [r for e in enlaces(M) for r in segmentos(e["pts"])] + list(_trazos_acciones(M, medir))


class _Busqueda:
    def __init__(self, base, vista, t, medir, medir_comentario):
        self.base, self.t = base, t
        self.medir, self.medir_comentario = medir, medir_comentario
        self.horizontal = orientacion(t) in EVOLUCION_HORIZONTAL
        self.manuales = {
            lid for lid, st in (base.get("linkStyles") or {}).items()
            if isinstance(st, dict) and st.get("route")
        }
        propios_prev = [e for e in enlaces(vista) if e.get("tid") == t["id"]]
        self.destinos_post = {e["sid"] for e in propios_prev if e["rol"] == "post"} if self.horizontal else set()
        self.quiebros_prev = {e["id"]: _quiebros(e["pts"]) for e in propios_prev}
        self.ajenas = _ajenas(vista, t["id"])
        self.posiciones = posiciones(vista)
        rects = _obstaculos_etiquetas_comentarios(vista, medir) + rects_comentarios(vista, medir, medir_comentario)
        self.obstaculos = [r for ident, r in rects if ident != t["id"]]
        trazos = [
            r for e in self.ajenas.values()
            if not self._es_carril_compartido_auto(e)
            for r in segmentos(e["pts"])
        ]
        trazos.extend(_trazos_acciones(vista, medir))
        self.indice = _indice(self.obstaculos + trazos)
        self.receptividades = [
            rect for otra in vista["transitions"] if otra["id"] != t["id"]
            for rect in (rects_textos_t(otra, *self.posiciones[otra["id"]], medir)[1],)
            if rect is not None
        ]

    def _es_carril_compartido_auto(self, e):
        return (
            self.horizontal
            and e["rol"] == "post"
            and e["sid"] in self.destinos_post
            and e["id"] not in self.manuales
        )

    def _ajenas_compatibles(self, vista, tid):
        ajenas_nuevas = _ajenas(vista, tid)
        if set(ajenas_nuevas) != set(self.ajenas):
            return None
        recalculados = []
        for lid, nuevo in ajenas_nuevas.items():
            viejo = self.ajenas[lid]
            if nuevo["pts"] == viejo["pts"]:
                continue
            if not self._es_carril_compartido_auto(nuevo) or len(nuevo["pts"]) != len(viejo["pts"]):
                return None
            recalculados.append(nuevo)
        return recalculados

    def probar(self, candidato):
        M, t = _mover(self.base, self.t, candidato)
        etq, cond, barra, com = _huella(t, self.medir, self.medir_comentario)
        for r, margen in ((etq, MARGEN), (cond, MARGEN), (barra, MARGEN), (com, MARGEN_COMENTARIO)):
            if r is not None:
                zona = r.adjusted(-margen, -margen, margen, margen)
                if any(zona.intersects(o) for _, o in self.indice.buscar(zona.top(), zona.bottom())):
                    return False
        if candidato.trazado:
            estilos = _estilos_vuelta(M, candidato)
            if estilos is None:
                return False
            M["linkStyles"] = estilos
        elif candidato.estilos:
            estilos = dict(M.get("linkStyles", {}))
            estilos.update(candidato.estilos)
            M["linkStyles"] = estilos
        recalcular(M)
        vista = distribuir(M, self.medir, self.medir_comentario)
        posiciones_nuevas = posiciones(vista)
        tid = t["id"]
        if any(posiciones_nuevas.get(i) != p for i, p in self.posiciones.items() if i != tid):
            return False
        if posiciones_nuevas[tid] != candidato.centro:
            return False
        recalculados = self._ajenas_compatibles(vista, tid)
        if recalculados is None:
            return False
        if not self._cabe(vista, t, candidato, recalculados):
            return False
        if candidato.trazado:
            candidato.estilos = {i: estilos[i] for i in candidato.trazado}
        return True

    def _cabe(self, vista, t, candidato, recalculados):
        etiqueta, condicion, barra, comentario = _huella(t, self.medir, self.medir_comentario)
        rects = _obstaculos_etiquetas_comentarios(vista, self.medir)
        rects += rects_comentarios(vista, self.medir, self.medir_comentario)
        pares_obs = [(ident, r) for ident, r in rects if ident != t["id"]]
        obstaculos = [r for _, r in pares_obs]
        if not _libre((etiqueta, condicion, barra), obstaculos, MARGEN):
            return False
        if comentario is not None and not _libre((comentario,), obstaculos, MARGEN_COMENTARIO):
            return False
        if not _libre((condicion, comentario), _lineas(vista, self.medir)):
            return False
        propios = [e for e in enlaces(vista) if e.get("tid") == t["id"]]
        tramos = [r for e in propios for r in segmentos(e["pts"])]
        if not _libre(tramos, self.receptividades):
            return False
        if self.horizontal:
            for e in propios:
                if e["id"] in self.quiebros_prev and _quiebros(e["pts"]) > self.quiebros_prev[e["id"]]:
                    return False
                obs_e = [r for ident, r in pares_obs if ident != e["sid"]]
                if not _libre(segmentos(e["pts"]), obs_e):
                    return False
        for e in recalculados:
            tramos_r = segmentos(e["pts"])
            if not _libre(tramos_r, self.receptividades):
                return False
            obs_r = [r for ident, r in pares_obs if ident not in (e["sid"], e["tid"])]
            if not _libre(tramos_r, obs_r):
                return False
        if not candidato.trazado:
            return True
        for e in propios:
            if e["pts"] != candidato.trazado[e["id"]]:
                return False
            terminal = caja_etapa(*self.posiciones[e["sid"]])
            if not _libre(segmentos(e["pts"]), [r for r in obstaculos if r != terminal]):
                return False
        return True


def buscar_colocacion(base, anterior, vista, tid, medir, medir_comentario):
    """Devuelve (ajuste, solape pendiente). Nunca gira la transición ni escribe posiciones o estilos en las vistas."""
    t = next(t for t in base["transitions"] if t["id"] == tid)
    visible = next(t for t in vista["transitions"] if t["id"] == tid)
    _, condicion, _, comentario = _huella(visible, medir, medir_comentario)
    comprobar = tuple(r for r in (condicion, comentario) if r is not None)
    if not comprobar:
        return None, False
    if _cabe_en_sitio(anterior, vista, tid, comprobar, medir, medir_comentario):
        return None, False
    busqueda = _Busqueda(base, anterior, t, medir, medir_comentario)
    centro = (t["x"] + SX, t["y"])
    sentido = orientacion(t)
    propios = [e for e in enlaces(base) if e.get("tid") == tid]
    vuelta = _Vuelta.desde(propios)
    ancho_ref = (
        comentario.right() - condicion.left()
        if condicion is not None and comentario is not None
        else max(r.w for r in comprobar)
    )
    limite = min(1600, max(20, ceil(4 * ancho_ref)))
    if vuelta and sentido == "arriba":
        candidatos = vuelta.verticales(centro, limite, sentido)
    else:
        candidatos = _laterales(base, t, centro, busqueda.posiciones, limite)
    return next(((c, False) for c in candidatos if busqueda.probar(c)), (None, True))


def _estilos_desplazados(base, tid, dx):
    estilos = {}
    for lid, st in (base.get("linkStyles") or {}).items():
        if not lid.startswith(f"{tid}|"):
            continue
        ruta = st.get("route") if isinstance(st, dict) else None
        if isinstance(ruta, dict) and "laneX" in ruta:
            nueva_ruta = dict(ruta)
            nuevo_x = float(ruta["laneX"]) + dx
            nueva_ruta["laneX"] = str(int(nuevo_x)) if nuevo_x == int(nuevo_x) else str(nuevo_x)
            estilos[lid] = {**st, "route": nueva_ruta}
    return estilos


def _laterales(base, t, centro, posiciones_previas, limite):
    x, y = centro
    sentido = orientacion(t)
    vecinos = [posiciones_previas[i][0] for i in (*t["preDib"], *t["postDib"]) if i in posiciones_previas]
    minimo = x - limite if not vecinos or x <= max(vecinos) else x
    maximo = x + limite if not vecinos or x >= min(vecinos) else x
    for nx in _cercanos(minimo, maximo, x):
        if nx != x:
            yield Colocacion((nx, y), sentido, estilos=_estilos_desplazados(base, t["id"], nx - x))
