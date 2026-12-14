"""Posición de las etiquetas, las receptividades y los comentarios."""
from typing import Any

from grafcet.routing import orientacion

from .acciones import acciones_etapa, geometria_acciones, grupos_sueltos, rect_marca_accion
from .base import EVOLUCION_HORIZONTAL, H, SX, TB, MedirComentario, MedirTexto, Rect
from .base import barra, caja_barra, caja_etapa

MARGEN_COMENTARIO = 6.0
ALTO_SUPERIOR_TEXTO_T = 12


def _tiene_texto(segs: list[dict[str, Any]] | None) -> bool:
    return bool(segs) and any(str(s.get("t", "")).strip() for s in segs)


def rects_textos_t(t: dict[str, Any], x: float, y: float, medir: MedirTexto) -> tuple[Rect | None, Rect | None]:
    """Lo que ocupan la designación y la receptividad de una transición centrada en (x, y): a izquierda y derecha
    del trazo
    (evolución vertical) o, si el trazo es vertical, la designación debajo y la receptividad encima, centradas en
    él, para que
    no pisen los enlaces horizontales."""
    horizontal = orientacion(t) in EVOLUCION_HORIZONTAL
    etq = cond = None
    alto = y - ALTO_SUPERIOR_TEXTO_T
    etiqueta = str(t.get("label", t["id"]) or "").strip()
    if t.get("showLabel", True) and etiqueta:
        w = medir([{"t": f"({etiqueta})"}], 13)
        if w > 0:
            etq = Rect(x - w / 2, y + TB + 2, w, 21) if horizontal else Rect(x - TB - 6 - w, alto, w, 21)
    if _tiene_texto(t.get("cond")):
        w = medir(t["cond"], 14)
        if w > 0:
            cond = Rect(x - w / 2, y - TB - 26, w, 21) if horizontal else Rect(x + TB + 8, alto, w, 21)
    return etq, cond


def textos_crecidos(anterior, actual, ids, medir):
    previas = {t["id"]: t for t in anterior["transitions"] if t["id"] in ids}
    for t in actual["transitions"]:
        previa = previas.get(t["id"])
        if previa is None:
            continue
        antes = rects_textos_t(previa, 0, 0, medir)
        ahora = rects_textos_t(t, 0, 0, medir)
        if any(nueva and (vieja is None or nueva.w > vieja.w) for vieja, nueva in zip(antes, ahora)):
            yield t["id"]


def pos_comentario_t(t: dict[str, Any], tx: float, ty: float, w: float, derecha: float = 0.0) -> tuple[float, float]:
    """Sitúa el comentario junto a su receptividad y a la derecha de sus cápsulas, si las hay.

    La receptividad mide `w` y, con evolución horizontal, va centrada sobre el trazo.
    `derecha` es el extremo derecho de las cápsulas (0 si no hay).
    """
    tope = derecha + 8 if derecha else float("-inf")
    if orientacion(t) in EVOLUCION_HORIZONTAL:
        return max(tx - w / 2 + w + (14 if w else 0), tope), ty - TB - 9 - 5
    return max(tx + TB + 8 + w + (14 if w else 0), tope), ty


def pos_comentario_e(x: float, y: float, derecho: float) -> tuple[float, float]:
    """Lo mismo para una etapa en (x, y): a la derecha de su última acción (`derecho`, o el borde de la etapa)."""
    return max(derecho, x + H) + 10, y


