"""Extensión de los parciales, separación de recuadros sin solapes y trazos de dependencia."""
from collections import OrderedDict, defaultdict
from typing import Any

from grafcet.routing import NORMAL, TALLO_T, orientacion, punto_t

from .acciones import acciones_etapa, extra, geometria_acciones
from .base import BARRA_GROSOR, H, MARGEN_MARCO_X, MARGEN_MARCO_Y, SIMUL, SX, TB, VACIO_H, VACIO_W
from .base import MedirComentario, MedirTexto, Punto, Rect, barra, posiciones
from .choques import MARGEN_SOLAPE
from .enlaces import _vigentes, enlaces, simul_d
from .textos import MARGEN_COMENTARIO, hay_comentarios_anclados, rects_comentarios, rects_textos_t


def _anotar_enlaces_parciales(
    M: dict[str, Any],
    de: dict[str, str | None],
    ids_parciales: set[str] | None,
    out: dict[str, list[float]],
    lista_enlaces: list[dict[str, Any]] | None = None,
) -> None:
    for e in (enlaces(M) if lista_enlaces is None else lista_enlaces):
        pid = de.get(e["sid"] if e["rol"] == "barra" else e["tid"])
        if not pid or (ids_parciales is not None and pid not in ids_parciales):
            continue
        b = out.get(pid)
        for puntos in (e["pts"], e.get("ptsAntesDeComentario", ())):
            for px, py in puntos:
                if b is None:
                    b = out[pid] = [px, py, px, py]
                else:
                    if px < b[0]:
                        b[0] = px
                    if py < b[1]:
                        b[1] = py
                    if px > b[2]:
                        b[2] = px
                    if py > b[3]:
                        b[3] = py


def _contenido_parciales(
    M: dict[str, Any],
    pos: dict[str, Punto],
    medir: MedirTexto,
    medir_comentario: MedirComentario | None = None,
    comentarios: list[tuple[str, Rect]] | None = None,
    ids_parciales: set[str] | None = None,
    lista_enlaces: list[dict[str, Any]] | None = None,
) -> dict[str, list[float]]:
    """Por parcial, el rectángulo [x0, y0, x1, y1] (en el dibujo, sin márgenes de marco) de todo lo que se dibuja
    de él (etapas, macroetapas, transiciones, acciones, enlaces, barras y comentarios). Igual que `contenidoParciales`
    de tools/dibujo.js."""
    out: dict[str, list[float]] = {}
    de: dict[str, str | None] = {}

    def anotar(pid: str | None, x0: float, y0: float, x1: float, y1: float) -> None:
        if not pid or (ids_parciales is not None and pid not in ids_parciales):
            return
        b = out.get(pid)
        if b is None:
            out[pid] = [x0, y0, x1, y1]
            return
        if x0 < b[0]:
            b[0] = x0
        if y0 < b[1]:
            b[1] = y0
        if x1 > b[2]:
            b[2] = x1
        if y1 > b[3]:
            b[3] = y1

    borr_con_etapa = {d["etapa"] for d in M.get("draftActions", []) if d.get("etapa")}
    orden_acc = M.get("actionOrder") or {}
    for s in M["steps"]:
        sid, pid = s["id"], s.get("partial")
        de[sid] = pid
        if not pid or (ids_parciales is not None and pid not in ids_parciales):
            continue
        x, y = pos[sid]
        anotar(pid, x - H, y - H, x + H, y + H)
        sin_extras = sid not in borr_con_etapa and sid not in orden_acc
        acciones = s["actions"] if sin_extras else acciones_etapa(M, s)
        if acciones:
            cajas, union = geometria_acciones(x, y, acciones, s.get("actionLayout", "fila"), medir=medir)
            for a, ax, cy, w in cajas:
                arriba, abajo = extra(a)
                anotar(pid, ax, cy - H - arriba, ax + w, cy + H + abajo)
            for tramo in union:
                for px, py in tramo:
                    anotar(pid, px, py, px, py)
    for m in M.get("macros", []):
        mid, pid = m["id"], m.get("partial")
        de[mid] = pid
        if pid and (ids_parciales is None or pid in ids_parciales):
            x, y = pos[mid]
            anotar(pid, x - H, y - H, x + H, y + H)
    for t in M["transitions"]:
        tid, pid = t["id"], t.get("partial")
        de[tid] = pid
        if pid and (ids_parciales is None or pid in ids_parciales):
            _anotar_transicion(t, t["x"] + SX, t["y"], pid, pos, medir, anotar)
    _anotar_enlaces_parciales(M, de, ids_parciales, out, lista_enlaces)
    for b in M.get("bars", []):
        bx, by, w, h = barra(b)
        for ident in (*b["arriba"], *b["abajo"]):
            anotar(de.get(ident), bx, by, bx + w, by + h)
    if comentarios is None and medir_comentario is not None:
        comentarios = _comentarios_vigentes(M, medir, medir_comentario)
        if comentarios is None and (
            hay_comentarios_anclados(M) or any(t.get("comment") for t in M["transitions"])
        ):
            comentarios = rects_comentarios(M, medir, medir_comentario)
    if comentarios:
        m = MARGEN_COMENTARIO
        for ident, r in comentarios:
            anotar(de.get(ident), r.left() - m, r.top() - m, r.right() + m, r.bottom() + m)
    return out


