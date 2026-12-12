"""NRM8 · Salida continua de etapa inestable (N-30, 8.2 B) e intercambio simultáneo (N-37, 2.2 A)."""
import unittest

from helpers import M, S, session
from grafcet.profile import SEMANTIC_OPTIONS


def run(m, batches, options=None):
    s = session(m.compile(options=options), batches=batches, options=options)
    s.run()
    return s


def modelo_82():
    """Hoja 08 §8.2: B tiene la salida continua y; t2: B → C se franquea con y."""
    m = M().var("p").var("q").var("y", "output").var("luz", "output")
    m.step("A", True).step("B").step("C")
    m.trans("t1", ["A"], ["B"], "p").cont("B", "y").trans("t2", ["B"], ["C"], "y").cont("C", "luz")
    return m


def modelo_22():
    """Hoja 08 §2.2: A pone x = 2 e y = 5; al activarse B se ejecutan x := y e y := x."""
    m = M().var("p").var("x", "internal", "int").var("y", "internal", "int")
    m.step("A", True).step("B")
    m.stored("A", "x", "activation", "2", aid="ax").stored("A", "y", "activation", "5", aid="ay")
    m.trans("t", ["A"], ["B"], "p")
    m.stored("B", "x", "activation", "y", aid="bx").stored("B", "y", "activation", "x", aid="by")
    return m


class SalidaContinuaDeEtapaInestable(unittest.TestCase):
    def test_SNRM801_valores_por_defecto(self):
        self.assertEqual(SEMANTIC_OPTIONS["8.2"]["default"], "B")
        self.assertEqual(SEMANTIC_OPTIONS["2.2"]["default"], "A")

    def test_SNRM802_con_B_la_rama_no_se_abre_en_el_mismo_instante(self):
        """REQ-ACT-01: B no dura tiempo, su y no tiene efecto; t2 ve y = 0 y se queda en B."""
        s = run(modelo_82(), [(S, 0, {"p": True})])
        self.assertEqual((s.z.situation, s.z.outputs["y"], s.z.outputs["luz"]), ({"B"}, True, False))

    def test_SNRM803_salida_de_etapa_estable_se_lee_despues(self):
        """REQ-ACT-01: y de B, ya estable, se lee en la evolución siguiente."""
        s = run(modelo_82(), [(S, 0, {"p": True}), (2 * S, 0, {"q": True})])
        self.assertEqual((s.z.situation, s.z.outputs["luz"]), ({"C"}, True))
        self.assertFalse(s.z.outputs["y"])

    def test_SNRM804_con_C_elegida_vuelve_lo_antiguo(self):
        s = run(modelo_82(), [(S, 0, {"p": True})], options={"8.2": "C"})
        self.assertEqual((s.z.situation, s.z.outputs["y"], s.z.outputs["luz"]), ({"C"}, False, True))


class IntercambioSimultaneo(unittest.TestCase):
    def test_SNRM805_intercambio(self):
        """REQ-ACT-03: x := y e y := x simultáneas leen el valor anterior."""
        s = run(modelo_22(), [(S, 0, {"p": True})])
        self.assertEqual((s.z.situation, s.z.values["x"], s.z.values["y"]), ({"B"}, 5, 2))

    def test_SNRM806_autoincremento_sigue_igual(self):
        m = M().var("p").var("x", "internal", "int")
        m.step("A", True).step("B")
        m.stored("A", "x", "activation", "2")
        m.trans("t", ["A"], ["B"], "p").stored("B", "x", "activation", "x + 1")
        s = run(m, [(S, 0, {"p": True})])
        self.assertEqual((s.z.situation, s.z.values["x"]), ({"B"}, 3))

    def test_SNRM807_con_B_elegida_vuelve_la_dependencia_cruzada(self):
        with self.assertRaises(Exception) as cm:
            run(modelo_22(), [(S, 0, {"p": True})], options={"2.2": "B"})
        self.assertIn("D-DEPENDENCIA-CRUZADA", str(cm.exception) + repr(cm.exception))


if __name__ == "__main__":
    unittest.main()
