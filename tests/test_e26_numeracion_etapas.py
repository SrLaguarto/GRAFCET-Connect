"""E26: numeración de etapas nuevas según la etapa de la que salen (o el GRAFCET/recinto donde caen)."""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from grafcet.editor import Editor, new_grafcet_document  # noqa: E402
from escritorio.edicion.utilidades import etiqueta_etapa_nueva  # noqa: E402

try:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    if Path("C:/Windows/Fonts").is_dir():
        os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
    from PySide6.QtCore import QPointF
    from PySide6.QtWidgets import QApplication
    from escritorio.edicion import Edicion
    from escritorio.diagrama import anclas, cajas_parciales, posiciones
    QT = True
except ImportError:
    QT = False


class FuncionNumeracion(unittest.TestCase):
    def test_regla_etiqueta_etapa_nueva(self):
        ed = Editor(new_grafcet_document("prueba"))
        s0 = ed.add_step("g", "0", initial=True)
        ed.add_step("g", "1")
        ed.add_step("g", "2")
        s10 = ed.add_step("g", "10")
        s_a = ed.add_step("g", "A")
        self.assertEqual(etiqueta_etapa_nueva(ed.model, s10), "11")
        self.assertEqual(etiqueta_etapa_nueva(ed.model, s_a), "3")
        self.assertEqual(etiqueta_etapa_nueva(ed.model, None), "3")
        ed.add_step("g", "11")
        self.assertEqual(etiqueta_etapa_nueva(ed.model, s10), "12")
        self.assertEqual(etiqueta_etapa_nueva(ed.model, [s0, s10]), "12")


