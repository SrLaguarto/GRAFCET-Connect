"""Pruebas de geometría de dibujo para N2-C6 (E08, DM-02, IA2-01, E24, MP-09, PC-07, MP-10, PC-34), sin Qt."""
from __future__ import annotations

import ast
from pathlib import Path
import unittest

from escritorio.geometria import acciones, choques, comentarios, seleccion, textos
from escritorio.geometria.base import H, SX, Rect

RAIZ = Path(__file__).resolve().parents[1]


def _medir(segmentos, tamano):
    return sum(len(s["t"]) * (tamano * 0.55) for s in (segmentos or ()))


def _medir_comentario(texto):
    lineas = texto.splitlines() or [texto]
    return 190.0, 24.0 * max(1, len(lineas))


class GeometriaDibujoN2C6(unittest.TestCase):
    def test_E08_DM02_comentarios_largos_no_pisan_condicion_ni_entre_si(self):
        """P16 / P-IMP-211 (actualiza E08): ningún comentario cambia de altura automáticamente aunque choque."""
        comentario = "Línea 1 larga\nLínea 2 larga\nLínea 3 larga\nLínea 4"
        accion_larga = {
            "id": "a2",
            "kind": "continuous",
            "text": [{"t": "cinta_transportadora_entrada_principal"}],
            "cond": [{"t": "marcha · paro · (cinta_transportadora_entrada_principal + aux) · motor · (luz + marcha)"}],
        }
        accion_corta = {"id": "a1", "kind": "continuous", "text": [{"t": "motor"}]}
        M = {
            "steps": [
                {"id": "s0", "x": 100, "y": 60, "actions": []},
                {"id": "s1", "x": 100, "y": 220, "actions": [accion_corta, accion_larga], "comment": comentario},
            ],
            "transitions": [
                {
                    "id": "t1",
                    "x": 100,
                    "y": 140,
                    "cond": [{"t": "marcha · paro · cinta_transportadora_entrada_principal · (aux + luz) · motor"}],
                    "comment": comentario,
                },
            ],
        }
        rects = dict(textos.rects_comentarios(M, _medir, _medir_comentario))
        self.assertEqual(rects["t1"].y + rects["t1"].h / 2, 140)
        self.assertEqual(rects["s1"].y + rects["s1"].h / 2, 220)

    def test_E08_dos_comentarios_en_la_misma_columna_conservan_su_altura(self):
        """E08 / DM-02: si dos comentarios se cortan, la segunda etapa se aparta a la derecha con el suyo."""
        alto_com = "Uno\nDos\nTres\nCuatro"
        M = {
            "steps": [
                {"id": "s0", "x": 100, "y": 60, "actions": [], "comment": alto_com},
                {"id": "s1", "x": 100, "y": 120, "actions": [], "comment": alto_com},
            ],
            "transitions": [],
        }
        vista = comentarios.distribuir(M, _medir, _medir_comentario)
        rects = dict(textos.rects_comentarios(vista, _medir, _medir_comentario))
        self.assertFalse(rects["s0"].intersects(rects["s1"]))
        self.assertGreaterEqual(rects["s1"].left(), rects["s0"].right() + textos.MARGEN_COMENTARIO - 0.01)
        for original, etapa in zip(M["steps"], vista["steps"]):
            nota = rects[etapa["id"]]
            self.assertEqual(nota.y + nota.h / 2, original["y"])
            self.assertEqual(nota.x, etapa["x"] + SX + H + 10)
        self.assertGreater(vista["steps"][1]["x"], M["steps"][1]["x"])

    def test_E08_comentario_sin_choques_mantiene_posicion_original(self):
        """E08: un comentario que no corta ninguna etiqueta ni otro comentario conserva intacta su posición."""
        t = {"id": "t1", "x": 200, "y": 140, "cond": [{"t": "marcha"}], "comment": "nota breve"}
        M = {"steps": [], "transitions": [t]}
        esperado_x, esperado_yc = textos.pos_comentario_t(t, 200 + SX, 140, _medir(t["cond"], 14))
        pos = textos.posiciones_comentarios(M, _medir, _medir_comentario)
        self.assertEqual(pos["t1"], (esperado_x, esperado_yc))

    def test_E24_MP10_PC34_calificadores_de_condicion_y_evento_comparten_linea_base(self):
        """E24 / MP-10 / PC-34: «marcha» (condición) y «↑marcha» (evento) comparten línea base y altura de marca."""
        y = 220.0
        ax = 250.0
        cond = {"id": "a1", "kind": "continuous", "text": [{"t": "luz"}], "cond": [{"t": "marcha"}]}
        evento = {
            "id": "a2",
            "kind": "stored",
            "text": [{"t": "aux := 1"}],
            "trigger": "event",
            "event": [{"t": "↑marcha"}],
        }

        base = acciones.linea_base_calificador(y)
        self.assertEqual(base, y - H - acciones.BASE_CALIFICADOR)

        r_cond = acciones.rect_marca_accion(ax, y, cond, _medir)
        r_ev = acciones.rect_marca_accion(ax + 100, y, evento, _medir)
        self.assertIsNotNone(r_cond)
        self.assertIsNotNone(r_ev)
        self.assertEqual(r_cond.top(), r_ev.top())
        self.assertEqual(r_cond.bottom(), r_ev.bottom())

        mastil, bandera = acciones.geometria_bandera_evento(ax + 100, y)
        self.assertEqual(mastil[0][1], y - H)
        self.assertEqual(mastil[1][1], r_ev.top())
        self.assertLess(bandera[1][0], mastil[0][0])
        self.assertGreater(bandera[2][1], bandera[0][1])

    def test_E24_MP09_PC07_seleccion_de_accion_abarca_condicion_evento_y_flechas(self):
        """E24 / MP-09 / PC-07: el recuadro de selección de acción engloba su condición/evento/flecha con +3 px."""
        ax, y, w = 250.0, 220.0, 90.0
        continua = {"id": "a0", "kind": "continuous", "text": [{"t": "motor"}]}
        cond = {"id": "a1", "kind": "continuous", "text": [{"t": "luz"}], "cond": [{"t": "marcha"}]}
        evento = {
            "id": "a2",
            "kind": "stored",
            "text": [{"t": "aux := 1"}],
            "trigger": "event",
            "event": [{"t": "↑marcha"}],
        }
        activar = {"id": "a3", "kind": "stored", "text": [{"t": "aux := 1"}], "trigger": "activation"}
        desactivar = {"id": "a4", "kind": "stored", "text": [{"t": "aux := 0"}], "trigger": "deactivation"}

        r0 = acciones.rect_seleccion_accion(ax, y, w, continua, _medir)
        self.assertEqual(r0, Rect(ax - 3, y - H - 3, w + 6, 2 * H + 6))

        for accion in (cond, evento, activar, desactivar):
            marca = acciones.rect_marca_accion(ax, y, accion, _medir)
            sel = acciones.rect_seleccion_accion(ax, y, w, accion, _medir)
            self.assertIsNotNone(marca)
            self.assertLessEqual(sel.left(), marca.left() - 3)
            self.assertLessEqual(sel.top(), marca.top() - 3)
            self.assertGreaterEqual(sel.right(), marca.right() + 3)
            self.assertGreaterEqual(sel.bottom(), marca.bottom() + 3)

    def test_E24_PC07_seleccion_de_transicion_abarca_receptividad_y_designacion(self):
        """E24 / PC-07: el recuadro de selección de transición engloba receptividad y designación con +3 px."""
        t = {"id": "t1", "x": 100, "y": 140, "label": "t1", "showLabel": True, "cond": [{"t": "marcha"}]}
        x, y = 100 + SX, 140
        etq, cond = textos.rects_textos_t(t, x, y, _medir)
        sel = seleccion.rect_seleccion_transicion(t, x, y, _medir)

        self.assertIsNotNone(etq)
        self.assertIsNotNone(cond)
        self.assertLessEqual(sel.left(), etq.left() - 3)
        self.assertGreaterEqual(sel.right(), cond.right() + 3)
        self.assertLessEqual(sel.top(), cond.top() - 3)
        self.assertGreaterEqual(sel.bottom(), cond.bottom() + 3)
        # Ningún asa de esquina (6×6 centrada en las cuatro esquinas) pisa la receptividad.
        for cx, cy in (
            (sel.left(), sel.top()),
            (sel.right(), sel.top()),
            (sel.left(), sel.bottom()),
            (sel.right(), sel.bottom()),
        ):
            asa = Rect(cx - 3, cy - 3, 6, 6)
            self.assertFalse(asa.intersects(cond), f"asa {asa} pisa receptividad {cond}")

    def test_E08_comentario_no_pisa_caja_de_accion_ni_etapa_vecina(self):
        """P16 / P-IMP-211 (actualiza E08): un comentario largo de transición vertical conserva siempre su altura."""
        com_5 = "L1\nL2\nL3\nL4\nL5"
        accion_sin_cond = {"id": "a1", "kind": "continuous", "text": [{"t": "cinta_transportadora_principal"}]}
        M_sin_cond = {
            "steps": [
                {"id": "s0", "x": 100, "y": 60, "actions": []},
                {"id": "s1", "x": 100, "y": 220, "actions": [accion_sin_cond]},
            ],
            "transitions": [
                {"id": "t1", "x": 100, "y": 140, "cond": [{"t": "marcha"}], "comment": com_5},
            ],
        }
        rects_a = dict(textos.rects_comentarios(M_sin_cond, _medir, _medir_comentario))
        self.assertEqual(rects_a["t1"].y + rects_a["t1"].h / 2, 140)

        accion_cond = {
            "id": "a2",
            "kind": "continuous",
            "text": [{"t": "cinta_transportadora_principal"}],
            "cond": [{"t": "marcha"}],
        }
        M_bloqueado_arriba = {
            "steps": [
                {"id": "s0", "x": 100, "y": 60, "actions": [accion_sin_cond]},
                {"id": "s1", "x": 100, "y": 220, "actions": [accion_cond]},
            ],
            "transitions": [
                {"id": "t1", "x": 100, "y": 140, "cond": [{"t": "marcha"}], "comment": com_5},
            ],
        }
        rects_b = dict(textos.rects_comentarios(M_bloqueado_arriba, _medir, _medir_comentario))
        self.assertEqual(rects_b["t1"].y + rects_b["t1"].h / 2, 140)

    def test_E08_choques_elementos_recibe_comentarios_sin_solapes(self):
        """E08 / P16: `choques.elementos` recoge los comentarios con su posición exacta a su altura."""
        comentario = "Línea 1 larga\nLínea 2 larga\nLínea 3 larga\nLínea 4"
        accion_larga = {
            "id": "a1",
            "kind": "continuous",
            "text": [{"t": "cinta_transportadora_entrada_principal"}],
            "cond": [{"t": "marcha · paro · (cinta_transportadora_entrada_principal + aux)"}],
        }
        M = {
            "steps": [
                {"id": "s0", "x": 100, "y": 60, "actions": []},
                {"id": "s1", "x": 100, "y": 220, "actions": [accion_larga], "comment": comentario},
            ],
            "transitions": [
                {
                    "id": "t1",
                    "pre": [],
                    "post": [],
                    "x": 100,
                    "y": 140,
                    "cond": [{"t": "marcha · paro · cinta_transportadora_entrada_principal"}],
                    "comment": comentario,
                },
            ],
        }
        col = acciones.colocadas(M, _medir)
        elems = choques.elementos(M, col, _medir, _medir_comentario)
        coments = {i: r for i, r, _ in elems if i.startswith("coment:")}
        esperados = {f"coment:{i}": r for i, r in textos.rects_comentarios(M, _medir, _medir_comentario)}
        self.assertEqual(coments, esperados)
        self.assertEqual(coments["coment:t1"].y + coments["coment:t1"].h / 2, 140)
        self.assertEqual(coments["coment:s1"].y + coments["coment:s1"].h / 2, 220)

    def test_E24_PC07_seleccion_de_transicion_horizontal_abarca_textos(self):
        """E24 / PC-07: una transición de evolución horizontal engloba designación inferior y receptividad superior."""
        t = {"id": "t1", "x": 200, "y": 140, "orient": "derecha", "label": "t1", "showLabel": True,
             "cond": [{"t": "marcha · paro"}]}
        x, y = 200 + SX, 140
        etq, cond = textos.rects_textos_t(t, x, y, _medir)
        sel = seleccion.rect_seleccion_transicion(t, x, y, _medir)
        self.assertIsNotNone(etq)
        self.assertIsNotNone(cond)
        for texto in (etq, cond):
            self.assertLessEqual(sel.left(), texto.left() - 3)
            self.assertGreaterEqual(sel.right(), texto.right() + 3)
            self.assertLessEqual(sel.top(), texto.top() - 3)
            self.assertGreaterEqual(sel.bottom(), texto.bottom() + 3)
        for cx, cy in (
            (sel.left(), sel.top()),
            (sel.right(), sel.top()),
            (sel.left(), sel.bottom()),
            (sel.right(), sel.bottom()),
        ):
            asa = Rect(cx - 3, cy - 3, 6, 6)
            self.assertFalse(asa.intersects(etq))
            self.assertFalse(asa.intersects(cond))

    def test_arquitectura_sin_qt_en_geometria_ni_descriptores(self):
        """CLAUDE.md: sin importaciones de PySide6/Qt en `escritorio/geometria/` ni en descriptores de `escena/`."""
        rutas = list((RAIZ / "escritorio" / "geometria").glob("*.py")) + [
            RAIZ / "escritorio" / "escena" / "descriptores.py",
            RAIZ / "escritorio" / "escena" / "diferencia.py",
            RAIZ / "escritorio" / "escena" / "modelo_visual.py",
        ]
        for ruta in rutas:
            arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
            for nodo in ast.walk(arbol):
                if isinstance(nodo, ast.Import):
                    for alias in nodo.names:
                        self.assertFalse(alias.name.startswith("PySide6"), f"Qt en {ruta}: {alias.name}")
                elif isinstance(nodo, ast.ImportFrom) and nodo.module:
                    self.assertFalse(nodo.module.startswith("PySide6"), f"Qt en {ruta}: {nodo.module}")


if __name__ == "__main__":
    unittest.main()
