"""La banda superior derecha del editor de bloques (`.op-ribbon` del diseño 2.0.1).

En modo booleano muestra:
  Insertar: [( … )] [Temporizador] [● = ≠ < ≥] | [1] [0]   ···   [Copiar] [Pegar] [↶] [↷] [Limpiar]

En modo valor numérico muestra:
  Insertar: [( … )] [Número]                            ···   [Copiar] [Pegar] [↶] [↷] [Limpiar]

Cada botón de inserción admite clic (inserta en el carril o grupo activo) y arrastre (suelta en cualquier punto).
"""
from __future__ import annotations

import json
from typing import Any, Callable

from PySide6.QtCore import QMimeData, QPoint, QPointF, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QDrag, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLayout, QPushButton, QSizePolicy, QVBoxLayout, QWidget

from . import estilo, textos
from .arrastre_popup import ejecutar_arrastre
from .barra_adaptable import BarraAdaptable, PRIORIDAD_ALTA, PRIORIDAD_MEDIA
from .bloques import (_ARRASTRE, MIME, Motor, nuevo)
from .medidas_botones import ancho_boton
from .paneles import EtiquetaElidida

# Mantenidos por compatibilidad con utilidades/pruebas que consultan las tablas de botones
BOTONES = {
    "operador": [
        ("( … )", "par", "Paréntesis: agrupa bloques. Con bloques elegidos, los envuelve; sin selección, abre un grupo nuevo."),
    ],
    "tiempo": [
        ("Temporizador", "temp", "Temporizador GRAFCET (t1/X/t2): retardo al activar y/o desactivar. Edita t1, variable y t2 in-situ."),
    ],
    "comparacion": [
        ("= ≠ < ≥", "cmp", "Compara una variable numérica con un valor: = ≠ < ≤ > ≥."),
    ],
    "constante": [
        ("1", "uno", "Constante siempre verdadera (1)."),
        ("0", "cero", "Constante siempre falsa (0)."),
    ],
    "aritm": [
        ("( … )", "par", "Paréntesis: agrupa una subexpresión aritmética."),
    ],
    "numero": [
        ("Número", "num", "Inserta un número editable."),
    ],
}

_COLOR_PUNTO = {
    "cmp": "#0369a1",
}


def _icono_punto(color: str) -> QIcon:
    """Punto de color centrado para el botón Comparación."""
    pm = QPixmap(16, 16)
    pm.setDevicePixelRatio(2.0)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawEllipse(QRectF(1.0, 1.0, 6.0, 6.0))
    p.end()
    return QIcon(pm)


def _icono_temporizador() -> QIcon:
    """Trazo del juego de la aplicación a 2×. Su original revisable está en recursos/temporizador.svg."""
    lado = estilo.E4
    pm = QPixmap(2 * lado, 2 * lado)
    pm.setDevicePixelRatio(2)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(lado / 24, lado / 24)
    p.setPen(QPen(QColor(estilo.TINTA), 1.75, Qt.PenStyle.SolidLine,
                  Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawEllipse(QRectF(4, 6, 16, 16))
    p.drawLine(QPointF(9, 2), QPointF(15, 2))
    p.drawLine(QPointF(12, 2), QPointF(12, 6))
    p.drawLine(QPointF(18, 8), QPointF(20, 6))
    aguja = QPainterPath(QPointF(12, 10))
    aguja.lineTo(12, 14)
    aguja.lineTo(15, 14)
    p.drawPath(aguja)
    p.end()
    return QIcon(pm)


class BotonCompacto(QPushButton):
    """Botón de cinta medido con la fuente y el relleno que aplica el estilo."""

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(max(26, ancho_boton(self) + 2), 26)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.sizeHint()


class BotonBloque(BotonCompacto):
    """Un botón de inserción de la cinta: clic o arrastre."""
    arrastrado = Signal()

    def __init__(self, banda: "BandaBloques", rotulo: str, clave: str, ayuda: str) -> None:
        super().__init__(rotulo)
        self.banda, self.clave = banda, clave
        self.setToolTip(ayuda)
        self.setAccessibleName(rotulo)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._origen: QPoint | None = None
        if clave == "temp":
            self.setIcon(_icono_temporizador())
            self.setIconSize(QSize(estilo.E4, estilo.E4))
        elif clave in _COLOR_PUNTO:
            self.setIcon(_icono_punto(_COLOR_PUNTO[clave]))
            self.setIconSize(QSize(8, 8))
            self.setAccessibleName("Comparación")
        f = QFont(self.font())
        if clave in ("par", "uno", "cero"):
            f = QFont(estilo.FUENTE_MONO)
            f.setBold(True)
        f.setPixelSize(12)
        self.setFont(f)

    def mousePressEvent(self, event: Any) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._origen = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: Any) -> None:  # noqa: N802
        if self._origen is not None and event.buttons() & Qt.MouseButton.LeftButton \
                and (event.position().toPoint() - self._origen).manhattanLength() >= 6:
            self._origen = None
            self.setDown(False)
            self._arrastrar()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: Any) -> None:  # noqa: N802
        self._origen = None
        super().mouseReleaseEvent(event)

    def _arrastrar(self) -> None:
        nodo = self.banda.nodo(self.clave)
        mime = self.banda.mime(nodo)
        drag = QDrag(self)
        drag.setMimeData(mime)
        motor = Motor(self.banda.fuente)
        motor.botones = False
        drag.setPixmap(motor.pixmap(nodo, 240, self.devicePixelRatioF()))
        drag.setHotSpot(QPoint(12, 12))
        _ARRASTRE["resuelto"] = False
        ejecutar_arrastre(drag, self.window())
        self.setDown(False)
        self.arrastrado.emit()


