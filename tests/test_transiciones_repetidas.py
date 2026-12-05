"""Pruebas de etiquetas automáticas y colisiones en transiciones repetidas."""
from __future__ import annotations

import copy
import unittest

from grafcet.builder import M
from grafcet.diagnostics import DiagnosticError
from grafcet.editor import Editor, new_grafcet_document
from grafcet.ids import transition_effective_label
from grafcet.model import validate_model
from grafcet.view import display_names
from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QColor
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QGraphicsRectItem
    from PySide6.QtCore import Qt
    from escritorio.diagrama import COL
    from escritorio.partes_propiedades import CampoEtiquetaTransicion


def _editor_transiciones_iguales(etiqueta: str = "t2") -> tuple[Editor, str, str]:
    doc = (M().var("a").var("b").step("0", True).step("1").step("2")
           .trans("tr1", ["0"], ["1"], "a")
           .trans("tr2", ["1"], ["2"], "b")
           .doc)
    doc["transitions"][0]["label"] = etiqueta
    doc["transitions"][1]["label"] = etiqueta
    ed = Editor(doc)
    for k, (px, py) in (
        ("0", (100, 80)),
        ("1", (100, 240)),
        ("2", (100, 400)),
        ("tr1", (100, 160)),
        ("tr2", (100, 320)),
    ):
        ed.move(k, px, py)
    return ed, "tr1", "tr2"


def _bombear(n: int = 5) -> None:
    app = QApplication.instance()
    for _ in range(n):
        app.processEvents()


class TransicionesRepetidasNucleo(unittest.TestCase):
    def test_PC2_10_nucleo_detecta_etiqueta_transicion_repetida_y_permite_editar(self):
        ed, tr1, tr2 = _editor_transiciones_iguales("t2")
        res = ed.validate()
        self.assertFalse(res.can_simulate)
        self.assertTrue(any(d.code == "D-NOMBRE-COLISION" for d in res.diagnostics))
        self.assertEqual(ed.transiciones_repetidas(ed.model), {tr1, tr2})
        ed.rename(tr1, "t1", repetida=True)
        res2 = ed.validate()
        self.assertTrue(res2.can_simulate)
        self.assertEqual(ed.transiciones_repetidas(ed.model), set())
        ed.rename(tr1, "t2", repetida=True)
        self.assertFalse(ed.validate().can_simulate)

    def test_PC2_12_renombrar_transicion_con_otra_sin_etiqueta(self):
        doc = (M().var("a").var("b").step("0", True).step("1").step("2")
               .trans("tr1", ["0"], ["1"], "a")
               .trans("tr2", ["1"], ["2"], "b")
               .doc)
        doc["transitions"][1].pop("label", None)
        ed = Editor(doc)
        ed.rename("tr1", "t1", repetida=False)
        self.assertEqual(ed.get("tr1")["label"], "t1")
        ed.rename("tr1", "t9", repetida=True)
        self.assertEqual(ed.get("tr1")["label"], "t9")
        ed.rename("tr2", "t9", repetida=True)
        with self.assertRaises(DiagnosticError) as ctx:
            ed.rename("tr1", "t9", repetida=False)
        self.assertEqual(ctx.exception.diagnostics[0].code, "D-NOMBRE-COLISION")

    def test_PC3_08_colision_transicion_sin_label_no_interna_y_renombrado(self):
        doc = (
            M()
            .var("a")
            .var("b")
            .step("0", True)
            .step("1")
            .step("2")
            .trans("tr1", ["0"], ["1"], "a")
            .trans("tr2", ["1"], ["2"], "b")
            .doc
        )
        doc["transitions"][1].pop("label", None)
        self.assertEqual(transition_effective_label(doc["transitions"][1]), "tr2")
        # Poner label="tr2" en tr1 choca con tr2 aunque tr2 omita "label" y use su ID no interno.
        doc["transitions"][0]["label"] = "tr2"
        res = validate_model(doc)
        self.assertFalse(res.can_simulate)
        self.assertTrue(any(d.code == "D-NOMBRE-COLISION" for d in res.diagnostics))
        self.assertEqual(Editor.transiciones_repetidas(doc), {"tr1", "tr2"})
        ed = Editor(copy.deepcopy(doc))
        with self.assertRaises(DiagnosticError) as ctx:
            ed.rename("tr1", "tr2", repetida=False)
        self.assertEqual(ctx.exception.diagnostics[0].code, "D-NOMBRE-COLISION")
        # En vista, una automática no pisa el ID efectivo "t2" si otra transición no interna lo ocupa.
        doc2 = new_grafcet_document("v")
        e2 = Editor(doc2)
        s0 = e2.add_step("g", "0", True, at=(100, 80))
        s1 = e2.add_step("g", "1", False, at=(100, 220))
        t_auto, _ = e2.add_transition("g", "a", [s0], [s1], at=(100, 150))
        d_raw = copy.deepcopy(e2.model)
        d_raw["transitions"].append(
            {
                "id": "t1",
                "partialRef": "g",
                "preRefs": [s1],
                "postRefs": [s0],
                "conditionRef": d_raw["transitions"][0]["conditionRef"],
            }
        )
        nombres = display_names(d_raw)
        self.assertEqual(nombres["t1"], "t1")
        self.assertEqual(nombres[t_auto], "t2")


