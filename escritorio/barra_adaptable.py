"""Barra adaptable por prioridades, compactación progresiva, desborde en «Más» o salto de fila."""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QLabel,
    QMenu,
    QSizePolicy,
    QToolButton,
    QWidget,
)

from . import estilo

PRIORIDAD_BAJA = 10
PRIORIDAD_MEDIA = 50
PRIORIDAD_ALTA = 80
PRIORIDAD_CRITICA = 100

_TAM_ICONO_MIN = 14


def _texto_widget(widget: QWidget) -> str:
    if isinstance(widget, (QAbstractButton, QLabel)):
        return widget.text()
    return ""


def _poner_texto_widget(widget: QWidget, texto: str) -> None:
    if isinstance(widget, (QAbstractButton, QLabel)):
        widget.setText(texto)


def _medir_widget(widget: QWidget) -> tuple[int, int]:
    lay = widget.layout()
    if lay is not None:
        lay.invalidate()
        lay.activate()
    hint = widget.sizeHint()
    w = max(widget.minimumWidth(), hint.width())
    max_w = widget.maximumWidth()
    if 0 < max_w < w:
        w = max_w
    h = max(widget.minimumHeight(), hint.height())
    return max(1, w), max(1, h)


class ElementoBarra:
    """Elemento registrado en `BarraAdaptable` con prioridad, forma compacta y política de desborde."""

    def __init__(
        self,
        ident: str,
        widget: QWidget,
        *,
        prioridad: int = PRIORIDAD_MEDIA,
        solo_icono: bool = False,
        texto_corto: str | None = None,
        compactador: Callable[[bool], None] | None = None,
        desborde: bool = True,
        ocultable: bool = True,
        accion: QAction | None = None,
        texto_menu: str = "",
        indice: int = 0,
    ) -> None:
        self.ident = ident
        self.widget = widget
        self.prioridad = int(prioridad)
        self.solo_icono = bool(solo_icono)
        self.texto_corto = texto_corto
        self.compactador = compactador
        self.desborde = bool(desborde)
        self.ocultable = bool(ocultable)
        self.accion = accion
        self.texto_menu = texto_menu
        self.visible_logico = True
        self.en_compacto = False
        self.en_desborde = False
        self.oculto_por_ancho = False
        self._indice = indice
        self._estilo_normal = (
            widget.toolButtonStyle() if isinstance(widget, QToolButton) else None
        )
        self._texto_normal = _texto_widget(widget)
        self._tooltip_normal = widget.toolTip()

    @property
    def tiene_forma_compacta(self) -> bool:
        return (
            self.solo_icono
            or self.texto_corto is not None
            or self.compactador is not None
        )

    def aplicar_compacto(self, activo: bool) -> None:
        """Conmuta entre la forma normal y la compacta sin perder el texto completo ni su ayuda."""
        if activo == self.en_compacto:
            return
        if activo:
            self._texto_normal = _texto_widget(self.widget)
            self._tooltip_normal = self.widget.toolTip()
            if isinstance(self.widget, QToolButton):
                self._estilo_normal = self.widget.toolButtonStyle()
            if self.compactador is not None:
                self.compactador(True)
            if self.solo_icono:
                if isinstance(self.widget, QToolButton):
                    self.widget.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
                else:
                    _poner_texto_widget(self.widget, "")
                if not self.widget.toolTip() and self._texto_normal:
                    self.widget.setToolTip(self._texto_normal)
            if self.texto_corto is not None:
                _poner_texto_widget(self.widget, self.texto_corto)
                if not self._tooltip_normal and self._texto_normal:
                    self.widget.setToolTip(self._texto_normal)
            self.en_compacto = True
            return

        if self.compactador is not None:
            self.compactador(False)
        if isinstance(self.widget, QToolButton) and self._estilo_normal is not None:
            self.widget.setToolButtonStyle(self._estilo_normal)
        if (
            self.texto_corto is not None
            or (self.solo_icono and not isinstance(self.widget, QToolButton))
        ):
            _poner_texto_widget(self.widget, self._texto_normal)
        self.widget.setToolTip(self._tooltip_normal)
        self.en_compacto = False

    def medir_ancho(self) -> tuple[int, int]:
        return _medir_widget(self.widget)

    def etiqueta_menu(self) -> str:
        if self.texto_menu:
            return self.texto_menu
        if self.accion is not None and self.accion.text():
            return self.accion.text().replace("&", "")
        if self._texto_normal:
            return self._texto_normal
        return self.widget.accessibleName() or self.widget.toolTip() or self.ident


