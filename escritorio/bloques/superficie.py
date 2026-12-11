"""Lienzo base `_Superficie` y editor en línea `_Editor` para fichas y bloques."""
from __future__ import annotations

import copy
import json
import re
from typing import Any, Callable

from PySide6.QtCore import QEvent, QMimeData, QPoint, QPointF, QRect, QRectF, QSignalBlocker, QSize, Qt, Signal
from PySide6.QtGui import QColor, QCursor, QDrag, QPainter, QPen
from PySide6.QtWidgets import QLineEdit, QMenu, QSizePolicy, QToolTip, QWidget

from grafcet.diagnostics import DiagnosticError
from grafcet.timeutil import DURATION_LITERAL, parse_duration

from .. import estilo
from ..arrastre_popup import ejecutar_arrastre
from ..ayudas_emergentes import mostrar_ayuda
from ..textos import numero
from .arbol import OPERADORES_CMP, OP_VISIBLE, TIEMPO_ETAPA, TITULO_TIEMPOS, _cmp_solo_lectura, obtener, operando
from .arrastre import MIME, _ARRASTRE
from .dibujo import MARGEN, Motor, _Caja, ficha_cadena
from .formulas import etapa_visible, normalizar_duracion
from .modificadores import MODIFICADORES


class _Editor(QLineEdit):
    """El campo de texto que se abre sobre una pieza editable: Intro o salir lo aplica, Esc lo descarta."""
    cancelado = Signal()

    def keyPressEvent(self, event: Any) -> None:  # noqa: N802
        tecla = event.key()
        if tecla == Qt.Key.Key_Escape:
            event.accept()
            self.cancelado.emit()
        elif tecla in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            event.accept()
            self.editingFinished.emit()
        else:
            super().keyPressEvent(event)


