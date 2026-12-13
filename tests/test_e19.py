"""Regresiones E19: vueltas compartidas (P3), flechas, acciones (P8), entrada superior (P9), orientación y P14."""
import copy
import json
import unittest

from grafcet.builder import M
from grafcet.routing import H, SX, enlaces
from test_dibujo_vista import MOCK_DOM, QJS, QT, ROOT, dibujar_con_js, dibujo, vista
from test_editor_cadenas import BaseQt

if QT:
    from PySide6.QtCore import QPointF
    from PySide6.QtWidgets import QGraphicsPathItem
    from escritorio import diagrama as dg
    from escritorio.geometria import acciones as geo_acciones, seleccion as geo_seleccion, textos as geo_textos
    from escritorio.geometria.base import Rect
if QJS:
    from PySide6.QtQml import QJSEngine


def _tramo_corta_rect(a, b, rect):
    x0, y0, x1, y1 = rect
    if a[0] == b[0]:
        return x0 < a[0] < x1 and max(min(a[1], b[1]), y0) < min(max(a[1], b[1]), y1)
    if a[1] == b[1]:
        return y0 < a[1] < y1 and max(min(a[0], b[0]), x0) < min(max(a[0], b[0]), x1)
    return False


def _cruces_propios(pts_a, pts_b):
    cruces = []
    for a, b in zip(pts_a, pts_a[1:]):
        for c, d in zip(pts_b, pts_b[1:]):
            if (a[0] == b[0]) == (c[0] == d[0]):
                continue
            v1, v2, h1, h2 = (a, b, c, d) if a[0] == b[0] else (c, d, a, b)
            x, y = v1[0], h1[1]
            if min(v1[1], v2[1]) < y < max(v1[1], v2[1]) and min(h1[0], h2[0]) < x < max(h1[0], h2[0]):
                cruces.append((x, y))
    return cruces


def _nodos_svg(arbol):
    yield arbol
    for hijo in arbol.get("hijos", []):
        yield from _nodos_svg(hijo)


def _caminos_svg(arbol):
    return [n["attrs"] for n in _nodos_svg(arbol) if n.get("tag") == "path"]


