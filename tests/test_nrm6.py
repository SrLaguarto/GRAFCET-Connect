"""NRM6 · Duración implícita de etapa T* (N-41)."""
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from grafcet.notation import a_nucleo, a_usuario, etapas_ambiguas
from grafcet.view import Vista, norm
from helpers import M, S, records, session

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtCore import QRectF
    from PySide6.QtWidgets import QApplication, QMenu
except ImportError:
    QApplication = None


class DuracionEtapa(unittest.TestCase):
    def test_SNRM601_franquea_en_el_umbral_sin_lote(self):
        """REQ-TMP-02: T1 alcanza 3 s exactamente en el vencimiento."""
        m = M().step("E1", True).step("Fin")
        m.trans("vence", ["E1"], ["Fin"], a_nucleo("T1 >= 3s", ["E1"]))
        s = session(m.compile())
        s.advance_to(3 * S - 1)
        self.assertEqual(s.z.situation, {"E1"})
        s.advance_to(3 * S)
        self.assertEqual(s.z.situation, {"Fin"})
        self.assertEqual(records(s, "evolucion")[0]["timeUs"], str(3 * S))

    def test_SNRM602_inactiva_vale_cero(self):
        """REQ-TMP-02: una etapa que acaba de salir aporta duración cero."""
        m = M().step("E1", True).step("E2").step("Fin")
        m.trans("sale", ["E1"], ["E2"], "elapsed(E1) >= 1 s")
        m.trans("cero", ["E2"], ["Fin"], "elapsed(E1) = 0 s")
        s = session(m.compile())
        s.advance_to(S)
        self.assertEqual(s.z.situation, {"Fin"})
        self.assertEqual([e["cleared"] for e in records(s, "evolucion")], [["sale"], ["cero"]])

    def test_SNRM603_reentrada_en_el_mismo_instante(self):
        """REQ-TMP-02: N-95 reinicia el valor y rearma el vencimiento."""
        m = M().var("p").step("E1", True).step("E2").step("Fin")
        m.trans("sale", ["E1"], ["E2"], "rise(p)").trans("vuelve", ["E2"], ["E1"], "true")
        m.trans("vence", ["E1"], ["Fin"], a_nucleo("T1 >= 3s", ["E1"]))
        s = session(m.compile(), batches=[(2 * S, 0, {"p": True})])
        s.advance_to(5 * S - 1)
        self.assertEqual((s.z.situation, s.z.since["E1"]), ({"E1"}, 2 * S))
        s.advance_to(5 * S)
        self.assertEqual(s.z.situation, {"Fin"})
        self.assertEqual(records(s, "evolucion")[-1]["timeUs"], str(5 * S))

    def test_SNRM604_la_variable_declarada_tiene_prioridad(self):
        """REQ-EXP-01: se respeta la declaración T1 y la ambigüedad E1/1."""
        m = M().var("T1").step("1", True).step("Fin")
        m.trans("pulso", ["1"], ["Fin"], a_nucleo("T1", ["1"], ["T1"]))
        s = session(m.compile(), batches=[(S, 0, {"T1": True})])
        s.advance_to(S)
        self.assertEqual(s.z.situation, {"Fin"})
        self.assertEqual(a_nucleo("T1 >= 3s", ["E1", "1"]), "elapsed(E1) >= 3s")
        self.assertEqual(etapas_ambiguas("T1", ["1", "E1"]), ["T1"])
        self.assertEqual(etapas_ambiguas("T1", ["1", "E1"], ["T1"]), [])
        self.assertEqual(a_usuario("elapsed(`1`)", lambda t: a_nucleo(t, ["1", "E1"])), "elapsed(`1`)")
        self.assertEqual(a_usuario("elapsed(`1`)", lambda t: a_nucleo(t, ["1"], ["T1"])), "elapsed(`1`)")

    def test_SNRM605_etiqueta_con_nombre(self):
        """REQ-EXP-01: TLlena resuelve y se ejecuta con la etapa Llena."""
        m = M().step("Llena", True).step("Fin")
        m.trans("vacia", ["Llena"], ["Fin"], a_nucleo("TLlena >= 5s", ["Llena"]))
        s = session(m.compile())
        s.advance_to(5 * S)
        self.assertEqual(s.z.situation, {"Fin"})

    def test_SNRM606_ida_y_vuelta_y_dibujo(self):
        """REQ-EXP-01: la duración se conserva al editar, guardar y mostrar."""
        leer = lambda t: a_nucleo(t, ["5"])
        nucleo = leer("T5 >= 2s")
        self.assertEqual(nucleo, "elapsed(`5`) >= 2s")
        self.assertEqual(a_usuario(nucleo, leer), "T5 >= 2s")
        self.assertEqual(norm({"operator": "elapsed", "reference": "id"}, names={"id": "5"}), [{"t": "T5"}])
        self.assertEqual(a_nucleo("elapsed(TLlena)", ["TLlena", "Llena"]), "elapsed(TLlena)")

    def test_SNRM607_accion_continua_condicional(self):
        """REQ-ACT-01, REQ-TMP-02: la acción deja de contribuir al llegar a 5 s."""
        m = M().var("y", "output").step("E2", True)
        m.cont("E2", "y", a_nucleo("T2 < 5s", ["E2"]))
        s = session(m.compile())
        s.advance_to(5 * S - 1)
        self.assertTrue(s.z.outputs["y"])
        s.advance_to(5 * S)
        self.assertFalse(s.z.outputs["y"])

    def test_SNRM608_comparacion_estricta_e_igualdad(self):
        """REQ-EXP-02, REQ-TMP-02: la frontera estricta queda a un microsegundo de la igualdad."""
        m = M().var("igual", "output").var("mayor", "output").step("E1", True)
        m.cont("E1", "igual", "elapsed(E1) = 3 s").cont("E1", "mayor", "3 s < elapsed(E1)")
        s = session(m.compile())
        for tiempo, igual, mayor in [(3 * S - 1, False, False), (3 * S, True, False), (3 * S + 1, False, True)]:
            s.advance_to(tiempo)
            self.assertEqual(s.z.outputs, {"igual": igual, "mayor": mayor})

    def test_SNRM609_valor_tipado_y_umbral_variable(self):
        """REQ-EXP-02: una duración se asigna a una duración y un umbral variable se lee en cada estímulo."""
        m = M().var("umbral", kind="duration", init="3000000").var("D", "internal", "duration")
        m.step("E1", True).step("Fin").trans("vence", ["E1"], ["Fin"], "elapsed(E1) >= umbral")
        m.stored("Fin", "D", "activation", "elapsed(E1)")
        s = session(m.compile(), init={"umbral": 3 * S}, batches=[(4 * S, 0, {"umbral": S})])
        s.advance_to(3 * S)
        self.assertEqual(s.z.situation, {"E1"})
        s.advance_to(4 * S)
        self.assertEqual(s.z.values["D"], 4 * S)
        m.doc["variables"][1]["type"]["kind"] = "int"
        self.assertTrue(any(d.code == "D-TIPO" for d in m.validate().diagnostics))

    def test_SNRM612_los_umbrales_son_internos_y_coinciden_con_un_lote(self):
        """REQ-SIM-03, REQ-TMP-03: ambos cruces vencen junto al lote sin figurar como retardos dibujados."""
        m = M().var("p").step("E.A", True).step("E2", True).step("A").step("B")
        m.trans("a", ["E.A"], ["A"], "p AND elapsed(E.A) >= 3s")
        m.trans("b", ["E2"], ["B"], "elapsed(E2) >= 3s")
        vista = Vista("nrm6", "NRM6", "", lambda: (m, None), {}, batches=[(3 * S, 0, {"p": True})])
        self.assertEqual(vista.state()["temporal"], {})
        vista.s.advance_to(3 * S)
        self.assertEqual(vista.state()["situation"], ["A", "B"])
        self.assertEqual(records(vista.s, "evolucion")[-1]["cleared"], ["a", "b"])


