"""Comprobaciones del formulario de transición con poco espacio."""
import unittest

from test_editor_cadenas import QT

if QT:
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    from escritorio.bloques import Programador
    from tools import hoja_contactos as hc


@unittest.skipUnless(QT, "PySide6 no está instalado")
class FormuladorE13(unittest.TestCase):
    def test_el_aviso_de_formula_no_mueve_propiedades(self):
        for ancho, alto in ((1706, 1022), (640, 500)):
            with self.subTest(tamano=(ancho, alto)):
                c = hc.Contexto(ancho, alto)
                try:
                    hc._flotante("transicion")(c)
                    v, p = c.w.flot.principal, c.w.props
                    tid = p.ident
                    scroll = v.accion.scroll

                    def geometria():
                        return (v.geometry(), scroll.viewport().geometry(), p.prog.lienzo.geometry(),
                                p.t_comentario.mapTo(v, QPoint()), v.b_aceptar.mapTo(v, QPoint()))

                    c.e.poner_condicion(tid, "", crear=False)
                    hc._bombear()
                    self.assertTrue(p.t_estado.isVisible())
                    self.assertIn("no compila", p.t_estado.text())
                    inicial = geometria()
                    c.e.poner_condicion(tid, "marcha", crear=False)
                    hc._bombear()
                    self.assertTrue(p.caja_formula.isHidden())
                    self.assertEqual(geometria(), inicial)

                    c.e.poner_condicion(tid, "entrada_pendiente", crear=False)
                    hc._bombear()
                    self.assertTrue(p.t_crear.isVisible())
                    self.assertIn("entrada_pendiente", p.t_estado.text())
                    self.assertEqual(geometria(), inicial)
                    p.t_crear.click()
                    hc._bombear()
                    self.assertTrue(p.caja_formula.isHidden())
                    self.assertEqual(geometria(), inicial)
                finally:
                    c.cerrar()

    def test_banda_compacta_y_vuelta_a_los_rotulos_completos(self):
        hc.aplicacion()
        prog = Programador(lambda: ({}, []))
        self.addCleanup(prog.close)
        prog.resize(960, 400)
        prog.show()
        hc._bombear()
        banda = prog.banda
        self.assertEqual(banda.botones["tiempo"][0].text(), "Temporizador")
        banda.setFixedWidth(240)
        hc._bombear()
        botones = banda._caja_ins.visibles()
        self.assertEqual([b.text() for b in botones], ["(…)", "", "≥", "0", "1"])
        self.assertEqual(len({b.mapTo(banda, QPoint()).y() for b in botones}), 1)
        self.assertTrue(banda._caja_herr.boton_mas.isVisible())
        self.assertTrue(all(b.accessibleName() and b.toolTip() for b in botones))
        botones[1].click()
        self.assertEqual(prog.lienzo.arbol["k"], "temp")
        self.assertEqual(prog.faltan_huecos(), 3)
        menu = banda._caja_herr.menu_mas
        menu.aboutToShow.emit()
        limpiar = next(a for a in menu.actions() if a.text() == "Limpiar")
        self.assertTrue(limpiar.isEnabled())
        limpiar.trigger()
        self.assertEqual(prog.texto(), "")
        banda.setFixedWidth(800)
        hc._bombear()
        self.assertTrue(banda.l_prefijo.isVisible())
        self.assertEqual(prog.b_copiar.text(), "Copiar")

    def test_comentario_al_final_del_desplazamiento_guarda_y_cancela(self):
        c = hc.Contexto(640, 500)
        self.addCleanup(c.cerrar)
        hc._flotante("transicion")(c)
        v, p = c.w.flot.principal, c.w.props
        transicion = p.ident
        campo = p.t_comentario
        scroll = v.accion.scroll
        self.assertTrue(scroll.isAncestorOf(campo))
        self.assertEqual(v.accion.lay_cuerpo.itemAt(v.accion.lay_cuerpo.count() - 1).widget(), v.pie)
        barra = scroll.verticalScrollBar()
        self.assertGreater(barra.maximum(), 0)
        barra.setValue(0)
        self.assertGreater(campo.mapTo(v, QPoint()).y(), scroll.viewport().mapTo(v, QPoint()).y())
        barra.setValue(barra.maximum())
        self.assertTrue(scroll.viewport().rect().contains(campo.mapTo(scroll.viewport(), campo.rect().center())))
        campo.setFocus()
        QTest.keyClicks(campo, "comentario nuevo")
        v.b_aceptar.click()
        self.assertEqual(c.e.comentario(transicion), "comentario nuevo")
        c.w._abrir_opciones()
        hc._bombear()
        campo.setFocus()
        QTest.keyClick(campo, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
        QTest.keyClicks(campo, "otro")
        QTest.keyClick(campo, Qt.Key.Key_Escape)
        self.assertEqual(c.e.comentario(transicion), "comentario nuevo")
