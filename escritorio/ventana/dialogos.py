"""Diálogos de la ventana: «Forzar un parcial…» y «Acerca de»."""
from __future__ import annotations

import html
from typing import Any

from PySide6.QtCore import QUrl, Qt
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QFormLayout,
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

from .. import estilo, sello
from ..componentes_comunes import DesplegableAcotado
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


class DialogoForzado(DialogoBase):
    """«Forzar un parcial…» y «Editar orden de forzado…»: el parcial destino (por su nombre), la forma de la orden
    (explícita, la situación actual, vacía o inicial) y, solo si es explícita, las etapas del destino que se imponen
    (selección múltiple por nombre). `datos` es lo que prepara `Edicion._datos_forzado`; el resultado (`resultado`)
    lleva los ID de lo elegido. No valida: si la orden no vale (una explícita sin etapas, un ciclo de forzado), lo
    dice la edición con el aviso en rojo."""

    ANCHO_PREFERIDO = 440
    ALTO_PREFERIDO = 460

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
            margen_contenido=estilo.E4,
            espaciado=estilo.E3,
        )
        nota = QLabel(
            f"Orden de forzado de la etapa {html.escape(datos['origen'])}: mientras esa etapa esté activa, "
            "impone una situación al parcial que elijas."
        )
        nota.setWordWrap(True)
        nota.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.cuerpo.addWidget(nota)

        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setHorizontalSpacing(estilo.E3)
        self.destino = DesplegableAcotado(self)
        self.destino.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.destino.setMinimumContentsLength(14)
        for pid, nombre in datos["destinos"]:
            self.destino.addItem(_limpiar_etiqueta_destino(nombre), pid)
        form.addRow("Parcial que se fuerza", self.destino)
        self.cuerpo.addLayout(form)

        caja = QGroupBox("Situación que se impone")
        cl = QVBoxLayout(caja)
        cl.setSpacing(estilo.E1)
        self.grupo = QButtonGroup(self)
        self.formas: dict[str, QRadioButton] = {}
        for clave, texto in datos["formas"]:
            b = QRadioButton(texto)
            self.grupo.addButton(b)
            self.formas[clave] = b
            cl.addWidget(b)
        self.cuerpo.addWidget(caja)

        self.l_etapas = QLabel("Etapas del parcial que quedan activas (solo en la forma Explícita):")
        self.l_etapas.setWordWrap(True)
        self.l_etapas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.cuerpo.addWidget(self.l_etapas)

        self.etapas = QListWidget()
        self.etapas.setMinimumHeight(88)
        self.cuerpo.addWidget(self.etapas, 1)

        if actual:
            self.destino.setCurrentIndex(max(0, self.destino.findData(actual["destino"])))
        forma_inicial = actual["forma"] if actual and actual["forma"] in self.formas else "explicit"
        self.formas[forma_inicial].setChecked(True)
        self._llenar(actual["etapas"] if actual else [])
        self.destino.currentIndexChanged.connect(lambda _: self._llenar([]))
        self.grupo.buttonToggled.connect(lambda *_: self._habilitar())
        self.ajustar_tamano()

    def ajustar_tamano(self, preferido=None):
        if preferido is not None:
            return super().ajustar_tamano(preferido)
        return ajustar_dialogo_al_contenido(self, self.ANCHO_PREFERIDO, self.ALTO_PREFERIDO)

    def _llenar(self, marcadas: list[str]) -> None:
        """Las etapas del parcial elegido, con casilla, con las `marcadas` ya puestas."""
        self.etapas.clear()
        for sid, nombre in self.datos["etapas"].get(self.destino.currentData(), []):
            it = QListWidgetItem(nombre)
            it.setData(Qt.ItemDataRole.UserRole, sid)
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if sid in marcadas else Qt.CheckState.Unchecked)
            self.etapas.addItem(it)
        self._habilitar()

    def _habilitar(self) -> None:
        explicita = self.formas["explicit"].isChecked()
        self.etapas.setEnabled(explicita)
        self.l_etapas.setEnabled(explicita)

    def resultado(self) -> dict[str, Any]:
        """Lo elegido: {destino: ID del parcial, forma: explicit|current|empty|initial, etapas: [ID] (solo las
        marcadas, y solo si la forma es explícita)}."""
        forma = next(k for k, b in self.formas.items() if b.isChecked())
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
