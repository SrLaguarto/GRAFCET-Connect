"""Pruebas de regresión de la tanda N2-C5 (Planos: barra, zoom, encuadre, plantillas y diálogos)."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(1, str(ROOT / "tests"))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if Path("C:/Windows/Fonts").is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

from grafcet.laminas import ajustes_lamina
from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import QEvent, QPoint, QRectF, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QToolBar
    from escritorio import estilo
    from escritorio.barra_adaptable import BarraAdaptable, PRIORIDAD_CRITICA
    from escritorio.carpetas import predeterminada
    from escritorio.dialogo_base import DialogoBase
    from escritorio.laminas import DialogoLaminas
    from escritorio.plantillas import EditorPlantilla
    from escritorio.planos_plantillas import ancho_panel
    from test_auditoria_maquetacion import (
        regla_C1,
        regla_R_BAR,
        regla_R_DLG,
        regla_R_FLO,
        regla_R_ICO,
        regla_R_TXT,
    )


def _bombear(n: int = 8) -> None:
    for _ in range(n):
        QApplication.processEvents()


@unittest.skipUnless(QT, "requiere PySide6")
class PruebasN2C5Planos(BaseQt):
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

    def _preparar_planos(self, tam=(1366, 768)):
        w, e = self.vacio()
        s = e.ed.add_step("g", "1", True)
        e.cambia()
        e.sel = [s]
        e.ed.dirty = False
        cfg = ajustes_lamina({
            "formato": "A4",
            "orientacion": "vertical",
            "plantilla": predeterminada("A4", "vertical"),
        })
        ident = e.ed.add_plan_page(None, cfg, "Hoja 1")
        e.ed.set_page_graphics(ident, [{"refs": [s], "porcentaje": 100., "offset_mm": [0., 0.]}])
        w.resize(*tam)
        w.show()
        w._mostrar_pagina("planos")
        _bombear(10)
        return w, e, w.panel_planos

    def test_01_barra_planos_decision6_prioridades_y_alturas(self):
        """Decisión 6 + E02 + MP-35 + IA2-14 + H-17: sin edición rápida, BarraAdaptable, Exportar crítica y misma altura."""
        w, _, p = self._preparar_planos((1366, 768))
        self.assertIsInstance(p.barra, BarraAdaptable)
        self.assertNotIsInstance(p.barra, QToolBar)
        # Los 6 botones de edición rápida ya no ocupan la barra superior.
        for acc in (p.a_deshacer, p.a_rehacer, p.a_cortar, p.a_copiar, p.a_pegar, p.a_borrar):
            self.assertIsNone(p.barra.widgetForAction(acc))
        self.assertEqual(p.barra.elemento("exportar").prioridad, PRIORIDAD_CRITICA)
        self.assertFalse(p.barra.elemento("exportar").ocultable)

        b_imp = p.barra.widgetForAction(p.a_imprimir)
        b_exp = p.barra.widgetForAction(p.a_exportar)
        self.assertEqual(b_imp.height(), b_exp.height())

        for tam in ((640, 640), (853, 1019), (1366, 768), (1920, 1032)):
            w.resize(*tam)
            _bombear(8)
            self.assertTrue(b_exp.isVisible(), tam)
            self.assertEqual(regla_R_BAR(w), [], tam)
            self.assertEqual(regla_R_ICO(w), [], tam)

    def test_02_zoom_etiqueta_porcentaje_consolas_y_ajuste_real(self):
        """La pastilla de zoom de Planos muestra el porcentaje real en Consolas también en modo automático."""
        _, _, p = self._preparar_planos()
        self.assertFalse(hasattr(p, "zoom_combo"))
        self.assertTrue(p.automatico)
        self.assertRegex(p.l_zoom.text(), r"^\d+ %$")
        self.assertEqual(p.l_zoom.font().family(), estilo.FUENTE_MONO)

        esperado_auto = f"{round(p.zoom_actual() * 100)} %"
        self.assertEqual(p.l_zoom.text(), esperado_auto)

        p.zoom(1.15)
        self.assertFalse(p.automatico)
        self.assertEqual(p.l_zoom.text(), f"{round(p.factor_zoom * 100)} %")
        self.assertEqual(p.l_zoom.font().family(), estilo.FUENTE_MONO)

        p.b_encajar_zoom.click()
        _bombear(4)
        self.assertTrue(p.automatico)
        self.assertEqual(p.l_zoom.text(), esperado_auto)

    def test_03_zoom_flotante_sobre_la_hoja_con_area_completa(self):
        """La hoja usa todo el lienzo y puede pasar por debajo del zoom."""
        w, _, p = self._preparar_planos()
        for tam in ((640, 640), (853, 1019), (1366, 768), (1920, 1032)):
            w.resize(*tam)
            _bombear(10)
            p.b_encajar_zoom.click()
            _bombear(8)
            area = p.editor.area
            vista = p.editor.vista
            self.assertEqual(area.viewportMargins().top(), 0, tam)
            self.assertEqual(vista.size(), area.viewport().size(), tam)
            p.fijar_zoom(2.0)
            _bombear(8)
            punto = vista.mapFrom(area.viewport(), p.caja_zoom.geometry().center())
            doc = p.editor.documento
            self.assertTrue(QRectF(0, 0, doc.ancho, doc.alto).contains(vista.punto_hoja(punto)), tam)
            self.assertEqual(regla_R_FLO(w), [], tam)

    def test_04_desplegable_unico_plantillas_y_formato_ordenado_sin_personalizado(self):
        """Añadido N2-C5 + H-19 + PC-23: sin botón «▾», acciones en el desplegable, formatos A5..A0 y Personalizado como texto."""
        _, _, p = self._preparar_planos()
        ed = p.editor
        self.assertFalse(hasattr(ed, "b_opciones_plantilla"))
        self.assertEqual(regla_R_ICO(self.w), [])

        # Formatos ordenados de menor a mayor y sin opción muerta «Personalizado».
        formatos = [ed.formato.itemText(i) for i in range(ed.formato.count())]
        self.assertEqual(formatos, ["A5", "A4", "A3", "A2", "A1", "A0"])
        self.assertNotIn("Personalizado", formatos)

        # Acciones de plantilla al final del desplegable único tras un separador.
        textos = [ed.predeterminadas.itemText(i) for i in range(ed.predeterminadas.count())]
        for rotulo in ("Importar plantilla…", "Editar plantilla…", "Volver a la estándar", "Quitar plantilla"):
            self.assertIn(rotulo, textos)

        # Elegir «Quitar plantilla» ejecuta la acción y no deja el rótulo de acción seleccionado.
        idx_quitar = textos.index("Quitar plantilla")
        ed.predeterminadas.setCurrentIndex(idx_quitar)
        _bombear(4)
        self.assertEqual(ed.plantilla["source"], "Hoja sin plantilla")
        self.assertNotEqual(ed.predeterminadas.currentText(), "Quitar plantilla")

        # Plantilla de medidas personalizadas: muestra texto descriptivo en lugar de opción deshabilitada.
        ed.establecer_plantilla({"version": 1, "size": [297., 150.], "source": "SVG", "primitives": []})
        _bombear(4)
        self.assertTrue(ed.formato.isHidden())
        self.assertTrue(ed.formato_personalizado.isVisible())
        self.assertIn("Personalizado", ed.formato_personalizado.text())
        self.assertIn("297", ed.formato_personalizado.text())
        self.assertIn("150", ed.formato_personalizado.text())
        self.assertEqual(ed.valores()["formato"], "Personalizado")

        # «Volver a la estándar» desde el desplegable devuelve el selector ISO.
        textos2 = [ed.predeterminadas.itemText(i) for i in range(ed.predeterminadas.count())]
        ed.predeterminadas.setCurrentIndex(textos2.index("Volver a la estándar"))
        _bombear(4)
        self.assertFalse(ed.formato.isHidden())
        self.assertTrue(ed.formato_personalizado.isHidden())
        self.assertEqual(ed.valores()["formato"], "A4")

    def test_05_dialogos_laminas_y_editor_plantilla_en_dialogo_base(self):
        """Decisión 10 + E06 + H-04 + IA2-02/03 + IA4-06: DialogoBase, PieDialogo fijo, sin recortes ni desborde."""
        w, e, _ = self._preparar_planos((1366, 768))
        escala_inicial = estilo.ESCALA
        try:
            for tam in ((640, 640), (1920, 1032)):
                estilo.activar_escala(estilo.escala_para(*tam))
                w.resize(*tam)
                _bombear(6)
                d_lam = DialogoLaminas(e.M, {}, e.ed.sheet_settings(), e.ed.set_sheet_settings, w)
                d_plt = EditorPlantilla(predeterminada(), {"hoja": "1 de 1"}, w)
                try:
                    for dlg in (d_lam, d_plt):
                        self.assertIsInstance(dlg, DialogoBase)
                        dlg.show()
                        _bombear(10)
                        self.assertEqual(regla_R_DLG(dlg, area_disp=tam), [], (type(dlg).__name__, tam))
                        self.assertEqual(regla_R_TXT(dlg), [], (type(dlg).__name__, tam))
                        self.assertEqual(regla_C1(dlg), [], (type(dlg).__name__, tam))
                finally:
                    for dlg in (d_lam, d_plt):
                        dlg.close()
                        dlg.deleteLater()
                    _bombear(4)
        finally:
            estilo.activar_escala(escala_inicial)

    def test_06_propiedades_texto_sin_huecos_consolas_y_menu_hoja_dm34(self):
        """DM-09 + IA2-15 + PC-27 + DM-34 + H-17 + P-IMP-184: sin huecos gigantes, Consolas en textos, orden DM-34."""
        w, e, p = self._preparar_planos((1920, 1032))
        # Crear segunda hoja para comprobar orden del menú contextual (DM-34).
        e.ed.add_plan_page(None, ajustes_lamina({"plantilla": predeterminada("A4", "vertical")}), "Hoja 2")
        p.mostrar()
        _bombear(8)
        menu = p.crear_menu_hoja()
        acciones = menu.actions()
        self.assertEqual(
            [a.text() for a in acciones if not a.isSeparator()],
            ["Renombrar hoja", "Duplicar hoja", "Subir hoja", "Bajar hoja", "Eliminar hoja"],
        )
        self.assertTrue(acciones[-2].isSeparator())

        # Añadir texto en Planos sigue usando Consolas (P-IMP-184) y sin huecos verticales > 40 px.
        p.a_texto.trigger()
        v = p.editor.vista
        d = v.documento
        k = min((v.width() - 24) / d.ancho, (v.height() - 24) / d.alto)
        pos = QPoint(round((v.width() - d.ancho * k) / 2 + 40 * k), round((v.height() - d.alto * k) / 2 + 60 * k))
        QTest.mouseClick(v, Qt.MouseButton.LeftButton, pos=pos)
        _bombear(8)
        t = p.editor.editor_textos
        self.assertIsNotNone(t.actual)
        self.assertEqual(t.actual.t["font"], estilo.FUENTE_MONO)
        self.assertEqual(t.form_campos.horizontalSpacing(), estilo.E3)
        self.assertEqual(t.form_campos.verticalSpacing(), estilo.E2)
        self.assertEqual(p.editor.form_hoja.horizontalSpacing(), estilo.E3)

        # Medir huecos verticales entre controles visibles del formulario de texto.
        campos_vis = []
        for r in range(t.form_campos.rowCount()):
            it = t.form_campos.itemAt(r, t.form_campos.ItemRole.FieldRole)
            if it is not None and it.widget() is not None and it.widget().isVisible():
                campos_vis.append(it.widget())
        for a, b in zip(campos_vis, campos_vis[1:]):
            hueco = b.geometry().top() - a.geometry().bottom()
            self.assertLess(hueco, 40, (a, b, hueco))

        # Banner de aviso/error en tarjeta redondeada (H-17).
        self.assertEqual(p.editor._marco_error.objectName(), "avisoPlanos")
        p.editor._fijar_error("Aviso de prueba")
        self.assertTrue(p.editor._marco_error.isVisible())

        # Recálculo de ancho_panel al cambiar escala (H-19 / MP-36).
        ancho_norm = ancho_panel(p.editor)
        estilo.activar_escala("grande")
        try:
            p.escalar()
            _bombear(4)
            self.assertGreaterEqual(p.editor.panel_inspector.width(), ancho_norm)
        finally:
            estilo.activar_escala("normal")
            p.escalar()
            _bombear(4)


if __name__ == "__main__":
    unittest.main()
