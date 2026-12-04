"""Regresiones de medida y pintado de textos independientes del zoom (tanda E22)."""
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from test_dibujo_vista import QT, vista  # noqa: E402
from grafcet.builder import M  # noqa: E402

if QT:
    from PySide6.QtCore import QRectF  # noqa: E402
    from PySide6.QtGui import QColor, QFont, QImage, QPainter  # noqa: E402
    from PySide6.QtWidgets import QApplication, QGraphicsScene, QGraphicsTextItem  # noqa: E402
    from escritorio import diagrama as dg  # noqa: E402
    from escritorio.geometria.acciones import ancho_accion  # noqa: E402
    from escritorio.textos_diagrama import texto_nuevo  # noqa: E402


def _ancho_pintado(texto: str, zoom: float) -> tuple[float, float, float]:
    """Devuelve (ancho_reservado_texto, ancho_caja, ancho_pintado_en_escena) a `zoom`."""
    segs = [{"t": texto}]
    ancho_texto = dg._Pintor.ancho(segs, 15)
    ancho_caja = ancho_accion({"kind": "continuous", "text": segs}, dg._Pintor.ancho)
    escena = QGraphicsScene()
    item = texto_nuevo(dg._html(segs, False), QColor("#000000"), dg._fuente(15, False, False))
    item.setPos(12.0, 10.0)
    escena.addItem(item)
    origen = QRectF(0.0, 0.0, ancho_caja + 40.0, 40.0)
    ancho_px = max(1, int(round(origen.width() * zoom)))
    alto_px = max(1, int(round(origen.height() * zoom)))
    imagen = QImage(ancho_px, alto_px, QImage.Format.Format_ARGB32)
    imagen.fill(QColor("#ffffff"))
    pintor = QPainter(imagen)
    pintor.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
    escena.render(pintor, QRectF(0.0, 0.0, ancho_px, alto_px), origen)
    pintor.end()
    max_x = -1
    for y in range(alto_px):
        for x in range(ancho_px):
            if (imagen.pixel(x, y) & 0x00FFFFFF) != 0x00FFFFFF and x > max_x:
                max_x = x
    pintado = (max_x + 1) / zoom - 12.0
    return ancho_texto, ancho_caja, pintado


@unittest.skipUnless(QT, "sin PySide6")
class TextosIndependientesDelZoom(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qt_pruebas import preparar_fuentes_offscreen
        preparar_fuentes_offscreen()
        cls.app = QApplication.instance() or QApplication([])

    def test_SE2201_texto_de_accion_cabe_con_su_margen_a_varios_zooms(self):
        nombres = (
            "Bomba1",
            "Motor_cinta_WWW",
            "MMMMMMMM",
            "MMMMMMMMMMMMMMMM",
            "Valvula_principal_1",
            "CNT := CNT + 1",
        )
        for nombre in nombres:
            for zoom in (0.50, 0.65, 1.00, 1.50, 2.00):
                with self.subTest(nombre=nombre, zoom=zoom):
                    ancho_txt, ancho_caja, pintado = _ancho_pintado(nombre, zoom)
                    margen_derecho = ancho_caja - (12.0 + pintado)
                    self.assertGreaterEqual(margen_derecho, 9.5)
                    self.assertLessEqual(pintado - ancho_txt, 1.5)

    def test_SE2202_medida_y_pintado_usan_sin_hinting_y_misma_metrica_en_otros_textos(self):
        for tamano, negrita, mono in ((15, False, False), (14, False, False), (13, False, False), (10, True, True)):
            fuente = dg._fuente(tamano, negrita, mono)
            self.assertEqual(fuente.hintingPreference(), QFont.HintingPreference.PreferNoHinting)
        self.assertEqual(dg._letra_comentario().hintingPreference(), QFont.HintingPreference.PreferNoHinting)

        m = (
            M()
            .var("puls_bomba1")
            .var("Motor_cinta_WWW", "output")
            .step("0", True)
            .step("1")
            .trans("t1", ["0"], ["1"], "puls_bomba1")
            .cont("0", "Motor_cinta_WWW")
        )
        v = vista(m, comments={"0": "Comentario largo de prueba"})
        dg._ANCHOS.datos.clear()
        modelo = dg.vista_con_comentarios(v.model)
        vista_dg = dg.VistaDiagrama()
        vista_dg.resize(900, 500)
        vista_dg.mostrar(modelo, v.state())
        ancho_caja_inicial = vista_dg.cajas_acciones[0]["rect"][2]
        for zoom in (0.65, 1.00, 1.50):
            vista_dg.zoom(zoom / vista_dg.escala())
            self.assertAlmostEqual(vista_dg.cajas_acciones[0]["rect"][2], ancho_caja_inicial, places=4)
        for item in vista_dg.scene().items():
            if isinstance(item, QGraphicsTextItem):
                self.assertEqual(item.font().hintingPreference(), QFont.HintingPreference.PreferNoHinting)
                self.assertTrue(item.document().useDesignMetrics())
        segs = [{"t": "Motor_cinta_WWW"}]
        item_prueba = texto_nuevo(dg._html(segs, False), QColor("#000000"), dg._fuente(15, False, False))
        self.assertAlmostEqual(dg._Pintor.ancho(segs, 15), item_prueba.boundingRect().width(), places=4)


if __name__ == "__main__":
    unittest.main()
