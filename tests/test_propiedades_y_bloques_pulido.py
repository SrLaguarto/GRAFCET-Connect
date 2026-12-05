"""Pruebas de menús de variable, conmutador y duración en Propiedades y bloques."""
from __future__ import annotations

import unittest

from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QColor
    from PySide6.QtWidgets import QApplication
    from escritorio.acciones import SIN_VARIABLES, opciones_variable
    from escritorio.bloques import normalizar_duracion
    from escritorio.menu_variable import ComboMenu, ROL_PAPEL, UMBRAL_FILTRO
    from escritorio.partes_propiedades import ConmutadorPartes


def _bombear(n: int = 5) -> None:
    app = QApplication.instance()
    for _ in range(n):
        app.processEvents()


@unittest.skipUnless(QT, "requiere PySide6")
class PropiedadesYBloquesPulidoQt(BaseQt):
    def test_PC3_01_menus_variables_sin_elija_ni_filtrar(self):
        v = {"q1": ("output", "bool"), "m1": ("internal", "bool")}
        ops_con = opciones_variable(v, ["q1", "m1"], "")
        self.assertFalse(any("Elija" in txt for txt, _, _ in ops_con))
        self.assertEqual(ops_con[0], ("Salidas", None, False))
        ops_vacio = opciones_variable({}, [], "")
        self.assertEqual(ops_vacio, [(SIN_VARIABLES, "", False)])

        combo_corto = ComboMenu()
        self.addCleanup(combo_corto.deleteLater)
        for i in range(UMBRAL_FILTRO):
            combo_corto.addItem(f"q{i:02d}", f"q{i:02d}")
            combo_corto.setItemData(combo_corto.count() - 1, "output", ROL_PAPEL)
        self.assertFalse(combo_corto.con_filtro())
        combo_corto.resize(220, 30)
        combo_corto.show()
        _bombear()
        combo_corto.showPopup()
        _bombear()
        self.assertIsNone(combo_corto.filtro_menu.etiqueta)
        combo_corto.hidePopup()

        combo = ComboMenu()
        self.addCleanup(combo.deleteLater)
        for i in range(UMBRAL_FILTRO + 4):
            combo.addItem(f"q{i:02d}", f"q{i:02d}")
            combo.setItemData(combo.count() - 1, "output", ROL_PAPEL)
        self.assertTrue(combo.con_filtro())
        combo.resize(220, 30)
        combo.show()
        _bombear()
        combo.showPopup()
        _bombear()
        self.assertIsNotNone(combo.filtro_menu.etiqueta)
        self.assertTrue(combo.filtro_menu.etiqueta.isVisible())
        combo.hidePopup()

        w, e = self.vacio()
        e.ed.add_variable("q1", "output", {"kind": "bool"})
        s0 = e.ed.add_step("g", "0", True, at=(100, 80))
        did = e.ed.add_draft_action((140, 80), {"tipo": "activacion", "etapa": s0})
        e.cambia()
        e.pedir_accion(s0, did)
        w._abrir_opciones()
        _bombear()
        p = w.props
        self.assertEqual(p.pagina, "accion")
        items = [p.accion.variable.itemText(i) for i in range(p.accion.variable.count())]
        self.assertGreaterEqual(len(items), 2)
        self.assertEqual(items[0], "Salidas")
        self.assertFalse(any("Elija" in t for t in items))
        self.assertEqual(p.accion.variable.currentIndex(), -1)
        self.assertEqual(p.accion.variable.currentText(), "")

    def test_PC3_02_conmutador_marca_blanca_solo_en_activo(self):
        c = ConmutadorPartes([("evento", "Evento", "#7c3aed"), ("accion", "Acción", "#0d9488")])
        self.addCleanup(c.deleteLater)
        c.show()
        _bombear()

        def tiene_marca_blanca(boton) -> bool:
            img = boton.grab().toImage()
            w, h = img.width(), img.height()
            cy = h // 2
            blancos = 0
            for x in range(8, min(22, w)):
                for y in range(max(0, cy - 4), min(h, cy + 5)):
                    if img.pixelColor(x, y) == QColor("#ffffff"):
                        blancos += 1
            return blancos >= 16

        self.assertTrue(tiene_marca_blanca(c.botones["evento"]))
        self.assertFalse(tiene_marca_blanca(c.botones["accion"]))
        c.poner("accion")
        _bombear()
        self.assertFalse(tiene_marca_blanca(c.botones["evento"]))
        self.assertTrue(tiene_marca_blanca(c.botones["accion"]))

    def test_PC3_03_duracion_asume_segundos_y_aplica_al_perder_foco(self):
        self.assertEqual(normalizar_duracion("3"), "3s")
        self.assertEqual(normalizar_duracion(" 2,5 "), "2,5s")
        self.assertEqual(normalizar_duracion("500 ms"), "500ms")
        self.assertEqual(normalizar_duracion("0"), "")
        self.assertEqual(normalizar_duracion("0s"), "")
        self.assertIsNone(normalizar_duracion("abc"))

        w, e = self.vacio()
        e.ed.add_variable("a", "input", {"kind": "bool"})
        s0 = e.ed.add_step("g", "0", True, at=(100, 80))
        s1 = e.ed.add_step("g", "1", False, at=(100, 220))
        tid, _ = e.ed.add_transition("g", "a", [s0], [s1], at=(100, 150))
        e.cambia()
        e.seleccionar([tid])
        w._abrir_opciones()
        _bombear()
        p = w.props
        p._desde_bloques("1s/a")
        _bombear()
        lienzo = p.prog.lienzo
        lienzo._abrir_editor(QRectF(10, 10, 46, 22), (0,), "t1")
        _bombear()
        ed = lienzo._editor
        self.assertIsNotNone(ed)
        ed.setText("4")
        ed.editingFinished.emit()
        _bombear()
        self.assertIn("4 s", e.texto_condicion(tid))


if __name__ == "__main__":
    unittest.main()
