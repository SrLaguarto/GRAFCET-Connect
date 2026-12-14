"""ENL3: nada queda encima de nada en los demás gestos del editor (añadir debajo, paleta, textos, unir, grupos, pegar,
equidistanciar). Reutilizan la comprobación de ENL2 (`_malas_trazo`, `_hay_solape`): solo cambian los caminos que llegan a ella."""
import unittest
from copy import deepcopy

from test_editor_cadenas import QT

if QT:
    from PySide6.QtCore import QPointF
    from PySide6.QtWidgets import QApplication

    from escritorio.diagrama import SX, VistaDiagrama, enlaces, posiciones
    from escritorio.edicion import Edicion
    from escritorio.edicion.constantes import DY
    from escritorio.geometria.huecos import choques, nuevos_choques
    from tools.qt_pruebas import preparar_fuentes_offscreen


@unittest.skipUnless(QT, "PySide6 no está instalado")
class NadaEncimaDeNada(unittest.TestCase):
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

    def historial(self):
        return len(self.ed.undo_stack), len(self.ed.redo_stack)

    def solapes(self):
        return list(choques(*self.e._catalogo_hueco(self.e.M)))

    def comprobar_deshecho(self, antes, hist):
        self.assertEqual(self.historial()[0], hist[0] + 1)
        self.e.deshacer()
        self.assertEqual(self.ed.presentation, antes)

    def pos(self, ident):
        return posiciones(self.e.M)[ident]

    def escena_tramo(self, ajena):
        """Extremos (200, 80) y (500, 320), con el tramo a y=160, y una etapa ajena donde se diga."""
        origen = self.ed.add_step("g", "1", True, at=(200, 80))
        transicion, aviso = self.ed.add_transition("g", "false", pre=[origen], at=(500, 320))
        self.assertIsNone(aviso)
        self.ed.set_link_style(f"{transicion}|{origen}|pre", {"route": {"middleY": "160"}})
        self.ed.add_step("g", "2", at=ajena)
        self.e.cambia()
        return origen, transicion

    def cruza(self, ruta_id, ident):
        """Si algún tramo del enlace `ruta_id` atraviesa la caja de la etapa `ident` (comprobación independiente del editor)."""
        ruta = next(r for r in enlaces(self.e.M) if r["id"] == ruta_id)
        x, y = self.pos(ident)
        for (x0, y0), (x1, y1) in zip(ruta["pts"], ruta["pts"][1:]):
            if min(x0, x1) < x + 22 and max(x0, x1) > x - 22 and min(y0, y1) < y + 22 and max(y0, y1) > y - 22:
                return True
        return False

    def agarrar_grupo(self, origen, transicion):
        self.e.seleccionar([origen, transicion])
        x, y = self.pos(origen)
        self.e.prensar(QPointF(x, y))
        self.assertEqual(self.e.arrastre["tipo"], "grupo")
        return QPointF(x, y)

    # 1. Añadir debajo

    def test_ENL301_anadir_debajo_aparta_la_etapa_que_ocupa_el_hueco(self):
        origen = self.ed.add_step("g", "1", True, at=(100, 80))
        vecina = self.ed.add_step("g", "2", at=(100, 200))
        self.e.cambia()
        self.e.seleccionar([origen])
        antes, hist = deepcopy(self.ed.presentation), self.historial()
        nueva = self.e.anadir_debajo()
        self.assertEqual(self.pos(nueva), (100 + SX, 80 + 2 * DY))
        self.assertGreater(self.pos(vecina)[1], self.pos(nueva)[1])
        self.assertEqual(self.solapes(), [])
        self.comprobar_deshecho(antes, hist)

    def test_ENL302_anadir_debajo_con_etapa_a_un_lado_conserva_el_paso(self):
        origen = self.ed.add_step("g", "1", True, at=(100, 80))
        self.ed.add_step("g", "2", at=(145, 200))
        self.e.cambia()
        self.e.seleccionar([origen])
        hist = self.historial()
        nueva = self.e.anadir_debajo()
        self.assertEqual(self.pos(nueva), (100 + SX, 80 + 2 * DY))
        self.assertEqual(self.historial()[0], hist[0] + 1)
        self.assertEqual(self.solapes(), [])

    def test_ENL303_anadir_debajo_libre_sigue_igual(self):
        """REQ-EDT-02. Sin obstáculos, la etapa va en su sitio de siempre."""
        origen = self.ed.add_step("g", "1", True, at=(100, 80))
        self.e.cambia()
        self.e.seleccionar([origen])
        nueva = self.e.anadir_debajo()
        self.assertEqual(self.pos(nueva), (100 + SX, 80 + 2 * DY))

    # 2. Soltar desde la paleta

    def test_ENL304_etapa_de_la_paleta_sobre_un_tramo(self):
        origen, transicion = self.escena_tramo((600, 400))
        punto = QPointF(450 + SX, 160)
        self.assertTrue(self.e.sobrevolar("etapa", punto), "se puede soltar: se le hace sitio")
        self.assertFalse(self.diagrama.prohibidos)
        antes, hist = deepcopy(self.ed.presentation), self.historial()
        self.e.colocar("etapa", punto)
        nueva, = self.e.sel
        self.assertEqual(self.pos(nueva), (440 + SX, 160))
        self.assertFalse(self.cruza(f"{transicion}|{origen}|pre", nueva))
        self.comprobar_deshecho(antes, hist)

    def test_ENL305_texto_de_la_paleta_sobre_una_etapa(self):
        etapa = self.ed.add_step("g", "1", True, at=(200, 200))
        self.e.cambia()
        x, y = self.pos(etapa)
        sobre = QPointF(x - 20, y - 10)
        self.assertTrue(self.e.sobrevolar("texto", sobre))
        antes, hist = deepcopy(self.ed.presentation), self.historial()
        self.e.colocar("texto", sobre)
        self.assertEqual(len(self.ed.annotations()), 1)
        self.assertNotEqual(self.pos(etapa), (x, y))
        self.assertEqual(self.solapes(), [])
        self.comprobar_deshecho(antes, hist)

    def test_ENL306_etapa_de_la_paleta_sobre_un_texto(self):
        """REQ-EDT-02. Las anotaciones también cuentan para una ficha de la paleta."""
        self.ed.add_annotation("text", (300, 300), text="Nota", width=200, height=100)
        self.e.cambia()
        punto = QPointF(300 + SX + 100, 350)
        self.assertTrue(self.e.sobrevolar("etapa", punto))
        self.e.colocar("etapa", punto)
        self.assertEqual(len(self.e.M["steps"]), 1)
        self.assertEqual(self.solapes(), [])

    # 3. Arrastrar una anotación

    def test_ENL307_texto_arrastrado_sobre_una_etapa(self):
        """REQ-EDT-02. La anotación vuelve a su sitio y no deja paso de deshacer."""
        etapa = self.ed.add_step("g", "1", True, at=(200, 200))
        ident = self.ed.add_annotation("text", (500, 400), text="Nota", width=120, height=40)
        self.e.cambia()
        x, y = self.pos(etapa)
        self.e.prensar(QPointF(500 + SX + 10, 410))
        self.assertEqual(self.e.arrastre["id"], ident)
        antes, hist = deepcopy(self.ed.presentation), self.historial()
        self.e.mover(QPointF(x, y + 8))
        self.assertTrue(self.diagrama.prohibidos)
        self.e.soltar(QPointF(x, y + 8))
        self.assertEqual(self.pos(etapa), (x, y))
        self.assertEqual(self.solapes(), [])
        self.assertFalse(self.diagrama.prohibidos)
        self.comprobar_deshecho(antes, hist)

    def test_ENL308_texto_arrastrado_a_un_hueco(self):
        """REQ-EDT-02. Mover una anotación a un sitio libre sigue funcionando."""
        self.ed.add_step("g", "1", True, at=(200, 200))
        ident = self.ed.add_annotation("text", (500, 400), text="Nota", width=120, height=40)
        self.e.cambia()
        self.e.prensar(QPointF(500 + SX + 10, 410))
        hist = self.historial()
        self.e.mover(QPointF(700 + SX + 10, 410))
        self.assertFalse(self.diagrama.prohibidos)
        self.e.soltar(QPointF(700 + SX + 10, 410))
        self.assertEqual(self.historial()[0], hist[0] + 1)
        self.assertEqual(self.e.anotacion(ident)["x"], 700)

    def test_ENL309_texto_agrandado_sobre_una_etapa(self):
        """REQ-EDT-02. Estirar una anotación hasta tapar una etapa se rechaza."""
        etapa = self.ed.add_step("g", "1", True, at=(400, 100))
        ident = self.ed.add_annotation("text", (100, 100), text="Nota", width=120, height=40)
        self.e.cambia()
        self.e.seleccionar([ident])
        self.e.prensar(QPointF(100 + SX + 120, 140))
        self.assertEqual(self.e.arrastre["tipo"], "tamano_anotacion")
        antes, hist = deepcopy(self.ed.presentation), self.historial()
        self.e.mover(QPointF(600 + SX, 160))
        self.assertTrue(self.diagrama.prohibidos)
        self.e.soltar(QPointF(600 + SX, 160))
        self.assertEqual(self.e.anotacion(ident)["width"], 500)
        self.assertGreater(self.pos(etapa)[0], 400 + SX)
        self.assertEqual(self.solapes(), [])
        self.comprobar_deshecho(antes, hist)

    # 4. Trazado al conectar

    def test_ENL310_conectar_a_traves_de_una_etapa_ajena(self):
        """REQ-EDT-02. El enlace se crea y se aparta la etapa que cruza."""
        origen = self.ed.add_step("g", "1", True, at=(100, 80))
        ajena = self.ed.add_step("g", "2", at=(100, 200))
        transicion, aviso = self.ed.add_transition("g", "false", at=(100, 320))
        self.assertIsNone(aviso)
        self.e.cambia()
        antes, hist = deepcopy(self.ed.presentation), self.historial()
        self.assertTrue(self.e.conectar(origen, transicion))
        self.assertFalse(self.cruza(f"{transicion}|{origen}|pre", ajena))
        self.assertNotEqual(self.pos(ajena), (100 + SX, 200))
        self.comprobar_deshecho(antes, hist)

    def test_ENL311_conectar_con_recorrido_libre_no_avisa(self):
        """REQ-EDT-02. Sin nada por medio, unir no avisa ni marca."""
        origen = self.ed.add_step("g", "1", True, at=(100, 80))
        transicion, aviso = self.ed.add_transition("g", "false", at=(100, 320))
        self.assertIsNone(aviso)
        self.e.cambia()
        self.e.conectar(origen, transicion)
        self.assertEqual(self.e.mensaje, "")
        self.assertFalse(self.diagrama.prohibidos)

    # 5. Mover un grupo

    def test_ENL312_grupo_con_tramo_sobre_una_etapa(self):
        """REQ-EDT-02. El tramo trasladado con el grupo no puede quedar encima de una etapa ajena."""
        origen, transicion = self.escena_tramo((330, 240))
        inicio = self.agarrar_grupo(origen, transicion)
        antes, hist = deepcopy(self.ed.presentation), self.historial()
        destino = inicio + QPointF(0, 80)
        self.e.mover(destino)
        self.assertTrue(self.diagrama.prohibidos)
        self.e.soltar(destino)
        ajena = next(s["id"] for s in self.ed.model["steps"] if s["label"] == "2")
        self.assertEqual(self.pos(ajena), (330 + SX, 240))
        self.assertFalse(self.cruza(f"{transicion}|{origen}|pre", ajena))
        self.comprobar_deshecho(antes, hist)

    def test_ENL313_grupo_con_tramo_en_un_sitio_libre(self):
        """REQ-EDT-02. Un movimiento que deja el tramo libre se acepta."""
        origen, transicion = self.escena_tramo((330, 240))
        inicio = self.agarrar_grupo(origen, transicion)
        hist = self.historial()
        destino = inicio + QPointF(40, 0)
        self.e.mover(destino)
        self.assertFalse(self.diagrama.prohibidos)
        self.e.soltar(destino)
        self.assertEqual(self.historial()[0], hist[0] + 1)

    # 6. Pegar

    def test_ENL314_pegar_con_el_tramo_sobre_una_etapa(self):
        """REQ-EDT-02. La búsqueda de hueco del pegado cuenta los tramos de la copia."""
        origen, transicion = self.escena_tramo((330, 240))
        ajena = next(s["id"] for s in self.ed.model["steps"] if s["label"] == "2")
        frag = self.e.copiar_fragmento([origen, transicion])
        x0, y0 = self.e._esquina_fragmento(frag)
        antes = set(posiciones(self.e.M))
        self.assertTrue(self.e.pegar_fragmento(frag, QPointF(x0 + SX, y0 + 80)))
        self.e.reconstruir()
        nuevos = set(posiciones(self.e.M)) - antes
        self.assertEqual(len(nuevos), 2)
        copias = [r["id"] for r in enlaces(self.e.M) if {r["tid"], r["sid"]} <= nuevos]
        self.assertEqual(len(copias), 1)
        self.assertFalse(self.cruza(copias[0], ajena))
        self.assertFalse(self.e._tramos_encima(nuevos))

    def test_ENL315_pegar_en_un_sitio_libre_no_se_desplaza(self):
        """REQ-EDT-02. Sin obstáculos, la copia queda donde se pega."""
        origen, transicion = self.escena_tramo((900, 900))
        frag = self.e.copiar_fragmento([origen, transicion])
        x0, y0 = self.e._esquina_fragmento(frag)
        antes = set(posiciones(self.e.M))
        self.e.pegar_fragmento(frag, QPointF(x0 + SX + 520, y0 + 80))
        self.e.reconstruir()
        nuevo = next(i for i in set(posiciones(self.e.M)) - antes if i in {s["id"] for s in self.e.M["steps"]})
        self.assertEqual(self.pos(nuevo)[1], y0 + 80)

    # 7. Equidistanciar

    def escena_equidistancia(self, ajena):
        origen = self.ed.add_step("g", "1", True, at=(200, 80))
        transicion, aviso = self.ed.add_transition("g", "false", pre=[origen], at=(500, 320))
        self.assertIsNone(aviso)
        self.ed.set_link_style(f"{transicion}|{origen}|pre", {"route": {"middleY": "240"}})
        if ajena:
            self.ed.add_step("g", "2", at=ajena)
        self.e.cambia()
        return origen, transicion

    def test_ENL316_equidistanciar_con_el_tramo_sobre_una_etapa(self):
        """REQ-EDT-02. Equidistanciar aparta la etapa que quedaría bajo el tramo."""
        origen, transicion = self.escena_equidistancia((330, 128))
        ajena = next(s["id"] for s in self.ed.model["steps"] if s["label"] == "2")
        antes, hist, cruces = deepcopy(self.ed.presentation), self.historial(), self.solapes()
        self.assertIn(transicion, self.e.equidistanciar())
        self.assertNotEqual(self.pos(ajena), (330 + SX, 128))
        self.assertFalse(self.cruza(f"{transicion}|{origen}|pre", ajena))
        self.assertEqual(nuevos_choques(cruces, self.solapes()), [])
        self.comprobar_deshecho(antes, hist)

    def test_ENL317_equidistanciar_sin_obstaculos_sigue_igual(self):
        """REQ-EDT-02. Sin nada por medio, equidistanciar se aplica en un solo paso."""
        self.escena_equidistancia(None)
        hist = self.historial()
        self.assertTrue(self.e.equidistanciar())
        self.assertEqual(self.historial()[0], hist[0] + 1)


if __name__ == "__main__":
    unittest.main()
