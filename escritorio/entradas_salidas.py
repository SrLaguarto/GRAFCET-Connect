"""Conexión de E/S: vista «autómata» con las variables a los lados y los canales del servidor Modbus en el centro.

A la izquierda, los sensores; a la derecha, los actuadores (listas de variables que se arrastran). En el centro, un marco
de borde fino con la cabecera «(IP:puerto) ID de esclavo:n» y dos columnas de canales: Input e Input Reg a la izquierda, Coil y
Holding Reg a la derecha. El nombre de la variable asignada se escribe fuera del marco, pegado a él. Estilo plano y compacto.
Un piloto redondo indica el tipo de la variable (Bool, Decimal, Entera, Cualquiera) y su viveza
si la señal está activa."""
from dataclasses import replace
import json
import copy
from PySide6.QtCore import (
    QEvent, QMimeData, QObject, QPoint, QRect, QRectF, QRegularExpression, QSize, Qt, QTimer, Signal,
)
from PySide6.QtGui import QColor, QDrag, QFont, QFontMetrics, QKeySequence, QPainter, QPen, QPixmap
from PySide6.QtGui import QRegularExpressionValidator
from fractions import Fraction
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QStackedWidget, QFrame, QHBoxLayout,
                               QLabel, QLineEdit, QPushButton, QScrollArea, QSizePolicy,
                               QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
                               QBoxLayout, QToolButton, QListWidget, QListWidgetItem,
                               QAbstractItemView, QHeaderView, QApplication, QGridLayout, QStyle,
                               QStyledItemDelegate, QScrollBar)
from shiboken6 import isValid

from . import estilo
from .componentes_comunes import MenuGrafcet, acotar_desplegable, colocar_desplegable
from .dialogo_base import DialogoBase, ajustar_a_pantalla
from .interaccion_propiedades import ArrastrePropiedades
from . import textos
from .estilo_config_es import crear_tarjeta, hoja_dialogo_es
from .campos_medidos import LineaMedida, SpinMedido
from .pilotos_es import pintar_piloto, tamano_piloto
from .paneles import ContextoNombres
from conexion.configuracion import ETIQUETA_CANAL, CONEXION_INICIAL, CANALES_INICIALES, Configuracion, Senal, es_ipv4, normalizar_host

AREAS = {"discrete": "Entradas digitales (Discrete Inputs)",
         "coil": "Salidas digitales (Coils)",
         "input-register": "Entradas numéricas (Input Registers)",
         "holding": "Salidas numéricas (Holding Registers)"}
FORMATOS = {"BOOL": "BOOL (apagado/encendido)", "INT16": "INT16 (entero con signo)",
            "UINT16": "UINT16 (entero sin signo)"}
TIPOS = textos.TERMINOS["tipos"] | {"bool": f'{textos.nombre_tipo("bool")} (0/1)'}
MIME_VARIABLE = "application/x-grafconnect-variable"
# Host, puerto y esclavo que propone el panel la primera vez, sin nada recordado ni mapa guardado: la configuración inicial del servidor Modbus.
# Después la ventana propone la última conexión que funcionó (`PanelES.conexion_defecto`).

# Aspecto. El color del piloto es el del tipo; su viveza, el estado: tenue (canal sin asignar), tipo (asignado) y vivo
# (la señal está activa). La leyenda de abajo explica los colores.
FONDO = estilo.SUPERFICIE_2
COLOR_TIPO = {"bool": estilo.TIPO_BOOL, "decimal": estilo.TIPO_DECIMAL, "int": estilo.TIPO_ENTERA}
COLOR_CUALQUIERA = estilo.TIPO_CUALQUIERA
LEYENDA = tuple((textos.nombre_tipo(tipo), tipo) for tipo in ("bool", "decimal", "int")) + (("Cualquiera", None),)
NIVEL_TENUE, NIVEL_ASIGNADO, NIVEL_ACTIVO = .28, .62, 1.0
ALTO_FILA = 24  # (a la escala normal; a pantalla completa la vista sube de tamaño: `PanelES.alto_fila`, ver `PanelES.escalar`)
ALTO_VARIABLE = 30
ANCHO_INTERIOR = 200  # la mitad del marco que cae dentro de él: indicador, nombre del canal y, en los registros, su valor
ROL_COLOR, ROL_ASIGNADA, ROL_ACTIVO = (Qt.ItemDataRole.UserRole + n for n in (1, 2, 3))
def estilo_panel(escala: str = "normal") -> str:
    """La hoja de la vista de E/S 2.0.1 (Vista 3 de la maqueta) con la letra de la escala `escala` (`estilo.ESCALAS`)."""
    e = estilo.ESCALAS[escala]
    return f"""
    QWidget#conexionES {{ background:#edf2f7; }}
    QWidget#conexionES, QWidget#conexionES QLabel, QWidget#conexionES QListWidget {{ font-size:{e["T_ES"]}px; }}
    QWidget#tarjetaES {{ background:#ffffff; border:1px solid #cdd6e0; border-radius:8px; }}
    QWidget#tarjetaES QLabel {{ border:0; }}
    QFrame#cabeceraTarjetaES {{ background:#f7f9fc; border:0; border-bottom:1px solid #e2e8f0;
        border-top-left-radius:7px; border-top-right-radius:7px; }}
    QLabel#badgeTarjetaES {{ background:#e4ecf3; color:#16263a; border-radius:9px; padding:1px 7px;
        font-size:11px; font-weight:700; font-family:{estilo.FAMILIA_MONO}; }}
    QWidget#conexionES QLabel#canalES {{ color:#4a5b6e; font-weight:600; }}
    QWidget#conexionES QLabel#asignacionES {{ color:#16263a; font-weight:600; }}
    QWidget#conexionES QLabel#asignacionES[aviso="true"] {{ color:{estilo.AVISO}; }}
    QWidget#conexionES QLabel#valorES {{ color:#4a5b6e; font-size:{e["T_ES"]}px; font-family:{estilo.FAMILIA_MONO}; font-weight:600; }}
    QWidget#conexionES QLabel#tituloPLC {{ color:{estilo.ACENTO}; font-family:{estilo.FAMILIA_TITULO}; font-size:{e["T_SECCION"]}px; font-weight:600; padding:6px; }}
    QFrame#cabeceraES {{ background:#f7f9fc; border:0; border-bottom:1px solid #cdd6e0; }}
    QFrame#cabeceraES QWidget {{ background:transparent; }}
    QFrame#cabeceraES QFrame#filaEstadoES[fallo="true"] {{ background:{estilo.ERROR_FONDO};
        border-top:1px solid {estilo.PELIGRO_BORDE}; }}
    QFrame#cabeceraES QLabel#pastillaConexionES {{ background:{estilo.SIMULACION_SUAVE}; color:{estilo.OK};
        border:1px solid {estilo.SIMULACION_BORDE}; border-radius:{estilo.R_L}px;
        padding:{estilo.E1}px {estilo.E2}px; font-weight:600; }}
    QFrame#cabeceraES QFrame#sepCabeceraES {{ background:#cdd6e0; border:0; }}
    QFrame#cabeceraES QComboBox {{ background:#ffffff; color:#16263a; border:1px solid #b8c6d6; border-radius:5px;
        padding:0 8px; font-size:{e["T_ES"]}px; font-weight:600; }}
    QFrame#cabeceraES QComboBox:hover {{ border-color:{estilo.ACENTO}; }}
    QFrame#cabeceraES QPushButton {{ background:#ffffff; color:#16263a; border:1px solid #b8c6d6; padding:0 12px;
        border-radius:5px; min-height:{e["ALTO_CONTROL_COMPACTO"] - 2}px; font-size:{e["T_ES"]}px; font-weight:600; }}
    QFrame#cabeceraES QPushButton:hover {{ background:#e4ecf3; border-color:#7b8a9c; }}
    QFrame#cabeceraES QPushButton:pressed {{ background:#d3dfea; }}
    QFrame#cabeceraES QPushButton[tecl="true"]:focus {{ border:2px dashed {estilo.FOCO}; padding:0 11px; min-height:{e["ALTO_CONTROL_COMPACTO"] - 4}px; }}
    QFrame#cabeceraES QPushButton:disabled {{ color:{estilo.DESHABILITADO}; background:#f1f5f9; border-color:#d4dde8; }}
    QFrame#cabeceraES QPushButton[primario="true"] {{ background:{estilo.ACENTO}; color:#ffffff; border-color:{estilo.ACENTO_OSCURO}; font-weight:600; }}
    QFrame#cabeceraES QPushButton[primario="true"]:hover {{ background:{estilo.ACENTO_HOVER}; }}
    QFrame#cabeceraES QPushButton[primario="true"][tecl="true"]:focus {{ border:2px dashed white; }}
    QWidget#conexionES QLabel#tituloES {{ color:#16263a; font-family:{estilo.FAMILIA_TITULO}; font-size:14px; font-weight:700; padding-left:2px; }}
    QWidget#conexionES QLineEdit[invalido="true"] {{ border:1px solid {estilo.ERROR}; }}
    QWidget#conexionES QLineEdit[invalido="true"]:focus {{ border:2px solid {estilo.ERROR}; }}
    QWidget#conexionES QLineEdit[invalido="true"][tecl="true"]:focus {{ border:2px dashed {estilo.ERROR}; }}
    QWidget#cuerpoES {{ background:transparent; }}
    QFrame#pieES {{ background:#ffffff; border:0; border-top:1px solid #cdd6e0; }}
    QWidget#cuerpoES QLabel, QFrame#pieES QLabel {{ color:#4a5b6e; background:transparent; }}
    QWidget#tarjetaES QLabel#badgeTarjetaES {{ background:#e4ecf3; color:#16263a; border-radius:9px; padding:1px 7px;
        font-size:11px; font-weight:700; font-family:{estilo.FAMILIA_MONO}; }}
    QWidget#conexionES QLabel#seccionES {{ font-family:{estilo.FAMILIA_TITULO}; font-size:13px; font-weight:700; padding:0; }}
    QWidget#conexionES QLabel#seccionES[rol="input"] {{ color:{estilo.ACENTO_OSCURO}; }}
    QWidget#conexionES QLabel#seccionES[rol="output"] {{ color:{estilo.SIMULACION}; }}
    QWidget#conexionES QLabel#subtituloTarjetaES {{ color:#5b6b7d; font-size:10.5px; font-weight:500; background:transparent; }}
    QWidget#conexionES QLabel#ayudaES {{ color:#5b6b7d; font-size:11.5px; }}
    QWidget#resumenES QLabel {{ color:{estilo.TINTA}; }}
    QWidget#resumenES QLabel[cifra="true"] {{ font-family:{estilo.FAMILIA_MONO}; font-weight:700; }}
    QFrame#moduloPLC {{ background:transparent; border:1.5px solid #7b8a9c; border-radius:8px; }}
    QStackedWidget#cabeceraPLC {{ background:#f1f5f9; border:0; border-bottom:1px solid #cdd6e0;
        border-top-left-radius:7px; border-top-right-radius:7px; }}
    QStackedWidget#cabeceraPLC QWidget {{ background:transparent; }}
    QStackedWidget#cabeceraPLC QLineEdit, QStackedWidget#cabeceraPLC QSpinBox {{
        background:#ffffff; border:1px solid #b8c6d6; border-radius:4px; color:#16263a; font-family:{estilo.FAMILIA_MONO}; }}
    QStackedWidget#cabeceraPLC QPushButton {{
        background:#ffffff; color:#16263a; border:1px solid #b8c6d6; border-radius:5px; padding:0 10px; font-weight:600; }}
    QStackedWidget#cabeceraPLC QPushButton:hover {{ background:#e4ecf3; border-color:{estilo.ACENTO}; }}
    QWidget#subhdrPLC {{ background:#ffffff; border:0; border-bottom:1px solid #e6edf5; }}
    QLabel#subcolPLC {{ color:#5b6b7d; font-size:10px; font-weight:700; padding:4px 10px; background:transparent; }}
    QLabel#subcolPLCDiv {{ color:#5b6b7d; font-size:10px; font-weight:700; padding:4px 10px; background:transparent;
        border-right:1px solid #e6edf5; }}
    QListWidget#listaES {{ background:transparent; border:0; outline:0; }}
    QListWidget#listaES[tecl="true"]:focus {{ border:2px dashed {estilo.FOCO}; }}
    QScrollArea#scrollES {{ background:#f7f9fc; border:1px solid #cdd6e0; border-radius:8px; }}
    QScrollArea#scrollES > QWidget > QWidget {{ background:#f7f9fc; }}
    QWidget#lienzoES {{ background:transparent; }}
    QScrollArea#scrollCuerpoES, QScrollArea#scrollCuerpoES > QWidget > QWidget#cuerpoES {{ background:transparent; }}
    QWidget#conexionES QScrollBar:vertical {{ background:transparent; width:{estilo.ANCHO_BARRA}px; margin:0; border-radius:{estilo.ANCHO_BARRA // 2}px; }}
    QWidget#conexionES QScrollBar::handle:vertical {{ background:{estilo.BORDE_FUERTE}; border-radius:{estilo.ANCHO_BARRA // 2 - 1}px; margin:1px; min-height:36px; }}
    QWidget#conexionES QScrollBar:horizontal {{ background:transparent; height:{estilo.ANCHO_BARRA}px; margin:0; border-radius:{estilo.ANCHO_BARRA // 2}px; }}
    QWidget#conexionES QScrollBar::handle:horizontal {{ background:{estilo.BORDE_FUERTE}; border-radius:{estilo.ANCHO_BARRA // 2 - 1}px; margin:1px; min-width:36px; }}
    QWidget#conexionES QScrollBar::add-line, QWidget#conexionES QScrollBar::sub-line {{ height:0; width:0; }}
    QWidget#conexionES QScrollBar::add-page, QWidget#conexionES QScrollBar::sub-page {{ background:transparent; }}
    QPushButton#quitarES {{ background:transparent; color:#5b6b7d; border:0; padding:0; font-size:14px; font-weight:700; min-height:0; }}
    QPushButton#quitarES:hover {{ color:{estilo.ERROR}; }}
    QPushButton#quitarES[tecl="true"]:focus {{ border:1px dashed {estilo.FOCO}; padding:0; }}
    QPushButton#quitarES:disabled {{ color:{estilo.DESHABILITADO}; background:transparent; }}
"""




def mezclar(color, nivel):
    """El color sobre el fondo: nivel 1 es el color entero; menos, más apagado."""
    if nivel < NIVEL_ACTIVO:
        return QColor(estilo.SENAL_TENUE if nivel < NIVEL_ASIGNADO else estilo.SENAL_ASIGNADA)  # (3,5:1 sobre blanco; la barrita lleva además un borde de 3,5:1)
    c, f = QColor(color).getRgb(), QColor(FONDO).getRgb()
    return QColor(*(round(f[i] + (c[i] - f[i]) * nivel) for i in range(3)))


def color_tipo(variable):
    return COLOR_TIPO.get(variable["type"]["kind"], COLOR_CUALQUIERA)


def encaja(variable, area):
    """Si la variable puede asignarse (arrastrándola) a un canal de esa área: papel y tipo casan con ella."""
    tipo = variable["type"]["kind"]
    return variable["role"] == ("input" if area in ("discrete", "input-register") else "output") and (
        tipo == "bool" if area in ("discrete", "coil") else tipo in ("int", "decimal"))


def aviso_escala(variable, senal):
    """Aviso (ámbar) si una variable Entera va a un registro con escala distinta de 1, como la del simulador de fábricas (100):
    la planta manda valores con decimales y una Entera los redondea. Solo para lo que el programa RECIBE (entradas): una salida
    Entera con escala 100 (5 → 500) no pierde nada. Cadena vacía si no hay nada que avisar."""
    if variable is None or senal is None or variable["role"] != "input" or variable["type"]["kind"] != "int"             or senal.formato == "BOOL":
        return ""
    try:
        escala = Fraction(senal.escala)
    except (ValueError, ZeroDivisionError, TypeError):
        return ""
    if escala == 1:
        return ""
    return ("El simulador de fábricas manda este valor con decimales: se redondeará al entero más cercano. "
            "Para el valor exacto, pon la variable como Decimal (2 decimales).")


def aviso_redondeo(recibido, usado):
    """El aviso (ámbar) de una Entera que ya ha recibido un valor con decimales y lo ha redondeado."""
    return (f"El simulador de fábricas ha enviado {textos.numero(recibido)} y la variable es Entera: se usa "
            f"{textos.numero(usado)}. Para el valor exacto, ponla como Decimal (2 decimales).")


