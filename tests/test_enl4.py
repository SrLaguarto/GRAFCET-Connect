"""REQ-EDT-02. Las huellas del editor se comprueban en ambos sentidos."""
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from test_editor_cadenas import QT

if QT:
    from PySide6.QtCore import QPointF, QRectF
    from PySide6.QtWidgets import QApplication

    from escritorio.diagrama import SX, VistaDiagrama, _Pintor, cajas_parciales, posiciones, rects_textos_t
    from escritorio.edicion import Edicion
    from escritorio.edicion.constantes import MSG_SOLAPE
    from escritorio.geometria.base import Rect
    from escritorio.geometria.choques import marca_activacion
    from escritorio.geometria.huecos import choques, nuevos_choques
    from grafcet.persistence import open_project
    from tools.qt_pruebas import preparar_fuentes_offscreen


LARGA = "Caja_delante OR Mesa_en_posicion OR Arranque_manual OR Permiso_de_marcha"


@unittest.skipUnless(QT, "PySide6 no está instalado")
class SolapesDelDibujo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        preparar_fuentes_offscreen()
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.e = Edicion.nuevo()
        self.ed = self.e.ed
        self.vista = self.e.diagrama = VistaDiagrama()
        self.e.cambiado.connect(self.dibujar)
        self.e.redibujar.connect(self.dibujar)
        self.addCleanup(self.vista.deleteLater)
        self.addCleanup(self.e.deleteLater)

    def dibujar(self):
        self.vista.mostrar(self.e.M, {}, self.e.seleccion_dibujo())

    def estado(self):
        return deepcopy(self.ed.presentation), len(self.ed.undo_stack), len(self.ed.redo_stack), self.ed.dirty

    def punto(self, ident):
        return QPointF(*posiciones(self.e.M)[ident])

    def transicion(self, x, y, texto=LARGA, **opciones):
        ident, _ = self.ed.add_transition("g", texto, at=(x, y), **opciones)
        return ident

    def accion(self, etapa, condicionada=False):
        variable = self.ed.add_variable("Luz_marcha", "output", {"kind": "bool"})
        if condicionada:
            self.ed.add_variable("Marca_de_condicion", "input", {"kind": "bool"})
        condicion = "NOT Marca_de_condicion" if condicionada else "true"
        return self.ed.add_continuous_action(etapa, variable, condicion)

    def escena(self, y=320, yt=200, condicionada=False, accion=True, comentario=False):
        paso = self.ed.add_step("g", "1", True, at=(200, y))
        tid = self.transicion(100, yt, "0" if comentario else LARGA)
        if comentario:
            self.ed.set_comment(tid, "Caja delante y comentario de la transición " * 3)
        if accion:
            self.accion(paso, condicionada)
        self.e.cambia()
        return paso, tid

    def solapes(self):
        return list(choques(*self.e._catalogo_hueco(self.e.M)))

    def arrastre_recolocado(self, inicio, destino):
        antes = self.estado()
        cruces = self.solapes()
        self.e.prensar(inicio)
        self.assertIsNotNone(self.e.arrastre)
        self.e.mover(destino)
        self.assertTrue(self.vista.prohibidos)
        self.e.soltar(destino)
        self.assertEqual(len(self.ed.undo_stack), antes[1] + 1)
        self.assertEqual(nuevos_choques(cruces, self.solapes()), [])
        self.assertFalse(self.vista.prohibidos)
        self.e.deshacer()
        self.assertEqual(self.ed.presentation, antes[0])

    def obstaculo(self, ident, r):
        """Una sonda en la pieza se rechaza; la misma huella propia se puede omitir."""
        rect = Rect(*r.getRect()) if hasattr(r, "getRect") else r
        piezas = self.e._elementos_geometricos()
        self.assertTrue(any(ident in (i, dueno) and rect.intersects(caja) for i, caja, dueno in piezas))

    def test_SENL401_arrastrar_etapa_y_accion_sobre_la_receptividad(self):
        """REQ-EDT-02. El arrastre simple no lleva una acción sobre la receptividad vecina."""
        paso, _ = self.escena()
        p = self.punto(paso)
        self.arrastre_recolocado(p, p + QPointF(0, -120))

    def test_SENL402_teclado_comprueba_la_posicion_final(self):
        """REQ-EDT-02. Las flechas no desplazan etapa y acción sobre el comentario de una transición."""
        paso, _ = self.escena(comentario=True)
        self.e.seleccionar([paso])
        antes = self.estado()
        self.assertTrue(self.e.mover_teclado(0, -120))
        self.assertEqual(self.e.mensaje, MSG_SOLAPE)
        self.assertEqual(self.estado(), antes)

    def test_SENL403_arrastrar_grupo_sobre_receptividad(self):
        """REQ-EDT-02. El arrastre de una selección comprueba todas sus piezas."""
        paso, _ = self.escena()
        otro = self.ed.add_step("g", "2", at=(900, 320))
        self.e.cambia()
        self.e.seleccionar([paso, otro])
        p = self.punto(paso)
        self.arrastre_recolocado(p, p + QPointF(0, -120))

    def test_SENL404_soltar_ficha_de_accion_sobre_receptividad(self):
        """REQ-EDT-02. La paleta deja soltar sobre la receptividad y aparta lo que estorba."""
        _, tid = self.escena(accion=False)
        destino = QPointF(220 + SX, 200)
        antes, punto = self.estado(), self.punto(tid)
        self.assertTrue(self.e.sobrevolar("accion", destino))
        self.assertFalse(self.vista.prohibidos)
        self.e.colocar("accion", destino)
        self.assertEqual(len(self.ed.draft_actions()), 1)
        self.assertNotEqual(self.punto(tid), punto)
        self.assertEqual(self.solapes(), [])
        self.assertEqual(len(self.ed.undo_stack), antes[1] + 1)

    def test_SENL405_accion_suelta_arrastrada_sobre_receptividad(self):
        """REQ-EDT-02. El borrador suelto se mueve al hueco más cercano."""
        self.escena(accion=False)
        self.e.poner_accion_suelta(QPointF(220 + SX, 380))
        self.arrastre_recolocado(QPointF(250 + SX, 380), QPointF(250 + SX, 200))

    def test_SENL406_anadir_accion_baja_la_etapa_si_la_receptividad_estorba(self):
        """REQ-EDT-02. La edición y el desplazamiento se deshacen juntos."""
        paso, tid = self.escena(y=200, accion=False)
        antes, punto = self.estado(), self.punto(tid)
        self.assertTrue(self.e.anadir_accion(paso))
        self.assertEqual(self.punto(tid), punto)
        self.assertGreater(self.punto(paso).y(), 200)
        self.assertEqual(self.solapes(), [])
        self.assertEqual(len(self.ed.undo_stack), antes[1] + 1)
        self.e.deshacer()
        self.assertEqual(self.ed.presentation, antes[0])

    def test_SENL407_pegar_con_marca_busca_un_hueco(self):
        """REQ-EDT-02. La búsqueda de hueco comprueba también la marca de la copia."""
        paso, tid = self.escena(yt=180, condicionada=True)
        frag = self.e.copiar_fragmento([paso])
        antes = len(self.ed.undo_stack)
        self.assertTrue(self.e.pegar_fragmento(frag, QPointF(200 + SX, 220)))
        self.assertEqual(len(self.ed.undo_stack), antes + 1)
        copia, = self.e.sel
        self.assertNotEqual(self.punto(copia).y(), 220)
        t = next(t for t in self.e.M["transitions"] if t["id"] == tid)
        _, receptividad = rects_textos_t(t, *self.punto(tid).toTuple())
        caja = next(c for c in self.vista.cajas_acciones if c["etapa"] == copia)
        self.assertFalse(Rect(*caja["marca"]).intersects(Rect(*receptividad.getRect())))

    def test_SENL408_equidistanciar_no_acerca_la_marca_a_la_receptividad(self):
        """REQ-EDT-02. Equidistanciar una cadena puede mover solo la marca hasta el texto vecino."""
        paso, _ = self.escena(yt=180, condicionada=True)
        origen = self.ed.add_step("g", "2", at=(200, 80))
        transicion = self.transicion(200, 140, "", pre=[origen], post=[paso])
        self.e.cambia()
        antes, cruces = self.estado(), self.solapes()
        self.assertTrue(self.e.equidistanciar([origen, transicion, paso]))
        self.assertEqual(nuevos_choques(cruces, self.solapes()), [])
        self.assertEqual(len(self.ed.undo_stack), antes[1] + 1)
        self.e.deshacer()
        self.assertEqual(self.ed.presentation, antes[0])

    def test_SENL409_anadir_debajo_evitar_marca_ajena(self):
        """REQ-EDT-02. El pie de una etapa nueva evitaría una marca aunque no toque la caja."""
        origen = self.ed.add_step("g", "1", True, at=(200, 80))
        vecina = self.ed.add_step("g", "2", at=(120, 228))
        self.accion(vecina, True)
        self.e.cambia()
        self.e.seleccionar([origen])
        antes = len(self.ed.undo_stack)
        cruces = self.solapes()
        nueva = self.e.anadir_debajo()
        self.assertEqual(self.punto(nueva).y(), 168)
        self.assertGreater(self.punto(vecina).y(), 228)
        self.assertEqual(nuevos_choques(cruces, self.solapes()), [])
        self.assertEqual(len(self.ed.undo_stack), antes + 1)

    def test_SENL410_editar_comentario_aparta_la_accion(self):
        """REQ-EDT-02. Se guarda el comentario aun cuando, al crecer, cruza una acción."""
        _, tid = self.escena(y=200, comentario=True)
        self.ed.set_comment(tid, "")
        self.e.cambia()
        antes = len(self.ed.undo_stack)
        cruces = self.solapes()
        texto = "Comentario que crece hasta la acción " * 4
        self.e.poner_comentario(tid, texto)
        self.assertEqual(self.e.comentario(tid), texto.strip())
        self.assertEqual(len(self.ed.undo_stack), antes + 1)
        self.assertFalse(self.vista.prohibidos)
        self.assertEqual(nuevos_choques(cruces, self.solapes()), [])
        self.e.deshacer()
        self.assertFalse(self.e.comentario(tid))

    def test_SENL411_mover_marca_sin_tocar_la_caja(self):
        """REQ-EDT-02. La condición sobre la caja también queda prohibida encima de la receptividad."""
        paso, tid = self.escena(yt=188, condicionada=True)
        p = self.punto(paso)
        t = next(t for t in self.e.M["transitions"] if t["id"] == tid)
        _, receptividad = rects_textos_t(t, *self.punto(tid).toTuple())
        caja, = self.vista.cajas_acciones
        self.assertFalse(receptividad.intersects(self._rect(caja["rect"], -100)))
        self.assertTrue(receptividad.intersects(self._rect(caja["marca"], -100)))
        self.arrastre_recolocado(p, p + QPointF(0, -100))

    @staticmethod
    def _rect(vals, dy):
        x, y, w, h = vals
        return QRectF(x, y + dy, w, h)

    def test_SENL412_transicion_y_sus_textos_se_mueven_y_vuelven_a_abrirse(self):
        """REQ-EDT-02. No hay autocolisión ni cambios de formato al guardar y volver a abrir."""
        tid = self.transicion(100, 200, label_visible=True)
        self.ed.set_comment(tid, "Texto que se mueve junto a la receptividad")
        self.e.cambia()
        p = self.punto(tid)
        self.e.prensar(p)
        destino = p + QPointF(0, 100)
        self.e.mover(destino)
        self.assertFalse(self.vista.prohibidos)
        antes = len(self.ed.undo_stack)
        self.e.soltar(destino)
        self.assertEqual(len(self.ed.undo_stack), antes + 1)
        self.assertEqual(self.punto(tid), destino)
        with TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "enl4.grafnet"
            self.e.guardar(ruta)
            proyecto = open_project(ruta)
            presentacion = next(d for d in proyecto.documents.values() if "elementLayouts" in d)
            reabierto = Edicion.desde(proyecto.models()[0], {}, "ENL4", presentacion=presentacion)
            self.addCleanup(reabierto.deleteLater)
            self.assertEqual(posiciones(reabierto.M)[tid], destino.toTuple())
            self.assertEqual(reabierto.comentario(tid), self.e.comentario(tid))
            self.assertEqual(reabierto.texto_condicion(tid), self.e.texto_condicion(tid))

    def test_SENL413_la_designacion_es_obstaculo(self):
        """REQ-EDT-02. La designación que sobresale a la izquierda es una pieza independiente."""
        tid = self.transicion(500, 300, "", label="Transicion_muy_larga", label_visible=True)
        self.e.cambia()
        t, = self.e.M["transitions"]
        etiqueta, _ = rects_textos_t(t, *self.punto(tid).toTuple())
        self.obstaculo(tid, etiqueta)
        self.assertTrue(self.e._solapa([etiqueta], set()))

    def test_SENL414_barra_o_actua_como_obstaculo(self):
        """REQ-EDT-02. La barra O tiene grosor al comprobar la colocación."""
        self.ed.add_bar("O", (100, 200))
        self.e.cambia()
        self.assertTrue(self.e._huella_ficha("etapa", QPointF(160 + SX, 200)))

    def test_SENL415_simultaneidad_de_transicion_actua_como_obstaculo(self):
        """REQ-EDT-02. Una anotación no puede empezar encima de una barra automática."""
        a = self.ed.add_step("g", "1", True, at=(100, 100))
        b = self.ed.add_step("g", "2", True, at=(300, 100))
        self.transicion(200, 240, "", pre=[a, b])
        self.e.cambia()
        self.assertTrue(self.e._huella_ficha("texto", QPointF(120 + SX, 200)))

    def test_SENL416_el_dibujo_de_activacion_es_obstaculo(self):
        """REQ-EDT-02. El asterisco a la izquierda de la etapa tiene huella propia."""
        dueno = self.ed.add_step("g", "1", True, "enclosing", at=(100, 100))
        recinto = self.ed.new_enclosure(dueno, "G1").partial
        etapa = self.ed.add_step(recinto, "2", at=(400, 200))
        self.ed.set_activation(etapa, True)
        self.e.cambia()
        x, y = self.punto(etapa).toTuple()
        r = marca_activacion(x, y, _Pintor.ancho)
        self.obstaculo(etapa, r)
        self.assertTrue(self.e._solapa([self._rect(r, 0)], set()))

    def test_SENL417_marco_y_rotulo_de_parcial(self):
        """REQ-EDT-02. El nombre del marco cuenta también en la mitad que queda debajo de la línea."""
        parcial = self.ed.add_partial("Secuencia_larga")
        self.ed.move(parcial, 320, 200)
        self.e.cambia()
        b = cajas_parciales(self.e.M)[parcial]
        contorno = Rect(b["x0"] - 1, b["y0"] + 20, 2, 2)
        rotulo = Rect(b["x0"] + 32, b["y1"] + 2, 3, 3)
        for rect in (contorno, rotulo):
            with self.subTest(pieza=rect):
                self.assertTrue(self.e._solapa([self._rect(rect, 0)], set()))
                self.assertFalse(self.e._solapa([self._rect(rect, 0)], {parcial}))

    def test_SENL418_orden_de_forzado_se_mueve_con_la_etapa(self):
        """REQ-EDT-02. El cuadro doble de la orden acompaña al arrastre de su etapa."""
        paso, _ = self.escena(accion=False)
        destino = self.ed.new_enclosure(self.ed.add_step("g", "2", kind="enclosing", at=(950, 500)), "G1").partial
        self.ed.add_force(paso, destino, "empty")
        self.e.cambia()
        p = self.punto(paso)
        self.arrastre_recolocado(p, p + QPointF(0, -120))

    def test_SENL419_etapa_no_tapa_una_anotacion(self):
        """REQ-EDT-02. El arrastre de elemento también consulta la caja de un texto independiente."""
        etapa = self.ed.add_step("g", "1", at=(200, 320))
        self.ed.add_annotation("text", (180, 190), text="Nota", width=120, height=40)
        self.e.cambia()
        p = self.punto(etapa)
        self.arrastre_recolocado(p, p + QPointF(0, -120))

    def test_SENL420_borrador_diagonal_solo_obstruye_su_trazo(self):
        """REQ-EDT-02. El enlace borrador bloquea encima de su diagonal, no en toda la caja envolvente."""
        a = self.ed.add_step("g", "1", at=(100, 100))
        b = self.transicion(400, 400, "")
        self.ed.draft_link(a, b)
        self.e.cambia()
        self.assertTrue(self.e._huella_ficha("etapa", QPointF(240 + SX, 240)))
        self.assertFalse(self.e._huella_ficha("etapa", QPointF(240 + SX, 160)))

    def test_SENL421_enlace_de_accion_es_obstaculo(self):
        """REQ-EDT-02. La zona entre paso y caja también contiene el enlace de acción."""
        etapa = self.ed.add_step("g", "1", at=(200, 200))
        self.accion(etapa)
        self.e.cambia()
        huella = [self._rect((200 + SX + 34, 199, 2, 2), 0)]
        self.assertTrue(self.e._choques_huella([Rect(*huella[0].getRect())], set(), margen=0))


    def test_SENL422_editar_receptividad_aparta_sin_desplazar_el_retorno(self):
        """REQ-EDT-02. El aviso aparece aunque el ajuste automático no encuentre sitio."""
        paso = self.ed.add_step("g", "1", True, at=(200, 200))
        self.accion(paso, True)
        tid = self.transicion(100, 188, "0")
        self.ed.add_annotation("text", (-1800, 163), text="Izquierda", width=1840, height=31)
        self.ed.add_annotation("text", (410, 163), text="Derecha", width=1800, height=31)
        self.e.cambia()
        antes = len(self.ed.undo_stack)
        cruces = self.solapes()
        self.e.condicion(tid, LARGA)
        self.assertIn("Caja_delante", self.e.texto_condicion(tid))
        self.assertEqual(len(self.ed.undo_stack), antes + 1)
        self.assertFalse(self.vista.prohibidos)
        self.assertEqual(nuevos_choques(cruces, self.solapes()), [])

    def test_SENL423_mover_receptividad_sobre_marca_recoloca(self):
        """REQ-EDT-02. La protección entre receptividad y marca funciona al mover cualquiera."""
        _, tid = self.escena(y=240, yt=180, condicionada=True)
        p = self.punto(tid)
        self.arrastre_recolocado(p, p + QPointF(0, 20))

    def test_SENL424_la_punta_de_enlace_cuenta_aunque_el_tramo_no_toque(self):
        """REQ-EDT-02. La punta ocupa espacio a ambos lados del trazo."""
        desde = self.ed.add_step("g", "1", True, at=(200, 80))
        tid = self.transicion(200, 320, "", pre=[desde])
        lid = f"{tid}|{desde}|pre"
        self.ed.set_link_style(lid, {"arrows": {"flow": {"visible": True, "ratio": "0.5"}}})
        self.e.cambia()
        trazo = next(t for t in self.e._trazos() if t.id == lid)
        punta = trazo.cajas[-1]
        rect = Rect(punta.left(), punta.top(), 1, 1)
        self.assertTrue(self.e._choques_huella([rect], set(), margen=0))
        self.assertFalse(any(rect.intersects(caja) for caja in trazo.cajas[:-1]))

    def test_SENL425_el_tallo_libre_forma_parte_del_dibujo(self):
        """REQ-EDT-02. Una anotación no puede empezar encima del tallo de una transición ajena."""
        self.transicion(200, 200, "")
        self.e.cambia()
        self.assertTrue(self.e._huella_ficha("texto", QPointF(200 + SX, 220)))

    def test_SENL426_marcas_de_evento_y_flechas_de_accion(self):
        """REQ-EDT-02. El banderín y las dos flechas cuentan incluso fuera del cuerpo de la caja."""
        for n, tipo in enumerate(("evento", "activacion", "desactivacion")):
            with self.subTest(tipo=tipo):
                a = self.ed.add_draft_action((400 * n, 360), {"tipo": tipo})
                self.e.cambia()
                caja = next(c for c in self.vista.cajas_acciones if c["id"] == a)
                marca = QRectF(*caja["marca"])
                self.obstaculo(a, marca)
                self.assertFalse(marca.intersects(QRectF(*caja["rect"])))
                self.assertTrue(self.e._choques_huella([Rect(*marca.getRect())], set(), margen=0))

    def test_SENL427_una_imagen_suelta_tambien_tiene_huella(self):
        """REQ-EDT-02. La existencia de la imagen bloquea aunque su fondo sea transparente."""
        ident = self.ed.add_annotation("image", (100, 200), width=80, height=60, data=(
            "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
            "+A8AAQUBAScY42YAAAAASUVORK5CYII="
        ))
        self.e.cambia()
        self.obstaculo(ident, Rect(100 + SX, 200, 80, 60))
        self.assertTrue(self.e._huella_ficha("etapa", QPointF(140 + SX, 240)))

    def test_SENL428_rotulo_superior_del_recinto_y_dependencias_visibles(self):
        """REQ-EDT-02. El título superior del recinto y sus dependencias tienen huellas distintas."""
        dueno = self.ed.add_step("g", "1", True, "enclosing", at=(100, 100))
        recinto = self.ed.new_enclosure(dueno, "G1").partial
        self.ed.add_step(recinto, "2", at=(400, 200))
        self.e.cambia()
        b = cajas_parciales(self.e.M)[recinto]
        titulo = Rect(b["x0"] + 30, b["y0"] - 5, 2, 1)
        self.assertTrue(self.e._solapa([QRectF(*titulo)], set()))
        self.vista.dependencias = True
        dependencia = next(t for t in self.e._trazos() if t.id == f"dependencia:{recinto}")
        desde, hasta = dependencia.diagonales[0]
        x = (desde[0] + hasta[0]) / 2
        y = (desde[1] + hasta[1]) / 2
        self.assertTrue(self.e._solapa([QRectF(x - 1, y - 1, 2, 2)], set()))

    def test_SENL429_grupo_suelto_con_sus_trazos_y_sin_autocolision(self):
        """REQ-EDT-02. El enlace entre dos borradores de un grupo tampoco choca consigo mismo."""
        primero = self.ed.add_draft_action((200, 320), {"grupo": "acciones", "orden": 0})
        segundo = self.ed.add_draft_action((200, 320), {"grupo": "acciones", "orden": 1})
        self.ed.set_action_layout("acciones", "fila-separada")
        self.e.cambia()
        p = QPointF(240 + SX, 320)
        self.e.prensar(p)
        destino = p + QPointF(0, 120)
        self.e.mover(destino)
        self.assertFalse(self.vista.prohibidos)
        antes = len(self.ed.undo_stack)
        self.e.soltar(destino)
        self.assertEqual(len(self.ed.undo_stack), antes + 1)
        self.assertEqual({self.e._pos_borrador(self.e._borrador(i))[1] for i in (primero, segundo)}, {440})

    def test_SENL430_al_mover_la_etapa_su_enlace_no_tapa_una_nota(self):
        """REQ-EDT-02. Con cuerpos libres, un conector móvil todavía puede ser el que choque."""
        paso = self.ed.add_step("g", "1", at=(200, 320))
        self.accion(paso)
        self.ed.add_annotation("text", (234, 198), text="Nota", width=4, height=4)
        self.e.cambia()
        p = self.punto(paso)
        self.arrastre_recolocado(p, p + QPointF(0, -120))

    def test_SENL431_un_texto_horizontal_sigue_siendo_obstaculo_al_equidistanciar(self):
        """REQ-EDT-02. El retorno no fija el paso vertical, pero su receptividad tampoco se puede tapar."""
        paso, ajena = self.escena(yt=210, condicionada=True)
        self.ed.set_transition_orientation(ajena, "derecha")
        origen = self.ed.add_step("g", "2", at=(200, 80))
        transicion = self.transicion(200, 140, "", pre=[origen], post=[paso])
        self.e.cambia()
        antes, cruces = self.estado(), self.solapes()
        self.assertTrue(self.e.equidistanciar([origen, transicion, paso]))
        self.assertEqual(nuevos_choques(cruces, self.solapes()), [])
        self.assertEqual(len(self.ed.undo_stack), antes[1] + 1)
        self.e.deshacer()
        self.assertEqual(self.ed.presentation, antes[0])