class _SeparadorItem:
    """Separador vertical entre grupos que se oculta si queda en un extremo o sin vecinos."""

    def __init__(self, widget: QFrame) -> None:
        self.widget = widget


class _EspaciadorItem:
    """Espaciador elástico que empuja a la derecha los elementos siguientes cuando hay sitio."""

    def __init__(self, ancho_min: int = 0, peso: int = 1) -> None:
        self.ancho_min = max(0, int(ancho_min))
        self.peso = max(1, int(peso))


def _hoja_boton_mas() -> str:
    return (
        "QToolButton#botonMasBarra {"
        f" background:{estilo.SUPERFICIE};"
        f" border:1px solid {estilo.BORDE_FUERTE};"
        f" border-radius:{estilo.R_CONTROL}px;"
        f" color:{estilo.TINTA};"
        " font-weight:600;"
        " padding:0 10px;"
        f" min-height:{estilo.ALTO_CONTROL_COMPACTO - 2}px;"
        "}"
        f"QToolButton#botonMasBarra:hover {{ background:{estilo.HOVER}; border-color:{estilo.BORDE_CONTROL}; }}"
        f"QToolButton#botonMasBarra:pressed {{ background:{estilo.PULSADO}; }}"
        f'QToolButton#botonMasBarra[tecl="true"]:focus {{ border:2px dashed {estilo.FOCO}; padding:0 9px; }}'
        "QToolButton#botonMasBarra::menu-indicator { image:none; width:0; }"
    )


