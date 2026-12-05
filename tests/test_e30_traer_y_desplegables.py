"""Pruebas E30: señales nuevas arriba en Traer E/S y desplegables pegados a su caja."""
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

from PySide6.QtCore import QPoint, QPointF, QRect, Qt
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from conexion.configuracion import Configuracion
from conexion.uniones import Union
from escritorio import estilo
from escritorio.acciones import _ComboVariable
from escritorio.conexion_directa import _SelectorModo
from escritorio.diagrama import SelectorAccion
from escritorio.entradas_salidas import _ComboConfiguracion
from escritorio.menu_variable import ROL_PAPEL, ROL_TIPO
from escritorio.traer_dialogo import DialogoTraer
from escritorio.traer_modelo import Propuestas, traer
from servidor_directo_falso import ServidorDirecto, senal
from test_editor_cadenas import BaseQt, QT


class _PantallaFalsa:
    def __init__(self, rect: QRect) -> None:
        self._rect = rect

    def availableGeometry(self) -> QRect:  # noqa: N802
        return QRect(self._rect)


@unittest.skipUnless(QT, "Falta PySide6")
class PruebasE30TraerYDesplegables(BaseQt):
    def _esperar(self, condicion, limite_s=4.0):
        limite = time.monotonic() + limite_s
        while not condicion():
            QApplication.processEvents()
            if time.monotonic() > limite:
                self.fail("Tiempo de espera agotado")
            time.sleep(0.005)

    def _preparar_mixto(self):
        catalogo = [
            senal("in_ya_1", "Sensor 1", papel="Input"),
            senal("in_new_1", "Sensor nuevo A", papel="Input"),
            senal("in_ya_2", "Sensor 2", papel="Input"),
            senal("in_new_2", "Sensor nuevo B", papel="Input"),
            senal("out_ya_1", "Motor 1", papel="Output"),
            senal("out_new_1", "Motor nuevo", papel="Output"),
            senal("int_ya_1", "Factory I/O (Run)", papel="Input", direccion=240),
            senal("int_new_1", "Factory I/O (Pause)", papel="Input", direccion=496),
        ]
        servidor = ServidorDirecto(catalogo)
        self.addCleanup(servidor.cerrar)
        w, e = self.vacio()
        self.addCleanup(w.modbus.cerrar)
        self.addCleanup(w.hide)
        v_in1 = e.ed.add_variable("Sensor_1", "input", {"kind": "bool"})
        v_in2 = e.ed.add_variable("Sensor_2", "input", {"kind": "bool"})
        v_out1 = e.ed.add_variable("Motor_1", "output", {"kind": "bool"})
        v_int1 = e.ed.add_variable("Run", "input", {"kind": "bool"})
        w.resize(1366, 768)
        w.mostrar_es()
        w.show()
        QApplication.processEvents()
        panel = w.panel_es
        panel.directa.selector.setCurrentIndex(1)
        panel.directa.host.setText("127.0.0.1")
        panel.directa.puerto.setValue(servidor.puerto)
        panel.config.uniones = [
            Union(v_in1, "in_ya_1", "Sensor 1", "Bit", "input"),
            Union(v_in2, "in_ya_2", "Sensor 2", "Bit", "input"),
            Union(v_out1, "out_ya_1", "Motor 1", "Bit", "output"),
            Union(v_int1, "int_ya_1", "Factory I/O (Run)", "Bit", "input"),
        ]
        panel.config.filtro_senales = [{"id": "int_new_1", "excluir": False}]
        return w, e, servidor, panel, catalogo

    def test_E30_01_senales_nuevas_primero_en_cada_grupo_y_trae_correctas(self):
        w, e, servidor, panel, catalogo = self._preparar_mixto()
        propuestas = Propuestas(e, panel.config, catalogo, incluir_sugerencias=False)
        self.assertEqual(
            [f.senal["id"] for f in propuestas.filas],
            ["in_new_1", "in_new_2", "out_new_1", "int_new_1", "in_ya_1", "in_ya_2", "out_ya_1", "int_ya_1"],
        )
        # Desmarcar la primera nueva: debe seguir en el bloque de nuevas
        propuestas.filas[0].marcada = False
        dialogo = DialogoTraer(panel.directa)
        self.addCleanup(dialogo.reject)
        dialogo.show()
        self._esperar(lambda: dialogo.propuestas is not None and len(dialogo.tablas) == 2)

        tabla_escena, filas_escena = dialogo.tablas[0]
        tabla_internas, filas_internas = dialogo.tablas[1]
        self.assertEqual(
            [f.senal["id"] for f in filas_escena],
            ["in_new_1", "in_new_2", "out_new_1", "in_ya_1", "in_ya_2", "out_ya_1"],
        )
        self.assertEqual(
            [tabla_escena.item(r, 1).text() for r in range(tabla_escena.rowCount())],
            ["Sensor nuevo A", "Sensor nuevo B", "Motor nuevo", "Sensor 1", "Sensor 2", "Motor 1"],
        )
        self.assertEqual([f.senal["id"] for f in filas_internas], ["int_ya_1"])

        # Desmarcar la primera fila desde la tabla y comprobar que se traen las correctas con sus nombres
        tabla_escena.cellWidget(0, 0).setChecked(False)
        QApplication.processEvents()
        dialogo.propuestas.filas[1].nombre = "Sensor_nuevo_B"
        traer(dialogo.propuestas, panel.directa.historial)
        nombres = {v["name"] for v in e.ed.model["variables"]}
        self.assertNotIn("Sensor nuevo A", nombres)
        self.assertIn("Sensor_nuevo_B", nombres)
        self.assertIn("Motor nuevo", nombres)

        # Desplazar abajo y pulsar Volver a leer: vuelve arriba
        dialogo.area_scroll.verticalScrollBar().setValue(50)
        tabla_escena.verticalScrollBar().setValue(2)
        dialogo.leer()
        self._esperar(lambda: dialogo.b_leer.isEnabled() and len(dialogo.tablas) == 2)
        QApplication.processEvents()
        self.assertEqual(dialogo.area_scroll.verticalScrollBar().value(), 0)
        self.assertEqual(dialogo.tablas[0][0].verticalScrollBar().value(), 0)

    def _poblar_40_variables(self, combo):
        for i in range(40):
            nombre = f"var_{i:02d}"
            combo.addItem(nombre, nombre)
            combo.setItemData(i, "output" if i < 20 else "internal", ROL_PAPEL)
            combo.setItemData(i, "Booleana", ROL_TIPO)
        combo.setCurrentIndex(20)

    def _comprobar_pegado_a_caja(self, combo, pantalla_rect):
        marco = combo.view().window()
        combo.showPopup()
        QApplication.processEvents()
        self.assertTrue(marco.isVisible())
        origen = combo.mapToGlobal(QPoint(0, 0))
        caja_top = origen.y()
        caja_abajo = caja_top + combo.height()
        hueco_abajo = pantalla_rect.bottom() - caja_abajo + 1
        hueco_arriba = caja_top - pantalla_rect.top()
        geo = marco.geometry()
        self.assertGreaterEqual(geo.left(), pantalla_rect.left())
        self.assertLessEqual(geo.right(), pantalla_rect.right())
        self.assertGreaterEqual(geo.top(), pantalla_rect.top())
        self.assertLessEqual(geo.bottom(), pantalla_rect.bottom())
        if geo.top() == caja_abajo:
            # Debajo, pegada a la caja
            self.assertEqual(geo.top(), caja_abajo)
            if hueco_abajo < 300:
                self.assertGreaterEqual(hueco_abajo, hueco_arriba)
                self.assertLessEqual(geo.height(), hueco_abajo)
        else:
            # Encima, tocándola (sin solapar ni dejar hueco)
            self.assertEqual(geo.bottom() + 1, caja_top, f"Lista separada de su caja: {geo} vs caja_top={caja_top}")
            if hueco_arriba < 300:
                self.assertGreater(hueco_arriba, hueco_abajo)
                self.assertLessEqual(geo.height(), hueco_arriba)
        combo.hidePopup()
        QApplication.processEvents()

    def test_E30_02_desplegables_pegados_a_su_caja_arriba_medio_abajo_y_escalas(self):
        pantalla = QRect(0, 0, 850, 1019)
        app = QApplication.instance()
        hoja_previa = app.styleSheet()
        app.setStyleSheet(estilo.hoja_global())
        self.addCleanup(app.setStyleSheet, hoja_previa)
        for escala in ("normal", "grande"):
            estilo.activar_escala(escala)
            self.addCleanup(estilo.activar_escala, "normal")
            for clase in (_ComboVariable, SelectorAccion, _SelectorModo):
                ventana = QWidget()
                ventana.resize(850, 1019)
                ventana.move(0, 0)
                lay = QVBoxLayout(ventana)
                lay.setContentsMargins(20, 10, 20, 10)
                arriba = clase()
                lay.addWidget(arriba)
                lay.addStretch(1)
                medio = clase()
                lay.addWidget(medio)
                lay.addStretch(1)
                abajo = clase()
                lay.addWidget(abajo)
                for combo in (arriba, medio, abajo):
                    if isinstance(combo, _SelectorModo):
                        combo.addItem("Modbus TCP/IP", "modbus")
                        combo.addItem("Conexión directa (simulador de fábricas)", "directo")
                        combo.setCurrentIndex(1)
                    else:
                        self._poblar_40_variables(combo)
                ventana.show()
                QApplication.processEvents()
                with patch.object(QWidget, "screen", return_value=_PantallaFalsa(pantalla)):
                    for combo in (arriba, medio, abajo):
                        self._comprobar_pegado_a_caja(combo, pantalla)
                ventana.hide()

    def test_E30_03_recorta_alto_al_lado_con_mas_hueco_si_no_cabe_entera(self):
        pantalla = QRect(0, 0, 850, 360)
        ventana = QWidget()
        ventana.resize(850, 360)
        ventana.move(0, 0)
        lay = QVBoxLayout(ventana)
        lay.setContentsMargins(20, 120, 20, 20)
        combo = _ComboVariable()
        self._poblar_40_variables(combo)
        lay.addWidget(combo)
        lay.addStretch(1)
        ventana.show()
        QApplication.processEvents()
        with patch.object(QWidget, "screen", return_value=_PantallaFalsa(pantalla)):
            combo.showPopup()
            QApplication.processEvents()
            marco = combo.view().window()
            origen = combo.mapToGlobal(QPoint(0, 0))
            caja_abajo = origen.y() + combo.height()
            hueco_abajo = pantalla.bottom() - caja_abajo + 1
            self.assertEqual(marco.geometry().top(), caja_abajo)
            self.assertEqual(marco.geometry().height(), hueco_abajo)
            combo.hidePopup()
        ventana.hide()

    def test_E33_combo_configuracion_dentro_de_ventana_cerca_del_borde_inferior(self):
        pantalla = QRect(0, 0, 1200, 900)
        ventana = QWidget()
        ventana.resize(420, 320)
        ventana.move(40, 40)
        lay = QVBoxLayout(ventana)
        lay.setContentsMargins(20, 20, 20, 10)
        lay.addStretch(1)
        combo = _ComboConfiguracion()
        for i in range(15):
            combo.addItem(f"opcion_{i:02d}", i)
        lay.addWidget(combo)
        ventana.show()
        QApplication.processEvents()
        with patch.object(QWidget, "screen", return_value=_PantallaFalsa(pantalla)):
            combo.showPopup()
            QApplication.processEvents()
            marco = combo.view().window()
            self.assertTrue(marco.isVisible())
            ventana_global = QRect(ventana.mapToGlobal(QPoint(0, 0)), ventana.size())
            geo = marco.geometry()
            self.assertTrue(ventana_global.contains(geo))
            caja_top = combo.mapToGlobal(QPoint(0, 0)).y()
            self.assertEqual(geo.bottom() + 1, caja_top)
            combo.hidePopup()
        ventana.hide()
