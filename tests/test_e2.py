"""Regresiones de la tanda E2 con servidores locales y Qt fuera de pantalla."""
from decimal import Decimal
from fractions import Fraction
import os
os.environ.setdefault("GRAFCONNECT_SIN_SIMULADOR_REAL", "1")  # E6: sin el auto.cfg ni el servidor web del equipo
from pathlib import Path
import sys
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

from PySide6.QtCore import Qt
from PySide6.QtGui import QContextMenuEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QMessageBox

from conexion.configuracion import Configuracion, Senal
from conexion.coordinador import Coordinador
from conexion.uniones import Union
from helpers import M, session
from servidor_directo_falso import ServidorDirecto, senal
from test_conexion_directa_intercambio import esperar as esperar_red
from test_editor_cadenas import BaseQt
from test_modbus import servidor as servidor_modbus


def config_directa(servidor):
    return Configuracion(host="127.0.0.1", puerto=servidor.puerto, modo="directo", periodo_ms=20)


def config_modbus(servidor):
    return Configuracion(host="127.0.0.1", puerto=servidor.puerto, periodo_ms=20)


def modelo_motor():
    modelo = M().var("Sensor").var("Motor", "output").step("E0", True)
    modelo.cont("E0", "Motor", "Sensor")
    return modelo


class DecimalDirecto(unittest.TestCase):
    def test_decimal_con_precision_extra_redondea_sin_aviso_y_el_dominio_se_respeta(self):
        modelo = M().var("PosX", kind="decimal", scale=2, domain={"min": "-2", "max": "1"}).step("E0", True)
        pos = senal("pos", "PosX", "Float", valor=0.1053036)
        servidor = ServidorDirecto([pos])
        self.addCleanup(servidor.cerrar)
        config = config_directa(servidor)
        config.uniones = [Union("PosX", "pos", "PosX", "Float", "input")]
        sesion = session(modelo.compile())
        c = Coordinador()
        self.addCleanup(c.cerrar)
        c.iniciar(config, sesion, documento=modelo.doc)
        esperar_red(c, lambda: c.estado == "conectado")
        esperar_red(c, lambda: sesion.z.values["PosX"] == Fraction("0.11"), True)
        self.assertEqual(c.muestra["PosX"], Decimal("0.1053036"))
        self.assertEqual(c.adaptador.redondeos, {})
        self.assertEqual(c.cliente.avisos, [])
        self.assertEqual(c.estado, "conectado")
        self.assertTrue(c.en_marcha)

        servidor.senales[0]["value"] = -1.235
        esperar_red(c, lambda: sesion.z.values["PosX"] == Fraction("-1.24"), True)
        for recibido, esperado in (("0.105", "0.11"), ("0.1049999999999999999", "0.10")):
            _, valores, invalidas = c.adaptador.procesar_entradas({"PosX": Decimal(recibido)})
            self.assertEqual(valores["PosX"], Fraction(esperado))
            self.assertFalse(invalidas)
            self.assertFalse(c.adaptador.avisos_entrada)
        servidor.senales[0]["value"] = 1.004
        esperar_red(c, lambda: c.muestra["PosX"] == Decimal("1.004"), True)
        self.assertEqual(sesion.z.values["PosX"], 1)
        self.assertFalse(c.adaptador.avisos_entrada)
        servidor.senales[0]["value"] = 1.005
        esperar_red(c, lambda: bool(c.adaptador.avisos_entrada), True)
        self.assertIn("1,005 está fuera de -2–1; se usa 1", c.adaptador.avisos_entrada["PosX"])
        self.assertEqual(sesion.z.values["PosX"], 1)
        self.assertEqual(c.estado, "conectado")
        self.assertTrue(c.en_marcha)


