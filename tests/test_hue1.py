"""HUE1: abrir sitio al crecer y recolocar al soltar una pieza."""
import unittest
from copy import deepcopy
from math import ceil

from test_editor_cadenas import QT

if QT:
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QFocusEvent, QMouseEvent
    from PySide6.QtWidgets import QApplication, QGraphicsLineItem

    from escritorio.diagrama import H, SX, VistaDiagrama, cajas_parciales, posiciones
    from escritorio.edicion import Edicion
    from escritorio.edicion.constantes import DY, MSG_SOLAPE
    from escritorio.geometria.base import REJILLA, REJILLA_Y, Rect
    from escritorio.geometria.huecos import choques, nuevos_choques
    from tools.qt_pruebas import preparar_fuentes_offscreen


LARGA = "Motor_permiso_marcha_manual"


@unittest.skipUnless(QT, "PySide6 no está instalado")
class AbrirHueco(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        preparar_fuentes_offscreen()
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.e = Edicion.nuevo()
        self.ed = self.e.ed
        self.vista = self.e.diagrama = VistaDiagrama()
        self.vista.controlador = self.e
        self.e.pedir_accion = lambda *_: None
        self.e.cambiado.connect(self.dibujar)
        self.e.redibujar.connect(self.dibujar)
        self.addCleanup(self.vista.deleteLater)
        self.addCleanup(self.e.deleteLater)

    def dibujar(self):
        self.vista.mostrar(self.e.M, {}, self.e.seleccion_dibujo())

    def estado(self):
        return deepcopy(self.ed.model), deepcopy(self.ed.presentation), len(self.ed.undo_stack)

    def comprobar_deshacer(self, antes):
        self.assertEqual(len(self.ed.undo_stack), antes[2] + 1)
        self.assertTrue(self.e.deshacer())
        self.assertEqual(self.estado(), antes)

    def solapes(self):
        return list(choques(*self.e._catalogo_hueco(self.e.M)))

    def cadena(self, y_t=140, texto_debajo=LARGA):
        pasos, transiciones, acciones = [], [], []
        with self.ed.group("cadena de cinco etapas"):
            parcial = self.ed.add_partial("Secuencia")
            for n, y in enumerate(range(80, 561, 120)):
                paso = self.ed.add_step(parcial, str(n), n == 0, at=(200, y))
                if pasos:
                    texto = {1: LARGA, 2: texto_debajo}.get(n, "")
                    t, _ = self.ed.add_transition(
                        parcial, texto, [pasos[-1]], [paso], at=(200, y_t if n == 1 else y - DY),
                    )
                    transiciones.append(t)
                pasos.append(paso)
            for n in range(4):
                variable = self.ed.add_variable(f"Motor{n}", "output", {"kind": "bool"})
                acciones.append(self.ed.add_continuous_action(pasos[1], variable))
            self.ed.set_comment(pasos[3], "Comentario de la etapa")
        self.e.cambia()
        return parcial, pasos, transiciones, acciones

    def punto(self, ident):
        return QPointF(*posiciones(self.e.M)[ident])

    def arrastrar(self, origen, destino):
        self.assertTrue(self.e.prensar(origen))
        self.assertIsNotNone(self.e.arrastre)
        self.assertTrue(self.e.mover(destino))
        self.assertTrue(self.e.soltar(destino))

    def test_columna_aparta_la_cadena_inferior_y_alarga_el_marco(self):
        parcial, pasos, ts, _ = self.cadena()
        propietarios = pasos[2:] + ts[1:]
        posiciones_antes = posiciones(self.e.M)
        marco = cajas_parciales(self.e.M)[parcial]
        previa = self.estado()
        texto = next(r for r, ident in self.e._textos_transiciones() if ident == ts[1])
        solapes = self.solapes()
        self.e.colocar_acciones(pasos[1], "columna")
        self.assertEqual(self.e.colocacion(pasos[1]), "columna")
        cajas = [Rect(*c["rect"]) for c in self.vista.cajas_acciones]
        hueco = ceil((max(r.bottom() for r in cajas) - texto.top() + 2) / REJILLA_Y) * REJILLA_Y
        self.assertGreater(hueco, 0)
        self.assertEqual({self.punto(i).y() - posiciones_antes[i][1] for i in propietarios}, {hueco})
        self.assertEqual(self.punto(pasos[1]).toTuple(), posiciones_antes[pasos[1]])
        self.assertEqual(cajas_parciales(self.e.M)[parcial]["y1"] - marco["y1"], hueco)
        self.assertEqual(nuevos_choques(solapes, self.solapes()), [])
        self.comprobar_deshacer(previa)

    def test_matriz_aparta_el_nivel_siguiente_y_conserva_la_etapa_editada(self):
        _, pasos, ts, _ = self.cadena()
        previa = self.estado()
        punto = self.punto(pasos[1])
        inferior = self.punto(ts[1])
        solapes = self.solapes()
        self.e.colocar_acciones(pasos[1], "matriz-2")
        self.assertEqual(self.e.colocacion(pasos[1]), "matriz-2")
        self.assertEqual(self.punto(pasos[1]), punto)
        self.assertGreater(self.punto(ts[1]).y(), inferior.y())
        self.assertEqual(nuevos_choques(solapes, self.solapes()), [])
        self.comprobar_deshacer(previa)

    def test_fila_separada_aparta_lo_que_hay_a_la_derecha(self):
        parcial, pasos, _, _ = self.cadena(texto_debajo="")
        self.e.colocar_acciones(pasos[1], "columna")
        vecina = self.ed.add_step(parcial, "6", at=(620, 200))
        self.e.cambia()
        previa = self.estado()
        punto = self.punto(vecina)
        solapes = self.solapes()
        self.e.colocar_acciones(pasos[1], "fila-separada")
        self.assertEqual(self.punto(vecina).y(), punto.y())
        self.assertGreater(self.punto(vecina).x(), punto.x())
        self.assertEqual(nuevos_choques(solapes, self.solapes()), [])
        self.comprobar_deshacer(previa)

    def test_la_marca_nueva_baja_la_etapa_y_todo_lo_que_cuelga(self):
        _, pasos, ts, acciones = self.cadena(y_t=156, texto_debajo="")
        antes = posiciones(self.e.M)
        previa = self.estado()
        solapes = self.solapes()
        self.e.tipo_accion(acciones[0], "condicionada")
        nueva = self.e.accion
        self.assertEqual(self.e.datos_accion(nueva)["tipo"], "condicionada")
        self.assertEqual(self.punto(ts[0]).toTuple(), antes[ts[0]])
        self.assertEqual({self.punto(i).y() - antes[i][1] for i in pasos[1:] + ts[1:]}, {REJILLA})
        self.assertEqual(nuevos_choques(solapes, self.solapes()), [])
        self.comprobar_deshacer(previa)

    def test_barra_y_cerca_de_su_transicion_y_suelta_encima(self):
        t, _ = self.ed.add_transition("g", "", at=(200, 200))
        b = self.ed.add_bar("Y", (140, 320))
        self.ed.bar_link(b, "arriba", t)
        self.e.cambia()
        previa = self.estado()
        self.arrastrar(QPointF(200 + SX, 320), QPointF(200 + SX, 204))
        self.assertEqual(self.e._barra(b)["y"], 204)
        self.assertEqual(self.punto(t).y(), 200)
        self.assertEqual(self.solapes(), [])
        lineas = [i.line() for i in self.vista.scene().items() if isinstance(i, QGraphicsLineItem)]
        self.assertFalse(any(l.x1() == l.x2() == 200 + SX and l.y1() == 200 and l.y2() > 204 for l in lineas))
        self.comprobar_deshacer(previa)
        self.arrastrar(QPointF(200 + SX, 320), QPointF(200 + SX, 200))
        self.assertNotEqual(self.e._barra(b)["y"], 200)
        self.assertEqual(self.punto(t).y(), 200)
        self.assertEqual(self.solapes(), [])

    def test_etapa_soltada_encima_queda_en_el_punto_libre_mas_cercano(self):
        movil = self.ed.add_step("g", "1", True, at=(400, 400))
        fija = self.ed.add_step("g", "2", at=(200, 200))
        self.e.cambia()
        previo = self.estado()
        origen, suelta = self.punto(movil), self.punto(fija)
        self.arrastrar(origen, suelta)
        self.assertNotEqual(self.punto(movil), origen)
        self.assertEqual(self.punto(fija), suelta)
        delta = self.punto(movil) - suelta
        distancia = ceil((2 * H + 2) / REJILLA) * REJILLA
        self.assertEqual(delta.manhattanLength(), distancia)
        self.assertEqual(self.solapes(), [])
        self.comprobar_deshacer(previo)

    def test_arrastre_vuelve_al_origen_si_no_hay_hueco_en_el_radio(self):
        movil = self.ed.add_step("g", "1", True, at=(800, 400))
        self.ed.add_annotation("text", (100, 100), text="Nota", width=400, height=400)
        self.e.cambia()
        antes = self.estado()
        self.arrastrar(self.punto(movil), QPointF(300 + SX, 300))
        self.assertEqual(self.estado(), antes)
        self.assertEqual(self.e.mensaje, MSG_SOLAPE)

    def test_paleta_y_anadir_debajo_abren_sitio_en_el_destino(self):
        s = self.ed.add_step("g", "1", True, at=(200, 200))
        vecina = self.ed.add_step("g", "2", at=(200, 320))
        self.e.cambia()
        antes = self.estado()
        self.e.colocar("etapa", self.punto(vecina))
        nueva, = self.e.sel
        self.assertEqual(self.punto(nueva).y(), 320)
        self.assertGreater(self.punto(vecina).y(), 320)
        self.assertEqual(self.solapes(), [])
        self.comprobar_deshacer(antes)
        self.e.seleccionar([s])
        nueva = self.e.anadir_debajo()
        self.assertEqual(self.punto(nueva).y(), 200 + 2 * DY)
        self.assertGreater(self.punto(vecina).y(), self.punto(nueva).y())
        self.assertEqual(self.solapes(), [])
        self.comprobar_deshacer(antes)

    def test_cancelar_enlace_al_perder_foco_o_soltar_fuera(self):
        s = self.ed.add_step("g", "1", True, at=(200, 200))
        self.e.cambia()
        antes = self.estado()
        for evento in ("foco", "fuera"):
            with self.subTest(evento=evento):
                origen = self.punto(s) + QPointF(0, H)
                destino = origen + QPointF(0, 60)
                self.e.prensar(origen)
                self.e.mover(destino)
                self.assertIsNotNone(self.e.enlace)
                self.assertIsNotNone(self.vista.goma)
                if evento == "foco":
                    QApplication.sendEvent(self.vista, QFocusEvent(QEvent.Type.FocusOut))
                else:
                    boton = Qt.MouseButton.LeftButton
                    fuera = QPointF(-50, -50)
                    soltar = QMouseEvent(
                        QEvent.Type.MouseButtonRelease, fuera, fuera, boton, Qt.MouseButton.NoButton,
                        Qt.KeyboardModifier.NoModifier,
                    )
                    QApplication.sendEvent(self.vista.viewport(), soltar)
                self.assertIsNone(self.e.enlace)
                self.assertIsNone(self.vista.goma)
                self.assertEqual(self.estado(), antes)
