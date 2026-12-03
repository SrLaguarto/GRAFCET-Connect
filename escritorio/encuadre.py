"""Política común de encuadre, zona útil descontando flotantes y barras de desplazamiento."""
from __future__ import annotations

from dataclasses import dataclass
from weakref import WeakKeyDictionary

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt
from PySide6.QtWidgets import QAbstractScrollArea, QGraphicsView, QScrollArea, QWidget
from shiboken6 import isValid

from . import estilo

MARGEN_ENCUADRE = 24
MARGEN_VISIBLE = 16
MARGEN_FLOTANTE = estilo.E2
MARGEN_BARRAS = 48.0
ZOOM_AJUSTE_MAX = 1.0
ZOOM_MIN_ENCUADRE = 0.2

_BORDES_VALIDOS = ("auto", "arriba", "abajo", "izquierda", "derecha")
_FLOTANTES: WeakKeyDictionary[QWidget, list["FlotanteRegistrado"]] = WeakKeyDictionary()


@dataclass
class FlotanteRegistrado:
    """Flotante registrado sobre una vista y el borde desde el que descuenta espacio."""

    widget: QWidget
    borde: str = "auto"
    separacion: int = 0


def _viewport(vista: QWidget) -> QWidget:
    if isinstance(vista, QAbstractScrollArea):
        return vista.viewport()
    return vista


def _es_visible_en_vista(flotante: QWidget, vista: QWidget) -> bool:
    if not isValid(flotante) or not isValid(vista):
        return False
    if vista.isVisible():
        return flotante.isVisibleTo(vista)
    actual: QWidget | None = flotante
    while actual is not None:
        if actual is vista:
            return True
        if actual.isHidden():
            return False
        actual = actual.parentWidget()
    return True


def _rect_en_viewport(viewport: QWidget, flotante: QWidget) -> QRect:
    if flotante.parentWidget() is viewport:
        return flotante.geometry()
    origen = flotante.mapTo(viewport, QPoint(0, 0))
    return QRect(origen, flotante.size())


def registrar_flotante(
    vista: QWidget,
    flotante: QWidget,
    borde: str = "auto",
    separacion: int = 0,
) -> None:
    """Registra un flotante sobre `vista` para descontarlo en `zona_util`."""
    if borde not in _BORDES_VALIDOS:
        raise ValueError(f"Borde no válido para flotante: {borde}")
    lista = [r for r in _FLOTANTES.get(vista, []) if isValid(r.widget)]
    for reg in lista:
        if reg.widget is flotante:
            reg.borde = borde
            reg.separacion = max(0, int(separacion))
            _FLOTANTES[vista] = lista
            return
    lista.append(FlotanteRegistrado(flotante, borde, max(0, int(separacion))))
    _FLOTANTES[vista] = lista


def desregistrar_flotante(vista: QWidget, flotante: QWidget) -> None:
    """Quita un flotante previamente registrado de `vista`."""
    if vista not in _FLOTANTES:
        return
    restantes = [
        r
        for r in _FLOTANTES[vista]
        if isValid(r.widget) and r.widget is not flotante
    ]
    _FLOTANTES[vista] = restantes


def flotantes_registrados(vista: QWidget) -> list[QWidget]:
    """Devuelve los widgets flotantes vivos registrados actualmente sobre `vista`."""
    activos = [r for r in _FLOTANTES.get(vista, []) if isValid(r.widget)]
    if vista in _FLOTANTES:
        _FLOTANTES[vista] = activos
    return [r.widget for r in activos]


def _elegir_borde_auto(base: QRect, inter: QRect) -> str:
    costes = {
        "arriba": inter.bottom() - base.top() + 1,
        "abajo": base.bottom() - inter.top() + 1,
        "izquierda": inter.right() - base.left() + 1,
        "derecha": base.right() - inter.left() + 1,
    }
    return min(costes, key=lambda clave: costes[clave])


