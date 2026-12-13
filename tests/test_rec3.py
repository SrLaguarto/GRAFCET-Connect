"""REC3: borrado de encapsulantes desde el editor de escritorio."""
from pathlib import Path
import unittest
from unittest.mock import patch

from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import QPointF
    from escritorio.diagrama import cajas_parciales


@unittest.skipUnless(QT, "PySide6 no está instalado")
class BorradoEncapsulantes(BaseQt):
    def recinto(self, e):
        sid = e.poner_etapa(QPointF(260, 100), tipo="enclosing")
        rec = next(r for r in e.ed.model["hierarchy"]["enclosures"] if r["ownerStepRef"] == sid)
        return sid, rec["id"], rec["partialRef"]

    def poner_etapa_en(self, e, parcial):
        caja = cajas_parciales(e.M)[parcial]
        centro = QPointF((caja["x0"] + caja["x1"]) / 2, (caja["y0"] + caja["y1"]) / 2)
        return e.poner_etapa(centro)

    def comprobar_guardado(self, e):
        antes = self.estado(e)
        destino = Path(self.tmp.name) / "rec3.gcnet"

        def fallo_dialogo(_ventana, _titulo, texto):
            self.fail(texto)

        with (patch("escritorio.archivos.QMessageBox.warning", side_effect=fallo_dialogo),
              patch("escritorio.ventana.archivos.avisar", side_effect=fallo_dialogo)):
            self.w.guardar_en(destino)
            self.assertTrue(self.w.abrir_ruta(destino))
        self.assertEqual(self.estado(self.w.edicion), antes)

    def test_SREC301_borrar_encapsulante_borra_su_recinto_vacio(self):
        """REQ-EDT-05: el borrado incluye el marco que pierde su encapsulante y está vacío."""
        w, e = self.vacio()
        sid, eid, pid = self.recinto(e)
        self.assertEqual(set(e.ed.plan_delete([sid])["elements"]), {sid, eid, pid})
        e.seleccionar([sid])
        w.a_borrar.trigger()
        self.assertEqual(e.ed.model["steps"], [])
        self.assertEqual(e.ed.model["hierarchy"]["enclosures"], [])
        self.assertNotIn(pid, self.pos(e))
        self.assertNotIn(pid, cajas_parciales(e.M))
        self.comprobar_guardado(e)

    def test_SREC302_borrar_conserva_etapa_accion_y_posiciones(self):
        """REQ-EDT-05: el marco pasa a parcial suelto y se quita el enlace de activación."""
        w, e = self.vacio()
        sid, eid, pid = self.recinto(e)
        etapa = self.poner_etapa_en(e, pid)
        e.enlace_activacion(etapa, True)
        salida = e.ed.add_variable("luz", "output", {"kind": "bool"})
        accion = e.ed.add_continuous_action(etapa, salida)
        e.cambia()
        paso, orden = e.ed.get(etapa), e.ed.get(accion)
        posiciones = {i: self.pos(e)[i] for i in (pid, etapa)}
        marco = cajas_parciales(e.M)[pid]

        plan = e.ed.plan_delete([sid])
        self.assertEqual(plan["elements"], [sid])
        self.assertEqual(plan["detachedEnclosures"], [eid])
        self.assertEqual(plan["affectedHierarchy"], [])
        e.seleccionar([sid])
        w.a_borrar.trigger()

        parte = e.ed.get(pid)
        self.assertEqual((parte["label"], parte["stepRefs"]), ("G1", [etapa]))
        self.assertNotIn("ownerRef", parte)
        self.assertEqual(e.ed.partial_roles()[pid]["kind"], "root")
        self.assertEqual(e.ed.model["hierarchy"]["enclosures"], [])
        self.assertEqual((e.ed.get(etapa), e.ed.get(accion)), (paso, orden))
        self.assertEqual({i: self.pos(e)[i] for i in posiciones}, posiciones)
        self.assertEqual(cajas_parciales(e.M)[pid], marco)
        self.assertFalse(next(s for s in e.M["steps"] if s["id"] == etapa).get("activation"))
        self.assertIn("recinto G1 queda como grafcet parcial suelto", w.statusBar().currentMessage())
        self.assertNotIn("También se eliminó", w.statusBar().currentMessage())
        self.comprobar_guardado(e)

    def test_SREC303_cortar_con_un_recinto_vacio_y_otro_con_contenido(self):
        """REQ-EDT-05: Cortar aplica el mismo borrado y conserva su aviso."""
        w, e = self.vacio()
        sid, _, lleno = self.recinto(e)
        etapa = self.poner_etapa_en(e, lleno)
        vacio = e.anadir_recinto(sid)
        e.seleccionar([sid])
        self.assertTrue(w.a_cortar.isEnabled())
        w.a_cortar.trigger()
        self.assertEqual([s["id"] for s in e.ed.model["steps"]], [etapa])
        self.assertEqual(e.ed.partial_roles()[lleno]["kind"], "root")
        self.assertNotIn(vacio, e.ed.partial_roles())
        aviso = w.statusBar().currentMessage()
        self.assertIn("recinto G1 queda como grafcet parcial suelto", aviso)
        self.assertIn("recinto G2", aviso)
        self.comprobar_guardado(e)

    def test_SREC304_borrar_encapsulante_y_recinto_seleccionados(self):
        """REQ-EDT-05: seleccionar el recinto o su parcial mantiene el borrado íntegro."""
        for por_parcial in (False, True):
            with self.subTest(por_parcial=por_parcial):
                w, e = self.vacio()
                sid, eid, pid = self.recinto(e)
                etapa = self.poner_etapa_en(e, pid)
                seleccion = [sid, pid if por_parcial else eid]
                plan = e.ed.plan_delete(seleccion)
                self.assertEqual(set(plan["elements"]), {sid, pid, eid, etapa})
                self.assertEqual(plan["detachedEnclosures"], [])
                e.seleccionar(seleccion)
                w.a_borrar.trigger()
                self.assertEqual(e.ed.model["steps"], [])
                self.assertEqual(e.ed.model["hierarchy"]["enclosures"], [])
                self.assertNotIn(pid, e.ed.partial_roles())
                self.comprobar_guardado(e)

    def test_SREC305_borrar_conserva_la_orden_entrante(self):
        """REQ-EDT-05: la orden entrante retiene destino y etapas y la saliente desaparece con su origen."""
        w, e = self.vacio()
        sid, _, pid = self.recinto(e)
        etapa = self.poner_etapa_en(e, pid)
        origen = e.poner_etapa(QPointF(260, 420), inicial=True)
        entrante = e.ed.add_force(origen, pid, "explicit", [etapa])
        destino = e.ed.add_partial("Destino")
        e.ed.add_force(sid, destino, "empty")
        orden = e.ed.get(entrante)
        e.cambia()

        e.seleccionar([sid])
        w.a_borrar.trigger()
        self.assertEqual(e.ed.model["forces"], [orden])
        self.assertEqual(e.ed.partial_roles()[pid]["kind"], "root")
        self.comprobar_guardado(e)

    def test_SREC306_deshacer_restablece_recinto_y_marcas_en_un_paso(self):
        """REQ-EDT-05: Ctrl+Z restaura el modelo y la presentación en una sola operación."""
        w, e = self.vacio()
        sid, eid, pid = self.recinto(e)
        etapa = self.poner_etapa_en(e, pid)
        e.enlace_activacion(etapa, True)
        antes, historial = self.estado(e), len(e.ed.undo_stack)

        e.seleccionar([sid])
        w.a_borrar.trigger()
        self.assertEqual(len(e.ed.undo_stack), historial + 1)
        w.a_deshacer.trigger()
        self.assertEqual(self.estado(e), antes)
        self.assertEqual(e.ed.get(eid)["activationRefs"], [etapa])
        self.comprobar_guardado(e)
