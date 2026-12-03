"""Pruebas unitarias de la tanda N2-B2: barra adaptable, encuadre y textos."""
from __future__ import annotations

from decimal import Decimal
from fractions import Fraction
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if Path("C:/Windows/Fonts").is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")

try:
    from PySide6.QtCore import QRect, QRectF, QSize, Qt
    from PySide6.QtGui import QAction, QFontMetrics
    from PySide6.QtWidgets import (
        QApplication,
        QFrame,
        QGraphicsScene,
        QGraphicsView,
        QHBoxLayout,
        QLabel,
        QPushButton,
        QScrollArea,
        QToolButton,
        QWidget,
    )

    QT = True
except ImportError:
    QT = False

if QT:
    from grafcet.editor import Editor, new_grafcet_document
    from escritorio import estilo
    from escritorio.barra_adaptable import (
        PRIORIDAD_ALTA,
        PRIORIDAD_BAJA,
        PRIORIDAD_CRITICA,
        PRIORIDAD_MEDIA,
        BarraAdaptable,
    )
    from escritorio.encuadre import (
        aplicar_politica_barras,
        asegurar_visible,
        colocar_flotante,
        desregistrar_flotante,
        encajar_en_zona_util,
        flotantes_registrados,
        politicas_barras,
        registrar_flotante,
        zona_util,
    )
    from escritorio.textos import (
        TERMINOS,
        aplicar_elision,
        describir_seleccion,
        duracion,
        elidir,
        elidir_con_ayuda,
        nombre_tipo,
        numero,
        rotulo_seleccion,
        termino,
    )


def _sin_solapes(widgets: list[QWidget]) -> bool:
    for i, a in enumerate(widgets):
        for b in widgets[i + 1 :]:
            if a.geometry().intersects(b.geometry()):
                return False
    return True


def _orden_x(widgets: list[QWidget]) -> bool:
    return all(a.geometry().right() < b.geometry().left() for a, b in zip(widgets, widgets[1:]))