@unittest.skipUnless(QT, "requiere PySide6")
class TransicionesRepetidasQt(BaseQt):
    def test_PC2_10_transiciones_repetidas_naranja_y_diagnostico(self):
        w, e = self.vacio()
        ed, tr1, tr2 = _editor_transiciones_iguales("t2")
        e.ed = ed
        e.cambia()
        diags = [d for d in e.diagnosticos() if d["code"] == "D-NOMBRE-COLISION"]
        self.assertEqual(len(diags), 1)
        self.assertEqual(set(diags[0]["targets"]), {tr1, tr2})
        self.assertFalse(e.ed.validate().can_simulate)
        e.poner_etiquetas(False)
        w.refrescar_edicion()
        glow = QColor(COL["glow"])
        marcos_naranja = [
            it for it in w.diagrama.scene().items()
            if isinstance(it, QGraphicsRectItem) and it.pen().color() == glow
        ]
        self.assertEqual(len(marcos_naranja), 2)
        e.renombrar(tr1, "t1")
        w.refrescar_edicion()
        self.assertTrue(e.ed.validate().can_simulate)
        marcos_naranja2 = [
            it for it in w.diagrama.scene().items()
            if isinstance(it, QGraphicsRectItem) and it.pen().color() == glow
        ]
        self.assertEqual(len(marcos_naranja2), 0)

    def test_PC3_06_etiquetas_automaticas_transicion_y_renumerado(self):
        w, e = self.vacio()
        s0 = e.ed.add_step("g", "0", True, at=(100, 80))
        s1 = e.ed.add_step("g", "1", False, at=(100, 220))
        s2 = e.ed.add_step("g", "2", False, at=(100, 360))
        t1_id = e.poner_transicion(QPointF(100, 150))
        t2_id = e.poner_transicion(QPointF(100, 290))
        t3_id = e.poner_transicion(QPointF(100, 430))
        self.assertNotIn("label", e.ed.get(t1_id))
        self.assertNotIn("label", e.ed.get(t2_id))
        self.assertNotIn("label", e.ed.get(t3_id))
        self.assertEqual((e.nombres[t1_id], e.nombres[t2_id], e.nombres[t3_id]), ("t1", "t2", "t3"))
        # Borrar t1 renumera automáticamente t2 -> t1 y t3 -> t2.
        e.sel = [t1_id]
        e.borrar()
        self.assertEqual((e.nombres[t2_id], e.nombres[t3_id]), ("t1", "t2"))
        # Fijar etiqueta manual la conserva y vaciarla devuelve automática (con deshacer).
        self.assertIsNone(e.renombrar(t3_id, "PasoFinal"))
        self.assertEqual(e.ed.get(t3_id)["label"], "PasoFinal")
        self.assertEqual(e.nombres[t3_id], "PasoFinal")
        self.assertIsNone(e.renombrar(t3_id, ""))
        self.assertNotIn("label", e.ed.get(t3_id))
        self.assertEqual(e.nombres[t3_id], "t2")
        e.deshacer()
        self.assertEqual(e.ed.get(t3_id)["label"], "PasoFinal")
        self.assertIsNone(e.renombrar(t2_id, t2_id))
        self.assertEqual((s0, s1, s2)[0], e.ed.model["steps"][0]["id"])

    def test_PC3_07_campo_etiqueta_bloqueado_doble_clic_y_esc(self):
        w, e = self.vacio()
        t1 = e.poner_transicion(QPointF(100, 150))
        t2 = e.poner_transicion(QPointF(100, 290))
        e.seleccionar([t1])
        w._abrir_opciones()
        _bombear()
        p = w.props
        v = w.flot.principal
        self.assertIsInstance(p.t_etiqueta, CampoEtiquetaTransicion)
        self.assertTrue(p.t_etiqueta.isReadOnly())
        self.assertEqual(p.t_etiqueta.text(), "t1")

        # Estando bloqueado, Escape cierra la flotante sin deseleccionar.
        QTest.keyClick(p.t_etiqueta, Qt.Key.Key_Escape)
        _bombear()
        self.assertFalse(v.isVisible())
        self.assertEqual(e.sel, [t1])

        w._abrir_opciones()
        _bombear()
        # Doble clic desbloquea; Escape cancela la edición, rebloquea y mantiene abierta la ventana.
        p.t_etiqueta.desbloquear()
        self.assertFalse(p.t_etiqueta.isReadOnly())
        p.t_etiqueta.setText("Borrador")
        QTest.keyClick(p.t_etiqueta, Qt.Key.Key_Escape)
        _bombear()
        self.assertTrue(p.t_etiqueta.isReadOnly())
        self.assertTrue(v.isVisible())
        self.assertEqual(p.t_etiqueta.text(), "t1")
        self.assertNotIn("label", e.ed.get(t1))

        # Desbloquear + confirmar etiqueta manual fija y rebloquea.
        p.t_etiqueta.desbloquear()
        p.t_etiqueta.setText("tr_A")
        p.t_etiqueta.editingFinished.emit()
        _bombear()
        self.assertTrue(p.t_etiqueta.isReadOnly())
        self.assertEqual(e.ed.get(t1).get("label"), "tr_A")
        self.assertEqual(e.nombres[t1], "tr_A")

        # Desbloquear + vaciar vuelve a automática (t1) y rebloquea.
        p.t_etiqueta.desbloquear()
        p.t_etiqueta.setText("")
        p.t_etiqueta.editingFinished.emit()
        _bombear()
        self.assertTrue(p.t_etiqueta.isReadOnly())
        self.assertNotIn("label", e.ed.get(t1))
        self.assertEqual(e.nombres[t1], "t1")

        # Duplicado manual marca colisión naranja en el dibujo y diagnóstico no bloqueante de edición.
        p.t_etiqueta.desbloquear()
        p.t_etiqueta.setText("dup")
        p.t_etiqueta.editingFinished.emit()
        e.renombrar(t2, "dup")
        w.refrescar_edicion()
        _bombear()
        diags = [d for d in e.diagnosticos() if d["code"] == "D-NOMBRE-COLISION"]
        self.assertEqual(len(diags), 1)
        self.assertEqual(set(diags[0]["targets"]), {t1, t2})
        glow = QColor(COL["glow"])
        marcos = [
            it for it in w.diagrama.scene().items()
            if isinstance(it, QGraphicsRectItem) and it.pen().color() == glow
        ]
        self.assertEqual(len(marcos), 2)


if __name__ == "__main__":
    unittest.main()