class E19Recorridos(unittest.TestCase):
    def test_P3_dos_vueltas_a_E3_comparten_carril_en_T_y_una_sola_flecha(self):
        m = M().var("a").var("b").var("c").var("d").var("e").var("f").var("r")
        for s in ("0", "1", "2", "3", "4", "5", "6"):
            m.step(s, s == "0")
        m.trans("t1", ["0"], ["1"], "a").trans("t2", ["1"], ["2"], "b").trans("t3", ["2"], ["3"], "c")
        m.trans("t4", ["3"], ["4"], "d").trans("t5", ["4"], ["5"], "e").trans("t6", ["5"], ["6"], "f")
        m.trans("t7", ["6"], ["3"], "r").trans("t8", ["4"], ["3"], "NOT e")
        lay = {
            "0": (220, 60), "t1": (220, 120), "1": (220, 180), "t2": (220, 240),
            "2": (220, 300), "t3": (220, 360), "3": (220, 420), "t4": (220, 480),
            "4": (220, 540), "t5": (220, 600), "5": (220, 660), "t6": (220, 720),
            "6": (220, 780), "t7": (220, 840), "t8": (120, 600),
        }
        v = vista(m, lay)
        rutas = {e["id"]: e for e in v.model["links"]}
        larga = rutas["t7|3|post"]
        corta = rutas["t8|3|post"]
        # Ambas suben por el mismo carril exterior a la izquierda y se unen en T sin cruces.
        self.assertEqual(larga["pts"][2][0], corta["pts"][2][0])
        self.assertLess(larga["pts"][2][0], 120 + SX)
        self.assertEqual(larga["pts"][-2], corta["pts"][-2])
        self.assertEqual(_cruces_propios(larga["pts"], corta["pts"]), [])
        # P17: cada vuelta lleva su flecha en su tramo propio horizontal antes de unirse; ninguna en el tramo común.
        self.assertEqual(len(larga["arrows"]), 1)
        self.assertEqual(len(corta["arrows"]), 1)
        self.assertEqual(larga["arrows"][0]["segment"], 1)
        self.assertEqual(corta["arrows"][0]["segment"], 1)
        self.assertIn("t8|3|post", larga.get("compartidoCon", []))
        self.assertIn("t7|3|post", corta.get("compartidoCon", []))
        # Si el usuario arrastra una flecha al carril común, se respeta.
        modelo_manual = copy.deepcopy(v.model)
        modelo_manual["linkStyles"] = {"t7|3|post": {"arrows": {"flow": {"segment": 2, "ratio": 0.4}}}}
        larga_man = next(e for e in enlaces(modelo_manual) if e["id"] == "t7|3|post")
        self.assertEqual(larga_man["arrows"][0]["segment"], 2)
        self.assertAlmostEqual(larga_man["arrows"][0]["ratio"], 0.4, delta=1e-6)

    def test_P17_tres_vueltas_a_E0_flecha_en_tramo_propio_y_ninguna_en_comun(self):
        """Caso de P17_flechas_bien.png: vueltas desde salida de E1 (horizontal), E2 y E6 hacia E0."""
        m = M().var("a").var("b").var("c").var("d").var("e").var("r2").var("r6")
        for s in ("0", "1", "2", "3", "6"):
            m.step(s, s == "0")
        m.trans("t1", ["0"], ["1"], "a")
        m.trans("t_e1", ["1"], ["0"], "active(`0`) AND active(`1`) AND active(`2`)")
        m.trans("t2", ["1"], ["2"], "b").trans("t3", ["1"], ["3"], "c")
        m.trans("t_e2", ["2"], ["0"], "r2")
        m.trans("t36", ["3"], ["6"], "d").trans("t_e6", ["6"], ["0"], "r6")
        lay = {
            "0": (260, 60), "t1": (260, 120), "1": (260, 180),
            "t_e1": (120, 220), "t2": (260, 260), "t3": (380, 260),
            "2": (260, 320), "3": (380, 320), "t_e2": (260, 380),
            "t36": (340, 420), "6": (260, 480), "t_e6": (260, 540),
        }
        v = vista(m, lay, orientations={"t_e1": "izquierda"})
        rutas = {e["id"]: e for e in v.model["links"]}
        v1 = rutas["t_e1|0|post"]
        v2 = rutas["t_e2|0|post"]
        v6 = rutas["t_e6|0|post"]
        # Las tres comparten el mismo carril vertical a la izquierda.
        x_carril = v1["pts"][1][0]
        self.assertEqual(v2["pts"][2][0], x_carril)
        self.assertEqual(v6["pts"][2][0], x_carril)
        # Cada vuelta tiene exactamente 1 flecha en su tramo horizontal propio apuntando hacia el carril (izquierda).
        for e, seg_esp in ((v1, 0), (v2, 1), (v6, 1)):
            self.assertEqual(len(e["arrows"]), 1)
            f = e["arrows"][0]
            self.assertEqual(f["segment"], seg_esp)
            # La punta de la flecha apunta hacia la izquierda (hacia el carril común) y no está en x_carril.
            punta, base1, base2 = f["pts"]
            self.assertLess(punta[0], base1[0])
            self.assertGreater(f["pos"][0], x_carril)
        # Ninguna flecha en el tramo vertical común en Qt ni en dibujo.js.
        if QJS:
            arbol = dibujar_con_js(v.model, {})
            flechas_web = [c for c in _caminos_svg(arbol) if "arrow" in c.get("class", "")]
            self.assertEqual(len(flechas_web), 3)
            for c in flechas_web:
                self.assertNotIn(f"M{x_carril},", c["d"])

    def test_Flecha_divergencia_vuelta_3_a_2_lleva_flecha_y_conserva_7_t3_7(self):
        m = M().var("a").var("b").var("c").var("d").var("r")
        for s in ("1", "2", "3", "4"):
            m.step(s, s == "1")
        m.trans("t1", ["1"], ["2"], "a").trans("t2", ["1"], ["3"], "b")
        m.trans("t3", ["2"], ["4"], "c").trans("t4", ["3"], ["2"], "r").trans("t5", ["4"], ["1"], "d")
        lay = {
            "1": (220, 80), "t1": (140, 160), "t2": (340, 160),
            "2": (140, 240), "3": (340, 240),
            "t3": (140, 320), "t4": (340, 320),
            "4": (140, 400), "t5": (140, 480),
        }
        v = vista(m, lay)
        rutas = {e["id"]: e for e in v.model["links"]}
        self.assertTrue(rutas["t4|2|post"]["arriba"])
        self.assertEqual(len(rutas["t4|2|post"]["arrows"]), 1)
        self.assertEqual(len(rutas["t5|1|post"]["arrows"]), 1)
        # Caso documentado 7 -> t3 -> 7: una sola flecha en el retorno largo.
        m2 = M().var("a").step("7", True).trans("t3", ["7"], ["7"], "a")
        v2 = vista(m2, {"7": (0, 0), "t3": (200, 30)})
        r2 = {e["id"]: e for e in v2.model["links"]}
        self.assertTrue(r2["t3|7|pre"]["arriba"] and r2["t3|7|post"]["arriba"])
        self.assertEqual((len(r2["t3|7|pre"]["arrows"]), len(r2["t3|7|post"]["arrows"])), (0, 1))

    def test_P8b_divergencia_vuelta_no_corta_acciones_M_y_LV_de_destino(self):
        m = M().var("a").var("b").var("c").var("d").var("r").var("M", "output").var("LV", "output")
        m.step("1", True).step("2").step("3").step("4")
        m.trans("t1", ["1"], ["2"], "a").trans("t2", ["1"], ["3"], "b")
        m.trans("t3", ["2"], ["4"], "c").trans("t4", ["3"], ["2"], "r").trans("t5", ["4"], ["1"], "d")
        m.cont("2", "M").cont("2", "LV")
        lay = {
            "1": (260, 80), "t1": (120, 160), "t2": (420, 160),
            "2": (120, 240), "3": (420, 240),
            "t3": (120, 320), "t4": (200, 320),
            "4": (120, 400), "t5": (120, 480),
        }
        v = vista(m, lay)
        vuelta = next(e for e in v.model["links"] if e["id"] == "t4|2|post")
        # Rectángulo real de la fila de acciones M y LV de la etapa 2 (en 220, 240).
        fila_acc = (220 + H, 240 - H, 220 + H + 26 + 160, 240 + H)
        for a, b in zip(vuelta["pts"], vuelta["pts"][1:]):
            self.assertFalse(_tramo_corta_rect(a, b, fila_acc), f"tramo {a}->{b} corta {fila_acc}")
        self.assertEqual(len(vuelta["arrows"]), 1)
        # Carril manual que choca con la fila se aparta lo justo.
        modelo_manual = copy.deepcopy(v.model)
        modelo_manual["linkStyles"] = {"t4|2|post": {"route": {"laneX": "230", "exitY": "344", "entryY": "202"}}}
        manual = next(e for e in enlaces(modelo_manual) if e["id"] == "t4|2|post")
        for a, b in zip(manual["pts"], manual["pts"][1:]):
            self.assertFalse(_tramo_corta_rect(a, b, fila_acc))

    def test_P9_entrada_por_arriba_sin_escalones_sobre_condicion_y_flecha(self):
        m = M().var("S1").var("p").var("Q1", "output").var("Q2", "output").var("CNT1", "internal", "int")
        m.step("0", True).step("1")
        m.trans("t1", ["0"], ["1"], "p").trans("t2", ["1"], ["0"], "NOT p")
        m.cont("0", "Q1", "S1").cont("0", "Q2", "NOT S1").stored("0", "CNT1", "activation", "CNT1 + 1")
        lay = {"0": (120, 120), "t1": (120, 220), "1": (120, 320), "t2": (460, 400)}
        v = vista(m, lay)
        vuelta = next(e for e in v.model["links"] if e["id"] == "t2|0|post")
        pts = vuelta["pts"]
        self.assertEqual(len(pts), 6)
        # Tramo pegado a la etapa: vertical directo desde (220, 98) hasta la altura libre, y horizontal de un tirón.
        self.assertEqual(pts[-1], (120 + SX, 120 - H))
        self.assertEqual(pts[-2][0], pts[-1][0])
        self.assertLessEqual(pts[-2][1], 120 - H - 20 - 8)
        self.assertEqual(pts[-3][1], pts[-2][1])
        # 3c: el carril queda pegado a la fila de acciones (distancia acotada; no salta lejos a x≈834).
        x_carril = pts[2][0]
        self.assertGreater(x_carril, 576)
        self.assertLessEqual(x_carril - 576, 80)