def areas_variable(variable):
    """Las áreas que ofrece la tabla para la variable (la primera es la propuesta)."""
    digital = variable["type"]["kind"] == "bool"
    if variable["role"] == "input":
        return ["discrete", "coil"] if digital else ["input-register", "holding"]
    return ["coil"] if digital else ["holding"]


class IndicadorES(QWidget):
    """Piloto redondo de uno o dos colores y un nivel de viveza. No recibe el ratón."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(tamano_piloto())
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.colores, self.nivel = (COLOR_CUALQUIERA,), NIVEL_TENUE

    def fijar(self, colores, nivel):
        colores = tuple(colores)
        if (colores, nivel) != (self.colores, self.nivel):
            self.colores, self.nivel = colores, nivel
            self.update()

    def fijar_nivel(self, nivel):
        self.fijar(self.colores, nivel)

    def color(self):
        """El primer color tal como se ve (con su viveza)."""
        if self.colores == (COLOR_TIPO["bool"],) and self.nivel >= NIVEL_ASIGNADO:
            return QColor(estilo.PILOTO_ENCENDIDO if self.nivel >= NIVEL_ACTIVO else estilo.PILOTO_APAGADO)
        return mezclar(self.colores[0], self.nivel)

    def paintEvent(self, _evento):
        colores = [self.color()] if len(self.colores) == 1 else [mezclar(c, self.nivel) for c in self.colores]
        encendido = self.colores == (COLOR_TIPO["bool"],) and self.nivel >= NIVEL_ACTIVO
        pintar_piloto(self, colores, encendido)


class EtiquetaElidida(QLabel):
    """Etiqueta de una línea que, si no cabe, acaba en «…» (el texto completo sigue en text() y en el tooltip)."""

    def __init__(self, texto="", alineacion=Qt.AlignmentFlag.AlignLeft):
        super().__init__(texto)
        self.setAlignment(alineacion | Qt.AlignmentFlag.AlignVCenter)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.contexto = None  # los nombres de su lista: el recorte no confunde dos (`ContextoNombres`); sin él, se corta por el final

    def sizeHint(self):  # noqa: N802
        fm = QFontMetrics(self.font())
        return QSize(fm.horizontalAdvance(self.text()) + 2, super().sizeHint().height())

    def minimumSizeHint(self):  # noqa: N802
        return QSize(0, super().minimumSizeHint().height())

    def texto_visible(self):
        fm = QFontMetrics(self.font())
        if self.contexto is None:
            return fm.elidedText(self.text(), Qt.TextElideMode.ElideRight, self.width())
        return self.contexto.elidir(self.text(), fm, self.width())

    def paintEvent(self, _evento):
        p = QPainter(self)
        p.setPen(self.palette().windowText().color())
        p.setFont(self.font())
        p.drawText(self.rect(), int(self.alignment()), self.texto_visible())


def _pintar_variable(p, rect, texto, color, activa, derecha, resaltado=False, letra=None, contexto=None,
                     elegida=False, asignada=False):
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    fuente = QFont(p.font())
    fuente.setPixelSize(letra or ESCALAS_ES["normal"])
    fuente.setWeight(QFont.Weight.DemiBold)
    p.setFont(fuente)
    fm = QFontMetrics(fuente)
    card = rect.adjusted(2, 2, -2, -2)
    borde = QColor(estilo.ACENTO if (elegida or resaltado) else "#cdd6e0")
    fondo = QColor(estilo.ACENTO_SUAVE if elegida else estilo.RESALTADO if resaltado else "#ffffff")
    p.setPen(borde)
    p.setBrush(fondo)
    p.drawRoundedRect(card, 5, 5)
    # Punto de color del tipo a la izquierda (.es-var-chip)
    dot_col = QColor(color or COLOR_CUALQUIERA)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(dot_col)
    cy = card.center().y()
    p.drawEllipse(card.left() + 7, cy - 3, 7, 7)
    p.setPen(QColor(estilo.TINTA))
    tr = card.adjusted(20, 0, -26 if asignada else -7, 0)
    # un nombre largo conserva lo que lo distingue de los demás de su lista (sensor_…_10_avance frente a sensor_…_20_avance)
    visible = (contexto.elidir(texto, fm, tr.width())
               if contexto is not None else fm.elidedText(texto, Qt.TextElideMode.ElideMiddle, tr.width()))
    p.drawText(tr, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, visible)
    if asignada:
        br = QRect(card.right() - 21, cy - 8, 16, 16)
        p.setPen(QPen(QColor(estilo.SIMULACION_BORDE), 1))
        p.setBrush(QColor(estilo.SIMULACION_SUAVE))
        p.drawRoundedRect(br, estilo.R_S, estilo.R_S)
        fc = QFont(fuente)
        fc.setPixelSize(max(10, (letra or ESCALAS_ES["normal"]) - 2))
        fc.setWeight(QFont.Weight.Bold)
        p.setFont(fc)
        p.setPen(QColor(estilo.SIMULACION))
        p.drawText(br, Qt.AlignmentFlag.AlignCenter, "✓")


ESCALAS_ES = {"normal": estilo.ESCALAS["normal"]["T_ES"], "grande": estilo.ESCALAS["grande"]["T_ES"]}  # letra de las filas, por escala


def figura_variable(texto, color, derecha, activa=False, letra=None, alto=None):
    fuente = QFont(estilo.FUENTE); fuente.setPixelSize(letra or ESCALAS_ES["normal"]); fuente.setWeight(QFont.Weight.DemiBold)
    pm = QPixmap(QFontMetrics(fuente).horizontalAdvance(texto) + 34, alto or ALTO_VARIABLE)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm); p.setFont(fuente)
    _pintar_variable(p, pm.rect(), texto, color, activa, derecha, False, letra); p.end()
    return pm


class DelegadoVariable(QStyledItemDelegate):
    """Chip limpio `.es-var-chip` alineado a la izquierda; la fila completa sirve para seleccionar y arrastrar."""
    def __init__(self, padre, barra_a_la_derecha):
        super().__init__(padre)
        self.derecha = barra_a_la_derecha

    def sizeHint(self, _opcion, _indice):
        return QSize(0, getattr(self.parent(), "alto", ALTO_VARIABLE))

    def paint(self, p, opcion, indice):
        p.save()
        lista = self.parent()
        elegida = bool(opcion.state & QStyle.StateFlag.State_Selected)
        hover = bool(opcion.state & QStyle.StateFlag.State_MouseOver)
        _pintar_variable(p, opcion.rect.adjusted(4, 0, -4, 0), indice.data() or "", indice.data(ROL_COLOR),
                         indice.data(ROL_ACTIVO), self.derecha,
                         hover,
                         getattr(lista, "letra", None), getattr(lista, "contexto", None),
                         elegida=elegida, asignada=bool(indice.data(ROL_ASIGNADA)))
        p.restore()

    def texto_visible(self, indice, ancho):
        """Lo que se ve de esa fila de la lista con `ancho` px de fila (para comprobarlo sin mirar píxeles)."""
        lista = self.parent()
        fuente = QFont(estilo.FUENTE)
        fuente.setPixelSize(getattr(lista, "letra", None) or ESCALAS_ES["normal"])
        fuente.setWeight(QFont.Weight.DemiBold)
        recorte = 19 if bool(indice.data(ROL_ASIGNADA)) else 0
        return lista.contexto.elidir(indice.data() or "", QFontMetrics(fuente), max(0, ancho - 8 - 31 - recorte))


class ListaVariables(QListWidget):
    elegida = Signal(str)  # el ID de la variable donde se hizo clic (asignar con dos clics: variable y canal)
    seleccion_simple = Signal()
    eliminar = Signal()
    historial = Signal(bool)

    def __init__(self, lado="entrada"):
        super().__init__()
        self.setObjectName("listaES")
        self.puede_eliminar = lambda: False
        self.letra, self.alto = ESCALAS_ES["normal"], ALTO_VARIABLE  # la letra y el alto de fila de la escala de ahora (`PanelES.escalar`)
        self.contexto = ContextoNombres()  # los nombres de la lista, para que el recorte no confunda dos
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setDragEnabled(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragOnly)
        self.setDefaultDropAction(Qt.DropAction.CopyAction)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setUniformItemSizes(True)
        self.setSpacing(0)
        self.setMouseTracking(True)
        self.setItemDelegate(DelegadoVariable(self, lado == "entrada"))

    def mouseReleaseEvent(self, evento):  # noqa: N802
        super().mouseReleaseEvent(evento)
        multiple = evento.modifiers() & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
        if evento.button() == Qt.MouseButton.LeftButton and not multiple:
            item = self.itemAt(evento.position().toPoint())
            if item is not None:
                self.seleccion_simple.emit()
                self.elegida.emit(item.data(Qt.ItemDataRole.UserRole))

    @staticmethod
    def _es_supr(evento):
        return evento.key() == Qt.Key.Key_Delete and evento.modifiers() == Qt.KeyboardModifier.NoModifier

    @staticmethod
    def _orden_historial(evento):
        if evento.matches(QKeySequence.StandardKey.Undo):
            return False
        if evento.matches(QKeySequence.StandardKey.Redo):
            return True
        return None

    def event(self, evento):
        if (evento.type() == QEvent.Type.ShortcutOverride
                and (self._es_supr(evento) or self._orden_historial(evento) is not None)):
            evento.accept()
            return True
        return super().event(evento)

    def keyPressEvent(self, evento):  # noqa: N802
        if self._es_supr(evento):
            evento.accept()
            if not evento.isAutoRepeat():
                self.eliminar.emit()
            return
        rehacer = self._orden_historial(evento)
        if rehacer is not None:
            evento.accept()
            if not evento.isAutoRepeat():
                self.historial.emit(rehacer)
            return
        super().keyPressEvent(evento)

    def contextMenuEvent(self, evento):  # noqa: N802
        item = self.itemAt(evento.pos())
        if item is None:
            return
        if not item.isSelected():
            self.setCurrentItem(item)
            self.seleccion_simple.emit()
        if not self.puede_eliminar():
            return
        menu = MenuGrafcet(self)
        eliminar = menu.addAction("Eliminar")
        if menu.exec(posicion_emergente(self, evento.globalPos(), menu.sizeHint())) == eliminar:
            self.eliminar.emit()

    def startDrag(self, actions):
        it = self.currentItem()
        if it is None:
            return
        drag = QDrag(self)
        drag.setMimeData(self.mimeData([it]))
        figura = figura_variable(it.text(), it.data(ROL_COLOR), self.itemDelegate().derecha, it.data(ROL_ACTIVO), self.letra, self.alto)
        drag.setPixmap(figura)
        drag.setHotSpot(figura.rect().center())
        drag.exec(Qt.DropAction.CopyAction)

    def mimeData(self, items):
        datos = QMimeData()
        if items:
            datos.setData(MIME_VARIABLE, items[0].data(Qt.ItemDataRole.UserRole).encode("utf-8"))
        return datos


class _FiltroEleccion(QObject):
    """Mientras hay algo elegido con un clic (variable o canal), vigila la aplicación: Esc o un clic fuera de las variables y los canales
    cancelan la elección."""

    def __init__(self, panel):
        super().__init__(panel)
        self.panel = panel

    def eventFilter(self, objeto, evento):  # noqa: N802
        if not isinstance(objeto, QWidget):  # (el filtro ve los eventos de todo: también los de ratón de un QWindow, de los arrastres…)
            return False
        tipo = evento.type()
        if tipo == QEvent.Type.KeyPress and evento.key() == Qt.Key.Key_Escape and self.panel.isVisible():
            # solo si la ventana activa es la del panel y no hay un menú ni un diálogo modal encima: Esc es suyo
            if (QApplication.activePopupWidget() is None and QApplication.activeModalWidget() is None
                    and QApplication.activeWindow() is self.panel.window()):
                self.panel.cancelar_eleccion()
                return True
            return False
        if tipo == QEvent.Type.MouseButtonPress and evento.button() == Qt.MouseButton.LeftButton:
            if not self.panel._es_de_la_eleccion(objeto, evento.position().toPoint()):  # (el receptor es el widget bajo el puntero)
                self.panel.cancelar_eleccion()
        return False


class TerminalES(QFrame):
    """Un canal: el lateral exterior al PLC es la zona donde soltar una variable. Dentro del marco, el indicador y el nombre del canal
    (y el valor, en los registros); fuera, a su lado, el nombre de la variable asignada y, al pasar el ratón, «×»."""

    def __init__(self, panel, area, direccion, variable=None, aviso=""):
        super().__init__(panel)
        self.panel, self.area, self.direccion, self.variable = panel, area, direccion, variable
        self.aviso = aviso
        self._inicio_arrastre = None
        self._resaltado = False
        self._en_arrastre = False
        self._elegido = getattr(panel, "_eleccion", None) == ("canal", area, direccion)  # el canal elegido con un clic (a la espera de la variable)
        self.setAcceptDrops(not panel.bloqueado)
        self.setObjectName("senalPLC")
        alto = getattr(panel, "alto_fila", ALTO_FILA)  # (el de la escala de ahora: 16 px, y 20 a pantalla completa)
        self.setFixedHeight(alto)
        entrada = area in ("discrete", "input-register")
        analogica = area in ("input-register", "holding")
        self.led = IndicadorES()
        self.led.setFixedSize(tamano_piloto(alto))
        if variable:
            self.led.fijar((color_tipo(variable),), NIVEL_ASIGNADO)
        else:  # sin asignar: tenue, con el color propio del área (los registros admiten Decimal y Entera)
            self.led.fijar((COLOR_TIPO["decimal"], COLOR_TIPO["int"]) if analogica else (COLOR_TIPO["bool"],), NIVEL_TENUE)
        self.canal = self._crear_etiqueta_canal(area, direccion)
        self.canal.setObjectName("canalES")  # (su color, en la hoja del panel: una hoja por etiqueta costaba 3 de cada 88 filas)
        self.nombre = EtiquetaElidida(variable["name"] if variable else "",
                                      Qt.AlignmentFlag.AlignRight if entrada else Qt.AlignmentFlag.AlignLeft)
        self.nombre.setObjectName("asignacionES")  # lo que se agarra para mover la asignación a otro canal
        self.nombre.contexto = panel.contexto_de(area)  # (los nombres de ese lado: dos canales no se leen igual aunque el recorte coma)
        self.nombre.setProperty("aviso", bool(aviso))  # ámbar si lleva aviso (hoja del panel: `QLabel#asignacionES[aviso="true"]`)
        self.marca = None
        if aviso:  # señal ámbar junto a la fila: no impide nada, solo avisa
            self.marca = self._crear_marca(aviso)
        self.nombre.setToolTip(self._ayuda_nombre(aviso))  # el nombre entero, aunque la etiqueta lo recorte con «…»
        self.valor = QLabel("—" if variable else "", self)
        self.valor.setObjectName("valorES")  # cifra en la letra técnica, color y tamaño en la hoja del panel
        self.valor.setVisible(analogica)
        self.barrita_nombre = IndicadorES()
        self.barrita_nombre.hide()  # el estado se muestra solo en el indicador del canal del PLC
        interior = QWidget()
        self.interior = interior
        interior.setFixedWidth(getattr(panel, "ancho_interior", ANCHO_INTERIOR))
        il = QHBoxLayout(interior)
        il.setContentsMargins(3, 0, 3, 0)
        il.setSpacing(6)
        if entrada:
            for w in (self.led, self.canal):
                il.addWidget(w)
            il.addStretch()
            il.addWidget(self.valor)
        else:
            il.addWidget(self.valor)
            il.addStretch()
            for w in (self.canal, self.led):
                il.addWidget(w)
        for w in (interior, self.canal, self.nombre, self.valor):
            w.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.b_quitar = None
        if variable:
            self._asegurar_boton_quitar()
        self.nombre.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Preferred)
        l = QHBoxLayout(self)
        self._diseno = l
        l.setContentsMargins(0, 0, 0, 0)
        l.setSpacing(0)
        if entrada:
            l.addStretch(1)
            if self.b_quitar:
                l.addWidget(self.b_quitar)
            if self.marca:  # por el lado exterior: el nombre sigue pegado al marco del PLC
                l.addWidget(self.marca)
            l.addWidget(self.nombre)
            l.addWidget(self.barrita_nombre)
            l.addSpacing(14)
            l.addWidget(interior)
        else:
            l.addWidget(interior)
            l.addSpacing(14)
            l.addWidget(self.barrita_nombre)
            l.addWidget(self.nombre)
            if self.marca:
                l.addWidget(self.marca)
            if self.b_quitar:
                l.addWidget(self.b_quitar)
            l.addStretch(1)
        self.setToolTip(f"{AREAS[area]} · dirección {direccion}\nArrastra una variable, o haz clic en ella y en este canal. Botón derecho para quitar o configurar.")

    def _crear_etiqueta_canal(self, area, direccion):
        return QLabel(f"{ETIQUETA_CANAL[area]} {direccion}")

    def _pulsar_quitar(self):
        if self.variable is not None:
            self.panel.quitar(self.variable["id"])

    def _asegurar_boton_quitar(self):
        if self.b_quitar is None:
            self.b_quitar = QPushButton("×")
            self.b_quitar.setObjectName("quitarES")
            self.b_quitar.setFixedSize(18, getattr(self.panel, "alto_fila", ALTO_FILA) - 2)
            self.b_quitar.clicked.connect(self._pulsar_quitar)
            self.b_quitar.hide()  # solo al pasar el ratón por la fila
            if hasattr(self, "_diseno"):
                idx = 1 if self.area in ("discrete", "input-register") else self._diseno.count() - 1
                self._diseno.insertWidget(idx, self.b_quitar)
        ayuda = "Desconecta para quitar la asignación" if self.panel.bloqueado else "Quitar asignación"
        self.b_quitar.setToolTip(ayuda)
        self.b_quitar.setEnabled(not self.panel.bloqueado)

    def _ayuda_nombre(self, aviso=""):
        """Ayuda de la etiqueta del nombre: el nombre entero (la etiqueta lo recorta) y, si lo hay, el aviso."""
        nombre = self.variable["name"] if self.variable else ""
        return "\n".join(x for x in (nombre, aviso) if x)

    @staticmethod
    def _crear_marca(texto):
        marca = QLabel("⚠")
        marca.setStyleSheet(f"color:{estilo.AVISO}; font-size:12px")
        marca.setToolTip(texto)
        return marca

    def fijar_redondeo(self, texto):
        """Marca la fila en ámbar con el aviso de un redondeo recibido (sustituye al preventivo mientras dure)."""
        texto = texto or self.aviso
        if texto and self.marca is None:
            self.marca = self._crear_marca(texto)
            entrada = self.area in ("discrete", "input-register")
            self._diseno.insertWidget(self._diseno.indexOf(self.nombre) + (0 if entrada else 1), self.marca)
        if self.marca is not None:
            self.marca.setToolTip(texto)
            self.marca.setVisible(bool(texto))
        self.nombre.setToolTip(self._ayuda_nombre(texto))
        estilo.poner(self.nombre, aviso=bool(texto))

    def mimeData(self):
        datos = QMimeData()
        if self.variable:
            datos.setData(MIME_VARIABLE, self.variable["id"].encode("utf-8"))
        return datos

    def resaltado(self):
        return self._resaltado

    def _resaltar(self, on):
        self._resaltado = on
        self.update()

    def fijar_elegido(self, on):
        """Lo marca como el canal elegido con un clic (la misma zona que resalta al arrastrar una variable encima)."""
        if on != self._elegido:
            self._elegido = on
            self.update()

    def zona_asignacion(self):
        """Solo el lateral fuera del PLC: izquierda para sensores, derecha para actuadores."""
        r = self.interior.geometry()
        if self.area in ("discrete", "input-register"):
            return QRect(0, 0, r.left(), self.height())
        return QRect(r.right()+1, 0, max(0, self.width()-r.right()-1), self.height())

    def paintEvent(self, evento):
        super().paintEvent(evento)
        p = QPainter(self)
        ri = self.interior.geometry()
        entrada = self.area in ("discrete", "input-register")
        # Fondo blanco limpio del interior del PLC (sin tintar durante un arrastre: solo se resalta el lateral exterior)
        hover_int = self.underMouse() and not self._en_arrastre and not self._resaltado
        p.fillRect(ri, QColor(estilo.ACENTO_SUAVE if hover_int else "#ffffff"))
        if entrada:
            p.setPen(QColor("#e6edf5"))
            p.drawLine(ri.right(), ri.top(), ri.right(), ri.bottom())
        # Cable fino (.plc-wire) conectando el nombre exterior con el borne del PLC cuando hay variable asignada
        if self.variable is not None:
            col_wire = QColor(color_tipo(self.variable))
            col_wire.setAlpha(180)
            cy = self.height() // 2
            if entrada:
                p.fillRect(ri.left() - 10, cy - 1, 10, 2, col_wire)
            else:
                p.fillRect(ri.right() + 1, cy - 1, 10, 2, col_wire)
        if self._resaltado or self._elegido:
            p.fillRect(self.zona_asignacion(), QColor(estilo.ASIGNACION))
            if self._elegido:
                p.setPen(QColor(estilo.ACENTO))
                p.drawRect(self.zona_asignacion().adjusted(0, 0, -1, -1))
        p.end()

    def detalle(self):
        """Lo que cuenta la línea de detalle de la ventana al pasar por la fila: el nombre entero, el canal y el tipo."""
        if not self.variable:
            return ""
        return f"{self.variable['name']} · {self.canal.text()} · {TIPOS[self.variable['type']['kind']]}"

    def enterEvent(self, evento):
        if self.b_quitar is not None and self.b_quitar.isEnabled():
            self.b_quitar.show()
        self.update()
        self.panel.detalle.emit(self.detalle())
        super().enterEvent(evento)

    def leaveEvent(self, evento):
        if self.b_quitar is not None:
            self.b_quitar.hide()
        self.update()
        self.panel.detalle.emit("")
        super().leaveEvent(evento)

    def mousePressEvent(self, evento):
        if evento.button() == Qt.MouseButton.LeftButton:
            self._inicio_arrastre = evento.position().toPoint()
            evento.accept()  # (el clic en un canal es de él: no llega al fondo)
            return
        super().mousePressEvent(evento)

    def mouseReleaseEvent(self, evento):  # noqa: N802
        """Un clic (sin arrastre) en el canal: lo elige o, con una variable elegida, se la asigna (igual que soltarla encima)."""
        inicio, self._inicio_arrastre = self._inicio_arrastre, None
        if (evento.button() == Qt.MouseButton.LeftButton and inicio is not None and not self.panel.bloqueado
                and (evento.position().toPoint() - inicio).manhattanLength() < QApplication.startDragDistance()):
            self.panel.clic_canal(self.area, self.direccion)
        super().mouseReleaseEvent(evento)

    def mouseMoveEvent(self, evento):
        if self.panel.bloqueado or self.variable is None or self._inicio_arrastre is None:
            return
        if evento.buttons() & Qt.MouseButton.LeftButton and (evento.position().toPoint() - self._inicio_arrastre).manhattanLength() >= QApplication.startDragDistance():
            self._inicio_arrastre = None
            arrastre = QDrag(self.panel)
            arrastre.setMimeData(self.mimeData())
            arrastre.setPixmap(figura_variable(self.variable["name"], color_tipo(self.variable), self.area in ("discrete", "input-register")))
            arrastre.exec(Qt.DropAction.MoveAction | Qt.DropAction.CopyAction, Qt.DropAction.MoveAction)

    def _variable_evento(self, evento):
        if self.panel.bloqueado or not evento.mimeData().hasFormat(MIME_VARIABLE):
            return None
        try:
            vid = bytes(evento.mimeData().data(MIME_VARIABLE)).decode("utf-8")
        except UnicodeError:
            return None
        return vid if self.panel.admite(vid, self.area) else None

    def dragEnterEvent(self, evento):
        if self._variable_evento(evento):
            self._en_arrastre = True
            self._resaltar(self.zona_asignacion().contains(evento.position().toPoint()))
            evento.acceptProposedAction()  # permite continuar hacia el lateral sin salir de la fila

    def dragMoveEvent(self, evento):
        valido = bool(self._variable_evento(evento)) and self.zona_asignacion().contains(evento.position().toPoint())
        self._resaltar(valido)
        if valido:
            evento.acceptProposedAction()
        else:
            evento.ignore()

    def dragLeaveEvent(self, evento):
        self._en_arrastre = False
        self._resaltar(False)
        evento.accept()

    def dropEvent(self, evento):
        self._en_arrastre = False
        self._resaltar(False)
        vid = self._variable_evento(evento)
        if vid and self.zona_asignacion().contains(evento.position().toPoint()) and self.panel.asignar(vid, self.area, self.direccion):
            evento.acceptProposedAction()

    def contextMenuEvent(self, evento):
        if self.panel.bloqueado or not self.variable:
            return
        menu = MenuGrafcet(self)
        quitar = menu.addAction("Quitar asignación")
        ajustar = menu.addAction("Configurar señal…")
        elegido = menu.exec(posicion_emergente(self, evento.globalPos(), menu.sizeHint()))
        if elegido == quitar:
            self.panel.quitar(self.variable["id"])
        elif elegido == ajustar:
            self.panel.abrir_configuracion()


class LienzoPLC(QWidget):
    """El centro: la cabecera del servidor y las dos columnas de canales (las filas llevan fuera del marco el nombre de la
    variable). El marco de borde fino es una capa transparente encima que no recibe el ratón: abarca la mitad interior de
    cada fila, de modo que los nombres quedan fuera y se pegan a él."""

    MARGEN_INFERIOR_MARCO = 6

    def __init__(self):
        super().__init__()
        self.setObjectName("lienzoES")
        self.ancho_interior = ANCHO_INTERIOR
        rejilla = QGridLayout(self)
        rejilla.setContentsMargins(0, 2, 0, 2)
        rejilla.setSpacing(0)
        titulo = QLabel("PLC · Modbus TCP")
        titulo.setObjectName("tituloPLC")
        titulo.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)  # T2: centrado sobre el marco, que va centrado
        titulo.setContentsMargins(0, 0, 0, 8)  # (el marco empieza por debajo del título, con un margen normal)
        rejilla.addWidget(titulo, 0, 0, 1, 2)
        # La cabecera del marco: con la conexión parada, los controles de la IP, el puerto y el esclavo (`edicion_destino`, los mismos widgets que
        # Configuración); con ella activa o sin proyecto, el texto de solo lectura (`destino`). Las dos páginas miden lo mismo: el marco no cambia.
        self.cabecera_marco = QStackedWidget()
        self.cabecera_marco.setObjectName("cabeceraPLC")
        self.destino = QLabel()
        self.destino.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cabecera_marco.addWidget(self.destino)
        self.edicion_destino = QWidget()
        fila = QHBoxLayout(self.edicion_destino)
        fila.setContentsMargins(6, 5, 6, 5)
        fila.setSpacing(4)
        self.ip = CampoIPv4(relleno=False)
        self.ip.setAccessibleName("IP del servidor")
        self.puerto = _SpinConfiguracion()
        self.puerto.setRange(1, 65535)
        self.puerto.setAccessibleName("Puerto")
        self.puerto.setToolTip("Puerto del servidor Modbus; normalmente 502.")
        self.unidad = _SpinConfiguracion()
        self.unidad.setRange(0, 255)
        self.unidad.setAccessibleName("ID de esclavo")
        self.unidad.setToolTip("El ID de unidad configurado en el servidor Modbus; normalmente 1.")
        self.puerto.fijar_digitos(5)
        self.unidad.fijar_digitos(4)
        et_id = QLabel("ID")
        et_id.setToolTip("ID de esclavo configurado en el servidor Modbus")
        fila.addStretch(1)
        for elemento in (QLabel("IP"), self.ip, QLabel(":"), self.puerto, QLabel("·"), et_id, self.unidad):
            fila.addWidget(elemento)
        fila.addStretch(1)
        self.cabecera_marco.addWidget(self.edicion_destino)
        self.fijar_alto_cabecera(estilo.ALTO_CONTROL)
        # Subcabecera blanca ENTRADAS | SALIDAS (`.plc-subhdr`)
        self.subhdr = QWidget()
        self.subhdr.setObjectName("subhdrPLC")
        shl = QHBoxLayout(self.subhdr)
        shl.setContentsMargins(0, 0, 0, 0)
        shl.setSpacing(0)
        lbl_in = QLabel("ENTRADAS")
        lbl_in.setObjectName("subcolPLCDiv")
        lbl_in.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        lbl_out = QLabel("SALIDAS")
        lbl_out.setObjectName("subcolPLC")
        lbl_out.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        shl.addWidget(lbl_in, 1)
        shl.addWidget(lbl_out, 1)
        self.subhdr.setFixedWidth(2 * self.ancho_interior)
        self.izq, self.der = QWidget(), QWidget()
        self.fila_izq, self.fila_der = QVBoxLayout(self.izq), QVBoxLayout(self.der)
        for f in (self.fila_izq, self.fila_der):
            f.setContentsMargins(0, 0, 0, 0)
            f.setSpacing(0)
        self.ayuda = QLabel("Arrastra las variables a las entradas y salidas.", self)
        self.ayuda.setObjectName("ayudaES")
        self.ayuda.setWordWrap(True)
        self.ayuda.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.ayuda.setContentsMargins(0, 0, 0, 0)
        self.ayuda.setMinimumHeight(20)
        rejilla.addWidget(self.cabecera_marco, 1, 0, 1, 2, Qt.AlignmentFlag.AlignHCenter)
        rejilla.addWidget(self.subhdr, 2, 0, 1, 2, Qt.AlignmentFlag.AlignHCenter)
        rejilla.addWidget(self.izq, 3, 0, Qt.AlignmentFlag.AlignTop)
        rejilla.addWidget(self.der, 3, 1, Qt.AlignmentFlag.AlignTop)
        self.ayuda.hide()  # las instrucciones siguen en los tooltips de los canales
        rejilla.setColumnStretch(0, 1)
        rejilla.setColumnStretch(1, 1)
        rejilla.setRowStretch(4, 1)
        self.marco = QFrame(self)
        self.marco.setObjectName("moduloPLC")
        self.marco.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setMinimumWidth(2 * self.ancho_interior + 120)

    def fijar_alto_cabecera(self, alto_control):
        """La cabecera del marco mide una fila de controles de `alto_control` px (con o sin controles: el marco no se mueve al conectar)."""
        for w in (*self.ip.cajas, self.puerto, self.unidad, self.edicion_destino):
            w.ensurePolished()
        if self.edicion_destino.layout() is not None:
            self.edicion_destino.layout().activate()
        self._alto_cabecera = max(38, self.edicion_destino.sizeHint().height(), alto_control + 12)
        self.cabecera_marco.setFixedSize(2 * self.ancho_interior, self._alto_cabecera)
        if hasattr(self, "subhdr"):
            self.subhdr.setFixedWidth(2 * self.ancho_interior)

    def fijar_interior(self, ancho, alto_control=None):
        """El ancho de la mitad del marco que cae dentro de él (más ancho con la letra grande)."""
        self.ancho_interior = ancho
        self.fijar_alto_cabecera(alto_control if alto_control is not None else self._alto_cabecera - 12)
        self.setMinimumWidth(2 * ancho + 120)
        self._colocar_marco()

    def event(self, evento):  # noqa: N802
        resultado = super().event(evento)
        if evento.type() in (QEvent.Type.Resize, QEvent.Type.LayoutRequest, QEvent.Type.Show, QEvent.Type.Polish):
            self._colocar_marco()
        return resultado

    def _colocar_marco(self):
        g, d, c = self.izq.geometry(), self.der.geometry(), self.cabecera_marco.geometry()
        s = self.subhdr.geometry()
        x0, x1 = g.right() + 1 - self.ancho_interior, d.left() + self.ancho_interior
        fondo = max(g.bottom() if self.fila_izq.count() else 0,
                    d.bottom() if self.fila_der.count() else 0, s.bottom(), c.bottom())
        y1 = fondo + self.MARGEN_INFERIOR_MARCO
        self.marco.setGeometry(x0, c.top(), x1 - x0, y1 - c.top())
        self.marco.raise_()


class EstadoConexion(QLabel):
    """El estado de la conexión: una frase corta si es de las conocidas y, si no, el mensaje entero. Hace salto de línea y
    crece en alto (nunca se corta); el texto completo también va en el tooltip y se puede seleccionar para copiarlo. La nota
    (asignaciones quitadas, variables nuevas pendientes…) va detrás de cualquier estado y sobrevive a que se reescriba."""

    def __init__(self):
        super().__init__()
        self.nota, self._texto, self._estado = "", "", "desconectado"
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setWordWrap(True)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

    def fijar_nota(self, nota):
        if nota != self.nota:
            self.nota = nota
            self.setText(self._texto)

    def presentar(self, estado, texto):
        self._estado = estado
        self.setText(texto)

    def setText(self, texto):
        self._texto = texto
        self.setToolTip(texto + (f" · {self.nota}" if self.nota else ""))
        if self._estado in ("error", "diagnostico"):
            corto = texto
        elif self._estado == "conectado" and texto.startswith("Conectado"):
            corto = ""  # la pastilla identifica la conexión; aquí siguen las notas del mapa
        elif texto.startswith(("Prueba preparada", "Mapa aplicado", "Configuración guardada", "Mapa cargado")):
            corto = "Desconectado"
        elif texto.startswith("Desconectado"):
            corto = "Revisar GRAFCET" if "GRAFCET" in texto else "Desconectado"
        elif texto.startswith("Conexión probada"):
            corto = "Conexión probada"
        else:
            corto = texto
        super().setText(" · ".join(t for t in (corto, self.nota) if t))


class _SinRueda:
    def wheelEvent(self, evento):  # noqa: N802
        # Qt propaga la rueda ignorada al padre (tabla/área desplazable), sin editar el campo.
        evento.ignore()


class _SpinConfiguracion(_SinRueda, SpinMedido):

    def fijar_digitos(self, digitos):
        """Ancho justo para `digitos` cifras y las flechas (se recalcula si cambia la letra)."""
        self.setProperty("digitosColumna", digitos)
        self.medicion.medir()


class _CasillaCentrada(QWidget):
    """La casilla «Usar» centrada en su celda; con la interfaz de la casilla (`isChecked`, `setChecked`, `toggled`) que usa la tabla."""
    toggled = Signal(bool)

    def __init__(self):
        super().__init__()
        self.casilla = QCheckBox()
        self.casilla.setStyleSheet("QCheckBox { spacing: 0px; background: transparent; }")
        self.casilla.toggled.connect(self.toggled)
        caja = QHBoxLayout(self)
        caja.setContentsMargins(0, 0, 0, 0)
        caja.addWidget(self.casilla, 0, Qt.AlignmentFlag.AlignCenter)

    def isChecked(self):  # noqa: N802
        return self.casilla.isChecked()

    def setChecked(self, valor):  # noqa: N802
        self.casilla.setChecked(valor)


def _zona_emergente(control):
    ventana = control.window()
    pantalla = ventana.screen() or control.screen() or QApplication.primaryScreen()
    rect_ventana = QRect(ventana.mapToGlobal(QPoint()), ventana.size())
    if pantalla is None:
        return rect_ventana
    return rect_ventana.intersected(pantalla.availableGeometry())


def posicion_emergente(control, posicion, tamano):
    zona = _zona_emergente(control)
    return QPoint(max(zona.left(), min(posicion.x(), zona.right() - tamano.width() + 1)),
                  max(zona.top(), min(posicion.y(), zona.bottom() - tamano.height() + 1)))


class ListaDentroDeVentana:
    def showPopup(self):  # noqa: N802
        acotar_desplegable(self)
        super().showPopup()
        lista = self.view().window()
        zona = _zona_emergente(self)
        ancho = min(lista.width(), zona.width()) if not zona.isEmpty() else lista.width()
        colocar_desplegable(self, lista, ancho=ancho, zona=zona)


class _ComboConfiguracion(_SinRueda, ListaDentroDeVentana, QComboBox):
    pass


class _Octeto(LineaMedida):
    """Una de las cuatro cajas de la IP: solo cifras, hasta 255. Tres cifras o un punto pasan a la siguiente; Retroceso en
    una caja vacía vuelve a la anterior; pegar «a.b.c.d» reparte los números."""

    def __init__(self, campo, indice):
        super().__init__()
        self.campo, self.indice, self._previo = campo, indice, ""
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setProperty("cifrasNumericas", 3)
        self.setMaxLength(15)  # lo que cabe al pegar una IP entera; al teclear nunca pasa de 3
        self.setValidator(QRegularExpressionValidator(QRegularExpression(r"[0-9.]*"), self))
        self.setStyleSheet("QLineEdit { padding: 0 2px; } QLineEdit:focus { padding: 0 1px; }")
        self.medicion.medir()
        self.textEdited.connect(self._editado)

    def _editado(self, texto):
        texto = texto.strip()
        if "." in texto or len(texto) > 3:
            if self.campo._repartir(texto, self.indice):
                return
            texto = self._previo
        elif texto and int(texto) > 255:
            texto = self._previo
        if texto != self.text():
            self.setText(texto)
        self._previo = texto
        if len(texto) == 3 and self.cursorPosition() == 3:
            self.campo._ir_a(self.indice + 1)

    def keyPressEvent(self, e):
        clave = e.key()
        if clave in (Qt.Key.Key_Period, Qt.Key.Key_Comma, Qt.Key.Key_Space) or e.text() == ".":
            if self.text():
                self.campo._ir_a(self.indice + 1)
            e.accept()
            return
        if clave == Qt.Key.Key_Backspace and not self.text() and not self.hasSelectedText():
            self.campo._ir_a(self.indice - 1, al_final=True)
            e.accept()
            return
        if clave == Qt.Key.Key_Left and self.cursorPosition() == 0 and not self.hasSelectedText():
            self.campo._ir_a(self.indice - 1, al_final=True)
            e.accept()
            return
        if clave == Qt.Key.Key_Right and self.cursorPosition() == len(self.text()) and not self.hasSelectedText():
            self.campo._ir_a(self.indice + 1)
            e.accept()
            return
        super().keyPressEvent(e)

    def sin_ceros(self):
        """Al salir de la caja: «010» pasa a «10» y «000» a «0»."""
        if self.text().isdigit() and self.text() != str(int(self.text())):
            self.setText(str(int(self.text())))
            self._previo = self.text()

    def focusOutEvent(self, e):
        super().focusOutEvent(e)
        self.sin_ceros()
        QTimer.singleShot(0, self.campo, self.campo._comprobar_salida)


class CampoIPv4(QWidget):
    """Dirección IPv4 en cuatro cajas con los puntos fijos entre ellas. Mismo uso que un QLineEdit en lo que necesita el panel:
    `text()`, `setText()` y la señal `editingFinished` (al salir de la dirección o pulsar Intro)."""
    editingFinished = Signal()
    NOMBRES = ("primer", "segundo", "tercer", "cuarto")

    def __init__(self, parent=None, relleno=True):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2 if not relleno else 4)
        self.cajas = []
        for i in range(4):
            if i:
                punto = QLabel(".")
                punto.setAlignment(Qt.AlignmentFlag.AlignCenter)
                lay.addWidget(punto)
            caja = _Octeto(self, i)
            caja.setAccessibleName(f"IP, {self.NOMBRES[i]} número")
            caja.returnPressed.connect(self._intro)
            lay.addWidget(caja)
            self.cajas.append(caja)
        if relleno:  # (sin él, el campo mide solo lo que sus cajas: para centrarlo en una fila)
            lay.addStretch(1)
        for anterior, caja in zip(self.cajas, self.cajas[1:]):
            self.setTabOrder(anterior, caja)
        self.setFocusProxy(self.cajas[0])
        self.setAccessibleName("IP (Host)")

    def text(self):
        return ".".join(c.text() for c in self.cajas)

    def _intro(self):
        for caja in self.cajas:
            caja.sin_ceros()
        self.editingFinished.emit()

    def setText(self, texto):
        partes = normalizar_host(texto).split(".")
        for caja, parte in zip(self.cajas, partes):
            caja.setText(parte)
            caja._previo = parte

    def _ir_a(self, indice, al_final=False):
        if 0 <= indice < 4:
            caja = self.cajas[indice]
            caja.setFocus(Qt.FocusReason.TabFocusReason)
            if al_final:
                caja.setCursorPosition(len(caja.text()))
            else:
                caja.selectAll()

    def _repartir(self, texto, desde):
        """Reparte un texto pegado «a.b.c.d» (entero, desde la primera caja; o parte de él, desde la caja `desde`). False si no son números de 0 a 255."""
        partes = texto.replace(",", ".").split(".")
        if partes and partes[-1] == "" and len(partes) > 1:
            partes.pop()  # un punto final: «192.168.» se trata como «192.168»
        if len(partes) == 4:
            desde = 0  # una dirección entera se reparte desde la primera caja, sea cual sea la que se pegó
        if not partes or len(partes) > 4 - desde or not all(p.isdigit() and len(p) <= 3 and int(p) <= 255 for p in partes):
            return False
        for caja, parte in zip(self.cajas[desde:], partes):
            caja.setText(parte)
            caja._previo = parte
        self._ir_a(min(desde + len(partes), 3))
        return True

    def _comprobar_salida(self):
        if not any(c.hasFocus() for c in self.cajas):
            self.editingFinished.emit()


class DialogoES(DialogoBase):
    """Ventana emergente sin marco nativo, arrastrable y recortada al cliente como `VentanaFlotante`."""

    def __init__(self, parent=None, *, color_borde=estilo.BORDE_MEDIO, margen_marco=1, **kwargs):
        kwargs["mostrar_cerrar_cabecera"] = True
        super().__init__(parent, **kwargs)
        self._color_borde = color_borde
        self._margen_marco = int(margen_marco)
        self._anfitrion_instalado = None
        self.setObjectName("dialogoFlotanteES")
        banderas = Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint
        self.setWindowFlags(banderas)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        m = self._margen_marco
        self.layout().setContentsMargins(m, m, m, m)
        if m <= 2:
            radio = max(0, estilo.R_M - m)
            self.cabecera.setStyleSheet(
                self.cabecera.styleSheet()
                + f" QFrame#cabeceraDialogoComun {{ border-top-left-radius:{radio}px;"
                f" border-top-right-radius:{radio}px; }}"
            )
            self.pie.setStyleSheet(
                self.pie.styleSheet()
                + f" QFrame#pieDialogoComun {{ border-bottom-left-radius:{radio}px;"
                f" border-bottom-right-radius:{radio}px; }}"
            )
        self.setStyleSheet(self.styleSheet())
        self.titulo = self.cabecera.etiqueta_titulo
        zonas = tuple(
            z
            for z in (
                self.cabecera,
                self.cabecera.etiqueta_titulo,
                self.cabecera.etiqueta_subtitulo,
                self.cabecera.barra,
            )
            if z is not None
        )
        self.arrastre = ArrastrePropiedades(self, self._anfitrion, zonas=zonas)

    def setStyleSheet(self, hoja):  # noqa: N802
        regla = f"QDialog#dialogoFlotanteES {{ background:transparent; color:{estilo.TINTA}; }}"
        if regla not in hoja:
            hoja = f"{hoja}\n{regla}" if hoja else regla
        super().setStyleSheet(hoja)

    def _anfitrion(self):
        padre = self.parentWidget()
        return padre.window() if padre is not None else None

    def ajustar_tamano(self, preferido=None):
        madre = self._anfitrion()
        marco = max(0, madre.frameGeometry().width() - madre.width()) if madre is not None else 0
        res = ajustar_a_pantalla(self, preferido or self._preferido, margen=2 * estilo.E4 + marco)
        self.arrastre.limitar()
        return res

    def _instalar_filtro_anfitrion(self, activar):
        if activar:
            anfitrion = self._anfitrion()
            if self._anfitrion_instalado is anfitrion:
                return
            self._instalar_filtro_anfitrion(False)
            if anfitrion is not None and anfitrion is not self:
                anfitrion.installEventFilter(self)
                self._anfitrion_instalado = anfitrion
        elif self._anfitrion_instalado is not None:
            if isValid(self._anfitrion_instalado):
                self._anfitrion_instalado.removeEventFilter(self)
            self._anfitrion_instalado = None

    def _al_redimensionar_anfitrion(self):
        self.ajustar_tamano()

    def paintEvent(self, evento):  # noqa: N802
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.RenderHint.Antialiasing)
        pintor.setPen(QPen(QColor(self._color_borde), 1))
        pintor.setBrush(QColor(estilo.FONDO))
        marco = QRectF(self.rect()).adjusted(.5, .5, -.5, -.5)
        pintor.drawRoundedRect(marco, estilo.R_M, estilo.R_M)
        pintor.end()

    def showEvent(self, evento):  # noqa: N802
        if not self._ajustado_inicial:
            self._ajustado_inicial = True
            self.ajustar_tamano()
        self._instalar_filtro_anfitrion(True)
        self.arrastre.limitar()
        super().showEvent(evento)

    def hideEvent(self, evento):  # noqa: N802
        self._instalar_filtro_anfitrion(False)
        self.arrastre.movida = False
        self.arrastre.inicio = None
        super().hideEvent(evento)

    def resizeEvent(self, evento):  # noqa: N802
        super().resizeEvent(evento)
        if self.isVisible():
            self.arrastre.limitar()

    def eventFilter(self, objeto, evento):  # noqa: N802
        if objeto is self._anfitrion_instalado:
            tipo = evento.type()
            if tipo == QEvent.Type.Resize:
                self.arrastre.movida = False
                self._al_redimensionar_anfitrion()
            elif tipo == QEvent.Type.Move:
                if self.arrastre.movida:
                    self.arrastre.limitar()
                else:
                    self._al_redimensionar_anfitrion()
        return super().eventFilter(objeto, evento)


class DialogoConfiguracion(DialogoES):
    def accept(self):
        self.close()  # closeEvent comprueba y aplica la configuración antes de cerrar.

    def _al_redimensionar_anfitrion(self):
        panel = self.parent()
        if hasattr(panel, "_colocar_dialogo"):
            panel._colocar_dialogo()
            self.arrastre.limitar()
        else:
            super()._al_redimensionar_anfitrion()

    def showEvent(self, evento):  # noqa: N802
        """Al abrirse, la anchura fija y la posición (centrado, borde superior quieto) las pone el panel."""
        super().showEvent(evento)
        panel = self.parent()
        if not evento.spontaneous() and hasattr(panel, "_colocar_dialogo"):
            panel._colocar_dialogo()
            self.arrastre.limitar()

    def closeEvent(self, evento):
        panel = self.parent()
        if panel.bloqueado or panel.doc is None or panel._aplicar():
            evento.accept()
        else:
            evento.ignore()


class PanelES(QWidget):
    aplicar = Signal(object)
    conectar = Signal()
    desconectar = Signal()
    probar = Signal()
    guardar = Signal()
    cargar_archivo = Signal()
    volver = Signal()
    estado_cambiado = Signal(str, str)  # (estado, mensaje): lo que enseña el indicador de la barra de simulación
    detalle = Signal(str)  # el nombre entero (y canal, tipo) de la fila que señala el puntero: la ventana lo pone en su barra de estado

    def escalar(self, hoja_ventana: str = "", escala: str = "normal") -> None:
        """Pone la vista a la escala `escala` (pantalla completa o no): la hoja (la de la ventana para esa escala, si hay, y la propia), la
        letra, el alto de las filas y el ancho de lo que cae dentro del marco. Las filas se rehacen con su alto nuevo. La ventana lo llama
        al mostrar la vista (no al cruzar el umbral): son más de mil widgets. Sin argumentos, la escala normal."""
        e = estilo.ESCALAS[escala]
        letra_vieja = self.letra
        self.escala, self.alto_fila, self.ancho_interior, self.letra = escala, e["ALTO_FILA_ES"], e["ANCHO_INTERIOR_ES"], e["T_ES"]
        self.check.setStyleSheet(self.check.styleSheet().replace(f"font-size:{letra_vieja}px", f"font-size:{self.letra}px"))
        fuente = QFont(self.font())
        fuente.setPixelSize(self.letra)
        self.setFont(fuente)
        self.setStyleSheet(hoja_ventana + estilo_panel(escala))
        self.dialogo_config.setFont(fuente)
        self.dialogo_config.setStyleSheet((hoja_ventana or estilo.hoja_global()) + hoja_dialogo_es())
        from .campos_medidos import notificar_fuentes
        notificar_fuentes()
        self.fila_alta.setFixedHeight(e["ALTO_CONTROL_COMPACTO"] + 10)
        for piloto in self.ayuda_vacio.parentWidget().findChildren(IndicadorES):
            piloto.setFixedSize(tamano_piloto(self.alto_fila))
        self._filas_tabla(escala)
        self.lienzo.fijar_interior(self.ancho_interior, e["ALTO_CONTROL"])
        alto_var = ALTO_VARIABLE + (2 if escala == "grande" else 0)
        for lista in (self.lista_entradas, self.lista_salidas):
            lista.letra, lista.alto = self.letra, alto_var
        self.contexto_izq.fijar(()); self.contexto_der.fijar(())  # (se rehacen con las filas)
        if self.doc is not None:
            self._dibujar()
            self.mostrar_valores(self._ultimos_valores)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("conexionES")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.escala, self.alto_fila, self.ancho_interior, self.letra = "normal", ALTO_FILA, ANCHO_INTERIOR, ESCALAS_ES["normal"]
        self.contexto_izq, self.contexto_der = ContextoNombres(), ContextoNombres()  # los nombres asignados a cada lado del PLC
        self._ultimos_valores = {}
        fuente = QFont(self.font())
        fuente.setPixelSize(self.letra)  # letra algo menor: caben más canales
        self.setFont(fuente)
        self.setStyleSheet(estilo_panel())
        self.doc = None
        self._cargando = True
        self.parametros_defecto = {}
        self.escalas_base = {}
        self._hubo_conexion = False
        self.config = Configuracion()
        self.variables = []
        self.firma_modelo = ()
        self.conexion_defecto = CONEXION_INICIAL  # (host, puerto, esclavo) que propone `cargar` si no hay mapa guardado
        self.aviso = ""  # asignaciones quitadas al poner al día con el modelo; dura hasta la siguiente acción sobre el mapa
        self.aviso_host_defecto = ""  # la dirección recordada no era una IP (la ventana lo dice): se avisa en el mapa nuevo
        self.aviso_host = ""  # lo mismo, ya en el estado: hasta que el usuario aplique el mapa con una IP escrita
        self.pista_canales = ""  # variables sin dónde asignarse porque su área tiene cantidad 0
        self.redondeos = {}  # {variable: (recibido, usado)} de la conexión; ver mostrar_redondeos
        self.avisos_entrada = {}
        self.avisos_escala = ""  # variables Enteras con escala distinta de 1 (ámbar, junto a su fila y en la nota)
        self.pendiente = False  # con la conexión viva: hay variables nuevas que se verán al desconectar
        self.indicadores = {}
        self.indicadores_listas = {}
        self.terminales = {}
        self.bloqueado = False
        self.conectado = False
        self._requiere_arreglar = False
        self._copiando_marco = False
        self.extras = {a: set() for a in AREAS}
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)
        # Cabecera: volver y título arriba; debajo, el estado de la conexión, que hace salto de línea y nunca se corta.
        # Los botones de Conectar y Configuración se añaden a la fila de arriba más abajo.
        banda = self.cabecera = QFrame()
        banda.setObjectName("cabeceraES")
        banda.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        cabeza = QVBoxLayout(banda)
        cabeza.setContentsMargins(0, 0, 0, 0)
        cabeza.setSpacing(0)
        fila_alta = QWidget()
        self.fila_alta = fila_alta
        fila_alta.setFixedHeight(estilo.ALTO_CONTROL_COMPACTO + 10)  # barra de comandos limpia (`.cmd-bar`)
        cabecera = QHBoxLayout(fila_alta)
        cabecera.setContentsMargins(estilo.E3, 0, estilo.E3, 0)
        cabecera.setSpacing(8)
        titulo = QLabel("Asignación de E/S")
        titulo.setObjectName("tituloES")
        self.titulo_es = titulo
        cabecera.addWidget(titulo)
        sep_cab = QFrame()
        sep_cab.setObjectName("sepCabeceraES")
        sep_cab.setFixedSize(1, 18)
        self.sep_cab = sep_cab
        cabecera.addWidget(sep_cab)
        self._slot_selector = QHBoxLayout()
        self._slot_selector.setContentsMargins(0, 0, 0, 0)
        self._slot_selector.setSpacing(0)
        cabecera.addLayout(self._slot_selector)
        cabecera.addStretch()
        fila_estado = self.fila_estado = QFrame()
        fila_estado.setObjectName("filaEstadoES")
        fe = QHBoxLayout(fila_estado)
        fe.setContentsMargins(estilo.E4, estilo.E1, estilo.E4, estilo.E1)
        fe.setSpacing(estilo.E2)
        self._texto_pastilla = ""
        self.pastilla_conexion = QLabel()
        self.pastilla_conexion.setObjectName("pastillaConexionES")
        self.pastilla_conexion.setTextFormat(Qt.TextFormat.PlainText)
        cabecera.addWidget(self.pastilla_conexion, 0, Qt.AlignmentFlag.AlignVCenter)
        self.pastilla_conexion.hide()
        self.check = QLabel("●")
        self.check.setFixedSize(16, 16)
        self.check.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.check.setStyleSheet(f"color:{estilo.TINTA_3}; font-size:{self.letra}px")
        fe.addWidget(self.check, 0, Qt.AlignmentFlag.AlignVCenter)
        self.estado = EstadoConexion()
        self.estado.setText("Desconectado")
        self.estado.setStyleSheet(f"color:{estilo.TINTA_2}")
        fe.addWidget(self.estado, 2)
        self.b_reintentar = QPushButton("Reintentar")
        self.b_reintentar.clicked.connect(self.conectar)
        self.b_reintentar.hide()
        fe.addWidget(self.b_reintentar)
        self.b_arreglar = QPushButton("Arreglar")
        self.b_arreglar.setProperty("primario", True)
        self.b_arreglar.clicked.connect(self._abrir_arreglar)
        self.b_arreglar.hide()
        fe.addWidget(self.b_arreglar)
        self.tiempos = QLabel()
        self.tiempos.setTextFormat(Qt.TextFormat.PlainText)
        self.tiempos.hide()
        fe.addWidget(self.tiempos)
        cabeza.addWidget(fila_alta)
        cabeza.addWidget(fila_estado)
        fila_estado.hide()
        self.b_configuracion = QPushButton("Configuración")
        self.b_configuracion.setToolTip("Servidor Modbus, cantidad de canales y asignaciones")
        self.b_configuracion.clicked.connect(self.abrir_configuracion)
        raiz.addWidget(banda)
        # Cuerpo: sensores | marco del servidor con sus canales | actuadores
        cuerpo = QWidget()
        cuerpo.setObjectName("cuerpoES")
        zona = QGridLayout(cuerpo)
        zona.setContentsMargins(estilo.E2, 6, estilo.E2, estilo.E1)
        zona.setSpacing(6)
        self._zona = zona
        self.lienzo = LienzoPLC()
        self.modulo = self.lienzo.marco
        self.destino = self.lienzo.destino
        self.fila_entradas, self.fila_salidas = self.lienzo.fila_izq, self.lienzo.fila_der
        self.ayuda_vacio = self.lienzo.ayuda
        scroll = QScrollArea()
        scroll.setObjectName("scrollES")
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.lienzo)
        self.cuentas = {}
        self.badges = {}
        self.lista_entradas, self.lista_salidas = ListaVariables("entrada"), ListaVariables("salida")
        columnas = []
        for rol, lista in (("input", self.lista_entradas), ("output", self.lista_salidas)):
            columna = QWidget()
            columna.setObjectName("tarjetaES")
            columna.setMinimumWidth(144)
            cl = QVBoxLayout(columna)
            cl.setContentsMargins(0, 0, 0, 0)
            cl.setSpacing(0)
            cab_t = QFrame()
            cab_t.setObjectName("cabeceraTarjetaES")
            ctv = QVBoxLayout(cab_t)
            ctv.setContentsMargins(10, 6, 10, 6)
            ctv.setSpacing(1)
            ctl = QHBoxLayout()
            ctl.setContentsMargins(0, 0, 0, 0)
            ctl.setSpacing(6)
            etiqueta = QLabel("Sensores" if rol == "input" else "Actuadores")
            etiqueta.setObjectName("seccionES")
            etiqueta.setProperty("rol", rol)
            etiqueta.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            etiqueta.setTextFormat(Qt.TextFormat.RichText)
            badge = QLabel("0")
            badge.setObjectName("badgeTarjetaES")
            badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
            ctl.addWidget(etiqueta)
            ctl.addStretch(1)
            ctl.addWidget(badge)
            ctv.addLayout(ctl)
            cl.addWidget(cab_t)
            lista.setViewportMargins(0, 4, 0, 4)
            cl.addWidget(lista, 1)
            self.cuentas[rol] = etiqueta
            self.badges[rol] = badge
            columnas.append(columna)
        self._partes = (columnas[0], scroll, columnas[1])
        for lista in (self.lista_entradas, self.lista_salidas):  # el nombre entero de la variable, al pasar el ratón, en la barra de estado
            lista.entered.connect(lambda indice, lista=lista: self.detalle.emit((lista.item(indice.row()).toolTip() or "").replace("\n", " · ")))
            lista.viewport().installEventFilter(self)
        # asignar con dos clics, además de arrastrar: variable y canal (o canal y variable); Esc o un clic en vacío cancela
        self._eleccion = None  # ("variable", id) o ("canal", área, dirección)
        self._filtro_eleccion = _FiltroEleccion(self)
        self._filtro_puesto = False
        for lista in (self.lista_entradas, self.lista_salidas):
            lista.elegida.connect(self._clic_variable)
        self._estrecho = None
        self._disponer(False)
        # con la ventana pequeña el cuerpo entero se desplaza (barras cuando hacen falta) en vez de cortarse
        self.scroll_cuerpo = QScrollArea()
        self.scroll_cuerpo.setObjectName("scrollCuerpoES")
        self.scroll_cuerpo.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_cuerpo.setWidgetResizable(True)
        self.scroll_cuerpo.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_cuerpo.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_cuerpo.setWidget(cuerpo)
        raiz.addWidget(self.scroll_cuerpo, 1)
        # Pie: leyenda de los colores de tipo y resumen de lo asignado (`.es-footer`)
        pie = QFrame()
        pie.setObjectName("pieES")
        pl = QHBoxLayout(pie)
        pl.setContentsMargins(12, 6, 12, 6)
        pl.setSpacing(6)
        for texto, tipo in LEYENDA:
            cuadro = IndicadorES()
            cuadro.fijar((COLOR_TIPO.get(tipo, COLOR_CUALQUIERA),),
                         NIVEL_ASIGNADO if tipo == "bool" else NIVEL_ACTIVO)
            pl.addWidget(cuadro)
            pl.addWidget(QLabel(texto))
            pl.addSpacing(12)
        self.ayuda_vacio.setParent(pie)
        self.ayuda_vacio.setWordWrap(True)  # a media pantalla se parte en dos líneas: no fija el ancho mínimo de la ventana
        self.ayuda_vacio.setMinimumWidth(0)
        self.ayuda_vacio.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pl.addWidget(self.ayuda_vacio, 1)
        self.ayuda_vacio.show()
        from .resumen_escena import ContadoresES
        self.resumen = ContadoresES()
        pl.addWidget(self.resumen)
        raiz.addWidget(pie)
        self.dialogo_config = DialogoConfiguracion(self, titulo="Configuración de Modbus TCP/IP", solo_cerrar=True,
                                                   margen_contenido=estilo.E3, espaciado=estilo.E2)
        self.dialogo_config.setStyleSheet(estilo.hoja_global() + hoja_dialogo_es())
        self.config_widget = self.dialogo_config.contenedor_contenido
        configuracion = self.dialogo_config.cuerpo
        tarjeta_conn, lay_conn = crear_tarjeta("Conexión Modbus", self.config_widget)
        endpoint = QFormLayout()
        endpoint.setVerticalSpacing(estilo.E2)
        endpoint.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        self.host = CampoIPv4()
        self.puerto = _SpinConfiguracion()
        self.puerto.setRange(1, 65535)
        self.unidad = _SpinConfiguracion()
        self.unidad.setRange(0, 255)
        self.periodo = _SpinConfiguracion()
        self.periodo.setRange(5, 10000)
        self.periodo.setSuffix(" ms")
        self.timeout = _SpinConfiguracion()
        self.timeout.setRange(10, 10000)
        self.timeout.setSuffix(" ms")
        self.puerto.fijar_digitos(5)
        self.unidad.fijar_digitos(4)
        self.host.setToolTip("Copia la dirección del software que actúa como servidor Modbus. Debe coincidir con el servidor activo.")
        self.unidad.setToolTip("El ID de unidad configurado en el servidor Modbus; normalmente 1.")
        for texto, widget in (("Dirección IP", self.host), ("Puerto", self.puerto), ("ID de esclavo", self.unidad)):
            endpoint.addRow(texto, widget)
        lay_conn.addLayout(endpoint)
        fila_tarjetas = self.fila_tarjetas = QHBoxLayout()
        fila_tarjetas.setSpacing(estilo.E2)
        fila_tarjetas.addWidget(tarjeta_conn, 2, Qt.AlignmentFlag.AlignTop)
        configuracion.addLayout(fila_tarjetas)
        tarjeta_canales, lay_canales = crear_tarjeta("Canales del servidor", self.config_widget)
        rejilla_canales = QGridLayout()
        rejilla_canales.setColumnStretch(3, 1)
        rejilla_canales.addWidget(QLabel(textos.termino("campos", "desplazamiento")), 0, 1)
        rejilla_canales.addWidget(QLabel("Cantidad"), 0, 2)
        self.offsets, self.cantidades = {}, {}
        self.canales_editados = False
        for fila, (area, texto) in enumerate((("discrete", "I · Entradas digitales"), ("coil", "Q · Salidas digitales"),
                                             ("input-register", "AI · Entradas numéricas"), ("holding", "AQ · Salidas numéricas")), 1):
            offset, cantidad = _SpinConfiguracion(), _SpinConfiguracion()
            offset.setRange(0, 65535)
            cantidad.setRange(0, 256 if area in ("discrete", "coil") else 64)
            offset.fijar_digitos(5)
            cantidad.fijar_digitos(3)
            offset.valueChanged.connect(self._marcar_canales)
            cantidad.valueChanged.connect(self._marcar_canales)
            self.offsets[area], self.cantidades[area] = offset, cantidad
            rejilla_canales.addWidget(QLabel(texto), fila, 0)
            rejilla_canales.addWidget(offset, fila, 1, Qt.AlignmentFlag.AlignLeft)
            rejilla_canales.addWidget(cantidad, fila, 2, Qt.AlignmentFlag.AlignLeft)
        lay_canales.addLayout(rejilla_canales)
        self.b_restaurar_canales = QPushButton("Restablecer canales por defecto")
        self.b_restaurar_canales.setToolTip("16 digitales y 4 numéricos")
        self.b_restaurar_canales.clicked.connect(self.restablecer_canales)
        rejilla_canales.addWidget(self.b_restaurar_canales, 5, 0, 1, 3, Qt.AlignmentFlag.AlignRight)
        self.ayuda_canales = QLabel("Copia el desplazamiento y la cantidad del software del servidor. Estos ajustes no modifican el servidor.")
        self.ayuda_canales.setObjectName("ayudaTarjetaConfigES")
        self.ayuda_canales.setWordWrap(True)
        lay_canales.addWidget(self.ayuda_canales)
        fila_tarjetas.addWidget(tarjeta_canales, 3, Qt.AlignmentFlag.AlignTop)
        self.b_avanzado = QToolButton()
        self.b_avanzado.setText("Asignaciones y ajustes avanzados")
        self.b_avanzado.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.b_avanzado.setArrowType(Qt.ArrowType.RightArrow)
        estilo.boton_icono(self.b_avanzado)
        self.b_avanzado.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.b_avanzado.setFixedHeight(estilo.ALTO_CONTROL)
        self.b_avanzado.setObjectName("botonAvanzadoES")
        self.b_avanzado.clicked.connect(self._alternar_avanzado)
        configuracion.addWidget(self.b_avanzado)
        self.avanzado = QWidget()
        avanzado = QVBoxLayout(self.avanzado)
        avanzado.setContentsMargins(0, 0, 0, 0)
        avanzado.setSpacing(0)
        self.form_conexion = endpoint
        endpoint.addRow("Periodo", self.periodo)
        endpoint.addRow("Tiempo de espera", self.timeout)
        for campo in (self.periodo, self.timeout):
            endpoint.setRowVisible(campo, False)
        self._ancho_variable = 0
        self.tabla = QTableWidget(0, 8)
        from .campos_medidos import ColumnaNumerica
        self.columna_direccion = ColumnaNumerica(self.tabla, 5)
        self.tabla.setHorizontalHeaderLabels(
            ["Usar", "Variable", "Papel", "Tipo", "Área", "Dir.\n(base 0)", "Formato", "Escala"])
        self.tabla.horizontalHeaderItem(5).setToolTip("Dirección (base 0)")
        self.tabla.horizontalHeader().setSectionResizeMode(7, QHeaderView.ResizeMode.Stretch)
        self.tabla.verticalHeader().hide()
        self.tabla.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.tabla.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerItem)
        self._filas_tabla()
        self.tabla.viewport().installEventFilter(self)
        avanzado.addWidget(self.tabla)
        configuracion.addWidget(self.avanzado)
        self.avanzado.hide()
        self.zona_config = self.dialogo_config.area_scroll
        self.b_conectar = QPushButton("Conectar")
        self.b_conectar.clicked.connect(self.conectar)
        self.b_conectar.setProperty("primario", True)  # el botón principal de la cabecera
        self.b_desconectar = QPushButton("Desconectar")
        self.b_desconectar.clicked.connect(self.desconectar)
        self.b_desconectar.setEnabled(False)
        for b in (self.b_configuracion, self.b_conectar, self.b_desconectar):
            cabecera.addWidget(b)
        self.b_desconectar.hide()
        self.error_config = QLabel()
        self.error_config.setWordWrap(True)
        self.error_config.setStyleSheet(f"color:{estilo.ERROR}")
        configuracion.addWidget(self.error_config)
        self.error_config.hide()
        self.host.editingFinished.connect(self._config_editada)
        for widget in (self.puerto, self.unidad, self.periodo, self.timeout):
            widget.valueChanged.connect(self._config_editada)
        # Los controles de la cabecera del marco (IP, puerto y esclavo) escriben en los de Configuración (la única fuente de verdad) y vuelven a
        # copiarse de ellos: lo que se cambie en un sitio se ve en el otro y se aplica y guarda igual (`_config_editada`).
        self.lienzo.ip.editingFinished.connect(self._desde_marco)
        self.lienzo.puerto.valueChanged.connect(self._desde_marco)
        self.lienzo.unidad.valueChanged.connect(self._desde_marco)
        self._cargando = False
        from .conexion_directa import PanelDirecto
        self.directa = PanelDirecto(self)

    def minimumSizeHint(self):  # noqa: N802
        return QSize(480, 320)

    def eventFilter(self, objeto, evento):  # noqa: N802
        if (evento.type() == QEvent.Type.Resize and isinstance(objeto.parent(), QTableWidget)
                and objeto is self.tabla.viewport() and self.avanzado.isVisible()):
            self._ajustar_columna_variable()

        if evento.type() == QEvent.Type.Leave and objeto in (self.lista_entradas.viewport(), self.lista_salidas.viewport()):
            self.detalle.emit("")
        return super().eventFilter(objeto, evento)

    # -- asignar con dos clics (P3a): las mismas reglas (`admite`) y el mismo deshacer (`asignar`) que al soltar
    def eleccion(self):
        return self._eleccion

    def _clic_variable(self, vid):
        if self.bloqueado:
            return
        e = self._eleccion
        if e is not None and e[0] == "canal":
            if self.config.modo == "directo":
                if self.directa.dibujo.encaja(vid, e[2]):
                    self.cancelar_eleccion()
                    self.directa.dibujo.asignar(vid, e[1], e[2])
                    return
                self.directa.aviso_incompatibilidad(vid, e[2])
            elif self.admite(vid, e[1]):
                self.cancelar_eleccion()
                self.asignar(vid, e[1], e[2])
                return
        self._poner_eleccion(("variable", vid))

    def clic_canal(self, area, direccion):
        if self.bloqueado:
            return
        e = self._eleccion
        if e is not None and e[0] == "variable":
            if self.admite(e[1], area):  # (con una variable incompatible no pasa nada: sigue elegida)
                self.cancelar_eleccion()
                self.asignar(e[1], area, direccion)
            return
        self._poner_eleccion(None if e == ("canal", area, direccion) else ("canal", area, direccion))

    def cancelar_eleccion(self):
        self._poner_eleccion(None)

    def _poner_eleccion(self, eleccion):
        antes, self._eleccion = self._eleccion, eleccion
        self._vigilar_eleccion()
        self._pintar_eleccion()

    def _vigilar_eleccion(self):
        """El filtro de la aplicación solo está puesto con una elección pendiente y la vista de E/S a la vista."""
        app = QApplication.instance()
        quiere = self._eleccion is not None and self.isVisible()
        if quiere and not self._filtro_puesto:
            app.installEventFilter(self._filtro_eleccion)
        elif not quiere and self._filtro_puesto:
            app.removeEventFilter(self._filtro_eleccion)
        self._filtro_puesto = quiere

    def hideEvent(self, evento):  # noqa: N802
        super().hideEvent(evento)
        self._vigilar_eleccion()

    def showEvent(self, evento):  # noqa: N802
        super().showEvent(evento)
        self._vigilar_eleccion()
        self.directa.dibujo.asegurar_dibujo()

    def variables_asignadas(self):
        if self.config.modo == "directo":
            return {u.variable for u in self.config.uniones}
        return self.indicadores

    def _pintar_eleccion(self):
        for lista in (self.lista_entradas, self.lista_salidas):
            lista.clearSelection()
            lista.setCurrentItem(None)
        e = self._eleccion
        if e is not None and e[0] == "variable":
            item = self.indicadores_listas.get(e[1])
            if item is not None:
                item.setSelected(True)
        for (area, direccion), terminal in self.terminales.items():
            terminal.fijar_elegido(e == ("canal", area, direccion))

    def _es_de_la_eleccion(self, w, pos):
        """Si un clic en `w` (en `pos`, coordenadas de `w`) es de lo que se elige con clics (una variable de las listas, un canal) o de una
        barra de desplazamiento: no cancela."""
        while w is not None:
            if isinstance(w, (TerminalES, QScrollBar)):
                return True
            lista = w.parentWidget() if isinstance(w, QWidget) else None
            if isinstance(lista, ListaVariables) and w is lista.viewport():
                return lista.itemAt(pos) is not None
            w = lista
        return False

    def contexto_de(self, area):
        """Los nombres asignados al lado del PLC al que pertenece el canal de `area` (sensores a la izquierda, actuadores a la derecha)."""
        return self.contexto_izq if area in ("discrete", "input-register") else self.contexto_der

    UMBRAL_ESTRECHO = 900

    def _disponer(self, estrecho: bool) -> None:
        """Ancho: sensores | marco del PLC | actuadores. Estrecho (media pantalla): sensores y actuadores lado a lado arriba, con
        poca altura, y el marco del PLC debajo a todo el ancho, para que ningún nombre de canal («Salida numérica 11») se corte."""
        if estrecho == self._estrecho:
            return
        self._estrecho = estrecho
        sensores, scroll, actuadores = self._partes
        for w in self._partes:
            self._zona.removeWidget(w)
        for c in range(3):
            self._zona.setColumnStretch(c, 0)
        for f in range(2):
            self._zona.setRowStretch(f, 0)
        if estrecho:
            self._zona.addWidget(sensores, 0, 0)
            self._zona.addWidget(actuadores, 0, 1)
            self._zona.addWidget(scroll, 1, 0, 1, 2)
            self._zona.setColumnStretch(0, 1)
            self._zona.setColumnStretch(1, 1)
            self._zona.setRowStretch(1, 1)
            for w in (sensores, actuadores):
                w.setMinimumWidth(0)
                w.setMaximumHeight(150)
        else:
            self._zona.addWidget(sensores, 0, 0)
            self._zona.addWidget(scroll, 0, 1)
            self._zona.addWidget(actuadores, 0, 2)
            self._zona.setColumnStretch(0, 1)
            self._zona.setColumnStretch(1, 3)
            self._zona.setColumnStretch(2, 1)
            for w in (sensores, actuadores):
                w.setMinimumWidth(144)
                w.setMaximumHeight(16777215)
        self._repartir_zona()

    def _repartir_zona(self):
        """F5: con poco ancho (media pantalla y un cuarto) el mapa del PLC se lleva más que las listas, que ya se leen elididas con lo que las
        distingue: las etiquetas de los canales, que se cortaban a media palabra, ganan sitio."""
        if getattr(self, "_estrecho", True):
            return
        pocos = self.width() < 1200
        self._zona.setColumnStretch(0, 1)
        self._zona.setColumnStretch(1, 5 if pocos else 3)
        self._zona.setColumnStretch(2, 1)

    def _interior_para(self, ancho):
        """F5: la mitad del marco que cae dentro de él mide lo que necesita (indicador, nombre del canal más largo y el valor de un registro) y
        no más: lo que sobra de los 200 px de la escala normal pasa a la etiqueta de la variable asignada. Nunca más que el de la escala."""
        fm = QFontMetrics(self.font())
        canal = max(fm.horizontalAdvance(f"{t} 999") for t in ETIQUETA_CANAL.values())
        necesario = 3 + 4 + 6 + canal + 6 + fm.horizontalAdvance("-327,68") + 3 + 4  # (márgenes, indicador, hueco, canal, hueco, valor y holgura)
        base = estilo.ESCALAS[self.escala]["ANCHO_INTERIOR_ES"]
        return base if ancho >= 1200 else min(base, necesario)

    def _ajustar_cabecera(self, ancho: int) -> None:
        """Mantiene selector, estado y acciones en una fila, compactando los rótulos según su ancho real."""
        if not hasattr(self, "directa"):
            return
        fila = self.fila_alta.layout()
        muy_estrecho = ancho < estilo.UMBRAL_MUY_ESTRECHO
        self.titulo_es.setVisible(not muy_estrecho)
        self.sep_cab.setVisible(not muy_estrecho)
        fila.setSpacing(estilo.E1 if muy_estrecho else estilo.E2)
        self.directa.ajustar_selector(muy_estrecho)

        pastilla = self.pastilla_conexion
        if not pastilla.isHidden():
            pastilla.setText(self._texto_pastilla if not muy_estrecho else "● Conectado")
            if fila.sizeHint().width() > ancho:
                pastilla.setText("● Conectado")
        if fila.sizeHint().width() > ancho:
            self.directa.ajustar_selector(True)
        if fila.sizeHint().width() > ancho:
            self.titulo_es.hide()
            self.sep_cab.hide()

    def resizeEvent(self, evento):  # noqa: N802
        super().resizeEvent(evento)
        self._ajustar_cabecera(self.width())
        estrecho = self.width() < self.UMBRAL_ESTRECHO
        self._disponer(estrecho)
        self._repartir_zona()
        interior = self._interior_para(self.width())
        if interior != self.ancho_interior:
            self.ancho_interior = interior
            self.lienzo.fijar_interior(interior)
            if self.doc is not None:
                self._dibujar()
                self.mostrar_valores(self._ultimos_valores)
        self.resumen.apilar(estrecho)

    def restablecer_canales(self):
        self._cargando=True
        for area,rango in CANALES_INICIALES.items():
            ocupadas=[s.direccion for s in self.config.senales if s.area==area]
            inicio=self.offsets[area].value()
            self.cantidades[area].setValue(max(rango["cantidad"],max(ocupadas,default=inicio-1)-inicio+1))
        self._cargando=False
        self._aplicar()

    def _config_editada(self, *args):
        if not self._cargando and not self.bloqueado and self.doc is not None:
            self._aplicar()
        self._sincronizar_marco()

    def _desde_marco(self, *args):
        """Se cambió la IP, el puerto o el esclavo en la cabecera del marco: pasan a los campos de Configuración y se aplican como si se hubieran
        escrito allí (un valor no válido no se aplica y se marca)."""
        if self._cargando or self.bloqueado or self.conectado or self.doc is None or self._copiando_marco:
            return
        self._copiando_marco = True
        try:
            for destino, origen in zip(self.host.cajas, self.lienzo.ip.cajas):
                destino.setText(origen.text())
                destino._previo = origen.text()
            for destino, origen in ((self.puerto, self.lienzo.puerto), (self.unidad, self.lienzo.unidad)):
                if destino.value() != origen.value():
                    destino.blockSignals(True)
                    destino.setValue(origen.value())
                    destino.blockSignals(False)
        finally:
            self._copiando_marco = False
        self._config_editada()

    def _sincronizar_marco(self):
        """Los controles de la cabecera del marco muestran lo mismo que los de Configuración (cuando no coincide, porque se cambió allí o al
        cargar el proyecto) y la IP se marca si no es válida. Con la conexión activa o sin proyecto, la cabecera es el texto de solo lectura."""
        if self.config.modo == "directo":
            return
        if self._copiando_marco:
            return
        self._copiando_marco = True
        try:
            ip = self.lienzo.ip
            for destino, origen in zip(ip.cajas, self.host.cajas):
                if destino.text() != origen.text():
                    destino.setText(origen.text())
                    destino._previo = origen.text()
            for destino, origen in ((self.lienzo.puerto, self.puerto), (self.lienzo.unidad, self.unidad)):
                if destino.value() != origen.value():
                    destino.blockSignals(True)
                    destino.setValue(origen.value())
                    destino.blockSignals(False)
            invalida = not es_ipv4(self.host.text())
            for caja in ip.cajas:
                if caja.property("invalido") != invalida:
                    estilo.poner(caja, invalido=invalida)
            self.lienzo.cabecera_marco.setCurrentWidget(self.lienzo.edicion_destino if self.doc is not None and not self.conectado and not self.bloqueado
                                                        else self.lienzo.destino)
        finally:
            self._copiando_marco = False

    def _escala(self, area, direccion):
        return "1" if area in ("discrete", "coil") else self.escalas_base.get(f"{area}:{direccion}", "100")

    def abrir_configuracion(self):
        if self.config.modo == "directo":
            return self.directa.configuracion()
        self.dialogo_config.show()
        self.dialogo_config.raise_()
        self._anchos_controles()  # (con el diálogo ya pulido: la letra y la hoja de estilo son las que se ven)

    def _marcar_canales(self):
        self.canales_editados = True
        self._config_editada()

    @staticmethod
    def _alto_fila_tabla(escala=None):
        """El alto de las filas de la tabla avanzada: el del control (y no menos que una fila de lista), para que los desplegables y los campos
        de sus celdas (`setCellWidget`) midan lo que la fila y su texto se lea entero."""
        e = estilo.ESCALAS[escala] if escala else estilo.ESCALAS[estilo.ESCALA]
        return max(e["ALTO_FILA"], e["ALTO_CONTROL"])

    def _anchos_controles(self):
        """Cada columna de controles mide lo que pide su control o su cabecera, lo que sea mayor, y el control ocupa la celda entera:
        el área y el formato se leen enteros y la dirección mide lo justo para 5 cifras y sus flechas. «Escala» se queda el resto."""
        cab = self.tabla.horizontalHeader()
        fm = self.tabla.fontMetrics()
        for col in (0, 1, 2, 3, 4, 5, 6):
            pide = [cab.sectionSizeFromContents(col).width()]
            if col in (1, 2, 3):  # texto: con la letra que se ve ahora (no la de cuando se llenó la tabla)
                pide += [fm.horizontalAdvance(self.tabla.item(f, col).text()) + 16 for f in range(self.tabla.rowCount())
                         if self.tabla.item(f, col) is not None]
            elif col == 5:
                from .campos_medidos import ancho_numero
                pide += [ancho_numero(self.tabla.cellWidget(f, col)) for f in range(self.tabla.rowCount())]
            elif col != 0:
                pide += [self.tabla.cellWidget(f, col).sizeHint().width() for f in range(self.tabla.rowCount())]
            ancho = max(pide)
            if col == 1:
                ancho = min(ancho, max(pide[0], self.dialogo_config.width() // 5))
            self.tabla.setColumnWidth(col, ancho)
        self._ancho_variable = self.tabla.columnWidth(1)
        self._ajustar_columna_variable()
        filas = min(6, max(1, self.tabla.rowCount()))
        alto = cab.sizeHint().height() + filas * self.tabla.verticalHeader().defaultSectionSize()
        self.tabla.setFixedHeight(alto + 2 * self.tabla.frameWidth())

    def _ajustar_columna_variable(self):
        cab = self.tabla.horizontalHeader()
        disponible = self.tabla.viewport().width() - cab.sectionSizeFromContents(7).width()
        disponible -= sum(self.tabla.columnWidth(c) for c in (0, 2, 3, 4, 5, 6))
        ancho = min(self._ancho_variable, max(cab.sectionSizeFromContents(1).width(), disponible))
        self.tabla.setColumnWidth(1, ancho)

    def _filas_tabla(self, escala=None):
        alto = self._alto_fila_tabla(escala)
        cab = self.tabla.verticalHeader()
        cab.setDefaultSectionSize(alto)
        cab.setMinimumSectionSize(alto)
        for fila in range(self.tabla.rowCount()):
            self.tabla.setRowHeight(fila, alto)

    def _alternar_avanzado(self):
        mostrar = self.avanzado.isHidden()
        self.avanzado.setVisible(mostrar)
        self.b_avanzado.setArrowType(Qt.ArrowType.DownArrow if mostrar else Qt.ArrowType.RightArrow)
        for campo in (self.periodo, self.timeout):
            self.form_conexion.setRowVisible(campo, mostrar)
        estilo.poner(self.b_avanzado, abierto=mostrar)
        if mostrar:
            self._anchos_controles()
        self._ajustar_alto_dialogo()
        # Las tarjetas reciben LayoutRequest después de ocultar los campos del formulario.
        QTimer.singleShot(0, self.dialogo_config, self._ajustar_alto_dialogo)

    def _ajustar_alto_dialogo(self):
        d = self.dialogo_config
        cuerpo = d.cuerpo
        cuerpo.invalidate()
        cuerpo.activate()
        margen_v = d.layout().contentsMargins().top() + d.layout().contentsMargins().bottom()
        alto = max(cuerpo.minimumSize().height(), cuerpo.totalHeightForWidth(d.width()))
        pedido = alto + d.cabecera.sizeHint().height() + d.pie.sizeHint().height() + margen_v
        d.resize(d.width(), min(d.maximumHeight(), pedido))
        if not self.avanzado.isHidden():
            self.zona_config.ensureWidgetVisible(self.tabla)

    def _colocar_dialogo(self):
        """Reserva al abrir el espacio disponible para desplegar hacia abajo sin mover la cabecera."""
        d = self.dialogo_config
        # Restablecer la restricción de la apertura anterior permite cambiar de monitor o de ventana.
        d.setMinimumWidth(0)
        disponible = self.window().size() if self.window().isVisible() else self.screen().availableGeometry().size()
        marco = d.frameGeometry().size() - d.size()
        objetivo = QSize(min(1050, disponible.width()), disponible.height())
        tam = d.ajustar_tamano(objetivo)
        ancho = min(tam.width(), d.maximumWidth() - max(0, marco.width()))
        alto = d.maximumHeight() - max(0, marco.height())
        d.setMaximumHeight(alto)
        d.setFixedWidth(ancho)
        # El umbral se mide con las tarjetas reales para respetar también la escala grande.
        tarjetas = self.fila_tarjetas
        requerido = sum(tarjetas.itemAt(i).widget().sizeHint().width() for i in range(tarjetas.count()))
        margen = d.cuerpo.contentsMargins()
        apilar = ancho < max(estilo.UMBRAL_MUY_ESTRECHO, requerido + margen.left() + margen.right() + tarjetas.spacing())
        tarjetas.setDirection(QBoxLayout.Direction.TopToBottom if apilar else QBoxLayout.Direction.LeftToRight)
        d.cuerpo.invalidate()
        d.contenedor_contenido.updateGeometry()
        d.area_scroll.updateGeometry()
        d.layout().invalidate()
        self._anchos_controles()
        self._ajustar_alto_dialogo()

    def mostrar_tiempos(self, medidas, ultima_parada=None):
        """Cadencia observada y duración del intercambio, sin confundirlas con la parada física. Se guarda en `tiempos`
        (texto y tooltip), que permanece oculto."""
        def ms(clave):
            return textos.numero(medidas[clave], decimales=1) + " ms"
        if "ciclo_ms" not in medidas:
            self.tiempos.clear()
            self.tiempos.hide()
            return
        prefijo = "Sondeo " + ms("sondeo_ms") + " · " if "sondeo_ms" in medidas else ""
        self.tiempos.setText(prefijo + "Ciclo " + ms("ciclo_ms") + " · máx. " + ms("ciclo_max_ms"))
        lineas = ["Medidas desde la última conexión."]
        for clave, nombre in (("sondeo_ms", "Intervalo real entre lecturas"),
                              ("sondeo_max_ms", "Máximo intervalo entre lecturas"),
                              ("leer_red_ms", "Lectura por red"),
                              ("leer_espera_ms", "Espera antes de aplicar la lectura"),
                              ("evolucion_ms", "Evolución del GRAFCET"),
                              ("escribir_red_ms", "Escritura por red"),
                              ("ciclo_ms", "Lectura hasta salida confirmada"),
                              ("ciclo_max_ms", "Máximo del ciclo")):
            if clave in medidas:
                lineas.append(nombre + ": " + ms(clave))
        if ultima_parada:
            lineas.append("")
            lineas.append("Última salida desactivada por el GRAFCET: " + ", ".join(ultima_parada["salidas"]))
            lineas.append("Entradas leídas antes de confirmar esa desactivación:")
            for entrada in ultima_parada["entradas"]:
                valores = ", ".join(k + " = " + (str(int(v)) if isinstance(v, bool) else str(v))
                                    for k, v in entrada["valores"].items())
                antes = textos.numero(entrada["antes_ms"], decimales=1)
                lineas.append(antes + " ms antes: " + valores)
        lineas.append("El ciclo no incluye la espera hasta el siguiente sondeo ni el movimiento después de desactivar la salida.")
        self.tiempos.setToolTip("\n".join(lineas))
        # La línea queda oculta: la medida se conserva (texto y detalle), pero no se enseña al alumno.

    def _abrir_arreglar(self):
        self.directa.abrir_arreglar()

    def mostrar_estado(self, estado, mensaje, *, reintentar=True, arreglar=False):
        texto = self.directa.ayuda_servidor.mostrar(mensaje, self.config.modo == "directo" and estado == "error")
        aviso_salidas = "Salidas no garantizadas."
        if aviso_salidas in mensaje and aviso_salidas not in texto:
            texto = f"{texto.rstrip('. ')}. {aviso_salidas}"
        mensaje = texto
        self.estado.presentar(estado, mensaje)
        self.directa.actualizar_selector(self.conectado)
        conectado = estado == "conectado"
        self._hubo_conexion |= conectado
        fallo = estado in ("error", "diagnostico")
        self._requiere_arreglar = bool(estado == "error" and arreglar)
        estilo.poner(self.fila_estado, fallo=fallo)
        if conectado:
            host = self.config.host
            if ":" in host:
                host = f"[{host}]"
            texto = f"● Conectado · {host}:{self.config.puerto}"
            pastilla = self.pastilla_conexion
            self._texto_pastilla = texto
            pastilla.setText(texto)
            pastilla.setToolTip(f"{texto}\n{mensaje}")
            pastilla.ensurePolished()
        self.pastilla_conexion.setVisible(conectado)
        self._ajustar_cabecera(self.width())
        self.check.setVisible(not conectado)
        self.check.setText("✓" if conectado else "✕" if fallo else "●")
        self.check.setStyleSheet(
            f"background:{estilo.ERROR if fallo else 'transparent'}; "
            f"color:{estilo.BLANCO if fallo else estilo.TINTA_3}; "
            f"border-radius:{estilo.R_M}px; font-size:{self.letra}px; font-weight:600"
        )
        self.check.setToolTip(mensaje)
        self._pintar_color_estado(estado)
        self.b_arreglar.setVisible(self._requiere_arreglar)
        self.b_arreglar.setEnabled(
            self.doc is not None and not self.conectado and self.directa.edicion is not None
        )
        self.b_reintentar.setVisible(
            estado == "error" and reintentar and not self._requiere_arreglar and not mensaje.startswith("Desconectado")
        )
        self.b_reintentar.setEnabled(self.doc is not None and not self.conectado)
        self.fila_estado.setVisible(bool(self.estado.text()) if conectado else
                                   estado != "desconectado" or mensaje != "Desconectado")
        self.estado_cambiado.emit(estado, mensaje)

    def _pintar_color_estado(self, estado):
        if estado in ("error", "diagnostico"):
            color = estilo.ERROR
        elif self.avisos_entrada or (self._hubo_conexion and estado != "conectado"):
            color = estilo.AVISO
        else:
            color = estilo.TINTA_2
        self.estado.setStyleSheet(f"color:{color}; font-weight:600")

    def admite(self, vid, area):
        v = next((v for v in self.variables if v["id"] == vid), None)
        return bool(v and not self.bloqueado and encaja(v, area))

    def autoasignar(self, nuevas):
        """Solo variables recién creadas; nunca desplaza una asignación existente."""
        if self.config.modo == "directo":
            return []
        if self.bloqueado:return []
        sin_canal=[]
        for v in self.variables:
            if v['id'] not in nuevas or any(s.variable==v['id'] for s in self.config.senales):continue
            digital=v['type']['kind']=='bool'
            if v['type']['kind'] not in ('bool','int','decimal'):continue
            area=('discrete' if digital else 'input-register') if v['role']=='input' else ('coil' if digital else 'holding')
            rango=self.config.canales.get(area,CANALES_INICIALES[area])
            ocupadas={s.direccion for s in self.config.senales if s.area==area}
            libre=next((i for i in range(rango['offset'],rango['offset']+rango['cantidad']) if i not in ocupadas),None)
            if libre is None:sin_canal.append(v['name'])
            else:self.asignar(v['id'],area,libre)
        return sin_canal

    def asignar(self, vid, area, direccion):
        if not self.admite(vid, area):
            return False
        self._cargando = True
        for fila, v in enumerate(self.variables):
            if v["id"] != vid and self.tabla.cellWidget(fila, 0).isChecked() and self.tabla.cellWidget(fila, 4).currentData() == area and self.tabla.cellWidget(fila, 5).value() == direccion:
                self.tabla.cellWidget(fila, 0).setChecked(False)
            if v["id"] == vid:
                seleccionada = fila
        self._cargando = True
        nueva = not self.tabla.cellWidget(seleccionada, 0).isChecked()
        combo = self.tabla.cellWidget(seleccionada, 4)
        combo.setCurrentIndex(combo.findData(area))
        self.tabla.cellWidget(seleccionada, 5).setValue(direccion)
        if nueva:
            self.tabla.cellWidget(seleccionada, 7).setText("—" if area in ("discrete", "coil") else self._escala(area, direccion))
        self.tabla.cellWidget(seleccionada, 0).setChecked(True)
        self._cargando = False
        self._aplicar()
        return True

    def quitar(self, vid):
        if self.bloqueado:
            return
        self._cargando = True
        for fila, v in enumerate(self.variables):
            if v["id"] == vid:
                self.tabla.cellWidget(fila, 0).setChecked(False)
        self._cargando = False
        self._aplicar()

    @staticmethod
    def firma(doc):
        """Lo del modelo que ve este panel: sus variables de entrada y salida (ID, nombre, papel y tipo)."""
        return tuple((v["id"], v["name"], v["role"], json.dumps(v["type"], sort_keys=True))
                     for v in doc["variables"] if v["role"] in ("input", "output"))

    @staticmethod
    def _depurar(doc, config, nombres):
        """Separa las asignaciones de `config` que siguen casando con las variables de `doc` de las que ya no: la variable
        no existe, ya no es de entrada ni de salida (pasó a interna), o su papel o tipo ya no casan con el área. Devuelve la
        configuración sin ellas (la misma, si no hay ninguna) y un texto por cada una quitada. `nombres` {ID: nombre} de las
        variables que había antes."""
        todas = {v["id"]: v for v in doc["variables"]}
        variables = {i: v for i, v in todas.items() if v["role"] in ("input", "output")}
        validas, quitadas = [], []
        for s in config.senales:
            v = variables.get(s.variable)
            canal = f"{ETIQUETA_CANAL.get(s.area, s.area)} {s.direccion}"
            if v is None and s.variable in todas:  # existe, pero ya es interna: el mismo aviso que `Configuracion.quitar_obsoletas`
                quitadas.append(f"«{todas[s.variable]['name']}» ya no es de entrada ni de salida")
            elif v is None:
                quitadas.append(f"«{nombres.get(s.variable, s.variable)}» ya no existe")
            elif v["type"]["kind"] not in ("bool", "int", "decimal") or s.area not in areas_variable(v):
                quitadas.append(f"«{v['name']}» ya no encaja en {canal}")
            else:
                validas.append(s)
        return (replace(config, senales=validas) if quitadas else config), quitadas

    def cargar(self, doc, config=None, avisos=()):
        """Pone en el panel las variables de `doc` y el mapa `config` (por defecto, uno nuevo con la última conexión
        propuesta). Las asignaciones que ya no casan con el modelo se quitan y se avisa en el estado. Devuelve esos avisos;
        `avisos` son los de lo ya quitado al leer el mapa (`Configuracion.cargar`), que van delante."""
        if config is not None and config.modo == "directo":
            return self.directa.cargar(doc, config)
        self.directa.seleccionar("modbus")
        if self.doc is None or self.doc["id"] != doc["id"]:
            self.cancelar_eleccion()
            self.tabla.clearSelection()
        self._cargando = True
        aviso_previo=self.aviso if self.doc is not None and self.doc["id"]==doc["id"] else ""
        nombres = {v["id"]: v["name"] for v in self.variables}
        host, puerto, unidad = self.conexion_defecto
        prefs = self.parametros_defecto
        if config is None:
            config = Configuracion(host, puerto, unidad, prefs.get("periodo_ms", 20), prefs.get("timeout_ms", 500),
                                   modelo=doc["id"], canales=copy.deepcopy(CANALES_INICIALES),
                                   )
            self.escalas_base = dict(prefs.get("escalas", {}))
            self.aviso_host = self.aviso_host_defecto
        else:
            self.escalas_base = {f"{s.area}:{s.direccion}": s.escala for s in config.senales}
            self.aviso_host = getattr(config, "aviso_host", "") or (
                self.aviso_host if self.doc is not None and self.doc["id"] == doc["id"] and config.host == self.host.text() else "")
        config, quitadas = self._depurar(doc, config, nombres)
        quitadas = [*avisos, *quitadas]
        self.doc = doc
        self.config = config
        c = self.config
        for area in AREAS:
            posiciones = [s.direccion for s in c.senales if s.area == area]
            rol = "input" if area == "input-register" else "output"
            base = CANALES_INICIALES[area]["cantidad"]
            limite = 256 if area in ("discrete", "coil") else 64
            offset = min(posiciones) if posiciones and max(posiciones) >= limite else 0
            cantidad = max(base, max(posiciones) - offset + 1 if posiciones else 0)
            rango = c.canales.get(area, {"offset": offset, "cantidad": cantidad})
            self.offsets[area].setValue(rango["offset"])
            self.cantidades[area].setValue(rango["cantidad"])
        self.canales_editados = False
        self.host.setText(c.host)
        for w, valor in ((self.puerto, c.puerto), (self.unidad, c.unidad), (self.periodo, c.periodo_ms), (self.timeout, c.timeout_ms)):
            w.setValue(valor)
        self.variables = [v for v in doc["variables"] if v["role"] in ("input", "output")]
        mapa = {s.variable: s for s in c.senales}
        ocupadas = {area: {s.direccion for s in c.senales if s.area == area} for area in AREAS}
        self.tabla.setRowCount(len(self.variables))
        self._filas_tabla()
        for fila, v in enumerate(self.variables):
            s = mapa.get(v["id"])
            digital = v["type"]["kind"] == "bool"
            usar = _CasillaCentrada()
            usar.setChecked(s is not None)
            usar.setEnabled(v["type"]["kind"] in ("bool", "int", "decimal"))
            self.tabla.setCellWidget(fila, 0, usar)
            for col, texto in ((1, v["name"]), (2, "Entrada" if v["role"] == "input" else "Salida"), (3, textos.nombre_tipo(v["type"]["kind"]))):
                item = QTableWidgetItem(texto)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setToolTip(texto if col == 1 else v["id"])
                self.tabla.setItem(fila, col, item)
            area = _ComboConfiguracion()
            for clave in areas_variable(v):
                area.addItem({"discrete": "DI", "coil": "Coils", "input-register": "IR", "holding": "HR"}[clave], clave)
                area.setItemData(area.count() - 1, AREAS[clave], Qt.ItemDataRole.ToolTipRole)
            area.setCurrentIndex(area.findData(s.area) if s else 0)
            acotar_desplegable(area)
            area.setToolTip("Entradas para sensores y salidas para actuadores. Copia la asignación del servidor Modbus.")
            self.tabla.setCellWidget(fila, 4, area)
            direccion = _SpinConfiguracion()
            direccion.setRange(0, 65535)  # (ocupa su celda: la columna mide lo justo, `_anchos_controles`)
            propuestas = ocupadas[area.currentData()]
            propuesta = next((n for n in range(65536) if n not in propuestas), 0)
            direccion.setValue(s.direccion if s else propuesta)
            propuestas.add(direccion.value())
            direccion.setToolTip("Número de entrada o salida en el servidor Modbus: Entrada 0 → 0, Salida 0 → 0. Áreas independientes.")
            self.tabla.setCellWidget(fila, 5, direccion)
            formato = _ComboConfiguracion()
            for clave in (["BOOL"] if digital else ["INT16", "UINT16"]):
                formato.addItem(clave, clave)
                formato.setItemData(formato.count() - 1, FORMATOS[clave], Qt.ItemDataRole.ToolTipRole)
            acotar_desplegable(formato)
            formato.setCurrentIndex(formato.findData(s.formato) if s else 0)
            self.tabla.setCellWidget(fila, 6, formato)
            escala = QLineEdit("—" if digital else s.escala if s else self._escala(area.currentData(), direccion.value()))
            escala.setReadOnly(digital)
            escala.setEnabled(not digital)
            escala.setToolTip("No aplica a BOOL (escala fija 1)" if digital else "Valor GRAFCET = registro / escala. Predeterminada: 100")
            self.tabla.setCellWidget(fila, 7, escala)
            usar.toggled.connect(self._config_editada)
            area.currentIndexChanged.connect(self._config_editada)
            direccion.valueChanged.connect(self._config_editada)
            formato.currentIndexChanged.connect(self._config_editada)
            escala.editingFinished.connect(self._config_editada)
        self.tabla.resizeColumnsToContents()
        self._anchos_controles()
        self.firma_modelo = self.firma(doc)
        self.pendiente = False
        aviso_nuevo=f"Asignaciones quitadas: {'; '.join(quitadas)}" if quitadas else ""
        self.aviso=" · ".join(x for x in (aviso_previo,aviso_nuevo) if x)
        self._dibujar()
        self._cargando = False
        self._sincronizar_marco()
        return quitadas

    def reiniciar(self):
        """Limpia la selección, los avisos de lectura y el estado de la vista directa al cambiar de proyecto."""
        self.cancelar_eleccion()
        self.tabla.clearSelection()
        self.mostrar_redondeos({}, {})
        self.mostrar_tiempos({}, None)
        self.aviso = ""
        self._requiere_arreglar = False
        self.b_arreglar.hide()
        self._pintar_nota()
        self.directa.reiniciar()

    def actualizar(self, doc):
        """El modelo ha cambiado (variables nuevas, renombradas, de otro tipo o papel, o borradas): vuelve a poner listas,
        canales y tabla con las variables actuales. Conserva la configuración (servidor, canales, lo escrito en
        Configuración y aún sin aplicar) y las asignaciones que siguen casando; quita, con aviso, las que ya no. Si lo que
        ve el panel no ha cambiado, no reconstruye nada. Devuelve los avisos de lo quitado."""
        config = self.directa.sincronizar_borrados(doc)
        if config is not None:
            avisos = self.cargar(doc, config)
            self.aplicar.emit(self.config)
            return avisos
        if self.config.modo == "directo":
            return self.directa.actualizar(doc)
        if self.doc is None:
            return self.cargar(doc)
        if self.firma(doc) == self.firma_modelo:
            self.doc = doc  # lo demás del modelo (etapas, valores iniciales…) no cambia lo que se ve, pero sí lo que se valida
            return []
        try:
            base = self.obtener()
        except ValueError:  # lo escrito a medias no es válido: se parte del último mapa aplicado
            base = self.config
        recolocar = set()
        if not self.bloqueado:  # con la conexión viva el mapa no se mueve
            base, recolocar = self._separar_por_cambio_de_tipo(doc, base)
        quitadas = self.cargar(doc, base)
        sin_canal = self.autoasignar(recolocar)
        if sin_canal:
            self.aviso = " · ".join(t for t in (self.aviso, "Sin canal Modbus libre: " + ", ".join(sin_canal)) if t)
            self._pintar_nota()
        return quitadas

    @staticmethod
    def _separar_por_cambio_de_tipo(doc, config):
        """Las asignaciones de variables que han pasado de booleana a numérica (Entera o Decimal, igual) no se pueden
        conservar en su canal digital, pero tampoco se avisa de que se quitan: se vuelven a colocar solas en un registro,
        como una variable nueva. Devuelve la configuración sin ellas y el conjunto de IDs que hay que recolocar."""
        variables = {v["id"]: v for v in doc["variables"] if v["role"] in ("input", "output")}
        recolocar, conservadas = set(), []
        for s in config.senales:
            v = variables.get(s.variable)
            ahora_numerica = v is not None and v["type"]["kind"] in ("int", "decimal")
            if ahora_numerica and s.area in ("discrete", "coil"):
                recolocar.add(s.variable)
            else:
                conservadas.append(s)
        return (replace(config, senales=conservadas) if recolocar else config), recolocar

    def _pintar_nota(self):
        partes = (self.aviso_host, self.aviso, self.avisos_escala, self.pista_canales, "Hay variables nuevas o cambiadas: se verán al desconectar" if self.pendiente else "")
        self.estado.fijar_nota(" · ".join(t for t in (*self.avisos_entrada.values(), *partes) if t))

    def obtener(self):
        if self.config.modo == "directo":
            return self.directa.obtener()
        senales = []
        for fila, v in enumerate(self.variables):
            if self.tabla.cellWidget(fila, 0).isChecked():
                senales.append(Senal(v["id"], self.tabla.cellWidget(fila, 4).currentData(),
                                     self.tabla.cellWidget(fila, 5).value(), self.tabla.cellWidget(fila, 6).currentData(),
                                     "1" if v["type"]["kind"] == "bool" else self.tabla.cellWidget(fila, 7).text()))
        c = Configuracion(self.host.text(), self.puerto.value(), self.unidad.value(),
                          self.periodo.value(), self.timeout.value(), self.doc["id"], senales)
        c.canales = ({area: {"offset": self.offsets[area].value(), "cantidad": self.cantidades[area].value()}
                      for area in AREAS})
        c.validar(self.doc)
        return c

    def _aplicar(self):
        try:
            c = self.obtener()
        except ValueError as exc:
            self.mostrar_estado("error", f"Mapa inválido: {exc}", reintentar=False)
            self.error_config.setText(f"Mapa inválido: {exc}")
            self.error_config.show()
            self._ajustar_alto_dialogo()
            return False
        if not self.error_config.isHidden():
            self.error_config.clear()
            self.error_config.hide()
            self._ajustar_alto_dialogo()
            if not self.conectado:
                self.mostrar_estado("desconectado", "Configuración actualizada · desconectado. Pulsa «Conectar».")
        self.config = c
        self.escalas_base.update({f"{s.area}:{s.direccion}": s.escala for s in c.senales})
        self.aviso = ""  # el usuario ya ha actuado sobre el mapa
        self.aviso_host = ""  # (y ha puesto la IP, que obtener() ya validó)
        self._dibujar()
        if not self.conectado and self.b_reintentar.isHidden():
            self.estado.setText("Configuración actualizada · desconectado. Pulsa «Conectar».")
        self.aplicar.emit(c)
        return True

    def _dibujar(self):
        if self.config.modo == "directo":
            return self.directa.dibujar()
        self.indicadores.clear()
        self.terminales.clear()
        self.indicadores_listas.clear()
        c = self.config
        self.destino.setText(f"({c.host}:{c.puerto}) · ID {c.unidad}")
        self.ayuda_vacio.show()
        for fila in (self.fila_entradas, self.fila_salidas):
            while fila.count():
                item = fila.takeAt(0)
                if item.widget():
                    viejo = item.widget()
                    viejo.hide()
                    viejo.setParent(None)  # (fuera del árbol de la ventana ya: hasta que se borre de verdad, no hay que repasarlo cada vez que cambia la hoja)
                    viejo.deleteLater()
        variables = {v["id"]: v for v in self.variables}
        self.lista_entradas.clear()
        self.lista_salidas.clear()
        asignadas = {s.variable: f"{ETIQUETA_CANAL[s.area]} {s.direccion}" for s in c.senales}
        for rol, titulo in (("input", "Sensores"), ("output", "Actuadores")):
            cuenta = sum(v["role"] == rol for v in self.variables)
            self.cuentas[rol].setText(titulo)
            self.badges[rol].setText(str(cuenta))
        # los nombres de cada lista y de cada lado del PLC: el recorte de un nombre largo conserva lo que lo distingue de los demás
        self.lista_entradas.contexto.fijar([v["name"] for v in self.variables if v["role"] == "input"])
        self.lista_salidas.contexto.fijar([v["name"] for v in self.variables if v["role"] == "output"])
        self.contexto_izq.fijar([variables[s.variable]["name"] for s in c.senales if s.variable in variables and s.area in ("discrete", "input-register")])
        self.contexto_der.fijar([variables[s.variable]["name"] for s in c.senales if s.variable in variables and s.area in ("coil", "holding")])
        alto_var = ALTO_VARIABLE + (2 if self.escala == "grande" else 0)
        for v in self.variables:
            item = QListWidgetItem(v["name"])
            item.setSizeHint(QSize(0, alto_var))
            item.setData(Qt.ItemDataRole.UserRole, v["id"])
            item.setData(ROL_COLOR, color_tipo(v))
            item.setData(ROL_ASIGNADA, v["id"] in asignadas)
            item.setData(ROL_ACTIVO, False)
            item.setToolTip(f"{v['name']}\n{TIPOS[v['type']['kind']]} · " + (f"asignada a {asignadas[v['id']]}" if v["id"] in asignadas else "sin asignar"))
            if v["type"]["kind"] == "duration":
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsDragEnabled)
            (self.lista_entradas if v["role"] == "input" else self.lista_salidas).addItem(item)
            self.indicadores_listas[v["id"]] = item
        mapa = {(s.area, s.direccion): s for s in c.senales}
        direcciones_area = {}
        for area in AREAS:
            rango = c.canales.get(area)
            direcciones_area[area] = (list(range(rango["offset"], rango["offset"] + rango["cantidad"])) if rango else
                                     sorted(set(range(CANALES_INICIALES[area]["cantidad"])) | {d for a, d in mapa if a == area}))
        digitales = max(len(direcciones_area[a]) for a in ("discrete", "coil"))
        for area in AREAS:
            numerica = area in ("input-register", "holding")
            entrada = area in ("discrete", "input-register")
            direcciones = direcciones_area[area]
            fila = self.fila_entradas if entrada else self.fila_salidas
            if numerica:
                hueco = digitales - len(direcciones_area["discrete" if entrada else "coil"])
                if hueco:
                    fila.addSpacing(hueco * self.alto_fila)
            for direccion in sorted(direcciones):
                s = mapa.get((area, direccion))
                v = variables.get(s.variable) if s else None
                terminal = TerminalES(self, area, direccion, v, aviso_escala(v, s))
                fila.addWidget(terminal)
                self.terminales[(area, direccion)] = terminal
                if v:
                    self.indicadores[v["id"]] = (terminal.led, terminal.valor)
        ni = sum(variables[s.variable]["role"] == "input" for s in c.senales if s.variable in variables)
        nq = len(c.senales) - ni
        ti = sum(a in ("discrete", "input-register") for a, _ in self.terminales)
        tq = len(self.terminales) - ti
        self.resumen.fijar((f"{ni}/{ti}", "entradas asignadas"), (f"{nq}/{tq}", "salidas asignadas"))
        # Con canales fijados a mano, un área en 0 no ofrece dónde soltar sus variables: se dice cuál para subirla
        vacias = [ETIQUETA_CANAL[a] for a in AREAS if c.canales.get(a, {}).get("cantidad", 1) == 0
                  and any(encaja(v, a) and v["id"] not in asignadas for v in self.variables)]
        avisos = []
        for s in c.senales:
            texto = aviso_escala(variables.get(s.variable), s)
            if texto:
                avisos.append(f"«{variables[s.variable]['name']}»: {texto}")
        self.avisos_escala = "; ".join(avisos)
        self._pintar_redondeos()
        if self._eleccion is not None and self._eleccion[0] == "variable":  # (las listas se rehacen: la elegida sigue marcada)
            if self._eleccion[1] in self.indicadores_listas:
                self._pintar_eleccion()
            else:
                self.cancelar_eleccion()
        self.pista_canales = f"Sin canales en {', '.join(vacias)}: sube su cantidad en Configuración" if vacias else ""
        self._pintar_nota()

    def mostrar_redondeos(self, redondeos, avisos=None):
        """Actualiza las marcas de entrada y los avisos de lectura de la fila de estado."""
        avisos = avisos or {}
        if redondeos == self.redondeos and avisos == self.avisos_entrada:
            return
        self.redondeos = dict(redondeos)
        cambiaron_avisos = avisos != self.avisos_entrada
        self.avisos_entrada = dict(avisos)
        self._pintar_redondeos()
        if cambiaron_avisos:
            self._pintar_nota()
            estado = self.estado._estado
            self._pintar_color_estado(estado)
            if estado == "conectado":
                self.fila_estado.setVisible(bool(self.estado.text()))

    def _pintar_redondeos(self):
        for terminal in self.terminales.values():
            vid = terminal.variable["id"] if terminal.variable else None
            dato = self.redondeos.get(vid)
            aviso = self.avisos_entrada.get(vid) or (aviso_redondeo(*dato) if dato else "")
            terminal.fijar_redondeo(aviso)

    def mostrar_valores(self, valores):
        if self.config.modo == "directo":
            self._ultimos_valores = dict(valores)
            return self.directa.mostrar_valores(valores)
        self._ultimos_valores = valores
        def activo(valor):
            try:
                return bool(Fraction(valor)) if isinstance(valor, str) else bool(valor)
            except (ValueError, TypeError, ZeroDivisionError):
                return False
        for vid, item in self.indicadores_listas.items():
            item.setData(ROL_ACTIVO, activo(valores.get(vid)))
        for vid, (led, etiqueta) in self.indicadores.items():
            valor = valores.get(vid)
            if valor is None:
                etiqueta.setText("" if led.colores == (COLOR_TIPO["bool"],) else "—")
                led.fijar_nivel(NIVEL_ASIGNADO)
            else:
                etiqueta.setText("" if led.colores == (COLOR_TIPO["bool"],) else str(valor))
                led.fijar_nivel(NIVEL_ACTIVO if activo(valor) else NIVEL_ASIGNADO)

    def mostrar_muestra(self, muestra, senales, escritos=None, salidas=()):
        """Los valores leídos de la planta (entradas) y, en Pausa con la conexión viva, lo último escrito en las salidas
        asignadas (cero tras pausar), con la escala de cada señal."""
        if self.config.modo == "directo":
            return self.mostrar_valores({**muestra, **(escritos or {})})
        valores = {}
        for origen, lista in ((muestra, senales), (escritos or {}, salidas)):
            for s in lista:
                if s.variable not in origen:
                    continue
                raw = origen[s.variable]
                if s.formato != "BOOL":
                    raw = raw - 65536 if s.formato == "INT16" and raw >= 32768 else raw
                    raw = Fraction(raw) / Fraction(s.escala)
                valores[s.variable] = raw
        self.mostrar_valores(valores)

    def ocupado(self, on):
        self.conectado = on
        self.directa.ocupado(on)
        self.bloqueado = False
        self.lista_entradas.setDragEnabled(True)
        self.lista_salidas.setDragEnabled(True)
        for terminal in self.terminales.values():
            terminal.setAcceptDrops(True)
            if terminal.b_quitar:
                terminal.b_quitar.setEnabled(True)
                terminal.b_quitar.setToolTip("Quitar asignación")

        self.b_conectar.setVisible(not on)
        self.b_desconectar.setVisible(on)
        self._ajustar_cabecera(self.width())
        self.b_reintentar.setEnabled(self.doc is not None and not on)
        self.b_arreglar.setEnabled(self.doc is not None and not on and self.directa.edicion is not None)
        self.config_widget.setEnabled(not on)
        for b in (self.b_conectar,):
            b.setEnabled(not on)
        self.b_desconectar.setEnabled(on)
        self._sincronizar_marco()
