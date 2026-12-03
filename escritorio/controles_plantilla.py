"""Disposición, matriz 3×3 de anclaje y zona del GRAFCET en el editor de plantillas."""
from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QLabel,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import estilo
from .componentes_comunes import acotar_desplegable

_ALINEACIONES = ("left", "center", "right")
_VERTICALES = ("top", "middle", "bottom")
_NOMBRES_V = {"top": "Arriba", "middle": "Centro", "bottom": "Abajo"}
_NOMBRES_H = {"left": "Izquierda", "center": "Centro", "right": "Derecha"}


class _CeldaAnclaje(QToolButton):
    """Casilla visual de la matriz 3×3 de anclaje."""

    def __init__(self, align: str, valign: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.align = align
        self.valign = valign
        self.setCheckable(True)
        self.setFixedSize(22, 22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        nombre = f"{_NOMBRES_V[valign]} · {_NOMBRES_H[align]}"
        self.setToolTip(nombre)
        self.setAccessibleName(f"Anclaje {nombre}")

    def paintEvent(self, evento) -> None:  # noqa: N802
        del evento
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        marcado = self.isChecked()
        habilitado = self.isEnabled()
        if not habilitado:
            fondo = QColor(estilo.SUPERFICIE_2)
            borde = QColor(estilo.BORDE)
            punto = QColor(estilo.DESHABILITADO)
        elif marcado:
            fondo = QColor(estilo.ACENTO_SUAVE)
            borde = QColor(estilo.ACENTO)
            punto = QColor(estilo.ACENTO_OSCURO)
        elif self.underMouse():
            fondo = QColor(estilo.HOVER)
            borde = QColor(estilo.BORDE_CONTROL)
            punto = QColor(estilo.TINTA_2)
        else:
            fondo = QColor(estilo.SUPERFICIE)
            borde = QColor(estilo.BORDE_FUERTE)
            punto = QColor(estilo.TINTA_3)
        p.setBrush(fondo)
        p.setPen(QPen(borde, 1.4 if marcado else 1.0))
        p.drawRoundedRect(r, 4.0, 4.0)
        cx = {"left": r.left() + 6.0, "center": r.center().x(), "right": r.right() - 6.0}[self.align]
        cy = {"top": r.top() + 6.0, "middle": r.center().y(), "bottom": r.bottom() - 6.0}[self.valign]
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(punto)
        radio = 3.0 if marcado else 2.0
        p.drawEllipse(QPointF(cx, cy), radio, radio)
        p.end()


class MatrizAnclaje(QWidget):
    """Selector visual 3×3 para la alineación horizontal y el anclaje vertical del texto."""

    cambiado = Signal(str, str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._align = "left"
        self._valign = "top"
        self._bloqueando = False
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(estilo.E1)

        rejilla = QGridLayout()
        rejilla.setContentsMargins(0, 0, 0, 0)
        rejilla.setSpacing(3)
        self._grupo = QButtonGroup(self)
        self._grupo.setExclusive(True)
        self.botones: dict[tuple[str, str], _CeldaAnclaje] = {}
        for fila, valign in enumerate(_VERTICALES):
            for col, align in enumerate(_ALINEACIONES):
                boton = _CeldaAnclaje(align, valign, self)
                self._grupo.addButton(boton)
                rejilla.addWidget(boton, fila, col)
                self.botones[(align, valign)] = boton
                boton.clicked.connect(lambda _=False, a=align, v=valign: self._al_pulsar(a, v))
        contenedor = QWidget(self)
        contenedor.setLayout(rejilla)
        contenedor.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        raiz.addWidget(contenedor)

        self.nota_base = QLabel("Línea base (heredada de plantilla)", self)
        self.nota_base.setWordWrap(True)
        self.nota_base.setStyleSheet(f"color:{estilo.TINTA_2}; font-size:{estilo.T_PEQUENA}px;")
        self.nota_base.hide()
        raiz.addWidget(self.nota_base)
        self.poner("left", "top")

    def _al_pulsar(self, align: str, valign: str) -> None:
        if self._bloqueando:
            return
        self._align = align
        self._valign = valign
        self.nota_base.hide()
        self.cambiado.emit(align, valign)

    def poner(self, align: str, valign: str) -> None:
        """Sincroniza la celda activa desde datos del texto sin emitir `cambiado`."""
        self._bloqueando = True
        try:
            a = align if align in _ALINEACIONES else "left"
            es_base = valign == "baseline"
            v = "bottom" if es_base else (valign if valign in _VERTICALES else "top")
            self._align = a
            self._valign = valign if es_base else v
            boton = self.botones[(a, v)]
            boton.setChecked(True)
            self.nota_base.setVisible(es_base)
        finally:
            self._bloqueando = False

    def valor(self) -> tuple[str, str]:
        return self._align, self._valign

    def setEnabled(self, habilitado: bool) -> None:  # noqa: N802
        super().setEnabled(habilitado)
        for boton in self.botones.values():
            boton.setEnabled(habilitado)
        self.nota_base.setEnabled(habilitado)


class ControlesPlantilla:
    def __init__(self, editor, formulario):
        self.e = editor
        self.formulario = formulario
        formulario.setContentsMargins(estilo.E3, estilo.E3, estilo.E3, estilo.E3)
        formulario.setHorizontalSpacing(estilo.E3)
        formulario.setVerticalSpacing(estilo.E2)
        formulario.setRowWrapPolicy(QFormLayout.RowWrapPolicy.DontWrapRows)
        self.aviso = QLabel("Elige un texto de la plantilla para cambiarlo")
        self.aviso.setWordWrap(True)
        self.aviso.setStyleSheet(f"color:{estilo.TINTA_2};")
        formulario.insertRow(0, self.aviso)
        editor.zona = QComboBox()
        editor.zona.addItem("Automática", False)
        editor.zona.addItem("Personalizada", True)
        acotar_desplegable(editor.zona)
        editor.zona.setToolTip("Automática: usa la zona prevista por la plantilla, dentro del margen y sin el cajetín. "
                               "Personalizada: dibuja un rectángulo en la hoja.")
        formulario.addRow("Zona del GRAFCET", editor.zona)
        editor.zona_label = QLabel()
        editor.zona_label.setWordWrap(True)
        formulario.addRow(editor.zona_label)
        self.ayuda = QLabel("Define dónde se coloca el GRAFCET al traerlo. "
                            "Para personalizarla, arrastra un rectángulo sobre la hoja.")
        self.ayuda.setWordWrap(True)
        self.ayuda.setStyleSheet(f"color:{estilo.TINTA_2};")
        formulario.addRow(self.ayuda)
        linea = QFrame()
        linea.setFrameShape(QFrame.Shape.HLine)
        formulario.addRow(linea)
        formulario.addRow(editor.borrar)
        editor.zona.currentIndexChanged.connect(self.cambiar_zona)
        editor.seleccionado.connect(self.seleccionar)
        for control in (editor.x, editor.y, editor.altura):
            control.setMinimumWidth(max(92, control.sizeHint().width()))
        for control in (editor.fuente, editor.alineacion, editor.vertical, editor.giro, editor.zona):
            control.setMinimumContentsLength(1)
            control.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            control.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)

    def seleccionar(self):
        self.aviso.setVisible(self.e.actual is None)

    def cambiar_zona(self):
        e = self.e
        personalizada = e.zona.currentData()
        e.vista.zona = personalizada
        if not personalizada:
            e.poner_zona(None)

    def sincronizar_zona(self):
        e = self.e
        e.zona.blockSignals(True)
        e.zona.setCurrentIndex(1 if e.plantilla.get("zone") else 0)
        e.zona.blockSignals(False)
        e.vista.zona = False

    def mostrar_zona(self, visible):
        e = self.e
        for control in (e.zona, e.zona_label, self.ayuda):
            control.setVisible(visible)
        etiqueta = self.formulario.labelForField(e.zona)
        if etiqueta is not None:
            etiqueta.setVisible(visible)
