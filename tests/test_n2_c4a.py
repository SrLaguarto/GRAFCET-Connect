"""Pruebas de la tanda N2-C4a (marco de la ventana, Fusion claro, barra de estado, menús y prioridades)."""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

try:
    from PySide6.QtCore import QPointF, QSettings, Qt
    from PySide6.QtGui import QColor, QPalette
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QAbstractButton, QApplication, QInputDialog, QLabel, QMessageBox
    QT = True
except ImportError:
    QT = False


@unittest.skipUnless(QT, "requiere PySide6")
class MarcoVentanaN2C4a(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])
        cls.tmp = tempfile.TemporaryDirectory()
        cls.ajustes = QSettings(str(Path(cls.tmp.name) / "n2_c4a.ini"), QSettings.Format.IniFormat)
        from escritorio.ventana import Ventana
        cls.w = Ventana(cls.ajustes)
        cls.w.show()
        cls.app.processEvents()

    @classmethod
    def tearDownClass(cls) -> None:
        with mock.patch.object(cls.w, "_salir_de_edicion", return_value=True):
            cls.w.close()
        cls.tmp.cleanup()

    def setUp(self) -> None:
        w = self.w
        if w.a_ejecutar.isChecked():
            w.a_ejecutar.setChecked(False)
        w.a_ver_errores.setChecked(False)
        w._mostrar_pagina(False)
        with mock.patch.object(w, "_salir_de_edicion", return_value=True):
            w.nuevo()
        w.resize(1280, 720)
        self._procesar()

    def _procesar(self, vueltas: int = 4) -> None:
        for _ in range(vueltas):
            self.app.processEvents()

    def _menu(self, nombre: str):
        for accion in self.w.menuBar().actions():
            if accion.text().replace("&", "") == nombre:
                return accion.menu()
        self.fail(f"No se encontró el menú {nombre!r}")

    # -- Decisión 8: Fusion y paleta clara fija -------------------------------------------------------

    def test_decision8_fusion_y_paleta_clara_fija(self) -> None:
        from escritorio import estilo, estilo_botones
        from tools.qt_pruebas import vaciar_pendientes

        vaciar_pendientes(self.app)
        self.app.setStyle("windows11")
        estilo_botones.instalar(self.app)
        st = self.app.style()
        self.assertIsInstance(st, estilo_botones.EstiloBotones)
        base = st.baseStyle()
        self.assertIsNotNone(base)
        self.assertEqual(base.objectName().lower(), "fusion")
        hints = self.app.styleHints()
        if hints is not None and hasattr(hints, "colorScheme"):
            self.assertNotEqual(hints.colorScheme(), Qt.ColorScheme.Dark)
            vaciar_pendientes(self.app)
            self.app.setStyle("windows11")
            with mock.patch.object(hints, "setColorScheme") as m_scheme:
                estilo_botones.instalar(self.app)
            m_scheme.assert_called_once_with(Qt.ColorScheme.Light)
        paleta = self.app.palette()
        self.assertEqual(paleta.color(QPalette.ColorRole.Window).name(), QColor(estilo.FONDO).name())
        self.assertEqual(paleta.color(QPalette.ColorRole.Base).name(), QColor(estilo.SUPERFICIE).name())
        self.assertEqual(paleta.color(QPalette.ColorRole.Text).name(), QColor(estilo.TINTA).name())
        self.assertEqual(paleta.color(QPalette.ColorRole.Link).name(), QColor(estilo.ACENTO).name())

    # -- Decisión 2, E11, IA4-08, MP-05 y ARQ05: pastilla de estado y botón Errores -------------------

    def test_pastilla_estado_y_boton_errores(self) -> None:
        from escritorio import estilo

        w = self.w
        e = w.edicion
        self.assertIsInstance(w.l_aviso, QLabel)
        self.assertEqual(w.l_aviso.text(), "Sin errores")
        self.assertIn(estilo.SIMULACION_SUAVE, w.l_aviso.styleSheet())
        self.assertNotIn("IEC 60848", w.l_aviso.text())
        self.assertIsNone(w.findChild(object, "botonErrores"))
        self.assertEqual(w.a_ver_errores.shortcut().toString(), "Ctrl+Shift+E")

        # Provocar un error real (transición sin receptividad ni etapa debajo).
        s = e.poner_etapa(QPointF(260, 80), inicial=True)
        t = e.poner_transicion(QPointF(260, 160))
        e.conectar(s, t)
        self._procesar()

        self.assertIn("error", w.l_aviso.text().lower())
        self.assertIn(estilo.PELIGRO_FONDO, w.l_aviso.styleSheet())
        self.assertIn(estilo.PELIGRO_TEXTO, w.l_aviso.styleSheet())

        # Los mensajes del panel empiezan en mayúscula tanto en título como en detalle.
        textos_diag = [w.lista_diag.item(i).text() for i in range(w.lista_diag.count())]
        self.assertTrue(textos_diag)
        for texto in textos_diag:
            for linea in texto.split("\n"):
                self.assertEqual(linea[0], linea[0].upper(), texto)

        # Hacer clic en la pastilla roja abre el panel de errores.
        self.assertFalse(w.a_ver_errores.isChecked())
        QTest.mouseClick(w.l_aviso, Qt.MouseButton.LeftButton)
        self._procesar()
        self.assertTrue(w.a_ver_errores.isChecked())
        self.assertTrue(w.diagrama.diagnosticos_abiertos)
        self.assertTrue(w.diagrama.tarjeta_diagnosticos.isVisible())

    # -- E10, H-21, DM-20, DM-21 y DM-49: selección uniforme, oculta fuera de GRAFCET y reloj ---------

    def test_seleccion_barra_estado_y_alineacion_reloj(self) -> None:
        w = self.w
        e = w.edicion
        sb = w.statusBar()
        self.assertTrue(bool(w.l_reloj.alignment() & Qt.AlignmentFlag.AlignRight))

        s0 = e.poner_etapa(QPointF(220, 80), inicial=True)
        t1 = e.poner_transicion(QPointF(220, 160))
        e.conectar(s0, t1)
        e.ed.add_variable("luz", "output", {"kind": "bool"})
        e.cambia()
        e.seleccionar([s0])
        self._procesar()
        self.assertEqual(sb.currentMessage(), "Selección: etapa 0")

        e.seleccionar([t1])
        self._procesar()
        self.assertEqual(sb.currentMessage(), "Selección: transición t1")

        e.seleccionar([s0, t1])
        self._procesar()
        self.assertEqual(sb.currentMessage(), "Selección: etapa 0 y transición t1")

        # Recinto llamado «Recinto R» no duplica el tipo («Selección: Recinto R»).
        s_enc = e.poner_etapa(QPointF(420, 80), inicial=False)
        e.cambiar_tipo_etapa(s_enc, "enclosing")
        e.pedir_texto = lambda *args: "Recinto R"
        rec_id = e.anadir_recinto(s_enc)
        e._mensaje = ""
        e.seleccionar([rec_id])
        self._procesar()
        self.assertEqual(sb.currentMessage(), "Selección: Recinto R")

        # Macroetapa: rótulo corto sin frase larga cortada.
        s_mac = e.poner_etapa(QPointF(620, 80), inicial=False)
        e.cambiar_tipo_etapa(s_mac, "macro")
        e._mensaje = ""
        e.seleccionar([s_mac])
        self._procesar()
        self.assertTrue(sb.currentMessage().startswith("Selección: macroetapa "))
        self.assertLess(len(sb.currentMessage()), 40)

        # Fuera de la pestaña GRAFCET (E/S externas y Planos) no se muestra la selección del GRAFCET.
        w._mostrar_pagina(True)
        self._procesar()
        self.assertEqual(sb.currentMessage(), "")

        w._mostrar_pagina("planos")
        self._procesar()
        self.assertEqual(sb.currentMessage(), "")

        # Al volver a GRAFCET se recupera la selección.
        w._mostrar_pagina(False)
        self._procesar()
        self.assertTrue(sb.currentMessage().startswith("Selección: macroetapa "))

    # -- E28, H-05 y R-MEN: barra de menús sin desborde «» y chip con prioridades ---------------------

    def test_barra_menus_sin_desborde_en_perfiles_estrechos(self) -> None:
        w = self.w
        perfiles = ((640, 640), (768, 826), (853, 1019), (960, 1040))
        for modo in ("editar", "simular"):
            if modo == "simular":
                with mock.patch.object(w, "_salir_de_edicion", return_value=True):
                    w.cargar_ejemplo("aula_marcha")
                w.cambiar_modo("simular")
                w.rt.stop()
            for ancho, alto in perfiles:
                w.resize(ancho, alto)
                self._procesar(5)
                w._ubica_modo.ajustar()
                self._procesar(2)
                bar = w.menuBar()
                ext = bar.findChild(QAbstractButton, "qt_menubar_ext_button")
                self.assertFalse(ext is not None and ext.isVisible(), (modo, ancho, alto, "desborde «»"))
                for acc in bar.actions():
                    if acc.isSeparator() or not acc.isVisible():
                        continue
                    rect = bar.actionGeometry(acc)
                    self.assertTrue(
                        bar.rect().adjusted(-1, -1, 1, 1).contains(rect),
                        (modo, ancho, alto, acc.text(), rect.getRect(), bar.rect().getRect()),
                    )
                if w.estado.isVisible():
                    self.assertGreater(w.estado.x(), w.menu_cluster.geometry().right())
                    self.assertLess(w.estado.geometry().right(), w.estuche_vistas.x())
        # En escala grande (1707×1019), la barra de simulación tampoco muestra botón de desborde «».
        w.resize(1707, 1019)
        self._procesar(6)
        ext_sim = w.tb_sim.findChild(QAbstractButton, "qt_toolbar_ext_button")
        self.assertFalse(ext_sim is not None and ext_sim.isVisible())

    # -- E23, H-23, DM-17, DM-30, DM-31, DM-32 e IA4-13: menús con MenuGrafcet ------------------------

    def test_menus_principales_con_menu_grafcet_y_orden(self) -> None:
        from escritorio import estilo
        from escritorio.componentes_comunes import MenuGrafcet

        w = self.w
        nombres = ("Proyecto", "Edición", "Ver", "Simulación", "Ajustes", "Ayuda")
        for nombre in nombres:
            menu = self._menu(nombre)
            self.assertIsInstance(menu, MenuGrafcet, nombre)
            menu.normalizar_secciones()
            self.assertTrue(menu.secciones_iconos_uniformes(), nombre)

        # DM-31: Deshacer y Rehacer en el primer bloque de Edición.
        edicion = self._menu("Edición")
        acciones_ed = [a for a in edicion.actions() if not a.isSeparator()]
        self.assertEqual([a.text().replace("&", "") for a in acciones_ed[:2]], ["Deshacer", "Rehacer"])
        submenu = next((a.menu() for a in edicion.actions() if a.menu() is not None), None)
        self.assertIsInstance(submenu, MenuGrafcet)

        # Ver no empieza por separador suelto.
        ver = self._menu("Ver")
        self.assertFalse(ver.actions()[0].isSeparator())

        # IA4-13 y DM-32: menú Simulación con icono oscuro visible y ancho mínimo suficiente.
        sim = self._menu("Simulación")
        self.assertGreaterEqual(sim.minimumWidth(), 180)
        acc_sim = sim.actions()[0]
        self.assertIn("Simular", acc_sim.text())
        self.assertIn("F5", acc_sim.text())
        img_menu = acc_sim.icon().pixmap(24, 24).toImage()
        img_barra = w.a_ejecutar.icon().pixmap(24, 24).toImage()
        colores_menu = {
            img_menu.pixelColor(x, y).name()
            for x in range(img_menu.width())
            for y in range(img_menu.height())
            if img_menu.pixelColor(x, y).alpha() > 200
        }
        colores_barra = {
            img_barra.pixelColor(x, y).name()
            for x in range(img_barra.width())
            for y in range(img_barra.height())
            if img_barra.pixelColor(x, y).alpha() > 200
        }
        self.assertIn(QColor(estilo.TINTA).name(), colores_menu)
        self.assertIn(QColor(estilo.BLANCO).name(), colores_barra)

    # -- H-11 y ARQ02: diálogo Carbon en Conectar elementos y envoltorios compatibles con parches -----

    def test_envoltorios_dialogo_base_en_ventana(self) -> None:
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QComboBox
        from escritorio.dialogo_base import DialogoBase

        w = self.w
        e = w.edicion
        s0 = e.poner_etapa(QPointF(200, 80), inicial=True)
        t1 = e.poner_transicion(QPointF(200, 160))
        e.seleccionar([s0])
        self._procesar()
        abierto: list[object] = []

        def aceptar_dialogo() -> None:
            dlg = QApplication.activeModalWidget()
            abierto.append(dlg)
            if dlg is not None:
                combo = dlg.findChild(QComboBox)
                self.assertIsNotNone(combo)
                QTest.keyClick(dlg, Qt.Key.Key_Return)

        QTimer.singleShot(30, aceptar_dialogo)
        w.conectar_teclado()
        self.assertEqual(len(abierto), 1)
        self.assertIsInstance(abierto[0], DialogoBase)
        self.assertIn(s0, e.M["transitions"][0]["pre"])

        with mock.patch.object(QInputDialog, "getText", return_value=("NombreNuevo", True)) as m_text:
            res = w._pedir_texto("Renombrar", "Etiqueta:", "M1")
        self.assertEqual(res, "NombreNuevo")
        m_text.assert_called_once()

        with mock.patch.object(QMessageBox, "warning") as m_warn:
            ok = w.abrir_ruta(Path(self.tmp.name) / "no_valido.json")
        self.assertFalse(ok)
        m_warn.assert_called_once()


if __name__ == "__main__":
    unittest.main()
