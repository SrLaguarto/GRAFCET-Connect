"""Realización en Qt de un modelo visual: un ítem estándar por descriptor, en el orden de dibujo (V2-E3)."""
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QPainterPath, QPen
from PySide6.QtWidgets import QGraphicsScene

from ..elementos_lupa import DATO_ELEMENTOS, DATO_PARCIAL
from .descriptores import Descriptor
from .modelo_visual import ModeloVisual



def _pluma(p: Any) -> QPen:
    from ..diagrama import _Pintor
    return QPen(Qt.PenStyle.NoPen) if p is None else _Pintor.pen(p[1], p[2], p[3])


def _relleno(nombre: str | None) -> QBrush:
    from ..diagrama import COL
    return QBrush(QColor(COL[nombre])) if nombre else QBrush(Qt.BrushStyle.NoBrush)


def _poner(item: Any, z: float, tip: str | None, parcial: Any, elementos: Any) -> Any:
    item.setData(DATO_PARCIAL, parcial)
    item.setData(DATO_ELEMENTOS, elementos)
    item.setZValue(z)
    if tip:
        item.setToolTip(tip)
    return item


def crear(escena: QGraphicsScene, d: Descriptor) -> list[Any]:
    """Crea y añade a la escena los ítems de un descriptor (los mismos, con los mismos datos, que `diagrama._Pintor`)."""
    from .. import diagrama as dg
    from ..textos_diagrama import texto_nuevo
    tipo = d[0]
    if tipo == "linea":
        _, x1, y1, x2, y2, pluma, z, tip, parcial, elementos = d
        return [_poner(escena.addLine(x1, y1, x2, y2, _pluma(pluma)), z, tip, parcial, elementos)]
    if tipo == "camino":
        _, pts, pluma, relleno, z, tip, parcial, elementos = d
        ruta = QPainterPath(QPointF(*pts[0]))
        for p in pts[1:]:
            ruta.lineTo(*p)
        if relleno:
            ruta.closeSubpath()
        return [_poner(escena.addPath(ruta, _pluma(pluma), _relleno(relleno)), z, tip, parcial, elementos)]
    if tipo == "rect":
        _, x, y, w, h, pluma, relleno, radio, z, tip, parcial, elementos = d
        if radio:
            ruta = QPainterPath()
            ruta.addRoundedRect(QRectF(x, y, w, h), radio, radio)
            item = escena.addPath(ruta, _pluma(pluma), _relleno(relleno))
        else:
            item = escena.addRect(QRectF(x, y, w, h), _pluma(pluma), _relleno(relleno))
        return [_poner(item, z, tip, parcial, elementos)]
    if tipo == "elipse":
        _, cx, cy, r, relleno, z, tip, parcial, elementos = d
        item = escena.addEllipse(QRectF(cx - r, cy - r, 2 * r, 2 * r), QPen(Qt.PenStyle.NoPen), _relleno(relleno))
        return [_poner(item, z, tip, parcial, elementos)]
    if tipo == "texto":
        _, contenido, color, (tamano, negrita, mono), x, arriba, z, tip, parcial, elementos = d
        fuente, tinta = dg._fuente(tamano, negrita, mono), QColor(dg.COL[color])
        item = texto_nuevo(contenido, tinta, fuente)
        item.setPos(x, arriba)
        item.setToolTip(tip or "")
        escena.addItem(item)
        return [_poner(item, z, tip, parcial, elementos)]
    if tipo == "comentario":
        _, texto, ancho, x, y, z, parcial, elementos = d
        item = dg._item_comentario(texto, ancho)
        item.setPos(x, y)
        escena.addItem(item)
        return [_poner(item, z, None, parcial, elementos)]
    if tipo == "nota":
        from ..anotaciones import dibujar_nota
        return dibujar_nota(escena, dict(d[1]), d[2])
    raise ValueError(f"descriptor desconocido: {tipo!r}")


def todo(escena: QGraphicsScene, mv: ModeloVisual) -> None:
    """Dibuja el modelo visual entero sobre una escena (vacía): ítem a ítem, en el orden de dibujo."""
    for _, d in mv.secuencia:
        crear(escena, d)


