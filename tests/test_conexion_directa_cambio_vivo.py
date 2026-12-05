"""Reproducción y verificación E27: señal del simulador cambia de id o tipo con conexión viva."""
import os
from pathlib import Path
import sys
import time
import unittest
from unittest import mock

os.environ.setdefault("GRAFCONNECT_SIN_SIMULADOR_REAL", "1")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from PySide6.QtWidgets import QApplication
from conexion.uniones import Union
from servidor_directo_falso import ServidorDirecto, senal
from test_editor_cadenas import BaseQt


class CambioVivoDirecto(BaseQt):
    def _preparar_actuador(self, servidor):
        w, e = self.vacio()
        vid = e.ed.add_variable("X", "output", {"kind": "bool"})
        s0 = e.ed.add_step("g", "0", True, at=(100, 80))
        e.ed.add_continuous_action(s0, vid, "true")
        e.cambia()
        self.addCleanup(w.modbus.cerrar)
        self.addCleanup(w.hide)
        w.mostrar_es()
        w.show()
        panel = w.panel_es
        panel.directa.selector.setCurrentIndex(1)
        panel.directa.host.setText("127.0.0.1")
        panel.directa.puerto.setValue(servidor.puerto)
        panel.directa.catalogo = list(servidor.senales)
        panel.directa.catalogo_leido = True
        panel.directa.unir(vid, "x1")
        w._conectar_modbus()
        self.esperar(lambda: w.modbus.estado == "conectado", w)
        self.esperar(lambda: panel.directa.firma_catalogo is not None, w)
        return w, e, vid, panel

    def esperar(self, condicion, ventana, limite_s=4.0):
        limite = time.monotonic() + limite_s
        while not condicion():
            QApplication.processEvents()
            if time.monotonic() > limite:
                self.fail((ventana.modbus.estado, ventana.modbus.mensaje,
                           [(u.id, u.tipo, u.motivo) for u in ventana.panel_es.config.uniones]))
            time.sleep(0.005)

    def test_E27_misma_senal_nuevo_id_en_play_se_reune_y_sigue_moviendo_actuador(self):
        servidor = ServidorDirecto([senal("x1", "X", papel="Output")])
        self.addCleanup(servidor.cerrar)
        w, e, vid, panel = self._preparar_actuador(servidor)
        w.a_ejecutar.setChecked(True)
        self.esperar(lambda: servidor.senales[0]["value"] is True, w)

        # El simulador sustituye el cilindro por otro con el mismo nombre e id distinto.
        servidor.senales = [senal("x2", "X", papel="Output", valor=False)]
        self.esperar(
            lambda: panel.config.uniones[0].id == "x2" and servidor.senales[0]["value"] is True,
            w,
        )
        self.assertEqual(w.modbus.estado, "conectado")
        self.assertEqual(panel.config.uniones[0].motivo, "")
        self.assertIn("x2", panel.directa.dibujo.terminales)
        self.assertNotIn("x1", panel.directa.dibujo.terminales)

    def test_E27_cambio_de_tipo_marca_invalida_avisa_y_permite_reasignar(self):
        servidor = ServidorDirecto([senal("x1", "X", papel="Output")])
        self.addCleanup(servidor.cerrar)
        w, e, vid, panel = self._preparar_actuador(servidor)
        w.a_ejecutar.setChecked(True)
        self.esperar(lambda: servidor.senales[0]["value"] is True, w)

        # El simulador cambia la señal X a otro identificador y tipo Float (modo FAST / analógico).
        servidor.senales = [senal("x2", "X", tipo="Float", papel="Output", valor=0.0)]
        self.esperar(lambda: bool(panel.config.uniones[0].motivo), w)
        w.mostrar_es()
        QApplication.processEvents()
        union = panel.config.uniones[0]
        self.assertEqual(union.id, "x2")
        self.assertIn("tipo", union.motivo.lower())
        self.assertTrue(panel.directa.resumen_escena.isVisible())
        self.assertIn("incompatible", panel.directa.resumen_escena.etiqueta.text().lower())
        self.assertIn("tipo", panel.directa.resumen_escena.detalle.toPlainText().lower())
        self.assertIn("tipo", panel.directa.dibujo.terminales["x2"].toolTip().lower())
        # No escribe en silencio a la señal incompatible.
        self.assertEqual(servidor.senales[0]["value"], 0.0)
        # Reasignar la variable booleana incompatible avisa claramente en la pestaña E/S.
        self.assertFalse(panel.directa.dibujo.asignar(vid, "holding", "x2"))
        self.assertIn("no es compatible", panel.estado.text().lower())

        # Reasignar manualmente una variable compatible (decimal) a la señal actual funciona en vivo.
        w.a_ejecutar.setChecked(False)
        vid_num = e.ed.add_variable("X_num", "output", {"kind": "decimal", "scale": 1})
        s0 = e.ed.model["steps"][0]["id"]
        e.ed.add_stored_action(s0, vid_num, "activation", "2.5")
        e.cambia()
        self.assertTrue(e.ed.validate().can_simulate, e.ed.validate().diagnostics)
        self.esperar(lambda: any(v["id"] == vid_num for v in panel.variables), w)
        self.assertTrue(panel.directa.dibujo.asignar(vid_num, "holding", "x2"))
        self.esperar(lambda: any(u.variable == vid_num and u.id == "x2" and not u.motivo
                                 for u in panel.config.uniones), w)
        w.a_ejecutar.setChecked(True)
        self.esperar(lambda: servidor.senales[0]["value"] == 2.5, w)

    def test_E27_reasignar_y_traer_en_pausa_tras_cambio_de_id_sin_esperar_escritura(self):
        servidor = ServidorDirecto([senal("x1", "X", papel="Output")])
        self.addCleanup(servidor.cerrar)
        # Incluso antes de un refresco periódico (en Pausa, sin escribir salidas), reasignar o Traer E/S lo arregla.
        w, e, vid, panel = self._preparar_actuador(servidor)
        servidor.senales = [senal("x2", "X", papel="Output", valor=False)]

        # Reasignar a mano sobre la señal visible (aunque su catálogo local tuviera aún x1) resuelve contra el catálogo vivo.
        self.assertTrue(panel.directa.dibujo.asignar(vid, "coil", "x1"))
        self.esperar(lambda: panel.config.uniones[0].id == "x2" and not panel.config.uniones[0].motivo, w)
        w.a_ejecutar.setChecked(True)
        self.esperar(lambda: servidor.senales[0]["value"] is True, w)

    def test_E27_traer_es_en_vivo_actualiza_cambio_y_avisa_si_incompatible(self):
        from escritorio.traer_dialogo import DialogoTraer
        servidor = ServidorDirecto([senal("x1", "X", papel="Output")])
        self.addCleanup(servidor.cerrar)
        w, e, vid, panel = self._preparar_actuador(servidor)
        servidor.senales = [senal("x2", "X", papel="Output", valor=False)]
        dialogo = DialogoTraer(panel.directa)
        self.addCleanup(dialogo.reject)
        self.esperar(lambda: dialogo.propuestas is not None, w)
        dialogo.reject()
        self.esperar(lambda: panel.config.uniones[0].id == "x2" and not panel.config.uniones[0].motivo, w)
        w.a_ejecutar.setChecked(True)
        self.esperar(lambda: servidor.senales[0]["value"] is True, w)

        # Ahora el simulador cambia el tipo a Float y Traer E/S avisa en la fila ya traída.
        w.a_ejecutar.setChecked(False)
        servidor.senales = [senal("x3", "X", tipo="Float", papel="Output", valor=0.0)]
        dialogo2 = DialogoTraer(panel.directa)
        self.addCleanup(dialogo2.reject)
        self.esperar(lambda: dialogo2.propuestas is not None, w)
        self.assertIn("tipo", dialogo2.propuestas.filas[0].motivo.lower())
        dialogo2.reject()
        self.esperar(lambda: bool(panel.config.uniones[0].motivo), w)
        self.assertIn("tipo", panel.config.uniones[0].motivo.lower())

    def test_E31_escritura_omitida_en_respuesta_cuenta_como_escrita(self):
        from conexion.adaptador_directo import AdaptadorDirecto
        from conexion.configuracion import Configuracion
        from conexion.intercambio_directo import TransporteDirecto
        from helpers import M, session
        m = M().var("motor", "output").step("E0", True)
        m.cont("E0", "motor")
        config = Configuracion(host="127.0.0.1", puerto=7410, modo="directo")
        config.uniones = [Union("motor", "x1", "X", "Bit", "output")]
        t = TransporteDirecto(config)
        self.addCleanup(t.cerrar)
        a = AdaptadorDirecto(config, session(m.compile()))
        with mock.patch.object(t, "catalogo", return_value=[senal("x1", "X", papel="Output")]):
            t.preparar(a, m.doc)
        with mock.patch.object(t, "pedir", return_value=[]):
            res = t.escribir(a.salidas, {"motor": True})
        self.assertEqual(res, {"motor": True})
        self.assertEqual(t.ultimos, {"x1": True})
        self.assertEqual(config.uniones[0].motivo, "")
        self.assertFalse(t._catalogo_pendiente)
        self.assertEqual(t.avisos, [])

    def test_E31_a_salidas_booleanas_y_numericas_sin_perderse_y_apagado(self):
        servidor = ServidorDirecto([
            senal("i1", "Pasar", papel="Input", valor=False),
            senal("q1", "Bomba", papel="Output", valor=False),
            senal("q2", "Valvula", papel="Output", valor=False),
            senal("q3", "Consigna", tipo="Int", papel="Output", valor=0),
            senal("q4", "Velocidad", tipo="Float", papel="Output", valor=0.0),
        ])
        self.addCleanup(servidor.cerrar)
        w, e = self.vacio()
        v_in = e.ed.add_variable("Pasar", "input", {"kind": "bool"})
        v_b1 = e.ed.add_variable("Bomba", "output", {"kind": "bool"})
        v_b2 = e.ed.add_variable("Valvula", "output", {"kind": "bool"})
        v_int = e.ed.add_variable("Consigna", "output", {"kind": "int"})
        v_dec = e.ed.add_variable("Velocidad", "output", {"kind": "decimal", "scale": 1})
        s0 = e.ed.add_step("g", "0", True, at=(100, 80))
        s1 = e.ed.add_step("g", "1", False, at=(100, 200))
        t0, _ = e.ed.add_transition("g", "Pasar", pre=[s0], post=[s1], at=(100, 140))
        e.ed.add_continuous_action(s0, v_b1, "true")
        e.ed.add_stored_action(s0, v_int, "activation", "5")
        e.ed.add_stored_action(s0, v_dec, "activation", "1.5")
        e.ed.add_continuous_action(s1, v_b2, "true")
        e.ed.add_stored_action(s1, v_int, "activation", "12")
        e.ed.add_stored_action(s1, v_dec, "activation", "3.5")
        e.cambia()
        self.addCleanup(w.modbus.cerrar)
        self.addCleanup(w.hide)
        w.mostrar_es()
        w.show()
        panel = w.panel_es
        panel.directa.selector.setCurrentIndex(1)
        panel.directa.host.setText("127.0.0.1")
        panel.directa.puerto.setValue(servidor.puerto)
        panel.directa.catalogo = list(servidor.senales)
        panel.directa.catalogo_leido = True
        for vid, sid in ((v_in, "i1"), (v_b1, "q1"), (v_b2, "q2"), (v_int, "q3"), (v_dec, "q4")):
            panel.directa.unir(vid, sid)
        w._conectar_modbus()
        self.esperar(lambda: w.modbus.estado == "conectado", w)
        self.esperar(lambda: panel.directa.firma_catalogo is not None, w)
        desde = len(servidor.peticiones)

        w.a_ejecutar.setChecked(True)
        self.esperar(lambda: servidor.senales[1]["value"] is True and servidor.senales[3]["value"] == 5, w)
        fin = time.monotonic() + 1.1
        while time.monotonic() < fin:
            QApplication.processEvents()
            time.sleep(0.005)
        self.assertEqual(w.modbus.escritos.get(v_b1), True)
        self.assertEqual(panel.directa._valores_presentados["q1"][1], True)
        self.assertEqual(panel.directa._valores_presentados["q3"][1], 5)
        self.assertEqual(float(panel.directa._valores_presentados["q4"][1]), 1.5)

        servidor.senales[0]["value"] = True
        self.esperar(
            lambda: servidor.senales[1]["value"] is False and servidor.senales[2]["value"] is True
            and servidor.senales[3]["value"] == 12,
            w,
        )
        fin = time.monotonic() + 1.1
        while time.monotonic() < fin:
            QApplication.processEvents()
            time.sleep(0.005)
        self.assertEqual(w.modbus.escritos.get(v_b1), False)
        self.assertEqual(w.modbus.escritos.get(v_b2), True)
        self.assertEqual(panel.directa._valores_presentados["q1"][1], False)
        self.assertEqual(panel.directa._valores_presentados["q2"][1], True)
        self.assertEqual(panel.directa._valores_presentados["q3"][1], 12)
        self.assertEqual(float(panel.directa._valores_presentados["q4"][1]), 3.5)
        self.assertTrue(all(not u.motivo for u in panel.config.uniones))
        catalogos = [p for p in servidor.peticiones[desde:] if p[1] == "/api/tags"]
        self.assertEqual(catalogos, [])

    def test_E31_b_respuesta_con_senales_correctas_sigue_funcionando(self):
        from conexion.adaptador_directo import AdaptadorDirecto
        from conexion.configuracion import Configuracion
        from conexion.intercambio_directo import TransporteDirecto
        from helpers import M, session
        m = M().var("motor", "output").step("E0", True)
        m.cont("E0", "motor")
        config = Configuracion(host="127.0.0.1", puerto=7410, modo="directo")
        config.uniones = [Union("motor", "x1", "X", "Bit", "output")]
        t = TransporteDirecto(config)
        self.addCleanup(t.cerrar)
        a = AdaptadorDirecto(config, session(m.compile()))
        with mock.patch.object(t, "catalogo", return_value=[senal("x1", "X", papel="Output")]):
            t.preparar(a, m.doc)
        with mock.patch.object(t, "pedir", return_value=[{"id": "x1", "value": True}]):
            res = t.escribir(a.salidas, {"motor": True})
        self.assertEqual(res, {"motor": True})
        self.assertEqual(t.ultimos, {"x1": True})
        self.assertEqual(config.uniones[0].motivo, "")
        self.assertFalse(t._catalogo_pendiente)
        self.assertEqual(t.avisos, [])

    def test_E31_c_senal_que_desaparece_responde_error_y_corta_con_arreglar(self):
        servidor = ServidorDirecto([senal("x1", "X", papel="Output")])
        self.addCleanup(servidor.cerrar)
        w, e, vid, panel = self._preparar_actuador(servidor)
        w.a_ejecutar.setChecked(True)
        self.esperar(lambda: servidor.senales[0]["value"] is True, w)
        servidor.senales = []
        self.esperar(lambda: w.modbus.estado == "error" and panel.b_arreglar.isVisibleTo(panel), w)
        QApplication.processEvents()
        self.assertTrue(w.modbus.requiere_arreglar)
        self.assertEqual(panel.config.uniones[0].motivo, "señal no encontrada")
        self.assertTrue(panel.b_arreglar.isVisibleTo(panel))
        self.assertTrue(panel.b_arreglar.isEnabled())

    def test_E27b_sin_relectura_periodica_de_catalogo_en_ciclo_normal(self):
        servidor = ServidorDirecto([
            senal("i1", "E", papel="Input", valor=False),
            senal("x1", "X", papel="Output", valor=False),
        ])
        self.addCleanup(servidor.cerrar)
        w, e, vid_out, panel = self._preparar_actuador(servidor)
        vid_in = e.ed.add_variable("E", "input", {"kind": "bool"})
        e.cambia()
        self.esperar(lambda: any(v["id"] == vid_in for v in panel.variables), w)
        self.assertTrue(panel.directa.dibujo.asignar(vid_in, "discrete", "i1"))
        self.esperar(lambda: len(panel.config.uniones) == 2 and all(not u.motivo for u in panel.config.uniones), w)

        w.a_ejecutar.setChecked(True)
        self.esperar(lambda: servidor.senales[1]["value"] is True, w)
        desde = len(servidor.peticiones)
        fin = time.monotonic() + 2.2
        while time.monotonic() < fin:
            QApplication.processEvents()
            time.sleep(0.005)
        peticiones_ciclo = servidor.peticiones[desde:]
        lecturas = [p for p in peticiones_ciclo if p[0] == "GET" and p[1] == "/api/tag/values"]
        catalogos = [p for p in peticiones_ciclo if p[1] == "/api/tags"]
        self.assertGreater(len(lecturas), 10)
        self.assertEqual(catalogos, [])


if __name__ == "__main__":
    unittest.main()
