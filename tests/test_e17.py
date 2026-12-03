"""Pruebas de la tanda E17: barra de zoom de Planos con el formato reducido de la hoja GRAFCET."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

from grafcet.laminas import ajustes_lamina
from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtWidgets import QApplication, QComboBox, QFrame, QLabel, QToolButton
    from escritorio import estilo, planos_controles
    from escritorio.carpetas import predeterminada


def _bombear(n: int = 6) -> None:
    for _ in range(n):
        QApplication.processEvents()


@unittest.skipUnless(QT, "requiere PySide6")
class PruebasE17BarraZoomPlanos(BaseQt):
    def setUp(self):
        self.docs = tempfile.TemporaryDirectory()
        self.rutas = patch("escritorio.carpetas.QStandardPaths.writableLocation", return_value=self.docs.name)
        self.rutas.start()
        super().setUp()

    def tearDown(self):
        self.w.panel_planos.guardar_timer.stop()
        self.w.panel_planos.deshacer_hoja_timer.stop()
        self.w.hide()
        super().tearDown()
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.rutas.stop()
        self.docs.cleanup()

    def _preparar_planos(self, tam: tuple[int, int] = (1366, 768)):
        w, e = self.vacio()
        s = e.ed.add_step("g", "1", True)
        e.cambia()
        e.sel = [s]
        e.ed.dirty = False
        cfg = ajustes_lamina({"plantilla": predeterminada()})
        e.ed.add_plan_page(None, cfg, "Hoja 1")
        w.resize(*tam)
        w.show()
        _bombear(8)
        w._mostrar_pagina("planos")
        _bombear(8)
        return w, e, w.panel_planos

    def test_E17_01_composicion_exacta_e_iconos_con_ayuda_y_nombre_accesible(self):
        """La barra de Planos tiene exactamente «−», porcentaje, «+», ajustar y cajetín, con iconos al final."""
        _, _, p = self._preparar_planos()
        self.assertFalse(hasattr(planos_controles, "ComboZoom"))
        self.assertFalse(hasattr(p, "zoom_combo"))

        layout = p.caja_zoom.layout()
        widgets = [layout.itemAt(i).widget() for i in range(layout.count())]
        self.assertEqual(widgets, [p.b_menos_zoom, p.l_zoom, p.b_mas_zoom, p.b_encajar_zoom, p.b_cajetin])
        self.assertEqual(p.caja_zoom.findChildren(QComboBox), [])
        self.assertEqual([f for f in p.caja_zoom.findChildren(QFrame) if f.frameShape() == QFrame.Shape.VLine], [])

        self.assertEqual(p.b_menos_zoom.text(), "−")
        self.assertEqual(p.b_menos_zoom.toolTip(), "Alejar")
        self.assertEqual(p.b_menos_zoom.accessibleName(), "Alejar")
        self.assertIsInstance(p.l_zoom, QLabel)
        self.assertEqual(p.l_zoom.alignment(), Qt.AlignmentFlag.AlignCenter)
        self.assertEqual(p.b_mas_zoom.text(), "+")
        self.assertEqual(p.b_mas_zoom.toolTip(), "Acercar")
        self.assertEqual(p.b_mas_zoom.accessibleName(), "Acercar")

        for boton, ayuda, nombre in (
            (p.b_encajar_zoom, "Ajustar la hoja completa a la ventana", "Ajustar hoja"),
            (p.b_cajetin, "Acercar la vista al cajetín", "Cajetín"),
        ):
            self.assertIsInstance(boton, QToolButton)
            self.assertEqual(boton.toolButtonStyle(), Qt.ToolButtonStyle.ToolButtonIconOnly)
            self.assertFalse(boton.icon().isNull())
            self.assertEqual(boton.toolTip(), ayuda)
            self.assertEqual(boton.accessibleName(), nombre)

        # Al estrechar y ensanchar la ventana siguen solo con icono y sin salirse del viewport.
        for ancho, alto in ((1700, 960), (640, 640), (1366, 768)):
            self.w.resize(ancho, alto)
            _bombear(6)
            self.assertEqual(p.b_encajar_zoom.toolButtonStyle(), Qt.ToolButtonStyle.ToolButtonIconOnly)
            self.assertEqual(p.b_cajetin.toolButtonStyle(), Qt.ToolButtonStyle.ToolButtonIconOnly)
            self.assertTrue(p.editor.area.viewport().rect().contains(p.caja_zoom.geometry()))

    def test_E17_02_porcentaje_real_cambia_con_mas_menos_y_vuelve_con_ajustar(self):
        """El porcentaje muestra el zoom real al ajustar, cambia con «+»/«−» y vuelve al ajustado al pulsar ajustar."""
        w, _, p = self._preparar_planos((1366, 768))
        self.assertTrue(p.automatico)
        esperado_1366 = f"{round(p.zoom_actual() * 100)} %"
        self.assertEqual(p.l_zoom.text(), esperado_1366)
        self.assertNotEqual(p.l_zoom.text(), "100 %")

        # En modo automático, al cambiar el tamaño de la ventana el porcentaje real se actualiza solo.
        w.resize(900, 650)
        _bombear(8)
        esperado_900 = f"{round(p.zoom_actual() * 100)} %"
        self.assertEqual(p.l_zoom.text(), esperado_900)
        self.assertNotEqual(esperado_900, esperado_1366)

        # «+» y «−» pasan a zoom manual y actualizan la etiqueta.
        p.b_mas_zoom.click()
        _bombear(4)
        self.assertFalse(p.automatico)
        factor_mas = p.factor_zoom
        self.assertEqual(p.l_zoom.text(), f"{round(factor_mas * 100)} %")

        p.b_mas_zoom.click()
        _bombear(4)
        self.assertGreater(p.factor_zoom, factor_mas)
        self.assertEqual(p.l_zoom.text(), f"{round(p.factor_zoom * 100)} %")

        p.b_menos_zoom.click()
        _bombear(4)
        self.assertAlmostEqual(p.factor_zoom, factor_mas, places=4)
        self.assertEqual(p.l_zoom.text(), f"{round(p.factor_zoom * 100)} %")

        # El botón de cajetín también actualiza el porcentaje.
        p.b_cajetin.click()
        _bombear(4)
        self.assertFalse(p.automatico)
        self.assertEqual(p.l_zoom.text(), f"{round(p.factor_zoom * 100)} %")

        # El botón de ajustar vuelve al modo automático y al porcentaje ajustado a la ventana.
        p.b_encajar_zoom.click()
        _bombear(6)
        self.assertTrue(p.automatico)
        self.assertEqual(p.l_zoom.text(), esperado_900)

        w.resize(1366, 768)
        _bombear(8)
        self.assertTrue(p.automatico)
        self.assertEqual(p.l_zoom.text(), esperado_1366)

    def test_E17_03_mismo_estilo_y_medidas_que_la_barra_de_la_hoja_grafcet(self):
        """Comparte hoja de estilo y medidas de «−», porcentaje, «+» y recuadro con la barra GRAFCET."""
        w, e = self.vacio()
        s = e.ed.add_step("g", "1", True)
        e.cambia()
        e.ed.add_plan_page(None, ajustes_lamina({"plantilla": predeterminada()}), "Hoja 1")
        w.resize(1366, 768)
        w.show()
        _bombear(8)
        d = w.diagrama
        d.compactar(True, False)
        _bombear(4)
        hoja_d = d.barra.styleSheet()
        tam_barra_d = d.barra.size()
        tam_menos_d = d.b_menos.size()
        tam_mas_d = d.b_mas.size()
        tam_l_d = d.l_zoom.size()
        fam_l_d = d.l_zoom.font().family()
        px_l_d = d.l_zoom.font().pixelSize()
        icono_d = d.b_ajustar.iconSize()

        w._mostrar_pagina("planos")
        _bombear(8)
        p = w.panel_planos

        self.assertEqual(p.caja_zoom.objectName(), d.barra.objectName())
        self.assertEqual(p.caja_zoom.styleSheet(), estilo.estilo_barra_zoom())
        self.assertEqual(p.caja_zoom.styleSheet(), hoja_d)
        self.assertTrue(p.caja_zoom.property("compacta"))

        self.assertEqual(p.b_menos_zoom.objectName(), d.b_menos.objectName())
        self.assertEqual(p.b_mas_zoom.objectName(), d.b_mas.objectName())
        self.assertEqual(p.b_menos_zoom.size(), tam_menos_d)
        self.assertEqual(p.b_mas_zoom.size(), tam_mas_d)
        self.assertEqual(p.l_zoom.size(), tam_l_d)
        self.assertEqual(p.l_zoom.font().family(), fam_l_d)
        self.assertEqual(p.l_zoom.font().pixelSize(), px_l_d)
        self.assertEqual(p.b_encajar_zoom.iconSize(), icono_d)
        self.assertEqual(p.caja_zoom.size(), tam_barra_d)
