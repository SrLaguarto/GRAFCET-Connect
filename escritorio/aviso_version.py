"""Aviso y control de actualización en la cabecera, además del diálogo legado `DialogoVersionNueva`."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from PySide6.QtCore import QObject, QSettings, QSize, QUrl, Qt
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QSizePolicy, QToolButton, QWidget

from . import VERSION, actualizaciones, estilo
from .actualizaciones import url_segura
from .dialogo_base import DialogoBase, avisar, confirmar
from .estilo_dialogos import ajustar_dialogo_al_contenido

TITULO = "GRAFCET Connect"
ANCHO = 440
ANCHO_CERRAR = 20


def _abrir_navegador(url: str) -> None:
    QDesktopServices.openUrl(QUrl(url))


def _preguntar_instalar(ventana: QWidget, version: str) -> bool:
    from PySide6.QtWidgets import QMessageBox

    texto = (f"Se cerrará GRAFCET Connect para instalar la versión {version} y se volverá a abrir al terminar.\n\n"
             "¿Continuar?")
    botones = QMessageBox.StandardButton
    return confirmar(ventana, "Instalar ahora", texto, botones.Yes | botones.No, botones.Yes) == botones.Yes


def _mostrar_listo(boton: "BotonActualizacion", version: str) -> None:
    boton.mostrar_estado(
        "Instalar ahora",
        f"Pulsa para instalar ya la versión {version} (se cerrará y volverá a abrirse). "
        "Si no, se instalará al cerrar GRAFCET Connect.",
        nombre_accesible=f"Instalar ahora la versión {version}",
    )


class BotonActualizacion(QToolButton):
    """Etiqueta-botón discreta en la esquina superior derecha de la cabecera principal."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("botonActualizacion")
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setAccessibleName("Actualización")
        self.b_cerrar = QToolButton(self)  # ✕ solo en «Actualizado a la X · Ver novedades»
        self.b_cerrar.setObjectName("botonCerrarActualizacion")
        self.b_cerrar.setText("✕")
        self.b_cerrar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.b_cerrar.setAccessibleName("Cerrar el aviso de actualización")
        self.b_cerrar.setToolTip("Cerrar")
        self.b_cerrar.hide()
        self.hide()

    def resizeEvent(self, event: Any) -> None:  # noqa: N802
        super().resizeEvent(event)  # el hueco del ✕ lo deja el padding derecho del estado «actualizado» (estilo.py)
        self.b_cerrar.setGeometry(self.width() - ANCHO_CERRAR - 4, 3, ANCHO_CERRAR, max(0, self.height() - 6))

    def mostrar_estado(
        self,
        texto: str,
        tooltip: str,
        estado_act: str = "",
        nombre_accesible: str = "",
        cerrable: bool = False,
    ) -> None:
        self.b_cerrar.setVisible(cerrable)
        self.setText(texto)
        self.setToolTip(tooltip)
        nombre = nombre_accesible or texto
        self.setAccessibleName(nombre)
        self.setAccessibleDescription(tooltip or nombre)
        estilo.poner(self, estadoAct=estado_act)
        self.show()
        self.updateGeometry()


