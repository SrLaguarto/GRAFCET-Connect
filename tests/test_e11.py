"""Regresiones del temporizador, las barras, Propiedades y las guías de Planos."""
import unittest
from collections import Counter
from unittest.mock import patch

try:
    from PySide6.QtCore import QEvent, QObject, QPointF, QRect, QRectF, Qt
    from PySide6.QtGui import QDropEvent, QFontDatabase, QFontInfo, QImage, QMouseEvent, QPainter
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QStyle, QStyleOptionButton
except ImportError:
    QT = False
else:
    from escritorio import bloques
    from escritorio.bloques import superficie as bloques_superficie
    from escritorio.guias_planos import GuiasPlanos
    from test_auditoria_maquetacion import regla_R_TXT
    from tools import hoja_contactos as hc

    QT = True

IZQUIERDO = Qt.MouseButton.LeftButton if QT else None


if QT:
    class EventosGeometria(QObject):
        def __init__(self, *objetivos):
            super().__init__()
            self.objetivos = objetivos
            self.eventos = Counter()

        def eventFilter(self, objeto, evento):  # noqa: N802
            if objeto in self.objetivos and evento.type() in (
                QEvent.Type.Show, QEvent.Type.Hide, QEvent.Type.Move, QEvent.Type.Resize, QEvent.Type.ZOrderChange
            ):
                self.eventos[objeto, evento.type()] += 1
            return False


