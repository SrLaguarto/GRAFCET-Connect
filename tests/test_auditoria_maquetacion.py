"""Auditoría de maquetación: recorre las pantallas de `tools/hoja_contactos.py` con las reglas de `docs/GUIA_MAQUETACION.md`
(`C6`, `M1`–`M4`, `T1`–`T3`, `C1`–`C5`, `TB1`–`TB3`, `B1`–`B2`) y las reglas N2 (`R-TXT`, `R-ICO`, `R-DLG`, `R-FLO`, `R-BAR`, `R-MEN`,
`R-TAB`, `R-LIM`). La suite ejecuta los dos extremos de escala (`640×640` al 150 % y `1920×1032` al 100 %)
en subprocesos. El recorrido por
los 12 perfiles reales vive en `tools/auditoria_completa.py`.

Toda excepción de diseño aprobado vive en `EXCEPCIONES` con su motivo; cada fallo conocido pendiente de fase C vive nominado con su ID en
`EXCEPCIONES_N2`.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

try:
    from tools import hoja_contactos as HC
    from PySide6.QtCore import QPoint, QRect, Qt
    from PySide6.QtGui import QFontMetrics, QRegion, QTextDocument
    from PySide6.QtWidgets import (
        QAbstractButton,
        QAbstractItemView,
        QAbstractScrollArea,
        QAbstractSpinBox,
        QApplication,
        QCheckBox,
        QComboBox,
        QDialog,
        QDialogButtonBox,
        QFormLayout,
        QFrame,
        QGroupBox,
        QHeaderView,
        QLabel,
        QLineEdit,
        QListWidget,
        QMenu,
        QMenuBar,
        QPushButton,
        QRadioButton,
        QScrollArea,
        QScrollBar,
        QSpinBox,
        QStyle,
        QStyleOptionButton,
        QStyleOptionComboBox,
        QStyleOptionFrame,
        QTableView,
        QTableWidget,
        QToolBar,
        QToolButton,
        QWidget,
    )
    from escritorio import estilo
    from escritorio.medidas_botones import ancho_boton
    from escritorio.variables import PAPELES as PAPELES_VARIABLES
    from escritorio.paneles import CajaSeccion, EtiquetaAyuda, EtiquetaElidida
    from test_alturas_controles import desbordes, solapes
    QT = True
except ImportError:  # sin PySide6
    QT = False

TAMANOS = ((1366, 768), (2000, 1250), (960, 1032))

# Excepciones de diseño aprobado (solo lo decidido expresamente): (regla, subcadena, motivo).
EXCEPCIONES: list[tuple[str, str, str]] = [
    ("C1", "_BotonEntrada", "la entrada de la simulación crece con las líneas de su nombre largo (clase `_BotonEntrada`)"),
    ("C1", "_BotonParte#", "los botones del conmutador de partes (Condición | Acción) van dentro de su estuche y son compactos a propósito (E8)"),
    ("C1", "QPushButton#[1]", "la ficha «1» del valor de una acción memorizada (`ESTILO_FICHA`) usa altura propia de ficha"),
    ("C1", "QPushButton#[0]", "ídem: la ficha «0» del valor de una acción memorizada"),
    ("C1", "QPushButton#botonAceptarFlotante", "los botones del pie de `VentanaFlotante` (`pieDialogoFlotante`) usan altura fija (28–30 px)"),
    ("C1", "QPushButton#botonCancelarFlotante", "ídem: botón «Cancelar» de `pieDialogoFlotante`"),
    ("C1", "_ComboVariable#selectorVariableAccion", "el selector de variable en `subcabeceraFlotante` usa altura fija de 28 px"),
    ("C1", "#etiquetaInline", "el campo inline «Etiqueta» de la cabecera de Transición usa altura compacta fija de 28 px"),
    ("M3", "QWidget#panelVariables", "`panelVariables` es edge-to-edge sin borde exterior (`cabeceraPanel` en 0,0)"),
    ("TB1", "tabla columna 0", "la columna «Nombre» de Variables absorbe el sobrante de la tabla"),
]

# Fallos conocidos de la fase A pendientes de vaciarse en las fases B y C: (regla, id_hallazgo, subcadena, motivo_y_tanda).
# Todos deben llevar ID de revisión (`E..`, `H-..`, `IA2-..`, `IA4-..`, `MP-..`).
EXCEPCIONES_N2: list[tuple[str, str, str, str]] = [
    ("C3", "MP-42", "QToolButton#botonPlay[Detener]:", "N2-C4: texto «Detener» descentrado unos píxeles en botón de ancho fijo"),
]

PATRON_ID = re.compile(r"^(E\d{2}|H-\d{2}|IA2-\d{2}|IA4-\d{2}|MP-\d{2})$")

# Elementos flotantes declarados (M1/M2): se pintan a propósito sobre otro y no se cuentan como solape.
FLOTANTES: list[tuple[str, str, str]] = [
    ("barraZoom", "QWidget", "el recuadro del zoom flota sobre el dibujo cuando no cabe en la cabecera (M1: zoom sobre el dibujo)"),
    ("moduloPLC", "LienzoPLC", "el marco del PLC es una capa transparente sobre las dos columnas"),
    ("moduloPLC", "QWidget", "el marco del PLC es una capa transparente sobre sus canales"),
    ("moduloPLC", "QStackedWidget", "el marco del PLC es una capa transparente sobre su cabecera"),
    ("BotonPlegar", "TituloSeccion", "el tirador de plegado de un panel flota en la esquina de su cabecera"),
    ("BotonPlegar", "QScrollArea", "el tirador de plegado flota en la esquina superior del panel"),
    ("BotonPlegar", "QWidget", "el tirador de plegado flota en la esquina de la cabecera del panel"),
    ("BotonPlegar", "PanelPropiedades", "el tirador de plegado flota en la esquina de la cabecera del panel"),
    ("cajaZoomPlanos", "QWidget", "la barra de zoom de Planos flota sobre el lienzo"),
    ("barraZoom", "QWidget", "la barra de zoom flota sobre el dibujo"),
]
NOMBRES_FLOTANTES = {
    "barraZoom", "tarjetaDiagnosticos", "moduloPLC", "listaDiagnosticos",
    "BotonPlegar", "ventanaFlotante", "enlacesFlotantes",
}
CAPAS = {"enlacesFlotantes"}


def permitida(regla: str, texto: str, incluir_n2: bool = True) -> bool:
    if any(r == regla and s in texto for r, s, _ in EXCEPCIONES):
        return True
    if incluir_n2:
        return any(r == regla and s in texto for r, _id, s, _ in EXCEPCIONES_N2)
    return False


def _desc(w: QWidget) -> str:
    t = w.text() if isinstance(w, (QAbstractButton, QLabel)) else ""
    return f"{type(w).__name__}#{w.objectName()}[{t[:30]}]"


def hijos_de(raiz: QWidget, clase=QWidget, *args):
    """Los descendientes de `raiz` que son de su misma ventana (`findChildren` cruza a los diálogos)."""
    return [w for w in raiz.findChildren(clase, *args) if w.window() is raiz.window()]


def visibles(raiz: QWidget):
    for w in hijos_de(raiz):
        if w.isVisible() and w.width() > 0 and w.height() > 0 and not w.isWindow():
            yield w


def _en_vista_de_lista(w: QWidget, raiz: QWidget) -> bool:
    p = w.parentWidget()
    while p is not None and p is not raiz:
        if isinstance(p, QAbstractItemView):
            return True
        p = p.parentWidget()
    return False


def _contenido_desplazable(w: QWidget, raiz: QWidget) -> bool:
    p = w.parentWidget()
    while p is not None and p is not raiz:
        if isinstance(p.parentWidget(), QAbstractScrollArea) and p is p.parentWidget().viewport():
            return True
        p = p.parentWidget()
    return False


# ----------------------------------------------------------------------------------------------------------------- reglas base
def regla_C6(raiz):
    """El indicador de cada casilla visible queda dentro del widget y de sus antecesores."""
    from PySide6.QtWidgets import QStyleOptionButton
    out = []
    for casilla in hijos_de(raiz, QCheckBox):
        if not casilla.isVisible() or casilla.visibleRegion().isEmpty():
            continue
        opcion = QStyleOptionButton()
        casilla.initStyleOption(opcion)
        indicador = casilla.style().subElementRect(QStyle.SubElement.SE_CheckBoxIndicator, opcion, casilla)
        if not QRegion(indicador).subtracted(casilla.visibleRegion()).isEmpty():
            out.append(f"{_desc(casilla)}: indicador {indicador.getRect()} recortado")
    return out


def regla_M1(raiz):
    return [f"{d}" for d in desbordes(raiz, 0)]


def regla_M2(raiz):
    """Hermanos visibles que se solapan."""
    out = [str(s) for s in solapes(raiz)]
    declarados = {x for a, b, _ in FLOTANTES for x in (a, b)} | NOMBRES_FLOTANTES
    for p in [raiz, *hijos_de(raiz)]:
        if not p.isVisible() or (isinstance(p.parentWidget(), QAbstractScrollArea) and p is p.parentWidget().viewport()):
            continue
        hijos = [h for h in p.children() if isinstance(h, QWidget) and h.isVisible() and not h.isHidden()
                 and not h.isWindow() and h.width() > 0 and h.height() > 0]
        if isinstance(p, QAbstractScrollArea):
            hijos = [h for h in hijos if h is not p.viewport() and not isinstance(h, QScrollBar) and not h.objectName().startswith("qt_")]
        for i, a in enumerate(hijos):
            for b in hijos[i + 1:]:
                r = a.geometry().intersected(b.geometry())
                if r.width() > 1 and r.height() > 1 and not ({a.objectName(), type(a).__name__} & declarados or {b.objectName(), type(b).__name__} & declarados):
                    out.append(f"{type(p).__name__}#{p.objectName()}: {_desc(a)}{a.geometry().getRect()} x {_desc(b)}{b.geometry().getRect()}")
        flot = [h for h in hijos if h.objectName() in NOMBRES_FLOTANTES or isinstance(p, QAbstractScrollArea)]
        for i, a in enumerate(flot):
            for b in flot[i + 1:]:
                r = a.geometry().intersected(b.geometry())
                if r.width() > 1 and r.height() > 1 and a.objectName() in NOMBRES_FLOTANTES - {"BotonPlegar"} - CAPAS and b.objectName() in NOMBRES_FLOTANTES - {"BotonPlegar"} - CAPAS:
                    out.append(f"flotantes entre sí en {type(p).__name__}: {_desc(a)}{a.geometry().getRect()} x {_desc(b)}{b.geometry().getRect()}")
    return out


def _cajas_con_borde(raiz):
    return [w for w in visibles(raiz) if w.objectName() in ("panelDibujo", "panelVariables", "panelPropiedades")]


def regla_M3(raiz):
    """Ningún hijo directo de una caja con borde toca su borde: queda al menos 1 px."""
    out = []
    for caja in _cajas_con_borde(raiz):
        interior = caja.rect().adjusted(1, 1, -1, -1)
        for h in caja.children():
            if isinstance(h, QWidget) and h.isVisible() and not h.isWindow() and h.width() > 0 and not interior.contains(h.geometry()):
                out.append(f"{_desc(caja)}{caja.rect().getRect()} ← {_desc(h)}{h.geometry().getRect()}")
    return out


def _secciones(raiz):
    return [w for w in visibles(raiz) if isinstance(w, CajaSeccion) and w.objectName() != "cajaTraza"]


def _margenes_caja(caja):
    hijos = [h for h in caja.children() if isinstance(h, QWidget) and h.isVisible() and not h.isWindow() and h.width() > 0]
    if not hijos:
        return None
    return min(h.x() for h in hijos), caja.width() - max(h.geometry().right() + 1 for h in hijos)


def regla_M4(raiz):
    """El contenido de una sección (caja con título) empieza a E2 del borde izquierdo y termina a E2 del derecho (±1)."""
    out = []
    for caja in _secciones(raiz):
        m = _margenes_caja(caja)
        if m is None:
            continue
        izq, der = m
        if abs(izq - (estilo.E2 + 1)) > 1 and abs(izq - estilo.E2) > 1 or abs(der - (estilo.E2 + 1)) > 1 and abs(der - estilo.E2) > 1:
            out.append(f"{_desc(caja)} «{caja.title()}»: margen izq {izq}, der {der} (E2={estilo.E2})")
    return out


def regla_T1(raiz):
    """El cuadrado y el texto del título de una sección están enteros dentro de la caja, con la misma sangría."""
    from PySide6.QtWidgets import QStyleOptionGroupBox
    out, sangrias = [], []
    for caja in _secciones(raiz):
        op = QStyleOptionGroupBox()
        caja.initStyleOption(op)
        r = caja.style().subControlRect(QStyle.ComplexControl.CC_GroupBox, op, QStyle.SubControl.SC_GroupBoxLabel, caja)
        cuadrado_izq = r.left() - 16 - 5
        if cuadrado_izq < 1 or r.right() > caja.width() - 1 or r.top() < 0:
            out.append(f"{_desc(caja)} «{caja.title()}»: título {r.getRect()} fuera de la caja {caja.rect().getRect()}")
        sangrias.append((r.left(), caja))
    if sangrias and max(s for s, _ in sangrias) - min(s for s, _ in sangrias) > 1:
        out.append("sangrías distintas: " + ", ".join(f"{c.title()}={s}" for s, c in sangrias))
    return out


def regla_T2(raiz):
    """Una sección con el contenido centrado (el marco del PLC) lleva su título centrado sobre él."""
    out = []
    for t in hijos_de(raiz, QLabel, "tituloPLC"):
        marco = raiz.findChild(QWidget, "moduloPLC")
        if t.isVisible() and marco is not None and marco.isVisible():
            ct = t.mapTo(raiz, QPoint(t.width() // 2, 0)).x()
            texto = t.fontMetrics().horizontalAdvance(t.text())
            if t.alignment() & Qt.AlignmentFlag.AlignHCenter:
                centro = ct
            else:
                centro = t.mapTo(raiz, QPoint(t.contentsMargins().left() + texto // 2, 0)).x()
            cm = marco.mapTo(raiz, QPoint(marco.width() // 2, 0)).x()
            if abs(centro - cm) > 2:
                out.append(f"título «{t.text()}» centrado en {centro}, marco en {cm}")
    return out


def regla_T3(raiz):
    """Entre el título de una sección y lo primero de ella quedan E2 (±2)."""
    from PySide6.QtWidgets import QStyleOptionGroupBox
    out = []
    for caja in _secciones(raiz):
        op = QStyleOptionGroupBox()
        caja.initStyleOption(op)
        r = caja.style().subControlRect(QStyle.ComplexControl.CC_GroupBox, op, QStyle.SubControl.SC_GroupBoxLabel, caja)
        hijos = [h for h in caja.children() if isinstance(h, QWidget) and h.isVisible() and not h.isWindow() and h.height() > 0]
        if hijos:
            hueco = min(h.y() for h in hijos) - r.bottom() - 1
            if abs(hueco - estilo.E2) > 2:
                out.append(f"{_desc(caja)} «{caja.title()}»: hueco {hueco} bajo el título (E2={estilo.E2})")
    return out


def _alturas_token():
    return {estilo.ALTO_CONTROL, estilo.ALTO_CONTROL_COMPACTO, estilo.ALTO_BARRA, estilo.ALTO_BARRA_COMPACTA, estilo.ALTO_ESTANDAR}


def regla_C1(raiz):
    """Botones, campos, desplegables y spinbox sueltos miden el alto de un token (±1)."""
    out = []
    for w in visibles(raiz):
        if not isinstance(w, (QPushButton, QLineEdit, QComboBox, QAbstractSpinBox)) or _en_vista_de_lista(w, raiz):
            continue
        if isinstance(w.parentWidget(), (QAbstractSpinBox, QComboBox)) or w.objectName().startswith("qt_"):
            continue
        if isinstance(w, QLineEdit) and w.parentWidget() is not None and w.parentWidget().objectName() == "cajaBuscarCatalogo" and 26 <= w.height() <= 32:
            continue
        cls = type(w).__name__
        if cls == "BotonBloque" and w.height() == 26:
            continue
        if cls == "BotonCompacto" and w.height() in (24, 26):
            continue
        if not any(abs(w.height() - a) <= 1 for a in _alturas_token()):
            out.append(f"{_desc(w)} mide {w.height()} (tokens {sorted(_alturas_token())})")
    return out


def _elidida(w):
    return isinstance(w, (EtiquetaElidida, EtiquetaAyuda))


def regla_C2(raiz):
    """El texto cabe entero; si se acorta con «…», lleva ayuda emergente."""
    out = []
    for w in visibles(raiz):
        if _en_vista_de_lista(w, raiz):
            continue
        if isinstance(w, QLabel) and w.text() and not w.wordWrap() and w.pixmap().isNull():
            if w.textFormat() == Qt.TextFormat.RichText or "<" in w.text():
                continue
            fm = w.fontMetrics()
            ancho = max(fm.horizontalAdvance(l) for l in w.text().split("\n"))
            if ancho > w.contentsRect().width() + 1:
                if _elidida(w) and w.toolTip():
                    continue
                out.append(f"{_desc(w)}: texto {ancho} px > {w.contentsRect().width()} px")
        elif isinstance(w, (QPushButton, QCheckBox)) and w.text():
            ancho = w.sizeHint().width()
            if ancho > w.width() + 1 and not w.toolTip():
                out.append(f"{_desc(w)}: pide {ancho} px, mide {w.width()}")
            elif ancho > w.width() + 1:
                out.append(f"{_desc(w)}: pide {ancho} px, mide {w.width()} (con ayuda)")
        elif isinstance(w, QToolButton) and w.text() and w.toolButtonStyle() != Qt.ToolButtonStyle.ToolButtonIconOnly:
            ancho = w.sizeHint().width()
            if ancho > w.width() + 1:
                out.append(f"{_desc(w)}: pide {ancho} px, mide {w.width()}")
        elif isinstance(w, QComboBox) and w.currentText() and not isinstance(w.parentWidget(), QAbstractItemView):
            fm = w.fontMetrics()
            if fm.horizontalAdvance(w.currentText()) + 24 + 8 > w.width() + 1 and w.currentIndex() >= 0 and not w.toolTip():
                out.append(f"{_desc(w)}: «{w.currentText()}» no cabe en {w.width()} px")
    for t in hijos_de(raiz, QTableWidget):
        if not t.isVisible():
            continue
        cab = t.horizontalHeader()
        for c in range(t.columnCount()):
            if t.isColumnHidden(c):
                continue
            it = t.horizontalHeaderItem(c)
            if getattr(cab, "abreviaturas", None):
                continue
            pide = max((cab.fontMetrics().horizontalAdvance(l) for l in it.text().split(chr(10))), default=0) + 4 if it is not None else 0
            if it is not None and it.text() and cab.sectionSize(c) < pide:
                out.append(f"cabecera «{it.text()}» de {t.objectName() or 'tabla'}: el texto pide {pide}, la columna mide {cab.sectionSize(c)}")
        fm = t.fontMetrics()
        for f in range(t.rowCount()):
            for c in range(t.columnCount()):
                it = t.item(f, c)
                if it is not None and it.text() and not t.isColumnHidden(c) and fm.horizontalAdvance(it.text()) + 12 > t.columnWidth(c) and not (it.toolTip() or it.data(Qt.ItemDataRole.UserRole)):
                    out.append(f"celda ({f},{c}) «{it.text()[:30]}» de {t.objectName() or 'tabla'}: se acorta sin ayuda emergente")
    return out


def regla_C3(raiz):
    """El contenido de un botón de ancho fijo va centrado (±4 px sobre la imagen)."""
    out = []
    for w in visibles(raiz):
        if isinstance(w, (QPushButton, QToolButton)) and w.text() and w.minimumWidth() == w.maximumWidth() and not _en_vista_de_lista(w, raiz):
            img = w.grab().toImage()
            if img.width() <= 12 or img.height() <= 12:
                continue
            fondo = img.pixelColor(6, img.height() // 2)
            xs = [x for x in range(6, img.width() - 6) for y in range(6, img.height() - 6, 2) if _distinto(img.pixelColor(x, y), fondo)]
            if xs:
                izq, der = min(xs), img.width() - 1 - max(xs)
                if abs(izq - der) > 4:
                    out.append(f"{_desc(w)}: hueco izq {izq}, der {der} en {w.width()} px")
    return out


def _distinto(a, b, umbral=60):
    return abs(a.red() - b.red()) + abs(a.green() - b.green()) + abs(a.blue() - b.blue()) > umbral


def regla_C4(raiz):
    """Un botón que ocupa casi el ancho de su caja deja el mismo margen a izquierda y derecha (±1)."""
    out = []
    for w in visibles(raiz):
        p = w.parentWidget()
        if isinstance(w, QPushButton) and p is not None and not isinstance(p, QAbstractItemView) and w.width() >= 0.8 * p.width() and not _en_vista_de_lista(w, raiz):
            izq, der = w.x(), p.width() - (w.x() + w.width())
            if abs(izq - der) > 1:
                out.append(f"{_desc(w)}: margen izq {izq}, der {der} en {p.width()} px")
    return out


def regla_C5(raiz):
    """Todos los números acotados, sin hueco dentro del campo."""
    from escritorio.campos_medidos import ancho_numero, TOLERANCIA
    out = []
    for w in visibles(raiz):
        ancho = ancho_numero(w)
        if ancho is not None and w.width() > ancho + TOLERANCIA:
            out.append(f"{_desc(w)}: mide {w.width()}, máximo {ancho + TOLERANCIA}")
    return out


def regla_TB1(raiz):
    """Una columna no tiene hueco; un control de celda la ocupa entera (≥ ancho − 4)."""
    out = []
    for t in hijos_de(raiz, QTableWidget):
        if not t.isVisible() or t.columnCount() == 0:
            continue
        cab = t.horizontalHeader()
        for f in range(t.rowCount()):
            for c in range(t.columnCount()):
                cw = t.cellWidget(f, c)
                if cw is not None and cw.isVisible() and cw.width() < t.columnWidth(c) - 4:
                    out.append(f"{t.objectName() or 'tabla'} ({f},{c}) {_desc(cw)}: {cw.width()} px en columna de {t.columnWidth(c)}")
        if t.rowCount() == 0:
            continue
        ultima = max(c for c in range(t.columnCount()) if not t.isColumnHidden(c))
        fm = t.fontMetrics()
        for c in range(t.columnCount()):
            # (las elásticas absorben el sobrante; las ajustables las mide el usuario a mano)
            if t.isColumnHidden(c) or c == ultima or cab.sectionResizeMode(c) in (QHeaderView.ResizeMode.Stretch, QHeaderView.ResizeMode.Interactive):
                continue
            pide = [cab.sectionSizeFromContents(c).width()]
            for f in range(t.rowCount()):
                it, cw = t.item(f, c), t.cellWidget(f, c)
                if it is not None and it.text():
                    pide.append(fm.horizontalAdvance(it.text()) + 16)
                if cw is not None:
                    pide.append(cw.sizeHint().width())
            if c == 1 and t.item(0, 0) is not None and hasattr(t.itemDelegate(), "panel"):
                pide.extend(fm.horizontalAdvance(texto) + 16 for _, texto in PAPELES_VARIABLES)
            if t.columnWidth(c) > max(pide) + 16:
                out.append(f"{t.objectName() or 'tabla'} columna {c}: mide {t.columnWidth(c)}, pide {max(pide)}")
    return out


def regla_TB2(raiz):
    """Una casilla de verificación va centrada en su columna (±2)."""
    out = []
    for t in hijos_de(raiz, QTableWidget):
        if not t.isVisible():
            continue
        for f in range(t.rowCount()):
            for c in range(t.columnCount()):
                cw = t.cellWidget(f, c)
                for cb in ([cw] if isinstance(cw, QCheckBox) else cw.findChildren(QCheckBox) if cw is not None else []):
                    if cb.isVisible() and not cb.text():
                        centro = cb.mapTo(t.viewport(), QPoint(cb.width() // 2, 0)).x()
                        col = t.columnViewportPosition(c) + t.columnWidth(c) // 2
                        if abs(centro - col) > 2:
                            out.append(f"{t.objectName() or 'tabla'} ({f},{c}): casilla en {centro}, columna centrada en {col}")
    return out


def regla_TB3(raiz, ancho):
    """Sin barra horizontal en las tablas a 2000×1250 o más."""
    out = []
    for t in hijos_de(raiz, QTableWidget):
        if t.isVisible() and t.horizontalScrollBar().isVisible() and ancho >= 1920:
            out.append(f"{t.objectName() or 'tabla'}: barra horizontal a {ancho} px")
    return out


def regla_B1(raiz):
    """Comprueba las separaciones internas y la que divide las barras de edición y simulación."""
    from escritorio.separadores_barra import SeparadorBarra

    out = []
    for tb in hijos_de(raiz, QToolBar, "barraEdicion"):
        if not tb.isVisible():
            continue
        acciones = tb.actions()
        seps = [i for i, a in enumerate(acciones) if a.isSeparator()]
        externos = [w for w in tb.parentWidget().findChildren(SeparadorBarra) if w.isVisible()]
        if len(seps) != 1 or len(externos) != 1:
            out.append(f"barraEdicion: {len(seps)} separadores internos y {len(externos)} externos (se esperan 1 y 1)")
        for a, b in zip(acciones, acciones[1:]):
            if a.isSeparator() and b.isSeparator():
                out.append("barraEdicion: dos separadores seguidos")
    return out


def regla_B2(raiz):
    """Al estrechar la ventana, ningún botón de las barras queda cortado."""
    out = []
    w = raiz
    if hasattr(w, "tb_edit") and hasattr(w, "tb_sim"):
        for barra in (w.tb_edit, w.tb_sim):
            for a in barra.actions():
                if a.isSeparator() or not a.isVisible():
                    continue
                wd = barra.widgetForAction(a)
                if wd is not None and wd.isVisible() and not barra.rect().contains(wd.geometry()):
                    out.append(f"{barra.objectName()}: {_desc(wd)}{wd.geometry().getRect()} fuera de {barra.rect().getRect()}")
        if w.tb_sim.width() + w.tb_edit.width() > w.herramientas_grafcet.width() + 1:
            out.append(f"las dos barras ({w.tb_sim.width()} + {w.tb_edit.width()}) no caben en la fila ({w.herramientas_grafcet.width()})")
    return out


# ----------------------------------------------------------------------------------------------------------------- reglas N2
def regla_R_TXT(raiz):
    """R-TXT: texto visible, con espacio para las líneas de un rótulo y para el relleno de un botón."""
    out = []
    etiquetas_vis = [lb for lb in hijos_de(raiz, QLabel) if lb.isVisible() and lb.text()]
    panel_es = getattr(raiz, "panel_es", None)
    es_desconectado = (
        panel_es is not None
        and getattr(panel_es, "estado", None) is not None
        and panel_es.estado.text() == "Desconectado"
    )
    for w in visibles(raiz):
        if _en_vista_de_lista(w, raiz):
            continue
        if type(w).__name__ == "TerminalDirecto":
            val = getattr(w, "valor", None)
            canal = getattr(w, "canal", None)
            if val is not None and val.isVisible() and val.text().strip() in ("—", "-"):
                pega = canal is not None and canal.isVisible() and canal.geometry().right() >= val.x() - 4
                if es_desconectado or pega:
                    nombre_c = canal.text() if canal is not None else "?"
                    out.append(f"TerminalDirecto[{nombre_c}]: guion «{val.text().strip()}» suelto sin conexión activa")
        if isinstance(w, QLabel) and w.text() and w.pixmap().isNull():
            if w.wordWrap():
                if w.width() >= 12:
                    necesario = w.heightForWidth(w.width())
                    if w.textFormat() == Qt.TextFormat.RichText or "<" in w.text():
                        doc = QTextDocument()
                        doc.setDefaultFont(w.font())
                        doc.setDocumentMargin(0)
                        doc.setHtml(w.text())
                        doc.setTextWidth(max(1, w.contentsRect().width()))
                        necesario = max(necesario, int(doc.size().height()))
                    if necesario > 0 and w.height() + 1 < necesario:
                        out.append(f"{_desc(w)}: wrap alto {w.height()} px < heightForWidth {necesario} px (ancho {w.width()})")
            else:
                p = w.parentWidget()
                cab_es = None
                while p is not None and p is not raiz:
                    if p.objectName() == "cabeceraES":
                        cab_es = p
                        break
                    p = p.parentWidget()
                if cab_es is not None:
                    x_en_cab = w.mapTo(cab_es, QPoint(w.contentsMargins().left(), 0)).x()
                    if x_en_cab < 4:
                        out.append(f"{_desc(w)}: texto pegado al borde izquierdo (x={x_en_cab} px < 4 px)")
                if _elidida(w):
                    if type(w).__name__ == "EtiquetaResumen" and len(w.text()) >= 90:
                        ancho = w.fontMetrics().horizontalAdvance(w.text())
                        disp = w.contentsRect().width()
                        limpio = w.text().rstrip(" ›⌄").strip()
                        if disp > 0 and ancho > disp * 1.4 and len(limpio) >= 60 and any(
                            otro is not w and limpio[:60] in otro.text() for otro in etiquetas_vis
                        ):
                            out.append(f"{_desc(w)}: texto duplicado y truncado ({ancho} px en {disp} px)")
                    continue
                if w.objectName() == "estadoModo":
                    continue
                if w.textFormat() == Qt.TextFormat.RichText or "<" in w.text():
                    continue
                if "…" in w.text():
                    continue
                fm = w.fontMetrics()
                ancho = max(fm.horizontalAdvance(l) for l in w.text().split("\n"))
                disp = w.contentsRect().width()
                if ancho > disp + 1:
                    out.append(f"{_desc(w)}: texto «{w.text()[:35]}» {ancho} px > {disp} px sin elidir")
        elif isinstance(w, QLineEdit) and w.text() and not isinstance(w.parentWidget(), QAbstractSpinBox) and not w.objectName().startswith("qt_"):
            opt = QStyleOptionFrame()
            w.initStyleOption(opt)
            sr = w.style().subElementRect(QStyle.SubElement.SE_LineEditContents, opt, w)
            disp = sr.width() if sr.width() > 0 else max(0, w.contentsRect().width() - 12)
            ancho = w.fontMetrics().horizontalAdvance(w.text())
            if disp > 0 and ancho > disp + 2 and not w.hasFocus() and w.cursorPosition() > 0:
                out.append(f"{_desc(w)}: texto largo ({ancho} px > {disp} px) abierto por el final (cursor={w.cursorPosition()})")
        elif isinstance(w, QPushButton) and w.text():
            pide = ancho_boton(w)
            if pide > w.width():
                out.append(f"{_desc(w)}: texto y relleno piden {pide} px, mide {w.width()} px")
        elif isinstance(w, (QCheckBox, QRadioButton)) and w.text():
            txt = w.text().replace("&", "")
            if "…" not in txt and not _elidida(w):
                pide = w.sizeHint().width()
                if pide > w.width() + 2:
                    out.append(f"{_desc(w)}: «{txt[:35]}» pide {pide} px, mide {w.width()} px sin «…»")
        elif isinstance(w, QToolButton) and w.text() and w.toolButtonStyle() != Qt.ToolButtonStyle.ToolButtonIconOnly:
            txt = w.text().replace("&", "")
            if "…" not in txt and w.sizeHint().width() > w.width() + 2:
                out.append(f"{_desc(w)}: «{txt[:35]}» pide {w.sizeHint().width()} px, mide {w.width()} px sin «…»")
        elif isinstance(w, QComboBox) and w.currentIndex() >= 0 and w.currentText():
            txt = w.currentText()
            if "…" not in txt and w.width() > 24:
                ancho = w.fontMetrics().horizontalAdvance(txt)
                opt = QStyleOptionComboBox()
                w.initStyleOption(opt)
                ef = w.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, opt, QStyle.SubControl.SC_ComboBoxEditField, w)
                hueco = ef.width() - 2 if ef.width() > 0 else w.width() - 24
                if ancho > hueco + 1:
                    out.append(f"{_desc(w)}: «{txt[:35]}» ({ancho} px) > campo {hueco} px sin «…»")
    return out


def regla_R_ICO(raiz):
    """R-ICO: ningún botón o menú con icono por debajo de 14 px lógicos (ni < 18 px en iconos de barra de Planos ni doble flecha)."""
    out = []
    for w in visibles(raiz):
        if not isinstance(w, QAbstractButton) or w.objectName().startswith("qt_"):
            continue
        if type(w).__name__ == "BotonCompacto" and w.icon().isNull() and w.text() in ("↶", "↷"):
            out.append(f"{_desc(w)}: botón de deshacer/rehacer usa carácter textual sin icono vectorizado (E02)")
            continue
        if w.icon().isNull() and w.text().strip() in ("▾", "▼", "⌄") and w.parentWidget() is not None:
            for h in w.parentWidget().children():
                if isinstance(h, QComboBox) and h.isVisible() and abs(h.geometry().center().y() - w.geometry().center().y()) <= max(h.height(), w.height()):
                    out.append(f"{_desc(w)}: botón con flecha «{w.text().strip()}» contiguo a {_desc(h)} (doble flecha descendente)")
                    break
        if w.icon().isNull():
            continue
        if isinstance(w, QToolButton) and w.toolButtonStyle() == Qt.ToolButtonStyle.ToolButtonTextOnly:
            continue
        if w.objectName() in ("luzES",):
            continue
        sz = w.iconSize()
        if w.objectName() == "botonEstadoEntrada" or ("+ Entrada" in w.text() or "+ Salida" in w.text() or "+ Memoria" in w.text()):
            continue
        if type(w).__name__ == "BotonBloque" and w.text():
            continue
        if sz.width() < 14 or sz.height() < 14 or min(w.width(), w.height()) < 14:
            out.append(f"{_desc(w)}: iconSize {sz.width()}×{sz.height()} / botón {w.width()}×{w.height()} < 14 px")
        elif isinstance(w.parentWidget(), QToolBar) and w.parentWidget().objectName() == "barraPlanos" and w.toolButtonStyle() == Qt.ToolButtonStyle.ToolButtonIconOnly and (sz.width() < 18 or sz.height() < 18):
            out.append(f"{_desc(w)} en barraPlanos: iconSize {sz.width()}×{sz.height()} < 18 px")
    if isinstance(raiz, QMenu) and raiz.isVisible():
        pm = raiz.style().pixelMetric(QStyle.PixelMetric.PM_SmallIconSize, None, raiz)
        con_icono = [a for a in raiz.actions() if a.isVisible() and not a.isSeparator() and not a.icon().isNull()]
        if con_icono and pm < 14:
            out.append(f"{_desc(raiz)}: PM_SmallIconSize {pm} px < 14 px")
    return out


def regla_R_DLG(raiz, area_disp: tuple[int, int] | None = None):
    """R-DLG: ningún diálogo pide más que el área disponible (- 32 px) y sus botones de cierre son visibles sin desplazar."""
    if not isinstance(raiz, QDialog) or not raiz.isVisible():
        return []
    out = []
    if area_disp is None:
        padre = raiz.parentWidget()
        tamano = padre.window().size() if padre is not None else raiz.screen().availableGeometry().size()
        area_disp = tamano.width(), tamano.height()
    tope_w, tope_h = area_disp[0] - 32, area_disp[1] - 32
    min_h = raiz.minimumSizeHint()
    if raiz.width() > tope_w or raiz.height() > tope_h:
        out.append(f"{_desc(raiz)}: tamaño {raiz.width()}×{raiz.height()} excede área {tope_w}×{tope_h}")
    if min_h.width() > tope_w or min_h.height() > tope_h:
        out.append(f"{_desc(raiz)}: minimumSizeHint {min_h.width()}×{min_h.height()} excede área {tope_w}×{tope_h}")

    claves_cierre = {"aceptar", "cancelar", "cerrar", "guardar", "ahora no", "descargar", "aplicar", "crear hoja", "ok", "close", "cancel"}
    botones_cierre = []
    for b in hijos_de(raiz, QAbstractButton):
        if isinstance(b.parentWidget(), QDialogButtonBox) or b.objectName() in ("botonCerrarDialogo", "botonAceptarPie", "botonCancelarPie"):
            botones_cierre.append(b)
            continue
        limpio = b.text().replace("&", "").strip().lower()
        if limpio in claves_cierre or limpio.startswith("traer "):
            botones_cierre.append(b)
    if not botones_cierre:
        out.append(f"{_desc(raiz)}: sin botones de cierre o pie detectables")
    else:
        visibles_fuera_scroll = 0
        for b in botones_cierre:
            if _contenido_desplazable(b, raiz):
                out.append(f"{_desc(raiz)}: botón de cierre {_desc(b)} dentro de QScrollArea (requiere desplazar)")
            elif b.isVisible() and b.width() > 0 and b.height() > 0:
                geo = QRect(b.mapTo(raiz, QPoint(0, 0)), b.size())
                if not raiz.rect().adjusted(-1, -1, 1, 1).contains(geo) or b.visibleRegion().isEmpty():
                    out.append(f"{_desc(raiz)}: botón {_desc(b)} {geo.getRect()} recortado fuera de {raiz.rect().getRect()}")
                else:
                    visibles_fuera_scroll += 1
        if visibles_fuera_scroll == 0:
            out.append(f"{_desc(raiz)}: ningún botón de cierre visible sin desplazar")

    # Solo hay scroll evitable si el alto adicional también cabe en la pantalla.
    tope_scroll = min(tope_h, raiz.screen().availableGeometry().height() - 32)
    for sa in hijos_de(raiz, QScrollArea):
        if not sa.isVisible() or isinstance(sa, QAbstractItemView) or sa.widget() is None:
            continue
        vsb = sa.verticalScrollBar()
        if vsb.isVisible() and vsb.maximum() > 0 and raiz.height() < tope_scroll - 8:
            out.append(
                f"{_desc(raiz)}: barra vertical activa (falta {vsb.maximum()} px) "
                f"con altura {raiz.height()} < tope {tope_scroll}"
            )

    cols_form: list[tuple[int, int]] = []
    for form in raiz.findChildren(QFormLayout):
        for r in range(form.rowCount()):
            lbl_it = form.itemAt(r, QFormLayout.ItemRole.LabelRole)
            fld_it = form.itemAt(r, QFormLayout.ItemRole.FieldRole)
            lw = lbl_it.widget() if lbl_it is not None else None
            fw = fld_it.widget() if fld_it is not None else (fld_it.layout().itemAt(0).widget() if fld_it is not None and fld_it.layout() and fld_it.layout().count() else None)
            if isinstance(lw, QWidget) and lw.isVisible() and isinstance(fw, QWidget) and fw.isVisible():
                cols_form.append((lw.mapTo(raiz, QPoint(0, 0)).x(), fw.mapTo(raiz, QPoint(0, 0)).x()))
                break
    if len(cols_form) >= 2:
        lx0 = cols_form[0][0]
        mismos = [fx for lx, fx in cols_form if abs(lx - lx0) <= 8]
        if len(mismos) >= 2 and max(mismos) - min(mismos) > 24:
            out.append(f"{_desc(raiz)}: columnas de valores de QFormLayout desalineadas ({mismos})")

    cab = next((w for w in visibles(raiz) if type(w).__name__ == "CabeceraDialogo"), None)
    if cab is not None:
        cab_x = cab.mapTo(raiz, QPoint(0, 0)).x()
        for res in visibles(raiz):
            if type(res).__name__ == "ResumenEscena":
                rx = res.mapTo(raiz, QPoint(0, 0)).x()
                if rx < cab_x + 8:
                    out.append(f"{_desc(raiz)}: ResumenEscena sin sangría lateral (x={rx} px en cabecera x={cab_x})")
    return out


def regla_R_FLO(raiz):
    """R-FLO: los flotantes quedan dentro de su vista y la simulación mantiene el encuadre."""
    out = []
    flotantes = ("barraZoom", "navegacion", "resumenDiagnosticos", "listaDiagnosticos", "indicadorDiagnosticos",
                 "ventanaFlotante", "propiedadesGraficoPlanos", "editorTextosPlanos")
    for nom in flotantes:
        for w in hijos_de(raiz, QWidget, nom):
            if not w.isVisible() or w.isWindow():
                continue
            p = w.parentWidget()
            if p is not None and not p.rect().adjusted(-1, -1, 1, 1).contains(w.geometry()):
                out.append(f"flotante {_desc(w)}{w.geometry().getRect()} fuera de {_desc(p)}{p.rect().getRect()}")

    if raiz.isWindow() and raiz.isVisible() and not isinstance(raiz, QDialog) and raiz.objectName() != "ventanaFlotante":
        vista = raiz.findChild(QAbstractItemView)
        if vista is not None and vista.isVisible():
            if not raiz.rect().adjusted(1, 1, -1, -1).contains(vista.geometry()):
                out.append(f"desplegable {_desc(raiz)}{raiz.rect().getRect()}: vista {vista.geometry().getRect()} pisa el borde de 1 px")
            combo = raiz.parentWidget()
            while combo is not None and not isinstance(combo, QComboBox):
                combo = combo.parentWidget()
            if isinstance(combo, QComboBox) and combo.window() is not None and combo.window().objectName() == "ventanaFlotante":
                fl = combo.window()
                pop_r = QRect(raiz.mapToGlobal(QPoint(0, 0)), raiz.size()).right()
                fl_r = QRect(fl.mapToGlobal(QPoint(0, 0)), fl.size()).right()
                if pop_r > fl_r - 4:
                    out.append(f"desplegable de {_desc(combo)} llega a x={pop_r} sobre borde derecho de ventanaFlotante ({fl_r})")

    # GRAFCET en simulación: sin barras sobrantes ni dibujo fuera del encuadre cuando cabe completo
    diag = getattr(raiz, "diagrama", None)
    if getattr(raiz, "modo", None) == "simular" and diag is not None and diag.isVisible() and diag.scene() is not None:
        br = diag.scene().itemsBoundingRect()
        if not br.isEmpty():
            poly = diag.mapFromScene(br)
            en_vp = poly.boundingRect()
            vp = diag.viewport().rect()
            if en_vp.width() <= vp.width() and en_vp.height() <= vp.height():
                if diag.horizontalScrollBar().isVisible() or diag.verticalScrollBar().isVisible():
                    out.append(f"simulacion: barras de desplazamiento visibles aunque escena ({en_vp.width()}×{en_vp.height()}) cabe en {vp.width()}×{vp.height()}")
                if not vp.adjusted(-2, -2, 2, 2).contains(en_vp):
                    out.append(f"simulacion: dibujo {en_vp.getRect()} parcialmente fuera de viewport {vp.getRect()}")
    return out


def regla_R_BAR(raiz):
    """R-BAR: sin solapes ni recortes en barras/bandas y sin inversión de prioridades al estrechar."""
    out = []
    bandas: list[QWidget] = []
    for tb in hijos_de(raiz, QToolBar):
        if tb.isVisible():
            bandas.append(tb)
    for nom in ("bandaBloques", "barraZoom", "herramientasGrafcet", "cabeceraFavoritos"):
        for w in hijos_de(raiz, QWidget, nom):
            if w.isVisible():
                bandas.append(w)
    # Incluir cajas internas de inserción de BandaBloques (`Temporizador` vs `= ≠ < ≥`)
    for w in hijos_de(raiz, QWidget, "bandaBloques"):
        if w.isVisible():
            for h in w.findChildren(QWidget):
                if h.isVisible() and h.window() is raiz.window() and h.width() > 0 and h.height() > 0:
                    hijos_ctrl = [c for c in h.children() if isinstance(c, (QAbstractButton, QComboBox, QLineEdit, QLabel)) and c.isVisible()]
                    if len(hijos_ctrl) >= 2 and h not in bandas:
                        bandas.append(h)

    vistos = set()
    for b in bandas:
        if id(b) in vistos:
            continue
        vistos.add(id(b))
        if isinstance(b, QToolBar):
            ext = b.findChild(QAbstractButton, "qt_toolbar_ext_button")
            if ext is not None and ext.isVisible():
                out.append(f"QToolBar#{b.objectName()} muestra desborde «»")
        hijos = [h for h in b.children()
                 if isinstance(h, (QAbstractButton, QComboBox, QLineEdit, QLabel))
                 and h.isVisible() and h.width() > 0 and h.height() > 0 and h.objectName() != "qt_toolbar_ext_button"]
        for i, c1 in enumerate(hijos):
            if not b.rect().adjusted(-1, -1, 1, 1).contains(c1.geometry()):
                out.append(f"banda {_desc(b)}{b.rect().getRect()} recorta {_desc(c1)}{c1.geometry().getRect()}")
            for c2 in hijos[i + 1:]:
                cruce = c1.geometry().intersected(c2.geometry())
                if cruce.width() > 1 and cruce.height() > 1:
                    out.append(f"banda {_desc(b)}: solape {_desc(c1)}{c1.geometry().getRect()} x {_desc(c2)}{c2.geometry().getRect()}")

    # Prioridad en zoom de GRAFCET: porcentaje visible siempre que botones secundarios sean visibles
    diag = getattr(raiz, "diagrama", None)
    if diag is not None and diag.isVisible():
        l_zoom = getattr(diag, "l_zoom", None)
        b_sel = getattr(diag, "b_seleccion", None)
        if l_zoom is not None and b_sel is not None and b_sel.isVisible() and (not l_zoom.isVisible() or l_zoom.width() < 8):
            out.append("barraZoom: porcentaje de zoom oculto mientras «Centrar selección» sigue visible")
    # Prioridad en Planos: Exportar visible si acciones secundarias de edición son visibles
    planos = getattr(raiz, "panel_planos", None)
    if planos is not None and planos.isVisible() and getattr(planos, "barra", None) is not None:
        b_exp = planos.barra.widgetForAction(planos.a_exportar) if hasattr(planos, "a_exportar") else None
        b_desh = planos.barra.widgetForAction(planos.a_deshacer) if hasattr(planos, "a_deshacer") else None
        if b_exp is not None and b_desh is not None and b_desh.isVisible() and not b_exp.isVisible():
            out.append("barraPlanos: «Exportar…» oculto mientras edición rápida sigue visible")
    # BarraAdaptable genérica (cuando N2-B2/C esté integrada)
    for b in visibles(raiz):
        items = getattr(b, "_elementos", None) or getattr(b, "elementos", None)
        if isinstance(items, list) and items and hasattr(items[0], "prioridad") and hasattr(items[0], "widget"):
            vis_prios = [it.prioridad for it in items if it.widget.isVisible()]
            ocu_prios = [it.prioridad for it in items if not it.widget.isVisible() and getattr(it, "opcional", True)]
            if vis_prios and ocu_prios and max(ocu_prios) > min(vis_prios):
                out.append(f"BarraAdaptable#{b.objectName()}: oculto prioridad {max(ocu_prios)} > visible {min(vis_prios)}")
    # Franja ámbar de fórmulas («Crear las que faltan», H-06): margen vertical mínimo sin recortar el botón
    for cf in hijos_de(raiz, QWidget, "cajaAvisoFormula"):
        if not cf.isVisible():
            continue
        b_crear = cf.findChild(QPushButton)
        if b_crear is not None and b_crear.isVisible() and cf.height() < b_crear.height() + 12:
            out.append(f"cajaAvisoFormula: altura {cf.height()} px ajustada sobre botón de {b_crear.height()} px (margen < 6 px)")
    return out


def regla_R_MEN(raiz):
    """R-MEN: la barra de menús no manda «Simulación», «Ajustes» ni «Ayuda» a «»»."""
    out = []
    for bar in hijos_de(raiz, QMenuBar):
        if not bar.isVisible():
            continue
        ext = bar.findChild(QAbstractButton, "qt_menubar_ext_button")
        if ext is not None and ext.isVisible():
            out.append("menuBar muestra botón de desborde «»»")
        for acc in bar.actions():
            if acc.isSeparator() or not acc.isVisible():
                continue
            r = bar.actionGeometry(acc)
            limpio = acc.text().replace("&", "").strip()
            if not bar.rect().adjusted(-1, -1, 1, 1).contains(r) or r.width() <= 0 or (ext is not None and ext.isVisible() and r.right() >= ext.x()):
                out.append(f"menuBar: menú «{limpio}» fuera/desbordado ({r.getRect()} en {bar.rect().getRect()})")
    return out


def regla_R_TAB(raiz, paginas_es: QWidget | None = None):
    """R-TAB: cabeceras sin cortar y filas visibles enteras (sin aplastar ni cortar filas en contenedores fijos)."""
    out = []
    tablas = [t for t in hijos_de(raiz, QTableView) if t.isVisible()]
    for t in tablas:
        cab = t.horizontalHeader()
        modelo = t.model()
        if cab is not None and cab.isVisible() and modelo is not None:
            fm = cab.fontMetrics()
            cols = modelo.columnCount()
            vp_w = t.viewport().width()
            alt_max = 0
            for c in range(cols):
                if t.isColumnHidden(c):
                    continue
                txt = str(modelo.headerData(c, Qt.Orientation.Horizontal) or "")
                ancho_c = cab.sectionSize(c)
                pos_x = cab.sectionViewportPosition(c)
                if vp_w > 0 and pos_x + ancho_c > vp_w + 2:
                    nombre_c = txt.replace(chr(10), " ") or f"#{c}"
                    out.append(f"columna «{nombre_c}» de {t.objectName() or 'tabla'} cortada por el borde derecho ({pos_x}..{pos_x + ancho_c} > viewport {vp_w} px)")
                if not txt:
                    continue
                lineas = txt.split("\n")
                alt_max = max(alt_max, len(lineas) * fm.height() + 4)
                pide_w = max(fm.horizontalAdvance(l) for l in lineas) + 8
                if ancho_c < pide_w:
                    out.append(f"cabecera «{txt.replace(chr(10), ' ')}» de {t.objectName() or 'tabla'}: pide {pide_w} px, columna {ancho_c} px")
            if alt_max and cab.height() + 1 < alt_max:
                out.append(f"cabecera vertical de {t.objectName() or 'tabla'}: alto {cab.height()} px < {alt_max} px")
        if isinstance(t, QTableWidget):
            fm = t.fontMetrics()
            vp_h = t.viewport().height()
            sin_scroll = not t.verticalScrollBar().isVisible() or t.verticalScrollBar().maximum() == 0
            for f in range(t.rowCount()):
                if t.isRowHidden(f):
                    continue
                ry, rh = t.rowViewportPosition(f), t.rowHeight(f)
                if rh < fm.height() + 2:
                    out.append(f"{t.objectName() or 'tabla'} fila {f}: alto {rh} px < texto {fm.height() + 2} px")
                for c in range(t.columnCount()):
                    cw = t.cellWidget(f, c)
                    if cw is not None and cw.isVisible() and rh + 1 < cw.sizeHint().height():
                        out.append(f"{t.objectName() or 'tabla'} ({f},{c}) {_desc(cw)}: fila {rh} px < widget {cw.sizeHint().height()} px")
                if (sin_scroll or vp_h < 220) and 0 <= ry < vp_h - 3 and ry + rh > vp_h + 3:
                    out.append(f"{t.objectName() or 'tabla'} fila {f}: fila visible cortada ({ry}..{ry + rh} en viewport {vp_h} px)")
    for lw in hijos_de(raiz, QListWidget):
        if not lw.isVisible() or lw.count() == 0:
            continue
        vp_h = lw.viewport().height()
        if vp_h <= 0:
            continue
        it = lw.item(0)
        rect = lw.visualItemRect(it)
        if rect.height() > 0 and lw.verticalScrollBar().isVisible() and lw.count() > 2:
            # Si las filas son uniformes y el último elemento visible queda partido al pie de una ventana fija (`Navegación`)
            if lw.window() is not raiz or isinstance(raiz, QDialog):
                for i in range(lw.count()):
                    r = lw.visualItemRect(lw.item(i))
                    if 0 <= r.top() < vp_h - 4 and r.bottom() > vp_h + 4 and i == lw.count() - 1:
                        out.append(f"{_desc(lw)} última fila {i} cortada en borde inferior ({r.bottom()} > {vp_h})")
    for pv in visibles(raiz):
        if type(pv).__name__ not in ("PaletaVariables", "PaletaBloques"):
            continue
        sa = pv.parentWidget().parentWidget() if pv.parentWidget() is not None else None
        if not isinstance(sa, QScrollArea) or sa.viewport().height() <= 0:
            continue
        vp_h = sa.viewport().height()
        scroll_y = sa.verticalScrollBar().value()
        rects: list[QRect] = []
        if hasattr(pv, "_botones_titulo"):
            rects.extend(b.geometry() for b in pv._botones_titulo.values() if b.isVisible())
        if hasattr(pv, "_bloques"):
            rects.extend(QRect(round(r.x()), round(r.y()), round(r.width()), round(r.height()))
                         for r, *_ in pv._bloques if hasattr(r, "y"))
        for rect in rects:
            arriba, abajo = rect.top() - scroll_y, rect.bottom() + 1 - scroll_y
            if 0 <= arriba < vp_h - 2 and abajo > vp_h + 2:
                out.append(f"{_desc(pv)}: elemento cortado al pie del catálogo ({arriba}..{abajo} en viewport {vp_h} px)")
                break
        vsb = sa.verticalScrollBar()
        if raiz.objectName() == "ventanaFlotante" and vsb.isVisible() and vsb.maximum() > 0:
            alto_util = paginas_es.height() - 48 if paginas_es is not None else 0
            if raiz.height() + vsb.maximum() <= alto_util:
                out.append(
                    f"{_desc(pv)} en ventanaFlotante: lista desplazable (falta {vsb.maximum()} px) "
                    f"con alto libre en el área de trabajo ({raiz.height()} de {alto_util} px)"
                )
    return out


REGLAS = {
    "C6": regla_C6,
    "M1": regla_M1,
    "M2": regla_M2,
    "M3": regla_M3,
    "M4": regla_M4,
    "T1": regla_T1,
    "T2": regla_T2,
    "T3": regla_T3,
    "C1": regla_C1,
    "C2": regla_C2,
    "C3": regla_C3,
    "C4": regla_C4,
    "C5": regla_C5,
    "TB1": regla_TB1,
    "TB2": regla_TB2,
    "B1": regla_B1,
    "B2": regla_B2,
}

def regla_R_LIM(raiz, ventana):
    """Toda raíz visible y sus controles caben en la ventana principal, incluidas las ventanas emergentes."""
    limite = QRect(ventana.mapToGlobal(QPoint()), ventana.size())
    if raiz is not ventana:
        caja = raiz.frameGeometry() if raiz.isWindow() else QRect(raiz.mapToGlobal(QPoint()), raiz.size())
        if not limite.contains(caja):
            return [f"{_desc(raiz)}: fuera de ventana principal, {caja.getRect()} frente a {limite.getRect()}"]
    fuera = []
    for w in visibles(raiz):
        if _contenido_desplazable(w, raiz):
            continue
        caja = QRect(w.mapToGlobal(QPoint()), w.size())
        if not limite.contains(caja):
            fuera.append(f"{_desc(w)} en {_desc(raiz)}: fuera de ventana principal, {caja.getRect()}")
    return fuera


REGLAS_N2 = {
    "R-TXT": regla_R_TXT,
    "R-ICO": regla_R_ICO,
    "R-DLG": regla_R_DLG,
    "R-FLO": regla_R_FLO,
    "R-BAR": regla_R_BAR,
    "R-MEN": regla_R_MEN,
    "R-TAB": regla_R_TAB,
    "R-LIM": regla_R_LIM,
}

TODAS_REGLAS = {**REGLAS, **REGLAS_N2}


def auditar_perfiles_locales(
    perfiles: tuple[tuple[str, int, int, float, tuple[int, int]], ...],
    *,
    rango: tuple[int, int] | None = None,
) -> dict[str, Any]:
    """Ejecuta todas las pantallas (o un tramo `rango=(ini, fin)`) y reglas para `perfiles`."""
    HC.aplicacion()
    hallazgos: dict[str, list[str]] = {r: [] for r in (*TODAS_REGLAS, "TB3")}
    vistas: list[list[Any]] = []
    sub_nombres = [n for n, _ in HC.PANTALLAS[rango[0]:rango[1]]] if rango is not None else None
    for p_nombre, ancho, alto, escala, _fis in perfiles:
        etq_escala = f"{int(escala * 100)}%"
        for nombre, c in HC.recorrer(ancho, alto, sub_nombres):
            vistas.append([nombre, p_nombre])
            for raiz in c.raices():
                for regla, f in TODAS_REGLAS.items():
                    if regla in ("B1", "B2", "R-MEN") and raiz is not c.w:
                        continue
                    if regla == "R-DLG":
                        resultados = f(raiz, (c.w.width(), c.w.height()))
                    elif regla == "R-LIM":
                        resultados = f(raiz, c.w)
                    elif regla == "R-TAB":
                        resultados = f(raiz, c.w.paginas_es)
                    else:
                        resultados = f(raiz)
                    for h in resultados:
                        texto = f"{p_nombre} ({ancho}×{alto} @ {etq_escala}) · {nombre}: {h}"
                        if texto not in hallazgos[regla]:
                            hallazgos[regla].append(texto)
                for h in regla_TB3(raiz, ancho):
                    texto = f"{p_nombre} ({ancho}×{alto} @ {etq_escala}) · {nombre}: {h}"
                    if texto not in hallazgos["TB3"]:
                        hallazgos["TB3"].append(texto)
    return {"hallazgos": hallazgos, "vistas": vistas}


def ejecutar_perfiles_en_subprocesos(
    perfiles: tuple[tuple[str, int, int, float, tuple[int, int]], ...],
    *,
    max_paralelo: int = 4,
    progreso: bool = False,
) -> dict[str, Any]:
    """Lanza un subproceso Qt por perfil (partido en mitades si <= 2 perfiles) y fusiona los resultados."""
    grupos: dict[tuple[float, tuple[int, int]], list[tuple[str, int, int, float, tuple[int, int]]]] = {}
    for p in perfiles:
        grupos.setdefault((p[3], p[4]), []).append(p)

    mitad = len(HC.PANTALLAS) // 2
    tareas: list[tuple[float, tuple[int, int], list[str], tuple[int, int] | None]] = []
    repartir = len(perfiles) <= 2 and mitad > 0
    for (escala, fis), grupo in grupos.items():
        nombres = [g[0] for g in grupo]
        if repartir:
            tareas.append((escala, fis, nombres, (0, mitad)))
            tareas.append((escala, fis, nombres, (mitad, len(HC.PANTALLAS))))
        else:
            for p_nom in nombres:
                tareas.append((escala, fis, [p_nom], None))

    hallazgos: dict[str, list[str]] = {r: [] for r in (*TODAS_REGLAS, "TB3")}
    vistas: set[tuple[str, str]] = set()
    script = str(Path(__file__).resolve())

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        activos: list[tuple[subprocess.Popen[str], Path, str]] = []
        idx = 0
        try:
            while idx < len(tareas) or activos:
                while idx < len(tareas) and len(activos) < max_paralelo:
                    escala, fis, nombres, rango = tareas[idx]
                    salida = Path(tmp) / f"res_{idx}.json"
                    cfg_dir = Path(tmp) / f"cfg_{idx}"
                    env, cwd = HC.entorno_offscreen(escala, fis, cfg_dir)
                    cmd = [sys.executable, script, "--worker-json", str(salida)]
                    if rango is not None:
                        cmd += ["--rango", f"{rango[0]}:{rango[1]}"]
                    cmd += nombres
                    proc = subprocess.Popen(
                        cmd,
                        cwd=cwd,
                        env=env,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                    )
                    etq = "+".join(nombres) + (f"[{rango[0]}:{rango[1]}]" if rango else "")
                    activos.append((proc, salida, etq))
                    idx += 1
                proc, salida, etq = activos.pop(0)
                stdout, stderr = proc.communicate(timeout=600)
                if proc.returncode != 0:
                    raise RuntimeError(f"Worker auditoría falló ({etq}, rc={proc.returncode}):\n{stdout}\n{stderr}")
                if progreso:
                    print(f"  [ok] {etq} ({idx - len(activos)}/{len(tareas)})", flush=True)
                datos = json.loads(salida.read_text(encoding="utf-8"))
                for n, p_nom in datos["vistas"]:
                    vistas.add((n, p_nom))
                for regla, items in datos["hallazgos"].items():
                    for it in items:
                        if it not in hallazgos[regla]:
                            hallazgos[regla].append(it)
        finally:
            for proc, _, _ in activos:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()
    return {"hallazgos": hallazgos, "vistas": sorted(vistas)}


@unittest.skipUnless(QT, "requiere PySide6")
class Auditoria(unittest.TestCase):
    hallazgos: dict[str, list[str]] = {}
    pantallas_vistas: set[tuple[str, str]] = set()

    @classmethod
    def setUpClass(cls):
        res = ejecutar_perfiles_en_subprocesos(HC.EXTREMOS_SUITE, max_paralelo=4)
        cls.hallazgos = res["hallazgos"]
        cls.pantallas_vistas = {(n, p) for n, p in res["vistas"]}

    def _sin_hallazgos(self, regla, incluir_n2: bool = True):
        malos = [h for h in self.hallazgos[regla] if not permitida(regla, h, incluir_n2=incluir_n2)]
        self.assertEqual(malos, [], f"{regla}: {len(malos)} hallazgos\n" + "\n".join(malos[:40]))

    def test_SAUD00_se_recorren_todas_las_pantallas_en_los_extremos(self):
        """REQ-UX-01: la suite recorre todas las pantallas de `hoja_contactos` en ambos extremos (640×640 @ 150 % y 1920×1032 @ 100 %)."""
        esperadas = {(n, p[0]) for n, _ in HC.PANTALLAS for p in HC.EXTREMOS_SUITE}
        self.assertEqual(self.pantallas_vistas, esperadas)
        for p in HC.EXTREMOS_SUITE:
            self.assertGreaterEqual(sum(1 for _, pn in self.pantallas_vistas if pn == p[0]), 65)

    def test_SAUD01_M1_nada_se_sale_de_su_caja(self):
        """REQ-UX-01 (guía M1): ningún control visible se sale del rectángulo de su padre."""
        self._sin_hallazgos("M1")

    def test_SAUD02_M2_nada_pisa_nada(self):
        """REQ-UX-01 (guía M2): dos hermanos visibles no se solapan."""
        self._sin_hallazgos("M2")

    def test_SAUD03_M3_el_borde_se_ve_entero(self):
        """REQ-UX-01 (guía M3): ningún hijo directo de una caja con borde toca su borde."""
        self._sin_hallazgos("M3")

    def test_SAUD04_M4_margen_interior_comun(self):
        """REQ-UX-01 (guía M4): el contenido de una sección empieza y acaba a E2 del borde."""
        self._sin_hallazgos("M4")

    def test_SAUD05_T1_titulo_con_cuadrado_entero_y_misma_sangria(self):
        """REQ-UX-01 (guía T1): el cuadrado y el texto del título de una sección están enteros."""
        self._sin_hallazgos("T1")

    def test_SAUD06_T2_titulo_de_seccion_centrada(self):
        """REQ-UX-01 (guía T2): el título del PLC va centrado sobre su marco."""
        self._sin_hallazgos("T2")

    def test_SAUD07_T3_hueco_bajo_el_titulo(self):
        """REQ-UX-01 (guía T3): entre el título y lo primero de la sección quedan E2."""
        self._sin_hallazgos("T3")

    def test_SAUD08_C1_alto_del_token(self):
        """REQ-UX-01 (guía C1): botones, campos, desplegables y spinbox sueltos miden un alto de token."""
        self._sin_hallazgos("C1")

    def test_SAUD09_C2_el_texto_cabe(self):
        """REQ-UX-01 (guía C2): botones, etiquetas, desplegables, cabeceras y celdas se leen enteros o elididos con ayuda."""
        self._sin_hallazgos("C2")

    def test_SAUD10_C3_contenido_centrado_en_botones_de_ancho_fijo(self):
        """REQ-UX-01 (guía C3): el contenido de un botón de ancho fijo va centrado."""
        self._sin_hallazgos("C3")

    def test_SAUD11_C4_boton_ancho_centrado(self):
        """REQ-UX-01 (guía C4): un botón del ancho de su caja deja el mismo margen a los dos lados."""
        self._sin_hallazgos("C4")

    def test_SAUD12_C5_ancho_justo_para_cifras(self):
        """REQ-UX-01 (guía C5): un campo numérico mide lo que pide su mayor valor más las flechas."""
        self._sin_hallazgos("C5")

    def test_SP108_auditoria_numerica_sin_excepciones(self):
        self._sin_hallazgos("C5")

    def test_SAUD13_TB1_columnas_sin_hueco(self):
        """REQ-UX-01 (guía TB1): ninguna columna con hueco; un control de celda la ocupa entera."""
        self._sin_hallazgos("TB1")

    def test_SAUD14_TB2_casillas_centradas(self):
        """REQ-UX-01 (guía TB2): las casillas de verificación van centradas en su columna."""
        self._sin_hallazgos("TB2")

    def test_SAUD15_TB3_sin_barra_horizontal_a_1920(self):
        """REQ-UX-01 (guía TB3): sin barra horizontal en las tablas en monitor ancho."""
        self._sin_hallazgos("TB3")

    def test_SAUD16_B1_separadores_de_zona(self):
        """REQ-UX-01 (guía B1): los grupos de la barra de edición van separados."""
        self._sin_hallazgos("B1")

    def test_SAUD17_B2_sin_cortes_al_estrechar(self):
        """REQ-UX-01 (guía B2): las barras de herramientas caben en su fila."""
        self._sin_hallazgos("B2")

    def test_SAUD23_C6_indicadores_contenidos(self):
        """REQ-UX-01: los indicadores de las casillas se muestran completos."""
        self._sin_hallazgos("C6")

    def test_SAUD24_R_TXT_ajuste_de_lineas_y_textos_sin_cortar(self):
        """REQ-UX-01 (guía R-TXT): QLabel con wordWrap >= heightForWidth y sin texto cortado sin elipsis."""
        self._sin_hallazgos("R-TXT")

    def test_SAUD25_R_ICO_iconos_legibles(self):
        """REQ-UX-01 (guía R-ICO): ningún botón o menú con icono por debajo de 14 px lógicos."""
        self._sin_hallazgos("R-ICO")

    def test_SAUD26_R_DLG_dialogos_caben_con_cierre_visible(self):
        """REQ-UX-01 (guía R-DLG): ningún diálogo excede área disponible ni esconde sus botones de cierre en scroll."""
        self._sin_hallazgos("R-DLG")

    def test_SAUD27_R_FLO_flotantes_dentro_y_sin_tapar_hoja(self):
        """REQ-UX-01 (guía R-FLO): flotantes contenidos y sin tapar la hoja ajustada en Planos."""
        self._sin_hallazgos("R-FLO")

    def test_SAUD28_R_BAR_barras_sin_solapes_ni_prioridad_invertida(self):
        """REQ-UX-01 (guía R-BAR): sin solapes ni recortes en barras y bandas, respetando prioridades."""
        self._sin_hallazgos("R-BAR")

    def test_SAUD29_R_MEN_menus_principales_visibles(self):
        """REQ-UX-01 (guía R-MEN): Simulación, Ajustes y Ayuda visibles sin «»»."""
        self._sin_hallazgos("R-MEN")

    def test_SAUD30_R_TAB_cabeceras_y_filas_visibles_enteras(self):
        """REQ-UX-01 (guía R-TAB): cabeceras sin cortar y filas visibles enteras."""
        self._sin_hallazgos("R-TAB")

    def test_SAUD18_las_excepciones_llevan_motivo(self):
        """REQ-UX-01: cada excepción y flotante lleva su motivo y toda `EXCEPCIONES_N2` lleva un ID válido."""
        for r, s, motivo in EXCEPCIONES:
            self.assertTrue(r in (*REGLAS, "TB3") and s and len(motivo) > 15, (r, s))
        for r, eid, s, motivo in EXCEPCIONES_N2:
            self.assertIn(r, (*TODAS_REGLAS, "TB3"))
            self.assertRegex(eid, PATRON_ID, (r, eid))
            self.assertTrue(s and len(motivo) > 15, (r, eid, s))
        for a, b, motivo in FLOTANTES:
            self.assertTrue(a and b and len(motivo) > 15, (a, b))

    def test_SAUD31_control_quitar_excepcion_N2_pone_en_rojo(self):
        """Prueba de control: quitar una excepción activa de `EXCEPCIONES_N2` hace fallar la regla correspondiente."""
        if not EXCEPCIONES_N2:
            self.skipTest("sin excepciones N2 activas tras completar fase C")
        encontrada = None
        for r, eid, sub, _ in EXCEPCIONES_N2:
            if any(sub in h for h in self.hallazgos.get(r, [])):
                encontrada = (r, eid, sub)
                break
        self.assertIsNotNone(encontrada, "ninguna excepción de EXCEPCIONES_N2 se disparó en EXTREMOS_SUITE")
        r, _eid, sub = encontrada  # type: ignore[misc]
        sin_esa = [it for it in EXCEPCIONES_N2 if not (it[0] == r and it[2] == sub)]
        malos = [
            h for h in self.hallazgos[r]
            if not any(er == r and es in h for er, es, _ in EXCEPCIONES)
            and not any(er == r and es in h for er, _, es, _ in sin_esa)
        ]
        self.assertTrue(malos, f"quitar ({r}, {sub}) no dejó ningún hallazgo en rojo")

    def test_SAUD32_E01_texto_envuelto_recortado_salta_en_R_TXT(self):
        """E01/PC-01: R-TXT detecta una etiqueta de varias líneas recortada en un diálogo."""
        HC.aplicacion()
        d = QDialog()
        self.addCleanup(d.close)
        etiqueta = QLabel("Texto de licencia que ocupa varias líneas. " * 6, d)
        etiqueta.setWordWrap(True)
        etiqueta.setFixedWidth(240)
        etiqueta.resize(240, etiqueta.heightForWidth(240))
        d.resize(260, etiqueta.height() + 24)
        d.show()
        HC._bombear(6)
        self.assertEqual(regla_R_TXT(d), [])
        etiqueta.setFixedHeight(etiqueta.fontMetrics().height())
        HC._bombear(6)
        hall = regla_R_TXT(d)
        self.assertTrue(any("wrap alto" in h for h in hall), hall)

    def test_SAUD34_boton_recortado_con_sizehint_fijo_salta_en_R_TXT(self):
        from escritorio.banda_bloques import BotonCompacto

        HC.aplicacion()
        dialogo = QDialog()
        self.addCleanup(dialogo.close)
        boton = BotonCompacto("( … )", dialogo)
        boton.setStyleSheet("font: 600 14px 'Segoe UI'; padding: 0 10px; border: 1px solid black;")
        dialogo.show()
        HC._bombear()
        ancho = ancho_boton(boton)
        boton.setFixedSize(ancho, 26)
        self.assertEqual(regla_R_TXT(dialogo), [])
        boton.setFixedWidth(ancho - 1)
        with patch.object(boton, "sizeHint", return_value=boton.size()):
            hallazgos = regla_R_TXT(dialogo)
        self.assertEqual(len(hallazgos), 1)
        self.assertIn("texto y relleno", hallazgos[0])

    def test_SAUD33_R_LIM_detecta_flotantes_y_emergentes_fuera_de_la_ventana(self):
        self._sin_hallazgos("R-LIM")
        HC.aplicacion()
        ventana = QWidget()
        self.addCleanup(ventana.close)
        ventana.resize(320, 240)
        ventana.show()
        for modo in (Qt.WindowType.Widget, Qt.WindowType.Popup):
            with self.subTest(modo=modo):
                flotante = QWidget(ventana, modo)
                self.addCleanup(flotante.close)
                flotante.resize(100, 60)
                posicion = QPoint(20, 20)
                flotante.move(ventana.mapToGlobal(posicion) if flotante.isWindow() else posicion)
                flotante.show()
                HC._bombear(6)
                self.assertEqual(regla_R_LIM(flotante, ventana), [])
                posicion = QPoint(260, 20)
                flotante.move(ventana.mapToGlobal(posicion) if flotante.isWindow() else posicion)
                self.assertTrue(regla_R_LIM(flotante, ventana))
                flotante.close()


# Botones cuyo contenido no va centrado a propósito (guía C3): clase -> motivo.
SIN_CENTRAR: dict[str, str] = {
    "_BotonEntrada": "la entrada de la simulación alinea a la izquierda su icono de estado y su nombre",
}


@unittest.skipUnless(QT, "requiere PySide6")
class CentradoBotones(unittest.TestCase):
    """Guía C3: el icono y el texto de un botón van centrados en él (±2 px)."""

    @staticmethod
    def huecos(boton, ventana):
        img = ventana.copy(QRect(boton.mapTo(boton.window(), QPoint(0, 0)), boton.size()))
        ancho, alto = img.width(), img.height()
        fondo = img.pixelColor(ancho // 2, 3)

        def tinta(c):
            return abs(c.red() - fondo.red()) + abs(c.green() - fondo.green()) + abs(c.blue() - fondo.blue()) > 60

        xs = [x for x in range(3, ancho - 3) if any(tinta(img.pixelColor(x, y)) for y in range(alto // 4, alto - alto // 4))]
        return (xs[0], ancho - 1 - xs[-1]) if xs else None

    def test_SAUD19_C3_contenido_de_los_botones_centrado(self):
        """REQ-UX-01 (guía C3): contenido de botones >= 24 px centrado en Edición y Simulación."""
        HC.aplicacion()
        malos = []
        medidos = 0
        for ancho, alto in TAMANOS:
            for nombre, c in HC.recorrer(ancho, alto, ["edicion", "simulacion"]):
                ventana = c.w.grab().toImage()
                for b in c.w.findChildren(QAbstractButton):
                    if not b.isVisible() or b.width() < 24 or not (b.text() or not b.icon().isNull()):
                        continue
                    if type(b).__name__ in SIN_CENTRAR:
                        continue
                    h = self.huecos(b, ventana)
                    if h is None:
                        continue
                    medidos += 1
                    if abs(h[0] - h[1]) > 2:
                        malos.append(f"{ancho}×{alto} · {nombre}: {type(b).__name__}#{b.objectName()} «{b.text()}» {h[0]}/{h[1]}")
        self.assertGreater(medidos, 60)
        self.assertEqual(malos, [], f"{len(malos)} botones sin centrar\n" + "\n".join(malos[:40]))

    def test_SAUD20_las_excepciones_de_centrado_llevan_motivo(self):
        """REQ-UX-01: cada excepción de C3 lleva su motivo."""
        for clase, motivo in SIN_CENTRAR.items():
            self.assertTrue(clase and len(motivo) > 15, clase)

    def test_SAUD35_botones_cabecera_es_caben_en_escalas(self):
        """ESC2: la caja de tinta de «Configuración» y «Desconectar» cabe en su área de contenido al 100–200 %."""
        script = str(Path(__file__).resolve())
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            for escala in (1.0, 1.25, 1.5, 2.0):
                with self.subTest(escala=escala):
                    salida = Path(tmp) / f"es_btn_{escala}.json"
                    cfg_dir = Path(tmp) / f"cfg_es_{escala}"
                    fis = (round(1920 * escala), round(1080 * escala))
                    env, cwd = HC.entorno_offscreen(escala, fis, cfg_dir)
                    res = subprocess.run(
                        [sys.executable, script, "--worker-es-botones", str(salida)],
                        cwd=cwd,
                        env=env,
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=60,
                    )
                    self.assertEqual(res.returncode, 0, (res.stdout or "") + (res.stderr or ""))
                    datos = json.loads(salida.read_text(encoding="utf-8"))
                    self.assertEqual(len(datos), 4)
                    for d in datos:
                        self.assertTrue(d["visible"], d)
                        self.assertTrue(d["cabe_en_fila"], d)
                        self.assertLessEqual(d["tbr_h"], d["cont_h"], d)
                        self.assertLessEqual(d["fm_h"], d["cont_h"], d)
                        self.assertLessEqual(d["tbr_w"], d["cont_w"], d)
                        self.assertIsNotNone(d["tinta_y"], d)
                        self.assertGreater(d["hueco_sup"], 0, d)
                        self.assertGreater(d["hueco_inf"], 0, d)


def _medir_boton_es(boton: QPushButton, fila: QWidget, escala_win: str) -> dict[str, Any]:
    op = QStyleOptionButton()
    boton.initStyleOption(op)
    cont = boton.style().subElementRect(QStyle.SubElement.SE_PushButtonContents, op, boton)
    fm = QFontMetrics(boton.font())
    tbr = fm.tightBoundingRect(boton.text())
    pm = boton.grab()
    img = pm.toImage()
    dpr = pm.devicePixelRatio()
    borde = int(round(dpr))
    zona_y0 = int(round(2 * dpr)) + 1
    zona_y1 = img.height() - zona_y0
    fondo = img.pixelColor(img.width() // 2, zona_y0)
    x0 = max(borde, int(round(cont.left() * dpr)))
    x1 = min(img.width() - borde, int(round((cont.right() + 1) * dpr)))
    ymin: int | None = None
    ymax: int | None = None
    for y in range(zona_y0, zona_y1):
        for x in range(x0, x1):
            c = img.pixelColor(x, y)
            diff = abs(c.red() - fondo.red()) + abs(c.green() - fondo.green()) + abs(c.blue() - fondo.blue())
            if diff > 40:
                if ymin is None:
                    ymin = y
                ymax = y
    lim_inf = img.height() - borde - 1
    return {
        "escala_win": escala_win,
        "texto": boton.text(),
        "visible": boton.isVisible(),
        "cabe_en_fila": fila.rect().contains(boton.geometry()),
        "cont_w": cont.width(),
        "cont_h": cont.height(),
        "fm_h": fm.height(),
        "tbr_w": tbr.width(),
        "tbr_h": tbr.height(),
        "tinta_y": None if ymin is None else [ymin, ymax],
        "hueco_sup": None if ymin is None else ymin - borde,
        "hueco_inf": None if ymax is None else lim_inf - ymax,
    }


def _modo_worker_es_botones(salida_str: str) -> int:
    HC.aplicacion()
    datos: list[dict[str, Any]] = []
    for escala_win, tam in (("normal", (1200, 760)), ("grande", (1700, 960))):
        c = HC.Contexto(*tam)
        try:
            c.mostrar()
            c.w.mostrar_es()
            HC._bombear(8)
            p = c.w.panel_es
            p.ocupado(True)
            p.mostrar_estado("conectado", "Conectado")
            HC._bombear(8)
            for boton in (p.b_configuracion, p.b_desconectar):
                datos.append(_medir_boton_es(boton, p.fila_alta, escala_win))
        finally:
            c.cerrar()
    Path(salida_str).write_text(json.dumps(datos, ensure_ascii=False), encoding="utf-8")
    return 0


def _modo_worker(argv: list[str]) -> int:
    salida = Path(argv[0])
    resto = argv[1:]
    rango = None
    if len(resto) >= 2 and resto[0] == "--rango":
        ini, fin = (int(x) for x in resto[1].split(":"))
        rango = (ini, fin)
        resto = resto[2:]
    nombres = set(resto)
    perfiles = tuple(p for p in HC.PERFILES if p[0] in nombres)
    res = auditar_perfiles_locales(perfiles, rango=rango)
    salida.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--worker-json":
        raise SystemExit(_modo_worker(sys.argv[2:]))
    if len(sys.argv) >= 3 and sys.argv[1] == "--worker-es-botones":
        raise SystemExit(_modo_worker_es_botones(sys.argv[2]))
    unittest.main()