def _firma_segs_marco(segs: list[dict[str, Any]] | None) -> Any:
    if not segs:
        return ()
    if len(segs) == 1:
        s0 = segs[0]
        return (s0["t"], True) if s0.get("s") else s0["t"]
    return tuple((s["t"], True) if s.get("s") else s["t"] for s in segs)


def _firma_accion_marco(a: dict[str, Any]) -> tuple[Any, ...]:
    return (
        a.get("id"),
        a["kind"],
        a.get("trigger"),
        bool(a.get("tmr")),
        _firma_segs_marco(a.get("text")),
        _firma_segs_marco(a.get("cond")),
        _firma_segs_marco(a.get("event")),
    )


def firma_comentarios_modelo(
    M: dict[str, Any],
    medir: MedirTexto,
    medir_comentario: MedirComentario,
) -> tuple[Any, ...]:
    borradores = M.get("draftActions") or ()
    orden_acc = M.get("actionOrder") or {}
    trans = tuple(
        (t["id"], t["x"], t["y"], orientacion(t), t["comment"], _firma_segs_marco(t.get("cond")))
        for t in M.get("transitions", ())
        if t.get("comment")
    )
    notas_acciones = M.get("actionComments", {})
    etapas_con_nota = {sid for sid, _ in notas_acciones.values()}
    pasos = []
    for s in M.get("steps", ()):
        if not s.get("comment") and s["id"] not in etapas_con_nota:
            continue
        sid = s["id"]
        extras = tuple(_firma_accion_marco(d) for d in borradores if d.get("etapa") == sid)
        pasos.append((
            sid,
            s["x"],
            s["y"],
            s.get("comment"),
            s.get("actionLayout", "fila"),
            tuple(_firma_accion_marco(a) for a in s.get("actions", ())),
            extras,
            tuple(orden_acc.get(sid, ())),
        ))
    return (medir, medir_comentario, trans, tuple(pasos), tuple(notas_acciones.items()))


def _comentarios_vigentes(
    M: dict[str, Any], medir: MedirTexto, medir_comentario: MedirComentario
) -> list[tuple[str, Rect]] | None:
    clave = M.get("_rects_comentarios_de")
    if clave is None:
        return None
    if clave == firma_comentarios_modelo(M, medir, medir_comentario):
        return M.get("_rects_comentarios")
    return None


def _anotar_transicion(t, tx, ty, pid, pos, medir, anotar):
    pre = [pos[p] for p in t.get("preDib", t["pre"]) if p in pos]
    post = [pos[p] for p in t.get("postDib", t["post"]) if p in pos]
    if orientacion(t) != "abajo":  # transición girada: su trazo, sus tramos rectos y sus textos
        n = NORMAL[orientacion(t)]
        for u, v in ((0, -TB), (0, TB), (-TALLO_T if not pre else 0, 0), (TALLO_T if not post else 0, 0)):
            anotar(pid, *punto_t(t, tx, ty, u, v), *punto_t(t, tx, ty, u, v))
        for r in rects_textos_t(t, tx, ty, medir):
            if r is not None:
                anotar(pid, r.left(), r.top(), r.right(), r.bottom())
        for signo, otros, hay in ((-1, pre, len(pre) > 1 or t.get("simulPre")), (1, post, t.get("simulPost"))):
            if hay:
                vs = [(p[0] - tx) * n[0] + (p[1] - ty) * n[1] for p in otros] + [0.0]
                for u in (signo * SIMUL, signo * (SIMUL + BARRA_GROSOR)):
                    for v in (min(vs) - 8, max(vs) + 8):
                        anotar(pid, *punto_t(t, tx, ty, u, v), *punto_t(t, tx, ty, u, v))
        return
    anotar(pid, tx - TB, ty - (TALLO_T if not pre else 0), tx + TB, ty + (TALLO_T if not post else 0))
    if t.get("showLabel", True):
        w = medir([{"t": f"({t.get('label', t['id'])})"}], 13)
        anotar(pid, tx - TB - 6 - w, ty - 12, tx - TB - 6, ty + 9)
    if t.get("cond"):
        anotar(pid, tx + TB + 8, ty - 12, tx + TB + 8 + medir(t["cond"], 14), ty + 9)
    if len(pre) > 1 or t.get("simulPre"):  # el doble trazo de una divergencia o convergencia simultánea
        xs = [p[0] for p in pre] + [tx]
        d = simul_d(t, tx, ty, pre, -1)
        anotar(pid, min(xs) - 8, ty - d - BARRA_GROSOR, max(xs) + 8, ty - d)
    if t.get("simulPost"):
        xs = [p[0] for p in post] + [tx]
        d = simul_d(t, tx, ty, post, 1)
        anotar(pid, min(xs) - 8, ty + d, max(xs) + 8, ty + d + BARRA_GROSOR)


