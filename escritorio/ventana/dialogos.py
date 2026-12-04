"""Diálogos de la ventana: «Forzar un parcial…» y «Acerca de»."""
from __future__ import annotations

import html
from typing import Any

from PySide6.QtCore import QRectF, QUrl, Qt
from PySide6.QtGui import QColor, QDesktopServices, QFontMetrics, QIcon, QPainter, QTransform
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFormLayout,
    QGraphicsScene,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QRadioButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from grafcet.view import force_situation

from .. import estilo, sello
from ..componentes_comunes import DesplegableAcotado
from ..diagrama import COL, _Pintor, _caja_accion
from ..dialogo_base import DialogoBase
from ..estilo_dialogos import ajustar_dialogo_al_contenido
from .constantes import ICONO_PROGRAMA, TITULO, URL_CODIGO, URL_FALLOS


def _limpiar_etiqueta_destino(nombre: str) -> str:
    """Evita prefijos repetidos como «recinto Recinto R» cuando el nombre ya incluye el tipo."""
    texto = nombre.strip()
    if texto.lower().startswith("recinto "):
        resto = texto[len("recinto "):].strip()
        if resto.lower().startswith("recinto "):
            return resto
    return texto


class _VistaPreviaForzado(QWidget):
    """Franja superior de vista previa al estilo de `Lupa`: dibuja la caja doble de la orden con `_caja_accion`."""

    AMPLIACION_MAXIMA = 1.25

    def __init__(self, origen: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._texto = ""
        self._texto_esquina = "" if origen == "a la que se una" else f"Etapa {origen}"
        self._escena = QGraphicsScene(self)
        self._origen = QRectF()
        self.margen = estilo.E2
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self._reconstruir_escena()
        self.setFixedHeight(self._alto_franja())

    def fijar_texto(self, texto: str) -> None:
        """Actualiza el texto dibujado dentro de la caja de forzado."""
        if texto == self._texto and not self._origen.isEmpty():
            return
        self._texto = texto
        self._reconstruir_escena()
        self.setFixedHeight(self._alto_franja())
        self.update()

    def _reconstruir_escena(self) -> None:
        self._escena.clear()
        accion = {"id": "previa", "kind": "force", "text": [{"t": self._texto}]}
        _caja_accion(_Pintor(self._escena), 0.0, 0.0, accion, {}, {}, None, "", frozenset())
        self._origen = self._escena.itemsBoundingRect()

    def _reserva_inferior(self) -> int:
        if not self._texto_esquina:
            return 0
        f = self.font()
        f.setPixelSize(11)
        return QFontMetrics(f).height() + estilo.E2 + 6

    def _alto_franja(self) -> int:
        reserva = self._reserva_inferior()
        if self._origen.isEmpty():
            return estilo.ALTO_CONTROL + 2 * estilo.E3 + reserva
        return round(self._origen.height() * self.AMPLIACION_MAXIMA) + 2 * self.margen + reserva

    def _transformar(self) -> QTransform:
        if self._origen.isEmpty():
            return QTransform()
        reserva = self._reserva_inferior()
        ancho = max(1, self.width() - 2 * self.margen)
        alto = max(1, self.height() - 2 * self.margen - reserva)
        escala = min(self.AMPLIACION_MAXIMA, ancho / self._origen.width(), alto / self._origen.height())
        centro = self._origen.center()
        t = QTransform()
        t.translate(self.width() / 2.0, (self.height() - reserva) / 2.0)
        t.scale(escala, escala)
        t.translate(-centro.x(), -centro.y())
        return t

    def paintEvent(self, _evento) -> None:  # noqa: N802
        marco = QPainter(self)
        marco.fillRect(self.rect(), QColor(COL["panel"]))
        marco.setPen(QColor("#cdd6e0"))
        marco.drawLine(0, self.height() - 1, self.width(), self.height() - 1)
        marco.end()

        if not self._origen.isEmpty():
            p = QPainter(self)
            p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
            t = self._transformar()
            destino = t.mapRect(self._origen)
            self._escena.render(p, destino, self._origen, Qt.AspectRatioMode.IgnoreAspectRatio)
            p.end()
        self._pintar_esquina()

    def _pintar_esquina(self) -> None:
        if not self._texto_esquina:
            return
        p = QPainter(self)
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        f = p.font()
        f.setPixelSize(11)
        f.setWeight(f.Weight.DemiBold)
        p.setFont(f)
        fm = p.fontMetrics()
        tw = fm.horizontalAdvance(self._texto_esquina) + 16
        th = fm.height() + 4
        rb = QRectF(self.width() - 12 - tw, self.height() - 6 - th, tw, th)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(estilo.FONDO))
        p.drawRoundedRect(rb, 4, 4)
        p.setPen(QColor(estilo.TINTA_2))
        p.drawText(rb, Qt.AlignmentFlag.AlignCenter, self._texto_esquina)
        p.end()


