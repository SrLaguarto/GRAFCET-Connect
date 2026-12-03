"""Señal temporal de un enlace que el editor no pudo crear."""
from PySide6.QtCore import QLineF, QTimer, Qt
from PySide6.QtGui import QColor, QPen
from PySide6.QtWidgets import QGraphicsLineItem
from shiboken6 import isValid

from . import estilo


def parpadear_trazo(vista, a, b):
    anterior = vista.findChild(QTimer, "trazoRechazado")
    if anterior is not None:
        anterior.parar_trazo()
    trazo = QGraphicsLineItem(QLineF(a, b))
    pluma = QPen(QColor(estilo.PELIGRO_TEXTO), 2, Qt.PenStyle.DashLine)
    trazo.setPen(pluma)
    trazo.setZValue(12)
    vista.scene().addItem(trazo)
    reloj = QTimer(vista, objectName="trazoRechazado")
    restantes = 5

    def parar():
        reloj.stop()
        reloj.setObjectName("")
        reloj.deleteLater()
        if isValid(trazo) and trazo.scene() is not None:
            trazo.scene().removeItem(trazo)

    def alternar():
        nonlocal restantes
        restantes -= 1
        if restantes and isValid(trazo) and trazo.scene() is not None:
            trazo.setVisible(not trazo.isVisible())
        else:
            parar()

    reloj.parar_trazo = parar
    reloj.timeout.connect(alternar)
    reloj.start(110)
