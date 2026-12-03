"""Página de Planos integrada en la ventana: hojas, lienzo y propiedades."""
import copy
from PySide6.QtCore import Qt, QSize, QTimer, QEvent, QPointF, QRect, QRectF, QDate
from PySide6.QtGui import QAction, QIcon, QPixmap, QPainter, QPen, QColor
from PySide6.QtWidgets import (
    QAbstractItemView, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QToolBar, QToolButton, QFrame, QSplitter, QListView,
    QListWidget, QListWidgetItem, QComboBox, QLineEdit, QMenu, QMessageBox, QInputDialog, QDoubleSpinBox, QScrollArea,
    QFormLayout, QPushButton, QStyledItemDelegate, QStyle, QSizePolicy, QToolTip,
)
from shiboken6 import isValid
from grafcet.laminas import FORMATOS, ajustes_lamina
from . import estilo
from .bloques import FlowLayout
from .componentes_comunes import MenuGrafcet
from .dialogo_base import avisar
from .laminas import DialogoLaminas, DocumentoHoja, DocumentoLaminas, exportar_pdf_documentos
from .paneles import PestanaPanel
from .planos_controles import ControlesPlanos, AVISO_NO_CABE

_ACTUAL = object()
ROL_NUMERO = Qt.ItemDataRole.UserRole + 1
ROL_FORMATO = Qt.ItemDataRole.UserRole + 2
UMBRAL_PLEGADO_PLANOS = 1050
PORCENTAJES_ENCAJE = (100.0, 90.0, 80.0, 75.0, 70.0, 65.0, 60.0, 55.0, 50.0)
CAMPOS_PROYECTO = (
    "titulo",
    "proyecto",
    "autor",
    "centro",
    "fecha",
    "revision",
    "libre",
    "comprobado",
    "fecha_comprobado",
    "firma_autor",
    "firma_comprobado",
    "numero",
    "sustituye",
    "sustituido_por",
)


def _insignia_formato(ajustes: dict) -> str:
    fmt = ajustes.get("formato") or "A4"
    if fmt == "Personalizado":
        return "Pers."
    orient = "H" if ajustes.get("orientacion") == "horizontal" else "V"
    return f"{fmt} {orient}"


def icono_planos():
    pix=QPixmap(32,32);pix.fill(Qt.GlobalColor.transparent);p=QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing);p.setPen(QPen(QColor(estilo.ACENTO),1.7))
    p.drawRect(6,3,21,26);p.drawRect(9,6,15,20);p.drawRect(14,21,10,5);p.drawLine(19,21,19,26);p.end()
    return QIcon(pix)


def estilo_planos() -> str:
    """Hoja v2 en tarjetas blancas sobre fondo gris frío para la pestaña Planos."""
    return (
        f"QWidget#paginaPlanos {{ background:{estilo.FONDO}; }}"
        f"QLabel#tituloPlanos {{ color:{estilo.TINTA}; font-family:{estilo.FAMILIA_TITULO};"
        f" font-size:{estilo.T_TITULO}px; font-weight:700; padding:0 2px; background:transparent; }}"
        f"QScrollArea#scrollHojasPlanos {{ background:{estilo.SUPERFICIE};"
        f" border:1px solid {estilo.BORDE}; border-radius:{estilo.R_M}px; }}"
        f"QScrollArea#scrollHojasPlanos > QWidget,"
        f" QScrollArea#scrollHojasPlanos > QWidget > QWidget {{ background:{estilo.SUPERFICIE}; }}"
        f"QWidget#lateralHojasPlanos {{ background:{estilo.SUPERFICIE}; }}"
        f"QLabel#sinHojasPlanos {{ color:{estilo.TINTA_3}; font-size:{estilo.T_PEQUENA}px; padding:18px 10px; background:transparent; }}"
        f"QListWidget#listaHojasPlanos {{ background:transparent; border:0; outline:0; }}"
        f"QFrame#barraPlanos {{ background:{estilo.SUPERFICIE}; border:0;"
        f" border-bottom:1px solid {estilo.BORDE}; }}"
        f"QFrame#barraPlanos QToolButton {{ background:transparent; border:1px solid transparent;"
        f" border-radius:{estilo.R_CONTROL}px; color:{estilo.TINTA}; font-weight:600; padding:0 10px;"
        f" min-height:{estilo.ALTO_CONTROL_COMPACTO - 2}px; }}"
        f"QFrame#barraPlanos QToolButton:hover {{ background:{estilo.HOVER}; border-color:{estilo.BORDE_FUERTE}; }}"
        f"QFrame#barraPlanos QToolButton:pressed {{ background:{estilo.PULSADO}; }}"
        f"QFrame#barraPlanos QToolButton:disabled {{ color:{estilo.DESHABILITADO};"
        f" background:transparent; border-color:transparent; }}"
        f'QFrame#barraPlanos QToolButton[tecl="true"]:focus {{ border:2px dashed {estilo.FOCO}; padding:0 9px; }}'
        f"QFrame#barraPlanos QToolButton#botonTraerPlanos {{ background:{estilo.ACENTO_SUAVE};"
        f" color:{estilo.ACENTO_OSCURO}; border:1px solid {estilo.ACENTO_BORDE};"
        f" border-radius:{estilo.R_CONTROL}px; font-weight:600; padding:0 22px 0 10px; }}"
        f"QFrame#barraPlanos QToolButton#botonTraerPlanos::menu-indicator {{"
        f" subcontrol-origin:padding; subcontrol-position:right center; right:6px; }}"
        f"QFrame#barraPlanos QToolButton#botonTraerPlanos:hover {{ background:{estilo.PULSADO};"
        f" border-color:{estilo.ACENTO}; }}"
        f"QFrame#barraPlanos QToolButton#botonExportarPlanos {{ background:{estilo.ACENTO}; color:{estilo.BLANCO};"
        f" border:1px solid {estilo.ACENTO}; border-radius:{estilo.R_CONTROL}px; font-weight:600; padding:0 12px; }}"
        f"QFrame#barraPlanos QToolButton#botonExportarPlanos:hover {{ background:{estilo.ACENTO_HOVER};"
        f" border-color:{estilo.ACENTO_HOVER}; }}"
        f"QFrame#barraPlanos QToolButton#botonExportarPlanos:disabled {{ background:{estilo.SUPERFICIE_2};"
        f" color:{estilo.DESHABILITADO}; border-color:{estilo.BORDE}; }}"
        f"QToolButton#botonPlegarPlanos {{ background:transparent; border:1px solid transparent; border-radius:{estilo.R_S}px; padding:0; }}"
        f"QToolButton#botonPlegarPlanos:hover {{ background:{estilo.ACENTO_SUAVE}; }}"
        f"QToolButton#botonPlegarPlanos:pressed {{ background:{estilo.PULSADO}; }}"
        f"QToolButton#botonPlegarPlanos[tecl=\"true\"]:focus {{ border:2px dashed {estilo.FOCO}; }}"
        f"QFrame#marcoInspectorPlanos {{ background:{estilo.SUPERFICIE}; border:1px solid {estilo.BORDE}; border-radius:{estilo.R_M}px; }}"
        f"QStackedWidget#panelPropiedadesPlanos {{ background:transparent; border:0; }}"
        f"QPushButton#botonAnadirHoja {{ background:{estilo.SUPERFICIE}; color:{estilo.ACENTO_OSCURO};"
        f" border:1px solid {estilo.ACENTO_BORDE}; border-radius:6px; font-weight:600; padding:0 10px; }}"
        f"QPushButton#botonAnadirHoja:hover {{ background:{estilo.ACENTO_SUAVE}; border-color:{estilo.ACENTO}; }}"
        f"QPushButton#botonAnadirHoja:pressed {{ background:{estilo.PULSADO}; }}"
        f"QPushButton#botonAnadirHoja:disabled {{ background:{estilo.SUPERFICIE_2}; color:{estilo.DESHABILITADO}; border-color:{estilo.BORDE}; }}"
        f"QWidget#cuerpoPlanos {{ background:transparent; }}"
        f"QFrame#tarjetaVaciaPlanos {{ background:{estilo.SUPERFICIE}; border:1px solid {estilo.BORDE_FUERTE};"
        f" border-radius:10px; }}"
        f"QLabel#iconoTarjetaPlanos {{ background:{estilo.ACENTO_SUAVE}; border:1px solid {estilo.ACENTO_BORDE};"
        f" border-radius:8px; }}"
        f"QLabel#tituloTarjetaPlanos {{ color:{estilo.TINTA}; font-family:{estilo.FAMILIA_TITULO}; font-size:15px; font-weight:700; padding:2px 0; background:transparent; }}"
        f"QLabel#descTarjetaPlanos {{ color:{estilo.TINTA_2}; font-size:{estilo.T_PEQUENA}px; padding:2px 0 6px 0; background:transparent; }}"
        f"QScrollArea#areaHojaPlanos {{ background:{estilo.MESA};"
        f" border:1px solid {estilo.BORDE}; border-radius:{estilo.R_M}px; }}"
        f"QScrollArea#areaHojaPlanos > QWidget,"
        f" QScrollArea#areaHojaPlanos > QWidget > QWidget {{ background:{estilo.MESA}; }}"
        f"QStackedWidget#panelPropiedadesPlanos {{ background:{estilo.SUPERFICIE};"
        f" border:1px solid {estilo.BORDE}; border-radius:{estilo.R_M}px; }}"
        f"QScrollArea#scrollPropiedadesPlanos, QScrollArea#scrollPropiedadesPlanos > QWidget,"
        f" QScrollArea#scrollPropiedadesPlanos > QWidget > QWidget, QWidget#panelHojaPlanos,"
        f" QWidget#propiedadesGraficoPlanos {{ background:{estilo.SUPERFICIE}; border:0; }}"
        f"QWidget#panelHojaPlanos QLabel, QWidget#propiedadesGraficoPlanos QLabel {{ background:transparent; }}"
        f"QLabel#seccionPropiedadesPlanos, QLabel#tituloPropiedadesGrafico {{ color:{estilo.ACENTO};"
        f" font-family:{estilo.FAMILIA_TITULO}; font-size:{estilo.T_SECCION}px;"
        f" font-weight:700; background:transparent; }}"
        f"QFrame#avisoDeshacerHoja {{ background:{estilo.SUPERFICIE};"
        f" border:1px solid {estilo.BORDE_FUERTE}; border-radius:{estilo.R_M}px; }}"
        f"QFrame#avisoDeshacerHoja QLabel {{ color:{estilo.TINTA}; background:transparent; }}"
        f"QWidget#paginaPlanos QSplitter::handle {{ background:transparent; width:8px; }}"
    )