class VentanaE2(BaseQt):
    def abrir(self, modelo):
        w = self.w
        ruta = Path(self.tmp.name) / "modelo.json"
        w.fuente = {"tipo": "fichero", "ruta": ruta, "doc": modelo.doc, "layout": {}, "titulo": "Prueba E2",
                    "ayuda": "", "raiz": None}
        w._cargar()
        w.show()
        w.mostrar_es()
        return w

    def tearDown(self):
        self.w.ciclo.parar()
        self.w.modbus.cerrar()
        super().tearDown()

    def esperar(self, condicion, timeout=4):
        limite = time.monotonic() + timeout
        while not condicion():
            self.app.processEvents()
            if time.monotonic() >= limite:
                self.fail(f"{self.w.modbus.estado}: {self.w.modbus.mensaje}")
            time.sleep(.005)

    def conectar_motor(self, w, modelo, config):
        config.modelo = modelo.doc["id"]
        w.panel_es.cargar(modelo.doc, config)
        w._conectar_modbus()
        self.esperar(lambda: w.modbus.estado == "conectado")
        w.a_ejecutar.setChecked(True)
        w.mostrar_es()
        self.esperar(lambda: w.modbus.escritos.get("Motor") is True)

    def comprobar_corte(self, w, cuenta_escrituras, restaurar):
        c = w.modbus
        self.esperar(lambda: w.panel_es.estado.text().startswith("Reconectando…"))
        with w.candado:
            sesion, muestra = c.adaptador.sesion, dict(c.muestra)
            instante = sesion.z.time
        numero = cuenta_escrituras()

        def ha_avanzado():
            with w.candado:
                return sesion.z.time >= instante + 100_000

        self.esperar(ha_avanzado)
        with w.candado:
            self.assertEqual(c.muestra, muestra)
            self.assertIs(c.adaptador.sesion, sesion)
        self.assertEqual(numero, cuenta_escrituras())
        self.assertTrue(w.a_ejecutar.isChecked())
        self.assertFalse(w.panel_es.b_reintentar.isVisible())
        restaurar()
        self.esperar(lambda: c.estado == "conectado" and c.muestra == {"Sensor": False})
        with w.candado:
            self.assertIs(c.adaptador.sesion, sesion)
        self.esperar(lambda: c.escritos.get("Motor") is False)
        self.assertTrue(w.a_ejecutar.isChecked())

    def test_corte_breve_directo_sigue_en_play_y_reanuda_el_intercambio(self):
        modelo = modelo_motor()
        http = ServidorDirecto([senal("s", "Sensor", valor=True), senal("q", "Motor", papel="Output")])
        self.addCleanup(http.cerrar)
        w = self.abrir(modelo)
        config = config_directa(http)
        config.uniones = [Union("Sensor", "s", "Sensor", "Bit", "input"),
                          Union("Motor", "q", "Motor", "Bit", "output")]
        self.conectar_motor(w, modelo, config)
        http.error = 503

        def restaurar():
            http.senales[0]["value"] = False
            http.error = 0

        self.comprobar_corte(w, lambda: sum(p[0] == "PUT" for p in http.peticiones), restaurar)

    def test_corte_breve_modbus_sigue_en_play_y_reanuda_el_intercambio(self):
        modelo = modelo_motor()
        estado = {"vivo": True, "sensor": True}
        escrituras = []

        def responder(peticion):
            if not estado["vivo"]:
                return None
            if peticion[0] == 2:
                return bytes((2, 1, estado["sensor"]))
            escrituras.append(peticion)
            return peticion[:5]

        with servidor_modbus(responder) as servidor:
            w = self.abrir(modelo)
            config = config_modbus(servidor)
            config.senales = [Senal("Sensor", "discrete", 0), Senal("Motor", "coil", 0)]
            self.conectar_motor(w, modelo, config)
            estado["vivo"] = False
            self.comprobar_corte(w, lambda: len(escrituras), lambda: estado.update(vivo=True, sensor=False))
            w._desconectar_modbus()
            self.esperar(lambda: not w.ciclo.vivo)

    def test_corte_largo_termina_en_error_con_reintentar(self):
        modelo = modelo_motor()
        http = ServidorDirecto([senal("s", "Sensor", valor=True), senal("q", "Motor", papel="Output")])
        self.addCleanup(http.cerrar)
        w = self.abrir(modelo)
        config = config_directa(http)
        config.uniones = [Union("Sensor", "s", "Sensor", "Bit", "input"),
                          Union("Motor", "q", "Motor", "Bit", "output")]
        self.conectar_motor(w, modelo, config)
        http.error = 503
        self.esperar(lambda: w.modbus.estado == "reconectando")
        inicio = time.monotonic()
        antes = len(http.peticiones)
        self.esperar(lambda: w.modbus.estado == "error" and not w.ciclo.vivo, timeout=12)
        self.assertGreater(time.monotonic() - inicio, 9)
        self.assertGreaterEqual(len(http.peticiones) - antes, 7)
        self.assertTrue(all(p[0] == "GET" for p in http.peticiones[antes:]))
        self.assertFalse(w.a_ejecutar.isChecked())
        self.assertTrue(w.panel_es.b_reintentar.isVisible())
        self.assertTrue(w.panel_es.b_reintentar.isEnabled())
        self.assertIn("Salidas no garantizadas", w.panel_es.estado.text())

    def test_cambiar_de_modo_cierra_el_transporte_y_el_hilo_en_ambos_sentidos(self):
        modelo = modelo_motor()
        http = ServidorDirecto([])
        self.addCleanup(http.cerrar)
        with servidor_modbus(lambda p: p[:5]) as servidor:
            w = self.abrir(modelo)
            p = w.panel_es
            p.cargar(modelo.doc, config_modbus(servidor))
            p.directa.config_directa = config_directa(http)
            for origen, destino in (("modbus", "directo"), ("directo", "modbus")):
                with self.subTest(origen=origen, destino=destino):
                    w._conectar_modbus()
                    self.esperar(lambda: p.pastilla_conexion.isVisible() and w.ciclo.vivo)
                    anterior = w.modbus.cliente
                    hilos = tuple(w.modbus.executor._threads)
                    self.assertTrue(hilos)
                    self.assertEqual(p.config.modo, origen)
                    self.assertTrue(p.directa.selector.isEnabled())
                    p.directa.selector.setCurrentIndex(p.directa.selector.findData(destino))
                    self.esperar(lambda: p.config.modo == destino)
                    self.assertFalse(w.modbus.activo)
                    self.assertFalse(w.ciclo.vivo)
                    self.assertFalse(any(hilo.is_alive() for hilo in hilos))
                    cerrado = anterior.conexion if origen == "directo" else anterior._socket
                    self.assertIsNone(cerrado)
            self.assertTrue(http.peticiones)

    def test_supr_en_es_sin_confirmacion_respeta_usos_y_deshace_ambos_mapas(self):
        modelo = modelo_motor().var("Libre").var("Otra", "output")
        w = self.abrir(modelo)
        p = w.panel_es
        modbus = Configuracion(host="127.0.0.1", modelo=modelo.doc["id"])
        modbus.senales = [Senal("Libre", "discrete", 3), Senal("Otra", "coil", 4)]
        directa = Configuracion(host="localhost", puerto=7410, modo="directo", modelo=modelo.doc["id"])
        directa.uniones = [Union("Libre", "s", "Señal libre", "Bit", "input"),
                           Union("Otra", "q", "Otra salida", "Bit", "output")]
        p.cargar(modelo.doc, directa)
        p.directa.config_modbus = modbus
        e = w.edicion
        n = len(e.ed.undo_stack)
        io = [p.indicadores_listas[vid] for vid in ("Sensor", "Libre", "Otra")]
        for elemento in io:
            elemento.setSelected(True)
        p.lista_entradas.setFocus()
        with patch("PySide6.QtWidgets.QMessageBox.exec", side_effect=AssertionError("sin emergentes")):
            QTest.keyClick(p.lista_entradas, Qt.Key.Key_Delete)
        self.assertEqual(len(e.ed.undo_stack), n + 1)
        self.assertEqual(set(p.indicadores_listas), {"Sensor", "Motor"})
        self.assertIn("se usa", e.texto_estado()[0])
        self.assertEqual(p.config.uniones, [])
        self.assertEqual(p.directa.config_modbus.senales, [])
        QTest.keyClick(p.lista_entradas, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(len(e.ed.undo_stack), n)
        self.assertEqual({u.variable for u in p.config.uniones}, {"Libre", "Otra"})
        self.assertEqual({s.variable for s in p.directa.config_modbus.senales}, {"Libre", "Otra"})
        p.directa.selector.setCurrentIndex(0)
        self.assertEqual({s.variable for s in p.config.senales}, {"Libre", "Otra"})
        QTest.keyClick(p.lista_salidas, Qt.Key.Key_Y, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(len(e.ed.undo_stack), n + 1)
        self.assertEqual(p.config.senales, [])
        self.assertEqual(p.directa.config_directa.uniones, [])

    def test_menu_de_variable_modbus_elimina_y_deshace_su_asignacion(self):
        modelo = modelo_motor().var("Libre")
        w = self.abrir(modelo)
        p = w.panel_es
        config = Configuracion(host="127.0.0.1", modelo=modelo.doc["id"])
        config.senales = [Senal("Libre", "discrete", 3)]
        p.cargar(modelo.doc, config)
        self.app.processEvents()
        lista = p.lista_entradas
        item = p.indicadores_listas["Libre"]
        punto = lista.visualItemRect(item).center()
        evento = QContextMenuEvent(QContextMenuEvent.Reason.Mouse, punto, lista.viewport().mapToGlobal(punto))

        def elegir_eliminar(menu, _punto):
            return next(a for a in menu.actions() if a.text() == "Eliminar")

        with patch("escritorio.entradas_salidas.MenuGrafcet.exec", new=elegir_eliminar):
            lista.contextMenuEvent(evento)
        self.assertNotIn("Libre", p.indicadores_listas)
        self.assertEqual(p.config.senales, [])
        QTest.keyClick(lista, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(p.config.senales, config.senales)

    def test_supr_no_elimina_si_el_foco_es_texto_o_se_simula(self):
        modelo = modelo_motor().var("Libre")
        w = self.abrir(modelo)
        p = w.panel_es
        p.cargar(modelo.doc, Configuracion(host="localhost", puerto=7410, modo="directo", modelo=modelo.doc["id"]))
        p.indicadores_listas["Libre"].setSelected(True)
        n = len(w.edicion.ed.undo_stack)
        p.directa.host.setFocus()
        QTest.keyClick(p.directa.host, Qt.Key.Key_Delete)
        self.assertIn("Libre", p.indicadores_listas)
        w.a_ejecutar.setChecked(True)
        w.mostrar_es()
        p.indicadores_listas["Libre"].setSelected(True)
        p.lista_entradas.setFocus()
        QTest.keyClick(p.lista_entradas, Qt.Key.Key_Delete)
        self.assertEqual(len(w.edicion.ed.undo_stack), n)
        self.assertTrue(w.a_ejecutar.isChecked())
        self.assertIn("Libre", p.indicadores_listas)


if __name__ == "__main__":
    unittest.main()
