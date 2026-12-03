"""Medida del contenido que QStyle dibuja en un botón de texto."""
import re

from PySide6.QtWidgets import QPushButton, QStyle, QStyleOptionButton


def ancho_boton(boton: QPushButton, *, rotulo: str | None = None, icono=None) -> int:
    """Ancho del texto, icono y relleno, independiente del tamaño asignado al botón."""
    boton.ensurePolished()
    opcion = QStyleOptionButton()
    boton.initStyleOption(opcion)
    if rotulo is not None:
        opcion.text = rotulo
    if icono is not None:
        opcion.icon = icono
    texto = re.sub(r"&(.)", r"\1", opcion.text)
    metricas = opcion.fontMetrics
    tinta = metricas.boundingRect(texto)
    ancho = max(metricas.horizontalAdvance(texto), tinta.right() + 1) - min(0, tinta.left())
    if not opcion.icon.isNull():
        ancho += opcion.icon.actualSize(opcion.iconSize).width() + (4 if texto else 0)
    interior = boton.style().subElementRect(QStyle.SubElement.SE_PushButtonContents, opcion, boton)
    return ancho + opcion.rect.width() - interior.width()