_CACHE_CAJAS_PARCIALES: OrderedDict[tuple[Any, ...], dict[str, dict[str, float]]] = OrderedDict()
_MAX_CACHE_CAJAS_PARCIALES = 16


def parciales_con_caja(M: dict[str, Any]) -> set[str]:
    """IDs de los parciales de `M` que tienen caja en `cajas_parciales(M)` (sin medir geometría)."""
    parts = M.get("partials") or ()
    if not parts:
        return set()
    por_id = {p["id"]: p for p in parts}
    con_caja = {p["id"] for p in parts if p.get("vacio")}
    for clave in ("steps", "macros", "transitions"):
        for x in M.get(clave, ()):
            pid = x.get("partial")
            if pid in por_id:
                con_caja.add(pid)
    for pid in list(con_caja):
        actual = por_id.get(pid)
        while actual is not None and actual.get("kind") == "partial":
            dueno = actual.get("owner")
            if not dueno or dueno in con_caja or dueno not in por_id:
                break
            con_caja.add(dueno)
            actual = por_id.get(dueno)
    return con_caja


def _firma_cajas_parciales(
    M: dict[str, Any],
    parts: list[dict[str, Any]],
    ids_parciales: set[str],
    medir: MedirTexto,
    medir_comentario: MedirComentario | None,
    lista_enlaces: list[dict[str, Any]],
) -> tuple[Any, ...]:
    de: dict[str, str | None] = {}
    etapas_en_p: set[str] = set()
    pasos = []
    for s in M["steps"]:
        sid, pid = s["id"], s.get("partial")
        de[sid] = pid
        if pid in ids_parciales:
            etapas_en_p.add(sid)
            accs = s.get("actions", ())
            pasos.append((
                sid, s["x"], s["y"], pid, s.get("actionLayout", "fila"),
                tuple(_firma_accion_marco(a) for a in accs) if accs else (),
                s.get("comment") if medir_comentario is not None else None,
            ))
        else:
            pasos.append((sid, s["x"], s["y"], pid))
    macros = []
    for m in M.get("macros", ()):
        mid, pid = m["id"], m.get("partial")
        de[mid] = pid
        macros.append((mid, m["x"], m["y"], pid))
    trans = []
    for t in M["transitions"]:
        tid, pid = t["id"], t.get("partial")
        de[tid] = pid
        if pid in ids_parciales:
            trans.append((
                tid, t["x"], t["y"], pid, orientacion(t), t.get("showLabel", True),
                t.get("label", tid), _firma_segs_marco(t.get("cond")),
                tuple(t.get("preDib", t["pre"])), tuple(t.get("postDib", t["post"])),
                bool(t.get("simulPre")), bool(t.get("simulPost")),
                t.get("comment") if medir_comentario is not None else None,
            ))
        else:
            trans.append((tid, t["x"], t["y"], pid))
    barras = tuple(
        (b["x"], b["y"], b["ancho"], b["kind"], tuple(b["arriba"]), tuple(b["abajo"]))
        for b in M.get("bars", ())
    )
    parciales = tuple(
        (
            p["id"], p.get("kind"), p.get("owner"), bool(p.get("vacio")),
            p.get("x") if p.get("vacio") else None, p.get("y") if p.get("vacio") else None,
        )
        for p in parts
    )
    borradores = tuple(
        (d["etapa"], _firma_accion_marco(d))
        for d in M.get("draftActions", ())
        if d.get("etapa") in etapas_en_p
    )
    orden_acc = M.get("actionOrder") or {}
    ordenes = tuple((sid, tuple(orden_acc[sid])) for sid in sorted(orden_acc) if sid in etapas_en_p)
    enls = tuple(
        (
            e["rol"], e["sid"], e["tid"], tuple(e["pts"]),
            tuple(p_ant) if (p_ant := e.get("ptsAntesDeComentario")) else None,
        )
        for e in lista_enlaces
        if de.get(e["sid"] if e["rol"] == "barra" else e["tid"]) in ids_parciales
    )
    return (
        medir, medir_comentario, parciales, tuple(pasos), tuple(macros),
        tuple(trans), barras, borradores, ordenes, enls,
        tuple(M.get("actionComments", {}).items()) if medir_comentario is not None else (),
    )


