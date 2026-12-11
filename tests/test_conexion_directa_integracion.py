"""SCD: integración con la ventana y límites del encargo."""
import os
os.environ.setdefault("GRAFCONNECT_SIN_SIMULADOR_REAL", "1")  # E6: sin el auto.cfg ni el servidor web del equipo
from pathlib import Path
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication, QToolTip
from conexion.configuracion import ARCHIVO, Configuracion
from conexion.uniones import Union
from helpers_grafnet import fixture_grafnet
from servidor_directo_falso import ServidorDirecto, senal
from test_editor_cadenas import BaseQt


class VentanaDirecta(BaseQt):
    def test_SCD50_conectar_desde_la_ventana_y_cambiar_papel(self):
        w, e = self.vacio()
        e.nueva_variable("Marcha")
        e.nueva_variable("Motor", "output")
        servidor = ServidorDirecto([senal("s", "Pulsador", valor=True), senal("q", "Motor", papel="Output")])
        self.addCleanup(servidor.cerrar)
        self.addCleanup(w.modbus.cerrar)
        self.addCleanup(w.hide)
        w.mostrar_es()
        w.show()
        panel = w.panel_es
        panel.directa.selector.setCurrentIndex(1)
        panel.directa.host.setText("127.0.0.1")
        panel.directa.puerto.setValue(servidor.puerto)
        entrada, salida = e.ed.model["variables"]
        panel.config.uniones = [Union(entrada["id"], "s", "Pulsador", "Bit", "input"),
                                Union(salida["id"], "q", "Motor", "Bit", "output")]
        panel.directa.aplicar()
        w._conectar_modbus()
        self.esperar(lambda: w.modbus.estado == "conectado", w)
        self.assertEqual(w.modbus.muestra, {entrada["id"]: True})
        self.assertEqual(panel.directa.dibujo.fila_izq.count(), 1)
        e.cambiar_variable(entrada["id"], role="output")
        self.esperar(lambda: w.modbus.adaptador.entradas == [], w)
        self.assertEqual(w.modbus.estado, "conectado")
        self.assertIn("papel", panel.directa.dibujo.terminales["s"].toolTip())
        w._desconectar_modbus()
        self.esperar(lambda: w.modbus.estado == "desconectado", w)

    def _conectar_proyecto_directo(self):
        w, e = self.vacio()
        e.nueva_variable("Sensor 1")
        e.nueva_variable("Sensor 2")
        e.nueva_variable("Emisor", "output")
        servidor = ServidorDirecto([
            senal("s1", "Sensor 1", valor=True),
            senal("s2", "Sensor 2"),
            senal("q1", "Emisor", papel="Output"),
        ])
        self.addCleanup(servidor.cerrar)
        self.addCleanup(w.modbus.cerrar)
        self.addCleanup(w.hide)
        w.mostrar_es()
        w.show()
        panel = w.panel_es
        panel.directa.selector.setCurrentIndex(1)
        panel.directa.host.setText("127.0.0.1")
        panel.directa.puerto.setValue(servidor.puerto)
        v1, v2, v3 = e.ed.model["variables"]
        panel.config.uniones = [
            Union(v1["id"], "s1", "Sensor 1", "Bit", "input"),
            Union(v2["id"], "s2", "Sensor 2", "Bit", "input"),
            Union(v3["id"], "q1", "Emisor", "Bit", "output"),
        ]
        panel.directa.aplicar()
        w._conectar_modbus()
        self.esperar(lambda: w.modbus.estado == "conectado", w)
        return w, e, servidor

    def test_E24_nuevo_proyecto_limpia_es_desconecta_y_quita_ayudas(self):
        w, e, servidor = self._conectar_proyecto_directo()
        panel = w.panel_es
        panel.lista_salidas.setCurrentRow(0)
        QToolTip.showText(w.mapToGlobal(QPoint(10, 10)), "Emisor", w)
        w.statusBar().showMessage("Emisor")
        e.ed.dirty = False
        w.nuevo()
        self.esperar(lambda: not w.modbus.activo and w.modbus.estado == "desconectado", w)
        QApplication.processEvents()
        self.assertFalse(w.modbus.activo)
        self.assertEqual(w.modbus.estado, "desconectado")
        self.assertIsNone(w.modbus.futuro)
        self.assertFalse(panel.pastilla_conexion.isVisible())
        self.assertEqual(w._ultima_luz[0], "desconectado")
        self.assertEqual(panel.config.modo, "directo")
        self.assertEqual((panel.config.host, panel.config.puerto, panel.config.uniones), ("localhost", 7410, []))
        self.assertEqual((panel.directa.host.text(), panel.directa.puerto.value()), ("localhost", 7410))
        self.assertEqual((panel.lista_entradas.count(), panel.lista_salidas.count()), (0, 0))
        self.assertEqual((panel.badges["input"].text(), panel.badges["output"].text()), ("0", "0"))
        self.assertEqual(panel.directa.catalogo, [])
        self.assertFalse(panel.directa.catalogo_leido)
        self.assertEqual(panel.directa.dibujo.terminales, {})
        self.assertEqual(panel.indicadores, {})
        self.assertIsNone(panel._eleccion)
        self.assertEqual((panel.lista_entradas.selectedItems(), panel.lista_salidas.selectedItems()), ([], []))
        self.assertFalse(QToolTip.isVisible())
        self.assertEqual(w.statusBar().currentMessage(), "")
        self.assertEqual(w.botones, {})
        self.assertFalse(w.a_ejecutar.isChecked())
        self.assertEqual(w.modo, "editar")
        w.close()
        self.assertFalse(w.ciclo.vivo)

    def test_E24_abrir_proyecto_limpia_es_desconecta_y_carga_su_config(self):
        import tempfile
        from escritorio.edicion import Edicion
        w, e, servidor = self._conectar_proyecto_directo()
        panel = w.panel_es
        QToolTip.showText(w.mapToGlobal(QPoint(10, 10)), "Emisor", w)
        w.statusBar().showMessage("Emisor")
        with tempfile.TemporaryDirectory() as tmp:
            ed_b = Edicion.nuevo()
            ed_b.nueva_variable("OtraEntrada")
            ruta_b = Path(tmp) / "proyecto_b"
            ed_b.guardar(ruta_b)
            Configuracion(
                host="127.0.0.1",
                puerto=servidor.puerto + 1,
                modo="directo",
                modelo=ed_b.ed.model["id"],
            ).guardar(ruta_b / ARCHIVO, ed_b.ed.model)
            e.ed.dirty = False
            self.assertTrue(w.abrir_ruta(fixture_grafnet(ruta_b)))
            self.esperar(lambda: not w.modbus.activo and w.modbus.estado == "desconectado", w)
            QApplication.processEvents()
            self.assertFalse(w.modbus.activo)
            self.assertEqual(w.modbus.estado, "desconectado")
            self.assertIsNone(w.modbus.futuro)
            self.assertFalse(panel.pastilla_conexion.isVisible())
            self.assertEqual(w._ultima_luz[0], "desconectado")
            self.assertEqual((panel.config.host, panel.config.puerto), ("127.0.0.1", servidor.puerto + 1))
            self.assertEqual(panel.lista_entradas.count(), 1)
            self.assertEqual(panel.lista_entradas.item(0).text(), "OtraEntrada")
            self.assertEqual(panel.lista_salidas.count(), 0)
            self.assertEqual((panel.badges["input"].text(), panel.badges["output"].text()), ("1", "0"))
            self.assertEqual(panel.directa.catalogo, [])
            self.assertFalse(panel.directa.catalogo_leido)
            self.assertEqual(panel.directa.dibujo.terminales, {})
            self.assertEqual(panel.indicadores, {})
            self.esperar(lambda: not QToolTip.isVisible(), w)  # QToolTip.hideText() oculta con 300 ms de retraso (Qt)
            self.assertFalse(QToolTip.isVisible())
            self.assertEqual(w.statusBar().currentMessage(), "")
            w.close()
            self.assertFalse(w.ciclo.vivo)

    def esperar(self, condicion, ventana):
        limite = time.monotonic() + 4
        while not condicion():
            QApplication.processEvents()
            if time.monotonic() > limite:
                self.fail((ventana.modbus.estado, ventana.modbus.mensaje))
            time.sleep(0.002)


class Limites(unittest.TestCase):
    def test_SCD51_ficheros_del_encargo_sin_nombre_comercial(self):
        import json
        fichero = ROOT / "artifacts/conexion_directa/revision_i.json"
        if not fichero.exists():
            self.skipTest("falta artifacts/conexion_directa/revision_i.json (inventario de la 1.x, no versionado en la 2.0)")
        inventario = json.loads(fichero.read_text(encoding="utf-8"))
        marca = ARCHIVO.removeprefix("conexion-").removesuffix(".json")
        normalizar = lambda texto: "".join(c for c in texto.casefold() if c.isalnum())
        for nombre in inventario["archivos_codigo"]:
            with self.subTest(fichero=nombre):
                texto = (ROOT / nombre).read_text(encoding="utf-8")
                if nombre == "conexion/configuracion.py":
                    texto = texto.replace(f'ARCHIVO = "{ARCHIVO}"', "", 1)
                self.assertNotIn(normalizar(marca), normalizar(texto))


if __name__ == "__main__":
    unittest.main()