@unittest.skipUnless(QT, "Falta PySide6")
class TestN2B2(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])
        estilo.activar_escala("normal")

    def setUp(self) -> None:
        estilo.activar_escala("normal")
        self.addCleanup(estilo.activar_escala, "normal")

    def test_N2B2_01_barra_adaptable_ancha_y_espaciador(self) -> None:
        barra = BarraAdaptable()
        b1 = QPushButton("Traer GRAFCET")
        b2 = QPushButton("Añadir texto")
        b3 = QPushButton("Exportar…")
        barra.agregar_widget(b1, ident="traer", prioridad=PRIORIDAD_ALTA)
        barra.agregar_separador()
        barra.agregar_widget(b2, ident="texto", prioridad=PRIORIDAD_MEDIA)
        barra.agregar_espaciador()
        barra.agregar_widget(b3, ident="exportar", prioridad=PRIORIDAD_ALTA)
        barra.resize(760, 44)
        barra.actualizar()

        visibles = barra.visibles()
        self.assertEqual(visibles, [b1, b2, b3])
        self.assertTrue(barra.boton_mas.isHidden())
        self.assertEqual(barra.en_desborde(), [])
        self.assertEqual(barra.compactados(), [])
        self.assertTrue(_sin_solapes(visibles))
        self.assertTrue(_orden_x(visibles))
        self.assertGreater(b3.geometry().left(), b2.geometry().right() + 100)

    def test_N2B2_02_barra_adaptable_compacta_por_prioridad(self) -> None:
        barra = BarraAdaptable()
        a_baja = QAction(estilo.icono("centrar"), "Centrar selección", barra)
        a_alta = QAction(estilo.icono("planos"), "Traer GRAFCET", barra)
        e_baja = barra.agregar_accion(
            a_baja,
            ident="centrar",
            prioridad=PRIORIDAD_BAJA,
            solo_icono=True,
        )
        e_alta = barra.agregar_accion(
            a_alta,
            ident="traer",
            prioridad=PRIORIDAD_ALTA,
            texto_corto="Traer",
        )
        barra.resize(600, 40)
        barra.actualizar()
        ancho_normal = barra.sizeHint().width()

        ancho_intermedio = e_alta.medir_ancho()[0] + 64
        self.assertLess(ancho_intermedio, ancho_normal)
        barra.resize(ancho_intermedio, 40)
        barra.actualizar()

        self.assertTrue(e_baja.en_compacto)
        self.assertFalse(e_alta.en_compacto)
        self.assertEqual(e_baja.widget.toolButtonStyle(), Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.assertEqual(e_baja.widget.toolTip(), "Centrar selección")
        self.assertEqual(barra.en_desborde(), [])
        self.assertTrue(barra.boton_mas.isHidden())

    def test_N2B2_03_barra_adaptable_desborde_respeta_prioridad_y_menu_mas(self) -> None:
        barra = BarraAdaptable()
        disparados: list[str] = []
        a_traer = QAction(estilo.icono("planos"), "Traer GRAFCET", barra)
        a_traer.triggered.connect(lambda: disparados.append("traer"))
        a_copiar = QAction(estilo.icono("copiar"), "Copiar texto", barra)
        a_copiar.triggered.connect(lambda: disparados.append("copiar"))
        a_pegar = QAction(estilo.icono("pegar"), "Pegar texto", barra)
        a_pegar.triggered.connect(lambda: disparados.append("pegar"))
        a_exportar = QAction("Exportar plano…", barra)
        a_exportar.triggered.connect(lambda: disparados.append("exportar"))

        e_traer = barra.agregar_accion(
            a_traer,
            ident="traer",
            prioridad=PRIORIDAD_ALTA,
            desborde=False,
        )
        barra.agregar_separador()
        e_copiar = barra.agregar_accion(a_copiar, ident="copiar", prioridad=PRIORIDAD_BAJA)
        e_pegar = barra.agregar_accion(a_pegar, ident="pegar", prioridad=PRIORIDAD_MEDIA)
        barra.agregar_separador()
        e_exportar = barra.agregar_accion(
            a_exportar,
            ident="exportar",
            prioridad=PRIORIDAD_CRITICA,
            estilo_boton=Qt.ToolButtonStyle.ToolButtonTextOnly,
            desborde=False,
        )

        ancho_criticos = e_traer.medir_ancho()[0] + e_exportar.medir_ancho()[0] + 120
        barra.resize(ancho_criticos, 40)
        barra.actualizar()

        self.assertIn(e_traer.widget, barra.visibles())
        self.assertIn(e_exportar.widget, barra.visibles())
        self.assertIn(e_copiar, barra.en_desborde())
        self.assertFalse(barra.boton_mas.isHidden())
        self.assertTrue(_sin_solapes([*barra.visibles(), barra.boton_mas]))

        barra._poblar_menu_mas()
        acciones_menu = [a for a in barra.menu_mas.actions() if not a.isSeparator()]
        self.assertIn(a_copiar, acciones_menu)
        self.assertNotIn(a_exportar, acciones_menu)
        a_copiar.trigger()
        self.assertEqual(disparados, ["copiar"])
        if e_pegar not in barra.en_desborde():
            self.assertFalse(any(a.isSeparator() for a in barra.menu_mas.actions()))

    def test_N2B2_04_barra_adaptable_capsula_zoom_conserva_porcentaje(self) -> None:
        barra = BarraAdaptable()
        b_menos = QToolButton()
        b_menos.setText("−")
        l_zoom = QLabel("100 %")
        b_mas = QToolButton()
        b_mas.setText("+")
        b_ajustar = QToolButton()
        b_ajustar.setText("Centrar todo")
        b_ajustar.setIcon(estilo.icono("ajustar"))
        b_ajustar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        b_sel = QToolButton()
        b_sel.setText("Centrar selección")
        b_sel.setIcon(estilo.icono("centrar"))
        b_sel.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)

        barra.agregar_widget(b_menos, ident="menos", prioridad=PRIORIDAD_CRITICA, desborde=False)
        barra.agregar_widget(l_zoom, ident="porcentaje", prioridad=PRIORIDAD_CRITICA, desborde=False)
        barra.agregar_widget(b_mas, ident="mas", prioridad=PRIORIDAD_CRITICA, desborde=False)
        barra.agregar_widget(
            b_ajustar,
            ident="ajustar",
            prioridad=PRIORIDAD_MEDIA,
            solo_icono=True,
            desborde=False,
        )
        e_sel = barra.agregar_widget(
            b_sel,
            ident="seleccion",
            prioridad=PRIORIDAD_BAJA,
            solo_icono=True,
            desborde=False,
            ocultable=True,
        )

        barra.resize(150, 38)
        barra.actualizar()
        self.assertIn(l_zoom, barra.visibles())
        self.assertIn(b_menos, barra.visibles())
        self.assertIn(b_mas, barra.visibles())
        self.assertTrue(e_sel.oculto_por_ancho)
        self.assertTrue(barra.boton_mas.isHidden())
        self.assertTrue(_sin_solapes(barra.visibles()))

    def test_N2B2_05_barra_adaptable_salto_fila_sin_solapes(self) -> None:
        barra = BarraAdaptable(salto_fila=True)
        altos: list[int] = []
        barra.alto_cambiado.connect(altos.append)
        botones: list[QPushButton] = []
        for idx, rotulo in enumerate(
            ("Insertar: ( … )", "Temporizador", "= ≠ < ≥", "Copiar", "Pegar", "Limpiar")
        ):
            boton = QPushButton(rotulo)
            botones.append(boton)
            barra.agregar_widget(boton, ident=f"b_{idx}", prioridad=PRIORIDAD_MEDIA)

        barra.resize(700, 40)
        barra.actualizar()
        self.assertEqual(barra.filas_actuales, 1)
        alto_una_fila = barra.height()

        barra.resize(300, 40)
        barra.actualizar()
        self.assertGreaterEqual(barra.filas_actuales, 2)
        self.assertGreater(barra.height(), alto_una_fila)
        self.assertEqual(barra.heightForWidth(300), barra.height())
        self.assertTrue(altos)
        self.assertTrue(_sin_solapes(barra.visibles()))
        self.assertTrue(barra.boton_mas.isHidden())

    def test_N2B2_06_zona_util_y_colocar_flotante(self) -> None:
        vista = QGraphicsView()
        vista.resize(640, 480)
        zoom = QFrame(vista.viewport())
        lay = QHBoxLayout(zoom)
        lay.setContentsMargins(6, 4, 6, 4)
        etiqueta = QLabel("− 100 % + Ajustar hoja")
        lay.addWidget(etiqueta)
        zoom.show()

        rect_colocado = colocar_flotante(vista, zoom, esquina="arriba_derecha", margen=8)
        self.assertTrue(vista.viewport().rect().contains(rect_colocado))
        self.assertEqual(rect_colocado.right(), vista.viewport().width() - 9)

        etiqueta.setText("− 125 % + · Ajustar hoja completa · Cajetín")
        rect_remedido = colocar_flotante(vista, zoom, esquina="arriba_derecha", margen=8)
        self.assertGreater(rect_remedido.width(), rect_colocado.width())
        self.assertTrue(vista.viewport().rect().contains(rect_remedido))

        registrar_flotante(vista, zoom, borde="arriba")
        self.assertEqual(flotantes_registrados(vista), [zoom])
        util = zona_util(vista, margen=12)
        self.assertGreater(util.top(), zoom.geometry().bottom())
        self.assertFalse(util.intersects(zoom.geometry()))

        zoom.hide()
        util_sin_flotante = zona_util(vista, margen=12)
        self.assertEqual(util_sin_flotante.top(), 12)
        desregistrar_flotante(vista, zoom)
        self.assertEqual(flotantes_registrados(vista), [])

    def test_N2B2_07_encajar_en_zona_util_no_tapa_escena(self) -> None:
        escena = QGraphicsScene(0, 0, 800, 600)
        escena.addRect(0, 0, 600, 400)
        vista = QGraphicsView(escena)
        vista.resize(640, 480)

        barra_zoom = QFrame(vista.viewport())
        barra_zoom.setFixedSize(280, 44)
        barra_zoom.show()
        colocar_flotante(vista, barra_zoom, esquina="arriba_derecha", margen=8)
        registrar_flotante(vista, barra_zoom, borde="arriba")

        hoja = QRectF(0, 0, 600, 400)
        escala = encajar_en_zona_util(vista, hoja, margen=16, zoom_max=1.0)
        self.assertLessEqual(escala, 1.0)

        hoja_vp = vista.viewportTransform().mapRect(hoja)
        self.assertFalse(hoja_vp.intersects(QRectF(barra_zoom.geometry())))
        util = QRectF(zona_util(vista, margen=16))
        self.assertGreaterEqual(hoja_vp.top(), util.top() - 1.5)
        self.assertLessEqual(hoja_vp.bottom(), util.bottom() + 1.5)

    def test_N2B2_08_asegurar_visible_conserva_zoom_y_amplia_escena(self) -> None:
        escena = QGraphicsScene(0, 0, 400, 300)
        vista = QGraphicsView(escena)
        vista.resize(400, 300)
        vista.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        vista.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        vista.scale(1.2, 1.2)

        en_vista = QRectF(80, 80, 60, 40)
        h_antes = vista.horizontalScrollBar().value()
        v_antes = vista.verticalScrollBar().value()
        self.assertFalse(asegurar_visible(vista, en_vista, conservar_zoom=True))
        self.assertEqual(vista.horizontalScrollBar().value(), h_antes)
        self.assertEqual(vista.verticalScrollBar().value(), v_antes)
        self.assertAlmostEqual(vista.transform().m11(), 1.2)

        macro_fuera = QRectF(620, 420, 120, 80)
        self.assertTrue(asegurar_visible(vista, macro_fuera, conservar_zoom=True, margen=12))
        self.assertAlmostEqual(vista.transform().m11(), 1.2)
        proyectada = vista.viewportTransform().mapRect(macro_fuera)
        util = QRectF(zona_util(vista, margen=12))
        self.assertGreaterEqual(proyectada.left(), util.left() - 1.5)
        self.assertLessEqual(proyectada.right(), util.right() + 1.5)
        self.assertGreaterEqual(proyectada.top(), util.top() - 1.5)
        self.assertLessEqual(proyectada.bottom(), util.bottom() + 1.5)

        gigante = QRectF(0, 0, 900, 700)
        self.assertTrue(asegurar_visible(vista, gigante, conservar_zoom=False, margen=12))
        self.assertLess(vista.transform().m11(), 1.2)

        scroll = QScrollArea()
        scroll.resize(200, 150)
        contenido = QWidget()
        contenido.resize(600, 400)
        scroll.setWidget(contenido)
        scroll.show()
        self.app.processEvents()
        self.addCleanup(scroll.close)
        self.assertTrue(asegurar_visible(scroll, QRect(420, 260, 80, 60), margen=10))
        self.assertGreater(scroll.horizontalScrollBar().value(), 0)
        self.assertGreater(scroll.verticalScrollBar().value(), 0)

    def test_N2B2_09_politica_barras_identica_edicion_y_simulacion(self) -> None:
        escena = QGraphicsScene(0, 0, 300, 200)
        vista_ed = QGraphicsView(escena)
        vista_sim = QGraphicsView(escena)
        for v in (vista_ed, vista_sim):
            v.resize(400, 300)

        cabe = QRectF(0, 0, 200, 150)
        self.assertEqual(
            politicas_barras(vista_ed, cabe, manual=True),
            politicas_barras(vista_sim, cabe, manual=True),
        )
        self.assertEqual(
            aplicar_politica_barras(vista_sim, cabe, manual=True),
            (Qt.ScrollBarPolicy.ScrollBarAlwaysOff, Qt.ScrollBarPolicy.ScrollBarAlwaysOff),
        )

        desborda_x = QRectF(0, 0, 500, 150)
        pol_ed = aplicar_politica_barras(vista_ed, desborda_x, manual=True)
        pol_sim = aplicar_politica_barras(vista_sim, desborda_x, manual=True)
        self.assertEqual(pol_ed, pol_sim)
        self.assertEqual(
            pol_ed,
            (Qt.ScrollBarPolicy.ScrollBarAlwaysOn, Qt.ScrollBarPolicy.ScrollBarAlwaysOff),
        )

        self.assertEqual(
            politicas_barras(vista_sim, desborda_x, manual=False),
            (Qt.ScrollBarPolicy.ScrollBarAlwaysOff, Qt.ScrollBarPolicy.ScrollBarAlwaysOff),
        )

    def test_N2B2_10_elidir_centro_y_ayuda_emergente(self) -> None:
        etiqueta = QLabel()
        fuente = estilo.fuente()
        fm = QFontMetrics(fuente)
        largo = "valvula_alimentacion_deposito_principal_salida_01"

        corto = elidir(largo, 120, fm, widget=etiqueta)
        self.assertIn("…", corto)
        self.assertLessEqual(fm.horizontalAdvance(corto), 120)
        self.assertTrue(corto.startswith("val"))
        self.assertTrue(corto.endswith("01"))
        self.assertEqual(etiqueta.toolTip(), largo)

        integro, ayuda = elidir_con_ayuda("marcha", 300, fm)
        self.assertEqual(integro, "marcha")
        self.assertEqual(ayuda, "marcha")

        aplicar_elision(etiqueta, largo, ancho=110)
        self.assertEqual(etiqueta.toolTip(), largo)
        self.assertIn("…", etiqueta.text())

    def test_N2B2_11_numero_y_duracion_coma_decimal(self) -> None:
        self.assertEqual(numero(12), "12")
        self.assertEqual(numero(12.5), "12,5")
        self.assertEqual(numero(0.1 + 0.2), "0,3")
        self.assertEqual(numero(-0.0), "0")
        self.assertEqual(numero(Decimal("2.500")), "2,5")
        self.assertEqual(numero(Decimal("2"), decimales=2), "2,00")
        self.assertEqual(numero(Fraction(3, 4)), "0,75")
        self.assertEqual(numero(True), "1")
        self.assertEqual(numero(False), "0")
        self.assertEqual(numero("14.75"), "14,75")

        self.assertEqual(duracion(0), "0 s")
        self.assertEqual(duracion(3), "3 s")
        self.assertEqual(duracion(1.5), "1,5 s")
        self.assertEqual(duracion(0.1 + 0.2), "0,3 s")
        self.assertEqual(duracion(2, decimales=2), "2,00 s")
        self.assertEqual(duracion(0.25, unidad="auto"), "250 ms")
        self.assertEqual(duracion("2.5s"), "2,5 s")

    def test_N2B2_12_describir_seleccion_y_terminos(self) -> None:
        self.assertEqual(describir_seleccion([]), "")
        self.assertEqual(describir_seleccion(None), "")
        self.assertEqual(describir_seleccion(("etapa", "2")), "Etapa 2")
        self.assertEqual(describir_seleccion(("transicion", "t1")), "Transición t1")
        self.assertEqual(
            describir_seleccion(("accion", "luz", "2")),
            "Acción luz (etapa 2)",
        )
        self.assertEqual(
            describir_seleccion([("etapa", "0"), ("transicion", "t1")]),
            "Etapa 0 y transición t1",
        )
        self.assertEqual(
            rotulo_seleccion([("etapa", "0"), ("transicion", "t1")]),
            "Selección: etapa 0 y transición t1",
        )
        self.assertEqual(
            describir_seleccion(
                [("etapa", "0"), ("transicion", "t1"), ("etapa", "1"), ("etapa", "2")],
            ),
            "Etapa 0, transición t1 y 2 más",
        )

        ed = Editor(new_grafcet_document("m"))
        s0 = ed.add_step("g", "0", initial=True, at=(100, 60))
        s2 = ed.add_step("g", "2", at=(100, 200))
        t1, _ = ed.add_transition("g", "true", pre=[s0], post=[s2], at=(100, 130), label="t1")
        v_luz = ed.add_variable("luz", "output", {"kind": "bool"})
        acc = ed.add_continuous_action(s2, v_luz)
        bar_y = ed.add_bar("Y", (220, 120))
        bar_o = ed.add_bar("O", (220, 200))
        modelo_con_barras = {**ed.model, "bars": ed.presentation.get("barras", [])}

        self.assertEqual(describir_seleccion(s2, modelo_con_barras), "Etapa 2")
        self.assertEqual(describir_seleccion(t1, modelo_con_barras), "Transición t1")
        self.assertEqual(describir_seleccion(acc, modelo_con_barras), "Acción luz (etapa 2)")
        self.assertEqual(describir_seleccion([s0, t1], modelo_con_barras), "Etapa 0 y transición t1")
        self.assertEqual(describir_seleccion(bar_y, modelo_con_barras), "Barra Y")
        self.assertEqual(describir_seleccion(bar_o, modelo_con_barras), "Barra O")

        self.assertEqual(termino("tipos", "bool"), "Booleana")
        self.assertEqual(termino("tipos_cortos", "bool"), "Booleana")
        self.assertEqual(nombre_tipo({"kind": "decimal", "scale": 2}), "Decimal")
        self.assertEqual(TERMINOS["puntuacion"]["separador_decimal"], ",")
        self.assertIn("Shift", TERMINOS["prohibidos"])
