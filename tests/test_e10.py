"""Reglas del dibujo de los tramos y los comentarios de etapa (E10)."""
import copy
import re
import unittest

from grafcet import routing
from test_dibujo_vista import QJS, QT, dibujar_con_js
from test_editor_cadenas import BaseQt

if QT:
    from PySide6.QtCore import QPointF
    from PySide6.QtWidgets import QGraphicsPathItem, QGraphicsScene, QGraphicsTextItem
    from escritorio import diagrama as dg


def nodos(arbol):
    yield arbol
    for hijo in arbol["hijos"]:
        yield from nodos(hijo)


def puntos_svg(arbol):
    return [
        [(float(x), float(y)) for x, y in re.findall(r"[ML](-?[\d.]+),(-?[\d.]+)", n["attrs"]["d"])]
        for n in nodos(arbol) if n["tag"] == "path" and n["attrs"].get("class", "").startswith("link ")
        and "L" in n["attrs"]["d"]
    ]


def rutas_qt(escena):
    rutas = [it.path() for it in escena.items() if isinstance(it, QGraphicsPathItem) and it.zValue() == dg.Z_LINK]
    return [[(p.x, p.y) for p in (ruta.elementAt(i) for i in range(ruta.elementCount()))] for ruta in rutas]


def caja_svg(arbol, clase):
    return next(n["attrs"] for n in nodos(arbol) if n["attrs"].get("class") == clase)


def cruza_rect(a, b, rect):
    x, y, w, h = rect
    if a[0] == b[0]:
        return x < a[0] < x + w and max(min(a[1], b[1]), y) < min(max(a[1], b[1]), y + h)
    return y < a[1] < y + h and max(min(a[0], b[0]), x) < min(max(a[0], b[0]), x + w)


class TrazadoDeEtapa(unittest.TestCase):
    def test_SE1001_el_travesano_no_pasa_pegado_al_borde_de_otra_etapa(self):
        """REQ-EDT-02. Un enlace conserva su tramo y pasa separado del borde de la etapa vecina."""
        m = {
            "steps": [{"id": "vecina", "x": 160, "y": 200}, {"id": "s", "x": 260, "y": 290}],
            "transitions": [{"id": "t", "x": 80, "y": 100, "pre": [], "post": ["s"]}],
            "linkStyles": {"t|s|post": {"route": {"middleY": "178"}}},
        }
        enlace, = routing.enlaces(m)
        pts = enlace["pts"]
        self.assertEqual(pts[-1], (260 + routing.SX, 290 - routing.H))
        self.assertEqual(pts[-2][0], pts[-1][0])
        self.assertGreaterEqual(pts[-1][1] - pts[-2][1], routing.TALLO_CORTO)
        izq, der = 160 + routing.SX - routing.H, 160 + routing.SX + routing.H
        borde = 200 - routing.H
        for a, b in zip(pts, pts[1:]):
            if a[1] == b[1] and min(a[0], b[0]) < der and max(a[0], b[0]) > izq:
                self.assertGreaterEqual(abs(a[1] - borde), routing.HOLGURA_BORDE)

    def test_SE1002_la_barra_junto_al_cuadrado_conserva_el_tramo(self):
        """REQ-EDT-02. Una barra a la altura del borde no provoca un giro pegado al cuadrado."""
        m = {
            "steps": [{"id": "s", "x": 0, "y": 100}],
            "transitions": [],
            "bars": [
                {"id": "entrada", "kind": "O", "x": 80, "y": 78, "ancho": 100, "arriba": [], "abajo": ["s"]},
                {"id": "salida", "kind": "O", "x": 80, "y": 122, "ancho": 100, "arriba": ["s"], "abajo": []},
            ],
        }
        arriba, abajo = (e["pts"] for e in routing.enlaces(m))
        self.assertEqual(arriba[-2:], [(routing.SX, 78 - routing.TALLO_E), (routing.SX, 78)])
        self.assertEqual(abajo[:2], [(routing.SX, 122), (routing.SX, 122 + routing.TALLO_E)])


