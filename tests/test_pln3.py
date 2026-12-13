"""REQ-EDT-11: Recortar GRAFCET por arrastre tipo SolidWorks, permisivo y rótulos nuevos."""
from collections import defaultdict
from unittest import mock, skipUnless

import test_pln1 as pln1
from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QPainterPath
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QGraphicsPathItem, QGraphicsScene, QGraphicsTextItem

    from escritorio.geometria.base import H, posiciones
    from escritorio.planos_corte import AVISO_NADA, AVISO_SOLTAR
    from escritorio.planos_vinculos import LARGO_LLEGADA, LARGO_SALIDA, _anotar_terminales, dibujar_terminales
    from grafcet.laminas import ajustes_lamina
    from grafcet.plantillas_tecnicas import plantilla_tecnica


@skipUnless(QT, "requiere PySide6")
class PlanosPLN3(BaseQt):
    cadena = pln1.PlanosPLN1.cadena
    enviar = pln1.PlanosPLN1.enviar
    en_vista = pln1.PlanosPLN1.en_vista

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
        return ajustes_lamina({
            "formato": "A4",
            "orientacion": "vertical",
            "plantilla": plantilla_tecnica(210, 297),
        })

    def al_lienzo(self, x, y):
        capa = self.p.editor.documento.capas[0]
        punto = capa.destino(0).topLeft() + (QPointF(x, y) - capa.limites.topLeft()) * capa.factor
        return self.en_vista(punto)

    def test_SPLN301_nombre_recortar_y_sin_linea_antes_del_clic(self):
        """La acción se llama «Recortar GRAFCET» y no dibuja nada antes de pulsar."""
        etapas, transiciones = self.cadena(15)
        self.enviar(etapas + transiciones)
        self.assertEqual(self.p.a_cortar_grafcet.text(), "Recortar GRAFCET")
        self.assertEqual(self.p.editor.b_cortar_aviso.text(), "Recortar GRAFCET")
        capa = self.p.editor.documento.capas[0]
        menu = self.p.crear_menu_lienzo(self.en_vista(capa.destino(0).center()))
        textos_menu = [a.text() for a in menu.actions()]
        menu.deleteLater()
        self.assertIn("Recortar GRAFCET", textos_menu)
        self.assertNotIn("Cortar", textos_menu)

        self.p.a_cortar_grafcet.trigger()
        vista = self.p.editor.vista
        self.assertEqual(vista.cursor().shape(), Qt.CursorShape.BitmapCursor)
        pos = posiciones(capa.modelo)
        sx, sy = pos[transiciones[0]]
        QTest.mouseMove(vista, self.al_lienzo(sx, sy - 20))
        self.assertEqual(self.p.corte.recorrido, [])
        self.assertIsNone(self.p.corte.propuesta)

    def test_SPLN302_arrastre_encima_de_transicion_resalta_corta_y_un_deshacer(self):
        """Arrastrar entre 1 y 2 por encima de la transición o sobre ella separa 1 y 2 en un deshacer."""
        etapas, transiciones = self.cadena(4)
        self.enviar(etapas + transiciones)
        capa = self.p.editor.documento.capas[0]
        pos = posiciones(capa.modelo)
        vista = self.p.editor.vista

        # Primero sobre la transición, y después por encima de ella (enlace etapa->transición).
        sx, sy = pos[transiciones[0]]
        p0 = self.al_lienzo(sx - 24, sy)
        p1 = self.al_lienzo(sx + 24, sy)
        self.p.a_cortar_grafcet.trigger()
        QTest.mousePress(vista, Qt.MouseButton.LeftButton, pos=p0)
        QTest.mouseMove(vista, p1)
        self.assertIsNotNone(self.p.corte.propuesta)
        self.assertEqual(self.p.corte.propuesta.etapa, etapas[1])
        QTest.mouseRelease(vista, Qt.MouseButton.LeftButton, pos=p1)
        self.assertEqual(len(self.e.ed.sheet_links()), 2)
        QTest.keyClick(self.p.editor.vista, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(len(self.e.ed.sheet_links()), 1)

        vista = self.p.editor.vista
        capa = self.p.editor.documento.capas[0]
        pos = posiciones(capa.modelo)
        sx, sy = pos[transiciones[0]]
        historial = len(self.e.ed.undo_stack)
        self.p.a_cortar_grafcet.trigger()
        y_encima = (pos[etapas[0]][1] + H + sy) / 2
        p0 = self.al_lienzo(sx - 24, y_encima)
        p1 = self.al_lienzo(sx + 24, y_encima)
        QTest.mousePress(vista, Qt.MouseButton.LeftButton, pos=p0)
        QTest.mouseMove(vista, p1)
        propuesta = self.p.corte.propuesta
        self.assertIsNotNone(propuesta)
        self.assertEqual(propuesta.etapa, etapas[1])
        self.assertTrue(propuesta.enlaces_mm)
        self.assertIsNotNone(propuesta.zona_abajo_mm)
        self.assertEqual(self.w.statusBar().currentMessage(), AVISO_SOLTAR)
        QTest.mouseRelease(vista, Qt.MouseButton.LeftButton, pos=p1)
        self.app.processEvents()

        self.assertFalse(self.p.a_cortar_grafcet.isChecked())
        arriba, abajo = self.e.ed.sheet_links()
        self.assertEqual(set(arriba["refs"]), {etapas[0], transiciones[0]})
        self.assertEqual(set(abajo["refs"]), set(etapas[1:] + transiciones[1:]))
        self.assertEqual(len(self.e.ed.undo_stack), historial + 1)

        QTest.keyClick(self.p.editor.vista, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(len(self.e.ed.sheet_links()), 1)

    def test_SPLN303_cruzar_dos_ramas_paralelas_corta_ambas_y_repite_sin_duplicar(self):
        """Cruzar dos ramas paralelas corta ambas; cruzar el mismo tramo dos veces solo lo corta una vez."""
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
        vista = self.p.editor.vista

        # Cruza por encima de t1 en rama 1 y por debajo de t en rama 2, volviendo sobre el mismo tramo.
        y_izq = (pos[etapas[1]][1] + pos[transiciones[1]][1]) / 2
        y_der = (pos[t][1] + pos[b][1]) / 2
        p0 = self.al_lienzo(pos[etapas[1]][0] - 24, y_izq)
        p1 = self.al_lienzo(pos[t][0] + 24, y_der)
        p2 = self.al_lienzo(pos[t][0] - 24, y_der - 30)
        self.p.a_cortar_grafcet.trigger()
        QTest.mousePress(vista, Qt.MouseButton.LeftButton, pos=p0)
        QTest.mouseMove(vista, p1)
        QTest.mouseMove(vista, p2)
        propuesta = self.p.corte.propuesta
        self.assertIsNotNone(propuesta)
        self.assertEqual(len(propuesta.enlaces_mm), 2)
        QTest.mouseRelease(vista, Qt.MouseButton.LeftButton, pos=p2)
        self.app.processEvents()

        arriba, abajo = self.e.ed.sheet_links()
        self.assertEqual(set(arriba["refs"]), set(etapas[:2] + transiciones[:2] + [a, t]))
        self.assertEqual(set(abajo["refs"]), set(etapas[2:] + transiciones[2:] + [b, c, u]))

    def test_SPLN304_soltar_sin_cruzar_nada_y_en_caja_no_cortan(self):
        """Soltar en vacío o dentro de un recinto no corta y avisa en la barra de estado."""
        etapas, transiciones = self.cadena(3)
        ed = self.e.ed
        duenio = ed.add_step("g", "Dueño", kind="enclosing", at=(360, 80))
        recinto = ed.add_partial("Seguridad")
        ed.add_enclosure(duenio, recinto)
        dentro_a = ed.add_step(recinto, "20", at=(500, 200))
        dentro_b = ed.add_step(recinto, "21", at=(500, 360))
        t_in, _ = ed.add_transition(recinto, "", [dentro_a], [dentro_b], at=(500, 280))
        self.e.cambia()
        self.enviar(etapas + transiciones + [duenio, recinto, dentro_a, dentro_b, t_in])
        vista = self.p.editor.vista
        self.p.a_cortar_grafcet.trigger()

        # Soltar en zona vacía de la hoja.
        v0 = self.en_vista(QPointF(15, 20))
        v1 = self.en_vista(QPointF(30, 35))
        QTest.mousePress(vista, Qt.MouseButton.LeftButton, pos=v0)
        QTest.mouseMove(vista, v1)
        QTest.mouseRelease(vista, Qt.MouseButton.LeftButton, pos=v1)
        self.assertEqual(len(self.e.ed.sheet_links()), 1)
        self.assertEqual(self.w.statusBar().currentMessage(), AVISO_NADA)
        self.assertTrue(self.p.a_cortar_grafcet.isChecked())

        # Arrastrar dentro de la caja del recinto.
        pos = posiciones(self.p.editor.documento.capas[0].modelo)
        cx, cy = pos[t_in]
        c0 = self.al_lienzo(cx - 24, cy + 20)
        c1 = self.al_lienzo(cx + 24, cy + 20)
        QTest.mousePress(vista, Qt.MouseButton.LeftButton, pos=c0)
        QTest.mouseMove(vista, c1)
        QTest.mouseRelease(vista, Qt.MouseButton.LeftButton, pos=c1)
        self.assertEqual(len(self.e.ed.sheet_links()), 1)
        self.assertIn("el marco debe quedar entero", self.w.statusBar().currentMessage())

    def test_SPLN305_esc_durante_arrastre_cancela(self):
        """Esc durante el arrastre lo cancela sin cortar; otro Esc sale del modo."""
        etapas, transiciones = self.cadena(4)
        self.enviar(etapas + transiciones)
        capa = self.p.editor.documento.capas[0]
        pos = posiciones(capa.modelo)
        vista = self.p.editor.vista
        sx, sy = pos[transiciones[0]]
        p0 = self.al_lienzo(sx - 24, sy + 20)
        p1 = self.al_lienzo(sx + 24, sy + 20)

        self.p.a_cortar_grafcet.trigger()
        QTest.mousePress(vista, Qt.MouseButton.LeftButton, pos=p0)
        QTest.mouseMove(vista, p1)
        self.assertIsNotNone(self.p.corte.propuesta)
        QTest.keyClick(vista, Qt.Key.Key_Escape)
        self.assertFalse(self.p.corte.arrastrando)
        self.assertEqual(self.p.corte.recorrido, [])
        self.assertIsNone(self.p.corte.propuesta)
        self.assertTrue(self.p.a_cortar_grafcet.isChecked())

        QTest.mouseRelease(vista, Qt.MouseButton.LeftButton, pos=p1)
        self.assertEqual(len(self.e.ed.sheet_links()), 1)

        QTest.keyClick(vista, Qt.Key.Key_Escape)
        self.assertFalse(self.p.a_cortar_grafcet.isChecked())

    def test_SPLN306_rotulos_formato_nuevo_en_anotar_y_escena(self):
        """Rótulos en dos líneas («Etapa N\\nPágina P» / «Etapas 7, 9\\nPágina P»), flecha y posición."""
        terminales = defaultdict(list)
        _anotar_terminales(terminales, 1, {0}, {2}, "t1", True, "7")
        _anotar_terminales(terminales, 2, {0}, {1}, "s7", False, "6")
        _anotar_terminales(terminales, 2, {0}, {1}, "s8", False, "7, 9")
        _anotar_terminales(terminales, 1, {0}, {1, 2}, "t2", True, "10")

        self.assertEqual(terminales[1, 0], [("t1", True, "Etapa 7\nPágina 2")])
        self.assertEqual(
            terminales[2, 0],
            [("s7", False, "Etapa 6\nPágina 1"), ("s8", False, "Etapas 7, 9\nPágina 1")],
        )
        for (_, _, texto) in terminales[1, 0] + terminales[2, 0]:
            for simbolo in ("→", "←", "pág.", " de ", " a "):
                self.assertNotIn(simbolo, texto)

        etapas, transiciones = self.cadena(4)
        self.enviar(etapas + transiciones)
        capa = self.p.editor.documento.capas[0]
        pos = posiciones(capa.modelo)

        # Salida: flecha en y_t + LARGO_SALIDA y rótulo debajo de la punta.
        modelo_sal = dict(capa.modelo, _terminales=((transiciones[0], True, "Etapa 1\nPágina 2"),))
        escena_sal = QGraphicsScene()
        dibujar_terminales(escena_sal, modelo_sal)
        punta_sal = pos[transiciones[0]][1] + LARGO_SALIDA
        textos_sal = [i for i in escena_sal.items() if isinstance(i, QGraphicsTextItem)]
        self.assertEqual(
            [" ".join(t.toPlainText().split()) for t in sorted(textos_sal, key=lambda i: i.pos().y())],
            ["Etapa 1", "Página 2"],
        )
        for item in textos_sal:
            self.assertGreater(item.sceneBoundingRect().top(), punta_sal)
        flechas_sal = [
            i for i in escena_sal.items()
            if (isinstance(i, QGraphicsPathItem)
                and isinstance(i.path(), QPainterPath)
                and i.brush().style() != Qt.BrushStyle.NoBrush)
        ]
        self.assertTrue(flechas_sal)
        self.assertAlmostEqual(flechas_sal[0].sceneBoundingRect().bottom(), punta_sal, delta=0.5)

        # Llegada: rótulo encima del enlace que llega a la etapa.
        modelo_ll = dict(capa.modelo, _terminales=((etapas[1], False, "Etapa 0\nPágina 1"),))
        escena_ll = QGraphicsScene()
        dibujar_terminales(escena_ll, modelo_ll)
        inicio_ll = pos[etapas[1]][1] - H - LARGO_LLEGADA
        textos_ll = [i for i in escena_ll.items() if isinstance(i, QGraphicsTextItem)]
        self.assertEqual(
            [" ".join(t.toPlainText().split()) for t in sorted(textos_ll, key=lambda i: i.pos().y())],
            ["Etapa 0", "Página 1"],
        )
        for item in textos_ll:
            self.assertLess(item.sceneBoundingRect().bottom(), inicio_ll)
