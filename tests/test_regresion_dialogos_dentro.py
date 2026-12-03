"""Decisión del responsable (27-nov-2026): ningún diálogo sale de la ventana principal. «Configuración de conexión
directa» se salía por la derecha a media pantalla; `ajustar_a_pantalla` acota ahora a la ventana madre."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

try:
    from PySide6.QtCore import QRect
    from PySide6.QtWidgets import QApplication, QDialog, QLabel, QVBoxLayout, QWidget
    from tools.qt_pruebas import preparar_fuentes_offscreen
    from escritorio.dialogo_base import ZONA_MINIMA, ajustar_a_pantalla
    QT = True
except ImportError:  # sin PySide6
    QT = False


@unittest.skipUnless(QT, "requiere PySide6")
class DialogosDentroDeLaVentana(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        preparar_fuentes_offscreen()
        cls.app = QApplication.instance() or QApplication([])

    def _ventana(self, x, y, ancho, alto):
        madre = QWidget()
        madre.setGeometry(x, y, ancho, alto)
        madre.show()
        QApplication.processEvents()
        self.addCleanup(madre.deleteLater)
        return madre

    def _dialogo(self, madre):
        d = QDialog(madre)
        QVBoxLayout(d).addWidget(QLabel("Contenido"))
        self.addCleanup(d.deleteLater)
        return d

    def test_SREG_DLG01_el_dialogo_queda_dentro_de_la_ventana_principal(self):
        """REQ-UX-01: un diálogo que prefiere 1200×500 en una ventana de 640×600 queda dentro de ella y centrado."""
        madre = self._ventana(40, 40, 640, 600)
        d = self._dialogo(madre)
        ajustar_a_pantalla(d, (1200, 500))
        zona = madre.frameGeometry()
        self.assertTrue(zona.contains(QRect(d.pos(), d.size())), (zona, d.pos(), d.size()))
        self.assertLessEqual(abs(QRect(d.pos(), d.size()).center().x() - zona.center().x()), 2)

    def test_SREG_DLG02_ventana_diminuta_usa_la_pantalla(self):
        """REQ-UX-01: si la ventana principal es más pequeña que la zona mínima, el diálogo puede usar la pantalla."""
        madre = self._ventana(40, 40, ZONA_MINIMA[0] - 100, ZONA_MINIMA[1] - 100)
        d = self._dialogo(madre)
        tam = ajustar_a_pantalla(d, (500, 380))
        self.assertGreater(tam.width(), madre.width())


if __name__ == "__main__":
    unittest.main()
