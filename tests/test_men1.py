"""Pruebas de la tanda MEN1: una sola fila resaltada y sin flechas de desplazamiento automático en desplegables."""
from __future__ import annotations

import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if Path("C:/Windows/Fonts").is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")

try:
    from PySide6.QtCore import QPoint, QPointF, Qt
    from PySide6.QtGui import QColor, QCursor, QMouseEvent, QWheelEvent
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QComboBox, QStyle, QStyleOptionComboBox, QVBoxLayout, QWidget
    QT = True
except ImportError:
    QT = False

if QT:
    from escritorio import estilo, estilo_botones
    from escritorio.componentes_comunes import DesplegableAcotado, acotar_desplegable
    from escritorio.menu_variable import ComboMenu, ROL_PAPEL


def _bombear(n: int = 5) -> None:
    app = QApplication.instance()
    for _ in range(n):
        app.processEvents()


def _aplicacion() -> QApplication:
    from tools.qt_pruebas import preparar_fuentes_offscreen
    preparar_fuentes_offscreen()
    app = QApplication.instance() or QApplication([])
    estilo_botones.instalar(app)
    return app


def _poblar_combo_menu(combo: ComboMenu, total: int = 25) -> None:
    combo.addItem("Salidas", None)
    combo.model().item(0).setEnabled(False)
    for i in range(total):
        nombre = f"var{i:02d}"
        combo.addItem(nombre, nombre)
        combo.setItemData(combo.count() - 1, "output", ROL_PAPEL)


def _scrollers_visibles(combo: QComboBox) -> list[object]:
    marco = combo.view().parentWidget()
    if marco is None:
        return []
    return [
        w for w in marco.children()
        if w.isWidgetType() and "Scroller" in w.metaObject().className() and w.isVisible()
    ]


def _filas_pintadas_resaltadas(vista) -> list[int]:
    vp = vista.viewport()
    imagen = vp.grab().toImage()

    acento = QColor(estilo.ACENTO_SUAVE)
    superficie = QColor(estilo.SUPERFICIE)
    resaltadas = []
    for fila in range(vista.model().rowCount()):
        ind = vista.model().index(fila, 0)
        if vista.isRowHidden(fila) or not (ind.flags() & Qt.ItemFlag.ItemIsEnabled):
            continue
        rect = vista.visualRect(ind)
        if not rect.isValid() or not vp.rect().contains(rect.center()):
            continue
        muestra = QPoint(max(rect.left() + 6, rect.right() - 10), rect.top() + 3)
        color = imagen.pixelColor(muestra)
        if color == acento:
            resaltadas.append(fila)
        else:
            assert color == superficie, (fila, color.name(), superficie.name())
    return resaltadas