def _recortar_borde(rect: QRect, base: QRect, inter: QRect, borde: str, separacion: int) -> None:
    lado = _elegir_borde_auto(base, inter) if borde == "auto" else borde
    if lado == "arriba":
        rect.setTop(max(rect.top(), inter.bottom() + 1 + separacion))
    elif lado == "abajo":
        rect.setBottom(min(rect.bottom(), inter.top() - 1 - separacion))
    elif lado == "izquierda":
        rect.setLeft(max(rect.left(), inter.right() + 1 + separacion))
    elif lado == "derecha":
        rect.setRight(min(rect.right(), inter.left() - 1 - separacion))


def zona_util(vista: QWidget, margen: int = 0) -> QRect:
    """Área del viewport de `vista` libre de flotantes visibles registrados y acotada por `margen`."""
    vp = _viewport(vista)
    base = QRect(0, 0, max(1, vp.width()), max(1, vp.height()))
    util = QRect(base)
    registros = [r for r in _FLOTANTES.get(vista, []) if isValid(r.widget)]
    for reg in registros:
        if not _es_visible_en_vista(reg.widget, vista):
            continue
        inter = _rect_en_viewport(vp, reg.widget).intersected(base)
        if inter.isEmpty():
            continue
        _recortar_borde(util, base, inter, reg.borde, reg.separacion)

    m = max(0, int(margen))
    izq = min(util.right(), util.left() + m)
    der = max(izq, util.right() - m)
    sup = min(util.bottom(), util.top() + m)
    inf = max(sup, util.bottom() - m)
    return QRect(izq, sup, max(1, der - izq + 1), max(1, inf - sup + 1))


