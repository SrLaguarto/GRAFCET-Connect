"""Regresiones del inspector de Planos, E/S directa, Variables y ayuda de errores."""
import os
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, Qt
    from PySide6.QtGui import QColor, QHelpEvent
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QMessageBox, QToolTip

    from escritorio import estilo
    from escritorio.ayuda_diagnostico import AyudaDiagnostico
    from tools import hoja_contactos as HC
except ImportError:
    QT = False
else:
    QT = True


@unittest.skipUnless(QT, "requiere PySide6")
class RetoquesE8(unittest.TestCase):
    def setUp(self):
        HC.aplicacion()
        self.enterContext(HC._sin_cuadros())

    def _contexto(self, ancho=1366, alto=768):
        contexto = HC.Contexto(ancho, alto)
        self.addCleanup(contexto.cerrar)
        return contexto

    def _inspector(self, editor, abierto):
        self.assertTrue(editor.panel_inspector.isVisible())
        self.assertEqual(editor.marco_inspector.isVisible(), abierto)
        self.assertEqual(editor.propiedades.isVisible(), abierto)
        self.assertEqual(editor.b_plegar_inspector.isVisible(), abierto)
        self.assertEqual(editor.pestana_inspector.isVisible(), not abierto)

    def _plano_con_texto(self, abierto):
        contexto = self._contexto()
        HC._planos(True)(contexto)
        w = contexto.w
        panel = w.panel_planos
        editor = panel.editor
        editor.establecer_plantilla({
            "version": 1, "size": [210, 297], "source": "Texto",
            "primitives": [{"kind": "text", "text": "Inicial", "x": 30, "y": 60, "height": 3}],
        })
        textos = editor.editor_textos
        textos.elegir(0)
        textos.contenido.setPlainText("Texto escrito en el plano")
        panel.plegar_inspector(abierto)
        HC._bombear()
        self._inspector(editor, abierto)
        return w, editor

    def _probar_salida_plantilla(self, via, abierto):
        w, editor = self._plano_con_texto(abierto)
        panel = w.panel_planos
        textos = editor.editor_textos

        editor.a_editar_plantilla.trigger()
        HC._bombear()
        self.assertTrue(editor.editando_plantilla)
        self._inspector(editor, True)
        self.assertIs(editor.propiedades.currentWidget(), textos.panel_propiedades)
        textos.elegir(-1)

        if via == "Esc":
            QTest.keyClick(editor.vista, Qt.Key.Key_Escape)
        elif via == "Cancelar":
            editor.sesion_plantilla.cancelar_boton.click()
        elif via == "Guardar":
            editor.sesion_plantilla.guardar.click()
        else:
            barra = w.pestanas_vistas
            if via == "GRAFCET":
                QTest.mouseClick(barra, Qt.MouseButton.LeftButton, pos=barra.tabRect(0).center())
                self.assertEqual(w.paginas_es.currentIndex(), 0)
                self.assertTrue(w._plegables["derecho"].isVisible())
            else:
                QTest.mouseClick(w.luz_es, Qt.MouseButton.LeftButton)
                self.assertEqual(w.paginas_es.currentIndex(), 1)
            self.assertFalse(editor.editando_plantilla)
            QTest.mouseClick(barra, Qt.MouseButton.LeftButton, pos=barra.tabRect(1).center())
            self.assertEqual(w.paginas_es.currentIndex(), 2)

        HC._bombear()
        editor = panel.editor
        self.assertFalse(editor.editando_plantilla)
        self.assertFalse(editor.sesion_plantilla.barra.isVisible())
        self._inspector(editor, abierto)
        if via in ("Esc", "Cancelar", "Guardar"):
            self.assertIs(editor.propiedades.currentWidget(), textos.panel_propiedades)
            self.assertEqual(textos.contenido.toPlainText(), "Texto escrito en el plano")

    def test_esc_restaura_inspector_abierto(self):
        self._probar_salida_plantilla("Esc", abierto=True)

    def test_cancelar_restaura_inspector_plegado(self):
        self._probar_salida_plantilla("Cancelar", abierto=False)

    def test_guardar_restaura_inspector_abierto(self):
        self._probar_salida_plantilla("Guardar", abierto=True)

    def test_grafcet_y_vuelta_a_planos_restaura_inspector(self):
        self._probar_salida_plantilla("GRAFCET", abierto=True)

    def test_es_y_vuelta_a_planos_restaura_inspector(self):
        self._probar_salida_plantilla("E/S", abierto=False)

    def test_cambiar_de_pestana_con_cambios_pide_confirmacion(self):
        w, editor = self._plano_con_texto(abierto=True)
        editor.a_editar_plantilla.trigger()
        editor.editor_textos.contenido.setPlainText("Cambio dentro de la plantilla")
        ruta_confirmar = "escritorio.sesion_plantilla.confirmar"
        with patch(ruta_confirmar, return_value=QMessageBox.StandardButton.No) as confirmar:
            w.pestanas_vistas.setCurrentIndex(0)
        confirmar.assert_called_once()
        self.assertEqual(w.pestanas_vistas.currentIndex(), 1)
        self.assertEqual(w.paginas_es.currentIndex(), 2)
        self.assertTrue(editor.editando_plantilla)

        with patch(ruta_confirmar, return_value=QMessageBox.StandardButton.Yes):
            QTest.keyClick(editor.vista, Qt.Key.Key_Escape)
        HC._bombear()
        self.assertFalse(editor.editando_plantilla)
        self._inspector(editor, True)
        self.assertIs(editor.propiedades.currentWidget(), editor.editor_textos.panel_propiedades)
        self.assertEqual(editor.editor_textos.contenido.toPlainText(), "Texto escrito en el plano")

    def test_texto_directo_visible_y_separado_del_marco(self):
        for ancho, alto in HC.TAMANOS:
            with self.subTest(tamano=(ancho, alto)):
                contexto = HC.Contexto(ancho, alto)
                try:
                    HC._edicion(contexto)
                    contexto.w.mostrar_es()
                    directa = contexto.w.panel_es.directa
                    directa.selector.setCurrentIndex(1)
                    HC._bombear()
                    dibujo = directa.dibujo
                    ayuda = dibujo.ayuda
                    self.assertFalse(dibujo.terminales)
                    self.assertTrue(ayuda.isVisible())
                    self.assertIn("Traer E/S", ayuda.text())
                    self.assertGreaterEqual(ayuda.geometry().top() - dibujo.marco.geometry().bottom(), estilo.E2)
                    self.assertTrue(dibujo.rect().contains(ayuda.geometry()))
                    self.assertEqual(ayuda.visibleRegion().boundingRect(), ayuda.rect())
                    self.assertGreaterEqual(ayuda.height(), ayuda.heightForWidth(ayuda.width()))
                finally:
                    contexto.cerrar()

    def test_altas_con_icono_mas_del_color_de_su_papel(self):
        contexto = self._contexto()
        HC._edicion(contexto)
        for papel, nombre in (("input", "Entrada"), ("output", "Salida"), ("internal", "Memoria")):
            boton = contexto.w.variables.b_nuevas[papel]
            self.assertEqual(boton.text(), nombre)
            self.assertEqual(boton.accessibleName(), f"Nueva {nombre.lower()}")
            self.assertEqual(boton.toolTip(), f"Nueva {nombre.lower()}")
            color = estilo.color_papel_variable(papel)
            tamano = boton.iconSize()
            esperado = estilo.icono("mas", color, tam=tamano.width())
            for escala in (1.0, 1.25, 1.5):
                with self.subTest(papel=papel, escala=escala):
                    imagen = boton.icon().pixmap(tamano, escala).toImage()
                    self.assertEqual(imagen, esperado.pixmap(tamano, escala).toImage())
                    centro = imagen.pixelColor(imagen.width() // 2, imagen.height() // 2)
                    objetivo = QColor(color)
                    self.assertGreaterEqual(centro.alpha(), 220)
                    for real, esperado_canal in zip(centro.getRgb()[:3], objetivo.getRgb()[:3]):
                        self.assertAlmostEqual(real, esperado_canal, delta=2)

    def test_ayuda_anchura_ajuste_y_posicion_interna(self):
        contexto = self._contexto()
        HC._edicion(contexto)
        w = contexto.w
        w.edicion.poner_transicion(QPointF(200, 160))
        w.a_ver_errores.setChecked(True)
        HC._bombear()
        tarjeta = w.diagrama.tarjeta_diagnosticos
        lista = tarjeta.lista
        item = lista.item(0)
        texto = "Revisa la receptividad de la transición antes de simular. " * 6
        item.setToolTip(texto)
        vista = lista.viewport()
        self.assertTrue(tarjeta.isVisible())
        for ancho in (1366, 640):
            with self.subTest(ancho=ancho):
                w.resize(ancho, 768)
                HC._bombear()
                posicion = lista.visualItemRect(item).center()
                evento = QHelpEvent(QEvent.Type.ToolTip, posicion, vista.mapToGlobal(posicion))
                QApplication.sendEvent(vista, evento)
                ayuda = w.findChild(AyudaDiagnostico)
                self.assertIsNotNone(ayuda)
                self.assertTrue(ayuda.isVisible())
                self.assertFalse(ayuda.isWindow())
                self.assertFalse(QToolTip.isVisible())
                self.assertEqual(ayuda.text(), texto)
                self.assertGreaterEqual(ayuda.width(), 520)
                self.assertLessEqual(ayuda.width(), 600)
                self.assertGreater(ayuda.height(), ayuda.fontMetrics().height() * 2)
                self.assertTrue(w.rect().contains(ayuda.geometry()))
                caja = QRect(tarjeta.mapTo(w, QPoint()), tarjeta.size())
                self.assertFalse(caja.intersects(ayuda.geometry()))
                QApplication.sendEvent(vista, QEvent(QEvent.Type.Leave))
                self.assertFalse(ayuda.isVisible())
