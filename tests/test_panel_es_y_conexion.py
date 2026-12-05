"""Pruebas del panel de E/S, terminales, diálogo Traer y conexión Modbus/directa."""
from __future__ import annotations

import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(1, str(ROOT / "tests"))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if Path("C:/Windows/Fonts").is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

from grafcet.builder import M
from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QDialog, QLabel, QPushButton
    from conexion.configuracion import Configuracion, Senal
    from conexion.intercambio_directo import TransporteDirecto
    from conexion.uniones import Union
    from escritorio import estilo
    from escritorio.edicion import Edicion
    from escritorio.entradas_salidas import DelegadoVariable, NIVEL_ACTIVO, PanelES, ROL_ASIGNADA
    from escritorio.filtro_senales import ConfiguracionDirecta
    from escritorio.paleta_variables import TituloGrupo
    from escritorio.traer_celdas import ROL_AUTO
    from escritorio.traer_dialogo import DialogoTraer
    from grafcet.editor import Editor, new_grafcet_document
    from servidor_directo_falso import ServidorDirecto, senal


def _bombear(n: int = 5) -> None:
    app = QApplication.instance()
    for _ in range(n):
        app.processEvents()


@unittest.skipUnless(QT, "requiere PySide6")
class PanelESYConexionQt(BaseQt):
    def setUp(self):
        self._docs = tempfile.TemporaryDirectory()
        self.addCleanup(self._docs.cleanup)
        patcher = mock.patch("escritorio.carpetas.QStandardPaths.writableLocation", return_value=self._docs.name)
        patcher.start()
        self.addCleanup(patcher.stop)
        super().setUp()
        self.addCleanup(self.w.hide)

    def test_PC2_01_tarjetas_es_sin_subtitulos_repetidos(self):
        p = PanelES()
        self.addCleanup(p.deleteLater)
        p.cargar(M().var("s1").var("q1", "output").step("0", True).doc)
        from PySide6.QtWidgets import QLabel
        self.assertEqual(p.findChildren(QLabel, "subtituloTarjetaES"), [])

    def test_PC2_02_terminales_hueco_cable_y_quitar_junto_al_nombre(self):
        p = PanelES()
        self.addCleanup(p.deleteLater)
        self.addCleanup(p.hide)
        doc = M().var("a").var("b", "output").var("sensor_muy_largo_de_estacion_principal_01").step("0", True).doc
        cfg = Configuracion(senales=[
            Senal("a", "discrete", 0),
            Senal("sensor_muy_largo_de_estacion_principal_01", "discrete", 1),
            Senal("b", "coil", 0),
        ])
        p.cargar(doc, cfg)
        p.resize(1300, 720)
        p.show()
        QApplication.processEvents()
        tin = p.terminales[("discrete", 0)]
        tout = p.terminales[("coil", 0)]
        wire_in_left = tin.interior.geometry().left() - 10
        self.assertGreaterEqual(wire_in_left - tin.nombre.geometry().right(), 3)
        wire_out_right = tout.interior.geometry().right() + 11
        self.assertGreaterEqual(tout.nombre.geometry().left() - wire_out_right, 3)
        tin.b_quitar.show()
        tout.b_quitar.show()
        QApplication.processEvents()
        self.assertLessEqual(tin.nombre.geometry().left() - tin.b_quitar.geometry().right(), 12)
        self.assertLessEqual(tout.b_quitar.geometry().left() - tout.nombre.geometry().right(), 12)
        tlong = p.terminales[("discrete", 1)]
        tlong.b_quitar.show()
        QApplication.processEvents()
        self.assertGreaterEqual(tlong.b_quitar.x(), 0)
        self.assertGreater(tlong.nombre.width(), 0)

    def test_PC2_09_indicador_c_en_modbus_y_directa(self):
        p = PanelES()
        self.addCleanup(p.deleteLater)
        doc = M().var("sensor_muy_largo_10").var("sensor_muy_largo_20").step("0", True).doc
        p.cargar(doc, Configuracion(senales=[Senal("sensor_muy_largo_10", "discrete", 0)]))
        self.assertTrue(p.lista_entradas.item(0).data(ROL_ASIGNADA))
        self.assertFalse(p.lista_entradas.item(1).data(ROL_ASIGNADA))
        delegado = p.lista_entradas.itemDelegate()
        self.assertIsInstance(delegado, DelegadoVariable)
        w1 = delegado.texto_visible(p.lista_entradas.model().index(0, 0), 140)
        w2 = delegado.texto_visible(p.lista_entradas.model().index(1, 0), 140)
        self.assertLess(len(w1), len(w2))
        cfg_d = Configuracion(modo="directo", uniones=[Union("sensor_muy_largo_10", "id1", "Sensor 1", "Bit", "input")])
        p.cargar(doc, cfg_d)
        self.assertTrue(p.lista_entradas.item(0).data(ROL_ASIGNADA))
        self.assertFalse(p.lista_entradas.item(1).data(ROL_ASIGNADA))

    def test_PC3_04_conexion_directa_sin_parpadeo_y_protege_pendiente(self):
        p = PanelES()
        self.addCleanup(p.deleteLater)
        doc = M().var("s1").var("s2").var("q1", "output").step("0", True).doc
        u1 = Union("s1", "sig1", "Sensor 1", "Bit", "input")
        cfg = Configuracion(modo="directo", modelo=doc["id"], uniones=[u1])
        p.cargar(doc, cfg)
        cliente = TransporteDirecto(Configuracion(modo="directo", modelo=doc["id"], uniones=[u1]))
        cliente.senales = {
            "sig1": {"id": "sig1", "name": "Sensor 1", "type": "Bit", "kind": "Input"},
            "sig2": {"id": "sig2", "name": "Actuador 1", "type": "Bit", "kind": "Output"},
        }
        p.directa.refrescar_catalogo(cliente)
        _bombear()
        t1_antes = p.directa.dibujo.terminales["sig1"]
        t2_antes = p.directa.dibujo.terminales["sig2"]
        item_s1_antes = p.lista_entradas.item(0)

        p.directa.unir("q1", "sig2")
        _bombear()
        self.assertIs(p.directa.dibujo.terminales["sig1"], t1_antes)
        self.assertIs(p.directa.dibujo.terminales["sig2"], t2_antes)
        self.assertIs(p.lista_entradas.item(0), item_s1_antes)
        self.assertTrue(p.lista_salidas.item(0).data(ROL_ASIGNADA))
        self.assertEqual(t2_antes.nombre.text(), "q1")
        self.assertIsNotNone(p.directa._uniones_pendientes)

        # Un catálogo retrasado con el estado anterior [u1] no revierte q1 <-> sig2.
        cliente_viejo = TransporteDirecto(Configuracion(modo="directo", modelo=doc["id"], uniones=[u1]))
        cliente_viejo.senales = cliente.senales
        p.directa.refrescar_catalogo(cliente_viejo)
        _bombear()
        self.assertEqual(len(p.config.uniones), 2)
        self.assertEqual(p.directa.dibujo.terminales["sig2"].nombre.text(), "q1")

        # Cuando el cliente confirma la misma firma pendiente, _uniones_pendientes se limpia.
        cliente_ok = TransporteDirecto(
            Configuracion(
                modo="directo",
                modelo=doc["id"],
                uniones=[u1, Union("q1", "sig2", "Actuador 1", "Bit", "output")],
            )
        )
        cliente_ok.senales = cliente.senales
        p.directa.refrescar_catalogo(cliente_ok)
        self.assertIsNone(p.directa._uniones_pendientes)

        # Actualización de nivel en tiempo real en TerminalDirecto mantiene el mismo widget.
        p.mostrar_valores({"s1": True})
        self.assertEqual(t1_antes.led.nivel, NIVEL_ACTIVO)
        self.assertIs(p.directa.dibujo.terminales["sig1"], t1_antes)

    def test_PC3_10_alternar_directo_modbus_directo_repuebla_terminales(self):
        from escritorio.directa_marco import TerminalDirecto

        p = PanelES()
        self.addCleanup(p.deleteLater)
        doc = M().var("s1").var("q1", "output").step("0", True).doc
        u1 = Union("s1", "sig1", "Sensor 1", "Bit", "input")
        cfg_dir = Configuracion(modo="directo", modelo=doc["id"], uniones=[u1])
        cliente = TransporteDirecto(Configuracion(modo="directo", modelo=doc["id"], uniones=[u1]))
        cliente.senales = {
            "sig1": {"id": "sig1", "name": "Sensor 1", "type": "Bit", "kind": "Input"},
            "sig2": {"id": "sig2", "name": "Actuador 1", "type": "Bit", "kind": "Output"},
        }
        p.cargar(doc, cfg_dir)
        p.directa.refrescar_catalogo(cliente)
        _bombear()
        self.assertIn("s1", p.indicadores_listas)

        # Cambiar a Modbus y redibujar (destruye widgets Modbus al reconstruir o cambiar) y volver a Directo.
        p.directa.selector.setCurrentIndex(0)
        _bombear()
        self.assertIsNone(p.directa.dibujo._clave_layout)
        p.directa.selector.setCurrentIndex(1)
        _bombear()
        p.cargar(doc, cfg_dir)
        _bombear()
        self.assertTrue(p.terminales)
        self.assertTrue(all(isinstance(t, TerminalDirecto) for t in p.terminales.values()))
        self.assertIn("s1", p.indicadores_listas)
        # Simular cambio de estado ocupado y selección de clic sin RuntimeError en objetos C++.
        p.ocupado(True)
        p.ocupado(False)
        p._eleccion = ("variable", "s1")
        p._pintar_eleccion()
        self.assertTrue(p.indicadores_listas["s1"].isSelected())

    def test_PC4_04_c10_es_sin_boton_volver_y_retorno_por_pestana(self):
        w, _ = self.vacio()
        w.resize(1366, 768)
        w.show()
        _bombear()
        w.mostrar_es()
        _bombear()
        p = w.panel_es
        self.assertFalse(hasattr(p, "b_volver"))
        self.assertFalse(any("volver" in b.text().lower() for b in p.cabecera.findChildren(QPushButton)))
        QTest.mouseClick(w.pestanas_vistas, Qt.MouseButton.LeftButton, pos=w.pestanas_vistas.tabRect(0).center())
        _bombear()
        self.assertEqual(w.paginas_es.currentIndex(), 0)

    def test_PC4_05_c13_modbus_cabecera_en_una_fila_y_texto_conectado(self):
        doc = M().var("marcha").var("motor", "output").step("0", True).doc
        panel_vacio = PanelES()
        self.addCleanup(panel_vacio.close)
        panel_vacio.escalar("", "normal")
        self.assertTrue(panel_vacio.dialogo_config.styleSheet().startswith(estilo.hoja_global()))

        p = PanelES()
        self.addCleanup(p.close)
        p.escalar(estilo.hoja_global(), "normal")
        p.cargar(doc)
        for tamano in ((1366, 768), (960, 520)):
            p.resize(*tamano)
            p.show()
            _bombear(6)
            l = p.lienzo
            self.assertLessEqual(l.edicion_destino.sizeHint().width(), 2 * p.ancho_interior, tamano)
            self.assertLessEqual(abs(l.ip.y() - l.puerto.y()), 4, tamano)
            self.assertLessEqual(abs(l.puerto.y() - l.unidad.y()), 4, tamano)
            self.assertLess(l.ip.x(), l.puerto.x())
            self.assertLess(l.puerto.x(), l.unidad.x())
            self.assertEqual(p.destino.text(), "(192.168.1.133:502) · ID 1")
            self.assertNotIn("\n", p.destino.text())
            cab_size = l.cabecera_marco.size()
            p.ocupado(True)
            _bombear(4)
            self.assertEqual(l.cabecera_marco.size(), cab_size)
            p.ocupado(False)
            _bombear(4)

    def test_PC4_06_c15_traer_tabla_unica_con_sentido_auto_y_grupos_plegados(self):
        servidor = ServidorDirecto([
            senal("a", "Start Button"),
            senal("b", "Diffuse Sensor #1"),
            senal("c", "2nd Conveyor", papel="Output"),
            senal("i", "Simulador I/O (Running)", direccion=496),
        ])
        self.addCleanup(servidor.cerrar)
        ed = Edicion(Editor(new_grafcet_document("m")), "Prueba C15")
        panel = PanelES()
        self.addCleanup(panel.close)
        panel.directa.establecer_edicion(ed)
        panel.cargar(ed.ed.model, Configuracion(host="127.0.0.1", puerto=servidor.puerto, modo="directo"))
        d = DialogoTraer(panel.directa)
        self.addCleanup(d.reject)
        d.show()
        limite = time.monotonic() + 3
        while d.propuestas is None and time.monotonic() < limite:
            _bombear(1)
            time.sleep(0.005)
        self.assertIsNotNone(d.propuestas)
        self.assertEqual(len(d.tablas), 2)

        tabla, filas = d.tablas[0]
        self.assertEqual(
            [tabla.horizontalHeaderItem(c).text() for c in range(5)],
            ["Usar", "Señal de origen", "Variable del proyecto", "Sentido", "Tipo"],
        )
        self.assertEqual([tabla.item(r, 3).text() for r in range(3)], ["Entrada", "Entrada", "Salida"])
        idx_cambiado = next(r for r, f in enumerate(filas) if f.cambiado)
        self.assertTrue(bool(tabla.item(idx_cambiado, 2).data(ROL_AUTO)))
        self.assertTrue(d.leyenda_auto.isVisible())
        _bombear(4)
        self.assertFalse(tabla.verticalScrollBar().isVisible())
        self.assertGreaterEqual(
            tabla.columnWidth(2),
            tabla.horizontalHeader().fontMetrics().horizontalAdvance("Variable del proyecto"),
        )

        titulos = d.findChildren(TituloGrupo)
        self.assertEqual(len(titulos), 3)
        self.assertFalse(titulos[0].plegado)
        self.assertTrue(titulos[1].plegado)
        self.assertTrue(titulos[2].plegado)

    def test_PC4_07_c17_config_directa_abierta_una_fila_y_cancelar_aceptar(self):
        panel = PanelES()
        self.addCleanup(panel.close)
        doc = M().var("marcha").step("0", True).doc
        panel.cargar(doc, Configuracion(host="localhost", puerto=7410, modo="directo", modelo=doc["id"]))
        panel.directa.catalogo = [senal("s1", "Sensor 1"), senal("sys", "Simulador I/O (Run)", direccion=496)]
        panel.resize(1366, 768)
        d = ConfiguracionDirecta(panel.directa)
        self.addCleanup(d.close)
        d.show()
        _bombear()

        self.assertFalse(hasattr(d, "b_avanzado"))
        self.assertTrue(d.avanzado.isVisible())
        self.assertTrue(d.tabla.isVisible())
        p_spin, t_spin = d.controles["periodo_ms"], d.controles["timeout_ms"]
        self.assertLessEqual(abs(p_spin.y() - t_spin.y()), 2)
        self.assertLess(p_spin.x(), t_spin.x())
        self.assertLessEqual(abs(d.b_cancelar.y() - d.b_aceptar.y()), 2)
        self.assertLess(d.b_cancelar.x(), d.b_aceptar.x())
        self.assertEqual((d.b_cancelar.text(), d.b_aceptar.text()), ("Cancelar", "Aceptar"))

        p_spin.setValue(45)
        d.b_aceptar.click()
        self.assertEqual(d.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(d.config.periodo_ms, 45)

    def test_PC4_09_candado_preparar_carga_y_refresco_catalogo(self):
        from types import SimpleNamespace
        from conexion.coordinador import Coordinador
        from conexion.hilos import COORDINADOR, Candado, proteger
        from conexion.intercambio_directo import TransporteDirecto
        from escritorio.conexion_ventana import preparar_carga
        from escritorio.refresco_conexion import RefrescoConexion

        candado = Candado()
        coord = Coordinador()
        self.addCleanup(coord.cerrar)
        coord.estado = "conectado"
        coord.adaptador = SimpleNamespace(
            config=Configuracion(modo="modbus"),
            entradas=[],
            salidas=[],
            salidas_control=[],
            redondeos={},
        )
        proteger(coord, COORDINADOR, candado, "Coordinador")
        ciclo = mock.Mock()
        ventana = SimpleNamespace(modbus=coord, candado=candado, ciclo=ciclo)
        with mock.patch.dict(os.environ, {"GRAFCONNECT_COMPROBAR_HILOS": "1"}):
            # Re-proteger si la variable no estaba activa al construir, o aprovechar el entorno actual.
            proteger(coord, COORDINADOR, candado, "Coordinador")
            with candado.hilo_de_control():
                preparar_carga(ventana, Configuracion(modo="directo"))
        self.assertEqual(coord.estado, "cerrando")
        ciclo.despertar.assert_called_once()

        w, _ = self.vacio()
        doc = M().var("marcha").step("0", True).doc
        cfg = Configuracion(host="localhost", puerto=7410, modo="directo", modelo=doc["id"])
        w.panel_es.cargar(doc, cfg)
        cliente = TransporteDirecto(cfg)
        cliente.senales = {"s1": {"id": "s1", "name": "Marcha", "type": "Bit", "kind": "Input"}}
        with w.candado:
            w.modbus.cliente = cliente
            w.modbus.futuro = None
        estados_candado = []
        dibujar_orig = w.panel_es.directa.dibujar

        def spy_dibujar():
            estados_candado.append(w.candado.cogido_por_este_hilo())
            return dibujar_orig()

        with mock.patch.object(w.panel_es.directa, "dibujar", side_effect=spy_dibujar):
            RefrescoConexion(w).actualizar()
        self.assertEqual(estados_candado, [False])


if __name__ == "__main__":
    unittest.main()
