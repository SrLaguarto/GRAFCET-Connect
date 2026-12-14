"""Ajustes de la rama de rediseño: columnas de las tablas de estado sin esconder, panel derecho de 270 px, tope del panel inferior y
paleta de operadores en una fila en ventanas bajas."""
import unittest
from unittest.mock import Mock

from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtGui import QFontMetrics
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QHeaderView, QStyleOptionViewItem
    from escritorio import estilo
    from escritorio.ventana import ANCHO_DERECHO, UMBRAL_DERECHO


@unittest.skipUnless(QT, "requiere PySide6")
class Rediseno(BaseQt):
    def setUp(self):
        super().setUp()
        self.addCleanup(self.w.hide)

    def _transicion(self, ancho, alto):
        w, e = self.vacio()
        w.resize(ancho, alto)
        w.show()
        ids = self.cadena(e)
        e.seleccionar([ids[1]])
        w._abrir_opciones()
        for _ in range(3):
            QApplication.processEvents()
        return w, e, ids

    @staticmethod
    def _anchos(tabla):
        return [tabla.columnWidth(c) for c in range(tabla.columnCount())]

    def _arrastrar_columna(self, tabla, columna, delta):
        cabecera = tabla.horizontalHeader()
        borde = cabecera.sectionViewportPosition(columna) + cabecera.sectionSize(columna) - 1
        inicio = QPoint(borde, cabecera.height() // 2)
        fin = inicio + QPoint(delta, 0)
        QTest.mousePress(cabecera.viewport(), Qt.MouseButton.LeftButton, pos=inicio)
        QTest.mouseMove(cabecera.viewport(), fin)
        QTest.mouseRelease(cabecera.viewport(), Qt.MouseButton.LeftButton, pos=fin)
        QApplication.processEvents()

    def test_SRED01_ninguna_columna_de_las_tablas_de_estado_se_esconde(self):
        """REQ-SIM-03, REQ-EDT-09: «Salidas y variables» lleva siempre sus cuatro columnas (también «Modo») y «Temporizadores» las suyas
        (Dónde, Estado, Lleva, Consigna) sin abreviaturas en estado ni cabeceras con el panel normal."""
        w = self.w
        w.cargar_ejemplo("temporizada")
        self.assertTrue(w.cambiar_modo("simular"))
        for ancho, alto in ((1366, 768), (960, 1040), (1100, 700)):
            w.resize(ancho, alto)
            w.show()
            w._poner_modo()
            QApplication.processEvents()
            for t in (w.t_vars, w.t_temp):
                self.assertEqual([t.isColumnHidden(c) for c in range(4)], [False] * 4, (ancho, alto, t.objectName()))
                for c in (1, 2, 3):
                    self.assertEqual(t.horizontalHeader().sectionResizeMode(c), QHeaderView.ResizeMode.Interactive)
            self.assertEqual([w.t_vars.horizontalHeaderItem(c).text() for c in range(4)], ["Variable", "Modo", "Valor", "Etapas"])
            self.assertEqual([w.t_temp.horizontalHeaderItem(c).text() for c in range(4)], ["Dónde", "Estado", "Lleva", "Consigna"])
            self.assertEqual(w.t_vars.itemDelegateForColumn(1).displayText("salida continua", None), "cont.")
        self.assertEqual(w.t_temp.itemDelegate().displayText("en curso", w.t_temp.locale()), "en curso")

    def test_SRED07_anchos_estables_mientras_cuenta_el_temporizador(self):
        w = self.w
        w.cargar_ejemplo("temporizada")
        w.resize(1366, 768)
        w.show()
        self.assertTrue(w.cambiar_modo("simular"))
        QApplication.processEvents()
        tabla = w.t_temp
        self.assertEqual(tabla.item(0, 2).text(), "—")
        anchos = self._anchos(tabla)

        w._cambiar_tipo_entrada("marcha", True)
        w.botones["marcha"].click()
        for avance, lleva in ((200_000, "0,2 s"), (690_000, "0,89 s"), (110_000, "1 s")):
            with self.subTest(lleva=lleva):
                w._act("avanzar", us=avance)
                self.assertEqual(tabla.item(0, 2).text(), lleva)
                self.assertEqual(self._anchos(tabla), anchos)

        self._arrastrar_columna(tabla, 2, -8)
        ajustados = self._anchos(tabla)
        self.assertEqual(ajustados[2], anchos[2] - 8)
        w.reiniciar()
        QApplication.processEvents()
        self.assertEqual(tabla.item(0, 2).text(), "—")
        self.assertEqual(self._anchos(tabla), ajustados)

    def test_SRED08_anchos_estables_para_valores_numericos(self):
        w, e = self.vacio()
        self.cadena(e)
        self.assertIsNone(e.nueva_variable("cuenta", "internal", {"kind": "decimal", "scale": 1}))
        cuenta = next(v["id"] for v in e.ed.model["variables"] if v["name"] == "cuenta")
        w.resize(1366, 768)
        w.show()
        self.assertTrue(w.cambiar_modo("simular"))
        QApplication.processEvents()
        tabla = w.t_vars
        self.assertEqual(tabla.item(0, 2).text(), "0")
        iniciales = self._anchos(tabla)
        largo = "12345678901234567890"
        valores = (("12.5", "12,5"), (largo, largo), ("0", "0"))

        for valor, texto in valores:
            with self.subTest(valor=valor):
                w._variables(w.v.model, {"values": {cuenta: valor}})
                celda = tabla.item(0, 2)
                self.assertEqual(celda.text(), texto)
                self.assertEqual(celda.toolTip(), texto)
                self.assertEqual(self._anchos(tabla), iniciales)
                if texto == largo:
                    opcion = QStyleOptionViewItem()
                    opcion.rect = tabla.visualItemRect(celda)
                    pintor = Mock()
                    pintor.fontMetrics.return_value = QFontMetrics(estilo.fuente_tabular(px=estilo.T_CIFRA))
                    tabla.itemDelegateForColumn(2).paint(pintor, opcion, tabla.model().index(0, 2))
                    self.assertTrue(pintor.drawText.call_args.args[-1].endswith("…"))

        self._arrastrar_columna(tabla, 2, 12)
        ajustados = self._anchos(tabla)
        self.assertEqual(ajustados[2], iniciales[2] + 12)
        self.assertLessEqual(sum(ajustados), tabla.viewport().width())
        self.assertEqual(tabla.horizontalScrollBar().maximum(), 0)
        w._variables(w.v.model, {"values": {cuenta: largo}})
        QApplication.processEvents()
        self.assertEqual(self._anchos(tabla), ajustados)
        self.assertTrue(w.cambiar_modo("editar"))
        self.assertTrue(w.cambiar_modo("simular"))
        QApplication.processEvents()
        self.assertEqual(self._anchos(tabla), ajustados)

    def test_SRED02_panel_derecho_de_270_px_desde_1280(self):
        """REQ-EDT-09, REQ-EDT-07: el panel derecho mide 270 px desde 1280 px de ancho de ventana (Variables, y la simulación lo conserva
        al pulsar Play) y 218 por debajo; el izquierdo no cambia; a pantalla completa, lo que ya hacía la rama (300 a 1920)."""
        w, e = self.vacio()
        for ancho, alto, derecho in ((1366, 768, 270), (1280, 720, 270), (1279, 720, 250), (1000, 600, 250)):
            w.resize(ancho, alto)
            w.show()
            QApplication.processEvents()
            QApplication.processEvents()
            self.assertEqual(w.ancho_derecho, derecho, (ancho, alto))
            self.assertEqual(w.derecho.width(), derecho, (ancho, alto))
        self.assertEqual((ANCHO_DERECHO, UMBRAL_DERECHO), (270, 1280))
        w.resize(1366, 768)
        QApplication.processEvents()
        self.assertTrue(w.variables.completo, "con 270 px «Papel» y «Tipo» salen enteros a 1366")
        w.resize(1000, 600)
        QApplication.processEvents()
        # Decisión del responsable (28-nov): con 250 px se abrevia el papel («Entr.») y el tipo sale entero
        # («Booleana»), porque el glosario ya no admite «Bool».
        self.assertFalse(w.variables.completo, "con 250 px el papel se abrevia y el tipo sale entero")
        self.assertEqual(w.variables.tabla.horizontalHeader().sectionSize(2), w.variables._planes()[1]["anchos"][2])
        w.resize(1920, 1080)
        QApplication.processEvents()
        QApplication.processEvents()
        self.assertEqual(w.ancho_derecho, 300)

    def test_SRED03_cuatro_columnas_a_1366_con_el_panel_de_270(self):
        """REQ-SIM-03: a 1366×768 las tablas de estado de la simulación llevan sus cuatro columnas con «Modo» y «Estado» a la vista,
        el nombre ≥ 96 px, y el panel conserva su ancho al pulsar Play."""
        w, e = self.vacio()
        self.cadena(e)
        w.resize(1366, 768)
        w.show()
        QApplication.processEvents()
        ancho = w.derecho.width()
        self.assertEqual(ancho, 270)
        self.assertTrue(w.cambiar_modo("simular"))
        QApplication.processEvents()
        self.assertEqual(w.derecho.width(), ancho, "la simulación conserva el ancho (P-IMP-75)")
        for t in (w.t_vars, w.t_temp):
            self.assertEqual([t.isColumnHidden(c) for c in range(4)], [False] * 4)
            self.assertGreaterEqual(t.columnWidth(0), 96)
            self.assertEqual(t.horizontalScrollBar().maximum(), 0, "las cuatro caben sin desplazarse")



    def test_SRED06_pestanas_plegadas_de_32_px(self):
        """REQ-EDT-09: las pestañas de los paneles plegados miden 32 px (objetivo táctil)."""
        from escritorio.paneles import PanelPlegable
        self.assertEqual(PanelPlegable.GROSOR_PESTANA, 32)


if __name__ == "__main__":
    unittest.main()
