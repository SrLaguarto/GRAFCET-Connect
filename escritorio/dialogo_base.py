"""Base común de diálogos y envoltorios compatibles con los parches de prueba de Qt."""
from __future__ import annotations

from typing import Any, Sequence

from PySide6.QtCore import QEvent, QSize, Qt
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFrame,
    QInputDialog,
    QMessageBox,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from . import estilo
from .componentes_comunes import CabeceraDialogo, PieDialogo, acotar_desplegable
from .estilo_dialogos import aplicar_escala_dialogo, instalar_dialogos_qt


def _area_disponible(dialogo: QWidget) -> tuple[Any, QWidget | None]:
    padre = dialogo.parentWidget()
    madre = padre.window() if padre is not None else None
    app = QApplication.instance()
    pantalla = None
    if madre is not None:
        pantalla = madre.screen()
    if pantalla is None:
        pantalla = dialogo.screen()
    if pantalla is None and app is not None:
        pantalla = app.primaryScreen()
    if pantalla is None:
        return None, madre
    return pantalla.availableGeometry(), madre


ZONA_MINIMA = (420, 300)  # por debajo (ventana principal diminuta) el diálogo usa la pantalla, centrado en la ventana


def _zona_ventana(disp: Any, madre: QWidget | None, margen: int) -> tuple[Any, int]:
    """Decisión del responsable (27-nov): ningún diálogo ni ventana sale de la ventana principal. Devuelve la zona (la
    ventana madre dentro de la pantalla, menos `margen` repartido a los dos lados) y el margen que aún falta restar."""
    if disp is None or madre is None or not madre.isVisible():
        return disp, margen
    medio = margen // 2
    zona = madre.frameGeometry().intersected(disp).adjusted(medio, medio, -medio, -medio)
    if zona.width() < ZONA_MINIMA[0] or zona.height() < ZONA_MINIMA[1]:
        return disp, margen
    return zona, 0