class _Superficie(QWidget):
    """Un lienzo con bloques: los dibuja al ancho disponible (crece en alto, sin barras), abre el desplegable o el
    campo de la pieza donde se hace clic y arrastra el bloque de donde se pulsa."""
    avisa = Signal(str)
    arrastrando = Signal(bool)  # empieza y termina el arrastre de un bloque de aquí (el área avisa de que soltarlo fuera lo quita)
    elegido = Signal(object)  # se pulsó un bloque (sin arrastrarlo): su nodo (el catálogo lo inserta en la fórmula)
    mueve = False  # arrastrar un bloque lo saca de aquí (el área); en la paleta, lo copia
    campos_con_doble_clic = False
    margen: int = MARGEN

    def __init__(self, fuente: Callable[[], tuple[dict[str, tuple[str, str]], list[str]]], grupo: str = "") -> None:
        super().__init__()
        self.motor = Motor(fuente)
        self.grupo = grupo
        self._raices: list[dict[str, Any] | None] = []
        self._cajas: list[tuple[_Caja, float, float]] = []
        self._bloques: list[tuple[QRectF, tuple, Any]] = []
        self._piezas: list[tuple[QRectF, str, tuple, str]] = []
        self._alto, self._necesario, self._ancho = 40, 0.0, -1
        self._altos: dict[int, int] = {}
        self._objetivo: tuple | None = None
        self._pulsado: tuple[QPointF, Any] | None = None
        self._editor: _Editor | None = None
        self._campo_elegido: tuple[tuple, str] | None = None
        self.setMinimumWidth(80)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)

    # -- disposición
    def _maqueta(self, ancho: float) -> tuple[list[tuple[_Caja, float, float]], float]:
        raise NotImplementedError

    def _calcular(self, ancho: int) -> None:
        if ancho == self._ancho:
            return
        self.motor.reiniciar()
        self._cajas, self._alto = self._maqueta(max(ancho, 60))
        self._bloques, self._piezas = [], []
        for c, x, y in self._cajas:
            self.motor.registrar(c, x, y, self._bloques, self._piezas)
        self._necesario = max([x + c.w for c, x, y in self._cajas] or [0]) + self.margen
        self._ancho = ancho

    def invalidar(self) -> None:
        self._ancho = -1
        self._altos.clear()
        self.setMinimumHeight(self.heightForWidth(max(self.width(), 80)))
        self.updateGeometry()
        self.update()

    def ancho_necesario(self, ancho: int) -> float:
        """Hasta dónde llegan los bloques a ese ancho (si pasa de él, se saldrían del lienzo)."""
        self._calcular(ancho)
        return self._necesario

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, w: int) -> int:  # noqa: N802
        if w in self._altos:
            return self._altos[w]
        self._calcular(w)
        alto = int(self._alto)
        self._altos[w] = alto
        return alto

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(240, self.heightForWidth(240))  # fijo: un ancho que dependiera del actual no dejaría estrechar

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return QSize(80, 40)

    def resizeEvent(self, event: Any) -> None:  # noqa: N802
        super().resizeEvent(event)
        self.setMinimumHeight(self.heightForWidth(self.width()))

    # -- cambios (los de las raíces se anotan en `_fijar`)
    def _fijar(self, i: int, nueva: dict[str, Any] | None) -> None:
        self._raices[i] = nueva
        self.invalidar()

    def _validar(self, i: int, nueva: dict[str, Any] | None) -> str:
        return ""

    def _partir(self, ruta: tuple) -> tuple[int, tuple]:
        return ruta[0], tuple(ruta[1:])

    def opciones_desplegable(self, n: dict[str, Any], clave: str) -> list[tuple[str, str]]:
        """Las opciones de un desplegable: variables del papel (booleanas), etapas, variables numéricas u operadores."""
        self.motor.reiniciar()
        v, k = self.motor.vars, n["k"]
        if k == "etapa":
            return [(etapa_visible(x), x) for x in dict.fromkeys(self.motor.etapas)]
        if clave == "op":
            return [(OP_VISIBLE[o], o) for o in OPERADORES_CMP]
        if k in ("cmp", "vnum"):
            normales = [(nom, nom) for nom, (papel, tipo) in v.items() if tipo != "bool" and papel != TIEMPO_ETAPA]
            tiempos = [(nom, nom) for nom, (papel, _) in v.items() if papel == TIEMPO_ETAPA]
            return normales + tiempos
        papel = (v[n["n"]][0] if n["n"] in v else None) or n.get("papel")
        return [(nom, nom) for nom, (r, t) in v.items() if r == papel and t == "bool"]

    def elegir(self, ruta: tuple, clave: str, valor: str) -> None:
        """Elige en el desplegable de un bloque (la variable, la etapa o el operador de una comparación)."""
        i, r = self._partir(ruta)
        nueva = copy.deepcopy(self._raices[i])
        n = obtener(nueva, r)
        if n is not None and n["k"] == "cmp" and _cmp_solo_lectura(n):
            return
        if n["k"] == "cmp" and clave == "n":
            papel, tipo = self.motor.vars.get(valor, ("", ""))
            literal_de_duracion = re.fullmatch(DURATION_LITERAL, (n["v"] or "").replace(",", ".")) is not None
            if n["v"] and (tipo == "duration") != literal_de_duracion:
                n["v"] = ""
            operando(n, valor, papel == TIEMPO_ETAPA)
        else:
            n[clave] = valor
        if n["k"] == "var" and valor in self.motor.vars:
            n["papel"] = self.motor.vars[valor][0]
        self._fijar(i, nueva)

    def editar_campo(self, ruta: tuple, clave: str, texto: str) -> bool:
        """Escribe en el campo de un bloque (t1 y t2 de «temporizar», el valor de una comparación, un texto). Un
        retardo que no es una duración, o un valor que no se puede analizar, se rechaza y se avisa."""
        i, r = self._partir(ruta)
        nueva = copy.deepcopy(self._raices[i])
        n = obtener(nueva, r)
        if n["k"] == "temp":
            d = normalizar_duracion(texto)
            if d is None:
                self.avisa.emit("Retardo no válido: escribe «3s», «500ms» o déjalo vacío.")
                return False
            n[clave] = d
            if d:
                n.pop("pendiente", None)
        elif n["k"] == "num":
            v = texto.strip().replace(",", ".")
            if not re.fullmatch(r"-?\d+(?:\.\d+)?", v):
                self.avisa.emit("Escribe un número (por ejemplo 5 o 2,5).")
                return False
            n[clave] = v
        elif n["k"] == "cmp":
            if _cmp_solo_lectura(n) or clave != "v":
                return False
            t = texto.strip()
            if not t:
                n["v"] = ""
            else:
                self.motor.reiniciar()
                tipo_var = self.motor.vars.get(n.get("n") or "", ("", ""))[1]
                canon = t.replace(",", ".")
                if tipo_var == "duration":
                    try:
                        parse_duration(canon)
                    except DiagnosticError:
                        self.avisa.emit("Escribe una duración, por ejemplo 3s o 500ms.")
                        return False
                elif tipo_var == "int":
                    if not re.fullmatch(r"-?\d+", canon):
                        self.avisa.emit("Valor no válido: la variable es entera, escribe un número entero.")
                        return False
                elif not re.fullmatch(r"-?\d+(?:\.\d+)?", canon):
                    self.avisa.emit("Valor no válido: escribe un número (por ejemplo 10 o 2,5).")
                    return False
                n["v"] = canon
        else:
            n[clave] = texto.strip()
        motivo = self._validar(i, nueva)
        if motivo:
            self.avisa.emit(motivo)
            return False
        self._fijar(i, nueva)
        return True

    # -- dibujo
    def _fondo(self, p: QPainter) -> None:
        p.fillRect(self.rect(), QColor(estilo.SUPERFICIE))
        p.setPen(QPen(QColor(estilo.BORDE), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), estilo.R_M, estilo.R_M)

    def paintEvent(self, event: Any) -> None:  # noqa: N802
        self._calcular(self.width())
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._fondo(p)
        clip = event.rect().adjusted(-6, -6, 6, 6)
        izq, arr, der, abj = clip.left(), clip.top(), clip.right(), clip.bottom()
        for c, x, y in self._cajas:
            if x + c.w < izq or x > der or y + c.h < arr or y > abj:
                continue
            self.motor.pintar(p, c, x, y, None, self._objetivo)
        self._extra(p)
        p.end()

    def _extra(self, p: QPainter) -> None:
        pass

    # -- ratón
    def _bloque_en(self, pos: QPointF) -> tuple | None:
        """El bloque más interior bajo el puntero (no un hueco): su ruta completa."""
        self._calcular(self.width())
        dentro = [(r.width() * r.height(), ruta) for r, ruta, n in self._bloques if n is not None and r.contains(pos)]
        return min(dentro)[1] if dentro else None

    def ruta_en(self, pos: QPointF) -> tuple | None:
        """El sitio (hueco o bloque) más interior bajo el puntero: donde caería un bloque soltado ahí. Sobre una ficha con modificadores,
        la variable de dentro (o su hueco pendiente): lo soltado la sustituye y los modificadores se quedan."""
        self._calcular(self.width())
        dentro = [(r.width() * r.height(), ruta) for r, ruta, n in self._bloques if r.contains(pos)]
        return self._destino(min(dentro)[1]) if dentro else None

    def _destino(self, ruta: tuple) -> tuple:
        """El sitio que recibe lo soltado sobre el bloque de `ruta`: el mismo, salvo en una ficha con modificadores (se dibuja como una
        sola ficha), donde es la variable de dentro."""
        i, r = self._partir(ruta)
        try:
            n = obtener(self._raices[i], r)
        except (KeyError, IndexError):
            return ruta
        if n is None or n["k"] not in MODIFICADORES:
            return ruta
        ficha = ficha_cadena(n)
        return ruta if ficha is None else tuple(ruta) + ("a",) * len(ficha[0])

    def _ruta_arrastre(self, ruta: tuple) -> tuple:
        """Qué se lleva al arrastrar desde `ruta`: el bloque tal cual (en el área, una ficha con modificadores se lleva entera)."""
        return ruta

    def _completo_en(self, pos: QPointF) -> str:
        """El texto entero de la pieza recortada («…») que hay bajo el puntero, o vacío."""
        self._calcular(self.width())
        return next((t for r, t in self.motor.recortadas if r.contains(pos)), "")

    def event(self, ev: Any) -> bool:
        if ev.type() == QEvent.Type.ToolTip:
            texto = self._completo_en(QPointF(ev.pos()))
            if texto:
                mostrar_ayuda(ev.globalPos(), texto, self)
            else:
                QToolTip.hideText()
            return True
        return super().event(ev)

    def _pieza_en(self, pos: QPointF) -> tuple | None:
        self._calcular(self.width())
        return next(((r, t, ruta, clave) for r, t, ruta, clave in self._piezas if r.contains(pos)), None)

    def mousePressEvent(self, event: Any) -> None:  # noqa: N802
        if event.button() != Qt.MouseButton.LeftButton:
            return
        self._cerrar_editor(True)
        pos = event.position()
        pieza = self._pieza_en(pos)
        self._campo_elegido = None
        if self.campos_con_doble_clic and pieza is not None and pieza[1] == "campo":
            self._campo_elegido = (pieza[2], pieza[3])
        self._pulsado = (pos, pieza or self._bloque_en(pos), pieza is not None)

    def mouseDoubleClickEvent(self, event: Any) -> None:  # noqa: N802
        if self.campos_con_doble_clic and event.button() == Qt.MouseButton.LeftButton:
            pieza = self._pieza_en(event.position())
            if pieza is not None and pieza[1] == "campo":
                r, _, ruta, clave = pieza
                self._pulsado = None
                self._campo_elegido = (ruta, clave)
                self._abrir_editor(r, ruta, clave)
                event.accept()
                return
        super().mouseDoubleClickEvent(event)

    def mouseMoveEvent(self, event: Any) -> None:  # noqa: N802
        if self._pulsado is None or not event.buttons() & Qt.MouseButton.LeftButton:
            return
        pos, que, es_pieza = self._pulsado
        if (event.position() - pos).manhattanLength() < 6 or que is None or (es_pieza and que[1] == "boton"):
            return
        ruta = que[2] if es_pieza else que
        self._pulsado = None
        self._arrastrar(tuple(self._ruta_arrastre(tuple(ruta))))

    def mouseReleaseEvent(self, event: Any) -> None:  # noqa: N802
        if self._pulsado is None:
            return
        _, que, es_pieza = self._pulsado
        self._pulsado = None
        if es_pieza:
            r, tipo, ruta, clave = que
            if tipo == "drop":
                self._menu(ruta, clave, r)
            elif tipo == "boton":
                self._boton(ruta, clave)
            elif tipo == "mod":
                self._modificador(ruta, clave)
            elif not self.campos_con_doble_clic:
                self._abrir_editor(r, ruta, clave)
        elif que is not None:
            self._pulsado_bloque(tuple(que))

    def _boton(self, ruta: tuple, clave: str) -> None:
        pass

    def _modificador(self, ruta: tuple, clase: str) -> None:
        pass

    def _pulsado_bloque(self, ruta: tuple) -> None:
        """Un clic sobre un bloque, sin pieza: en el catálogo, lo elige para insertarlo."""
        pass

    def _menu(self, ruta: tuple, clave: str, r: QRectF) -> None:
        i, rr = self._partir(ruta)
        n = obtener(self._raices[i], rr)
        if n is not None and n["k"] == "cmp" and _cmp_solo_lectura(n):
            return
        menu = QMenu(self)
        menu.setStyleSheet(
            f"QMenu {{ background: #ffffff; color: #16263a; border: 1px solid #7b8a9c; border-radius: 6px; padding: 4px; }}"
            f"QMenu::item {{ padding: 4px 18px 4px 12px; border-radius: 4px; font-size: 12px; }}"
            f"QMenu::item:selected {{ background: #cfeee6; color: #095259; }}"
            f"QMenu::separator {{ height: 1px; background: #e2e8f0; margin: 4px 6px; }}"
        )
        ops = self.opciones_desplegable(n, clave)
        grupo_tiempos = False
        for texto, valor in ops:
            if clave == "n" and self.motor.vars.get(valor, ("", ""))[0] == TIEMPO_ETAPA and not grupo_tiempos:
                menu.addSection(TITULO_TIEMPOS)
                grupo_tiempos = True
            menu.addAction(texto, lambda v=valor: self.elegir(ruta, clave, v))
        if not ops:
            menu.addAction("(no hay ninguna: créala en el panel Variables)").setEnabled(False)
        menu.exec(self.mapToGlobal(r.bottomLeft().toPoint()))

    def _abrir_editor(self, r: QRectF, ruta: tuple, clave: str) -> None:
        if self._editor is not None:
            return
        i, rr = self._partir(ruta)
        nodo = obtener(self._raices[i], rr)
        if nodo is None or clave not in nodo:
            return
        ed = _Editor(self)
        val_ini = nodo[clave]
        if nodo["k"] in ("cmp", "num") and clave == "v":
            val_ini = numero(val_ini or "")
        ed.setText(val_ini)
        ed.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ed.setStyleSheet(
            f"QLineEdit {{ min-height: 0; max-height: 22px; padding: 0 5px; border: 1.5px solid {estilo.ACENTO}; "
            f"border-radius: 10px; background: #ffffff; color: #16263a; "
            f"font-family: {estilo.FAMILIA_MONO}; font-size: 12px; font-weight: 600; }}"
            f"QLineEdit:focus {{ min-height: 0; max-height: 22px; padding: 0 5px; border: 1.5px solid {estilo.ACENTO}; }}"
        )
        ed.setProperty("destino", (ruta, clave))
        ed.setProperty("texto_inicial", val_ini)
        ed.setGeometry(QRect(int(r.left()), int(r.top()), int(max(r.width() + 6, 46)), 22))
        ed.editingFinished.connect(lambda: self._cerrar_editor(True, ed))
        ed.cancelado.connect(lambda: self._cerrar_editor(False, ed))
        self._editor = ed
        ed.show()
        ed.setFocus()
        ed.selectAll()

    def _cerrar_editor(self, aplicar: bool, origen: _Editor | None = None) -> None:
        ed = self._editor
        if ed is None or (origen is not None and origen is not ed):
            return
        self._editor = None
        ruta, clave = ed.property("destino")
        texto = ed.text()
        with QSignalBlocker(ed):
            if ed.hasFocus() and self.campos_con_doble_clic:
                self.setFocus()
            ed.hide()
        if aplicar and texto != ed.property("texto_inicial"):
            self.editar_campo(tuple(ruta), clave, texto)
        ed.deleteLater()

    def terminar_campo(self, confirmar: bool = False) -> None:
        self._campo_elegido = None
        self._cerrar_editor(confirmar)

    def hay_campo_elegido(self) -> bool:
        return self._campo_elegido is not None

    def editar_campo_elegido(self) -> bool:
        if self._campo_elegido is None:
            return False
        self._calcular(self.width())
        for rect, tipo, ruta, clave in self._piezas:
            if tipo == "campo" and (ruta, clave) == self._campo_elegido:
                self._abrir_editor(rect, ruta, clave)
                return True
        return False

    # -- arrastrar
    def _arrastrar(self, ruta: tuple) -> None:
        i, r = self._partir(ruta)
        nodo = obtener(self._raices[i], r)
        mime = QMimeData()
        mime.setData(MIME, json.dumps({"nodo": nodo, "grupo": self.grupo,
                                       "origen": list(r) if self.mueve else None}).encode())
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.setPixmap(self.motor.pixmap(nodo, 240, self.devicePixelRatioF()))
        drag.setHotSpot(QPoint(12, 12))
        _ARRASTRE["resuelto"] = False
        if self.mueve:
            self.arrastrando.emit(True)
        try:
            ejecutar_arrastre(drag, self.window())
        finally:
            if self.mueve:
                self.arrastrando.emit(False)
        if self.mueve and not _ARRASTRE["resuelto"] and not self.rect().contains(self.mapFromGlobal(QCursor.pos())):
            self.quitar(tuple(r))  # soltado fuera del área: se quita
        self._pulsado = None
        self.invalidar()

    def quitar(self, ruta: tuple) -> None:
        pass
