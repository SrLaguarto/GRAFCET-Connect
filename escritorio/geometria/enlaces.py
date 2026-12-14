"""Ajuste de los recorridos compartidos con el núcleo y sus tramos."""
import copy
from typing import Any

from grafcet import routing
from grafcet.routing import orientacion

from .base import BARRA_GROSOR, DISTANCIA_TRANSICION_BARRA, H, PASO, REJILLA, REJILLA_Y, SEPARACION_CADENA
from .base import SIMUL, SX, Punto, posiciones
from .base import Rect, ajustar, distancia_segmento
from .indice_filas import IndiceFilas
from .rodeo import rodear

IMAN = 40


def simul_d(t: dict[str, Any], tx: float, ty: float, otros: list[tuple[float, float]], signo: int) -> float:
    """Distancia de la transición en (tx, ty) a su doble trazo de simultaneidad, por arriba (`signo` -1) o por abajo
    (1), de
    evolución hacia abajo: el hueco exterior se acorta un paso de rejilla al equidistanciar.
    El doble trazo compacto cabe incluso cuando las etapas están a la distancia de cadena ordinaria."""
    if orientacion(t) != "abajo":
        return SIMUL
    lejos = [signo * (p[1] - ty) for p in otros if signo * (p[1] - ty) > 0]
    distancia = min(lejos, default=0)
    if distancia >= PASO + DISTANCIA_TRANSICION_BARRA:
        return DISTANCIA_TRANSICION_BARRA
    if distancia >= SEPARACION_CADENA:
        return min(SIMUL, distancia - H - BARRA_GROSOR - REJILLA_Y)
    return SIMUL


def _otros_t(t: dict[str, Any], pos: dict[str, Punto], signo: int) -> list[Punto]:
    ids = t.get("preDib", t["pre"]) if signo < 0 else t.get("postDib", t["post"])
    return [pos[i] for i in ids if i in pos]


def tallos_cubiertos_por_barra(M):
    """El conector de una barra cercana sustituye al tallo libre de ese lado."""
    barras = M.get("bars", ())
    if not barras:
        return {}
    pos = {t["id"]: (t["x"] + SX, t["y"]) for t in M["transitions"] if orientacion(t) == "abajo"}
    cubiertos = {}
    for b in barras:
        bx, by, ancho, alto = routing.barra(b)
        for lado, signo, borde in (("arriba", 1, by), ("abajo", -1, by + alto)):
            for ident in b[lado]:
                if ident not in pos:
                    continue
                x, y = pos[ident]
                if bx <= x <= bx + ancho and 0 <= signo * (borde - y) < routing.TALLO_T:
                    cubiertos.setdefault(ident, set()).add(signo)
    return cubiertos


def cajas_simultaneidad(t, tx: float, ty: float, pre: list[Punto], post: list[Punto]):
    """Cajas de los dobles trazos propios de una transición, en su orientación visible."""
    nx, ny = routing.NORMAL[orientacion(t)]
    for signo, otros, hay in ((-1, pre, len(pre) > 1 or t.get("simulPre")), (1, post, t.get("simulPost"))):
        if not hay:
            continue
        vs = [(x - tx) * nx + (y - ty) * ny for x, y in otros] + [0.0]
        u = signo * simul_d(t, tx, ty, otros, signo)
        x0, y0 = routing.punto_t(t, tx, ty, u, min(vs) - 8)
        x1, y1 = routing.punto_t(t, tx, ty, u + signo * BARRA_GROSOR, max(vs) + 8)
        yield Rect(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0))


# Las listas de las que dependen los recorridos (`grafcet.routing.enlaces` solo lee estas).
_ENTRADAS = ("links", "steps", "macros", "transitions", "bars", "linkStyles", "draftActions")


def _vigentes(M: dict[str, Any]) -> bool:
    """`M["enlaces"]` solo vale mientras `M` siga teniendo **los mismos objetos** de lista con los que se calculó (`M["_enlaces_de"]`):
    quien filtra o sustituye `links`, etapas, transiciones, barras o estilos (una hoja, un plano, una selección) deja de tener recorridos
    vigentes aunque la copia conserve la clave. `deepcopy` conserva la relación porque copia las listas y su referencia a la vez."""
    de = M.get("_enlaces_de")
    return "enlaces" in M and de is not None and all(a is M.get(k) for a, k in zip(de, _ENTRADAS))


