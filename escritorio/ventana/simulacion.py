"""Simulación: Play, Stop y Reiniciar, `_act`, `refrescar`, las entradas, el reloj, el diagnóstico y las tablas de Variables y Temporizadores y la traza."""
from __future__ import annotations

import copy
from decimal import Decimal
from fractions import Fraction
import html
import re
from .. import estilo, textos
from ..componentes_comunes import MenuGrafcet, pintar_barra_papel, pintar_pastilla_booleana
from ..diagrama import COL
from ..dialogo_base import DialogoBase, avisar
from ..edicion import Edicion, sin_codigos
from ..mensajes import amable, motivo_parada, vencimientos_en_palabras
from ..paneles import CabeceraCompacta, ContextoNombres, DelegadoNombres, SALTO, partir_nombre
from math import ceil
from time import perf_counter
from typing import Any
from PySide6.QtCore import QEvent, QObject, QRectF, QSize, QTimer, Qt
from PySide6.QtGui import QActionGroup, QColor, QFont, QFontMetrics, QIcon, QPainter, QPen
from PySide6.QtWidgets import (QApplication, QGroupBox, QHeaderView, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                               QPushButton, QScrollArea, QStyle, QStyleOptionButton, QStyleOptionViewItem, QStylePainter,
                               QStyledItemDelegate, QTableWidget, QTableWidgetItem)
from grafcet.engine import Session
from grafcet.notation import x_etapa
from grafcet.profile import SEMANTIC_OPTIONS, normalize_options
from grafcet.view import Vista, t_trunc
from conexion.hilos import SESION, proteger
from .constantes import ARRIBA_CAJA, ERRORES, ESTADOS, NOMBRE_MIN_TABLA, TICK_MS, TITULO, TRAZA
from .dialogos import _icono_barra
from .widgets import TablaConsola, _BotonEntrada


ROL_PAPEL_CONSOLA = int(Qt.ItemDataRole.UserRole) + 11
ROL_BOOLEANO_CONSOLA = int(Qt.ItemDataRole.UserRole) + 12
_ANCHO_PASTILLA = 28
_ESTADOS_TEMP = {"parado": ("parado", "muted"), "contando": ("en curso", "text"), "vencido": ("vencido", "ok")}


def _es_numero_real(val: Any) -> bool:
    return isinstance(val, (int, float, Decimal, Fraction)) and not isinstance(val, bool)


def _formatear_valor_consola(val: Any) -> str:
    if val is None or val == "":
        return ""
    if isinstance(val, bool):
        return "1" if val else "0"
    if _es_numero_real(val) or isinstance(val, str):
        return textos.numero(val)
    return str(val)


def _formatear_traza(texto: str) -> str:
    """Formatea valores decimales de los registros de traza usando coma decimal."""
    return re.sub(r"(?<=\d)\.(?=\d)", ",", str(texto))


class _DialogoAvisoInestable(DialogoBase):
    """Diálogo modal estándar para ciclo inestable, compatible con las inspecciones de pruebas."""

    def __init__(self, texto: str, parent: Any = None) -> None:
        super().__init__(
            parent,
            titulo=TITULO,
            color_acento=estilo.AVISO,
            solo_cerrar=False,
            mostrar_cancelar=False,
            texto_aceptar="Aceptar",
            preferido=(480, 220),
        )
        self._etiqueta = QLabel(texto, self)
        self._etiqueta.setWordWrap(True)
        self._etiqueta.setStyleSheet(f"color: {estilo.TINTA};")
        self.cuerpo.addWidget(self._etiqueta)

    def text(self) -> str:
        return self._etiqueta.text()

    def buttons(self) -> list[QPushButton]:
        return [self.pie.boton_aceptar]

    def button(self, _std: Any = None) -> QPushButton:
        return self.pie.boton_aceptar


class _VigilanteTraza(QObject):
    """Mantiene la altura útil de `traza` ajustada a filas enteras y desplazada al final."""

    def __init__(self, parent: QObject, al_cambiar: Any) -> None:
        super().__init__(parent)
        self._al_cambiar = al_cambiar

    def eventFilter(self, objeto: Any, evento: Any) -> bool:  # noqa: N802
        if evento.type() in (QEvent.Type.Resize, QEvent.Type.Show, QEvent.Type.FontChange):
            self._al_cambiar()
        return False


class _BotonEntradaPastilla(_BotonEntrada):
    """Botón de entrada en simulación que muestra el estado booleano como pastilla `0`/`1` a la derecha."""

    def _ancho_texto(self) -> int:
        return max(24, self.width() - 2 * 10 - 2 * 2 - self.iconSize().width() - 8 - _ANCHO_PASTILLA)

    def paintEvent(self, event: Any) -> None:  # noqa: N802
        del event
        painter = QStylePainter(self)
        opcion = QStyleOptionButton()
        self.initStyleOption(opcion)
        if " = " not in opcion.text:
            painter.drawControl(QStyle.ControlElement.CE_PushButton, opcion)
            return

        nombre, _, valor = self.text().rpartition(" = ")
        lineas = self.lineas_visibles()
        icono = QIcon(opcion.icon)
        tam_icono = QSize(opcion.iconSize)
        opcion.text = ""
        opcion.icon = QIcon()
        painter.drawControl(QStyle.ControlElement.CE_PushButton, opcion)

        contenido = self.rect().adjusted(10, 2, -10, -2)
        izq = contenido.left()
        if not icono.isNull():
            rect_ico = QRectF(izq, self.height() / 2.0 - tam_icono.height() / 2.0, tam_icono.width(), tam_icono.height()).toRect()
            icono.paint(painter, rect_ico, Qt.AlignmentFlag.AlignCenter)
            izq += tam_icono.width() + 6

        rect_pastilla = QRectF(
            contenido.right() - _ANCHO_PASTILLA + 1,
            contenido.top() + (contenido.height() - 20.0) / 2.0,
            26.0,
            20.0,
        )
        ancho_nombre = max(20, int(rect_pastilla.left() - izq - 8))
        painter.save()
        painter.setFont(self.font())
        painter.setPen(opcion.palette.buttonText().color())
        if len(lineas) == 1:
            r_nombre = QRectF(izq, contenido.top(), ancho_nombre, contenido.height())
            nombre_elidido = painter.fontMetrics().elidedText(nombre, Qt.TextElideMode.ElideMiddle, int(r_nombre.width()))
            painter.drawText(r_nombre, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), nombre_elidido)
        else:
            lineas_sin_valor = list(lineas)
            sufijo = f" = {valor}"
            if lineas_sin_valor[-1].endswith(sufijo):
                lineas_sin_valor[-1] = lineas_sin_valor[-1][:-len(sufijo)]
            if not lineas_sin_valor[-1].strip() and len(lineas_sin_valor) > 1:
                lineas_sin_valor.pop()
            r_nombre = QRectF(izq, contenido.top(), ancho_nombre, contenido.height())
            painter.drawText(r_nombre, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), "\n".join(lineas_sin_valor))
        painter.restore()
        pintar_pastilla_booleana(painter, rect_pastilla, valor == "1")


_COLORES_COL: dict[str, QColor] = {}
_ESTILOS_FILA_TABLA: dict[str, tuple[QPen, QColor]] = {}
_CACHE_MEDIDAS_TABLA: dict[tuple[int, int, str], tuple[QFontMetrics, QFontMetrics, Any]] = {}


def _color_col(nombre: str) -> QColor:
    c = _COLORES_COL.get(nombre)
    if c is None:
        c = QColor(COL[nombre])
        _COLORES_COL[nombre] = c
    return c


class _TablaConsolaSim(TablaConsola):
    """Tabla de consola de simulación que destaca filas activas tanto con `1` como con `ON`."""

    def paintEvent(self, event: Any) -> None:  # noqa: N802
        if not _ESTILOS_FILA_TABLA:
            _ESTILOS_FILA_TABLA["sel"] = (QPen(QColor(estilo.ACENTO), 1), QColor(estilo.ACENTO_SUAVE))
            _ESTILOS_FILA_TABLA["activa"] = (QPen(QColor(estilo.SIMULACION_BORDE), 1), QColor(estilo.SIMULACION_SUAVE))
            _ESTILOS_FILA_TABLA["normal"] = (QPen(QColor(estilo.BORDE), 1), QColor(estilo.SUPERFICIE_2))
        p = QPainter(self.viewport())
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        vp_w = self.viewport().width()
        vp_h = self.viewport().height()
        fila_sel = self.currentRow()
        sel_model = self.selectionModel()
        es_vars = self.columnCount() == 4
        for r in range(self.rowCount()):
            y = self.rowViewportPosition(r)
            if y > vp_h:
                break
            h = self.rowHeight(r)
            if y + h < 0 or h <= 4:
                continue
            val_item = self.item(r, 2) if self.columnCount() > 2 else None
            es_salida_activa = (
                es_vars
                and self.item(r, 1) is not None
                and self.item(r, 1).text() == "salida continua"
                and val_item is not None
                and val_item.text() in ("1", "ON")
            )
            seleccionada = r == fila_sel and sel_model is not None and sel_model.isRowSelected(r)
            clave = "sel" if seleccionada else ("activa" if es_salida_activa else "normal")
            pen, brush = _ESTILOS_FILA_TABLA[clave]
            rect = QRectF(1.5, y + 2.5, max(4, vp_w - 3), max(4, h - 5))
            p.setPen(pen)
            p.setBrush(brush)
            p.drawRoundedRect(rect, 5, 5)
        p.end()
        QTableWidget.paintEvent(self, event)


class _DelegadoNombrePapel(DelegadoNombres):
    """Pinta la barra de color semántica `3,5 × 16 px` del papel junto al nombre de la variable."""

    MARGEN_BARRA = 8

    def __init__(self, padre: Any, columnas: tuple[int, ...] = (0,), lineas: int = 3) -> None:
        super().__init__(padre, columnas, lineas)
        self._en_paint = False

    def paint(self, painter: Any, option: Any, index: Any) -> None:  # noqa: N802
        papel = index.data(ROL_PAPEL_CONSOLA)
        if papel:
            pintar_barra_papel(painter, option.rect.left() + 4, option.rect.center().y(), str(papel))
            desplazada = type(option)(option)
            desplazada.rect = option.rect.adjusted(self.MARGEN_BARRA, 0, 0, 0)
            self._en_paint = True
            try:
                super().paint(painter, desplazada, index)
            finally:
                self._en_paint = False
            return
        super().paint(painter, option, index)

    def initStyleOption(self, option: Any, index: Any) -> None:  # noqa: N802
        super(DelegadoNombres, self).initStyleOption(option, index)
        if index.column() not in self.columnas or not option.text:
            self._ultimas_lineas = 1
            return
        papel = index.data(ROL_PAPEL_CONSOLA)
        extra = 0 if (self._en_paint or not papel) else self.MARGEN_BARRA
        fm = QFontMetrics(option.font)
        ancho = max(24, option.rect.width() - extra - self._margen())
        lineas = self.contexto.lineas(str(index.data() or ""), fm, ancho, self.max_lineas)
        self._ultimas_lineas = len(lineas)
        option.text = SALTO.join(lineas)
        option.textElideMode = Qt.TextElideMode.ElideNone
        option.features &= ~QStyleOptionViewItem.ViewItemFeature.WrapText

    def ancho_para(self, lineas: int, fm: QFontMetrics) -> int:
        base = super().ancho_para(lineas, fm)
        return base + self.MARGEN_BARRA if base else 0