def _obstaculos_etiquetas_comentarios(M: dict[str, Any], medir: MedirTexto) -> list[tuple[str, Rect]]:
    """Etiquetas de transición, cajas y marcas de acción/etapa/barra que un comentario no debe tapar."""
    obstaculos: list[tuple[str, Rect]] = []
    for t in M.get("transitions", []):
        tid = t["id"]
        tx = t["x"] + SX
        ty = t["y"]
        obstaculos.append((tid, caja_barra(orientacion(t), tx, ty)))
        for rect in rects_textos_t(t, tx, ty, medir):
            if rect is not None:
                obstaculos.append((tid, rect))
    for s in M.get("steps", []):
        sid = s["id"]
        x = s["x"] + SX
        y = s["y"]
        obstaculos.append((sid, caja_etapa(x, y)))
        acciones = acciones_etapa(M, s)
        if not acciones:
            continue
        cajas = geometria_acciones(x, y, acciones, s.get("actionLayout", "fila"), medir=medir)[0]
        for a, ax, cy, w in cajas:
            obstaculos.append((sid, Rect(ax, cy - H, w, 2 * H)))
            marca = rect_marca_accion(ax, cy, a, medir)
            if marca is not None:
                obstaculos.append((sid, marca))
    for m in M.get("macros", []):
        obstaculos.append((m["id"], caja_etapa(m["x"] + SX, m["y"])))
    for g, miembros in grupos_sueltos(M).items():
        disp = (M.get("actionLayouts") or {}).get(g, "fila")
        cajas = geometria_acciones(miembros[0]["x"] + SX, miembros[0]["y"], miembros, disp, True, medir=medir)[0]
        for a, ax, cy, w in cajas:
            obstaculos.append((g, Rect(ax, cy - H, w, 2 * H)))
            marca = rect_marca_accion(ax, cy, a, medir)
            if marca is not None:
                obstaculos.append((g, marca))
    for b in M.get("bars", []):
        bx, by, bw, bh = barra(b)
        obstaculos.append((b["id"], Rect(bx, by, bw, max(float(bh), 4.0))))
    for n in M.get("annotations", []):
        obstaculos.append((n["id"], Rect(n["x"] + SX, n["y"], n["width"], n["height"])))
    return obstaculos


def junto_a_capsula(rect: Rect, derecha: float) -> Rect:
    return rect._replace(x=max(rect.x, derecha + 8)) if derecha else rect


def hay_comentarios_anclados(M: dict[str, Any]) -> bool:
    return bool(M.get("actionComments")) or any(s.get("comment") for s in M["steps"])


def duenos_comentarios(M: dict[str, Any]) -> dict[str, str]:
    return {aid: sid for aid, (sid, _) in M.get("actionComments", {}).items()}


def _despejar_comentario(rect: Rect, obstaculos: list[Rect]) -> Rect:
    """Desplaza el comentario a la derecha de las cajas que cruzan su altura."""
    m = MARGEN_COMENTARIO
    for caja in sorted(obstaculos, key=Rect.left):
        if rect.intersects(caja.adjusted(-m, -m, m, m)):
            rect = rect._replace(x=caja.right() + m)
    return rect


def _comentarios_acciones(cajas, notas, medir, medir_comentario) -> list[tuple[str, Rect]]:
    obstaculos = [Rect(ax, cy - H, w, 2 * H) for _, ax, cy, w in cajas]
    obstaculos.extend(
        marca for a, ax, cy, _ in cajas if (marca := rect_marca_accion(ax, cy, a, medir)) is not None
    )
    comentarios = []
    for a, ax, cy, w in cajas:
        if a["id"] in notas:
            cw, ch = medir_comentario(notas[a["id"]][1])
            r = _despejar_comentario(Rect(ax + w + 10, cy - ch / 2, cw, ch), obstaculos)
            comentarios.append((a["id"], r))
            obstaculos.append(r)
    return comentarios


