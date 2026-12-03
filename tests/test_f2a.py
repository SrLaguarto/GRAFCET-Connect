"""Pruebas unitarias y de interfaz de la tanda F2a (Planos: estructura de pantalla)."""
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
    from PySide6.QtCore import QEvent, QPoint, QRect, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QLineEdit, QToolButton
    from escritorio.carpetas import predeterminada
    from escritorio.planos import ROL_FORMATO, ROL_NUMERO


@unittest.skipUnless(QT, "requiere PySide6")
class PruebasF2aPlanos(BaseQt):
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

    def _preparar(self, tam=(1366, 768)):
        w, e = self.vacio()
        s = e.ed.add_step("g", "1", True)
        e.cambia()
        e.sel = [s]
        e.ed.dirty = False
        w.resize(*tam)
        w.show()
        QApplication.processEvents()
        return w, e, s

    def _crear_hoja(self, e, refs=None, formato="A4", orientacion="vertical", nombre=None):
        cfg = ajustes_lamina({
            "formato": formato,
            "orientacion": orientacion,
            "plantilla": predeterminada(formato, orientacion),
        })
        ident = e.ed.add_plan_page(None, cfg, nombre)
        if refs:
            e.ed.set_page_graphics(ident, [{"refs": refs, "porcentaje": 100., "offset_mm": [0., 0.]}])
        return ident

    def _ir_planos(self):
        self.w._mostrar_pagina("planos")
        QApplication.processEvents()
        return self.w.panel_planos

    def test_SF2A_01_barra_una_fila_sin_mas_y_botones_edicion(self):
        """La barra superior no tiene menú «Más», conserva 1 fila sin cortes en 960..1920 px y ofrece CTA + iconos."""
        w, e, s = self._preparar()
        self._crear_hoja(e, [s])
        p = self._ir_planos()

        self.assertFalse(hasattr(p.controles, "b_mas"))
        self.assertFalse(hasattr(p.controles, "menu_mas"))
        self.assertEqual(p.barra.widgetForAction(p.a_exportar).objectName(), "botonExportarPlanos")

        for tam in ((1920, 1080), (1366, 768), (960, 1040)):
            w.resize(*tam)
            QApplication.processEvents()
            visibles = [a for a in p.barra.actions() if a.isVisible() and not a.isSeparator()]
            for accion in visibles:
                widget = p.barra.widgetForAction(accion)
                self.assertTrue(widget.isVisible(), (tam, accion.text()))
                self.assertTrue(p.barra.rect().contains(widget.geometry()), (tam, accion.text(), widget.geometry()))

        # Los iconos de portapapeles y deshacer/rehacer de la barra operan sobre un texto en hoja
        p.a_texto.trigger()
        v = p.editor.vista
        d = p.editor.documento
        k = min((v.width() - 24) / d.ancho, (v.height() - 24) / d.alto)
        pos = QPoint(round((v.width() - d.ancho * k) / 2 + 50 * k), round((v.height() - d.alto * k) / 2 + 60 * k))
        QTest.mouseClick(v, Qt.MouseButton.LeftButton, pos=pos)
        QApplication.processEvents()
        self.assertTrue(p.a_copiar.isEnabled())
        self.assertTrue(p.a_borrar.isEnabled())
        p.a_copiar.trigger()
        self.assertTrue(p.a_pegar.isEnabled())
        antes = len(p.editor.plantilla["primitives"])
        p.a_pegar.trigger()
        self.assertEqual(len(p.editor.plantilla["primitives"]), antes + 1)
        p.a_borrar.trigger()
        self.assertEqual(len(p.editor.plantilla["primitives"]), antes)
        p.a_deshacer.trigger()
        QApplication.processEvents()
        self.assertEqual(len(p.editor.plantilla["primitives"]), antes + 1)

    def test_SF2A_02_pastilla_zoom_flotante_y_boton_cajetin(self):
        """Los controles de zoom flotan sobre el lienzo y «Cajetín» acerca la vista al cajetín."""
        w, e, s = self._preparar()
        self._crear_hoja(e, [s])
        p = self._ir_planos()

        self.assertEqual(p.caja_zoom.objectName(), "barraZoom")
        self.assertFalse(p.barra.isAncestorOf(p.caja_zoom))
        self.assertIs(p.caja_zoom.parentWidget(), p.editor.area.viewport())
        self.assertTrue(p.caja_zoom.isVisible())
        self.assertTrue(p.b_cajetin.isVisible())
        self.assertTrue(p.editor.area.viewport().rect().contains(p.caja_zoom.geometry()))
        self.assertTrue(p.automatico)
        area = p.editor.area
        for ancho, alto in ((1706, 1022), (960, 760), (730, 640)):
            w.resize(ancho, alto)
            QApplication.processEvents()
            p.dimensionar()
            self.assertEqual(area.viewportMargins().top(), 0)
            self.assertTrue(area.viewport().rect().contains(p.caja_zoom.geometry()))
            self.assertEqual(p.editor.vista.height(), area.viewport().height())
        w.resize(1366, 768)
        QApplication.processEvents()
        p.dimensionar()

        p.b_cajetin.click()
        QApplication.processEvents()
        self.assertFalse(p.automatico)
        self.assertGreaterEqual(p.factor_zoom, 1.0)
        self.assertGreater(area.verticalScrollBar().maximum(), 0)
        self.assertTrue(area.viewport().rect().contains(p.caja_zoom.geometry()))
        bajo_zoom = area.viewport().childAt(p.caja_zoom.geometry().center())
        self.assertTrue(bajo_zoom is p.caja_zoom or p.caja_zoom.isAncestorOf(bajo_zoom))
        tb = p.editor.documento.plantilla.p["title_box"]
        cx_mm, cy_mm = tb[0] + tb[2] / 2.0, tb[1] + tb[3] / 2.0
        vista = p.editor.vista
        doc = p.editor.documento
        k = min((vista.width() - 24) / doc.ancho, (vista.height() - 24) / doc.alto)
        centro_vista = QPoint(round((vista.width() - doc.ancho * k) / 2 + cx_mm * k),
                              round((vista.height() - doc.alto * k) / 2 + cy_mm * k))
        en_vp = vista.mapTo(p.editor.area.viewport(), centro_vista)
        self.assertTrue(p.editor.area.viewport().rect().contains(en_vp), en_vp)

        p.b_encajar_zoom.click()
        QApplication.processEvents()
        self.assertTrue(p.automatico)

    def test_SF2A_03_paneles_plegables_y_autoplegado_1050(self):
        """Hojas e Inspector se pliegan manualmente en pestañas de 32 px, persisten al cambiar de hoja y < 1050 px se pliegan."""
        w, e, s = self._preparar((1366, 768))
        h1 = self._crear_hoja(e, [s], nombre="Hoja 1")
        h2 = self._crear_hoja(e, [s], formato="A3", orientacion="horizontal", nombre="Hoja 2")
        p = self._ir_planos()

        self.assertTrue(p.hojas_abierto)
        self.assertTrue(p.inspector_abierto)

        p.b_plegar_hojas.click()
        QApplication.processEvents()
        self.assertFalse(p.hojas_abierto)
        self.assertTrue(p.pestana_hojas.isVisible())
        self.assertEqual(p.pestana_hojas.width(), 32)
        self.assertEqual(p.pestana_hojas.text(), "Hojas · 2")

        p.editor.b_plegar_inspector.click()
        QApplication.processEvents()
        self.assertFalse(p.inspector_abierto)
        self.assertTrue(p.editor.pestana_inspector.isVisible())
        self.assertEqual(p.editor.pestana_inspector.width(), 32)

        # Cambiar a la hoja 2 conserva el inspector plegado
        p.mostrar(h2)
        QApplication.processEvents()
        self.assertFalse(p.editor.inspector_abierto)
        self.assertTrue(p.editor.pestana_inspector.isVisible())

        # Volver a abrir manualmente y comprobar autoplegado al bajar de 1050 px
        p.pestana_hojas.click()
        p.editor.pestana_inspector.click()
        QApplication.processEvents()
        self.assertTrue(p.hojas_abierto and p.inspector_abierto)

        w.resize(960, 1040)
        QApplication.processEvents()
        self.assertFalse(p.hojas_abierto)
        self.assertFalse(p.inspector_abierto)

        w.resize(1366, 768)
        QApplication.processEvents()
        self.assertTrue(p.hojas_abierto)
        self.assertTrue(p.inspector_abierto)

    def test_SF2A_04_tarjetas_numero_insignia_renombrado_duplicado_y_borrado(self):
        """Las tarjetas muestran número e insignia de formato, permiten renombrar con doble clic, duplicar y eliminar."""
        w, e, s = self._preparar((1366, 768))
        h1 = self._crear_hoja(e, [s], formato="A4", orientacion="vertical", nombre="Portada")
        h2 = self._crear_hoja(e, [s], formato="A3", orientacion="horizontal", nombre="Esquema")
        p = self._ir_planos()

        it0, it1 = p.lista.item(0), p.lista.item(1)
        self.assertEqual((it0.data(ROL_NUMERO), it0.data(ROL_FORMATO)), (1, "A4 V"))
        self.assertEqual((it1.data(ROL_NUMERO), it1.data(ROL_FORMATO)), (2, "A3 H"))

        # Doble clic sobre tarjeta 1 -> editor inline para renombrar (deshacible)
        r0 = p.lista.visualItemRect(it0)
        QTest.mouseDClick(p.lista.viewport(), Qt.MouseButton.LeftButton, pos=p.delegado_hojas.rect_nombre(r0).center())
        QApplication.processEvents()
        editor = p.lista.viewport().findChild(QLineEdit)
        self.assertIsNotNone(editor)
        editor.setText("Ciclo principal")
        QTest.keyClick(editor, Qt.Key.Key_Return)
        QApplication.processEvents()
        self.assertEqual(next(h for h in e.ed.sheet_links() if h["id"] == h1)["nombre"], "Ciclo principal")
        p.a_deshacer.trigger()
        QApplication.processEvents()
        self.assertEqual(next(h for h in e.ed.sheet_links() if h["id"] == h1)["nombre"], "Portada")

        # Clic en icono duplicar de la primera tarjeta
        r0 = p.lista.visualItemRect(p.lista.item(0))
        QTest.mouseClick(p.lista.viewport(), Qt.MouseButton.LeftButton, pos=p.delegado_hojas.rect_duplicar(r0).center())
        QApplication.processEvents()
        hojas = e.ed.sheet_links()
        self.assertEqual([h["nombre"] for h in hojas], ["Portada", "Portada (copia)", "Esquema"])
        self.assertEqual(p.hoja_id, hojas[1]["id"])
        self.assertEqual(len(hojas[1]["grafcets"]), 1)

        # Clic en icono eliminar de la tarjeta duplicada + aviso «Deshacer»
        r1 = p.lista.visualItemRect(p.lista.item(1))
        QTest.mouseClick(p.lista.viewport(), Qt.MouseButton.LeftButton, pos=p.delegado_hojas.rect_eliminar(r1).center())
        QApplication.processEvents()
        self.assertEqual([h["id"] for h in e.ed.sheet_links()], [h1, h2])
        self.assertTrue(p.aviso_deshacer_hoja.isVisible())
        p.b_deshacer_hoja.click()
        QApplication.processEvents()
        self.assertEqual(len(e.ed.sheet_links()), 3)


if __name__ == "__main__":
    unittest.main()