def cajas_parciales(
    M: dict[str, Any],
    pos: dict[str, tuple[float, float]] | None = None,
    *,
    medir: MedirTexto,
    medir_comentario: MedirComentario | None = None,
    comentarios: list[tuple[str, Rect]] | None = None,
) -> dict[str, dict[str, float]]:
    """El rectángulo (x0, y0, x1, y1, en el dibujo) de cada parcial con contenido: el que rodea todo lo que se
    dibuja de él (`_contenido_parciales`: etapas, transiciones con sus textos, acciones y órdenes unidas, barras,
    recorridos de enlaces y comentarios de etapas y transiciones con MARGEN_COMENTARIO) con el margen de la norma
    (MARGEN_MARCO_X, MARGEN_MARCO_Y) y, como mínimo, el de siempre alrededor de sus etapas y transiciones (por la
    derecha, más ancho, para sus acciones), más el de sus parciales hijos. Es el marco que pinta `_marcos` (un
    recinto o un parcial) y, en una expansión, la zona que ocupa aunque no se dibuje (el editor la usa para saber
    en qué parcial cae lo que se suelta). Solo el editor anota un parcial con `vacio` (un recinto recién creado,
    sin etapas), con su esquina superior izquierda en `x`, `y` (coordenadas del modelo): se dibuja como marco
    vacío de VACIO_W × VACIO_H. Un parcial sin contenido ni `vacio` no tiene caja."""
    parts = M.get("partials") or []
    if not parts:
        return {}
    ids_parciales = {c["id"] for c in parts}
    lista_enlaces = enlaces(M)
    com_cacheable = comentarios is None or (
        medir_comentario is not None and comentarios is _comentarios_vigentes(M, medir, medir_comentario)
    )
    usar_cache = pos is None and com_cacheable and _MAX_CACHE_CAJAS_PARCIALES > 0
    firma: tuple[Any, ...] | None = None
    if usar_cache:
        firma = _firma_cajas_parciales(M, parts, ids_parciales, medir, medir_comentario, lista_enlaces)
        memo = _CACHE_CAJAS_PARCIALES.get(firma)
        if memo is not None:
            _CACHE_CAJAS_PARCIALES.move_to_end(firma)
            return {k: dict(v) for k, v in memo.items()}
    pos = pos if pos is not None else posiciones(M)
    box: dict[str, dict[str, float] | None] = {}
    dibujado = _contenido_parciales(M, pos, medir, medir_comentario, comentarios, ids_parciales, lista_enlaces)
    propios: dict[str, list[tuple[float, float]]] = defaultdict(list)
    for s in M["steps"]:
        pid = s.get("partial")
        if pid in ids_parciales:
            propios[pid].append(pos[s["id"]])
    for m in M.get("macros", []):
        pid = m.get("partial")
        if pid in ids_parciales:
            propios[pid].append(pos[m["id"]])
    for t in M["transitions"]:
        pid = t.get("partial")
        if pid in ids_parciales:
            propios[pid].append((t["x"] + SX, t["y"]))

    def frame(pid: str) -> dict[str, float] | None:
        if pid in box:
            return box[pid]
        pts = propios.get(pid)
        b = ({"x0": min(p[0] for p in pts) - H - 26, "x1": max(p[0] for p in pts) + H + 70,
              "y0": min(p[1] for p in pts) - H - 22, "y1": max(p[1] for p in pts) + H + 22} if pts else None)
        if pid in dibujado:  # todo lo que se dibuja de él queda dentro, con margen
            x0, y0, x1, y1 = dibujado[pid]
            e = {"x0": x0 - MARGEN_MARCO_X, "x1": x1 + MARGEN_MARCO_X,
                 "y0": y0 - MARGEN_MARCO_Y, "y1": y1 + MARGEN_MARCO_Y}
            b = e if b is None else {"x0": min(b["x0"], e["x0"]), "x1": max(b["x1"], e["x1"]),
                                     "y0": min(b["y0"], e["y0"]), "y1": max(b["y1"], e["y1"])}
        if b is None:
            vacio = next((c for c in parts if c["id"] == pid and c.get("vacio")), None)
            if vacio is not None:
                b = {"x0": vacio["x"] + SX, "x1": vacio["x"] + SX + VACIO_W,
                     "y0": vacio["y"], "y1": vacio["y"] + VACIO_H}
        for c in parts:
            if c.get("owner") == pid and c["kind"] == "partial":
                cb = frame(c["id"])
                if not cb:
                    continue
                e = {"x0": cb["x0"] - 12, "x1": cb["x1"] + 12, "y0": cb["y0"] - 12, "y1": cb["y1"] + 16}
                b = e if b is None else {"x0": min(b["x0"], e["x0"]), "x1": max(b["x1"], e["x1"]),
                                         "y0": min(b["y0"], e["y0"]), "y1": max(b["y1"], e["y1"])}
        box[pid] = b
        return b

    res = {c["id"]: b for c in parts if (b := frame(c["id"]))}
    if usar_cache and firma is not None:
        _CACHE_CAJAS_PARCIALES[firma] = {k: dict(v) for k, v in res.items()}
        if len(_CACHE_CAJAS_PARCIALES) > _MAX_CACHE_CAJAS_PARCIALES:
            _CACHE_CAJAS_PARCIALES.popitem(last=False)
    return res


