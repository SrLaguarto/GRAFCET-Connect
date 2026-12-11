"""Pruebas de cierre con error en marcas provisionales, lazo y estirado en órdenes de forzado (FOR1)."""
from __future__ import annotations

import unittest

from test_editor_cadenas import BaseQt, QT, centro, centro_orden

if QT:
    from PySide6.QtCore import QPointF, QRectF, Qt
    from PySide6.QtWidgets import QApplication, QGraphicsScene
    from escritorio import orden_acciones
    from escritorio.edicion.constantes import MSG_SIN_DESTINO


@unittest.skipUnless(QT, "requiere PySide6")
class For1OrdenesYMarcasQt(BaseQt):
    def _lazo(self, e, a: QPointF, b: QPointF) -> None:
        e.herramienta = "seleccionar"
        e.prensar(a)
        e.mover(QPointF((a.x() + b.x()) / 2, (a.y() + b.y()) / 2))
        e.mover(b)
        e.soltar(b)

    def test_FOR1_01_caso_alumno_orden_sin_destino_y_raton_no_falla(self):
        w, e = self.vacio()
        w.show()
        did = e.poner_accion_suelta(QPointF(260, 120))
        QApplication.processEvents()
        x, y, an, al = next(c for c in w.diagrama.cajas_acciones if c["id"] == did)["rect"]
        p = QPointF(x + an / 2, y + al / 2)
        e.pasar(p)
        self.assertIsNone(e.accion_a_orden(did))
        self.assertEqual(e.mensaje, MSG_SIN_DESTINO)
        QApplication.processEvents()
        e.pasar(p + QPointF(2, 0))
        self.assertTrue(w.diagrama._marcas)
        e.parpadeo.paso()
        e.parpadeo.paso()
        e.pasar(p)
        e.pasar(p + QPointF(40, 40))
        e.pasar(p)
        self.assertEqual(e.mensaje, MSG_SIN_DESTINO)
        self.assertTrue(w.diagrama._marcas)

    def test_FOR1_02_marcas_provisionales_con_items_destruidos_no_fallan(self):
        w, _ = self.vacio()
        d = w.diagrama
        d.marcar_anclas([{"id": "x", "lado": "arriba", "pos": QPointF(50, 50)}])
        d.marcar_iman((QPointF(10, 10), QPointF(10, 50)))
        d.marcar_destino({"x0": 0.0, "y0": 0.0, "x1": 40.0, "y1": 40.0})
        d.marcar_prohibido([QRectF(0, 0, 20, 20)])
        d.trazo_provisional(QPointF(0, 0), QPointF(20, 20))
        d.lazo(QPointF(0, 0), QPointF(20, 20))
        QGraphicsScene.clear(d.scene())
        d.marcar_anclas([])
        d.marcar_iman(None)
        d.marcar_destino(None)
        d.marcar_prohibido(None)
        d.trazo_provisional(QPointF(1, 1), QPointF(5, 5))
        d.trazo_provisional(None)
        d.lazo(None)
        d._quitar_provisionales()
        self.assertEqual((d._marcas, d.iman, d.destino, d.prohibidos, d.goma, d.cuadro), ([], None, None, [], None, None))

    def test_FOR1_03_lazo_selecciona_orden_de_forzado_y_opera_en_grupo(self):
        w, e, d = self.con_recinto()
        h, r, b = d["h"], d["r"], d["b"]
        e.pedir_forzado = lambda datos: {"destino": r, "forma": "explicit", "etapas": [b]}
        fid = e.forzar(h)
        QApplication.processEvents()
        xh, yh = centro(e.M, h).toTuple()
        ox, oy, ow, oh = next(c for c in w.diagrama.cajas_ordenes if c["id"] == fid)["rect"]
        a = QPointF(xh - 40, min(yh - 40, oy - 10))
        b_pt = QPointF(ox + ow + 10, max(yh + 40, oy + oh + 10))
        self._lazo(e, a, b_pt)
        self.assertEqual(set(e.sel), {h, fid})
        antes_h = self.pos(e)[h]
        pc = centro_orden(w, fid)
        e.prensar(pc)
        self.assertIsNotNone(e.arrastre)
        e.mover(pc + QPointF(40, 40))
        e.soltar(pc + QPointF(40, 40))
        self.assertNotEqual(self.pos(e)[h], antes_h)
        ox2, oy2, ow2, oh2 = next(c for c in w.diagrama.cajas_ordenes if c["id"] == fid)["rect"]
        self._lazo(
            e,
            QPointF(self.pos(e)[h][0] + 60, min(self.pos(e)[h][1] - 40, oy2 - 10)),
            QPointF(ox2 + ow2 + 10, max(self.pos(e)[h][1] + 40, oy2 + oh2 + 10)),
        )
        self.assertEqual(set(e.sel), {h, fid})
        frag = e.copiar_fragmento()
        self.assertTrue(e.pegar_fragmento(frag, QPointF(560, 60)))
        self.assertEqual(len(e.ed.model["forces"]), 2)
        e.deshacer()
        self.assertEqual(len(e.ed.model["forces"]), 1)
        self._lazo(
            e,
            QPointF(self.pos(e)[h][0] + 60, min(self.pos(e)[h][1] - 40, oy2 - 10)),
            QPointF(ox2 + ow2 + 10, max(self.pos(e)[h][1] + 40, oy2 + oh2 + 10)),
        )
        self.assertEqual(set(e.sel), {h, fid})
        self.assertTrue(e.borrar())
        self.assertEqual(e.ed.model["forces"], [])
        e.deshacer()
        self.assertEqual([f["id"] for f in e.ed.model["forces"]], [fid])

    def test_FOR1_04_estirar_desde_orden_de_forzado_saca_accion_nueva(self):
        w, e, d = self.con_recinto()
        h, r, b = d["h"], d["r"], d["b"]
        e.pedir_forzado = lambda datos: {"destino": r, "forma": "explicit", "etapas": [b]}
        fid = e.forzar(h)
        QApplication.processEvents()
        abiertas: list[tuple[str | None, str]] = []
        e.pedir_accion = lambda sid, aid: abiertas.append((sid, aid))
        ox, oy, ow, oh = next(c for c in w.diagrama.cajas_ordenes if c["id"] == fid)["rect"]
        borde = QPointF(ox + ow - 2, oy + oh / 2)
        e.pasar(borde)
        self.assertEqual(w.diagrama.viewport().cursor().shape(), Qt.CursorShape.SizeHorCursor)
        self.assertEqual(len(w.diagrama._marcas), 1)
        n = len(e.ed.undo_stack)
        e.prensar(borde)
        e.mover(borde + QPointF(60, 0))
        self.assertIsNotNone(w.diagrama.goma)
        e.soltar(borde + QPointF(60, 0))
        d1 = e.ed.draft_actions()[0]["id"]
        self.assertEqual(orden_acciones.ids_etapa(e.ed, h), [fid, d1])
        self.assertEqual((e.sel, e.accion, e.ver_accion), ([h], d1, True))
        self.assertEqual(abiertas, [(h, d1)])
        self.assertEqual(len(e.ed.undo_stack), n + 1)
        e.deshacer()
        self.assertEqual(e.ed.draft_actions(), [])
        e.rehacer()
        self.assertEqual(orden_acciones.ids_etapa(e.ed, h), [fid, d1])
        # Estirar de nuevo desde la orden inserta entre la orden y d1, igual que entre dos acciones
        QApplication.processEvents()
        ox, oy, ow, oh = next(c for c in w.diagrama.cajas_ordenes if c["id"] == fid)["rect"]
        borde = QPointF(ox + ow - 2, oy + oh / 2)
        e.prensar(borde)
        e.mover(borde + QPointF(60, 0))
        e.soltar(borde + QPointF(60, 0))
        d2 = [x["id"] for x in e.ed.draft_actions() if x["id"] != d1][0]
        self.assertEqual(orden_acciones.ids_etapa(e.ed, h), [fid, d2, d1])
        # En columna: borde inferior de la orden
        e.colocar_acciones(h, "columna")
        QApplication.processEvents()
        ox, oy, ow, oh = next(c for c in w.diagrama.cajas_ordenes if c["id"] == fid)["rect"]
        borde_col = QPointF(ox + ow / 2, oy + oh - 2)
        e.pasar(borde_col)
        self.assertEqual(w.diagrama.viewport().cursor().shape(), Qt.CursorShape.SizeVerCursor)
        e.prensar(borde_col)
        e.mover(borde_col + QPointF(0, 40))
        e.soltar(borde_col + QPointF(0, 40))
        d3 = [x["id"] for x in e.ed.draft_actions() if x["id"] not in (d1, d2)][0]
        self.assertEqual(orden_acciones.ids_etapa(e.ed, h), [fid, d3, d2, d1])
        # Orden sin completar unida a la etapa: también permite estirar desde su borde
        e.colocar_acciones(h, "fila")
        did_f = e.ed.add_draft_action((360, 60), {"tipo": "forzado", "etapa": h})
        e.cambia()
        QApplication.processEvents()
        fx, fy, fw, fh = next(c for c in w.diagrama.cajas_acciones if c["id"] == did_f)["rect"]
        borde_f = QPointF(fx + fw - 2, fy + fh / 2)
        e.prensar(borde_f)
        e.mover(borde_f + QPointF(60, 0))
        e.soltar(borde_f + QPointF(60, 0))
        d4 = [x["id"] for x in e.ed.draft_actions() if x["id"] not in (d1, d2, d3, did_f)][0]
        self.assertEqual(orden_acciones.ids_etapa(e.ed, h), [fid, d3, d2, d1, did_f, d4])


if __name__ == "__main__":
    unittest.main()
