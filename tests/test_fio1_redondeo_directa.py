"""Pruebas de aceptación FIO1: redondeo Decimal→Int en conexión directa, y avisos."""
from decimal import Decimal
from fractions import Fraction
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest

os.environ.setdefault("GRAFCONNECT_SIN_SIMULADOR_REAL", "1")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from conexion.adaptador_directo import AdaptadorDirecto
from conexion.configuracion import Configuracion
from conexion.coordinador import Coordinador
from conexion.intercambio_directo import TransporteDirecto
from conexion.uniones import Union, aviso_decimal_entero, avisos_redondeo_directo
from grafcet import expressions as ex
from grafcet.diagnostics import DiagnosticError
from grafcet.persistence import add_document, new_project, open_project, save_project
from grafcet.values import INT64_MAX, INT64_MIN
from grafcet.view import Vista
from helpers import M, session
from servidor_directo_falso import ServidorDirecto, senal

try:
    from PySide6.QtWidgets import QApplication
    from escritorio.bloques import Motor, Programador, arbol_a_texto, texto_a_arbol_valor
    from escritorio.entradas_salidas import PanelES
    from test_editor_cadenas import BaseQt
    QT = True
except ImportError:
    QT = False


def _esperar_coord(coordinador, condicion, ejecutar=False):
    limite = time.monotonic() + 3.0
    while not condicion():
        coordinador.tick(ejecutar)
        if time.monotonic() >= limite:
            raise AssertionError((coordinador.estado, coordinador.mensaje, coordinador.fase))
        time.sleep(0.002)


class RedondeoIntercambioDirecto(unittest.TestCase):
    def test_FIO1_01_escribir_redondea_decimal_en_senal_int_y_respeta_float_y_entera(self):
        servidor = ServidorDirecto([
            senal("s_int", "Visor peso", tipo="Int", papel="Output", valor=0),
            senal("s_flt", "Consigna", tipo="Float", papel="Output", valor=0.0),
            senal("s_ent", "Contador", tipo="Int", papel="Output", valor=0),
        ])
        self.addCleanup(servidor.cerrar)
        m = (
            M()
            .var("visor", "output", "decimal", scale=2)
            .var("consigna", "output", "decimal", scale=2)
            .var("contador", "output", "int")
            .step("E0", True)
        )
        config = Configuracion(host="127.0.0.1", puerto=servidor.puerto, modo="directo")
        config.uniones = [
            Union("visor", "s_int", "Visor peso", "Int", "output"),
            Union("consigna", "s_flt", "Consigna", "Float", "output"),
            Union("contador", "s_ent", "Contador", "Int", "output"),
        ]
        transporte = TransporteDirecto(config)
        self.addCleanup(transporte.cerrar)
        adaptador = AdaptadorDirecto(config, session(m.compile()))
        transporte.preparar(adaptador, m.doc)

        for entrada, esperado in (
            (9.6, 10),
            (-2.5, -3),
            (2.5, 3),
            (Decimal("9.6"), 10),
            (Fraction(-5, 2), -3),
        ):
            with self.subTest(entrada=entrada):
                res = transporte.escribir(
                    adaptador.salidas,
                    {"visor": entrada, "consigna": 9.6, "contador": 7},
                    forzar=True,
                )
                self.assertEqual(res["visor"], esperado)
                self.assertIs(type(res["visor"]), int)
                self.assertEqual(servidor.senales[0]["value"], esperado)
                self.assertIs(type(servidor.senales[0]["value"]), int)
                self.assertEqual(servidor.senales[1]["value"], 9.6)
                self.assertEqual(servidor.senales[2]["value"], 7)
                self.assertIs(type(servidor.senales[2]["value"]), int)

    def test_FIO1_02_ciclo_directo_calcula_decimal_y_envia_entero_redondeado(self):
        servidor = ServidorDirecto([
            senal("i_peso", "Peso", tipo="Float", papel="Input", valor=4.8),
            senal("q_visor", "Visor peso", tipo="Int", papel="Output", valor=0),
        ])
        self.addCleanup(servidor.cerrar)
        m = (
            M()
            .var("Peso", "input", "decimal", scale=2)
            .var("visor", "output", "decimal", scale=2)
            .step("E0", True)
            .step("E1")
            .trans("t1", ["E0"], ["E1"], "Peso > 0")
            .stored("E1", "visor", "activation", "Peso * 2")
        )
        m.doc["variables"][1]["name"] = "Visor peso"
        config = Configuracion(host="127.0.0.1", puerto=servidor.puerto, periodo_ms=5, modo="directo")
        config.uniones = [
            Union("Peso", "i_peso", "Peso", "Float", "input"),
            Union("visor", "q_visor", "Visor peso", "Int", "output"),
        ]
        coord = Coordinador()
        self.addCleanup(coord.cerrar)
        sesion = session(m.compile())
        coord.iniciar(config, sesion, documento=m.doc)
        _esperar_coord(coord, lambda: coord.estado == "conectado")
        _esperar_coord(coord, lambda: servidor.senales[1]["value"] == 10, ejecutar=True)
        self.assertIs(type(servidor.senales[1]["value"]), int)
        self.assertEqual(avisos_redondeo_directo(config, m.doc)[0][2], aviso_decimal_entero("Visor peso", "Visor peso"))


