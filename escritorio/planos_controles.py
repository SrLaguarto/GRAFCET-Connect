"""Barra de PLANOS, pastilla flotante de zoom y propiedades de su gráfico seleccionado."""
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import estilo
from .barra_adaptable import (
    PRIORIDAD_ALTA,
    PRIORIDAD_BAJA,
    PRIORIDAD_CRITICA,
    PRIORIDAD_MEDIA,
    BarraAdaptable,
)
from .bloques import FlowLayout
from .campos_medidos import DecimalMedido, ajustar_boton
from .componentes_comunes import MenuGrafcet

AVISO_NO_CABE = (
    "El GRAFCET no cabe en esta hoja. Cambia el tamaño de la hoja a uno más grande "
    "(p. ej. A3) o la orientación."
)



class BarraPlanos(BarraAdaptable):
    """Barra adaptable de Planos con API compatible con `actions()` y `widgetForAction()`."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(
            parent,
            salto_fila=False,
            espaciado=estilo.E2,
            margenes=(estilo.E2, estilo.E1, estilo.E2, estilo.E1),
        )
        self.setObjectName("barraPlanos")
        self._por_accion: dict[QAction, QWidget] = {}
        self._acciones: list[QAction] = []

    def registrar_accion(
        self,
        accion: QAction,
        *,
        ident: str,
        prioridad: int,
        estilo_boton: Qt.ToolButtonStyle = Qt.ToolButtonStyle.ToolButtonTextOnly,
        compacto: str | None = None,
        desborde: bool = True,
        ocultable: bool = True,
    ) -> QToolButton:
        elem = self.agregar_accion(
            accion,
            ident=ident,
            prioridad=prioridad,
            estilo_boton=estilo_boton,
            tam_icono=estilo.ICONO_BARRA,
            compacto=compacto,
            desborde=desborde,
            ocultable=ocultable,
        )
        boton = elem.widget
        boton.setFixedHeight(estilo.ALTO_CONTROL_COMPACTO)
        self._por_accion[accion] = boton
        self._acciones.append(accion)
        return boton

    def actions(self) -> list[QAction]:
        return list(self._acciones)

    def widgetForAction(self, accion: QAction) -> QWidget | None:  # noqa: N802
        return self._por_accion.get(accion)


class ControlesPlanos:
    """Organiza la barra superior en una fila adaptable y la pastilla flotante de zoom."""

    def __init__(self, pagina, raiz):
        self.p = pagina
        self._barra(raiz)
        self._crear_caja_zoom()
        self._grafico()

    def _barra(self, raiz):
        p = self.p
        p.compacto = False
        p.barra = BarraPlanos(p)
        p.barra_hoja = p.barra

        p.a_hoja = QAction("+ Añadir otra hoja", p)
        p.a_hoja.triggered.connect(p.nueva_hoja)

        slot_texto = lambda: p.editor and p.editor.anadir_texto()
        slot_centrar = lambda: p.editor and p.editor.centrar()
        slot_exportar = lambda: p.editor and p.editor.exportar()
        slot_imprimir = lambda: p.editor and p.editor.imprimir()

        # Acciones de edición disponibles por atajos y menú Editar (no ocupan la barra; decisión 6).
        p.a_deshacer = QAction("Deshacer", p)
        p.a_deshacer.triggered.connect(lambda: p.ventana.historial_plano(False))
        p.a_rehacer = QAction("Rehacer", p)
        p.a_rehacer.triggered.connect(lambda: p.ventana.historial_plano(True))
        p.a_cortar = QAction("Cortar", p)
        p.a_cortar.triggered.connect(lambda: p.portapapeles_texto("cortar"))
        p.a_copiar = QAction("Copiar", p)
        p.a_copiar.triggered.connect(lambda: p.portapapeles_texto("copiar"))
        p.a_pegar = QAction("Pegar", p)
        p.a_pegar.triggered.connect(lambda: p.portapapeles_texto("pegar"))
        p.a_borrar = QAction("Eliminar", p)
        p.a_borrar.triggered.connect(p.eliminar_seleccion_plano)

        # Grupo 1: composición (Traer GRAFCET ▾, Añadir texto, Centrar)
        p.menu_traer = MenuGrafcet(p)
        p.menu_traer.aboutToShow.connect(p._rellenar_menu_traer)
        p.a_nueva = QAction(estilo.icono("planos", estilo.ACENTO_OSCURO, tam=estilo.ICONO_BARRA), "Traer GRAFCET", p)
        p.a_nueva.setToolTip("Trae el dibujo entero, un parcial, un recinto o una selección. Si eliges una etapa de un recinto, se trae entero.")
        p.a_nueva.triggered.connect(p.traer)
        b_traer = p.barra.registrar_accion(
            p.a_nueva,
            ident="traer",
            prioridad=PRIORIDAD_ALTA,
            estilo_boton=Qt.ToolButtonStyle.ToolButtonTextBesideIcon,
            compacto="Traer",
        )
        b_traer.setObjectName("botonTraerPlanos")
        b_traer.setMenu(p.menu_traer)
        b_traer.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)

        p.a_texto = QAction("Añadir texto", p)
        p.a_texto.triggered.connect(slot_texto)
        p.barra.registrar_accion(
            p.a_texto,
            ident="texto",
            prioridad=PRIORIDAD_MEDIA,
            estilo_boton=Qt.ToolButtonStyle.ToolButtonTextOnly,
            compacto="Texto",
        )

        p.a_centrar = QAction(estilo.icono("centrar", estilo.TINTA, tam=estilo.ICONO_BARRA), "Centrar", p)
        p.a_centrar.setToolTip("Centrar el GRAFCET seleccionado en la zona útil")
        p.a_centrar.triggered.connect(slot_centrar)
        p.barra.registrar_accion(
            p.a_centrar,
            ident="centrar",
            prioridad=PRIORIDAD_BAJA,
            estilo_boton=Qt.ToolButtonStyle.ToolButtonTextBesideIcon,
            compacto="icono",
        )

        p.a_cortar_grafcet = QAction(
            estilo.icono("cuter", estilo.TINTA, tam=estilo.ICONO_BARRA), "Recortar GRAFCET", p,
        )
        p.a_cortar_grafcet.setCheckable(True)
        p.a_cortar_grafcet.setToolTip("Corta el GRAFCET arrastrando el ratón por donde quieras; lo de debajo pasa a la hoja siguiente")
        p.a_cortar_grafcet.toggled.connect(p.corte.al_alternar)
        p.barra.registrar_accion(
            p.a_cortar_grafcet,
            ident="cortar_grafcet",
            prioridad=PRIORIDAD_MEDIA,
            estilo_boton=Qt.ToolButtonStyle.ToolButtonTextBesideIcon,
            compacto="Recortar",
        )

        p.barra.agregar_espaciador(ancho_min=estilo.E2, peso=1)

        # Grupo 2: salida documental (Imprimir, Exportar como CTA primario siempre visible)
        p.a_imprimir = QAction("Imprimir…", p)
        p.a_imprimir.triggered.connect(slot_imprimir)
        b_imprimir = p.barra.registrar_accion(
            p.a_imprimir,
            ident="imprimir",
            prioridad=PRIORIDAD_MEDIA,
            estilo_boton=Qt.ToolButtonStyle.ToolButtonTextOnly,
            compacto="Imprimir",
        )
        b_imprimir.setObjectName("botonImprimirPlanos")

        p.a_exportar = QAction("Exportar…", p)
        p.a_exportar.setToolTip("Exportar el plano a PDF o SVG")
        p.a_exportar.triggered.connect(slot_exportar)
        b_exportar = p.barra.registrar_accion(
            p.a_exportar,
            ident="exportar",
            prioridad=PRIORIDAD_CRITICA,
            estilo_boton=Qt.ToolButtonStyle.ToolButtonTextOnly,
            desborde=False,
            ocultable=False,
        )
        b_exportar.setObjectName("botonExportarPlanos")
        b_exportar.setProperty("primario", True)
        raiz.addWidget(p.barra)

    def _crear_caja_zoom(self):
        p = self.p
        p.caja_zoom = QFrame(p)
        p.caja_zoom.setObjectName("barraZoom")
        p.caja_zoom.setStyleSheet(estilo.estilo_barra_zoom())
        zl = QHBoxLayout(p.caja_zoom)
        zl.setContentsMargins(2, 2, 2, 2)
        zl.setSpacing(0)

        p.a_menos = QAction("−", p)
        p.a_menos.setToolTip("Alejar")
        p.a_menos.triggered.connect(lambda: p.zoom(1 / 1.15))
        p.b_menos_zoom = QToolButton(p.caja_zoom)
        p.b_menos_zoom.setObjectName("pasoZoom")
        p.b_menos_zoom.setDefaultAction(p.a_menos)
        p.b_menos_zoom.setAccessibleName("Alejar")

        p.l_zoom = QLabel("100 %", p.caja_zoom)
        p.l_zoom.setAlignment(Qt.AlignmentFlag.AlignCenter)

        p.a_mas_zoom = QAction("+", p)
        p.a_mas_zoom.setToolTip("Acercar")
        p.a_mas_zoom.triggered.connect(lambda: p.zoom(1.15))
        p.b_mas_zoom = QToolButton(p.caja_zoom)
        p.b_mas_zoom.setObjectName("pasoZoom")
        p.b_mas_zoom.setDefaultAction(p.a_mas_zoom)
        p.b_mas_zoom.setAccessibleName("Acercar")

        p.b_encajar_zoom = QToolButton(p.caja_zoom)
        p.b_encajar_zoom.setObjectName("encajarZoomPlanos")
        p.b_encajar_zoom.setText("Ajustar")
        p.b_encajar_zoom.setIcon(estilo.icono("ajustar", estilo.TINTA, tam=20))
        p.b_encajar_zoom.setIconSize(QSize(20, 20))
        p.b_encajar_zoom.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        p.b_encajar_zoom.setToolTip("Ajustar la hoja completa a la ventana")
        p.b_encajar_zoom.setAccessibleName("Ajustar hoja")
        p.b_encajar_zoom.clicked.connect(p.ajustar_hoja)

        p.b_cajetin = QToolButton(p.caja_zoom)
        p.b_cajetin.setObjectName("cajetinZoomPlanos")
        p.b_cajetin.setText("Cajetín")
        p.b_cajetin.setIcon(estilo.icono("planos", estilo.TINTA, tam=20))
        p.b_cajetin.setIconSize(QSize(20, 20))
        p.b_cajetin.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        p.b_cajetin.setToolTip("Acercar la vista al cajetín")
        p.b_cajetin.setAccessibleName("Cajetín")
        p.b_cajetin.clicked.connect(p.enfocar_cajetin)

        for widget in (p.b_menos_zoom, p.l_zoom, p.b_mas_zoom, p.b_encajar_zoom, p.b_cajetin):
            zl.addWidget(widget)
        estilo.poner(p.caja_zoom, compacta=True)
        for hijo in p.caja_zoom.findChildren(QWidget):
            estilo.repulir(hijo)
        p.caja_zoom.adjustSize()
        p.caja_zoom.hide()

    def _grafico(self):
        p = self.p
        p.propiedades_grafico = QWidget(p)
        p.propiedades_grafico.setObjectName("propiedadesGraficoPlanos")
        p.propiedades_grafico.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        p.propiedades_grafico.hide()
        caja = QVBoxLayout(p.propiedades_grafico)
        caja.setContentsMargins(0, 0, 0, 0)
        caja.setSpacing(0)
        form = QFormLayout()
        form.setContentsMargins(estilo.E3, estilo.E3, estilo.E3, estilo.E3)
        form.setHorizontalSpacing(estilo.E3)
        form.setVerticalSpacing(estilo.E2)
        titulo = QLabel("GRAFCET seleccionado")
        titulo.setObjectName("tituloPropiedadesGrafico")
        form.addRow(titulo)
        p.tamano = DecimalMedido()
        p.tamano.setRange(50, 200)
        p.tamano.setSingleStep(10)
        p.tamano.setDecimals(0)
        p.tamano.setSuffix(" %")
        p.tamano.setValue(100)
        p.tamano.setToolTip("Tamaño impreso (50–200 %), independiente del zoom")
        p.tamano.valueChanged.connect(p.cambiar_tamano)
        form.addRow("Tamaño", p.tamano)
        fila_pre = QWidget(p.propiedades_grafico)
        lay_pre = FlowLayout(fila_pre, sep=estilo.E1)
        p.b_tamano_50 = QPushButton("1:2", fila_pre)
        p.b_tamano_100 = QPushButton("1:1", fila_pre)
        p.b_tamano_200 = QPushButton("2:1", fila_pre)
        p.b_encajar_grafico = QPushButton("Encajar", fila_pre)
        p.b_tamano_50.setToolTip("Escala 50 % (1:2)")
        p.b_tamano_100.setToolTip("Escala 100 % (1:1)")
        p.b_tamano_200.setToolTip("Escala 200 % (2:1)")
        p.b_encajar_grafico.setToolTip("Encajar y centrar en la zona útil")
        for boton, pct in ((p.b_tamano_50, 50), (p.b_tamano_100, 100), (p.b_tamano_200, 200)):
            boton.setFixedHeight(estilo.ALTO_CONTROL_COMPACTO)
            ajustar_boton(boton)
            boton.clicked.connect(lambda _=False, v=pct: p.tamano.setValue(v))
            lay_pre.addWidget(boton)
        p.b_encajar_grafico.setFixedHeight(estilo.ALTO_CONTROL_COMPACTO)
        ajustar_boton(p.b_encajar_grafico)
        p.b_encajar_grafico.clicked.connect(p.encajar_grafico)
        lay_pre.addWidget(p.b_encajar_grafico)
        form.addRow("Escala rápida", fila_pre)
        p.b_eliminar_grafico = QPushButton("Quitar del plano")
        p.b_eliminar_grafico.clicked.connect(p.eliminar_grafico)
        ajustar_boton(p.b_eliminar_grafico)
        form.addRow(p.b_eliminar_grafico)
        caja.addLayout(form)
        caja.addStretch(1)

    def escalar(self):
        """Actualiza las alturas de barra y pastilla al cambiar la escala de fuentes."""
        p = self.p
        alto = estilo.ALTO_CONTROL_COMPACTO
        p.caja_zoom.setStyleSheet(estilo.estilo_barra_zoom())
        for hijo in p.caja_zoom.findChildren(QWidget):
            estilo.repulir(hijo)
        for acc in p.barra.actions():
            w = p.barra.widgetForAction(acc)
            if w is not None:
                w.setFixedHeight(alto)
        for boton in (p.b_tamano_50, p.b_tamano_100, p.b_tamano_200, p.b_encajar_grafico):
            boton.setFixedHeight(alto)
            ajustar_boton(boton)
        p.barra.actualizar()
        p.caja_zoom.layout().invalidate()
        p.caja_zoom.adjustSize()

    def compactar(self):
        """Ajusta el ancho del inspector desplegado sin ocultar acciones de la barra."""
        p = self.p
        if p.editor is not None and p.editor.inspector_abierto:
            from .planos_plantillas import ancho_panel
            ancho = ancho_panel(p.editor)
            p.editor.mostrar_inspector(True, ancho)
