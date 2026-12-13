"""ENL2: las huellas siguen comprobándose al ajustar recorridos, flechas y barras."""
import unittest
from copy import deepcopy

from test_editor_cadenas import QT

if QT:
    from PySide6.QtCore import QPointF
    from PySide6.QtWidgets import QApplication

    from escritorio.diagrama import VistaDiagrama, enlaces
    from escritorio.edicion import Edicion
    from escritorio.edicion.constantes import MSG_SOLAPE
    from tools.qt_pruebas import preparar_fuentes_offscreen


@unittest.skipUnless(QT, "PySide6 no está instalado")
class SolapesTrazo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        preparar_fuentes_offscreen()
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.e = Edicion.nuevo()
        self.ed = self.e.ed
        self.e.diagrama = self.diagrama = VistaDiagrama()
        self.e.cambiado.connect(self.dibujar)
        self.e.redibujar.connect(self.dibujar)
        self.addCleanup(self.diagrama.deleteLater)
        self.addCleanup(self.e.deleteLater)

    def dibujar(self):
        self.diagrama.mostrar(self.e.M, {}, self.e.seleccion_dibujo())

    def ruta(self, ident):
        return next(r for r in enlaces(self.e.M) if r["id"] == ident)

    def enlace(self, parcial="g"):
        origen = self.ed.add_step(parcial, "1", True, at=(200, 80))
        transicion, aviso = self.ed.add_transition(parcial, "false", pre=[origen], at=(500, 320))
        self.assertIsNone(aviso)
        ident = f"{transicion}|{origen}|pre"
        self.ed.set_link_style(ident, {"route": {"middleY": "160"}})
        return ident

    def accion(self, x, y):
        etapa = self.ed.add_step("g", "2", at=(x, y))
        variable = self.ed.add_variable("A", "output", {"kind": "bool"})
        self.ed.add_continuous_action(etapa, variable)

    def agarrar_tramo(self, ident):
        self.e.cambia()
        self.e.seleccionar([ident])
        tirador = self.ruta(ident)["handles"][0]["pos"]
        self.e.prensar(QPointF(*tirador))
        self.assertEqual(self.e.arrastre["tipo"], "tramo")
        return tirador[0]

    def comprobar_recolocacion(self, punto):
        antes = deepcopy(self.ed.presentation)
        historial = len(self.ed.undo_stack)
        arrastre = self.e.arrastre
        self.e.mover(punto)
        self.assertTrue(self.diagrama.prohibidos)
        self.e.soltar(punto)
        self.assertNotEqual(self.e.mensaje, MSG_SOLAPE)
        self.assertFalse(self.e._malas_trazo(arrastre))
        self.assertFalse(self.diagrama.prohibidos)
        if self.ed.presentation != antes:
            self.assertEqual(len(self.ed.undo_stack), historial + 1)
            self.e.deshacer()
            self.assertEqual(self.ed.presentation, antes)
        else:
            self.assertEqual(len(self.ed.undo_stack), historial)

    def comprobar_aceptacion(self, ident, punto):
        antes = len(self.ed.undo_stack)
        self.e.mover(punto)
        self.assertFalse(self.diagrama.prohibidos)
        self.e.soltar(punto)
        self.assertEqual(len(self.ed.undo_stack), antes + 1)
        self.assertEqual(self.ruta(ident)["pts"][1][1], punto.y())

    def test_SEDI901_tramo_sobre_accion(self):
        """REQ-EDT-02. El tramo queda libre; si el hueco coincide con el origen no añade historial."""
        ident = self.enlace()
        self.accion(160, 200)
        x = self.agarrar_tramo(ident)
        self.comprobar_recolocacion(QPointF(x, 200))
        self.assertEqual(self.ruta(ident)["pts"][1][1], 160)

    def test_SEDI902_tramo_sobre_etapa_ajena(self):
        """REQ-EDT-02. Una etapa ajena impide soltar el tramo encima."""
        ident = self.enlace()
        self.ed.add_step("g", "2", at=(330, 200))
        x = self.agarrar_tramo(ident)
        self.comprobar_recolocacion(QPointF(x, 200))

    def test_SEDI903_tramo_cruza_otro_enlace(self):
        """REQ-EDT-02. El cruce entre dos enlaces es válido."""
        ident = self.enlace()
        otra = self.ed.add_step("g", "2", at=(360, 100))
        t, aviso = self.ed.add_transition("g", "false", pre=[otra], at=(360, 275))
        self.assertIsNone(aviso)
        x = self.agarrar_tramo(ident)
        self.comprobar_aceptacion(ident, QPointF(x, 200))
        puntos = self.ruta(f"{t}|{otra}|pre")["pts"]
        self.assertEqual(puntos[0][0], puntos[-1][0])
        self.assertLess(puntos[0][1], 200)
        self.assertGreater(puntos[-1][1], 200)

    def test_SEDI904_tramo_libre_en_su_parcial(self):
        """REQ-EDT-02. El tramo libre se acepta dentro de su propio marco."""
        ident = self.enlace(self.ed.add_partial("GP"))
        x = self.agarrar_tramo(ident)
        self.comprobar_aceptacion(ident, QPointF(x, 240))

    def test_SEDI905_flecha_de_retorno_sobre_accion(self):
        """REQ-EDT-02. La punta de la flecha invade la caja aunque el carril pase al lado."""
        etapa = self.ed.add_step("g", "1", True, at=(400, 80))
        t, aviso = self.ed.add_transition("g", "false", post=[etapa], at=(400, 320))
        self.assertIsNone(aviso)
        ident = f"{t}|{etapa}|post"
        self.ed.set_link_style(ident, {
            "route": {"laneX": "300"},
            "arrows": {"flow": {"visible": True, "segment": 2, "ratio": "0.8"}},
        })
        self.accion(170, 200)
        self.e.cambia()
        flecha = self.ruta(ident)["arrows"][0]
        self.e.prensar(QPointF(*flecha["pos"]))
        self.assertEqual(self.e.arrastre["tipo"], "flecha")
        self.comprobar_recolocacion(QPointF(397, 200))
        self.assertEqual(self.ruta(ident)["arrows"][0], flecha)

    def test_SEDI906_barra_estirada_sobre_etapa(self):
        """REQ-EDT-02. La barra crece en su sitio y aparta la etapa con un solo deshacer."""
        from escritorio.diagrama import posiciones

        barra = self.ed.add_bar("Y", (100, 200), 120)
        etapa = self.ed.add_step("g", "1", at=(320, 200))
        self.e.cambia()
        self.e.seleccionar([barra])
        antes = deepcopy(self.ed.presentation)
        historial = len(self.ed.undo_stack)
        self.e.prensar(QPointF(320, 202))
        self.assertEqual(self.e.arrastre["tipo"], "estirar")
        self.e.mover(QPointF(420, 202))
        self.assertTrue(self.diagrama.prohibidos)
        self.e.soltar(QPointF(420, 202))
        self.assertEqual(self.e._barra(barra)["ancho"], 220)
        self.assertNotEqual(posiciones(self.e.M)[etapa], (420, 200))
        self.assertFalse(self.e._malas_trazo({"id": barra, "tipo": "estirar"}))
        self.assertEqual(len(self.ed.undo_stack), historial + 1)
        self.e.deshacer()
        self.assertEqual(self.ed.presentation, antes)

    def test_SEDI907_tramo_sobre_texto(self):
        """REQ-EDT-02. El texto libre ocupa su caja visible."""
        ident = self.enlace()
        self.ed.add_annotation("text", (250, 190), text="Nota", width=60, height=20)
        x = self.agarrar_tramo(ident)
        self.comprobar_recolocacion(QPointF(x, 200))

    def test_SEDI908_tramo_sobre_marco_ajeno(self):
        """REQ-EDT-02. Se detecta el marco aunque esté vacío."""
        ident = self.enlace()
        parcial = self.ed.add_partial("GP")
        self.ed.move(parcial, 250, 200)
        x = self.agarrar_tramo(ident)
        self.comprobar_recolocacion(QPointF(x, 200))

    def test_SEDI909_tramo_sobre_barra_automatica_ajena(self):
        """REQ-EDT-02. La simultaneidad dibujada con una transición también es un obstáculo."""
        ident = self.enlace()
        etapas = [self.ed.add_step("g", str(n), at=(x, 340)) for n, x in ((2, 100), (3, 350))]
        _, aviso = self.ed.add_transition("g", "false", post=etapas, at=(100, 160))
        self.assertIsNone(aviso)
        x = self.agarrar_tramo(ident)
        self.comprobar_recolocacion(QPointF(x, 200))
