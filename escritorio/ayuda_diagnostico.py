"""Ayuda emergente de los diagnósticos, dentro de la ventana principal."""
from PySide6.QtCore import QEvent, QPoint, QRect, Qt
from PySide6.QtWidgets import QLabel

from . import estilo


class AyudaDiagnostico(QLabel):
    ANCHO_LINEA = 560

    def __init__(self, ventana):
        super().__init__(ventana)
        self.setObjectName("ayudaDiagnostico")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setWordWrap(True)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        margen = estilo.E2
        self.setContentsMargins(margen, margen, margen, margen)
        self.setStyleSheet(
            f"QLabel#ayudaDiagnostico {{ background:{estilo.SUPERFICIE}; color:{estilo.TINTA};"
            f" border:1px solid {estilo.BORDE_FUERTE}; border-radius:{estilo.R_S}px; }}"
        )
        ventana.installEventFilter(self)
        self.hide()

    def eventFilter(self, objeto, evento):
        if evento.type() in (QEvent.Type.Resize, QEvent.Type.WindowDeactivate):
            self.hide()
        return super().eventFilter(objeto, evento)

    def mostrar(self, tarjeta, texto):
        ventana = self.parentWidget()
        margen = estilo.E2
        limites = ventana.contentsRect().adjusted(margen, margen, -margen, -margen)
        if limites.isEmpty():
            return
        self.setFont(tarjeta.lista.font())
        self.setText(texto)
        ancho_texto = max(self.fontMetrics().horizontalAdvance(linea) for linea in texto.split("\n"))
        ancho = min(limites.width(), min(ancho_texto, self.ANCHO_LINEA) + 2 * margen + 2)
        alto = min(limites.height(), self.heightForWidth(ancho))
        caja = QRect(tarjeta.mapTo(ventana, QPoint()), tarjeta.size())
        self.resize(ancho, alto)
        self.move(self._posicion(caja, limites))
        self.raise_()
        self.show()

    def _posicion(self, caja, limites):
        ancho, alto = self.width(), self.height()
        margen = estilo.E2
        x = max(limites.left(), min(caja.left(), limites.right() - ancho + 1))
        y = max(limites.top(), min(caja.top(), limites.bottom() - alto + 1))
        candidatos = (
            QPoint(caja.right() + 1 + margen, y),
            QPoint(x, caja.top() - alto - margen),
            QPoint(caja.left() - ancho - margen, y),
            QPoint(x, caja.bottom() + 1 + margen),
        )
        for punto in candidatos:
            if limites.contains(QRect(punto, self.size())):
                return punto
        return QPoint(x, limites.top())
