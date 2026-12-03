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
    from escritorio.geometria.base import Rect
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
            RAIZ / "artifacts/v2_cierre/imagenes_1.2.0_3dic/fixtures/referencia/guia_gemma/etapa.png"
        )
        if not referencia.is_file():
            self.skipTest("falta la referencia gráfica del 3-dic")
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
        self.assertEqual(len({pos[i][1] for i in ids}), 1)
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
                x, y = ramales[clave][0]
                self.assertEqual(x, pos[ident][0] + dg.SX)
                self.assertGreater(y, barra[2])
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