def colocar_flotante(
    vista: QWidget,
    flotante: QWidget,
    esquina: str = "arriba_derecha",
    margen: int = MARGEN_FLOTANTE,
) -> QRect:
    """Remide `flotante` y lo coloca dentro del viewport sin salirse de sus bordes."""
    lay = flotante.layout()
    if lay is not None:
        lay.invalidate()
        lay.activate()
    flotante.adjustSize()

    vp = _viewport(vista)
    vp_w = max(1, vp.width())
    vp_h = max(1, vp.height())
    m = max(0, int(margen))
    hint = flotante.sizeHint()
    w = min(max(flotante.width(), hint.width(), 1), max(1, vp_w - 2 * m))
    h = min(max(flotante.height(), hint.height(), 1), max(1, vp_h - 2 * m))

    if esquina == "arriba_izquierda":
        x, y = m, m
    elif esquina == "abajo_izquierda":
        x, y = m, max(m, vp_h - h - m)
    elif esquina == "abajo_derecha":
        x, y = max(m, vp_w - w - m), max(m, vp_h - h - m)
    elif esquina == "arriba_centro":
        x, y = max(m, (vp_w - w) // 2), m
    else:
        x, y = max(m, vp_w - w - m), m

    padre = flotante.parentWidget()
    if padre is vp or padre is None:
        flotante.setGeometry(x, y, w, h)
    else:
        origen = vp.mapTo(padre, QPoint(x, y))
        flotante.setGeometry(origen.x(), origen.y(), w, h)
    flotante.raise_()
    return QRect(x, y, w, h)


def _asegurar_scene_rect(vista: QGraphicsView, rect_escena: QRectF) -> None:
    escena = vista.scene()
    if escena is None:
        return
    actual = escena.sceneRect()
    if actual.isNull() or actual.isEmpty():
        escena.setSceneRect(rect_escena)
    elif not actual.contains(rect_escena):
        escena.setSceneRect(actual.united(rect_escena))


def _situar_en_viewport(vista: QGraphicsView, punto_escena: QPointF, punto_vp: QPointF) -> None:
    k = vista.transform().m11() or 1.0
    vp = vista.viewport()
    sup_izq = QPointF(
        punto_escena.x() - punto_vp.x() / k,
        punto_escena.y() - punto_vp.y() / k,
    )
    visible = QRectF(sup_izq.x(), sup_izq.y(), vp.width() / k, vp.height() / k).adjusted(-4, -4, 4, 4)
    _asegurar_scene_rect(vista, visible)
    q = vista.viewportTransform().map(punto_escena)
    hb = vista.horizontalScrollBar()
    vb = vista.verticalScrollBar()
    hb.setValue(hb.value() + round(q.x() - punto_vp.x()))
    vb.setValue(vb.value() + round(q.y() - punto_vp.y()))


def encajar_en_zona_util(
    vista: QGraphicsView,
    rect: QRectF | QRect | None,
    *,
    margen: int = MARGEN_ENCUADRE,
    zoom_max: float | None = ZOOM_AJUSTE_MAX,
) -> float:
    """Encaja y centra `rect` dentro de `zona_util(vista, margen)` sin que lo tapen los flotantes."""
    if rect is None:
        return vista.transform().m11() or 1.0
    r = QRectF(rect)
    if r.width() <= 0 or r.height() <= 0:
        return vista.transform().m11() or 1.0
    util = zona_util(vista, margen=margen)
    k = min(util.width() / r.width(), util.height() / r.height())
    if zoom_max is not None:
        k = min(k, float(zoom_max))
    k = max(k, 1e-4)
    vista.resetTransform()
    vista.scale(k, k)
    _asegurar_scene_rect(vista, r)
    _situar_en_viewport(vista, r.center(), QPointF(util.center()))
    return k


def _desplazamiento_minimo(actual: QRectF, util: QRectF) -> tuple[float, float]:
    dx = 0.0
    if actual.width() > util.width():
        dx = actual.center().x() - util.center().x()
    elif actual.left() < util.left():
        dx = actual.left() - util.left()
    elif actual.right() > util.right():
        dx = actual.right() - util.right()

    dy = 0.0
    if actual.height() > util.height():
        dy = actual.center().y() - util.center().y()
    elif actual.top() < util.top():
        dy = actual.top() - util.top()
    elif actual.bottom() > util.bottom():
        dy = actual.bottom() - util.bottom()
    return dx, dy


def _asegurar_visible_scroll_area(
    vista: QScrollArea,
    rect: QRectF | QRect,
    margen: int,
) -> bool:
    contenido = vista.widget()
    if contenido is None:
        return False
    r = QRectF(rect)
    origen = contenido.pos()
    actual = QRectF(
        origen.x() + r.left(),
        origen.y() + r.top(),
        max(1.0, r.width()),
        max(1.0, r.height()),
    )
    util = QRectF(zona_util(vista, margen=margen))
    tol = 0.5
    if (
        actual.left() >= util.left() - tol
        and actual.top() >= util.top() - tol
        and actual.right() <= util.right() + tol
        and actual.bottom() <= util.bottom() + tol
    ):
        return False
    dx, dy = _desplazamiento_minimo(actual, util)
    if abs(dx) < tol and abs(dy) < tol:
        return False
    hb = vista.horizontalScrollBar()
    vb = vista.verticalScrollBar()
    if abs(dx) >= tol:
        hb.setValue(hb.value() + round(dx))
    if abs(dy) >= tol:
        vb.setValue(vb.value() + round(dy))
    return True


def asegurar_visible(
    vista: QAbstractScrollArea,
    rect: QRectF | QRect | None,
    conservar_zoom: bool = True,
    *,
    margen: int = MARGEN_VISIBLE,
    zoom_min: float = ZOOM_MIN_ENCUADRE,
) -> bool:
    """Desplaza `vista` solo si `rect` sale de `zona_util`, y nunca supera el zoom actual."""
    if rect is None:
        return False
    if isinstance(vista, QScrollArea) and not isinstance(vista, QGraphicsView):
        return _asegurar_visible_scroll_area(vista, rect, margen)
    if not isinstance(vista, QGraphicsView):
        return False

    r = QRectF(rect)
    if r.width() < 0 or r.height() < 0 or (r.isEmpty() and r.isNull()):
        return False
    if r.width() == 0 or r.height() == 0:
        r = r.adjusted(-0.5, -0.5, 0.5, 0.5)

    util = QRectF(zona_util(vista, margen=margen))
    actual_vp = vista.viewportTransform().mapRect(r)
    tol = 0.5
    if (
        actual_vp.left() >= util.left() - tol
        and actual_vp.top() >= util.top() - tol
        and actual_vp.right() <= util.right() + tol
        and actual_vp.bottom() <= util.bottom() + tol
    ):
        return False

    k_actual = vista.transform().m11() or 1.0
    cambio_zoom = False
    if not conservar_zoom and (actual_vp.width() > util.width() or actual_vp.height() > util.height()):
        k_obj = min(util.width() / max(1.0, r.width()), util.height() / max(1.0, r.height()))
        k_nueva = min(k_actual, max(zoom_min, k_obj))
        if k_nueva < k_actual - 1e-6:
            vp = vista.viewport()
            centro_escena = vista.mapToScene(vp.rect().center())
            vista.resetTransform()
            vista.scale(k_nueva, k_nueva)
            _situar_en_viewport(vista, centro_escena, QPointF(vp.width() / 2, vp.height() / 2))
            actual_vp = vista.viewportTransform().mapRect(r)
            cambio_zoom = True

    dx, dy = _desplazamiento_minimo(actual_vp, util)
    if abs(dx) < tol and abs(dy) < tol:
        return cambio_zoom

    centro_vp_destino = actual_vp.center() - QPointF(dx, dy)
    _asegurar_scene_rect(vista, r)
    _situar_en_viewport(vista, r.center(), centro_vp_destino)
    return True


def politicas_barras(
    vista: QAbstractScrollArea,
    contenido: QRectF | QRect | None,
    *,
    manual: bool = True,
    escala: float | None = None,
    margen: float = MARGEN_BARRAS,
) -> tuple[Qt.ScrollBarPolicy, Qt.ScrollBarPolicy]:
    """Política común de barras de desplazamiento, idéntica en edición y en simulación."""
    off = Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    on = Qt.ScrollBarPolicy.ScrollBarAlwaysOn
    if not manual or contenido is None:
        return off, off
    rect = QRectF(contenido)
    if rect.isEmpty():
        return off, off

    if escala is not None:
        k = float(escala) or 1.0
    elif isinstance(vista, QGraphicsView):
        k = vista.transform().m11() or 1.0
    else:
        k = 1.0

    marco = 2 * vista.frameWidth()
    disp_w = max(1, vista.width() - marco)
    disp_h = max(1, vista.height() - marco)
    req_w = rect.width() * k + margen
    req_h = rect.height() * k + margen

    h_on = req_w > disp_w
    v_on = req_h > disp_h
    if v_on and not h_on:
        grosor_v = vista.verticalScrollBar().sizeHint().width() or estilo.ANCHO_BARRA
        h_on = req_w > max(1, disp_w - grosor_v)
    if h_on and not v_on:
        grosor_h = vista.horizontalScrollBar().sizeHint().height() or estilo.ANCHO_BARRA
        v_on = req_h > max(1, disp_h - grosor_h)

    return (on if h_on else off), (on if v_on else off)


def aplicar_politica_barras(
    vista: QAbstractScrollArea,
    contenido: QRectF | QRect | None = None,
    *,
    manual: bool = True,
    escala: float | None = None,
    margen: float = MARGEN_BARRAS,
) -> tuple[Qt.ScrollBarPolicy, Qt.ScrollBarPolicy]:
    """Calcula y aplica `politicas_barras` sobre `vista`, devolviendo la pareja aplicada."""
    rect = contenido
    if rect is None and isinstance(vista, QGraphicsView) and vista.scene() is not None:
        br = vista.scene().itemsBoundingRect()
        rect = br if not br.isEmpty() else None
    horizontal, vertical = politicas_barras(
        vista,
        rect,
        manual=manual,
        escala=escala,
        margen=margen,
    )
    vista.setHorizontalScrollBarPolicy(horizontal)
    vista.setVerticalScrollBarPolicy(vertical)
    return horizontal, vertical
