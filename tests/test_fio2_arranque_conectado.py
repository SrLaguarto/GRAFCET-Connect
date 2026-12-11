"""REQ-SIM-02 y REQ-SIM-03: entradas de planta en el recorrido inicial."""
from contextlib import contextmanager
from pathlib import Path
import sys
import tempfile
from threading import Event
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtWidgets import QApplication
from conexion.configuracion import Configuracion, Senal
from conexion.intercambio_directo import TransporteDirecto
from conexion.uniones import Union
from grafcet.builder import M
from servidor_directo_falso import ServidorDirecto, senal
from test_modbus import servidor
import test_modbus_panel as panel_pruebas


class ArranqueConectado(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    @contextmanager
    def ventana(self, condicion="NOT Seta", modelo=None):
        if modelo is None:
            modelo = M().var("Seta").step("10", True).step("11")
            modelo.trans("paso", ["10"], ["11"], condicion)
        with tempfile.TemporaryDirectory() as carpeta:
            panel = panel_pruebas.PanelTests()
            w = panel._ventana_modelo(carpeta, modelo.doc)
            try:
                yield w
            finally:
                panel._cerrar(self.app, w)

    def esperar(self, w, condicion):
        panel_pruebas.PanelTests._esperar(self.app, w, condicion)

    def conectar(self, w, config):
        w.panel_es.cargar(w.edicion.ed.model, config)
        w._conectar_modbus()

    def comprobar_arranque(self, w, seta):
        with w.candado:
            s = w.v.s
            self.assertEqual(s.z.situation, {"10"} if seta else {"11"})
            self.assertIs(s.scenario.initial["Seta"], seta)
            registros = s.trace.records
            fotos = [r for r in registros if r["kind"] == "instantanea"]
            self.assertEqual(fotos[0]["timeUs"], "0")
            self.assertTrue(all(r["snapshot"]["values"]["Seta"] is seta for r in fotos))
            for registro in registros:
                for campo in ("inputChanges", "values"):
                    if "Seta" in registro.get(campo, {}):
                        self.assertIs(registro[campo]["Seta"], seta)
            pasos = [r for r in registros if r["kind"] == "evolucion" and "11" in r["activated"]]
            self.assertEqual([r["timeUs"] for r in pasos], [] if seta else ["0"])

    def simular_y_reiniciar(self, w, seta):
        self.esperar(w, lambda: w.modbus.estado == "conectado")
        w.a_ejecutar.setChecked(True)
        self.esperar(w, lambda: w.modbus.en_marcha)
        self.comprobar_arranque(w, seta)
        anterior = w.v.s
        w.reiniciar()
        self.esperar(w, lambda: w.modbus.en_marcha)
        self.assertIsNot(w.v.s, anterior)
        self.assertTrue(w.a_ejecutar.isChecked())
        self.comprobar_arranque(w, seta)

    def test_SFIO_FIO2_01_modbus(self):
        for seta in (True, False):
            with self.subTest(seta=seta), servidor(lambda p: bytes([p[0], 1, seta])) as sc, self.ventana() as w:
                config = Configuracion(host="127.0.0.1", puerto=sc.puerto, senales=[Senal("Seta", "discrete", 0)])
                self.conectar(w, config)
                self.simular_y_reiniciar(w, seta)

    def test_SFIO_FIO2_02_directa(self):
        for seta in (True, False):
            with self.subTest(seta=seta), self.ventana() as w:
                sc = ServidorDirecto([senal("s", "Seta", valor=seta)])
                try:
                    config = Configuracion(host="127.0.0.1", puerto=sc.puerto, modo="directo",
                                           uniones=[Union("Seta", "s", "Seta", "Bit", "input")])
                    self.conectar(w, config)
                    self.simular_y_reiniciar(w, seta)
                finally:
                    w._desconectar_modbus()
                    self.esperar(w, lambda: not w.modbus.activo)
                    sc.cerrar()

    def test_SFIO_FIO2_03_nc_sin_conexion(self):
        with self.ventana("Seta") as w:
            w._entradas_nc[w._proyecto, "Seta"] = True
            w.a_ejecutar.setChecked(True)
            for _ in range(2):
                self.assertIs(w.v.s.z.values["Seta"], True)
                self.assertEqual(w.v.s.z.situation, {"11"})
                w.reiniciar()

    def test_SFIO_FIO2_04_play_espera_la_primera_lectura(self):
        lectura = Event()

        def responder(p):
            return bytes([p[0], 1, 1]) if lectura.wait(2) else None

        with servidor(responder) as sc, self.ventana() as w:
            config = Configuracion(host="127.0.0.1", puerto=sc.puerto, timeout_ms=2000,
                                   senales=[Senal("Seta", "discrete", 0)])
            self.conectar(w, config)
            try:
                with patch("escritorio.ventana.simulacion.avisar") as aviso:
                    w.a_ejecutar.setChecked(True)
                aviso.assert_not_called()
                with w.candado:
                    self.assertTrue(w.a_ejecutar.isChecked())
                    self.assertIsNone(w.v.s.z)
            finally:
                lectura.set()
            self.esperar(w, lambda: w.modbus.en_marcha)
            self.comprobar_arranque(w, True)

    def test_SFIO_FIO2_05_reinicio_durante_reconexion(self):
        responde = Event()
        responde.set()
        seta = [False]

        def responder(p):
            return bytes([p[0], 1, seta[0]]) if responde.is_set() else None

        with servidor(responder) as sc, self.ventana() as w:
            config = Configuracion(host="127.0.0.1", puerto=sc.puerto, senales=[Senal("Seta", "discrete", 0)])
            self.conectar(w, config)
            self.simular_y_reiniciar(w, False)
            responde.clear()
            self.esperar(w, lambda: w.modbus.estado == "reconectando")
            w.reiniciar()
            with w.candado:
                self.assertIsNone(w.v.s.z)
            seta[0] = True
            responde.set()
            self.esperar(w, lambda: w.modbus.estado == "conectado" and w.modbus.en_marcha)
            self.comprobar_arranque(w, True)

    def test_SFIO_FIO2_06_directa_espera_un_valor_valido(self):
        with self.ventana() as w:
            sc = ServidorDirecto([senal("s", "Seta", valor="inválido")])
            try:
                config = Configuracion(host="127.0.0.1", puerto=sc.puerto, modo="directo",
                                       uniones=[Union("Seta", "s", "Seta", "Bit", "input")])
                self.conectar(w, config)
                self.esperar(w, lambda: w.modbus.estado == "conectado")
                w.a_ejecutar.setChecked(True)

                def aviso_en_play():
                    with w.candado:
                        return "Seta" in w.modbus.adaptador.avisos_entrada

                self.esperar(w, aviso_en_play)
                with w.candado:
                    self.assertIsNone(w.v.s.z)
                self.assertTrue(w.a_ejecutar.isChecked())
                sc.senales[0]["value"] = True
                self.esperar(w, lambda: w.modbus.en_marcha)
                self.comprobar_arranque(w, True)
            finally:
                w._desconectar_modbus()
                self.esperar(w, lambda: not w.modbus.activo)
                sc.cerrar()

    def test_SFIO_FIO2_08_play_directo_espera_el_catalogo_y_la_lectura(self):
        permiso = Event()
        catalogo = TransporteDirecto.catalogo

        def catalogo_pendiente(cliente):
            if not permiso.wait(4):
                raise TimeoutError("No se liberó el catálogo de prueba")
            return catalogo(cliente)

        with self.ventana() as w:
            sc = ServidorDirecto([senal("s-nuevo", "Seta", valor=True)])
            try:
                config = Configuracion(host="127.0.0.1", puerto=sc.puerto, modo="directo",
                                       uniones=[Union("Seta", "s-anterior", "Seta", "Bit", "input")])
                with patch.object(TransporteDirecto, "catalogo", catalogo_pendiente):
                    self.conectar(w, config)
                    w.a_ejecutar.setChecked(True)
                    with w.candado:
                        self.assertTrue(w.a_ejecutar.isChecked())
                        self.assertIsNone(w.v.s.z)
                    permiso.set()
                    self.esperar(w, lambda: w.modbus.en_marcha)
                self.comprobar_arranque(w, True)
            finally:
                permiso.set()
                w._desconectar_modbus()
                self.esperar(w, lambda: not w.modbus.activo)
                sc.cerrar()

    def test_SFIO_FIO2_07_modbus_decimal_escalado(self):
        def responder(p):
            return bytes([p[0], 2, 0, 25])

        modelo = M().var("Nivel", kind="decimal", scale=1).step("10", True).step("11")
        modelo.trans("paso", ["10"], ["11"], "Nivel = 0")
        with servidor(responder) as sc, self.ventana(modelo=modelo) as w:
            config = Configuracion(host="127.0.0.1", puerto=sc.puerto,
                                   senales=[Senal("Nivel", "input-register", 0, "UINT16", "10")])
            self.conectar(w, config)
            self.esperar(w, lambda: w.modbus.estado == "conectado")
            w.a_ejecutar.setChecked(True)
            self.esperar(w, lambda: w.modbus.en_marcha)
            with w.candado:
                s = w.v.s
                self.assertEqual(s.z.situation, {"10"})
                self.assertEqual(s.scenario.doc["initialInputs"], {"Nivel": "2.5"})
                fotos = [r for r in s.trace.records if r["kind"] == "instantanea"]
                self.assertEqual(fotos[0]["snapshot"]["values"], {"Nivel": "2.5"})
