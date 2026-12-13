"""Componentes visuales comunes reutilizables de GRAFCET Connect 2.0 (propuesta #10, tanda T0b).

Reúne las cuatro piezas compartidas entre Consola, Variables, Propiedades, E/S, diálogos del sistema y Planos:
1. Pastilla booleana `0` / `1` con cifras tabulares (`PastillaBooleana` y `pintar_pastilla_booleana`).
2. Barra semántica de papel de variable `3,5 × 16 px` (`BarraPapel`, `pintar_barra_papel`, `pixmap_barra_papel`, `icono_barra_papel`).
3. Cabecera y pie estándar de diálogo con orden `Cancelar | Aceptar` (`CabeceraDialogo`, `PieDialogo`, `normalizar_botones_dialogo`).
4. Desplegables acotados a `300 px` con desplazamiento vertical (`acotar_desplegable`, `DesplegableAcotado`).
"""
from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QAction, QActionGroup, QColor, QIcon, QPainter, QPaintEvent, QPen, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QProxyStyle,
    QPushButton,
    QSizePolicy,
    QStyle,
    QStyleOptionComboBox,
    QStyleOptionMenuItem,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from shiboken6 import isValid

from . import estilo
from .estilo import boton_icono


# -- 1. Pastilla booleana 0 / 1 ------------------------------------------------------------------------------------

def colores_pastilla_booleana(valor: bool | int) -> tuple[str, str, str]:
    """Devuelve `(fondo, borde, texto)` para el estado booleano `0` o `1`."""
    if bool(valor):
        return estilo.BOOL_1_FONDO, estilo.BOOL_1_BORDE, estilo.BOOL_1_TEXTO
    return estilo.BOOL_0_FONDO, estilo.BOOL_0_BORDE, estilo.BOOL_0_TEXTO


def pintar_pastilla_booleana(
    pintor: QPainter,
    rect: QRect | QRectF,
    valor: bool | int,
    *,
    ancho_min: float = 24.0,
    alto: float = 20.0,
    px_fuente: int = 12,
) -> QRectF:
    """Dibuja una pastilla booleana `0` o `1` centrada dentro de `rect` y devuelve la caja pintada."""
    activo = bool(valor)
    fondo, borde, tinta = colores_pastilla_booleana(activo)
    r = QRectF(rect)
    h = min(alto, max(14.0, r.height()))
    w = min(max(ancho_min, h + 4.0), max(ancho_min, r.width()))
    if r.width() < w:
        w = max(14.0, r.width())
    caja = QRectF(
        r.left() + (r.width() - w) / 2.0,
        r.top() + (r.height() - h) / 2.0,
        w,
        h,
    ).adjusted(0.5, 0.5, -0.5, -0.5)
    radio = caja.height() / 2.0

    pintor.save()
    pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
    pintor.setPen(QPen(QColor(borde), 1.0))
    pintor.setBrush(QColor(fondo))
    pintor.drawRoundedRect(caja, radio, radio)
    pintor.setFont(estilo.fuente_tabular(px=px_fuente, negrita=True))
    pintor.setPen(QColor(tinta))
    pintor.drawText(caja, int(Qt.AlignmentFlag.AlignCenter), "1" if activo else "0")
    pintor.restore()
    return caja