class _DelegadoPastillaConsola(QStyledItemDelegate):
    """Pinta valores booleanos como pastilla `0`/`1` y numéricos con cifras tabulares."""

    def paint(self, painter: Any, option: Any, index: Any) -> None:  # noqa: N802
        texto = str(index.data() or "").strip()
        es_bool = index.data(ROL_BOOLEANO_CONSOLA)
        if es_bool is None and texto in ("0", "1", "ON", "OFF", "True", "False"):
            es_bool = True
        if es_bool and texto in ("0", "1", "ON", "OFF", "True", "False"):
            activo = texto in ("1", "ON", "True")
            pintar_pastilla_booleana(painter, option.rect, activo)
            return
        painter.save()
        painter.setFont(estilo.fuente_tabular(px=estilo.T_CIFRA))
        tinta = index.data(Qt.ItemDataRole.ForegroundRole)
        color = tinta.color() if hasattr(tinta, "color") else (tinta if isinstance(tinta, QColor) else QColor(estilo.TINTA))
        painter.setPen(color)
        painter.drawText(option.rect.adjusted(2, 0, -2, 0), int(Qt.AlignmentFlag.AlignCenter), texto)
        painter.restore()


class _DelegadoEtapasConsola(DelegadoNombres):
    """Pinta chips `X2` en la columna «Etapas» (o un guion discreto `—` en reposo)."""

    def filas_con_posible_elision(self, tabla: QTableWidget, filas: list[tuple[str, ...]], columna: int) -> set[int]:
        # La lista de nombres solo afecta al tamaño cuando un texto necesita elidirse.
        ancho = max(24, tabla.columnWidth(columna) - self._margen())
        fm = tabla.fontMetrics()
        textos = {fila[columna] for fila in filas}
        largos = {texto for texto in textos if len(partir_nombre(texto, fm, ancho)) > self.max_lineas}
        return {i for i, fila in enumerate(filas) if fila[columna] in largos}

    def paint(self, painter: Any, option: Any, index: Any) -> None:  # noqa: N802
        texto = str(index.data() or "").strip()
        if not texto or texto == "—":
            painter.save()
            painter.setFont(estilo.fuente(estilo.T_PEQUENA))
            painter.setPen(QColor(estilo.TINTA_3))
            painter.drawText(option.rect.adjusted(2, 0, -4, 0),
                             int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter), "—")
            painter.restore()
            return
        etiquetas = [t.strip() for t in texto.split(",") if t.strip()]
        if not etiquetas or any(len(t) > 7 for t in etiquetas):
            super().paint(painter, option, index)
            return
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        f = estilo.fuente_tabular(px=max(10, estilo.T_PEQUENA - 1), negrita=True, mono=False)
        painter.setFont(f)
        fm = QFontMetrics(f)
        alto_chip = min(19.0, max(15.0, option.rect.height() - 6.0))
        y = option.rect.top() + (option.rect.height() - alto_chip) / 2.0
        x_der = float(option.rect.right() - 4)
        for et in reversed(etiquetas):
            w_chip = min(float(option.rect.width() - 4), fm.horizontalAdvance(et) + 10.0)
            x = x_der - w_chip
            if x < option.rect.left() + 1:
                break
            caja = QRectF(x, y, w_chip, alto_chip)
            painter.setPen(QPen(QColor(estilo.BOOL_1_BORDE), 1.0))
            painter.setBrush(QColor(estilo.BOOL_1_FONDO))
            painter.drawRoundedRect(caja, 4.0, 4.0)
            painter.setPen(QColor(estilo.BOOL_1_TEXTO))
            painter.drawText(caja, int(Qt.AlignmentFlag.AlignCenter), et)
            x_der = x - 3.0
        painter.restore()