class MesaVaciaPlanos(QWidget):
    """Lienzo vacío de Planos con rejilla de puntos y asistente inteligente de primera hoja."""

    _TITULO_DEFECTO = "Todavía no hay hojas de plano"
    _DESC_DEFECTO = "Crea una hoja A4 con cajetín técnico para encajar, rotular y exportar tu GRAFCET."

    def __init__(self, al_crear_vacia, al_crear_con_grafcet=None):
        super().__init__()
        self.setObjectName("vacioPlanos")
        self._al_crear_vacia = al_crear_vacia
        self._al_crear_con_grafcet = al_crear_con_grafcet
        self._accion_primaria = al_crear_vacia
        self._accion_a3 = al_crear_vacia
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(16, 16, 16, 16)
        raiz.addStretch(1)
        tarjeta = QFrame()
        tarjeta.setObjectName("tarjetaVaciaPlanos")
        tarjeta.setMinimumWidth(240)
        tarjeta.setMaximumWidth(380)
        tl = QVBoxLayout(tarjeta)
        tl.setContentsMargins(18, 18, 18, 18)
        tl.setSpacing(8)
        icono = QLabel()
        icono.setObjectName("iconoTarjetaPlanos")
        icono.setFixedSize(40, 40)
        icono.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icono.setPixmap(icono_planos().pixmap(22, 22))
        tl.addWidget(icono, 0, Qt.AlignmentFlag.AlignCenter)
        self.etiqueta_titulo = QLabel(self._TITULO_DEFECTO)
        self.etiqueta_titulo.setObjectName("tituloTarjetaPlanos")
        self.etiqueta_titulo.setWordWrap(True)
        self.etiqueta_titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tl.addWidget(self.etiqueta_titulo)
        self.etiqueta_desc = QLabel(self._DESC_DEFECTO)
        self.etiqueta_desc.setObjectName("descTarjetaPlanos")
        self.etiqueta_desc.setWordWrap(True)
        self.etiqueta_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        tl.addWidget(self.etiqueta_desc)
        self.b_crear_primera = QPushButton("+ Crear primera hoja")
        self.b_crear_primera.setProperty("primario", True)
        self.b_crear_primera.clicked.connect(lambda: self._accion_primaria())
        tl.addWidget(self.b_crear_primera, 0, Qt.AlignmentFlag.AlignCenter)
        self.b_crear_a3 = QPushButton("Crear hoja A3 horizontal")
        self.b_crear_a3.clicked.connect(lambda: self._accion_a3())
        self.b_crear_a3.hide()
        tl.addWidget(self.b_crear_a3, 0, Qt.AlignmentFlag.AlignCenter)
        self.b_crear_vacia = QPushButton("Crear hoja vacía")
        self.b_crear_vacia.clicked.connect(al_crear_vacia)
        self.b_crear_vacia.hide()
        tl.addWidget(self.b_crear_vacia, 0, Qt.AlignmentFlag.AlignCenter)
        self.escalar()
        raiz.addWidget(tarjeta, 0, Qt.AlignmentFlag.AlignCenter)
        raiz.addStretch(1)

    def actualizar_resumen(self, info: dict | None, pct_a4: float | None = None, pct_a3: float | None = None) -> None:
        """Adapta la tarjeta vacía al proyecto abierto para crear hoja con GRAFCET en 1 clic."""
        self.etiqueta_titulo.setText(self._TITULO_DEFECTO)
        if not info or not info.get("etapas") or self._al_crear_con_grafcet is None:
            self.etiqueta_desc.setText(self._DESC_DEFECTO)
            self.etiqueta_desc.setVisible(True)
            self.b_crear_primera.setText("+ Crear primera hoja")
            self._accion_primaria = self._al_crear_vacia
            self.b_crear_a3.hide()
            self.b_crear_vacia.hide()
            self.escalar()
            return
        etapas = info["etapas"]
        sufijo = "etapa" if etapas == 1 else "etapas"
        titulo = info.get("titulo") or "Proyecto"
        self.etiqueta_desc.setText(
            f"«{titulo}» · {etapas} {sufijo}. Crea tu primera hoja con el GRAFCET ya colocado."
        )
        self.etiqueta_desc.setVisible(True)
        if pct_a4 is not None:
            self.b_crear_primera.setText(f"Crear hoja A4 con GRAFCET ({int(pct_a4)} %)")
            self._accion_primaria = lambda: self._al_crear_con_grafcet("A4", "vertical")
            if pct_a3 is not None:
                self.b_crear_a3.setText(f"Crear hoja A3 horizontal ({int(pct_a3)} %)")
                self._accion_a3 = lambda: self._al_crear_con_grafcet("A3", "horizontal")
                self.b_crear_a3.show()
            else:
                self.b_crear_a3.hide()
        else:
            texto_a3 = f"Crear hoja A3 con GRAFCET ({int(pct_a3)} %)" if pct_a3 is not None else "Crear hoja A3"
            self.b_crear_primera.setText(texto_a3)
            self._accion_primaria = lambda: self._al_crear_con_grafcet("A3", "horizontal")
            self.b_crear_a3.hide()
        self.b_crear_vacia.show()
        self.escalar()

    def escalar(self):
        from .campos_medidos import ajustar_boton
        for boton in (self.b_crear_primera, self.b_crear_a3, self.b_crear_vacia):
            boton.setFixedHeight(estilo.ALTO_CONTROL)
            ajustar_boton(boton)
        fm = self.etiqueta_desc.fontMetrics()
        ancho_txt = 240
        caja = fm.boundingRect(
            QRect(0, 0, ancho_txt, 1000),
            int(Qt.AlignmentFlag.AlignHCenter | Qt.TextFlag.TextWordWrap),
            self.etiqueta_desc.text(),
        )
        alto_wrap = self.etiqueta_desc.heightForWidth(ancho_txt)
        self.etiqueta_desc.setMinimumHeight(max(caja.height() + 10, alto_wrap))

    def text(self):
        return self.etiqueta_titulo.text()

    def setText(self, texto):
        es_defecto = texto.startswith("Todavía no hay hojas")
        self.etiqueta_titulo.setText(self._TITULO_DEFECTO if es_defecto else texto)
        self.etiqueta_desc.setVisible(es_defecto)
        if not es_defecto:
            self.b_crear_a3.hide()
            self.b_crear_vacia.hide()
        self.escalar()

    def paintEvent(self, _evento):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(.5, .5, -.5, -.5)
        p.setBrush(QColor(estilo.MESA))
        p.setPen(QPen(QColor(estilo.BORDE), 1))
        p.drawRoundedRect(r, estilo.R_M, estilo.R_M)
        p.setClipRect(r.adjusted(2, 2, -2, -2))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#c6d2df"))
        paso = 20
        for x in range(paso // 2, self.width(), paso):
            for y in range(paso // 2, self.height(), paso):
                p.drawEllipse(QPointF(x, y), 1.1, 1.1)
        p.end()


class MiniaturaHoja(QStyledItemDelegate):
    """Tarjeta de hoja con número, insignia de formato, botones duplicar/eliminar, miniatura y título editable."""

    def __init__(self, parent=None, pagina=None):
        super().__init__(parent)
        self._pagina = pagina
        self._hover = None  # (fila, "duplicar"|"eliminar")

    @staticmethod
    def rect_duplicar(r: QRect) -> QRect:
        return QRect(r.right() - 44, r.top() + 6, 18, 18)

    @staticmethod
    def rect_eliminar(r: QRect) -> QRect:
        return QRect(r.right() - 24, r.top() + 6, 18, 18)

    @staticmethod
    def rect_nombre(r: QRect) -> QRect:
        return QRect(r.left() + 8, r.top() + 118, max(24, r.width() - 16), max(22, r.height() - 124))

    def sizeHint(self, opcion, indice):
        ancho = max(132, self.parent().viewport().width())
        texto = opcion.fontMetrics.boundingRect(
            QRect(0, 0, ancho - 16, 10000), Qt.TextFlag.TextWordWrap, indice.data() or ""
        )
        return QSize(ancho, 30 + 82 + 6 + texto.height() + 8)

    def paint(self, p, opcion, indice):
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = opcion.rect
        caja = QRectF(r).adjusted(2.5, 2.5, -2.5, -2.5)
        seleccionada = bool(opcion.state & QStyle.StateFlag.State_Selected)
        if seleccionada:
            p.setBrush(QColor(estilo.ACENTO_SUAVE))
            p.setPen(QPen(QColor(estilo.ACENTO_BORDE), 1))
            p.drawRoundedRect(caja, estilo.R_S, estilo.R_S)
        elif opcion.state & QStyle.StateFlag.State_MouseOver:
            p.setBrush(QColor(estilo.HOVER))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(caja, estilo.R_S, estilo.R_S)

        # Cabecera de la tarjeta: número de orden + insignia de formato + botones duplicar/eliminar
        num_txt = str(indice.data(ROL_NUMERO) or (indice.row() + 1))
        fmt_txt = str(indice.data(ROL_FORMATO) or "A4 V")
        f_num = estilo.fuente(estilo.T_PEQUENA, mono=True)
        f_num.setBold(True)
        p.setFont(f_num)
        p.setPen(QColor(estilo.ACENTO_OSCURO if seleccionada else estilo.TINTA_2))
        fm_num = p.fontMetrics()
        w_num = max(14, fm_num.horizontalAdvance(num_txt) + 2)
        p.drawText(QRect(r.left() + 8, r.top() + 6, w_num, 18), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, num_txt)

        f_fmt = estilo.fuente(max(10, estilo.T_PEQUENA - 1), titulo=True)
        f_fmt.setBold(True)
        p.setFont(f_fmt)
        fm_fmt = p.fontMetrics()
        w_fmt = fm_fmt.horizontalAdvance(fmt_txt) + 10
        r_fmt = QRectF(r.left() + 8 + w_num + 4, r.top() + 6, w_fmt, 18)
        p.setBrush(QColor(estilo.SUPERFICIE if seleccionada else estilo.FONDO))
        p.setPen(QPen(QColor(estilo.ACENTO_BORDE if seleccionada else estilo.BORDE), 1))
        p.drawRoundedRect(r_fmt, 4, 4)
        p.setPen(QColor(estilo.ACENTO_OSCURO if seleccionada else estilo.TINTA_2))
        p.drawText(r_fmt, Qt.AlignmentFlag.AlignCenter, fmt_txt)

        fila = indice.row()
        for clave, rect_b, ico_nombre, color_hover in (
            ("duplicar", self.rect_duplicar(r), "copiar", estilo.ACENTO_SUAVE),
            ("eliminar", self.rect_eliminar(r), "borrar", estilo.PELIGRO_FONDO),
        ):
            sobre = self._hover == (fila, clave)
            if sobre:
                p.setBrush(QColor(color_hover))
                p.setPen(Qt.PenStyle.NoPen)
                p.drawRoundedRect(QRectF(rect_b), 4, 4)
            color_ico = (
                estilo.PELIGRO_TEXTO if (clave == "eliminar" and sobre)
                else estilo.ACENTO_OSCURO if (clave == "duplicar" and sobre)
                else estilo.TINTA_2
            )
            estilo.icono(ico_nombre, color_ico, tam=13).paint(p, rect_b.adjusted(2, 2, -2, -2), Qt.AlignmentFlag.AlignCenter)

        icono = indice.data(Qt.ItemDataRole.DecorationRole)
        if icono:
            icono.paint(p, QRect(r.center().x() - 58, r.top() + 30, 116, 82), Qt.AlignmentFlag.AlignCenter)
        p.setFont(opcion.font)
        p.setPen(opcion.palette.text().color())
        p.drawText(self.rect_nombre(r), Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap, indice.data() or "")
        p.restore()

    def createEditor(self, parent, opcion, indice):  # noqa: N802
        ed = QLineEdit(parent)
        ed.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        ed.setFrame(True)
        ed.setStyleSheet(
            f"QLineEdit {{ background:{estilo.SUPERFICIE}; color:{estilo.TINTA};"
            f" border:1px solid {estilo.ACENTO}; border-radius:4px; padding:1px 4px; }}"
        )
        return ed

    def setEditorData(self, editor, indice):  # noqa: N802
        editor.setText(indice.data() or "")
        editor.selectAll()

    def updateEditorGeometry(self, editor, opcion, indice):  # noqa: N802
        rect = self.rect_nombre(opcion.rect)
        rect.setHeight(max(24, editor.sizeHint().height()))
        editor.setGeometry(rect)

    def setModelData(self, editor, modelo, indice):  # noqa: N802
        texto = editor.text().strip()
        ident = indice.data(Qt.ItemDataRole.UserRole)
        if texto and self._pagina is not None and ident:
            self._pagina.renombrar_hoja(ident, texto)
        elif texto:
            modelo.setData(indice, texto, Qt.ItemDataRole.EditRole)

    def helpEvent(self, evento, vista, opcion, indice):  # noqa: N802
        if evento.type() == evento.Type.ToolTip and indice.isValid():
            pos = evento.pos()
            if self.rect_duplicar(opcion.rect).contains(pos):
                QToolTip.showText(evento.globalPos(), "Duplicar hoja", vista)
                return True
            if self.rect_eliminar(opcion.rect).contains(pos):
                QToolTip.showText(evento.globalPos(), "Eliminar hoja", vista)
                return True
        return super().helpEvent(evento, vista, opcion, indice)


class PaginaPlanos(QWidget):
    def __init__(self,ventana):
        super().__init__();self.ventana=ventana;self.editor=None;self.origen=None;self.hoja_id=None
        self.setObjectName("paginaPlanos")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground,True)
        self._hoja_base = ""
        self.setStyleSheet(estilo_planos())
        self.aplicando=False;self.cargando=False;self.automatico=True;self.factor_zoom=1.;self.graficos=[];self.pan=None;self.grafico_actual=0
        self._habilitadas = {}
        self._portapapeles_texto = None
        self._pegados_consecutivos = 0
        self.parpadeos_hoja=0
        self.t_hoja=QTimer(self)
        self.t_hoja.setInterval(350)
        self.t_hoja.timeout.connect(self._paso_parpadeo_hoja)
        self.lista_timer=QTimer(self);self.lista_timer.setSingleShot(True);self.lista_timer.setInterval(0);self.lista_timer.timeout.connect(self.ajustar_lista)
        self.dimension_timer=QTimer(self);self.dimension_timer.setSingleShot(True);self.dimension_timer.setInterval(0);self.dimension_timer.timeout.connect(self.dimensionar)
        self.guardar_timer=QTimer(self);self.guardar_timer.setSingleShot(True);self.guardar_timer.setInterval(400);self.guardar_timer.timeout.connect(self.aplicar)
        raiz=QVBoxLayout(self);raiz.setContentsMargins(estilo.E3,estilo.E2,estilo.E3,estilo.E3);raiz.setSpacing(estilo.E2)
        self.controles = ControlesPlanos(self, raiz)
        self.titulo = QLabel("Planos"); self.titulo.hide()
        self._en_estrecho = None
        self.hojas_abierto = True
        self.inspector_abierto = True
        self._prev_hojas = True
        self._prev_inspector = True
        self._divisor_hojas = 184
        self.divisor = QSplitter(Qt.Orientation.Horizontal); raiz.addWidget(self.divisor, 1)
        lateral = QWidget(); lateral.setObjectName("lateralHojasPlanos"); lateral.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True); l = QVBoxLayout(lateral); l.setContentsMargins(0, 0, 0, 8); l.setSpacing(6)
        cab_hojas = QFrame(); cab_hojas.setObjectName("cabeceraPanel"); cab_hojas.setFixedHeight(36); chl = QHBoxLayout(cab_hojas); chl.setContentsMargins(10, 0, 6, 0); chl.setSpacing(6)
        t_hojas = QLabel("Hojas"); t_hojas.setObjectName("tituloPanel"); self.titulo_hojas = t_hojas; self.l_cont_hojas = QLabel("0"); self.l_cont_hojas.setObjectName("badgePanel")
        self.b_plegar_hojas = QToolButton(); self.b_plegar_hojas.setObjectName("botonPlegarPlanos"); self.b_plegar_hojas.setFixedSize(28, 28)
        self.b_plegar_hojas.setIcon(estilo.icono("plegar_izq", estilo.ACENTO, tam=16)); self.b_plegar_hojas.setIconSize(QSize(16, 16))
        self.b_plegar_hojas.setToolTip("Plegar panel de Hojas"); self.b_plegar_hojas.setAccessibleName("Plegar Hojas"); self.b_plegar_hojas.setCursor(Qt.CursorShape.PointingHandCursor)
        self.b_plegar_hojas.clicked.connect(lambda: self.plegar_hojas(False))
        chl.addWidget(t_hojas); chl.addWidget(self.l_cont_hojas); chl.addStretch(1); chl.addWidget(self.b_plegar_hojas); l.addWidget(cab_hojas)
        self.l_sin_hojas = QLabel("Sin hojas todavía"); self.l_sin_hojas.setObjectName("sinHojasPlanos"); self.l_sin_hojas.setWordWrap(True); self.l_sin_hojas.setAlignment(Qt.AlignmentFlag.AlignCenter); l.addWidget(self.l_sin_hojas)
        self.lista = QListWidget(); self.lista.setObjectName("listaHojasPlanos"); self.lista.setViewMode(QListView.ViewMode.ListMode)
        self.delegado_hojas = MiniaturaHoja(self.lista, self); self.lista.setItemDelegate(self.delegado_hojas)
        self.lista.setMouseTracking(True); self.lista.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.lista.installEventFilter(self); self.lista.viewport().installEventFilter(self)
        self.lista.setFlow(QListView.Flow.TopToBottom); self.lista.setWrapping(False); self.lista.setMovement(QListView.Movement.Static); self.lista.setResizeMode(QListView.ResizeMode.Adjust); self.lista.setSpacing(0); self.lista.setIconSize(QSize(116, 82)); self.lista.setWordWrap(True); self.lista.setMinimumWidth(140); self.lista.setMaximumWidth(215); self.lista.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); self.lista.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        caja_lista = QHBoxLayout(); caja_lista.setContentsMargins(8, 0, 8, 0); caja_lista.addWidget(self.lista); l.addLayout(caja_lista)
        self.b_hoja = QPushButton("+ Añadir otra hoja"); self.b_hoja.setObjectName("botonAnadirHoja"); self.b_hoja.setVisible(False); self.b_hoja.clicked.connect(self.nueva_hoja)
        caja_btn = QHBoxLayout(); caja_btn.setContentsMargins(8, 2, 8, 0); caja_btn.addWidget(self.b_hoja); l.addLayout(caja_btn)
        l.addStretch(1)
        self.scroll_hojas = QScrollArea(); self.scroll_hojas.setObjectName("scrollHojasPlanos"); self.scroll_hojas.setFocusPolicy(Qt.FocusPolicy.NoFocus); self.scroll_hojas.setWidgetResizable(True); self.scroll_hojas.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff); self.scroll_hojas.setMinimumWidth(160); self.scroll_hojas.setMaximumWidth(220); self.scroll_hojas.setWidget(lateral)
        self.panel_hojas = QWidget(); self.panel_hojas.setObjectName("panelHojasPlanos")
        lay_hojas = QHBoxLayout(self.panel_hojas); lay_hojas.setContentsMargins(0, 0, 0, 0); lay_hojas.setSpacing(0)
        self.pestana_hojas = PestanaPanel("Hojas · 0", True); self.pestana_hojas.setFixedWidth(32); self.pestana_hojas.hide()
        self.pestana_hojas.clicked.connect(lambda: self.plegar_hojas(True))
        lay_hojas.addWidget(self.pestana_hojas); lay_hojas.addWidget(self.scroll_hojas, 1)
        self.panel_hojas.setMinimumWidth(168); self.panel_hojas.setMaximumWidth(224)
        self.divisor.addWidget(self.panel_hojas); self.cuerpo = QWidget(); self.cuerpo.setObjectName("cuerpoPlanos"); self.cuerpo.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True); self.layout_editor = QVBoxLayout(self.cuerpo); self.layout_editor.setContentsMargins(0, 0, 0, 0)
        self._crear_aviso_deshacer()
        self.vacio = MesaVaciaPlanos(self.nueva_hoja, self.crear_primera_con_grafcet)
        self.layout_editor.addWidget(self.vacio)
        self.divisor.addWidget(self.cuerpo); self.divisor.setStretchFactor(0, 0); self.divisor.setStretchFactor(1, 1); self.divisor.setSizes([184, 1100])
        self.lista.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu);self.lista.customContextMenuRequested.connect(self.menu_hoja)
        self.lista.currentRowChanged.connect(self.elegir);self.actualizar_acciones()
        self.estilo_boton_hoja()

    def _crear_aviso_deshacer(self):
        self.aviso_deshacer_hoja = QFrame(self.cuerpo)
        self.aviso_deshacer_hoja.setObjectName("avisoDeshacerHoja")
        self.aviso_deshacer_hoja.hide()
        fila = QHBoxLayout(self.aviso_deshacer_hoja)
        fila.setContentsMargins(12, 6, 12, 6)
        fila.setSpacing(estilo.E2)
        self.l_deshacer_hoja = QLabel()
        self.l_deshacer_hoja.setWordWrap(True)
        fila.addWidget(self.l_deshacer_hoja, 1)
        self.b_deshacer_hoja = QPushButton("Deshacer")
        self.b_deshacer_hoja.setToolTip("Recupera la hoja eliminada (Ctrl+Z)")
        self.b_deshacer_hoja.setFixedHeight(estilo.ALTO_CONTROL)
        from .campos_medidos import ajustar_boton
        ajustar_boton(self.b_deshacer_hoja)
        self.b_deshacer_hoja.clicked.connect(self._deshacer_hoja_eliminada)
        fila.addWidget(self.b_deshacer_hoja)
        self.layout_editor.addWidget(self.aviso_deshacer_hoja)
        self.deshacer_hoja_timer = QTimer(self)
        self.deshacer_hoja_timer.setSingleShot(True)
        self.deshacer_hoja_timer.setInterval(8000)
        self.deshacer_hoja_timer.timeout.connect(self._ocultar_deshacer_hoja)

    def _mostrar_deshacer_hoja(self, nombre):
        self.l_deshacer_hoja.setText(f"Hoja «{nombre}» eliminada.")
        self.aviso_deshacer_hoja.show()
        self.deshacer_hoja_timer.start()

    def _ocultar_deshacer_hoja(self):
        self.deshacer_hoja_timer.stop()
        self.aviso_deshacer_hoja.hide()

    def _deshacer_hoja_eliminada(self):
        self._ocultar_deshacer_hoja()
        self.ventana.historial_plano(False)

    def escalar(self, hoja_base: str | None = None):
        """Actualiza la hoja de estilos y los mínimos con la escala de la ventana."""
        if hoja_base is not None:
            self._hoja_base = hoja_base
        self.setStyleSheet((self._hoja_base + "\n" if self._hoja_base else "") + estilo_planos())
        self.titulo.setMinimumHeight(estilo.ALTO_CONTROL)
        self.b_hoja.setFixedHeight(estilo.ALTO_CONTROL)
        self.b_deshacer_hoja.setFixedHeight(estilo.ALTO_CONTROL)
        from .campos_medidos import ajustar_boton
        ajustar_boton(self.b_deshacer_hoja)
        self.vacio.escalar()
        self.controles.escalar()
        self.controles.compactar()
        self.estilo_boton_hoja()
        self._colocar_zoom()

    def compactar(self,on):
        """Mantiene Traer y zoom en una fila; contenido y salida secundarios pasan al menú Más."""
        on=bool(on)
        if on!=self.compacto:
            self.compacto=on;self._aplicar_compacto()

    def _aplicar_compacto(self):
        self.controles.compactar()

    def plegar_hojas(self, abierto: bool, manual: bool = True):
        """Pliega o despliega la columna izquierda Hojas (↔ pestaña de 32 px)."""
        abierto = bool(abierto)
        if manual:
            self._prev_hojas = abierto
        self.hojas_abierto = abierto
        self.scroll_hojas.setVisible(abierto)
        self.pestana_hojas.setVisible(not abierto)
        if abierto:
            ancho = max(168, min(224, self._divisor_hojas))
            self.panel_hojas.setMinimumWidth(168)
            self.panel_hojas.setMaximumWidth(224)
            sizes = self.divisor.sizes()
            total = sum(sizes)
            self.divisor.setSizes([ancho, max(200, total - ancho)])
            self.ajustar_lista()
        else:
            sizes = self.divisor.sizes()
            if sizes and sizes[0] > 60:
                self._divisor_hojas = sizes[0]
            self.panel_hojas.setFixedWidth(32)
            total = sum(sizes)
            if total > 32:
                self.divisor.setSizes([32, total - 32])
        self._colocar_zoom()

    def plegar_inspector(self, abierto: bool, manual: bool = True):
        """Pliega o despliega el inspector derecho (↔ pestaña de 32 px)."""
        abierto = bool(abierto)
        editando = self.editor is not None and self.editor.editando_plantilla
        if not editando or not manual:
            if manual:
                self._prev_inspector = abierto
            self.inspector_abierto = abierto
        if editando and not manual:
            self.editor.sesion_plantilla.inspector_anterior = abierto
        elif self.editor is not None:
            from .planos_plantillas import ancho_panel
            self.editor.mostrar_inspector(abierto, ancho_panel(self.editor) if abierto else None)
            self.dimension_timer.start()
        self._colocar_zoom()

    def salir_de_plantilla(self):
        """Cierra la sesión de plantilla antes de cambiar de vista."""
        return self.editor is None or self.editor.sesion_plantilla.cancelar()

    def _aplicar_plegado_responsive(self):
        ancho = self.ventana.width() if self.ventana is not None and self.ventana.width() > 0 else self.width()
        if ancho <= 0:
            return
        estrecho = ancho < UMBRAL_PLEGADO_PLANOS
        if estrecho == self._en_estrecho:
            return
        anterior = self._en_estrecho
        self._en_estrecho = estrecho
        if estrecho:
            self._prev_hojas = self.hojas_abierto
            self._prev_inspector = self.inspector_abierto
            self.plegar_hojas(False, manual=False)
            self.plegar_inspector(False, manual=False)
        elif anterior is True:
            self.plegar_hojas(self._prev_hojas, manual=False)
            self.plegar_inspector(self._prev_inspector, manual=False)

    def resizeEvent(self, evento):  # noqa: N802
        super().resizeEvent(evento)
        self._aplicar_plegado_responsive()
        self._colocar_zoom()

    def liberar_editor(self):
        if self.editor:
            self.caja_zoom.setParent(self)
            self.caja_zoom.hide()
            self.editor.propiedades.removeWidget(self.propiedades_grafico)
            self.propiedades_grafico.setParent(self)
            self.propiedades_grafico.hide()
            self.editor.modificado.disconnect(self.cambiado)
            self.layout_editor.removeWidget(self.editor)
            self.editor.deleteLater()
            self.editor = None

    def ajustar_lista(self):
        lista=self.lista;lista.doItemsLayout();n=lista.count();lista.setVisible(bool(n))
        self.l_sin_hojas.setVisible(not bool(n));self.l_cont_hojas.setText(str(n))
        self.pestana_hojas.setText(f"Hojas · {n}")
        self.b_hoja.setVisible(bool(n) and self.ventana.edicion is not None)
        alto=sum(lista.sizeHintForRow(i) for i in range(n))+2*lista.frameWidth()+4 if n else 0
        if lista.height()!=alto:lista.setFixedHeight(alto)

    def menu_hoja(self,punto):
        item=self.lista.itemAt(punto)
        if item is None:return
        self.lista.setCurrentItem(item);menu=self.crear_menu_hoja()
        menu.exec(self.lista.viewport().mapToGlobal(punto))

    def crear_menu_hoja(self):
        menu = QMenu(self.lista)
        fila = self.lista.currentRow()
        item = self.lista.currentItem()
        a_ren = menu.addAction("Renombrar hoja", lambda: item is not None and self.lista.editItem(item))
        a_ren.setEnabled(fila >= 0)
        a_dup = menu.addAction("Duplicar hoja", self.duplicar_hoja)
        a_dup.setEnabled(fila >= 0)
        a_subir = menu.addAction("Subir hoja", lambda: self.mover_hoja(-1))
        a_subir.setEnabled(fila > 0)
        a_bajar = menu.addAction("Bajar hoja", lambda: self.mover_hoja(1))
        a_bajar.setEnabled(0 <= fila < self.lista.count() - 1)
        menu.addSeparator()
        a_elim = menu.addAction("Eliminar hoja", self.eliminar_hoja)
        a_elim.setEnabled(fila >= 0)
        return menu

    def renombrar_hoja(self, ident, nuevo_nombre):
        e = self.origen
        nombre = (nuevo_nombre or "").strip()
        if not nombre or e is not self.ventana.edicion:
            return
        hoja = next((h for h in e.ed.sheet_links() if h["id"] == ident), None)
        if hoja is None or hoja["nombre"] == nombre:
            return
        self.aplicar()

        def cambiar(m, p):
            h = next((x for x in p.get("hojas", []) if x["id"] == ident), None)
            if h is not None:
                h["nombre"] = nombre

        e.ed._txn("renombrar hoja", cambiar, view_only=True)
        e.cambia()
        self.mostrar(ident)

    def duplicar_hoja(self, ident=None):
        e = self.origen
        if e is not self.ventana.edicion:
            return
        if ident is None:
            item = self.lista.currentItem()
            if item is None:
                return
            ident = item.data(Qt.ItemDataRole.UserRole)
        self._ocultar_deshacer_hoja()
        self.aplicar()
        hojas = e.ed.sheet_links()
        idx = next((i for i, h in enumerate(hojas) if h["id"] == ident), None)
        if idx is None:
            return
        origen = hojas[idx]
        usados = {h["nombre"] for h in hojas}
        base = f"{origen['nombre']} (copia)"
        nombre = base
        n = 2
        while nombre in usados:
            nombre = f"{base} {n}"
            n += 1
        nueva_id = e.ed.ids.new("hoja")
        clon = copy.deepcopy(origen)
        clon["id"] = nueva_id
        clon["nombre"] = nombre

        def cambiar(m, p):
            lista = p.setdefault("hojas", [])
            pos = next((i for i, x in enumerate(lista) if x["id"] == ident), len(lista) - 1)
            lista.insert(pos + 1, copy.deepcopy(clon))

        e.ed._txn("duplicar hoja", cambiar, view_only=True)
        e.cambia()
        self.mostrar(nueva_id)

    def eliminar_hoja(self, ident=None):
        item = self.lista.currentItem() if ident is None else next(
            (self.lista.item(i) for i in range(self.lista.count())
             if self.lista.item(i).data(Qt.ItemDataRole.UserRole) == ident),
            None,
        )
        if item is None or self.origen is not self.ventana.edicion:
            return
        ident = item.data(Qt.ItemDataRole.UserRole)
        nombre = item.text()
        fila = self.lista.row(item)
        e = self.origen
        self.aplicar()
        self.liberar_editor()
        if self.ventana.destino_traer == (e, ident):
            self.ventana.destino_traer = None
            self.ventana.aviso_traer.hide()
        e.ed.delete_sheet(ident)
        e.cambia()
        hojas = e.ed.sheet_links()
        destino = hojas[min(fila, len(hojas) - 1)]["id"] if hojas else None
        self.mostrar(destino)
        if self.ventana.modo == "editar":
            self._mostrar_deshacer_hoja(nombre)
        if destino is not None:
            self.lista.setFocus()
        else:
            self.vacio.b_crear_primera.setFocus()

    def mover_hoja(self, delta):
        item = self.lista.currentItem()
        if item is None or self.origen is not self.ventana.edicion:
            return
        ident = item.data(Qt.ItemDataRole.UserRole)
        e = self.origen
        self.aplicar()
        if e.ed.move_sheet(ident, delta):
            e.cambia()
            self.mostrar(ident)
            self.lista.setFocus()

    def eliminar_grafico(self):
        if not self.editor or not self.editor.vista.seleccionado or not self.graficos:
            return
        if self.ventana.modo != "editar":
            return
        i = self.editor.vista.capa
        if not 0 <= i < len(self.graficos):
            return
        self.aplicar()
        del self.graficos[i]
        self.editor.vista.seleccionado = False
        self.grafico_actual = max(0, min(i, len(self.graficos) - 1))
        self.editor.vista.capa = self.grafico_actual if self.graficos else -1
        if self.graficos:
            self.tamano.blockSignals(True)
            self.tamano.setValue(self.graficos[self.grafico_actual]["porcentaje"])
            self.tamano.blockSignals(False)
        if not self.editor.editando_plantilla:
            self.editor.propiedades.setCurrentIndex(0)
        self.actualizar_grafico()
        self.guardar_timer.stop()
        e = self.ventana.edicion
        e.ed.set_page_graphics(self.hoja_id, self.graficos)
        e.cambia()
        self.ventana._titulo_ventana()
        self.actualizar_acciones()
        self.actualizar_titulo()
        self.miniatura()

    def mostrar(self, ident=_ACTUAL):
        if self.cargando:
            return
        self._ocultar_deshacer_hoja()
        e = self.ventana.edicion
        if ident is _ACTUAL:
            ident = self.hoja_id if self.origen is e else None
        if self.origen is not e:
            self.guardar_timer.stop()
            self.liberar_editor()
            self.hoja_id = None
            self.graficos = []
            self.pan = None
        self.aplicar()
        self.cargando = True
        try:
            self.origen = e
            self.lista.blockSignals(True)
            self.lista.clear()
            hojas = e.ed.sheet_links() if e else []
            for idx, h in enumerate(hojas, 1):
                item = QListWidgetItem(icono_planos(), h["nombre"])
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
                item.setData(Qt.ItemDataRole.UserRole, h["id"])
                item.setData(ROL_NUMERO, idx)
                item.setData(ROL_FORMATO, _insignia_formato(h["ajustes"]))
                self.lista.addItem(item)
            if not any(h["id"] == ident for h in hojas):
                ident = hojas[0]["id"] if hojas else None
            fila = next(
                (i for i in range(self.lista.count()) if self.lista.item(i).data(Qt.ItemDataRole.UserRole) == ident),
                -1,
            )
            self.ajustar_lista()
            self.lista.setCurrentRow(fila)
            self.lista.blockSignals(False)
            self.cargar(ident)
        finally:
            self.cargando = False
        self.estilo_boton_hoja()

    ACENTO_HOJA = estilo.ACENTO  # el acento de la interfaz (el de los títulos de esta página)
    ACENTO_HOJA_CLARO = estilo.PARPADEO

    def estilo_boton_hoja(self, fase=True):
        """«+ Crear primera hoja» es el botón principal (fondo de acento, texto blanco) y parpadea mientras no hay
        hojas; con hojas, el botón lateral queda en estilo secundario limpio."""
        sin_hojas = self.lista.count() == 0 and self.ventana.edicion is not None
        self.b_hoja.setStyleSheet("")
        if not sin_hojas:
            self.t_hoja.stop()
            self.vacio.b_crear_primera.setStyleSheet("")
            return
        fondo = self.ACENTO_HOJA if fase else self.ACENTO_HOJA_CLARO
        self.vacio.b_crear_primera.setStyleSheet(
            f'QPushButton {{ background:{fondo}; color:white; font-weight:600; border:1px solid {self.ACENTO_HOJA}; '
            f'border-radius:6px; padding:0 14px; min-height:{estilo.ALTO_CONTROL - 2}px }}')

    def parpadear_boton_hoja(self):
        """Al entrar en la pestaña sin hojas, el botón parpadea suavemente tres veces (alterna dos tonos del acento)."""
        if self.lista.count() or self.ventana.edicion is None:
            return
        self.parpadeos_hoja = 6
        self.estilo_boton_hoja(False)
        self.t_hoja.start()

    def _paso_parpadeo_hoja(self):
        self.parpadeos_hoja -= 1
        if self.parpadeos_hoja <= 0:
            self.t_hoja.stop()
            self.estilo_boton_hoja(True)
            return
        self.estilo_boton_hoja(self.parpadeos_hoja % 2 == 0)

    def elegir(self,fila):
        if fila>=0 and not self.cargando:self.cargar(self.lista.item(fila).data(Qt.ItemDataRole.UserRole))

    def _cargar_campos_proyecto(self, e, cfg: dict) -> dict:
        from .propiedades_archivo import autor_del_archivo
        datos = copy.deepcopy(cfg)
        campos = datos.setdefault("campos", {})
        proy_campos = e.ed.sheet_settings().get("campos", {})
        for clave in CAMPOS_PROYECTO:
            if proy_campos.get(clave):
                campos[clave] = proy_campos[clave]
        if not campos.get("autor"):
            campos["autor"] = autor_del_archivo(e)
        if not campos.get("titulo"):
            campos["titulo"] = e.titulo
        if not campos.get("proyecto"):
            campos["proyecto"] = e.titulo
        if not campos.get("fecha"):
            campos["fecha"] = QDate.currentDate().toString("yyyy-MM-dd")
        return datos

    def _guardar_hoja_y_proyecto(self, e, ident: str, valores: dict) -> bool:
        from grafcet.plantillas import serializable
        limpio = serializable(ajustes_lamina(valores))
        hojas = e.ed.presentation.get("hojas", [])
        hoja = next((h for h in hojas if h["id"] == ident), None)
        if hoja is None:
            return False
        laminas = serializable(ajustes_lamina(e.ed.sheet_settings()))
        nuevos_proy = {k: limpio["campos"][k] for k in CAMPOS_PROYECTO}
        antes_proy = {k: laminas["campos"].get(k, "") for k in CAMPOS_PROYECTO}
        cambio_proy = nuevos_proy != antes_proy or any(
            {k: h.get("ajustes", {}).get("campos", {}).get(k, "") for k in CAMPOS_PROYECTO} != nuevos_proy
            for h in hojas
        )
        if hoja.get("ajustes") == limpio and not cambio_proy:
            return False
        laminas["campos"].update(nuevos_proy)

        def cambiar(m, p):
            del m
            p["laminas"] = copy.deepcopy(laminas)
            for h in p.get("hojas", []):
                if h["id"] == ident:
                    h["ajustes"] = copy.deepcopy(limpio)
                else:
                    h.setdefault("ajustes", {}).setdefault("campos", {}).update(copy.deepcopy(nuevos_proy))

        e.ed._txn("configurar hoja y cajetín", cambiar, view_only=True)
        return cambio_proy

    def _actualizar_resumen_vacio(self) -> None:
        e = self.ventana.edicion
        if e is None:
            self.vacio.actualizar_resumen(None)
            return
        from .hojas import catalogo_traer, dibujo_vinculado
        info = catalogo_traer(e)
        if not info["etapas"] or not info["todo"]:
            self.vacio.actualizar_resumen(info)
            return
        modelo_vinc = dibujo_vinculado(e, info["todo"])
        cfg_a4 = self._ajustes_formato(e, "A4", "vertical")
        cfg_a3 = self._ajustes_formato(e, "A3", "horizontal")
        res_a4 = self._calcular_encaje_modelo(modelo_vinc, cfg_a4)
        res_a3 = self._calcular_encaje_modelo(modelo_vinc, cfg_a3)
        self.vacio.actualizar_resumen(
            info,
            res_a4[0] if res_a4 is not None else None,
            res_a3[0] if res_a3 is not None else None,
        )

    def cargar(self, ident):
        self.aplicar()
        self.cargando = True
        try:
            self.liberar_editor()
            e = self.ventana.edicion
            self.origen = e
            self.hoja_id = ident
            v = self.ventana.v
            if e is None and v is None:
                self._actualizar_resumen_vacio()
                self.vacio.show()
                return
            if ident is None:
                self.graficos = []
                self.titulo.setText("Planos")
                self.vacio.setText("Todavía no hay hojas de plano")
                self._actualizar_resumen_vacio()
                self.vacio.show()
                self.actualizar_acciones()
                return
            hoja = next(h for h in e.ed.sheet_links() if h["id"] == ident)
            cfg = self._cargar_campos_proyecto(e, hoja["ajustes"])
            nombre = hoja["nombre"]
            self.graficos = self.graficos_hoja(hoja)
            modelo = self.modelo_hoja()
            estado = {} if self.ventana.modo == "editar" else v.state()

            def guardar(valores):
                if e is not None and self.ventana.edicion is e:
                    cambio_proy = self._guardar_hoja_y_proyecto(e, ident, valores)
                    e.ed.set_page_graphics(ident, self.graficos)
                    e.cambia()
                    self.ventana._titulo_ventana()
                    if cambio_proy:
                        self.miniatura(True)

            self.editor = DialogoLaminas(
                modelo, estado, cfg, guardar, self.cuerpo, False, integrado=True
            )
            self.editor.documentos_proyecto = self.documentos_hojas
            self.editor.centrar = self.centrar_grafico
            self.editor.vista.colocar = self.colocar
            self.editor.vista.elegir_capa = self.elegir_grafico
            self.editor.vista.eliminar_grafico = self.eliminar_grafico
            self.editor.vista.desplazar_grupo = self.desplazar_seleccion
            self.editor.vista.setToolTip(
                "Mayús + clic para seleccionar varios elementos · Mayús + arrastrar para trazar un lazo"
            )
            self.editor.vista.editable = self.ventana.modo == "editar"
            self.editor.vista.menu_contextual = self._abrir_menu_lienzo
            self.editor.vista.accion_portapapeles = self.portapapeles_texto
            self.editor.seleccion_texto_cambiada.connect(self.ventana._actualizar_portapapeles)
            self.editor.seleccion_texto_cambiada.connect(self.actualizar_acciones)
            self.editor.propiedades.addWidget(self.propiedades_grafico)
            self.editor.b_plegar_inspector.clicked.connect(lambda: self.plegar_inspector(False))
            self.editor.pestana_inspector.clicked.connect(lambda: self.plegar_inspector(True))
            self.editor.mostrar_inspector(self.inspector_abierto)
            self.editor.nombre_plano = nombre
            self.layout_editor.addWidget(self.editor)
            self.vacio.hide()
            self.caja_zoom.setParent(self.editor.area.viewport())
            self.caja_zoom.show()
            self.caja_zoom.raise_()
            self.editor.modificado.connect(self.cambiado)
            self.editor.area.installEventFilter(self)
            self.editor.area.viewport().installEventFilter(self)
            self.editor.vista.installEventFilter(self)
            for w in (self.editor.modo, self.editor.escala, self.editor.unidad):
                w.hide()
                etiqueta = self.editor.form_hoja.labelForField(w)
                if etiqueta is not None:
                    etiqueta.hide()
            self.elegir_grafico(0)
            self.navegacion()
            self.actualizar_titulo()
            self.actualizar_acciones()
            self.miniatura(True)
            self._aplicar_compacto()
            self._aplicar_plegado_responsive()
            self.dimensionar()
            self.dimension_timer.start()
        except (ValueError,OSError,RuntimeError,StopIteration) as exc:
            self.vacio.setText(str(exc));self.vacio.show();self.actualizar_acciones()
        finally:self.cargando=False

    def cambiado(self):
        if self.cargando:return
        self.navegacion();self.actualizar_acciones();self.actualizar_titulo();self.dimensionar();self.guardar_timer.start()

    def aplicar(self):
        self.guardar_timer.stop()
        if self.editor is None or self.aplicando or self.origen is not self.ventana.edicion:return
        self.aplicando=True
        try:
            self.editor.aplicar()
            e=self.ventana.edicion
            if e is self.origen and self.hoja_id and any(h['id']==self.hoja_id for h in e.ed.sheet_links()):
                antes=e.ed.dirty;e.ed.set_page_graphics(self.hoja_id,self.graficos)
                if e.ed.dirty or antes:e.cambia();self.ventana._titulo_ventana()
        finally:self.aplicando=False
        self.actualizar_titulo();self.miniatura()

    def actualizar_titulo(self):
        if self.editor:
            e=self.ventana.edicion;pendiente=e and e.ed.dirty
            self.titulo.setText(self.editor.nombre_plano+(' *' if pendiente else ''))

    def eliminar_seleccion_plano(self):
        """Elimina de la hoja el texto o gráfico seleccionado en este momento."""
        if not self.editor or self.ventana.modo != "editar":
            return
        t = self.editor.editor_textos
        if t is not None and t.actual is not None:
            t.eliminar()
            return
        if self.editor.vista.seleccionado and self.graficos:
            self.eliminar_grafico()

    def actualizar_acciones(self):
        e = self.ventana.edicion
        ed = self.editor
        editar = self.ventana.modo == "editar"
        puede_copiar, puede_pegar = self.estado_portapapeles()
        hay_sel = bool(ed is not None and editar and (
            (ed.editor_textos is not None and ed.editor_textos.actual is not None)
            or (ed.vista.seleccionado and bool(self.graficos))
        ))
        con_doc = ed is not None and ed.documento is not None
        estado = {
            self.a_hoja: e is not None,
            self.vacio.b_crear_primera: e is not None,
            self.vacio.b_crear_a3: e is not None,
            self.vacio.b_crear_vacia: e is not None,
            self.a_nueva: ed is not None and editar,
            self.tamano: ed is not None and bool(self.graficos),
            self.b_tamano_50: ed is not None and bool(self.graficos),
            self.b_tamano_100: ed is not None and bool(self.graficos),
            self.b_tamano_200: ed is not None and bool(self.graficos),
            self.b_encajar_grafico: ed is not None and bool(self.graficos),
            self.a_exportar: ed is not None and ed.b_exportar.isEnabled(),
            self.a_imprimir: ed is not None and ed.b_imprimir.isEnabled(),
            self.a_centrar: ed is not None and ed.b_centrar.isEnabled(),
            self.a_texto: ed is not None and editar,
            self.a_deshacer: bool(e is not None and editar and e.ed.undo_stack),
            self.a_rehacer: bool(e is not None and editar and e.ed.redo_stack),
            self.a_cortar: puede_copiar,
            self.a_copiar: puede_copiar,
            self.a_pegar: puede_pegar,
            self.a_borrar: hay_sel,
            self.b_menos_zoom: con_doc,
            self.b_mas_zoom: con_doc,
            self.b_encajar_zoom: con_doc,
            self.b_cajetin: con_doc,
            self.l_zoom: con_doc,
        }
        self._habilitadas = {accion: bool(activo) for accion, activo in estado.items()}
        for control, activo in estado.items():
            control.setEnabled(bool(activo))
        if ed is not None:
            ed.vista.editable = editar
        if self.ventana.panel_planos is self:
            self.ventana._actualizar_portapapeles()

    def miniatura(self,todas=False):
        if not self.editor or not self.editor.documento or self.origen is not self.ventana.edicion:return
        from .laminas import DocumentoHoja
        hojas={h['id']:h for h in self.ventana.edicion.ed.sheet_links()}
        for i in range(self.lista.count()):
            item=self.lista.item(i);ident=item.data(Qt.ItemDataRole.UserRole)
            if not todas and ident!=self.hoja_id:continue
            try:
                h=hojas.get(ident)
                if h is None:continue
                d = self.editor.documento if ident == self.hoja_id else DocumentoHoja(
                    self.modelo_hoja(h), self.editor.estado, h["ajustes"], False
                )
                pix=QPixmap(116,82);pix.fill(QColor(estilo.MESA));p=QPainter(pix)
                try:
                    escala=min(112/d.ancho,78/d.alto);p.translate((116-d.ancho*escala)/2,(82-d.alto*escala)/2);p.scale(escala,escala);d.pintar(p,0)
                finally:p.end()
                item.setIcon(QIcon(pix))
            except (ValueError,RuntimeError):item.setIcon(icono_planos())

    def zoom_actual(self) -> float:
        """Factor de zoom real mostrado en pantalla (también al ajustar la hoja)."""
        if not self.editor or not self.editor.documento:
            return self.factor_zoom
        if self.automatico:
            d = self.editor.documento
            v = self.editor.area.viewport()
            if v.width() <= 24 or v.height() <= 24:
                return self.factor_zoom
            return max(
                0.01,
                min((v.width() - 24) / d.ancho, (v.height() - 24) / d.alto) / (96.0 / 25.4),
            )
        return self.factor_zoom

    def _actualizar_etiqueta_zoom(self) -> None:
        self.l_zoom.setText(f"{round(self.zoom_actual() * 100)} %")

    def ajustar_hoja(self) -> None:
        """Vuelve al ajuste automático de la hoja completa dentro de la ventana."""
        self.automatico = True
        self.dimensionar()

    def fijar_zoom(self, factor: float | None) -> None:
        """Fija un factor de zoom manual o vuelve al ajuste automático si es None."""
        if factor is None:
            self.ajustar_hoja()
            return
        self.automatico = False
        self.factor_zoom = max(0.1, min(8.0, float(factor)))
        self.dimensionar()

    def zoom(self, factor):
        if self.editor and self.editor.documento:
            if self.automatico:
                self.factor_zoom = self.zoom_actual()
            self.automatico = False
            self.factor_zoom = max(0.1, min(8.0, self.factor_zoom * factor))
            self.dimensionar()

    def _colocar_zoom(self):
        if not self.editor or self.caja_zoom.isHidden():
            return
        ancho_area = self.editor.area.viewport().width()
        self.caja_zoom.layout().invalidate()
        self.caja_zoom.adjustSize()
        self.caja_zoom.move(
            max(estilo.E2, ancho_area - self.caja_zoom.width() - estilo.E2),
            estilo.E2,
        )
        self.caja_zoom.raise_()

    def enfocar_cajetin(self):
        """Acerca la vista al cajetín (esquina inferior derecha) para revisar firmas y datos."""
        if not self.editor or not self.editor.documento:
            return
        d = self.editor.documento
        tb = d.plantilla.p.get("title_box") if getattr(d, "plantilla", None) else None
        if tb and len(tb) == 4:
            caja = QRectF(*tb)
        else:
            caja = QRectF(d.marco.center().x(), d.marco.bottom() - min(45.0, d.marco.height() * 0.25),
                          d.marco.width() / 2.0, min(45.0, d.marco.height() * 0.25))
        vp = self.editor.area.viewport()
        margen = 32
        px_por_mm = 96.0 / 25.4
        kx = max(1.0, (vp.width() - margen) / max(20.0, caja.width())) / px_por_mm
        ky = max(1.0, (vp.height() - margen) / max(15.0, caja.height())) / px_por_mm
        self.automatico = False
        self.factor_zoom = max(1.0, min(4.0, min(kx, ky)))
        self.dimensionar()

        def _centrar_scroll():
            if not self.editor or not self.editor.documento:
                return
            vista = self.editor.vista
            doc = self.editor.documento
            k = min((vista.width() - 24) / doc.ancho, (vista.height() - 24) / doc.alto)
            cx = (vista.width() - doc.ancho * k) / 2 + caja.center().x() * k
            cy = (vista.height() - doc.alto * k) / 2 + caja.center().y() * k
            area = self.editor.area
            area.horizontalScrollBar().setValue(round(cx - area.viewport().width() / 2))
            area.verticalScrollBar().setValue(round(cy - area.viewport().height() / 2))

        _centrar_scroll()
        QTimer.singleShot(0, self, _centrar_scroll)

    def dimensionar(self):
        if not self.editor or not self.editor.documento:
            return
        d = self.editor.documento
        v = self.editor.vista
        pol = Qt.ScrollBarPolicy.ScrollBarAlwaysOff if self.automatico else Qt.ScrollBarPolicy.ScrollBarAsNeeded
        self.editor.area.setHorizontalScrollBarPolicy(pol)
        self.editor.area.setVerticalScrollBarPolicy(pol)
        if self.automatico:
            v.resize(self.editor.area.viewport().size())
        else:
            v.resize(round(d.ancho * 96 / 25.4 * self.factor_zoom) + 24,
                     round(d.alto * 96 / 25.4 * self.factor_zoom) + 24)
        self._actualizar_etiqueta_zoom()
        v.update()
        self._colocar_zoom()

    def eventFilter(self,obj,event):
        if not isValid(self.lista):
            return super().eventFilter(obj, event)
        if obj is self.lista.viewport():
            t_ev = event.type()
            if t_ev == QEvent.Type.MouseMove:
                pos = event.position().toPoint()
                item = self.lista.itemAt(pos)
                nuevo = None
                if item is not None:
                    r = self.lista.visualItemRect(item)
                    fila = self.lista.row(item)
                    if self.delegado_hojas.rect_duplicar(r).contains(pos):
                        nuevo = (fila, "duplicar")
                    elif self.delegado_hojas.rect_eliminar(r).contains(pos):
                        nuevo = (fila, "eliminar")
                if nuevo != self.delegado_hojas._hover:
                    self.delegado_hojas._hover = nuevo
                    self.lista.viewport().update()
            elif t_ev == QEvent.Type.Leave and self.delegado_hojas._hover is not None:
                self.delegado_hojas._hover = None
                self.lista.viewport().update()
            elif t_ev == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                pos = event.position().toPoint()
                item = self.lista.itemAt(pos)
                if item is not None:
                    r = self.lista.visualItemRect(item)
                    ident = item.data(Qt.ItemDataRole.UserRole)
                    if self.delegado_hojas.rect_duplicar(r).contains(pos):
                        self.duplicar_hoja(ident)
                        return True
                    if self.delegado_hojas.rect_eliminar(r).contains(pos):
                        self.eliminar_hoja(ident)
                        return True
            elif t_ev == QEvent.Type.MouseButtonDblClick and event.button() == Qt.MouseButton.LeftButton:
                pos = event.position().toPoint()
                item = self.lista.itemAt(pos)
                if item is not None:
                    r = self.lista.visualItemRect(item)
                    if not self.delegado_hojas.rect_duplicar(r).contains(pos) and not self.delegado_hojas.rect_eliminar(r).contains(pos):
                        self.lista.setCurrentItem(item)
                        self.lista.editItem(item)
                        return True
            return super().eventFilter(obj, event)
        if obj is self.lista:
            if event.type() in (QEvent.Type.Resize,QEvent.Type.FontChange,QEvent.Type.StyleChange,QEvent.Type.Show):self.lista_timer.start()
            if event.type()==QEvent.Type.KeyPress and event.key()==Qt.Key.Key_Delete:self.eliminar_hoja();return True
            return super().eventFilter(obj,event)
        if not self.editor:return super().eventFilter(obj,event)
        if obj in (self.editor.area, self.editor.area.viewport()) and event.type() == QEvent.Type.Resize:
            self._colocar_zoom()
            self.dimension_timer.start()
        if event.type()==QEvent.Type.Wheel:
            from .diagrama import factor_zoom_rueda,desplazamiento_rueda,modo_rueda
            if modo_rueda(event)=="desplaza":  # Mayús + rueda: en horizontal; dos dedos de un panel táctil: en los dos ejes
                dx,dy=desplazamiento_rueda(event);a=self.editor.area;h,v=a.horizontalScrollBar(),a.verticalScrollBar();h.setValue(h.value()-dx);v.setValue(v.value()-dy);return True
            factor=factor_zoom_rueda(event)
            if factor==1.0:return True
            if self.editor.documento is None:return True  # (sin hoja cargada no hay punto que conservar)
            area=self.editor.area;vista=self.editor.vista;local=event.position()
            if obj is area.viewport():local=local-vista.pos()
            punto=vista.punto_hoja(local);pantalla=local+vista.pos()
            self.zoom(factor)
            d=self.editor.documento;k=min((vista.width()-24)/d.ancho,(vista.height()-24)/d.alto)
            nuevo=QPointF((vista.width()-d.ancho*k)/2+punto.x()*k,(vista.height()-d.alto*k)/2+punto.y()*k)
            h,v=area.horizontalScrollBar(),area.verticalScrollBar();delta=nuevo+vista.pos()-pantalla
            h.setValue(round(h.value()+delta.x()));v.setValue(round(v.value()+delta.y()));return True
        if event.type()==QEvent.Type.NativeGesture and event.gestureType()==Qt.NativeGestureType.ZoomNativeGesture:
            self.zoom(max(.2,1+event.value()));return True  # el pellizco de un panel táctil (macOS, Linux)
        if event.type()==QEvent.Type.MouseButtonPress and event.button()==Qt.MouseButton.LeftButton and obj is self.editor.vista:
            vista=self.editor.vista;t=vista.textos
            if vista.gesto_grupo(event):
                return False
            if t and vista.documento is not None:
                sobre_texto = any(i.contains(i.mapFromScene(vista.punto_hoja(event.position()))) for i in t.items)
                if vista.nuevo_texto or (vista.zona and t.vista.zona) or sobre_texto:
                    return False
        if event.type()==QEvent.Type.MouseButtonPress and (event.button()==Qt.MouseButton.MiddleButton or (event.button()==Qt.MouseButton.LeftButton and (not self.editor.documento or not any(c.destino(0).contains(self.editor.vista.punto_hoja(event.position())) for c in self.editor.documento.capas)))):
            if event.button()==Qt.MouseButton.LeftButton and self.editor.vista.textos:
                self.editor.vista.textos.elegir(-1)
                self.editor.vista.seleccionado = False
                self.editor.vista.limpiar_grupo()
            a=self.editor.area;self.pan=(event.globalPosition(),a.horizontalScrollBar().value(),a.verticalScrollBar().value());self.editor.vista.setCursor(Qt.CursorShape.ClosedHandCursor);return True
        if self.pan and event.type()==QEvent.Type.MouseMove:
            p,h,v=self.pan;delta=event.globalPosition()-p;a=self.editor.area;a.horizontalScrollBar().setValue(round(h-delta.x()));a.verticalScrollBar().setValue(round(v-delta.y()));return True
        if self.pan and event.type()==QEvent.Type.MouseButtonRelease:
            self.pan=None;self.editor.vista.unsetCursor();return True
        return super().eventFilter(obj,event)

    @staticmethod
    def graficos_hoja(hoja):
        import copy
        if 'grafcets' in hoja:return copy.deepcopy(hoja['grafcets'])
        return [{'refs':hoja['refs'],'porcentaje':max(50,min(200,100/float(hoja['ajustes']['escala']))),'offset_mm':[float(x) for x in hoja['ajustes']['offset_mm']]}] if hoja['refs'] else []

    def modelo_hoja(self,hoja=None):
        from .hojas import dibujo_vinculado
        graficos=self.graficos if hoja is None else self.graficos_hoja(hoja)
        refs=list(dict.fromkeys(r for g in graficos for r in g['refs']))
        modelo=dibujo_vinculado(self.ventana.edicion,refs)
        hojas=self.ventana.edicion.ed.sheet_links()
        modelo['_numero_hoja']=next((i+1 for i,h in enumerate(hojas) if h['id']==(self.hoja_id if hoja is None else hoja['id'])),1);modelo['_total_hojas']=len(hojas)
        modelo['_graficos']=[dict(g,modelo=dibujo_vinculado(self.ventana.edicion,g['refs'])) for g in graficos]
        return modelo

    def navegacion(self):
        if not self.editor:return
        n=self.lista.count();i=self.lista.currentRow()
        self.editor.pagina.setText(f'Hoja {i+1} de {n}');self.editor.anterior.setEnabled(i>0);self.editor.siguiente.setEnabled(i<n-1)

    def _cargar_tecnica_limpia(self, formato, orientacion, margen):
        from grafcet.plantillas_tecnicas import plantilla_tecnica, sin_rotulos_auxiliares
        from .carpetas import predeterminada
        try:
            plantilla = sin_rotulos_auxiliares(predeterminada(formato, orientacion, margen))
            plantilla["primitives"] = [
                t for t in plantilla["primitives"]
                if not (t.get("omit_empty") and t.get("field") in ("proyecto", "revision", "hoja", "libre"))
            ]
            return plantilla
        except (OSError, ValueError):
            w, h = FORMATOS.get(formato, FORMATOS["A4"])
            w, h = (h, w) if orientacion == "horizontal" else (w, h)
            return plantilla_tecnica(w, h, margen)

    def _plantilla_heredada(self, base):
        if base is None:
            return self._cargar_tecnica_limpia("A4", "vertical", 10.)
        formato = base["formato"]
        orientacion = base["orientacion"]
        margen = float(base["margen_mm"])
        previa = base.get("plantilla")
        propia = previa is not None and (previa.get("source") != "GrafConnect" or previa.get("zone") is not None)
        if propia:
            return copy.deepcopy(previa)
        return self._cargar_tecnica_limpia(formato, orientacion, margen)

    def _ajustes_formato(self, e, formato: str, orientacion: str, margen: float = 10.0) -> dict:
        from .propiedades_archivo import autor_del_archivo
        campos = copy.deepcopy(e.ed.sheet_settings()["campos"])
        por_defecto = (
            ("autor", autor_del_archivo(e)),
            ("titulo", e.titulo),
            ("proyecto", e.titulo),
            ("fecha", QDate.currentDate().toString("yyyy-MM-dd")),
        )
        for clave, valor in por_defecto:
            if not campos.get(clave):
                campos[clave] = valor
        return ajustes_lamina({
            "formato": formato,
            "orientacion": orientacion,
            "margen_mm": margen,
            "modo": "escala",
            "escala": 1.0,
            "offset_mm": [0.0, 0.0],
            "plantilla": self._cargar_tecnica_limpia(formato, orientacion, margen),
            "campos": campos,
        })

    def _ajustes_nueva_hoja(self, e):
        from .propiedades_archivo import autor_del_archivo
        hojas = e.ed.sheet_links()
        if self.editor is not None:
            base = self.editor.valores()
        elif hojas:
            activa = next((h for h in hojas if h["id"] == self.hoja_id), hojas[-1])
            base = copy.deepcopy(activa["ajustes"])
        else:
            base = None
        formato = base["formato"] if base is not None else "A4"
        orientacion = base["orientacion"] if base is not None else "vertical"
        margen = float(base["margen_mm"]) if base is not None else 10.0
        campos = copy.deepcopy(base["campos"] if base is not None else e.ed.sheet_settings()["campos"])
        proy_campos = e.ed.sheet_settings().get("campos", {})
        for clave in CAMPOS_PROYECTO:
            if proy_campos.get(clave):
                campos[clave] = proy_campos[clave]
        por_defecto = (
            ("autor", autor_del_archivo(e)),
            ("titulo", e.titulo),
            ("proyecto", e.titulo),
            ("fecha", QDate.currentDate().toString("yyyy-MM-dd")),
        )
        for clave, valor in por_defecto:
            if not campos.get(clave):
                campos[clave] = valor
        return ajustes_lamina({
            "formato": formato,
            "orientacion": orientacion,
            "margen_mm": margen,
            "modo": "escala",
            "escala": 1.0,
            "offset_mm": [0.0, 0.0],
            "plantilla": self._plantilla_heredada(base),
            "campos": campos,
        })

    def _nombre_nueva_hoja(self, hojas):
        usados = {h["nombre"] for h in hojas}
        n = len(hojas) + 1
        while f"Hoja {n}" in usados:
            n += 1
        return f"Hoja {n}"

    def nueva_hoja(self):
        e = self.ventana.edicion
        if e is None:
            return
        self._ocultar_deshacer_hoja()
        self.aplicar()
        cfg = self._ajustes_nueva_hoja(e)
        nombre = self._nombre_nueva_hoja(e.ed.sheet_links())
        ident = e.ed.add_plan_page(None, cfg, nombre)
        e.cambia()
        self.mostrar(ident)
        QTimer.singleShot(
            0,
            self,
            lambda: self.scroll_hojas.verticalScrollBar().setValue(self.scroll_hojas.verticalScrollBar().maximum()),
        )

    def documentos_hojas(self):
        """Construye los documentos de todas las hojas del proyecto en orden."""
        self.aplicar()
        e = self.ventana.edicion
        hojas = e.ed.sheet_links() if e else []
        if not hojas:
            return [self.editor.documento] if self.editor and self.editor.documento else []
        estado = {} if self.ventana.modo == "editar" or self.ventana.v is None else self.ventana.v.state()
        docs = []
        for h in hojas:
            if self.editor and self.editor.documento and h["id"] == self.hoja_id:
                docs.append(self.editor.documento)
                continue
            try:
                docs.append(DocumentoHoja(self.modelo_hoja(h), estado, h["ajustes"], False))
            except ValueError as exc:
                raise ValueError(f"La hoja «{h['nombre']}» no se puede exportar: {exc}") from exc
        return docs

    def exportar_pdf_proyecto(self, ruta, solo_actual=False):
        """Exporta a PDF todas las hojas del proyecto o solo la activa."""
        if solo_actual and self.editor and self.editor.documento:
            docs = [self.editor.documento]
        else:
            docs = self.documentos_hojas()
        titulo = self.editor.ajustes["campos"]["titulo"] if self.editor else ""
        return exportar_pdf_documentos(docs, ruta, titulo)

    def estado_portapapeles(self):
        """Indica si hay un texto seleccionado para copiar/cortar y si hay uno en portapapeles para pegar."""
        if self.editor is None or self.editor.editor_textos is None or self.ventana.modo != "editar":
            return False, False
        return self.editor.editor_textos.actual is not None, self._portapapeles_texto is not None

    def portapapeles_texto(self, operacion, punto=None):
        """Copia, corta o pega un texto sobre la hoja activa de forma reversible."""
        if self.editor is None or self.editor.editor_textos is None or self.ventana.modo != "editar":
            return False
        t = self.editor.editor_textos
        if operacion in ("copiar", "cortar"):
            copia = t.copiar_actual()
            if copia is None:
                return False
            self._portapapeles_texto = copia
            self._pegados_consecutivos = 0 if operacion == "cortar" else 1
            if operacion == "cortar":
                t.eliminar()
            self.ventana._actualizar_portapapeles()
            self.actualizar_acciones()
            return True
        if operacion != "pegar" or self._portapapeles_texto is None:
            return False
        nuevo = copy.deepcopy(self._portapapeles_texto)
        ancho, alto = self.editor.plantilla["size"]
        if punto is not None:
            x, y = float(punto.x()), float(punto.y())
        else:
            paso = 5.0 * self._pegados_consecutivos
            x = float(nuevo["x"]) + paso
            y = float(nuevo["y"]) + paso
            self._pegados_consecutivos += 1
        nuevo["x"] = max(1.0, min(max(1.0, float(ancho) - 1.0), x))
        nuevo["y"] = max(1.0, min(max(1.0, float(alto) - 1.0), y))
        self.editor.vista.seleccionado = False
        t.insertar_texto(nuevo)
        self.editor.vista.setFocus()
        self.editor.vista.update()
        self.ventana._actualizar_portapapeles()
        self.actualizar_acciones()
        return True

    def crear_menu_lienzo(self, pos_vista):
        """Construye el menú contextual del lienzo de Planos según el elemento bajo el puntero."""
        if self.editor is None or self.editor.documento is None or self.editor.documento.total != 1:
            return None
        vista = self.editor.vista
        t = self.editor.editor_textos
        punto = vista.punto_hoja(QPointF(pos_vista))
        editable = self.ventana.modo == "editar"
        if editable and len(vista.grupo) > 1 and vista.elemento_en(punto) in vista.grupo:
            menu = MenuGrafcet(vista)
            alinear = menu.addMenu("Alinear")
            for rotulo, eje, fraccion in (
                ("A la izquierda", 0, 0), ("Al centro horizontal", 0, .5), ("A la derecha", 0, 1),
                ("Arriba", 1, 0), ("Al centro vertical", 1, .5), ("Abajo", 1, 1),
            ):
                alinear.addAction(rotulo, lambda _=False, e=eje, f=fraccion: self.alinear_seleccion(e, f))
            return menu
        vista.limpiar_grupo()
        item = next((i for i in reversed(t.items) if i.contains(i.mapFromScene(punto))), None) if t else None
        if item is not None:
            return self._menu_texto_lienzo(vista, t, item, punto, editable)
        d = self.editor.documento
        capa = next((i for i in reversed(range(len(d.capas))) if d.capas[i].destino(0).contains(punto)), -1)
        if capa >= 0:
            return self._menu_grafcet_lienzo(vista, t, capa, punto, editable)
        return self._menu_vacio_lienzo(vista, t, punto, editable)

    def _menu_texto_lienzo(self, vista, t, item, punto, editable):
        vista.seleccionado = False
        t.elegir(t.items.index(item))
        vista.update()
        menu = MenuGrafcet(vista)
        a_cortar = menu.addAction("Cortar", lambda: self.portapapeles_texto("cortar"))
        a_copiar = menu.addAction("Copiar", lambda: self.portapapeles_texto("copiar"))
        destino = QPointF(punto.x() + 5.0, punto.y() + 5.0)
        a_pegar = menu.addAction("Pegar", lambda: self.portapapeles_texto("pegar", destino))
        menu.addSeparator()
        a_eliminar = menu.addAction("Eliminar", t.eliminar)
        for accion in (a_cortar, a_copiar, a_eliminar):
            accion.setEnabled(editable)
        a_pegar.setEnabled(editable and self._portapapeles_texto is not None)
        return menu

    def _objetivo_dependencia_en(self, capa_idx: int, punto_mm: QPointF) -> tuple[str, str] | None:
        d = self.editor.documento if self.editor is not None else None
        if d is None or not hasattr(d, "capas") or not (0 <= capa_idx < len(d.capas)):
            return None
        capa = d.capas[capa_idx]
        dest = capa.destino(0)
        if not dest.contains(punto_mm):
            return None
        from .diagrama import H, SX, cajas_parciales, posiciones
        src = capa.fuente(0)
        sx = src.left() + (punto_mm.x() - dest.left()) / capa.factor
        sy = src.top() + (punto_mm.y() - dest.top()) / capa.factor
        mod = capa.modelo
        for mc in mod.get("macros", []):
            mx, my = mc["x"] + SX, mc["y"]
            if abs(sx - mx) <= H and abs(sy - my) <= H:
                etiqueta = mod.get("names", {}).get(mc["id"], mc["id"])
                return mc["id"], etiqueta
        cajas = cajas_parciales(mod, posiciones(mod))
        candidatos = []
        for p in mod.get("partials", []):
            if p.get("kind") != "enclosure":
                continue
            b = cajas.get(p["id"])
            if b and b["x0"] <= sx <= b["x1"] and b["y0"] <= sy <= b["y1"]:
                area = (b["x1"] - b["x0"]) * (b["y1"] - b["y0"])
                candidatos.append((area, p["id"], f"recinto {p.get('label', p['id'])}"))
        if candidatos:
            candidatos.sort(key=lambda item: item[0])
            _, pid, nombre = candidatos[0]
            return pid, nombre
        return None

    def _poner_excepcion_dependencia(self, clave: str, modo: str | None) -> None:
        if self.editor is None:
            return
        if modo is None:
            self.editor.dependencias_excepciones.pop(clave, None)
        else:
            self.editor.dependencias_excepciones[clave] = modo
        self.editor.actualizar()
        self.aplicar()

    def _menu_grafcet_lienzo(self, vista, t, capa, punto, editable):
        if t is not None:
            t.elegir(-1)
        vista.capa = capa
        vista.seleccionado = True
        self.elegir_grafico(capa)
        menu = MenuGrafcet(vista)
        a_centrar = menu.addAction("Centrar", self.centrar_grafico)
        a_centrar.setEnabled(self.editor.b_centrar.isEnabled())
        a_pegar = menu.addAction("Pegar", lambda: self.portapapeles_texto("pegar", punto))
        a_pegar.setEnabled(editable and self._portapapeles_texto is not None)
        objetivo = self._objetivo_dependencia_en(capa, punto)
        if objetivo is not None:
            clave, etiqueta = objetivo
            exc = self.editor.dependencias_excepciones
            actual = exc.get(clave)
            sub = MenuGrafcet(f"Dependencia ({etiqueta})", menu)
            sub.agregar_grupo_exclusivo([
                ("Como la hoja", lambda _=False, c=clave: self._poner_excepcion_dependencia(c, None), actual is None),
                ("Mostrar", lambda _=False, c=clave: self._poner_excepcion_dependencia(c, "mostrar"), actual == "mostrar"),
                ("Ocultar", lambda _=False, c=clave: self._poner_excepcion_dependencia(c, "ocultar"), actual == "ocultar"),
            ])
            sub.setEnabled(editable)
            menu.addMenu(sub)
        menu.addSeparator()
        a_quitar = menu.addAction("Quitar del plano", self.eliminar_grafico)
        a_quitar.setEnabled(editable)
        return menu

    def _menu_vacio_lienzo(self, vista, t, punto, editable):
        if t is not None:
            t.elegir(-1)
        vista.seleccionado = False
        if not self.editor.editando_plantilla:
            self.editor.propiedades.setCurrentIndex(0)
        vista.update()
        menu = MenuGrafcet(vista)
        a_pegar = menu.addAction("Pegar", lambda: self.portapapeles_texto("pegar", punto))
        a_pegar.setEnabled(editable and self._portapapeles_texto is not None)
        a_texto = menu.addAction("Añadir texto", self.editor.anadir_texto)
        a_texto.setEnabled(editable)
        return menu

    def _abrir_menu_lienzo(self, pos_vista, pos_global):
        menu = self.crear_menu_lienzo(pos_vista)
        if menu is not None:
            menu.exec(pos_global)

    def _rellenar_menu_traer(self) -> None:
        self.menu_traer.clear()
        e = self.ventana.edicion
        editable = self.editor is not None and e is not None and self.ventana.modo == "editar"
        from .hojas import catalogo_traer
        info = catalogo_traer(e)
        todo_refs = info["todo"]
        sufijo = "etapa" if info["etapas"] == 1 else "etapas"
        a_todo = self.menu_traer.addAction(
            f"Todo el diagrama ({info['etapas']} {sufijo})",
            lambda _=False, r=todo_refs: self.traer_directo(r),
        )
        a_todo.setEnabled(editable and bool(todo_refs))
        if len(info["parciales"]) > 1:
            self.menu_traer.addSeparator()
            for parte in info["parciales"]:
                s_p = "etapa" if parte["etapas"] == 1 else "etapas"
                accion = self.menu_traer.addAction(
                    f"{parte['etiqueta']} ({parte['etapas']} {s_p})",
                    lambda _=False, r=parte["refs"]: self.traer_directo(r),
                )
                accion.setEnabled(editable and bool(parte["refs"]))
        elif info["cadenas"]:
            self.menu_traer.addSeparator()
            for cad in info["cadenas"]:
                accion = self.menu_traer.addAction(
                    cad["etiqueta"],
                    lambda _=False, r=cad["refs"]: self.traer_directo(r),
                )
                accion.setEnabled(editable and bool(cad["refs"]))
        self.menu_traer.addSeparator()
        a_region = self.menu_traer.addAction("Seleccionar región en GRAFCET…", self.traer)
        a_region.setEnabled(editable)

    def traer_directo(self, refs: list[str]) -> None:
        """Inserta una selección directamente en la hoja activa sin abandonar Planos."""
        if not refs:
            return
        try:
            self.insertar(refs)
        except (ValueError, RuntimeError) as exc:
            avisar(self, "Traer GRAFCET", str(exc))

    def traer(self):
        self.ventana.preparar_traer(self.hoja_id)

    def elegir_grafico(self,indice):
        if not self.editor or not self.graficos:return
        indice=max(0,min(indice,len(self.graficos)-1));self.editor.vista.capa=indice
        self.grafico_actual=indice
        if self.editor.vista.seleccionado:self.editor.propiedades.setCurrentWidget(self.propiedades_grafico)
        self.tamano.blockSignals(True);self.tamano.setValue(self.graficos[indice]['porcentaje']);self.tamano.blockSignals(False);self.editor.vista.update()
        self.actualizar_acciones()

    def actualizar_grafico(self):
        self.editor.modelo=self.modelo_hoja();self.editor.actualizar()

    def alinear_seleccion(self, eje, fraccion):
        vista = self.editor.vista
        seleccion = {k: r for k, r in vista.cajas_elementos().items() if k in vista.grupo}
        if len(seleccion) < 2:
            return
        cajas = iter(seleccion.values())
        total = next(cajas)
        for caja in cajas:
            total = total.united(caja)

        def coordenada(caja):
            if eje == 0:
                return caja.left() + fraccion * caja.width()
            return caja.top() + fraccion * caja.height()

        objetivo = coordenada(total)
        desplazamientos = {}
        for clave, caja in seleccion.items():
            delta = objetivo - coordenada(caja)
            desplazamientos[clave] = QPointF(delta, 0) if eje == 0 else QPointF(0, delta)
        self.desplazar_seleccion(desplazamientos)

    def desplazar_seleccion(self, desplazamientos):
        editor = self.editor
        if editor is None or editor.documento is None or editor.editando_plantilla or self.ventana.modo != "editar":
            return
        documento = editor.documento
        vista = editor.vista
        cajas = vista.cajas_elementos()
        hoja = QRectF(0, 0, documento.ancho, documento.alto)
        cambios = {k: d for k, d in desplazamientos.items() if k in cajas and d.manhattanLength() > 1e-8}
        if not cambios:
            return
        for (tipo, i), delta in cambios.items():
            destino = cajas[tipo, i].translated(delta)
            valido = documento.capas[i].posicion_valida(destino) if tipo == "grafcet" else hoja.contains(destino)
            if not valido:
                self.ventana.statusBar().showMessage("La selección no cabe en esa posición de la hoja.", 5000)
                return

        self.aplicar()
        textos = editor.editor_textos
        cambia_texto = False
        with self.ventana.edicion.ed.group("mover selección del plano"):
            for (tipo, i), delta in cambios.items():
                if tipo == "grafcet":
                    x, y = self.graficos[i]["offset_mm"]
                    self.graficos[i]["offset_mm"] = [x + delta.x(), y + delta.y()]
                else:
                    item = textos.items[i]
                    posicion = item.pos() + delta
                    item.t.update(x=posicion.x(), y=posicion.y())
                    item.sincronizar()
                    cambia_texto = True
            if cambia_texto:
                editor.modelo = self.modelo_hoja()
                editor.textos_cambiados()
            else:
                self.actualizar_grafico()
            self.aplicar()

    def cambiar_tamano(self,valor):
        if not self.editor or not self.graficos:return
        i=max(0,self.grafico_actual);anterior=self.graficos[i]['porcentaje'];self.graficos[i]['porcentaje']=valor
        self.actualizar_grafico()
        if self.editor.documento is None:
            self.graficos[i]['porcentaje'] = anterior
            self.actualizar_grafico()
            self.elegir_grafico(i)
            avisar(
                self,
                'Tamaño del GRAFCET',
                'Ese tamaño no cabe en la zona de dibujo. Mueve el GRAFCET o elige una hoja mayor.',
            )
            return
        self.aplicar()

    def centrar_grafico(self):
        if not self.editor or not self.editor.documento or not self.graficos:return
        i=max(0,self.grafico_actual);d=self.editor.documento.capas[i]
        actual=d.destino(0);centrado=d.ajustar_posicion(actual.translated(d.contenido.center()-actual.center()),actual);delta=centrado.topLeft()-actual.topLeft();offset=self.graficos[i]['offset_mm']
        self.colocar([float(offset[0])+delta.x(),float(offset[1])+delta.y()])

    def colocar(self,offset):
        if not self.graficos:return
        self.graficos[max(0,self.editor.vista.capa)]['offset_mm']=offset;self.actualizar_grafico();self.aplicar()

    @staticmethod
    def _calcular_encaje_modelo(modelo_vinc: dict, cfg: dict, existentes: list[QRectF] = ()) -> tuple[float, list[float]] | None:
        for pct in PORCENTAJES_ENCAJE:
            cfg_p = copy.deepcopy(cfg)
            cfg_p.update(
                modo="escala",
                escala=100.0 / pct,
                unidad_mm=25.4 / 96,
                offset_mm=[0.0, 0.0],
                _interior_completo=True,
            )
            try:
                d = DocumentoLaminas(modelo_vinc, {}, cfg_p, False)
            except ValueError:
                continue
            if d.total != 1:
                continue
            r = d.destino(0)
            if not existentes:
                centrado = d.ajustar_posicion(r.translated(d.contenido.center() - r.center()), r)
                if d.posicion_valida(centrado):
                    return pct, [float(centrado.left() - r.left()), float(centrado.top() - r.top())]
            max_y = max(1, int(d.contenido.height() - r.height()) + 1)
            max_x = max(1, int(d.contenido.width() - r.width()) + 1)
            for y in range(0, max_y, 5):
                for x in range(0, max_x, 5):
                    candidato = r.translated(x, y)
                    if d.posicion_valida(candidato) and not any(c.intersects(candidato) for c in existentes):
                        return pct, [float(x), float(y)]
        return None

    def encajar_grafico(self) -> None:
        """Ajusta la escala del GRAFCET seleccionado para que quepa y quede centrado en la zona útil."""
        if not self.editor or not self.graficos:
            return
        from .hojas import dibujo_vinculado
        e = self.ventana.edicion
        if e is None:
            return
        i = max(0, min(self.grafico_actual, len(self.graficos) - 1))
        cfg = self.editor.valores()
        modelo_vinc = dibujo_vinculado(e, self.graficos[i]["refs"])
        encaje = self._calcular_encaje_modelo(modelo_vinc, cfg)
        if encaje is None:
            avisar(self, "Encajar GRAFCET", AVISO_NO_CABE)
            return
        pct, offset = encaje
        self.graficos[i]["porcentaje"] = pct
        self.graficos[i]["offset_mm"] = offset
        self.tamano.blockSignals(True)
        self.tamano.setValue(pct)
        self.tamano.blockSignals(False)
        self.actualizar_grafico()
        self.aplicar()

    def crear_primera_con_grafcet(self, formato: str = "A4", orientacion: str = "vertical") -> None:
        """Crea la primera hoja en el formato pedido y coloca el diagrama entero autoencajado."""
        e = self.ventana.edicion
        if e is None:
            return
        from .hojas import catalogo_traer, dibujo_vinculado
        info = catalogo_traer(e)
        if not info["todo"]:
            self.nueva_hoja()
            return
        self._ocultar_deshacer_hoja()
        self.aplicar()
        cfg = self._ajustes_formato(e, formato, orientacion)
        modelo_vinc = dibujo_vinculado(e, info["todo"])
        encaje = self._calcular_encaje_modelo(modelo_vinc, cfg)
        if encaje is None:
            avisar(self, "Crear hoja", AVISO_NO_CABE)
            return
        pct, offset = encaje
        nombre = self._nombre_nueva_hoja(e.ed.sheet_links())
        ident = e.ed.add_plan_page(None, cfg, nombre)
        e.ed.set_page_graphics(ident, [{"refs": info["todo"], "porcentaje": pct, "offset_mm": offset}])
        e.cambia()
        self.mostrar(ident)
        if self.editor is not None and pct < 100.0:
            self.editor._fijar_error(f"GRAFCET encajado al {int(pct)} % para caber en la hoja.")

    def insertar(self, refs):
        from .hojas import dibujo_vinculado, expandir_recintos
        if not refs:
            raise ValueError("Selecciona elementos del GRAFCET")
        e = self.ventana.edicion
        refs_exp = expandir_recintos(e, list(dict.fromkeys(refs)))
        anterior = copy.deepcopy(self.graficos)
        cfg = self.editor.valores()
        existentes = (
            [c.destino(0).adjusted(-2, -2, 2, 2) for c in self.editor.documento.capas]
            if self.editor.documento is not None and hasattr(self.editor.documento, "capas")
            else []
        )
        modelo_vinc = dibujo_vinculado(e, refs_exp)
        encaje = self._calcular_encaje_modelo(modelo_vinc, cfg, existentes)
        if encaje is None:
            if not existentes:
                raise ValueError(AVISO_NO_CABE)
            raise ValueError(
                "No hay sitio libre para esta selección: no cabe ni encajándola al 50 %. "
                "Añade otra hoja o mueve los GRAFCET existentes."
            )
        pct, sitio = encaje
        nuevo = {"refs": refs_exp, "porcentaje": pct, "offset_mm": sitio}
        self.graficos.append(nuevo)
        try:
            e.ed.set_page_graphics(self.hoja_id, self.graficos)
            e.cambia()
            self.mostrar(self.hoja_id)
            self.elegir_grafico(len(self.graficos) - 1)
            if self.editor is not None and pct < 100.0:
                self.editor._fijar_error(f"GRAFCET encajado al {int(pct)} % para caber en la hoja.")
        except (ValueError, RuntimeError):
            self.graficos = anterior
            raise