class FormuladorYAvisosDirecta(BaseQt):
    def test_FIO1_08_aviso_al_unir_y_al_validar_play_sin_bloquear_y_sin_aviso_si_cuadran(self):
        servidor = ServidorDirecto([
            senal("i_peso", "Peso", tipo="Float", papel="Input", valor=4.8),
            senal("q_visor", "Visor peso", tipo="Int", papel="Output", valor=0),
            senal("q_ent", "Contador", tipo="Int", papel="Output", valor=0),
        ])
        self.addCleanup(servidor.cerrar)
        w, e = self.vacio()
        self.addCleanup(w.modbus.cerrar)
        self.addCleanup(w.hide)
        v_peso = e.ed.add_variable("Peso", "input", {"kind": "decimal", "scale": 2})
        v_visor = e.ed.add_variable("Visor peso", "output", {"kind": "decimal", "scale": 2})
        v_ent = e.ed.add_variable("Contador", "output", {"kind": "int"})
        s0 = e.ed.add_step("g", "0", True, at=(100, 80))
        s1 = e.ed.add_step("g", "1", False, at=(100, 200))
        e.ed.add_transition("g", "Peso > 0", pre=[s0], post=[s1], at=(100, 140))
        e.ed.add_stored_action(s1, v_visor, "activation", "Peso * 2")
        e.cambia()
        w.mostrar_es()
        w.show()
        panel = w.panel_es
        panel.directa.selector.setCurrentIndex(1)
        panel.directa.host.setText("127.0.0.1")
        panel.directa.puerto.setValue(servidor.puerto)
        panel.directa.catalogo = list(servidor.senales)
        panel.directa.catalogo_leido = True

        # Tipos que cuadran: sin aviso al unir ni al validar
        panel.directa.unir(v_peso, "i_peso")
        panel.directa.unir(v_ent, "q_ent")
        QApplication.processEvents()
        self.assertFalse(panel.directa.resumen_escena.isVisible())
        self.assertEqual(w.lista_diag.count(), 0)

        # Decimal unido a señal Int: avisa al unir, al validar y al pulsar Play, sin bloquear
        panel.directa.unir(v_visor, "q_visor")
        QApplication.processEvents()
        self.assertTrue(panel.directa.resumen_escena.isVisible())
        texto_union = panel.directa.resumen_escena.etiqueta.text()
        self.assertIn("Visor peso", texto_union)
        self.assertIn("redondeado", texto_union)
        self.assertEqual(panel.config.uniones[-1].motivo, "")
        self.assertIn("redondeado", panel.directa.dibujo.terminales["q_visor"].toolTip())

        # Validación en edición: aparece aviso no bloqueante
        self.assertEqual(w.lista_diag.count(), 1)
        self.assertIn("Visor peso", w.lista_diag.item(0).text())
        self.assertIn("se puede simular", w.l_resumen.text().lower())

        # Conectar y pulsar Play: funciona y envía 10, avisando en barra de estado
        w._conectar_modbus()
        limite = time.monotonic() + 4.0
        while w.modbus.estado != "conectado":
            QApplication.processEvents()
            if time.monotonic() > limite:
                self.fail((w.modbus.estado, w.modbus.mensaje))
            time.sleep(0.005)
        w.a_ejecutar.setChecked(True)
        limite = time.monotonic() + 4.0
        while servidor.senales[1]["value"] != 10:
            QApplication.processEvents()
            if time.monotonic() > limite:
                self.fail((w.modbus.estado, w.modbus.mensaje, servidor.senales))
            time.sleep(0.005)
        self.assertEqual(w.modo, "simular")
        self.assertIn("Visor peso", w.statusBar().currentMessage())
        self.assertIn("redondeado", w.statusBar().currentMessage())
        self.assertIs(type(servidor.senales[1]["value"]), int)
        w.a_ejecutar.setChecked(False)
        w._desconectar_modbus()
        limite = time.monotonic() + 4.0
        while w.modbus.estado != "desconectado":
            QApplication.processEvents()
            if time.monotonic() > limite:
                self.fail((w.modbus.estado, w.modbus.mensaje))
            time.sleep(0.005)


if __name__ == "__main__":
    unittest.main()
