"""Pruebas de FRZ1: la orden de forzado solo nombra parciales visibles en el dibujo."""
from __future__ import annotations

import copy
from pathlib import Path
import unittest

from grafcet.model import validate_model
from grafcet.persistence import open_model
from grafcet.view import layout_from_presentation
from test_editor_cadenas import BaseQt, QT, centro

if QT:
    from PySide6.QtCore import QPointF
    from PySide6.QtWidgets import QApplication, QGraphicsTextItem
    from escritorio.diagrama import cajas_parciales
    from escritorio.edicion import Edicion
    from escritorio.edicion.constantes import MSG_ORDEN_DESTINO_VACIADO, MSG_SIN_DESTINO
    from escritorio.ventana import DialogoForzado


@unittest.skipUnless(QT, "PySide6 no está instalado")
class ForzadoSinRaizQt(BaseQt):
    def _con_principal_y_g1(self):
        w, e = self.vacio()
        e.pedir_accion = lambda *a: None
        h = e.poner_etapa(QPointF(260, 60), inicial=True)
        e.renombrar(h, "H")
        g1 = e.poner_parcial(QPointF(700, 200))
        c = cajas_parciales(e.M)[g1]
        b = e.poner_etapa(QPointF((c["x0"] + c["x1"]) / 2, (c["y0"] + c["y1"]) / 2))
        e.renombrar(b, "B")
        w.resize(1360, 860)
        w.show()
        QApplication.processEvents()
        return w, e, h, g1, b

    @staticmethod
    def _textos(w):
        return [it.toPlainText() for it in w.diagrama.scene().items() if isinstance(it, QGraphicsTextItem)]

    def test_solo_principal_sin_destinos_rechaza_todas_las_vias(self):
        w, e = self.vacio()
        e.pedir_accion = lambda *a: None
        e.pedir_forzado = lambda datos: self.fail("no debe abrir el diálogo sin destinos")
        h = e.poner_etapa(QPointF(260, 60), inicial=True)
        e.renombrar(h, "H")
        e.nueva_variable("Q00", "output")
        self.assertIsNone(e.poner_accion(h, {"tipo": "continua", "variable": "Q00"}))
        aid_etapa = e.ed.model["actions"][0]["id"]
        aid_suelta = e.poner_accion_suelta(QPointF(500, 220))
        did_suelta = e.poner_orden_ficha(QPointF(500, 360))
        did_unida = e.poner_orden_ficha(centro(e.M, h))

        self.assertEqual(e._destinos_forzado(h), [])
        self.assertEqual(e._destinos_forzado(None), [])
        self.assertNotIn("Forzar un parcial…", dict(e.menu(centro(e.M, h))))

        antes, n = self.estado(e), len(e.ed.undo_stack)
        for lanzar in (
            lambda: e.forzar(h),
            lambda: e.accion_a_orden(aid_etapa),
            lambda: e.accion_a_orden(aid_suelta),
            lambda: e.configurar_orden(did_suelta),
            lambda: e.configurar_orden(did_unida),
        ):
            e.parpadeo.parar()
            self.assertIsNone(lanzar())
            self.assertEqual((self.estado(e), len(e.ed.undo_stack)), (antes, n))
            self.assertEqual((e.mensaje, e.mensaje_info), (MSG_SIN_DESTINO, False))
        e.parpadeo.parar()

    def test_con_principal_y_g1_dialogo_ofrece_g1_y_no_g(self):
        w, e, h, g1, b = self._con_principal_y_g1()
        did = e.poner_orden_ficha(QPointF(500, 520))

        for sid in (h, None):
            datos = e._datos_forzado(sid)
            self.assertEqual(datos["destinos"], [(g1, "G1")])
            dlg = DialogoForzado(w, datos)
            self.addCleanup(dlg.close)
            items = [(dlg.destino.itemData(i), dlg.destino.itemText(i)) for i in range(dlg.destino.count())]
            self.assertEqual(items, [(g1, "G1")])
            self.assertNotIn("g", [pid for pid, _ in items])

        self.assertEqual(e._destinos_forzado(b), [])
        self.assertNotIn("Forzar un parcial…", dict(e.menu(centro(e.M, b))))
        self.assertIsNone(e.forzar(b))
        self.assertEqual((e.mensaje, e.mensaje_info), (MSG_SIN_DESTINO, False))
        self.assertTrue(e.es_orden_suelta(did))
        e.parpadeo.parar()

    def test_unir_orden_suelta_a_etapa_de_su_destino_vacia_destino_dibuja_interrogacion_y_deshace(self):
        for modo in ("unir", "pegar", "forma_vacia"):
            with self.subTest(modo=modo):
                w, e, h, g1, b = self._con_principal_y_g1()
                did = e.poner_orden_ficha(QPointF(500, 520))
                if modo == "forma_vacia":
                    e.pedir_forzado = lambda datos: {"destino": g1, "forma": "empty", "etapas": []}
                    esperado = "G?{ }"
                else:
                    e.pedir_forzado = lambda datos: {"destino": g1, "forma": "explicit", "etapas": [b]}
                    esperado = "G?{?}"
                self.assertEqual(e.configurar_orden(did), did)
                if modo == "pegar":
                    e.nueva_variable("Q00", "output")
                    self.assertIsNone(e.poner_accion(b, {"tipo": "continua", "variable": "Q00"}))
                    aid = e.ed.model["actions"][0]["id"]
                antes, n = self.estado(e), len(e.ed.undo_stack)

                if modo == "pegar":
                    e.pegar([did], aid)
                else:
                    self.unir(e, did, "izq", b, "arriba")

                QApplication.processEvents()
                borrador = e._borrador(did)
                self.assertEqual(e.ed.model["forces"], [])
                self.assertEqual(borrador.get("etapa"), b)
                self.assertNotIn("destino", borrador)
                self.assertNotIn("etapas", borrador)
                self.assertIn(esperado, self._textos(w))
                self.assertEqual((e.mensaje, e.mensaje_info), (MSG_ORDEN_DESTINO_VACIADO, True))
                self.assertEqual(w.statusBar().currentMessage(), MSG_ORDEN_DESTINO_VACIADO)
                self.assertEqual(len(e.ed.undo_stack), n + 1)

                w.a_deshacer.trigger()
                QApplication.processEvents()
                self.assertEqual(self.estado(e), antes)
                restaurado = e._borrador(did)
                self.assertEqual(restaurado.get("destino"), g1)
                self.assertNotIn("etapa", restaurado)
                if modo != "forma_vacia":
                    self.assertEqual(restaurado.get("etapas"), [b])

    def test_unir_orden_suelta_antigua_hacia_g_vacia_destino(self):
        w, e, h, g1, b = self._con_principal_y_g1()
        did = e.ed.add_draft_action((500, 520), {"tipo": "forzado", "destino": "g", "forma": "explicit", "etapas": [h]})
        e.cambia()
        antes, n = self.estado(e), len(e.ed.undo_stack)
        self.unir(e, did, "izq", b, "arriba")
        borrador = e._borrador(did)
        self.assertEqual(e.ed.model["forces"], [])
        self.assertEqual(borrador.get("etapa"), b)
        self.assertNotIn("destino", borrador)
        self.assertNotIn("etapas", borrador)
        self.assertIn("G?{?}", self._textos(w))
        self.assertEqual((e.mensaje, e.mensaje_info), (MSG_ORDEN_DESTINO_VACIADO, True))
        self.assertEqual(len(e.ed.undo_stack), n + 1)
        w.a_deshacer.trigger()
        self.assertEqual(self.estado(e), antes)

    def test_abrir_proyecto_antiguo_con_orden_hacia_g_la_conserva_y_comprueba_validador(self):
        w, e, h, g1, b = self._con_principal_y_g1()
        fid = e.ed.add_force(b, "g", "explicit", [h])
        orden_original = copy.deepcopy(e.ed.get(fid))
        destino = Path(self.tmp.name) / "orden_hacia_g"
        e.guardar(destino)

        op = open_model(destino)
        abierto = Edicion.desde(
            op.doc,
            layout_from_presentation(op.presentations[0]),
            op.title,
            presentacion=op.presentations[0],
        )
        self.assertEqual(abierto.ed.model["forces"], [orden_original])

        res = validate_model(abierto.ed.model)
        self.assertTrue(res.can_simulate)
        self.assertEqual(res.diagnostics, [])

        abierto.pedir_forzado = lambda datos: self.fail("sin otros destinos no debe abrir el diálogo")
        self.assertIsNone(abierto.editar_orden(fid))
        self.assertEqual((abierto.mensaje, abierto.mensaje_info), (MSG_SIN_DESTINO, False))
        self.assertEqual(abierto.ed.model["forces"], [orden_original])
        abierto.parpadeo.parar()

        # Si se añade una orden de «g» a G1, el núcleo rechaza el ciclo y validate_model lo marca como D-JERARQUIA-CICLO
        abierto.pedir_forzado = lambda datos: {"destino": g1, "forma": "empty", "etapas": []}
        self.assertIsNone(abierto.forzar(h))
        self.assertIn("ciclo", abierto.mensaje)
        abierto.parpadeo.parar()
        doc_ciclo = copy.deepcopy(abierto.ed.model)
        doc_ciclo["forces"].append({"id": "f-ciclo", "sourceStepRef": h, "targetPartialRef": g1, "targetKind": "empty"})
        ciclo = validate_model(doc_ciclo)
        self.assertFalse(ciclo.can_simulate)
        self.assertIn("D-JERARQUIA-CICLO", [d.code for d in ciclo.diagnostics])


if __name__ == "__main__":
    unittest.main()