@unittest.skipUnless(QT, "requiere PySide6")
class PruebasMen1(unittest.TestCase):
    def setUp(self) -> None:
        self.app = _aplicacion()

    def _crear_en_ventana(self, combo: QComboBox) -> QWidget:
        cont = QWidget()
        cont.setStyleSheet(estilo.hoja_global())
        lay = QVBoxLayout(cont)
        lay.addWidget(combo)
        cont.resize(320, 120)
        cont.move(80, 80)
        cont.show()
        self.addCleanup(cont.close)
        _bombear()
        return cont

    def test_MEN1_01_una_sola_fila_resaltada_al_desplazar_con_rueda_o_flechas(self) -> None:
        combo = ComboMenu()
        _poblar_combo_menu(combo, 25)
        combo.setCurrentIndex(2)
        self._crear_en_ventana(combo)

        combo.showPopup()
        self.addCleanup(combo.hidePopup)
        _bombear()
        vista = combo.view()
        vp = vista.viewport()

        p = vista.visualRect(vista.model().index(5, 0)).center()
        QCursor.setPos(vp.mapToGlobal(p))
        ev_mov = QMouseEvent(
            QMouseEvent.Type.MouseMove,
            QPointF(p),
            QPointF(vp.mapToGlobal(p)),
            Qt.MouseButton.NoButton,
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
        )
        QApplication.sendEvent(vp, ev_mov)
        _bombear()
        self.assertEqual(vista.currentIndex().row(), 5)
        self.assertEqual(_filas_pintadas_resaltadas(vista), [5])

        ev_rueda = QWheelEvent(
            QPointF(p),
            QPointF(vp.mapToGlobal(p)),
            QPoint(0, 0),
            QPoint(0, -120),
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
            Qt.ScrollPhase.NoScrollPhase,
            False,
        )
        QApplication.sendEvent(vp, ev_rueda)
        _bombear()
        self.assertGreater(vista.verticalScrollBar().value(), 0)
        bajo_puntero = vista.indexAt(p).row()
        self.assertNotEqual(bajo_puntero, 5)
        self.assertEqual(_filas_pintadas_resaltadas(vista), [5])

        QTest.keyClick(vista, Qt.Key.Key_Down)
        _bombear()
        self.assertEqual(vista.currentIndex().row(), 6)
        self.assertEqual(_filas_pintadas_resaltadas(vista), [6])

    def test_MEN1_02_raton_teclado_intro_esc_y_filtro_en_combomenu(self) -> None:
        combo = ComboMenu()
        _poblar_combo_menu(combo, 25)
        combo.setCurrentIndex(1)
        self._crear_en_ventana(combo)

        combo.showPopup()
        _bombear()
        vista = combo.view()
        vp = vista.viewport()
        p4 = vista.visualRect(vista.model().index(4, 0)).center()
        ev_mov = QMouseEvent(
            QMouseEvent.Type.MouseMove,
            QPointF(p4),
            QPointF(vp.mapToGlobal(p4)),
            Qt.MouseButton.NoButton,
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier,
        )
        QApplication.sendEvent(vp, ev_mov)
        _bombear()
        self.assertEqual(vista.currentIndex().row(), 4)

        QTest.keyClick(vista, Qt.Key.Key_Down)
        _bombear()
        self.assertEqual(vista.currentIndex().row(), 5)
        QTest.keyClick(vista, Qt.Key.Key_Return)
        _bombear()
        self.assertFalse(vista.isVisible())
        self.assertEqual(combo.currentIndex(), 5)
        self.assertEqual(combo.currentData(), "var04")

        combo.showPopup()
        _bombear()
        QTest.keyClicks(vista, "12")
        _bombear()
        self.assertEqual(combo.filtro_menu.filtro, "12")
        self.assertEqual(vista.currentIndex().data(Qt.ItemDataRole.UserRole), "var12")
        QTest.keyClick(vista, Qt.Key.Key_Backspace)
        _bombear()
        self.assertEqual(combo.filtro_menu.filtro, "1")
        QTest.keyClick(vista, Qt.Key.Key_Escape)
        _bombear()
        self.assertFalse(vista.isVisible())
        self.assertEqual(combo.currentIndex(), 5)

        combo.showPopup()
        _bombear()
        QTest.keyClicks(vista, "12")
        _bombear()
        QTest.keyClick(vista, Qt.Key.Key_Return)
        _bombear()
        self.assertFalse(vista.isVisible())
        self.assertEqual(combo.currentData(), "var12")

    def test_MEN1_03_sin_flechas_autoscroll_en_combomenu_y_desplegable_acotado(self) -> None:
        menu = ComboMenu()
        _poblar_combo_menu(menu, 30)
        menu.setCurrentIndex(16)
        self._crear_en_ventana(menu)

        desp = DesplegableAcotado()
        desp.addItems([f"Opción {i:02d}" for i in range(30)])
        desp.setCurrentIndex(16)
        self._crear_en_ventana(desp)

        suelto = DesplegableAcotado()
        suelto.addItems([f"Suelta {i:02d}" for i in range(30)])
        suelto.setCurrentIndex(16)
        suelto.resize(220, estilo.ALTO_CONTROL)
        suelto.move(100, 100)
        suelto.show()
        self.addCleanup(suelto.close)
        _bombear()

        acotado = QComboBox()
        acotado.addItems([f"Elemento {i:02d}" for i in range(30)])
        acotado.setCurrentIndex(16)
        acotar_desplegable(acotado)
        self._crear_en_ventana(acotado)

        for combo, fila_elegida in ((menu, 16), (desp, 16), (suelto, 16), (acotado, 16)):
            opcion = QStyleOptionComboBox()
            combo.initStyleOption(opcion)
            self.assertEqual(
                combo.style().styleHint(QStyle.StyleHint.SH_ComboBox_Popup, opcion, combo),
                0,
                combo,
            )
            combo.showPopup()
            _bombear()
            vista = combo.view()
            barra = vista.verticalScrollBar()
            marco = vista.window()
            self.assertEqual(_scrollers_visibles(combo), [], combo)
            self.assertTrue(barra.isVisible(), combo)
            self.assertGreater(barra.maximum(), 0, combo)
            self.assertLessEqual(marco.height(), estilo.ALTO_MAX_DESPLEGABLE + 2, combo)
            rect_elegida = vista.visualRect(vista.model().index(fila_elegida, 0))
            self.assertTrue(vista.viewport().rect().intersects(rect_elegida), combo)
            if combo is menu:
                caja_abajo = combo.mapToGlobal(QPoint(0, 0)).y() + combo.height()
                self.assertEqual(marco.y(), caja_abajo)
            combo.hidePopup()
            _bombear()


if __name__ == "__main__":
    unittest.main()