class DialogoForzado(DialogoBase):
    """«Forzar un parcial…» y «Editar orden de forzado…»: el parcial destino (por su nombre), la forma de la orden
    (explícita, la situación actual, vacía o inicial) y, solo si es explícita, las etapas del destino que se imponen
    (selección múltiple por nombre). `datos` es lo que prepara `Edicion._datos_forzado`; el resultado (`resultado`)
    lleva los ID de lo elegido. No valida: si la orden no vale (una explícita sin etapas, un ciclo de forzado), avisa
    en naranja sin impedir aceptar."""

    ANCHO_PREFERIDO = 460

    def __init__(self, parent: QWidget, datos: dict[str, Any]) -> None:
        self.datos = datos
        actual = datos.get("actual")
        titulo = "Editar orden de forzado" if actual else "Forzar un parcial"
        super().__init__(
            parent,
            titulo=titulo,
            texto_aceptar="Aceptar",
            texto_cancelar="Cancelar",
            mostrar_cerrar_cabecera=True,
            margen_contenido=0,
            espaciado=0,
        )
        self.vista_previa = _VistaPreviaForzado(datos["origen"], self)
        self.cuerpo.addWidget(self.vista_previa)

        contenido = QWidget(self)
        lay = QVBoxLayout(contenido)
        lay.setContentsMargins(estilo.E4, estilo.E3, estilo.E4, estilo.E4)
        lay.setSpacing(estilo.E2)
        self.cuerpo.addWidget(contenido)

        self.frase = QLabel()
        self.frase.setWordWrap(True)
        self.frase.setStyleSheet("font-weight: 600;")
        self.frase.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        lay.addWidget(self.frase)

        origen = datos["origen"]
        texto_ayuda = (
            "Elige el parcial y la situación que impondrá la etapa a la que se una."
            if origen == "a la que se una"
            else f"Elige el parcial y la situación que le impondrá la etapa {html.escape(origen)}."
        )
        nota = QLabel(texto_ayuda)
        nota.setWordWrap(True)
        nota.setStyleSheet(f"color: {estilo.TINTA_2};")
        nota.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        lay.addWidget(nota)

        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setHorizontalSpacing(estilo.E3)
        self.destino = DesplegableAcotado(self)
        self.destino.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.destino.setMinimumContentsLength(14)
        for pid, nombre in datos["destinos"]:
            self.destino.addItem(_limpiar_etiqueta_destino(nombre), pid)
        form.addRow("Parcial que se fuerza", self.destino)
        lay.addLayout(form)

        caja = QGroupBox("Situación que se impone")
        cl = QGridLayout(caja)
        cl.setHorizontalSpacing(estilo.E4)
        cl.setVerticalSpacing(estilo.E1)
        self.grupo = QButtonGroup(self)
        self.formas: dict[str, QRadioButton] = {}
        for idx, (clave, texto) in enumerate(datos["formas"]):
            b = QRadioButton(texto)
            self.grupo.addButton(b)
            self.formas[clave] = b
            cl.addWidget(b, idx // 2, idx % 2)
        lay.addWidget(caja)

        self.l_etapas = QLabel("Etapas que quedan activas (forma Explícita):")
        self.l_etapas.setWordWrap(True)
        self.l_etapas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        lay.addWidget(self.l_etapas)

        self.etapas = QListWidget()
        self.etapas.setFlow(QListWidget.Flow.LeftToRight)
        self.etapas.setWrapping(True)
        self.etapas.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.etapas.setSpacing(estilo.E1)
        self.etapas.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.etapas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        lay.addWidget(self.etapas)

        self.msg = QLabel()
        self.msg.setWordWrap(True)
        self.msg.setStyleSheet(f"color: {COL['glow']};")
        self.msg.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.msg.setVisible(False)
        lay.addWidget(self.msg)

        if actual:
            self.destino.setCurrentIndex(max(0, self.destino.findData(actual["destino"])))
        forma_inicial = actual["forma"] if actual and actual["forma"] in self.formas else "explicit"
        self.formas[forma_inicial].setChecked(True)
        self._llenar(actual["etapas"] if actual else [])
        self.destino.currentIndexChanged.connect(lambda _: self._llenar([]))
        self.grupo.buttonToggled.connect(lambda *_: self._habilitar())
        self.etapas.itemChanged.connect(lambda *_: self._previsualizar())
        self.ajustar_tamano()

    def ajustar_tamano(self, preferido=None):
        if preferido is not None:
            return super().ajustar_tamano(preferido)
        return ajustar_dialogo_al_contenido(self, self.ANCHO_PREFERIDO)

    def _forma_actual(self) -> str:
        return next(k for k, b in self.formas.items() if b.isChecked())

    def _nombres_marcados(self) -> list[str]:
        return [
            self.etapas.item(i).text()
            for i in range(self.etapas.count())
            if self.etapas.item(i).checkState() == Qt.CheckState.Checked
        ]

    def _ajustar_alto_etapas(self) -> None:
        n = self.etapas.count()
        esp = self.etapas.spacing()
        marco = 2 * self.etapas.frameWidth()
        fm = self.etapas.fontMetrics()
        fila_h = max(22, fm.height() + 6)
        if n == 0:
            self.etapas.setFixedHeight(fila_h + 2 * esp + marco)
            return
        ancho_disp = max(240, self.ANCHO_PREFERIDO - 2 * estilo.E4 - marco - 2 * esp)
        x = esp
        filas = 1
        for i in range(n):
            w = fm.horizontalAdvance(self.etapas.item(i).text()) + 34
            if x > esp and x + w + esp > ancho_disp:
                filas += 1
                x = esp
            x += w + esp
        alto = min(140, filas * (fila_h + esp) + esp + marco)
        self.etapas.setFixedHeight(alto)

    def _llenar(self, marcadas: list[str]) -> None:
        """Las etapas del parcial elegido, con casilla, con las `marcadas` ya puestas."""
        self.etapas.blockSignals(True)
        self.etapas.clear()
        for sid, nombre in self.datos["etapas"].get(self.destino.currentData(), []):
            it = QListWidgetItem(nombre)
            it.setData(Qt.ItemDataRole.UserRole, sid)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if sid in marcadas else Qt.CheckState.Unchecked)
            self.etapas.addItem(it)
        self.etapas.blockSignals(False)
        self._ajustar_alto_etapas()
        self._habilitar()

    def _habilitar(self) -> None:
        explicita = self.formas["explicit"].isChecked()
        self.etapas.setEnabled(explicita)
        self.l_etapas.setEnabled(explicita)
        self._previsualizar()

    def _texto_caja(self) -> str:
        pid = self.destino.currentData()
        etiquetas = self.datos.get("etiquetas") or {}
        dest = etiquetas.get(pid) or _limpiar_etiqueta_destino(self.destino.currentText())
        forma = self._forma_actual()
        if forma == "explicit":
            marcadas = [
                self.etapas.item(i).data(Qt.ItemDataRole.UserRole)
                for i in range(self.etapas.count())
                if self.etapas.item(i).checkState() == Qt.CheckState.Checked
            ]
            nombres = {sid: nombre for sid, nombre in self.datos["etapas"].get(pid, [])}
            sit = force_situation({"targetKind": "explicit", "targetSteps": marcadas}, nombres)
        else:
            sit = force_situation({"targetKind": forma}, {})
        return f"{dest}{sit}"

    def frase_explicativa(self) -> str:
        """La orden en lenguaje claro, según el parcial destino y la forma elegida."""
        origen = self.datos["origen"]
        etapa = "la etapa a la que se una" if origen == "a la que se una" else f"la etapa {origen}"
        dest = _limpiar_etiqueta_destino(self.destino.currentText())
        forma = self._forma_actual()
        if forma == "current":
            return f"Mientras {etapa} esté activa, {dest} se congela en su situación actual."
        if forma == "empty":
            return f"Mientras {etapa} esté activa, {dest} queda sin ninguna etapa activa."
        if forma == "initial":
            return f"Mientras {etapa} esté activa, {dest} vuelve a su situación inicial."
        nombres = self._nombres_marcados()
        if not nombres:
            return f"Mientras {etapa} esté activa, {dest} queda con las etapas que marques activas."
        if len(nombres) == 1:
            return f"Mientras {etapa} esté activa, {dest} queda con solo la etapa {nombres[0]} activa."
        lista = ", ".join(nombres[:-1]) + f" y {nombres[-1]}"
        return f"Mientras {etapa} esté activa, {dest} queda con solo las etapas {lista} activas."

    def _previsualizar(self) -> None:
        """Actualiza la caja de vista previa, la frase explicativa y el aviso en naranja si la orden no vale."""
        self.vista_previa.fijar_texto(self._texto_caja())
        self.frase.setText(self.frase_explicativa())
        avisos: list[str] = []
        if self._forma_actual() == "explicit" and not self._nombres_marcados():
            avisos.append("Elige al menos una etapa del parcial, o usa la forma «Vacía».")
        if self.destino.currentData() in self.datos.get("ciclos", ()):
            avisos.append("Esta orden forma un ciclo de forzado y no se aplicará.")
        aviso = " ".join(avisos)
        self.msg.setText(aviso)
        self.msg.setVisible(bool(aviso))

    def resultado(self) -> dict[str, Any]:
        """Lo elegido: {destino: ID del parcial, forma: explicit|current|empty|initial, etapas: [ID] (solo las
        marcadas, y solo si la forma es explícita)}."""
        forma = self._forma_actual()
        marcadas = (
            [
                self.etapas.item(i).data(Qt.ItemDataRole.UserRole)
                for i in range(self.etapas.count())
                if self.etapas.item(i).checkState() == Qt.CheckState.Checked
            ]
            if forma == "explicit"
            else []
        )
        return {"destino": self.destino.currentData(), "forma": forma, "etapas": marcadas}


