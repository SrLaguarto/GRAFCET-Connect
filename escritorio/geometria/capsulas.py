"""Geometría de las cápsulas de simulación."""
from .base import Rect

MARGEN_CAPSULAS = 4.0


def separar_capsula(rect: Rect, ocupados: list[Rect]) -> Rect:
    """Conserva el ancla del texto si cabe. Si choca, busca el primer hueco a la derecha."""
    for obstaculo in sorted(ocupados, key=Rect.left):
        if rect.adjusted(-MARGEN_CAPSULAS, 0, MARGEN_CAPSULAS, 0).intersects(obstaculo):
            rect = rect._replace(x=obstaculo.right() + MARGEN_CAPSULAS)
    return rect


def variables_accion(accion, lecturas):
    """Primera aparición de cada variable numérica, incluida la parte izquierda de la asignación."""
    if accion.get("borrador") or not lecturas:
        return []
    vistos = set()
    segmentos = []
    for i, segmento in enumerate(accion["text"]):
        nombre = segmento["t"]
        if i == 0 and accion["kind"] == "stored":
            nombre = nombre.split(":=", 1)[0].rstrip()
        if nombre in lecturas and nombre not in vistos:
            vistos.add(nombre)
            segmentos.append((i, nombre, lecturas[nombre]))
    return segmentos