def _candidatos_comentarios(
    M: dict[str, Any],
    medir: MedirTexto,
    medir_comentario: MedirComentario,
    derechas: dict[str, float] | None = None,
) -> list[tuple[str, Rect]]:
    """Rectángulos iniciales de los comentarios, centrados a la altura de su elemento."""
    derechas = derechas or {}
    out: list[tuple[str, Rect]] = []
    for t in M.get("transitions", []):
        if t.get("comment"):
            w = medir(t["cond"], 14) if t.get("cond") else 0.0
            x, yc = pos_comentario_t(t, t["x"] + SX, t["y"], w, derechas.get(t["id"], 0.0))
            cw, ch = medir_comentario(t["comment"])
            out.append((t["id"], Rect(x, yc - ch / 2, cw, ch)))
    notas = M.get("actionComments", {})
    etapas_con_nota = {sid for sid, _ in notas.values()}
    for s in M.get("steps", []):
        sid = s["id"]
        if not s.get("comment") and sid not in etapas_con_nota:
            continue
        x, y = s["x"] + SX, s["y"]
        cajas = geometria_acciones(x, y, acciones_etapa(M, s), s.get("actionLayout", "fila"), medir=medir)[0]
        comentarios = _comentarios_acciones(cajas, notas, medir, medir_comentario) if sid in etapas_con_nota else []
        if s.get("comment"):
            xc, yc = pos_comentario_e(x, y, max([ax + w for _, ax, _, w in cajas] + [x + H]))
            cw, ch = medir_comentario(s["comment"])
            rect = _despejar_comentario(Rect(xc, yc - ch / 2, cw, ch), [r for _, r in comentarios])
            out.append((sid, rect))
        out.extend(comentarios)
    grupos_con_nota = etapas_con_nota - {s["id"] for s in M.get("steps", [])}
    if grupos_con_nota:
        for g, miembros in grupos_sueltos(M).items():
            if g in grupos_con_nota:
                disp = (M.get("actionLayouts") or {}).get(g, "fila")
                x, y = miembros[0]["x"] + SX, miembros[0]["y"]
                cajas = geometria_acciones(x, y, miembros, disp, True, medir=medir)[0]
                out.extend(_comentarios_acciones(cajas, notas, medir, medir_comentario))
    return out


class ColocacionComentarios:
    """Candidatos de comentarios de un dibujo ya distribuido horizontalmente (P16: nunca cambia su altura)."""

    def __init__(self, M: dict[str, Any], medir: MedirTexto, medir_comentario: MedirComentario) -> None:
        self._candidatos = _candidatos_comentarios(M, medir, medir_comentario)
        transiciones = {t["id"] for t in M["transitions"] if t.get("comment")}
        self._anclados = {i: r for i, r in self._candidatos if i not in transiciones}
        self._transiciones = {i: r for i, r in self._candidatos if i in transiciones}

    def firma(self, derechas: dict[str, float], capsulas: list[Rect]) -> tuple:
        if not self._transiciones:
            return (), ()
        movidas = tuple((i, junto_a_capsula(r, derechas.get(i, 0))) for i, r in self._transiciones.items())
        return movidas, ()

    def rects(self, firma: tuple, margen: float) -> list[tuple[str, Rect]]:
        transiciones, _ = firma
        if not transiciones:
            return self._candidatos
        colocados = self._anclados.copy()
        for i, r in transiciones:
            colocados[i] = r
        return [(i, colocados[i]) for i, _ in self._candidatos]

    def posiciones(self, firma: tuple, margen: float) -> dict[str, tuple[float, float]]:
        return {ident: (r.left(), r.top() + r.h / 2) for ident, r in self.rects(firma, margen)}


def posiciones_comentarios(
    M: dict[str, Any],
    medir: MedirTexto,
    medir_comentario: MedirComentario,
    derechas: dict[str, float] | None = None,
    margen: float = MARGEN_COMENTARIO,
    *,
    capsulas: list[Rect] | None = None,
) -> dict[str, tuple[float, float]]:
    """Posición (x, yc) de cada comentario, indexada por ID del elemento."""
    colocacion = ColocacionComentarios(M, medir, medir_comentario)
    return colocacion.posiciones(colocacion.firma(derechas or {}, capsulas or []), margen)


def rects_comentarios(
    M: dict[str, Any],
    medir: MedirTexto,
    medir_comentario: MedirComentario,
) -> list[tuple[str, Rect]]:
    """Cajas de los comentarios con el ID del elemento que las desplaza, como obstáculos al colocar (AB2)."""
    colocacion = ColocacionComentarios(M, medir, medir_comentario)
    rects = colocacion.rects(colocacion.firma({}, []), MARGEN_COMENTARIO)
    duenos = duenos_comentarios(M)
    return [(duenos.get(i, i), r) for i, r in rects] if duenos else rects


def textos_transiciones(M, medir) -> list[tuple[Rect, str]]:
    """Lo que ocupan los textos de las transiciones (su etiqueta a la izquierda y su receptividad a la derecha), con la
    transición a la que pertenecen."""
    out = []
    for t in M["transitions"]:
        tx, ty = t["x"] + SX, t["y"]
        out += [(r, t["id"]) for r in rects_textos_t(t, tx, ty, medir) if r is not None]
    return out
