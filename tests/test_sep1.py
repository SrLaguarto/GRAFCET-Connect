"""SEP1: separación por defecto uniforme y algo mayor al crear cadenas."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_editor_cadenas import QT

from escritorio.geometria.base import (
    DISTANCIA_TRANSICION_BARRA,
    H,
    MARGEN_SOLAPE,
    PASO,
    SEPARACION_CADENA,
    TB,
    separacion_transicion_etapa,
)

if QT:
    from PySide6.QtCore import QPointF
    from PySide6.QtWidgets import QApplication

    from escritorio.diagrama import SX, VistaDiagrama, anclas, posiciones
    from escritorio.edicion import DY, Edicion
    from escritorio.geometria.acciones import TMR_EXTRA, acciones_etapa, extra as extra_accion
    from grafcet.persistence import open_model
    from tools.qt_pruebas import preparar_fuentes_offscreen


class ReglaSeparacion(unittest.TestCase):
    def test_SSEP1_constantes_y_formula_separacion(self):
        self.assertEqual(SEPARACION_CADENA, 60)
        self.assertEqual(PASO, 60)
        self.assertEqual(DISTANCIA_TRANSICION_BARRA, 40)
        self.assertEqual(separacion_transicion_etapa(0, 0), 60)
        self.assertEqual(separacion_transicion_etapa(9, 24), 60)
        self.assertEqual(separacion_transicion_etapa(31, 20 + TMR_EXTRA), 100)


@unittest.skipUnless(QT, "PySide6 no está instalado")
class SeparacionPorDefectoEnCadena(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        preparar_fuentes_offscreen()
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.e = Edicion.nuevo()
        self.ed = self.e.ed
        self.vista = self.e.diagrama = VistaDiagrama()
        self.vista.controlador = self.e
        self.vista.resize(1200, 800)
        self.e.pedir_accion = lambda *_: None
        self.e.cambiado.connect(self.dibujar)
        self.e.redibujar.connect(self.dibujar)
        self.addCleanup(self.vista.deleteLater)
        self.addCleanup(self.e.deleteLater)

    def dibujar(self):
        self.vista.mostrar(self.e.M, {}, self.e.seleccion_dibujo())
        self.vista.resetTransform()

    def _y(self, ident: str) -> float:
        return posiciones(self.e.M)[ident][1]

    def _anchor(self, ident: str, lado: str) -> dict:
        return next(a for a in anclas(self.e.M, ident) if a["lado"] == lado)

    def test_SSEP2_anadir_debajo_y_paleta_usan_separacion_uniforme(self):
        self.assertEqual(DY, 60)
        s0 = self.ed.add_step("g", "0", True, at=(100, 80))
        self.e.cambia()
        self.e.seleccionar([s0])
        s1 = self.e.anadir_debajo()
        t1 = next(t["id"] for t in self.ed.model["transitions"] if s1 in t["postRefs"])
        self.assertEqual(self._y(t1) - self._y(s0), 60)
        self.assertEqual(self._y(s1) - self._y(t1), 60)
        self.assertEqual(self._y(t1) - (self._y(s0) + H), 38)
        self.assertEqual((self._y(s1) - H) - self._y(t1), 38)
        self.assertEqual((self._y(s1) - H) - (self._y(s0) + H), 76)

        # Paleta soltada en el ancla libre se une y adopta la misma separación de 60
        s2 = self.ed.add_step("g", "2", True, at=(400, 80))
        self.e.cambia()
        self.e.colocar("transicion", QPointF(400 + SX, 120))
        t2 = self.e.sel[0]
        self.assertEqual(self.ed.get(t2)["preRefs"], [s2])
        self.assertEqual(self._y(t2) - self._y(s2), 60)
        self.e.colocar("etapa", QPointF(400 + SX, 180))
        s3 = self.e.sel[0]
        self.assertEqual(self.ed.get(t2)["postRefs"], [s3])
        self.assertEqual(self._y(s3) - self._y(t2), 60)

    def test_SSEP3_barra_simultaneidad_con_etapas_y_transiciones(self):
        s0 = self.ed.add_step("g", "0", True, at=(200, 80))
        t1, _ = self.ed.add_transition("g", "a", [s0], at=(200, 140))
        self.e.cambia()
        barra = self.e.poner_barra(QPointF(200 + SX, 240), "Y")
        self.e.colocar("etapa", QPointF(120 + SX, 420))
        sa = self.e.sel[0]
        self.e.colocar("etapa", QPointF(280 + SX, 420))
        sb = self.e.sel[0]
        self.ed.bar_link(barra, "arriba", t1)
        self.ed.bar_link(barra, "abajo", sa)
        self.ed.bar_link(barra, "abajo", sb)
        self.e.cambia()
        self.e.equidistanciar(None)
        barra_y = float(next(b for b in self.ed.bars() if b["id"] == barra)["y"])
        self.assertEqual(self._y(t1) - self._y(s0), 60)
        self.assertEqual(barra_y - self._y(t1), 40)
        self.assertEqual(self._y(sa) - barra_y, 60)
        self.assertEqual(self._y(sb) - barra_y, 60)
        self.assertEqual((self._y(sa) - H) - (barra_y + TB), 30)

        # Barra Y entre etapa arriba y transiciones colgando abajo
        w0 = self.ed.add_step("g", "10", False, at=(600, 80))
        self.e.cambia()
        barra2 = self.e.poner_barra(QPointF(600 + SX, 200), "Y")
        self.e.colocar("transicion", QPointF(520 + SX, 320))
        ta = self.e.sel[0]
        self.e.colocar("transicion", QPointF(680 + SX, 320))
        tb = self.e.sel[0]
        self.ed.bar_link(barra2, "arriba", w0)
        self.ed.bar_link(barra2, "abajo", ta)
        self.ed.bar_link(barra2, "abajo", tb)
        self.e.cambia()
        self.e.equidistanciar([w0])
        barra2_y = float(next(b for b in self.ed.bars() if b["id"] == barra2)["y"])
        self.assertEqual(barra2_y - self._y(w0), 60)
        self.assertEqual(barra2_y - (self._y(w0) + H), 38)
        self.assertEqual(self._y(ta) - barra2_y, 40)
        self.assertEqual(self._y(ta) - (barra2_y + TB), 32)
        movido = len(self.ed.undo_stack)
        self.assertEqual(self.e.equidistanciar([w0]), [], "repetirlo no cambia nada")
        self.assertEqual(len(self.ed.undo_stack), movido)

    def test_SSEP4_accion_con_marca_arriba_no_toca_transicion_ni_su_receptividad(self):
        self.e.nueva_variable("K1", "output")
        self.e.nueva_variable("K2", "output")
        for tipo, extra_campos in (
            ("condicionada", {"condicion": "1s/X5"}),
            ("evento", {"valor": "1", "evento": "a"}),
            ("activacion", {"valor": "1"}),
            ("desactivacion", {"valor": "0"}),
        ):
            with self.subTest(tipo=tipo):
                e = Edicion.nuevo()
                v = e.diagrama = VistaDiagrama()
                v.controlador = e
                v.resize(1200, 800)
                e.pedir_accion = lambda *_: None
                e.cambiado.connect(lambda e=e, v=v: v.mostrar(e.M, {}, e.seleccion_dibujo()))
                e.redibujar.connect(lambda e=e, v=v: v.mostrar(e.M, {}, e.seleccion_dibujo()))
                e.nueva_variable("K1", "output")
                e.nueva_variable("a", "input")
                sid = e.ed.add_step("g", "5", False, at=(200, 220))
                accion = {"tipo": tipo, "variable": "K1", **extra_campos}
                self.assertIsNone(e.poner_accion(sid, accion))
                e.cambia()
                arriba_ancla = next(a for a in anclas(e.M, sid) if a["lado"] == "arriba")
                tid = e.crear_desde(arriba_ancla, QPointF(arriba_ancla["pos"].x(), 100))
                e.poner_condicion(tid, "cond")
                self.assertFalse(e._pares_solape({sid, tid}))
                etapa_v = next(s for s in e.M["steps"] if s["id"] == sid)
                arriba_s = max(extra_accion(a)[0] for a in acciones_etapa(e.M, etapa_v))
                sep = posiciones(e.M)[sid][1] - posiciones(e.M)[tid][1]
                self.assertGreaterEqual(sep, H + arriba_s + MARGEN_SOLAPE)
                v.deleteLater()
                e.deleteLater()

        # Cuando la transición tiene etiqueta debajo (p. ej. horizontal) + marca alta con temporización, pide más de 60
        sid = self.ed.add_step("g", "9", False, at=(200, 260))
        self.assertIsNone(self.e.poner_accion(sid, {
            "tipo": "condicionada", "variable": "K2", "condicion": "2s/X9",
        }))
        tid, _ = self.ed.add_transition("g", "r", [], [sid], at=(200, 160), label_visible=True)
        self.ed.set_transition_orientation(tid, "derecha")
        self.e.cambia()
        hueco = self.e._hueco_etapa_transicion(tid, sid)
        self.assertEqual(hueco, 100)
        self.assertFalse(self.e._pares_solape({sid, tid}))

        # Paleta soltada sobre el ancla superior de una etapa con acción por evento también respeta la distancia
        self.e.nueva_variable("e", "input")
        s_pal = self.ed.add_step("g", "11", False, at=(500, 260))
        self.assertIsNone(self.e.poner_accion(
            s_pal, {"tipo": "evento", "variable": "K2", "valor": "1", "evento": "e"},
        ))
        self.e.cambia()
        self.e.colocar("transicion", QPointF(500 + SX, 220))
        t_pal = self.e.sel[0]
        self.assertEqual(self.ed.get(t_pal)["postRefs"], [s_pal])
        self.assertGreaterEqual(self._y(s_pal) - self._y(t_pal), 60)
        self.assertFalse(self.e._pares_solape({s_pal, t_pal}))

    def test_SSEP5_archivo_guardado_conserva_sus_coordenadas_al_abrir(self):
        s0 = self.ed.add_step("g", "0", True, at=(100, 80))
        t1, _ = self.ed.add_transition("g", "m", [s0], at=(100, 140))
        s1 = self.ed.add_step("g", "1", False, at=(100, 200), from_transition=t1)
        self.e.cambia()
        with TemporaryDirectory() as carpeta:
            destino = Path(carpeta) / "antiguo"
            self.e.guardar(destino)
            op = open_model(destino)
            e2 = Edicion.desde(op.doc, {}, "abierto", destino, op.presentations[0])
            pos = posiciones(e2.M)
            self.assertEqual((pos[s0][1], pos[t1][1], pos[s1][1]), (80.0, 140.0, 200.0))
            e2.deleteLater()
