"""Comprobaciones de la tanda N1 (anotaciones 1 a 4 de la revisión del responsable)."""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

try:
    from PySide6.QtCore import QPointF, QRect, Qt
    from PySide6.QtGui import QFontMetrics
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QAbstractItemView, QApplication, QPlainTextEdit, QWidget
    from tools import hoja_contactos as HC
    from test_editor_cadenas import BaseQt
    QT = True
except ImportError:
    QT = False
    BaseQt = unittest.TestCase  # type: ignore[misc,assignment]


@unittest.skipUnless(QT, "requiere PySide6")
class PruebasN1Variables(BaseQt):
    def test_SN103_variables_a_960x1040_sin_recorte_y_margen_eliminar(self):
        w, e = self.vacio()
        e.nueva_variable("sensor_largo", "input", "bool")
        w.resize(960, 1040)
        w.show()
        self.app.processEvents()
        self.app.processEvents()

        self.assertEqual(w.derecho.width(), 250)
        ancho_vars = w.variables.width()
        botones = [*w.variables.b_nuevas.values(), w.variables.b_quitar]
        for boton in botones:
            caja = QRect(boton.mapTo(w.variables, boton.rect().topLeft()), boton.size())
            self.assertGreaterEqual(caja.left(), 0)
            self.assertLessEqual(caja.right(), ancho_vars - 1, boton.text())

        fm = QFontMetrics(w.variables.b_quitar.font())
        self.assertGreaterEqual(w.variables.b_quitar.width(), fm.horizontalAdvance("Eliminar selección") + 16)

        indice_tipo = w.variables.tabla.model().index(0, 2)
        w.variables.tabla.setCurrentIndex(indice_tipo)
        w.variables.tabla.edit(indice_tipo, QAbstractItemView.EditTrigger.AllEditTriggers, None)
        self.app.processEvents()
        rect_col = w.variables.tabla.visualRect(indice_tipo)
        self.assertGreaterEqual(rect_col.width(), 44)
        self.assertLessEqual(rect_col.right(), w.variables.tabla.viewport().width())


