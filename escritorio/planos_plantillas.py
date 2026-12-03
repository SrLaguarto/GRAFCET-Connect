"""Coherencia y filtro de plantillas del panel derecho de PLANOS."""
from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import estilo
from .importar_plantillas import formato_iso
from .paneles import ComboElidido, PestanaPanel

ACCIONES_PLANTILLA = (
    ("Importar plantilla…", ("__accion__", "importar")),
    ("Editar plantilla…", ("__accion__", "editar")),
    ("Volver a la estándar", ("__accion__", "estandar")),
    ("Quitar plantilla", ("__accion__", "quitar")),
)


class ComboPlantillas(ComboElidido):
    def showPopup(self):
        ancho = max(
            (self.fontMetrics().horizontalAdvance(self.itemText(i)) for i in range(self.count())),
            default=0,
        ) + 4 * estilo.E2
        self.view().setMinimumWidth(max(self.width(), ancho))
        self.view().setTextElideMode(Qt.TextElideMode.ElideNone)
        super().showPopup()


def ancho_panel(editor):
    fm = editor.predeterminadas.fontMetrics()
    muestras = (
        "A4 vertical — predeterminada",
        "A3 horizontal — predeterminada",
        editor.predeterminadas.currentText(),
    )
    texto = max((fm.horizontalAdvance(m) for m in muestras if m), default=0)
    ancho_tabs = 0
    if editor.b_tab_formato is not None and editor.b_tab_cajetin is not None:
        fm_tab = editor.b_tab_formato.fontMetrics()
        ancho_tabs = (
            fm_tab.horizontalAdvance(editor.b_tab_formato.text())
            + fm_tab.horizontalAdvance(editor.b_tab_cajetin.text())
            + 2 * estilo.E3
            + 56
        )
    return max(300, texto + 2 * estilo.E3 + 64, ancho_tabs)


def anadir_acciones_plantilla(combo: ComboPlantillas, con_plantilla: bool) -> None:
    """Añade al final del desplegable, tras un separador, las acciones de plantilla."""
    if combo.count() > 0:
        combo.insertSeparator(combo.count())
    modelo = combo.model()
    for rotulo, dato in ACCIONES_PLANTILLA:
        idx = combo.count()
        combo.addItem(rotulo, dato)
        if dato[1] in ("editar", "quitar") and not con_plantilla:
            item = modelo.item(idx)
            if item is not None:
                item.setEnabled(False)


def area_integrada(editor, centro, scroll):
    editor.area = QScrollArea()
    editor.area.setObjectName("areaHojaPlanos")
    editor.area.setFocusPolicy(Qt.FocusPolicy.NoFocus)
    editor.area.setWidgetResizable(False)
    editor.area.setAlignment(Qt.AlignmentFlag.AlignCenter)
    editor.area.setWidget(editor.vista)
    centro.addWidget(editor.area, 1)

    ancho = ancho_panel(editor)
    editor.panel_inspector = QWidget()
    editor.panel_inspector.setObjectName("panelInspectorPlanos")
    lay_panel = QHBoxLayout(editor.panel_inspector)
    lay_panel.setContentsMargins(0, 0, 0, 0)
    lay_panel.setSpacing(0)

    editor.marco_inspector = QFrame()
    editor.marco_inspector.setObjectName("marcoInspectorPlanos")
    lay_marco = QVBoxLayout(editor.marco_inspector)
    lay_marco.setContentsMargins(0, 0, 0, 0)
    lay_marco.setSpacing(0)

    cab = QFrame()
    cab.setObjectName("cabeceraPanel")
    cab.setFixedHeight(36)
    cl = QHBoxLayout(cab)
    cl.setContentsMargins(10, 0, 6, 0)
    cl.setSpacing(6)
    titulo = QLabel("Propiedades")
    titulo.setObjectName("tituloPanel")
    cl.addWidget(titulo)
    cl.addStretch(1)
    editor.b_plegar_inspector = QToolButton()
    editor.b_plegar_inspector.setObjectName("botonPlegarPlanos")
    editor.b_plegar_inspector.setFixedSize(28, 28)
    editor.b_plegar_inspector.setIcon(estilo.icono("plegar_der", estilo.ACENTO, tam=16))
    editor.b_plegar_inspector.setIconSize(QSize(16, 16))
    editor.b_plegar_inspector.setToolTip("Plegar panel de propiedades")
    editor.b_plegar_inspector.setAccessibleName("Plegar propiedades")
    editor.b_plegar_inspector.setCursor(Qt.CursorShape.PointingHandCursor)
    cl.addWidget(editor.b_plegar_inspector)
    lay_marco.addWidget(cab)

    editor.propiedades = QStackedWidget()
    editor.propiedades.setObjectName("panelPropiedadesPlanos")
    editor.propiedades.addWidget(editor.panel_hoja_tabs if editor.panel_hoja_tabs is not None else scroll)
    lay_marco.addWidget(editor.propiedades, 1)

    editor.pestana_inspector = PestanaPanel("Propiedades", True)
    editor.pestana_inspector.setFixedWidth(32)
    editor.pestana_inspector.hide()

    lay_panel.addWidget(editor.marco_inspector, 1)
    lay_panel.addWidget(editor.pestana_inspector)
    centro.addWidget(editor.panel_inspector)

    editor.inspector_abierto = True

    def mostrar_inspector(abierto: bool, ancho_abierto: int | None = None):
        abierto = bool(abierto)
        editor.inspector_abierto = abierto
        w = ancho_abierto or ancho_panel(editor)
        editor.marco_inspector.setVisible(abierto)
        editor.pestana_inspector.setVisible(not abierto)
        if abierto:
            editor.panel_inspector.setFixedWidth(w)
            editor.propiedades.setFixedWidth(w - 2)
            for i in range(editor.propiedades.count()):
                editor.propiedades.widget(i).setFixedWidth(w - 6)
        else:
            editor.panel_inspector.setFixedWidth(32)
        editor.panel_inspector.updateGeometry()

    editor.mostrar_inspector = mostrar_inspector
    mostrar_inspector(True, ancho)


