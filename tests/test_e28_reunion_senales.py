"""Pruebas E28: volver a unir señales sustituidas, sugerencias, regla D, corte limpio y «Arreglar»."""
import os
from pathlib import Path
import sys
import time
import unittest

os.environ.setdefault("GRAFCONNECT_SIN_SIMULADOR_REAL", "1")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from PySide6.QtWidgets import QApplication
from conexion.uniones import Union
from escritorio.traer_dialogo import DialogoArreglar, DialogoTraer
from servidor_directo_falso import ServidorDirecto, senal
from test_editor_cadenas import BaseQt


class ReunionSenalesE28(BaseQt):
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

    def _preparar_caso_real(self):
        senales_iniciales = [
            senal("p1b", "Pusher 1 back", papel="Input", valor=True),
            senal("p1f", "Pusher 1 front", papel="Input", valor=False),
            senal("p1", "Pusher 1", papel="Output", valor=False),
            senal("p2b", "Pusher 2 back", papel="Input", valor=False),
            senal("p2f", "Pusher 2 front", papel="Input", valor=False),
            senal("p2", "Pusher 2", papel="Output", valor=False),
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
        w.mostrar_es()
        w.show()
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
        return w, e, servidor, panel, (v_p1b, v_p1f, v_p1)

    def test_E28_1_caso_real_sugerencias_sin_duplicados_y_mueve_piston(self):
        w, e, servidor, panel, (v_p1b, v_p1f, v_p1) = self._preparar_caso_real()
        # Paso 1: con las señales originales todo funciona.
        w._conectar_modbus()
        self.esperar(lambda: w.modbus.estado == "conectado", w)
        w.a_ejecutar.setChecked(True)
        self.esperar(lambda: servidor.senales[2]["value"] is True, w)
        w.a_ejecutar.setChecked(False)
        w._desconectar_modbus()
        self.esperar(lambda: w.modbus.estado == "desconectado", w)

        # Paso 2: sustituye Pusher 1 por version fast en el simulador.
        servidor.senales = [
            senal("p1b_fast", "Pusher 1 (Back Limit)", papel="Input", valor=True),
            senal("p1f_fast", "Pusher 1 (Front Limit)", papel="Input", valor=False),
            senal("p1", "Pusher 1", papel="Output", valor=False),
            senal("p2b", "Pusher 2 back", papel="Input", valor=False),
            senal("p2f", "Pusher 2 front", papel="Input", valor=False),
            senal("p2", "Pusher 2", papel="Output", valor=False),
        ]
        # Paso 3: abrir Traer E/S -> abre primero en el paso de arreglar con 2 propuestas marcadas.
        dialogo = DialogoTraer(panel.directa)
        self.addCleanup(dialogo.reject)
        self.esperar(lambda: dialogo.en_paso_arreglo, w)
        filas_arr = dialogo.paso_arreglo.propuesta.filas
        self.assertEqual(len(filas_arr), 2)
        self.assertTrue(all(f.marcada and f.es_sugerencia for f in filas_arr))
        self.assertEqual(dialogo.b_traer.text(), "Volver a unir y seguir")
        cantidad_vars_antes = len(e.ed.model["variables"])
        dialogo.b_traer.click()
        self.esperar(lambda: not dialogo.en_paso_arreglo and dialogo.propuestas is not None, w)

        # Ya en el paso estándar, p1b_fast y p1f_fast salen como «ya traída» (sin duplicados).
        self.assertEqual(len(e.ed.model["variables"]), cantidad_vars_antes)
        tabla_escena, filas_escena = dialogo.tablas[0]
        for row, fila in enumerate(filas_escena):
            if fila.senal["id"] in ("p1b_fast", "p1f_fast"):
                self.assertTrue(bool(fila.ya))
                self.assertFalse(fila.marcada)
                self.assertEqual(tabla_escena.item(row, 0).text(), "ya traída")
        uniones = {u.variable: u for u in panel.config.uniones}
        self.assertEqual(uniones[v_p1b].id, "p1b_fast")
        self.assertEqual(uniones[v_p1b].nombre, "Pusher 1 (Back Limit)")
        self.assertEqual(uniones[v_p1f].id, "p1f_fast")
        self.assertEqual(uniones[v_p1f].nombre, "Pusher 1 (Front Limit)")
        # Desmarcamos Pusher 2 para cerrar sin crear variables extra y conectamos.
        for row, fila in enumerate(filas_escena):
            if not fila.ya and fila.marcada:
                tabla_escena.cellWidget(row, 0).setChecked(False)
        QApplication.processEvents()
        self.assertEqual(dialogo.b_traer.text(), "Traer 0")
        dialogo.reject()
        w._conectar_modbus()
        # Tras conectar mueve el piston.
        self.esperar(lambda: w.modbus.estado == "conectado", w)
        w.a_ejecutar.setChecked(True)
        self.esperar(lambda: servidor.senales[2]["value"] is True, w)

    def test_E28_2_renombrar_a_nombre_exacto_une_solo_y_sale_en_resumen(self):
        w, e, servidor, panel, (v_p1b, v_p1f, v_p1) = self._preparar_caso_real()
        servidor.senales = [
            senal("p1b_ren", "Pusher 1 back", papel="Input", valor=True),
            senal("p1f_ren", "Pusher 1 front", papel="Input", valor=False),
            senal("p1", "Pusher 1", papel="Output", valor=False),
            senal("extra", "Sensor extra", papel="Input", valor=False),
        ]
        dialogo = DialogoTraer(panel.directa)
        self.addCleanup(dialogo.reject)
        self.esperar(lambda: dialogo.propuestas is not None, w)
        self.assertEqual(dialogo.propuestas.sugerencias, [])
        uniones = {u.variable: u for u in panel.config.uniones}
        self.assertEqual(uniones[v_p1b].id, "p1b_ren")
        self.assertEqual(uniones[v_p1f].id, "p1f_ren")
        self.assertIn("Se han vuelto a unir 2 señales por su nombre", dialogo.resumen_escena.detalle.toPlainText())
        self.assertIn("«Pusher 1 back» → «Pusher 1 back»", dialogo.resumen_escena.detalle.toPlainText())
        dialogo.importar()
        if panel.directa.dialogo_resumen is not None:
            self.addCleanup(panel.directa.dialogo_resumen.close)
        self.assertIn("Se han vuelto a unir 2 señales por su nombre", dialogo.resumen)
        self.assertIn("«Pusher 1 back» → «Pusher 1 back»", dialogo.resumen)
        self.esperar(lambda: w.modbus.estado == "conectado", w)
        w._desconectar_modbus()
        self.esperar(lambda: w.modbus.estado == "desconectado", w)

        # Al conectar tambien se unen por nombre exacto y salen en el aviso de conexion.
        panel.config.uniones[0].id = "p1b"
        panel.config.uniones[1].id = "p1f"
        panel.directa.aplicar()
        w._conectar_modbus()
        self.esperar(lambda: w.modbus.estado == "conectado", w)
        self.assertIn("Se han vuelto a unir 2 señales por su nombre", w.modbus.mensaje)
        self.assertIn("«Pusher 1 back» → «Pusher 1 back»", w.modbus.mensaje)

    def test_E28_3_siete_senales_sustituidas_emparejadas_sin_cruces(self):
        w, e = self.vacio()
        self.addCleanup(w.modbus.cerrar)
        self.addCleanup(w.hide)
        nombres = [
            ("p1b", "Pusher_1_back", "Pusher 1 back", "input"),
            ("p1f", "Pusher_1_front", "Pusher 1 front", "input"),
            ("p1", "Pusher_1", "Pusher 1", "output"),
            ("p2b", "Pusher_2_back", "Pusher 2 back", "input"),
            ("p2f", "Pusher_2_front", "Pusher 2 front", "input"),
            ("p2", "Pusher_2", "Pusher 2", "output"),
            ("c1", "Roller_Conveyor_1", "Roller Conveyor 1", "output"),
        ]
        vids = {}
        for clave, nombre_var, _, papel in nombres:
            vids[clave] = e.ed.add_variable(nombre_var, papel, {"kind": "bool"})
        e.ed.add_step("g", "0", True, at=(100, 80))
        e.cambia()
        servidor = ServidorDirecto([
            senal("n1", "Pusher 1 (Back Limit)", papel="Input"),
            senal("n2", "Pusher 1 (Front Limit)", papel="Input"),
            senal("n3", "Pusher 1 (Push)", papel="Output"),
            senal("n4", "Pusher 2 (Back Limit)", papel="Input"),
            senal("n5", "Pusher 2 (Front Limit)", papel="Input"),
            senal("n6", "Pusher 2 (Push)", papel="Output"),
            senal("n7", "Roller Conveyor 1 (Forward)", papel="Output"),
        ])
        self.addCleanup(servidor.cerrar)
        w.mostrar_es()
        w.show()
        panel = w.panel_es
        panel.directa.selector.setCurrentIndex(1)
        panel.directa.host.setText("127.0.0.1")
        panel.directa.puerto.setValue(servidor.puerto)
        panel.config.uniones = [
            Union(vids[clave], f"old-{clave}", nombre_sig, "Bit", papel)
            for clave, _, nombre_sig, papel in nombres
        ]
        panel.directa.aplicar()
        dialogo = DialogoTraer(panel.directa)
        self.addCleanup(dialogo.reject)
        self.esperar(lambda: dialogo.en_paso_arreglo, w)
        self.assertEqual(len(dialogo.paso_arreglo.propuesta.filas), 7)
        self.assertTrue(all(f.marcada for f in dialogo.paso_arreglo.propuesta.filas))
        dialogo.b_traer.click()
        self.esperar(lambda: not dialogo.en_paso_arreglo and dialogo.propuestas is not None, w)
        uniones = {u.variable: u for u in panel.config.uniones}
        self.assertEqual(uniones[vids["p1b"]].id, "n1")
        self.assertEqual(uniones[vids["p1f"]].id, "n2")
        self.assertEqual(uniones[vids["p1"]].id, "n3")
        self.assertEqual(uniones[vids["p2b"]].id, "n4")
        self.assertEqual(uniones[vids["p2f"]].id, "n5")
        self.assertEqual(uniones[vids["p2"]].id, "n6")
        self.assertEqual(uniones[vids["c1"]].id, "n7")

    def test_E28_4_ambiguos_sin_sugerencia(self):
        w, e = self.vacio()
        self.addCleanup(w.modbus.cerrar)
        vid = e.ed.add_variable("Pusher_1", "input", {"kind": "bool"})
        e.ed.add_step("g", "0", True, at=(100, 80))
        e.cambia()
        servidor = ServidorDirecto([
            senal("n1", "Pusher 1 (Back Limit)", papel="Input"),
            senal("n2", "Pusher 1 (Front Limit)", papel="Input"),
        ])
        self.addCleanup(servidor.cerrar)
        panel = w.panel_es
        panel.directa.selector.setCurrentIndex(1)
        panel.directa.host.setText("127.0.0.1")
        panel.directa.puerto.setValue(servidor.puerto)
        panel.config.uniones = [Union(vid, "old-p1", "Pusher 1", "Bit", "input")]
        dialogo = DialogoTraer(panel.directa)
        self.addCleanup(dialogo.reject)
        self.esperar(lambda: dialogo.en_paso_arreglo, w)
        filas_arr = dialogo.paso_arreglo.propuesta.filas
        self.assertEqual(len(filas_arr), 1)
        self.assertFalse(filas_arr[0].marcada)
        self.assertEqual(dialogo.paso_arreglo.combos[0].currentText(), "Elige la señal…")
        dialogo.b_saltar.click()
        self.esperar(lambda: not dialogo.en_paso_arreglo and dialogo.propuestas is not None, w)
        self.assertEqual(panel.config.uniones[0].motivo, "señal no encontrada")

    def test_E28_5_saltar_arreglo_ofrece_senal_como_nueva_sin_reunir(self):
        w, e, servidor, panel, _ = self._preparar_caso_real()
        servidor.senales = [
            senal("p1b_fast", "Pusher 1 (Back Limit)", papel="Input"),
            senal("p1f", "Pusher 1 front", papel="Input"),
            senal("p1", "Pusher 1", papel="Output"),
        ]
        dialogo = DialogoTraer(panel.directa)
        self.addCleanup(dialogo.reject)
        self.esperar(lambda: dialogo.en_paso_arreglo, w)
        dialogo.b_saltar.click()
        self.esperar(lambda: not dialogo.en_paso_arreglo and dialogo.propuestas is not None, w)
        tabla_escena, filas_escena = dialogo.tablas[0]
        row_fast = next(r for r, f in enumerate(filas_escena) if f.senal["id"] == "p1b_fast")
        self.assertFalse(tabla_escena.isRowHidden(row_fast))
        self.assertFalse(filas_escena[row_fast].ya)

    def test_E28_6_deshacer_y_rehacer_tras_aceptar_sugerencias(self):
        w, e, servidor, panel, (v_p1b, v_p1f, _) = self._preparar_caso_real()
        servidor.senales = [
            senal("p1b_fast", "Pusher 1 (Back Limit)", papel="Input"),
            senal("p1f_fast", "Pusher 1 (Front Limit)", papel="Input"),
            senal("p1", "Pusher 1", papel="Output"),
        ]
        dialogo = DialogoTraer(panel.directa)
        self.addCleanup(dialogo.reject)
        self.esperar(lambda: dialogo.en_paso_arreglo, w)
        dialogo.b_traer.click()
        self.esperar(lambda: not dialogo.en_paso_arreglo and dialogo.propuestas is not None, w)
        dialogo.reject()
        uniones = {u.variable: u for u in panel.config.uniones}
        self.assertEqual(uniones[v_p1b].id, "p1b_fast")
        e.deshacer()
        QApplication.processEvents()
        uniones = {u.variable: u for u in panel.config.uniones}
        self.assertEqual(uniones[v_p1b].id, "p1b")
        self.assertEqual(uniones[v_p1b].nombre, "Pusher 1 back")
        e.rehacer()
        QApplication.processEvents()
        uniones = {u.variable: u for u in panel.config.uniones}
        self.assertEqual(uniones[v_p1b].id, "p1b_fast")

    def test_E28_D_caso_ya_estropeado_explica_sin_tocar_en_automatico(self):
        w, e, servidor, panel, (v_p1b, _, _) = self._preparar_caso_real()
        v_dup = e.ed.add_variable("Pusher_1_Back_Limit", "input", {"kind": "bool"})
        e.cambia()
        panel.config.uniones.append(Union(v_dup, "p1b_fast", "Pusher 1 (Back Limit)", "Bit", "input"))
        servidor.senales = [
            senal("p1b_fast", "Pusher 1 back", papel="Input"),
            senal("p1f", "Pusher 1 front", papel="Input"),
            senal("p1", "Pusher 1", papel="Output"),
        ]
        dialogo = DialogoTraer(panel.directa)
        self.addCleanup(dialogo.reject)
        self.esperar(lambda: dialogo.propuestas is not None, w)
        uniones = {u.variable: u for u in panel.config.uniones}
        # No arregla en automatico: la vieja sigue con el id viejo y la duplicada sigue en p1b_fast.
        self.assertEqual(uniones[v_p1b].id, "p1b")
        self.assertEqual(uniones[v_dup].id, "p1b_fast")
        self.assertFalse(dialogo.resumen_escena.detalle.isHidden())
        detalle = dialogo.resumen_escena.detalle.toPlainText()
        self.assertIn("sin uso en el GRAFCET", detalle)
        self.assertIn("Pusher_1_Back_Limit", detalle)

    def test_E28_E_corte_limpio_en_vivo_boton_arreglar_y_volver_a_unir_y_conectar(self):
        w, e, servidor, panel, (v_p1b, v_p1f, v_p1) = self._preparar_caso_real()
        w._conectar_modbus()
        self.esperar(lambda: w.modbus.estado == "conectado", w)
        w.a_ejecutar.setChecked(True)
        self.esperar(lambda: servidor.senales[2]["value"] is True, w)
        # Tambien cambiamos a la vista GRAFCET para verificar el aviso en la ventana principal.
        w._mostrar_pagina(False)
        QApplication.processEvents()

        # En vivo: se sustituye Pusher 1 (sensores nuevos) mientras Pusher 1 sigue activa; tambien añadimos otra salida.
        servidor.senales = [
            senal("p1b_fast", "Pusher 1 (Back Limit)", papel="Input", valor=False),
            senal("p1f_fast", "Pusher 1 (Front Limit)", papel="Input", valor=False),
            senal("p1", "Pusher 1", papel="Output", valor=True),
            senal("libre_in", "Sensor extra", papel="Input", valor=False),
        ]
        self.esperar(lambda: w.modbus.estado == "error" and panel.b_arreglar.isVisibleTo(panel), w)
        QApplication.processEvents()
        # Corte limpio: salida Pusher 1 puesta a cero antes de cerrar, ejecucion parada,
        # pastilla y E/S en error con Arreglar.
        self.assertFalse(servidor.senales[2]["value"])
        self.assertFalse(w.a_ejecutar.isChecked())
        self.assertTrue(w.modbus.requiere_arreglar)
        self.assertIn("error", w.luz_es.text().lower())
        self.assertIn("Han cambiado señales en el simulador", w.luz_es.toolTip())
        self.assertTrue(w.aviso_senales.isVisible())
        self.assertIn("Han cambiado señales en el simulador", panel.estado.text())
        self.assertTrue(panel.b_arreglar.isVisibleTo(panel))
        self.assertTrue(panel.b_reintentar.isHidden())

        # Abrimos DialogoArreglar desde el boton Arreglar.
        panel.b_arreglar.click()
        dialogo = panel.directa.dialogo_arreglar
        self.assertIsInstance(dialogo, DialogoArreglar)
        self.addCleanup(dialogo.reject)
        self.esperar(lambda: dialogo.propuesta is not None, w)
        self.assertEqual(len(dialogo.propuesta.filas), 2)
        self.assertTrue(all(f.marcada and f.es_sugerencia for f in dialogo.propuesta.filas))
        self.assertTrue(dialogo.b_aceptar.isEnabled())
        self.assertEqual(dialogo.b_aceptar.text(), "Volver a unir y conectar")

        # Al aceptar: solo cambian uniones (deshacible) y vuelve a conectar.
        pila_antes = len(e.ed.undo_stack)
        dialogo.accept()
        self.esperar(lambda: w.modbus.estado == "conectado", w)
        self.assertEqual(len(e.ed.undo_stack), pila_antes + 1)
        self.assertFalse(panel.b_arreglar.isVisibleTo(panel))
        self.assertFalse(w.aviso_senales.isVisible())
        uniones = {u.variable: u for u in panel.config.uniones}
        self.assertEqual(uniones[v_p1b].id, "p1b_fast")
        self.assertEqual(uniones[v_p1f].id, "p1f_fast")

        # Deshacer y rehacer tras desconectar.
        w._desconectar_modbus()
        self.esperar(lambda: w.modbus.estado == "desconectado", w)
        e.deshacer()
        QApplication.processEvents()
        self.assertEqual({u.variable: u for u in panel.config.uniones}[v_p1b].id, "p1b")
        e.rehacer()
        QApplication.processEvents()
        self.assertEqual({u.variable: u for u in panel.config.uniones}[v_p1b].id, "p1b_fast")

    def test_E28_E_regla_C_desplegable_en_dialogo_arreglar(self):
        w, e, servidor, panel, (v_p1b, v_p1f, _) = self._preparar_caso_real()
        # Señales con nombres totalmente distintos (duda -> regla C).
        servidor.senales = [
            senal("x_a", "Sensor Alpha", papel="Input"),
            senal("x_b", "Sensor Beta", papel="Input"),
            senal("p1", "Pusher 1", papel="Output"),
        ]
        w._conectar_modbus()
        self.esperar(lambda: w.modbus.estado == "error" and panel.b_arreglar.isVisibleTo(panel), w)
        self.assertTrue(panel.b_arreglar.isVisibleTo(panel))
        panel.b_arreglar.click()
        dialogo = panel.directa.dialogo_arreglar
        self.assertIsInstance(dialogo, DialogoArreglar)
        self.addCleanup(dialogo.reject)
        self.esperar(lambda: dialogo.propuesta is not None, w)
        self.assertFalse(dialogo.b_aceptar.isEnabled())
        self.assertEqual(dialogo.combos[0].currentText(), "Elige la señal…")
        # Elegimos manualmente las dos señales en el desplegable.
        dialogo.combos[0].setCurrentIndex(1)
        dialogo.combos[1].setCurrentIndex(2)
        QApplication.processEvents()
        self.assertTrue(dialogo.b_aceptar.isEnabled())
        dialogo.accept()
        self.esperar(lambda: w.modbus.estado == "conectado", w)
        uniones = {u.variable: u for u in panel.config.uniones}
        self.assertEqual(uniones[v_p1b].id, "x_a")
        self.assertEqual(uniones[v_p1f].id, "x_b")

    def test_E28_auditoria_maquetacion_dialogos(self):
        from test_auditoria_maquetacion import REGLAS
        w, e, servidor, panel, _ = self._preparar_caso_real()
        servidor.senales = [
            senal("p1b_fast", "Pusher 1 (Back Limit)", papel="Input"),
            senal("p1f_fast", "Pusher 1 (Front Limit)", papel="Input"),
            senal("p1", "Pusher 1", papel="Output"),
        ]
        for ancho in (1366, 683):
            with self.subTest(ancho=ancho):
                w.resize(ancho, 700)
                QApplication.processEvents()
                d_traer = DialogoTraer(panel.directa)
                self.addCleanup(d_traer.reject)
                self.esperar(lambda: d_traer.en_paso_arreglo, w)
                d_traer.show()
                QApplication.processEvents()
                for regla in ("M1", "M2", "C1", "C2", "C5", "TB1", "TB2"):
                    self.assertEqual(REGLAS[regla](d_traer), [], (ancho, "paso1", regla))
                d_traer.b_saltar.click()
                self.esperar(lambda: not d_traer.en_paso_arreglo and d_traer.propuestas is not None, w)
                QApplication.processEvents()
                for regla in ("M1", "M2", "C1", "C2", "C5", "TB1", "TB2"):
                    self.assertEqual(REGLAS[regla](d_traer), [], (ancho, "paso2", regla))
                d_traer.reject()

                d_arreglar = DialogoArreglar(panel.directa, catalogo=servidor.senales)
                self.addCleanup(d_arreglar.reject)
                d_arreglar.show()
                QApplication.processEvents()
                for regla in ("M1", "M2", "C1", "C2", "C5", "TB1", "TB2"):
                    self.assertEqual(REGLAS[regla](d_arreglar), [], regla)
                d_arreglar.reject()


if __name__ == "__main__":
    unittest.main()
