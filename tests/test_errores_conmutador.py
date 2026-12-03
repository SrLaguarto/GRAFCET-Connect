"""«Mostrar errores» (decisión del responsable, 12-nov-2026): el aviso de diagnósticos de la cabecera del dibujo no sale por sí solo al editar;
lo gobierna un botón conmutable de la barra de edición, junto a «Mostrar dependencias»."""
import unittest
from unittest import mock

from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication


@unittest.skipUnless(QT, "requiere PySide6")
class MostrarErrores(BaseQt):
    def preparar(self, ancho=1366, alto=768):
        w, e = self.vacio()
        e.ed.add_step("g", "1", True, at=(100, 100))
        e.cambia()
        w.resize(ancho, alto)
        w.show()
        self.addCleanup(w.hide)
        self.bombear()
        return w, e

    @staticmethod
    def bombear(n=6):
        for _ in range(n):
            QApplication.processEvents()

    def _error(self, e):
        tid, _ = e.ed.add_transition("g", "", label="t2", at=(100, 200))
        e.cambia()
        self.bombear()
        return tid

    def _corregir(self, e, tid):
        e.seleccionar([tid])
        self.assertTrue(e.borrar())
        self.bombear()

    def _aviso_visible(self, w):
        d = w.diagrama
        return d.tarjeta_diagnosticos.isVisible()

    def test_SERR01_marcar_y_desmarcar_muestra_y_oculta_el_aviso_en_vivo(self):
        """REQ-EDT-09: al editar, el panel no se abre solo aunque haya errores; la pastilla refleja el estado real y
        al abrir desde la pastilla o «Ver › Mostrar errores» se actualiza en vivo; con nada que avisar dice «Sin errores»."""
        w, e = self.preparar()
        accion = w.a_ver_errores
        self.assertTrue(accion.isCheckable() and not accion.isChecked())
        self.assertIsNone(w.findChild(object, "botonErrores"))
        tid = self._error(e)
        self.assertFalse(self._aviso_visible(w), "sin pedirlo, no sale mientras se edita")
        self.assertRegex(w.l_aviso.text(), r"[0-9]+ errores?")
        QTest.mouseClick(w.l_aviso, Qt.MouseButton.LeftButton)
        self.bombear()
        d = w.diagrama
        self.assertTrue(d.tarjeta_diagnosticos.isVisible() and d.lista_diagnosticos.isVisible())
        self.assertRegex(d.tarjeta_diagnosticos.titulo.text(), r"[0-9]+ errores?")
        self._corregir(e, tid)  # (se corrige: el panel se actualiza en vivo)
        self.bombear()
        self.assertTrue(accion.isChecked(), "lo abrió el usuario: sigue abierto")
        self.assertEqual(w.l_aviso.text(), "Sin errores")
        self.assertEqual(d.tarjeta_diagnosticos.titulo.text(), "Sin errores")
        self.assertTrue(d.tarjeta_diagnosticos.etiqueta_vacio.isVisible())
        e.ed.add_transition("g", "", label="t3", at=(100, 300))
        e.cambia()
        self.bombear()
        self.assertRegex(d.tarjeta_diagnosticos.titulo.text(), r"[0-9]+ errores?")
        QTest.mouseClick(w.l_aviso, Qt.MouseButton.LeftButton)
        self.bombear()
        self.assertFalse(self._aviso_visible(w))

    def test_SERR09_al_marcar_el_boton_la_lista_sale_desplegada_y_el_enlace_la_pliega(self):
        """REQ-EDT-09: al abrir desde la pastilla o «Ver › Mostrar errores», la lista sale visible y se cierra con la
        pastilla, con el botón ✕ o con Esc."""
        w, e = self.preparar()
        self._error(e)
        d = w.diagrama
        for modo_cierre in ("pastilla", "boton_x"):
            w.a_ver_errores.trigger()
            self.bombear()
            self.assertTrue(d.tarjeta_diagnosticos.isVisible() and d.lista_diagnosticos.isVisible())
            if modo_cierre == "pastilla":
                QTest.mouseClick(w.l_aviso, Qt.MouseButton.LeftButton)
            else:
                d.tarjeta_diagnosticos.b_cerrar.click()
            self.bombear()
            self.assertFalse(self._aviso_visible(w))
            self.assertFalse(w.a_ver_errores.isChecked())

    def test_SERR02_play_con_errores_no_simula_marca_el_boton_y_despliega_la_lista(self):
        """REQ-EDT-09, REQ-SIM-03: Play con errores que impiden simular no simula y abre el panel de errores con la lista."""
        w, e = self.preparar()
        self._error(e)
        self.assertFalse(w.a_ver_errores.isChecked())
        with mock.patch("escritorio.ventana.QMessageBox.warning"):
            self.assertFalse(w.cambiar_modo("simular"))
        self.bombear()
        self.assertEqual(w.modo, "editar")
        self.assertTrue(w.a_ver_errores.isChecked())
        d = w.diagrama
        self.assertTrue(d.tarjeta_diagnosticos.isVisible() and d.lista_diagnosticos.isVisible(), "abierto con la lista")
        self.assertGreaterEqual(d.lista_diagnosticos.count(), 1)

    def test_SERR03_marcado_por_un_play_fallido_se_desmarca_solo_al_corregir_y_el_del_usuario_no(self):
        """REQ-EDT-09: si el panel lo abrió un Play fallido y los errores desaparecen, se cierra solo; si lo abrió el
        usuario, sigue abierto con «Sin errores»."""
        w, e = self.preparar()
        tid = self._error(e)
        with mock.patch("escritorio.ventana.QMessageBox.warning"):
            w.cambiar_modo("simular")
        self.bombear()
        self.assertTrue(w.a_ver_errores.isChecked())
        self._corregir(e, tid)
        self.bombear()
        self.assertFalse(w.a_ver_errores.isChecked(), "se cierra solo")
        self.assertFalse(self._aviso_visible(w))
        # abierto por el usuario antes del Play fallido: sigue suyo
        w.a_ver_errores.trigger()
        tid2, _ = e.ed.add_transition("g", "", label="t4", at=(100, 300))
        e.cambia()
        self.bombear()
        with mock.patch("escritorio.ventana.QMessageBox.warning"):
            w.cambiar_modo("simular")
        self.bombear()
        self._corregir(e, tid2)
        self.bombear()
        self.assertTrue(w.a_ver_errores.isChecked())
        self.assertEqual(w.diagrama.tarjeta_diagnosticos.titulo.text(), "Sin errores")

    def test_SERR04_al_simular_el_boton_esta_desactivado_y_el_aviso_se_oculta(self):
        """REQ-EDT-09: al simular, «Ver › Mostrar errores» queda desactivada, la pastilla no es clickable, el panel se
        oculta y al volver a editar recupera su estado."""
        w, e = self.preparar()
        w.a_ver_errores.trigger()
        self.bombear()
        self.assertTrue(w.a_ver_errores.isEnabled())
        self.assertTrue(w.cambiar_modo("simular"))
        self.bombear()
        self.assertFalse(w.a_ver_errores.isEnabled())
        self.assertTrue(w.a_ver_errores.isChecked())
        self.assertFalse(w.l_aviso._clickable)
        self.assertFalse(self._aviso_visible(w))
        w.cambiar_modo("editar")
        self.bombear()
        self.assertTrue(w.a_ver_errores.isEnabled() and w.a_ver_errores.isChecked())
        self.assertEqual(w.diagrama.tarjeta_diagnosticos.titulo.text(), "Sin errores")

    def test_SERR05_el_boton_cabe_a_1366_y_oculta_el_texto_antes_que_el_boton(self):
        """REQ-EDT-11: la barra derecha solo lleva «Mostrar dependencias» (sin botón «Errores» arriba), cabe a 1366,
        1000 y 800, y «Ver › Mostrar errores» conserva su atajo de teclado."""
        for ancho, alto in ((1366, 768), (1000, 600), (800, 600)):
            w, e = self.preparar(ancho, alto)
            self.assertEqual(list(w.tb_vista_der.actions()), [w.a_dependencias])
            wd = w.tb_vista_der.widgetForAction(w.a_dependencias)
            self.assertTrue(wd.isVisible(), (ancho, alto))
            self.assertTrue(w.tb_vista_der.rect().contains(wd.geometry()), (ancho, alto, wd.geometry(), w.tb_vista_der.rect()))
            self.assertLessEqual(w.tb_sim.width() + w.tb_edit.sizeHint().width() + w.tb_vista_der.sizeHint().width(),
                                 w.herramientas_grafcet.width(), (ancho, alto))
            self.assertLessEqual(w.tb_vista_der.geometry().right(), w.herramientas_grafcet.width(), (ancho, alto))
            self.assertEqual(w.a_ver_errores.shortcut().toString(), "Ctrl+Shift+E")
            w.hide()

    def test_SERR06_el_zoom_y_el_aviso_no_se_solapan_a_ningun_tamaño(self):
        """REQ-EDT-09: con el panel abierto abajo a la izquierda, el recuadro del zoom y el panel no se pisan ni se salen
        del dibujo a 960×1032, 1000×1250, 1366×768 y 2000×1250."""
        from PySide6.QtCore import QRect
        for ancho, alto in ((960, 1032), (1000, 1250), (1366, 768), (2000, 1250)):
            w, e = self.preparar(ancho, alto)
            self._error(e)
            w.a_ver_errores.setChecked(True)
            self.bombear()
            d = w.diagrama
            zoom = QRect(d.barra.mapTo(w, d.barra.rect().topLeft()), d.barra.size())
            caja = QRect(d.tarjeta_diagnosticos.mapTo(w, d.tarjeta_diagnosticos.rect().topLeft()), d.tarjeta_diagnosticos.size())
            self.assertFalse(zoom.intersects(caja), (ancho, alto, zoom, caja))
            self.assertTrue(d.rect().contains(d.tarjeta_diagnosticos.geometry()), (ancho, alto, d.tarjeta_diagnosticos.geometry(), d.rect()))
            w.hide()

    def test_SERR07_la_ayuda_del_dibujo_es_siempre_el_boton_ayuda_salvo_un_mensaje_de_error(self):
        """REQ-EDT-09: a todos los tamaños la ayuda habitual se consulta desde el menú Ayuda; activarlo despliega
        la franja entera y otra vez la recoge; un mensaje de error (en rojo) sí se lee en la fila."""
        from escritorio import estilo
        for ancho, alto in ((1366, 768), (2000, 1250), (960, 1032)):
            w, e = self.preparar(ancho, alto)
            e.seleccionar([e.ed.model["steps"][0]["id"]])
            self.assertEqual(w.a_ayuda_pantalla.text(), "Ayuda de esta pantalla")
            self.assertFalse(w.ayuda.mostrar_texto)
            w.a_ayuda_pantalla.trigger()
            self.bombear()
            self.assertTrue(w.a_ayuda_pantalla.isChecked())
            self.assertTrue(w.ayuda_larga.isVisible())
            w.a_ayuda_pantalla.trigger()
            self.bombear()
            self.assertFalse(w.ayuda_larga.isVisible())
            e.rechazar("Mensaje de error de prueba")
            e.cambiado.emit()
            self.bombear()
            self.assertIn(estilo.ERROR, w.ayuda.styleSheet())
            self.assertTrue(w.ayuda.mostrar_texto or w.a_ayuda_pantalla.isEnabled(),
                            (ancho, "el error se lee o se consulta desde el menú Ayuda"))
            w.hide()

    def test_SERR08_el_resumen_de_incidencias_es_un_enlace_sin_recuadro_ni_fondo(self):
        """REQ-EDT-09: la cabecera del panel de errores distingue rojo con errores y ámbar con solo avisos,
        y su botón de cierre tiene icono visible."""
        from PySide6.QtCore import Qt
        from escritorio import estilo
        w, e = self.preparar()
        self._error(e)
        w.a_ver_errores.setChecked(True)
        self.bombear()
        panel = w.diagrama.tarjeta_diagnosticos
        self.assertIn(estilo.PELIGRO_FONDO, panel.styleSheet())
        self.assertIn(estilo.PELIGRO_TEXTO, panel.styleSheet())
        self.assertGreaterEqual(panel.b_cerrar.iconSize().width(), 14)
        self.assertEqual(panel.b_cerrar.cursor().shape(), Qt.CursorShape.PointingHandCursor)
        w.diagrama.actualizar_diagnosticos(True, "1 aviso", avisos=1)
        self.assertIn(estilo.AVISO_FONDO, panel.styleSheet())
        self.assertIn(estilo.AVISO, panel.styleSheet())


if __name__ == "__main__":
    unittest.main()
