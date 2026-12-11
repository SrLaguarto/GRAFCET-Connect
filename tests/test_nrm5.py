"""Avisos de encapsulación y tolerancia al forzado vacío (N-115 y N-113)."""
import unittest

from helpers import M, S, records, session


class AvisosEncapsulacion(unittest.TestCase):
    def test_sin_enlace_de_activacion_avisa_si_la_encapsulante_no_es_inicial(self):
        m = M().partial("recinto").step("inicio", True).step("duena", kind="enclosing")
        m.step("interior", partial="recinto")
        m.trans("entrada", ["inicio"], ["duena"], "false")
        m.doc["steps"][1]["label"] = "9"
        m.doc["partials"][1]["label"] = "G4"
        m.enclosure("duena", "recinto", [])

        result = m.validate()
        self.assertTrue(result.can_simulate)
        warning, = result.diagnostics
        self.assertEqual((warning.code, warning.severity, warning.element),
                         ("D-RECINTO-SIN-ENLACE", "advertencia", m.doc["hierarchy"]["enclosures"][0]["id"]))
        self.assertIn("La encapsulante 9", warning.message)
        self.assertIn("su recinto G4", warning.message)
        self.assertIn("Marca con *", warning.message)

        m.doc["hierarchy"]["enclosures"][0]["activationRefs"] = ["interior"]
        self.assertEqual(m.validate().diagnostics, [])
        m.doc["hierarchy"]["enclosures"][0]["activationRefs"] = []
        m.doc["steps"][1]["initial"] = True
        m.doc["steps"][2]["initial"] = True
        self.assertEqual(m.validate().diagnostics, [])

    def test_sumidero_avisa_al_cerrar_y_vuelve_a_avisar_si_reaparece(self):
        m = M().partial("G4").var("vaciar").var("reponer")
        m.step("9", True, kind="enclosing").step("42", True, partial="G4")
        m.enclosure("9", "G4", ["42"])
        m.trans("sumidero", ["42"], [], "rise(vaciar)", partial="G4")
        m.trans("fuente", [], ["42"], "rise(reponer)", partial="G4")
        s = session(m.compile(), batches=[
            (S, 0, {"vaciar": True}), (2 * S, 0, {"vaciar": False}),
            (3 * S, 0, {"reponer": True}), (4 * S, 0, {"vaciar": True}),
        ])

        s.advance_to(2 * S)
        self.assertEqual(s.z.situation, {"9"})
        warning, = s.diagnostics
        self.assertEqual((warning.code, warning.severity), ("D-RECINTO-ACTIVIDAD", "advertencia"))
        self.assertIn("G4 queda vacío con su encapsulante 9 activa", warning.message)

        s.advance_to(3 * S)
        self.assertEqual(s.z.situation, {"9", "42"})
        s.advance_to(4 * S)
        self.assertEqual(s.z.situation, {"9"})
        self.assertEqual(s.status, "pausada-estable")
        self.assertEqual([r["timeUs"] for r in records(s, "advertencia")], [str(S), str(4 * S)])

    def test_fuente_interna_avisa_con_la_encapsulante_inactiva(self):
        m = M().partial("G4").var("disparo")
        m.step("inicio", True).step("9", kind="enclosing").step("42", partial="G4")
        m.enclosure("9", "G4", ["42"])
        m.trans("fuente", [], ["42"], "rise(disparo)", partial="G4")
        s = session(m.compile(), batches=[(S, 0, {"disparo": True}), (2 * S, 0, {"disparo": False})])

        s.advance_to(2 * S)
        self.assertEqual(s.status, "pausada-estable")
        self.assertEqual(s.z.situation, {"inicio", "42"})
        warning, = s.diagnostics
        self.assertEqual((warning.code, warning.severity), ("D-RECINTO-ACTIVIDAD", "advertencia"))
        self.assertIn("G4 tiene etapas activas con su encapsulante 9 inactiva", warning.message)
        record, = records(s, "advertencia")
        self.assertEqual(record["timeUs"], str(S))
        self.assertEqual(record["diagnostics"], [warning.to_dict()])

    def test_forzado_vacio_avisa_y_al_cesar_el_recinto_sigue_sus_transiciones(self):
        m = M().partial("G4").var("forzar").var("soltar").var("reponer")
        m.step("9", True, kind="enclosing").step("22", True).step("23")
        m.step("42", True, partial="G4")
        m.enclosure("9", "G4", ["42"])
        m.trans("entra_orden", ["22"], ["23"], "forzar")
        m.trans("sale_orden", ["23"], ["22"], "soltar")
        m.trans("fuente", [], ["42"], "rise(reponer)", partial="G4")
        m.force("orden", "23", "G4", "empty")
        s = session(m.compile(), batches=[
            (S, 0, {"forzar": True}), (2 * S, 0, {"forzar": False, "reponer": True}),
            (3 * S, 0, {"soltar": True, "reponer": False}), (4 * S, 0, {"reponer": True}),
        ])

        s.advance_to(2 * S)
        self.assertEqual(s.status, "pausada-estable")
        self.assertEqual(s.z.situation, {"9", "23"})
        self.assertEqual(s.z.forces, {"orden": frozenset()})
        warning, = s.diagnostics
        self.assertEqual((warning.code, warning.severity), ("D-RECINTO-ACTIVIDAD", "advertencia"))
        self.assertIn("la orden de forzado de 23 deja vacío G4 con 9 activa", warning.message)

        s.advance_to(3 * S)
        self.assertEqual(s.z.situation, {"9", "22"})
        self.assertEqual(s.z.forces, {})
        s.advance_to(4 * S)
        self.assertEqual(s.z.situation, {"9", "22", "42"})
        self.assertEqual(s.status, "pausada-estable")
        record, = records(s, "advertencia")
        self.assertEqual(record["timeUs"], str(S))
        self.assertEqual(record["diagnostics"], [warning.to_dict()])

    def test_forzado_a_iniciales_que_resulta_vacio_conserva_el_bloqueo(self):
        m = M().partial("G4").var("activar")
        m.step("0", True).step("9", kind="enclosing").step("23", True)
        m.step("42", partial="G4").enclosure("9", "G4", ["42"])
        m.trans("entrada", ["0"], ["9"], "activar")
        m.force("orden", "23", "G4", "initial")
        s = session(m.compile(), batches=[(S, 0, {"activar": True})])

        s.advance_to(S)
        self.assertEqual(s.status, "error")
        diagnostic, = s.diagnostics
        self.assertEqual((diagnostic.code, diagnostic.question), ("D-SEM-PENDIENTE", "U-08"))