class BarraAdaptable(QFrame):
    """Barra horizontal que compacta y desborda (o salta de fila) respetando la prioridad de cada control."""

    alto_cambiado = Signal(int)
    distribucion_cambiada = Signal()

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        salto_fila: bool = False,
        espaciado: int = estilo.E1,
        espaciado_filas: int = estilo.E1,
        margenes: tuple[int, int, int, int] = (estilo.E2, estilo.E1, estilo.E2, estilo.E1),
        texto_mas: str = "Más",
    ) -> None:
        super().__init__(parent)
        self._items: list[ElementoBarra | _SeparadorItem | _EspaciadorItem] = []
        self._elementos: list[ElementoBarra] = []
        self._por_id: dict[str, ElementoBarra] = {}
        self._salto_fila = bool(salto_fila)
        self._espaciado = max(0, int(espaciado))
        self._espaciado_filas = max(0, int(espaciado_filas))
        self._margenes = margenes
        self._filas_actuales = 1
        self._repartiendo = False
        self._acciones_temporales: list[QAction] = []

        self.menu_mas = QMenu(self)
        self.menu_mas.aboutToShow.connect(self._poblar_menu_mas)

        self.boton_mas = QToolButton(self)
        self.boton_mas.setObjectName("botonMasBarra")
        self.boton_mas.setText(texto_mas)
        self.boton_mas.setToolTip("Más acciones")
        self.boton_mas.setAccessibleName(texto_mas)
        self.boton_mas.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.boton_mas.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.boton_mas.setMenu(self.menu_mas)
        self.boton_mas.setStyleSheet(_hoja_boton_mas())
        self.boton_mas.setFixedHeight(estilo.ALTO_CONTROL_COMPACTO)
        self.boton_mas.hide()

        politica = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        if self._salto_fila:
            politica.setHeightForWidth(True)
        self.setSizePolicy(politica)
        self.setMinimumWidth(0)

    @property
    def elementos(self) -> list[ElementoBarra]:
        return list(self._elementos)

    @property
    def filas_actuales(self) -> int:
        return self._filas_actuales

    def agregar_widget(
        self,
        widget: QWidget,
        *,
        ident: str = "",
        prioridad: int = PRIORIDAD_MEDIA,
        compacto: str | Callable[[bool], None] | None = None,
        solo_icono: bool = False,
        texto_corto: str | None = None,
        desborde: bool = True,
        ocultable: bool | None = None,
        accion: QAction | None = None,
        texto_menu: str = "",
    ) -> ElementoBarra:
        """Registra un control ya creado con su prioridad, forma compacta y política de desborde."""
        if widget.parentWidget() is not self:
            widget.setParent(self)
        compactador: Callable[[bool], None] | None = None
        if compacto == "icono":
            solo_icono = True
        elif isinstance(compacto, str):
            texto_corto = compacto
        elif callable(compacto):
            compactador = compacto
        puede_ocultarse = bool(desborde) if ocultable is None else bool(ocultable)
        clave = ident or widget.objectName() or f"elem_{len(self._elementos)}"
        elemento = ElementoBarra(
            clave,
            widget,
            prioridad=prioridad,
            solo_icono=solo_icono,
            texto_corto=texto_corto,
            compactador=compactador,
            desborde=desborde,
            ocultable=puede_ocultarse,
            accion=accion,
            texto_menu=texto_menu,
            indice=len(self._elementos),
        )
        self._items.append(elemento)
        self._elementos.append(elemento)
        self._por_id[clave] = elemento
        if accion is not None:
            accion.changed.connect(lambda e=elemento: self._sincronizar_accion(e))
        self.actualizar()
        return elemento

    def agregar_accion(
        self,
        accion: QAction,
        *,
        ident: str = "",
        prioridad: int = PRIORIDAD_MEDIA,
        estilo_boton: Qt.ToolButtonStyle = Qt.ToolButtonStyle.ToolButtonTextBesideIcon,
        tam_icono: int = 18,
        compacto: str | Callable[[bool], None] | None = None,
        solo_icono: bool = False,
        texto_corto: str | None = None,
        desborde: bool = True,
        ocultable: bool | None = None,
    ) -> ElementoBarra:
        """Crea un `QToolButton` para `accion` con icono >= 14 px y lo añade a la barra."""
        boton = QToolButton(self)
        boton.setDefaultAction(accion)
        tam = max(_TAM_ICONO_MIN, int(tam_icono))
        boton.setIconSize(QSize(tam, tam))
        boton.setToolButtonStyle(estilo_boton)
        boton.setMinimumHeight(estilo.ALTO_CONTROL_COMPACTO)
        return self.agregar_widget(
            boton,
            ident=ident,
            prioridad=prioridad,
            compacto=compacto,
            solo_icono=solo_icono,
            texto_corto=texto_corto,
            desborde=desborde,
            ocultable=ocultable,
            accion=accion,
        )

    def agregar_separador(self) -> QFrame:
        """Añade un separador vertical que se oculta solo cuando no separa dos grupos visibles."""
        sep = QFrame(self)
        sep.setObjectName("separadorBarraAdaptable")
        sep.setFixedWidth(1)
        sep.setStyleSheet(f"background:{estilo.BORDE}; border:0;")
        self._items.append(_SeparadorItem(sep))
        self.actualizar()
        return sep

    def agregar_espaciador(self, ancho_min: int = 0, peso: int = 1) -> None:
        """Añade un hueco flexible entre grupos de elementos."""
        self._items.append(_EspaciadorItem(ancho_min=ancho_min, peso=peso))
        self.actualizar()

    def elemento(self, ident: str) -> ElementoBarra | None:
        return self._por_id.get(ident)

    def intercambiar(self, primero: str, segundo: str) -> None:
        """Intercambia dos controles registrados sin recrearlos."""
        a, b = self._por_id[primero], self._por_id[segundo]
        for lista in (self._items, self._elementos):
            i, j = lista.index(a), lista.index(b)
            lista[i], lista[j] = lista[j], lista[i]
        a._indice, b._indice = b._indice, a._indice
        self.actualizar()

    def poner_visible(self, objetivo: str | QWidget | ElementoBarra, visible: bool) -> None:
        """Controla la visibilidad lógica del elemento (distinta de la ocultación por falta de ancho)."""
        elem = self._resolver_elemento(objetivo)
        if elem is not None and elem.visible_logico != bool(visible):
            elem.visible_logico = bool(visible)
            self.actualizar()

    def visibles(self) -> list[QWidget]:
        return [
            e.widget
            for e in self._elementos
            if e.visible_logico and not e.oculto_por_ancho
        ]

    def compactados(self) -> list[ElementoBarra]:
        return [
            e
            for e in self._elementos
            if e.visible_logico and not e.oculto_por_ancho and e.en_compacto
        ]

    def en_desborde(self) -> list[ElementoBarra]:
        return [
            e
            for e in self._elementos
            if e.visible_logico and e.en_desborde
        ]

    def _resolver_elemento(self, objetivo: str | QWidget | ElementoBarra) -> ElementoBarra | None:
        if isinstance(objetivo, ElementoBarra):
            return objetivo
        if isinstance(objetivo, str):
            return self._por_id.get(objetivo)
        for elem in self._elementos:
            if elem.widget is objetivo:
                return elem
        return None

    def _sincronizar_accion(self, elem: ElementoBarra) -> None:
        if elem.accion is None or elem.en_compacto:
            return
        elem._texto_normal = _texto_widget(elem.widget)
        elem._tooltip_normal = elem.widget.toolTip()
        self.actualizar()

    def actualizar(self) -> None:
        """Recalcula compactación, desborde y geometría para el ancho actual."""
        if self._repartiendo:
            return
        self._repartiendo = True
        try:
            ancho = self.width()
            if ancho <= 0:
                ancho = self.sizeHint().width()
            if self._salto_fila:
                self._repartir_salto_fila(ancho)
            else:
                self._repartir_una_fila(ancho)
            self.distribucion_cambiada.emit()
        finally:
            self._repartiendo = False

    def _elementos_activos(self) -> list[ElementoBarra]:
        return [e for e in self._elementos if e.visible_logico]

    def _separadores_visibles(self, ocultos_incluidos: bool = False) -> set[_SeparadorItem]:
        activos: list[ElementoBarra | _SeparadorItem] = []
        for item in self._items:
            if isinstance(item, ElementoBarra):
                mostrar = item.visible_logico and (ocultos_incluidos or not item.oculto_por_ancho)
                if mostrar:
                    activos.append(item)
            elif isinstance(item, _SeparadorItem):
                activos.append(item)
        visibles: set[_SeparadorItem] = set()
        hay_elem_antes = False
        ultimo_fue_sep = False
        for i, item in enumerate(activos):
            if isinstance(item, ElementoBarra):
                hay_elem_antes = True
                ultimo_fue_sep = False
                continue
            hay_elem_despues = any(isinstance(sig, ElementoBarra) for sig in activos[i + 1 :])
            if hay_elem_antes and hay_elem_despues and not ultimo_fue_sep:
                visibles.add(item)
                ultimo_fue_sep = True
        return visibles

    def _piezas_una_fila(self, ocultos_incluidos: bool = False) -> list[tuple[object, int, int]]:
        seps = self._separadores_visibles(ocultos_incluidos=ocultos_incluidos)
        piezas: list[tuple[object, int, int]] = []
        for item in self._items:
            if isinstance(item, ElementoBarra):
                if item.visible_logico and (ocultos_incluidos or not item.oculto_por_ancho):
                    w, h = item.medir_ancho()
                    piezas.append((item, w, h))
            elif isinstance(item, _SeparadorItem):
                if item in seps:
                    piezas.append((item, 1, estilo.ALTO_CONTROL_COMPACTO - 8))
            elif isinstance(item, _EspaciadorItem):
                piezas.append((item, item.ancho_min, 0))
        return piezas

    def _ancho_fila(self, incluir_mas: bool, ocultos_incluidos: bool = False) -> int:
        piezas = self._piezas_una_fila(ocultos_incluidos=ocultos_incluidos)
        izq, _, der, _ = self._margenes
        ancho = izq + der
        contables = [p for p in piezas if not isinstance(p[0], _EspaciadorItem) or p[1] > 0]
        ancho += sum(w for _, w, _ in contables)
        if len(contables) > 1:
            ancho += (len(contables) - 1) * self._espaciado
        if incluir_mas:
            w_mas, _ = _medir_widget(self.boton_mas)
            if contables:
                ancho += self._espaciado
            ancho += w_mas
        return ancho

    def _repartir_una_fila(self, ancho_total: int) -> None:
        for elem in self._elementos:
            elem.en_desborde = False
            elem.oculto_por_ancho = False
            elem.aplicar_compacto(False)
            if not elem.visible_logico:
                elem.widget.hide()

        self._compactar_hasta_caber(ancho_total)
        hay_desborde = self._desbordar_hasta_caber(ancho_total)
        self._colocar_una_fila(ancho_total, hay_desborde)

    def _compactar_hasta_caber(self, ancho_total: int) -> None:
        if self._ancho_fila(False) <= ancho_total:
            return
        candidatos = [
            e
            for e in self._elementos_activos()
            if e.tiene_forma_compacta
        ]
        candidatos.sort(key=lambda e: (e.prioridad, -e._indice))
        for elem in candidatos:
            elem.aplicar_compacto(True)
            if self._ancho_fila(False) <= ancho_total:
                return

    def _desbordar_hasta_caber(self, ancho_total: int) -> bool:
        hay_desborde = False
        if self._ancho_fila(False) <= ancho_total:
            return False
        candidatos = [e for e in self._elementos_activos() if e.ocultable]
        candidatos.sort(key=lambda e: (e.prioridad, -e._indice))
        for elem in candidatos:
            elem.oculto_por_ancho = True
            if elem.desborde:
                elem.en_desborde = True
                hay_desborde = True
            if self._ancho_fila(hay_desborde) <= ancho_total:
                return hay_desborde
        return hay_desborde

    def _colocar_una_fila(self, ancho_total: int, hay_desborde: bool) -> None:
        izq, sup, der, inf = self._margenes
        seps_vis = self._separadores_visibles(ocultos_incluidos=False)
        for item in self._items:
            if isinstance(item, _SeparadorItem):
                item.widget.setVisible(item in seps_vis)
            elif isinstance(item, ElementoBarra):
                item.widget.setVisible(item.visible_logico and not item.oculto_por_ancho)

        piezas = self._piezas_una_fila(ocultos_incluidos=False)
        alto_items = max([estilo.ALTO_CONTROL_COMPACTO] + [h for _, _, h in piezas])
        if hay_desborde:
            w_mas, h_mas = _medir_widget(self.boton_mas)
            alto_items = max(alto_items, h_mas)
        else:
            w_mas = 0
        alto_total = sup + alto_items + inf
        self._aplicar_alto(alto_total, filas=1)

        sobrante = max(0, ancho_total - self._ancho_fila(hay_desborde))
        espaciadores = [p[0] for p in piezas if isinstance(p[0], _EspaciadorItem)]
        peso_total = sum(e.peso for e in espaciadores)
        reparto: dict[_EspaciadorItem, int] = {}
        if peso_total > 0 and sobrante > 0:
            usado = 0
            for idx, esp in enumerate(espaciadores):
                extra = (
                    sobrante - usado
                    if idx == len(espaciadores) - 1
                    else (sobrante * esp.peso) // peso_total
                )
                reparto[esp] = esp.ancho_min + extra
                usado += extra

        x = izq
        for obj, w, h in piezas:
            if isinstance(obj, _EspaciadorItem):
                w_esp = reparto.get(obj, obj.ancho_min)
                if w_esp > 0:
                    x += w_esp + self._espaciado
                continue
            y = sup + max(0, (alto_items - h) // 2)
            obj.widget.setGeometry(x, y, w, h)
            x += w + self._espaciado

        if hay_desborde:
            x_mas = max(x, ancho_total - der - w_mas)
            y_mas = sup + max(0, (alto_items - self.boton_mas.height()) // 2)
            self.boton_mas.setGeometry(x_mas, y_mas, w_mas, self.boton_mas.height())
            self.boton_mas.show()
            self.boton_mas.raise_()
        else:
            self.boton_mas.hide()

    def _calcular_filas(self, ancho_total: int) -> tuple[list[list[ElementoBarra | _SeparadorItem]], int]:
        izq, _, der, _ = self._margenes
        ancho_util = max(1, ancho_total - izq - der)
        filas: list[list[ElementoBarra | _SeparadorItem]] = [[]]
        ancho_actual = 0
        for item in self._items:
            if isinstance(item, _EspaciadorItem):
                continue
            if isinstance(item, ElementoBarra) and not item.visible_logico:
                continue
            w = 1 if isinstance(item, _SeparadorItem) else item.medir_ancho()[0]
            if isinstance(item, _SeparadorItem) and not filas[-1]:
                continue
            extra = (self._espaciado if filas[-1] else 0) + w
            if filas[-1] and ancho_actual + extra > ancho_util:
                if isinstance(filas[-1][-1], _SeparadorItem):
                    filas[-1].pop()
                if isinstance(item, _SeparadorItem):
                    continue
                filas.append([item])
                ancho_actual = w
            else:
                filas[-1].append(item)
                ancho_actual += extra
        if filas and filas[-1] and isinstance(filas[-1][-1], _SeparadorItem):
            filas[-1].pop()
        filas_limpias = [f for f in filas if f] or [[]]
        alto_fila = estilo.ALTO_CONTROL_COMPACTO
        for elem in self._elementos_activos():
            alto_fila = max(alto_fila, elem.medir_ancho()[1])
        return filas_limpias, alto_fila

    def _repartir_salto_fila(self, ancho_total: int) -> None:
        self.boton_mas.hide()
        for elem in self._elementos:
            elem.en_desborde = False
            elem.oculto_por_ancho = False
            elem.aplicar_compacto(False)
            elem.widget.setVisible(elem.visible_logico)
        self._compactar_hasta_caber(ancho_total)
        filas, alto_fila = self._calcular_filas(ancho_total)
        if len(filas) > 1:
            izq, _, der, _ = self._margenes
            ancho_util = max(1, ancho_total - izq - der)
            for elem in self._elementos_activos():
                elem.aplicar_compacto(False)
                if elem.medir_ancho()[0] > ancho_util and elem.tiene_forma_compacta:
                    elem.aplicar_compacto(True)
            filas, alto_fila = self._calcular_filas(ancho_total)

        seps_usados = {
            item
            for fila in filas
            for item in fila
            if isinstance(item, _SeparadorItem)
        }
        for item in self._items:
            if isinstance(item, _SeparadorItem):
                item.widget.setVisible(item in seps_usados)

        izq, sup, _, inf = self._margenes
        n_filas = max(1, len(filas))
        alto_total = sup + inf + n_filas * alto_fila + (n_filas - 1) * self._espaciado_filas
        self._aplicar_alto(alto_total, filas=n_filas)

        y = sup
        for fila in filas:
            x = izq
            for item in fila:
                if isinstance(item, _SeparadorItem):
                    item.widget.setGeometry(x, y + 4, 1, max(8, alto_fila - 8))
                    x += 1 + self._espaciado
                    continue
                w, h = item.medir_ancho()
                item.widget.setGeometry(x, y + max(0, (alto_fila - h) // 2), w, h)
                x += w + self._espaciado
            y += alto_fila + self._espaciado_filas

    def _aplicar_alto(self, alto_total: int, *, filas: int) -> None:
        cambio = self.minimumHeight() != alto_total or self.maximumHeight() != alto_total
        self._filas_actuales = filas
        if cambio:
            self.setMinimumHeight(alto_total)
            self.setMaximumHeight(alto_total)
            self.updateGeometry()
            self.alto_cambiado.emit(alto_total)

    def _poblar_menu_mas(self) -> None:
        self.menu_mas.clear()
        self._acciones_temporales.clear()
        pendiente_sep = False
        alguno = False
        for item in self._items:
            if isinstance(item, _SeparadorItem):
                if alguno:
                    pendiente_sep = True
                continue
            if not isinstance(item, ElementoBarra) or not item.en_desborde:
                continue
            if pendiente_sep:
                self.menu_mas.addSeparator()
                pendiente_sep = False
            alguno = True
            accion = item.accion
            if accion is None and isinstance(item.widget, QToolButton):
                accion = item.widget.defaultAction()
            if accion is not None:
                self.menu_mas.addAction(accion)
                continue
            proxy = QAction(item.etiqueta_menu(), self.menu_mas)
            if isinstance(item.widget, QAbstractButton):
                if not item.widget.icon().isNull():
                    proxy.setIcon(item.widget.icon())
                proxy.setCheckable(item.widget.isCheckable())
                proxy.setChecked(item.widget.isChecked())
                proxy.triggered.connect(lambda _=False, b=item.widget: b.click())
            proxy.setEnabled(item.widget.isEnabled())
            if item.widget.toolTip():
                proxy.setToolTip(item.widget.toolTip())
            self._acciones_temporales.append(proxy)
            self.menu_mas.addAction(proxy)

    def _ancho_normal_total(self) -> tuple[int, int]:
        estado_prev = [
            (e.en_compacto, e.oculto_por_ancho, e.en_desborde)
            for e in self._elementos
        ]
        for elem in self._elementos:
            elem.aplicar_compacto(False)
            elem.oculto_por_ancho = False
            elem.en_desborde = False
        ancho = self._ancho_fila(False, ocultos_incluidos=True)
        alto = max(
            [estilo.ALTO_CONTROL_COMPACTO]
            + [e.medir_ancho()[1] for e in self._elementos_activos()]
        )
        _, sup, _, inf = self._margenes
        for elem, (comp, oculto, desb) in zip(self._elementos, estado_prev):
            elem.aplicar_compacto(comp)
            elem.oculto_por_ancho = oculto
            elem.en_desborde = desb
        return ancho, sup + alto + inf

    def sizeHint(self) -> QSize:  # noqa: N802
        w, h = self._ancho_normal_total()
        return QSize(max(1, w), max(1, h))

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        izq, sup, der, inf = self._margenes
        estado_prev = [e.en_compacto for e in self._elementos]
        for elem in self._elementos:
            if elem.tiene_forma_compacta:
                elem.aplicar_compacto(True)
        activos = self._elementos_activos()
        if self._salto_fila:
            ancho_elems = max([0] + [e.medir_ancho()[0] for e in activos])
            ancho = izq + der + ancho_elems
        else:
            fijos = [e for e in activos if not e.ocultable]
            hay_desborde = any(e.ocultable and e.desborde for e in activos)
            ancho = izq + der + sum(e.medir_ancho()[0] for e in fijos)
            if len(fijos) > 1:
                ancho += (len(fijos) - 1) * self._espaciado
            if hay_desborde:
                w_mas, _ = _medir_widget(self.boton_mas)
                ancho += w_mas + (self._espaciado if fijos else 0)
        alto = max(
            [estilo.ALTO_CONTROL_COMPACTO]
            + [e.medir_ancho()[1] for e in activos]
        )
        for elem, comp in zip(self._elementos, estado_prev):
            elem.aplicar_compacto(comp)
        return QSize(max(1, ancho), sup + alto + inf)

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return self._salto_fila

    def heightForWidth(self, ancho: int) -> int:  # noqa: N802
        if not self._salto_fila:
            return self.sizeHint().height()
        estado_prev = [e.en_compacto for e in self._elementos]
        for elem in self._elementos:
            elem.aplicar_compacto(False)
        if self._ancho_fila(False, ocultos_incluidos=True) > ancho:
            candidatos = [e for e in self._elementos_activos() if e.tiene_forma_compacta]
            candidatos.sort(key=lambda e: (e.prioridad, -e._indice))
            for elem in candidatos:
                elem.aplicar_compacto(True)
                if self._ancho_fila(False, ocultos_incluidos=True) <= ancho:
                    break
        filas, alto_fila = self._calcular_filas(max(1, ancho))
        if len(filas) > 1:
            izq, _, der, _ = self._margenes
            ancho_util = max(1, ancho - izq - der)
            for elem in self._elementos_activos():
                elem.aplicar_compacto(False)
                if elem.medir_ancho()[0] > ancho_util and elem.tiene_forma_compacta:
                    elem.aplicar_compacto(True)
            filas, alto_fila = self._calcular_filas(max(1, ancho))
        for elem, comp in zip(self._elementos, estado_prev):
            elem.aplicar_compacto(comp)
        _, sup, _, inf = self._margenes
        n = max(1, len(filas))
        return sup + inf + n * alto_fila + (n - 1) * self._espaciado_filas

    def resizeEvent(self, event: QEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        self.actualizar()

    def showEvent(self, event: QEvent) -> None:  # noqa: N802
        super().showEvent(event)
        self.actualizar()
