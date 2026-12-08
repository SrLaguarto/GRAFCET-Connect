"""Ajustes de la rama de rediseño: columnas de las tablas de estado sin esconder, panel derecho de 270 px, tope del panel inferior y
paleta de operadores en una fila en ventanas bajas."""
import unittest
from unittest.mock import patch

from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtWidgets import QApplication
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

    def test_SRED01_ninguna_columna_de_las_tablas_de_estado_se_esconde(self):
        """REQ-SIM-03, REQ-EDT-09: «Salidas y variables» lleva siempre sus cuatro columnas (también «Modo») y «Temporizadores» las suyas
        (Dónde, Estado, Lleva, Consigna) sin abreviaturas en estado ni cabeceras con el panel normal."""
        w, e = self.vacio()
        for ancho, alto in ((1366, 768), (960, 1040), (1100, 700)):
            w.resize(ancho, alto)
            w.show()
            w._poner_modo()
            QApplication.processEvents()
            for t in (w.t_vars, w.t_temp):
                self.assertEqual([t.isColumnHidden(c) for c in range(4)], [False] * 4, (ancho, alto, t.objectName()))
            self.assertEqual([w.t_vars.horizontalHeaderItem(c).text() for c in range(4)], ["Variable", "Modo", "Valor", "Etapas"])
            self.assertEqual([w.t_temp.horizontalHeaderItem(c).text() for c in range(4)], ["Dónde", "Estado", "Lleva", "Consigna"])
            for plan in w._planes_vars() + w._planes_temp():
                self.assertTrue(all(px > 0 for px in plan["anchos"].values()), "ningún plan esconde una columna")
        # Sin abreviaturas ambiguas («cont.»): «en curso» entero en Temporizadores y «continua» en ancho normal
        self.assertEqual(len(w._planes_temp()), 1)
        w._elegir_plan_temp(w._planes_temp()[0])
        self.assertEqual(w.t_temp.itemDelegateForColumn(1).displayText("en curso", None), "en curso")
        w._elegir_plan_vars(w._planes_vars()[0])
        self.assertEqual(w.t_vars.itemDelegateForColumn(1).displayText("salida continua", None), "continua")
        w._elegir_plan_vars(w._planes_vars()[1])
        self.assertEqual(w.t_vars.itemDelegateForColumn(1).displayText("salida continua", None), "cont.")

    def test_SRED07_anchos_estables_mientras_cuenta_el_temporizador(self):
        w = self.w
        w.cargar_ejemplo("temporizada")
        w.resize(1366, 768)
        w.show()
        self.assertTrue(w.cambiar_modo("simular"))
        QApplication.processEvents()
        tabla = w.t_temp
        self.assertEqual(tabla.item(0, 2).text(), "—")
        anchos = [tabla.columnWidth(c) for c in range(4)]

        w._cambiar_tipo_entrada("marcha", True)
        w.botones["marcha"].click()
        reparto = w._reparto[1]
        with patch.object(reparto, "planes", wraps=reparto.planes) as planes:
            for avance, lleva in ((200_000, "0,2 s"), (690_000, "0,89 s"), (110_000, "1 s")):
                with self.subTest(lleva=lleva):
                    w._act("avanzar", us=avance)
                    self.assertEqual(tabla.item(0, 2).text(), lleva)
                    self.assertEqual([tabla.columnWidth(c) for c in range(4)], anchos)
            planes.assert_not_called()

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
        inicial = tabla.columnWidth(2)
        self.assertLessEqual(sum(tabla.columnWidth(c) for c in range(4)), tabla.viewport().width())
        anterior = inicial
        _, cifras, _ = w._medidas_tabla(tabla)
        reparto = w._reparto[0]
        valores = (("12.5", "12,5"), ("-9223372036854775808", "-9223372036854775808"), ("0", "0"))

        for valor, texto in valores:
            with self.subTest(valor=valor):
                necesario = cifras.horizontalAdvance(texto) + 8
                with patch.object(reparto, "planes", wraps=reparto.planes) as planes:
                    w._variables(w.v.model, {"values": {cuenta: valor}})
                    if necesario <= anterior:
                        planes.assert_not_called()
                celda = tabla.item(0, 2)
                self.assertEqual(celda.text(), texto)
                self.assertEqual(celda.toolTip(), texto)
                self.assertEqual(tabla.columnWidth(2), max(anterior, necesario))
                anterior = tabla.columnWidth(2)

        self.assertGreater(anterior, inicial)
        w.reiniciar()
        QApplication.processEvents()
        self.assertEqual(tabla.item(0, 2).text(), "0")
        self.assertEqual(tabla.columnWidth(2), inicial)

        w._variables(w.v.model, {"values": {cuenta: valores[1][0]}})
        self.assertGreater(tabla.columnWidth(2), inicial)
        self.assertTrue(w.cambiar_modo("editar"))
        self.assertLessEqual(tabla.columnWidth(2), inicial)
        self.assertTrue(w.cambiar_modo("simular"))
        self.assertEqual(tabla.columnWidth(2), inicial)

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
