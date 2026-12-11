"""PAR1: identidad al cambiar de parcial y nombres de etapa únicos."""
import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from grafcet.diagnostics import DiagnosticError
from grafcet.editor import Editor, new_grafcet_document
from grafcet.persistence import add_document, new_project, open_project, save_project
from grafcet.view import Vista
from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import QPointF
    from escritorio.diagrama import posiciones


def guardar_y_abrir(ed, carpeta):
    project = new_project("proyecto", "PAR1")
    add_document(project, ed.model)
    add_document(project, ed.presentation)
    save_project(carpeta, project)
    reopened = open_project(carpeta)
    model = next(doc for doc in reopened.documents.values() if doc["family"] == "model")
    view = next(doc for doc in reopened.documents.values() if doc["family"] == "presentation")
    return Editor(model, view)


class ParcialesNucleo(unittest.TestCase):
    def setUp(self):
        self.ed = Editor(new_grafcet_document("par1"))
        self.g1 = self.ed.add_partial("G1")
        self.g2 = self.ed.add_partial("G2")

    def test_SPAR102_forzado_y_accion_siguen_por_id(self):
        """REQ-EDT-06, REQ-JER-02: una acción y una orden externas siguen nombrando a la misma etapa."""
        ed = self.ed
        origen = ed.add_step(self.g1, "2", initial=True)
        destino = ed.add_step("g", "0", initial=True)
        salida = ed.add_variable("lampara", "output", {"kind": "bool"})
        accion = ed.add_continuous_action(origen, salida, "active(`0`)")
        orden = ed.add_force(origen, "g", "explicit", [destino])
        expr = ed.get(ed.get(accion)["conditionRef"])
        ed.move_to_partial([destino], self.g2)
        self.assertEqual(ed.get(expr["id"]), expr)
        self.assertEqual(ed.get(orden)["targetSteps"], [destino])
        self.assertEqual(ed.get(orden)["targetPartialRef"], self.g2)
        self.assertTrue(ed.validate().can_simulate, ed.validate().diagnostics)

    def test_SPAR103_macro_y_etapas_de_expansion_usan_nombres_libres(self):
        """REQ-EDT-01: las etiquetas por defecto se buscan entre etapas y macroetapas del proyecto."""
        ed = self.ed
        ed.add_step("g", "0")
        ed.add_step("g", "1")
        ed.add_step("g", "M1")
        ed.add_step(self.g1, "E1")
        ed.add_step(self.g2, "S2")
        self.assertEqual(ed.next_label("step"), "2")
        macro = ed.add_macro(self.g2, ed.next_label("macro"))
        self.assertEqual([ed.get(i)["label"] for i in (macro.macro, macro.entry, macro.exit)], ["M2", "E2", "S1"])

    def test_SPAR105_pegar_renumera_entre_parciales(self):
        """REQ-EDT-04: al pegar una etapa, la etiqueta también se reserva en los demás parciales."""
        zero = self.ed.add_step(self.g2, "0")
        pasted = self.ed.paste(self.ed.copy([zero]), self.g1)[zero]
        self.assertEqual(self.ed.get(zero)["label"], "0")
        self.assertEqual(self.ed.get(pasted)["label"], "1")

    def test_SPAR106_archivo_antiguo_abre_y_simula_con_aviso(self):
        """REQ-MOD-05, REQ-DAT-08: el aviso entre parciales permite compilar los vínculos calificados."""
        ed = self.ed
        a = ed.add_step(self.g1, "0", initial=True)
        b = ed.add_step(self.g2, "1", initial=True)
        c = ed.add_step(self.g2, "2")
        t, _ = ed.add_transition(self.g2, "active(`0`)", [b], [c])
        model = copy.deepcopy(ed.model)
        next(s for s in model["steps"] if s["id"] == b)["label"] = "0"
        expr_id = ed.get(t)["conditionRef"]
        expr = next(x for x in model["expressions"] if x["id"] == expr_id)
        expr["text"], expr["bindings"] = "active(`G1.0`)", {"G1.0": a}
        with TemporaryDirectory() as tmp:
            reopened = guardar_y_abrir(Editor(model), Path(tmp))
        result = reopened.validate()
        self.assertTrue(result.can_simulate, result.diagnostics)
        warnings = [d for d in result.diagnostics if d.code == "D-NOMBRE-COLISION"]
        self.assertEqual(len(warnings), 1)
        self.assertFalse(warnings[0].blocks_start)
        for text in ("«0»", "G1", "G2", "Renombra"):
            self.assertIn(text, warnings[0].message)
        self.assertEqual(reopened.get(b)["label"], "0")
        self.assertEqual(reopened.get(expr_id)["bindings"], {"G1.0": a})
        self.assertIsNone(reopened.check_expression(expr["text"], self.g2))
        vista = Vista("par1", "PAR1", "", lambda: (reopened.model, {}), {})
        self.assertEqual(set(vista.state()["situation"]), {a, c})

    def test_SPAR107_nombre_corto_y_significado_al_guardar_y_abrir(self):
        """REQ-DAT-08: el nombre corto conserva el significado y los paréntesis escritos."""
        ed = self.ed
        a = ed.add_step(self.g1, "0", initial=True)
        b = ed.add_step(self.g2, "2", initial=True)
        t, diag = ed.add_transition(self.g2, "(active(`G1.0`))", [b], [b])
        self.assertIsNone(diag)
        eid = ed.get(t)["conditionRef"]
        expr = ed.get(eid)
        self.assertEqual(expr["bindings"], {"0": a})
        self.assertEqual(expr["text"], "(active(`0`))")
        with TemporaryDirectory() as tmp:
            reopened = guardar_y_abrir(ed, Path(tmp))
        self.assertEqual(reopened.get(eid), expr)
        self.assertTrue(reopened.validate().can_simulate)

    def test_SPAR108_mover_macro_y_encapsulante_con_su_contenido(self):
        """REQ-JER-02: conserva la expansión, el recinto, sus dueños y sus enlaces de activación."""
        ed = self.ed
        macro = ed.add_macro("g", "M1")
        owner = ed.add_step("g", "20", kind="enclosing", initial=True)
        room = ed.new_enclosure(owner, "Recinto")
        inner = ed.add_step(room.partial, "21", initial=True)
        ed.set_activation(inner, True)
        note = ed.add_annotation("text", (220, 160), text="Nota", partialRef="g")
        n = len(ed.undo_stack)
        ed.move_to_partial([macro.macro, owner, note], self.g2)
        self.assertEqual(len(ed.undo_stack), n + 1)
        self.assertEqual(ed.macro_info(macro.macro), macro)
        self.assertEqual(ed.get(macro.partial)["ownerRef"], self.g2)
        self.assertEqual(ed.get(room.partial)["ownerRef"], self.g2)
        self.assertEqual(ed.get(inner)["partialRef"], room.partial)
        self.assertEqual(ed.get(room.enclosure)["activationRefs"], [inner])
        self.assertEqual(ed.annotations()[0]["partialRef"], self.g2)
        before = (ed.model, ed.presentation)
        with self.assertRaises(DiagnosticError):
            ed.move_to_partial([owner], room.partial)
        self.assertEqual((ed.model, ed.presentation), before)
        self.assertEqual(len(ed.undo_stack), n + 1)


    def test_SPAR109_mover_barra_accion_y_comentario(self):
        """REQ-EDT-02: el traslado mantiene los enlaces de la barra y los elementos asociados por ID."""
        ed = self.ed
        a = ed.add_step("g", "0", initial=True)
        b = ed.add_step("g", "1")
        t, _ = ed.add_transition("g", "false", [a], [b])
        output = ed.add_variable("lampara", "output", {"kind": "bool"})
        action = ed.add_continuous_action(a, output)
        ed.set_comment(a, "Inicio")
        bar = ed.add_bar("Y", (100, 200))
        ed.bar_link(bar, "arriba", t)
        ed.bar_link(bar, "abajo", b)
        ed.move_to_partial([a, b, t, bar], self.g2, moves={bar: (200, 300)})
        self.assertEqual(ed.get(action)["stepRef"], a)
        self.assertEqual(ed.comments()[a], "Inicio")
        self.assertEqual(ed.get(t)["postRefs"], [b])
        self.assertEqual(ed.bars()[0], {
            "id": bar, "kind": "Y", "x": "200", "y": "300", "ancho": "120", "arriba": [t], "abajo": [b],
        })
        self.assertTrue(ed.validate().can_simulate, ed.validate().diagnostics)

