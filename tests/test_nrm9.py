"""N-108: alcance del forzado sobre macroetapas y situación impuesta al arrancar."""
import unittest

from helpers import M, S, records, session


def modelo_macro(kind: str, steps: list[str] | None = None, avance: str = "q") -> M:
    m = M().partial("G10").partial("X").var("p").var("f").var("q").var("r")
    m.step("H0", True).step("H").step("Fin")
    m.step("A", True, partial="G10").step("B", partial="G10")
    m.step("E", kind="entry", partial="X").step("K", partial="X").step("Salida", kind="exit", partial="X")
    m.macro("M20", "X", "E", "Salida", partial="G10")
    m.trans("entra_macro", ["A"], ["M20"], "p", partial="G10")
    m.trans("avanza", ["E"], ["K"], avance, partial="X")
    m.trans("fuerza", ["H0"], ["H"], "f").trans("libera", ["H"], ["Fin"], "r")
    return m.force("F", "H", "G10", kind, steps)


class ForzadoMacro(unittest.TestCase):
    def comprobar_situacion(self, kind, steps, esperada):
        m = modelo_macro(kind, steps)
        s = session(m.compile(), batches=[(S, 0, {"p": True}), (2 * S, 0, {"f": True}),
                                          (3 * S, 0, {"q": True}), (4 * S, 0, {"r": True})])
        s.advance_to(S)
        self.assertEqual(s.z.situation, {"H0", "E"})
        self.assertTrue(s.observe()["macros"]["M20"])
        s.advance_to(2 * S)
        self.assertEqual(s.z.situation, {"H"} | esperada)
        self.assertFalse(s.observe()["macros"]["M20"])
        s.advance_to(3 * S)
        self.assertEqual(s.z.situation, {"H"} | esperada)
        s.advance_to(4 * S)
        self.assertEqual(s.z.situation, {"Fin"} | esperada)

    def test_vacio_desactiva_la_expansion(self):
        self.comprobar_situacion("empty", None, set())

    def test_explicito_sin_macro_desactiva_la_expansion(self):
        self.comprobar_situacion("explicit", ["B"], {"B"})

    def test_explicito_con_macro_impone_la_entrada_y_la_paraliza_hasta_liberar(self):
        m = modelo_macro("explicit", ["M20"])
        s = session(m.compile(), batches=[(S, 0, {"p": True, "q": True}), (2 * S, 0, {"f": True}),
                                          (3 * S, 0, {"r": True})])
        s.advance_to(S)
        self.assertEqual(s.z.situation, {"H0", "K"})
        s.advance_to(2 * S)
        self.assertEqual(s.z.situation, {"H", "E"})
        s.advance_to(3 * S)
        self.assertEqual(s.z.situation, {"Fin", "K"})

    def test_actual_captura_la_expansion_y_la_paraliza_hasta_liberar(self):
        m = modelo_macro("current")
        s = session(m.compile(), batches=[(S, 0, {"p": True}), (2 * S, 0, {"f": True, "q": True}),
                                          (3 * S, 0, {"r": True})])
        s.advance_to(2 * S)
        self.assertEqual(s.z.situation, {"H", "E"})
        s.advance_to(3 * S)
        self.assertEqual(s.z.situation, {"Fin", "K"})

    def test_actual_conserva_una_expansion_anidada_mientras_esta_forzada(self):
        m = modelo_macro("current").partial("Y").var("p30").var("q30")
        m.step("E30", kind="entry", partial="Y").step("S30", kind="exit", partial="Y")
        m.macro("M30", "Y", "E30", "S30", partial="X")
        m.trans("entra_anidada", ["K"], ["M30"], "p30", partial="X")
        m.trans("avanza_anidada", ["E30"], ["S30"], "q30", partial="Y")
        s = session(m.compile(), batches=[(S, 0, {"p": True, "q": True, "p30": True}),
                                          (2 * S, 0, {"f": True}), (3 * S, 0, {"q30": True}),
                                          (4 * S, 0, {"r": True})])
        s.advance_to(2 * S)
        self.assertEqual(s.z.situation, {"H", "E30"})
        s.advance_to(3 * S)
        self.assertEqual(s.z.situation, {"H", "E30"})
        s.advance_to(4 * S)
        self.assertEqual(s.z.situation, {"Fin", "S30"})

    def test_la_lectura_73_b_congela_el_temporizador_de_la_expansion(self):
        m = modelo_macro("current", avance="delay(3 s, active(E), 0 s)")
        options = {"7.3": "B"}
        s = session(m.compile(options), options=options,
                    batches=[(S, 0, {"p": True}), (2 * S, 0, {"f": True}), (5 * S, 0, {"r": True})])
        s.advance_to(5 * S)
        self.assertEqual(s.z.situation, {"Fin", "E"})
        s.advance_to(7 * S)
        self.assertEqual(s.z.situation, {"Fin", "K"})

    def test_conflicto_entre_el_parcial_y_su_expansion_sigue_sin_prioridad_por_id(self):
        m = modelo_macro("empty").force("F2", "H", "X", "explicit", ["E"])
        s = session(m.compile(), batches=[(S, 0, {"f": True})])
        s.advance_to(S)
        self.assertEqual(s.diagnostics[-1].code, "D-FORZADO-CONFLICTO")


class ForzadoArranque(unittest.TestCase):
    def test_vacio_inicial_no_activa_ni_desactiva_la_etapa_anulada(self):
        m = M().partial("G2").var("alta", "internal").var("baja", "internal")
        m.step("H", True).step("A", True, partial="G2")
        m.stored("A", "alta", "activation", "true").stored("A", "baja", "deactivation", "true")
        m.force("F", "H", "G2", "empty")
        s = session(m.compile())
        self.assertEqual(s.z.situation, {"H"})
        self.assertEqual((s.z.values["alta"], s.z.values["baja"]), (False, False))
        self.assertEqual(records(s, "inicio")[0]["situation"], ["H"])
        self.assertEqual(records(s, "estable")[0]["virtualSteps"], [])

    def test_una_emisora_anulada_no_impone_su_orden_al_arrancar(self):
        m = M().partial("G2").partial("G3")
        m.step("H", True).step("A", True, partial="G2").step("B", True, partial="G3")
        m.force("F", "H", "G2", "empty").force("F2", "A", "G3", "empty")
        s = session(m.compile())
        self.assertEqual(s.z.situation, {"H", "B"})
        self.assertEqual(set(s.z.forces), {"F"})