@unittest.skipIf(QApplication is None, "requiere PySide6")
class TiemposDeEtapaEnElEscritorio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_SNRM610_solo_en_el_desplegable_de_comparacion(self):
        """REQ-EDT-08: el grupo llega al final de las opciones donde cabe una duración."""
        from escritorio.bloques import Programador, nuevo, var
        from escritorio.edicion.variables import _Variables

        m = M().var("pulso").var("n", kind="int").step("E1", True).step("Llena")
        origen = SimpleNamespace(ed=SimpleNamespace(model=m.doc))
        p = Programador(lambda: _Variables.fuente_bloques(origen, tiempos=True), historial=False)
        self.addCleanup(p.close)
        self.assertEqual([n["n"] for n in p.paleta.bloques()], ["pulso", "X1", "active(Llena)"])
        self.assertEqual(p.lienzo.opciones_desplegable(var("pulso"), "n"), [("pulso", "pulso")])
        p.lienzo.poner_arbol(nuevo("cmp"))
        opciones = []

        class Menu(QMenu):
            def exec(self, *args):
                opciones.extend(a.text() for a in self.actions())

        with patch("escritorio.bloques.superficie.QMenu", Menu):
            p.lienzo._menu((0,), "n", QRectF())
        self.assertEqual(opciones, ["n", "Tiempos de etapa", "T1", "TLlena"])
        p.lienzo.elegir((0,), "n", "T1")
        self.assertFalse(p.lienzo.editar_campo((0,), "v", "3"))
        self.assertTrue(p.lienzo.editar_campo((0,), "v", "3s"))
        self.assertEqual(p.texto(), "T1 = 3s")

        m.var("T1", kind="int")
        p.refrescar()
        p.poner("elapsed(E1) = 3s")
        self.assertEqual(p.lienzo.arbol["n"], "elapsed(E1)")
        self.assertEqual(p.texto(), "elapsed(E1) = 3s")
        self.assertEqual(p.lienzo.opciones_desplegable(nuevo("cmp"), "n"),
                         [("n", "n"), ("T1", "T1"), ("elapsed(E1)", "elapsed(E1)"), ("TLlena", "TLlena")])

    def test_SNRM611_programador_de_valores_segun_el_tipo_de_destino(self):
        """REQ-EDT-08: un destino duración ofrece T* al final y uno entero lo oculta."""
        from escritorio.acciones import PanelAccion
        from escritorio.edicion.variables import _Variables

        m = M().var("Cuenta", "internal", "int").var("Dur", "internal", "duration").step("E1", True)
        origen = SimpleNamespace(ed=SimpleNamespace(model=m.doc))
        origen.fuente_bloques = lambda tiempos=False: _Variables.fuente_bloques(origen, tiempos)
        panel = PanelAccion()
        self.addCleanup(panel.close)
        panel.e = origen
        panel._elegida = "Dur"
        panel.prog.refrescar()
        paleta = panel.prog.paleta
        self.assertEqual([n["n"] for n in paleta.bloques()], ["Cuenta", "Dur", "T1"])
        self.assertEqual(paleta.titulo_tiempos.text(), "Tiempos de etapa")
        self.assertFalse(paleta.titulo_tiempos.isHidden())
        panel.prog.poner("T1")
        self.assertEqual(panel.prog.lienzo.arbol["k"], "vnum")
        self.assertEqual(panel.prog.texto(), "T1")
        panel._elegida = "Cuenta"
        panel.prog.refrescar()
        self.assertTrue(paleta.titulo_tiempos.isHidden())
        self.assertEqual([n["n"] for n in paleta.bloques()], ["Cuenta", "Dur"])
