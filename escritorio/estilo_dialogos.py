"""Utilidades de escala, cabecera y pie común (`Cancelar | Aceptar`) para los diálogos de la aplicación."""
from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QTimer, Qt
from PySide6.QtWidgets import QApplication, QComboBox, QDialogButtonBox, QGridLayout, QInputDialog, QLabel, QMessageBox

from . import estilo
from .componentes_comunes import (
    CabeceraDialogo,
    MenuGrafcet,
    PieDialogo,
    acotar_desplegable,
    boton_icono,
    hoja_componentes_dialogo,
    normalizar_botones_dialogo,
)

__all__ = [
    "CabeceraDialogo",
    "DialogoBase",
    "MenuGrafcet",
    "PieDialogo",
    "ajustar_a_pantalla",
    "ajustar_dialogo_al_contenido",
    "aplicar_escala_dialogo",
    "avisar",
    "boton_icono",
    "confirmar",
    "hoja_componentes_dialogo",
    "instalar_dialogos_qt",
    "normalizar_botones_dialogo",
    "pedir_entero",
    "pedir_opcion",
    "pedir_texto",
]

ANCHO_MIN_ENTRADA = 360


def __getattr__(nombre: str):
    if nombre in (
        "DialogoBase",
        "ajustar_a_pantalla",
        "avisar",
        "confirmar",
        "pedir_entero",
        "pedir_opcion",
        "pedir_texto",
    ):
        from . import dialogo_base
        return getattr(dialogo_base, nombre)
    raise AttributeError(nombre)


def aplicar_escala_dialogo(dialogo) -> None:
    """Aplica la hoja global en la escala vigente conservando reglas locales previas del diálogo."""
    propia = dialogo.property("_hoja_propia_dialogo")
    if propia is None:
        propia = dialogo.styleSheet()
        dialogo.setProperty("_hoja_propia_dialogo", propia)
    dialogo.setStyleSheet(estilo.hoja_global() + hoja_componentes_dialogo() + propia)


def _tope_cliente(dialogo) -> tuple[int | None, int | None]:
    """Tope útil dentro del área cliente de la ventana madre (cuando supera `ZONA_MINIMA`), descontando el borde."""
    from .dialogo_base import ZONA_MINIMA

    padre = dialogo.parentWidget()
    madre = padre.window() if padre is not None else None
    if madre is None or not madre.isVisible():
        return None, None
    tope_w = madre.width() - 32
    tope_h = madre.height() - 32
    if tope_w < ZONA_MINIMA[0] or tope_h < ZONA_MINIMA[1]:
        return None, None
    return tope_w, tope_h


def ajustar_dialogo_al_contenido(dialogo, ancho_preferido: int, alto_minimo: int = 0):
    """Ajusta un `DialogoBase` al alto exacto de su cuerpo envuelto para `ancho_preferido`, sin salir de la ventana."""
    from .dialogo_base import ajustar_a_pantalla

    tope_w, tope_h = _tope_cliente(dialogo)
    ancho_obj = min(ancho_preferido, tope_w) if tope_w is not None else ancho_preferido
    alto_base = max(160, alto_minimo)
    if tope_h is not None:
        alto_base = min(alto_base, tope_h)
    tam = ajustar_a_pantalla(dialogo, (ancho_obj, alto_base))
    ancho = tam.width()
    cuerpo = dialogo.contenedor_contenido
    lay = cuerpo.layout()
    alto_cuerpo = cuerpo.sizeHint().height()
    if lay is not None:
        lay.invalidate()
        lay.activate()
        if lay.hasHeightForWidth():
            alto_cuerpo = max(lay.minimumSize().height(), lay.totalHeightForWidth(ancho))
        else:
            alto_cuerpo = max(lay.minimumSize().height(), lay.totalSizeHint().height())
    alto_total = dialogo.cabecera.sizeHint().height() + alto_cuerpo + dialogo.pie.sizeHint().height() + estilo.E1
    alto_obj = max(alto_total, alto_minimo)
    if tope_h is not None:
        alto_obj = min(alto_obj, tope_h)
    return ajustar_a_pantalla(dialogo, (ancho, alto_obj))