class PastillaBooleana(QWidget):
    """Indicador compacto en cápsula que muestra `0` o `1` con cifras tabulares."""

    def __init__(self, valor: bool | int = False, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._valor = bool(valor)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._actualizar_accesibilidad()

    @property
    def valor(self) -> bool:
        return self._valor

    def texto(self) -> str:
        return "1" if self._valor else "0"

    def poner_valor(self, valor: bool | int) -> None:
        nuevo = bool(valor)
        if nuevo != self._valor:
            self._valor = nuevo
            self._actualizar_accesibilidad()
            self.update()

    def _actualizar_accesibilidad(self) -> None:
        self.setAccessibleDescription(self.texto())

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(26, 20)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return QSize(24, 20)

    def paintEvent(self, evento: QPaintEvent) -> None:  # noqa: N802
        del evento
        p = QPainter(self)
        pintar_pastilla_booleana(p, self.rect(), self._valor)
        p.end()


# -- 2. Barra semántica de papel de variable (3,5 × 16 px) ---------------------------------------------------------

def pintar_barra_papel(
    pintor: QPainter,
    x: float,
    centro_y: float,
    papel: str | None,
    *,
    ancho: float = estilo.BARRA_PAPEL_ANCHO,
    alto: float = estilo.BARRA_PAPEL_ALTO,
    radio: float = estilo.BARRA_PAPEL_RADIO,
) -> QRectF:
    """Dibuja la barra vertical `3,5 × 16 px` del papel de una variable centrada en `centro_y`."""
    caja = QRectF(float(x), float(centro_y) - alto / 2.0, ancho, alto)
    pintor.save()
    pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
    pintor.setPen(Qt.PenStyle.NoPen)
    pintor.setBrush(QColor(estilo.color_papel_variable(papel)))
    pintor.drawRoundedRect(caja, radio, radio)
    pintor.restore()
    return caja


def pixmap_barra_papel(
    papel: str | None,
    *,
    ancho: float = estilo.BARRA_PAPEL_ANCHO,
    alto: float = estilo.BARRA_PAPEL_ALTO,
    margen_h: int = 2,
) -> QPixmap:
    """Genera un `QPixmap` nítido a 2× con la barra de papel de variable."""
    w_logico = max(6, int(round(ancho + 2 * margen_h)))
    h_logico = max(18, int(round(alto + 2)))
    pm = QPixmap(w_logico * 2, h_logico * 2)
    pm.setDevicePixelRatio(2)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    pintar_barra_papel(p, (w_logico - ancho) / 2.0, h_logico / 2.0, papel, ancho=ancho, alto=alto)
    p.end()
    return pm


def icono_barra_papel(papel: str | None) -> QIcon:
    """Icono reutilizable con la barra `3,5 × 16 px` para celdas de tabla o listas."""
    return QIcon(pixmap_barra_papel(papel))


class BarraPapel(QWidget):
    """Widget ligero que pinta la barra vertical `3,5 × 16 px` del papel de una variable."""

    def __init__(self, papel: str | None = "input", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._papel = estilo.clave_papel_variable(papel)
        self.setFixedSize(6, 18)

    @property
    def papel(self) -> str:
        return self._papel

    def color(self) -> str:
        return estilo.color_papel_variable(self._papel)

    def poner_papel(self, papel: str | None) -> None:
        nuevo = estilo.clave_papel_variable(papel)
        if nuevo != self._papel:
            self._papel = nuevo
            self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(6, 18)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return QSize(6, 18)

    def paintEvent(self, evento: QPaintEvent) -> None:  # noqa: N802
        del evento
        p = QPainter(self)
        pintar_barra_papel(p, (self.width() - estilo.BARRA_PAPEL_ANCHO) / 2.0, self.height() / 2.0, self._papel)
        p.end()


# -- 3. Cabecera y pie estándar de diálogo (Cancelar | Aceptar) ----------------------------------------------------

def hoja_componentes_dialogo() -> str:
    """Reglas QSS para la cabecera y el pie estándar de diálogo."""
    return (
        f"QFrame#cabeceraDialogoComun {{ background:{estilo.SUPERFICIE}; border:0;"
        f" border-bottom:1px solid {estilo.DIVISOR_PANEL}; }}"
        f"QLabel#tituloDialogoComun {{ font-family:{estilo.FAMILIA_TITULO}; font-size:{estilo.T_SECCION}px;"
        f" font-weight:700; color:{estilo.TINTA}; background:transparent; border:0; }}"
        f"QLabel#subtituloDialogoComun {{ font-size:{estilo.T_PEQUENA}px; color:{estilo.TINTA_2};"
        f" background:transparent; border:0; }}"
        f"QToolButton#cerrarDialogoComun {{ border:1px solid transparent; border-radius:{estilo.R_CONTROL}px;"
        f" background:transparent; padding:2px; }}"
        f"QToolButton#cerrarDialogoComun:hover {{ background:{estilo.HOVER}; }}"
        f"QFrame#pieDialogoComun {{ background:{estilo.SUPERFICIE_PIE_DIALOGO}; border:0;"
        f" border-top:1px solid {estilo.DIVISOR_PANEL}; }}"
        f"QLabel#ayudaPieDialogoComun {{ font-size:{estilo.T_PEQUENA}px; color:{estilo.TINTA_3};"
        f" background:transparent; border:0; }}"
        f"QPushButton[pieDialogo=\"true\"] {{ min-height:{estilo.ALTO_ESTANDAR - 2}px;"
        f" max-height:{estilo.ALTO_ESTANDAR - 2}px; border-radius:{estilo.R_CONTROL}px; padding:0 14px; }}"
        f"QPushButton[pieDialogo=\"true\"][tecl=\"true\"]:focus {{ min-height:{estilo.ALTO_ESTANDAR - 4}px;"
        f" max-height:{estilo.ALTO_ESTANDAR - 4}px; padding:0 13px; }}"
    )


class _BarraAcentoCabecera(QWidget):
    """Barra vertical petróleo en la cabecera estándar de diálogo."""

    def __init__(self, color: str = estilo.PRIMARIO, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._color = color
        self.setFixedSize(6, 18)

    def paintEvent(self, evento: QPaintEvent) -> None:  # noqa: N802
        del evento
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self._color))
        caja = QRectF((self.width() - estilo.BARRA_PAPEL_ANCHO) / 2.0, (self.height() - 16.0) / 2.0,
                      estilo.BARRA_PAPEL_ANCHO, 16.0)
        p.drawRoundedRect(caja, estilo.BARRA_PAPEL_RADIO, estilo.BARRA_PAPEL_RADIO)
        p.end()


class CabeceraDialogo(QFrame):
    """Cabecera limpia de diálogo con barra de acento, título, subtítulo opcional y botón de cierre opcional."""

    cerrar_pedido = Signal()

    def __init__(
        self,
        titulo: str,
        parent: QWidget | None = None,
        *,
        subtitulo: str = "",
        mostrar_cerrar: bool = False,
        barra_acento: bool = True,
        color_acento: str = estilo.PRIMARIO,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("cabeceraDialogoComun")
        self.setStyleSheet(hoja_componentes_dialogo())

        fila = QHBoxLayout(self)
        fila.setContentsMargins(16, 10, 14, 10)
        fila.setSpacing(8)

        self.barra: QWidget | None = None
        if barra_acento:
            self.barra = _BarraAcentoCabecera(color_acento, self)
            fila.addWidget(self.barra, 0, Qt.AlignmentFlag.AlignVCenter)

        textos = QVBoxLayout()
        textos.setContentsMargins(0, 0, 0, 0)
        textos.setSpacing(2)
        self.etiqueta_titulo = QLabel(titulo, self)
        self.etiqueta_titulo.setObjectName("tituloDialogoComun")
        textos.addWidget(self.etiqueta_titulo)

        self.etiqueta_subtitulo = QLabel(subtitulo, self)
        self.etiqueta_subtitulo.setObjectName("subtituloDialogoComun")
        self.etiqueta_subtitulo.setWordWrap(True)
        self.etiqueta_subtitulo.setVisible(bool(subtitulo))
        textos.addWidget(self.etiqueta_subtitulo)
        fila.addLayout(textos, 1)

        self.boton_cerrar: QToolButton | None = None
        if mostrar_cerrar:
            cerrar = QToolButton(self)
            cerrar.setObjectName("cerrarDialogoComun")
            cerrar.setIcon(estilo.icono("cerrar", estilo.TINTA_2, tam=18))
            cerrar.setIconSize(QSize(18, 18))
            cerrar.setFixedSize(28, 28)
            cerrar.setToolTip("Cerrar")
            cerrar.setAccessibleName("Cerrar")
            cerrar.clicked.connect(self.cerrar_pedido.emit)
            fila.addWidget(cerrar, 0, Qt.AlignmentFlag.AlignVCenter)
            self.boton_cerrar = cerrar

    def poner_titulo(self, titulo: str) -> None:
        self.etiqueta_titulo.setText(titulo)

    def poner_subtitulo(self, subtitulo: str) -> None:
        self.etiqueta_subtitulo.setText(subtitulo)
        self.etiqueta_subtitulo.setVisible(bool(subtitulo))


def _estilizar_boton_pie(boton: QPushButton, *, primario: bool = False, alto: int = estilo.ALTO_ESTANDAR) -> None:
    boton.setMinimumHeight(alto)
    boton.setFixedHeight(alto)
    boton.setMinimumWidth(max(88, boton.sizeHint().width() + 8))
    estilo.poner(boton, primario=primario, pieDialogo=(alto == estilo.ALTO_ESTANDAR))
    if alto != estilo.ALTO_ESTANDAR:
        boton.setStyleSheet(
            f"min-height:{max(16, alto - 2)}px; max-height:{max(16, alto - 2)}px; border-radius:{estilo.R_CONTROL}px;"
        )


class PieDialogo(QFrame):
    """Pie estándar de diálogo con ayuda opcional a la izquierda y `Cancelar | Aceptar` o solo `Cerrar`."""

    aceptado = Signal()
    rechazado = Signal()

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        texto_aceptar: str = "Aceptar",
        texto_cancelar: str = "Cancelar",
        mostrar_cancelar: bool = True,
        solo_cerrar: bool = False,
        texto_ayuda: str = "",
        alto_botones: int = estilo.ALTO_ESTANDAR,
    ) -> None:
        super().__init__(parent)
        self._solo_cerrar = bool(solo_cerrar)
        self.setObjectName("pieDialogoComun")
        self.setStyleSheet(hoja_componentes_dialogo())

        self._fila = QHBoxLayout(self)
        self._fila.setContentsMargins(16, 10, 16, 10)
        self._fila.setSpacing(10)

        self._zona_izquierda = QHBoxLayout()
        self._zona_izquierda.setContentsMargins(0, 0, 0, 0)
        self._zona_izquierda.setSpacing(8)
        self.etiqueta_ayuda = QLabel(texto_ayuda, self)
        self.etiqueta_ayuda.setObjectName("ayudaPieDialogoComun")
        self.etiqueta_ayuda.setVisible(bool(texto_ayuda))
        self._zona_izquierda.addWidget(self.etiqueta_ayuda)
        self._fila.addLayout(self._zona_izquierda)
        self._fila.addStretch(1)

        self.boton_cancelar = QPushButton(texto_cancelar, self)
        self.boton_cancelar.setAutoDefault(False)
        self.boton_cancelar.setDefault(False)
        _estilizar_boton_pie(self.boton_cancelar, primario=False, alto=alto_botones)
        self.boton_cancelar.setVisible(mostrar_cancelar and not self._solo_cerrar)
        self.boton_cancelar.clicked.connect(self.rechazado.emit)
        self._fila.addWidget(self.boton_cancelar)

        rotulo_final = "Cerrar" if (self._solo_cerrar and texto_aceptar == "Aceptar") else texto_aceptar
        self.boton_aceptar = QPushButton(rotulo_final, self)
        self.boton_aceptar.setDefault(not self._solo_cerrar)
        self.boton_aceptar.setAutoDefault(not self._solo_cerrar)
        _estilizar_boton_pie(self.boton_aceptar, primario=not self._solo_cerrar, alto=alto_botones)
        self.boton_aceptar.clicked.connect(self.aceptado.emit)
        self._fila.addWidget(self.boton_aceptar)

    def poner_ayuda(self, texto: str) -> None:
        self.etiqueta_ayuda.setText(texto)
        self.etiqueta_ayuda.setVisible(bool(texto))

    def agregar_izquierda(self, widget: QWidget) -> None:
        """Añade un control auxiliar en el extremo izquierdo del pie (por ejemplo, «Probar conexión»)."""
        self._zona_izquierda.addWidget(widget)

    def agregar_antes_aceptar(self, widget: QWidget) -> None:
        """Añade un botón secundario inmediatamente antes del botón de aceptar."""
        indice = self._fila.indexOf(self.boton_aceptar)
        self._fila.insertWidget(indice, widget)

    def conectar(self, dialogo: QDialog) -> PieDialogo:
        """Conecta `aceptado` y `rechazado` a `dialogo.accept` y `dialogo.reject`."""
        self.aceptado.connect(dialogo.accept)
        self.rechazado.connect(dialogo.reject)
        return self


def normalizar_botones_dialogo(
    caja: QDialogButtonBox,
    *,
    texto_aceptar: str | None = "Aceptar",
    texto_cancelar: str | None = "Cancelar",
    alto_botones: int = estilo.ALTO_ESTANDAR,
) -> tuple[QPushButton | None, QPushButton | None]:
    """Aplica textos en español, altura `32 px`, acento primario y orden visual `Cancelar | Aceptar` a un `QDialogButtonBox`."""
    aceptar: QPushButton | None = None
    cancelar: QPushButton | None = None
    otros: list[QPushButton] = []

    for boton in caja.buttons():
        if not isinstance(boton, QPushButton):
            continue
        rol = caja.buttonRole(boton)
        if rol == QDialogButtonBox.ButtonRole.AcceptRole and aceptar is None:
            aceptar = boton
        elif rol == QDialogButtonBox.ButtonRole.RejectRole and cancelar is None:
            cancelar = boton
        else:
            otros.append(boton)

    if cancelar is not None:
        if texto_cancelar is not None:
            cancelar.setText(texto_cancelar)
        cancelar.setDefault(False)
        cancelar.setAutoDefault(False)
        _estilizar_boton_pie(cancelar, primario=False, alto=alto_botones)

    if aceptar is not None:
        if texto_aceptar is not None:
            aceptar.setText(texto_aceptar)
        aceptar.setDefault(True)
        aceptar.setAutoDefault(True)
        _estilizar_boton_pie(aceptar, primario=True, alto=alto_botones)

    for boton in otros:
        _estilizar_boton_pie(boton, primario=False, alto=alto_botones)

    lay = caja.layout()
    if isinstance(lay, QHBoxLayout) and aceptar is not None and cancelar is not None:
        # En Windows `WinLayout` coloca `Aceptar` a la izquierda; reordenamos el layout a `... | Cancelar | Aceptar`.
        while lay.count():
            lay.takeAt(0)
        for boton in otros:
            lay.addWidget(boton)
        lay.addStretch(1)
        lay.addWidget(cancelar)
        lay.addWidget(aceptar)
        lay.activate()

    return cancelar, aceptar


# -- 4. Desplegables acotados a 300 px -----------------------------------------------------------------------------

class _FiltroDesplegableAcotado(QObject):
    """Asegura que tanto la vista como su contenedor emergente respeten `max_alto` al abrirse."""

    def __init__(self, vista: QAbstractItemView, max_alto: int) -> None:
        super().__init__(vista)
        self._vista = vista
        self.max_alto = max_alto

    def aplicar(self) -> None:
        if not isValid(self._vista):  # (Qt puede sustituir la vista interna de un QComboBox al aplicar la hoja global)
            return
        self._vista.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self._vista.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._vista.setMaximumHeight(self.max_alto)
        contenedor = self._vista.parentWidget()
        if contenedor is not None and contenedor is not self._vista.window():
            contenedor.setMaximumHeight(self.max_alto + 2)
        ventana = self._vista.window()
        if ventana is not None and ventana.windowFlags() & Qt.WindowType.Popup:
            ventana.setMinimumHeight(0)
            ventana.setMaximumHeight(self.max_alto + 2)
            if ventana.height() > self.max_alto + 2:
                ventana.resize(ventana.width(), self.max_alto + 2)

    def eventFilter(self, vigilado: QObject, evento: QEvent) -> bool:  # noqa: N802
        del vigilado
        if evento.type() in (QEvent.Type.Show, QEvent.Type.PolishRequest, QEvent.Type.LayoutRequest):
            self.aplicar()
        return False


def acotar_desplegable(
    control: QComboBox | QAbstractItemView,
    max_alto: int = estilo.ALTO_MAX_DESPLEGABLE,
) -> QComboBox | QAbstractItemView:
    """Limita la altura desplegada de un `QComboBox` o `QAbstractItemView` a `max_alto` px (`300 px`) con barra vertical."""
    alto = max(80, int(max_alto))
    if isinstance(control, QComboBox):
        alto_fila = max(24, estilo.ALTO_FILA or 30)
        control.setMaxVisibleItems(max(3, (alto - 4) // alto_fila))
        opcion = QStyleOptionComboBox()
        control.initStyleOption(opcion)
        if (control.style().styleHint(QStyle.StyleHint.SH_ComboBox_Popup, opcion, control)
                and "combobox-popup" not in control.styleSheet()):
            hoja = control.styleSheet()
            regla = "QComboBox { combobox-popup:0; }"
            control.setStyleSheet(f"{hoja}\n{regla}" if hoja else regla)
        vista = control.view()
    else:
        vista = control

    vista.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    vista.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    vista.setMaximumHeight(alto)

    filtro = getattr(vista, "_filtro_acotado_gc", None)
    if isinstance(filtro, _FiltroDesplegableAcotado):
        filtro.max_alto = alto
        filtro.aplicar()
    else:
        filtro = _FiltroDesplegableAcotado(vista, alto)
        setattr(vista, "_filtro_acotado_gc", filtro)
        vista.installEventFilter(filtro)
        filtro.aplicar()
    return control


def colocar_desplegable(
    control: QWidget,
    marco: QWidget | None,
    ancho: int | None = None,
    zona: QRect | None = None,
) -> None:
    """Coloca el popup pegado a su caja: debajo si cabe en la zona, si no encima, o en el lado con más hueco."""
    if marco is None or not marco.isWindow():
        return
    origen = control.mapToGlobal(QPoint(0, 0))
    if zona is None or zona.isEmpty():
        pantalla = control.screen() or QApplication.screenAt(origen) or QApplication.primaryScreen()
        if pantalla is None:
            return
        disponible = pantalla.availableGeometry()
    else:
        disponible = QRect(zona)
    ancho_final = min(int(ancho) if ancho is not None else marco.width(), disponible.width())
    alto_deseado = marco.height()
    caja_top = origen.y()
    caja_abajo = caja_top + control.height()
    hueco_abajo = disponible.bottom() - caja_abajo + 1
    hueco_arriba = caja_top - disponible.top()
    if alto_deseado <= hueco_abajo:
        alto = alto_deseado
        y = caja_abajo
    elif alto_deseado <= hueco_arriba:
        alto = alto_deseado
        y = caja_top - alto
    elif hueco_abajo >= hueco_arriba:
        alto = max(1, hueco_abajo)
        y = caja_abajo
    else:
        alto = max(1, hueco_arriba)
        y = caja_top - alto
    if alto < marco.height():
        if isinstance(control, QComboBox):
            filtro = getattr(control.view(), "_filtro_acotado_gc", None)
            if isinstance(filtro, _FiltroDesplegableAcotado):
                filtro.max_alto = max(1, alto - 2)
        marco.setFixedHeight(alto)
        if marco.layout() is not None:
            marco.layout().activate()
    if marco.width() != ancho_final:
        marco.resize(ancho_final, marco.height())
    x = max(disponible.left(), min(origen.x(), disponible.right() - ancho_final + 1))
    marco.move(x, y)


class DesplegableAcotado(QComboBox):
    """`QComboBox` cuya lista desplegable nunca supera `max_alto` (`300 px`) y activa scroll vertical."""

    def __init__(self, parent: QWidget | None = None, *, max_alto: int = estilo.ALTO_MAX_DESPLEGABLE) -> None:
        super().__init__(parent)
        self._max_alto = max(80, int(max_alto))
        acotar_desplegable(self, self._max_alto)

    @property
    def max_alto_desplegable(self) -> int:
        return self._max_alto

    def poner_max_alto_desplegable(self, max_alto: int) -> None:
        self._max_alto = max(80, int(max_alto))
        acotar_desplegable(self, self._max_alto)

    def showPopup(self) -> None:  # noqa: N802
        acotar_desplegable(self, self._max_alto)
        super().showPopup()
        filtro = getattr(self.view(), "_filtro_acotado_gc", None)
        if isinstance(filtro, _FiltroDesplegableAcotado):
            filtro.aplicar()


# -- 5. Menús unificados con marcas ● (exclusiva) / ✓ (casilla) y secciones coherentes -------------------------------

class _EstiloMenuGrafcet(QProxyStyle):
    """Fija iconos uniformes y altura mínima de fila en `MenuGrafcet`."""

    def __init__(self, tam_icono: int) -> None:
        super().__init__()
        self._tam_icono = max(14, int(tam_icono))

    def pixelMetric(self, metrica, opcion=None, widget=None) -> int:  # noqa: N802
        if metrica == QStyle.PixelMetric.PM_SmallIconSize:
            return self._tam_icono
        return super().pixelMetric(metrica, opcion, widget)

    def sizeFromContents(self, tipo, opcion, tamano, widget=None):  # noqa: N802
        medida = super().sizeFromContents(tipo, opcion, tamano, widget)
        if (
            tipo == QStyle.ContentsType.CT_MenuItem
            and isinstance(opcion, QStyleOptionMenuItem)
            and opcion.menuItemType != QStyleOptionMenuItem.MenuItemType.Separator
            and not medida.isEmpty()
            and medida.height() < estilo.ALTO_ESTANDAR
        ):
            medida.setHeight(estilo.ALTO_ESTANDAR)
        return medida


def es_accion_exclusiva(accion: QAction) -> bool:
    """Indica si una acción representa elección exclusiva (●) frente a casilla (✓)."""
    grupo = accion.actionGroup()
    if grupo is not None and grupo.isExclusive():
        return True
    return bool(accion.property("exclusiva"))


class MenuGrafcet(QMenu):
    """Menú común con una sola marca uniforme (● exclusiva / ✓ casilla) y secciones homogéneas de iconos."""

    def __init__(
        self,
        titulo: str | QWidget | None = None,
        parent: QWidget | None = None,
        *,
        tam_icono: int = estilo.ICONO_MENU,
        normalizar_iconos: bool = True,
    ) -> None:
        if isinstance(titulo, QWidget) and parent is None:
            super().__init__(titulo)
        elif isinstance(titulo, str):
            super().__init__(titulo, parent)
        else:
            super().__init__(parent)
        self._tam_icono = max(14, int(tam_icono))
        self._normalizar_iconos = bool(normalizar_iconos)
        self._estilo_proxy = _EstiloMenuGrafcet(self._tam_icono)
        self._estilo_proxy.setParent(self)
        self.setStyle(self._estilo_proxy)
        pad_v = max(4, (estilo.ALTO_ESTANDAR - self._tam_icono) // 2)
        self.setStyleSheet(
            f"QMenu {{ background:{estilo.SUPERFICIE}; border:1px solid {estilo.BORDE_CONTROL}; padding:4px; outline:0; }}"
            f"QMenu::item {{ padding:{pad_v}px 28px {pad_v}px 28px; border-radius:{estilo.R_S}px; }}"
            f"QMenu::item:selected {{ background:{estilo.ACENTO_SUAVE}; color:{estilo.TINTA}; }}"
            f"QMenu::item:disabled {{ color:{estilo.DESHABILITADO}; }}"
            "QMenu::indicator { image:none; width:16px; height:16px; border:0; background:transparent; }"
            f"QMenu::icon {{ left:6px; }}"
            f"QMenu::separator {{ height:1px; background:{estilo.BORDE}; margin:4px 8px; }}"
        )
        self.aboutToShow.connect(self.normalizar_secciones)

    @staticmethod
    def marcar_exclusiva(accion: QAction, exclusiva: bool = True) -> QAction:
        accion.setCheckable(True)
        accion.setProperty("exclusiva", bool(exclusiva))
        return accion

    def agregar_grupo_exclusivo(self, opciones) -> QActionGroup:
        """Añade opciones excluyentes (marcadas con ●) dentro de un `QActionGroup` exclusivo."""
        grupo = QActionGroup(self)
        grupo.setExclusive(True)
        for texto, slot, marcada in opciones:
            accion = self.addAction(texto, slot)
            accion.setCheckable(True)
            accion.setChecked(bool(marcada))
            grupo.addAction(accion)
        return grupo

    def _secciones_visibles(self) -> list[list[QAction]]:
        secciones: list[list[QAction]] = [[]]
        for accion in self.actions():
            if not accion.isVisible():
                continue
            if accion.isSeparator():
                if secciones[-1]:
                    secciones.append([])
                continue
            secciones[-1].append(accion)
        return [sec for sec in secciones if sec]

    def normalizar_secciones(self) -> None:
        """Muestra iconos en una sección entera o en ninguna, conservando los de las barras."""
        if not self._normalizar_iconos:
            return
        for seccion in self._secciones_visibles():
            todas_con_icono = all(not a.icon().isNull() for a in seccion)
            for accion in seccion:
                accion.setIconVisibleInMenu(todas_con_icono)

    def secciones_iconos_uniformes(self) -> bool:
        """Comprueba que en cada sección visible todas las acciones muestren icono o ninguna."""
        for seccion in self._secciones_visibles():
            visibles = {
                not a.icon().isNull() and a.isIconVisibleInMenu()
                for a in seccion
            }
            if len(visibles) > 1:
                return False
        return True

    def paintEvent(self, evento: QPaintEvent) -> None:  # noqa: N802
        super().paintEvent(evento)
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
        for accion in self.actions():
            if not accion.isVisible() or accion.isSeparator():
                continue
            if not (accion.isCheckable() and accion.isChecked()):
                continue
            rect = self.actionGeometry(accion)
            if rect.isEmpty():
                continue
            color = QColor(estilo.ACENTO if accion.isEnabled() else estilo.DESHABILITADO)
            tiene_icono = not accion.icon().isNull() and accion.isIconVisibleInMenu()
            cx = float(rect.right() - 14) if tiene_icono else float(rect.left() + 14)
            cy = float(rect.center().y())
            if es_accion_exclusiva(accion):
                pintor.setPen(Qt.PenStyle.NoPen)
                pintor.setBrush(color)
                pintor.drawEllipse(QPointF(cx, cy), 4.0, 4.0)
            else:
                pintor.setPen(
                    QPen(color, 1.9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
                )
                pintor.setBrush(Qt.BrushStyle.NoBrush)
                pintor.drawPolyline([
                    QPointF(cx - 4.5, cy),
                    QPointF(cx - 1.2, cy + 3.5),
                    QPointF(cx + 4.8, cy - 3.8),
                ])
        pintor.end()
