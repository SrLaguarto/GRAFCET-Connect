"""Pruebas unitarias de la tanda N2-B1: hoja global, MenuGrafcet, DialogoBase y envoltorios."""
from __future__ import annotations

import os
from pathlib import Path
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if Path("C:/Windows/Fonts").is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")

try:
    from PySide6.QtCore import QSize, Qt
    from PySide6.QtGui import QAction, QActionGroup
    from PySide6.QtWidgets import (
        QApplication,
        QDialogButtonBox,
        QDoubleSpinBox,
        QFormLayout,
        QInputDialog,
        QLabel,
        QLineEdit,
        QMessageBox,
        QPushButton,
        QSpinBox,
        QToolBar,
        QToolButton,
        QWidget,
    )

    QT = True
except ImportError:
    QT = False

if QT:
    from escritorio import estilo
    from escritorio.componentes_comunes import MenuGrafcet, boton_icono, es_accion_exclusiva
    from escritorio.dialogo_base import (
        DialogoBase,
        ajustar_a_pantalla,
        avisar,
        confirmar,
        pedir_entero,
        pedir_opcion,
        pedir_texto,
    )
    from escritorio.estilo_dialogos import instalar_dialogos_qt
    from tools import hoja_contactos as HC


def _primera_tinta_x(widget: QWidget) -> int:
    imagen = widget.grab().toImage()
    y_centro = imagen.height() // 2
    fondo = imagen.pixelColor(imagen.width() - 25, 4)
    for x in range(2, imagen.width() - 20):
        c = imagen.pixelColor(x, y_centro)
        diff = abs(c.red() - fondo.red()) + abs(c.green() - fondo.green()) + abs(c.blue() - fondo.blue())
        if diff > 40:
            return x
    return -1


