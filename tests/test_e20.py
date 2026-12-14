"""Regresiones de las cápsulas en simulación y las columnas de divergencia."""
import sys
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

from grafcet.builder import M
from test_dibujo_vista import QJS, QT, dibujar_con_js, dibujo, vista
from test_e18b import contador, nodos
from test_editor_cadenas import BaseQt

if QT:
    from PySide6.QtCore import QPointF, QRectF
    from PySide6.QtGui import QFontMetricsF, QImage
    from PySide6.QtWidgets import QGraphicsTextItem
    from escritorio import diagrama as dg
    from escritorio.escena.modelo_visual import construir
    from escritorio.geometria.base import Rect, SEPARACION_CADENA
    from escritorio.geometria.receptividades import segmentos
    from tools.banco_imagenes import Fuente, _capturas
    from tools.entorno_v2_e0 import GEMMA, RAIZ, ventana


def secuencia():
    m = M().var("pm").var("a1").var("a0").var("A", "output").var("cONT", "internal", "int")
    m.step("0", True).step("1").step("2")
    m.cont("1", "A").stored("2", "cONT", "activation", "cONT + 1")
    m.trans("pm1", ["0"], ["1"], "pm").trans("a11", ["1"], ["2"], "a1")
    m.trans("retorno", ["2"], ["0"], "a0 AND cONT >= 10")
    return vista(m, {"0": (300, 100), "pm1": (300, 150), "1": (300, 200),
                    "a11": (300, 250), "2": (300, 300), "retorno": (300, 380)})


@unittest.skipUnless(QT, "requiere PySide6")
class Capsulas(BaseQt):
    def test_accion_conserva_ancla_y_letra_y_no_tapa_la_tinta(self):
        v = contador("event")
        escena, cajas = dibujo(v)
        self.assertEqual(dibujo(v, {})[1], cajas)
        caja, = cajas
        ax, top, w, h = caja["rect"]
        modelo = construir(v.model, v.state())
        accion = modelo.objetos["accion", caja["id"]]
        fondos = [Rect(*d[1:5]) for d in accion if d[0] == "rect" and d[6] == "timer_bg"]
        primero = fondos[0]
        self.assertAlmostEqual((primero.x + primero.w / 2), ax + 12 + dg._Pintor.ancho([{"t": "Cont"}], 15) / 2)
        formula = next(t for t in escena.items()
                       if isinstance(t, QGraphicsTextItem) and ":=" in t.toPlainText())
        y = top + h / 2
        tinta_formula = QFontMetricsF(formula.font()).tightBoundingRect(formula.toPlainText()).translated(0, y + 5)
        for fondo in fondos:
            self.assertTrue(QRectF(ax, top, w, h).contains(QRectF(*fondo)))
            self.assertLess(fondo.bottom() + 0.5, tinta_formula.top())
            self.assertFalse(fondo.intersects(Rect(*caja["marca"])))
        valor = next(t for t in escena.items()
                     if isinstance(t, QGraphicsTextItem) and t.defaultTextColor().name() == dg.COL["timer_text"]
                     and abs(t.sceneBoundingRect().center().x() - (primero.x + primero.w / 2)) < 0.1)
        self.assertEqual(valor.font().pixelSize(), 10)
        self.assertFalse(valor.font().bold())
        self.assertAlmostEqual(valor.y() + QFontMetricsF(valor.font()).ascent(), y - 10)

    def test_receptividad_no_validada_y_edicion(self):
        v = secuencia()
        estado = v.state()
        self.assertFalse(estado["transitions"]["retorno"]["validated"])
        simulado = construir(v.model, estado)
        self.assertTrue(any(d[0] == "rect" and d[6] == "timer_bg"
                            for d in simulado.objetos["transicion", "retorno"]))
        edicion = construir(v.model, {})
        self.assertFalse(any(d[0] == "rect" and d[6] == "timer_bg" for _, d in edicion.secuencia))

    @unittest.skipUnless(QJS, "requiere QtQml")
    def test_web_receptividad_no_validada_y_edicion(self):
        v = secuencia()
        simulado = dibujar_con_js(v.model, v.state())
        capsulas = [n for n in nodos(simulado) if n["attrs"].get("class") == "timer-state run value-state"]
        self.assertEqual([n["hijos"][1]["texto"] for n in capsulas], ["0", "0"])
        edicion = dibujar_con_js(v.model, {})
        self.assertFalse(any("value-state" in n["attrs"].get("class", "") for n in nodos(edicion)))

    def test_gemma_conserva_el_dibujo_guardado_sin_reservas(self):
        with ventana() as w:
            self.assertTrue(w.abrir_ruta(GEMMA))
            e = w.edicion
            posicion_guardada = e.layout()
            modelo = construir(e.M, {})
            rutas = dg.enlaces(e.M)
            self.assertTrue(any(
                texto and any(Rect(*texto.getRect()).intersects(r) for l in rutas for r in segmentos(l["pts"]))
                for t in e.M["transitions"]
                for _, texto in [dg.rects_textos_t(t, *dg.posiciones(e.M)[t["id"]])]
            ))
            self.assertFalse(any(c[0] == "transicion" and d[0] == "rect" and d[6] == "panel"
                                 for c, d in modelo.secuencia))
            self.assertEqual(e.layout(), posicion_guardada)


    @unittest.skipUnless(sys.platform == "win32", "la referencia gráfica del banco usa las fuentes de Windows")
    def test_gemma_etapa_recupera_la_imagen_anterior_a_e18b(self):
        referencia = (
            RAIZ / "artifacts/v2_cierre/imagenes_1.2.0_4dic/fixtures/referencia/guia_gemma/etapa.png"
        )
        if not referencia.is_file():
            self.skipTest("falta la referencia gráfica del 4-dic")
        with TemporaryDirectory() as directorio:
            tmp = Path(directorio)
            _capturas(Fuente("guia_gemma", ruta=GEMMA), tmp, ("etapa",), None, tmp)
            esperada = QImage(str(referencia))
            actual = QImage(str(tmp / "etapa.png"))
            self.assertFalse(actual.isNull())
            self.assertEqual(actual, esperada)