def parciales_dibujo(M):
    """Pertenencia visual: las barras heredan el parcial de sus extremos, sin cambiar el modelo."""
    partes = {x["id"]: x.get("partial") or "g" for k in ("steps", "transitions", "macros") for x in M.get(k, [])}
    for b in M.get("bars", []):
        extremos = {partes[i] for i in b.get("arriba", []) + b.get("abajo", []) if i in partes}
        partes[b["id"]] = next(iter(extremos)) if len(extremos) == 1 else (None if extremos else "g")
    return partes


def padre_visual(parte: dict[str, Any], por_id: dict[str, dict[str, Any]]) -> str | None:
    """Parcial contenedor que dibuja a `parte` dentro de su marco (solo parciales `kind == 'partial'`)."""
    if parte.get("kind") == "partial":
        dueno = parte.get("owner")
        if dueno in por_id:
            return dueno
    return None


def ancestros_visuales(M: dict[str, Any], pid: str) -> set[str]:
    """Parciales cuyo marco rodea visualmente a `pid` (excluyendo al propio `pid`)."""
    por_id = {p["id"]: p for p in M.get("partials") or []}
    salida: set[str] = set()
    actual = por_id.get(pid)
    while actual is not None:
        padre = padre_visual(actual, por_id)
        if padre is None or padre in salida:
            break
        salida.add(padre)
        actual = por_id.get(padre)
    return salida


def _subarbol_visual(pid: str, hijos: dict[str | None, list[str]]) -> list[str]:
    nodos = [pid]
    for actual in nodos:
        nodos.extend(hijos.get(actual, ()))
    return nodos


def _correr_caja(b: dict[str, float], dx: float) -> dict[str, float]:
    return {"x0": b["x0"] + dx, "y0": b["y0"], "x1": b["x1"] + dx, "y1": b["y1"]}


def _separar_hermanos(
    hermanos: list[str],
    cajas: dict[str, dict[str, float]],
    margen: float,
) -> dict[str, float]:
    """Desplaza hacia la derecha los recuadros hermanos que se pisen o queden a menos de `margen`."""
    ordenados = sorted(hermanos, key=lambda i: (cajas[i]["x0"], cajas[i]["y0"], i))
    colocados: list[dict[str, float]] = []
    dxs: dict[str, float] = {}
    for pid in ordenados:
        b = cajas[pid]
        cercanos = [q for q in colocados if q["y0"] < b["y1"] + margen and b["y0"] < q["y1"] + margen]
        dx = 0.0
        while True:
            tope = dx
            x0 = b["x0"] + dx
            x1 = b["x1"] + dx
            for q in cercanos:
                if x0 < q["x1"] + margen and q["x0"] < x1 + margen:
                    tope = max(tope, q["x1"] + margen - b["x0"])
            if tope <= dx + 1e-9:
                break
            dx = tope
        if dx:
            dxs[pid] = dx
        colocados.append(_correr_caja(b, dx) if dx else b)
    return dxs