def _estilizar_entrada(cuadro: QInputDialog) -> None:
    aplicar_escala_dialogo(cuadro)
    lay = cuadro.layout()
    if lay is not None:
        lay.setContentsMargins(estilo.E4, estilo.E4, estilo.E4, estilo.E4)
        lay.setSpacing(estilo.E2)
    combo = cuadro.findChild(QComboBox)
    if combo is not None:
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(14)
        acotar_desplegable(combo)
    caja = cuadro.findChild(QDialogButtonBox)
    if caja is not None:
        normalizar_botones_dialogo(caja)
    from .dialogo_base import ajustar_a_pantalla
    hint = cuadro.sizeHint()
    ajustar_a_pantalla(cuadro, (max(ANCHO_MIN_ENTRADA, hint.width()), hint.height()))


class _EstiloDialogosQt(QObject):
    """Viste los diálogos que crean las funciones estáticas de Qt en los puntos de uso existentes."""

    def eventFilter(self, cuadro, evento):  # noqa: N802
        if evento.type() == QEvent.Type.Show:
            if isinstance(cuadro, QMessageBox):
                _estilizar_mensaje(cuadro)
            elif isinstance(cuadro, QInputDialog):
                _estilizar_entrada(cuadro)
        return False


def instalar_dialogos_qt() -> None:
    app = QApplication.instance()
    if app is not None and app.findChild(_EstiloDialogosQt) is None:
        app.installEventFilter(_EstiloDialogosQt(app))


def _estilizar_mensaje(cuadro: QMessageBox) -> None:
    aplicar_escala_dialogo(cuadro)
    rejilla = cuadro.layout()
    if isinstance(rejilla, QGridLayout):
        margen = estilo.E4 + estilo.E1
        rejilla.setContentsMargins(margen, margen, margen, margen)
        _poner_titular(cuadro, rejilla)
    QTimer.singleShot(0, cuadro, lambda: _ordenar_mensaje(cuadro))


def _ordenar_mensaje(cuadro: QMessageBox) -> None:
    if not cuadro.isVisible():
        return
    caja = cuadro.findChild(QDialogButtonBox)
    if caja is None:
        return
    botones = caja.buttons()
    auxiliar = (QDialogButtonBox.ButtonRole.ActionRole, QDialogButtonBox.ButtonRole.HelpRole)
    opciones = [boton for boton in botones if caja.buttonRole(boton) not in auxiliar]
    primario = cuadro.defaultButton()
    if primario not in opciones:
        primario = next((boton for boton in opciones if boton.isDefault()), opciones[0] if opciones else None)
    for boton in botones:
        boton.setFixedHeight(estilo.ALTO_ESTANDAR)
        estilo.poner(boton, pieDialogo=True, primario=(boton is primario))
    if primario is not None:
        fila = caja.layout()
        fila.removeWidget(primario)
        fila.addWidget(primario)
    rejilla = cuadro.layout()
    rejilla.activate()
    cuadro.setFixedSize(cuadro.size().expandedTo(rejilla.totalMinimumSize()))
    from .dialogo_base import ajustar_a_pantalla
    ajustar_a_pantalla(cuadro)


def _poner_titular(cuadro: QMessageBox, rejilla: QGridLayout) -> None:
    titulo = cuadro.windowTitle()
    if not titulo:
        return
    titular = cuadro.findChild(QLabel, "titularMensaje")
    if titular is None:
        titular = QLabel(cuadro)
        titular.setObjectName("titularMensaje")
        titular.setTextFormat(Qt.TextFormat.PlainText)
        titular.setWordWrap(True)
        titular.setStyleSheet(f"font-size:{estilo.T_SECCION}px; font-weight:700; color:{estilo.TINTA}")
    titular.setText(titulo)
    if rejilla.indexOf(titular) >= 0:
        return
    posiciones = [rejilla.getItemPosition(i) for i in range(rejilla.count())]
    elementos = [rejilla.takeAt(0) for _ in posiciones]
    for elemento, (fila, columna, alto, ancho) in zip(elementos, posiciones):
        rejilla.addItem(elemento, fila + 1, columna, alto, ancho)
    rejilla.addWidget(titular, 0, 0, 1, rejilla.columnCount())
