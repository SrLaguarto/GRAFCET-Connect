"""Pruebas de la tanda N2-C4b (vista del dibujo, encuadre, navegación, menús contextuales y simulación)."""
from __future__ import annotations

import inspect
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

try:
    from PySide6.QtCore import QPoint, QPointF, QRectF, QSettings, Qt, QTimer
    from PySide6.QtGui import QColor, QFontMetrics
    from PySide6.QtWidgets import QApplication
    QT = True
except ImportError:
    QT = False


@unittest.skipUnless(QT, "requiere PySide6")
class VistaDibujoYSimulacionN2C4b(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])
        cls.tmp = tempfile.TemporaryDirectory()
        cls.ajustes = QSettings(str(Path(cls.tmp.name) / "n2_c4b.ini"), QSettings.Format.IniFormat)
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
        w.navegacion.cerrar_busqueda()
        w.navegacion.opciones.close()
        w.resize(1280, 720)
        self._procesar()

    def _procesar(self, vueltas: int = 4) -> None:
        for _ in range(vueltas):
            self.app.processEvents()

    def _basico_editable(self):
        from escritorio.diagrama import posiciones
        w = self.w
        e = w.edicion
        e.nueva_variable("marcha", "input", {"kind": "bool"})
        e.nueva_variable("luz", "output", {"kind": "bool"})
        e.nueva_variable("cuenta", "internal", {"kind": "decimal", "scale": 1})
        e.nueva_variable("setpoint", "input", {"kind": "decimal", "scale": 1})
        s0 = e.poner_etapa(QPointF(240, 80))
        e.tipo_etapa(s0, True)
        t1 = e.poner_transicion(QPointF(240, 150))
        s1 = e.poner_etapa(QPointF(240, 220))
        e.conectar(s0, t1)
        e.conectar(t1, s1)
        e.poner_condicion(t1, "marcha")
        e.poner_accion(s1, {"tipo": "continua", "variable": "luz", "condicion": ""})
        e.poner_accion(s1, {"tipo": "activacion", "variable": "cuenta", "valor": "12.5"})
        self._procesar()
        return w, e, {"s0": s0, "t1": t1, "s1": s1, "pos": posiciones(e.M)}

    # -- Decisión 7, H-07, DM-33, IA2-19: menús contextuales -----------------

    def test_H07_DM33_IA2_19_menus_contextuales_exclusivas_y_marcas(self) -> None:
        from escritorio.componentes_comunes import MenuGrafcet
        from escritorio.diagrama import cajas_parciales
        from escritorio.edicion.constantes import TEXTO_INICIAL
        from test_editor_cadenas import centro

        self.assertEqual(TEXTO_INICIAL, "Inicial")
        w, e, d = self._basico_editable()
        # Menú de etapa: sin separador aislado entre Colocación y Tipo, termina en -, Propiedades…, Eliminar
        opciones_etapa = e.menu(QPointF(*d["pos"][d["s0"]]))
        textos = [t for t, _ in opciones_etapa]
        self.assertEqual(textos[:2], ["Colocación de las acciones", "Tipo de etapa"])
        self.assertEqual(textos[-3:], ["-", "Propiedades…", "Eliminar"])
        # MenuGrafcet en diagrama: ● excluyentes en Colocación y Tipo de etapa; ✓ solo en Inicial
        menu = w.diagrama.menu_contextual(opciones_etapa)
        self.assertIsInstance(menu, MenuGrafcet)
        sub_col = next(a.menu() for a in menu.actions() if a.text() == "Colocación de las acciones")
        self.assertIsNotNone(sub_col.actions()[0].actionGroup())
        self.assertTrue(sub_col.actions()[0].actionGroup().isExclusive())
        sub_tipo = next(a.menu() for a in menu.actions() if a.text() == "Tipo de etapa")
        self.assertEqual([a.text() for a in sub_tipo.actions()], ["Etapa", "Encapsulante", "Macroetapa", "", "Inicial"])
        grupo_tipo = sub_tipo.actions()[0].actionGroup()
        self.assertIsNotNone(grupo_tipo)
        self.assertTrue(grupo_tipo.isExclusive())
        self.assertEqual(grupo_tipo.actions(), sub_tipo.actions()[:3])
        self.assertTrue(sub_tipo.actions()[4].isCheckable())
        self.assertIsNone(sub_tipo.actions()[4].actionGroup())
        self.assertTrue(all(not a.icon().isNull() for a in sub_tipo.actions() if not a.isSeparator()))
        # Separadores normalizados si hay «Enviar a plano…» al final
        con_plano = w.diagrama.menu_contextual([*opciones_etapa, ("-", None), ("Enviar a plano…", lambda: None)])
        acciones_top = [a.text() for a in con_plano.actions()]
        self.assertEqual(acciones_top[-2:], ["", "Enviar a plano…"])
        # Acción: «Eliminar acción» en lugar de «Quitar» y «Tipo de acción» excluyente (●)
        aid = e.acciones(d["s1"])[0]["id"]
        caja = next(c for c in w.diagrama.cajas_acciones if c["id"] == aid)["rect"]
        opciones_act = e.menu(QPointF(caja[0] + caja[2] / 2, caja[1] + caja[3] / 2))
        self.assertEqual(opciones_act[-1][0], "Eliminar acción")
        self.assertNotIn("Quitar", [t for t, _ in opciones_act])
        menu_act = w.diagrama.menu_contextual(opciones_act)
        sub_ta = next(a.menu() for a in menu_act.actions() if a.text() == "Tipo de acción")
        self.assertIsNotNone(sub_ta.actions()[0].actionGroup())
        self.assertTrue(sub_ta.actions()[0].actionGroup().isExclusive())
        # Etapa en recinto: «Enlace de activación» lleva ✓ (fuera de actionGroup exclusivo)
        enc = e.poner_etapa(QPointF(520, 80))
        e.tipo_encapsulante(enc, True)
        with mock.patch.object(e, "pedir_texto", return_value="R"):
            r = e.anadir_recinto(enc)
        cr = cajas_parciales(e.M)[r]
        er = e.poner_etapa(QPointF((cr["x0"] + cr["x1"]) / 2, (cr["y0"] + cr["y1"]) / 2))
        menu_rec = w.diagrama.menu_contextual(e.menu(centro(e.M, er)))
        act_enl = next(a for a in menu_rec.actions() if a.text() == "Enlace de activación")
        self.assertTrue(act_enl.isCheckable())
        self.assertIsNone(act_enl.actionGroup())

    # -- E16, H-02: zoom prioritario y Ctrl+F ---------------------------------

    def test_E16_H02_zoom_prioritario_y_buscador_no_solapan_barra(self) -> None:
        from PySide6.QtCore import QRect
        from escritorio import estilo

        w, _e, _d = self._basico_editable()
        d = w.diagrama
        # E16: al estrecharse a media pantalla (683 px), l_zoom sigue visible y b_seleccion cede antes
        w.resize(683, 720)
        self._procesar(6)
        self.assertTrue(d.b_seleccion.isHidden())
        self.assertFalse(d.l_zoom.isHidden())
        # H-02: abrir Ctrl+F muestra el buscador y la barra de zoom queda dentro sin solaparse
        w.resize(960, 720)
        self._procesar(6)
        w.navegacion.abrir()
        self._procesar(6)
        self.assertTrue(w.navegacion.isVisible())
        self.assertFalse(w.navegacion.buscador.isHidden())
        self.assertGreaterEqual(w.navegacion.buscador.height(), estilo.ALTO_CONTROL_COMPACTO or 30)
        self.assertEqual(w.navegacion.buscar.height(), estilo.ALTO_CONTROL_COMPACTO or 30)
        r_barra = QRect(d.barra.mapTo(w, QPoint(0, 0)), d.barra.size())
        r_nav = QRect(w.navegacion.mapTo(w, QPoint(0, 0)), w.navegacion.size())
        self.assertTrue(w.rect().contains(r_barra))
        self.assertTrue(d.barra.parentWidget().rect().contains(d.barra.geometry()))
        self.assertFalse(r_barra.intersects(r_nav))
        w.navegacion.cerrar_busqueda()
        self._procesar(6)
        r_barra_c = QRect(d.barra.mapTo(w, QPoint(0, 0)), d.barra.size())
        self.assertTrue(w.rect().contains(r_barra_c))
        self.assertTrue(d.barra.parentWidget().rect().contains(d.barra.geometry()))
        w.resize(1600, 900)
        self._procesar(6)
        w.navegacion.abrir()
        self._procesar(4)
        self.assertEqual(w.navegacion.buscar.height(), estilo.ALTO_CONTROL_COMPACTO)
        w.navegacion.cerrar_busqueda()
        self._procesar(4)

    # -- H-25, DM-23, IA4-14, MP-13, PC-30, DM-54: Navegación -----------------

    def test_H25_DM23_IA4_14_PC30_DM54_navegacion_carbon(self) -> None:
        from escritorio.dialogo_base import DialogoBase
        from escritorio.navegacion import registros

        w, e, _d = self._basico_editable()
        nav = w.navegacion
        self.assertIsInstance(nav.opciones, DialogoBase)
        # MP-13 / PC-30: icono de lupa 22×16 con padding y cápsula con borde sólido
        pm = nav._accion_lupa.icon().pixmap(22, 16)
        self.assertFalse(pm.isNull())
        self.assertEqual((pm.deviceIndependentSize().width(), pm.deviceIndependentSize().height()), (22, 16))
        self.assertNotIn("dashed", nav.buscador.styleSheet())
        # DM-23: con un solo parcial no añade « · parcial g», y 'g' se nombra «Principal»
        nav.actualizar(e.M, {})
        regs = registros(e.M, {})
        self.assertTrue(all("parcial" not in r["texto"] for r in regs))
        self.assertEqual(nav.parcial.itemText(1), "Principal")
        # IA4-14: diálogo compacto al abrir, lista colapsada con ▸/▾ y múltiplo entero de fila
        nav.abrir_opciones()
        self._procesar(6)
        self.assertTrue(nav.lista.isHidden())
        self.assertTrue(nav.b_lista.text().startswith("▸"))
        alto_sin_lista = nav.opciones.height()
        nav.b_lista.click()
        self._procesar(6)
        self.assertFalse(nav.lista.isHidden())
        self.assertTrue(nav.b_lista.text().startswith("▾"))
        self.assertGreater(nav.opciones.height(), alto_sin_lista)
        alto_fila = nav.lista.sizeHintForRow(0)
        self.assertGreater(alto_fila, 0)
        util_lista = nav.lista.height() - 2 * nav.lista.frameWidth()
        self.assertEqual(util_lista % alto_fila, 0)
        nav.b_lista.click()
        self._procesar(6)
        self.assertTrue(nav.lista.isHidden())
        self.assertEqual(nav.opciones.height(), alto_sin_lista)
        # DM-54: saltar a un elemento lejano lo encuadra visible en la vista
        lejano = e.poner_etapa(QPointF(1600, 1200))
        nav.actualizar(e.M, {})
        nav.ir(lejano)
        self._procesar(6)
        vis = w.diagrama.mapToScene(w.diagrama.viewport().rect()).boundingRect()
        caja_lejano = next(r["caja"] for r in nav.datos if r["id"] == lejano)
        self.assertTrue(vis.contains(caja_lejano.center()))
        nav.opciones.close()

    # -- E25, MP-06, MP-08, PC-10, DM-55: encuadre en edición ------------------

    def test_E25_PC10_MP06_MP08_DM55_encuadre_automatico(self) -> None:
        from escritorio.estilo import E4

        w, e, _d = self._basico_editable()
        diag = w.diagrama
        # PC-10: abrir centrado con encuadre en zona útil, zoom <= 1.0 y margen >= E4
        diag._al_origen()
        self._procesar(4)
        self.assertLessEqual(diag.escala(), 1.0 + 1e-6)
        rect_es = diag.scene().itemsBoundingRect()
        pt_top_left = diag.mapFromScene(rect_es.topLeft())
        self.assertGreaterEqual(pt_top_left.x(), E4 - 4)
        self.assertGreaterEqual(pt_top_left.y(), E4 - 4)
        # DM-55: insertar un elemento fuera de pantalla lo encuadra conservando el zoom manual
        diag.zoom(1.3)
        k_antes = diag.escala()
        nueva = e.poner_etapa(QPointF(1800, 1400))
        self._procesar(4)
        vis = diag.mapToScene(diag.viewport().rect()).boundingRect()
        caja_nueva = diag._caja_ids(e.M, [nueva])
        self.assertIsNotNone(caja_nueva)
        self.assertTrue(vis.intersects(caja_nueva))
        self.assertAlmostEqual(diag.escala(), k_antes, delta=0.05)
        # MP-08: insertar una macroetapa encuadra tanto la macroetapa como su expansión
        mid = e.poner_macro(QPointF(2600, 200))
        x = e.ed.macro_info(mid)
        self._procesar(4)
        vis_macro = diag.mapToScene(diag.viewport().rect()).boundingRect()
        self.assertTrue(vis_macro.contains(diag._caja_ids(e.M, [mid]).center()))
        self.assertTrue(vis_macro.contains(diag._caja_ids(e.M, [x.entry, x.exit]).center()))
        # MP-06: si un error recién marcado está fuera de vista, centrar_si_fuera lo encuadra
        d_id = e.M["steps"][0]["id"]
        d_id_rect = diag._caja_ids(e.M, [d_id])
        diag.mostrar(e.M, {}, set(), {d_id}, set())
        self._procesar(2)
        diag.centrar_si_fuera(QRectF(d_id_rect))
        self._procesar(2)
        vis_err = diag.mapToScene(diag.viewport().rect()).boundingRect()
        self.assertTrue(vis_err.contains(d_id_rect.center()))

    # -- E20, DM-12, DM-22/IA2-11, DM-24/25, MP-24/DM-47, E04, H-18, H-24, ARQ02 --

    def test_E20_DM22_DM24_DM25_MP24_DM12_PC36_H18_H24_ARQ02_simulacion(self) -> None:
        from escritorio.componentes_comunes import MenuGrafcet
        from escritorio.dialogo_base import DialogoBase
        from escritorio.ventana.simulacion import _DelegadoNombrePapel
        from escritorio.ventana.widgets import _DelegadoValorConsola

        w, e, d = self._basico_editable()
        # Timer en etapa 0 activa durante t1 para verificar estado «en curso» y cabecera completa
        e.poner_condicion(d["t1"], "3s/X0")
        self.assertTrue(e.ed.validate().can_simulate, e.ed.validate().diagnostics)
        with mock.patch("escritorio.ventana.simulacion.avisar") as m_ini:
            self.assertTrue(w.cambiar_modo("simular"))
        m_ini.assert_not_called()
        self._procesar(6)
        # PC-36: etiqueta abreviada actualizada sin «Der.»
        self.assertEqual(w.l_ayuda_entradas.text(), "Clic: pulsar · Ctrl+clic: enclavar · Clic derecho: tipo")
        # E20 / PC-21: cabeceras completas sin «Etap.» y sin plan abreviado en Temporizadores
        self.assertEqual([w.t_vars.horizontalHeaderItem(c).text() for c in range(4)],
                         ["Variable", "Modo", "Valor", "Etapas"])
        self.assertEqual([w.t_temp.horizontalHeaderItem(c).text() for c in range(4)],
                         ["Dónde", "Estado", "Lleva", "Consigna"])
        self.assertEqual(w.t_temp.horizontalHeader().abreviaturas, {})
        self.assertEqual(w.t_temp.itemDelegate().displayText("en curso", w.t_temp.locale()), "en curso")
        # _DelegadoNombrePapel mantiene coherente el ancho con margen de barra
        self.assertIsInstance(w.t_vars.itemDelegateForColumn(0), _DelegadoNombrePapel)
        # Menú de entrada booleana en simulación usa MenuGrafcet con grupo exclusivo NA/NC
        var_m = next(x["id"] for x in e.ed.model["variables"] if x["name"] == "marcha")
        m_ent = None

        def capturar(self_menu, *a, **kw):
            nonlocal m_ent
            m_ent = self_menu
            return None

        with mock.patch.object(MenuGrafcet, "exec", capturar):
            w._menu_entrada(var_m, w.botones[var_m], QPoint(10, 10))
        self.assertIsNotNone(m_ent)
        grp = m_ent.actions()[3].actionGroup()
        self.assertIsNotNone(grp)
        self.assertTrue(grp.isExclusive())
        self.assertEqual([a.text() for a in grp.actions()], ["Normalmente abierto (NA)", "Normalmente cerrado (NC)"])
        # DM-22 / IA2-11: aviso numérico en línea bajo su campo, aguanta refrescar() y se borra con textEdited
        var_sp = next(x["id"] for x in e.ed.model["variables"] if x["name"] == "setpoint")
        campo = w.campos[var_sp]
        aviso = w.avisos_campos[var_sp]
        self.assertTrue(aviso.isHidden())
        campo.setText("1,23")
        campo.returnPressed.emit()
        self._procesar(2)
        self.assertFalse(aviso.isHidden())
        self.assertTrue(aviso.text())
        self.assertNotIn("D-", aviso.text())
        # Un refresco programático (setText) NO debe borrar el aviso pendiente del usuario
        w.refrescar()
        self._procesar(2)
        self.assertFalse(aviso.isHidden())
        campo.textEdited.emit("5")
        self._procesar(2)
        self.assertTrue(aviso.isHidden())
        # DM-24, DM-25, MP-24, DM-12: activar t1 por temporizador y evaluar estado «en curso» y valor «12,5»
        w._act("avanzar", us=1_000_000)
        self._procesar(4)
        self.assertEqual([w.t_temp.item(0, j).text() for j in range(2)], ["transición t1", "en curso"])
        w._act("avanzar", us=2_000_000)
        self._procesar(4)
        vars_filas = {w.t_vars.item(r, 0).text(): [w.t_vars.item(r, c).text() for c in range(4)]
                      for r in range(w.t_vars.rowCount())}
        self.assertEqual(vars_filas["cuenta"][2], "12,5")
        self.assertEqual([w.t_vars.item(r, 0).text() for r in range(w.t_vars.rowCount())], ["luz", "cuenta"])
        # DM-12: la traza usa coma decimal y ajusta margen inferior sin cortar la última fila
        if not w.a_inferior.isChecked():
            w.a_inferior.trigger()
            self._procesar(4)
        self.assertEqual(w.traza.horizontalScrollBarPolicy(), Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        if w.traza.count():
            ultimo = w.traza.item(w.traza.count() - 1).text()
            self.assertNotIn("1.00 s", ultimo)
            self.assertGreaterEqual(w.traza.viewportMargins().bottom(), 0)
        # E04: sin desborde en simulación las barras permanecen ocultas
        self.assertEqual(w.diagrama.horizontalScrollBarPolicy(), Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.assertEqual(w.diagrama.verticalScrollBarPolicy(), Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # ARQ02 / H-24: _no_simulable usa avisar con «El GRAFCET no compila» y _avisar_inestable usa DialogoBase
        with mock.patch("escritorio.ventana.simulacion.avisar") as m_aviso:
            w._no_simulable()
        m_aviso.assert_called_once()
        self.assertEqual(m_aviso.call_args.args[1], "El GRAFCET no compila")
        w._avisar_inestable("Bucle sin reposo")
        self.assertIsInstance(w._popup_inestable, DialogoBase)
        self.assertTrue(w._popup_inestable.isModal())
        self.assertEqual([b.text() for b in w._popup_inestable.buttons()], ["Aceptar"])
        self.assertIn("Bucle sin reposo", w._popup_inestable.text())
        w._popup_inestable.accept()
        self._procesar(2)
        # H-18 / widgets.py: BOOL_1_FONDO de estilo (sin literal hex suelto)
        src_pintar = inspect.getsource(_DelegadoValorConsola.paint)
        self.assertIn("estilo.BOOL_1_FONDO", src_pintar)
        self.assertNotIn("#dcfce7", src_pintar.lower())

    def test_E04_IA2_10_barras_y_encuadre_al_simular(self) -> None:
        """E04, IA2-10: al pasar a simulación con acciones parcialmente fuera a la derecha a 768×826,
        el dibujo que cabe se reencuadra sin barras sobrantes; con zoom manual solo sale la del eje que desborda."""
        w, _e, _d = self._basico_editable()
        diag = w.diagrama
        w.resize(768, 826)
        self._procesar(6)
        diag.zoom(1.0 / diag.escala())
        self._procesar(2)
        c = diag._contenido
        self.assertIsNotNone(c)
        # Empujar horizontalmente el dibujo de modo que la derecha quede cortada por el borde del visor
        diag._manual = True
        diag._origen = False
        diag._situar(QPointF(c.right(), c.center().y()), QPointF(diag.viewport().width() + 24, diag.viewport().height() / 2))
        self._procesar(2)
        vp_antes = diag.viewport().rect()
        en_vp_antes = diag.mapFromScene(c).boundingRect()
        self.assertTrue(vp_antes.intersects(en_vp_antes))
        self.assertFalse(vp_antes.contains(en_vp_antes))
        self.assertLessEqual(en_vp_antes.width(), vp_antes.width())
        self.assertLessEqual(en_vp_antes.height(), vp_antes.height())

        self.assertTrue(w.cambiar_modo("simular"))
        self._procesar(6)
        vp_sim = diag.viewport().rect()
        en_vp_sim = diag.mapFromScene(c).boundingRect()
        self.assertTrue(vp_sim.contains(en_vp_sim), (vp_sim, en_vp_sim))
        self.assertEqual(diag.horizontalScrollBarPolicy(), Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.assertEqual(diag.verticalScrollBarPolicy(), Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        # Con zoom que desborda solo en vertical, únicamente se activa la barra vertical
        factor_v = (vp_sim.height() + 180) / max(1.0, en_vp_sim.height())
        if en_vp_sim.width() * factor_v < vp_sim.width():
            diag.zoom(factor_v)
            self._procesar(2)
            self.assertEqual(diag.horizontalScrollBarPolicy(), Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            self.assertEqual(diag.verticalScrollBarPolicy(), Qt.ScrollBarPolicy.ScrollBarAlwaysOn)


if __name__ == "__main__":
    unittest.main()