class AcercaDe(DialogoBase):
    """«Acerca de GRAFCET Connect»: icono, versión, licencia, enlace al código, botón para comunicar un fallo y
    Cerrar. Los enlaces se abren con `QDesktopServices` (`abrir`)."""

    ACENTO = estilo.ACENTO
    ANCHO_PREFERIDO = 500

    def __init__(self, parent: QWidget | None = None) -> None:
        from .. import VERSION

        super().__init__(
            parent,
            titulo=f"Acerca de {TITULO}",
            solo_cerrar=True,
            mostrar_cerrar_cabecera=True,
            margen_contenido=estilo.E4,
            espaciado=estilo.E3,
        )
        cab = QHBoxLayout()
        cab.setSpacing(estilo.E3)
        icono = QLabel()
        icono.setPixmap(QIcon(str(ICONO_PROGRAMA)).pixmap(56, 56))
        icono.setFixedSize(56, 56)
        cab.addWidget(icono, 0, Qt.AlignmentFlag.AlignTop)

        sufijo_dev = " · versión de desarrollo" if sello.DESARROLLO else ""
        titulo = QLabel(
            f"<span style='font-size:{estilo.T_TITULO + 2}px; font-weight:600; color:{self.ACENTO}'>"
            f"{TITULO}</span><br>"
            f"Versión {VERSION}{sufijo_dev}<br>"
            "Editor y simulador GRAFCET · Basado en IEC 60848"
        )
        titulo.setWordWrap(True)
        titulo.setTextFormat(Qt.TextFormat.RichText)
        titulo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        cab.addWidget(titulo, 1)
        self.cuerpo.addLayout(cab)

        enlace = f'<a href="{URL_CODIGO}" style="color:{self.ACENTO}; text-decoration:underline;">GitHub</a>'
        self.l_licencia = QLabel(
            f"{TITULO} es software libre y de código abierto, publicado con la licencia GPL-3.0. "
            f"Su código está en {enlace}.<br><br>"
            "Para usarlo en un producto o servicio que no pueda cumplir la GPL-3.0, el "
            "autor ofrece licencias comerciales: pídelas a través de GitHub."
        )
        self.l_licencia.setWordWrap(True)
        self.l_licencia.setTextFormat(Qt.TextFormat.RichText)
        self.l_licencia.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.l_licencia.linkActivated.connect(self.abrir)
        self.cuerpo.addWidget(self.l_licencia)

        self.l_fallos = QLabel("Si encuentras un fallo o tienes una sugerencia, puedes comunicarlo en GitHub:")
        self.l_fallos.setWordWrap(True)
        self.l_fallos.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.cuerpo.addWidget(self.l_fallos)

        self.b_fallo = QPushButton("Comunicar un fallo")
        self.b_fallo.setAutoDefault(False)
        estilo.poner(self.b_fallo, primario=True)
        self.b_fallo.clicked.connect(lambda: self.abrir(URL_FALLOS))
        fila = QHBoxLayout()
        fila.addWidget(self.b_fallo)
        fila.addStretch(1)
        self.cuerpo.addLayout(fila)

        garantia = QLabel(
            "Este programa se ofrece sin ninguna garantía. Las licencias, la propia y las de las "
            "bibliotecas incluidas, están en la carpeta «licencias». Interfaz con Qt for Python "
            "(PySide6), bajo licencia LGPL v3."
        )
        garantia.setWordWrap(True)
        garantia.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        garantia.setStyleSheet(f"color:{estilo.TINTA_2}; font-size:{estilo.T_PEQUENA}px;")
        self.cuerpo.addWidget(garantia)
        self.cuerpo.addStretch(1)
        self.ajustar_tamano()

    def ajustar_tamano(self, preferido=None):
        if preferido is not None:
            return super().ajustar_tamano(preferido)
        return ajustar_dialogo_al_contenido(self, self.ANCHO_PREFERIDO)

    def abrir(self, url: str) -> None:
        QDesktopServices.openUrl(QUrl(url))


def _icono_grafcet() -> QIcon:
    """Esquema de etapa, transición y etapa (el dibujo GRAFCET), para el botón que vuelve desde la vista de E/S."""
    return estilo.icono_grafcet()


def _icono_barra(tipo: str, color: str = estilo.TINTA) -> QIcon:
    """Iconos de línea propios para los controles de la aplicación (no son notación GRAFCET); de un solo trazo."""
    return estilo.icono(tipo, color)
