"""Regresión (27-nov-2026, vista por el responsable en la 1.1.8): tras «Traer GRAFCET» (seleccionar para Planos) el panel
de Variables no volvía: ni abierto ni su pestaña plegada."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

try:
    from tools import hoja_contactos as HC
    QT = True
except ImportError:  # sin PySide6
    QT = False


@unittest.skipUnless(QT, "requiere PySide6")
class TraerDevuelvePaneles(unittest.TestCase):
    def _probar(self, plegado: bool) -> None:
        HC.aplicacion()
        with HC._sin_cuadros():
            c = HC.Contexto(1333, 790)
            try:
                HC._edicion(c)
                w = c.w
                if plegado:
                    w._mostrar_panel("derecho", False)
                    HC._bombear(8)
                w._seleccion_para_hoja(True)
                HC._bombear(8)
                self.assertFalse(w._plegables["derecho"].isVisible(), "al seleccionar para Planos los paneles se ocultan")
                w._seleccion_para_hoja(False)
                HC._bombear(8)
                panel = w._plegables["derecho"]
                self.assertTrue(panel.isVisible(), "el panel de Variables vuelve al salir de la selección")
                self.assertEqual(panel.abierto, not plegado)
                self.assertEqual(w.pestanas["derecho"].isVisible(), plegado, "plegado: vuelve su pestaña")
                self.assertEqual(w.flechas["derecho"].isVisible(), not plegado)
            finally:
                c.cerrar()

    def test_SREG_TRAER01_panel_abierto_vuelve(self):
        """REQ-EDT-09: al terminar «Traer GRAFCET», el panel de Variables abierto vuelve a verse."""
        self._probar(plegado=False)

    def test_SREG_TRAER02_panel_plegado_vuelve_su_pestana(self):
        """REQ-EDT-09: al terminar «Traer GRAFCET», el panel de Variables plegado vuelve a mostrar su pestaña."""
        self._probar(plegado=True)


if __name__ == "__main__":
    unittest.main()
