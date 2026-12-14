"""HUE3: los textos y las filas de acciones abren hueco sin partir la cadena."""
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from test_editor_cadenas import QT

if QT:
    from PySide6.QtCore import QPointF
    from PySide6.QtWidgets import QApplication

    from escritorio.diagrama import H, SX, VistaDiagrama, anclas, posiciones
    from escritorio.geometria.huecos import choques, nuevos_choques
    from escritorio.propiedades import PanelPropiedades
    from grafcet.persistence import open_model
    from escritorio.edicion import Edicion
    from tools.qt_pruebas import preparar_fuentes_offscreen


LARGA = "`Base at place` AND `Emergency stop` AND `Item detected` AND `Lid at place`"
NOMBRE_LARGO = "Keep the loading platform stationary until the item reaches its final position"


@unittest.skipUnless(QT, "PySide6 no está instalado")
class HuecoReceptividad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        preparar_fuentes_offscreen()
        cls.app = QApplication.instance() or QApplication([])

    def nuevo(self):
        self.e = Edicion.nuevo()
        self.ed = self.e.ed
        self.e.pedir_accion = lambda *_: None
        self.addCleanup(self.e.deleteLater)

    def estado(self):
        return deepcopy(self.ed.model), deepcopy(self.ed.presentation), len(self.ed.undo_stack)

    def deshacer(self, antes):
        self.assertEqual(len(self.ed.undo_stack), antes[2] + 1)
        self.assertTrue(self.e.deshacer())
        self.assertEqual(self.estado(), antes)

    def columnas(self, cantidad=2, con_acciones=False, distancia=320):
        self.nuevo()
        columnas = []
        with self.ed.group("columnas paralelas"):
            inicio = self.ed.add_step("g", "1", True, at=(100, 40))
            bifurcacion, _ = self.ed.add_transition("g", "", [inicio], at=(100, 80))
            for n in range(cantidad):
                x = 100 + distancia * n
                arriba = self.ed.add_step("g", str(2 + 10 * n), at=(x, 180))
                abajo = self.ed.add_step("g", str(3 + 10 * n), at=(x, 260))
                tid, _ = self.ed.add_transition("g", "", [arriba], [abajo], at=(x, 220))
                self.ed.set_label_visible(tid, False)
                self.ed.connect(bifurcacion, arriba)
                if n and con_acciones:
                    self.ed.add_draft_action((x, 260), {"etapa": abajo})
                columnas.append((arriba, tid, abajo))
        self.e.cambia()
        return columnas

    def comprobar_columnas(self, izquierda, vecinas, antes):
        nueva = posiciones(self.e.M)
        self.assertEqual([nueva[i] for i in izquierda], [antes[i] for i in izquierda])
        for columna in vecinas:
            dxs = {nueva[i][0] - antes[i][0] for i in columna}
            self.assertEqual(len(dxs), 1)
            self.assertGreater(dxs.pop(), 0)
            self.assertEqual([nueva[i][1] for i in columna], [antes[i][1] for i in columna])
        self.assertFalse(self.e._pares_solape(set(izquierda + sum(vecinas, ()))))

    def test_receptividad_aparta_las_columnas_y_deshace_en_un_paso(self):
        for cantidad, acciones, distancia in ((2, False, 320), (2, True, 400), (3, True, 320)):
            with self.subTest(cantidad=cantidad, acciones=acciones, distancia=distancia):
                izquierda, *vecinas = self.columnas(cantidad, acciones, distancia)
                antes = self.estado()
                pos = posiciones(self.e.M)
                self.assertIsNone(self.e.poner_condicion(izquierda[1], LARGA, crear=True))
                self.comprobar_columnas(izquierda, vecinas, pos)
                self.deshacer(antes)

    def cadena_con_acciones(self, colocacion="fila", cantidad=3):
        self.nuevo()
        with self.ed.group("cadena con acciones"):
            arriba = self.ed.add_step("g", "3", True, at=(100, 160))
            abajo = self.ed.add_step("g", "4", at=(100, 248))
            tid, _ = self.ed.add_transition("g", "", [arriba], [abajo], at=(100, 204))
            self.ed.set_label_visible(tid, False)
            for _ in range(cantidad):
                self.ed.add_draft_action((100, 160), {"etapa": arriba})
            self.ed.set_action_layout(arriba, colocacion)
        self.e.cambia()
        return arriba, tid, abajo

    def test_acciones_reservan_hueco_con_la_receptividad_vacia(self):
        for colocacion in ("matriz-2", "columna"):
            with self.subTest(colocacion=colocacion):
                arriba, tid, abajo = self.cadena_con_acciones()
                antes = self.estado()
                pos = posiciones(self.e.M)
                self.e.colocar_acciones(arriba, colocacion)
                nueva = posiciones(self.e.M)
                self.assertEqual(nueva[arriba], pos[arriba])
                self.assertGreater(nueva[tid][1], pos[tid][1])
                self.assertEqual(nueva[abajo][1] - nueva[tid][1], 44)
                self.assertIsNone(self.e.poner_condicion(tid, "`Lid at place`", crear=True))
                self.assertEqual(posiciones(self.e.M), nueva)
                self.assertFalse(self.e._pares_solape({arriba, tid, abajo}))
                self.assertTrue(self.e.deshacer())
                self.deshacer(antes)

    def test_receptividad_baja_la_transicion_debajo_de_sus_acciones(self):
        arriba, tid, abajo = self.cadena_con_acciones("matriz-2")
        pos = posiciones(self.e.M)
        antes = self.estado()
        self.assertIsNone(self.e.poner_condicion(tid, "`Lid at place`", crear=True))
        nueva = posiciones(self.e.M)
        self.assertEqual(nueva[arriba], pos[arriba])
        self.assertEqual(nueva[tid][0], pos[tid][0])
        self.assertGreater(nueva[tid][1], pos[tid][1])
        self.assertEqual(nueva[abajo][1] - nueva[tid][1], 44)
        self.assertFalse(self.e._pares_solape({arriba, tid, abajo}))
        self.deshacer(antes)

    def test_receptividad_que_cabe_y_acortamiento_conservan_posiciones(self):
        izquierda, _ = self.columnas()
        tid = izquierda[1]
        inicial = posiciones(self.e.M)
        self.assertIsNone(self.e.poner_condicion(tid, "true"))
        self.assertEqual(posiciones(self.e.M), inicial)
        self.assertIsNone(self.e.poner_condicion(tid, LARGA, crear=True))
        apartado = posiciones(self.e.M)
        self.assertNotEqual(apartado, inicial)
        self.assertIsNone(self.e.poner_condicion(tid, "true"))
        self.assertEqual(posiciones(self.e.M), apartado)

    def test_nombre_de_variable_y_clic_en_el_catalogo(self):
        for modo in ("renombrar", "clic"):
            with self.subTest(modo=modo):
                izquierda, derecha = self.columnas()
                tid = izquierda[1]
                nombre = "Marcha" if modo == "renombrar" else NOMBRE_LARGO
                vid = self.ed.add_variable(nombre, "input", {"kind": "bool"})
                self.e.cambia()
                self.e.seleccionar([tid])
                if modo == "renombrar":
                    self.assertIsNone(self.e.poner_condicion(tid, nombre))
                else:
                    panel = PanelPropiedades()
                    self.addCleanup(panel.deleteLater)
                    panel.mostrar(self.e)
                    paleta = panel.prog.paleta
                    indice = next(i for i, n in enumerate(paleta._raices) if n and n.get("n") == nombre)
                antes = self.estado()
                pos = posiciones(self.e.M)
                if modo == "renombrar":
                    self.assertIsNone(self.e.cambiar_variable(vid, nombre=NOMBRE_LARGO))
                else:
                    paleta._pulsado_bloque((indice,))
                self.assertIn(NOMBRE_LARGO, self.e.texto_usuario(tid))
                self.comprobar_columnas(izquierda, [derecha], pos)
                self.deshacer(antes)

    def test_mostrar_etiqueta_aparta_la_columna_entera(self):
        izquierda, derecha = self.columnas()
        tid = derecha[1]
        self.assertIsNone(self.e.renombrar(tid, NOMBRE_LARGO))
        antes = self.estado()
        pos = posiciones(self.e.M)
        self.e.poner_etiquetas(True)
        self.assertTrue(self.e.etiquetas_visibles())
        self.comprobar_columnas(izquierda, [derecha], pos)
        self.deshacer(antes)

    def test_receptividad_horizontal_conserva_orientacion_y_altura(self):
        self.nuevo()
        a = self.ed.add_step("g", "3", True, at=(100, 240))
        b = self.ed.add_step("g", "4", at=(600, 240))
        tid, _ = self.ed.add_transition("g", "", [a], [b], at=(280, 240))
        self.ed.set_transition_orientation(tid, "derecha")
        self.ed.set_label_visible(tid, False)
        self.e.cambia()
        pos = posiciones(self.e.M)
        antes = self.estado()
        self.assertIsNone(self.e.poner_condicion(tid, LARGA, crear=True))
        self.assertEqual(self.e.orientacion_transicion(tid), "derecha")
        nueva = posiciones(self.e.M)
        self.assertEqual((nueva[a], nueva[b]), (pos[a], pos[b]))
        self.assertEqual(nueva[tid][1], pos[tid][1])
        self.assertGreater(nueva[tid][0], pos[tid][0])
        self.assertFalse(self.e._pares_solape({a, tid, b}))
        self.deshacer(antes)

    def test_anadir_una_fila_y_equidistanciar_reservan_hueco(self):
        arriba, tid, abajo = self.cadena_con_acciones("matriz-2", cantidad=2)
        antes = self.estado()
        pos = posiciones(self.e.M)
        self.assertEqual(pos[tid][1] - pos[arriba][1], 44)
        self.assertTrue(self.e.anadir_accion(arriba))
        reservado = posiciones(self.e.M)
        self.assertGreater(reservado[tid][1], pos[tid][1])
        self.deshacer(antes)
        self.ed.add_draft_action((100, 160), {"etapa": arriba})
        self.e.cambia()
        self.assertTrue(self.e.equidistanciar([arriba]))
        equidistanciado = posiciones(self.e.M)
        self.assertGreater(equidistanciado[tid][1], pos[tid][1])
        self.assertEqual(equidistanciado[abajo][1] - equidistanciado[tid][1], 44)
        self.assertEqual(self.e.equidistanciar([arriba]), [])
        self.assertIsNone(self.e.poner_condicion(tid, "`Lid at place`", crear=True))
        self.assertEqual(posiciones(self.e.M), equidistanciado)
        self.assertFalse(self.e._pares_solape({arriba, tid, abajo}))

    def test_arrastre_libre_y_apertura_sin_desplazamiento(self):
        arriba, tid, abajo = self.cadena_con_acciones("matriz-2")
        self.assertTrue(self.e.equidistanciar([arriba]))
        origen = QPointF(*posiciones(self.e.M)[tid])
        destino = QPointF(origen.x(), 204)
        self.assertTrue(self.e.prensar(origen))
        self.assertTrue(self.e.mover(destino))
        self.assertTrue(self.e.soltar(destino))
        pos = posiciones(self.e.M)
        self.assertEqual(pos[tid], destino.toTuple())
        with TemporaryDirectory() as carpeta:
            archivo = Path(carpeta) / "acciones.grafnet"
            self.e.guardar(archivo)
            abierto = open_model(archivo)
        reabierto = Edicion.desde(abierto.doc, {}, "Reabierto", presentacion=abierto.presentations[0])
        self.addCleanup(reabierto.deleteLater)
        self.assertEqual(posiciones(reabierto.M), pos)
        self.assertEqual(pos[abajo][1] - origen.y(), 44)

    def divergencia_con_acciones(self, colocacion="fila"):
        arriba, tid, abajo = self.cadena_con_acciones(colocacion)
        otra = self.ed.add_step("g", "5", at=(460, 248))
        rama, _ = self.ed.add_transition("g", "", [arriba], [otra], at=(460, 204))
        aid = self.ed.draft_actions()[-1]["id"]
        self.ed.update_draft_action(aid, tipo="condicionada")
        self.e.cambia()
        return arriba, tid, abajo, rama, otra

    def test_reserva_filas_condicionadas_en_todas_las_ramas(self):
        arriba, tid, abajo, rama, otra = self.divergencia_con_acciones()
        antes = self.estado()
        cruces = list(choques(*self.e._catalogo_hueco(self.e.M)))
        self.e.colocar_acciones(arriba, "matriz-2")
        pos = posiciones(self.e.M)
        self.assertGreater(pos[tid][1], 204, self.e.mensaje)
        self.assertEqual(pos[tid][1], pos[rama][1])
        self.assertEqual(pos[abajo][1], pos[otra][1])
        self.assertFalse(nuevos_choques(cruces, choques(*self.e._catalogo_hueco(self.e.M))))
        self.deshacer(antes)

    def test_equidistanciar_y_editar_texto_despejan_una_divergencia_antigua(self):
        for modo in ("equidistanciar", "receptividad"):
            with self.subTest(modo=modo):
                arriba, tid, abajo, rama, otra = self.divergencia_con_acciones("matriz-2")
                antes = self.estado()
                if modo == "equidistanciar":
                    self.assertTrue(self.e.equidistanciar([arriba]))
                    self.assertEqual(self.e.equidistanciar([arriba]), [])
                else:
                    self.assertIsNone(self.e.poner_condicion(tid, "`Lid at place`", crear=True))
                pos = posiciones(self.e.M)
                self.assertGreater(pos[tid][1], 204, self.e.mensaje)
                self.assertEqual(pos[tid][1], pos[rama][1])
                self.assertEqual(pos[abajo][1], pos[otra][1])
                self.assertFalse(list(choques(*self.e._catalogo_hueco(self.e.M))))
                self.deshacer(antes)

    def test_reserva_filas_antes_de_una_barra(self):
        self.nuevo()
        arriba = self.ed.add_step("g", "3", True, at=(100, 160))
        bid = self.ed.add_bar("Y", (40, 220), width=380)
        tid, _ = self.ed.add_transition("g", "", at=(100, 260))
        self.ed.bar_link(bid, "arriba", arriba)
        self.ed.bar_link(bid, "abajo", tid)
        for _ in range(3):
            self.ed.add_draft_action((100, 160), {"etapa": arriba})
        self.e.cambia()
        antes = self.estado()
        self.e.colocar_acciones(arriba, "matriz-2")
        y = self.e._barra(bid)["y"]
        self.assertGreater(y, 220)
        self.assertEqual(posiciones(self.e.M)[tid][1] - y, 40)
        self.assertFalse(self.e._pares_solape({arriba, bid, tid}))
        self.deshacer(antes)

    def comprobar_hueco_44(self, arriba, tid, abajo):
        pos = posiciones(self.e.M)
        y1, y_t, y2 = (pos[i][1] for i in (arriba, tid, abajo))
        self.assertEqual((y_t - y1, y2 - y_t, y2 - y1), (44, 44, 88))
        self.assertEqual((y_t - (y1 + H), (y2 - H) - y_t), (22, 22))
        self.assertEqual((y2 - H) - (y1 + H), 44)

    def tirar(self, ident, lado, dx=0):
        if self.e.diagrama is None:
            self.e.diagrama = vista = VistaDiagrama()
            vista.controlador = self.e
            self.addCleanup(vista.deleteLater)
        ancla = next(p for p in anclas(self.e.M, ident) if p["lado"] == lado)
        signo = 1 if lado == "abajo" else -1
        destino = ancla["pos"] + QPointF(dx, 140 * signo)
        self.assertTrue(self.e.prensar(ancla["pos"]))
        self.assertTrue(self.e.mover(destino))
        self.assertTrue(self.e.soltar(destino))
        return self.e.sel[0]

    def test_todas_las_formas_de_crear_dejan_44_entre_los_bordes(self):
        for modo in ("debajo", "tirar abajo", "tirar arriba", "paleta", "saltar", "insertar", "rama", "equidistanciar"):
            with self.subTest(modo=modo):
                self.nuevo()
                y = 81  # La distancia se conserva desde una altura guardada fuera de la rejilla.
                a = self.ed.add_step("g", "1", True, at=(100, y))
                self.e.cambia()
                if modo == "tirar arriba":
                    b = a
                    tid = self.tirar(b, "arriba")
                    a = self.tirar(tid, "arriba")
                elif modo in ("tirar abajo", "rama"):
                    tid = self.tirar(a, "abajo")
                    b = self.tirar(tid, "abajo")
                    self.comprobar_hueco_44(a, tid, b)
                    if modo == "rama":
                        tid = self.tirar(a, "abajo", dx=180)
                        b = self.tirar(tid, "abajo")
                elif modo == "debajo":
                    self.e.seleccionar([a])
                    b = self.e.anadir_debajo()
                    tid, = self.e._salidas_rama(a)
                elif modo == "paleta":
                    self.e.colocar("transicion", QPointF(100 + SX, y + 44))
                    tid, = self.e.sel
                    self.e.colocar("etapa", QPointF(100 + SX, y + 88))
                    b, = self.e.sel
                else:
                    b = self.ed.add_step("g", "2", at=(100, y + (180 if modo == "equidistanciar" else 88)))
                    self.e.cambia()
                    if modo == "saltar":
                        self.ed.add_transition("g", "", [a], at=(100, y + 48))
                        self.e.cambia()
                        tid = self.e.saltar(a, b)
                    elif modo == "insertar":
                        self.assertTrue(self.e.conectar(a, b))
                        tid, = self.e.sel
                    else:
                        tid, _ = self.ed.add_transition("g", "", [a], [b], at=(100, y + 72))
                        self.e.cambia()
                        self.assertTrue(self.e.equidistanciar([a]))
                        self.assertEqual(self.e.equidistanciar([a]), [])
                self.assertEqual(self.ed.get(tid)["preRefs"], [a])
                self.assertEqual(self.ed.get(tid)["postRefs"], [b])
                self.comprobar_hueco_44(a, tid, b)

    def test_arrastre_horizontal_de_etapa_y_transicion_en_alturas_guardadas(self):
        for tipo in ("etapa", "transicion"):
            with self.subTest(tipo=tipo):
                self.nuevo()
                if tipo == "etapa":
                    ident = self.ed.add_step("g", "1", at=(200, 169))
                else:
                    ident, _ = self.ed.add_transition("g", "", at=(200, 125))
                self.e.cambia()
                centro = QPointF(*posiciones(self.e.M)[ident])
                destino = centro + QPointF(120, 0)
                self.assertTrue(self.e.prensar(centro))
                self.assertTrue(self.e.mover(destino))
                self.assertTrue(self.e.soltar(destino))
                self.assertEqual(posiciones(self.e.M)[ident], destino.toTuple())
