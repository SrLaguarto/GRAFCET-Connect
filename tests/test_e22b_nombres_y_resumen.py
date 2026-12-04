"""Pruebas E22b: nombres de señales al día sin «Traer E/S» y resumen no modal tras «Traer E/S»."""
import os
from pathlib import Path
import sys
import threading
import time
import unittest

os.environ.setdefault("GRAFCONNECT_SIN_SIMULADOR_REAL", "1")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from conexion.uniones import Union
from escritorio.refresco_nombres_directo import INTERVALO_CATALOGO_MS
from escritorio.traer_dialogo import DialogoTraer
from servidor_directo_falso import ServidorDirecto, senal
from test_editor_cadenas import BaseQt


class NombresYResumenE22b(BaseQt):
    def esperar(self, condicion, ventana, limite_s=4.0):
        limite = time.monotonic() + limite_s
        while not condicion():
            QApplication.processEvents()
            if time.monotonic() > limite:
                self.fail(
                    (
                        ventana.modbus.estado,
                        ventana.modbus.mensaje,
                        [(u.variable, u.id, u.nombre, u.motivo) for u in ventana.panel_es.config.uniones],
                    )
                )
            time.sleep(0.005)

    def _preparar_ventana_directa(self, senales):
        servidor = ServidorDirecto(senales)
        self.addCleanup(servidor.cerrar)
        w, e = self.vacio()
        self.addCleanup(w.modbus.cerrar)
        self.addCleanup(w.hide)
        v_in = e.ed.add_variable("Sensor_cinta", "input", {"kind": "bool"})
        v_out = e.ed.add_variable("Motor_cinta", "output", {"kind": "bool"})
        s0 = e.ed.add_step("g", "0", True, at=(100, 80))
        s1 = e.ed.add_step("g", "1", False, at=(100, 180))
        e.ed.add_transition("g", "Sensor_cinta", pre=[s0], post=[s1])
        e.ed.add_continuous_action(s1, v_out, "true")
        e.cambia()
        w.mostrar_es()
        w.show()
        QApplication.processEvents()
        panel = w.panel_es
        panel.directa.selector.setCurrentIndex(1)
        panel.directa.host.setText("127.0.0.1")
        panel.directa.puerto.setValue(servidor.puerto)
        panel.config.uniones = [
            Union(v_in, senales[0]["id"], senales[0]["name"], "Bit", "input"),
            Union(v_out, senales[1]["id"], senales[1]["name"], "Bit", "output"),
        ]
        panel.directa.catalogo = list(servidor.senales)
        panel.directa.catalogo_leido = True
        panel.directa.aplicar()
        panel.directa.dibujar()
        return w, e, servidor, panel, (v_in, v_out)

    def test_E22b_2_renombrar_en_servidor_actualiza_solo_en_pausa_y_sin_repintar_si_no_cambia(self):
        senales = [
            senal("s1", "Sensor viejo", papel="Input", valor=False),
            senal("q1", "Motor cinta", papel="Output", valor=False),
        ]
        w, e, servidor, panel, (v_in, _) = self._preparar_ventana_directa(senales)
        self.assertEqual(INTERVALO_CATALOGO_MS, 2500)
        vigilante = panel.directa.refresco_nombres
        vigilante.establecer_intervalo(80)

        # Sin cambios en el servidor, no debe repintar al llegar el catálogo.
        rev_inicial = panel.directa.revision_dibujo
        antes_tags = sum(1 for p in servidor.peticiones if p[1] == "/api/tags")
        self.esperar(lambda: sum(1 for p in servidor.peticiones if p[1] == "/api/tags") > antes_tags, w)
        QApplication.processEvents()
        self.assertEqual(panel.directa.revision_dibujo, rev_inicial)

        # Con cambio de nombre (mismo id), actualiza unión y esquema sin tocar variables del GRAFCET.
        servidor.senales = [
            senal("s1", "Sensor renombrado", papel="Input", valor=False),
            senal("q1", "Motor cinta", papel="Output", valor=False),
            senal("extra", "Otra señal", papel="Input", valor=False),
        ]
        self.esperar(lambda: panel.config.uniones[0].nombre == "Sensor renombrado", w)
        self.assertEqual(panel.directa.dibujo.terminales["s1"].canal.text(), "Sensor renombrado")
        self.assertNotIn("extra", panel.directa.dibujo.terminales)
        self.assertEqual(next(v for v in e.ed.model["variables"] if v["id"] == v_in)["name"], "Sensor_cinta")
        self.assertIsNone(QApplication.activeModalWidget())

        # Conectado en Pausa también actualiza sin revertir en el refresco de 100 ms.
        w._conectar_modbus()
        self.esperar(lambda: w.modbus.estado == "conectado", w)
        servidor.senales = [
            senal("s1", "Sensor conectado nuevo", papel="Input", valor=False),
            senal("q1", "Motor cinta", papel="Output", valor=False),
        ]
        self.esperar(lambda: panel.config.uniones[0].nombre == "Sensor conectado nuevo", w)
        t_fin = time.monotonic() + 0.25
        while time.monotonic() < t_fin:
            QApplication.processEvents()
            time.sleep(0.01)
        self.assertEqual(panel.config.uniones[0].nombre, "Sensor conectado nuevo")
        self.assertEqual(panel.directa.dibujo.terminales["s1"].canal.text(), "Sensor conectado nuevo")

    def test_E22b_2_no_pide_catalogo_en_play_con_pestana_oculta_minimizada_ni_con_emergente(self):
        senales = [
            senal("s1", "Sensor 1", papel="Input", valor=False),
            senal("q1", "Motor 1", papel="Output", valor=False),
        ]
        w, e, servidor, panel, _ = self._preparar_ventana_directa(senales)
        vigilante = panel.directa.refresco_nombres
        vigilante.establecer_intervalo(60)

        def contar_tags():
            return sum(1 for p in servidor.peticiones if p[1] == "/api/tags")

        def comprobar_sin_peticiones(duracion_s=0.22):
            base = contar_tags()
            limite = time.monotonic() + duracion_s
            while time.monotonic() < limite:
                QApplication.processEvents()
                time.sleep(0.01)
            self.assertEqual(contar_tags(), base)

        # 1) Pestaña oculta (en GRAFCET)
        w._mostrar_pagina(False)
        QApplication.processEvents()
        self.assertFalse(vigilante.puede_releer())
        comprobar_sin_peticiones()

        # 2) En Play (incluso aunque se muestre E/S)
        w.a_ejecutar.setChecked(True)
        QApplication.processEvents()
        w.mostrar_es()
        QApplication.processEvents()
        self.assertFalse(vigilante.puede_releer())
        comprobar_sin_peticiones()
        w.a_ejecutar.setChecked(False)
        QApplication.processEvents()

        # 3) Con una ventana emergente abierta (Traer E/S)
        dialogo = DialogoTraer(panel.directa)
        self.addCleanup(dialogo.reject)
        dialogo.show()
        self.esperar(lambda: dialogo.propuestas is not None, w)
        self.assertFalse(vigilante.puede_releer())
        comprobar_sin_peticiones()
        dialogo.reject()
        QApplication.processEvents()

        # 4) Ventana minimizada
        w.setWindowState(w.windowState() | Qt.WindowState.WindowMinimized)
        QApplication.processEvents()
        self.assertFalse(vigilante.puede_releer())
        comprobar_sin_peticiones()
        w.setWindowState(w.windowState() & ~Qt.WindowState.WindowMinimized)
        QApplication.processEvents()

    def test_E22b_2_una_sola_peticion_en_vuelo_y_fallo_silencioso(self):
        senales = [
            senal("s1", "Sensor 1", papel="Input", valor=False),
            senal("q1", "Motor 1", papel="Output", valor=False),
        ]
        w, e, servidor, panel, _ = self._preparar_ventana_directa(senales)
        vigilante = panel.directa.refresco_nombres
        vigilante.establecer_intervalo(60)

        # Simula servidor caído: no muestra avisos ni abre ventanas.
        puerto_cerrado = servidor.puerto
        servidor.cerrar()
        panel.directa.puerto.setValue(puerto_cerrado)
        panel.directa.aplicar()
        vigilante._tick()
        self.esperar(lambda: vigilante._futuro is None, w)
        self.assertIsNone(QApplication.activeModalWidget())
        self.assertFalse(panel.fila_estado.isVisible())

        # Con una petición lenta en vuelo, el siguiente tick no lanza otra en paralelo.
        evento_inicio = threading.Event()
        evento_fin = threading.Event()

        class _FuturoLento:
            def done(self):
                return evento_fin.is_set()

            def result(self):
                return list(senales)

        vigilante._futuro = _FuturoLento()
        self.assertFalse(vigilante.puede_releer())
        vigilante._tick()
        self.assertFalse(evento_inicio.is_set())
        evento_fin.set()
        vigilante._recoger()
        self.assertIsNone(vigilante._futuro)

    def test_E22b_3_sin_aviso_modal_al_terminar_traer_y_resumen_desaparece_solo(self):
        senales = [
            senal("s1", "Pulsador marcha", papel="Input", valor=False),
            senal("q1", "Motor principal", papel="Output", valor=False),
        ]
        servidor = ServidorDirecto(senales)
        self.addCleanup(servidor.cerrar)
        w, e = self.vacio()
        self.addCleanup(w.modbus.cerrar)
        self.addCleanup(w.hide)
        e.ed.add_step("g", "0", True, at=(100, 80))
        e.cambia()
        w.mostrar_es()
        w.show()
        panel = w.panel_es
        panel.directa.selector.setCurrentIndex(1)
        panel.directa.host.setText("127.0.0.1")
        panel.directa.puerto.setValue(servidor.puerto)

        dialogo = DialogoTraer(panel.directa)
        self.addCleanup(dialogo.reject)
        self.esperar(lambda: dialogo.propuestas is not None, w)
        dialogo.importar()

        self.assertIsNone(panel.directa.dialogo_resumen)
        self.assertIsNone(QApplication.activeModalWidget())
        self.assertTrue(panel.directa.resumen_escena.isVisibleTo(panel))
        self.assertIn("2 creadas", panel.directa.resumen_escena.etiqueta.text())
        self.assertIn("2 creadas", w.statusBar().currentMessage())

        # Simula el vencimiento automático del resumen temporal.
        panel.directa._reloj_resumen.stop()
        panel.directa._expirar_resumen()
        QApplication.processEvents()
        self.assertFalse(panel.directa.resumen_escena.isVisible())

    def test_E22b_3_avisos_importantes_siguen_visibles_sin_ventana_modal(self):
        senales = [
            senal("p1b", "Pusher 1 back", papel="Input", valor=True),
            senal("p1", "Pusher 1", papel="Output", valor=False),
            senal("p2b", "Pusher 2 back", papel="Input", valor=False),
        ]
        w, e, servidor, panel, (v_in, _) = self._preparar_ventana_directa(senales[:2])
        # Caso 1: reunión automática por nombre exacto (E28).
        servidor.senales = [
            senal("p1b_nuevo", "Pusher 1 back", papel="Input", valor=True),
            senal("p1", "Pusher 1", papel="Output", valor=False),
            senal("extra", "Sensor extra", papel="Input", valor=False),
        ]
        dialogo = DialogoTraer(panel.directa)
        self.addCleanup(dialogo.reject)
        self.esperar(lambda: dialogo.propuestas is not None, w)
        dialogo.importar()
        self.assertIsNone(panel.directa.dialogo_resumen)
        self.assertIsNone(QApplication.activeModalWidget())
        self.esperar(lambda: w.modbus.estado == "conectado", w)
        panel.directa._reloj_resumen.stop()
        panel.directa._expirar_resumen()
        QApplication.processEvents()
        self.assertTrue(panel.directa.resumen_escena.isVisibleTo(panel))
        self.assertIn("vuelto a unir", panel.directa.resumen_escena.etiqueta.text())
        self.assertIn("Pusher 1 back", panel.directa.resumen_escena.detalle.toPlainText())
        w._desconectar_modbus()
        self.esperar(lambda: w.modbus.estado == "desconectado", w)

        # Caso 2: caso D (señal exacta ocupada por una variable duplicada).
        w2, e2, servidor2, panel2, (v_in2, _) = self._preparar_ventana_directa(senales[:2])
        v_dup = e2.ed.add_variable("Sensor_dup", "input", {"kind": "bool"})
        e2.cambia()
        servidor2.senales = [
            senal("p1b_nuevo", "Pusher 1 back", papel="Input", valor=True),
            senal("p1", "Pusher 1", papel="Output", valor=False),
        ]
        panel2.config.uniones = [
            Union(v_in2, "p1b", "Pusher 1 back", "Bit", "input", "señal no encontrada"),
            Union(v_dup, "p1b_nuevo", "Pusher 1 back", "Bit", "input"),
            Union(panel2.config.uniones[1].variable, "p1", "Pusher 1", "Bit", "output"),
        ]
        panel2.directa.aplicar()
        dialogo2 = DialogoTraer(panel2.directa)
        self.addCleanup(dialogo2.reject)
        self.esperar(lambda: dialogo2.propuestas is not None, w2)
        dialogo2.importar()
        self.assertIsNone(panel2.directa.dialogo_resumen)
        self.assertIsNone(QApplication.activeModalWidget())
        panel2.directa._reloj_resumen.stop()
        panel2.directa._expirar_resumen()
        QApplication.processEvents()
        self.assertTrue(panel2.directa.resumen_escena.isVisibleTo(panel2))
        self.assertFalse(panel2.directa.resumen_escena.detalle.isHidden())
        self.assertIn("ya está unida", panel2.directa.resumen_escena.detalle.toPlainText())

    def test_E22c_relectura_nombres_no_revierte_union_pendiente(self):
        from conexion.configuracion import Configuracion
        from conexion.intercambio_directo import TransporteDirecto
        from escritorio.entradas_salidas import PanelES
        from helpers import M

        panel = PanelES()
        self.addCleanup(panel.deleteLater)
        doc = M().var("s1").var("q1", "output").step("0", True).doc
        u1 = Union("s1", "sig1", "Sensor 1", "Bit", "input")
        cfg = Configuracion(modo="directo", modelo=doc["id"], uniones=[u1])
        panel.cargar(doc, cfg)
        senales = {
            "sig1": {"id": "sig1", "name": "Sensor 1", "type": "Bit", "kind": "Input"},
            "sig2": {"id": "sig2", "name": "Actuador 1", "type": "Bit", "kind": "Output"},
        }
        cliente = TransporteDirecto(Configuracion(modo="directo", modelo=doc["id"], uniones=[u1]))
        cliente.senales = dict(senales)
        panel.directa.refrescar_catalogo(cliente)
        QApplication.processEvents()

        panel.directa.unir("q1", "sig2")
        self.assertIsNotNone(panel.directa._uniones_pendientes)
        self.assertTrue(
            panel.directa.aplicar_nombres_catalogo([
                {"id": "sig1", "name": "Sensor 1 renombrado", "type": "Bit", "kind": "Input"},
                {"id": "sig2", "name": "Actuador 1", "type": "Bit", "kind": "Output"},
            ])
        )
        self.assertEqual(len(panel.config.uniones), 2)
        self.assertIsNotNone(panel.directa._uniones_pendientes)

        cliente_viejo = TransporteDirecto(Configuracion(modo="directo", modelo=doc["id"], uniones=[u1]))
        cliente_viejo.senales = dict(senales)
        panel.directa.refrescar_catalogo(cliente_viejo)
        QApplication.processEvents()
        self.assertEqual(len(panel.config.uniones), 2)
        self.assertEqual(panel.config.uniones[0].nombre, "Sensor 1 renombrado")

        u1_renombrado = Union("s1", "sig1", "Sensor 1 renombrado", "Bit", "input")
        cliente_ok = TransporteDirecto(
            Configuracion(
                modo="directo",
                modelo=doc["id"],
                uniones=[u1_renombrado, Union("q1", "sig2", "Actuador 1", "Bit", "output")],
            )
        )
        cliente_ok.senales = dict(senales)
        panel.directa.refrescar_catalogo(cliente_ok)
        self.assertIsNone(panel.directa._uniones_pendientes)
        self.assertEqual(panel.config.uniones[0].nombre, "Sensor 1 renombrado")


if __name__ == "__main__":
    unittest.main()
