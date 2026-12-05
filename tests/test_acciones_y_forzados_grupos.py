"""Pruebas de separación, reunión y orden de grupos mixtos de acciones y forzados."""
from __future__ import annotations

import unittest

from grafcet.builder import M
from grafcet.editor import Editor
from test_editor_cadenas import BaseQt, QT

if QT:
    from escritorio import orden_acciones
    from escritorio.diagrama import H, SX
    from escritorio.edicion import Edicion
    from escritorio.geometria.acciones import acciones_etapa


@unittest.skipUnless(QT, "requiere PySide6")
class AccionesYForzadosGruposQt(BaseQt):
    def test_PC2_08_acciones_separadas_re_unen_en_grupo(self):
        w, e = self.vacio()
        self.assertIsNone(e.nueva_variable("Q00", "output"))
        self.assertIsNone(e.nueva_variable("Q01", "output"))
        s1 = e.ed.add_step("g", "1", True, at=(100, 120))
        e.cambia()
        self.assertIsNone(e.poner_accion(s1, {"tipo": "continua", "variable": "Q00"}))
        self.assertIsNone(e.poner_accion(s1, {"tipo": "continua", "variable": "Q01"}))
        w.refrescar_edicion()
        e.eliminar_enlace_acciones(s1)
        sueltas = e.ed.draft_actions()
        self.assertEqual(len(sueltas), 2)
        grupo = sueltas[0].get("grupo")
        self.assertTrue(grupo)
        self.assertEqual(sueltas[1].get("grupo"), grupo)
        e.unir_accion(sueltas[0]["id"], s1)
        self.assertEqual(len(e.acciones(s1)), 2)
        self.assertEqual([e.datos_accion(a["id"])["variable"] for a in e.acciones(s1)], ["Q00", "Q01"])

    def test_PC2_13_separar_y_reunir_grupo_mixto_forzado_accion(self):
        # Subcaso 1: sin `actionOrder` previo, modelo [forzado f1] + borrador pendiente [d_incompleto]
        w, e, d = self.con_recinto()
        h, r, b = d["h"], d["r"], d["b"]
        e.pedir_forzado = lambda datos: {"destino": r, "forma": "explicit", "etapas": [b]}
        e.pedir_accion = lambda *a: None
        f1 = e.forzar(h)
        d_inc = e.anadir_accion(h)
        self.assertNotIn("actionOrder", e.ed.presentation)
        w.refrescar_edicion()
        rect_f1 = next(c for c in w.diagrama.cajas_ordenes if c["id"] == f1)["rect"]
        e.eliminar_enlace_acciones(h)
        sueltos1 = [x for x in e.ed.draft_actions() if not x.get("etapa")]
        sueltos1.sort(key=lambda x: x.get("orden", 10 ** 6))
        self.assertEqual([x["tipo"] for x in sueltos1], ["forzado", "continua"])
        self.assertEqual((sueltos1[0]["x"], sueltos1[0]["y"]),
                         (str(round(rect_f1[0] - SX)), str(round(rect_f1[1] + H))))
        e.unir_accion(sueltos1[0]["id"], h)
        w.refrescar_edicion()
        f2 = e.ed.model["forces"][-1]["id"]
        self.assertEqual(orden_acciones.ids_etapa(e.ed, h), [f2, d_inc])
        etapa_m = next(s for s in e.M["steps"] if s["id"] == h)
        self.assertEqual([a["id"] for a in acciones_etapa(e.M, etapa_m)], [f2, d_inc])

        # Subcaso 2: completar borrador `forzado` antes de una acción conserva su orden y al separar/reunir también
        w2, e2, d2 = self.con_recinto()
        h2, r2, b2 = d2["h"], d2["r"], d2["b"]
        self.assertIsNone(e2.nueva_variable("Q00", "output"))
        self.assertIsNone(e2.poner_accion(h2, {"tipo": "continua", "variable": "Q00"}))
        a1 = e2.ed.get(h2)["actionRefs"][0]
        did_f = e2.ed.add_draft_action((360, 60), {"etapa": h2, "tipo": "forzado"})
        orden_acciones.guardar(e2.ed, h2, [did_f, a1])
        e2.cambia()
        e2.pedir_forzado = lambda datos: {"destino": r2, "forma": "explicit", "etapas": [b2]}
        fid = e2.configurar_orden(did_f)
        self.assertEqual(orden_acciones.ids_etapa(e2.ed, h2), [fid, a1])
        w2.refrescar_edicion()
        e2.eliminar_enlace_acciones(h2)
        sueltos2 = [x for x in e2.ed.draft_actions() if not x.get("etapa")]
        sueltos2.sort(key=lambda x: x.get("orden", 10 ** 6))
        self.assertEqual([x["tipo"] for x in sueltos2], ["forzado", "continua"])
        e2.unir_accion(sueltos2[0]["id"], h2)
        w2.refrescar_edicion()
        fid2 = e2.ed.model["forces"][-1]["id"]
        a2 = e2.ed.get(h2)["actionRefs"][0]
        self.assertEqual(orden_acciones.ids_etapa(e2.ed, h2), [fid2, a2])
        etapa_m2 = next(s for s in e2.M["steps"] if s["id"] == h2)
        self.assertEqual([(a["kind"], a["id"]) for a in acciones_etapa(e2.M, etapa_m2)],
                         [("force", fid2), ("continuous", a2)])
        e2.deshacer()
        self.assertEqual(len(e2.ed.model["forces"]), 0)
        e2.rehacer()
        self.assertEqual([a["id"] for a in acciones_etapa(e2.M, next(s for s in e2.M["steps"] if s["id"] == h2))],
                         [fid2, a2])

    def test_PC3_08b_forzados_sustituye_id_en_action_order(self):
        doc = (
            M()
            .var("q1", "output")
            .var("q2", "output")
            .step("0", True)
            .stored("0", "q1", "activation", "1")
            .stored("0", "q2", "activation", "1")
            .doc
        )
        ed = Editor(doc)
        g1 = ed.add_partial("G1")
        s0 = ed.model["steps"][0]["id"]
        aid1, aid2 = ed.model["steps"][0]["actionRefs"]
        orden_acciones.mover(ed, s0, aid2, -1)
        self.assertEqual(orden_acciones.ids_etapa(ed, s0), [aid2, aid1])
        e = Edicion(ed, "Prueba")
        fid = e._poner_orden(s0, None, {"destino": g1, "forma": "empty"}, quitar=aid1)
        self.assertIsNotNone(fid)
        self.assertEqual(orden_acciones.ids_etapa(ed, s0), [aid2, fid])


if __name__ == "__main__":
    unittest.main()