class _RotuloBanda(EtiquetaElidida):
    """Rótulo izquierdo de la cinta («Insertar:» o «Variable :=») que elide el nombre en medio conservando « :=»."""

    def __init__(self, texto: str = "Insertar:", parent: QWidget | None = None) -> None:
        super().__init__(texto, ancho_maximo=180, modo=Qt.TextElideMode.ElideMiddle)
        if parent is not None:
            self.setParent(parent)
        self.setObjectName("rotuloBanda")
        self.minimo = 48

    def paintEvent(self, evento: Any) -> None:  # noqa: N802
        del evento
        texto = self.text()
        if not texto:
            return
        fm = self.fontMetrics()
        rect = self.contentsRect()
        if texto.endswith(" :="):
            sufijo = " :="
            nombre = texto[:-len(sufijo)]
            ancho_suf = fm.horizontalAdvance(sufijo)
            hueco = max(12, rect.width() - ancho_suf)
            pintado = f"{textos.elidir(nombre, hueco, fm)}{sufijo}"
        else:
            pintado = textos.elidir(texto, max(12, rect.width()), fm)
        p = QPainter(self)
        p.setPen(self.palette().windowText().color())
        p.drawText(rect, int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), pintado)
        p.end()


class BandaBloques(QFrame):
    """Cinta fija `.op-ribbon` encima del carril de bloques: inserción a la izquierda, herramientas a la derecha.
    En poco ancho usa símbolos y reúne las herramientas que no caben en el menú de desborde."""

    insertar = Signal(object)
    alto_cambiado = Signal()

    def __init__(
        self,
        fuente: Callable[[], tuple[dict[str, tuple[str, str]], list[str]]],
        grupo: str,
        valor: bool = False,
        etapa_defecto: Callable[[], str | None] | None = None,
    ) -> None:
        super().__init__()
        self.fuente, self.grupo, self.valor, self.etapa_defecto = fuente, grupo, valor, etapa_defecto
        self.setObjectName("bandaBloques")
        self.categorias: dict[str, QLabel] = {}
        self.botones: dict[str, list[BotonBloque]] = {}
        self._herramientas: list[QPushButton] = []
        self._compacta = False
        self._rotulos: dict[QPushButton, str] = {}
        self._iconos: dict[QPushButton, QIcon] = {}
        self._iconos_herramientas: dict[QPushButton, QIcon] = {}

        self._vlay = QVBoxLayout(self)
        self._vlay.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)
        self._vlay.setContentsMargins(estilo.E2 + 2, estilo.E1 + 2, estilo.E2 + 2, estilo.E1 + 2)
        self._vlay.setSpacing(estilo.E1 + 1)

        self._fila1 = QHBoxLayout()
        self._fila1.setContentsMargins(0, 0, 0, 0)
        self._fila1.setSpacing(estilo.E1 + 1)
        self._vlay.addLayout(self._fila1)

        self._caja_ins = BarraAdaptable(
            self,
            espaciado=estilo.E1 + 1,
            espaciado_filas=estilo.E1,
            margenes=(0, 0, 0, 0),
        )
        self._caja_ins.setObjectName("cajaInsercionBanda")

        self.l_prefijo = _RotuloBanda("Insertar:", self._caja_ins)
        self._caja_ins.agregar_widget(self.l_prefijo, ident="prefijo", prioridad=PRIORIDAD_ALTA, desborde=False)

        claves = ("aritm", "numero") if valor else ("operador", "tiempo", "comparacion", "constante")
        for clave in claves:
            self.categorias[clave] = self.l_prefijo
            self.botones[clave] = []
            for texto, tipo, ayuda in BOTONES[clave]:
                b = BotonBloque(self, texto, tipo, ayuda)
                self._rotulos[b] = texto
                self._iconos[b] = b.icon()
                b.clicked.connect(lambda _=False, t=tipo: self.insertar.emit(self.nodo(t)))
                self._caja_ins.agregar_widget(b, ident=f"ins_{tipo}", prioridad=PRIORIDAD_ALTA, desborde=False)
                self.botones[clave].append(b)

        self._caja_herr = BarraAdaptable(
            self,
            espaciado=estilo.E1,
            espaciado_filas=estilo.E1,
            margenes=(0, 0, 0, 0),
            texto_mas="…",
        )
        self._caja_herr.boton_mas.setAccessibleName("Más acciones de la fórmula")
        self._caja_herr.setObjectName("cajaHerramientasBanda")

        self._fila1.addWidget(self._caja_ins, 1)
        self._fila1.addWidget(self._caja_herr)

        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.escalar()

    def fijar_prefijo(self, texto: str) -> None:
        """Actualiza el rótulo izquierdo (p. ej. `CT :=` en modo valor numérico o `Insertar:`)."""
        if texto == self.l_prefijo.text():
            return
        self.l_prefijo.setText(texto)
        self.ajustar_alto(True)

    def anadir_herramientas(self, botones: list[QPushButton], flujo: bool = True) -> None:
        """Coloca las herramientas (Copiar, Pegar, Deshacer, Rehacer, Limpiar) en el extremo derecho de la cinta."""
        for idx, b in enumerate(botones):
            b.setFocusPolicy(Qt.FocusPolicy.TabFocus)
            b.setProperty("herramienta", True)
            if b not in self._herramientas:
                self._herramientas.append(b)
                titulo = b.accessibleName() or b.text()
                b.setAccessibleName(titulo)
                self._rotulos[b] = b.text()
                self._iconos[b] = b.icon()
                clave = {"Copiar": "copiar", "Pegar": "pegar", "Limpiar": "borrar"}.get(titulo)
                if clave:
                    b.setIconSize(QSize(estilo.ICONO_MENU, estilo.ICONO_MENU))
                    self._iconos_herramientas[b] = estilo.icono(clave, estilo.TINTA_2, tam=estilo.ICONO_MENU)
            if flujo:
                self._caja_herr.agregar_widget(b, ident=f"herr_{idx}", prioridad=PRIORIDAD_MEDIA,
                                               texto_menu=b.accessibleName())
        self.escalar()

    def nodo(self, clave: str) -> dict[str, Any]:
        """Crea el bloque correspondiente a un botón de la cinta (incluye claves heredadas para compatibilidad)."""
        variables, _ = self.fuente()
        if clave == "temp":
            return nuevo("temp", t1="", pendiente=True)
        if clave in ("retardo_activar", "retardo_desactivar"):
            etapa = self.etapa_defecto() if self.etapa_defecto is not None else None
            base = nuevo("etapa", n=etapa) if etapa else None
            if clave == "retardo_desactivar":
                return nuevo("temp", t1="", t2="3s", a=base)
            return nuevo("temp", t1="3s", t2="", a=base)
        if clave == "uno":
            return nuevo("const", v=1)
        if clave == "cero":
            return nuevo("const", v=0)
        if clave == "num":
            return nuevo("num", v="1")
        if clave in ("mas", "menos", "por", "entre"):
            return nuevo("ar", op={"mas": "+", "menos": "-", "por": "*", "entre": "/"}[clave])
        if clave == "cmp":
            numericas = [n for n, (_, t) in variables.items() if t != "bool"]
            return nuevo("cmp", n=numericas[0] if numericas else None, op=">=", v="10")
        return nuevo(clave)

    def mime(self, nodo: dict[str, Any]) -> QMimeData:
        mime = QMimeData()
        mime.setData(MIME, json.dumps({"nodo": nodo, "grupo": self.grupo, "origen": None}).encode())
        return mime

    def _hoja(self) -> str:
        return (
            f"QFrame#bandaBloques {{ background: {estilo.SUPERFICIE_2}; border: 0; "
            f"border-bottom: 1px solid {estilo.BORDE_SUAVE}; border-radius: 0; }}"
            f"QFrame#cajaInsercionBanda, QFrame#cajaHerramientasBanda {{ background: transparent; border: 0; }}"
            f"QFrame#sepBanda {{ background: {estilo.BORDE}; border: 0; }}"
            f"QLabel#rotuloBanda {{ color: {estilo.TINTA_3}; font-size: {estilo.T_PEQUENA}px; "
            f"font-weight: 600; background: transparent; border: 0; padding-right: {estilo.E1}px; }}"
            f"QFrame#bandaBloques QPushButton {{ min-height: 24px; max-height: 26px; min-width: 0; padding: 0 8px; "
            f"background: {estilo.SUPERFICIE}; border: 1px solid {estilo.BORDE_FUERTE}; border-radius: {estilo.R_S}px; "
            f"color: {estilo.TINTA}; font-size: {estilo.T_PEQUENA}px; font-weight: 600; }}"
            f"QFrame#bandaBloques QPushButton[herramienta=\"true\"] {{ background: {estilo.SUPERFICIE_2}; "
            f"color: {estilo.TINTA_2}; font-size: {estilo.T_PEQUENA}px; font-weight: 500; padding: 0 7px; }}"
            f"QFrame#bandaBloques QPushButton:disabled {{ color: {estilo.DESHABILITADO}; "
            f"border-color: {estilo.BORDE}; background: {estilo.SUPERFICIE_2}; }}"
            f"QFrame#bandaBloques QPushButton:hover:enabled {{ border-color: {estilo.ACENTO}; "
            f"background: {estilo.ACENTO_SUAVE}; color: {estilo.ACENTO_OSCURO}; }}"
            f"QFrame#bandaBloques QPushButton:pressed {{ background: {estilo.ACENTO}; color: {estilo.BLANCO}; }}"
            f"QFrame#bandaBloques QPushButton[tecl=\"true\"]:focus {{ border: 2px dashed {estilo.FOCO}; padding: 0 7px; }}"
            f"QFrame#bandaBloques QPushButton[herramienta=\"true\"][tecl=\"true\"]:focus {{ padding: 0 6px; }}"
        )

    def escalar(self) -> None:
        self.setStyleSheet(self._hoja())
        self.l_prefijo.setFixedHeight(26)
        for b in [b for botones in self.botones.values() for b in botones] + self._herramientas:
            b.setFixedHeight(26)
        self.ajustar_alto(True)

    def _ancho_necesario_una_fila(self) -> int:
        botones = sum(max(26, ancho_boton(b, rotulo=t, icono=self._iconos[b]) + 2)
                      for b, t in self._rotulos.items())
        prefijo = self.l_prefijo.fontMetrics().horizontalAdvance(self.l_prefijo.text()) + 2 * estilo.E1
        return botones + prefijo + len(self._rotulos) * (estilo.E1 + 1) + 2 * (estilo.E2 + 2)

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        w_cajas = self._caja_ins.minimumSizeHint().width() + self._caja_herr.minimumSizeHint().width()
        w = w_cajas + 2 * (estilo.E2 + 2)
        return QSize(min(w, 260), self.height() or 42)

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(self._ancho_necesario_una_fila(), self.height() or 42)

    def resizeEvent(self, event: Any) -> None:  # noqa: N802
        super().resizeEvent(event)
        self.ajustar_alto()

    def showEvent(self, event: Any) -> None:  # noqa: N802
        super().showEvent(event)
        self.ajustar_alto(True)

    def ajustar_alto(self, forzar: bool = False) -> None:
        margen_h = 2 * (estilo.E2 + 2)
        ancho_util = max(1, self.width() - margen_h)
        compacta = self.width() < self._ancho_necesario_una_fila()
        if compacta != self._compacta:
            self._compacta = compacta
            if not self.valor:
                self._caja_ins.intercambiar("ins_uno", "ins_cero")
            cortos = {"par": "(…)", "temp": "", "cmp": "≥"}
            for b, rotulo in self._rotulos.items():
                if isinstance(b, BotonBloque):
                    b.setText(cortos.get(b.clave, rotulo) if compacta else rotulo)
                    b.setIcon(QIcon() if compacta and b.clave == "cmp" else self._iconos[b])
                else:
                    b.setText("" if compacta else rotulo)
                    b.setIcon(self._iconos_herramientas.get(b, self._iconos[b]) if compacta else self._iconos[b])
        self._caja_ins.poner_visible("prefijo", not compacta or self.l_prefijo.text() != "Insertar:")
        tope_prefijo = 72 if compacta else max(72, ancho_util)
        if self.l_prefijo.ancho_maximo != tope_prefijo:
            self.l_prefijo.ancho_maximo = tope_prefijo
            self.l_prefijo.updateGeometry()
        ins = self._caja_ins.sizeHint().width()
        ancho_herr = max(self._caja_herr.minimumSizeHint().width(),
                         min(self._caja_herr.sizeHint().width(), ancho_util - ins - self._fila1.spacing()))
        self._caja_herr.setFixedWidth(ancho_herr)
        alto_ins = self._caja_ins.sizeHint().height()
        alto_herr = self._caja_herr.sizeHint().height()
        self._caja_ins.setFixedHeight(alto_ins)
        self._caja_herr.setFixedHeight(alto_herr)
        margen_v = 2 * (estilo.E1 + 2)
        alto = margen_v + max(alto_ins, alto_herr)
        if forzar or self.height() != alto:
            cambio = alto != self.height()
            self.setFixedHeight(alto)
            self._caja_ins.actualizar()
            self._caja_herr.actualizar()
            if cambio:
                self.alto_cambiado.emit()
        else:
            self._caja_ins.actualizar()
            self._caja_herr.actualizar()