@unittest.skipUnless(QT, "requiere PySide6")
class E19EditorYParidad(BaseQt):
    def test_P3b_dos_vueltas_a_E0_mismo_lado_en_T_sin_escalones_y_manual_intacta(self):
        _, e = self.vacio()
        s0 = e.ed.add_step("g", "0", True, at=(220, 80))
        s1 = e.ed.add_step("g", "1", at=(220, 200))
        s2 = e.ed.add_step("g", "2", at=(220, 320))
        s3 = e.ed.add_step("g", "3", at=(220, 440))
        e.ed.add_transition("g", "", [s0], [s1], at=(220, 140))
        e.ed.add_transition("g", "", [s1], [s2], at=(220, 260))
        e.ed.add_transition("g", "", [s2], [s3], at=(220, 380))
        t_fin, _ = e.ed.add_transition("g", "", [s3], [s0], at=(220, 500))
        e.cambia()
        antes = next(r for r in dg.enlaces(e.M) if r["id"] == f"{t_fin}|{s0}|post")
        self.assertLess(antes["pts"][2][0], 220 + SX, "la vuelta inicial va por la izquierda")
        # Al añadir la rama desde E1 a E0, la vuelta del final conserva el lado izquierdo y comparten carril.
        e.conectar(s1, s0)
        t_rama, = e.sel
        rutas = {r["id"]: r for r in dg.enlaces(e.M)}
        fin = rutas[f"{t_fin}|{s0}|post"]
        rama_post = rutas[f"{t_rama}|{s0}|post"]
        rama_pre = rutas[f"{t_rama}|{s1}|pre"]
        self.assertLess(fin["pts"][2][0], 220 + SX)
        self.assertEqual(e.orientacion_transicion(t_rama), "izquierda")
        self.assertEqual(len(rama_pre["pts"]), 3, "la rama sale en L limpia sin escalones")
        self.assertEqual(rama_post["pts"][1][0], fin["pts"][2][0], "se une en T al carril exterior")
        self.assertEqual(rama_post["pts"][-2], fin["pts"][-2])
        self.assertEqual(len(fin["arrows"]), 1)
        self.assertEqual(fin["arrows"][0]["segment"], 1)
        self.assertEqual(len(rama_post["arrows"]), 1)
        self.assertEqual(rama_post["arrows"][0]["segment"], 0)
        self.assertEqual(_cruces_propios(fin["pts"], rama_post["pts"]), [])
        # Si la vuelta final era manual, no se toca al añadir otra.
        e.deshacer()
        e.ed.set_link_style(f"{t_fin}|{s0}|post", {"route": {"laneX": "50", "exitY": "524", "entryY": "42"}})
        e.cambia()
        e.conectar(s1, s0)
        fin_manual = next(r for r in dg.enlaces(e.M) if r["id"] == f"{t_fin}|{s0}|post")
        self.assertEqual(fin_manual["pts"][2][0], 50 + SX)

    def test_P8a_dos_acciones_en_fila_con_borrador_evento_y_recalculo(self):
        _, e = self.vacio()
        vb = e.ed.add_variable("B", "output", {"kind": "bool"})
        s5 = e.ed.add_step("g", "5", True, at=(160, 100))
        s6 = e.ed.add_step("g", "6", at=(160, 240))
        e.ed.add_transition("g", "true", [s5], [s6], at=(160, 170))
        t_v, _ = e.ed.add_transition("g", "true", [s6], [s5], at=(240, 320))
        e.ed.add_continuous_action(s6, vb)
        e.cambia()
        x_una = next(r for r in dg.enlaces(e.M) if r["id"] == f"{t_v}|{s5}|post")["pts"][2][0]
        did = e.ed.add_draft_action((160, 240), {"etapa": s6, "tipo": "evento"})
        e.cambia()
        vuelta = next(r for r in dg.enlaces(e.M) if r["id"] == f"{t_v}|{s5}|post")
        self.assertGreater(vuelta["pts"][2][0], x_una)
        cajas_acc = geo_acciones.geometria_acciones(
            160 + SX, 240, geo_acciones.acciones_etapa(e.M, next(s for s in e.M["steps"] if s["id"] == s6)),
            "fila", medir=dg._Pintor.ancho,
        )[0]
        borde_der = max(ax + w for _, ax, _, w in cajas_acc)
        fila = (160 + SX + H, 240 - H - 24, borde_der, 240 + H)
        for a, b in zip(vuelta["pts"], vuelta["pts"][1:]):
            self.assertFalse(_tramo_corta_rect(a, b, fila))
        # Al quitar la segunda acción, vuelve a recalcularse y se acerca.
        e.ed.delete_draft_actions([did])
        e.cambia()
        x_quitada = next(r for r in dg.enlaces(e.M) if r["id"] == f"{t_v}|{s5}|post")["pts"][2][0]
        self.assertEqual(x_quitada, x_una)

    def test_orientacion_punto5_crear_mover_editar_y_sin_hueco(self):
        # (a) Crear vuelta lateral donde vertical daría más quiebros -> horizontal; al moverla debajo -> vertical.
        _, e = self.vacio()
        s0 = e.ed.add_step("g", "0", True, at=(220, 80))
        s1 = e.ed.add_step("g", "1", at=(220, 200))
        e.ed.add_transition("g", "false", [s0], [s1], at=(220, 140))
        e.ed.add_transition("g", "false", [s1], at=(220, 260))
        e.cambia()
        e.conectar(s1, s0)
        t_h, = e.sel
        self.assertEqual(e.orientacion_transicion(t_h), "izquierda")
        # Mover la transición directamente debajo de s1 (quitando el obstáculo) -> vuelve a vertical.
        e.ed.move(t_h, 220, 320)
        e._ajustar_orientacion_tras_mover({t_h})
        self.assertEqual(e.orientacion_transicion(t_h), "abajo")
        # (b) Igualdad o menos quiebros en vertical (P7 debajo de origen) -> vertical.
        _, e2 = self.vacio()
        a = e2.ed.add_step("g", "4", True, at=(220, 320))
        b = e2.ed.add_step("g", "1", at=(220, 80))
        e2.cambia()
        e2.conectar(a, b)
        t_v, = e2.sel
        self.assertEqual(e2.orientacion_transicion(t_v), "abajo")
        # (c) Escribir receptividad larga en una transición vertical de una vuelta -> NO gira.
        _, e3 = self.vacio()
        s_a = e3.ed.add_step("g", "1", True, at=(300, 80))
        s_b = e3.ed.add_step("g", "4", at=(300, 240))
        e3.ed.add_transition("g", "false", [s_a], [s_b], at=(300, 160))
        t_l, _ = e3.ed.add_transition("g", "false", [s_b], [s_a], at=(200, 240))
        e3.cambia()
        e3.poner_condicion(t_l, " AND ".join(["true"] * 6))
        self.assertEqual(e3.orientacion_transicion(t_l), "abajo")
        self.assertLess(e3.layout()[t_l][0], 200)
        # (d) El bloqueo no admite un corte válido: la fórmula se conserva y no gira.
        from escritorio.edicion.constantes import MSG_SOLAPE

        e3.ed.add_annotation("text", (-1500, -600), text="Bloqueo", width=4000, height=1600)
        e3.cambia()
        antes = self.estado(e3)
        n = len(e3.ed.undo_stack)
        e3.poner_condicion(t_l, " AND ".join(["true"] * 12))
        self.assertEqual(self.estado(e3), antes)
        self.assertEqual(e3.orientacion_transicion(t_l), "abajo")
        self.assertEqual(len(e3.ed.undo_stack), n)
        self.assertEqual(e3.mensaje, MSG_SOLAPE)

    def test_P14_recuadro_seleccion_centrado_y_clic_coherente(self):
        _, e = self.vacio()
        s0 = e.ed.add_step("g", "0", True, at=(160, 80))
        s1 = e.ed.add_step("g", "1", at=(160, 220))
        t1, _ = e.ed.add_transition("g", "", [s0], [s1], at=(160, 150))
        e.ed.set_label_visible(t1, False)
        e.cambia()
        tr = next(x for x in e.M["transitions"] if x["id"] == t1)
        tx, ty = dg.posiciones(e.M)[t1]
        etq, cond = geo_textos.rects_textos_t(tr, tx, ty, dg._Pintor.ancho)
        self.assertIsNone(etq)
        self.assertIsNone(cond)
        r = geo_seleccion.rect_seleccion_transicion(tr, tx, ty, dg._Pintor.ancho)
        self.assertAlmostEqual((r.left() + r.right()) / 2, tx, delta=0.01)
        self.assertAlmostEqual((r.top() + r.bottom()) / 2, ty, delta=0.01)
        # Clic en la barra selecciona; clic en el hueco vacío a la derecha no selecciona la transición.
        self.assertEqual(dg.elemento_en(e.M, QPointF(tx, ty)), t1)
        self.assertIsNone(dg.elemento_en(e.M, QPointF(tx + 18, ty)))
        # Al poner receptividad, el recuadro la incluye sin reservar hueco vacío a la izquierda.
        e.poner_condicion(t1, "true")
        tr_txt = next(x for x in e.M["transitions"] if x["id"] == t1)
        r_txt = geo_seleccion.rect_seleccion_transicion(tr_txt, tx, ty, dg._Pintor.ancho)
        self.assertAlmostEqual(r_txt.left(), tx - dg.TB - geo_seleccion.MARGEN_SELECCION_TEXTO, delta=0.01)
        self.assertGreater(r_txt.right(), tx + dg.TB + 8)
        # También para transición horizontal sin texto.
        e.ed.set_condition(t1, "")
        e.ed.set_transition_orientation(t1, "izquierda")
        e.cambia()
        tr_h = next(x for x in e.M["transitions"] if x["id"] == t1)
        r_h = geo_seleccion.rect_seleccion_transicion(tr_h, tx, ty, dg._Pintor.ancho)
        self.assertAlmostEqual((r_h.left() + r_h.right()) / 2, tx, delta=0.01)
        self.assertAlmostEqual((r_h.top() + r_h.bottom()) / 2, ty, delta=0.01)
        # Acción continua con condición vacía tampoco reserva marca fantasma.
        r_acc = geo_acciones.rect_seleccion_accion(
            200, 100, 80, {"kind": "continuous", "text": [{"t": "M"}], "cond": [{"t": ""}]}, dg._Pintor.ancho,
        )
        self.assertEqual(r_acc, Rect(197, 100 - H - 3, 86, 2 * H + 6))

    def test_P3_coloreado_activo_en_simulacion_y_paridad_web(self):
        m = M().var("a").var("r1").var("r2")
        m.step("0", True).step("1").step("2")
        m.trans("t1", ["0"], ["1"], "a").trans("t2", ["1"], ["2"], "NOT r1")
        m.trans("t_corta", ["1"], ["0"], "r1").trans("t_larga", ["2"], ["0"], "r2")
        lay = {
            "0": (220, 60), "t1": (220, 120), "1": (220, 180), "t2": (220, 240),
            "2": (220, 300), "t_larga": (220, 360), "t_corta": (120, 240),
        }
        v = vista(m, lay)
        # Avanzar a etapa 1 y poner r1=True pero SIN disparar aún (construyendo estado con t_corta validada+receptiva).
        v.act("fijar", {"cambios": {"a": True}})
        st = copy.deepcopy(v.state())
        st["transitions"]["t_corta"] = {"validated": True, "receptivity": True, "fireable": True, "forced": False}
        st["transitions"]["t_larga"] = {"validated": False, "receptivity": False, "fireable": False, "forced": False}
        roles = dg._colores_elementos(v.model, st)
        por_id = {e["id"]: e for e in v.model["links"]}
        self.assertEqual(dg._color_enlace(v.model, roles, por_id["t_corta|0|post"]), "active")
        self.assertEqual(dg._color_enlace(v.model, roles, por_id["t_larga|0|post"]), "text")
        sc, _ = dibujo(v, st)
        flechas_activas = [
            it for it in sc.items()
            if isinstance(it, QGraphicsPathItem) and it.zValue() == dg.Z_LINK + 0.1
            and it.brush().color().name() == dg.COL["active"].lower()
        ]
        flechas_inactivas = [
            it for it in sc.items()
            if isinstance(it, QGraphicsPathItem) and it.zValue() == dg.Z_LINK + 0.1
            and it.brush().color().name() == dg.COL["text"].lower()
        ]
        self.assertEqual(len(flechas_activas), 1, "la flecha propia de la vuelta activa se colorea activa")
        self.assertEqual(len(flechas_inactivas), 1, "la flecha propia de la vuelta inactiva sigue inactiva")
        if QJS:
            arbol = dibujar_con_js(v.model, st)
            caminos = _caminos_svg(arbol)
            flechas_web = [c for c in caminos if "arrow" in c.get("class", "")]
            self.assertEqual(len([c for c in flechas_web if "active" in c["class"]]), 1)
            self.assertEqual(len([c for c in flechas_web if "active" not in c["class"]]), 1)
            # En el SVG, el enlace activo se pinta después del inactivo para mandar en el tramo común.
            enlaces_web = [c for c in caminos if c.get("class", "").startswith("link ")]
            idx_act = [i for i, c in enumerate(enlaces_web) if "active" in c["class"]]
            idx_inact = [i for i, c in enumerate(enlaces_web) if c["class"].strip() == "link"]
            self.assertGreater(min(idx_act), max(idx_inact))
            # Paridad exacta de los recorridos compartidos con QJSEngine.
            eng = QJSEngine()
            js = (ROOT / "tools/dibujo.js").read_text(encoding="utf-8").replace(
                "{x, y, ...attrs}", "Object.assign({x, y}, attrs)"
            )
            self.assertFalse(eng.evaluate(MOCK_DOM + js).isError())
            eng.evaluate("var M=" + json.dumps(v.model) + ";")
            web_pts = json.loads(eng.evaluate(
                "JSON.stringify(M.links.map(e=>[e.id, e.pts]))"
            ).toString())
            self.assertEqual(web_pts, [[e["id"], [list(p) for p in e["pts"]]] for e in v.model["links"]])

    def test_P16_comentario_transicion_horizontal_misma_altura_y_abre_hueco(self):
        """P16: comentario siempre a la altura de la receptividad; la transición horizontal se aparta si hay hueco."""
        _, e = self.vacio()
        s0 = e.ed.add_step("g", "0", True, at=(280, 60))
        s1 = e.ed.add_step("g", "1", at=(280, 180))
        s2 = e.ed.add_step("g", "2", at=(280, 300))
        e.ed.add_transition("g", "", [s0], [s1], at=(280, 120))
        e.ed.add_transition("g", "", [s1], [s2], at=(280, 240))
        e.ed.add_transition("g", "", [s2], [s0], at=(280, 360))
        e.cambia()
        e.conectar(s1, s0)
        t_h, = e.sel
        self.assertEqual(e.orientacion_transicion(t_h), "izquierda")
        e.poner_condicion(t_h, "X0 AND X1 AND X2")
        x_antes, y_antes = e.layout()[t_h]
        n_undo = len(e.ed.undo_stack)
        e.poner_comentario(t_h, "pruebo a comentar a ver si peta")
        x_desp, y_desp = e.layout()[t_h]
        # Se aparta hacia la izquierda a lo largo de su tramo horizontal, sin escalones y en un solo Deshacer.
        self.assertLess(x_desp, x_antes)
        self.assertEqual(y_desp, y_antes)
        self.assertEqual(e.orientacion_transicion(t_h), "izquierda")
        self.assertEqual(len(e.ed.undo_stack), n_undo + 1)
        self.assertEqual(e.mensaje, "")
        rutas = {r["id"]: r for r in dg.enlaces(e.M)}
        self.assertEqual(len(rutas[f"{t_h}|{s1}|pre"]["pts"]), 3)
        self.assertEqual(len(rutas[f"{t_h}|{s0}|post"]["pts"]), 5)
        # Comentario exactamente a la altura de la receptividad (sin bajar) y sin pisar E1.
        tr = next(t for t in e.M["transitions"] if t["id"] == t_h)
        pos_com = geo_textos.posiciones_comentarios(e.M, dg._Pintor.ancho, dg.medida_comentario)
        _, esperado_yc = geo_textos.pos_comentario_t(
            tr, x_desp + SX, y_desp, dg._Pintor.ancho(tr["cond"], 14),
        )
        self.assertAlmostEqual(pos_com[t_h][1], esperado_yc, delta=0.01)
        rects_com = dict(geo_textos.rects_comentarios(e.M, dg._Pintor.ancho, dg.medida_comentario))
        self.assertLessEqual(rects_com[t_h].right(), 280 + SX - H)
        # Cuando el traslado lateral está bloqueado, se apartan las piezas que estorban al comentario.
        e.deshacer()
        self.assertEqual(e.layout()[t_h], (x_antes, y_antes))
        e.ed.add_annotation("text", (-1500, 40), text="Bloqueo", width=1550, height=340)
        e.cambia()
        pos_fijas = e.layout()
        e.mensaje = ""
        e.poner_comentario(t_h, "pruebo a comentar a ver si peta")
        self.assertNotEqual(e.layout(), pos_fijas)
        self.assertEqual(e.comentario(t_h), "pruebo a comentar a ver si peta")
        tr_sin = next(t for t in e.M["transitions"] if t["id"] == t_h)
        pos_sin = geo_textos.posiciones_comentarios(e.M, dg._Pintor.ancho, dg.medida_comentario)
        x_actual, y_actual = e.layout()[t_h]
        _, esperado_yc_sin = geo_textos.pos_comentario_t(
            tr_sin, x_actual + SX, y_actual, dg._Pintor.ancho(tr_sin["cond"], 14),
        )
        self.assertAlmostEqual(pos_sin[t_h][1], esperado_yc_sin, delta=0.01)
        if QJS:
            arbol = dibujar_con_js(e.M, {})
            coms_js = [
                n for n in _nodos_svg(arbol)
                if n.get("tag") == "text" and n.get("attrs", {}).get("class") == "comentario"
            ]
            self.assertEqual(len(coms_js), 1)
            self.assertAlmostEqual(float(coms_js[0]["attrs"]["y"]), esperado_yc_sin, delta=0.01)

    def test_3a_t8_desde_cero_queda_horizontal_sin_escalon_unida_en_T(self):
        """3a: al crear la rama E4->E3 desde cero en el editor, t8 queda horizontal y se une en T sin escalón."""
        _, e = self.vacio()
        pasos = {}
        for i in range(7):
            pasos[str(i)] = e.ed.add_step("g", str(i), i == 0, at=(220, 60 + i * 120))
        for i in range(6):
            e.ed.add_transition("g", "", [pasos[str(i)]], [pasos[str(i + 1)]], at=(220, 120 + i * 120))
        t7, _ = e.ed.add_transition("g", "", [pasos["6"]], [pasos["3"]], at=(220, 840))
        e.cambia()
        e.conectar(pasos["4"], pasos["3"])
        t8, = e.sel
        self.assertEqual(e.orientacion_transicion(t8), "izquierda")
        rutas = {r["id"]: r for r in dg.enlaces(e.M)}
        pre8 = rutas[f"{t8}|{pasos['4']}|pre"]
        post8 = rutas[f"{t8}|{pasos['3']}|post"]
        post7 = rutas[f"{t7}|{pasos['3']}|post"]
        # Tramo recto horizontal desde el eje de E4 hasta el carril común, sin escalón.
        self.assertEqual(len(pre8["pts"]), 3)
        self.assertEqual(len(post8["pts"]), 5)
        self.assertEqual(pre8["pts"][1][1], pre8["pts"][2][1])
        self.assertEqual(post8["pts"][0][1], pre8["pts"][2][1])
        self.assertEqual(post8["pts"][1][0], post7["pts"][2][0])
        self.assertEqual(post8["pts"][-2], post7["pts"][-2])
        self.assertEqual(len(post8["arrows"]), 1)
        self.assertEqual(post8["arrows"][0]["segment"], 0)
        self.assertEqual(len(post7["arrows"]), 1)
        self.assertEqual(post7["arrows"][0]["segment"], 1)


if __name__ == "__main__":
    unittest.main()
