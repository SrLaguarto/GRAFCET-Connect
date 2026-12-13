"""MOV1: al mover un elemento dentro de un parcial con marco, solo se mueve él en la escena."""
import copy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import QPointF
    from escritorio.diagrama import cajas_parciales, posiciones
    from escritorio.edicion import Edicion
    from escritorio.geometria.base import ajustar
    from grafcet.persistence import open_project


@unittest.skipUnless(QT, "PySide6 no está instalado")
class MoverSinDesplazarResto(BaseQt):
    def _escenario_con_vecino(self, *, recinto: bool = False):
        _, e = self.vacio()
        e.ed.add_variable("a", "input", {"kind": "bool"})
        e.ed.add_variable("b", "input", {"kind": "bool"})
        e.ed.add_variable("c", "input", {"kind": "bool"})
        if recinto:
            enc = e.ed.add_step("g", "E0", True, "enclosing", at=(20, 80))
            g1 = e.ed.new_enclosure(enc, "G1").partial
            gp = e.ed.new_enclosure(enc, "GP").partial
        else:
            g1 = e.ed.add_partial("G1")
            gp = e.ed.add_partial("GP")
        s0 = e.ed.add_step(g1, "0", True, at=(40, 80))
        t1, _ = e.ed.add_transition(g1, "a", [s0], at=(40, 160))
        s1 = e.ed.add_step(g1, "1", False, at=(40, 240))
        e.ed.connect(t1, s1)
        t_g1_ret, _ = e.ed.add_transition(g1, "b", [s1], [s0], at=(40, 320))

        s10 = e.ed.add_step(gp, "10", True, at=(300, 80))
        t10, _ = e.ed.add_transition(gp, "a", [s10], at=(300, 140))
        s11 = e.ed.add_step(gp, "11", False, at=(300, 200))
        e.ed.connect(t10, s11)
        t11, _ = e.ed.add_transition(gp, "b", [s11], at=(300, 260))
        s12 = e.ed.add_step(gp, "12", False, at=(300, 320))
        e.ed.connect(t11, s12)
        t13, _ = e.ed.add_transition(gp, "c", [s12], at=(160, 380), label="t13")
        s13 = e.ed.add_step(gp, "13", False, at=(300, 440))
        e.ed.connect(t13, s13)
        t_ret, _ = e.ed.add_transition(gp, "b", [s13], [s10], at=(300, 500))
        t14, _ = e.ed.add_transition(gp, "a", [s11], at=(420, 260))
        s14 = e.ed.add_step(gp, "14", False, at=(420, 320))
        e.ed.connect(t14, s14)
        e.cambia()
        fijos = (s0, t1, s1, t_g1_ret, s10, t10, s11, t11, s12, s13, t_ret, t14, s14)
        return e, g1, gp, t13, s12, fijos

    def test_SMOV101_arrastrar_transicion_en_parcial_con_vecino(self):
        """REQ-EDT-03, REQ-EDT-05: al arrastrar t13 a su columna, solo cambia t13 y se deshace/guarda bien."""
        for recinto in (False, True):
            with self.subTest(recinto=recinto):
                e, g1, gp, t13, s12, fijos = self._escenario_con_vecino(recinto=recinto)
                self.assertGreater(e._dx_parcial(gp), 0.0)
                antes = self.estado(e)
                n_deshacer = len(e.ed.undo_stack)
                pos_antes = posiciones(e.M)
                cajas_antes = cajas_parciales(e.M)

                p = QPointF(*pos_antes[t13])
                e.prensar(p)
                e.mover(p + QPointF(60, 0))
                pos_medio = posiciones(e.M)
                self.assertEqual(pos_medio[t13], (pos_antes[t13][0] + 60.0, pos_antes[t13][1]))
                for ident in fijos:
                    self.assertEqual(pos_medio[ident], pos_antes[ident])

                e.mover(p + QPointF(140, 0))
                e.soltar(p + QPointF(140, 0))

                pos_desp = posiciones(e.M)
                cajas_desp = cajas_parciales(e.M)
                self.assertEqual(len(e.ed.undo_stack), n_deshacer + 1)
                self.assertEqual(pos_desp[t13], (pos_antes[t13][0] + 140.0, pos_antes[t13][1]))
                self.assertEqual(pos_desp[t13][0], pos_desp[s12][0])
                for ident in fijos:
                    self.assertEqual(pos_desp[ident], pos_antes[ident])
                self.assertGreater(cajas_desp[gp]["x0"], cajas_antes[gp]["x0"])
                self.assertEqual(cajas_desp[gp]["x1"], cajas_antes[gp]["x1"])
                self.assertEqual(cajas_desp[g1], cajas_antes[g1])

                e.deshacer()
                self.assertEqual(self.estado(e), antes)
                self.assertEqual(posiciones(e.M), pos_antes)

                e.rehacer()
                self.assertEqual(posiciones(e.M), pos_desp)

                with TemporaryDirectory() as tmp:
                    ruta = Path(tmp) / "mov1.gcnet"
                    e.guardar(ruta)
                    proyecto = open_project(ruta)
                    pres = next(d for d in proyecto.documents.values() if "elementLayouts" in d)
                    reabierto = Edicion.desde(proyecto.models()[0], {}, "MOV1", presentacion=pres)
                    self.addCleanup(reabierto.deleteLater)
                    self.assertEqual(posiciones(reabierto.M), pos_desp)

    def test_SMOV102_teclado_mueve_transicion_sin_mover_el_resto(self):
        """REQ-EDT-03, REQ-EDT-05: mover con flechas desplaza solo la transición seleccionada."""
        e, _, gp, t13, s12, fijos = self._escenario_con_vecino()
        self.assertGreater(e._dx_parcial(gp), 0.0)
        antes = self.estado(e)
        pos_antes = posiciones(e.M)
        n_deshacer = len(e.ed.undo_stack)

        e.seleccionar([t13])
        for paso in range(1, 8):
            self.assertTrue(e.mover_teclado(20, 0))
            pos_actual = posiciones(e.M)
            self.assertEqual(pos_actual[t13], (pos_antes[t13][0] + 20.0 * paso, pos_antes[t13][1]))
            for ident in fijos:
                self.assertEqual(pos_actual[ident], pos_antes[ident])

        self.assertEqual(posiciones(e.M)[t13][0], posiciones(e.M)[s12][0])
        self.assertEqual(len(e.ed.undo_stack), n_deshacer + 7)
        for _ in range(7):
            e.deshacer()
        self.assertEqual(self.estado(e), antes)
        self.assertEqual(posiciones(e.M), pos_antes)

    def test_SMOV103_parcial_sin_vecino(self):
        """REQ-EDT-03: en un parcial sin vecino también se mueve solo la transición."""
        _, e = self.vacio()
        gp = e.ed.add_partial("GP")
        e.ed.add_variable("a", "input", {"kind": "bool"})
        e.ed.add_variable("c", "input", {"kind": "bool"})
        s10 = e.ed.add_step(gp, "10", True, at=(300, 80))
        t10, _ = e.ed.add_transition(gp, "a", [s10], at=(300, 140))
        s12 = e.ed.add_step(gp, "12", False, at=(300, 200))
        e.ed.connect(t10, s12)
        t13, _ = e.ed.add_transition(gp, "c", [s12], at=(160, 260), label="t13")
        s13 = e.ed.add_step(gp, "13", False, at=(300, 320))
        e.ed.connect(t13, s13)
        e.cambia()

        pos_antes = posiciones(e.M)
        cajas_antes = cajas_parciales(e.M)
        p = QPointF(*pos_antes[t13])
        e.prensar(p)
        e.mover(p + QPointF(140, 0))
        e.soltar(p + QPointF(140, 0))

        pos_desp = posiciones(e.M)
        self.assertEqual(pos_desp[t13], (pos_antes[t13][0] + 140.0, pos_antes[t13][1]))
        for ident in (s10, t10, s12, s13):
            self.assertEqual(pos_desp[ident], pos_antes[ident])
        self.assertGreater(cajas_parciales(e.M)[gp]["x0"], cajas_antes[gp]["x0"])

    def test_SMOV104_grupo_y_barra_en_parcial_desplazado(self):
        """REQ-EDT-03, REQ-EDT-05: mover una selección parcial o una barra no mueve el resto del parcial."""
        e, _, gp, t13, s12, fijos = self._escenario_con_vecino()
        bid = e.ed.add_bar("Y", (220, 560), width=120)
        e.ed.bar_link(bid, "arriba", t13)
        e.cambia()
        self.assertGreater(e._dx_parcial(gp), 0.0)

        antes = copy.deepcopy(self.estado(e))
        pos_antes = posiciones(e.M)
        bar_antes = next(b for b in e.M["bars"] if b["id"] == bid)["x"]
        n_deshacer = len(e.ed.undo_stack)

        e.seleccionar([t13, s12])
        p = QPointF(*pos_antes[t13])
        e.prensar(p)
        e.mover(p + QPointF(40, 0))
        e.soltar(p + QPointF(40, 0))

        pos_desp = posiciones(e.M)
        self.assertEqual(len(e.ed.undo_stack), n_deshacer + 1)
        self.assertEqual(pos_desp[t13][0], pos_antes[t13][0] + 40.0)
        self.assertEqual(pos_desp[s12][0], pos_antes[s12][0] + 40.0)
        for ident in fijos:
            if ident != s12:
                self.assertEqual(pos_desp[ident], pos_antes[ident])
        self.assertEqual(next(b for b in e.M["bars"] if b["id"] == bid)["x"], bar_antes)

        e.deshacer()
        self.assertEqual(self.estado(e), antes)

        # Mover la propia barra dentro del parcial desplazado
        e.seleccionar([])
        pb = QPointF(bar_antes + 160, 560)
        e.prensar(pb)
        e.mover(pb + QPointF(40, 0))
        e.soltar(pb + QPointF(40, 0))
        self.assertEqual(next(b for b in e.M["bars"] if b["id"] == bid)["x"], float(ajustar(bar_antes + 40.0)))
        for ident in (*fijos, t13):
            self.assertEqual(posiciones(e.M)[ident], pos_antes[ident])
        e.deshacer()
        self.assertEqual(self.estado(e), antes)

    def test_SMOV105_vecino_con_comentario_y_tramo_en_parcial_desplazado(self):
        """REQ-EDT-03, REQ-EDT-05: el desplazamiento de marco por comentario tampoco arrastra el resto al mover."""
        e, _, gp, t13, s12, fijos = self._escenario_con_vecino()
        s0 = fijos[0]
        e.ed.set_comment(s0, "Comentario largo de la etapa cero que aparta GP hacia la derecha")
        e.cambia()
        self.assertGreater(e._dx_parcial(gp), 0.0)
        antes = copy.deepcopy(self.estado(e))
        pos_antes = posiciones(e.M)
        p = QPointF(*pos_antes[t13])
        e.prensar(p)
        e.mover(p + QPointF(140, 0))
        e.soltar(p + QPointF(140, 0))
        pos_desp = posiciones(e.M)
        self.assertAlmostEqual(pos_desp[t13][0], pos_antes[t13][0] + 140.0, places=2)
        self.assertEqual(pos_desp[t13][1], pos_antes[t13][1])
        self.assertAlmostEqual(pos_desp[t13][0], pos_desp[s12][0], places=2)
        for ident in fijos:
            self.assertAlmostEqual(pos_desp[ident][0], pos_antes[ident][0], places=2)
            self.assertEqual(pos_desp[ident][1], pos_antes[ident][1])
        e.deshacer()
        self.assertEqual(self.estado(e), antes)
