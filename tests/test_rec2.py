"""REC2: creación y separación de recintos desde el editor de escritorio."""
import unittest
from pathlib import Path
from unittest.mock import patch

from grafcet.model import validate_model
from test_editor_cadenas import BaseQt, QT, centro

if QT:
    from PySide6.QtCore import QPointF
    from escritorio.diagrama import cajas_parciales


@unittest.skipUnless(QT, "PySide6 no está instalado")
class Recintos(BaseQt):
    def partes(self, e):
        return {p["id"]: p for p in e.ed.model["partials"]}

    def recinto(self, e, sid, nombre="G1"):
        recintos = [r for r in e.ed.model["hierarchy"]["enclosures"] if r["ownerStepRef"] == sid]
        self.assertEqual(len(recintos), 1)
        rec = recintos[0]
        self.assertEqual(self.partes(e)[rec["partialRef"]]["label"], nombre)
        return rec

    def comprobar_vacio(self, e, sid, nombre="G1"):
        rec = self.recinto(e, sid, nombre)
        rid = rec["partialRef"]
        parte = self.partes(e)[rid]
        self.assertEqual((parte["stepRefs"], parte["transitionRefs"], rec["activationRefs"]), ([], [], []))
        self.assertIn(rid, cajas_parciales(e.M))
        return rid

    def guardar_y_abrir(self, e, nombre):
        estado = self.estado(e)
        destino = Path(self.tmp.name) / f"{nombre}.gcnet"

        def fallo_dialogo(_ventana, _titulo, texto):
            self.fail(texto)

        with (patch("escritorio.archivos.QMessageBox.warning", side_effect=fallo_dialogo),
              patch("escritorio.ventana.archivos.avisar", side_effect=fallo_dialogo)):
            self.w.guardar_en(destino)
            self.assertTrue(self.w.abrir_ruta(destino))
        abierto = self.w.edicion
        self.assertEqual(self.estado(abierto), estado)
        return abierto

    def deshacer_y_rehacer(self, e, antes, n):
        despues = self.estado(e)
        self.assertEqual(len(e.ed.undo_stack), n + 1)
        self.w.a_deshacer.trigger()
        self.assertEqual(self.estado(e), antes)
        self.w.a_rehacer.trigger()
        self.assertEqual(self.estado(e), despues)

    def test_paleta_crea_encapsulante_y_recinto_en_un_solo_paso(self):
        w, e = self.vacio()
        antes, n = self.estado(e), len(e.ed.undo_stack)
        with patch.object(e, "pedir_texto", side_effect=AssertionError("El primer recinto es automático")):
            self.soltar_ficha("encapsulante", QPointF(260, 100))
        sid = e.sel[0]
        self.assertEqual(e.ed.get(sid)["kind"], "enclosing")
        self.comprobar_vacio(e, sid)
        self.assertIn("con su recinto G1", w.statusBar().currentMessage())
        self.deshacer_y_rehacer(e, antes, n)
        self.comprobar_vacio(self.guardar_y_abrir(e, "paleta"), sid)

    def test_convertir_etapa_y_anadir_segundo_recinto_desde_el_menu(self):
        w, e = self.vacio()
        sid = e.poner_etapa(QPointF(260, 100))
        sitio = e._sitio_recinto(sid)
        antes, n = self.estado(e), len(e.ed.undo_stack)
        tipo = dict(e.menu(centro(e.M, sid)))["Tipo de etapa"]
        with patch.object(e, "pedir_texto", side_effect=AssertionError("El primer recinto es automático")):
            next(funcion for nombre, funcion, *_ in tipo if nombre == "Encapsulante")()
        rid = self.comprobar_vacio(e, sid)
        self.assertEqual(self.pos(e)[rid], sitio)
        self.assertIn("con su recinto G1", w.statusBar().currentMessage())
        self.deshacer_y_rehacer(e, antes, n)
        e = self.guardar_y_abrir(e, "convertida")

        antes, n = self.estado(e), len(e.ed.undo_stack)
        with patch.object(e, "pedir_texto", return_value="Segundo") as pedir:
            dict(e.menu(centro(e.M, sid)))["Añadir recinto…"]()
        self.assertEqual(pedir.call_args.args[-1], "G2")
        parciales = self.partes(e)
        self.assertEqual({parciales[r["partialRef"]]["label"] for r in e.ed.model["hierarchy"]["enclosures"]},
                         {"G1", "Segundo"})
        self.deshacer_y_rehacer(e, antes, n)
        self.guardar_y_abrir(e, "segundo")

    def test_macroetapa_convertida_recibe_el_primer_nombre_libre(self):
        _, e = self.vacio()
        e.poner_parcial(QPointF(950, 420))
        sid = e.poner_macro(QPointF(260, 100))
        antes, n = self.estado(e), len(e.ed.undo_stack)
        e.cambiar_tipo_etapa(sid, "enclosing")
        self.comprobar_vacio(e, sid, "G2")
        self.assertEqual(e.ed.model["hierarchy"]["expansions"], [])
        self.deshacer_y_rehacer(e, antes, n)
        self.comprobar_vacio(self.guardar_y_abrir(e, "desde-macro"), sid, "G2")

    def test_volver_a_ordinaria_borra_el_recinto_vacio(self):
        w, e = self.vacio()
        sid = e.poner_etapa(QPointF(260, 100), tipo="enclosing")
        rid = self.comprobar_vacio(e, sid)
        antes, n = self.estado(e), len(e.ed.undo_stack)
        with patch.object(e, "pedir_texto", side_effect=AssertionError("El borrado es automático")):
            e.cambiar_tipo_etapa(sid, "ordinary")
        self.assertEqual(e.ed.get(sid)["kind"], "ordinary")
        self.assertNotIn(rid, self.partes(e))
        self.assertNotIn(rid, self.pos(e))
        self.assertIn("su recinto vacío G1 se borró", w.statusBar().currentMessage())
        self.deshacer_y_rehacer(e, antes, n)
        self.assertNotIn(rid, self.partes(self.guardar_y_abrir(e, "vacio-borrado")))

    def test_separar_recinto_con_contenido_conserva_posicion_y_forzado(self):
        for tipo in ("ordinary", "macro"):
            with self.subTest(tipo=tipo):
                w, e = self.vacio()
                sid = e.poner_etapa(QPointF(260, 100), tipo="enclosing")
                origen = e.poner_etapa(QPointF(260, 490), inicial=True)
                rid = self.comprobar_vacio(e, sid)
                c = cajas_parciales(e.M)[rid]
                a = e.poner_etapa(QPointF((c["x0"] + c["x1"]) / 2, (c["y0"] + c["y1"]) / 2))
                b = e.anadir_debajo()
                e.enlace_activacion(a, True)
                fid = e.ed.add_force(origen, rid, "explicit", [a])
                orden = e.ed.get(fid)
                e.cambia()
                posicion = self.pos(e)
                marco = cajas_parciales(e.M)[rid]
                antes, n = self.estado(e), len(e.ed.undo_stack)

                e.cambiar_tipo_etapa(sid, tipo)
                self.assertEqual(e.ed.partial_roles()[rid]["kind"], "root")
                parte = self.partes(e)[rid]
                self.assertNotIn("ownerRef", parte)
                self.assertEqual((parte["label"], parte["stepRefs"]), ("G1", [a, b]))
                parte_antes = next(p for p in antes[0]["partials"] if p["id"] == rid)
                self.assertEqual(parte["transitionRefs"], parte_antes["transitionRefs"])
                self.assertEqual(e.ed.model["hierarchy"]["enclosures"], [])
                self.assertEqual(e.ed.get(fid), orden)
                for ident in (rid, a, b, *parte["transitionRefs"]):
                    self.assertEqual(self.pos(e)[ident], posicion[ident])
                self.assertEqual(cajas_parciales(e.M)[rid], marco)
                self.assertEqual(next(p["kind"] for p in e.M["partials"] if p["id"] == rid), "partial")
                self.assertIn("el recinto G1 queda como grafcet parcial suelto", w.statusBar().currentMessage())
                despues = self.estado(e)
                self.assertEqual(len(e.ed.undo_stack), n + 1)
                w.a_deshacer.trigger()
                self.assertEqual(self.estado(e), antes)
                self.assertEqual(self.recinto(e, sid)["activationRefs"], [a])
                w.a_rehacer.trigger()
                self.assertEqual(self.estado(e), despues)
                abierto = self.guardar_y_abrir(e, tipo)
                self.assertEqual(abierto.ed.partial_roles()[rid]["kind"], "root")

    def test_recinto_con_solo_una_transicion_conserva_su_marco(self):
        _, e = self.vacio()
        sid = e.poner_etapa(QPointF(260, 100), tipo="enclosing")
        rid = self.comprobar_vacio(e, sid)
        x, y = self.pos(e)[rid]
        tid, _ = e.ed.add_transition(rid, "", at=(x + 80, y + 60))
        e.cambia()
        marco = cajas_parciales(e.M)[rid]
        e.cambiar_tipo_etapa(sid, "ordinary")
        self.assertEqual(self.partes(e)[rid]["transitionRefs"], [tid])
        self.assertEqual(cajas_parciales(e.M)[rid], marco)
        e = self.guardar_y_abrir(e, "solo-transicion")
        self.assertEqual(cajas_parciales(e.M)[rid], marco)

    def test_paleta_con_enlace_automatico_conserva_el_aviso_y_un_solo_deshacer(self):
        w, e = self.vacio()
        tid = e.poner_transicion(QPointF(260, 140))
        antes, n = self.estado(e), len(e.ed.undo_stack)
        self.soltar_ficha("encapsulante", QPointF(260, 180))
        sid = e.sel[0]
        self.assertEqual(e.ed.get(tid)["postRefs"], [sid])
        self.comprobar_vacio(e, sid)
        self.assertIn("con su recinto G1", w.statusBar().currentMessage())
        self.deshacer_y_rehacer(e, antes, n)

    def test_encapsulante_inicial_tiene_el_mismo_error_que_con_recinto_manual(self):
        _, e = self.vacio()
        sid = e.poner_etapa(QPointF(260, 100), inicial=True)
        e.ed.set_step_kind(sid, "enclosing")
        self.assertFalse(validate_model(e.ed.model).diagnostics)
        e.cambia()
        e.anadir_recinto(sid)

        def diagnosticos():
            return [(d.code, d.message, d.blocks_start) for d in validate_model(e.ed.model).diagnostics]

        manual = diagnosticos()
        self.assertEqual([(codigo, bloquea) for codigo, _, bloquea in manual], [("D-JERARQUIA-INICIAL", True)])
        e.deshacer()
        e.deshacer()
        e.cambiar_tipo_etapa(sid, "enclosing")
        self.assertEqual(diagnosticos(), manual)
        self.comprobar_vacio(self.guardar_y_abrir(e, "inicial"), sid)
