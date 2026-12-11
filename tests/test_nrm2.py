"""Pruebas de N-36 (NRM2): dos escrituras simultáneas del mismo valor (hoja 08 §2.1 A)."""
import unittest

from helpers import M, S, last_diag, records, session

from grafcet.profile import SEMANTIC_OPTIONS


class EscriturasSimultaneasNRM2(unittest.TestCase):
    def test_nrm2_opcion_por_defecto_es_A(self):
        self.assertEqual(SEMANTIC_OPTIONS["2.1"]["default"], "A")

    def test_nrm2_a_dos_incrementos_simultaneos_dejan_uno(self):
        m = M().var("p").var("C", "internal", "int").step("A", True).step("B").step("D")
        m.trans("t", ["A"], ["B", "D"], "p")
        m.stored("B", "C", "activation", "C + 1", aid="aB")
        m.stored("D", "C", "activation", "C + 1", aid="aD")
        s = session(m.compile(), batches=[(1 * S, 0, {"p": True})])
        s.run()
        self.assertEqual(s.status, "finalizada")
        self.assertEqual(s.diagnostics, [])
        self.assertEqual(s.z.values["C"], 1)

    def test_nrm2_b_dos_expresiones_con_mismo_valor_no_fallan(self):
        m = M().var("p").var("a", "input", "int").var("b", "input", "int").var("Y", "internal", "int")
        m.step("A", True).step("B").step("D").trans("t", ["A"], ["B", "D"], "p")
        m.stored("B", "Y", "activation", "a", aid="aB")
        m.stored("D", "Y", "activation", "b", aid="aD")
        s = session(m.compile(), batches=[(1 * S, 0, {"p": True, "a": 1, "b": 1})])
        s.run()
        self.assertEqual(s.status, "finalizada")
        self.assertEqual(s.diagnostics, [])
        self.assertEqual(s.z.values["Y"], 1)

    def test_nrm2_c_dos_expresiones_con_valor_distinto_dan_conflicto(self):
        m = M().var("p").var("a", "input", "int").var("b", "input", "int").var("Y", "internal", "int")
        m.step("A", True).step("B").step("D").trans("t", ["A"], ["B", "D"], "p")
        m.stored("B", "Y", "activation", "a", aid="aB")
        m.stored("D", "Y", "activation", "b", aid="aD")
        s = session(m.compile(), batches=[(1 * S, 0, {"p": True, "a": 1, "b": 2})])
        s.run()
        self.assertEqual(s.status, "error")
        self.assertEqual(last_diag(s).code, "D-ESCRITURA-CONFLICTO")
        self.assertEqual(s.z.values["Y"], 0)

    def test_nrm2_d_dos_constantes_distintas_siguen_rechazadas(self):
        m = M().var("p").var("Y", "internal", "int").step("A", True).step("B").step("D")
        m.trans("t", ["A"], ["B", "D"], "p")
        m.stored("B", "Y", "activation", "1", aid="aB")
        m.stored("D", "Y", "activation", "2", aid="aD")
        res = m.validate()
        diags = [d for d in res.diagnostics if d.code == "D-ESCRITURA-CONFLICTO"]
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].severity, "error")
        self.assertFalse(res.can_simulate)

    def test_nrm2_e_traza_nombra_ambas_acciones(self):
        m = M().var("p").var("C", "internal", "int").step("A", True).step("B").step("D")
        m.trans("t", ["A"], ["B", "D"], "p")
        m.stored("B", "C", "activation", "C + 1", aid="aB")
        m.stored("D", "C", "activation", "C + 1", aid="aD")
        s = session(m.compile(), batches=[(1 * S, 0, {"p": True})])
        s.run()
        ev = records(s, "evolucion")[0]
        self.assertEqual(ev["assignments"], [{"target": "C", "value": "1", "authors": ["aB", "aD"]}])


if __name__ == "__main__":
    unittest.main()