def enlaces(M: dict[str, Any]) -> list[dict[str, Any]]:
    """Recorridos de solo lectura, con los extremos ajustados a las simultaneidades de la vista.

    Los recorridos son parte del modelo de la vista: `Edicion.reconstruir` los deja en `M["enlaces"]` (y los sin ajustar en
    `M["links"]`, que ya calculó `Vista`). Si `M` ya no tiene las listas con las que se calcularon (se filtró una copia), se calculan
    desde cero con lo que hay, sin recordarlos. Un modelo que nunca los tuvo (el de la simulación, uno hecho a mano) usa los `links`
    que trae o los calcula. Si se toca `M` a mano sin cambiar sus listas, `recalcular` los rehace."""
    if "enlaces" in M:
        return M["enlaces"] if _vigentes(M) else _ajustar_enlaces(M, routing.enlaces(M))
    return _ajustar_enlaces(M, M["links"] if "links" in M else routing.enlaces(M))


def fijar(M: dict[str, Any]) -> list[dict[str, Any]]:
    """Ajusta los `links` que ya trae `M` y los deja como sus recorridos vigentes."""
    M["enlaces"] = _ajustar_enlaces(M, M["links"])
    M["_enlaces_de"] = tuple(M.get(k) for k in _ENTRADAS)
    return M["enlaces"]


def resolver(M: dict[str, Any]) -> list[dict[str, Any]]:
    """Calcula desde cero los recorridos de las listas que tiene `M` ahora y los deja vigentes en `enlaces`, sin tocar `links`."""
    M["enlaces"] = _ajustar_enlaces(M, routing.enlaces(M))
    M["_enlaces_de"] = tuple(M.get(k) for k in _ENTRADAS)
    return M["enlaces"]


def recalcular(M: dict[str, Any]) -> list[dict[str, Any]]:
    """Calcula los recorridos de `M` desde cero y los deja en él: sin ajustar en `links`, ajustados en `enlaces`."""
    M["links"] = routing.enlaces(M)
    return fijar(M)


