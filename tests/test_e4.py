"""Selección, edición explícita y vida de los campos en línea de una acción."""
import unittest
from unittest.mock import patch

try:
    from PySide6.QtCore import QEvent, QPoint, Qt
    from PySide6.QtGui import QContextMenuEvent
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QMenu
    from shiboken6 import isValid
except ImportError:
    QT = False
else:
    from escritorio import bloques
    from escritorio.bloques import area as bloques_area
    from tools import hoja_contactos as hc

    QT = True


@unittest.skipUnless(QT, "Falta PySide6")
class EdicionAccionesE4(unittest.TestCase):
    def setUp(self):
        self.app = hc.aplicacion()
        c = hc.Contexto(1366, 768)
        self.addCleanup(c.cerrar)
        hc._edicion(c)
        self.w, self.e = c.w, c.e
        self.sid, self.otra_etapa = c.ids["etapas"][:2]
        self.e.nueva_variable("contador", "internal", {"kind": "int"})
        self.aid = self.crear_accion(self.sid, "0")
        self.e.seleccionar([])
        self.vista = self.w.diagrama
        hc._bombear()

    def crear_accion(self, sid, valor, **campos):
        datos = {"tipo": "activacion", "variable": "contador", "valor": valor, **campos}
        self.assertIsNone(self.e.poner_accion(sid, datos))
        return next(a["id"] for a in self.e.acciones(sid) if a["variable"] == datos["variable"])

    def clic_dibujo(self, doble=False):
        clic = QTest.mouseDClick if doble else QTest.mouseClick
        clic(self.vista.viewport(), Qt.MouseButton.LeftButton, pos=self.vista.mapFromScene(self.e.centro(self.aid)))
        hc._bombear()

    def abrir_por_dibujo(self):
        self.clic_dibujo()
        self.clic_dibujo(doble=True)
        self.assertTrue(self.w.flot.hay_ventanas())
        lienzo = self.w.props.accion.prog.lienzo
        self.assertTrue(lienzo.isVisible())
        return lienzo

    @staticmethod
    def punto_campo(lienzo, indice=0):
        lienzo._calcular(lienzo.width())
        puntos = [r.center().toPoint() for r, tipo, _, _ in lienzo._piezas if tipo == "campo"]
        return puntos[indice]

    def valor(self, aid=None):
        return self.e.datos_accion(aid or self.aid)["valor"]

    def test_dibujo_selecciona_y_supr_es_un_paso_de_historial(self):
        self.clic_dibujo()
        self.assertEqual(self.e.accion_activa(), self.aid)
        self.assertFalse(self.w.flot.hay_ventanas())
        anteriores = len(self.e.ed.undo_stack)
        QTest.keyClick(self.vista, Qt.Key.Key_Delete)
        self.assertFalse(self.e.existe_accion(self.aid))
        self.assertTrue(any(s["id"] == self.sid for s in self.e.M["steps"]))
        self.assertEqual(len(self.e.ed.undo_stack), anteriores + 1)
        QTest.keyClick(self.vista, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(self.valor(), "0")
        QTest.keyClick(self.vista, Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier)
        self.assertFalse(self.e.existe_accion(self.aid))

    def test_clic_en_cero_selecciona_doble_clic_edita_y_escape_cancela_el_campo(self):
        lienzo = self.abrir_por_dibujo()
        punto = self.punto_campo(lienzo)
        QTest.mouseClick(lienzo, Qt.MouseButton.LeftButton, pos=punto)
        self.assertIsNone(lienzo._editor)
        self.assertEqual(self.e.accion_activa(), self.aid)
        QTest.mouseDClick(lienzo, Qt.MouseButton.LeftButton, pos=punto)
        editor = lienzo._editor
        self.assertEqual(editor.selectedText(), "0")
        QTest.keyClicks(editor, "12")
        QTest.keyClick(editor, Qt.Key.Key_Home)
        QTest.keyClick(editor, Qt.Key.Key_Delete)
        QTest.keyClick(editor, Qt.Key.Key_Backspace)
        self.assertEqual(editor.text(), "2")
        self.assertEqual(self.valor(), "0")
        QTest.keyClick(editor, Qt.Key.Key_Escape)
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        self.assertFalse(isValid(editor))
        self.assertIsNone(lienzo._editor)
        self.assertTrue(self.w.flot.hay_ventanas())
        self.assertEqual(self.valor(), "0")

    def test_teclado_y_menu_editan_el_campo(self):
        self.clic_dibujo()
        QTest.keyClick(self.vista, Qt.Key.Key_F2)
        hc._bombear()
        self.assertTrue(self.w.flot.hay_ventanas())
        lienzo = self.w.props.accion.prog.lienzo
        for tecla in (Qt.Key.Key_Return, Qt.Key.Key_F2):
            punto = self.punto_campo(lienzo)
            QTest.mouseClick(lienzo, Qt.MouseButton.LeftButton, pos=punto)
            QTest.keyClick(lienzo, tecla)
            self.assertIsNotNone(lienzo._editor)
            QTest.keyClick(lienzo._editor, Qt.Key.Key_Escape)
        punto = self.punto_campo(lienzo)
        evento = QContextMenuEvent(QContextMenuEvent.Reason.Mouse, punto, lienzo.mapToGlobal(punto))

        class MenuDePrueba(QMenu):
            def exec(self, _):
                return next(a for a in self.actions() if a.text() == "Editar…")

        with patch.object(bloques_area, "QMenu", MenuDePrueba):
            QApplication.sendEvent(lienzo, evento)
        self.assertIsNotNone(lienzo._editor)
        QTest.keyClicks(lienzo._editor, "7")
        QTest.keyClick(lienzo._editor, Qt.Key.Key_Return)
        self.assertEqual(self.valor(), "7")
        self.assertTrue(self.w.flot.hay_ventanas())
        QTest.keyClick(lienzo, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(self.valor(), "0")
        QTest.keyClick(lienzo, Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(self.valor(), "7")

    def test_supr_sobre_el_cero_en_propiedades_borra_la_accion_y_ctrl_z_la_recupera(self):
        lienzo = self.abrir_por_dibujo()
        QTest.mouseClick(lienzo, Qt.MouseButton.LeftButton, pos=self.punto_campo(lienzo))
        self.assertIsNone(lienzo._editor)
        anteriores = len(self.e.ed.undo_stack)
        QTest.keyClick(lienzo, Qt.Key.Key_Delete)
        self.assertFalse(self.e.existe_accion(self.aid))
        self.assertEqual(len(self.e.ed.undo_stack), anteriores + 1)
        hc._bombear()
        QTest.keyClick(self.vista, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(self.valor(), "0")

    def test_secuencia_repetida_con_cambios_de_accion_etapa_y_foco(self):
        otra = self.crear_accion(self.otra_etapa, "0 + 1")
        for _ in range(4):
            lienzo = self.abrir_por_dibujo()
            QTest.mouseDClick(lienzo, Qt.MouseButton.LeftButton, pos=self.punto_campo(lienzo))
            editor = lienzo._editor
            QTest.keyClicks(editor, "19")
            self.w.editar_accion(self.otra_etapa, otra)
            self.assertIsNone(lienzo._editor)
            self.assertEqual((self.valor(), self.valor(otra)), ("0", "0 + 1"))

            QTest.mouseDClick(lienzo, Qt.MouseButton.LeftButton, pos=self.punto_campo(lienzo, 1))
            QTest.keyClick(lienzo._editor, Qt.Key.Key_Delete)
            self.e.seleccionar([self.sid])
            self.assertIsNone(lienzo._editor)
            QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            self.assertFalse(isValid(editor))
            self.assertEqual(self.valor(otra), "0 + 1")

            self.w.flot.cerrar()
            lienzo = self.abrir_por_dibujo()
            QTest.mouseDClick(lienzo, Qt.MouseButton.LeftButton, pos=self.punto_campo(lienzo))
            QTest.keyClicks(lienzo._editor, "4")
            QTest.mouseClick(self.vista.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(3, 3))
            hc._bombear()
            self.assertFalse(self.w.flot.hay_ventanas())
            self.assertIsNone(lienzo._editor)
            self.assertEqual(self.valor(), "4")
            self.clic_dibujo()
            QTest.keyClick(self.vista, Qt.Key.Key_Delete)
            QTest.keyClick(self.vista, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
            self.assertEqual(self.valor(), "4")
            QTest.keyClick(self.vista, Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier)
            self.assertFalse(self.e.existe_accion(self.aid))
            QTest.keyClick(self.vista, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
            QTest.keyClick(self.vista, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
            self.assertEqual(self.valor(), "0")

    def test_supr_quita_un_operando_de_la_accion_por_evento(self):
        aid = self.crear_accion(self.otra_etapa, "1 + 1", tipo="evento", evento="↑marcha")
        self.w.editar_accion(self.otra_etapa, aid)
        hc._bombear()
        self.w.flot.elegir_parte("accion")
        hc._bombear()
        prog = self.w.props.accion.prog
        lienzo = prog.lienzo
        QTest.mouseClick(lienzo, Qt.MouseButton.LeftButton, pos=self.punto_campo(lienzo, 1))
        self.assertTrue(lienzo.hay_campo_elegido())
        self.assertTrue(lienzo.hay_seleccion())
        # La tecla también se respeta cuando el foco pasa a un control de la fórmula.
        prog.b_copiar.setFocus()
        QTest.keyClick(prog.b_copiar, Qt.Key.Key_Delete)
        self.assertEqual(self.valor(aid), "1")
        self.assertEqual(self.e.datos_accion(aid)["tipo"], "evento")
        self.assertTrue(self.w.flot.hay_ventanas())
        QTest.keyClick(lienzo, Qt.Key.Key_Delete)
        self.assertEqual(self.valor(aid), "1")
        QTest.keyClick(lienzo, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(self.valor(aid), "1 + 1")

    def test_el_limite_de_una_temporizada_tambien_pide_doble_clic(self):
        aid = self.crear_accion(self.sid, "", tipo="limitada", variable="aux", limite="2s")
        self.w.editar_accion(self.sid, aid)
        hc._bombear()
        campo = self.w.props.accion.limite
        self.assertTrue(campo.isVisible())
        QTest.mouseClick(campo, Qt.MouseButton.LeftButton)
        self.assertTrue(campo.isReadOnly())
        QTest.mouseDClick(campo, Qt.MouseButton.LeftButton)
        self.assertFalse(campo.isReadOnly())
        QTest.keyClicks(campo, "3s")
        QTest.keyClick(campo, Qt.Key.Key_Return)
        self.assertTrue(campo.isReadOnly())
        self.assertEqual(self.e.datos_accion(aid)["limite"], "3s")

    def test_el_campo_de_una_condicion_se_abre_con_doble_clic(self):
        aid = self.crear_accion(
            self.sid, "", tipo="condicionada", variable="aux", condicion="contador >= 0",
        )
        self.w.editar_accion(self.sid, aid)
        hc._bombear()
        lienzo = self.w.props.prog.lienzo
        punto = self.punto_campo(lienzo)
        QTest.mouseClick(lienzo, Qt.MouseButton.LeftButton, pos=punto)
        self.assertIsNone(lienzo._editor)
        QTest.mouseDClick(lienzo, Qt.MouseButton.LeftButton, pos=punto)
        QTest.keyClicks(lienzo._editor, "2")
        QTest.keyClick(lienzo._editor, Qt.Key.Key_Return)
        self.assertEqual(self.e.datos_accion(aid)["condicion"], "contador >= 2")

    def test_el_valor_de_evento_se_edita_sin_cambiar_su_evento(self):
        aid = self.crear_accion(self.otra_etapa, "0", tipo="evento", evento="↑marcha")
        self.w.editar_accion(self.otra_etapa, aid)
        hc._bombear()
        flot = self.w.flot
        flot.elegir_parte("accion")
        hc._bombear()
        lienzo = self.w.props.accion.prog.lienzo
        self.assertTrue(lienzo.isVisible())
        punto = self.punto_campo(lienzo)
        QTest.mouseClick(lienzo, Qt.MouseButton.LeftButton, pos=punto)
        self.assertIsNone(lienzo._editor)
        QTest.mouseDClick(lienzo, Qt.MouseButton.LeftButton, pos=punto)
        QTest.keyClicks(lienzo._editor, "3")
        flot.elegir_parte("formula")
        self.assertIsNone(lienzo._editor)
        datos = self.e.datos_accion(aid)
        self.assertEqual((datos["evento"], datos["valor"]), ("↑marcha", "3"))
