"""Pruebas de aceptación de la tanda N2-C3b (Contenido de Propiedades: Decisiones 5 y 7, E05, H-06,
H-14 título, H-15, IA4-01, IA4-09, IA4-19, MP-20/PC-28, MP-21/PC-27 y limpieza N1 de `_columna`)."""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if Path("C:/Windows/Fonts").is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

try:
    from PySide6.QtCore import QPointF
    from PySide6.QtWidgets import QFormLayout
    from escritorio import estilo, mensajes
    from escritorio.partes_propiedades import CampoComentario
    from escritorio.remates_propiedades import PAGINAS_COLUMNA_ABIERTA, RematesAccion
    from tools import hoja_contactos as HC
    from test_auditoria_maquetacion import regla_R_BAR, regla_R_TAB, regla_R_TXT
    QT = True
except ImportError:
    QT = False


@unittest.skipUnless(QT, "requiere PySide6")
class PruebasN2C3bPropiedades(unittest.TestCase):
    def setUp(self) -> None:
        HC.aplicacion()

    def test_N2C3B_01_decision_5_comentario_etapa_y_macro_en_varias_lineas(self) -> None:
        """Decisión 5, E05, H-26: el comentario de etapa y macroetapa es multilínea y abre por el principio."""
        largo = (
            "Reposo inicial: espera pieza en entrada y condiciones de seguridad listas antes de arrancar "
            "la secuencia principal de transporte y clasificación en estación intermedia"
        )
        for ancho, alto in ((640, 640), (853, 1019), (1920, 1032)):
            with self.subTest(tam=(ancho, alto)):
                c = HC.Contexto(ancho, alto)
                try:
                    HC._edicion(c)
                    sid = c.ids["etapas"][0]
                    c.e.poner_comentario(sid, largo)
                    c.e.seleccionar([sid])
                    c.w._abrir_opciones()
                    HC._bombear(10)
                    p = c.w.flot.panel
                    v = c.w.flot.principal
                    self.assertIsInstance(p.s_comentario, CampoComentario)
                    self.assertIsInstance(p.m_comentario, CampoComentario)
                    self.assertEqual(p.s_comentario.text(), largo)
                    self.assertEqual(p.s_comentario.textCursor().position(), 0)
                    self.assertEqual(p.s_comentario.verticalScrollBar().value(), 0)
                    self.assertGreater(p.s_comentario.height(), estilo.ALTO_CONTROL_COMPACTO)
                    self.assertEqual(regla_R_TXT(v), [])
                finally:
                    c.cerrar()

    def test_N2C3B_02_decision_7_tipo_etapa_e_inicial_y_encapsulante(self) -> None:
        """Decisión 7 e IA4-09 (ARQ06): «Tipo» (Etapa/Encapsulante/Macroetapa) + casilla «Inicial»."""
        c = HC.Contexto(1280, 720)
        try:
            HC._edicion(c)
            enc = c.e.poner_etapa(QPointF(HC.SX + 420, 320), tipo="enclosing")
            c.e.seleccionar([enc])
            c.w._abrir_opciones()
            HC._bombear(8)
            p = c.w.flot.panel
            v = c.w.flot.principal
            self.assertEqual(p.titulo.text(), "Propiedades · Encapsulante")
            self.assertEqual(v.titulo.text(), "Propiedades · Encapsulante")
            self.assertIs(p.s_etiqueta.parentWidget(), v.caja_etiqueta)
            self.assertEqual(
                [p.s_tipo.itemText(i) for i in range(p.s_tipo.count())],
                ["Etapa", "Encapsulante", "Macroetapa"],
            )
            self.assertEqual(p.s_tipo.currentText(), "Encapsulante")
            self.assertFalse(p.s_inicial.isChecked())
            p.s_inicial.click()
            HC._bombear(4)
            self.assertTrue(c.e.ed.get(enc)["initial"])
            self.assertEqual(c.e.ed.get(enc)["kind"], "enclosing")
            idx_ord = p.s_tipo.findData("ordinary")
            p.s_tipo.setCurrentIndex(idx_ord)
            p.s_tipo.activated.emit(idx_ord)
            HC._bombear(4)
            self.assertEqual(c.e.ed.get(enc)["kind"], "ordinary")
            self.assertEqual(p.titulo.text(), "Propiedades · Etapa")
        finally:
            c.cerrar()

    def test_N2C3B_03_barra_o_y_barra_y_desde_datos(self) -> None:
        """IA4-01 (ARQ06 barra_O): la barra O describe alternativa (trazo simple, O) y no simultaneidad Y."""
        c = HC.Contexto(1280, 720)
        try:
            HC._edicion(c)
            by = c.e.poner_barra(QPointF(HC.SX + 260, 120), "Y")
            bo = c.e.poner_barra(QPointF(HC.SX + 260, 260), "O")
            c.e.seleccionar([by])
            c.w._abrir_opciones()
            HC._bombear(6)
            self.assertIn("Simultaneidad", c.w.props.b_tipo.text())
            self.assertIn("Y)", c.w.props.b_tipo.text())

            c.e.seleccionar([bo])
            c.w._abrir_opciones()
            HC._bombear(6)
            txt_o = c.w.props.b_tipo.text()
            self.assertNotIn("Simultaneidad", txt_o)
            self.assertNotIn("doble trazo", txt_o)
            self.assertIn("Alternativa", txt_o)
            self.assertIn("O)", txt_o)
            self.assertIn("alternativa", c.w.props.titulo.text().lower())
        finally:
            c.cerrar()

    def test_N2C3B_04_titulo_expansion_recinto_y_parcial(self) -> None:
        """H-14 (ARQ06 expansion_titulo): el título distingue Expansión, Recinto y Grafcet parcial."""
        c = HC.Contexto(1280, 720)
        try:
            HC._edicion(c)
            mid = c.e.poner_macro(QPointF(HC.SX + 420, 120))
            info = c.e.ed.macro_info(mid)
            for exp_id in (info.partial, info.expansion):
                c.e.seleccionar([exp_id])
                c.w._abrir_opciones()
                HC._bombear(6)
                self.assertEqual(c.w.props.titulo.text(), "Propiedades · Expansión")
                self.assertEqual(c.w.flot.principal.titulo.text(), "Propiedades · Expansión")

            pid = c.e.poner_parcial(QPointF(HC.SX + 420, 420))
            c.e.seleccionar([pid])
            c.w._abrir_opciones()
            HC._bombear(6)
            self.assertEqual(c.w.props.titulo.text(), "Propiedades · Grafcet parcial")
        finally:
            c.cerrar()

    def test_N2C3B_05_h06_aviso_formula_margen_y_reserva_en_marco_ventana(self) -> None:
        """H-06: cajaAvisoFormula deja >= 6 px verticales al botón, sin fondo blanco y sin scroll en 1920×1032."""
        preparar = dict(HC.PANTALLAS)["props_crear_faltan"]
        for ancho, alto in ((640, 640), (853, 1019), (1920, 1032)):
            with self.subTest(tam=(ancho, alto)):
                c = HC.Contexto(ancho, alto)
                try:
                    preparar(c)
                    v = c.w.flot.principal
                    p = c.w.flot.panel
                    self.assertTrue(p.caja_formula.isVisible())
                    self.assertTrue(p.t_crear.isVisible())
                    self.assertGreaterEqual(p.caja_formula.height(), p.t_crear.height() + 12)
                    self.assertFalse(p.t_estado.autoFillBackground())
                    self.assertEqual(regla_R_BAR(v), [])
                    if alto >= 1000:
                        self.assertEqual(p.prog._sc_paleta.verticalScrollBar().maximum(), 0)
                        self.assertEqual(regla_R_TAB(v), [])
                finally:
                    c.cerrar()

    def test_N2C3B_06_h15_mp20_pc28_tarjeta_macro_sin_franjas_ni_repeticion(self) -> None:
        """H-15, MP-20, PC-28: tarjeta macro transparente, botón de altura Carbon y título sin repetir M1."""
        c = HC.Contexto(1366, 768)
        try:
            HC._edicion(c)
            mid = c.e.poner_macro(QPointF(500, 200))
            c.e.seleccionar([mid])
            c.w._abrir_opciones()
            HC._bombear(8)
            p = c.w.flot.panel
            v = c.w.flot.principal
            self.assertIs(p.m_etiqueta.parentWidget(), v.caja_etiqueta)
            self.assertEqual(p.ficha_izq.texto.text(), "Macroetapa M1 · entrada E1 · salida S1")
            self.assertNotIn("expansión M1", p.ficha_izq.texto.text())
            self.assertFalse(p.ficha_izq.autoFillBackground())
            self.assertFalse(p.ficha_izq.caja.autoFillBackground())
            boton = p.ficha_izq.botones["Encuadrar la expansión"]
            self.assertGreaterEqual(boton.height(), estilo.ALTO_CONTROL_COMPACTO)
            self.assertLessEqual(p.tarjeta_macro.width(), 520)
        finally:
            c.cerrar()

    def test_N2C3B_07_ia4_19_orden_forzado_sin_textos_repetidos(self) -> None:
        """IA4-19: la orden incompleta separa qué falta (arriba) de una única instrucción adaptada (abajo)."""
        self.assertEqual(
            mensajes.resumen_orden_incompleta("", "G?{?}", ["parcial destino", "forma"]),
            "Sin unir a una etapa · G?{?} · Falta: parcial destino, forma.",
        )
        self.assertEqual(
            mensajes.instruccion_orden_incompleta(False, ["parcial destino", "forma"]),
            "No se simula todavía. Configura el destino y la forma. Después, arrastra la orden a una etapa.",
        )
        self.assertNotIn(
            "arrastra la orden a una etapa",
            mensajes.instruccion_orden_incompleta(True, ["parcial destino", "forma"]),
        )
        c = HC.Contexto(1280, 720)
        try:
            HC._edicion(c)
            c.e.colocar("forzado", QPointF(480, 180))
            c.w._abrir_opciones()
            HC._bombear(6)
            p = c.w.flot.panel
            arriba = p.ficha_izq.texto.text()
            abajo = p.l_vacio.text()
            self.assertNotIn("no se simula", arriba.lower())
            self.assertIn("No se simula", abajo)
            self.assertIn("Configura el destino y la forma", abajo)
        finally:
            c.cerrar()

    def test_N2C3B_08_mp21_pc27_espaciado_formulario_y_limpieza_n1(self) -> None:
        """MP-21/PC-27 y limpieza N1: 12 px entre etiqueta y campo, sin apaño provisional de `_columna`."""
        c = HC.Contexto(1280, 720)
        try:
            HC._flotante("etapa")(c)
            p = c.w.flot.panel
            self.assertEqual(p._remates_accion._columna.__func__, RematesAccion._columna)
            for pag in ("etapa", "macro", "orden", "marco", "transicion", "accion"):
                self.assertIn(pag, PAGINAS_COLUMNA_ABIERTA)
            forms = [
                p.s_tipo.parentWidget().layout().itemAt(0).layout(),
                p.m_formulario.layout(),
            ]
            for form in forms:
                self.assertIsInstance(form, QFormLayout)
                self.assertEqual(form.horizontalSpacing(), estilo.E3)
                self.assertEqual(form.verticalSpacing(), estilo.E2)
        finally:
            c.cerrar()


if __name__ == "__main__":
    unittest.main()
