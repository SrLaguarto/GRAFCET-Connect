"""Indicadores contenidos y arrastre acotado de la cabecera de Propiedades."""
from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QSize, Qt
from PySide6.QtGui import QRegion
from PySide6.QtWidgets import QApplication, QCheckBox, QStyle, QStyleOptionButton, QStylePainter

from . import estilo


class CasillaPropiedades(QCheckBox):
    """Deja un píxel para el borde nativo de Windows, que pinta fuera del indicador."""

    def initStyleOption(self, opcion):  # noqa: N802
        super().initStyleOption(opcion)
        opcion.rect.adjust(1, 0, -1, 0)

    def sizeHint(self):  # noqa: N802
        return super().sizeHint() + QSize(2, 0)

    def minimumSizeHint(self):  # noqa: N802
        return self.sizeHint()

    def paintEvent(self, evento):  # noqa: N802
        opcion = QStyleOptionButton()
        self.initStyleOption(opcion)
        pintor = QStylePainter(self)
        pintor.drawControl(QStyle.ControlElement.CE_CheckBox, opcion)


class ArrastrePropiedades(QObject):
    """Arrastre por barra de título con recorte al cliente de la ventana principal."""

    def __init__(self, flotante, principal, *, zonas=None):
        super().__init__(flotante)
        self.flotante = flotante
        self.principal = principal
        self.inicio = None
        self.posicion = QPoint()
        self.movida = False
        if zonas is None:
            zonas = (flotante.cabecera, flotante.titulo)
        for zona in zonas:
            if zona is not None:
                zona.setCursor(Qt.CursorShape.ArrowCursor)
                zona.installEventFilter(self)

    def _ventana_principal(self):
        if callable(self.principal):
            return self.principal()
        return self.principal

    def _cabecera(self):
        barra = self.flotante.cabecera.geometry()
        return barra if barra.isValid() else self.flotante.rect()

    def _area_pantalla(self):
        v = self.flotante
        pantalla = v.screen()
        if pantalla is None:
            app = QApplication.instance()
            pantalla = app.primaryScreen() if app is not None else None
        return pantalla.availableGeometry() if pantalla is not None else None

    def _aplicar_movimiento_y_mascara(self, v, destino, mascara):
        completo = QRegion(v.rect())
        actual = v.mask()
        m_actual = completo if actual.isEmpty() else actual
        inter = m_actual.intersected(mascara)
        # Recortar antes de mover cuando la máscara se estrecha evita mostrar un instante la zona exterior.
        if destino != v.pos():
            if v.isVisible() and inter != m_actual and mascara != completo:
                v.setMask(inter)
            v.move(destino)
        if mascara == completo:
            if not v.mask().isEmpty():
                v.clearMask()
        elif mascara != v.mask():
            v.setMask(mascara)

    def limitar(self, posicion=None):
        v = self.flotante
        posicion = v.pos() if posicion is None else posicion
        barra = self._cabecera()
        madre = self._ventana_principal()
        if madre is None or madre is v or not madre.isVisible():
            disp = self._area_pantalla()
            if disp is not None:
                destino = QPoint(
                    max(disp.left(), min(posicion.x(), disp.right() - v.width() + 1)),
                    max(disp.top(), min(posicion.y(), disp.bottom() - v.height() + 1)),
                )
                if destino != v.pos():
                    v.move(destino)
            if not v.mask().isEmpty():
                v.clearMask()
            return
        cliente = QRect(madre.mapToGlobal(QPoint()), madre.size())
        area = cliente.adjusted(estilo.E1, estilo.E1, -estilo.E1, -estilo.E1)
        visible = min(120, max(1, barra.width() // 3))
        minimo = area.left() - barra.right() + visible - 1
        maximo = area.right() - barra.left() - visible + 1
        x = max(minimo, min(posicion.x(), maximo))
        y = max(area.top() - barra.top(), min(posicion.y(), area.bottom() - barra.bottom()))
        destino = QPoint(x, y)
        zona_visible = cliente.intersected(QRect(destino, v.size())).translated(-destino)
        mascara = QRegion(zona_visible)
        self._aplicar_movimiento_y_mascara(v, destino, mascara)

    def eventFilter(self, objeto, evento):  # noqa: N802
        tipo = evento.type()
        if tipo == QEvent.Type.MouseButtonPress and evento.button() == Qt.MouseButton.LeftButton:
            self.inicio = evento.globalPosition().toPoint()
            self.posicion = self.flotante.pos()
            return True
        if tipo == QEvent.Type.MouseMove and self.inicio is not None:
            self.movida = True
            self.limitar(self.posicion + evento.globalPosition().toPoint() - self.inicio)
            return True
        if tipo == QEvent.Type.MouseButtonRelease and self.inicio is not None:
            self.inicio = None
            return True
        return False
