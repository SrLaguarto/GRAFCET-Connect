"""PLN4: Recortar GRAFCET por rama independiente y flechas que siguen la línea."""
from unittest import mock, skipUnless

import test_pln1 as pln1
from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QPainterPath
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QGraphicsPathItem, QGraphicsScene, QGraphicsTextItem

    from escritorio.diagrama import Z_LINK, rects_textos_t
    from escritorio.geometria.base import H, posiciones
    from escritorio.geometria.enlaces import enlaces
    from escritorio.planos_vinculos import LARGO_LLEGADA, LARGO_SALIDA, dibujar_terminales
    from grafcet.laminas import ajustes_lamina
    from grafcet.plantillas_tecnicas import plantilla_tecnica


@skipUnless(QT, "requiere PySide6")
class PlanosPLN4(BaseQt):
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
        return ajustes_lamina({
            "formato": "A4",
            "orientacion": "vertical",
            "plantilla": plantilla_tecnica(210, 297),
        })

    def al_lienzo(self, x, y):
        capa = self.p.editor.documento.capas[0]
        punto = capa.destino(0).topLeft() + (QPointF(x, y) - capa.limites.topLeft()) * capa.factor
        return self.en_vista(punto)

    def arrastrar(self, *puntos_sc, soltar=True):
        vista = self.p.editor.vista
        pts = [self.al_lienzo(x, y) for x, y in puntos_sc]
        if not self.p.a_cortar_grafcet.isChecked():
            self.p.a_cortar_grafcet.trigger()
        QTest.mousePress(vista, Qt.MouseButton.LeftButton, pos=pts[0])
        for p in pts[1:]:
            QTest.mouseMove(vista, p)
        propuesta = self.p.corte.propuesta
        if soltar:
            QTest.mouseRelease(vista, Qt.MouseButton.LeftButton, pos=pts[-1])
            self.app.processEvents()
        return propuesta

    def _variables(self, *nombres):
        existentes = {v["name"]: v["id"] for v in self.e.ed.model["variables"]}
        return {
            n: existentes.get(n) or self.e.ed.add_variable(n, "input", {"kind": "bool"})
            for n in nombres
        }

    def _dibujo_responsable(self, orient_vuelta="izquierda"):
        ed = self.e.ed
        self._variables("m_auto", "p_izq", "fallo", "a", "b", "c", "d", "e", "f", "g", "v")
        existentes = {v["name"]: v["id"] for v in ed.model["variables"]}
        q1 = existentes.get("Q1") or ed.add_variable("Q1", "output", {"kind": "bool"})
        q2 = existentes.get("Q2") or ed.add_variable("Q2", "output", {"kind": "bool"})
        q3 = existentes.get("Q3") or ed.add_variable("Q3", "output", {"kind": "bool"})

        s0 = ed.add_step("g", "0", initial=True, at=(100, 80))

        # Rama izquierda: t1 (receptividad muy larga) -> 1 -> 2 -> 3 con acciones y vuelta 3->0.
        t1, _ = ed.add_transition("g", "m_auto AND p_izq AND NOT fallo", pre=[s0], at=(100, 160), label="t1")
        s1 = ed.add_step("g", "1", at=(100, 240))
        ed.connect(t1, s1)
        a1 = ed.add_continuous_action(s1, q1)
        t2, _ = ed.add_transition("g", "a", pre=[s1], at=(100, 320), label="t2")
        s2 = ed.add_step("g", "2", at=(100, 400))
        ed.connect(t2, s2)
        a2 = ed.add_continuous_action(s2, q2)
        t3, _ = ed.add_transition("g", "b", pre=[s2], at=(100, 480), label="t3")
        s3 = ed.add_step("g", "3", at=(100, 560))
        ed.connect(t3, s3)
        a3 = ed.add_continuous_action(s3, q3)

        tv, _ = ed.add_transition("g", "v", pre=[s3], post=[s0], at=(20, 620), label="tv")
        if orient_vuelta != "abajo":
            ed.set_transition_orientation(tv, orient_vuelta)

        # Rama derecha muy lejos, desbordando la hoja A4 por la derecha.
        xr = 1280
        td, _ = ed.add_transition("g", "c", pre=[s0], at=(xr, 160), label="td")
        s4 = ed.add_step("g", "4", at=(xr, 240))
        ed.connect(td, s4)
        t4, _ = ed.add_transition("g", "d", pre=[s4], at=(xr, 320), label="t4")
        s5 = ed.add_step("g", "5", at=(xr, 400))
        ed.connect(t4, s5)
        t5, _ = ed.add_transition("g", "e", pre=[s5], at=(xr, 480), label="t5")
        s6 = ed.add_step("g", "6", at=(xr, 560))
        ed.connect(t5, s6)
        t6, _ = ed.add_transition("g", "f", pre=[s6], at=(xr, 640), label="t6")
        s7 = ed.add_step("g", "7", at=(xr, 720))
        ed.connect(t6, s7)
        t7, _ = ed.add_transition("g", "g", pre=[s7], at=(xr, 800), label="t7")
        s8 = ed.add_step("g", "8", at=(xr, 880))
        ed.connect(t7, s8)

        self.e.cambia()
        izq = [t1, s1, a1, t2, s2, a2, t3, s3, a3, tv]
        der = [td, s4, t4, s5, t5, s6, t6, s7, t7, s8]
        todo = [s0, *izq, *der]
        return {
            "s0": s0, "t1": t1, "s1": s1, "t2": t2, "s2": s2, "t3": t3, "s3": s3, "tv": tv,
            "td": td, "s4": s4, "t4": t4, "s5": s5, "t5": t5, "s6": s6, "t6": t6, "s7": s7, "t7": t7, "s8": s8,
            "izq": izq, "der": der, "todo": todo,
        }

    def _flechas_escena(self, escena):
        return [
            i for i in escena.items()
            if isinstance(i, QGraphicsPathItem)
            and isinstance(i.path(), QPainterPath)
            and i.brush().style() != Qt.BrushStyle.NoBrush
        ]

    def test_SPLN401_dibujo_responsable_corta_solo_rama_derecha_y_deshacer(self):
        """Cortar por la horizontal de la rama derecha deja la rama izquierda intacta, quita el desborde y pone rótulos en línea."""
        d = self._dibujo_responsable()
        self.enviar(d["todo"])
        doc_antes = self.p.editor.documento
        self.assertTrue(doc_antes.se_sale())

        capa = doc_antes.capas[0]
        enlace_der = next(
            l for l in enlaces(capa.modelo)
            if l["sid"] == d["s0"] and l["tid"] == d["td"] and l["rol"] == "pre"
        )
        # Tramo horizontal exclusivo de la rama derecha (desde la bajada de 0 hasta td).
        a, b = max(
            ((u, v) for u, v in zip(enlace_der["pts"], enlace_der["pts"][1:]) if u[1] == v[1]),
            key=lambda par: abs(par[1][0] - par[0][0]),
        )
        xm = (a[0] + b[0]) / 2
        ym = a[1]

        historial = len(self.e.ed.undo_stack)
        propuesta = self.arrastrar((xm, ym - 24), (xm, ym + 24))

        # Vista previa: sin línea horizontal de altura, solo el enlace derecho resaltado y zona solo sobre la rama derecha.
        self.assertIsNotNone(propuesta)
        self.assertIsNone(propuesta.corte_linea)
        self.assertEqual(len(propuesta.enlaces_mm), 1)
        self.assertEqual(set(propuesta.arriba), {d["s0"], *d["izq"]})
        self.assertEqual(set(propuesta.abajo), set(d["der"]))
        rect_0 = QPointF(*posiciones(capa.modelo)[d["s0"]])
        p0_mm = capa.destino(0).topLeft() + (rect_0 - capa.limites.topLeft()) * capa.factor
        self.assertFalse(propuesta.zona_abajo_mm.contains(p0_mm))

        hojas = self.e.ed.sheet_links()
        self.assertEqual(len(hojas), 2, self.w.statusBar().currentMessage())
        self.assertEqual(set(hojas[0]["refs"]), {d["s0"], *d["izq"]})
        self.assertEqual(set(hojas[1]["refs"]), set(d["der"]))
        self.assertEqual(len(self.e.ed.undo_stack), historial + 1)

        # Hoja 1 ya no se sale por la derecha.
        doc1 = self.p.documentos_hojas()[0]
        self.assertFalse(doc1.se_sale())
        self.assertLessEqual(doc1.capas[0].destino(0).right(), doc1.contenido.right())

        # Rótulos en SVG de ambas hojas.
        textos = self.textos_svg()
        self.assertEqual(textos[0], {"Etapa 4\nPágina 2"})
        self.assertEqual(textos[1], {"Etapa 0\nPágina 1"})

        # En hoja 1: de la bajada de la etapa 0 sale un trazo corto hacia la derecha acabado en flecha.
        capa1 = doc1.capas[0]
        escena1 = QGraphicsScene()
        dibujar_terminales(escena1, capa1.modelo)
        sx0, sy0 = posiciones(capa1.modelo)[d["s0"]]
        flechas1 = self._flechas_escena(escena1)
        self.assertEqual(len(flechas1), 1)
        fbox1 = flechas1[0].sceneBoundingRect()
        self.assertGreater(fbox1.right(), sx0 + 20)
        rotulos1 = [i for i in escena1.items() if isinstance(i, QGraphicsTextItem)]
        for rt in rotulos1:
            self.assertGreater(rt.sceneBoundingRect().left(), fbox1.right())

        # En hoja 2: la transición td recibe la llegada por arriba.
        capa2 = self.p.documentos_hojas()[1].capas[0]
        escena2 = QGraphicsScene()
        dibujar_terminales(escena2, capa2.modelo)
        txd, tyd = posiciones(capa2.modelo)[d["td"]]
        flechas2 = self._flechas_escena(escena2)
        self.assertEqual(len(flechas2), 1)
        self.assertAlmostEqual(flechas2[0].sceneBoundingRect().bottom(), tyd, delta=1.0)
        rotulos2 = [i for i in escena2.items() if isinstance(i, QGraphicsTextItem)]
        for rt in rotulos2:
            self.assertLess(rt.sceneBoundingRect().bottom(), tyd - LARGO_LLEGADA + 1)

        # Un solo deshacer devuelve a una sola hoja.
        QTest.keyClick(self.p.editor.vista, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(len(self.e.ed.sheet_links()), 1)
        self.assertEqual(set(self.e.ed.sheet_links()[0]["refs"]), set(d["todo"]))

    def test_SPLN402_corta_solo_rama_izquierda(self):
        """Cortar solo la rama izquierda la pasa a hoja 2 (con su vuelta atrás cortada) y deja la derecha en hoja 1."""
        d = self._dibujo_responsable()
        self.enviar(d["todo"])
        capa = self.p.editor.documento.capas[0]
        pos = posiciones(capa.modelo)
        # Corta por debajo de t1 (t1->1), dejando 0, t1 y rama derecha en hoja 1, y 1..3, tv en hoja 2.
        sx, y_t1 = pos[d["t1"]]
        y_s1 = pos[d["s1"]][1] - H
        ym = (y_t1 + y_s1) / 2
        self.arrastrar((sx - 24, ym), (sx + 24, ym))

        hojas = self.e.ed.sheet_links()
        self.assertEqual(len(hojas), 2, self.w.statusBar().currentMessage())
        esperado_izq_abajo = set(d["izq"]) - {d["t1"]}
        self.assertEqual(set(hojas[0]["refs"]), {d["s0"], d["t1"], *d["der"]})
        self.assertEqual(set(hojas[1]["refs"]), esperado_izq_abajo)
        capa1, capa2 = self.p.documentos_hojas()[0].capas[0], self.p.documentos_hojas()[1].capas[0]
        self.assertEqual({t[2] for t in capa1.modelo.get("_terminales", ())}, {"Etapa 1\nPágina 2", "Etapa 3\nPágina 2"})
        self.assertEqual({t[2] for t in capa2.modelo.get("_terminales", ())}, {"Etapa 0\nPágina 1"})

    def test_SPLN403_ambas_ramas_y_tramo_comun(self):
        """Un arrastre que cruza ambas ramas o su tramo común separa ambas ramas sin repartir por altura."""
        d = self._dibujo_responsable()
        self.enviar(d["todo"])
        capa = self.p.editor.documento.capas[0]
        pos = posiciones(capa.modelo)

        # 1) Dos ramas en el mismo arrastre a distinta altura: debajo de t1 y entre 4 y t4.
        y_izq = (pos[d["t1"]][1] + pos[d["s1"]][1] - H) / 2
        y_der = (pos[d["s4"]][1] + H + pos[d["t4"]][1]) / 2
        txd = pos[d["td"]][0]
        prop = self.arrastrar((pos[d["t1"]][0] - 24, y_izq), (txd + 24, y_der))
        self.assertIsNotNone(prop)
        self.assertIsNone(prop.corte_linea)
        hojas = self.e.ed.sheet_links()
        self.assertEqual(len(hojas), 2)
        self.assertEqual(set(hojas[0]["refs"]), {d["s0"], d["t1"], d["td"], d["s4"]})
        self.assertEqual(
            set(hojas[1]["refs"]),
            (set(d["izq"]) - {d["t1"]}) | (set(d["der"]) - {d["td"], d["s4"]}),
        )

        # Deshacer y probar el tramo común de la divergencia (justo debajo de la etapa 0).
        QTest.keyClick(self.p.editor.vista, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(len(self.e.ed.sheet_links()), 1)
        capa = self.p.editor.documento.capas[0]
        pos = posiciones(capa.modelo)
        sx0, sy0 = pos[d["s0"]]
        y_comun = sy0 + H + 8
        self.arrastrar((sx0 - 20, y_comun), (sx0 + 20, y_comun))
        hojas = self.e.ed.sheet_links()
        self.assertEqual(len(hojas), 2, self.w.statusBar().currentMessage())
        self.assertEqual(set(hojas[0]["refs"]), {d["s0"]})
        self.assertEqual(set(hojas[1]["refs"]), set(d["izq"] + d["der"]))

        # Si se cortan todas las salidas de la etapa 0 (más la vuelta que llega a ella), cada rótulo va sin solaparse.
        capa1 = self.p.documentos_hojas()[0].capas[0]
        escena1 = QGraphicsScene()
        dibujar_terminales(escena1, capa1.modelo)
        etqs = [i for i in escena1.items()
                if isinstance(i, QGraphicsTextItem) and i.toPlainText().startswith("Etapa")]
        self.assertEqual(len(etqs), 3)
        self.assertEqual({t[2] for t in capa1.modelo.get("_terminales", ())}, {
            "Etapa 1\nPágina 2", "Etapa 4\nPágina 2", "Etapa 3\nPágina 2",
        })
        cajas_rot = []
        for eti in etqs:
            pag = min(
                (p for p in escena1.items()
                 if isinstance(p, QGraphicsTextItem) and p is not eti and p.toPlainText().startswith("Página")),
                key=lambda p: abs(p.sceneBoundingRect().center().x() - eti.sceneBoundingRect().center().x())
                + abs(p.sceneBoundingRect().top() - eti.sceneBoundingRect().bottom()),
            )
            cajas_rot.append(eti.sceneBoundingRect().united(pag.sceneBoundingRect()))
        for idx in range(len(cajas_rot)):
            for jdx in range(idx + 1, len(cajas_rot)):
                self.assertFalse(cajas_rot[idx].intersects(cajas_rot[jdx]))

    def test_SPLN404_divergencia_convergente_avisa_si_no_separa_y_corta_si_cruza_ambas(self):
        """En una convergencia, cortar una sola rama no separa y avisa qué más cruzar; cortar ambas sí separa."""
        ed = self.e.ed
        self._variables("a", "b", "c", "d")
        s0 = ed.add_step("g", "0", initial=True, at=(200, 80))
        t1, _ = ed.add_transition("g", "a", pre=[s0], at=(100, 160), label="t1")
        s1 = ed.add_step("g", "1", at=(100, 240))
        ed.connect(t1, s1)
        t2, _ = ed.add_transition("g", "b", pre=[s1], at=(100, 320), label="t2")

        t3, _ = ed.add_transition("g", "c", pre=[s0], at=(320, 160), label="t3")
        s2 = ed.add_step("g", "2", at=(320, 240))
        ed.connect(t3, s2)
        t4, _ = ed.add_transition("g", "d", pre=[s2], at=(320, 320), label="t4")

        s3 = ed.add_step("g", "3", at=(200, 440))
        ed.connect(t2, s3)
        ed.connect(t4, s3)
        self.e.cambia()
        todo = [s0, t1, s1, t2, t3, s2, t4, s3]
        self.enviar(todo)

        capa = self.p.editor.documento.capas[0]
        pos = posiciones(capa.modelo)
        # Cruza solo t2 -> s3 (rama izquierda debajo de t2): s3 sigue alcanzada por t4.
        ym = (pos[t2][1] + pos[s3][1] - H) / 2
        self.arrastrar((pos[t2][0] - 24, ym - 10), (pos[t2][0] + 24, ym - 10))
        self.assertEqual(len(self.e.ed.sheet_links()), 1)
        aviso = self.w.statusBar().currentMessage()
        self.assertTrue(aviso)
        self.assertTrue("t4" in aviso or "3" in aviso, aviso)

        # Cruza t2 -> s3 y t4 -> s3: ahora s3 se separa a hoja 2.
        self.arrastrar((pos[t2][0] - 24, ym - 10), (pos[t4][0] + 24, ym - 10))
        hojas = self.e.ed.sheet_links()
        self.assertEqual(len(hojas), 2, self.w.statusBar().currentMessage())
        self.assertEqual(set(hojas[0]["refs"]), {s0, t1, s1, t2, t3, s2, t4})
        self.assertEqual(set(hojas[1]["refs"]), {s3})

        # Deshacer y cortar solo arriba de la rama izquierda (s0 -> t1): s3 sigue en hoja 1 y t2 -> s3 también se corta.
        QTest.keyClick(self.p.editor.vista, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(len(self.e.ed.sheet_links()), 1)
        capa = self.p.editor.documento.capas[0]
        pos = posiciones(capa.modelo)
        e_izq = next(l for l in enlaces(capa.modelo) if l["sid"] == s0 and l["tid"] == t1 and l["rol"] == "pre")
        ym_izq = e_izq["pts"][1][1]
        xm_izq = (e_izq["pts"][1][0] + e_izq["pts"][2][0]) / 2
        self.arrastrar((xm_izq, ym_izq - 16), (xm_izq, ym_izq + 16))
        hojas = self.e.ed.sheet_links()
        self.assertEqual(len(hojas), 2, self.w.statusBar().currentMessage())
        self.assertEqual(set(hojas[0]["refs"]), {s0, t3, s2, t4, s3})
        self.assertEqual(set(hojas[1]["refs"]), {t1, s1, t2})
        self.assertEqual(
            self.textos_svg(),
            [{"Etapa 1\nPágina 2", "Etapa 1\nPágina 2"}, {"Etapa 0\nPágina 1", "Etapa 3\nPágina 1"}],
        )

    def test_SPLN405_rama_simultanea_se_corta_debajo_de_la_doble_linea(self):
        """La doble línea de simultaneidad no se parte; una rama simultánea se corta por su enlace inferior."""
        ed = self.e.ed
        self._variables("a", "b")
        s0 = ed.add_step("g", "0", initial=True, at=(200, 80))
        t1, _ = ed.add_transition("g", "a", pre=[s0], at=(200, 160), label="t1")
        s1 = ed.add_step("g", "1", at=(120, 280))
        s2 = ed.add_step("g", "2", at=(320, 280))
        ed.connect(t1, s1)
        ed.connect(t1, s2)
        t2, _ = ed.add_transition("g", "b", pre=[s2], at=(320, 360), label="t2")
        s3 = ed.add_step("g", "3", at=(320, 440))
        ed.connect(t2, s3)
        self.e.cambia()
        todo = [s0, t1, s1, s2, t2, s3]
        self.enviar(todo)

        capa = self.p.editor.documento.capas[0]
        pos = posiciones(capa.modelo)
        # Intentar cruzar justo sobre la doble línea no corta nada.
        e_der = next(l for l in enlaces(capa.modelo) if l["tid"] == t1 and l["sid"] == s2 and l["rol"] == "post")
        y_doble = e_der["pts"][0][1] - 4
        self.arrastrar((pos[s1][0] - 10, y_doble), (pos[s2][0] + 10, y_doble))
        self.assertEqual(len(self.e.ed.sheet_links()), 1)

        # Cruzar solo la rama simultánea derecha debajo de la doble línea pasa solo s2, t2, s3.
        y_rama = (e_der["pts"][0][1] + e_der["pts"][-1][1]) / 2
        self.arrastrar((pos[s2][0] - 24, y_rama), (pos[s2][0] + 24, y_rama))
        hojas = self.e.ed.sheet_links()
        self.assertEqual(len(hojas), 2, self.w.statusBar().currentMessage())
        self.assertEqual(set(hojas[0]["refs"]), {s0, t1, s1})
        self.assertEqual(set(hojas[1]["refs"]), {s2, t2, s3})
        self.assertEqual(self.textos_svg(), [{"Etapa 2\nPágina 2"}, {"Etapa 0\nPágina 1"}])

        # También con barra explícita Y: la doble línea no se parte y cortar debajo de ella pasa solo esa rama.
        self.w, self.e = self.vacio()
        self.p = self.w.panel_planos
        self.addCleanup(self.p.guardar_timer.stop)
        self.addCleanup(self.w.hide)
        self.w.resize(1366, 850)
        self.w.show()
        self.app.processEvents()
        ed = self.e.ed
        self._variables("a", "b")
        bs0 = ed.add_step("g", "0", initial=True, at=(200, 80))
        bt1, _ = ed.add_transition("g", "a", pre=[bs0], at=(200, 160), label="t1")
        bar = ed.add_bar("Y", (80, 220), 300)
        bs1 = ed.add_step("g", "1", at=(120, 300))
        bs2 = ed.add_step("g", "2", at=(320, 300))
        ed.bar_link(bar, "arriba", bt1)
        ed.bar_link(bar, "abajo", bs1)
        ed.bar_link(bar, "abajo", bs2)
        self.e.cambia()
        self.enviar([bs0, bt1, bar, bs1, bs2])
        capa = self.p.editor.documento.capas[0]
        pos = posiciones(capa.modelo)
        # Cruzar la doble línea no corta nada.
        self.arrastrar((100, 224), (360, 224))
        self.assertEqual(len(self.e.ed.sheet_links()), 1)
        # Cruzar el enlace debajo de la doble línea hacia bs2 pasa solo bs2.
        self.arrastrar((pos[bs2][0] - 24, 260), (pos[bs2][0] + 24, 260))
        hojas = self.e.ed.sheet_links()
        self.assertEqual(len(hojas), 2, self.w.statusBar().currentMessage())
        self.assertEqual(set(hojas[0]["refs"]), {bs0, bt1, bar, bs1})
        self.assertEqual(set(hojas[1]["refs"]), {bs2})
        self.assertEqual(self.textos_svg(), [{"Etapa 2\nPágina 2"}, {"Etapa 0\nPágina 1"}])

    def test_SPLN406_vuelta_con_transicion_horizontal_y_vertical(self):
        """Vuelta 3->0: transición horizontal saca flecha a la izquierda sin pisar textos; vertical hacia abajo."""
        for orient in ("izquierda", "abajo"):
            with self.subTest(orient=orient):
                self.w, self.e = self.vacio()
                self.p = self.w.panel_planos
                self.addCleanup(self.p.guardar_timer.stop)
                self.addCleanup(self.w.hide)
                self.w.resize(1366, 850)
                self.w.show()
                self.app.processEvents()
                d = self._dibujo_responsable(orient_vuelta=orient)
                # Trabajar solo con la rama izquierda + 0 para probar la vuelta 3->0 limpia.
                refs = [d["s0"], *d["izq"]]
                self.enviar(refs)
                capa = self.p.editor.documento.capas[0]
                pos = posiciones(capa.modelo)
                # Corta t3 -> s3 para mandar s3 y tv a hoja 2.
                ym = (pos[d["t3"]][1] + pos[d["s3"]][1] - H) / 2
                sx = pos[d["s3"]][0]
                self.arrastrar((sx - 24, ym), (sx + 24, ym))
                hojas = self.e.ed.sheet_links()
                self.assertEqual(len(hojas), 2, self.w.statusBar().currentMessage())

                capa2 = self.p.documentos_hojas()[1].capas[0]
                escena2 = QGraphicsScene()
                dibujar_terminales(escena2, capa2.modelo)
                tv_x, tv_y = posiciones(capa2.modelo)[d["tv"]]
                flechas = self._flechas_escena(escena2)
                self.assertEqual(len(flechas), 2)
                # La flecha de salida de tv está a la altura de tv (horizontal) o debajo de tv (vertical).
                flecha_tv = min(flechas, key=lambda f: (f.sceneBoundingRect().center().x() - tv_x) ** 2 + (f.sceneBoundingRect().center().y() - tv_y) ** 2)
                fbox = flecha_tv.sceneBoundingRect()
                rotulos_tv = [
                    i for i in escena2.items()
                    if isinstance(i, QGraphicsTextItem) and i.sceneBoundingRect().center().y() > pos[d["s3"]][1]
                ]
                self.assertTrue(rotulos_tv)

                if orient == "izquierda":
                    self.assertAlmostEqual(fbox.left(), tv_x - LARGO_SALIDA, delta=1.0)
                    self.assertAlmostEqual(fbox.center().y(), tv_y, delta=1.5)
                    for rt in rotulos_tv:
                        self.assertLess(rt.sceneBoundingRect().right(), fbox.left())
                    # No pisa receptividad ni designación de tv.
                    tv_obj = next(t for t in capa2.modelo["transitions"] if t["id"] == d["tv"])
                    for box_t in rects_textos_t(tv_obj, tv_x, tv_y):
                        if box_t is not None:
                            for rt in rotulos_tv:
                                self.assertFalse(rt.sceneBoundingRect().intersects(box_t))
                else:
                    self.assertAlmostEqual(fbox.bottom(), tv_y + LARGO_SALIDA, delta=1.0)
                    self.assertAlmostEqual(fbox.center().x(), tv_x, delta=1.5)
                    for rt in rotulos_tv:
                        self.assertGreater(rt.sceneBoundingRect().top(), fbox.bottom())

        # También: cortar s3 -> tv con tv horizontal hace que tv reciba la llegada por su lado de entrada (derecha).
        self.w, self.e = self.vacio()
        self.p = self.w.panel_planos
        self.addCleanup(self.p.guardar_timer.stop)
        self.addCleanup(self.w.hide)
        self.w.resize(1366, 850)
        self.w.show()
        self.app.processEvents()
        d = self._dibujo_responsable(orient_vuelta="izquierda")
        self.enviar([d["s0"], *d["izq"]])
        capa = self.p.editor.documento.capas[0]
        e_pre_tv = next(
            l for l in enlaces(capa.modelo)
            if l["sid"] == d["s3"] and l["tid"] == d["tv"] and l["rol"] == "pre"
        )
        ym_pre = e_pre_tv["pts"][-1][1]
        xm_pre = (e_pre_tv["pts"][-2][0] + e_pre_tv["pts"][-1][0]) / 2
        self.arrastrar((xm_pre, ym_pre - 20), (xm_pre, ym_pre + 20))
        hojas = self.e.ed.sheet_links()
        self.assertEqual(len(hojas), 2, self.w.statusBar().currentMessage())
        self.assertEqual(set(hojas[1]["refs"]), {d["tv"]})
        capa2 = self.p.documentos_hojas()[1].capas[0]
        escena2 = QGraphicsScene()
        dibujar_terminales(escena2, capa2.modelo)
        tv_x, tv_y = posiciones(capa2.modelo)[d["tv"]]
        flechas = self._flechas_escena(escena2)
        self.assertEqual(len(flechas), 2)
        # Llegada entra por la derecha hacia (tv_x, tv_y); salida sale hacia la izquierda desde (tv_x, tv_y).
        ll_flecha = max(flechas, key=lambda f: f.sceneBoundingRect().right())
        self.assertAlmostEqual(ll_flecha.sceneBoundingRect().left(), tv_x, delta=1.0)
        self.assertAlmostEqual(ll_flecha.sceneBoundingRect().center().y(), tv_y, delta=1.5)
        self.assertEqual(
            {t[2] for t in capa2.modelo.get("_terminales", ())},
            {"Etapa 3\nPágina 1", "Etapa 0\nPágina 1"},
        )
