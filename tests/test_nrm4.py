"""NRM4 · Flancos por evolución sobre proposiciones lógicas (N-43, N-44, N-45)."""
import unittest

from helpers import M, S, last_diag, records, session


def run(m, batches, **kwargs):
    s = session(m.compile(options=kwargs.get("options")), batches=batches, **kwargs)
    s.run()
    return s


def clearings(s):
    return [(e["evolutionIndex"], e["cleared"]) for e in records(s, "evolucion")]


class FlancosPorEvolucion(unittest.TestCase):
    def test_SNRM401_subida_interna_fugaz(self):
        """REQ-EVT-03: la escritura en k produce un único flanco en k+1, aunque vuelva a cambiar."""
        m = M().var("p").var("C", "internal")
        m.step("A", True).step("B").step("F").step("D", True).step("E").step("G")
        m.trans("sube", ["A"], ["B"], "p").stored("B", "C", "activation", "true")
        m.trans("baja", ["B"], ["F"], "true").stored("F", "C", "activation", "false")
        m.trans("observa", ["D"], ["E"], "rise(C)").trans("tarde", ["E"], ["G"], "rise(C)")
        s = run(m, [(S, 0, {"p": True})])
        self.assertEqual(clearings(s), [(1, ["sube"]), (2, ["baja", "observa"])])
        self.assertEqual((s.z.situation, s.z.values["C"]), ({"E", "F"}, False))

    def test_SNRM402_predicado(self):
        """REQ-EVT-03: el flanco de C > 5 aparece al cruzar el umbral."""
        m = M().var("p").var("C", "internal", "int")
        m.step("A", True).step("B").step("D")
        m.stored("A", "C", "activation", "5")
        m.trans("sube", ["A"], ["B"], "p").stored("B", "C", "activation", "6")
        m.trans("observa", ["B"], ["D"], "rise(C > 5)")
        s = run(m, [(S, 0, {"p": True})])
        self.assertEqual(clearings(s), [(0, []), (1, ["sube"]), (2, ["observa"])])
        self.assertEqual(s.z.situation, {"D"})

    def test_SNRM403_vencimiento_en_la_primera_evolucion(self):
        """REQ-EVT-03, REQ-TMP-02: ↑(3s/X2) vale en la primera evolución del vencimiento."""
        m = M().step("X2", True).step("B").step("D")
        m.trans("vence", ["X2"], ["B"], "rise(delay(3 s, active(X2), 0 s))")
        m.trans("tarde", ["B"], ["D"], "rise(delay(3 s, active(X2), 0 s))")
        s = run(m, [])
        self.assertEqual(clearings(s), [(1, ["vence"])])
        self.assertEqual(records(s, "evolucion")[0]["timeUs"], str(3 * S))
        self.assertEqual(s.z.situation, {"B"})

    def test_SNRM404_mezcla_de_entrada_y_actividad(self):
        """REQ-EVT-03: se compara a AND X3 tanto al cambiar la actividad como al aplicar un lote."""
        m = M().var("a").var("go").step("A", True).step("X3").step("B")
        m.trans("activa", ["A"], ["X3"], "go")
        m.trans("observa", ["X3"], ["B"], "rise(a AND active(X3))")
        cases = [
            ([(S, 0, {"go": True, "a": True})], S, 2),
            ([(S, 0, {"go": True}), (2 * S, 0, {"a": True})], 2 * S, 1),
        ]
        for batches, time, index in cases:
            with self.subTest(batches=batches):
                s = run(m, batches)
                last = records(s, "evolucion")[-1]
                self.assertEqual((last["timeUs"], last["evolutionIndex"], last["cleared"]),
                                 (str(time), index, ["observa"]))
                self.assertEqual(s.z.situation, {"B"})

    def test_SNRM405_fuente_con_flanco_de_actividad(self):
        """REQ-EVT-03, REQ-MOD-04: ↑X3 franquea una fuente una sola vez mientras X3 siga activa."""
        m = M().var("p").step("A", True).step("X3").step("B")
        m.trans("activa", ["A"], ["X3"], "p")
        m.trans("fuente", [], ["B"], "rise(active(X3))").trans("sumidero", ["B"], [], "true")
        s = run(m, [(S, 0, {"p": True}), (2 * S, 0, {"p": False})])
        self.assertEqual(clearings(s), [(1, ["activa"]), (2, ["fuente"]), (3, ["sumidero"])])
        self.assertEqual(s.z.situation, {"X3"})

    def test_SNRM406_accion_por_flanco_de_actividad(self):
        """REQ-EVT-03, REQ-ACT-02: una etapa activa ejecuta la acción por ↑X3 una vez."""
        m = M().var("p").var("n", "internal", "int")
        m.step("A", True).step("X3").step("observadora", True)
        m.trans("activa", ["A"], ["X3"], "p")
        m.stored("observadora", "n", "event", "n + 1", event="rise(active(X3))")
        s = run(m, [(S, 0, {"p": True}), (2 * S, 0, {"p": False})])
        self.assertEqual(clearings(s), [(1, ["activa"]), (2, [])])
        self.assertEqual(s.z.values["n"], 1)

    def test_SNRM407_bajada_interna(self):
        """REQ-EVT-03: se observa la caída de C en la evolución siguiente a la escritura."""
        m = M().var("p").var("C", "internal").step("A", True).step("B").step("D")
        m.stored("A", "C", "activation", "true")
        m.trans("baja", ["A"], ["B"], "p").stored("B", "C", "activation", "false")
        m.trans("observa", ["B"], ["D"], "fall(C)")
        s = run(m, [(S, 0, {"p": True})])
        self.assertEqual(clearings(s), [(0, []), (1, ["baja"]), (2, ["observa"])])
        self.assertEqual((s.z.situation, s.z.values["C"]), ({"D"}, False))

    def test_SNRM408_arranque_sin_flanco(self):
        """REQ-EVT-03, REQ-SEM-01: se toma C verdadera como base inicial sin producir flanco."""
        m = M().var("p").var("C", "internal").step("A", True).step("B")
        m.stored("A", "C", "activation", "true").trans("observa", ["A"], ["B"], "rise(C)")
        s = run(m, [(S, 0, {"p": True})])
        self.assertEqual(clearings(s), [(0, [])])
        self.assertEqual((s.z.situation, s.z.values["C"]), ({"A"}, True))

    def test_SNRM409_cadena_sin_fin(self):
        """REQ-EVT-03, REQ-SEM-07: una cadena de flancos internos consume el presupuesto de evoluciones."""
        m = M().var("p").var("C", "internal").step("A", True).step("B").step("D")
        m.trans("inicio", ["A"], ["B"], "p")
        m.trans("sube", ["D"], ["B"], "fall(C)").stored("B", "C", "activation", "true")
        m.trans("baja", ["B"], ["D"], "rise(C)").stored("D", "C", "activation", "false")
        s = run(m, [(S, 0, {"p": True})], budget=12)
        self.assertEqual(last_diag(s).code, "D-LIM-EVOL")
        evolutions = clearings(s)
        self.assertEqual(evolutions[:4], [(1, ["inicio"]), (2, ["baja"]), (3, ["sube"]), (4, ["baja"])])
        self.assertEqual(len(evolutions), 12)