@unittest.skipUnless(QT, "Falta PySide6")
class RetoquesE11(unittest.TestCase):
    def contexto(self, preparar=hc._edicion if QT else None):
        c = hc.Contexto(1366, 768)
        self.addCleanup(c.cerrar)
        self.enterContext(hc._sin_cuadros())
        preparar(c)
        return c

    def test_temporizador_pendiente_se_puede_reabrir_y_completar(self):
        c = self.contexto()
        t = c.ids["transiciones"][0]
        c.e.seleccionar([t])
        c.w._abrir_opciones()
        p = c.w.props
        prog = p.prog
        prog.b_limpiar.click()
        prog.banda.botones["tiempo"][0].click()
        hc._bombear()
        a = prog.lienzo
        self.assertEqual((a.arbol["t1"], a.arbol["a"], a.arbol["t2"]), ("", None, ""))
        self.assertEqual((prog.faltan_huecos(), p.t_estado.text()), (3, "Faltan 3 huecos"))
        self.assertIsNotNone(c.e.comprobar(t, prog.texto()))
        caja = a.motor.caja(a.arbol, (0,), 500)
        self.assertEqual([(it.clave, it.texto, it.vacio) for _, _, it in caja.items if isinstance(it, bloques._Pieza)
                          and it.tipo == "campo"], [("t1", "?", True), ("t2", "?", True)])
        self.assertTrue(any(isinstance(it, bloques._Caja) and it.nodo is None for _, _, it in caja.items))
        prog.poner("marcha")
        prog.poner(c.e.texto_usuario(t))
        self.assertEqual(prog.faltan_huecos(), 3)
        self.assertTrue(a.soltar(("a",), bloques.var("marcha")))
        self.assertEqual(prog.faltan_huecos(), 2)
        self.assertIsNotNone(c.e.comprobar(t, prog.texto()))
        self.assertTrue(a.editar_campo((0,), "t1", "2s"))
        self.assertIsNone(c.e.comprobar(t, prog.texto()))
        self.assertTrue(a.editar_campo((0,), "t2", "3s"))
        self.assertEqual(prog.texto(), "2s/marcha/3s")
        self.assertEqual(prog.faltan_huecos(), 0)

    def comprobar_boton(self, boton):
        self.assertTrue(boton.isVisible())
        self.assertTrue(boton.parentWidget().rect().contains(boton.geometry()))
        op = QStyleOptionButton()
        boton.initStyleOption(op)
        interior = boton.style().subElementRect(QStyle.SubElement.SE_PushButtonContents, op, boton)
        icono = 0 if op.icon.isNull() else op.icon.actualSize(op.iconSize).width() + (4 if boton.text() else 0)
        self.assertGreaterEqual(interior.width(), op.fontMetrics.horizontalAdvance(boton.text()) + icono, boton.text())
        if "Segoe UI" in QFontDatabase.families():
            self.assertEqual(QFontInfo(boton.font()).family(), "Segoe UI")

    def test_botones_de_ambas_bandas_caben_tambien_en_modo_compacto(self):
        hc.aplicacion()
        for valor, etiquetas in ((False, {"( … )", "Temporizador", "= ≠ < ≥"}),
                                 (True, {"( … )", "Número"})):
            p = bloques.Programador(lambda: ({}, []), valor=valor)
            p.setStyleSheet('QWidget { font-family: "Segoe UI"; }')
            self.addCleanup(p.close)
            p.show()
            for ancho in (960, 540, 450):
                with self.subTest(valor=valor, ancho=ancho):
                    p.resize(ancho, 420)
                    hc._bombear()
                    insercion = p.banda._caja_ins.visibles()
                    if ancho == 450 and not valor:
                        self.assertEqual([b.text() for b in insercion], ["(…)", "", "≥", "0", "1"])
                        self.assertFalse(insercion[1].icon().isNull())
                    self.assertEqual(len({b.y() for b in insercion}), 1)
                    for b in p.banda._caja_ins.visibles() + p.banda._caja_herr.visibles():
                        if b.text() in etiquetas.union({"Copiar", "Pegar", "Limpiar", "(…)", "≥"}) or (
                            hasattr(b, "icon") and not b.icon().isNull()
                        ):
                            self.comprobar_boton(b)
                    self.assertEqual(regla_R_TXT(p.banda), [])

    def accion_numerica(self, c):
        c.e.nueva_variable("contador", "internal", {"kind": "int"})
        etapa = c.ids["etapas"][0]
        c.e.poner_accion(etapa, {"tipo": "activacion", "variable": "contador", "valor": "0"})
        aid = next(a["id"] for a in c.e.acciones(etapa) if a["variable"] == "contador")
        c.e.accion, c.e.ver_accion, c.e.sel = aid, True, [etapa]
        c.e.cambiado.emit()
        c.w._abrir_opciones()
        hc._bombear()
        return aid, c.w.props.accion.prog

    def test_escribir_y_arrastrar_no_recoloca_ni_redimensiona_propiedades(self):
        c = self.contexto()
        aid, p = self.accion_numerica(c)
        flotante, a = c.w.flot.principal, p.lienzo
        a._calcular(a.width())
        campo = next(r.center().toPoint() for r, tipo, _, _ in a._piezas if tipo == "campo")
        QTest.mouseDClick(a, IZQUIERDO, pos=campo)
        hc._bombear()
        medidor = EventosGeometria(flotante, a)
        app = hc.aplicacion()
        app.installEventFilter(medidor)
        self.addCleanup(app.removeEventFilter, medidor)
        inicial, carril = QRect(flotante.geometry()), QRect(a.geometry())

        def soltar(drag, ventana):
            hc._bombear()
            self.assertTrue(p._zona_borrado.isVisible())
            self.assertEqual(a.geometry(), carril)
            evento = QDropEvent(QPointF(a.width() - 10, 35), Qt.DropAction.MoveAction, drag.mimeData(),
                                IZQUIERDO, Qt.KeyboardModifier.NoModifier)
            a.dropEvent(evento)
            hc._bombear()

        with (patch.object(flotante, "setGeometry", wraps=flotante.setGeometry) as geometria,
              patch.object(flotante, "clearMask", wraps=flotante.clearMask) as mascara):
            QTest.keyClicks(a._editor, "42")
            hc._bombear()
            QTest.keyClick(a._editor, Qt.Key.Key_Return)
            hc._bombear()
            self.assertEqual(c.e.datos_accion(aid)["valor"], "42")
            geometria.assert_not_called()
            mascara.assert_not_called()
        self.assertEqual(medidor.eventos, {})
        self.assertEqual(flotante.geometry(), inicial)
        datos = {**c.e.datos_accion(aid), "valor": "42 + 1"}
        self.assertIsNone(c.e.cambiar_accion(aid, datos))
        hc._bombear()
        medidor.eventos.clear()
        carril = QRect(a.geometry())
        with (patch.object(flotante, "setGeometry", wraps=flotante.setGeometry) as geometria,
              patch.object(bloques_superficie, "ejecutar_arrastre", side_effect=soltar)):
            a._arrastrar((0, "a"))
            hc._bombear()
            geometria.assert_not_called()
        self.assertEqual(c.e.datos_accion(aid)["valor"], "1 + 42")
        self.assertEqual(medidor.eventos, {})
        self.assertFalse(p._zona_borrado.isVisible())
        arrastre = c.w.flot.arrastre
        arrastre.movida = True
        arrastre.limitar(inicial.topLeft() - QPointF(300, 0).toPoint())
        movida = QRect(flotante.geometry())
        self.assertLess(movida.left(), inicial.left())
        self.assertTrue(a.editar_campo((0, "b"), "v", "49"))
        hc._bombear()
        self.assertEqual(flotante.geometry(), movida)

    @staticmethod
    def raton(vista, tipo, punto, modificador=Qt.KeyboardModifier.NoModifier if QT else None):
        escala = vista._escala_hoja()
        d = vista.documento
        origen = QPointF((vista.width() - d.ancho * escala) / 2, (vista.height() - d.alto * escala) / 2)
        pos = origen + punto * escala
        boton = Qt.MouseButton.NoButton if tipo == QEvent.Type.MouseMove else IZQUIERDO
        botones = Qt.MouseButton.NoButton if tipo == QEvent.Type.MouseButtonRelease else IZQUIERDO
        evento = QMouseEvent(tipo, pos, vista.mapToGlobal(pos), boton, botones, modificador)
        hc.aplicacion().sendEvent(vista, evento)

    def test_texto_ajusta_a_otro_texto_y_al_cajetin_con_un_deshacer(self):
        c = self.contexto(hc._planos(True))
        p = c.w.panel_planos
        vista = p.editor.vista
        textos = [{"kind": "text", "text": "Texto", "x": x, "y": y, "height": 4,
                   "rotation": 0, "valign": "top"} for x, y in ((45, 60), (117, 150))]
        linea = {"kind": "line", "points": [20, 100, 180, 100]}
        p.editor.establecer_plantilla({
            "version": 1, "size": [210, 297], "source": "DXF",
            "title_box": [20, 100, 60, 25], "primitives": [*textos, linea],
        })
        p.aplicar()
        hc._bombear()
        item, otro = vista.textos.items
        caja, objetivo = item.sceneBoundingRect(), otro.sceneBoundingRect()
        k = vista._escala_hoja()
        inicio = caja.center()
        delta = QPointF(objetivo.left() - caja.left() + 2 / k, 100 - caja.top() + 2 / k)
        con_alt = Qt.KeyboardModifier.AltModifier
        self.raton(vista, QEvent.Type.MouseButtonPress, inicio)
        self.raton(vista, QEvent.Type.MouseMove, inicio + delta, con_alt)
        self.assertEqual(vista.guias.lineas, (None, None))
        self.assertAlmostEqual(item.sceneBoundingRect().left(), objetivo.left() + 2 / k)
        historial = len(c.e.ed.undo_stack)
        self.raton(vista, QEvent.Type.MouseMove, inicio + delta)
        x, y = vista.guias.lineas
        self.assertIsNotNone(x)
        self.assertEqual(y, 100)
        self.assertAlmostEqual(item.sceneBoundingRect().left(), objetivo.left())
        self.assertAlmostEqual(item.sceneBoundingRect().top(), 100)
        self.assertEqual(len(c.e.ed.undo_stack), historial)
        self.raton(vista, QEvent.Type.MouseButtonRelease, inicio + delta)
        self.assertEqual(vista.guias.lineas, (None, None))
        self.assertEqual(len(c.e.ed.undo_stack), historial + 1)
        c.w.a_deshacer.trigger()
        hc._bombear()
        self.assertEqual(p.editor.vista.textos.items[0].pos(), QPointF(45, 60))

    def test_grafcet_ajusta_su_centro_a_una_linea_y_un_texto_a_su_borde(self):
        c = self.contexto(hc._planos(True))
        p = c.w.panel_planos
        vista = p.editor.vista
        linea = {"kind": "path", "points": [[125, 70], [125, 150], [170, 150]]}
        texto = {"kind": "text", "text": "Nota", "x": 50, "y": 75, "height": 4, "rotation": 0, "valign": "top"}
        p.editor.establecer_plantilla({"version": 1, "size": [210, 297], "source": "DXF",
                                      "primitives": [linea, texto]})
        p.aplicar()
        hc._bombear()
        capa = vista.documento.capas[0]
        caja = capa.destino(0)
        k = vista._escala_hoja()
        destino = QPointF(125 + 1 / k, 124)
        self.raton(vista, QEvent.Type.MouseButtonPress, caja.center())
        self.raton(vista, QEvent.Type.MouseMove, destino)
        self.assertEqual(vista.guias.lineas[0], 125)
        self.raton(vista, QEvent.Type.MouseButtonRelease, destino)
        caja = vista.documento.capas[0].destino(0)
        self.assertAlmostEqual(caja.center().x(), 125)
        item = vista.textos.items[0]
        rect = item.sceneBoundingRect()
        a = rect.center()
        b = a + QPointF(caja.right() - rect.left() + 1 / k, 30)
        self.raton(vista, QEvent.Type.MouseButtonPress, a)
        self.raton(vista, QEvent.Type.MouseMove, b)
        self.assertAlmostEqual(item.sceneBoundingRect().left(), caja.right())
        self.raton(vista, QEvent.Type.MouseButtonRelease, b)
        self.assertEqual(vista.guias.lineas, (None, None))

    def test_guias_eligen_el_borde_o_centro_mas_cercano_segun_el_zoom(self):
        guias = GuiasPlanos()
        guias.objetivos = ([28.0, 29.0, 45.0], [30.0, 50.0])
        caja = QRectF(10, 20, 16, 8)
        for escala, esperado in ((2, (28.0, 30.0)), (4, (None, None))):
            with self.subTest(escala=escala):
                movida = guias.ajustar(caja, escala, libre=False)
                self.assertEqual(guias.lineas, esperado)
                if escala == 2:
                    self.assertEqual((movida.right(), movida.bottom()), (28.0, 30.0))
        guias.objetivos = ([20.0], [24.0])
        self.assertEqual(guias.ajustar(caja, 2, libre=False).center(), QPointF(20, 24))
        imagen = QImage(55, 55, QImage.Format.Format_ARGB32)
        imagen.fill(Qt.GlobalColor.white)
        with QPainter(imagen) as pintor:
            guias.pintar(pintor, 55, 55)
        trazo = [imagen.pixelColor(20, y) != Qt.GlobalColor.white for y in range(20)]
        self.assertTrue(any(trazo))
        self.assertFalse(all(trazo))
        self.assertEqual(guias.ajustar(caja, 2, libre=True), caja)
        self.assertEqual(guias.lineas, (None, None))

    def test_auditoria_senala_en_un_dialogo_un_boton_comun_con_relleno_recortado(self):
        from PySide6.QtWidgets import QDialog, QPushButton

        hc.aplicacion()
        d = QDialog()
        self.addCleanup(d.close)
        b = QPushButton("Configurar…", d)
        b.setStyleSheet("padding: 0 16px; border: 1px solid black;")
        b.setFixedWidth(b.fontMetrics().horizontalAdvance(b.text()) + 20)
        d.show()
        hc._bombear()
        self.assertTrue(any("Configurar…" in h for h in regla_R_TXT(d)))
