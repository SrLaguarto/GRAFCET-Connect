"""Alineación temporal de los elementos arrastrados sobre una hoja de Planos."""
from bisect import bisect_left, bisect_right

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPen

from . import estilo

UMBRAL_GUIA = 6  # Píxeles del visor, con el mismo umbral a cualquier zoom.


def _anclas(rect, eje):
    if eje == 0:
        return rect.left(), rect.center().x(), rect.right()
    return rect.top(), rect.center().y(), rect.bottom()


def _objetivos(documento, indice, textos, texto, capa):
    plantilla = documento.plantilla.p
    cajas = [QRectF(0, 0, documento.ancho, documento.alto), documento.marco]
    if plantilla.get("title_box"):
        cajas.append(QRectF(*plantilla["title_box"]))
    if textos is not None:
        cajas.extend(i.sceneBoundingRect() for i in textos.items if i is not texto)
    if hasattr(documento, "capas"):
        cajas.extend(d.destino(0) for d in documento.capas if d is not capa)
    elif documento is not capa:
        cajas.append(documento.destino(indice))
    xs = {x for r in cajas for x in _anclas(r, 0)}
    ys = {y for r in cajas for y in _anclas(r, 1)}
    for figura in plantilla["primitives"]:
        if figura["kind"] == "line":
            x1, y1, x2, y2 = figura["points"]
            puntos = ((x1, y1), (x2, y2))
        elif figura["kind"] == "path":
            puntos = figura["points"]
        else:
            continue
        for (x1, y1), (x2, y2) in zip(puntos, puntos[1:]):
            if abs(x1 - x2) < 1e-6:
                xs.add(x1)
            if abs(y1 - y2) < 1e-6:
                ys.add(y1)
    return sorted(xs), sorted(ys)


def _candidatos(anclas, objetivos, umbral):
    candidatos = []
    for a in anclas:
        ini = bisect_left(objetivos, a - umbral)
        fin = bisect_right(objetivos, a + umbral)
        candidatos.extend((d - a, d) for d in objetivos[ini:fin])
    return sorted(candidatos, key=lambda par: (abs(par[0]), par[1]))


class GuiasPlanos:
    def __init__(self):
        self.objetivos = (), ()
        self.lineas = None, None

    def empezar(self, documento, indice, textos, *, texto=None, capa=None):
        self.objetivos = _objetivos(documento, indice, textos, texto, capa)
        self.lineas = None, None

    def terminar(self):
        self.objetivos = (), ()
        self.lineas = None, None

    def ajustar(self, rect, escala, libre, valida=None):
        self.lineas = None, None
        if libre:
            return rect
        umbral = UMBRAL_GUIA / escala
        xs = _candidatos(_anclas(rect, 0), self.objetivos[0], umbral)
        ys = _candidatos(_anclas(rect, 1), self.objetivos[1], umbral)
        dx, x = next(((d, c) for d, c in xs if valida is None or valida(rect.translated(d, 0))), (0, None))
        dy, y = next(((d, c) for d, c in ys if valida is None or valida(rect.translated(0, d))), (0, None))
        if x is not None and y is not None and valida is not None and not valida(rect.translated(dx, dy)):
            if abs(dx) <= abs(dy):
                dy, y = 0, None
            else:
                dx, x = 0, None
        self.lineas = x, y
        return rect.translated(dx, dy)

    def pintar(self, pintor, ancho, alto):
        x, y = self.lineas
        if x is None and y is None:
            return
        color = QColor(estilo.ACENTO)
        color.setAlpha(150)
        pluma = QPen(color, 1, Qt.PenStyle.DashLine)
        pluma.setCosmetic(True)
        pintor.save()
        pintor.setClipRect(QRectF(0, 0, ancho, alto))
        pintor.setPen(pluma)
        if x is not None:
            pintor.drawLine(QPointF(x, 0), QPointF(x, alto))
        if y is not None:
            pintor.drawLine(QPointF(0, y), QPointF(ancho, y))
        pintor.restore()