class ControlActualizaciones(QObject):
    """Coordina aviso en cabecera, descarga verificada en segundo plano, primer arranque e instalación al cerrar."""

    def __init__(
        self,
        ventana: QWidget,
        boton: BotonActualizacion,
        ajustes: QSettings,
        comprobador: actualizaciones.Comprobador,
        descargador: actualizaciones.Descargador,
        *,
        abrir: Callable[[str], None] | None = None,
        lanzar: Callable[[Path, tuple[str, ...]], Any] | None = None,
        es_instalacion: Callable[[], bool] | None = None,
        reubicar: Callable[[], None] | None = None,
        version_actual: str = VERSION,
        preguntar: Callable[[QWidget, str], bool] | None = None,
    ) -> None:
        super().__init__(ventana)
        self.ventana = ventana
        self.boton = boton
        self.ajustes = ajustes
        self.comprobador = comprobador
        self.descargador = descargador
        self.abrir = abrir or _abrir_navegador
        self.lanzar = lanzar or actualizaciones.lanzar_instalador
        self.es_instalacion = es_instalacion or actualizaciones.es_instalacion
        self.reubicar = reubicar
        self.version_actual = version_actual
        self.estado = "oculto"
        self.resultado: actualizaciones.Resultado | None = None
        self.ruta_instalador: Path | None = None
        self._lanzado = False
        self._reabrir = False  # solo con «Instalar ahora»: el instalador vuelve a abrir el programa
        self.preguntar = preguntar or _preguntar_instalar
        self.boton.clicked.connect(self._al_pulsar)
        self.boton.b_cerrar.clicked.connect(self._ocultar_actualizado)
        self.descargador.progreso.connect(self._al_progreso)
        self.descargador.terminado.connect(self._al_terminar_descarga)

    def _reubicar(self) -> None:
        if self.reubicar is not None:
            self.reubicar()

    def _ocultar(self) -> None:
        self.estado = "oculto"
        self.boton.b_cerrar.hide()
        self.boton.hide()
        self._reubicar()

    def _ocultar_actualizado(self) -> None:
        if self.estado == "actualizado":
            self._ocultar()

    def comprobar_primer_arranque(self) -> None:
        """Muestra una sola vez «Actualizado a la X» si esta versión difiere de la anterior guardada."""
        if not actualizaciones.registrar_arranque(self.ajustes, self.version_actual):
            return
        if self.es_instalacion():
            try:
                actualizaciones.limpiar_actualizaciones(self.descargador.resolver_carpeta())
            except OSError:
                pass
        self.estado = "actualizado"
        texto = f"Actualizado a la {self.version_actual} · Ver novedades"
        tooltip = f"Pulsa para ver las novedades de GRAFCET Connect {self.version_actual}"
        self.boton.mostrar_estado(texto, tooltip, estado_act="actualizado", cerrable=True)
        self._reubicar()

    def mostrar_novedades(self) -> None:
        """«Novedades de la X»: las líneas del LEEME de esta versión, dentro del programa (Ayuda y la etiqueta)."""
        lineas = actualizaciones.novedades(self.version_actual)
        texto = "\n".join(lineas) if lineas else "No hay novedades registradas para esta versión."
        avisar(self.ventana, f"Novedades de la {self.version_actual}", texto, nivel="info")

    def _instalador_ya_listo(self, r: actualizaciones.Resultado) -> Path | None:
        if not r.sha256 or not r.version:
            return None
        try:
            carpeta = self.descargador.resolver_carpeta()
        except OSError:
            return None
        ruta = carpeta / actualizaciones.nombre_instalador_esperado(r.version)
        if actualizaciones.instalador_valido(ruta, r.sha256):
            return ruta
        return None

    def al_resultado(self, manual: bool, r: actualizaciones.Resultado) -> None:
        if r.estado == "nueva":
            if self.estado == "descargando":
                return
            self.boton.b_cerrar.hide()
            self.resultado = r
            instalada = self.es_instalacion()
            lista = self._instalador_ya_listo(r) if instalada else None
            if lista is not None:
                self.ruta_instalador = lista
                self.estado = "listo"
                _mostrar_listo(self.boton, r.version)
            else:
                self.ruta_instalador = None
                self.estado = "disponible"
                self.boton.mostrar_estado(
                    "Actualización disponible",
                    f"GRAFCET Connect {r.version}",
                )
            self._reubicar()
            if manual:
                self.ventana.statusBar().showMessage(
                    f"Actualización disponible: GRAFCET Connect {r.version}",
                    5000,
                )
            return
        if manual:
            texto = (
                "Ya tienes la última versión de GRAFCET Connect."
                if r.estado == "al_dia"
                else "No se ha podido comprobar: sin conexión o sin respuesta del servidor."
            )
            avisar(self.ventana, TITULO, texto, nivel="info")

    def _al_pulsar(self) -> None:
        if self.estado == "actualizado":
            self._ocultar()
            self.mostrar_novedades()
            return
        if self.estado == "disponible" and self.resultado is not None:
            if not self.es_instalacion():
                self.abrir(actualizaciones.URL_DESCARGA_WEB)
                return
            self.estado = "descargando"
            self.ruta_instalador = None
            self.boton.mostrar_estado(
                "Descargando… 0 %",
                f"Descargando GRAFCET Connect {self.resultado.version}",
                nombre_accesible="Descargando actualización",
            )
            self._reubicar()
            self.descargador.descargar(self.resultado)
            return
        if self.estado == "listo" and self.resultado is not None:
            self.instalar_ahora()
            return
        if self.estado == "error" and self.resultado is not None:
            self.abrir(actualizaciones.URL_DESCARGA_WEB)

    def instalar_ahora(self) -> None:
        """«Instalar ahora»: confirma, sigue el cierre normal (con su pregunta de guardar) e instala reabriendo después.
        Si se cancela la pregunta o el cierre, todo sigue igual y se instalará al cerrar como siempre."""
        if self.estado != "listo" or self.resultado is None:
            return
        if not self.preguntar(self.ventana, self.resultado.version):
            return
        self._reabrir = True
        if not self.ventana.close():
            self._reabrir = False

    def _al_progreso(self, recibido: int, total: int) -> None:
        if self.estado != "descargando":
            return
        if total > 0:
            porcentaje = min(100, max(0, int(recibido * 100 // total)))
            texto = f"Descargando… {porcentaje} %"
        else:
            texto = "Descargando…"
        if self.boton.text() != texto:
            self.boton.setText(texto)
            self.boton.setAccessibleName(texto)
            self._reubicar()

    def _al_terminar_descarga(self, exito: bool, ruta_str: str, version: str) -> None:
        if self.estado != "descargando":
            return
        if exito and self.resultado is not None and version == self.resultado.version:
            ruta = Path(ruta_str)
            if actualizaciones.instalador_valido(ruta, self.resultado.sha256):
                self.ruta_instalador = ruta
                self.estado = "listo"
                _mostrar_listo(self.boton, version)
                self._reubicar()
                return
        self.ruta_instalador = None
        self.estado = "error"
        self.boton.mostrar_estado(
            "No se pudo descargar",
            "No se pudo descargar la actualización. Pulsa para abrir la página de descarga.",
            estado_act="error",
        )
        self._reubicar()

    def preparar_cierre(self) -> None:
        """Lanza el instalador verificado si el cierre fue aceptado; cancela descargas en curso."""
        self.descargador.cancelar()
        if self._lanzado or self.estado != "listo" or self.resultado is None or self.ruta_instalador is None:
            return
        if not actualizaciones.instalador_valido(self.ruta_instalador, self.resultado.sha256):
            try:
                self.ruta_instalador.unlink(missing_ok=True)
            except OSError:
                pass
            self.ruta_instalador = None
            self.estado = "oculto"
            return
        self._lanzado = True
        argumentos = actualizaciones.ARGUMENTOS_INSTALADOR
        if self._reabrir:
            argumentos = argumentos + (actualizaciones.ARGUMENTO_REABRIR,)
        try:
            self.lanzar(self.ruta_instalador, argumentos)
        except Exception:
            pass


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
