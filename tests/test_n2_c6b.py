"""Pruebas de conexión en el renderizado Qt y paridad web para N2-C6b."""
from __future__ import annotations

import os
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(1, str(ROOT / "tests"))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if Path("C:/Windows/Fonts").is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")

from escritorio.geometria import acciones as geo_acciones  # noqa: E402
from escritorio.geometria import seleccion as geo_seleccion  # noqa: E402
from escritorio.geometria import textos as geo_textos  # noqa: E402
from escritorio.geometria.base import H, SX, Rect  # noqa: E402

try:
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtWidgets import (
        QApplication,
        QGraphicsLineItem,
        QGraphicsPathItem,
        QGraphicsRectItem,
        QGraphicsScene,
        QGraphicsTextItem,
    )
    from escritorio import diagrama as dg
    QT = True
except ImportError:
    QT = False

try:
    from PySide6.QtQml import QJSEngine  # noqa: F401
    from test_dibujo_vista import dibujar_con_js
    QJS = QT
except ImportError:
    QJS = False


def _dibujar_modelo(M, S=None, sel=None, marcados=None, naranja=None, directo=False):
    sc = QGraphicsScene()
    if directo:
        cajas = dg.dibujar_directo(sc, M, S or {}, sel, marcados, naranja)
    else:
        cajas = dg.dibujar(sc, M, S or {}, sel, marcados, naranja)
    return sc, cajas


def _textos_escena(sc):
    return [it for it in sc.items() if isinstance(it, QGraphicsTextItem)]


def _buscar_texto(sc, contenido):
    return next(it for it in _textos_escena(sc) if it.toPlainText() == contenido)


def _rectangulos_escena(sc):
    return [it for it in sc.items() if isinstance(it, QGraphicsRectItem)]


def _recorrer_nodos_js(nodo):
    yield nodo
    for hijo in nodo.get("hijos", []):
        yield from _recorrer_nodos_js(hijo)


