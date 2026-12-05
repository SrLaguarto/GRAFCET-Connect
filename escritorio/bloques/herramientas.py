"""Controles auxiliares del programador por bloques: `FlowLayout`, barra contextual y zonas."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QFrame, QLabel, QLayout, QPushButton, QScrollArea, QStackedLayout, QVBoxLayout, QWidget, QWidgetItem

from .. import estilo
from ..textos import termino
from .arrastre import _ARRASTRE
from .dibujo import _rejilla

if TYPE_CHECKING:
    from .area import AreaBloques


# -- el programador: paleta y área ------------------------------------------------------------------
class FlowLayout(QLayout):
    """Los controles uno tras otro, y a la línea siguiente cuando no caben: el panel se puede estrechar."""

    def __init__(self, parent: QWidget | None = None, sep: int = 4) -> None:
        super().__init__(parent)
        self._items: list[Any] = []
        self.sep = sep
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item: Any) -> None:  # noqa: N802
        self._items.append(item)

    def addWidget(self, w: QWidget) -> None:  # noqa: N802
        self.addChildWidget(w)
        self.addItem(QWidgetItem(w))

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, i: int) -> Any:  # noqa: N802
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i: int) -> Any:  # noqa: N802
        return self._items.pop(i) if 0 <= i < len(self._items) else None

    def expandingDirections(self) -> Qt.Orientation:  # noqa: N802
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, w: int) -> int:  # noqa: N802
        return self._colocar(QRect(0, 0, w, 0), True)

    def setGeometry(self, r: QRect) -> None:  # noqa: N802
        super().setGeometry(r)
        self._colocar(r, False)

    def sizeHint(self) -> QSize:  # noqa: N802
        return self.minimumSize()

    def minimumSize(self) -> QSize:  # noqa: N802
        s = QSize()
        for it in self._items:
            s = s.expandedTo(it.minimumSize())
        return s

    def _colocar(self, r: QRect, solo_medir: bool) -> int:
        x, y, alto = r.x(), r.y(), 0
        for it in self._items:
            if it.widget() is not None and it.widget().isHidden():
                continue
            h = it.sizeHint()
            if x + h.width() > r.right() + 1 and alto > 0:
                x, y, alto = r.x(), y + alto + self.sep, 0
            if not solo_medir:
                it.setGeometry(QRect(QPoint(x, y), h))
            x += h.width() + self.sep
            alto = max(alto, h.height())
        return y + alto - r.y()


def _desplazable(w: QWidget, ancho: int | None = None) -> QScrollArea:
    """Una columna que se desplaza en vertical si no cabe (nunca en horizontal)."""
    sc = QScrollArea()
    sc.setWidgetResizable(True)
    sc.setFrameShape(QFrame.Shape.NoFrame)
    sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    sc.setWidget(w)
    if ancho:
        sc.setFixedWidth(ancho)
    return sc


class AsaAncho(QWidget):
    """El borde arrastrable del catálogo: entre éste y el área, una franja fina que cambia el ancho del catálogo al arrastrarla."""
    movida = Signal(int)  # el ancho que se pide para el catálogo
    soltada = Signal(int)  # el ancho con que se quedó

    def __init__(self, catalogo: QWidget) -> None:
        super().__init__()
        self.catalogo = catalogo
        self._inicio: tuple[int, int] | None = None
        self.setFixedWidth(estilo.E2)
        self.setCursor(Qt.CursorShape.SplitHCursor)
        self.setToolTip("Arrastra para cambiar el ancho del catálogo")
        self.setAccessibleName("Borde del catálogo")

    def paintEvent(self, event: Any) -> None:  # noqa: N802
        if self._inicio is None and not self.underMouse():
            return
        p = QPainter(self)
        p.setPen(QPen(QColor(estilo.ACENTO if self._inicio is not None else "#9aa9ba"), 1.5, Qt.PenStyle.SolidLine,
                      Qt.PenCapStyle.RoundCap))
        x, h = self.width() / 2, self.height()
        p.drawLine(QPointF(x, h / 2 - 12), QPointF(x, h / 2 + 12))
        p.end()

    def mousePressEvent(self, event: Any) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._inicio = (int(event.globalPosition().x()), self.catalogo.width())
            self.update()

    def mouseMoveEvent(self, event: Any) -> None:  # noqa: N802
        if self._inicio is not None:
            self.movida.emit(self._inicio[1] + int(event.globalPosition().x()) - self._inicio[0])

    def mouseReleaseEvent(self, event: Any) -> None:  # noqa: N802
        if self._inicio is not None:
            self._inicio = None
            self.update()
            self.soltada.emit(self.catalogo.width())


class _ZonaPapelera(QLabel):
    """Aviso y zona de papelera (`.trash-dropzone`): al soltar un bloque arrastrado desde el carril, lo elimina."""

    def __init__(self, lienzo: AreaBloques, parent: QWidget) -> None:
        super().__init__(parent)
        self.lienzo = lienzo
        self.setWordWrap(True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setAcceptDrops(True)
        parent.installEventFilter(self)

    def eventFilter(self, objeto: Any, evento: Any) -> bool:  # noqa: N802
        if objeto is self.parentWidget() and evento.type() == QEvent.Type.Resize:
            self.setGeometry(objeto.rect())
        return False

    def dragEnterEvent(self, event: Any) -> None:  # noqa: N802
        d = self.lienzo._datos_mime(event.mimeData())
        if d is not None and d.get("origen") is not None and d.get("grupo") == self.lienzo.grupo:
            event.setDropAction(Qt.DropAction.MoveAction)
            event.accept()

    def dropEvent(self, event: Any) -> None:  # noqa: N802
        d = self.lienzo._datos_mime(event.mimeData())
        if d is None or d.get("origen") is None or d.get("grupo") != self.lienzo.grupo:
            return
        _ARRASTRE["resuelto"] = True
        event.setDropAction(Qt.DropAction.MoveAction)
        event.accept()
        origen = tuple(d["origen"])
        if len(self.lienzo._bloques_sel) > 1 and (0,) + origen in self.lienzo._bloques_sel:
            self.lienzo.quitar_elegido()
        else:
            self.lienzo.quitar(origen)


class BarraContextual(QFrame):
    """Barra contextual inferior del carril (`.ctx-bar`): muestra pista sin selección, o controles del bloque o selección múltiple.
    Usa distribución con ajuste de línea (`FlowLayout`) para que ningún botón se recorte a media pantalla."""

    def __init__(self, lienzo: AreaBloques) -> None:
        super().__init__()
        self.lienzo = lienzo
        self.setObjectName("barraContextual")
        self.setStyleSheet(
            f"QFrame#barraContextual {{ background: {estilo.SUPERFICIE_2}; border: 0; "
            f"border-radius: {estilo.R_CONTROL}px; }}"
            f"QFrame#barraContextual QLabel#ctxTexto {{ color: #4a5b6e; font-size: 11.5px; background: transparent; border: 0; }}"
            f"QWidget#ctxBtns QPushButton {{ min-height: 23px; max-height: 25px; padding: 0 9px; border-radius: 4px; "
            f"border: 1px solid #cdd6e0; background: #f6f8fb; color: #4a5b6e; font-size: 11.5px; font-weight: 600; }}"
            "QWidget#ctxBtns QPushButton:hover:enabled { background: #e4ecf3; color: #16263a; }"
            f"QWidget#ctxBtns QPushButton[activo=\"true\"] {{ background: {estilo.ACENTO}; "
            f"border-color: {estilo.ACENTO_OSCURO}; color: #ffffff; }}"
            f"QWidget#ctxBtns QPushButton[activo=\"true\"]:hover {{ background: {estilo.ACENTO_OSCURO}; color: #ffffff; }}"
            "QWidget#ctxBtns QPushButton[peligro=\"true\"]:hover:enabled "
            "{ background: #fdecea; border-color: #e5a5a5; color: #c62828; }"
        )
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(10, 6, 10, 6)
        raiz.setSpacing(5)

        self.l_texto = QLabel(self)
        self.l_texto.setObjectName("ctxTexto")
        self.l_texto.setWordWrap(True)
        self.mensajes = QStackedLayout()
        self.mensajes.addWidget(self.l_texto)
        raiz.addLayout(self.mensajes)

        self._caja_btns = QWidget(self)
        self._caja_btns.setObjectName("ctxBtns")
        self._caja_btns.setStyleSheet("QWidget#ctxBtns { background: transparent; }")
        self._flow = FlowLayout(self._caja_btns, sep=5)
        raiz.addWidget(self._caja_btns)

        def _btn(texto: str, tip: str, peligro: bool = False) -> QPushButton:
            b = QPushButton(texto, self._caja_btns)
            b.setToolTip(tip)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            if peligro:
                b.setProperty("peligro", True)
            self._flow.addWidget(b)
            return b

        self.b_normal = _btn("Normal", "Quitar negación y flancos")
        self.b_not = _btn("NOT", "Negar el bloque seleccionado (barra superior)")
        self.b_sube = _btn("↑", "Flanco de subida")
        self.b_baja = _btn("↓", "Flanco de bajada")
        self.b_not_int = _btn("NOT señal", "Negar la señal o fórmula evaluada dentro del temporizador")
        self.b_envolver = _btn("Envolver ( … )", "Envuelve o desenvuelve en paréntesis")
        self.b_salir = _btn("Salir a raíz", "Volver a insertar fuera del paréntesis")
        self.b_quitar = _btn(termino("acciones", "eliminar"), "Eliminar la selección (Supr)", peligro=True)

        self.b_normal.clicked.connect(self.lienzo.quitar_modificadores)
        self.b_not.clicked.connect(lambda: self.lienzo.aplicar_modificador("no"))
        self.b_sube.clicked.connect(lambda: self.lienzo.aplicar_modificador("sube"))
        self.b_baja.clicked.connect(lambda: self.lienzo.aplicar_modificador("baja"))
        self.b_not_int.clicked.connect(self.lienzo.alternar_not_interior_temp)
        self.b_envolver.clicked.connect(self.lienzo.envolver_elegido)
        self.b_salir.clicked.connect(self.lienzo.salir_a_raiz)
        self.b_quitar.clicked.connect(self.lienzo.quitar_elegido)
        self.actualizar()

    @staticmethod
    def _marcar(b: QPushButton, activo: bool) -> None:
        if bool(b.property("activo")) != activo:
            b.setProperty("activo", activo)
            b.style().unpolish(b)
            b.style().polish(b)

    def _ajustar_btns(self) -> None:
        visibles = any(not b.isHidden() for b in (
            self.b_normal, self.b_not, self.b_sube, self.b_baja,
            self.b_not_int, self.b_envolver, self.b_salir, self.b_quitar,
        ))
        self._caja_btns.setVisible(visibles)
        if visibles:
            w = max(self.width() - 22, 160)
            h = max(25, self._flow.heightForWidth(w))
            self._caja_btns.setFixedHeight(h)

    def resizeEvent(self, event: Any) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._ajustar_btns()

    def actualizar(self) -> None:
        info = self.lienzo.info_seleccion()
        count = info["count"]
        en_grupo = info["en_grupo"]
        if count == 0:
            if en_grupo:
                ayuda = "Insertando dentro de ( … ) · Pulsa bloques para añadir o sal a raíz."
            elif self.lienzo.valor:
                ayuda = "Clic en un bloque para editar · Supr o arrastrar fuera para eliminar."
            else:
                ayuda = "Clic para editar · Ctrl+clic para agrupar o negar · Supr o arrastrar fuera para eliminar."
            self.l_texto.setText(ayuda)
            for b in (self.b_normal, self.b_not, self.b_sube, self.b_baja,
                      self.b_not_int, self.b_envolver, self.b_quitar):
                b.hide()
            self.b_salir.setVisible(en_grupo)
            self._ajustar_btns()
            return
        mods = info["mods"]
        puede_mod = info["puede_mod"]
        es_par = info["es_par"]
        es_temp = info["es_temp"]
        if count > 1:
            self.l_texto.setText(f"Seleccionados: {count} bloques")
        else:
            self.l_texto.setText(f"Seleccionado: {info['nombre']}")
        for b in (self.b_normal, self.b_not, self.b_sube, self.b_baja):
            b.setVisible(puede_mod)
        if puede_mod:
            self._marcar(self.b_normal, not mods)
            self._marcar(self.b_not, "no" in mods)
            self._marcar(self.b_sube, "sube" in mods)
            self._marcar(self.b_baja, "baja" in mods)
        self.b_not_int.setVisible(es_temp)
        if es_temp:
            self._marcar(self.b_not_int, bool(info.get("temp_neg_int")))
        self.b_envolver.setText("Quitar paréntesis" if es_par else "Envolver ( … )")
        self._marcar(self.b_envolver, count > 1)
        self.b_envolver.show()
        self.b_salir.setVisible(en_grupo)
        eliminar = termino("acciones", "eliminar")
        self.b_quitar.setText(f"{eliminar} ({count})" if count > 1 else eliminar)
        self.b_quitar.show()
        self._ajustar_btns()


class _MarcoCarril(QWidget):
    """Contenedor `.block-rail` con fondo de puntos `#fbfdff`, área de bloques arriba y barra contextual abajo."""

    def paintEvent(self, event: Any) -> None:  # noqa: N802
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#fbfdff"))
        p.drawTiledPixmap(self.rect(), _rejilla(), QPoint(0, 0))
        p.end()
