"""Regresiones N2-C2 en la interfaz real de E/S."""
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtWidgets import QBoxLayout, QLabel, QPushButton

from escritorio import estilo
from escritorio.dialogo_base import DialogoBase
from escritorio.filtro_senales import ConfiguracionDirecta
from tools import hoja_contactos as hc


class InterfazES(unittest.TestCase):
    def contexto(self, ancho=640, alto=640):
        c = hc.Contexto(ancho, alto)
        self.addCleanup(c.cerrar)
        return c

    def test_modbus_plegado_y_desplegado(self):
        c = self.contexto()
        hc._configuracion(c, avanzado=False, realista=True)
        p = c.w.panel_es
        d = p.dialogo_config
        self.assertIsInstance(d, DialogoBase)
        antes = d.frameGeometry()
        self.assertEqual(p.fila_tarjetas.direction(), QBoxLayout.Direction.TopToBottom)
        self.assertTrue(c.w.frameGeometry().contains(antes))
        p.b_avanzado.click()
        hc._bombear(6)
        despues = d.frameGeometry()
        self.assertEqual(antes.topLeft(), despues.topLeft())
        self.assertEqual(antes.width(), despues.width())
        self.assertTrue(c.w.frameGeometry().contains(despues))
        self.assertTrue(d.pie.boton_aceptar.isVisible())
        self.assertFalse(p.zona_config.horizontalScrollBar().maximum())
        self.assertFalse(p.tabla.horizontalScrollBar().maximum())
        self.assertFalse(p.tabla.verticalHeader().isVisible())
        self.assertEqual(p.tabla.viewport().height() % p.tabla.rowHeight(0), 0)
        for col in (4, 5, 6, 7):
            self.assertFalse(p.tabla.isColumnHidden(col))
            self.assertGreater(p.tabla.cellWidget(0, col).visibleRegion().boundingRect().width(), 0)
        p.b_avanzado.click()
        hc._bombear()
        self.assertEqual(d.frameGeometry(), antes)

    def test_configuracion_directa_con_catalogo_largo_y_milisegundos(self):
        from servidor_directo_falso import senal
        c = self.contexto()
        p = hc._directo(c)
        p.directa.catalogo.append(senal("id" * 60, "Pulsador" * 50))
        d = ConfiguracionDirecta(p.directa)
        c.extras.append(d)
        d.show()
        hc._bombear()
        self.assertTrue(c.w.frameGeometry().contains(d.frameGeometry()))
        self.assertEqual(d.area_scroll.horizontalScrollBar().maximum(), 0)
        for spin in d.controles.values():
            self.assertEqual(spin.suffix(), " ms")
            linea = spin.lineEdit()  # el texto respira a la izquierda (relleno del estilo o margen propio, según Qt)
            self.assertGreaterEqual(linea.x() + linea.textMargins().left(), 6)
        self.assertIn("última lectura", d.b_ausentes.text())
        d.identidad.showPopup()
        hc._bombear()
        self.assertTrue(c.w.frameGeometry().contains(d.identidad.view().window().frameGeometry()))
        d.identidad.hidePopup()

    def test_contadores_y_pastilla_caben_conectados(self):
        c = self.contexto()
        hc._es(False)(c)
        p = c.w.panel_es
        altura_anterior = p.cabecera.height()
        p.ocupado(True)
        p.mostrar_estado("conectado", "Conectado")
        hc._bombear()
        self.assertEqual(p.cabecera.height(), altura_anterior)
        self.assertTrue(p.fila_alta.isAncestorOf(p.pastilla_conexion))
        for grupo, cifra, unidad in p.resumen.grupos:
            self.assertTrue(grupo.isVisible())
            for etiqueta in (cifra, unidad):
                rect = QRect(etiqueta.mapTo(p, QPoint()), etiqueta.size())
                self.assertTrue(p.rect().contains(rect))
                self.assertGreaterEqual(etiqueta.width(), etiqueta.fontMetrics().horizontalAdvance(etiqueta.text()))
            self.assertEqual(cifra.font().family(), estilo.FUENTE_MONO)
            self.assertNotEqual(unidad.font().family(), estilo.FUENTE_MONO)
        self.assertIn("salidas asignadas", p.resumen.text())
        self.assertTrue(p.b_desconectar.isVisible())

    def test_pastilla_y_selector_no_se_solapan_en_ambos_modos(self):
        c = self.contexto(768, 826)
        p = hc._directo(c)
        for indice in (0, 1):
            with self.subTest(modo=p.directa.selector.itemData(indice)):
                p.directa.selector.setCurrentIndex(indice)
                p.mostrar_estado("conectado", "Conectado")
                hc._bombear()
                pastilla = p.pastilla_conexion
                self.assertTrue(pastilla.isVisible())
                seleccion = p.directa.selector
                rect_selector = QRect(seleccion.mapTo(p.fila_alta, QPoint()), seleccion.size())
                self.assertLess(rect_selector.right(), pastilla.geometry().left())
                self.assertLess(pastilla.geometry().right(), p.b_configuracion.geometry().left())
                p.ocupado(True)
                hc._bombear()
                rect_selector.moveTopLeft(seleccion.mapTo(p.fila_alta, QPoint()))
                self.assertLess(rect_selector.right(), pastilla.geometry().left())
                self.assertTrue(p.b_desconectar.isVisible())
                p.ocupado(False)

    def test_lectura_directa_con_sangria_y_cifra_de_uniones(self):
        c = self.contexto()
        p = hc._directo(c)
        resumen = p.directa.resumen_escena
        self.assertTrue(resumen.isVisible())
        self.assertEqual(resumen.etiqueta.mapTo(p.cabecera, QPoint()).x(),
                         p.fila_alta.layout().contentsMargins().left())
        p.config.uniones *= 34
        p.directa.dibujar()
        _, cifra, unidad = p.resumen.grupos[0]
        self.assertEqual((cifra.text(), unidad.text()), ("34", "uniones"))
        self.assertEqual(cifra.font().family(), estilo.FUENTE_MONO)
        self.assertNotEqual(unidad.font().family(), estilo.FUENTE_MONO)

    def test_cabeceras_de_traer_senales_completas(self):
        c = self.contexto()
        hc._d_traer(True)(c)
        d = c.extras[-1]
        tabla, _ = d.tablas[0]
        cabecera = tabla.horizontalHeader()
        self.assertTrue(cabecera.defaultAlignment() & Qt.AlignmentFlag.AlignLeft)
        for columna, texto in ((1, "Señal de origen"), (2, "Variable del proyecto")):
            self.assertEqual(tabla.horizontalHeaderItem(columna).text(), texto)
            self.assertGreaterEqual(tabla.columnWidth(columna), cabecera.sectionSizeFromContents(columna).width())
        self.assertEqual(tabla.horizontalScrollBar().maximum(), 0)
        self.assertTrue(c.w.frameGeometry().contains(d.frameGeometry()))

    def test_traer_avisa_una_vez_y_oculta_correccion_sin_datos(self):
        c = self.contexto()
        with patch("conexion.servidor_web_simulador.estado", return_value="activo"):
            hc._d_traer(False)(c)
        d = c.extras[-1]
        avisos = [w for w in d.findChildren(QLabel) if w.isVisible() and "no responde" in w.text()]
        self.assertEqual(avisos, [d.ayuda_lectura.etiqueta])
        self.assertEqual(avisos[0].text().count("Ninguno"), 1)
        self.assertFalse(d.b_corregir.isVisible())
        self.assertFalse(d.b_traer.isEnabled())
        self.assertTrue(d.b_leer.isEnabled())

    def test_grupos_vacios_y_limpieza_sin_uniones(self):
        c = self.contexto()
        hc._d_traer(True)(c)
        d = c.extras[-1]
        d.grupo("Grupo vacío", [], True)
        tabla, _ = d.tablas[-1]
        botones = tabla.parentWidget().findChildren(QPushButton)
        self.assertTrue(all(b.isHidden() for b in botones if b.text() == "Marcar todas / ninguna"))
        d.controlador.panel.config.uniones.clear()
        d.otra_escena.rellenar()
        d.otra_escena.alternar()
        self.assertFalse(d.otra_escena.borrar_variables.isEnabled())
        self.assertFalse(d.otra_escena.tabla.isVisible())
        self.assertTrue(any(l.isVisible() and "No hay uniones" in l.text() for l in d.findChildren(QLabel)))


if __name__ == "__main__":
    unittest.main()