@unittest.skipUnless(QT, "requiere PySide6")
class Ramas(BaseQt):
    def comprobar_ramas(self, simultaneas, gesto):
        _, e = self.vacio()
        paso = e.ed.add_step("g", "0", True, at=(300, 160))
        origen = e.ed.add_transition("g", "false", [paso], at=(300, 240))[0] if simultaneas else paso
        e.cambia()
        ids = []
        for _ in range(3):
            anteriores = e.layout()
            if gesto == "arrastrar":
                p = QPointF(*dg.posiciones(e.M)[origen])
                nuevo = e.crear_desde({"id": origen, "lado": "abajo"}, p + QPointF(0, 120))
            else:
                e.sel = [origen]
                nuevo = e.anadir_debajo()
                if not simultaneas:
                    nuevo = e._salidas_rama(origen)[-1]
            self.assertEqual({i: e.layout()[i] for i in anteriores}, anteriores)
            ids.append(nuevo)
        pos = e.layout()
        self.assertEqual(e._salidas_rama(origen), ids)
        self.assertEqual({pos[i][1] for i in ids}, {pos[origen][1] + SEPARACION_CADENA})
        self.assertGreaterEqual(min(abs(pos[a][0] - pos[b][0]) for a in ids for b in ids if a != b), 46)
        rutas = dg.enlaces(e.M)
        claves = [f"{origen}|{i}|post" if simultaneas else f"{i}|{origen}|pre" for i in ids]
        ramales = {r["id"]: r["pts"] for r in rutas if r["id"] in claves}
        self.assertCountEqual(ramales, claves)
        if simultaneas:
            vista_t = next(t for t in e.M["transitions"] if t["id"] == origen)
            self.assertTrue(vista_t["simulPost"])
            barra = next(d for d in construir(e.M, {}).objetos["transicion", origen]
                         if d[0] == "rect" and d[6] == "panel")
            for clave, ident in zip(claves, ids):
                (x, y), (x_final, y_final) = ramales[clave]
                self.assertEqual(x, pos[ident][0] + dg.SX)
                self.assertEqual(x_final, x)
                self.assertEqual(y_final, pos[ident][1] - dg.H)
                self.assertGreater(y, barra[2])
                self.assertGreater(y_final, y)
                self.assertLess(barra[1], x)
                self.assertGreater(barra[1] + barra[3], x)
        else:
            for clave in claves[1:]:
                puntos = ramales[clave]
                self.assertTrue(any(a[1] == b[1] and a[0] != b[0] for a, b in zip(puntos, puntos[1:])))

    def test_tres_transiciones_en_columnas_distintas(self):
        for gesto in ("arrastrar", "añadir"):
            with self.subTest(gesto=gesto):
                self.comprobar_ramas(False, gesto)

    def test_tres_etapas_en_columnas_distintas(self):
        for gesto in ("arrastrar", "añadir"):
            with self.subTest(gesto=gesto):
                self.comprobar_ramas(True, gesto)

    def test_insertar_entre_iguales_con_salidas_elige_otra_columna(self):
        for entre_transiciones in (False, True):
            with self.subTest(entre_transiciones=entre_transiciones):
                _, e = self.vacio()
                paso = e.ed.add_step("g", "0", True, at=(300, 160))
                if entre_transiciones:
                    origen, _ = e.ed.add_transition("g", "false", [paso], at=(300, 240))
                    destino, _ = e.ed.add_transition("g", "false", at=(300, 480))
                else:
                    origen = paso
                    destino = e.ed.add_step("g", "1", at=(300, 480))
                e.cambia()
                e.sel = [origen]
                e.anadir_debajo()
                antes = e.layout()
                e.conectar(origen, destino)
                nuevo, = e.sel
                self.assertIn(nuevo, e._salidas_rama(origen))
                self.assertNotEqual(e.layout()[nuevo][0], antes[origen][0])
                self.assertEqual({i: e.layout()[i] for i in antes}, antes)

    def test_columna_libre_dentro_del_propio_parcial(self):
        _, e = self.vacio()
        parcial = e.ed.add_partial("Secuencia")
        origen = e.ed.add_step(parcial, "1", True, at=(500, 160))
        e.ed.add_step(parcial, "2", at=(100, 400))
        e.ed.add_transition(parcial, "", [origen], at=(500, 220))
        e.cambia()
        p = QPointF(*dg.posiciones(e.M)[origen])
        nuevo = e.crear_desde({"id": origen, "lado": "abajo"}, p + QPointF(-160, 120))
        self.assertEqual(e.parcial_de(nuevo), parcial)
        self.assertEqual(e.layout()[nuevo][0], 340)

    def _abrir_linea_larga(self):
        from escritorio.proyecto_archivo import abrir_grafnet
        from escritorio.edicion import Edicion
        from escritorio.geometria import acciones as geo_acciones

        ruta = RAIZ / "artifacts" / "escena_larga" / "Linea larga.grafnet"
        if not ruta.is_file():
            self.skipTest("falta artifacts/escena_larga/Linea larga.grafnet")
        cont = abrir_grafnet(ruta, b"0" * 32)
        self.addCleanup(cont.cerrar)
        doc = cont.proyecto.models()[0]
        pres = next(d for d in cont.proyecto.documents.values() if "elementLayouts" in d)
        e = Edicion.desde(doc, {}, "Linea larga", presentacion=pres)

        class _DiagramaCajas:
            cajas_ordenes: list = []

            def escala(self):
                return 1.0

            @property
            def cajas_acciones(self):
                return geo_acciones.colocadas(e.M, dg._Pintor.ancho)

        e.diagrama = _DiagramaCajas()
        s61 = next(s["id"] for s in e.M["steps"] if s["label"] == "61")
        s63 = next(s["id"] for s in e.M["steps"] if s["label"] == "63")
        return e, s61, s63

    def test_linea_larga_anadir_debajo_encadenado_sin_escalera(self):
        e, s61, _ = self._abrir_linea_larga()
        x61_antes = dg.posiciones(e.M)[s61][0]
        e.seleccionar([s61])
        n1 = e.anadir_debajo()
        n2 = e.anadir_debajo()
        n3 = e.anadir_debajo()
        pos = dg.posiciones(e.M)
        x61 = pos[s61][0]
        self.assertEqual(x61, x61_antes)
        self.assertGreater(pos[n1][0], x61)
        self.assertLessEqual(pos[n1][0] - x61, 400.0)
        self.assertEqual(pos[n2][0], pos[n1][0])
        self.assertEqual(pos[n3][0], pos[n2][0])
        self.assertLess(pos[n1][1], pos[n2][1])
        self.assertLess(pos[n2][1], pos[n3][1])

    def test_anadir_debajo_encadenado_sin_comentarios_conserva_posicion(self):
        _, e = self.vacio()
        s0 = e.ed.add_step("g", "0", True, at=(300, 160))
        t0, _ = e.ed.add_transition("g", "true", [s0], at=(300, 220))
        e.ed.add_step("g", "1", at=(300, 280), from_transition=t0)
        e.cambia()
        e.seleccionar([s0])
        n1 = e.anadir_debajo()
        n2 = e.anadir_debajo()
        n3 = e.anadir_debajo()
        lay = e.layout()
        pos = dg.posiciones(e.M)
        self.assertEqual([lay[i][0] for i in (n1, n2, n3)], [140.0, 140.0, 140.0])
        self.assertEqual([lay[i][1] for i in (n1, n2, n3)], [248.0, 336.0, 424.0])
        self.assertEqual([pos[i][0] for i in (n1, n2, n3)], [240.0, 240.0, 240.0])

    def test_linea_larga_crear_desde_saltar_e_insertar_entre_sin_desfase(self):
        e, s61, _ = self._abrir_linea_larga()
        x61, y61 = dg.posiciones(e.M)[s61]
        orig = next(a for a in dg.anclas(e.M, s61) if a["lado"] == "abajo")
        t1 = e.crear_desde(orig, QPointF(x61 + 320, y61 + 60))
        orig2 = next(a for a in dg.anclas(e.M, t1) if a["lado"] == "abajo")
        pt1 = dg.posiciones(e.M)[t1]
        s_nueva = e.crear_desde(orig2, QPointF(pt1[0], pt1[1] + 60))
        pos = dg.posiciones(e.M)
        self.assertEqual(pos[s61][0], x61)
        self.assertGreater(pos[s_nueva][0], x61)
        self.assertLessEqual(pos[s_nueva][0] - x61, 400.0)
        self.assertEqual(pos[t1][0], pos[s_nueva][0])

        e2, s61_2, s63_2 = self._abrir_linea_larga()
        x61_2 = dg.posiciones(e2.M)[s61_2][0]
        tid_salto = e2.saltar(s61_2, s63_2)
        pos2 = dg.posiciones(e2.M)
        self.assertEqual(pos2[s61_2][0], x61_2)
        self.assertAlmostEqual(pos2[tid_salto][0] - x61_2, 160.0)

        e3, s61_3, s63_3 = self._abrir_linea_larga()
        s62_3 = next(s["id"] for s in e3.M["steps"] if s["label"] == "62")
        x61_3 = dg.posiciones(e3.M)[s61_3][0]
        e3.conectar(s61_3, s63_3)
        tid_entre = e3.sel[0]
        pos3 = dg.posiciones(e3.M)
        self.assertEqual([pos3[i][0] for i in (s61_3, s62_3, s63_3)], [x61_3, x61_3, x61_3])
        self.assertAlmostEqual(pos3[tid_entre][0] - x61_3, 280.0)

    def test_linea_larga_colocar_paleta_y_separar_ramas_sin_desfase(self):
        for tipo, punto in (
            ("etapa", QPointF(5340, 620)),
            ("transicion", QPointF(5340, 560)),
            ("macroetapa", QPointF(5340, 620)),
        ):
            with self.subTest(tipo=tipo):
                e, s61, _ = self._abrir_linea_larga()
                x61 = dg.posiciones(e.M)[s61][0]
                e.colocar(tipo, punto)
                nuevo = e.sel[0]
                pos = dg.posiciones(e.M)
                self.assertEqual(e.parcial_de(nuevo), e.parcial_de(s61))
                self.assertEqual(pos[s61][0], x61)
                self.assertAlmostEqual(pos[nuevo][0], punto.x())

        e, s61, s63 = self._abrir_linea_larga()
        s62 = next(s["id"] for s in e.M["steps"] if s["label"] == "62")
        x61 = dg.posiciones(e.M)[s61][0]
        pid = e.parcial_de(s61)
        tid, _ = e.ed.add_transition(pid, "", [], [s63], at=(3000, 620))
        e.reconstruir()
        e.conectar(s61, tid)
        pos = dg.posiciones(e.M)
        self.assertEqual([pos[i][0] for i in (s61, s62, s63)], [x61, x61, x61])
        self.assertAlmostEqual(pos[tid][0] - x61, 280.0)

    def _diagrama_encapsulado(self, *, comentario_raiz: bool = False, g1_desplazado: bool = False):
        _, e = self.vacio()
        s0 = e.ed.add_step("g", "0", True, "enclosing", at=(100, 100))
        if comentario_raiz:
            e.ed.set_comment(s0, "Comentario largo en etapa 0 que empuja G1 hacia la derecha")
        if g1_desplazado:
            g2 = e.ed.new_enclosure(s0, "G2").partial
            g1 = e.ed.new_enclosure(s0, "G1").partial
            g3 = e.ed.new_enclosure(s0, "G3").partial
            e.ed.add_step(g2, "8", True, at=(300, 100))
            x1 = 340
            e.ed.add_step(g3, "20", True, at=(700, 100))
        else:
            g1 = e.ed.new_enclosure(s0, "G1").partial
            g2 = e.ed.new_enclosure(s0, "G2").partial
            g3 = e.ed.new_enclosure(s0, "G3").partial
            x1 = 260 if comentario_raiz else 340
            e.ed.add_step(g2, "8", True, at=(700, 100))
            e.ed.move(g3, 920, 60)
        s1 = e.ed.add_step(g1, "1", True, at=(x1, 100))
        e.ed.set_activation(s1, True)
        t1, _ = e.ed.add_transition(g1, "", [s1], at=(x1, 160))
        s2 = e.ed.add_step(g1, "2", at=(x1, 220), from_transition=t1)
        e.cambia()
        return e, s0, g1, s1, t1, s2

    def test_encapsulado_colocar_paleta_y_crear_desde_bajo_comentario_sin_escalera(self):
        e, s0, g1, _, _, s2 = self._diagrama_encapsulado(comentario_raiz=True)
        x2_antes, y2_antes = dg.posiciones(e.M)[s2]
        self.assertGreater(x2_antes, dg.posiciones(e._vista_sin_distribuir)[s2][0])

        cur, y_prev = s2, y2_antes
        for _ in range(3):
            px, py = dg.posiciones(e.M)[cur]
            e.colocar("transicion", QPointF(px, py + SEPARACION_CADENA))
            tn = e.sel[0]
            ptx, pty = dg.posiciones(e.M)[tn]
            e.colocar("etapa", QPointF(ptx, pty + SEPARACION_CADENA))
            cur = e.sel[0]
            cx, cy = dg.posiciones(e.M)[cur]
            self.assertEqual(e.parcial_de(cur), g1)
            self.assertAlmostEqual(cx, x2_antes)
            self.assertGreater(cy, y_prev)
            y_prev = cy

        # crear_desde fuera del eje (transición desde etapa) tampoco acumula dxs
        e2, _, g1_2, _, _, s2_2 = self._diagrama_encapsulado(comentario_raiz=True)
        px, py = dg.posiciones(e2.M)[s2_2]
        orig = next(a for a in dg.anclas(e2.M, s2_2) if a["lado"] == "abajo")
        tn = e2.crear_desde(orig, QPointF(px + 80, py + 60))
        self.assertEqual(e2.parcial_de(tn), g1_2)
        self.assertAlmostEqual(dg.posiciones(e2.M)[tn][0], px + 80, delta=10.0)

        # El parcial principal sigue recto hacia abajo con añadir debajo
        x0 = dg.posiciones(e.M)[s0][0]
        e.seleccionar([s0])
        m1 = e.anadir_debajo()
        m2 = e.anadir_debajo()
        m3 = e.anadir_debajo()
        pos = dg.posiciones(e.M)
        self.assertEqual([pos[i][0] for i in (m1, m2, m3)], [x0, x0, x0])
        self.assertLess(pos[s0][1], pos[m1][1])
        self.assertLess(pos[m1][1], pos[m2][1])
        self.assertLess(pos[m2][1], pos[m3][1])

    def test_encapsulado_desplazado_caminos_encadenados_y_edicion_sin_escalera(self):
        # 1) Añadir debajo, crear_desde y colocar encadenados en G1 desplazado por _dx_parcial
        for modo in ("anadir_debajo", "crear_desde", "colocar"):
            with self.subTest(modo=modo):
                e, _, g1, _, _, s2 = self._diagrama_encapsulado(g1_desplazado=True)
                self.assertGreater(e._dx_parcial(g1), 0.0)
                x_base, y_prev = dg.posiciones(e.M)[s2]
                cur = s2
                for _ in range(3):
                    if modo == "anadir_debajo":
                        e.seleccionar([cur])
                        cur = e.anadir_debajo()
                    elif modo == "crear_desde":
                        orig = next(a for a in dg.anclas(e.M, cur) if a["lado"] == "abajo")
                        px, py = dg.posiciones(e.M)[cur]
                        tn = e.crear_desde(orig, QPointF(px, py + 60))
                        orig2 = next(a for a in dg.anclas(e.M, tn) if a["lado"] == "abajo")
                        ptx, pty = dg.posiciones(e.M)[tn]
                        cur = e.crear_desde(orig2, QPointF(ptx, pty + 60))
                    else:
                        px, py = dg.posiciones(e.M)[cur]
                        e.colocar("transicion", QPointF(px, py + SEPARACION_CADENA))
                        tn = e.sel[0]
                        ptx, pty = dg.posiciones(e.M)[tn]
                        e.colocar("etapa", QPointF(ptx, pty + SEPARACION_CADENA))
                        cur = e.sel[0]
                    cx, cy = dg.posiciones(e.M)[cur]
                    self.assertEqual(e.parcial_de(cur), g1)
                    self.assertAlmostEqual(cx, x_base)
                    self.assertGreater(cy, y_prev)
                    y_prev = cy

        # 2) Pegar encadenado 3 veces debajo de la última etapa en G1 desplazado
        e_peg, _, g1, _, _, s2 = self._diagrama_encapsulado(g1_desplazado=True)
        x_base, y_prev = dg.posiciones(e_peg.M)[s2]
        cur = s2
        for _ in range(3):
            e_peg.seleccionar([cur])
            frag = e_peg.copiar_fragmento()
            px, py = dg.posiciones(e_peg.M)[cur]
            self.assertTrue(e_peg.pegar_fragmento(frag, QPointF(px, py + 60)))
            cur = e_peg.sel[0]
            cx, cy = dg.posiciones(e_peg.M)[cur]
            self.assertEqual(e_peg.parcial_de(cur), g1)
            self.assertAlmostEqual(cx, x_base)
            self.assertGreater(cy, y_prev)
            y_prev = cy

        # 3) Arrastrar hacia abajo (ratón y teclado) en G1 desplazado no suma dx_parcial
        e_arr, _, g1, _, _, s2 = self._diagrama_encapsulado(g1_desplazado=True)
        x_base, y_prev = dg.posiciones(e_arr.M)[s2]
        for _ in range(3):
            px, py = dg.posiciones(e_arr.M)[s2]
            e_arr.prensar(QPointF(px, py))
            e_arr.mover(QPointF(px, py + 40))
            e_arr.soltar(QPointF(px, py + 40))
            cx, cy = dg.posiciones(e_arr.M)[s2]
            self.assertAlmostEqual(cx, x_base)
            self.assertGreater(cy, y_prev)
            y_prev = cy
        e_arr.seleccionar([s2])
        self.assertTrue(e_arr.mover_teclado(0, 20))
        self.assertAlmostEqual(dg.posiciones(e_arr.M)[s2][0], x_base)
        self.assertGreater(dg.posiciones(e_arr.M)[s2][1], y_prev)

        # 4) Arrastrar una etapa del raíz al interior de G1 desplazado la deja en la x soltada
        e_sol, _, g1, _, _, s2 = self._diagrama_encapsulado(g1_desplazado=True)
        sx = e_sol.ed.add_step("g", "99", at=(100, 240))
        e_sol.cambia()
        x_dest, y_dest = dg.posiciones(e_sol.M)[s2][0], dg.posiciones(e_sol.M)[s2][1] + 20
        px, py = dg.posiciones(e_sol.M)[sx]
        e_sol.prensar(QPointF(px, py))
        e_sol.mover(QPointF(x_dest, y_dest))
        e_sol.soltar(QPointF(x_dest, y_dest))
        movida = e_sol.sel[0]
        self.assertEqual(e_sol.parcial_de(movida), g1)
        self.assertAlmostEqual(dg.posiciones(e_sol.M)[movida][0], x_dest)