@unittest.skipUnless(QT, "requiere PySide6")
class PruebasN1Propiedades(unittest.TestCase):
    def _contexto(self, ancho: int = 1366, alto: int = 768):
        HC.aplicacion()
        c = HC.Contexto(ancho, alto)
        self.addCleanup(c.cerrar)
        HC._edicion(c)
        return c

    def _abrir_accion(self, c, sid: str, aid: str) -> None:
        c.e.accion, c.e.ver_accion, c.e.sel = aid, True, [sid]
        c.e.cambiado.emit()
        c.w._abrir_opciones()

    def test_SN101_temporizador_nace_vacio_con_o_sin_etapa_previa(self):
        from escritorio.bloques import arbol_a_texto

        c = self._contexto()
        t0 = c.ids["transiciones"][0]
        tr = next(t for t in c.e.ed.model["transitions"] if t["id"] == t0)
        previas = tr.get("preRefs", [])
        self.assertEqual(len(previas), 1)
        previa_id = previas[0]
        c.e.renombrar(previa_id, "7")

        # 1) Transición con una sola etapa ordinaria previa.
        c.e.seleccionar([t0])
        c.w._abrir_opciones()
        HC._bombear(4)
        p = c.w.flot.panel
        self.assertEqual(arbol_a_texto(p.prog.banda.nodo("temp")), "delay(?, ?, ?)")
        self.assertEqual(arbol_a_texto(p.prog.banda.nodo("retardo_activar")), "3s/X7")

        # 2) Transición precedida por dos etapas en simultaneidad (Y) -> operando vacío (?)
        b_id = c.e.poner_barra(QPointF(400, 260), "Y")
        t_barra = c.e.poner_transicion(QPointF(400, 320))
        c.e.ed.bar_link(b_id, "arriba", previa_id)
        c.e.ed.bar_link(b_id, "arriba", c.ids["etapas"][1])
        c.e.ed.bar_link(b_id, "abajo", t_barra)
        c.e.cambia()
        c.e.seleccionar([t_barra])
        c.w._abrir_opciones()
        HC._bombear(4)
        self.assertEqual(arbol_a_texto(p.prog.banda.nodo("temp")), "delay(?, ?, ?)")

        # 3) Transición sin etapas previas (suelta) -> operando vacío (?)
        t_suelta = c.e.poner_transicion(QPointF(540, 320))
        c.e.seleccionar([t_suelta])
        c.w._abrir_opciones()
        HC._bombear(4)
        self.assertEqual(arbol_a_texto(p.prog.banda.nodo("temp")), "delay(?, ?, ?)")
        self.assertEqual(arbol_a_texto(p.prog.banda.nodo("retardo_desactivar")), "?/3s")

        # 4) Acción condicionada / por evento -> siempre vacío (?)
        aid_cond = next(a["id"] for a in c.e.ed.model["actions"] if c.e.datos_accion(a["id"])["tipo"] == "condicionada")
        self._abrir_accion(c, c.ids["etapas"][2], aid_cond)
        HC._bombear(4)
        self.assertEqual(arbol_a_texto(p.prog.banda.nodo("temp")), "delay(?, ?, ?)")
        self.assertEqual(arbol_a_texto(p.prog.banda.nodo("retardo_activar")), "3s/?")

    def test_SN102_intro_acepta_y_cierra_popups_y_ctrl_intro_en_multilinea(self):
        c = self._contexto(1366, 768)
        mid = c.e.poner_macro(QPointF(500, 200))
        sid0 = c.ids["etapas"][0]
        t0 = c.ids["transiciones"][0]
        aid_cont = next(a["id"] for a in c.e.ed.model["actions"] if c.e.datos_accion(a["id"])["tipo"] == "continua")
        aid_cond = next(a["id"] for a in c.e.ed.model["actions"] if c.e.datos_accion(a["id"])["tipo"] == "condicionada")
        app = QApplication.instance()

        # 1) Intro recién abierto el popup (sin hacer clic dentro; foco en VistaDiagrama)
        for abrir in (
            lambda: (c.e.seleccionar([sid0]), c.w._abrir_opciones()),
            lambda: (c.e.seleccionar([mid]), c.w._abrir_opciones()),
            lambda: (c.e.seleccionar([t0]), c.w._abrir_opciones()),
            lambda: self._abrir_accion(c, c.ids["etapas"][1], aid_cont),
            lambda: self._abrir_accion(c, c.ids["etapas"][2], aid_cond),
        ):
            abrir()
            HC._bombear(4)
            self.assertTrue(c.w.flot.hay_ventanas())
            receptor = app.focusWidget() or c.w.diagrama
            QTest.keyClick(receptor, Qt.Key.Key_Return)
            HC._bombear(4)
            self.assertFalse(c.w.flot.hay_ventanas())

        # 2) Intro desde campo de texto de Etapa confirma el cambio y cierra; Keypad Enter también
        c.e.seleccionar([sid0])
        c.w._abrir_opciones()
        HC._bombear(4)
        p = c.w.flot.panel
        p.s_etiqueta.setFocus()
        p.s_etiqueta.setText("22")
        QTest.keyClick(p.s_etiqueta, Qt.Key.Key_Return)
        HC._bombear(4)
        self.assertFalse(c.w.flot.hay_ventanas())
        self.assertEqual(c.e.nombres[sid0], "22")

        c.e.seleccionar([sid0])
        c.w._abrir_opciones()
        HC._bombear(4)
        QTest.keyClick(c.w.flot.principal, Qt.Key.Key_Enter, Qt.KeyboardModifier.KeypadModifier)
        HC._bombear(4)
        self.assertFalse(c.w.flot.hay_ventanas())

        # 3) Multilínea: Intro inserta salto de línea sin cerrar; Ctrl+Intro acepta y cierra
        c.e.seleccionar([sid0])
        c.w._abrir_opciones()
        HC._bombear(4)
        v = c.w.flot.principal
        multi = QPlainTextEdit(v)
        multi.show()
        multi.setFocus()
        HC._bombear(2)
        QTest.keyClick(multi, Qt.Key.Key_Return)
        HC._bombear(2)
        self.assertTrue(c.w.flot.hay_ventanas())
        self.assertEqual(multi.toPlainText(), "\n")
        QTest.keyClick(multi, Qt.Key.Key_Return, Qt.KeyboardModifier.ControlModifier)
        HC._bombear(4)
        self.assertFalse(c.w.flot.hay_ventanas())

    def test_SN104_popups_propiedades_sin_recorte_derecho(self):
        c = self._contexto(1366, 768)
        mid = c.e.poner_macro(QPointF(500, 200))
        sid0, sid1, sid2 = c.ids["etapas"][:3]
        t0 = c.ids["transiciones"][0]

        c.e.nueva_variable("CT", "internal", {"kind": "int"})
        for tipo, variable in (("activacion", "aux"), ("desactivacion", "aux"), ("activacion", "CT"), ("evento", "aux")):
            c.e.poner_accion(sid2, {"tipo": tipo, "variable": variable, "valor": "1", "evento": "↑marcha"})

        aid_cont = next(a["id"] for a in c.e.ed.model["actions"] if c.e.datos_accion(a["id"])["tipo"] == "continua")
        aid_cond = next(a["id"] for a in c.e.ed.model["actions"] if c.e.datos_accion(a["id"])["tipo"] == "condicionada")
        aid_des = next(a["id"] for a in c.e.ed.model["actions"] if c.e.datos_accion(a["id"])["tipo"] == "desactivacion")
        aid_ev = next(a["id"] for a in c.e.ed.model["actions"] if c.e.datos_accion(a["id"])["tipo"] == "evento")
        aid_act_bool = next(a["id"] for a in c.e.ed.model["actions"]
                            if c.e.datos_accion(a["id"])["tipo"] == "activacion" and c.e.datos_accion(a["id"])["variable"] == "aux")
        aid_act_num = next(a["id"] for a in c.e.ed.model["actions"]
                           if c.e.datos_accion(a["id"])["tipo"] == "activacion" and c.e.datos_accion(a["id"])["variable"] == "CT")

        casos = [
            ("etapa", lambda: (c.e.seleccionar([sid0]), c.w._abrir_opciones())),
            ("macro", lambda: (c.e.seleccionar([mid]), c.w._abrir_opciones())),
            ("transicion", lambda: (c.e.seleccionar([t0]), c.w._abrir_opciones())),
            ("continua", lambda: self._abrir_accion(c, sid1, aid_cont)),
            ("condicionada", lambda: self._abrir_accion(c, sid2, aid_cond)),
            ("activacion", lambda: self._abrir_accion(c, sid2, aid_act_bool)),
            ("desactivacion", lambda: self._abrir_accion(c, sid2, aid_des)),
            ("activacion_numerica", lambda: self._abrir_accion(c, sid2, aid_act_num)),
            ("evento", lambda: self._abrir_accion(c, sid2, aid_ev)),
        ]

        for ancho, alto in ((960, 1040), (1366, 768), (1920, 1080)):
            c.w.resize(ancho, alto)
            HC._bombear(4)
            for nombre, abrir in casos:
                c.w.flot.cerrar()
                HC._bombear(2)
                abrir()
                HC._bombear(4)
                v = c.w.flot.principal
                p = c.w.flot.panel
                for hijo in v.findChildren(QWidget):
                    if not hijo.isVisibleTo(v) or hijo is v:
                        continue
                    padre = hijo.parentWidget()
                    if padre is not None and padre is not v:
                        self.assertLessEqual(hijo.geometry().right(), padre.width() - 1, (ancho, alto, nombre, hijo, padre))
                    caja_v = QRect(hijo.mapTo(v, hijo.rect().topLeft()), hijo.size())
                    self.assertLessEqual(caja_v.right(), v.width() - 1, (ancho, alto, nombre, hijo))

                if nombre == "etapa":
                    self.assertLessEqual(v.width(), 920)
                    self.assertIs(p.s_etiqueta.parentWidget(), v.caja_etiqueta)
                    for ctrl in (p.s_tipo, p.s_comentario, p.s_colocacion):
                        self.assertEqual(ctrl.width(), 320, (ancho, alto, ctrl))
                elif nombre == "macro":
                    self.assertLessEqual(v.width(), 920)
                    self.assertIs(p.m_etiqueta.parentWidget(), v.caja_etiqueta)
                    for ctrl in (p.m_tipo, p.m_comentario):
                        self.assertEqual(ctrl.width(), 320, (ancho, alto, ctrl))


if __name__ == "__main__":
    unittest.main()