class Simulacion:
    """Simulación: Simular, Stop y Reiniciar, `_act`, `refrescar`, las entradas, el reloj, el diagnóstico y las tablas de Variables y Temporizadores y la traza. Sin estado propio: usa los atributos de `Ventana` (la fachada) y llama a los demás métodos a través de `self`."""

    @staticmethod
    def _hoja_consola() -> str:
        """Hoja de estilo de las tablas de consola para mantener tarjetas transparentes y altura fija tras cambiar escala."""
        return (
            f'QTableWidget[consola="true"] {{ font-size: {estilo.T_PEQUENA}px; background: transparent; border: 0; gridline-color: transparent; }} '
            f'QTableWidget[consola="true"][tecl="true"]:focus {{ border: 2px solid {estilo.FOCO}; }} '
            f"QHeaderView {{ font-size: {estilo.T_PEQUENA}px; font-weight: 400; }} "
            f"QHeaderView::section {{ font-size: {estilo.T_PEQUENA}px; font-weight: 400; padding: 4px 0; }} "
            f'QTableWidget[consola="true"]::item {{ padding: 2px 0; background: transparent; }} '
            f'QTableWidget[consola="true"]::item:selected {{ background: transparent; color: {estilo.TINTA}; }}'
        )

    @staticmethod
    def _tabla(cols: list[str], anchos: tuple[int | None, ...] | None = None) -> QTableWidget:
        """Tabla de estado del panel derecho. `anchos`: el de cada columna (None: la que se lleva lo que sobra). Texto de 12 px,
        sin barras de desplazamiento propias (`ajustar_tabla` le da el alto de sus filas), el texto largo se parte en dos líneas
        o se elide con «…» y va entero en la ayuda de la celda."""
        t = _TablaConsolaSim(0, len(cols))
        t.setProperty("consola", True)
        t.setHorizontalHeader(CabeceraCompacta(Qt.Orientation.Horizontal, t))  # (pinta el texto de la cabecera sin los márgenes de más de la de Qt)
        t.setHorizontalHeaderLabels(cols)
        t.verticalHeader().setVisible(False)
        t.verticalHeader().setDefaultSectionSize(estilo.ALTO_FILA + 2)
        t.verticalHeader().setMinimumSectionSize(estilo.ALTO_FILA_COMPACTA)
        t.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)  # (el alto de cada fila lo pone `ajustar_tabla`: con ResizeToContents, cada celda que cambia hace que Qt mida todas las filas)
        t.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        t.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)  # elegir una fila pone su texto entero en la barra de estado
        t.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        t.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        t.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        t.setTextElideMode(Qt.TextElideMode.ElideMiddle)  # conserva el final del nombre, que es lo que lo distingue
        t.setWordWrap(True)
        t.setTabKeyNavigation(False)  # el Tab sale de la tabla, no salta de celda en celda
        t.setShowGrid(False)
        t.setAlternatingRowColors(False)
        t.setStyleSheet(Simulacion._hoja_consola())
        cab = t.horizontalHeader()
        cab.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        cab.setStretchLastSection(False)
        cab.setMinimumSectionSize(24)
        cab.setTextElideMode(Qt.TextElideMode.ElideRight)
        for i, ancho in enumerate(anchos or (None,) * len(cols)):
            if ancho is None:
                cab.setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch)
            else:
                cab.setSectionResizeMode(i, QHeaderView.ResizeMode.Fixed)
                cab.resizeSection(i, ancho)
        t.setMinimumHeight(0)
        return t

    def ajustar_tabla(self, t: QTableWidget) -> None:
        """La tabla mide la cabecera más sus filas (con el alto que pide el texto partido): así no necesita barra propia y el
        panel, si hace falta, se desplaza una sola vez."""
        antes = None
        if t is self.t_vars:
            visibles = min(t.rowCount(), 4)
            antes = (t.rowCount(), tuple(t.rowHeight(r) for r in range(visibles)))
        t.resizeRowsToContents()
        self._alto_tabla(t)
        if t is self.t_vars and not getattr(self, "_ajustando_entradas", False):
            visibles = min(t.rowCount(), 4)
            despues = (t.rowCount(), tuple(t.rowHeight(r) for r in range(visibles)))
            if despues != antes:
                self._alto_entradas(tablas=False)

    @staticmethod
    def _alto_tabla(t: QTableWidget) -> None:
        """El alto de la tabla: su cabecera y sus filas tal como están (sin volver a medirlas)."""
        alto = t.horizontalHeader().height() + sum(t.rowHeight(r) for r in range(t.rowCount())) + 2 * t.frameWidth() + 4
        if t.height() != alto or t.minimumHeight() != alto:
            t.setFixedHeight(alto)

    def reiniciar(self) -> None:
        """En Play vuelve a la situación inicial y sigue en Play; con E/S externas la conexión se conserva: solo se vincula
        una sesión nueva, que escribe sus salidas solo tras leer y aplicar las entradas de la planta. En Pausa ya está todo a
        0 y sin estado (Pausa es «todo a 0 hasta un nuevo Play»): no hay nada que reiniciar, solo se vuelve a pedir el cero
        a la planta si hay conexión."""
        self._mostrar_pagina(False)
        if not self.a_ejecutar.isChecked():
            with self.candado:
                self.modbus.pausar(diagnostico=True)
            if self.v is None:
                return  # Todavía no hay una simulación cuyo estado refrescar.
            self._sin_estado()
            self.refrescar()
            self.refrescar_edicion()
            return
        if not self._preparar_sesion():
            self.a_ejecutar.setChecked(False)  # no se ha podido: Pausa
            return
        self._iniciar_reloj()
        self.refrescar()

    def _sin_estado(self) -> None:
        """Pausa = todo a 0 hasta un nuevo Play: el GRAFCET no tiene ninguna etapa activa ni temporizador en curso, y las
        tablas de estado no enseñan lo de la sesión anterior. La sesión que había se sustituye por otra sin iniciar (estado
        «preparada» del motor: ni situación ni valores); Play siempre crea una nueva desde la situación inicial. No se
        toca el motor: solo se deja de apuntar a la sesión en marcha."""
        s = self.v.s if self.v else None
        if s is not None:
            self.v.s = Session(s.cm, s.scenario, s.ctl.budget, options=s.options)
            self.v.start_diags = []
            self._previo_tablas = None

    def _preparar_sesion(self) -> bool:
        """Compila lo que se edita y deja en self.v una sesión nueva, estable y en la situación inicial (Play siempre
        arranca de cero, y Reiniciar en Play también). Con Modbus vivo la vincula al TCP existente, sin reconectar: no se
        escribe nada hasta leer las entradas de la planta, aplicarlas a la sesión nueva y calcular (leer, aplicar, calcular,
        escribir). Si no puede, avisa y devuelve False sin tocar la conexión."""
        if self.edicion is None:
            self._establecer_edicion(self._edicion_desde_fuente() if self.v else Edicion.nuevo())
        if self._variables_sin_nombre():
            return False
        e = self.edicion
        diags = e.diagnosticos()
        if any(d["blocks"] for d in diags):
            self._armar_avisos(True)  # Play fallido: el aviso aparece desplegado con la lista
            self._no_simulable()
            return False
        if diags:
            self._armar_avisos(False)  # solo avisos que no bloquean: se simula y el aviso queda plegado
        ayuda = self._ayuda if self._ayuda and not e.ed.undo_stack else "Simulación del grafcet."
        nueva = Vista(e.ed.model["id"], e.titulo, ayuda, lambda: (copy.deepcopy(e.ed.model), e.layout()), self.options,
                      presentation=e.ed.presentation)
        if nueva.s is None:  # compila con las lecturas por defecto, pero no con el perfil efectivo
            lineas = [f"• {e.sust(d.message)}" for d in nueva.compile_diags]  # (el texto del núcleo, con nombres y sin ID)
            avisar(self, "El GRAFCET no compila", "El GRAFCET no compila con las lecturas de interpretación activas, no se puede "
                   "simular todavía:\n\n" + "\n".join(lineas[:8]) + ("\n…" if len(lineas) > 8 else ""))
            return False
        proteger(nueva.s, SESION, self.candado, "Session")  # con GRAFCONNECT_COMPROBAR_HILOS=1: el motor solo lo toca quien tiene el candado
        if not self.modbus.activo:
            contactos={vid:True for (proyecto,vid),nc in self._entradas_nc.items() if proyecto==self._proyecto and nc and vid in nueva.s.cm.variables}
            if contactos:nueva.act("fijar",{"cambios":contactos})
        if nueva.s.status != "pausada-estable":
            self._avisar_motor(nueva, al_arrancar=True)
            return False
        if self.modbus.activo:
            try:
                config = self.panel_es.obtener()
                config.validar(e.ed.model)  # lo editado puede haber dejado el mapa sin variable o de otro tipo
                with self.candado:
                    self.modbus.vincular(nueva.s, config, e.ed.model)
            except ERRORES as exc:
                texto = f"No se puede ejecutar con la conexión y las asignaciones actuales: {exc}. Revisa la asignación; la conexión se conserva."
                self.modbus.mensaje = texto
                self.panel_es.mostrar_estado(self.modbus.estado, texto)
                avisar(self, TITULO, texto)
                return False
        self.v = nueva
        self._previo_tablas = None
        self.fuente = {"tipo": "editor"}
        self._avisos_ejecucion = []
        self._entradas()
        return True

    @staticmethod
    def _medidas_tabla(tabla: QTableWidget | None = None) -> tuple[QFontMetrics, QFontMetrics, Any]:
        """La letra de las celdas de estado, la de las cifras y lo que mide cada cabecera sin recorte (`>= advance + 8`)."""
        hdr_key = tabla.horizontalHeader().font().key() if tabla is not None else ""
        clave = (estilo.T_PEQUENA, estilo.T_CIFRA, hdr_key)
        cache = _CACHE_MEDIDAS_TABLA.get(clave)
        if cache is not None:
            return cache
        fm = QFontMetrics(estilo.fuente(estilo.T_PEQUENA))
        fm_hdr = tabla.horizontalHeader().fontMetrics() if tabla is not None else fm

        def cab(texto: str) -> int:
            return max(fm_hdr.horizontalAdvance(texto), fm.horizontalAdvance(texto)) + 8

        res = (fm, QFontMetrics(estilo.fuente(estilo.T_CIFRA, mono=True)), cab)
        _CACHE_MEDIDAS_TABLA[clave] = res
        return res

    @staticmethod
    def _ancho_celdas(tabla: QTableWidget, col: int, fm: QFontMetrics, relleno: int = 8) -> int:
        max_w = 0
        vistos: set[str] = set()
        for r in range(tabla.rowCount()):
            it = tabla.item(r, col)
            if it is None:
                continue
            texto = it.text()
            if texto and texto not in vistos:
                vistos.add(texto)
                max_w = max(max_w, fm.horizontalAdvance(texto) + relleno)
        return max_w

    def _asegurar_cabeceras_tablas(self) -> None:
        """Conserva todas las cabeceras completas (sin «Etap.», «Est.» ni «Cons.») y el estado «en curso» legible."""
        for tabla in (self.t_vars, self.t_temp):
            cab = tabla.horizontalHeader()
            if getattr(cab, "abreviaturas", None):
                cab.abreviaturas = {}
        del_t = self.t_temp.itemDelegateForColumn(1)
        if del_t is not None and hasattr(del_t, "cortas"):
            abr = {"contando": "en curso"}
            cortas = {"parado": "parado", "contando": "en curso", "en curso": "en curso", "vencido": "vencido"}
            if del_t.abreviaturas != abr:
                del_t.abreviaturas = abr
            if del_t.cortas != cortas:
                del_t.cortas = cortas

    @staticmethod
    def _ancho_valor(texto: str, es_bool: bool, cifras: QFontMetrics) -> int:
        return 34 if es_bool else cifras.horizontalAdvance(texto) + 8

    def _planes_vars(self) -> list[dict[str, Any]]:
        """Repartos de «Salidas y variables», con el mayor ancho de «Valor» que han pedido estas filas."""
        self._asegurar_cabeceras_tablas()
        fm, cifras, cab = self._medidas_tabla(self.t_vars)
        t = self.t_vars
        valor = cab("Valor")
        if self._previo_tablas is not None:
            valor = max(valor, self._previo_tablas[4][0][0]["anchos"][2])
        anchos_valor = (
            self._ancho_valor(it.text(), it.data(ROL_BOOLEANO_CONSOLA), cifras)
            for r in range(t.rowCount())
            if (it := t.item(r, 2)) is not None
        )
        valor = max(valor, max(anchos_valor, default=0))
        cel_et = self._ancho_celdas(t, 3, fm, 8)
        etapas = max(cab("Etapas"), min(cel_et, cab("Etapas") + 16))
        hay_mem = any((it := t.item(r, 1)) is not None and it.text() == "memorizada" for r in range(t.rowCount()))
        txt_modo = "memorizada" if hay_mem else "continua"
        modo = max(cab("Modo"), fm.horizontalAdvance(txt_modo) + 10)
        modo_corto = max(cab("Modo"), fm.horizontalAdvance("cont.") + 8, fm.horizontalAdvance("mem.") + 8)
        return [{"anchos": {1: modo, 2: valor, 3: etapas}, "modo_corto": False},
                {"anchos": {1: modo_corto, 2: valor, 3: etapas}, "modo_corto": True}]

    def _elegir_plan_vars(self, plan: dict[str, Any]) -> None:
        self.t_vars.itemDelegateForColumn(1).corto = plan["modo_corto"]

    def _planes_temp(self) -> list[dict[str, Any]]:
        """Reserva el ancho de los estados y de los tiempos que puede mostrar cada consigna."""
        self._asegurar_cabeceras_tablas()
        fm, cifras, cab = self._medidas_tabla(self.t_temp)
        t = self.t_temp
        lleva = cab("Lleva")
        for texto in self._textos_columna(t, 3):
            segundos = texto.removesuffix(" s").partition(",")[0]
            # «Lleva» (t_trunc) puede mostrar dos decimales aunque la consigna sea entera.
            lleva = max(lleva, cifras.horizontalAdvance(f"{segundos},00 s") + 8)
        consigna = max(cab("Consigna"), self._ancho_celdas(t, 3, cifras, 8))
        estado = max(cab("Estado"), max(fm.horizontalAdvance(txt) for txt, _ in _ESTADOS_TEMP.values()) + 8)
        return [{"anchos": {1: estado, 2: lleva, 3: consigna}, "corto": False}]

    def _elegir_plan_temp(self, plan: dict[str, Any]) -> None:
        self.t_temp.itemDelegateForColumn(1).corto = plan["corto"]

    def _detallar(self, texto: str) -> None:
        """La línea de detalle de la barra de estado: el nombre entero de lo que tiene el foco o está elegido (vacía, se esconde)."""
        if self.l_detalle.text() != texto:
            self.l_detalle.setText(texto)
        self.l_detalle.setVisible(bool(texto))

    @staticmethod
    def _detalle_entrada(b: _BotonEntrada) -> str:
        return f"{b.nombre_completo()} = {b.text().rpartition(' = ')[2]} · entrada"

    @staticmethod
    def _detalle_fila(tabla: QTableWidget, fila: int) -> str:
        if not 0 <= fila < tabla.rowCount():
            return ""
        partes = (str(tabla.item(fila, c).data(Qt.ItemDataRole.UserRole) or tabla.item(fila, c).text())
                  for c in range(tabla.columnCount()) if tabla.item(fila, c) is not None)
        return " · ".join(p for p in partes if p)  # (un campo vacío no deja un « · » colgando al final)

    def _sobre_entrada(self, b: _BotonEntrada, dentro: bool) -> None:
        """El puntero entra en una entrada de la simulación o sale de ella: la línea de detalle dice su nombre entero."""
        self._bajo_raton = b if dentro else (None if self._bajo_raton is b else self._bajo_raton)
        self._detalle_del_foco()

    def _sobre_fila(self, tabla: QTableWidget | None, fila: int) -> None:
        """El puntero está sobre una fila de las tablas de estado (o fuera de ellas: `fila` < 0)."""
        self._bajo_raton = (tabla, fila) if tabla is not None and fila >= 0 else None
        self._detalle_del_foco()

    def _detalle_del_foco(self, *_args: Any) -> None:
        """La línea de detalle de la barra de estado dice el nombre entero de lo que se señala o se ha elegido, sin teclado y sin esperar a la
        ayuda emergente: lo que tiene el puntero encima (una entrada de la simulación, una fila de las tablas de estado) y, si no hay
        puntero encima, lo que tiene el foco (una entrada, la fila elegida de una tabla, la de variables). Sin nada de eso, se esconde."""
        f = QApplication.focusWidget()
        texto = ""
        try:
            r = self._bajo_raton
            if isinstance(r, _BotonEntrada):
                texto = self._detalle_entrada(r)
            elif isinstance(r, tuple):
                texto = self._detalle_fila(*r)
            elif isinstance(f, _BotonEntrada):
                texto = self._detalle_entrada(f)
            elif isinstance(f, QTableWidget) and f in (self.t_vars, self.t_temp):
                texto = self._detalle_fila(f, f.currentRow())
            elif f is self.variables.tabla and self.variables.tabla.currentRow() >= 0:
                self.variables._detallar(self.variables.tabla.currentRow())
                return
        except RuntimeError:  # la entrada o la tabla ya no existen (se rehicieron)
            self._bajo_raton = None
        self._detallar(texto)

    def _poner_reloj(self, texto: str) -> None:
        """El texto del reloj de la barra de estado («τ = 12,5 s · próximo vencimiento: 15 s»). Crece con el tiempo y la barra de
        estado reparte su ancho una vez por cambio: el reloj se queda con el ancho de lo más largo que ha escrito, para que
        no pierda ningún carácter (ni «1 s» en «próximo vencimiento: 3 s») ni la barra se mueva en cada tic."""
        if self.l_reloj.text() != texto:
            self.l_reloj.setText(texto)
        self.l_reloj.ensurePolished()  # (con la letra de su hoja de estilo, no la de la plataforma)
        ancho = self.l_reloj.fontMetrics().horizontalAdvance(texto) + 2 * self.l_reloj.margin() + 8
        if ancho > self._ancho_reloj:
            self._ancho_reloj = ancho
            self.l_reloj.setMinimumWidth(ancho)
            self.statusBar().updateGeometry()
            self.statusBar().layout().activate()

    def _no_simulable(self) -> None:
        lineas = self.edicion.resumen(self.edicion.diagnosticos())
        avisar(self, "El GRAFCET no compila", "El GRAFCET no compila, no se puede simular todavía:\n\n"
               + "\n".join(f"• {x}" for x in lineas[:8]) + ("\n…" if len(lineas) > 8 else ""))
        # cada elemento con un error parpadea en naranja (después del aviso, que lo tapa) y se lleva a la vista
        self.edicion.parpadear(sorted(self.edicion.marcados_de(self.edicion.diagnosticos())))

    def _limpiar_aviso_campo(self, var: str | None = None) -> None:
        avisos = getattr(self, "avisos_campos", {})
        objetivos = [avisos[var]] if (var is not None and var in avisos) else list(avisos.values())
        oculto_algo = False
        for lbl in objetivos:
            if lbl.text() or not lbl.isHidden():
                lbl.setText("")
                lbl.setToolTip("")
                lbl.setVisible(False)
                oculto_algo = True
        if oculto_algo:
            self._alto_entradas()

    # -- acciones de simulación -------------------------------------------------------------------
    def _act(self, op: str, **body: Any) -> None:
        if self.modbus.activo:
            self.aviso.setText("Con E/S externas usa Simular/Detener; desconecta para depurar manualmente")
            self.aviso.setVisible(True)
            return
        if self.v is None:
            return
        var = body.get("var") if op == "valor" else None
        try:
            self.v.act(op, body)
            self.aviso.setText("")
            self.aviso.setVisible(False)
            if var is not None:
                self._limpiar_aviso_campo(var)
        except ERRORES as exc:
            crudo = str(exc)
            limpio = sin_codigos(crudo)
            avisos = getattr(self, "avisos_campos", {})
            if var is not None and var in avisos:
                lbl = avisos[var]
                lbl.setText(limpio)
                lbl.setToolTip(f"Referencia técnica: {crudo}" if crudo != limpio else "")
                lbl.setVisible(True)
                self.aviso.setText("")
                self.aviso.setVisible(False)
                self._alto_entradas()
            else:
                self.aviso.setText(f"No disponible: {limpio}")
                self.aviso.setVisible(True)
        self.refrescar()

    def _limpiar_entradas(self) -> None:
        while self.rejilla.count():
            w = self.rejilla.takeAt(0).widget()
            if w is not None:
                w.hide()  # hasta que se borre, no se ve (si no, asoma tras los nuevos al cambiar la disposición)
                w.setParent(None)
                w.deleteLater()
        self.botones, self.campos, self.avisos_campos = {}, {}, {}
        self.rejilla.setHorizontalSpacing(estilo.E1)
        self.rejilla.setVerticalSpacing(estilo.E1)
        self._bajo_raton = None

    def _entradas(self) -> None:
        self._limpiar_entradas()
        if hasattr(self, "l_ayuda_entradas"):
            self.l_ayuda_entradas.setText("Clic: pulsar · Ctrl+clic: enclavar · Clic derecho: tipo")
            self.l_ayuda_entradas.setToolTip("Clic: pulsar · Ctrl+clic: enclavar · Clic derecho: tipo")
        self._asegurar_cabeceras_tablas()
        numeric = self.v.model.get("numericInputs", {})
        fila = 0
        for var in self.v.model["inputs"]:
            if var in numeric:
                etiqueta = QLabel(f"<b>{html.escape(self.nombre(var))}</b> =")
                etiqueta.setWordWrap(True)
                self.rejilla.addWidget(etiqueta, fila, 0, 1, 4)
                fila += 1
                campo = QLineEdit()
                campo.setPlaceholderText("valor" + (" entero" if numeric[var] == "int" else ""))
                campo.returnPressed.connect(lambda v=var: self._valor(v))
                campo.textEdited.connect(lambda _txt="", v=var: self._limpiar_aviso_campo(v))
                self.rejilla.addWidget(campo, fila, 0, 1, 3)
                b = QPushButton("Aplicar")
                b.clicked.connect(lambda _=False, v=var: self._valor(v))
                self.rejilla.addWidget(b, fila, 3)
                self.campos[var] = campo
                self.botones[var] = b
                fila += 1
                aviso_campo = QLabel()
                aviso_campo.setWordWrap(True)
                aviso_campo.setStyleSheet(f"color: {estilo.ERROR}; font-size: {max(11, estilo.T_PEQUENA - 1)}px;")
                aviso_campo.setVisible(False)
                self.rejilla.addWidget(aviso_campo, fila, 0, 1, 4)
                self.avisos_campos[var] = aviso_campo
                fila += 1
                continue
            b = _BotonEntradaPastilla()
            b.interruptor = self._tipos_entrada.get((self._proyecto, var), False)
            b.nc = self._entradas_nc.get((self._proyecto,var),False)
            self._ayuda_entrada(b)
            b.pressed.connect(lambda v=var, b=b: self._entrada_presionada(v, b))
            b.released.connect(lambda v=var, b=b: self._entrada_soltada(v, b))
            b.clicked.connect(lambda _=False, v=var, b=b: b.interruptor and self._act("entrada", var=v))
            b.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            b.customContextMenuRequested.connect(lambda p, v=var, b=b: self._menu_entrada(v, b, p))
            b.sobre.connect(lambda on, b=b: self._sobre_entrada(b, on))
            self.rejilla.addWidget(b, fila, 0, 1, 4)
            self.botones[var] = b
            fila += 1
        self._bajo_raton = None  # (los botones de antes se borran)
        contexto = ContextoNombres([self.nombre(v) for v, b in self.botones.items() if isinstance(b, _BotonEntrada)])
        for b in self.botones.values():
            if isinstance(b, _BotonEntrada):
                b.contexto = contexto
        if not self.v.model["inputs"]:
            self.rejilla.addWidget(QLabel("Sin entradas"), 0, 0)
        self._reflujo_entradas()
        self._densidad_lateral()
        QTimer.singleShot(0, self, self._reflujo_entradas)  # (otra vez con la hoja de estilo ya aplicada: la letra puede medir distinto)
        if hasattr(self, "pestanas") and hasattr(self, "props"):
            self._orden_tab()

    def _reflujo_entradas(self) -> None:
        """Con poca altura (un cuarto de pantalla) las entradas booleanas van de dos en dos: así caben también las tablas."""
        botones = [self.rejilla.itemAt(i).widget() for i in range(self.rejilla.count())]
        if not botones or not all(isinstance(b, _BotonEntrada) for b in botones):
            return
        por_fila = 2 if self._compacto[1] else 1
        if por_fila == 2:  # de dos en dos solo si los nombres caben enteros en media fila (si no, uno por fila y la tabla se desplaza)
            mitad = (self.ancho_derecho - 2 * estilo.E1 - estilo.ANCHO_BARRA - estilo.E1) // 2
            if any(b.ancho_natural(f"{self.nombre(v)} = 0") > mitad for v, b in self.botones.items() if isinstance(b, _BotonEntrada)):
                por_fila = 1
        for b in botones:
            self.rejilla.removeWidget(b)
        for i, b in enumerate(botones):
            self.rejilla.addWidget(b, i // por_fila, (i % por_fila) * (4 // por_fila), 1, 4 // por_fila)
        self._alto_entradas()

    def _densidad_lateral(self) -> None:
        """En un cuarto de pantalla el panel de simulación gana alto reduciendo el margen inferior entre bloques."""
        bajo = self._compacto[1]
        for caja in getattr(self, "_cajas_lado", []):
            caja.layout().setContentsMargins(0, 0, 0, 0 if bajo else estilo.E1)

    @staticmethod
    def _ayuda_entrada(b: _BotonEntrada) -> None:
        b.ayuda_base = (("NC: reposo 1, accionado 0 · " if b.nc else "NA: reposo 0, accionado 1 · ") + ("Interruptor: clic para conmutar · Botón derecho: cambiar tipo" if b.interruptor else
                     "Pulsador momentáneo: presionar invierte el reposo, soltar lo restaura · Ctrl+clic: enclavar mientras se mantiene Ctrl (otro clic libera) · Botón derecho: cambiar tipo"))
        b.setToolTip(b.ayuda_base)

    def _cambiar_tipo_entrada(self, var: str, interruptor: bool) -> None:
        self._tipos_entrada[self._proyecto, var] = interruptor
        b = self.botones[var]
        b.interruptor, b.enclavado, b.liberar = interruptor, False, False
        self._ayuda_entrada(b)
        b.indicar(b.isChecked())

    def _menu_entrada(self, var: str, b: _BotonEntrada, punto: Any) -> None:
        if self.modbus.activo:
            return
        menu = MenuGrafcet(b)
        for tipo, texto in ((True, "Convertir en interruptor"), (False, "Convertir en pulsador")):
            a = menu.addAction(texto, lambda _=False, tipo=tipo: self._cambiar_tipo_entrada(var, tipo))
            a.setEnabled(tipo != b.interruptor)
        menu.addSeparator()
        menu.agregar_grupo_exclusivo([
            (texto, lambda _=False, nc=nc: self._cambiar_contacto(var, nc), b.nc == nc)
            for nc, texto in ((False, "Normalmente abierto (NA)"), (True, "Normalmente cerrado (NC)"))
        ])
        menu.exec(b.mapToGlobal(punto))

    def _cambiar_contacto(self,var,nc):
        self._entradas_nc[self._proyecto,var]=nc
        b=self.botones[var];b.nc=nc;b.enclavado=b.liberar=False
        self._ayuda_entrada(b);self._fijar_entrada(var,nc)

    def _fijar_entrada(self, var: str, valor: bool) -> None:
        if self.modo == "simular" and not self.modbus.activo and self.v is not None:
            if self.v.state().get("values", {}).get(var) is not valor:
                self._act("entrada", var=var)

    def _entrada_presionada(self, var: str, b: _BotonEntrada) -> None:
        if self.modbus.activo:
            self._act("entrada", var=var)
            return
        if b.interruptor:
            return  # como antes, el interruptor conmuta con clicked, al completar el clic
        elif b.enclavado:
            b.enclavado, b.liberar = False, False
            self._fijar_entrada(var, b.nc)
        else:
            b.enclavado, b.liberar = b.control, not b.control
            self._fijar_entrada(var, not b.nc)

    def _soltar_enclavados(self) -> None:
        for var, b in list(self.botones.items()):
            if isinstance(b, _BotonEntrada) and b.enclavado and not b.interruptor:
                b.enclavado, b.liberar = False, False
                self._fijar_entrada(var, b.nc)

    def _entrada_soltada(self, var: str, b: _BotonEntrada) -> None:
        if b.liberar:
            b.liberar = False
            self._fijar_entrada(var, b.nc)
        b.control = False
        self.refrescar()

    def nombre(self, ident: str) -> str:
        """Nombre visible de una variable, etapa, parcial o transición (los ID internos no se muestran)."""
        return self.v.model.get("names", {}).get(ident, ident) if self.v else ident

    def _valor(self, var: str) -> None:
        self._act("valor", var=var, texto=self.campos[var].text())

    def _opciones(self, options: dict[str, str]) -> None:
        self.options = normalize_options(options)  # cambia el perfil efectivo: ejecución nueva
        play = self.a_ejecutar.isChecked()
        if self.edicion is not None:
            self.fuente = {"tipo": "editor"}
        self._cargar()
        if play:
            self.a_ejecutar.setChecked(True)

    def _marcar_play(self, on: bool) -> None:
        """Pone el aspecto del control de ejecución (marca, texto e icono) sin provocar la transición."""
        self.a_ejecutar.blockSignals(True)
        self.a_ejecutar.setChecked(on)
        self.a_ejecutar.blockSignals(False)
        self.a_ejecutar.setText("Detener" if on else "Simular")
        self.a_ejecutar.setIcon(_icono_barra("stop" if on else "play", estilo.BLANCO))
        self._centrar_play(on)

    def _centrar_play(self, on: bool) -> None:
        """El botón mide siempre lo del más ancho de sus dos estados y su contenido (icono y texto) se pinta pegado a la izquierda: lo que sobra en el
        estado más corto se reparte como relleno a los dos lados, para que quede centrado (con foco también: allí el borde es dos puntos más grueso)."""
        boton = self.tb_sim.widgetForAction(self.a_ejecutar) if hasattr(self, "tb_sim") else None
        relleno = getattr(self, "_relleno_play", {}).get(on)
        if boton is None or relleno is None:
            return
        izq, der = relleno
        boton.setStyleSheet(f"QToolButton#botonPlay {{ padding: 0 {der}px 0 {izq}px; }}"
                            f"QToolButton#botonPlay[tecl=\"true\"]:focus {{ padding: 0 {max(0, der - 2)}px 0 {max(0, izq - 2)}px; }}")

    def _ejecutar(self, on: bool) -> None:
        """Play (on) o Pausa: el único control de ejecución. Play compila lo editado y arranca siempre una sesión nueva desde
        la situación inicial; Pausa detiene la evolución, vuelve a editar y deja todo a 0 hasta el siguiente Play: sin etapas
        activas ni temporizadores y, con E/S externas, todas las salidas asignadas a 0. La conexión Modbus no se cierra:
        Pausa conserva TCP y sigue observando las entradas, y Play vincula la sesión nueva al TCP existente."""
        if self._transicion_ui:
            return
        era_origen = self.diagrama._origen
        vp_antes = self.diagrama.viewport().size()
        en_vp_antes = (
            self.diagrama.mapFromScene(self.diagrama._contenido).boundingRect()
            if self.diagrama._contenido is not None else None
        )
        vp_rect_antes = self.diagrama.viewport().rect()
        contenido_dentro_antes = bool(
            en_vp_antes is not None and self.diagrama.isVisible() and vp_rect_antes.contains(en_vp_antes)
        )
        contenido_vis_antes = bool(
            en_vp_antes is not None and self.diagrama.isVisible() and vp_rect_antes.intersects(en_vp_antes)
        )
        self._encuadre_modo = self.diagrama.guardar_encuadre()
        self._generacion_encuadre = getattr(self, "_generacion_encuadre", 0) + 1
        generacion = self._generacion_encuadre
        self._transicion_ui = True
        try:
            venia_de_play = self.modo == "simular"
            if on and not self._preparar_sesion():
                on = False  # no arranca (no compila, inestable, mapa de E/S inválido…): sigue en Pausa
            self.modo = "simular" if on else "editar"
            self._marcar_play(on)
            if not getattr(self, "_conservar_vista_al_parar", False):
                self._mostrar_pagina(False)
            if not on:
                with self.candado:
                    self.modbus.pausar()
                if self.edicion is None:
                    self._establecer_edicion(self._edicion_desde_fuente() if self.v else Edicion.nuevo())
            self._poner_modo()
            if not on and venia_de_play:
                self._sin_estado()
                self.refrescar()  # las tablas dejan de enseñar la sesión anterior y las entradas se deshabilitan
            if on:
                self.refrescar()
            with self.candado:
                if self.modbus.activo:
                    self.modbus.solicitar_ejecucion(on)
                self.ciclo.pedir_ejecucion(on)  # lo que hace el ciclo con el motor lo decide esto, en un solo sitio (E7)
            if self.modbus.activo:
                if self.ciclo.vivo:
                    self.ciclo.despertar()  # Play/Stop no esperan al sondeo configurado.
                else:
                    self._proxima_lectura.start(1)
            if on or self.modbus.activo:  # con la conexión viva el temporizador sigue en Pausa: observa las entradas
                self._iniciar_reloj()
                self.rt.start()
            else:
                self.rt.stop()
        finally:
            estado = self._encuadre_modo
            self._encuadre_modo = None
            self.diagrama.restaurar_encuadre(estado)
            def aplicar_encuadre_sim() -> None:
                if not on:
                    return
                vp_ahora = self.diagrama.viewport().size()
                encogido = vp_ahora.width() < vp_antes.width() or vp_ahora.height() < vp_antes.height()
                if era_origen or contenido_vis_antes:
                    with self.candado:
                        activas = self.v.state().get("situation") if self.v and self.v.s is not None else None
                    self.diagrama.asegurar_encuadre_simulacion(
                        activas=activas,
                        permitir_activas=era_origen or (contenido_vis_antes and encogido),
                    )
            aplicar_encuadre_sim()
            def restaurar():
                if self._generacion_encuadre == generacion:
                    self.diagrama.restaurar_encuadre(estado)
                    aplicar_encuadre_sim()
            QTimer.singleShot(0, self.diagrama, restaurar)
            self._transicion_ui = False

    def _vigilar_motor(self) -> bool:
        """En Play, si el motor deja de estar en situación estable (inestable o detenido por un diagnóstico): se para, pasa a
        Pausa/edición y se cuenta por qué. Devuelve si ha parado."""
        with self.candado:  # (E7: con el candado el motor no está a medio ciclo: su estado es el de después de aplicar la muestra, no «ejecutando»)
            s = self.v.s if self.v else None
            if s is None or s.status == "pausada-estable":
                return False
        self._avisar_motor(self.v)
        self.a_ejecutar.setChecked(False)
        return True

    def _diag_llano(self, d: dict[str, Any] | None, vista: Vista | None = None) -> dict[str, Any] | None:
        """El diagnóstico de la sesión con su texto en lenguaje llano cuando hace falta el modelo para nombrar los elementos (hoy, las
        coincidencias de lote y vencimiento: sus transiciones o acciones por su etiqueta y no por sus claves)."""
        vista = vista or self.v
        if d is None or vista is None:
            return d
        llano = vencimientos_en_palabras(d, vista.doc, vista.names)
        return d if llano is None else {**d, "message": llano[0], "correction": llano[1]}

    def _avisar_motor(self, vista: Vista, al_arrancar: bool = False) -> None:
        """El motor no ha quedado en situación estable. Inestable (D-LIM-EVOL: no la alcanza dentro de su límite de
        evoluciones): aviso modal, una sola vez por episodio. Otro diagnóstico: mensaje en la barra de estado (o aviso, si
        era al arrancar). Con Modbus vivo, lo que ya se estuviera controlando pasa a estado seguro (cero) sin cerrar la
        conexión. Los detalles se quedan entre los diagnósticos del panel de edición."""
        with self.candado:  # (E7: lo que se lee del motor para contar el aviso, con el candado)
            d = self._diag_llano(vista._diag(vista.s.diagnostics[-1]), vista) if vista.s.diagnostics else None  # con nombres, no ID internos
            evoluciones = [r for r in vista.s.trace.records if r["kind"] == "evolucion"]
        inestable = d is not None and d["code"] == "D-LIM-EVOL"
        m = self.modbus
        if m.activo and (inestable or not al_arrancar) and (m.adaptador.sesion is not None or m.escritos):
            with self.candado:
                m.pausar(diagnostico=True)
        motivos = motivo_parada(d["code"], d["message"], evoluciones, vista.names) if d else []
        self._avisos_ejecucion = motivos
        if motivos:
            self._armar_avisos(True)
        if inestable:
            if self._aviso_inestable_sesion is not vista.s:
                self._aviso_inestable_sesion = vista.s
                self._avisar_inestable(motivos[-1][0] if motivos else "")
        elif al_arrancar:
            avisar(self, TITULO, "No se puede ejecutar: revisa los diagnósticos del GRAFCET."
                   + (f"\n\n{amable(d['message'], d['code'])}" if d else ""))
        else:
            texto = motivos[0][0] if motivos else "Simulación detenida."
            self.statusBar().showMessage(f"{texto} Consulta el motivo en la lista de diagnósticos.", 12000)

    def _avisar_inestable(self, causa: str = "") -> None:
        """Ventana modal con un solo botón; no abre un bucle de eventos propio (se llama desde el temporizador). `causa` es
        la frase que nombra las transiciones que se repiten."""
        texto = "Simulación detenida: el grafcet no alcanza una situación estable." + (f"\n\n{causa}" if causa else "")
        cuadro = _DialogoAvisoInestable(texto, self)
        cuadro.setModal(True)
        cuadro.finished.connect(lambda _=0: setattr(self, "_popup_inestable", None))
        self._popup_inestable = cuadro
        cuadro.open()

    def _iniciar_reloj(self):
        self.reloj.start()
        self._marca_reloj_ns = self._resto_reloj_ns = 0

    def _tick(self) -> None:
        if self.modbus.activo or self.ciclo.vivo:  # (con el hilo de control vivo, la pantalla atiende también el último aviso: error o fin de la conexión)
            self._atender_conexion()
            return
        marca = self.reloj.nsecsElapsed() if self.reloj.isValid() else 0
        us, self._resto_reloj_ns = divmod(max(0, marca - self._marca_reloj_ns) + self._resto_reloj_ns, 1000)
        self._marca_reloj_ns = marca
        if not self.a_ejecutar.isChecked():  # Pausa sin conexión: el reloj no tiene nada que avanzar
            self.rt.stop()
            self.rt.setInterval(TICK_MS)
            return
        if self.v is None or self.v.s is None:
            self.a_ejecutar.setChecked(False)
            return
        if not self._vigilar_motor():
            self._act("avanzar", us=us)

    def _atender_conexion(self) -> None:
        """Con conexión (E7): el ciclo de E/S lo lleva el hilo de control (`conexion.ciclo`); la pantalla solo atiende sus novedades: si el motor se ha parado
        o la conexión se ha caído pasa a Pausa y lo cuenta, refresca (como mucho a 10 Hz) y, si la conexión ha terminado, para el hilo. Sin hilo de control
        vivo (nadie lo ha arrancado: p. ej. una prueba que usa el coordinador a mano) el ciclo se hace aquí, como siempre, con el candado."""
        m = self.modbus
        activo = m.activo  # se decide una vez, ANTES de refrescar: el refresco copia el estado después y es, como mínimo, igual de reciente. Si la conexión
        # ya había acabado, ese refresco pinta el estado final y se puede parar; si acaba mientras se refresca, el reloj sigue y el próximo `_tick` lo pinta.
        if not self.ciclo.vivo:
            self.ciclo.ciclo()
        self.ciclo.tomar_avisos()
        if self.a_ejecutar.isChecked():
            self._vigilar_motor()
            if m.estado in ("error", "desconectado", "diagnostico") or m.adaptador.sesion is None:
                self._parar_sin_cambiar_vista()
        if not self.ciclo.vivo:
            self._proxima_lectura.stop()
            if m.estado == "conectado" and not m.fallo_motor and m.futuro is None:
                espera = max(1, ceil((m.proxima - perf_counter()) * 1000))
                self._proxima_lectura.start(espera)
        self._refrescar_modbus()
        if not activo:
            self.ciclo.parar()  # (sin el candado: el hilo puede estar esperándolo)
            self.rt.setInterval(TICK_MS)
            self.rt.stop()

    def _fijar_ancho_boton_play(self) -> None:
        """El botón de Play mide lo del más ancho de sus dos estados (Play, Stop) y su contenido va centrado en los dos (`_centrar_play`). El ancho sale
        de medir cada estado sin relleno extra."""
        boton = self.tb_sim.widgetForAction(self.a_ejecutar)
        inicial = self.a_ejecutar.isChecked()
        self._relleno_play = {}
        boton.setStyleSheet("")
        contenido = {}
        anchos_hint = []
        for on in (False, True):
            self._marcar_play(on)
            sh = boton.sizeHint().width()
            anchos_hint.append(sh)
            contenido[on] = max(0, sh - 2 - 2 * 13)  # (el contenido: sin el borde ni el relleno de la hoja global)
        ancho = max(max(anchos_hint), max(contenido.values()) + 2 * 13 + 2, 96)
        self._relleno_play = {on: ((ancho - 2 - c) // 2, ancho - 2 - c - (ancho - 2 - c) // 2) for on, c in contenido.items()}
        boton.setFixedWidth(ancho)
        boton.resize(ancho, boton.height())
        if boton.isVisible():  # lo que se ve (el icono y las letras tienen márgenes propios): se afina para que la tinta quede centrada
            habilitada = self.a_ejecutar.isEnabled()
            self.a_ejecutar.setEnabled(True)
            for on in (False, True):
                self._marcar_play(on)
                img = boton.grab().toImage()
                blancos = [x for x in range(img.width()) if any(min(c.red(), c.green(), c.blue()) > 200 for c in (img.pixelColor(x, y) for y in range(img.height())))]
                if blancos:
                    mover = ((img.width() - 1 - blancos[-1]) - blancos[0]) // 2  # (lo que sobra a la derecha menos lo de la izquierda: hacia la derecha si es positivo)
                    izq, der = self._relleno_play[on]
                    self._relleno_play[on] = (max(0, izq + mover), max(0, der - mover))
            self.a_ejecutar.setEnabled(habilitada)
        self._marcar_play(inicial)

    # -- presentación del estado ----------------------------------------------------------------
    def refrescar(self) -> None:
        if self.a_ejecutar.isChecked() and self._vigilar_motor():
            return
        with self.candado:  # la foto del estado del motor, con el candado; se dibuja sin él (E7)
            M, S = self.v.model, self.v.state()
        simulando = self.modo == "simular"  # al editar, el dibujo, el estado y el título son los de la edición
        stable, rec = S["status"] == "pausada-estable", S["status"] == "pausada-recorrido"
        if simulando:
            label, color = ESTADOS.get(S["status"], (S["status"], "muted"))
            texto = "SIMULACIÓN" if stable else f"SIMULACIÓN · {label.upper()}"
            detalle = "" if stable else f", {label}"
            ayuda = f"Simulación en curso{detalle}. Detener detiene y vuelve a editar"
            self._poner_chip({"err": "error", "virt": "aviso"}.get(color, "simular"), texto, ayuda)
            self.ayuda.setText(M["help"]);self.ayuda.setToolTip(M["help"])
        self._diagnostico(S, rec)
        if simulando:
            estado_dibujo = S if "time" in S else {}
            # El reloj y la traza se muestran fuera del dibujo. Los temporizadores,
            # valores, colores e historial gráfico siguen formando parte de la huella.
            huella = {k: v for k, v in estado_dibujo.items()
                      if k not in ("time", "timeUs", "trace", "nextEvent", "nextEventUs")}
            # H5: se compara con lo que la vista tiene dibujado (lo registra `mostrar`, la llame quien la llame), no con lo último que pidió
            # este método: Navegacion.ir o el botón de dependencias también dibujan.
            previo = self.diagrama.dibujado
            if previo is None or previo[0] is not M or previo[1] != huella:
                self.diagrama.mostrar(M, estado_dibujo)
        values = S.get("values", {})
        for var, b in self.botones.items():
            b.setEnabled(stable)
            if var in self.campos:
                if not self.campos[var].hasFocus():
                    self.campos[var].setText(_formatear_valor_consola(values.get(var, "")))
                self.campos[var].setEnabled(stable)
                continue
            on = values.get(var) is True
            b.setChecked(on)
            if on == b.nc:
                b.enclavado = False
            b.indicar(on)
            b.setText(f"{self.nombre(var)} = {1 if on else 0}")
            estilo.poner(b, activa=on)  # relleno y borde de la hoja global; además, el icono (punto) y el «= 1» del texto
            if b.hasFocus() or self._bajo_raton is b:
                self._detalle_del_foco()  # (el «= 1» de la línea de detalle sigue al valor)
        if simulando:
            self._poner_reloj(f"τ = {t_trunc(S['timeUs']) if 'timeUs' in S else '—'}"
                              + (f" · próximo vencimiento: {S['nextEvent']}" if S.get("nextEvent") else ""))
        self._lecturas()
        self._variables(M, S)
        if hasattr(self, "l_cont_sim"):
            self.l_cont_sim.setText(str(len(M.get("inputs", ())) + self.t_vars.rowCount()))
        self._traza(S)
        if hasattr(self, "panel_es"):
            valores = dict(S.get("values", {}))
            valores.update({k: x["value"] for k, x in S.get("outputs", {}).items()})
            if self.modbus.activo:
                a = self.modbus.adaptador
                for senal in a.entradas:
                    if senal.variable in self.modbus.muestra:
                        raw = self.modbus.muestra[senal.variable]
                        if senal.formato != "BOOL":
                            from fractions import Fraction
                            raw = raw - 65536 if senal.formato == "INT16" and raw >= 32768 else raw
                            raw = Fraction(raw) / Fraction(senal.escala)
                        valores[senal.variable] = raw
                for senal in (*a.salidas, *getattr(a, "salidas_control", [])):  # en Pausa, las asignadas siguen mostrando su último valor escrito
                    if senal.variable in self.modbus.escritos:
                        raw = self.modbus.escritos[senal.variable]
                        if senal.formato != "BOOL":
                            from fractions import Fraction
                            raw = raw - 65536 if senal.formato == "INT16" and raw >= 32768 else raw
                            raw = Fraction(raw) / Fraction(senal.escala)
                        valores[senal.variable] = raw
                asignadas = self.panel_es.variables_asignadas()
                for vid in self.botones:
                    if vid in asignadas:
                        self.botones[vid].setEnabled(False)
                        if vid in self.campos:
                            self.campos[vid].setEnabled(False)
            self.panel_es.mostrar_valores(valores)

    def _diagnostico(self, S: dict[str, Any], rec: bool) -> None:
        e = html.escape
        if S["status"] == "no-compilable":
            items = "".join(f"<li>{e(amable(sin_codigos(d['message']), d['code']))}<br><i>{e(d.get('correction', ''))}</i></li>"
                            for d in S.get("diagnostics", []))
            self.diag.setText(f"<b>El programa no puede compilarse</b><ul>{items}</ul>Corrige el modelo; no se ejecuta "
                              "nada hasta entonces.")
            self.diag.show()
            return
        ds = [d for d in S.get("diagnostics", []) if S["status"] == "error" or rec][-1:]
        if not ds:
            self.diag.hide()
            return
        d, blk = self._diag_llano(ds[0]), S.get("blocked")
        text = (f"<p>{e(amable(sin_codigos(d['message']), d['code']))}</p>"
                f"<p><i>{e(d.get('correction', ''))}</i></p>")
        if blk:
            text += (f"<p>El recorrido está determinado hasta las etapas {{{e(', '.join(self.nombre(i) for i in blk['reached']))}}}"
                     + (f"; el elemento en cuestión es <b>{e(self.nombre(blk['element']))}</b>" if blk.get("element") else "")
                     + ". Lo que ocurra después depende de una cuestión abierta, así que el lote se rechaza entero.</p>")
        if S["status"] == "error":
            text += ("<p>El motor no aproxima: conserva la última situación estable"
                     + (f" {{{e(', '.join(self.nombre(i) for i in blk['lastStable']))}}}, que <b>no</b> es el resultado del lote" if blk else "")
                     + ". Pulsa «Reiniciar» (Ctrl+R) para seguir.</p>")
        else:
            text += "<p>Queda un contexto pendiente: puede completarse evolución a evolución.</p>"
        self.diag.setText(text)
        self.diag.show()

    def _lecturas(self) -> None:
        """Aviso discreto, en la barra de estado, cuando alguna lectura difiere de la decidida por el responsable."""
        changed = [q for q, v in self.options.items() if q in SEMANTIC_OPTIONS and v != SEMANTIC_OPTIONS[q]["default"]]
        self.l_lect.setText("Ajustes de simulación no habituales · " if changed else "")
        self.l_lect.setToolTip("El documento usa ajustes de simulación distintos de los habituales"
                               if changed else "")

    @staticmethod
    def _accion_a_etapa(M: dict[str, Any]) -> dict[str, str]:
        """Mapa `id_accion -> etiqueta X` de la etapa a la que pertenece (cuando se puede derivar)."""
        mapa: dict[str, str] = {}
        for s in M.get("steps", []):
            et = x_etapa(str(s.get("label") or s.get("id") or ""))
            for a in s.get("actions", []):
                aid = a.get("id")
                if aid and et:
                    mapa[aid] = et
        return mapa

    @staticmethod
    def _orden_vars(M: dict[str, Any], S: dict[str, Any], nombre: Callable[[str], str] | None = None
                    ) -> tuple[list[tuple[str, dict[str, Any]]], list[tuple[str, Any]]]:
        """Orden determinista para «Salidas y variables»: primero salidas continuas, luego memorias, por nombre visible."""
        if nombre is None:
            nombres = M.get("names", {})
            nombre = lambda ident: str(nombres.get(ident, ident))
        outs = S.get("outputs") or {}
        vals = S.get("values") or {}
        entradas = set(M.get("inputs") or ())
        salidas = sorted(outs.items(), key=lambda par: (nombre(par[0]).casefold(), nombre(par[0]), par[0]))
        memorias = sorted(
            ((k, v) for k, v in vals.items() if k not in entradas and k not in outs),
            key=lambda par: (nombre(par[0]).casefold(), nombre(par[0]), par[0]),
        )
        return salidas, memorias

    @staticmethod
    def _filas_y_meta(M: dict[str, Any], S: dict[str, Any], nombre: Callable[[str], str],
                      etapa_de: dict[str, str] | None = None
                      ) -> tuple[list[tuple[str, ...]], list[tuple[str, ...]], list[tuple[str, bool]]]:
        """Las filas de «Salidas y variables» y de «Temporizadores» más los metadatos visuales de filas en un solo recorrido."""
        if etapa_de is None:
            etapa_de = Simulacion._accion_a_etapa(M)
        salidas, memorias = Simulacion._orden_vars(M, S, nombre)
        rows = []
        meta: list[tuple[str, bool]] = []
        for k, o in salidas:
            etapas = list(dict.fromkeys(etapa_de.get(c, nombre(c)) for c in o["contributors"]))
            rows.append((nombre(k), "salida continua", "1" if o["value"] else "0",
                         ", ".join(etapas) if etapas else "—", "ok" if o["value"] else "muted"))
            meta.append(("output", True))
        for k, v in memorias:
            es_bool = isinstance(v, bool)
            val_txt = ("1" if v else "0") if es_bool else _formatear_valor_consola(v)
            color = ("ok" if v else "muted") if es_bool else "text"
            rows.append((nombre(k), "memorizada", val_txt, "—", color))
            meta.append(("internal", es_bool))
        temp = S.get("temporal") or {}
        filas_t = []
        for _tid, t in sorted(temp.items(), key=lambda par: (str(par[1]["where"]).casefold(), str(par[1]["where"]), par[0])):
            estado_txt, estado_col = _ESTADOS_TEMP.get(t["estado"], (t["estado"], "muted"))
            filas_t.append((t["where"], estado_txt, t["lleva"], t["preset"], estado_col))
        return rows, filas_t, meta

    @staticmethod
    def _filas_tablas(M: dict[str, Any], S: dict[str, Any], nombre: Callable[[str], str],
                      etapa_de: dict[str, str] | None = None) -> tuple[list[tuple[str, ...]], list[tuple[str, ...]]]:
        """Las filas de «Salidas y variables» y de «Temporizadores» que da el estado (cada una acaba en el nombre del color de su celda)."""
        rows, filas_t, _ = Simulacion._filas_y_meta(M, S, nombre, etapa_de)
        return rows, filas_t

    @staticmethod
    def _meta_vars(M: dict[str, Any], S: dict[str, Any], nombre: Callable[[str], str] | None = None) -> list[tuple[str, bool]]:
        """Metadatos visuales `(papel, es_booleana)` por fila ordenada de «Salidas y variables»."""
        salidas, memorias = Simulacion._orden_vars(M, S, nombre)
        meta: list[tuple[str, bool]] = [("output", True) for _ in salidas]
        meta.extend(("internal", isinstance(v, bool)) for _k, v in memorias)
        return meta

    def _ajustar_minimo_tabla(self, reparto: Any, delegado: Any, titulo_col0: str,
                              planes: list[dict[str, Any]] | None = None) -> None:
        """Ajusta el ancho mínimo de la columna de nombre a lo que miden sus textos (≤ 96 px) sin recortar cabeceras."""
        tabla = reparto.tabla
        fm = QFontMetrics(tabla.font())
        cab0 = self._medidas_tabla(tabla)[2](titulo_col0)
        if tabla.rowCount() == 0:
            reparto.minimo = max(NOMBRE_MIN_TABLA, cab0)
        else:
            ideal_1 = delegado.ancho_para(1, fm) + 4
            reparto.minimo = min(NOMBRE_MIN_TABLA, max(cab0, ideal_1))
        vp_w = tabla.viewport().width()
        if planes is None:
            planes = reparto.planes()
        fijo_min = sum(planes[-1]["anchos"].values()) if planes else 0
        tope_apretado = max(cab0, vp_w - fijo_min) if vp_w >= 40 else reparto.minimo
        reparto.minimo_apretado = min(max(cab0, reparto.minimo - 12), tope_apretado)

    def _asentar_panel_simulacion(self) -> None:
        """Activa los diseños del panel derecho para que `scroll` actualice su barra y el ancho útil sin desfase."""
        for caja in self._cajas_lado:
            lay = caja.layout()
            if lay is not None:
                lay.activate()
        self.lado.activate()
        der = self.scroll.widget()
        if der is not None:
            QApplication.sendEvent(der, QEvent(QEvent.Type.LayoutRequest))

    def _clave_tablas(self) -> tuple[Any, ...]:
        """De lo que, además de las filas, depende el aspecto de las tablas: su ancho y su letra (el reparto de columnas y el alto de las filas)."""
        return (self.t_vars.viewport().width(), self.t_temp.viewport().width(), self.t_vars.font().key(), self.t_temp.font().key(),
                self._escala)

    def _mapa_etapas(self, M: dict[str, Any]) -> dict[str, str]:
        pasos = M.get("steps", ())
        n_pasos = len(pasos)
        cache = getattr(self, "_cache_accion_etapa", None)
        if cache is not None and cache[0] is M and cache[1] == n_pasos:
            return cache[2]
        mapa = Simulacion._accion_a_etapa(M)
        self._cache_accion_etapa = (M, n_pasos, mapa)
        return mapa

    def _filas_afectadas_vars(
        self,
        ahora: list[tuple[str, ...]],
        meta: list[tuple[str, bool]] | None,
        cambiadas: list[int],
        anchos_antes: tuple[int, ...],
        anchos_ahora: tuple[int, ...],
        cambio_ctx: bool,
    ) -> set[int]:
        medir = set(cambiadas)
        fm = QFontMetrics(self.t_vars.font())
        del0, del3 = self._del_vars
        if anchos_antes[0] != anchos_ahora[0]:
            m0 = del0._margen()
            for r, fila in enumerate(ahora):
                if r in medir:
                    continue
                extra = del0.MARGEN_BARRA if (meta and r < len(meta) and meta[r][0]) else 0
                u_antes = max(24, anchos_antes[0] - extra - m0)
                u_ahora = max(24, anchos_ahora[0] - extra - m0)
                if u_antes != u_ahora:
                    l_antes = len(del0.contexto.lineas(fila[0], fm, u_antes, del0.max_lineas))
                    l_ahora = len(del0.contexto.lineas(fila[0], fm, u_ahora, del0.max_lineas))
                    if l_antes != l_ahora:
                        medir.add(r)
        if anchos_antes[3] != anchos_ahora[3]:
            m3 = del3._margen()
            u3_antes = max(24, anchos_antes[3] - m3)
            u3_ahora = max(24, anchos_ahora[3] - m3)
            afectados: set[str] = set()
            for texto in {fila[3] for fila in ahora}:
                l_antes = len(partir_nombre(texto, fm, u3_antes))
                l_ahora = len(partir_nombre(texto, fm, u3_ahora))
                if l_antes != l_ahora or (cambio_ctx and (l_antes > del3.max_lineas or l_ahora > del3.max_lineas)):
                    afectados.add(texto)
            if afectados:
                medir.update(r for r, fila in enumerate(ahora) if fila[3] in afectados)
        elif cambio_ctx:
            medir.update(del3.filas_con_posible_elision(self.t_vars, ahora, 3))
        return medir

    def _aplicar_reparto_incremental(
        self,
        reparto: Any,
        t: QTableWidget,
        planes_ahora: list[dict[str, Any]],
        delegado: Any,
        titulo: str,
        ahora: list[tuple[str, ...]],
        meta: list[tuple[str, bool]] | None,
        cambiadas: list[int],
        cambio_ctx: bool,
    ) -> None:
        plan_antes = reparto.plan
        anchos_antes = tuple(t.columnWidth(c) for c in range(t.columnCount()))
        ocultas_antes = tuple(t.isColumnHidden(c) for c in range(t.columnCount()))
        self._ajustar_minimo_tabla(reparto, delegado, titulo, planes_ahora)
        plan_ahora = reparto.aplicar(planes_ahora, ejecutar_despues=False)
        if plan_ahora is None:
            return
        anchos_ahora = tuple(t.columnWidth(c) for c in range(t.columnCount()))
        ocultas_ahora = tuple(t.isColumnHidden(c) for c in range(t.columnCount()))
        selectivo = (
            t is self.t_vars
            and plan_antes is not None
            and ocultas_antes == ocultas_ahora
            and anchos_antes[1] == anchos_ahora[1]
            and anchos_antes[2] == anchos_ahora[2]
            and plan_antes.get("modo_corto") == plan_ahora.get("modo_corto")
        )
        if selectivo:
            medir = self._filas_afectadas_vars(
                ahora, meta, cambiadas, anchos_antes, anchos_ahora, cambio_ctx,
            )
            for r in sorted(medir):
                t.resizeRowToContents(r)
            self._alto_tabla(t)
        else:
            self.ajustar_tabla(t)

    def _actualizar_tabla_incremental(
        self,
        idx: int,
        t: QTableWidget,
        ahora: list[tuple[str, ...]],
        antes: list[tuple[str, ...]],
        col_color: int,
        cifras: tuple[int, ...],
        meta: list[tuple[str, bool]] | None,
        prev_meta: list[tuple[str, bool]] | None,
        prev_planes: list[dict[str, Any]] | None,
        delegado: Any,
        titulo: str,
    ) -> tuple[list[dict[str, Any]] | None, bool, bool]:
        """Actualiza incrementalmente una tabla de consola; devuelve `(planes, cambio_alto, cambio_4_filas)`."""
        if ahora == antes and (meta is None or meta == prev_meta):
            return prev_planes, False, False
        alto_antes = t.height()
        filas4_antes = tuple(t.rowHeight(r) for r in range(min(t.rowCount(), 4))) if t is self.t_vars else ()
        cambiadas = [
            r for r, (a, b) in enumerate(zip(ahora, antes))
            if a != b or (meta is not None and (prev_meta is None or meta[r] != prev_meta[r]))
        ]
        self._filas(t, ahora, col_color, cifras, meta=meta, indices=cambiadas)
        cambia_col3 = any(a[3] != b[3] for a, b in zip(ahora, antes))
        cambio_ctx = False
        if t is self.t_vars and cambia_col3:
            cambio_ctx = self._del_vars[1].contexto.fijar(self._textos_columna(t, 3))
        cambio_plan = prev_planes is None or cambia_col3
        if not cambio_plan and meta is not None:
            _, medidas_cifras, _ = self._medidas_tabla(t)
            ancho_valor = prev_planes[0]["anchos"][2]
            cambio_plan = any(
                self._ancho_valor(ahora[r][2], meta[r][1], medidas_cifras) > ancho_valor
                for r in cambiadas
                if ahora[r][2] != antes[r][2] or prev_meta is None or meta[r] != prev_meta[r]
            )
        reparto = self._reparto[idx]
        planes_ahora = reparto.planes() if cambio_plan else prev_planes
        if planes_ahora != prev_planes:
            self._aplicar_reparto_incremental(
                reparto, t, planes_ahora, delegado, titulo, ahora, meta, cambiadas, cambio_ctx,
            )
        else:
            medir = set(cambiadas)
            if cambio_ctx:
                medir.update(self._del_vars[1].filas_con_posible_elision(t, ahora, 3))
            for r in sorted(medir):
                t.resizeRowToContents(r)
            self._alto_tabla(t)
        cambio_alto = t.height() != alto_antes
        cambio_4 = (t is self.t_vars and tuple(t.rowHeight(r) for r in range(min(t.rowCount(), 4))) != filas4_antes)
        return planes_ahora, cambio_alto, cambio_4

    def _variables(self, M: dict[str, Any], S: dict[str, Any]) -> None:
        """Las tablas de Variables y Temporizadores. Si no cambia ninguna fila ni el ancho, no se toca nada; si cambia el texto o el color
        de algunas filas, se miden esas filas y las que puedan elidirse si cambian las contribuciones. Si
        cambian los nombres de la primera columna o el número de filas, la rutina completa (`_variables_completo`, la que vigila ESC-6)."""
        if not self.refresco_conexion.tablas_cambiadas(M, S) and self._previo_tablas is not None:
            return
        rows, filas_t, meta_vars = self._filas_y_meta(M, S, self.nombre, self._mapa_etapas(M))
        clave, previo = self._clave_tablas(), self._previo_tablas
        mismas_vars = (
            previo is not None and len(previo[0]) == len(rows)
            and all(a[:2] == b[:2] for a, b in zip(previo[0], rows))
        )
        if not mismas_vars:
            self._previo_tablas = None
        mismas_tablas = (
            mismas_vars and previo[2] == clave and len(previo[1]) == len(filas_t)
            and all(a[0] == b[0] for a, b in zip(previo[1], filas_t))
        )
        if not mismas_tablas:
            planes_v, planes_t = self._variables_completo(M, S)
        else:
            prev_meta = previo[3] if len(previo) > 3 else None
            prev_planes = previo[4] if len(previo) > 4 else (None, None)
            sc_antes = self.sc_entradas.height()
            planes_v, alto_v, filas4_v = self._actualizar_tabla_incremental(
                0, self.t_vars, rows, previo[0], 2, (2,), meta_vars, prev_meta,
                prev_planes[0], self._del_vars[0], "Variable",
            )
            planes_t, alto_t, _ = self._actualizar_tabla_incremental(
                1, self.t_temp, filas_t, previo[1], 1, (2, 3), None, None,
                prev_planes[1], self._del_temp, "Dónde",
            )
            if alto_v or filas4_v:
                self._alto_entradas(tablas=False)
            if alto_v or alto_t or self.sc_entradas.height() != sc_antes:
                self._asentar_panel_simulacion()
        self._previo_tablas = (rows, filas_t, self._clave_tablas(), meta_vars, (planes_v, planes_t))

    def _variables_completo(
        self, M: dict[str, Any], S: dict[str, Any],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """La rutina completa de las tablas: lo rehace todo (filas, contextos de nombres, reparto de columnas, alto de filas y de la caja de
        entradas). Es el camino de referencia de la incremental (`_variables`)."""
        self._asegurar_cabeceras_tablas()
        rows, filas_t, meta_vars = self._filas_y_meta(M, S, self.nombre, self._mapa_etapas(M))
        self._filas(self.t_vars, rows, cifras=(2,), meta=meta_vars)
        self._del_vars[0].fijar(self._textos_columna(self.t_vars, 0))
        self._del_vars[1].fijar(self._textos_columna(self.t_vars, 3))
        planes_v = self._planes_vars()
        self._ajustar_minimo_tabla(self._reparto[0], self._del_vars[0], "Variable", planes_v)
        if self._reparto[0].aplicar(planes_v) is None:
            self.ajustar_tabla(self.t_vars)
        self.c_temp.setVisible(bool(S.get("temporal") or {}))
        self._filas(self.t_temp, filas_t, 1, cifras=(2, 3))
        self._del_temp.fijar(self._textos_columna(self.t_temp, 0))
        planes_t = self._planes_temp()
        self._ajustar_minimo_tabla(self._reparto[1], self._del_temp, "Dónde", planes_t)
        if self._reparto[1].aplicar(planes_t) is None:
            self.ajustar_tabla(self.t_temp)
        self._alto_entradas(tablas=False)
        self._asentar_panel_simulacion()
        return planes_v, planes_t

    def _alto_tabla_variables(self) -> None:
        """F10: la tabla de Variables mide, como mucho, lo que deja el panel (menos lo demás de la página): así se desplaza ella y no la
        página (antes, en un cuarto de pantalla, había dos barras verticales una al lado de otra)."""
        pagina, caja, tabla = self._pag_scroll, self._caja_vars, self.variables.tabla
        alto = pagina.height() - 2 * pagina.frameWidth()
        if alto <= 0 or not caja.isVisibleTo(pagina):
            return
        resto = caja.y() + (caja.height() - tabla.height()) + estilo.E2  # (lo de arriba, lo del marco de la caja, el botón y el margen de abajo)
        self.variables.fijar_alto_maximo(alto - resto)

    def _alto_entradas(self, tablas: bool = True) -> None:
        """F2: la caja «Entradas» mide lo que sus botones, salvo que así no dejara ver, bajo ella, al menos cuatro filas (o todas, si hay
        menos) de «Salidas y variables»: entonces se desplaza por dentro, con ese alto máximo."""
        sc = self.sc_entradas
        vista = self.scroll.height() - 2 * self.scroll.frameWidth()  # (sin descontar la barra horizontal, que aparece y desaparece según el alto: oscilaría)
        if vista <= 0 or getattr(self, "_ajustando_entradas", False):
            return
        self._ajustando_entradas = True
        try:
            self._poner_alto_entradas(sc, vista, tablas)
        finally:
            self._ajustando_entradas = False

    def _poner_alto_entradas(self, sc: QScrollArea, vista: int, tablas: bool = True) -> None:
        if tablas:  # (con sus filas al día: el alto de la tabla y el de sus filas han de concordar; quien ya las ajustó lo dice)
            self.ajustar_tabla(self.t_vars)
            self.ajustar_tabla(self.t_temp)
        lay = self.cont_rejilla.layout()
        m_lado = self.lado.contentsMargins()
        margen_h = m_lado.left() + m_lado.right()
        ancho_ref = self.scroll.width() - 2 * self.scroll.frameWidth()  # (el del panel sin su barra: con ella oscilaría; no se mide el visor)
        natural = max(lay.totalHeightForWidth(max(ancho_ref - margen_h, 60)), lay.sizeHint().height()) + 2 * sc.frameWidth() + 2
        t = self.t_vars
        visibles = min(t.rowCount(), 4)
        de_las_filas = (t.horizontalHeader().height() + sum(t.rowHeight(r) for r in range(visibles)) + 2 * t.frameWidth() + 4) if t.rowCount() else t.height()
        # «lo demás» del panel: el alto de las cajas «Entradas» (sin el desplazable) y «Salidas y variables» (con solo las filas que se han de ver),
        # el aviso de diagnóstico si se ve y los márgenes, calculado a un ancho de referencia (no de la geometría repartida, que llega tarde, ni
        # de lo que pide el diseño con una barra a un lado: las dos hacían oscilar el alto)
        ancho_caja = ancho_ref - margen_h
        entradas, salidas = self._cajas_lado[0], self._cajas_lado[1]

        def alto_caja(caja: QGroupBox) -> int:
            m, lay_caja = caja.contentsMargins(), caja.layout()
            dentro = lay_caja.totalHeightForWidth(ancho_caja - m.left() - m.right()) if lay_caja.hasHeightForWidth() else lay_caja.totalSizeHint().height()
            return m.top() + m.bottom() + dentro
        alto_sc = sc.minimumHeight() if sc.minimumHeight() == sc.maximumHeight() else sc.height()
        alto_t = t.minimumHeight() if t.minimumHeight() == t.maximumHeight() else t.height()
        cajas = [alto_caja(entradas) - alto_sc, alto_caja(salidas) - (alto_t - de_las_filas)]
        if self.diag.isVisibleTo(self):
            cajas.insert(0, self.diag.heightForWidth(ancho_caja))
        resto = sum(cajas) + (len(cajas) - 1) * self.lado.spacing() + m_lado.top() + m_lado.bottom()
        tope = max(vista - resto, 3 * estilo.ALTO_CONTROL_COMPACTO)  # (nunca menos de unos tres botones)
        alto = min(natural, tope)
        sc.setFixedHeight(alto)

    @staticmethod
    def _textos_columna(t: QTableWidget, c: int) -> list[str]:
        """Los textos enteros de una columna (los nombres que `DelegadoNombres` ha de poder distinguir)."""
        return [t.item(r, c).text() for r in range(t.rowCount()) if t.item(r, c) is not None]

    @staticmethod
    def _filas(t: QTableWidget, rows: list[tuple[str, ...]], col_color: int = 2, cifras: tuple[int, ...] = (),
               meta: list[tuple[str, bool]] | None = None, *, indices: list[int] | None = None) -> None:
        """Rellena la tabla completa o sus filas modificadas, con letra técnica en las columnas de cifras."""
        if indices is None:
            t.setRowCount(len(rows))
        for i in range(len(rows)) if indices is None else indices:
            *cells, color = rows[i]
            papel_fila, bool_fila = meta[i] if meta and i < len(meta) else (None, None)
            for j, c in enumerate(cells):
                item = t.item(i, j)
                if item is None:
                    item = QTableWidgetItem(c)
                    if j in cifras:
                        item.setFont(estilo.fuente(estilo.T_CIFRA, mono=True))  # las cifras (valor, tiempo, consigna) en la letra técnica
                    item.setData(Qt.ItemDataRole.UserRole, c)
                    item.setToolTip(c)  # el texto entero, aunque la celda lo recorte
                    t.setItem(i, j, item)
                elif item.data(Qt.ItemDataRole.UserRole) != c:
                    item.setText(c)
                    item.setData(Qt.ItemDataRole.UserRole, c)
                    item.setToolTip(c)
                if meta is not None:
                    if j == 0 and item.data(ROL_PAPEL_CONSOLA) != papel_fila:
                        item.setData(ROL_PAPEL_CONSOLA, papel_fila)
                    if j == 2 and item.data(ROL_BOOLEANO_CONSOLA) != bool_fila:
                        item.setData(ROL_BOOLEANO_CONSOLA, bool_fila)
                if j == col_color:
                    c_col = _color_col(color)
                    if item.foreground().color() != c_col:
                        item.setForeground(c_col)

    def _asegurar_vigilante_traza(self) -> None:
        if getattr(self, "_vigilante_traza", None) is None:
            self.traza.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
            caja = self.traza.parentWidget()
            if caja is not None:
                self._vigilante_traza = _VigilanteTraza(caja, self._ajustar_traza_entera)
                caja.installEventFilter(self._vigilante_traza)

    def _ajustar_traza_entera(self) -> None:
        """Ajusta el margen inferior del contenedor de `traza` para mostrar un número entero de filas al final (sin cortes)."""
        caja = self.traza.parentWidget()
        lay = caja.layout() if caja is not None else None
        if caja is None or lay is None or not caja.isVisible():
            self.traza.scrollToBottom()
            return
        disp = caja.contentsRect().height() - 10
        if disp <= 0:
            return
        total = self.traza.count()
        if total == 0:
            if lay.contentsMargins().bottom() != 6:
                lay.setContentsMargins(0, 4, 0, 6)
            return
        acum = 0
        todo_cabe = True
        for i in range(total - 1, -1, -1):
            h = max(1, self.traza.sizeHintForRow(i))
            if acum + h > disp:
                todo_cabe = False
                break
            acum += h
        resto = 0 if todo_cabe or acum <= 0 else max(0, disp - acum)
        if lay.contentsMargins().bottom() != 6 + resto:
            lay.setContentsMargins(0, 4, 0, 6 + resto)
        self.traza.scrollToBottom()

    def _traza(self, S: dict[str, Any]) -> None:
        """La traza (los últimos registros, `Vista.state`): al avanzar la ventana de 60 se quitan por arriba los que salen y se añaden por abajo
        los nuevos; si no hay solape con lo que había, se rehace entera (`_traza_completa`)."""
        self._asegurar_vigilante_traza()
        filas = [(f"{_formatear_traza(r['time']):>9}   {_formatear_traza(r['text'])}", r["kind"]) for r in S.get("trace", [])]
        previa = self._previa_traza
        if previa is not None and self.traza.count() == len(previa):
            if filas == previa:
                barra = self.traza.verticalScrollBar()
                if barra.value() != barra.maximum():
                    self.traza.scrollToBottom()
                return
            for k in range(1, len(previa)):  # k: cuántos salen por arriba
                if previa[k:] == filas[:len(previa) - k]:
                    for _ in range(k):
                        self.traza.takeItem(0)
                    for fila in filas[len(previa) - k:]:
                        self._poner_fila_traza(*fila)
                    self._ajustar_traza_entera()
                    self._previa_traza = filas
                    return
            if previa and len(filas) >= len(previa) and filas[:len(previa)] == previa:  # solo se añade
                for fila in filas[len(previa):]:
                    self._poner_fila_traza(*fila)
                self._ajustar_traza_entera()
                self._previa_traza = filas
                return
        self._traza_completa(S)
        self._previa_traza = filas

    def _poner_fila_traza(self, texto: str, tipo: str) -> None:
        item = QListWidgetItem(texto)
        if tipo in TRAZA:
            item.setForeground(QColor(COL[TRAZA[tipo]]))
        self.traza.addItem(item)

    def _traza_completa(self, S: dict[str, Any]) -> None:
        """La traza hecha de cero: la referencia de `_traza`."""
        self._asegurar_vigilante_traza()
        self.traza.clear()
        for r in S.get("trace", []):
            self._poner_fila_traza(f"{_formatear_traza(r['time']):>9}   {_formatear_traza(r['text'])}", r["kind"])
        self._ajustar_traza_entera()
