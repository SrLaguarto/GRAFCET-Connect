"""El aviso de versión nueva: un diálogo emergente con el estilo de la aplicación (no se guarda nada al descartarlo)."""
from __future__ import annotations

from typing import Any, Callable

from PySide6.QtCore import QSize, QUrl, Qt
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QSizePolicy, QWidget

from . import estilo
from .actualizaciones import url_segura
from .dialogo_base import DialogoBase
from .estilo_dialogos import ajustar_dialogo_al_contenido

TITULO = "GRAFCET Connect"
ANCHO = 440


def _abrir_navegador(url: str) -> None:
    QDesktopServices.openUrl(QUrl(url))


class DialogoVersionNueva(DialogoBase):
    """«Hay una versión nueva»: las versiones instalada y disponible, «Ahora no» (o Esc, o ✕) y «Descargar» (Intro).
    `abrir` es lo que abre la dirección (inyectable para las pruebas); la dirección pasa por `url_segura`."""

    def __init__(
        self,
        parent: QWidget | None,
        instalada: str,
        disponible: str,
        url: str = "",
        icono: Any = None,
        abrir: Callable[[str], None] | None = None,
    ) -> None:
        super().__init__(
            parent,
            titulo="Hay una versión nueva",
            texto_aceptar="Descargar",
            texto_cancelar="Ahora no",
            mostrar_cerrar_cabecera=False,
            margen_contenido=(estilo.E6, estilo.E4, estilo.E6, estilo.E4),
            espaciado=estilo.E3,
        )
        self.setObjectName("avisoVersionNueva")
        self.setWindowTitle(TITULO)
        self.url = url
        self.abrir = abrir or _abrir_navegador
        self.contenedor_contenido.setStyleSheet(
            f"QWidget#cuerpoDialogoBase {{ background:{estilo.SUPERFICIE}; border:0; }}"
            f"QLabel#textoAviso {{ color:{estilo.TINTA_2}; font-size:{estilo.T_BASE}px; }}"
            f"QFrame#versiones {{ background:{estilo.SUPERFICIE_2}; border:1px solid {estilo.BORDE}; "
            f"border-radius:{estilo.R_M}px; }}"
            f"QLabel#etiquetaVersion {{ color:{estilo.TINTA_2}; font-size:{estilo.T_PEQUENA - 1}px; }}"
            f"QLabel#versionInstalada {{ font-family:'{estilo.FUENTE_MONO}'; "
            f"font-size:{estilo.T_TITULO}px; color:{estilo.TINTA_2}; }}"
            f"QLabel#versionDisponible {{ font-family:'{estilo.FUENTE_MONO}'; "
            f"font-size:{estilo.T_TITULO}px; font-weight:700; color:{estilo.ACENTO}; }}"
            f"QLabel#flechaVersion {{ font-size:{estilo.T_TITULO + 2}px; color:{estilo.TINTA_2}; }}"
        )

        self.l_titulo = self.cabecera.etiqueta_titulo
        cabecera = QHBoxLayout()
        cabecera.setSpacing(estilo.E3)
        self.l_icono = QLabel()
        if icono is not None:
            self.l_icono.setPixmap(QIcon(str(icono)).pixmap(QSize(40, 40)))
        self.l_icono.setFixedSize(40, 40)
        cabecera.addWidget(self.l_icono, 0, Qt.AlignmentFlag.AlignVCenter)

        self.l_texto = QLabel("GRAFCET Connect tiene una actualización disponible.")
        self.l_texto.setObjectName("textoAviso")
        self.l_texto.setWordWrap(True)
        self.l_texto.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        cabecera.addWidget(self.l_texto, 1)
        self.cuerpo.addLayout(cabecera)

        self.caja = QFrame()
        self.caja.setObjectName("versiones")
        interior = QHBoxLayout(self.caja)
        interior.setContentsMargins(estilo.E6, estilo.E3, estilo.E6, estilo.E3)
        self.rejilla = QGridLayout()
        self.rejilla.setHorizontalSpacing(20)
        self.rejilla.setVerticalSpacing(2)
        self.l_instalada = QLabel(instalada)
        self.l_disponible = QLabel(disponible)
        self.l_instalada.setObjectName("versionInstalada")
        self.l_disponible.setObjectName("versionDisponible")
        pares = ((0, "Tienes instalada", self.l_instalada), (2, "Disponible", self.l_disponible))
        for columna_, etiqueta, numero in pares:
            rotulo = QLabel(etiqueta)
            rotulo.setObjectName("etiquetaVersion")
            self.rejilla.addWidget(rotulo, 0, columna_, Qt.AlignmentFlag.AlignHCenter)
            self.rejilla.addWidget(numero, 1, columna_, Qt.AlignmentFlag.AlignHCenter)
        flecha = QLabel("→")
        flecha.setObjectName("flechaVersion")
        self.rejilla.addWidget(flecha, 1, 1, Qt.AlignmentFlag.AlignCenter)
        interior.addLayout(self.rejilla)
        self.caja.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self.cuerpo.addWidget(self.caja, 0, Qt.AlignmentFlag.AlignHCenter)

        self.b_ahora_no = self.pie.boton_cancelar
        self.b_ahora_no.setObjectName("botonAhoraNo")
        self.b_descargar = self.pie.boton_aceptar
        self.b_descargar.setObjectName("botonDescargar")
        self.pie.aceptado.disconnect(self.accept)
        self.pie.aceptado.connect(self.descargar)
        self.ajustar_tamano()

    def ajustar_tamano(self, preferido=None):
        if preferido is not None:
            return super().ajustar_tamano(preferido)
        return ajustar_dialogo_al_contenido(self, ANCHO)

    def descargar(self) -> None:
        self.abrir(url_segura(self.url))
        self.accept()
