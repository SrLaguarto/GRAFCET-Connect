"""Tamaño de Propiedades según el espacio de trabajo."""
from PySide6.QtCore import QRect

from . import estilo

ANCHO_FLOTANTE_MAX = 920
UMBRAL_MARGEN_COMPACTO = 680


def ocupa_cuadrante(marco: QRect, pantalla: QRect) -> bool:
    """Reconoce media anchura y media altura, alineadas con una esquina del monitor."""
    if not marco.isValid() or not pantalla.isValid():
        return False
    tolerancia = 16  # borde invisible de la ventana y redondeos del anclaje, en píxeles lógicos
    media_anchura = abs(marco.width() - pantalla.width() / 2) <= tolerancia
    media_altura = abs(marco.height() - pantalla.height() / 2) <= tolerancia
    al_lado = min(abs(marco.left() - pantalla.left()), abs(marco.right() - pantalla.right())) <= tolerancia
    en_extremo = min(abs(marco.top() - pantalla.top()), abs(marco.bottom() - pantalla.bottom())) <= tolerancia
    return media_anchura and media_altura and al_lado and en_extremo


def margen_horizontal(ancho: int) -> int:
    """Margen lateral de la ventana flotante: holgado desde media pantalla normal y compacto en 640 px."""
    if ancho < UMBRAL_MARGEN_COMPACTO:
        return estilo.E4
    return max(2 * estilo.E6, ancho // (16 * estilo.E2) * estilo.E2)


def ancho_maximo() -> int:
    # 60 unidades E4 son la ventana de referencia de 960 px lógicos.
    # El responsable mantiene el mismo ancho al pasar a letra grande; el DPI lo escala Qt.
    referencia = 60 * estilo.E4
    return referencia - 2 * margen_horizontal(referencia)


def ancho_flotante(disponible: int) -> int:
    """Ancho común unificado de la ventana flotante de Propiedades, siempre acotado a `disponible`."""
    return max(1, min(int(disponible), ANCHO_FLOTANTE_MAX))
