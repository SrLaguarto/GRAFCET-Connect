"""REQ-EDT-11: Planos al 100 %, aviso de desborde, corte manual y etiquetas entre hojas."""
import copy
from pathlib import Path
from unittest import mock, skipUnless

from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QDialog
    from escritorio.geometria.enlaces import enlaces
    from escritorio.hojas import CrearHoja
    from escritorio.planos_colocacion import AVISO_DESBORDE
    from grafcet.laminas import ajustes_lamina
    from grafcet.plantillas_tecnicas import plantilla_tecnica


@skipUnless(QT, "requiere PySide6")
class PlanosPLN1(BaseQt):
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

    def cadena(self, n, vuelta=False):
        pasos = self.e.ed
        etapas, transiciones = [], []
        for i in range(n):
            self.soltar_ficha("etapa_inicial" if i == 0 else "etapa", QPointF(100, 80 + i * 160))
            etapas.append(self.e.M["steps"][-1]["id"])
            if i < n - 1 or vuelta:
                self.soltar_ficha("transicion", QPointF(100, 160 + i * 160))
                transiciones.append(self.e.M["transitions"][-1]["id"])
        for i, t in enumerate(transiciones):
            pasos.connect(etapas[i], t)
            pasos.connect(t, etapas[(i + 1) % n])
        self.e.cambia()
        return etapas, transiciones

    def cfg(self):
        return ajustes_lamina({
            "formato": "A3", "orientacion": "vertical", "plantilla": plantilla_tecnica(297, 420),
            "campos": {"titulo": "Ejercicio"},
        })

    def enviar(self, refs):
        def aceptar(d):
            d.configuracion = self.cfg()
            d.nombre.setText("Ejercicio")
            return QDialog.DialogCode.Accepted

        self.e.seleccionar(refs)
        with mock.patch.object(CrearHoja, "exec", aceptar):
            self.w.a_enviar_lamina.trigger()
        self.app.processEvents()
        return self.p.hoja_id

    def en_vista(self, punto):
        escala, origen = self.p.editor.vista.transformacion_hoja()
        return (origen + punto * escala).toPoint()

    def cortar(self, tid, sid, desde_menu=False, ancho_extra=0):
        vista = self.p.editor.vista
        capa = vista.documento.capas[0]
        if desde_menu:
            menu = self.p.crear_menu_lienzo(self.en_vista(capa.destino(0).center()))
            next(a for a in menu.actions() if a.text() == "Recortar GRAFCET").trigger()
            menu.deleteLater()
        else:
            self.p.a_cortar_grafcet.trigger()
        enlace = next(l for l in enlaces(capa.modelo) if l["tid"] == tid and l["sid"] == sid and l["rol"] == "post")
        a, b = max(zip(enlace["pts"], enlace["pts"][1:]), key=lambda par: sum(
            abs(x - y) for x, y in zip(*par)))
        centro = (QPointF(*a) + QPointF(*b)) / 2
        izquierda = capa.destino(0).topLeft() + (centro + QPointF(-24, 0) - capa.limites.topLeft()) * capa.factor
        derecha = capa.destino(0).topLeft() + (centro + QPointF(24 + ancho_extra, 0) - capa.limites.topLeft()) * capa.factor
        p0, p1 = self.en_vista(izquierda), self.en_vista(derecha)
        QTest.mousePress(vista, Qt.MouseButton.LeftButton, pos=p0)
        QTest.mouseMove(vista, p1)
        QTest.mouseRelease(vista, Qt.MouseButton.LeftButton, pos=p1)
        self.app.processEvents()

    def test_SPLN101_enviar_cadena_larga_y_corta_a_a3(self):
        """REQ-EDT-11: Enviar conserva el 100 % y marca la cadena larga aunque rebase el papel."""
        etapas, transiciones = self.cadena(18)
        corta = self.enviar(etapas[:8] + transiciones[:7])
        self.assertEqual(self.p.graficos[0]["porcentaje"], 100)
        self.assertFalse(self.p.editor.documento.se_sale())
        self.w._mostrar_pagina(False)
        larga = self.enviar(etapas + transiciones)
        self.assertNotEqual(corta, larga)
        d = self.p.editor.documento
        self.assertEqual((d.ancho, d.alto, d.total, self.p.graficos[0]["porcentaje"]), (297, 420, 1, 100))
        self.assertEqual(d.capas[0].total, 1)
        self.assertTrue(d.se_sale())
        self.assertEqual(self.w.statusBar().currentMessage(), AVISO_DESBORDE)
        rect = d.capas[0].destino(0)
        self.assertAlmostEqual(rect.center().x(), d.contenido.center().x())
        self.assertAlmostEqual(rect.top(), d.contenido.top())
        self.assertGreater(self.p.editor.vista.limites_planos.bottom(), d.alto)
        imagen = self.p.editor.vista.grab().toImage()
        pos = self.en_vista(QPointF(rect.center().x(), d.alto + 15))
        pixel = imagen.pixelColor(pos)
        self.assertGreater(pixel.red(), pixel.green() + 10)

    def test_SPLN102_traer_directo_y_sin_hueco_conservan_100(self):
        """REQ-EDT-11: Traer directo coloca debajo de las capas existentes si no hay hueco."""
        etapas, transiciones = self.cadena(18)
        self.enviar(etapas[:1])
        self.p.traer_directo(etapas + transiciones)
        self.assertEqual([g["porcentaje"] for g in self.p.graficos], [100, 100])
        a, b = [c.destino(0) for c in self.p.editor.documento.capas]
        self.assertGreaterEqual(b.top(), a.bottom())
        self.assertTrue(self.p.editor.documento.se_sale())

    def test_SPLN103_mover_y_escalar_pueden_salirse_y_volver(self):
        """REQ-EDT-11: El arrastre y el tamaño permiten desbordar y recuperar la colocación."""
        etapas, transiciones = self.cadena(9)
        self.enviar(etapas + transiciones)
        p = self.p
        inicial = p.graficos[0]["offset_mm"][:]
        vista = p.editor.vista
        punto = p.editor.documento.capas[0].destino(0).center()
        a = self.en_vista(punto)
        b = self.en_vista(punto + QPointF(0, 235))
        QTest.mousePress(vista, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.AltModifier, a)
        QTest.mouseMove(vista, b)
        QTest.mouseRelease(vista, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.AltModifier, b)
        self.assertNotEqual(p.graficos[0]["offset_mm"], inicial)
        self.assertTrue(p.editor.documento.se_sale())
        p.colocar(inicial)
        self.assertFalse(p.editor.documento.se_sale())
        p.tamano.setValue(200)
        self.assertTrue(p.editor.documento.se_sale())
        p.tamano.setValue(100)
        self.assertFalse(p.editor.documento.se_sale())
        self.assertNotEqual(self.w.statusBar().currentMessage(), AVISO_DESBORDE)

    def test_SPLN104_exportacion_e_impresion_prevalidan_todas_las_hojas_solicitadas(self):
        """REQ-EDT-11: La salida valida la hoja o el conjunto solicitado."""
        etapas, transiciones = self.cadena(8)
        falta = self.enviar(etapas + transiciones)
        p = self.p
        p.colocar([0, 250])
        aviso = "La hoja «Ejercicio» tiene un GRAFCET que se sale: córtalo o redúcelo antes de exportar"
        carpeta = Path(self.tmp.name)
        with (mock.patch("escritorio.laminas.avisar") as alertar,
              mock.patch("escritorio.laminas.QPrintDialog") as imprimir):
            for svg, extension in ((True, "svg"), (False, "pdf")):
                ruta = carpeta / f"salida.{extension}"
                p.editor._ejecutar_exportacion(p.editor.documento, ruta, svg, False)
                self.assertEqual(alertar.call_args.args[2], aviso)
                self.assertFalse(ruta.exists())
            p.a_imprimir.trigger()
            self.assertEqual(alertar.call_args.args[2], aviso)
            imprimir.assert_not_called()
        with (mock.patch("escritorio.laminas.avisar") as alertar,
              mock.patch("escritorio.laminas.QFileDialog.getSaveFileName") as dialogo):
            p.a_exportar.trigger()
            self.assertEqual(alertar.call_args.args[2], aviso)
            dialogo.assert_not_called()
        primera = self.e.ed.add_plan_page(None, self.cfg(), "Primera")
        self.e.ed.move_sheet(primera, -1)
        self.w.mostrar_hoja(primera)
        proyecto = carpeta / "proyecto.pdf"
        with self.assertRaisesRegex(ValueError, aviso):
            p.exportar_pdf_proyecto(proyecto)
        self.assertFalse(proyecto.exists())
        self.assertTrue(p.exportar_pdf_proyecto(proyecto, solo_actual=True)[0].exists())
        self.w.mostrar_hoja(falta)
        p.colocar([0, 0])
        p.exportar_pdf_proyecto(proyecto)
        svg = carpeta / "valida.svg"
        p.editor.documento.exportar_svg(svg)
        self.assertTrue(svg.exists())

    def test_SPLN105_corte_reparte_refs_y_ctrl_z_restaura(self):
        """REQ-EDT-11: Cortar reparte las referencias y su deshacer restaura la hoja original."""
        etapas, transiciones = self.cadena(12)
        ident = self.enviar(etapas + transiciones)
        original = copy.deepcopy(self.e.ed.model)
        self.p.cambiar_tamano(85)
        antes = self.e.ed.sheet_links()
        capa = self.p.editor.documento.capas[0]
        origen = capa.destino(0).topLeft() - capa.limites.topLeft() * capa.factor
        historial = len(self.e.ed.undo_stack)
        self.cortar(transiciones[7], etapas[8])
        a, b = self.e.ed.sheet_links()
        self.assertEqual(a["id"], ident)
        self.assertEqual(set(a["refs"]), set(etapas[:8] + transiciones[:8]))
        self.assertEqual(set(b["refs"]), set(etapas[8:] + transiciones[8:]))
        self.assertEqual(a["ajustes"], b["ajustes"])
        self.assertEqual((a["grafcets"][0]["porcentaje"], b["grafcets"][0]["porcentaje"]), (85, 100))
        capa = self.p.editor.documento.capas[0]
        ahora = capa.destino(0).topLeft() - capa.limites.topLeft() * capa.factor
        self.assertLess((origen - ahora).manhattanLength(), 1e-6)
        self.assertEqual(self.e.ed.model, original)
        self.assertEqual(len(self.e.ed.undo_stack), historial + 1)
        QTest.keyClick(self.p.editor.vista, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(self.e.ed.sheet_links(), antes)
        self.assertEqual(len(self.p.editor.documento.capas), 1)
        self.assertEqual(self.e.ed.model, original)

    def test_SPLN106_terminales_ida_vuelta_svg_y_renumeracion(self):
        """REQ-EDT-11: El SVG refleja ambos sentidos del enlace y el orden vigente."""
        etapas, transiciones = self.cadena(12, vuelta=True)
        a = self.enviar(etapas + transiciones)
        # Reserva sitio para la llegada superior y la salida inferior antes de comprobar el SVG.
        self.p.cambiar_tamano(90)
        x, y = self.p.graficos[0]["offset_mm"]
        self.p.colocar([x, y + 15])
        self.cortar(transiciones[7], etapas[8], desde_menu=True)
        self.assertEqual(len(self.e.ed.sheet_links()), 2, self.w.statusBar().currentMessage())
        textos = self.textos_svg()
        self.assertEqual(textos[0], {"Etapa 8\nPágina 2", "Etapa 11\nPágina 2"})
        self.assertEqual(textos[1], {"Etapa 7\nPágina 1", "Etapa 0\nPágina 1"})
        self.p.mover_hoja(1)
        self.assertEqual(self.p.hoja_id, a)
        textos = self.textos_svg()
        self.assertEqual(textos[0], {"Etapa 7\nPágina 2", "Etapa 0\nPágina 2"})
        self.assertEqual(textos[1], {"Etapa 8\nPágina 1", "Etapa 11\nPágina 1"})

    def textos_svg(self):
        from xml.etree import ElementTree
        textos = []
        for i, doc in enumerate(self.p.documentos_hojas()):
            ruta = Path(self.tmp.name) / f"hoja-{i}.svg"
            doc.exportar_svg(ruta)
            raiz = ElementTree.parse(ruta).getroot()
            lineas = [
                limpio
                for t in raiz.iter("{http://www.w3.org/2000/svg}text")
                for limpio in (" ".join((t.text or "").split()),)
                if limpio.startswith(("Etapa ", "Etapas ", "Página "))
            ]
            rotulos = set()
            k = 0
            while k < len(lineas):
                if lineas[k].startswith(("Etapa ", "Etapas ")) and k + 1 < len(lineas) and lineas[k + 1].startswith("Página "):
                    rotulos.add(f"{lineas[k]}\n{lineas[k + 1]}")
                    k += 2
                else:
                    rotulos.add(lineas[k])
                    k += 1
            textos.append(rotulos)
        return textos

    def test_SPLN107_corte_etapa_transicion_permitido_y_rechaza_recinto_partido(self):
        """REQ-EDT-11: Se puede cortar etapa→transición por rama, pero el corte no divide un recinto."""
        etapas, transiciones = self.cadena(5)
        ed = self.e.ed
        otro, _ = ed.add_transition("g", "", [etapas[0]], [], at=(260, 440))
        self.e.cambia()
        self.enviar(etapas + transiciones + [otro])
        self.cortar(transiciones[1], etapas[2])
        a, b = self.e.ed.sheet_links()
        self.assertEqual(set(a["refs"]), set(etapas[:2] + transiciones[:2] + [otro]))
        self.assertEqual(set(b["refs"]), set(etapas[2:] + transiciones[2:]))

        self.w._mostrar_pagina(False)
        duenio = ed.add_step("g", "Dueño", kind="enclosing", at=(420, 80))
        recinto = ed.add_partial("Seguridad")
        ed.add_enclosure(duenio, recinto)
        dentro = ed.add_step(recinto, "20", at=(560, 240))
        t_rec, _ = ed.add_transition(recinto, "", [dentro], [], at=(560, 380))
        fuera = ed.add_step(recinto, "21", at=(560, 520))
        ed.connect(t_rec, fuera)
        self.e.cambia()
        self.enviar(etapas + transiciones + [duenio, recinto, dentro, t_rec, fuera])
        antes = self.estado(self.e)
        self.cortar(t_rec, fuera)
        self.assertIn("se cortaría el recinto «Seguridad»", self.w.statusBar().currentMessage())
        self.assertEqual(self.estado(self.e), antes)

    def test_SPLN108_corte_usa_hoja_siguiente_y_un_terminal_por_rama(self):
        """REQ-EDT-11: Cada rama remota tiene un terminal y usa la hoja siguiente."""
        etapas, transiciones = self.cadena(8)
        rama = self.e.ed.add_step("g", "20", at=(260, 80 + 4 * 160))
        self.e.ed.connect(transiciones[3], rama)
        otra = self.e.ed.add_step("g", "21", at=(460, 80))
        self.e.cambia()
        a = self.enviar(etapas + transiciones + [rama])
        b = self.e.ed.add_plan_page(None, self.cfg(), "Siguiente")
        self.e.ed.set_page_graphics(b, [{"refs": [otra], "porcentaje": 50, "offset_mm": [0, 0]}])
        self.p.mostrar(a)
        self.cortar(transiciones[3], etapas[4], ancho_extra=280)
        _, segunda = self.e.ed.sheet_links()
        self.assertEqual(segunda["id"], b)
        self.assertEqual([g["porcentaje"] for g in segunda["grafcets"]], [50, 100])
        capas = self.p.documentos_hojas()[1].capas
        self.assertFalse(capas[0].destino(0).intersects(capas[1].destino(0)))
        self.assertEqual(self.textos_svg()[0], {"Etapa 4\nPágina 2", "Etapa 20\nPágina 2"})

    def test_SPLN109_tras_cortar_con_vuelta_ninguna_hoja_se_sale_y_sigue_la_columna(self):
        """REQ-EDT-11: la etiqueta de llegada nueva (vuelta a la etapa 0) no deja la parte de arriba fuera del marco, y la
        continuación en una hoja vacía sigue en la misma columna que la parte de arriba."""
        from escritorio.planos_corte import _x_mm
        etapas, transiciones = self.cadena(12, vuelta=True)
        self.enviar(etapas + transiciones)
        self.cortar(transiciones[6], etapas[7])
        hojas = [h["id"] for h in self.e.ed.sheet_links()]
        self.assertEqual(len(hojas), 2)
        columnas = []
        for ident, etapa in zip(hojas, (etapas[0], etapas[7])):
            self.p.mostrar(ident)
            self.app.processEvents()
            self.assertFalse(self.p.editor.documento.se_sale())
            columnas.append(_x_mm(self.p.editor.documento.capas[0], etapa))
        self.assertAlmostEqual(columnas[0], columnas[1], places=3)
