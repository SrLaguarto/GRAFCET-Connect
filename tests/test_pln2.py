"""REQ-EDT-11: aviso de desborde, corte horizontal y escala de impresión de Planos."""
from importlib.util import find_spec
from pathlib import Path
from unittest import mock, skipUnless

import test_pln1 as pln1
from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import QPointF, QRectF, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QGraphicsPathItem, QGraphicsScene

    from escritorio import estilo
    from escritorio.diagrama import Z_LINK
    from escritorio.geometria.base import posiciones
    from escritorio.geometria.enlaces import enlaces
    from escritorio.planos_colocacion import AVISO_DESBORDE
    from escritorio.planos_geometria_corte import AVISO_DIBUJO
    from escritorio.planos_vinculos import LARGO_LLEGADA, dibujar_terminales
    from grafcet.laminas import ajustes_lamina
    from grafcet.plantillas_tecnicas import plantilla_tecnica


@skipUnless(QT, "requiere PySide6")
class PlanosPLN2(BaseQt):
    cadena = pln1.PlanosPLN1.cadena
    enviar = pln1.PlanosPLN1.enviar
    en_vista = pln1.PlanosPLN1.en_vista
    textos_svg = pln1.PlanosPLN1.textos_svg

    def setUp(self):
        super().setUp()
        w, self.e = self.vacio()
        self.p = w.panel_planos
        self.addCleanup(self.p.guardar_timer.stop)
        self.addCleanup(w.hide)
        rutas = mock.patch("escritorio.carpetas.QStandardPaths.writableLocation", return_value=self.tmp.name)
        rutas.start()
        self.addCleanup(rutas.stop)
        w.resize(1366, 850)
        w.show()
        self.app.processEvents()

    def cfg(self):
        return ajustes_lamina({"formato": "A4", "orientacion": "vertical", "plantilla": plantilla_tecnica(210, 297)})

    def al_lienzo(self, x, y):
        capa = self.p.editor.documento.capas[0]
        punto = capa.destino(0).topLeft() + (QPointF(x, y) - capa.limites.topLeft()) * capa.factor
        return self.en_vista(punto)

    def cerca_del_post(self, tid, sid):
        capa = self.p.editor.documento.capas[0]
        post = next(l for l in enlaces(capa.modelo) if l["tid"] == tid and l["sid"] == sid and l["rol"] == "post")
        a, b = post["pts"][-2:]
        self.assertEqual(a[0], b[0])
        return a[0], (a[1] + b[1]) / 2

    def probar_corte(self, x, y, dx=24):
        vista = self.p.editor.vista
        QTest.mouseMove(vista, self.al_lienzo(x - dx, y))
        # La primera entrada puede terminar de ajustar el lienzo de una hoja recién abierta.
        p0 = self.al_lienzo(x - dx, y)
        p1 = self.al_lienzo(x + dx, y)
        QTest.mousePress(vista, Qt.MouseButton.LeftButton, pos=p0)
        QTest.mouseMove(vista, p1)
        QTest.mouseRelease(vista, Qt.MouseButton.LeftButton, pos=p1)
        self.app.processEvents()

    def test_SPLN201_aviso_visible_mientras_la_hoja_se_sale(self):
        """REQ-EDT-11: el aviso sobrevive a los mensajes de estado y se oculta al recolocar o cortar."""
        etapas, transiciones = self.cadena(15)
        self.enviar(etapas + transiciones)
        self.assertTrue(self.p.editor._marco_error.isVisible())
        self.w.statusBar().showMessage("Otro mensaje")
        self.assertEqual(self.p.editor.error.text(), AVISO_DESBORDE)
        self.p.tamano.setValue(50)
        self.assertFalse(self.p.editor._marco_error.isVisible())
        self.p.tamano.setValue(100)
        self.assertTrue(self.p.editor._marco_error.isVisible())
        QTest.mouseClick(self.p.editor.b_cortar_aviso, Qt.MouseButton.LeftButton)
        self.assertTrue(self.p.a_cortar_grafcet.isChecked())
        self.assertTrue(self.p.editor._marco_error.isVisible())
        x, y = self.cerca_del_post(transiciones[6], etapas[7])
        self.probar_corte(x, y)
        self.assertEqual(len(self.e.ed.sheet_links()), 2)
        self.assertFalse(self.p.editor._marco_error.isVisible())

    def test_SPLN202_cursor_de_cuter_enganche_a_distancia_y_arrastre(self):
        """REQ-EDT-11: el cúter no dibuja hasta pulsar y al arrastrar resalta y corta."""
        etapas, transiciones = self.cadena(8)
        self.enviar(etapas + transiciones)
        self.p.a_cortar_grafcet.trigger()
        vista = self.p.editor.vista
        cursor = vista.cursor()
        self.assertEqual(cursor.shape(), Qt.CursorShape.BitmapCursor)
        self.assertEqual(cursor.pixmap().size().toTuple(), (32, 32))
        self.assertEqual(cursor.hotSpot().toTuple(), (2, 2))
        self.assertEqual(cursor.pixmap().toImage(), self.p.corte.cursor.pixmap().toImage())
        cuter = estilo.icono("cuter", "black", tam=32).pixmap(32, 32)
        self.assertEqual(cursor.pixmap().toImage(), cuter.toImage())
        cortar = self.w.a_cortar.icon().pixmap(24, 24)
        self.assertEqual(cortar.toImage(), estilo.icono("cortar").pixmap(24, 24).toImage())
        self.assertEqual(self.w.a_cortar.shortcut().toString(), "Ctrl+X")
        x, y = self.cerca_del_post(transiciones[2], etapas[3])
        p0 = self.al_lienzo(x - 23, y + 8)
        p1 = self.al_lienzo(x + 23, y + 8)
        QTest.mouseMove(vista, p0)
        self.assertIsNone(self.p.corte.propuesta)
        self.assertFalse(self.p.corte.recorrido)
        QTest.mousePress(vista, Qt.MouseButton.LeftButton, pos=p0)
        QTest.mouseMove(vista, p1)
        propuesta = self.p.corte.propuesta
        self.assertIsNotNone(propuesta)
        self.assertEqual(propuesta.etapa, etapas[3])
        self.assertGreater(propuesta.altura, 480)
        self.assertLess(propuesta.altura, 538)
        self.assertTrue(propuesta.enlaces_mm)
        self.assertIsNotNone(propuesta.zona_abajo_mm)
        QTest.mouseRelease(vista, Qt.MouseButton.LeftButton, pos=p1)
        arriba, abajo = self.e.ed.sheet_links()
        self.assertEqual(set(arriba["refs"]), set(etapas[:3] + transiciones[:3]))
        self.assertEqual(set(abajo["refs"]), set(etapas[3:] + transiciones[3:]))
        self.assertFalse(self.p.a_cortar_grafcet.isChecked())

    def test_SPLN203_rechaza_altura_que_cruza_etapa_y_corta_ramas_independientes(self):
        """REQ-EDT-11: cruzar una etapa se rechaza; cortar una rama deja intacta la rama paralela."""
        etapas, transiciones = self.cadena(6)
        otra, _ = self.e.ed.add_transition("g", "", [etapas[0]], [], at=(340, 520))
        self.e.cambia()
        self.enviar(etapas + transiciones + [otra])
        self.p.a_cortar_grafcet.trigger()
        capa = self.p.editor.documento.capas[0]
        pos = posiciones(capa.modelo)
        self.probar_corte(*pos[etapas[0]])
        self.assertEqual(self.w.statusBar().currentMessage(), AVISO_DIBUJO)
        self.assertEqual(len(self.e.ed.sheet_links()), 1)
        self.assertTrue(self.p.a_cortar_grafcet.isChecked())

        x, y = self.cerca_del_post(transiciones[1], etapas[2])
        self.probar_corte(x, y)
        a, b = self.e.ed.sheet_links()
        self.assertEqual(set(a["refs"]), set(etapas[:2] + transiciones[:2] + [otra]))
        self.assertEqual(set(b["refs"]), set(etapas[2:] + transiciones[2:]))
        self.assertFalse(self.p.a_cortar_grafcet.isChecked())

        QTest.keyClick(self.p.editor.vista, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(len(self.e.ed.sheet_links()), 1)
        capa = self.p.editor.documento.capas[0]
        pos = posiciones(capa.modelo)
        self.p.a_cortar_grafcet.trigger()
        self.probar_corte(pos[otra][0], pos[otra][1] - 40)
        a, b = self.e.ed.sheet_links()
        self.assertEqual(set(a["refs"]), set(etapas + transiciones))
        self.assertEqual(set(b["refs"]), {otra})

    def test_SPLN204_varias_ramas_pasan_juntas_con_sus_terminales(self):
        """REQ-EDT-11: un arrastre cruza las dos ramas y conserva su disposición relativa."""
        etapas, transiciones = self.cadena(4)
        ed = self.e.ed
        a = ed.add_step("g", "20", at=(420, 240))
        b = ed.add_step("g", "21", at=(420, 400))
        c = ed.add_step("g", "22", at=(420, 560))
        ed.connect(transiciones[0], a)
        t, _ = ed.add_transition("g", "", [a], [b], at=(420, 320))
        u, _ = ed.add_transition("g", "", [b], [c], at=(420, 480))
        self.e.cambia()
        self.enviar(etapas + transiciones + [a, b, c, t, u])
        capa = self.p.editor.documento.capas[0]
        pos = posiciones(capa.modelo)
        self.p.a_cortar_grafcet.trigger()
        self.probar_corte(*pos[etapas[0]])
        self.assertEqual(self.w.statusBar().currentMessage(), AVISO_DIBUJO)
        self.assertEqual(len(self.e.ed.sheet_links()), 1)
        x, y = self.cerca_del_post(transiciones[1], etapas[2])
        self.probar_corte(x + 210, y, dx=250)
        origen, continuacion = self.e.ed.sheet_links()
        self.assertEqual(set(origen["refs"]), set(etapas[:2] + transiciones[:2] + [a, t]))
        self.assertEqual(set(continuacion["refs"]), set(etapas[2:] + transiciones[2:] + [b, c, u]))
        derecha = self.p.documentos_hojas()[1].capas[0]
        posiciones_nuevas = posiciones(derecha.modelo)
        for ref in continuacion["refs"]:
            self.assertEqual(posiciones_nuevas[ref], pos[ref])
        self.assertEqual(
            self.textos_svg(),
            [{"Etapa 2\nPágina 2", "Etapa 21\nPágina 2"}, {"Etapa 1\nPágina 1", "Etapa 20\nPágina 1"}],
        )

    def test_SPLN205_esc_y_boton_desactivan_el_corte(self):
        """REQ-EDT-11: Esc cancela el arrastre y Esc o Recortar salen del modo."""
        etapas, transiciones = self.cadena(3)
        self.enviar(etapas + transiciones)
        vista = self.p.editor.vista
        for terminar in (
            lambda: QTest.keyClick(vista, Qt.Key.Key_Escape),
            self.p.a_cortar_grafcet.trigger,
        ):
            self.p.a_cortar_grafcet.trigger()
            x, y = self.cerca_del_post(transiciones[0], etapas[1])
            p0 = self.al_lienzo(x - 15, y)
            p1 = self.al_lienzo(x + 15, y)
            QTest.mouseMove(vista, p0)
            self.assertIsNone(self.p.corte.propuesta)
            QTest.mousePress(vista, Qt.MouseButton.LeftButton, pos=p0)
            QTest.mouseMove(vista, p1)
            self.assertIsNotNone(self.p.corte.propuesta)
            QTest.keyClick(vista, Qt.Key.Key_Escape)
            self.assertIsNone(self.p.corte.propuesta)
            self.assertFalse(self.p.corte.recorrido)
            QTest.mouseRelease(vista, Qt.MouseButton.LeftButton, pos=p1)
            self.assertTrue(self.p.a_cortar_grafcet.isChecked())
            terminar()
            self.assertFalse(self.p.a_cortar_grafcet.isChecked())
            self.assertIsNone(self.p.corte.propuesta)
            self.assertFalse(vista.hasMouseTracking())
            self.assertEqual(vista.cursor().shape(), Qt.CursorShape.ArrowCursor)

    @skipUnless(find_spec("pypdfium2"), "requiere pypdfium2 para medir el PDF")
    def test_SPLN206_caja_de_etapa_en_pdf_mide_siete_milimetros(self):
        """REQ-EDT-11: el contorno exterior de la etapa al 100 % mide 7 mm en el PDF exportado."""
        from pypdfium2 import PdfDocument

        etapas, _ = self.cadena(1)
        self.enviar(etapas)
        self.assertEqual(self.p.graficos[0]["porcentaje"], 100)
        ruta = Path(self.tmp.name) / "etapa.pdf"
        doc = self.p.editor.documento
        doc.exportar_pdf(ruta)
        capa = doc.capas[0]
        centro = QPointF(*posiciones(capa.modelo)[etapas[0]])
        x, y = (capa.destino(0).topLeft() + (centro - capa.limites.topLeft()) * capa.factor).toTuple()
        px_por_mm = 20
        punto_por_mm = 72 / 25.4
        recorte = (x - 9, doc.alto - y - 9, doc.ancho - x - 9, y - 9)
        with PdfDocument(ruta) as pdf:
            zona = pdf[0].render(scale=px_por_mm / punto_por_mm, crop=[r * punto_por_mm for r in recorte])
            imagen = zona.to_pil().convert("L")
        tinta = [col for col in range(imagen.width) if imagen.getpixel((col, imagen.height // 3)) < 100]
        self.assertTrue(tinta)
        self.assertAlmostEqual((tinta[-1] - tinta[0] + 1) / px_por_mm, 7.0, delta=0.2)

    def test_SPLN207_terminales_cortos_dentro_del_marco_en_dos_cortes(self):
        """REQ-EDT-11: la salida de los dos cortes sucesivos mide como la llegada y queda dentro del marco."""
        etapas, transiciones = self.cadena(20)
        self.enviar(etapas + transiciones)
        for indice in (6, 12):
            with self.subTest(etapa=indice):
                self.p.a_cortar_grafcet.trigger()
                x, y = self.cerca_del_post(transiciones[indice], etapas[indice + 1])
                self.probar_corte(x, y)
                self.assertFalse(self.p.a_cortar_grafcet.isChecked(), self.w.statusBar().currentMessage())
                doc = self.p.editor.documento
                capa = doc.capas[0]
                escena = QGraphicsScene()
                dibujar_terminales(escena, capa.modelo)
                y_t = posiciones(capa.modelo)[transiciones[indice]][1]
                ruta = next(i.path().boundingRect() for i in escena.items()
                            if isinstance(i, QGraphicsPathItem) and i.zValue() == Z_LINK
                            and abs(i.path().boundingRect().top() - y_t) < 1e-6)
                self.assertEqual(ruta.height(), LARGO_LLEGADA)
                terminal = escena.itemsBoundingRect()
                origen = capa.destino(0).topLeft() - capa.limites.topLeft() * capa.factor
                fisico = QRectF(origen + terminal.topLeft() * capa.factor, terminal.size() * capa.factor)
                self.assertTrue(doc.marco.contains(fisico))
                self.assertFalse(any(cajetin.intersects(fisico) for cajetin in doc.exclusiones))
                self.assertFalse(doc.se_sale())
                siguiente = self.e.ed.sheet_links()[-1]["id"]
                self.assertNotEqual(siguiente, self.p.hoja_id)
                self.p.mostrar(siguiente)
                QTest.qWait(20)


    def test_SPLN208_salida_corta_reserva_espacio_justo_antes_del_cajetin(self):
        """REQ-EDT-11: si la transición cabe junto al cajetín, el terminal se coloca entero."""
        etapas, transiciones = self.cadena(15)
        self.enviar(etapas + transiciones)
        doc = self.p.editor.documento
        capa = doc.capas[0]
        x, y = self.cerca_del_post(transiciones[6], etapas[7])
        y_t = posiciones(capa.modelo)[transiciones[6]][1]
        y_mm = capa.destino(0).top() + (y_t - capa.limites.top()) * capa.factor
        ox, oy = self.p.graficos[0]["offset_mm"]
        oy += doc.exclusiones[0].top() - 4.5 - y_mm
        self.p.colocar([ox, oy])
        QTest.qWait(20)
        self.p.a_cortar_grafcet.trigger()
        self.probar_corte(x, y)
        self.assertEqual(len(self.e.ed.sheet_links()), 2, self.w.statusBar().currentMessage())
        self.assertFalse(self.p.editor.documento.se_sale())
        subida = oy - self.p.graficos[0]["offset_mm"][1]
        self.assertGreater(subida, 0)
        self.assertLess(subida, 10)