def ajustar_a_pantalla(
    dialogo: QWidget,
    preferido: QSize | tuple[int, int] | None = None,
    *,
    margen: int = 32,
) -> QSize:
    """Acota `dialogo` a la ventana principal (decisión del 27-nov: nada sale de ella), dentro de la pantalla y menos
    `margen`, y lo centra en ella. Si la ventana es diminuta, usa la pantalla. (El nombre se conserva por compatibilidad.)"""
    disp, madre = _area_disponible(dialogo)
    disp, margen = _zona_ventana(disp, madre, margen)
    lay = dialogo.layout()
    if lay is not None:
        lay.invalidate()
        lay.activate()

    hint = dialogo.sizeHint()
    min_hint = dialogo.minimumSizeHint()
    if isinstance(preferido, tuple):
        w_pref, h_pref = int(preferido[0]), int(preferido[1])
    elif isinstance(preferido, QSize):
        w_pref, h_pref = preferido.width(), preferido.height()
    else:
        w_pref, h_pref = hint.width(), hint.height()

    w_deseado = max(w_pref, min_hint.width(), 1)
    h_deseado = max(h_pref, min_hint.height(), 1)

    if disp is None:
        dialogo.resize(w_deseado, h_deseado)
        return QSize(w_deseado, h_deseado)

    max_w = max(200, disp.width() - margen)
    max_h = max(160, disp.height() - margen)
    if dialogo.minimumWidth() > max_w:
        dialogo.setMinimumWidth(max_w)
    if dialogo.minimumHeight() > max_h:
        dialogo.setMinimumHeight(max_h)
    dialogo.setMaximumSize(max_w, max_h)

    w = max(min(min_hint.width(), max_w), min(w_deseado, max_w))
    h = max(min(min_hint.height(), max_h), min(h_deseado, max_h))
    dialogo.resize(w, h)

    if madre is not None and madre.isVisible():
        centro = madre.frameGeometry().center()
    else:
        centro = disp.center()
    x = max(disp.left(), min(centro.x() - w // 2, disp.right() - w + 1))
    y = max(disp.top(), min(centro.y() - h // 2, disp.bottom() - h + 1))
    dialogo.move(x, y)
    return QSize(w, h)


class _ScrollContenidoDialogo(QScrollArea):
    """Área central desplazable solo en vertical cuando el contenido supera la pantalla."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def sizeHint(self) -> QSize:  # noqa: N802
        contenido = self.widget()
        if contenido is None:
            return super().sizeHint()
        return contenido.sizeHint()

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        contenido = self.widget()
        if contenido is None:
            return super().minimumSizeHint()
        min_w = max(contenido.minimumSizeHint().width(), contenido.minimumWidth())
        return QSize(min_w, min(80, max(1, contenido.sizeHint().height())))


class DialogoBase(QDialog):
    """Plantilla estándar de diálogo: cabecera común, cuerpo en scroll vertical y pie a sangre."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        titulo: str = "",
        subtitulo: str = "",
        texto_aceptar: str = "Aceptar",
        texto_cancelar: str = "Cancelar",
        mostrar_cancelar: bool = True,
        solo_cerrar: bool = False,
        mostrar_cerrar_cabecera: bool = False,
        barra_acento: bool = True,
        color_acento: str = estilo.PRIMARIO,
        texto_ayuda_pie: str = "",
        margen_contenido: int | tuple[int, int, int, int] = estilo.E6,
        espaciado: int = estilo.E3,
        preferido: QSize | tuple[int, int] | None = None,
    ) -> None:
        super().__init__(parent)
        if mostrar_cerrar_cabecera:
            titulo_nativo = Qt.WindowType.CustomizeWindowHint | Qt.WindowType.WindowTitleHint
            cierre_nativo = Qt.WindowType.WindowSystemMenuHint | Qt.WindowType.WindowCloseButtonHint
            self.setWindowFlags((self.windowFlags() | titulo_nativo) & ~cierre_nativo)
        self._preferido = preferido
        self._ajustado_inicial = False
        self.setWindowTitle(titulo or "GRAFCET Connect")
        self._construir_estructura(
            titulo=titulo or "GRAFCET Connect",
            subtitulo=subtitulo,
            texto_aceptar=texto_aceptar,
            texto_cancelar=texto_cancelar,
            mostrar_cancelar=mostrar_cancelar,
            solo_cerrar=solo_cerrar,
            mostrar_cerrar_cabecera=mostrar_cerrar_cabecera,
            barra_acento=barra_acento,
            color_acento=color_acento,
            texto_ayuda_pie=texto_ayuda_pie,
            margen_contenido=margen_contenido,
            espaciado=espaciado,
        )
        self.setStyleSheet(
            f"QWidget#cuerpoDialogoBase {{ background:{estilo.FONDO}; border:0; }}"
        )
        aplicar_escala_dialogo(self)
        if preferido is not None:
            self.ajustar_tamano(preferido)

    def _construir_estructura(
        self,
        *,
        titulo: str,
        subtitulo: str,
        texto_aceptar: str,
        texto_cancelar: str,
        mostrar_cancelar: bool,
        solo_cerrar: bool,
        mostrar_cerrar_cabecera: bool,
        barra_acento: bool,
        color_acento: str,
        texto_ayuda_pie: str,
        margen_contenido: int | tuple[int, int, int, int],
        espaciado: int,
    ) -> None:
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)

        self.cabecera = CabeceraDialogo(
            titulo,
            self,
            subtitulo=subtitulo,
            mostrar_cerrar=mostrar_cerrar_cabecera,
            barra_acento=barra_acento,
            color_acento=color_acento,
        )
        self.cabecera.cerrar_pedido.connect(self.reject)
        raiz.addWidget(self.cabecera)

        self.area_scroll = _ScrollContenidoDialogo(self)
        self.contenedor_contenido = QWidget(self.area_scroll)
        self.contenedor_contenido.setObjectName("cuerpoDialogoBase")
        self.cuerpo = QVBoxLayout(self.contenedor_contenido)
        if isinstance(margen_contenido, tuple):
            self.cuerpo.setContentsMargins(*margen_contenido)
        else:
            m = int(margen_contenido)
            self.cuerpo.setContentsMargins(m, m, m, m)
        self.cuerpo.setSpacing(int(espaciado))
        self.area_scroll.setWidget(self.contenedor_contenido)
        raiz.addWidget(self.area_scroll, 1)

        self.pie = PieDialogo(
            self,
            texto_aceptar=texto_aceptar,
            texto_cancelar=texto_cancelar,
            mostrar_cancelar=mostrar_cancelar,
            solo_cerrar=solo_cerrar,
            texto_ayuda=texto_ayuda_pie,
        ).conectar(self)
        raiz.addWidget(self.pie)

    def ajustar_tamano(self, preferido: QSize | tuple[int, int] | None = None) -> QSize:
        """Ajusta el tamaño del diálogo respetando la pantalla disponible."""
        objetivo = self._preferido if preferido is None else preferido
        return ajustar_a_pantalla(self, objetivo)

    def poner_titulo(self, titulo: str) -> None:
        self.setWindowTitle(titulo)
        self.cabecera.poner_titulo(titulo)

    def poner_subtitulo(self, subtitulo: str) -> None:
        self.cabecera.poner_subtitulo(subtitulo)

    def poner_ayuda_pie(self, texto: str) -> None:
        self.pie.poner_ayuda(texto)

    def showEvent(self, evento: QEvent) -> None:  # noqa: N802
        if not self._ajustado_inicial:
            self._ajustado_inicial = True
            self.ajustar_tamano()
        super().showEvent(evento)


def _extraer_padre(args: tuple[Any, ...], parent: QWidget | None) -> tuple[QWidget | None, tuple[Any, ...]]:
    if args and (args[0] is None or isinstance(args[0], QWidget)):
        return args[0], args[1:]
    if parent is not None:
        return parent, args
    return QApplication.activeWindow(), args


def pedir_texto(
    *args: Any,
    parent: QWidget | None = None,
    actual: str = "",
) -> tuple[str, bool]:
    """Pide un texto usando `QInputDialog.getText` (compatible con mocks de pruebas)."""
    padre, resto = _extraer_padre(args, parent)
    if len(resto) < 2:
        raise TypeError("pedir_texto requiere (titulo, etiqueta[, actual])")
    titulo = str(resto[0])
    etiqueta = str(resto[1])
    valor_inicial = str(resto[2]) if len(resto) > 2 else actual
    instalar_dialogos_qt()
    texto, ok = QInputDialog.getText(padre, titulo, etiqueta, text=valor_inicial)
    return texto, bool(ok)


def pedir_entero(
    *args: Any,
    parent: QWidget | None = None,
    actual: int = 0,
    minimo: int = -2147483647,
    maximo: int = 2147483647,
    paso: int = 1,
) -> tuple[int, bool]:
    """Pide un número entero usando `QInputDialog.getInt` (compatible con mocks de pruebas)."""
    padre, resto = _extraer_padre(args, parent)
    if len(resto) < 2:
        raise TypeError("pedir_entero requiere (titulo, etiqueta[, actual, minimo, maximo, paso])")
    titulo = str(resto[0])
    etiqueta = str(resto[1])
    v_act = int(resto[2]) if len(resto) > 2 else actual
    v_min = int(resto[3]) if len(resto) > 3 else minimo
    v_max = int(resto[4]) if len(resto) > 4 else maximo
    v_paso = int(resto[5]) if len(resto) > 5 else paso
    instalar_dialogos_qt()
    valor, ok = QInputDialog.getInt(padre, titulo, etiqueta, v_act, v_min, v_max, v_paso)
    return int(valor), bool(ok)


def pedir_opcion(
    *args: Any,
    parent: QWidget | None = None,
    actual: int = 0,
    editable: bool = False,
) -> tuple[str, bool]:
    """Pide elegir entre `opciones` usando `QInputDialog.getItem` (compatible con mocks)."""
    padre, resto = _extraer_padre(args, parent)
    if len(resto) < 3:
        raise TypeError("pedir_opcion requiere (titulo, etiqueta, opciones[, actual, editable])")
    titulo = str(resto[0])
    etiqueta = str(resto[1])
    opciones: Sequence[str] = list(resto[2])
    idx = int(resto[3]) if len(resto) > 3 else actual
    permite_editar = bool(resto[4]) if len(resto) > 4 else editable
    instalar_dialogos_qt()
    elegido, ok = QInputDialog.getItem(padre, titulo, etiqueta, list(opciones), idx, permite_editar)
    return elegido, bool(ok)


def confirmar(
    *args: Any,
    parent: QWidget | None = None,
    botones: Any = None,
    predeterminado: Any = None,
) -> Any:
    """Pide confirmación delegando en `QMessageBox.question` para conservar parches y retorno."""
    padre, resto = _extraer_padre(args, parent)
    if len(resto) < 2:
        raise TypeError("confirmar requiere (titulo, texto[, botones, predeterminado])")
    titulo = str(resto[0])
    texto = str(resto[1])
    btns = resto[2] if len(resto) > 2 else botones
    defecto = resto[3] if len(resto) > 3 else predeterminado
    instalar_dialogos_qt()
    if btns is None and defecto is None:
        return QMessageBox.question(padre, titulo, texto)
    if defecto is None:
        return QMessageBox.question(padre, titulo, texto, btns)
    return QMessageBox.question(padre, titulo, texto, btns, defecto)


def avisar(
    *args: Any,
    parent: QWidget | None = None,
    nivel: str = "aviso",
) -> Any:
    """Muestra un aviso o información delegando en `QMessageBox.warning/information/critical`."""
    padre, resto = _extraer_padre(args, parent)
    if len(resto) < 2:
        raise TypeError("avisar requiere (titulo, texto[, nivel])")
    titulo = str(resto[0])
    texto = str(resto[1])
    modo = (str(resto[2]) if len(resto) > 2 else nivel).strip().lower()
    instalar_dialogos_qt()
    if modo in ("info", "informacion", "información", "information"):
        return QMessageBox.information(padre, titulo, texto)
    if modo in ("error", "critico", "crítico", "critical"):
        return QMessageBox.critical(padre, titulo, texto)
    return QMessageBox.warning(padre, titulo, texto)


def estilizar_combo_input(dialogo: QInputDialog) -> None:
    """Acota la lista de un `QInputDialog` con desplegable."""
    combo = dialogo.findChild(QComboBox)
    if combo is not None:
        acotar_desplegable(combo)
