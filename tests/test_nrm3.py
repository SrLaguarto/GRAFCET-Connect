"""N-73 y N-88: arranque vacío y transiciones fuente."""
import unittest

from helpers import M, S, records, session


class TestNRM3(unittest.TestCase):
    def test_SNRM301_arranque_vacio_con_advertencia(self):
        """REQ-SEM-01: se permite arrancar sin etapas iniciales con un aviso."""
        m = M().step("A").step("B").var("p").trans("t", ["A"], ["B"], "p")
        validation = m.validate()
        self.assertTrue(validation.can_simulate)
        self.assertEqual(len(validation.diagnostics), 1)
        warning = validation.diagnostics[0]
        self.assertEqual(warning.severity, "advertencia")
        self.assertFalse(warning.blocks_start)
        self.assertIn("Marca con doble cuadro", warning.message)

        s = session(m.compile(), batches=[(S, 0, {"p": True})])
        self.assertEqual(s.z.situation, set())
        s.run()
        self.assertEqual(s.z.situation, set())
        self.assertEqual(records(s, "evolucion"), [])

    def test_SNRM302_una_fuente_puede_activar_una_etapa_despues_del_arranque_vacio(self):
        """REQ-SEM-01, REQ-MOD-04: una fuente puede activar una etapa tras un arranque vacío."""
        m = M().step("A").var("p").trans("fuente", [], ["A"], "rise(p)")
        s = session(m.compile(), batches=[(S, 0, {"p": True})])
        self.assertEqual(s.z.situation, set())
        s.run()
        self.assertEqual(s.z.situation, {"A"})
        self.assertEqual(s.z.since["A"], S)

    def test_SNRM303_fuente_de_nivel_compila_y_activa_en_el_arranque(self):
        """REQ-MOD-04: la fuente de nivel franquea al arrancar."""
        m = M().step("I", True).step("A").var("p").trans("fuente", [], ["A"], "p")
        validation = m.validate()
        self.assertTrue(validation.can_simulate)
        self.assertEqual(validation.diagnostics, [])
        self.assertIn("transiciones.fuente-nivel", validation.capabilities)
        s = session(m.compile(), init={"p": True})
        self.assertEqual(s.z.situation, {"I", "A"})
        self.assertEqual(s.z.since["A"], 0)

    def test_SNRM304_fuente_mantenida_conserva_actividad_acciones_y_reloj(self):
        """REQ-SEM-05, REQ-ACT-02, REQ-TMP-02: la permanencia conserva acciones y reloj."""
        m = M().var("p").var("q").var("r").var("luz", "output")
        m.var("n", "internal", "int").var("bajas", "internal", "int")
        m.step("I", True).step("A").step("B")
        m.trans("fuente", [], ["A"], "p").trans("salida", ["A"], ["B"], "rise(q)")
        m.stored("A", "n", "activation", "n + 1").stored("A", "bajas", "deactivation", "bajas + 1")
        m.cont("A", "luz", limit_us=2 * S)
        s = session(m.compile(), batches=[(S, 0, {"p": True}), (2 * S, 0, {"q": True}), (3 * S, 0, {"r": True})])
        for instant in (S, 2 * S, 3 * S):
            with self.subTest(instant=instant):
                s.advance_to(instant)
                self.assertIn("A", s.z.situation)
                self.assertEqual((s.z.values["n"], s.z.values["bajas"], s.z.since["A"]), (1, 0, S))
                self.assertEqual(s.z.outputs["luz"], instant < 3 * S)
        self.assertEqual(s.z.situation, {"I", "A", "B"})
        evolutions = records(s, "evolucion")
        self.assertEqual([e["timeUs"] for e in evolutions if "A" in e["activated"]], [str(S)])
        self.assertFalse(any("A" in e["deactivated"] or "A" in e.get("durationRestarted", []) for e in evolutions))

    def test_SNRM305_fuente_y_salida_por_nivel_se_estabilizan(self):
        """REQ-SEM-05, REQ-SEM-07: una orden de salida no rompe la permanencia."""
        for following in ([], ["B"]):
            with self.subTest(following=following):
                m = M().var("p").var("q").step("I", True).step("A").step("B")
                m.trans("fuente", [], ["A"], "p").trans("salida", ["A"], following, "q")
                s = session(m.compile(), batches=[(S, 0, {"p": True, "q": True})], budget=8)
                s.advance_to(S)
                self.assertEqual(s.z.situation, {"I", "A", *following})
                self.assertFalse(s.diagnostics)
                evolutions = records(s, "evolucion")
                self.assertTrue(any("salida" in e["cleared"] and "A" in e["permanent"] for e in evolutions))

    def test_SNRM306_fuente_vuelve_a_activar_despues_de_una_salida_real(self):
        """REQ-MOD-04: si la etapa salió, la fuente la activa de nuevo."""
        m = M().var("p").var("q").var("n", "internal", "int").step("I", True).step("A")
        m.trans("fuente", [], ["A"], "p").trans("sale", ["A"], [], "rise(q)")
        m.stored("A", "n", "activation", "n + 1")
        s = session(m.compile(), batches=[
            (S, 0, {"p": True}), (2 * S, 0, {"p": False}), (3 * S, 0, {"q": True}), (4 * S, 0, {"p": True}),
        ])
        for moment, expected, count in [(S, {"I", "A"}, 1), (2 * S, {"I", "A"}, 1), (3 * S, {"I"}, 1),
                                        (4 * S, {"I", "A"}, 2)]:
            s.advance_to(moment)
            self.assertEqual((s.z.situation, s.z.values["n"]), (expected, count))
        self.assertEqual(s.z.since["A"], 4 * S)

    def test_SNRM307_fuente_por_flanco_solo_franquea_una_vez_por_subida(self):
        """REQ-MOD-04, REQ-EVT-03: una fuente por flanco franquea una vez."""
        m = M().step("I", True).step("A").var("p").var("n", "internal", "int")
        m.trans("fuente", [], ["A"], "rise(p)").trans("sumidero", ["A"], [], "true")
        m.stored("A", "n", "activation", "n + 1")
        s = session(m.compile(), batches=[(S, 0, {"p": True}), (3 * S, 0, {"p": False}), (4 * S, 0, {"p": True})])
        s.advance_to(2 * S)
        self.assertEqual((s.z.situation, s.z.values["n"]), ({"I"}, 1))
        s.advance_to(4 * S)
        self.assertEqual((s.z.situation, s.z.values["n"]), ({"I"}, 2))
        self.assertEqual([e["timeUs"] for e in records(s, "evolucion") if "fuente" in e["cleared"]],
                         [str(S), str(4 * S)])