def desplazamientos_marcos(
    M: dict[str, Any],
    cajas: dict[str, dict[str, float]],
    *,
    margen: float = MARGEN_SOLAPE,
    ignorar: set[str] | frozenset[str] = frozenset(),
) -> dict[str, float]:
    """Desplazamiento horizontal mínimo por parcial para que ningún par no anidado quede a menos de `margen`."""
    partes = [p for p in M.get("partials") or [] if p["id"] in cajas and p["id"] not in ignorar]
    if len(partes) < 2:
        return {}
    por_id = {p["id"]: p for p in partes}
    hijos: dict[str | None, list[str]] = defaultdict(list)
    for p in partes:
        hijos[padre_visual(p, por_id)].append(p["id"])
    actuales = {pid: dict(cajas[pid]) for pid in por_id}
    totales: dict[str, float] = {}

    def resolver(padre: str | None) -> None:
        hermanos = hijos.get(padre, [])
        if not hermanos:
            return
        for h in hermanos:
            resolver(h)
        dxs = _separar_hermanos(hermanos, actuales, margen)
        for h, dx in dxs.items():
            for miembro in _subarbol_visual(h, hijos):
                totales[miembro] = totales.get(miembro, 0.0) + dx
                actuales[miembro] = _correr_caja(actuales[miembro], dx)
        if padre is not None and dxs:
            b = actuales[padre]
            for h in hermanos:
                cb = actuales[h]
                b["x0"] = min(b["x0"], cb["x0"] - 12)
                b["x1"] = max(b["x1"], cb["x1"] + 12)
                b["y0"] = min(b["y0"], cb["y0"] - 12)
                b["y1"] = max(b["y1"], cb["y1"] + 16)

    resolver(None)
    return {pid: dx for pid, dx in totales.items() if dx}


def _dependencias_recinto(b: dict[str, float], ox: float, oy: float, inicial: bool = False
                          ) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Los dos trazos de dependencia de una encapsulante centrada en (ox, oy) a su recinto de marco `b`, como en la
    figura de la
    norma: cada uno llega a una de las dos esquinas del lado del marco que mira hacia la encapsulante (el lado cuya
    normal
    apunta a su centro, según el eje de mayor diferencia entre los centros; en empate, el vertical): con el recinto
    debajo, a sus
    dos esquinas de arriba; a la derecha, a las dos de la izquierda; y así. Salen de la esquina de la encapsulante
    más cercana a
    cada esquina de destino: en las esquinas cortadas de la etapa, el punto medio de su diagonal (en una inicial, la
    esquina
    del cuadrado exterior). Se eligen al dibujar, según la posición de ahora: si el marco cambia de lado, cambian.
    Igual en
    tools/dibujo.js."""
    dx, dy = ox - (b["x0"] + b["x1"]) / 2, oy - (b["y0"] + b["y1"]) / 2
    if abs(dy) >= abs(dx):
        y = b["y0"] if dy <= 0 else b["y1"]
        destinos = [(b["x0"], y), (b["x1"], y)]
    else:
        x = b["x0"] if dx < 0 else b["x1"]
        destinos = [(x, b["y0"]), (x, b["y1"])]
    c = H if inicial else H - round(0.22 * 2 * H) / 2
    esquinas = [(ox + sx * c, oy + sy * c) for sy in (-1, 1) for sx in (-1, 1)]
    return [(min(esquinas, key=lambda e: (e[0] - d[0]) ** 2 + (e[1] - d[1]) ** 2), d) for d in destinos]


def _dependencia_cajas(a: tuple[float, float], b: tuple[float, float], superior: bool = True,
                        lado: float | None = None) -> tuple[tuple[float, float], tuple[float, float]]:
    dx, dy = b[0] - a[0], b[1] - a[1]
    lado = dx if lado is None else lado
    if lado == 0:
        k = min(.5, H / max(abs(dx), abs(dy))) if dx or dy else 0
        return (a[0] + dx * k, a[1] + dy * k), (b[0] - dx * k, b[1] - dy * k)
    hx, hy = (H if lado > 0 else -H), (-H if superior else H)
    return (a[0] + hx, a[1] + hy), (b[0] - hx, b[1] + hy)
