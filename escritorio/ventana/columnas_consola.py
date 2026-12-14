"""Anchos de las tablas de consola, con ajustes manuales durante la vida de la ventana."""
from collections.abc import Callable

from PySide6.QtCore import QEvent, QObject
from PySide6.QtGui import QFontMetrics
from PySide6.QtWidgets import QHeaderView, QTableWidget

from .. import estilo
from .constantes import NOMBRE_MIN_TABLA


class ColumnasConsola(QObject):
    def __init__(
        self,
        tabla: QTableWidget,
        referencias: tuple[str, ...],
        cifras: tuple[int, ...],
        al_ajustar: Callable[[], None],
        *,
        abreviar_modo: bool = False,
        cortas: tuple[str, ...] = (),
    ) -> None:
        super().__init__(tabla)
        self.tabla = tabla
        self.cabecera = tabla.horizontalHeader()
        self.referencias = referencias
        self.cifras = cifras
        self.al_ajustar = al_ajustar
        self.abreviar_modo = abreviar_modo
        self.cortas = cortas  # (formas cortas de la columna 1, para cuando el nombre se queda sin sitio)
        self._manuales: dict[int, int] = {}
        self._anchos: dict[int, int] = {}
        self._minimos: dict[int, int] = {}
        self._nombre_minimo = 24
        self._modo_corto = 24
        self._repartiendo = False
        self.cabecera.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.cabecera.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.cabecera.sectionResized.connect(self._ajuste_manual)
        self.tabla.viewport().installEventFilter(self)

    def medir(self) -> None:
        """Mide las referencias una vez por escala de la interfaz."""
        cab = self.cabecera.fontMetrics()
        texto = QFontMetrics(estilo.fuente(estilo.T_PEQUENA))
        cifras = QFontMetrics(estilo.fuente_tabular(px=estilo.T_CIFRA))
        titulos = [self.tabla.horizontalHeaderItem(c).text() for c in range(self.tabla.columnCount())]
        self._nombre_minimo = max(self.cabecera.minimumSectionSize(), cab.horizontalAdvance(titulos[0]) + 8)
        for c, referencia in enumerate(self.referencias, 1):
            fm = cifras if c in self.cifras else texto
            # El delegado estándar de Temporizadores reserva 3 px a cada lado del texto.
            margen_texto = (4 if c in self.cifras else 8) if self.abreviar_modo else 6
            # El título se lee entero: al estrechar el panel, la columna no baja de él (cede el nombre).
            self._minimos[c] = cab.horizontalAdvance(titulos[c]) + 8
            self._anchos[c] = max(self._minimos[c], fm.horizontalAdvance(referencia) + margen_texto)
        if self.cortas:
            self._modo_corto = max(cab.horizontalAdvance(titulos[1]), *(texto.horizontalAdvance(t) for t in self.cortas)) + 8
        self._repartir()

    def eventFilter(self, objeto: QObject, evento: QEvent) -> bool:  # noqa: N802
        if evento.type() == QEvent.Type.Resize and evento.size().width() != evento.oldSize().width():
            self._repartir()
        return False

    def _ajuste_manual(self, columna: int, _antes: int, ancho: int) -> None:
        if self._repartiendo or columna == 0 or not self._anchos:
            return
        otras = sum(self.cabecera.sectionSize(c) for c in self._anchos if c != columna)
        disponible = self.tabla.viewport().width() - self._nombre_minimo - otras
        self._manuales[columna] = max(self.cabecera.minimumSectionSize(), min(ancho, disponible))
        self._repartir(columna)

    def _repartir(self, ajustada: int | None = None) -> None:
        ancho = self.tabla.viewport().width()
        minimo = self.cabecera.minimumSectionSize()
        if self._repartiendo or not self._anchos or ancho < minimo * self.tabla.columnCount():
            return
        anchos = self._anchos | self._manuales
        if self.cortas and 1 not in self._manuales and ancho - sum(anchos.values()) < NOMBRE_MIN_TABLA:
            anchos[1] = self._modo_corto
        reserva = self._nombre_minimo if self._manuales else NOMBRE_MIN_TABLA - 12
        reserva = min(reserva, ancho - minimo * len(anchos))
        sobra = max(0, sum(anchos.values()) + reserva - ancho)
        # Al estrechar el panel, ceden primero las columnas que conservan su ancho por defecto.
        orden = sorted(anchos, key=lambda c: (c in self._manuales, c == ajustada, -c))
        for c in orden:
            recorte = max(0, min(sobra, anchos[c] - max(minimo, self._minimos.get(c, 0))))
            anchos[c] -= recorte
            sobra -= recorte
        if self.cortas:
            self.tabla.itemDelegateForColumn(1).corto = anchos[1] < self._anchos[1]
        self._repartiendo = True
        try:
            self.cabecera.resizeSection(0, ancho - sum(anchos.values()))
            for c, px in anchos.items():
                self.cabecera.resizeSection(c, px)
        finally:
            self._repartiendo = False
        self.al_ajustar()
