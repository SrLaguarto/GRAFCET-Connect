"""ENL1: arrastrar el carril contiguo a una transición horizontal."""
import unittest
from copy import deepcopy

from grafcet.routing import TALLO_T
from grafcet.view import layout_from_presentation
from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import QPointF
    from escritorio.diagrama import enlaces, posiciones


@unittest.skipUnless(QT, "PySide6 no está instalado")
class ArrastreTransicion(BaseQt):
    def retorno(self):
        _, e = self.vacio()
        ed = e.ed
        e10, e11, e12, e13 = [ed.add_step("g", str(n), n == 10, at=(100, y))
                              for n, y in zip(range(10, 14), (120, 240, 360, 480))]
        for nombre in ("Pulsador marcha", "Seta emergencia", "Pulsador rearme"):
            ed.add_variable(nombre, "input", {"kind": "bool"})
        luz_marcha, luz_rearme, baliza = (ed.add_variable(nombre, "output", {"kind": "bool"})
                                        for nombre in ("Luz marcha", "Luz rearme", "Baliza giratoria"))
        secuencia = ((e10, e11, "`Pulsador marcha`"), (e11, e12, "NOT `Seta emergencia`"),
                     (e12, e13, "`Seta emergencia`"))
        for i, (pre, post, condicion) in enumerate(secuencia):
            _, aviso = ed.add_transition("g", condicion, pre=[pre], post=[post], at=(100, 180 + 120 * i))
            self.assertIsNone(aviso)
        t8, aviso = ed.add_transition("g", "`Pulsador rearme`", pre=[e13], post=[e10], at=(500, 600), label="t8")
        self.assertIsNone(aviso)
        ed.set_transition_orientation(t8, "derecha")
        ed.add_continuous_action(e11, luz_marcha)
        ed.add_continuous_action(e12, luz_rearme)
        ed.add_continuous_action(e12, baliza)
        ed.add_continuous_action(e13, baliza)
        gp = ed.add_partial("GP")
        pasos = [ed.add_step(gp, str(n), n == 0, at=(850, 120 + 120 * n)) for n in range(4)]
        for n in range(4):
            ed.add_transition(gp, "false", pre=[pasos[n]], post=[pasos[(n + 1) % 4]], at=(850, 180 + 120 * n))
        ed.add_force(e10, gp, "initial")
        ed.add_force(e12, gp, "empty")
        ident = f"{t8}|{e10}|post"
        ed.set_link_style(ident, {"route": {"tramos": {"n": "5", "1": "76"}}})
        e.cambia()
        return e, t8, ident, f"{t8}|{e13}|pre"

    def ruta(self, e, ident):
        return next(r for r in enlaces(e.M) if r["id"] == ident)

    def agarrar(self, e, ident, seleccionado=True):
        e.seleccionar([ident] if seleccionado else [])
        origen = QPointF(*next(h["pos"] for h in self.ruta(e, ident)["handles"] if h["axis"] == "x"))
        e.prensar(origen)
        self.assertEqual(e.arrastre["tipo"], "tramo")
        return origen

    def comprobar_retorno(self, e, t8, ident, entrada, carril):
        x, y = posiciones(e.M)[t8]
        salida = self.ruta(e, ident)["pts"]
        llegada = self.ruta(e, entrada)["pts"]
        self.assertEqual(llegada[-1], (x, y))
        self.assertLess(llegada[-2][0], x)
        self.assertEqual(salida[0], (x, y))
        self.assertEqual(salida[1], (carril, y))
        self.assertEqual(salida[2][0], carril)
        self.assertGreaterEqual(carril - x, TALLO_T)

    def test_el_carril_arrastra_t8_y_deshace_los_dos_cambios(self):
        e, t8, ident, entrada = self.retorno()
        antes = deepcopy(e.ed.presentation)
        modelo = deepcopy(e.ed.model)
        historial = len(e.ed.undo_stack)
        previo = self.ruta(e, ident)["pts"]
        x, y = posiciones(e.M)[t8]
        origen = self.agarrar(e, ident)
        destino = QPointF(x - 40, origen.y())
        e.mover(destino)
        self.comprobar_retorno(e, t8, ident, entrada, destino.x())
        self.assertEqual(e.ed.presentation, antes)
        e.soltar(destino)
        self.comprobar_retorno(e, t8, ident, entrada, destino.x())
        self.assertEqual(layout_from_presentation(e.ed.presentation)[t8][1], y)
        self.assertEqual(e.ed.model, modelo)
        self.assertEqual(len(e.ed.undo_stack), historial + 1)
        despues = deepcopy(e.ed.presentation)
        e.deshacer()
        self.assertEqual(e.ed.presentation, antes)
        self.assertEqual(self.ruta(e, ident)["pts"], previo)
        e.rehacer()
        self.assertEqual(e.ed.presentation, despues)
        self.comprobar_retorno(e, t8, ident, entrada, destino.x())

    def test_arrastre_corto_conserva_t8(self):
        e, t8, ident, _ = self.retorno()
        antes = posiciones(e.M)[t8]
        origen = self.agarrar(e, ident)
        destino = QPointF(antes[0] + 20, origen.y())
        self.assertGreater(origen.x(), destino.x())
        e.mover(destino)
        self.assertEqual(posiciones(e.M)[t8], antes)
        e.soltar(destino)
        self.assertEqual(posiciones(e.M)[t8], antes)
        self.assertEqual(self.ruta(e, ident)["pts"][1][0], destino.x())

    def test_t8_recupera_su_posicion_si_el_carril_retrocede_antes_de_soltar(self):
        e, t8, ident, entrada = self.retorno()
        x, y = posiciones(e.M)[t8]
        origen = self.agarrar(e, ident, seleccionado=False)
        lejos = QPointF(x - 60, origen.y())
        cerca = QPointF(x + 40, origen.y())
        e.mover(lejos)
        self.comprobar_retorno(e, t8, ident, entrada, lejos.x())
        e.mover(cerca)
        e.soltar(cerca)
        self.assertEqual(posiciones(e.M)[t8], (x, y))
        self.comprobar_retorno(e, t8, ident, entrada, cerca.x())

    def test_la_transicion_de_destino_se_mueve_con_el_codo_de_entrada(self):
        _, e = self.vacio()
        ed = e.ed
        a = ed.add_step("g", "1", True, at=(500, 500))
        b = ed.add_step("g", "2", at=(650, 330))
        t, _ = ed.add_transition("g", "false", pre=[a], post=[b], at=(300, 200))
        ed.set_transition_orientation(t, "derecha")
        e.cambia()
        ident = f"{t}|{a}|pre"
        origen = self.agarrar(e, ident)
        x0, y0 = posiciones(e.M)[t]
        destino = QPointF(x0 + 40, origen.y())
        e.mover(destino)
        e.soltar(destino)
        x, y = posiciones(e.M)[t]
        self.assertEqual(y, y0)
        self.assertGreaterEqual(x - destino.x(), TALLO_T)
        penultimo, codo, final = self.ruta(e, ident)["pts"][-3:]
        self.assertEqual(penultimo[0], destino.x())
        self.assertEqual(codo, (destino.x(), y))
        self.assertEqual(final, (x, y))