def fila_plantilla(editor):
    fila = QWidget()
    lay = QHBoxLayout(fila)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(0)
    editor.predeterminadas.setMinimumContentsLength(8)
    politica = editor.predeterminadas.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
    editor.predeterminadas.setSizeAdjustPolicy(politica)
    editor.predeterminadas.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
    editor.predeterminadas.setToolTip("Elige una plantilla o una acción al final del desplegable")
    lay.addWidget(editor.predeterminadas, 1)
    return fila


class PlantillasHoja:
    def __init__(self, editor):
        self.e = editor
        self.cambio = False
        self.biblioteca = []
        self._firma = None
        self._cargar_biblioteca()
        self.alinear_con_plantilla()

    def _cargar_biblioteca(self):
        from .carpetas import asegurar_carpetas, cargar_plantilla
        from grafcet.plantillas_tecnicas import PREDETERMINADAS
        try:
            rutas = sorted(asegurar_carpetas()["plantillas"].rglob("*.json"))
            for ruta in rutas:
                if ruta.name == "plantilla.json" and ruta.parent.name in PREDETERMINADAS:
                    continue
                try:
                    plantilla = cargar_plantilla(ruta)
                    self.biblioteca.append((ruta.stem, str(ruta), formato_iso(*plantilla["size"])))
                except (OSError, ValueError):
                    continue
        except OSError:
            pass

    def alinear_con_plantilla(self):
        e = self.e
        if e.plantilla is None:
            return
        formato, orientacion = formato_iso(*e.plantilla["size"])
        e._aplicar_formato_ui(formato, orientacion, e.plantilla["size"])

    def preparar(self):
        e = self.e
        formato = e._formato_actual()
        orientacion = e.orientacion.currentData()
        self.cambio = False
        if e.plantilla is None or formato_iso(*e.plantilla["size"]) != (formato, orientacion):
            if formato != "Personalizado":
                e.cargar_tecnica(formato, orientacion, 10.)
                e.offset = [0., 0.]
                e.margen.blockSignals(True)
                e.margen.setValue(10.)
                e.margen.blockSignals(False)
                self.cambio = True
        elif e.plantilla.get("source") == "GrafConnect":
            margen = e.margen.value()
            if abs(float(e.plantilla.get("margin_mm", 10)) - margen) > .001:
                e.cargar_tecnica(formato, orientacion, margen)
                self.cambio = True
        e.formato.setEnabled(True)
        e.orientacion.setEnabled(formato != "Personalizado")
        self._filtrar(formato, orientacion)

    def _filtrar(self, formato, orientacion):
        e = self.e
        propia = e.plantilla is not None and e.plantilla.get("source") != "GrafConnect"
        con_plantilla = e.plantilla is not None
        firma = (formato, orientacion, propia, con_plantilla, e.plantilla.get("source") if e.plantilla else "")
        if firma == self._firma:
            return
        self._firma = firma
        combo = e.predeterminadas
        combo.blockSignals(True)
        combo.clear()
        if propia:
            combo.addItem(e.plantilla.get("source", "Personalizada") + " — proyecto", None)
        if formato != "Personalizado":
            combo.addItem(formato + " " + orientacion + " — predeterminada", (formato, orientacion))
        for nombre, ruta, dimensiones in self.biblioteca:
            if dimensiones == (formato, orientacion):
                combo.addItem(nombre, ruta)
        anadir_acciones_plantilla(combo, con_plantilla)
        combo.setCurrentIndex(0)
        e._indice_plantilla_activo = 0
        combo.blockSignals(False)
