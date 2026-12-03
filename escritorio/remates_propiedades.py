"""Distribuciones compartidas por Propiedades inferior y flotante."""
from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QSize, Qt
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from . import estilo
from .bloques import FlowLayout
from .paneles import EtiquetaElidida

PAGINAS_COLUMNA_ABIERTA = ("transicion", "accion", "etapa", "macro", "orden", "marco")


class AvisoFormula(EtiquetaElidida):
    def __init__(self):
        super().__init__(ancho_maximo=10 ** 6)
        self.setAutoFillBackground(False)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)

    def sizeHint(self):
        return QSize(0, max(self.fontMetrics().height() + 2, estilo.T_BASE + estilo.E1))

    def minimumSizeHint(self):
        return self.sizeHint()

    def texto_visible(self):
        texto = " ".join(self.text().splitlines())
        visible = self.fontMetrics().elidedText(texto, Qt.TextElideMode.ElideRight, max(1, self.width()))
        self.setToolTip(texto if visible != texto else "")
        return visible

    def paintEvent(self, evento):
        pintor = QPainter(self)
        pintor.setFont(self.font())
        pintor.setPen(self.palette().color(self.foregroundRole()))
        flags = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter | Qt.TextFlag.TextSingleLine
        pintor.drawText(self.rect(), flags, self.texto_visible())
        pintor.end()


class FilaAvisoFormula(QWidget):
    """Reserva la altura del aviso y del botón con independencia de si se muestran."""

    def __init__(self):
        super().__init__()
        self.setObjectName("cajaAvisoFormula")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setStyleSheet(
            f"QWidget#cajaAvisoFormula {{ background: {estilo.AVISO_FONDO}; "
            f"border: 1px solid {estilo.AVISO_BORDE}; border-radius: {estilo.R_CONTROL}px; }}"
            "QWidget#cajaAvisoFormula QLabel { background: transparent; }"
        )
        fila = QHBoxLayout(self)
        fila.setContentsMargins(estilo.E3, estilo.E2, estilo.E3, estilo.E2)
        fila.setSpacing(estilo.E2)
        self.estado = AvisoFormula()
        self.crear = QPushButton("Crear las que faltan")
        self.crear.setMinimumHeight(estilo.ALTO_CONTROL_COMPACTO)
        self.crear.setToolTip("Declarar como entradas booleanas las variables que se usan y no existen")
        fila.addWidget(self.estado, 1, Qt.AlignmentFlag.AlignVCenter)
        fila.addWidget(self.crear, 0, Qt.AlignmentFlag.AlignVCenter)

    def sizeHint(self):
        margenes = self.layout().contentsMargins()
        alto = max(self.estado.sizeHint().height(), self.crear.sizeHint().height(), self.crear.minimumHeight())
        return QSize(0, alto + margenes.top() + margenes.bottom())

    def minimumSizeHint(self):
        return self.sizeHint()


class FilaValor(FlowLayout):
    """Selector y fichas centrados entre sí; el valor baja entero cuando falta ancho."""

    def __init__(self, parent):
        super().__init__(parent, estilo.E2)

    def sizeHint(self):
        items = [item for item in self._items if not item.widget().isHidden()]
        ancho = sum(item.sizeHint().width() for item in items) + self.sep * max(0, len(items) - 1)
        alto = max((item.sizeHint().height() for item in items), default=0)
        return QSize(ancho, alto)

    def _colocar(self, rect, solo_medir):
        items = [item for item in self._items if not item.widget().isHidden()]
        if not items:
            return 0
        anchos = [min(item.sizeHint().width(), rect.width()) for item in items]
        alturas = [item.sizeHint().height() for item in items]
        cabe = sum(anchos) + self.sep * (len(items) - 1) <= rect.width()
        x, y = rect.x(), rect.y()
        alto = max(alturas) if cabe else sum(alturas) + self.sep * (len(items) - 1)
        for item, ancho, altura in zip(items, anchos, alturas):
            arriba = y + (alto - altura) // 2 if cabe else y
            if not solo_medir:
                item.setGeometry(QRect(x, arriba, ancho, altura))
            if cabe:
                x += ancho + self.sep
            else:
                y += altura + self.sep
        return alto


class RematesAccion(QObject):
    """La explicación abarca el panel; la columna de campos admite el valor booleano a su lado."""

    def __init__(self, panel, raiz, ancho_columna):
        super().__init__(panel)
        self.panel = panel
        self.ancho_columna = ancho_columna
        self.activa = False
        self.cabecera = QWidget(panel)
        lay = QVBoxLayout(self.cabecera)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(estilo.E1)
        for etiqueta in (panel.accion.b_etapa, panel.accion.frase):
            panel.accion.layout().removeWidget(etiqueta)
            lay.addWidget(etiqueta)
        panel.accion.frase.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        raiz.insertWidget(raiz.indexOf(panel.cuerpo), self.cabecera)
        self.cabecera.hide()
        panel.cuerpo.installEventFilter(self)

    def mostrar(self, activa):
        self.activa = activa
        self.cabecera.setVisible(False)  # («Etapa N» va en la esquina de la vista previa: `Lupa.texto_esquina`)
        self._columna()

    def _columna(self):
        p = self.panel
        if p.pagina in PAGINAS_COLUMNA_ABIERTA:
            p.izq.setMinimumWidth(0)
            p.izq.setMaximumWidth(16777215)
            return
        ancho = self.ancho_columna
        if self.activa:
            ancho = max(ancho, p.accion.variable.width())
        if self.activa and not p.accion.caja_fichas.isHidden():
            selector = max(p.accion.variable.width(), p.accion.variable.sizeHint().width())
            pide = selector + p.accion.caja_fichas.sizeHint().width() + estilo.E2
            ancho = max(ancho, pide)
        ancho = min(ancho, max(self.ancho_columna, p.cuerpo.width()))
        if p.izq.width() != ancho:
            p.izq.setFixedWidth(ancho)

    def eventFilter(self, objeto, evento):
        if evento.type() in (QEvent.Type.Resize, QEvent.Type.LayoutRequest):
            self._columna()
        return False