def crear_todo(escena: QGraphicsScene, mv: ModeloVisual) -> dict[Any, list[tuple[Descriptor, list[Any]]]]:
    """Como `todo`, y devuelve los ítems de cada objeto: clave -> [(descriptor, [ítems])]."""
    nodos: dict[Any, list[tuple[Descriptor, list[Any]]]] = {}
    for clave, d in mv.secuencia:
        nodos.setdefault(clave, []).append((d, crear(escena, d)))
    return nodos


def _cabecera(item: Any, antes: Descriptor, ahora: Descriptor) -> None:
    if ahora[-2] != antes[-2]:
        item.setData(DATO_PARCIAL, ahora[-2])
    if ahora[-1] != antes[-1]:
        item.setData(DATO_ELEMENTOS, ahora[-1])
    if ahora[0] == "comentario":
        if ahora[-3] != antes[-3]:
            item.setZValue(ahora[-3])
        return
    if ahora[-4] != antes[-4]:
        item.setZValue(ahora[-4])
    if ahora[-3] != antes[-3]:
        item.setToolTip(ahora[-3] or "")


def actualizar(items: list[Any], antes: Descriptor, ahora: Descriptor) -> bool:
    """Pone un ítem ya creado como lo dejaría `crear` con el descriptor nuevo. Devuelve False si no se puede en el sitio (otro
    tipo de ítem, otro texto, otra nota): quien llama lo sustituye."""
    tipo = ahora[0]
    if tipo != antes[0] or len(items) != 1 or tipo == "nota":
        return False
    item = items[0]
    if tipo == "linea":
        if antes[1:5] != ahora[1:5]:
            item.setLine(*ahora[1:5])
        if antes[5] != ahora[5]:
            item.setPen(_pluma(ahora[5]))
    elif tipo == "camino":
        _, pts, pluma, relleno, *_ = ahora
        if pts != antes[1] or bool(relleno) != bool(antes[3]):
            ruta = QPainterPath(QPointF(*pts[0]))
            for p in pts[1:]:
                ruta.lineTo(*p)
            if relleno:
                ruta.closeSubpath()
            item.setPath(ruta)
        if pluma != antes[2]:
            item.setPen(_pluma(pluma))
        if relleno != antes[3]:
            item.setBrush(_relleno(relleno))
    elif tipo == "rect":
        _, x, y, w, h, pluma, relleno, radio, *_ = ahora
        if bool(radio) != bool(antes[7]):
            return False
        if radio != antes[7] or antes[1:5] != ahora[1:5]:
            if radio:
                ruta = QPainterPath()
                ruta.addRoundedRect(QRectF(x, y, w, h), radio, radio)
                item.setPath(ruta)
            else:
                item.setRect(QRectF(x, y, w, h))
        if pluma != antes[5]:
            item.setPen(_pluma(pluma))
        if relleno != antes[6]:
            item.setBrush(_relleno(relleno))
    elif tipo == "elipse":
        _, cx, cy, r, relleno, *_ = ahora
        if antes[1:4] != ahora[1:4]:
            item.setRect(QRectF(cx - r, cy - r, 2 * r, 2 * r))
        if relleno != antes[4]:
            item.setBrush(_relleno(relleno))
    elif tipo == "texto":
        if ahora[3] != antes[3]:  # otra letra: se sustituye
            return False
        _, contenido, color, _, x, arriba, *_ = ahora
        if color != antes[2]:  # el color primero y luego el contenido, como lo crea `texto_nuevo`
            from .. import diagrama as dg
            item.setDefaultTextColor(QColor(dg.COL[color]))
        if contenido != antes[1]:
            item.setHtml(contenido)
        if antes[4:6] != ahora[4:6]:
            item.setPos(x, arriba)
    elif tipo == "comentario":
        if ahora[1:3] != antes[1:3]:
            return False
        if antes[3:5] != ahora[3:5]:
            item.setPos(*ahora[3:5])
    else:
        return False
    _cabecera(item, antes, ahora)
    return True
