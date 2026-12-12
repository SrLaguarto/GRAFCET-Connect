"""Pruebas unitarias y de interfaz de la tanda F2b (Planos: funciones, recintos y dependencias)."""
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
    from PySide6.QtCore import QEvent, QPoint, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication
    from escritorio.carpetas import predeterminada
    from escritorio.hojas import dibujo_vinculado, expandir_recintos
    from escritorio.laminas import DocumentoHoja
    from escritorio.plantillas import EditorPlantilla


@unittest.skipUnless(QT, "requiere PySide6")
class PruebasF2bPlanos(BaseQt):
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
            e.ed.set_page_graphics(ident, [{"refs": refs, "porcentaje": 100.0, "offset_mm": [0.0, 0.0]}])
        return ident

    def _ir_planos(self):
        self.w._mostrar_pagina("planos")
        QApplication.processEvents()
        return self.w.panel_planos

    def test_SF2B_01_subpestana_cajetin_enlazada_al_proyecto(self):
        """La subpestaña Cajetín enlaza sus datos al proyecto mientras escala y formato quedan por hoja."""
        w, e, s = self._preparar()
        h1 = self._crear_hoja(e, [s], nombre="Hoja 1")
        h2 = self._crear_hoja(e, [s], nombre="Hoja 2")
        p = self._ir_planos()

        self.assertIsNotNone(p.editor.b_tab_formato)
        self.assertIsNotNone(p.editor.b_tab_cajetin)
        self.assertEqual(p.editor.paginas_hoja.currentIndex(), 0)
        p.editor.b_tab_cajetin.click()
        QApplication.processEvents()
        self.assertEqual(p.editor.paginas_hoja.currentIndex(), 1)

        p.editor.campos["autor"].setText("Ana Docente")
        p.editor.campos["centro"].setText("IES Técnico")
        p.editor.campos["numero"].setText("PL-01")
        p.editor.b_tab_formato.click()
        p.editor.escala_cajetin.setCurrentIndex(p.editor.escala_cajetin.findData("1:2"))
        QApplication.processEvents()
        p.aplicar()

        w.mostrar_hoja(h2)
        QApplication.processEvents()
        self.assertEqual(p.editor.campos["autor"].text(), "Ana Docente")
        self.assertEqual(p.editor.campos["centro"].text(), "IES Técnico")
        self.assertEqual(p.editor.campos["numero"].text(), "PL-01")
        self.assertEqual(p.editor.campos["escala"].text(), "")
        self.assertEqual(e.ed.sheet_settings()["campos"]["autor"], "Ana Docente")

        w.mostrar_hoja(h1)
        self.assertEqual(p.editor.campos["escala"].text(), "1:2")

    def test_SF2B_02_traer_grafcet_directo_sin_salir_de_planos(self):
        """Traer GRAFCET ▾ inserta el diagrama o un parcial sin abandonar la pestaña Planos."""
        w, e, s1 = self._preparar()
        s1b = e.ed.add_step("g", "2", False, at=(0, 120))
        t1, _ = e.ed.add_transition("g", "1", [s1], [s1b], at=(0, 60), label="t1")
        s2 = e.ed.add_step("g", "3", True, at=(250, 0))
        s2b = e.ed.add_step("g", "4", False, at=(250, 120))
        t2, _ = e.ed.add_transition("g", "1", [s2], [s2b], at=(250, 60), label="t2")
        e.cambia()
        self._crear_hoja(e, nombre="Hoja vacía")
        p = self._ir_planos()

        p._rellenar_menu_traer()
        textos = [a.text() for a in p.menu_traer.actions() if not a.isSeparator()]
        self.assertTrue(any(t.startswith("Todo el diagrama") for t in textos))
        self.assertTrue(any(t.startswith("Cadena 1") for t in textos))
        self.assertIn("Seleccionar región en GRAFCET…", textos)

        accion_cad = next(a for a in p.menu_traer.actions() if a.text().startswith("Cadena 1"))
        accion_cad.trigger()
        QApplication.processEvents()
        self.assertEqual(w.paginas_es.currentIndex(), 2)
        self.assertEqual(len(p.graficos), 1)
        elegidos = set(p.graficos[0]["refs"])
        self.assertIn(elegidos, ({s1, s1b, t1}, {s2, s2b, t2}))

        accion_region = next(a for a in p.menu_traer.actions() if a.text() == "Seleccionar región en GRAFCET…")
        accion_region.trigger()
        QApplication.processEvents()
        self.assertEqual(w.paginas_es.currentIndex(), 0)
        self.assertTrue(w.aviso_traer.isVisible())
        w.cancelar_traer()

    def test_SF2B_03_crear_al_100_y_encajar_manualmente(self):
        """La pantalla vacía propone A4 autoencajado o A3 horizontal y los preajustes de escala funcionan."""
        w, e, s1 = self._preparar()
        # Diagrama alto (~1020 u ≈ 270 mm) que requiere encaje para caber en A4 vertical.
        e.ed.add_step("g", "2", at=(0, 1020))
        e.cambia()
        p = self._ir_planos()

        self.assertTrue(p.vacio.isVisible())
        self.assertIn("GRAFCET", p.vacio.b_crear_primera.text())
        self.assertTrue(p.vacio.b_crear_a3.isVisible())
        p.vacio.b_crear_primera.click()
        QApplication.processEvents()

        self.assertIsNotNone(p.editor)
        self.assertEqual(p.lista.count(), 1)
        self.assertEqual(p.graficos[0]["porcentaje"], 100.0)
        self.assertTrue(p.editor.documento.se_sale())

        p.b_tamano_50.click()
        QApplication.processEvents()
        self.assertEqual(p.graficos[0]["porcentaje"], 50.0)
        p.b_encajar_grafico.click()
        QApplication.processEvents()
        self.assertGreaterEqual(p.graficos[0]["porcentaje"], 50.0)
        self.assertLess(p.graficos[0]["porcentaje"], 100.0)
        self.assertFalse(p.editor.documento.se_sale())

    def test_SF2B_04_escala_normalizada_y_margen_informativo(self):
        """La escala del cajetín ofrece S/E y normalizadas ISO y el margen es una ficha informativa."""
        w, e, s = self._preparar()
        self._crear_hoja(e, [s])
        p = self._ir_planos()
        ed = p.editor

        self.assertTrue(ed.margen.isHidden())
        self.assertTrue(ed.margen_info.isVisible())
        self.assertIn("encuadernación", ed.margen_info.text())
        self.assertEqual(ed.escala_cajetin.currentData(), "")
        self.assertEqual(ed.documento.escala_rotulo, "S/E")

        ed.escala_cajetin.setCurrentIndex(ed.escala_cajetin.findData("1:5"))
        QApplication.processEvents()
        self.assertEqual(ed.campos["escala"].text(), "1:5")
        self.assertEqual(ed.documento.escala_rotulo, "1:5")
        ruta = Path(self.docs.name) / "escala.svg"
        ed.documento.exportar_svg(ruta)
        self.assertIn("1:5", ruta.read_text(encoding="utf-8"))

        ed.establecer_plantilla({
            "version": 1,
            "size": [210.0, 297.0],
            "inner_frame": [15.0, 10.0, 185.0, 277.0],
            "source": "Personalizada",
            "primitives": [],
        })
        QApplication.processEvents()
        self.assertIn("Izq. 15", ed.margen_info.text())

    def test_SF2B_05_matriz_3x3_anclaje_texto(self):
        """La matriz 3×3 sustituye a los desplegables de anclaje e indica la línea base heredada."""
        plt = {
            "version": 1,
            "size": [210.0, 297.0],
            "source": "Personalizada",
            "primitives": [
                {
                    "kind": "text",
                    "text": "Heredado",
                    "x": 20.0,
                    "y": 40.0,
                    "height": 3.5,
                    "rotation": 0.0,
                    "valign": "baseline",
                },
            ],
        }
        dlg = EditorPlantilla(plt, {})
        try:
            dlg.show()
            QApplication.processEvents()
            self.assertTrue(dlg.alineacion.isHidden())
            self.assertTrue(dlg.vertical.isHidden())
            dlg.lista.setCurrentRow(0)
            QApplication.processEvents()
            self.assertTrue(dlg.matriz_anclaje.nota_base.isVisible())

            dlg.matriz_anclaje.botones[("center", "middle")].click()
            QApplication.processEvents()
            self.assertFalse(dlg.matriz_anclaje.nota_base.isVisible())
            self.assertEqual(dlg.alineacion.currentData(), "center")
            self.assertEqual(dlg.vertical.currentData(), "middle")
            self.assertEqual(dlg.actual.t["align"], "center")
            self.assertEqual(dlg.actual.t["valign"], "middle")
        finally:
            dlg.close()
            dlg.deleteLater()

    def test_SF2B_06_recintos_unidad_dependencias_independientes_y_menu_contextual(self):
        """Los recintos vienen como unidad y sus dependencias en Planos son independientes de la pestaña GRAFCET."""
        w, e, _ = self._preparar()
        s_enc = e.ed.add_step("g", "0", False, kind="enclosing", at=(0, 0))
        p1 = e.ed.add_partial("R1")
        r1_a = e.ed.add_step(p1, "10", True, at=(180, 120))
        r1_b = e.ed.add_step(p1, "11", False, at=(180, 220))
        e.ed.add_enclosure(s_enc, p1, [r1_a])
        e.cambia()

        # Traer una sola etapa del recinto trae todo el recinto y su marco.
        refs_exp = expandir_recintos(e, [r1_a])
        self.assertIn(p1, refs_exp)
        self.assertIn(r1_b, refs_exp)

        # Una hoja antigua que solo guarde las etapas del recinto también recupera su marco.
        mod_antiguo = dibujo_vinculado(e, [r1_a, r1_b])
        self.assertTrue(any(p["id"] == p1 for p in mod_antiguo.get("partials", [])))

        # Aunque la pestaña GRAFCET tenga dependencias activas, en Planos arrancan desactivadas.
        w.diagrama.dependencias = True
        h_solo = self._crear_hoja(e, refs_exp, nombre="Solo recinto")
        h_junto = self._crear_hoja(e, [s_enc, *refs_exp], nombre="Con encapsulante")
        p = self._ir_planos()

        w.mostrar_hoja(h_solo)
        QApplication.processEvents()
        self.assertFalse(p.editor.mostrar_dependencias.isChecked())
        self.assertEqual(p.editor.documento._lineas_dependencia, [])
        # Sin la encapsulante en la hoja, activar la casilla no dibuja líneas colgantes.
        p.editor.mostrar_dependencias.setChecked(True)
        QApplication.processEvents()
        self.assertEqual(p.editor.documento._lineas_dependencia, [])

        w.mostrar_hoja(h_junto)
        QApplication.processEvents()
        self.assertFalse(p.editor.mostrar_dependencias.isChecked())
        self.assertEqual(p.editor.documento._lineas_dependencia, [])

        # Menú contextual sobre el recinto permite forzar «Mostrar» aunque la hoja esté desactivada.
        capa = p.editor.documento.capas[0]
        from escritorio.diagrama import cajas_parciales, posiciones
        box = cajas_parciales(capa.modelo, posiciones(capa.modelo))[p1]
        cx_mm, cy_mm = DocumentoHoja._punto_mm(capa, (box["x0"] + box["x1"]) / 2.0, (box["y0"] + box["y1"]) / 2.0)
        v = p.editor.vista
        k = min((v.width() - 24) / p.editor.documento.ancho, (v.height() - 24) / p.editor.documento.alto)
        pos_v = QPoint(round((v.width() - p.editor.documento.ancho * k) / 2 + cx_mm * k),
                       round((v.height() - p.editor.documento.alto * k) / 2 + cy_mm * k))
        menu = p.crear_menu_lienzo(pos_v)
        sub = next((a.menu() for a in menu.actions() if a.menu() is not None and "Dependencia" in a.text()), None)
        self.assertIsNotNone(sub)
        next(a for a in sub.actions() if a.text() == "Mostrar").trigger()
        QApplication.processEvents()
        self.assertEqual(p.editor.dependencias_excepciones.get(p1), "mostrar")
        self.assertTrue(p.editor.documento._lineas_dependencia)

        ruta = Path(self.docs.name) / "recinto_dep.svg"
        p.editor.documento.exportar_svg(ruta)
        self.assertIn("stroke-dasharray", ruta.read_text(encoding="utf-8"))

    def test_SF2B_07_compatibilidad_archivo_1x(self):
        """Guardar ajustes de dependencias en .grafnet conserva las claves en 2.0 y no rompe 1.x."""
        import json
        import subprocess
        w, e, s = self._preparar()
        self._crear_hoja(e, [s], nombre="Hoja dep")
        p = self._ir_planos()
        p.editor.mostrar_dependencias.setChecked(True)
        p.editor.dependencias_excepciones[s] = "ocultar"
        p.editor.actualizar()
        p.aplicar()

        ruta = Path(self.docs.name) / "compat_f2b.grafnet"
        self.assertTrue(w._guardar_archivo(ruta))
        self.assertTrue(w.abrir_ruta(ruta))
        guardados = w.edicion.ed.sheet_links()[0]["ajustes"]
        self.assertTrue(guardados.get("mostrar_dependencias"))
        self.assertEqual(guardados.get("dependencias_excepciones"), {s: "ocultar"})

        raiz_1x = ROOT.parent / "implementacion"
        if (raiz_1x / "grafcet" / "laminas.py").is_file():
            datos = json.dumps(guardados)
            codigo = (
                "import json, sys; sys.path.insert(0, sys.argv[1]); "
                "from grafcet.laminas import ajustes_lamina; "
                "r = ajustes_lamina(json.loads(sys.argv[2])); "
                "assert r['formato'] == 'A4'"
            )
            res = subprocess.run([sys.executable, "-c", codigo, str(raiz_1x), datos], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr)
