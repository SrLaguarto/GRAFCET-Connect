"""Pruebas de ventana, variables, favoritos, lienzo vacío y consola de simulación."""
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
    from PySide6.QtCore import QItemSelectionModel, QPointF, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QAbstractItemView, QApplication
    from escritorio import estilo
    from escritorio.ventana.widgets import TablaConsola


def _bombear(n: int = 5) -> None:
    app = QApplication.instance()
    for _ in range(n):
        app.processEvents()


@unittest.skipUnless(QT, "requiere PySide6")
class VentanaYSimulacionPulidoQt(BaseQt):
    def setUp(self):
        self._docs = tempfile.TemporaryDirectory()
        self.addCleanup(self._docs.cleanup)
        patcher = mock.patch("escritorio.carpetas.QStandardPaths.writableLocation", return_value=self._docs.name)
        patcher.start()
        self.addCleanup(patcher.stop)
        super().setUp()
        self.addCleanup(self.w.hide)

    def test_PC2_04_variables_multiseleccion_y_eliminar(self):
        w, e = self.vacio()
        e.nueva_variable("v1", "input")
        e.nueva_variable("v2", "input")
        e.nueva_variable("v3", "output")
        pv = w.variables
        pv.mostrar(e)
        self.assertEqual(pv.tabla.selectionMode(), QAbstractItemView.SelectionMode.ExtendedSelection)
        idx0 = pv.tabla.model().index(0, 0)
        idx2 = pv.tabla.model().index(2, 0)
        sel = pv.tabla.selectionModel()
        sel.select(idx0, QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows)
        sel.select(idx2, QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows)
        pv.quitar()
        self.assertEqual([v["name"] for v in e.variables()], ["v2"])

    def test_PC2_11_lienzo_vacio_sin_barras_al_arranque(self):
        w, _ = self.vacio()
        w.resize(1366, 768)
        w.show()
        QApplication.processEvents()
        self.assertIsNone(w.diagrama._contenido)
        self.assertEqual(w.diagrama.horizontalScrollBarPolicy(), Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.assertEqual(w.diagrama.verticalScrollBarPolicy(), Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        w.hide()

    def test_PC3_09_desborde_favoritos_alineado_izquierda(self):
        w, _ = self.vacio()
        w.resize(640, 768)
        w.show()
        self.pasar_arranque(w)
        w._mostrar_panel("derecho", True)
        _bombear(6)
        menu = w.favoritos.crear_menu_desborde()
        self.addCleanup(menu.deleteLater)
        menu.show()
        _bombear(4)
        botones = [a.defaultWidget() for a in menu.actions()]
        self.assertGreaterEqual(len(botones), 6)

        def col_icono(boton) -> int:
            img = boton.grab().toImage()
            w_b, h_b = img.width(), img.height()
            for x in range(w_b):
                for y in range(4, max(5, h_b - 4)):
                    c = img.pixelColor(x, y)
                    if c.alpha() > 0 and c.red() < 100 and c.green() < 100 and c.blue() < 100:
                        return x
            return -1

        xs = [col_icono(b) for b in botones]
        self.assertTrue(all(8 <= x <= 14 for x in xs), xs)
        self.assertLessEqual(max(xs) - min(xs), 1, xs)

    def test_PC4_01_c2_boton_simular_en_edicion_y_stop_al_simular(self):
        w, e = self.vacio()
        e.ed.add_variable("marcha", "input", {"kind": "bool"})
        s0 = e.ed.add_step("g", "0", True, at=(100, 80))
        s1 = e.ed.add_step("g", "1", False, at=(100, 220))
        e.ed.add_transition("g", "marcha", [s0], [s1], at=(100, 150))
        e.cambia()
        w.resize(1366, 768)
        w.show()
        _bombear()
        self.assertEqual(w.a_ejecutar.text(), "Simular")
        self.assertIn("Simular", w.a_ejecutar.toolTip())
        boton = w.tb_sim.widgetForAction(w.a_ejecutar)
        ancho = boton.width()
        w.a_ejecutar.setChecked(True)
        w.rt.stop()
        _bombear()
        self.assertEqual(w.modo, "simular")
        self.assertEqual(w.a_ejecutar.text(), "Detener")
        self.assertEqual(boton.width(), ancho)
        w.a_ejecutar.setChecked(False)
        _bombear()
        self.assertEqual(w.a_ejecutar.text(), "Simular")

    def test_PC4_02_c7_consola_simulacion_estilo_tarjetas_y_cuatro_columnas(self):
        w, e = self.vacio()
        e.nueva_variable("marcha", "input", {"kind": "bool"})
        e.nueva_variable("paro", "input", {"kind": "bool"})
        e.nueva_variable("motor", "output", {"kind": "bool"})
        e.nueva_variable("ct", "internal", {"kind": "int"})
        s0 = e.poner_etapa(QPointF(140, 80))
        e.tipo_etapa(s0, True)
        t1 = e.poner_transicion(QPointF(140, 160))
        s1 = e.poner_etapa(QPointF(140, 240))
        t2 = e.poner_transicion(QPointF(140, 320))
        e.conectar(s0, t1)
        e.conectar(t1, s1)
        e.conectar(s1, t2)
        e.conectar(t2, s0)
        e.poner_condicion(t1, "2s/X0 AND marcha")
        e.poner_condicion(t2, "paro")
        e.poner_accion(s1, {"variable": "motor", "tipo": "continua"})
        e.cambia()
        w.resize(1366, 768)
        w.show()
        w.a_ejecutar.setChecked(True)
        w.rt.stop()
        _bombear()

        self.assertEqual(w.modo, "simular")
        self.assertEqual(w.titulo_sim.text(), "Consola de simulación")
        self.assertEqual(w.l_cont_sim.text(), "4")
        self.assertIsInstance(w.t_vars, TablaConsola)
        self.assertIsInstance(w.t_temp, TablaConsola)
        for t in (w.t_vars, w.t_temp):
            hoja = t.styleSheet()
            self.assertIn("gridline-color: transparent", hoja)
            self.assertIn("background: transparent", hoja)
            self.assertIn("item:selected", hoja)
            self.assertEqual(t.verticalHeader().defaultSectionSize(), estilo.ALTO_FILA + 2)
        self.assertEqual([w.t_vars.isColumnHidden(c) for c in range(4)], [False] * 4)
        self.assertEqual([w.t_temp.isColumnHidden(c) for c in range(4)], [False] * 4)
        self.assertEqual(
            [w.t_vars.horizontalHeaderItem(c).text() for c in range(4)],
            ["Variable", "Modo", "Valor", "Etapas"],
        )

        # Ctrl+clic sigue enclavando la entrada y pintando sin errores
        vid_marcha = next(v["id"] for v in e.ed.model["variables"] if v["name"] == "marcha")
        QTest.mouseClick(w.botones[vid_marcha], Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ControlModifier)
        self.assertTrue(w.botones[vid_marcha].isChecked())
        self.assertEqual(w.botones[vid_marcha].text(), "marcha = 1")
        w._act("avanzar", us=2_000_000)
        _bombear()
        fila_motor = next(r for r in range(w.t_vars.rowCount()) if w.t_vars.item(r, 0).text() == "motor")
        self.assertEqual(w.t_vars.item(fila_motor, 2).text(), "1")
        self.assertEqual(w.t_vars.item(fila_motor, 3).text(), "X1")
        self.assertFalse(w.derecho.grab().isNull())


if __name__ == "__main__":
    unittest.main()
