"""Pruebas de Planos v2: estilo tras cambio de escala, errores en láminas y hojas sin duplicar."""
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

from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QDialog, QPushButton
    from escritorio.hojas import CrearHoja
    from escritorio.laminas import DialogoLaminas
    from grafcet.laminas import ajustes_lamina


def _bombear(n: int = 5) -> None:
    app = QApplication.instance()
    for _ in range(n):
        app.processEvents()


@unittest.skipUnless(QT, "requiere PySide6")
class PlanosPulidoQt(BaseQt):
    def setUp(self):
        self._docs = tempfile.TemporaryDirectory()
        self.addCleanup(self._docs.cleanup)
        patcher = mock.patch("escritorio.carpetas.QStandardPaths.writableLocation", return_value=self._docs.name)
        patcher.start()
        self.addCleanup(patcher.stop)
        super().setUp()
        self.addCleanup(self.w.hide)

    def test_PC2_03_planos_conserva_estilo_v2_tras_cambio_escala(self):
        w, _ = self.vacio()
        w.resize(1366, 768)
        w.show()
        QTest.mouseClick(w.pestanas_vistas, Qt.MouseButton.LeftButton, pos=w.pestanas_vistas.tabRect(1).center())
        QApplication.processEvents()
        hoja = w.panel_planos.styleSheet()
        self.assertIn("scrollHojasPlanos", hoja)
        self.assertIn("areaHojaPlanos", hoja)
        self.assertIn("panelPropiedadesPlanos", hoja)
        w.resize(1680, 960)
        QApplication.processEvents()
        w._escala_de_la_ventana()
        QApplication.processEvents()
        hoja_g = w.panel_planos.styleSheet()
        self.assertIn("scrollHojasPlanos", hoja_g)
        self.assertIn("panelPropiedadesPlanos", hoja_g)
        w.hide()

    def test_PC3_05_planos_oculta_error_vacio_y_lo_muestra_al_fallar(self):
        with tempfile.TemporaryDirectory() as docs, mock.patch(
            "escritorio.carpetas.QStandardPaths.writableLocation", return_value=docs
        ):
            w, e = self.vacio()
            s0 = e.ed.add_step("g", "0", True, at=(100, 80))
            e.cambia()
            w.show()
            _bombear()
            dlg = DialogoLaminas(e.M, {}, ajustes_lamina({}), lambda _: None, parent=w, integrado=True)
            self.addCleanup(dlg.deleteLater)
            dlg.show()
            _bombear()
            self.assertFalse(dlg.error.isVisible())
            dlg._fijar_error("Aviso de prueba")
            _bombear()
            self.assertTrue(dlg.error.isVisible())
            self.assertEqual(dlg.error.text(), "Aviso de prueba")
            dlg._fijar_error("")
            _bombear()
            self.assertFalse(dlg.error.isVisible())
            self.assertEqual(s0, e.M["steps"][0]["id"])

    def test_PC4_03_c8_c9_c9b_planos_vacio_barra_y_hojas_sin_duplicar(self):
        w, _ = self.vacio()
        w.resize(1366, 768)
        w.show()
        _bombear()
        tabs = w.pestanas_vistas
        QTest.mouseClick(tabs, Qt.MouseButton.LeftButton, pos=tabs.tabRect(1).center())
        _bombear(8)
        p = w.panel_planos

        self.assertTrue(p.titulo.isHidden())
        self.assertTrue(p.scroll_hojas.isAncestorOf(p.b_hoja))
        self.assertTrue(p.b_hoja.isHidden())
        self.assertEqual(p.b_hoja.text(), "+ Añadir otra hoja")
        self.assertFalse(any("hoja" in a.text().lower() for a in p.barra.actions()))
        self.assertEqual(p.vacio.text(), "Todavía no hay hojas de plano")
        self.assertEqual([b for b in p.scroll_hojas.findChildren(QPushButton) if b.isVisible()], [])
        self.assertTrue(p.caja_zoom.isHidden())

        with mock.patch.object(CrearHoja, "exec", lambda d: (d.accept() or QDialog.DialogCode.Accepted)):
            p.vacio.b_crear_primera.click()
        _bombear(6)
        self.assertFalse(p.barra.isAncestorOf(p.caja_zoom))
        self.assertTrue(p.editor.area.isAncestorOf(p.caja_zoom))
        self.assertTrue(p.b_encajar_zoom.isVisible())
        self.assertTrue(p.b_cajetin.isVisible())
        self.assertEqual(p.l_cont_hojas.text(), "1")
        self.assertFalse(p.l_sin_hojas.isVisible())
        self.assertTrue(p.vacio.isHidden())
        self.assertTrue(p.b_hoja.isVisible())

        p.lista.setCurrentRow(0)
        p.eliminar_hoja()
        _bombear(6)
        self.assertEqual(p.l_cont_hojas.text(), "0")
        self.assertTrue(p.b_hoja.isHidden())
        self.assertTrue(p.vacio.isVisible())


if __name__ == "__main__":
    unittest.main()
