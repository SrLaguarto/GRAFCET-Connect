"""Pruebas de la tanda N2-C7: panel de errores sobre la pastilla de la barra de estado."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if Path("C:/Windows/Fonts").is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

try:
    from PySide6.QtCore import QPoint, QPointF, QRectF, Qt
    from PySide6.QtGui import QColor
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QToolButton
    QT = True
except ImportError:
    QT = False


@unittest.skipUnless(QT, "requiere PySide6")
class PanelErroresBarraEstadoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from escritorio import estilo_botones

        cls.tmp = tempfile.TemporaryDirectory()
        cls.patch_docs = mock.patch(
            "escritorio.carpetas.QStandardPaths.writableLocation",
            return_value=cls.tmp.name,
        )
        cls.patch_docs.start()
        cls.app = QApplication.instance() or QApplication([])
        from tools.qt_pruebas import vaciar_pendientes

        vaciar_pendientes(cls.app)
        estilo_botones.instalar(cls.app)
        from escritorio.ventana import Ventana

        cls.w = Ventana()
        cls.w.resize(1280, 720)
        cls.w.show()
        for _ in range(4):
            cls.app.processEvents()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.w.hide()
        cls.w.deleteLater()
        cls.app.processEvents()
        cls.patch_docs.stop()
        cls.tmp.cleanup()

    def setUp(self) -> None:
        w = self.w
        if w.a_ejecutar.isChecked():
            w.a_ejecutar.setChecked(False)
        w.a_ver_errores.setChecked(False)
        w._mostrar_pagina(False)
        with mock.patch.object(w, "_salir_de_edicion", return_value=True):
            w.nuevo()
        w.resize(1280, 720)
        self._procesar()

    def _procesar(self, vueltas: int = 5) -> None:
        for _ in range(vueltas):
            self.app.processEvents()

    @staticmethod
    def _contiene_color(imagen, color_hex: str) -> bool:
        objetivo = QColor(color_hex)
        for y in range(0, imagen.height(), 2):
            for x in range(0, imagen.width(), 2):
                c = imagen.pixelColor(x, y)
                if (
                    abs(c.red() - objetivo.red()) <= 18
                    and abs(c.green() - objetivo.green()) <= 18
                    and abs(c.blue() - objetivo.blue()) <= 18
                ):
                    return True
        return False

    def test_sin_boton_errores_en_barra_y_menu_con_atajo(self) -> None:
        w = self.w
        w.edicion.poner_etapa(QPointF(240, 80), inicial=True)
        self._procesar()
        self.assertEqual(list(w.tb_vista_der.actions()), [w.a_dependencias])
        self.assertIsNone(w.findChild(QToolButton, "botonErrores"))
        ver = next(a.menu() for a in w.menuBar().actions() if a.text().replace("&", "") == "Ver")
        self.assertIn(w.a_ver_errores, ver.actions())
        self.assertEqual(w.a_ver_errores.shortcut().toString(), "Ctrl+Shift+E")
        self.assertTrue(w.a_ver_errores.isEnabled())

        w.cambiar_modo("simular")
        self._procesar()
        self.assertFalse(w.a_ver_errores.isEnabled())
        self.assertFalse(w.l_aviso._clickable)

    def test_entradas_dos_lineas_franja_roja_y_ambar(self) -> None:
        from escritorio import estilo
        from escritorio.diagrama import ROL_DIAG_DETALLE, ROL_DIAG_GRAVEDAD, ROL_DIAG_TITULO

        w = self.w
        e = w.edicion
        s0 = e.poner_etapa(QPointF(240, 80), inicial=True)
        t1 = e.poner_transicion(QPointF(240, 160))
        e.conectar(s0, t1)
        s1 = e.poner_etapa(QPointF(240, 260))
        e.conectar(t1, s1)
        # Acción en la etapa 1 sin variable -> «Acción de la etapa 1» / «No tiene variable»
        aid = e.poner_accion_suelta(QPointF(380, 260))
        e.unir_accion(aid, s1)
        # Barra suelta -> aviso (no bloqueante) con franja ámbar
        e.poner_barra(QPointF(420, 140), "Y")
        self._procesar()

        self.assertFalse(w.diagrama.tarjeta_diagnosticos.isVisible(), "al editar no se abre solo")
        QTest.mouseClick(w.l_aviso, Qt.MouseButton.LeftButton)
        self._procesar()

        panel = w.diagrama.tarjeta_diagnosticos
        self.assertTrue(panel.isVisible())
        self.assertRegex(panel.titulo.text(), r"^2 errores · 1 aviso$")

        items = [w.lista_diag.item(i) for i in range(w.lista_diag.count())]
        titulos = [it.data(ROL_DIAG_TITULO) for it in items]
        detalles = [it.data(ROL_DIAG_DETALLE) for it in items]
        gravedades = [it.data(ROL_DIAG_GRAVEDAD) for it in items]

        self.assertIn("Transición t1", titulos)
        idx_t1 = titulos.index("Transición t1")
        self.assertEqual(detalles[idx_t1], "La receptividad está vacía")
        self.assertEqual(gravedades[idx_t1], "error")

        self.assertIn("Acción de la etapa 1", titulos)
        idx_acc = titulos.index("Acción de la etapa 1")
        self.assertEqual(detalles[idx_acc], "No tiene variable")
        self.assertEqual(gravedades[idx_acc], "error")

        self.assertIn("aviso", gravedades)
        idx_av = gravedades.index("aviso")
        rect_err = w.lista_diag.visualItemRect(items[idx_t1])
        rect_av = w.lista_diag.visualItemRect(items[idx_av])
        img = w.lista_diag.viewport().grab().toImage()
        franja_err = img.copy(rect_err.left(), rect_err.top(), 20, rect_err.height())
        franja_av = img.copy(rect_av.left(), rect_av.top(), 20, rect_av.height())
        self.assertTrue(self._contiene_color(franja_err, estilo.ERROR))
        self.assertTrue(self._contiene_color(franja_av, estilo.AVISO_BORDE))

    def test_posicion_acotada_scroll_y_cierre(self) -> None:
        from escritorio import encuadre

        w = self.w
        e = w.edicion
        s0 = e.poner_etapa(QPointF(200, 80), inicial=True)
        for idx in range(10):
            tid = e.poner_transicion(QPointF(200 + (idx % 3) * 160, 180 + (idx // 3) * 120))
            if idx == 0:
                e.conectar(s0, tid)
        self._procesar()

        w.resize(640, 640)
        self._procesar(6)
        QTest.mouseClick(w.l_aviso, Qt.MouseButton.LeftButton)
        self._procesar(6)

        d = w.diagrama
        panel = d.tarjeta_diagnosticos
        self.assertTrue(panel.isVisible())
        self.assertTrue(d.rect().contains(panel.geometry()))
        self.assertGreaterEqual(panel.y(), d.height() // 2)
        self.assertLessEqual(panel.height(), round(d.viewport().height() * 0.40) + 4)
        self.assertGreaterEqual(panel.b_cerrar.iconSize().width(), 14)
        self.assertTrue(w.lista_diag.verticalScrollBar().isVisible())
        self.assertIn(panel, encuadre.flotantes_registrados(d))

        # Cierre con Esc desde el panel
        panel.setFocus()
        self._procesar(2)
        QTest.keyClick(panel, Qt.Key.Key_Escape)
        self._procesar()
        self.assertFalse(panel.isVisible())
        self.assertFalse(w.a_ver_errores.isChecked())
        self.assertNotIn(panel, encuadre.flotantes_registrados(d))

        # Cierre con botón X y con la pastilla
        QTest.mouseClick(w.l_aviso, Qt.MouseButton.LeftButton)
        self._procesar()
        self.assertTrue(panel.isVisible())
        panel.b_cerrar.click()
        self._procesar()
        self.assertFalse(panel.isVisible())

        QTest.mouseClick(w.l_aviso, Qt.MouseButton.LeftButton)
        self._procesar()
        self.assertTrue(panel.isVisible())
        QTest.mouseClick(w.l_aviso, Qt.MouseButton.LeftButton)
        self._procesar()
        self.assertFalse(panel.isVisible())

    def test_clic_usa_asegurar_visible_y_hover_resalta(self) -> None:
        from escritorio import encuadre

        w = self.w
        e = w.edicion
        s0 = e.poner_etapa(QPointF(200, 80), inicial=True)
        t_lejos = e.poner_transicion(QPointF(1600, 1200))
        e.conectar(s0, t_lejos)
        self._procesar()

        d = w.diagrama
        d.zoom(1.5, QPointF(100, 100))
        zoom_antes = d.escala()
        QTest.mouseClick(w.l_aviso, Qt.MouseButton.LeftButton)
        self._procesar()

        item_lejos = next(
            w.lista_diag.item(i)
            for i in range(w.lista_diag.count())
            if w.lista_diag.item(i).data(Qt.ItemDataRole.UserRole) == t_lejos
        )
        # Pasar el ratón resalta en naranja el elemento y salir lo limpia
        w.lista_diag.itemEntered.emit(item_lejos)
        self._procesar()
        self.assertIn(t_lejos, w._resaltado_diagnostico)
        w.lista_diag.viewportEntered.emit()
        self._procesar()
        self.assertEqual(w._resaltado_diagnostico, set())

        # Al pulsar la entrada, selecciona, conserva el zoom y lleva el elemento dentro de zona_util
        with mock.patch.object(d, "asegurar_visible", wraps=d.asegurar_visible) as spy_vis:
            QTest.mouseClick(
                w.lista_diag.viewport(),
                Qt.MouseButton.LeftButton,
                pos=w.lista_diag.visualItemRect(item_lejos).center(),
            )
            self._procesar()
        self.assertTrue(spy_vis.called)
        self.assertEqual(e.sel, [t_lejos])
        self.assertAlmostEqual(d.escala(), zoom_antes, places=3)
        caja_vp = d.viewportTransform().mapRect(d._caja_ids(e.M, [t_lejos]))
        util = QRectF(encuadre.zona_util(d, margen=0))
        self.assertTrue(util.adjusted(-2, -2, 2, 2).contains(caja_vp), (util, caja_vp))

        # Play fallido abre el panel automáticamente
        d.tarjeta_diagnosticos.b_cerrar.click()
        self._procesar()
        self.assertFalse(d.tarjeta_diagnosticos.isVisible())
        with mock.patch("escritorio.ventana.QMessageBox.warning"):
            self.assertFalse(w.cambiar_modo("simular"))
        self._procesar()
        self.assertTrue(d.tarjeta_diagnosticos.isVisible())
        self.assertTrue(w.a_ver_errores.isChecked())


if __name__ == "__main__":
    unittest.main()