@unittest.skipUnless(QT, "Falta PySide6")
class NumeracionEnEditor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def _nuevo_editor(self):
        return Edicion(Editor(new_grafcet_document("e26")), "E26")

    def _ancla(self, e, ident: str, lado: str):
        return next(a for a in anclas(e.M, ident) if a["lado"] == lado)

    def _proyecto_dos_grafcets(self):
        e = self._nuevo_editor()
        ed = e.ed
        s0 = ed.add_step("g", "0", initial=True, at=(100, 100))
        t1, _ = ed.add_transition("g", "", [s0], at=(100, 180))
        s1 = ed.add_step("g", "1", at=(100, 260))
        ed.connect(t1, s1)
        t2, _ = ed.add_transition("g", "", [s1], at=(100, 340))
        s2 = ed.add_step("g", "2", at=(100, 420))
        ed.connect(t2, s2)
        s10 = ed.add_step("g", "10", initial=True, at=(700, 100))
        e.reconstruir()
        return e, s0, s10

    def test_estirar_desde_diez_y_once_y_salto_de_ocupada(self):
        e, _, s10 = self._proyecto_dos_grafcets()
        # Estirar desde 10 -> transición -> estirar desde transición -> etapa 11
        a10 = self._ancla(e, s10, "abajo")
        t10 = e.crear_desde(a10, a10["pos"] + QPointF(0, 70))
        self.assertIsNotNone(t10)
        at10 = self._ancla(e, t10, "abajo")
        s11 = e.crear_desde(at10, at10["pos"] + QPointF(0, 70))
        self.assertEqual(e.ed.get(s11)["label"], "11")

        # Estirar desde 11 -> transición -> etapa 12
        a11 = self._ancla(e, s11, "abajo")
        t11 = e.crear_desde(a11, a11["pos"] + QPointF(0, 70))
        at11 = self._ancla(e, t11, "abajo")
        s12 = e.crear_desde(at11, at11["pos"] + QPointF(0, 70))
        self.assertEqual(e.ed.get(s12)["label"], "12")

        # Deshacer en una operación devuelve el estado previo
        e.ed.undo()
        self.assertNotIn(s12, {s["id"] for s in e.ed.model["steps"]})

        # Si 11 está ocupada en el otro GRAFCET, estirar desde 10 da 12
        e2, s0, s10_2 = self._proyecto_dos_grafcets()
        t_otro, _ = e2.ed.add_transition("g", "", [s0], at=(220, 180))
        s_11_otro = e2.ed.add_step("g", "11", at=(220, 260))
        e2.ed.connect(t_otro, s_11_otro)
        e2.reconstruir()
        a10_2 = self._ancla(e2, s10_2, "abajo")
        t10_2 = e2.crear_desde(a10_2, a10_2["pos"] + QPointF(0, 70))
        at10_2 = self._ancla(e2, t10_2, "abajo")
        s_nueva = e2.crear_desde(at10_2, at10_2["pos"] + QPointF(0, 70))
        self.assertEqual(e2.ed.get(s_nueva)["label"], "12")

    def test_estirar_desde_etapa_no_numerica(self):
        e, _, _ = self._proyecto_dos_grafcets()
        s_a = e.ed.add_step("g", "A", at=(1200, 100))
        e.reconstruir()
        aa = self._ancla(e, s_a, "abajo")
        ta = e.crear_desde(aa, aa["pos"] + QPointF(0, 70))
        ata = self._ancla(e, ta, "abajo")
        s_nueva = e.crear_desde(ata, ata["pos"] + QPointF(0, 70))
        self.assertEqual(e.ed.get(s_nueva)["label"], "3")

    def test_estirar_hacia_arriba_e_insertar_entre_y_anadir_debajo(self):
        e, _, s10 = self._proyecto_dos_grafcets()
        # Hacia arriba desde una transición conectada a la etapa 10
        t_arriba, _ = e.ed.add_transition("g", "", [], [s10], at=(700, 20))
        e.reconstruir()
        a_top = self._ancla(e, t_arriba, "arriba")
        s_arriba = e.crear_desde(a_top, a_top["pos"] + QPointF(0, -70))
        self.assertEqual(e.ed.get(s_arriba)["label"], "11")

        # anadir_debajo desde etapa 10 (con 11 ya ocupada) -> 12
        e.sel = [s10]
        s_debajo = e.anadir_debajo()
        self.assertEqual(e.ed.get(s_debajo)["label"], "12")

        # anadir_debajo desde transición cuya pre-etapa es 12 -> 13
        t_bajo, _ = e.ed.add_transition("g", "", [s_debajo], at=(700, 340))
        e.reconstruir()
        e.sel = [t_bajo]
        s_13 = e.anadir_debajo()
        self.assertEqual(e.ed.get(s_13)["label"], "13")

        # _insertar_entre dos transiciones donde origen viene de 13 -> 14
        t_fin, _ = e.ed.add_transition("g", "", [], [], at=(700, 500))
        t_ini, _ = e.ed.add_transition("g", "", [s_13], at=(700, 420))
        e.reconstruir()
        e._insertar_entre(t_ini, t_fin, crear_etapa=True)
        nueva_id = e.sel[0]
        self.assertEqual(e.ed.get(nueva_id)["label"], "14")

    def test_paleta_en_grafcet_conexo_en_sitio_vacio_y_en_recinto(self):
        e, _, s10 = self._proyecto_dos_grafcets()
        # Dentro del GRAFCET de las decenas (junto a etapa 10) -> 11
        x10, y10 = posiciones(e.M)[s10]
        s_pal_10 = e.poner_etapa(QPointF(x10 + 20, y10 + 30))
        self.assertEqual(e.ed.get(s_pal_10)["label"], "11")

        # En sitio vacío -> primer libre (3)
        s_vacio = e.poner_etapa(QPointF(1600, 800))
        self.assertEqual(e.ed.get(s_vacio)["label"], "3")

        # En un recinto que ya tiene etapas numeradas (20, 21) -> 22
        enc = e.ed.add_step("g", "20", kind="enclosing", at=(1100, 100))
        rec = e.ed.new_enclosure(enc, "G20")
        e.ed.add_step(rec.partial, "21", at=(1260, 120))
        e.reconstruir()
        caja = cajas_parciales(e.M)[rec.partial]
        s_rec = e.poner_etapa(QPointF((caja["x0"] + caja["x1"]) / 2, (caja["y0"] + caja["y1"]) / 2))
        self.assertEqual(e.ed.get(s_rec)["label"], "22")


if __name__ == "__main__":
    unittest.main()
