"""Pruebas de estilo visual v2: ayudas emergentes, foco teclado/ratón, casillas y filetes."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(1, str(ROOT / "tests"))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if Path("C:/Windows/Fonts").is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

from grafcet.builder import M
from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QCheckBox, QComboBox, QLineEdit, QPushButton
    from conexion.configuracion import Configuracion
    from escritorio import estilo
    from escritorio.ayudas_emergentes import ANCHO_MAXIMO, ayuda_html, texto_plano
    from escritorio.entradas_salidas import PanelES
    from escritorio.estilo_config_es import hoja_dialogo_es
    from escritorio.filtro_senales import ConfiguracionDirecta
    from escritorio.menu_variable import pintar_caja
    from escritorio.paneles import ANCHO_MARCADOR, CajaSeccion
    from escritorio.partes_propiedades import ConmutadorPartes


def _bombear(n: int = 5) -> None:
    app = QApplication.instance()
    for _ in range(n):
        app.processEvents()


@unittest.skipUnless(QT, "requiere PySide6")
class EstiloYFocoQt(BaseQt):
    def setUp(self):
        self._docs = tempfile.TemporaryDirectory()
        self.addCleanup(self._docs.cleanup)
        patcher = mock.patch("escritorio.carpetas.QStandardPaths.writableLocation", return_value=self._docs.name)
        patcher.start()
        self.addCleanup(patcher.stop)
        super().setUp()
        self.addCleanup(self.w.hide)

    def test_PC2_05_tooltips_claros_y_compactos(self):
        hoja = estilo.hoja_global()
        self.assertIn("QToolTip { background:#ffffff; color:#16263a;", hoja)
        corto = ayuda_html("Deshacer")
        self.assertNotIn("<table width=", corto)
        self.assertEqual(texto_plano(corto).strip(), "Deshacer")
        largo_txt = "Texto muy largo para probar el ajuste automático de línea dentro de una ayuda emergente. " * 4
        largo = ayuda_html(largo_txt)
        self.assertIn(f'width="{ANCHO_MAXIMO - 2 * estilo.E4}"', largo)
        self.assertEqual(texto_plano(largo).strip(), largo_txt.strip())

    def test_PC2_06_foco_sin_doble_borde_y_teclado_vs_raton(self):
        w, _ = self.vacio()
        w.show()
        w.activateWindow()
        hoja = estilo.hoja_global()
        self.assertIn("QWidget:focus { outline:0; }", hoja)
        self.assertNotIn("dashed", hoja)
        self.assertIn(f"QLineEdit:focus, QComboBox:focus {{ border:2px solid {estilo.ACENTO}; outline:0;", hoja)
        self.assertIn(f'QLineEdit[tecl="true"]:focus, QComboBox[tecl="true"]:focus {{ border:2px solid {estilo.FOCO}; outline:0;', hoja)
        self.assertIn(f'QPushButton[tecl="true"]:focus {{ border:2px solid {estilo.FOCO}; outline:0;', hoja)
        self.assertNotIn("QPushButton:focus {", hoja)
        campo = QLineEdit("abc", w)
        campo.show()
        QApplication.processEvents()
        QTest.mouseClick(campo, Qt.MouseButton.LeftButton)
        QApplication.processEvents()
        self.assertFalse(bool(campo.property("tecl")))
        QTest.keyClick(campo, Qt.Key.Key_Space)
        QTest.keyClick(campo, Qt.Key.Key_Left)
        self.assertFalse(bool(campo.property("tecl")))
        ev_tab = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Tab, Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(campo, ev_tab)
        self.assertTrue(QApplication.instance()._foco_teclado.teclado)
        boton = QPushButton("Probar", w)
        boton.setGeometry(20, 20, 100, estilo.ALTO_CONTROL)
        boton.show()
        QApplication.processEvents()
        QTest.mouseClick(boton, Qt.MouseButton.LeftButton)
        boton.setFocus(Qt.FocusReason.MouseFocusReason)
        QApplication.processEvents()
        self.assertFalse(bool(boton.property("tecl")))
        img_raton = boton.grab().toImage()
        borde_raton = {img_raton.pixelColor(x, boton.height() // 2).name() for x in range(4)}
        self.assertNotIn(estilo.FOCO, borde_raton)
        QApplication.sendEvent(boton, QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Tab, Qt.KeyboardModifier.NoModifier))
        boton.setFocus(Qt.FocusReason.TabFocusReason)
        QApplication.processEvents()
        self.assertTrue(bool(boton.property("tecl")))
        img_tecl = boton.grab().toImage()
        borde_tecl = {img_tecl.pixelColor(x, boton.height() // 2).name() for x in range(4)}
        self.assertIn(estilo.FOCO, borde_tecl)
        self.assertNotEqual(img_raton, img_tecl)
        combo = QComboBox(w)
        combo.addItem("motor", "motor")
        combo.setFixedSize(140, 30)
        combo.setFocus()
        combo.show()
        QApplication.processEvents()
        # No debe arrojar error al pintar con raton o teclado y conserva dimensiones
        pintar_caja(combo, "motor", "output")
        combo.setProperty("tecl", True)
        pintar_caja(combo, "motor", "output")
        w.hide()

    def test_PC2_07_checkboxes_visibles_y_sin_border_zero(self):
        hoja_es = hoja_dialogo_es()
        self.assertNotIn("QCheckBox { background:transparent; color:#16263a; border:0;", hoja_es)
        self.assertIn("QFrame#tarjetaConfigES QLabel {", hoja_es)
        estilo.hoja_global()
        caja = QCheckBox("Probar")
        caja.setStyleSheet(estilo.hoja_global())
        caja.setChecked(True)
        caja.show()
        QApplication.processEvents()
        img = caja.grab().toImage()
        encontrado = any(img.pixelColor(x, y).name() == estilo.ACENTO
                         for x in range(img.width()) for y in range(img.height()))
        self.assertTrue(encontrado, "la casilla marcada debe mostrar su fondo acento completo")
        caja.hide()
        caja.deleteLater()

    def test_PC4_08_cositas_b1_b2_b3_y_d1_d4(self):
        w, e = self.vacio()
        w.resize(1366, 768)
        w.show()
        _bombear()

        # B1=1C y D2: micro-etiqueta plana y scrollbars de 10 px
        self.assertEqual(estilo.ANCHO_BARRA, 10)
        self.assertEqual(w.estado.objectName(), "estadoModo")
        self.assertFalse(w.estado.grab().isNull())

        # B2=2A: filete vertical 3 px en cabeceras y subsecciones sin marcador
        self.assertEqual(ANCHO_MARCADOR, 3)
        t_cond = e.ed.add_transition("g", "", [], [], at=(100, 140))[0]
        e.seleccionar([t_cond])
        w._abrir_opciones()
        _bombear()
        self.assertFalse(w.flot.principal.l_sub_titulo.con_marcador)
        self.assertTrue(w.flot.principal.titulo.con_marcador)
        caja = CajaSeccion("Sub")
        self.addCleanup(caja.deleteLater)
        self.assertEqual(caja.title(), "Sub")

        # B3: el conmutador Evento/Acción ya no lleva punto ámbar de aviso
        conm = ConmutadorPartes([("formula", "Evento", estilo.ACENTO), ("accion", "Acción", estilo.ACENTO)])
        self.addCleanup(conm.deleteLater)
        conm.show()
        _bombear()
        self.assertFalse(hasattr(conm, "avisar"))
        img_act = conm.botones["formula"].grab().toImage()
        self.assertFalse(any(img_act.pixelColor(x, y).name() == estilo.AVISO_BORDE
                             for x in range(img_act.width()) for y in range(img_act.height())))

        # D3 y D4: ayuda de entradas compacta y campos de ConfiguracionDirecta agrupados
        self.assertEqual(w.l_ayuda_entradas.text(), "Clic: pulsar · Ctrl: enclavar · Der.: tipo")
        panel = PanelES()
        self.addCleanup(panel.close)
        doc = M().var("marcha").step("0", True).doc
        panel.cargar(doc, Configuracion(host="localhost", puerto=7410, modo="directo", modelo=doc["id"]))
        panel.resize(1366, 768)
        dlg = ConfiguracionDirecta(panel.directa)
        self.addCleanup(dlg.close)
        dlg.show()
        _bombear()
        p_spin, t_spin = dlg.controles["periodo_ms"], dlg.controles["timeout_ms"]
        hueco = t_spin.x() - (p_spin.x() + p_spin.width())
        self.assertLessEqual(hueco, 80)


if __name__ == "__main__":
    unittest.main()
