"""Widget compuesto `Programador`: catálogo, banda de categorías, área y barra contextual."""
from __future__ import annotations

from typing import Any, Callable

from PySide6.QtCore import QEvent, QRect, QSize, Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QBoxLayout, QFrame, QLabel, QLineEdit, QSizePolicy, QVBoxLayout, QWidget

from grafcet.notation import normalizar_espacios

from .. import estilo
from .arbol import PAPEL, con_texto, faltan, primer_hueco
from .area import AreaBloques
from .formulas import arbol_a_texto, etapa_visible, texto_a_arbol, texto_a_arbol_valor
from .herramientas import AsaAncho, BarraContextual, _MarcoCarril, _ZonaPapelera, _desplazable
from .paleta import PaletaBloques


class Programador(QWidget):
    """Editor de bloques de precisión 2.0.1 (`.editor-grid`):
    - Izquierda (`208 px`, `#ffffff`, borde derecho `#cdd6e0`): buscador siempre visible + catálogo plano.
    - Derecha: cinta fija `.op-ribbon` arriba + carril `.block-rail` con flujo directo, zona de papelera y barra contextual `.ctx-bar`."""

    cambiado = Signal(str)
    franja_cambiada = Signal()
    PALETA_MIN, PALETA_INICIAL, PALETA_MAX = 140, 208, 340
    CLAVE_ANCHO = "formulador/ancho_catalogo"
    CUERPO_MIN = 220

    def __init__(self, fuente: Callable[[], tuple[dict[str, tuple[str, str]], list[str]]], historial: bool = False,
                 grupo: str | None = None, valor: bool = False, compacto: bool = False,
                 etapa_defecto: Callable[[], str | None] | None = None) -> None:
        super().__init__()
        self.fuente, self.historial, self.valor = fuente, historial, valor
        self.compacto = compacto
        self._elemento_seleccionado = None
        self._firma = None
        self.grupo = grupo or f"programador-{id(self)}"
        self.al_deshacer: Callable[[], Any] | None = None
        self.al_rehacer: Callable[[], Any] | None = None
        self._pila: list[Any] = []
        self._rehecho: list[Any] = []
        self.en_fila = False
        self._adoptada = False
        self._recorte_catalogo = 0

        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)

        lay = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self._lay_cuerpo = lay
        raiz.addLayout(lay, 1)

        from ..banda_bloques import BandaBloques, BotonCompacto

        # -- Columna izquierda: catálogo con búsqueda fija siempre visible (.catalog-pane) --
        self._col_catalogo = QFrame()
        self._col_catalogo.setObjectName("colCatalogo")
        self._col_catalogo.setStyleSheet(
            "QFrame#colCatalogo { background: #ffffff; border: 0; border-right: 1px solid #cdd6e0; }"
            "QFrame#cajaBuscarCatalogo { background: #f8fafc; border: 0; border-bottom: 1px solid #e5ebf2; }"
            "QFrame#cajaBuscarCatalogo QLineEdit { min-height: 24px; max-height: 26px; font-size: 12px; "
            "padding: 2px 8px; border-radius: 4px; border: 1px solid #cdd6e0; background: #ffffff; color: #16263a; }"
            "QFrame#cajaBuscarCatalogo QLineEdit:focus { border-color: #0b6e75; }"
        )
        col = QVBoxLayout(self._col_catalogo)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)

        if valor:
            self.paleta = PaletaBloques(fuente, self.grupo, columna=True, valor=True)
            self._filtro_num = QLineEdit()
            self._filtro_num.setPlaceholderText("Filtrar numéricas…")
            self._filtro_num.setClearButtonEnabled(True)
            self._filtro_num.textChanged.connect(self.paleta.filtrar_texto)
            campo_buscar = self._filtro_num
        else:
            from ..paleta_variables import PaletaVariables
            self.paleta = PaletaVariables(fuente, self.grupo, columna=True)
            self.paleta.filtro_externo = True
            self.paleta.filtro.setPlaceholderText("Filtrar variables…")
            campo_buscar = self.paleta.filtro
            self._filtro_num = None

        self._caja_buscar = QFrame()
        self._caja_buscar.setObjectName("cajaBuscarCatalogo")
        bl = QVBoxLayout(self._caja_buscar)
        bl.setContentsMargins(8, 7, 8, 7)
        bl.setSpacing(0)
        bl.addWidget(campo_buscar)
        col.addWidget(self._caja_buscar)

        self.t_catalogo = QLabel("Variables numéricas" if valor else "Variables y etapas")
        self.t_catalogo.hide()  # reemplazado por el buscador superior siempre visible (maqueta 2.0.1)

        self.paleta.elegido.connect(self._elegido)
        self._sc_paleta = _desplazable(self.paleta)
        self._sc_paleta.setStyleSheet("QScrollArea { background: #ffffff; border: 0; }")
        self._sc_paleta.verticalScrollBar().valueChanged.connect(lambda _=0: self.ajustar_corte_catalogo())
        self._sc_paleta.installEventFilter(self)
        col.addWidget(self._sc_paleta, 1)
        lay.addWidget(self._col_catalogo)

        self.asa = AsaAncho(self._col_catalogo)
        self.asa.setFixedWidth(4)
        self.asa.movida.connect(self.poner_ancho_catalogo)
        self.asa.soltada.connect(self._recordar_ancho)
        lay.addWidget(self.asa)
        if not valor:
            self.paleta.geometria_cambiada.connect(self._medir_paleta)

        # -- Columna derecha: cinta .op-ribbon + carril .block-rail con .ctx-bar --
        derecha = QVBoxLayout()
        derecha.setContentsMargins(0, 0, 0, 0)
        derecha.setSpacing(0)

        self._fila_herr = QWidget()
        self._fila_herr.hide()
        self.herramientas = QWidget(self)
        self.herramientas.hide()

        self.banda = BandaBloques(fuente, self.grupo, valor, etapa_defecto=etapa_defecto)
        self.b_copiar = BotonCompacto("Copiar", self.banda)
        self.b_pegar = BotonCompacto("Pegar", self.banda)
        self.b_deshacer = BotonCompacto("", self.banda)
        self.b_deshacer.setIcon(estilo.icono("deshacer", estilo.TINTA_2, tam=estilo.ICONO_MENU))
        self.b_deshacer.setIconSize(QSize(estilo.ICONO_MENU, estilo.ICONO_MENU))
        self.b_deshacer.setAccessibleName("Deshacer")
        self.b_rehacer = BotonCompacto("", self.banda)
        self.b_rehacer.setIcon(estilo.icono("rehacer", estilo.TINTA_2, tam=estilo.ICONO_MENU))
        self.b_rehacer.setIconSize(QSize(estilo.ICONO_MENU, estilo.ICONO_MENU))
        self.b_rehacer.setAccessibleName("Rehacer")
        self.b_limpiar = BotonCompacto("Limpiar", self.banda)
        for b, ayuda in (
            (self.b_copiar, "Copia la fórmula entera (Ctrl+C copia el bloque elegido)"),
            (self.b_pegar, "Pega la fórmula copiada"),
            (self.b_deshacer, "Deshacer (Ctrl+Z)"),
            (self.b_rehacer, "Rehacer (Ctrl+Y)"),
            (self.b_limpiar, "Vacía la fórmula"),
        ):
            b.setToolTip(ayuda)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        self.banda.anadir_herramientas([self.b_copiar, self.b_pegar, self.b_deshacer, self.b_rehacer, self.b_limpiar], flujo=True)
        self.categorias = self.banda.categorias
        self.banda.alto_cambiado.connect(self._banda_cambiada)
        derecha.addWidget(self.banda)

        self.marco_carril = _MarcoCarril()
        mc = QVBoxLayout(self.marco_carril)
        mc.setContentsMargins(0, 0, 0, 10)
        mc.setSpacing(8)

        self.lienzo = AreaBloques(fuente, self.grupo, valor)
        self.lienzo.modificado.connect(self._tras_cambio)
        self.lienzo.avisa.connect(self._avisar)
        self.lienzo.arrastrando.connect(self._arrastrando)
        sc_lienzo = _desplazable(self.lienzo)
        sc_lienzo.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; border: 0; }")
        mc.addWidget(sc_lienzo, 1)

        # Aviso / Zona discreta de papelera sobre la barra contextual
        caja_pie = QWidget()
        caja_pie.setStyleSheet("background: transparent;")
        cpl = QVBoxLayout(caja_pie)
        cpl.setContentsMargins(12, 0, 12, 0)
        cpl.setSpacing(6)
        self.aviso = QLabel()
        self.aviso.setWordWrap(True)
        self.aviso.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.aviso.setStyleSheet("color: #b45309; font-size: 11.5px; background: transparent;")
        self.aviso.hide()
        cpl.addWidget(self.aviso)

        self.barra_ctx = BarraContextual(self.lienzo)
        self._zona_borrado = _ZonaPapelera(self.lienzo, self.barra_ctx)
        self._zona_borrado.setText("Suelta fuera del carril para eliminar este bloque")
        self._zona_borrado.setStyleSheet(
            f"color: #c62828; background: {estilo.ERROR_FONDO}; border: 1.5px dashed #e5a5a5; "
            "border-radius: 6px; padding: 6px 12px; font-size: 12px; font-weight: 600;"
        )
        self._zona_borrado.hide()
        cpl.addWidget(self.barra_ctx)
        mc.addWidget(caja_pie)
        derecha.addWidget(self.marco_carril, 1)

        # Alias para compatibilidad con código/pruebas que inspeccionan `b_envolver` y `b_quitar`
        self.b_envolver = self.barra_ctx.b_envolver
        self.b_quitar = self.barra_ctx.b_quitar
        self.pie = cpl

        lay.addLayout(derecha, 1)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.banda.insertar.connect(self.lienzo.insertar)
        self.b_copiar.clicked.connect(self.lienzo.copiar_formula)
        self.b_pegar.clicked.connect(self.lienzo.pegar_formula)
        self.b_deshacer.clicked.connect(self.deshacer)
        self.b_rehacer.clicked.connect(self.rehacer)
        self.b_limpiar.clicked.connect(self.lienzo.limpiar)
        self.lienzo.seleccion_cambiada.connect(self._herramientas_al_dia)
        self.lienzo.modificado.connect(self._herramientas_al_dia)
        QApplication.clipboard().dataChanged.connect(self._herramientas_al_dia)
        if historial:
            for atajo, f in (("Ctrl+Z", self.deshacer), ("Ctrl+Shift+Z", self.rehacer), ("Ctrl+Y", self.rehacer)):
                s = QShortcut(QKeySequence(atajo), self)
                s.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
                s.activated.connect(f)
        self.poner_ancho_catalogo(self._ancho_recordado())
        self.escalar()
        self._cargar_paleta("vnum" if valor else "variables")

    # -- herramientas y aspecto
    def showEvent(self, event: Any) -> None:  # noqa: N802
        super().showEvent(event)
        self.poner_ancho_catalogo(self._ancho_recordado())
        self._cargar_paleta(self.paleta.clave)
        self._herramientas_al_dia()
        self.ajustar_corte_catalogo()

    def eventFilter(self, objeto: Any, evento: Any) -> bool:  # noqa: N802
        if objeto is self._sc_paleta and evento.type() in (QEvent.Type.Resize, QEvent.Type.LayoutRequest):
            self.ajustar_corte_catalogo()
        return super().eventFilter(objeto, evento)

    def alto_catalogo_necesario(self) -> int:
        """Alto completo que pide la columna izquierda (buscador + catálogo sin recortar ninguna fila)."""
        if self.en_fila:
            return 0
        ancho = max(120, self._col_catalogo.width() - 2)
        alto_buscar = (
            max(self._caja_buscar.height(), self._caja_buscar.sizeHint().height())
            if not self._caja_buscar.isHidden() else 0
        )
        alto_paleta = self.paleta.heightForWidth(ancho)
        return alto_buscar + alto_paleta + estilo.E4 + estilo.E1

    def ajustar_corte_catalogo(self) -> None:
        """Recorta el margen inferior cuando hay scroll para no partir ninguna fila por la mitad."""
        sa = self._sc_paleta
        if self.en_fila:
            if self._recorte_catalogo != 0:
                self._recorte_catalogo = 0
                sa.setViewportMargins(0, 0, 0, 0)
            return
        vsb = sa.verticalScrollBar()
        if not sa.isVisible() or sa.height() <= 0:
            return
        vp_h = sa.viewport().height() + self._recorte_catalogo
        if vp_h <= 0:
            return
        sin_scroll = (not vsb.isVisible() or vsb.maximum() <= 0) or (
            self._recorte_catalogo > 0 and self.paleta.height() <= vp_h
        )
        if sin_scroll:
            if self._recorte_catalogo != 0:
                self._recorte_catalogo = 0
                sa.setViewportMargins(0, 0, 0, 0)
            return
        scroll_y = vsb.value()
        pv = self.paleta
        rects: list[QRect] = []
        if hasattr(pv, "_botones_titulo"):
            rects.extend(b.geometry() for b in pv._botones_titulo.values() if b.isVisible())
        if hasattr(pv, "_bloques"):
            rects.extend(
                QRect(round(r.x()), round(r.y()), round(r.width()), round(r.height()))
                for r, *_ in pv._bloques if hasattr(r, "y")
            )
        recorte = 0
        for rect in rects:
            arriba = rect.top() - scroll_y
            abajo = rect.bottom() + 1 - scroll_y
            if 0 <= arriba < vp_h - 2 and abajo > vp_h + 2:
                candidato = vp_h - arriba
                if 0 < candidato < vp_h - 24:
                    recorte = max(recorte, candidato)
        if recorte != self._recorte_catalogo:
            self._recorte_catalogo = recorte
            sa.setViewportMargins(0, 0, 0, recorte)

    def hideEvent(self, event: Any) -> None:  # noqa: N802
        super().hideEvent(event)

    def escalar(self) -> None:
        """Cambió la escala de letra y de controles: los botones y la banda se miden otra vez."""
        self.banda.escalar()
        self.lienzo.invalidar()
        self.paleta.invalidar()
        self._herramientas_al_dia()
        self.updateGeometry()

    def _herramientas_al_dia(self, *_: Any) -> None:
        """Actualiza los botones de la cinta y la barra contextual `.ctx-bar`."""
        hay = self.lienzo.arbol is not None
        self.b_copiar.setEnabled(hay)
        self.b_limpiar.setEnabled(hay)
        self.b_pegar.setEnabled(self.lienzo.puede_pegar())
        if self.historial:
            self.b_deshacer.setEnabled(bool(self._pila))
            self.b_rehacer.setEnabled(bool(self._rehecho))
        self.barra_ctx.actualizar()

    def _banda_cambiada(self) -> None:
        self.updateGeometry()
        self.franja_cambiada.emit()

    def _arrastrando(self, en_curso: bool) -> None:
        self._zona_borrado.setVisible(en_curso)

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return False

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        alto = self.banda.height() + self.CUERPO_MIN
        return QSize((200 if self.en_fila else self._col_catalogo.width() + self.asa.width() + 260), alto)

    def sizeHint(self) -> QSize:  # noqa: N802
        natural = super().sizeHint()
        return QSize(natural.width(), self.minimumSizeHint().height())

    # -- el catálogo: su ancho (con borde arrastrable) y su disposición
    @staticmethod
    def _ajustes() -> Any:
        from ..paleta_variables import PaletaVariables
        return PaletaVariables.ajustes

    def _ancho_recordado(self) -> int:
        ajustes = self._ajustes()
        try:
            return int(ajustes.value(self.CLAVE_ANCHO, self.PALETA_INICIAL)) if ajustes is not None else self.PALETA_INICIAL
        except (TypeError, ValueError):
            return self.PALETA_INICIAL

    def poner_ancho_catalogo(self, ancho: int) -> None:
        """Ancho del catálogo, entre `PALETA_MIN` y `PALETA_MAX` (y sin quitarle al área sus 180 px)."""
        tope = self.PALETA_MAX if self.width() < 400 else max(self.PALETA_MIN, min(self.PALETA_MAX, self.width() - 180 - self.asa.width()))
        ancho = max(self.PALETA_MIN, min(int(ancho), tope))
        if self.en_fila or ancho == self._col_catalogo.width():
            return
        self._col_catalogo.setFixedWidth(ancho)
        self.updateGeometry()

    def _recordar_ancho(self, ancho: int) -> None:
        ajustes = self._ajustes()
        if ajustes is not None:
            ajustes.setValue(self.CLAVE_ANCHO, int(ancho))
            ajustes.sync()

    def modo_fila(self, fila: bool) -> None:
        """Con la ventana baja (P1) el catálogo va **en una sola fila** sobre el área, con desplazamiento horizontal, en vez de en una
        columna a su izquierda: el panel necesita así mucho menos alto. `en_fila` dice cuál está activo."""
        if fila == self.en_fila:
            return
        self.en_fila = fila
        self._lay_cuerpo.setDirection(QBoxLayout.Direction.TopToBottom if fila else QBoxLayout.Direction.LeftToRight)
        self.paleta.columna, self.paleta.una_fila = not fila, fila
        self._sc_paleta.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded if fila else Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._sc_paleta.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff if fila else Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.asa.setVisible(not fila)
        if not fila:
            self._sc_paleta.setMinimumHeight(0)
            self._sc_paleta.setMaximumHeight(16777215)
            self.paleta.setMinimumWidth(80)
            self._sc_paleta.setMinimumWidth(0)
            self._sc_paleta.setMaximumWidth(16777215)
            self._col_catalogo.setMaximumWidth(16777215)
            self._col_catalogo.setMinimumWidth(0)
            self.poner_ancho_catalogo(self._ancho_recordado())
        else:
            self._col_catalogo.setMinimumWidth(0)
            self._col_catalogo.setMaximumWidth(16777215)
        self._cargar_paleta(self.paleta.clave)
        self.updateGeometry()
        self.franja_cambiada.emit()

    # -- paleta
    def _cargar_paleta(self, clave: str) -> None:
        """Pone las fichas del catálogo (las variables y etapas, o las numéricas)."""
        self.paleta.cargar(clave)
        self._medir_paleta()

    def _medir_paleta(self) -> None:
        if not self.en_fila:  # en columna, el ancho es el que dejó el borde arrastrable
            return
        self.paleta.invalidar()  # una fila: el ancho es el de todas las fichas juntas (el catálogo se desplaza a los lados) y el alto, el de una fila más la barra
        self.paleta.setMinimumWidth(int(self.paleta.ancho_necesario(10 ** 5)))
        ancho = 10 ** 5
        if not self.valor and self.paleta.clave == "variables" and not self.paleta.bloques():
            ancho = max(80, self._sc_paleta.viewport().width())
        alto = self.paleta.heightForWidth(ancho) + self._sc_paleta.horizontalScrollBar().sizeHint().height()
        if self._sc_paleta.minimumHeight() != alto:
            self._sc_paleta.setFixedHeight(alto)
            self.franja_cambiada.emit()

    def _elegido(self, nodo: dict[str, Any]) -> None:
        """Se pulsó una ficha del catálogo: va a la fórmula."""
        self.lienzo.insertar(nodo)

    def seleccionar_elemento(self, identificador) -> None:
        """Vacía la búsqueda al cambiar de elemento, aunque su fórmula coincida."""
        if identificador != self._elemento_seleccionado:
            self.lienzo.terminar_campo()
            self.lienzo.poner_arbol(self.lienzo.arbol)
            self._elemento_seleccionado = identificador
            if not self.valor:
                self.paleta.filtro.clear()

    def opciones(self, cajon: str) -> list[tuple[str, str]]:
        """(texto, valor) de lo que ofrece un desplegable de la paleta: variables booleanas de un papel, o etapas."""
        variables, etapas = self.fuente()
        if cajon == "etapa":
            return [(etapa_visible(x), x) for x in dict.fromkeys(etapas)]
        return [(n, n) for n, (r, t) in variables.items() if r == PAPEL[cajon] and t == "bool"]

    def refrescar(self) -> None:
        """Las variables o las etapas del modelo cambiaron (se creó, renombró, quitó o cambió de papel o tipo una
        variable): la paleta y los desplegables y colores del área se ponen al día en el acto. Sin cambios, no hace nada."""
        self._refrescar_fuente(self.fuente())

    def _refrescar_fuente(self, datos) -> None:
        firma = repr(datos)
        if firma == self._firma:
            return
        self._firma = firma
        self._cargar_paleta(self.paleta.clave)
        self.lienzo.invalidar()

    # -- texto <-> bloques
    def texto(self) -> str:
        return self.lienzo.texto()

    def poner(self, texto: str) -> None:
        """Muestra un texto (el guardado, o lo escrito a mano) como bloques, sin emitir `cambiado`. Si no se puede
        analizar, los bloques no cambian y se avisa. Si es el mismo que ya hay, no toca el árbol (salvo para releer los
        bloques de texto: una variable pudo crearse)."""
        datos = self.fuente()
        variables, etapas = datos
        self._refrescar_fuente(datos)
        try:
            if normalizar_espacios(texto) == self.texto():
                nuevo_ = self.lienzo.arbol
                if con_texto(nuevo_):
                    releido = (texto_a_arbol_valor if self.valor else texto_a_arbol)(texto, variables, etapas)
                    if arbol_a_texto(releido) == self.texto():
                        nuevo_ = releido
            else:
                nuevo_ = (texto_a_arbol_valor if self.valor else texto_a_arbol)(texto, variables, etapas)
                self._pila.clear()
                self._rehecho.clear()
        except ValueError as e:
            self._avisar(f"No se puede pasar a bloques: {e}")
            return
        self._avisar("")
        if nuevo_ != self.lienzo.arbol:
            self._fijar_arbol(nuevo_)

    def faltan_huecos(self) -> int:
        """Cuántos huecos le faltan a la fórmula del área (0 sin fórmula)."""
        return faltan(self.lienzo.arbol)

    def marcar_huecos(self, resaltar: bool) -> None:
        self.lienzo.marcar_huecos(resaltar)

    def _fijar_arbol(self, arbol: dict[str, Any] | None) -> None:
        self.lienzo.poner_arbol(arbol)
        self._herramientas_al_dia()

    def _avisar(self, texto: str) -> None:
        self._poner_aviso(texto)

    def _poner_aviso(self, texto: str) -> None:
        self.aviso.setText(texto)
        self.aviso.setVisible(bool(texto))

    def _tras_cambio(self) -> None:
        if self.historial:
            self._pila.append(self.lienzo.previo)
            self._rehecho.clear()
        self._avisar("")
        self.cambiado.emit(self.texto())

    def colocar(self, nodo: dict[str, Any]) -> bool:
        """Pone un bloque en el primer hueco del árbol (o como raíz, si está vacío). Devuelve si había sitio."""
        arbol = self.lienzo.arbol
        ruta = () if arbol is None else primer_hueco(arbol)
        return ruta is not None and self.lienzo.soltar(ruta, nodo)

    # -- deshacer
    def deshacer(self) -> None:
        """Con historial local, el último cambio de bloques; si no, lo que haya puesto `al_deshacer`."""
        if not self.historial:
            if self.al_deshacer:
                self.al_deshacer()
            return
        if self._pila:
            self._rehecho.append(self.lienzo.arbol)
            self._restaurar(self._pila.pop())

    def rehacer(self) -> None:
        if not self.historial:
            if self.al_rehacer:
                self.al_rehacer()
            return
        if self._rehecho:
            self._pila.append(self.lienzo.arbol)
            self._restaurar(self._rehecho.pop())

    def _restaurar(self, arbol: dict[str, Any] | None) -> None:
        self._fijar_arbol(arbol)
        self.cambiado.emit(self.texto())