def _ajustar_enlaces(M: dict[str, Any], base: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = list(base)
    pos = posiciones(M)
    ts = {t["id"]: t for t in M["transitions"]}
    for i, e in enumerate(base):
        t = ts.get(e.get("tid"))
        if t is None or not e.get("simul") or "orient" in e or e["rol"] not in ("pre", "post"):
            continue
        tx, ty = pos[t["id"]]
        signo = -1 if e["rol"] == "pre" else 1
        d = simul_d(t, tx, ty, _otros_t(t, pos, signo), signo)
        if d == SIMUL:
            continue
        viejo, nuevo = ty + signo * (SIMUL + BARRA_GROSOR), ty + signo * (d + BARRA_GROSOR)
        etapa = pos.get(e["sid"]) if d < SIMUL else None
        if etapa is not None and signo * (etapa[1] - ty) >= SEPARACION_CADENA:
            px, py = etapa
            borde = px, py - signo * H
            puntos = [borde, (px, nuevo)] if signo < 0 else [(px, nuevo), borde]
            flechas = M.get("linkStyles", {}).get(e["id"], {}).get("arrows", {})
            out[i] = _conector_compacto(e, puntos, flechas)
            continue
        puntos = [(x, nuevo if y == viejo else nuevo - 30 if y == viejo - 30 and signo < 0 else y)
                  for x, y in e["pts"]]
        out[i] = {**e, "pts": puntos}
    comentarios = M.get("_reservas_comentarios", {})
    if not comentarios:
        return out
    reservas = IndiceFilas[Rect]()
    ids = [s["id"] for s in M["steps"]]
    ids.extend(M.get("actionComments", {}))
    for ident in ids:
        if ident in comentarios:
            r = comentarios[ident].adjusted(-3, -3, 3, 3)
            reservas.agregar(r.top(), r.bottom(), r)
    return [_rodear_comentarios(e, reservas) for e in out]


def _conector_compacto(enlace, puntos, flechas):
    """Sustituye el rodeo del conector comprimido por una unión vertical."""
    visibles = [
        _reponer_flecha(f, puntos) for f in enlace["arrows"] if flechas.get(f["key"], {}).get("visible")
    ]
    return {**enlace, "pts": puntos, "arriba": False, "handles": [], "arrows": visibles}


def _desviar(pts: list[Punto], reservas: IndiceFilas[Rect]) -> list[Punto]:
    # Un desvío puede alcanzar otra reserva. Reconsulta respetando el orden de las etapas.
    ultima = -1
    while True:
        xs, ys = zip(*pts)
        izq, der = min(xs), max(xs)
        arriba, abajo = min(ys), max(ys)
        cercanas = sorted((i, r) for i, r in reservas.buscar(arriba, abajo) if i > ultima)
        for i, r in cercanas:
            if izq < r.right() and r.left() < der:
                nuevos = rodear(pts, r)
                if nuevos is not pts:
                    pts, ultima = nuevos, i
                    break
        else:
            return pts


def _rodear_comentarios(e: dict[str, Any], reservas: IndiceFilas[Rect]) -> dict[str, Any]:
    originales = e["pts"]
    pts = _desviar(originales, reservas)
    if pts is originales:
        return e
    tramos = list(zip(pts, pts[1:]))
    tiradores = []
    for h in e["handles"]:
        i, k = h["segment"], h.get("routeSegment", h["segment"])
        a, b = originales[i:i + 2]
        for j, (u, v) in enumerate(tramos):
            mismo_eje = a[0] == b[0] == u[0] == v[0] or a[1] == b[1] == u[1] == v[1]
            if mismo_eje and distancia_segmento(h["pos"], u, v) < 1e-6:
                tiradores.append({**h, "segment": j, "routeSegment": k})
                break
    return {**e, "pts": pts, "routePts": e.get("routePts", originales), "ptsAntesDeComentario": originales,
            "handles": tiradores, "arrows": [_reponer_flecha(f, pts) for f in e["arrows"]]}


def _reponer_flecha(f: dict[str, Any], pts: list[Punto]) -> dict[str, Any]:
    i, k = routing.project_on_link(pts, f["pos"])
    a, b = pts[i:i + 2]
    dx, dy = b[0] - a[0], b[1] - a[1]
    largo = abs(dx) + abs(dy)
    ux, uy = dx / largo, dy / largo
    x, y = a[0] + k * dx, a[1] + k * dy
    return {**f, "segment": i, "ratio": k, "pos": (x, y),
            "pts": [(x + 6 * ux, y + 6 * uy), (x - 5 * ux - 5 * uy, y - 5 * uy + 5 * ux),
                    (x - 5 * ux + 5 * uy, y - 5 * uy - 5 * ux)]}


def rango_tramo(pts: list[Any], i: int, vertical: bool) -> tuple[float, float]:
    """Lo que ocupa el tramo i de un recorrido a lo largo del otro eje (y si es vertical, x si es horizontal)."""
    e = 1 if vertical else 0
    return min(pts[i][e], pts[i + 1][e]), max(pts[i][e], pts[i + 1][e])


def tramo_en(recorridos, enlace: str, p: Punto):
    for r in recorridos:
        if r["id"] == enlace:
            pts = r["pts"]
            for h in r["handles"]:
                i = h["segment"]
                if distancia_segmento(p, pts[i], pts[i + 1]) <= 7:
                    return r.get("routePts", pts), h
            break
    return None


def _numero(v: float) -> str:
    return str(int(v)) if v == int(v) else str(v)


def transicion_base_rama(M: dict[str, Any], etapa: str, tid: str) -> float | None:
    """Altura de la transición situada en el tallo del que sale la rama lateral."""
    x, y = posiciones(M)[etapa]
    return min(
        (t["y"] for t in M["transitions"] if t["id"] != tid and orientacion(t) == "abajo"
         and not t.get("simulPre") and etapa in t.get("preDib", t["pre"])
         and t["x"] + SX == x and t["y"] > y + routing.H),
        default=None,
    )


def altura_rama(etapa: Punto, transicion: Punto, base: float | None = None) -> float | None:
    """Altura inicial de la rama entre la salida de la etapa y la transición de su tallo."""
    salida = etapa[1] + routing.H
    referencia = min(base, transicion[1]) if base is not None else transicion[1]
    if etapa[0] == transicion[0] or referencia - salida < 2 * routing.TALLO_CORTO:
        return None
    return (salida + referencia) / 2


def limitar_tramo_rama(pts: list[Punto], y: float, base: float | None = None) -> float:
    salida, entrada = pts[0][1], pts[-1][1]
    debajo = salida + routing.TALLO_E
    encima = entrada - routing.TALLO_T
    if debajo > encima:
        debajo = salida + routing.TALLO_CORTO
        encima = entrada - routing.TALLO_CORTO
    if base is not None:
        encima = min(encima, max(debajo, base - routing.TALLO_CORTO))
    return min(max(y, debajo), encima) if debajo <= encima else y


def _tramos_validos(pts, tramos):
    if isinstance(tramos, dict) and str(tramos.get("n")) == str(len(pts)):
        return tramos
    return {}


def ajustar_tramo(pts, marca, ruta, anterior, p, alinear):
    """Recalcula una vía manual a partir del punto arrastrado y de los tramos paralelos."""
    i = marca.get("routeSegment", marca["segment"])
    if marca.get("orient"):
        vertical = pts[i][0] == pts[i + 1][0]
        eje = 0 if vertical else 1
        tramos = dict(_tramos_validos(pts, anterior))
        d0 = float(tramos.get(str(i), 0))
        destino = alinear(ajustar(p[eje]), vertical, rango_tramo(pts, i, vertical))
        tramos.update({"n": str(len(pts)), str(i): _numero(d0 + destino - pts[i][eje])})
        return {**(ruta or {}), "tramos": tramos}
    if len(pts) == 6:
        vias = dict(ruta) if ruta is not None else {
            "laneX": str(pts[2][0] - SX), "exitY": str(pts[1][1]), "entryY": str(pts[3][1]),
        }
        k = marca.get("routeSegment", i)
        clave = {1: "exitY", 2: "laneX", 3: "entryY"}[k]
        vertical = clave == "laneX"
        v = alinear(ajustar(p[0 if vertical else 1]), vertical, rango_tramo(pts, k, vertical))
        if marca.get("rama") and clave == "exitY":
            base = marca.get("base_rama")
            minimo = pts[0][1] + routing.TALLO_E
            if base is not None and minimo <= base - routing.TALLO_CORTO:
                v = min(v, base - routing.TALLO_CORTO)
            if abs(max(v, minimo) - pts[-1][1]) < routing.TALLO_CORTO:
                v = pts[-1][1] + routing.TALLO_CORTO
        vias[clave] = _numero(v - SX if vertical else v)
        return vias
    if len(pts) == 4:
        v = alinear(ajustar(p[1]), False, rango_tramo(pts, i, False))
        if marca.get("rama"):
            v = limitar_tramo_rama(pts, v, marca.get("base_rama"))
        return {"middleY": _numero(v)}
    return None


def seguir_transicion(M, ident, pts, marca, anterior, ruta):
    """Devuelve el desplazamiento de la transición y la ruta para conservar el codo arrastrado."""
    if not marca.get("orient") or marca["axis"] != "x":
        return 0.0, ruta
    tid, _, rol = ident.split("|")
    origen = rol == "post"
    i = marca.get("routeSegment", marca["segment"])
    if i != (1 if origen else len(pts) - 3):
        return 0.0, ruta
    t = next(t for t in M["transitions"] if t["id"] == tid)
    sentido = routing.SENTIDO[orientacion(t)][0] * (1 if origen else -1)
    x, y = pts[0 if origen else -1]
    if not sentido or (x, y) != (t["x"] + SX, t["y"]) or (pts[i][0] - x) * sentido <= 0:
        return 0.0, ruta
    tramos = ruta["tramos"]
    d0 = float(_tramos_validos(pts, anterior).get(str(i), 0))
    codo = pts[i][0] + float(tramos[str(i)]) - d0
    if (codo - x) * sentido > 0:
        return 0.0, ruta

    # El ajuste manual se mide desde el recorrido automático de la transición ya movida.
    dx = codo - x - sentido * routing.TALLO_T
    ts = [{**t, "x": t["x"] + dx} if otra is t else otra for otra in M["transitions"]]
    estilos = {**M.get("linkStyles", {}), ident: {}}
    vista = {**M, "transitions": ts, "linkStyles": estilos}
    base = next(e["pts"] for e in routing.enlaces(vista) if e["id"] == ident)
    if len(base) != len(pts) or base[i][0] != base[i + 1][0]:
        return None
    return dx, {**ruta, "tramos": {**tramos, str(i): _numero(codo - base[i][0])}}


def pegar_a_paralelo(recorridos, valor: float, vertical: bool, propio: str, rango: tuple[float, float]) -> float:
    """Al colocar a mano un tramo (P-IMP-118): si la posición de la rejilla lo deja a media rejilla (10) o menos de
    un tramo
    paralelo de OTRO enlace que de verdad coincide con él a lo largo del otro eje (`rango` y el del otro se cortan,
    con 4 de
    margen), queda exactamente en la coordenada de ese tramo (solo hacia el solape, nunca para apartarse); si no, la
    posición de la rejilla. `vertical`: el tramo es vertical (su x); si no, su y."""
    eje = 0 if vertical else 1
    mejor = None
    for r in recorridos:
        if r["id"] == propio:
            continue
        for u, v in zip(r["pts"], r["pts"][1:]):
            lo, hi = min(u[1 - eje], v[1 - eje]), max(u[1 - eje], v[1 - eje])
            coincide = max(lo, rango[0]) <= min(hi, rango[1]) + 4
            if u != v and u[eje] == v[eje] and abs(u[eje] - valor) <= REJILLA / 2 and coincide:
                if mejor is None or abs(u[eje] - valor) < abs(mejor - valor):
                    mejor = u[eje]
    return valor if mejor is None else mejor


def iman_etapa(M, ident: str, x: float, moviendo: set[str] | frozenset[str] = frozenset()) -> float:
    """Al mover una etapa o una transición cerca de la vertical de un elemento enlazado con ella (a IMAN o menos), se
    alinea con él: el enlace queda recto, sin la S de un desplazamiento de un par de puntos de rejilla. Con varios
    elementos que se mueven juntos (`moviendo`), solo cuentan los enlazados que se quedan donde están."""
    pos = posiciones(M)
    enlazados = set()
    for t in M["transitions"]:
        pasos = set(t.get("preDib", t["pre"])) | set(t.get("postDib", t["post"]))
        if t["id"] == ident:
            enlazados |= pasos
        elif ident in pasos:
            enlazados.add(t["id"])
    xs = [pos[o][0] - SX for o in enlazados if o in pos and o not in moviendo]
    cerca = min(xs, key=lambda v: abs(v - x), default=None)
    return cerca if cerca is not None and 0 < abs(cerca - x) <= IMAN else x


def sumar_coordenada(valor: Any, d: float) -> Any:
    """Un valor de coordenada del estilo de un enlace (un texto) con `d` más; sin cambio si no es un número."""
    try:
        v = float(valor) + d
    except (TypeError, ValueError):
        return valor
    return str(int(v)) if v == int(v) else str(v)


def rutas_con_grupo(estilos, ids: set[str], dx: float, dy: float) -> dict[str, dict[str, Any]]:
    """El estilo nuevo de los enlaces con sus dos extremos en `ids` (lo que se mueve): su recorrido manual, en
    coordenadas
    absolutas (laneX, exitY, entryY, middleY), se desplaza con ellos. Los de un solo extremo movido se quedan como
    están,
    igual que al mover un elemento con `Editor.move`."""
    out: dict[str, dict[str, Any]] = {}
    for lid, estilo in estilos.items():
        extremos = lid.split("|")[:2]
        ruta = estilo.get("route") if isinstance(estilo, dict) else None
        if isinstance(ruta, dict) and len(extremos) == 2 and all(e in ids for e in extremos):
            nuevo = copy.deepcopy(estilo)
            for clave, d in (("laneX", dx), ("exitY", dy), ("entryY", dy), ("middleY", dy)):
                if clave in nuevo["route"]:
                    nuevo["route"][clave] = sumar_coordenada(nuevo["route"][clave], d)
            out[lid] = nuevo
    return out


def separar_ramas(transiciones, pos, origen: str, destino: str) -> tuple[str, float, float] | None:
    """Una etapa con dos transiciones (o dos transiciones hacia una etapa) es una alternativa: si la transición que se
    acaba de enlazar quedó justo encima de una hermana, se aparta a un lado para que se vea la rama."""
    ts = {t["id"]: t for t in transiciones}
    t = ts.get(destino) or ts.get(origen)
    if t is None or t["id"] not in pos:
        return
    etapa = origen if t["id"] == destino else destino
    hermanas = [o for o in ts.values() if o["id"] != t["id"] and o["id"] in pos
                and (etapa in o["preRefs"] if t["id"] == destino else etapa in o["postRefs"])]
    if any(abs(pos[o["id"]][0] - pos[t["id"]][0]) < 40 for o in hermanas):
        x = max(pos[o["id"]][0] for o in hermanas) - SX + 160
        return t["id"], x, pos[t["id"]][1]
    return None