@unittest.skipUnless(QT, "requiere PySide6")
class ConexionDibujoQtN2C6b(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_E08_comentarios_en_escena_no_pisan_acciones_ni_entre_si(self):
        """E08 / DM-02: en `dibujar` y `dibujar_directo`, los comentarios se resuelven sin solapes."""
        comentario = "Línea 1 larga\nLínea 2 larga\nLínea 3 larga\nLínea 4"
        accion_corta = {"id": "a1", "kind": "continuous", "text": [{"t": "motor"}]}
        accion_larga = {
            "id": "a2",
            "kind": "continuous",
            "text": [{"t": "cinta_transportadora_entrada_principal"}],
            "cond": [{"t": "marcha · paro · (cinta + aux) · motor · (luz + marcha)"}],
        }
        M = {
            "steps": [
                {"id": "s0", "label": "0", "initial": True, "kind": "normal", "x": 100, "y": 60, "actions": []},
                {
                    "id": "s1",
                    "label": "1",
                    "initial": False,
                    "kind": "normal",
                    "x": 100,
                    "y": 220,
                    "actions": [accion_corta, accion_larga],
                    "comment": comentario,
                },
            ],
            "transitions": [
                {
                    "id": "t1",
                    "label": "t1",
                    "pre": ["s0"],
                    "post": ["s1"],
                    "x": 100,
                    "y": 140,
                    "cond": [{"t": "marcha · paro · cinta_transportadora_entrada_principal · (aux + luz)"}],
                    "comment": comentario,
                },
            ],
            "links": [],
        }
        esperado = geo_textos.posiciones_comentarios(M, dg._Pintor.ancho, dg.medida_comentario)
        for directo in (False, True):
            sc, cajas = _dibujar_modelo(M, directo=directo)
            coms = [it for it in _textos_escena(sc) if it.toPlainText().startswith("“")]
            self.assertEqual(len(coms), 2)
            r0 = coms[0].sceneBoundingRect()
            r1 = coms[1].sceneBoundingRect()
            self.assertFalse(r0.intersects(r1), f"comentarios solapados: {r0} vs {r1}")
            cond_item = _buscar_texto(sc, accion_larga["cond"][0]["t"])
            r_cond = cond_item.sceneBoundingRect()
            for r_com in (r0, r1):
                self.assertFalse(r_com.intersects(r_cond), f"comentario {r_com} pisa condición {r_cond}")
                for c in cajas:
                    self.assertFalse(r_com.intersects(QRectF(*c["rect"])))
            xs = sorted(round(it.pos().x(), 3) for it in coms)
            self.assertEqual(xs, sorted(round(v[0], 3) for v in esperado.values()))

    def test_E08_comentario_transicion_con_temporizador_y_sin_choques(self):
        """E08: sin choques conserva su sitio; con temporizador respeta el extremo derecho de la cápsula."""
        M = {
            "steps": [
                {"id": "s0", "label": "0", "initial": True, "kind": "normal", "x": 100, "y": 60, "actions": []},
                {"id": "s1", "label": "1", "initial": False, "kind": "normal", "x": 100, "y": 220, "actions": []},
            ],
            "transitions": [
                {
                    "id": "t1",
                    "label": "t1",
                    "pre": ["s0"],
                    "post": ["s1"],
                    "x": 100,
                    "y": 140,
                    "cond": [{"t": "3s"}, {"t": "/X0"}],
                    "conditionRef": "e1",
                    "comment": "espera breve",
                },
            ],
            "links": [],
        }
        sc_sin, _ = _dibujar_modelo(M)
        com_sin = next(it for it in _textos_escena(sc_sin) if it.toPlainText().startswith("“"))
        w_cond = dg._Pintor.ancho(M["transitions"][0]["cond"], 14)
        exp_x, exp_yc = geo_textos.pos_comentario_t(M["transitions"][0], 100 + SX, 140, w_cond)
        self.assertAlmostEqual(com_sin.pos().x(), exp_x, delta=0.5)
        self.assertAlmostEqual(com_sin.sceneBoundingRect().center().y(), exp_yc, delta=1.5)

        S = {
            "temporal": {
                "tmr1": {
                    "expr": "e1",
                    "token": "3s",
                    "nth": 0,
                    "shown": "1,25 s",
                    "estado": "contando",
                    "off": False,
                },
            },
        }
        sc_con, _ = _dibujar_modelo(M, S=S)
        com_con = next(it for it in _textos_escena(sc_con) if it.toPlainText().startswith("“"))
        pill = next(
            it for it in sc_con.items()
            if isinstance(it, (QGraphicsRectItem, QGraphicsPathItem))
            and it.brush().style() != Qt.BrushStyle.NoBrush
            and it.brush().color().name() == dg.COL["timer_bg"]
        )
        self.assertGreaterEqual(com_con.sceneBoundingRect().left(), pill.sceneBoundingRect().right() + 7.5)

    def test_E24_seleccion_transicion_vertical_horizontal_y_repetida_en_escena(self):
        """E24 / PC-07: selección, tiradores 6×6, parpadeo y repetidas abarcan textos sin pisarlos."""
        t_vert = {
            "id": "t1",
            "label": "t1",
            "pre": ["s0"],
            "post": ["s1"],
            "x": 100,
            "y": 140,
            "showLabel": True,
            "cond": [{"t": "marcha · paro"}],
        }
        t_horiz = {
            "id": "t2",
            "label": "t1",
            "pre": [],
            "post": [],
            "orient": "derecha",
            "x": 360,
            "y": 140,
            "showLabel": True,
            "cond": [{"t": "rearme · ok"}],
        }
        M = {
            "steps": [
                {"id": "s0", "label": "0", "initial": True, "kind": "normal", "x": 100, "y": 60, "actions": []},
                {"id": "s1", "label": "1", "initial": False, "kind": "normal", "x": 100, "y": 220, "actions": []},
            ],
            "transitions": [t_vert, t_horiz],
            "links": [],
        }
        sc, _ = _dibujar_modelo(M, sel={"t1", "t2"}, naranja={"t1"})
        rects_accent_dash = [
            r for r in _rectangulos_escena(sc)
            if r.pen().color().name() == dg.COL["accent"] and r.pen().style() == Qt.PenStyle.CustomDashLine
        ]
        handles = [
            r for r in _rectangulos_escena(sc)
            if r.pen().color().name() == dg.COL["accent"]
            and r.rect().width() == 6
            and r.rect().height() == 6
        ]
        rects_glow = [
            r for r in _rectangulos_escena(sc)
            if r.pen().color().name() == dg.COL["glow"]
        ]
        self.assertEqual(len(rects_accent_dash), 2)
        self.assertEqual(len(handles), 8)
        self.assertEqual(len(rects_glow), 3)  # 2 rep_trans + 1 parpadeo t1

        for t in (t_vert, t_horiz):
            exp = geo_seleccion.rect_seleccion_transicion(t, t["x"] + SX, t["y"], dg._Pintor.ancho)
            exp_q = QRectF(exp.x, exp.y, exp.w, exp.h)
            self.assertTrue(any(r.rect() == exp_q for r in rects_accent_dash), f"falta selección {exp_q}")
            self.assertTrue(
                any(r.rect() == exp_q and r.pen().style() == Qt.PenStyle.CustomDashLine for r in rects_glow),
                f"falta marco repetida {exp_q}",
            )
            for cx, cy in (
                (exp.left(), exp.top()),
                (exp.right(), exp.top()),
                (exp.left(), exp.bottom()),
                (exp.right(), exp.bottom()),
            ):
                self.assertTrue(any(h.rect() == QRectF(cx - 3, cy - 3, 6, 6) for h in handles))

        exp_parp = geo_seleccion.rect_seleccion_transicion(
            t_vert, t_vert["x"] + SX, t_vert["y"], dg._Pintor.ancho
        ).adjusted(-3, -3, 3, 3)
        self.assertTrue(
            any(r.rect() == QRectF(exp_parp.x, exp_parp.y, exp_parp.w, exp_parp.h) for r in rects_glow)
        )

        textos_t = [it.sceneBoundingRect() for it in _textos_escena(sc) if it.toPlainText() in (
            "(t1)", "marcha · paro", "rearme · ok"
        )]
        for h in handles:
            for rt in textos_t:
                self.assertFalse(h.sceneBoundingRect().intersects(rt))

    def test_E24_marca_y_seleccion_acciones_en_escena(self):
        """E24 / MP-09 / PC-07: `cajas[i]['marca']` y la selección `accion:<id>` abarcan la marca con +3 px."""
        acts = [
            {"id": "a0", "kind": "continuous", "text": [{"t": "motor"}]},
            {"id": "a1", "kind": "continuous", "text": [{"t": "luz"}], "cond": [{"t": "marcha"}]},
            {"id": "a2", "kind": "stored", "text": [{"t": "aux := 1"}], "trigger": "activation"},
            {"id": "a3", "kind": "stored", "text": [{"t": "aux := 0"}], "trigger": "deactivation"},
            {"id": "a4", "kind": "stored", "text": [{"t": "cnt := 1"}], "trigger": "event", "event": [{"t": "↑pulso"}]},
        ]
        M = {
            "steps": [{
                "id": "s0",
                "label": "0",
                "initial": True,
                "kind": "normal",
                "x": 100,
                "y": 120,
                "actions": acts,
            }],
            "transitions": [],
            "links": [],
        }
        sel = {f"accion:{a['id']}" for a in acts}
        sc, cajas = _dibujar_modelo(M, sel=sel)
        sel_rects = [
            r.rect() for r in _rectangulos_escena(sc)
            if r.pen().color().name() == dg.COL["accent"] and r.pen().style() == Qt.PenStyle.CustomDashLine
        ]
        self.assertEqual(len(cajas), len(acts))
        self.assertEqual(len(sel_rects), len(acts))
        for a, c in zip(acts, cajas):
            ax, top, w, _ = c["rect"]
            cy = top + H
            marca_esp = geo_acciones.rect_marca_accion(ax, cy, a, dg._Pintor.ancho)
            self.assertEqual(c["marca"], tuple(marca_esp) if marca_esp is not None else None)
            sel_esp = geo_acciones.rect_seleccion_accion(ax, cy, w, a, dg._Pintor.ancho)
            self.assertIn(QRectF(sel_esp.x, sel_esp.y, sel_esp.w, sel_esp.h), sel_rects)

    def test_E24_linea_base_comun_y_bandera_evento_en_qt_y_js(self):
        """E24 / MP-10 / PC-34: condición y evento comparten línea base y altura de bandera en Qt y JS."""
        acts = [
            {"id": "a1", "kind": "continuous", "text": [{"t": "luz"}], "cond": [{"t": "marcha"}]},
            {
                "id": "a2",
                "kind": "stored",
                "text": [{"t": "aux := 1"}],
                "trigger": "event",
                "event": [{"t": "↑marcha"}],
            },
        ]
        M = {
            "steps": [{
                "id": "s0",
                "label": "0",
                "initial": True,
                "kind": "normal",
                "x": 100,
                "y": 140,
                "actions": acts,
            }],
            "transitions": [],
            "links": [],
        }
        sc, cajas = _dibujar_modelo(M)
        t_cond = _buscar_texto(sc, "marcha")
        t_ev = _buscar_texto(sc, "↑marcha")
        self.assertAlmostEqual(t_cond.pos().y(), t_ev.pos().y(), delta=1e-6)

        ax_ev = cajas[1]["rect"][0]
        mastil_esp, bandera_esp = geo_acciones.geometria_bandera_evento(ax_ev, 140)
        lineas = [it.line() for it in sc.items() if isinstance(it, QGraphicsLineItem)]
        self.assertTrue(
            any(
                abs(l.x1() - mastil_esp[0][0]) < 1e-6
                and abs(l.y1() - mastil_esp[0][1]) < 1e-6
                and abs(l.x2() - mastil_esp[1][0]) < 1e-6
                and abs(l.y2() - mastil_esp[1][1]) < 1e-6
                for l in lineas
            )
        )
        caminos = [it.path().boundingRect() for it in sc.items() if isinstance(it, QGraphicsPathItem)]
        xs_b = [p[0] for p in bandera_esp]
        ys_b = [p[1] for p in bandera_esp]
        rect_bandera = QRectF(min(xs_b), min(ys_b), max(xs_b) - min(xs_b), max(ys_b) - min(ys_b))
        self.assertTrue(any(r == rect_bandera for r in caminos))

        if QJS:
            arbol = dibujar_con_js(M, {}, dependencias=False)
            textos_js = [
                n for n in _recorrer_nodos_js(arbol)
                if n.get("tag") == "text" and n.get("attrs", {}).get("class") == "acond"
            ]
            self.assertEqual(len(textos_js), 2)
            self.assertEqual(float(textos_js[0]["attrs"]["y"]), float(textos_js[1]["attrs"]["y"]))
            top = 140 - H
            self.assertEqual(float(textos_js[0]["attrs"]["y"]), top - geo_acciones.BASE_CALIFICADOR)
            paths_ev = [
                n["attrs"]["d"] for n in _recorrer_nodos_js(arbol)
                if n.get("tag") == "path" and n.get("attrs", {}).get("class") == "ahead"
            ]
            mx_ev = ax_ev + 12
            esperado_d = (
                f"M{mx_ev},{top - 18} L{mx_ev - 9},{top - 13} L{mx_ev},{top - 8} Z"
            )
            self.assertIn(esperado_d, paths_ev)

    @unittest.skipUnless(QJS, "requiere PySide6 con QtQml")
    def test_E08_comentarios_sin_solapes_en_dibujo_js(self):
        """E08: la web aparta la segunda etapa a la derecha y conserva la altura de los comentarios."""
        com = "Uno\nDos\nTres\nCuatro"
        M = {
            "steps": [
                {
                    "id": "s0",
                    "label": "0",
                    "initial": True,
                    "kind": "normal",
                    "x": 100,
                    "y": 60,
                    "actions": [],
                    "comment": com,
                },
                {
                    "id": "s1",
                    "label": "1",
                    "initial": False,
                    "kind": "normal",
                    "x": 100,
                    "y": 110,
                    "actions": [],
                    "comment": com,
                },
            ],
            "transitions": [],
            "links": [],
        }
        arbol = dibujar_con_js(M, {}, dependencias=False)
        coms = [
            n for n in _recorrer_nodos_js(arbol)
            if n.get("tag") == "text" and n.get("attrs", {}).get("class") == "comentario"
        ]
        self.assertEqual(len(coms), 2)
        cajas_com = []
        for n in coms:
            tspans = n.get("hijos", [])
            yc = float(n["attrs"]["y"])
            h = max(1, len(tspans)) * 14.0
            cajas_com.append(Rect(float(n["attrs"]["x"]), yc - h / 2, 8 * len("Cuatro”"), h))
        self.assertFalse(cajas_com[0].intersects(cajas_com[1]))
        cajas_etapa = [
            n["attrs"] for n in _recorrer_nodos_js(arbol)
            if n.get("tag") == "rect" and n.get("attrs", {}).get("class") == "outer"
        ]
        for nota, etapa, s in zip(cajas_com, cajas_etapa, M["steps"]):
            self.assertEqual(nota.y + nota.h / 2, s["y"])
            self.assertEqual(nota.x, etapa["x"] + 2 * H + 10)
        self.assertGreater(cajas_etapa[1]["x"], cajas_etapa[0]["x"])
        self.assertGreaterEqual(cajas_com[1].left(), cajas_com[0].right() + 5.99)

    @unittest.skipUnless(QJS, "requiere PySide6 con QtQml")
    def test_SEDI401_comentarios_web_junto_a_sus_etapas_en_dos_columnas(self):
        """REQ-EDT-02: los comentarios de Preparación quedan a la altura exacta de su propia etapa."""
        from grafcet.view import Vista, layout_from_presentation
        from tools.proyecto_referencia import construir

        editor = construir()
        layout = layout_from_presentation(editor.presentation)
        vista = Vista(editor.model["id"], "Referencia", "", lambda: (editor.model, layout),
                      {}, presentation=editor.presentation)
        arbol = dibujar_con_js(vista.model, vista.state(), dependencias=False)
        distancias = []
        for grupo in _recorrer_nodos_js(arbol):
            hijos = grupo.get("hijos", [])
            comentario = next((n for n in hijos if n.get("attrs", {}).get("class") == "comentario"), None)
            caja = next((n for n in hijos if n.get("attrs", {}).get("class") == "outer"), None)
            if comentario and caja:
                centro = caja["attrs"]["y"] + H
                distancias.append(abs(comentario["attrs"]["y"] - centro))
        self.assertEqual(len(distancias), 50)
        self.assertEqual(max(distancias), 0)

    def test_paridad_dibujar_y_dibujar_directo_con_comentarios_y_selecciones(self):
        """SESC05/06: `dibujar` y `dibujar_directo` producen exactamente la misma escena con comentarios y selección."""
        from tools.choque_escena import huella_item

        comentario = "Comentario largo\nsegunda línea"
        M = {
            "steps": [
                {
                    "id": "s0",
                    "label": "0",
                    "initial": True,
                    "kind": "normal",
                    "x": 100,
                    "y": 60,
                    "actions": [
                        {"id": "a1", "kind": "continuous", "text": [{"t": "luz"}], "cond": [{"t": "marcha"}]},
                        {
                            "id": "a2",
                            "kind": "stored",
                            "text": [{"t": "aux := 1"}],
                            "trigger": "event",
                            "event": [{"t": "↑pulso"}],
                        },
                    ],
                    "comment": comentario,
                },
                {"id": "s1", "label": "1", "initial": False, "kind": "normal", "x": 100, "y": 220, "actions": []},
            ],
            "transitions": [
                {
                    "id": "t1",
                    "label": "t1",
                    "pre": ["s0"],
                    "post": ["s1"],
                    "x": 100,
                    "y": 140,
                    "cond": [{"t": "3s"}, {"t": "/X0"}],
                    "conditionRef": "e1",
                    "comment": comentario,
                },
                {
                    "id": "t2",
                    "label": "t2",
                    "pre": [],
                    "post": [],
                    "orient": "derecha",
                    "x": 320,
                    "y": 140,
                    "cond": [{"t": "ok"}],
                },
            ],
            "links": [],
        }
        S = {
            "temporal": {
                "tmr1": {
                    "expr": "e1",
                    "token": "3s",
                    "nth": 0,
                    "shown": "1,00 s",
                    "estado": "contando",
                    "off": False,
                },
            },
        }
        sel = {"t1", "t2", "accion:a1", "accion:a2"}
        sc_a, cajas_a = _dibujar_modelo(M, S=S, sel=sel, naranja={"t1"}, directo=False)
        sc_b, cajas_b = _dibujar_modelo(M, S=S, sel=sel, naranja={"t1"}, directo=True)
        self.assertEqual([huella_item(i, False) for i in sc_a.items()], [huella_item(i, False) for i in sc_b.items()])
        self.assertEqual(cajas_a, cajas_b)


if __name__ == "__main__":
    unittest.main()