@unittest.skipUnless(QT, "requiere PySide6")
class DibujoDeEtapa(BaseQt):
    def _rutas(self, m):
        escena = QGraphicsScene()
        dg.dibujar(escena, m, {})
        yield rutas_qt(escena)
        if QJS:
            yield puntos_svg(dibujar_con_js(m, {}, dependencias=False))

    def test_SE1003_las_uniones_dibujadas_aparecen_y_se_quitan_con_el_editor(self):
        """REQ-EDT-02, REQ-EDT-05. Dibujar y borrar cada unión cambia solo el tramo del lado correspondiente."""
        _, e = self.vacio()
        sid = e.poner_etapa(QPointF(200, 220), inicial=True)
        arriba = e.poner_transicion(QPointF(300, 140))
        abajo = e.poner_transicion(QPointF(300, 300))
        sup, inf = (200, 220 - routing.H), (200, 220 + routing.H)

        def comprobar(entrada, salida):
            for rutas in self._rutas(e.M):
                hacia = [p for p in rutas if p and p[-1] == sup]
                desde = [p for p in rutas if p and p[0] == inf]
                self.assertEqual(len(hacia), int(entrada))
                self.assertEqual(len(desde), int(salida))
                if entrada:
                    self.assertEqual(hacia[0][-2][0], sup[0])
                    self.assertGreaterEqual(sup[1] - hacia[0][-2][1], routing.TALLO_E)
                if salida:
                    self.assertEqual(desde[0][1][0], inf[0])
                    self.assertGreaterEqual(desde[0][1][1] - inf[1], routing.TALLO_E)

        comprobar(False, False)
        e.conectar(arriba, sid)
        comprobar(True, False)
        e.conectar(sid, abajo)
        comprobar(True, True)
        e.sel = [f"{arriba}|{sid}|post"]
        self.assertTrue(e.borrar())
        comprobar(False, True)
        e.sel = [f"{abajo}|{sid}|pre"]
        self.assertTrue(e.borrar())
        comprobar(False, False)

    def test_SE1004_el_comentario_alineado_aparta_una_transicion_en_edicion(self):
        """REQ-EDT-02. El editor dibuja y selecciona la transición desplazada con sus enlaces."""
        _, e = self.vacio()
        sid = e.poner_etapa(QPointF(200, 220), inicial=True)
        tid = e.poner_transicion(QPointF(300, 220))
        e.nueva_variable("Paro", "input")
        e.poner_condicion(tid, "Paro")
        e.conectar(sid, tid)
        e.poner_comentario(sid, "Marcha continua mientras la línea avance")
        guardado = copy.deepcopy(e.ed.presentation)
        m = e.M
        su_pos = dg.posiciones(m)[tid]
        r = dict(dg.rects_comentarios(m))[sid]
        condicion = next(t for t in m["transitions"] if t["id"] == tid)
        self.assertEqual(r.center().y(), 220)
        self.assertEqual(r.left(), 200 + routing.H + 10)
        self.assertGreater(su_pos[0], 300)
        self.assertGreaterEqual(su_pos[0] - dg.TB, r.right())
        self.assertEqual(dg.elemento_en(m, QPointF(*su_pos)), tid)
        ruta = next(p["pts"] for p in dg.enlaces(m) if p["tid"] == tid)
        self.assertEqual(ruta[-1], su_pos)
        self.assertFalse(any(cruza_rect(a, b, r.getRect()) for a, b in zip(ruta, ruta[1:])))
        escena = QGraphicsScene()
        dg.dibujar(escena, m, {})
        textos = [it for it in escena.items() if isinstance(it, QGraphicsTextItem)]
        nota = next(it for it in textos if it.toPlainText().startswith("“"))
        receptividad = next(it for it in textos if it.toPlainText() == condicion["cond"][0]["t"])
        self.assertAlmostEqual(nota.sceneBoundingRect().center().y(), 220, delta=1)
        self.assertGreater(receptividad.sceneBoundingRect().left(), nota.sceneBoundingRect().right())
        self.assertEqual(e.ed.presentation, guardado)
        e.poner_comentario(sid, "")
        self.assertEqual(dg.posiciones(e.M)[tid], (300, 220))

    @unittest.skipUnless(QJS, "requiere PySide6 con QtQml")
    def test_SE1005_la_web_aparta_la_rama_y_conserva_el_comentario_centrado(self):
        """REQ-EDT-02. La web conserva altura y rehace la trayectoria hasta el trazo desplazado."""
        m = {
            "steps": [{"id": "s", "label": "2", "x": 100, "y": 220, "actions": [],
                       "comment": "Marcha continua mientras la línea avance"}],
            "transitions": [{"id": "t", "label": "t3", "x": 200, "y": 220, "pre": ["s"], "post": [],
                             "showLabel": False, "cond": [{"t": "Seta emergencia"}]}],
        }
        m["links"] = routing.enlaces(m)
        copia = copy.deepcopy(m)
        arbol = dibujar_con_js(m, {}, dependencias=False)
        nota, caja, trazo = (caja_svg(arbol, c) for c in ("comentario", "outer", "bar"))
        ancho_nota = max(len(s) for s in ("“Marcha continua", "mientras la línea", "avance”")) * 8
        self.assertEqual(nota["y"], caja["y"] + routing.H)
        self.assertEqual(nota["x"], caja["x"] + 2 * routing.H + 10)
        self.assertGreaterEqual(trazo["x1"], nota["x"] + ancho_nota)
        centro = ((trazo["x1"] + trazo["x2"]) / 2, trazo["y1"])
        ruta = next(p for p in puntos_svg(arbol) if p[0] == (200, 220 + routing.H))
        self.assertEqual(ruta[-1], centro)
        self.assertTrue(all(a[0] == b[0] or a[1] == b[1] for a, b in zip(ruta, ruta[1:])))
        alto = 3 * 14
        rect = (nota["x"], nota["y"] - alto / 2, ancho_nota, alto)
        self.assertFalse(any(cruza_rect(a, b, rect) for a, b in zip(ruta, ruta[1:])))
        self.assertEqual(m, copia)

    @unittest.skipUnless(QJS, "requiere PySide6 con QtQml")
    def test_SE1006_aparta_una_receptividad_que_llega_desde_la_izquierda(self):
        """REQ-EDT-02. La etapa conserva su posición aunque la transición estuviera a su izquierda."""
        m = {
            "steps": [{"id": "s", "label": "2", "x": 100, "y": 220, "actions": [], "comment": "Nota de etapa"}],
            "transitions": [{"id": "t", "label": "t1", "x": 20, "y": 220, "pre": [], "post": [],
                             "showLabel": False, "cond": [{"t": "Marcha · Paro · Seta emergencia · Rearme"}]}],
            "links": [],
        }
        vista = dg.vista_con_comentarios(m)
        self.assertEqual(dg.posiciones(vista)["s"], (200, 220))
        self.assertGreater(dg.posiciones(vista)["t"][0], 200 + routing.H)
        web = dibujar_con_js(m, {}, dependencias=False)
        self.assertEqual(caja_svg(web, "outer")["x"], 200 - routing.H)
        self.assertGreater(caja_svg(web, "bar")["x1"], 200 + routing.H)
