"""Correcciones de edición, dibujo y simulación validadas el 3 de diciembre."""
from contextlib import ExitStack
from pathlib import Path
import time
import unittest

from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QFontMetricsF
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QGraphicsScene

    from conexion.configuracion import Configuracion
    from escritorio import diagrama as dg
    from escritorio.acciones import CajaFormula
    from escritorio.conexion_directa import PAPELES_MODBUS
    from escritorio.edicion import Edicion
    from escritorio.edicion.constantes import DY
    from escritorio.geometria import enlaces as geo_enlaces
    from escritorio.laminas import DocumentoLaminas
    from grafcet.routing import TALLO_CORTO
    from servidor_directo_falso import ServidorDirecto
    from test_dibujo_vista import barras_negado
    from test_modbus import servidor


@unittest.skipUnless(QT, "requiere PySide6")
class E18(BaseQt):
    def test_P2_rama_nueva_centrada_y_tramo_arrastrado_limitado(self):
        _, e = self.vacio()
        a = e.ed.add_step("g", "1", True, at=(200, 80))
        t, _ = e.ed.add_transition("g", "false", [a], at=(200, 140))
        nueva, _ = e.ed.add_transition("g", "false", at=(80, 240))
        e.cambia()
        n = len(e.ed.undo_stack)
        self.unir(e, a, "abajo", nueva, "arriba")
        lid = f"{nueva}|{a}|pre"
        rama = next(r for r in dg.enlaces(e.M) if r["id"] == lid)
        self.assertEqual(rama["pts"][1][1], (80 + dg.H + 140) / 2)
        self.assertEqual(e.layout()[t], (200, 140))
        self.assertEqual(len(e.ed.undo_stack), n + 1)
        marca = {**rama["handles"][0], "rama": True, "base_rama": 140}
        ruta = geo_enlaces.ajustar_tramo(rama["pts"], marca, None, None, (120, 139), lambda y, *_: y)
        self.assertGreaterEqual(140 - float(ruta["middleY"]), TALLO_CORTO)
        e.deshacer()
        self.assertEqual(e.ed.get(nueva)["preRefs"], [])
        e.rehacer()
        otro = Edicion.desde(e.ed.model, e.layout(), "Anterior", presentacion=e.ed.presentation)
        self.assertEqual(dg.enlaces(otro.M), dg.enlaces(e.M))

    def _preparar_simulacion(self, ancho=683):
        w, e = self.vacio()
        self.cadena(e)
        # Una entrada normal y un temporizador en la receptividad.
        t = e.ed.model["transitions"][-1]["id"]
        e.poner_condicion(t, "3s/paro")
        w.resize(ancho, 768)
        w.show()
        self.app.processEvents()
        return w, e

    def test_P4_planos_desactivado_durante_play(self):
        w, e = self.vacio()
        self.cadena(e)
        w._mostrar_pagina("planos")
        self.assertEqual(w.paginas_es.currentIndex(), 2)
        self.assertTrue(w.cambiar_modo("simular"))
        self.assertEqual(w.paginas_es.currentIndex(), 0)
        self.assertFalse(w.pestanas_vistas.isTabEnabled(1))
        self.assertIn("para la simulación para entrar", w.pestanas_vistas.tabToolTip(1))
        for accion in (w.a_planos, w.a_imprimir, w.a_exportar):
            self.assertFalse(accion.isEnabled())
            accion.trigger()
        w._mostrar_pagina("planos")
        self.assertEqual(w.paginas_es.currentIndex(), 0)
        w.cambiar_modo("editar")
        self.assertTrue(w.pestanas_vistas.isTabEnabled(1))

    def _esperar_conexion(self, w, estado):
        limite = time.monotonic() + 4
        while w.modbus.estado != estado and time.monotonic() < limite:
            QTest.qWait(8)
        self.assertEqual(w.modbus.estado, estado, w.modbus.mensaje)

    def _desconectar_planta(self, w):
        w._desconectar_modbus()
        self._esperar_conexion(w, "desconectado")

    def _conectar_planta(self, w, modo, pila):
        if modo == "directo":
            planta = ServidorDirecto([])
            pila.callback(planta.cerrar)
        else:
            planta = pila.enter_context(servidor(lambda p: p))
        pila.callback(self._desconectar_planta, w)
        w.mostrar_es()
        panel = w.panel_es
        panel.cargar(panel.doc, Configuracion(host="127.0.0.1", puerto=planta.puerto, modo=modo))
        panel.aplicar.emit(panel.config)
        w._conectar_modbus()
        self._esperar_conexion(w, "conectado")
        w._mostrar_pagina(False)

    def test_P5_consola_al_minimo_sin_planta_y_plegada_con_planta(self):
        for ancho in (683, 1366):
            for modo in (None, "directo", "modbus"):
                with self.subTest(ancho=ancho, modo=modo), ExitStack() as pila:
                    w, _ = self._preparar_simulacion(ancho)
                    if modo:
                        self._conectar_planta(w, modo, pila)
                    pila.callback(w.cambiar_modo, "editar")
                    w._abrir_desde_tiron("derecho", 400)
                    self.assertTrue(w.cambiar_modo("simular"))
                    self.app.processEvents()
                    panel = w._plegables["derecho"]
                    self.assertEqual(panel.abierto, modo is None)
                    if modo:
                        w.visibilidad_paneles.alternar("derecho")
                        self.app.processEvents()
                    self.assertEqual(panel.width(), w._minimo_panel("derecho"))
                    self.assertEqual(w.size().toTuple(), (ancho, 768))

    def _pareja(self, e, transiciones):
        if transiciones:
            a, _ = e.ed.add_transition("g", "false", at=(220, 320))
            b, _ = e.ed.add_transition("g", "false", at=(220, 80))
        else:
            a = e.ed.add_step("g", "4", True, at=(220, 320))
            b = e.ed.add_step("g", "1", at=(220, 80))
        e.cambia()
        return a, b

    def test_P6_los_gestos_insertan_y_el_imposible_parpadea_sin_borrador(self):
        for transiciones in (False, True):
            for al_punto in (False, True):
                with self.subTest(transiciones=transiciones, al_punto=al_punto):
                    w, e = self.vacio()
                    a, b = self._pareja(e, transiciones)
                    antes = self.estado(e)
                    inicio = next(p["pos"] for p in dg.anclas(e.M, a) if p["lado"] == "abajo")
                    fin = dg.anclas(e.M, b)[0]["pos"] if al_punto else QPointF(*dg.posiciones(e.M)[b])
                    e.prensar(inicio)
                    e.mover(fin)
                    e.soltar(fin)
                    self.assertEqual(e.ed.model["draftLinks"], [])
                    nuevo, = e.sel
                    self.assertNotIn(nuevo, (a, b))
                    if transiciones:
                        self.assertEqual(e.ed.get(a)["postRefs"], [nuevo])
                        self.assertEqual(e.ed.get(b)["preRefs"], [nuevo])
                        e.conectar(a, b)
                        self.assertEqual(e.ed.model["draftLinks"], [])
                        self.assertIsNotNone(w.diagrama.findChild(type(w.rt), "trazoRechazado"))
                        QTest.qWait(670)
                        self.assertIsNone(w.diagrama.findChild(type(w.rt), "trazoRechazado"))
                    e.deshacer()
                    self.assertEqual(self.estado(e), antes)

    def test_P7_elemento_en_el_eje_y_retorno_desde_su_salida(self):
        for transiciones in (False, True):
            with self.subTest(transiciones=transiciones):
                _, e = self.vacio()
                a, b = self._pareja(e, transiciones)
                e.conectar(a, b)
                nuevo, = e.sel
                self.assertEqual(e.layout()[nuevo], (220, 320 + DY))
                rutas = {r["id"]: r for r in dg.enlaces(e.M)}
                lid = f"{a}|{nuevo}|post" if transiciones else f"{nuevo}|{a}|pre"
                self.assertEqual({x for x, _ in rutas[lid]["pts"]}, {220 + dg.SX})
                lid = f"{b}|{nuevo}|pre" if transiciones else f"{nuevo}|{b}|post"
                puntos = rutas[lid]["pts"]
                self.assertEqual(puntos[0][0], puntos[1][0])
                self.assertEqual(len(puntos), 6)

    def test_P10_negaciones_de_letras_estrechas_anchas_y_separadas(self):
        escena = QGraphicsScene()
        fuente = QFontMetricsF(dg._fuente(14))
        segmentos = [{"t": "I", "o": True}, {"t": "l", "o": True}]
        ancho = dg._Pintor(escena).text(100, 50, segmentos, 14, "text", 0)
        barras = sorted((i.line() for i in barras_negado(escena)), key=lambda r: r.x1())
        self.assertEqual(len(barras), 2)
        self.assertAlmostEqual(barras[0].length(), fuente.horizontalAdvance("n"), delta=0.1)
        self.assertAlmostEqual(barras[0].center().x(), 100 + fuente.horizontalAdvance("I") / 2, delta=0.1)
        self.assertGreater(barras[1].x1(), barras[0].x2())
        self.assertLess(ancho, sum(barra.length() for barra in barras))
        grabadora = dg.Grabadora(dg.servicios())
        grabadora.text(100, 50, segmentos, 14, "text", 0)
        self.assertEqual(
            [(b.x1(), b.x2()) for b in barras],
            [(l[1], l[3]) for _, l in grabadora.secuencia if l[0] == "linea"],
        )

        caja = CajaFormula()
        caja.formato = lambda _: segmentos
        caja.setText("NOT I AND NOT l")
        self.assertFalse(caja.grab().isNull())

    def test_P10_planos_svg_y_pdf_usan_las_barras_del_dibujo(self):
        _, e = self.vacio()
        e.nueva_variable("I")
        salida = e.ed.add_variable("Motor", "output", {"kind": "bool"})
        a = e.ed.add_step("g", "1", True, at=(100, 80))
        b = e.ed.add_step("g", "2", at=(100, 240))
        e.ed.add_transition("g", "NOT I", [a], [b], at=(100, 160))
        e.ed.add_continuous_action(a, salida, "NOT I")
        e.cambia()
        plano = DocumentoLaminas(e.M, {}, e.ed.sheet_settings())
        barras = barras_negado(plano.escena)
        self.assertEqual(len(barras), 2)
        self.assertTrue(all(b.line().length() >= 5 for b in barras))
        carpeta = Path(self.tmp.name)
        svg, = plano.exportar_svg(carpeta / "plano.svg")
        pdf, = plano.exportar_pdf(carpeta / "plano.pdf")
        self.assertIn(b"<svg", svg.read_bytes())
        self.assertTrue(pdf.read_bytes().startswith(b"%PDF-"))

    def test_P11_aparta_solo_la_transicion_editada_y_deshace_en_un_paso(self):
        _, e = self.vacio()
        a = e.ed.add_step("g", "0", True, at=(200, 60))
        b = e.ed.add_step("g", "4", at=(200, 220))
        t, _ = e.ed.add_transition("g", "false", [b], [a], at=(110, 220))
        otra, _ = e.ed.add_transition("g", "false", [a], [b], at=(200, 140))
        e.cambia()
        antes = self.estado(e)
        n = len(e.ed.undo_stack)
        e.poner_condicion(t, "true AND true AND true AND true AND true")
        self.assertNotEqual(e.layout()[t], (110, 220))
        self.assertEqual(e.orientacion_transicion(t), "abajo")
        self.assertEqual({i: e.layout()[i] for i in (a, b, otra)}, {a: (200, 60), b: (200, 220), otra: (200, 140)})
        self.assertEqual(len(e.ed.undo_stack), n + 1)
        e.deshacer()
        self.assertEqual(self.estado(e), antes)
        e.ed.set_condition(t, "true AND true AND true AND true AND true")
        otro = Edicion.desde(e.ed.model, e.layout(), "Anterior", presentacion=e.ed.presentation)
        self.assertEqual(otro.layout()[t], (110, 220))

    def test_P12_trazos_y_etapa_ganan_a_receptividad_larga(self):
        _, e = self.vacio()
        a, _ = e.ed.add_transition("g", "true AND true AND true AND true AND true AND true", at=(100, 180))
        b, _ = e.ed.add_transition("g", "false", at=(190, 180))
        s = e.ed.add_step("g", "1", True, at=(270, 200))
        e.cambia()
        puntos = dg.posiciones(e.M)
        for ident in (b, s):
            e.prensar(QPointF(*puntos[ident]))
            self.assertEqual(e.sel, [ident])
            e.soltar(QPointF(*puntos[ident]))
        t = next(t for t in e.M["transitions"] if t["id"] == a)
        _, condicion = dg.rects_textos_t(t, *puntos[a])
        self.assertEqual(dg.elemento_en(e.M, QPointF(condicion.left() + 5, 180)), a)
        self.assertEqual(dg.elemento_en(e.M, QPointF(condicion.right() + 10, 180)), None)

    def test_Wc_ayuda_modbus_visible_a_media_pantalla(self):
        w, _ = self.vacio()
        w.resize(683, 768)
        w.show()
        w.mostrar_es()
        directa = w.panel_es.directa
        directa.selector.setCurrentIndex(0)
        self.app.processEvents()
        ayuda = directa.ayuda_modbus
        self.assertEqual(ayuda.text(), PAPELES_MODBUS)
        self.assertTrue(ayuda.isVisible())
        self.assertGreaterEqual(ayuda.height(), ayuda.heightForWidth(ayuda.width()))
        self.assertEqual(w.width(), 683)
        directa.selector.setCurrentIndex(1)
        self.assertFalse(ayuda.isVisible())
