"""Pruebas E29: «Traer E/S» empieza por arreglar y emergentes de E/S y configuración como las del GRAFCET."""
import os
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch

os.environ.setdefault("GRAFCONNECT_SIN_SIMULADOR_REAL", "1")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from conexion.uniones import Union
from escritorio.entradas_salidas import DialogoConfiguracion, DialogoES
from escritorio.filtro_senales import ConfiguracionDirecta
from escritorio.otra_escena import DialogoOtraEscena
from escritorio.traer_dialogo import DialogoArreglar, DialogoTraer, TEXTO_EXPLICACION_ARREGLO
from servidor_directo_falso import ServidorDirecto, senal
from test_editor_cadenas import BaseQt


class FlujoYEmergentesE29(BaseQt):
    def esperar(self, condicion, ventana, limite_s=4.0):
        limite = time.monotonic() + limite_s
        while not condicion():
            QApplication.processEvents()
            if time.monotonic() > limite:
                self.fail((ventana.modbus.estado, ventana.modbus.mensaje))
            time.sleep(0.005)

    def _preparar_directo(self):
        senales_iniciales = [
            senal("p1b", "Pusher 1 back", papel="Input", valor=True),
            senal("p1f", "Pusher 1 front", papel="Input", valor=False),
            senal("p1", "Pusher 1", papel="Output", valor=False),
        ]
        servidor = ServidorDirecto(senales_iniciales)
        self.addCleanup(servidor.cerrar)
        w, e = self.vacio()
        self.addCleanup(w.modbus.cerrar)
        self.addCleanup(w.hide)
        v_p1b = e.ed.add_variable("Pusher_1_back", "input", {"kind": "bool"})
        v_p1f = e.ed.add_variable("Pusher_1_front", "input", {"kind": "bool"})
        v_p1 = e.ed.add_variable("Pusher_1", "output", {"kind": "bool"})
        s0 = e.ed.add_step("g", "0", True, at=(100, 80))
        s1 = e.ed.add_step("g", "1", False, at=(100, 180))
        e.ed.add_transition("g", "Pusher_1_back", pre=[s0], post=[s1])
        e.ed.add_transition("g", "Pusher_1_front", pre=[s1], post=[s0])
        e.ed.add_continuous_action(s1, v_p1, "true")
        e.cambia()
        w.resize(1366, 768)
        w.mostrar_es()
        w.show()
        QApplication.processEvents()
        panel = w.panel_es
        panel.directa.selector.setCurrentIndex(1)
        panel.directa.host.setText("127.0.0.1")
        panel.directa.puerto.setValue(servidor.puerto)
        panel.config.uniones = [
            Union(v_p1b, "p1b", "Pusher 1 back", "Bit", "input"),
            Union(v_p1f, "p1f", "Pusher 1 front", "Bit", "input"),
            Union(v_p1, "p1", "Pusher 1", "Bit", "output"),
        ]
        panel.directa.catalogo = list(servidor.senales)
        panel.directa.catalogo_leido = True
        panel.directa.aplicar()
        panel.directa.dibujar()
        return w, e, servidor, panel, (v_p1b, v_p1f, v_p1), s0

    def _comprobar_arrastre_por_borde(self, ventana_principal, emergente, zona_arrastre):
        QApplication.processEvents()
        self.assertTrue(bool(emergente.windowFlags() & Qt.WindowType.FramelessWindowHint))
        cliente = QRect(ventana_principal.mapToGlobal(QPoint()), ventana_principal.size())
        inicial = emergente.geometry()
        self.assertTrue(cliente.contains(inicial), (cliente, inicial))
        self.assertTrue(emergente.mask().isEmpty())

        punto = zona_arrastre.rect().center()
        delta_x = cliente.right() - emergente.frameGeometry().right() + emergente.width() // 2
        QTest.mousePress(zona_arrastre, Qt.MouseButton.LeftButton, pos=punto)
        QTest.mouseMove(zona_arrastre, punto + QPoint(delta_x, 0))
        QTest.mouseRelease(zona_arrastre, Qt.MouseButton.LeftButton, pos=punto + QPoint(delta_x, 0))
        QApplication.processEvents()

        despues = emergente.frameGeometry()
        self.assertGreater(despues.right(), cliente.right())
        self.assertEqual(despues.size(), inicial.size())
        self.assertFalse(emergente.mask().isEmpty())
        visible_global = emergente.mask().boundingRect().translated(emergente.pos())
        self.assertTrue(cliente.contains(visible_global), (cliente, visible_global))

        barra = emergente.cabecera
        barra_global = QRect(barra.mapToGlobal(QPoint()), barra.size())
        solape = cliente.intersected(barra_global)
        self.assertFalse(solape.isEmpty())
        self.assertGreaterEqual(solape.width(), min(120, barra.width() // 3) - 6)

    def test_E29_a_traer_con_uniones_perdidas_abre_en_arreglar_y_sigue_sin_duplicados(self):
        w, e, servidor, panel, (v_p1b, v_p1f, _), _ = self._preparar_directo()
        servidor.senales = [
            senal("p1b_fast", "Pusher 1 (Back Limit)", papel="Input"),
            senal("p1f_fast", "Pusher 1 (Front Limit)", papel="Input"),
            senal("p1", "Pusher 1", papel="Output"),
            senal("extra", "Sensor nuevo", papel="Input"),
        ]
        dialogo = DialogoTraer(panel.directa)
        self.addCleanup(dialogo.reject)
        dialogo.show()
        self.esperar(lambda: dialogo.en_paso_arreglo, w)

        self.assertEqual(dialogo.cabecera.etiqueta_subtitulo.text(), "Arreglar señales que han cambiado")
        self.assertEqual(dialogo.paso_arreglo.explicacion.text(), TEXTO_EXPLICACION_ARREGLO)
        self.assertEqual(dialogo.b_traer.text(), "Volver a unir y seguir")
        self.assertTrue(dialogo.b_traer.isEnabled())
        self.assertTrue(dialogo.b_saltar.isVisibleTo(dialogo))
        self.assertEqual(dialogo.b_saltar.text(), "Saltar")
        self.assertEqual(len(dialogo.paso_arreglo.propuesta.filas), 2)

        pila_antes = len(e.ed.undo_stack)
        vars_antes = len(e.ed.model["variables"])
        dialogo.b_traer.click()
        self.esperar(lambda: not dialogo.en_paso_arreglo and dialogo.propuestas is not None, w)

        self.assertEqual(len(e.ed.undo_stack), pila_antes + 1)
        self.assertEqual(len(e.ed.model["variables"]), vars_antes)
        self.assertTrue(dialogo.b_saltar.isHidden())
        self.assertTrue(dialogo.cabecera.etiqueta_subtitulo.isHidden())
        uniones = {u.variable: u for u in panel.config.uniones}
        self.assertEqual(uniones[v_p1b].id, "p1b_fast")
        self.assertEqual(uniones[v_p1f].id, "p1f_fast")

        # En el paso estándar, p1b_fast y p1f_fast aparecen como «ya traída» y no como nuevas.
        tabla_escena, filas = dialogo.tablas[0]
        for row, fila in enumerate(filas):
            if fila.senal["id"] in ("p1b_fast", "p1f_fast"):
                self.assertTrue(bool(fila.ya))
                self.assertFalse(fila.marcada)
                self.assertEqual(tabla_escena.item(row, 0).text(), "ya traída")
            if fila.senal["id"] == "extra":
                self.assertFalse(fila.ya)
                self.assertTrue(fila.marcada)

    def test_E29_a_traer_con_duda_y_saltar_sin_cambios(self):
        w, e, servidor, panel, (v_p1b, v_p1f, _), _ = self._preparar_directo()
        servidor.senales = [
            senal("x_a", "Sensor Alpha", papel="Input"),
            senal("x_b", "Sensor Beta", papel="Input"),
            senal("p1", "Pusher 1", papel="Output"),
        ]
        # 1) Saltar no toca uniones ni historial, y pasa dentro de la misma ventana al paso estándar.
        dialogo = DialogoTraer(panel.directa)
        self.addCleanup(dialogo.reject)
        dialogo.show()
        self.esperar(lambda: dialogo.en_paso_arreglo, w)
        self.assertFalse(dialogo.b_traer.isEnabled())
        self.assertEqual(dialogo.paso_arreglo.combos[0].currentText(), "Elige la señal…")

        pila_antes = len(e.ed.undo_stack)
        dialogo.b_saltar.click()
        self.esperar(lambda: not dialogo.en_paso_arreglo and dialogo.propuestas is not None, w)
        self.assertEqual(len(e.ed.undo_stack), pila_antes)
        uniones = {u.variable: u for u in panel.config.uniones}
        self.assertEqual(uniones[v_p1b].id, "p1b")
        self.assertEqual(uniones[v_p1f].id, "p1f")
        dialogo.reject()

        # 2) Eligiendo en los desplegables y pulsando «Volver a unir y seguir» sí une y sigue sin duplicados.
        dialogo2 = DialogoTraer(panel.directa)
        self.addCleanup(dialogo2.reject)
        dialogo2.show()
        self.esperar(lambda: dialogo2.en_paso_arreglo, w)
        dialogo2.paso_arreglo.combos[0].setCurrentIndex(1)
        dialogo2.paso_arreglo.combos[1].setCurrentIndex(2)
        QApplication.processEvents()
        self.assertTrue(dialogo2.b_traer.isEnabled())
        dialogo2.b_traer.click()
        self.esperar(lambda: not dialogo2.en_paso_arreglo and dialogo2.propuestas is not None, w)
        uniones2 = {u.variable: u for u in panel.config.uniones}
        self.assertEqual((uniones2[v_p1b].id, uniones2[v_p1f].id), ("x_a", "x_b"))
        for fila in dialogo2.tablas[0][1]:
            self.assertTrue(bool(fila.ya))

    def test_E29_a_sin_nada_que_arreglar_abre_directo_en_paso_estandar(self):
        w, _, servidor, panel, _, _ = self._preparar_directo()
        servidor.senales.append(senal("extra", "Sensor nuevo", papel="Input"))
        dialogo = DialogoTraer(panel.directa)
        self.addCleanup(dialogo.reject)
        dialogo.show()
        self.esperar(lambda: dialogo.propuestas is not None, w)
        self.assertFalse(dialogo.en_paso_arreglo)
        self.assertTrue(dialogo.paso_arreglo.isHidden())
        self.assertTrue(dialogo.b_saltar.isHidden())
        self.assertEqual(dialogo.b_traer.text(), "Traer 1")

    def test_E29_b_arrastrar_todas_las_emergentes_por_el_borde(self):
        w, e, servidor, panel, _, s0 = self._preparar_directo()

        # 1) Etapa (VentanaFlotante de referencia)
        w._mostrar_pagina(False)
        e.seleccionar([s0])
        w._abrir_opciones()
        QApplication.processEvents()
        flotante = w.flot.principal
        self._comprobar_arrastre_por_borde(w, flotante, flotante.cabecera)
        w.flot.cerrar()
        w._mostrar_pagina(True)
        QApplication.processEvents()

        # 2) Traer E/S (paso de arreglar y paso estándar)
        servidor.senales = [
            senal("p1b_fast", "Pusher 1 (Back Limit)", papel="Input"),
            senal("p1f_fast", "Pusher 1 (Front Limit)", papel="Input"),
            senal("p1", "Pusher 1", papel="Output"),
        ]
        d_traer = DialogoTraer(panel.directa)
        self.addCleanup(d_traer.reject)
        d_traer.show()
        self.esperar(lambda: d_traer.en_paso_arreglo, w)
        self._comprobar_arrastre_por_borde(w, d_traer, d_traer.titulo)
        QTest.keyClick(d_traer, Qt.Key.Key_Escape)
        QApplication.processEvents()
        self.assertFalse(d_traer.isVisible())

        # 3) Arreglar
        d_arreglar = DialogoArreglar(panel.directa, catalogo=servidor.senales)
        self.addCleanup(d_arreglar.reject)
        d_arreglar.show()
        self._comprobar_arrastre_por_borde(w, d_arreglar, d_arreglar.titulo)
        QTest.keyClick(d_arreglar, Qt.Key.Key_Escape)
        QApplication.processEvents()
        self.assertFalse(d_arreglar.isVisible())

        # 4) Configuración directa
        d_dir = ConfiguracionDirecta(panel.directa)
        self.addCleanup(d_dir.reject)
        d_dir.show()
        self._comprobar_arrastre_por_borde(w, d_dir, d_dir.titulo)
        QTest.keyClick(d_dir, Qt.Key.Key_Escape)
        QApplication.processEvents()
        self.assertFalse(d_dir.isVisible())

        # 5) De otra escena + DialogoES base + resumen no modal
        d_otra = DialogoOtraEscena(panel.directa)
        self.addCleanup(d_otra.reject)
        d_otra.show()
        self._comprobar_arrastre_por_borde(w, d_otra, d_otra.titulo)
        d_otra.reject()

        from escritorio.entradas_salidas import DialogoES
        d_res = DialogoES(panel, titulo="Traer E/S", solo_cerrar=True)
        self.addCleanup(d_res.reject)
        d_res.show()
        self._comprobar_arrastre_por_borde(w, d_res, d_res.titulo)
        d_res.reject()

        panel.directa.mostrar_resumen("Resumen de prueba")
        self.assertIsNone(panel.directa.dialogo_resumen)
        self.assertIsNone(QApplication.activeModalWidget())
        self.assertIn("Resumen de prueba", panel.directa.resumen_escena.etiqueta.text())

        # 6) Configuración Modbus
        panel.directa.selector.setCurrentIndex(0)
        QApplication.processEvents()
        panel.abrir_configuracion()
        d_mod = panel.dialogo_config
        self.assertIsInstance(d_mod, DialogoConfiguracion)
        self.addCleanup(d_mod.close)
        self.assertFalse(d_mod.isModal())
        self._comprobar_arrastre_por_borde(w, d_mod, d_mod.titulo)
        QTest.keyClick(d_mod, Qt.Key.Key_Escape)
        QApplication.processEvents()
        self.assertFalse(d_mod.isVisible())

    def test_E29_orden_recortar_antes_de_mover_al_salir_del_borde(self):
        w, e, _, _, _, s0 = self._preparar_directo()
        w._mostrar_pagina(False)
        e.seleccionar([s0])
        w._abrir_opciones()
        QApplication.processEvents()
        flotante = w.flot.principal
        arrastre = w.flot.arrastre
        cliente = QRect(w.mapToGlobal(QPoint()), w.size())
        orden = []

        orig_mask = flotante.setMask
        orig_move = flotante.move

        def rec_mask(reg):
            orden.append(("mask", QRect(flotante.pos(), flotante.size()), reg.boundingRect()))
            return orig_mask(reg)

        def rec_move(pos):
            orden.append(("move", QPoint(pos), flotante.mask().isEmpty()))
            return orig_move(pos)

        with (patch.object(flotante, "setMask", side_effect=rec_mask),
              patch.object(flotante, "move", side_effect=rec_move)):
            arrastre.limitar(QPoint(cliente.right() - 100, flotante.y()))

        self.assertGreaterEqual(len(orden), 2)
        self.assertEqual(orden[0][0], "mask")
        self.assertEqual(orden[1][0], "move")
        self.assertFalse(orden[1][2])
        w.flot.cerrar()


if __name__ == "__main__":
    unittest.main()