@unittest.skipUnless(QT, "Falta PySide6")
class TestN2B1(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])
        estilo.activar_escala("normal")

    def setUp(self) -> None:
        estilo.activar_escala("normal")
        self.addCleanup(estilo.activar_escala, "normal")

    def test_N2B1_01_iconos_medidas_y_boton_icono(self) -> None:
        self.assertGreaterEqual(estilo.ICONO_BARRA, 14)
        self.assertGreaterEqual(estilo.ICONO_MENU, 14)
        self.assertEqual(estilo.ICONO_BARRA, 18)
        self.assertEqual(estilo.ICONO_MENU, 16)

        tb_btn = boton_icono("borrar", "Eliminar selección (Supr)")
        self.assertIsInstance(tb_btn, QToolButton)
        self.assertEqual(tb_btn.iconSize(), QSize(estilo.ICONO_BARRA, estilo.ICONO_BARRA))
        self.assertEqual(tb_btn.toolButtonStyle(), Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.assertEqual(tb_btn.accessibleName(), "Eliminar selección")

        pb_btn = boton_icono("ajustar", "Ajustar hoja", texto="Ajustar", clase=QPushButton)
        self.assertIsInstance(pb_btn, QPushButton)
        self.assertEqual(pb_btn.iconSize(), QSize(estilo.ICONO_BARRA, estilo.ICONO_BARRA))
        self.assertEqual(pb_btn.text(), "Ajustar")

        existente = QToolButton()
        devuelto = boton_icono(existente, "Recargar", tam=20)
        self.assertIs(devuelto, existente)
        self.assertEqual(existente.iconSize(), QSize(20, 20))

    def test_N2B1_02_hoja_global_spinbox_relleno_como_lineedit(self) -> None:
        hoja = estilo.hoja_global()
        self.assertIn("QAbstractSpinBox {", hoja)
        self.assertIn("QAbstractSpinBox QLineEdit", hoja)

        w = QWidget()
        w.setStyleSheet(hoja)
        form = QFormLayout(w)
        le = QLineEdit("500")
        sp = QSpinBox()
        sp.setRange(0, 9999)
        sp.setValue(500)
        dsp = QDoubleSpinBox()
        dsp.setRange(0.0, 9999.0)
        dsp.setValue(500.0)
        form.addRow("Texto", le)
        form.addRow("Entero", sp)
        form.addRow("Decimal", dsp)
        w.show()
        self.app.processEvents()
        self.addCleanup(w.close)

        self.assertEqual(sp.height(), estilo.ALTO_CONTROL)
        self.assertEqual(dsp.height(), estilo.ALTO_CONTROL)
        tinta_le = _primera_tinta_x(le)
        tinta_sp = _primera_tinta_x(sp)
        tinta_dsp = _primera_tinta_x(dsp)
        self.assertGreaterEqual(tinta_sp, 7)
        self.assertGreaterEqual(tinta_dsp, 7)
        self.assertLessEqual(abs(tinta_le - tinta_sp), 4)

    def test_N2B1_03_hoja_global_foco_unificado_y_enlaces_acento(self) -> None:
        hoja = estilo.hoja_global()
        self.assertEqual(estilo.FOCO, estilo.ACENTO)
        self.assertNotIn("dashed", hoja)
        self.assertIn("QWidget:focus { outline:0; }", hoja)
        self.assertIn("a { color:" + estilo.ACENTO + "; }", hoja)
        self.assertIn("border:2px solid " + estilo.ACENTO, hoja)

        lbl = QLabel('<a href="https://example.org">GitHub</a>')
        lbl.setStyleSheet(hoja)
        lbl.show()
        self.app.processEvents()
        self.addCleanup(lbl.close)

        img = lbl.grab().toImage()
        colores = {
            img.pixelColor(x, y).name()
            for x in range(img.width())
            for y in range(img.height())
        }
        self.assertIn(estilo.ACENTO, colores)
        self.assertNotIn("#0000ff", colores)

    def test_N2B1_04_hoja_global_qmenu_indicator_uniforme(self) -> None:
        hoja = estilo.hoja_global()
        esperado = f"QMenu::indicator {{ width:{estilo.ICONO_MENU}px; height:{estilo.ICONO_MENU}px; left:6px; }}"
        self.assertIn(esperado, hoja)
        self.assertIn("QMenu::icon { left:6px; }", hoja)

    def test_N2B1_05_menu_grafcet_exclusivo_vs_casilla_y_sin_doble_marca(self) -> None:
        menu = MenuGrafcet("Tipo de etapa")
        grupo = menu.agregar_grupo_exclusivo([
            ("Ordinaria", lambda: None, False),
            ("Macroetapa", lambda: None, True),
            ("Encapsulante", lambda: None, False),
        ])
        a_ord, a_macro, _ = grupo.actions()
        menu.addSeparator()
        a_ini = menu.addAction("Etapa inicial")
        a_ini.setCheckable(True)
        a_ini.setChecked(True)

        self.assertTrue(es_accion_exclusiva(a_macro))
        self.assertFalse(es_accion_exclusiva(a_ini))

        menu.popup(menu.pos())
        self.app.processEvents()
        self.addCleanup(menu.close)
        img = menu.grab().toImage()
        colores = {
            img.pixelColor(x, y).name()
            for x in range(img.width())
            for y in range(img.height())
        }
        self.assertIn(estilo.ACENTO, colores)
        self.assertIn(a_ord.actionGroup(), (grupo,))

    def test_N2B1_06_menu_grafcet_iconos_seccion_entera_o_ninguna(self) -> None:
        barra = QToolBar()
        menu = MenuGrafcet("Archivo")
        a_guardar = QAction(estilo.icono("guardar"), "Guardar", menu)
        a_guardar_como = QAction("Guardar como…", menu)
        barra.addAction(a_guardar)
        menu.addAction(a_guardar)
        menu.addAction(a_guardar_como)
        menu.addSeparator()
        a_abrir = QAction(estilo.icono("abrir"), "Abrir", menu)
        a_nuevo = QAction(estilo.icono("nuevo"), "Nuevo", menu)
        menu.addAction(a_abrir)
        menu.addAction(a_nuevo)

        menu.normalizar_secciones()
        self.assertTrue(menu.secciones_iconos_uniformes())
        self.assertFalse(a_guardar.isIconVisibleInMenu())
        self.assertFalse(a_guardar_como.isIconVisibleInMenu())
        self.assertFalse(a_guardar.icon().isNull())
        self.assertTrue(a_abrir.isIconVisibleInMenu())
        self.assertTrue(a_nuevo.isIconVisibleInMenu())

    def test_N2B1_07_dialogo_base_cabecera_pie_y_modo_solo_cerrar(self) -> None:
        dlg = DialogoBase(titulo="Propiedades", subtitulo="Datos del archivo", texto_aceptar="Guardar")
        dlg.cuerpo.addWidget(QLabel("Contenido de prueba"))
        dlg.show()
        self.app.processEvents()
        self.addCleanup(dlg.close)

        self.assertEqual(dlg.cabecera.x(), 0)
        self.assertEqual(dlg.cabecera.width(), dlg.width())
        self.assertEqual(dlg.pie.x(), 0)
        self.assertEqual(dlg.pie.width(), dlg.width())
        self.assertFalse(dlg.pie.boton_cancelar.isHidden())
        self.assertTrue(dlg.pie.boton_aceptar.property("primario"))
        self.assertLess(dlg.pie.boton_cancelar.x(), dlg.pie.boton_aceptar.x())

        dlg_cerrar = DialogoBase(titulo="Leyenda", solo_cerrar=True)
        dlg_cerrar.cuerpo.addWidget(QLabel("Ayuda"))
        dlg_cerrar.show()
        self.app.processEvents()
        self.addCleanup(dlg_cerrar.close)

        self.assertTrue(dlg_cerrar.pie.boton_cancelar.isHidden())
        self.assertEqual(dlg_cerrar.pie.boton_aceptar.text(), "Cerrar")
        self.assertFalse(dlg_cerrar.pie.boton_aceptar.property("primario"))

    def test_N2B1_08_dialogo_base_scroll_vertical_nunca_horizontal_y_acotado(self) -> None:
        dlg = DialogoBase(titulo="Largo", preferido=(2400, 1800))
        bloque = QLabel("Línea\n" * 80)
        bloque.setMinimumHeight(1400)
        dlg.cuerpo.addWidget(bloque)
        dlg.show()
        self.app.processEvents()
        self.addCleanup(dlg.close)

        disp = self.app.primaryScreen().availableGeometry()
        self.assertLessEqual(dlg.width(), disp.width() - 32)
        self.assertLessEqual(dlg.height(), disp.height() - 32)
        self.assertEqual(
            dlg.area_scroll.horizontalScrollBarPolicy(),
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff,
        )
        self.assertTrue(dlg.pie.isVisible())
        self.assertTrue(dlg.rect().contains(dlg.pie.geometry()))

        ajustado = ajustar_a_pantalla(dlg, QSize(2200, 1700))
        self.assertLessEqual(ajustado.width(), disp.width() - 32)
        self.assertLessEqual(ajustado.height(), disp.height() - 32)

    def test_N2B1_09_envoltorios_respetan_mocks_estaticos_qt(self) -> None:
        padre = QWidget()
        with mock.patch.object(QInputDialog, "getText", return_value=("Etapa 5", True)) as m_txt:
            self.assertEqual(pedir_texto("Renombrar", "Etiqueta", "1", parent=padre), ("Etapa 5", True))
            m_txt.assert_called_once()

        with mock.patch.object(QInputDialog, "getInt", return_value=(3, True)) as m_int:
            self.assertEqual(pedir_entero(padre, "Página", "Número", 1, 1, 10), (3, True))
            m_int.assert_called_once()

        with mock.patch.object(QInputDialog, "getItem", return_value=("Etapa 0", True)) as m_item:
            self.assertEqual(pedir_opcion(padre, "Conectar", "Destino", ["Etapa 0"]), ("Etapa 0", True))
            m_item.assert_called_once()

        with HC._sin_cuadros():
            self.assertEqual(confirmar(padre, "Borrar", "¿Seguro?"), QMessageBox.StandardButton.No)
            avisar(padre, "Aviso", "Mensaje")
            avisar("Info", "Todo bien", nivel="info", parent=padre)

    def test_N2B1_10_estilo_dialogos_viste_qinputdialog_cualquiera(self) -> None:
        instalar_dialogos_qt()
        dlg = QInputDialog()
        dlg.setWindowTitle("Editar valor")
        dlg.setLabelText("Nombre")
        dlg.show()
        self.app.processEvents()
        self.addCleanup(dlg.close)

        self.assertIn("QPushButton[pieDialogo=\"true\"]", dlg.styleSheet())
        caja = dlg.findChild(QDialogButtonBox)
        self.assertIsNotNone(caja)
        botones = {b.text(): b for b in caja.buttons()}
        self.assertIn("Cancelar", botones)
        self.assertIn("Aceptar", botones)
        self.assertLess(botones["Cancelar"].x(), botones["Aceptar"].x())
        self.assertEqual(botones["Aceptar"].height(), estilo.ALTO_ESTANDAR)