@unittest.skipUnless(QT, "Falta PySide6")
class ParcialesEscritorio(BaseQt):
    def test_SPAR101_soltar_parcial_conserva_etapas_y_receptividades(self):
        """REQ-EDT-02, REQ-EDT-06: el gesto conserva el grafcet y sus referencias externas en una operación."""
        _, e = self.vacio()
        ed = e.ed
        ed.add_variable("pm", "input", {"kind": "bool"})
        ed.add_variable("pp", "input", {"kind": "bool"})
        a = ed.add_step(e.raiz, "0", initial=True, at=(200, 80))
        b = ed.add_step(e.raiz, "1", at=(200, 240))
        t0, _ = ed.add_transition(e.raiz, "pm", [a], [b], at=(200, 160))
        t1, _ = ed.add_transition(e.raiz, "pp", [b], [a], at=(200, 320))
        g1 = ed.add_partial("G1")
        c = ed.add_step(g1, "2", initial=True, at=(700, 80))
        d = ed.add_step(g1, "3", at=(700, 240))
        t2, _ = ed.add_transition(g1, e._n("X0"), [c], [d], at=(700, 160))
        t3, _ = ed.add_transition(g1, e._n("X1"), [d], [c], at=(700, 320))
        e.cambia()
        before = (ed.model, ed.presentation)
        n = len(ed.undo_stack)
        x, y = posiciones(e.M)[t0]
        self.soltar_ficha("parcial", QPointF(x, y - 30))
        g2, = [p for p in ed.model["partials"] if p["label"] == "G2"]
        self.assertEqual(g2["stepRefs"], [a, b])
        self.assertEqual(g2["transitionRefs"], [t0, t1])
        for tid, sid, texto in ((t2, a, "X0"), (t3, b, "X1")):
            self.assertEqual(e.texto_usuario(tid), texto)
            expr = ed.get(ed.get(tid)["conditionRef"])
            self.assertEqual(set(expr["bindings"].values()), {sid})
        self.assertTrue(ed.validate().can_simulate, ed.validate().diagnostics)
        self.assertEqual(len(ed.undo_stack), n + 1)
        after = (ed.model, ed.presentation)
        e.deshacer()
        self.assertEqual((ed.model, ed.presentation), before)
        e.rehacer()
        self.assertEqual((ed.model, ed.presentation), after)

    def test_SPAR110_nombre_corto_conserva_referencia_si_x0_es_ambiguo(self):
        """REQ-MOD-05: el texto sin calificar conserva el vínculo cuando X0 designa otra etapa."""
        _, e = self.vacio()
        ed = e.ed
        ed.add_step(e.raiz, "E0")
        g1 = ed.add_partial("G1")
        named = ed.add_step(g1, "0")
        t, _ = ed.add_transition(e.raiz, "active(`G1.0`)")
        e.cambia()
        visible = e.texto_usuario(t)
        self.assertEqual(visible, "active(`0`)")
        self.assertEqual(e.significado(t, visible)["reference"], named)

    def test_SPAR104_renombrar_repetida_rechaza_y_parpadea(self):
        """REQ-EDT-06: el aviso indica el otro parcial y se conserva la etapa anterior."""
        _, e = self.vacio()
        ed = e.ed
        g1 = ed.add_partial("G1")
        g2 = ed.add_partial("G2")
        ed.add_step(g2, "0", at=(700, 100))
        stage = ed.add_step(g1, "1", at=(200, 100))
        e.cambia()
        flashes = []
        e.parpadear = flashes.append
        before = (ed.model, ed.presentation, len(ed.undo_stack))
        reason = e.renombrar(stage, "0")
        self.assertIn("Ya hay una etapa «0» en G2", reason)
        self.assertIn("Elige", reason)
        self.assertEqual(flashes, [[stage]])
        self.assertEqual((ed.model, ed.presentation, len(ed.undo_stack)), before)
        x, y = posiciones(e.M)[stage]
        new = e.poner_etapa(QPointF(x + 25, y + 20))
        self.assertEqual((ed.get(new)["label"], ed.get(new)["partialRef"]), ("2", g1))
