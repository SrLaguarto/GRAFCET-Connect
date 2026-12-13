"""Pruebas de la tanda N2-C3a (Ventana flotante y editor de bloques)."""
from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtCore import QPoint, QPointF, QRect, QSize, Qt
    from PySide6.QtWidgets import QApplication, QComboBox, QFormLayout, QWidget
    QT = True
except ImportError:
    QT = False

if QT:
    from tools import hoja_contactos as HC
    from tools.qt_pruebas import preparar_fuentes_offscreen
    from escritorio import estilo
    from escritorio.acciones import ANCHO_LIMITE_TIEMPO
    from escritorio.banda_bloques import BandaBloques
    from escritorio.barra_adaptable import BarraAdaptable
    from escritorio.bloques import Programador
    from escritorio.paneles import EtiquetaElidida
    from test_auditoria_maquetacion import (
        regla_C2,
        regla_C3,
        regla_M1,
        regla_M2,
        regla_R_BAR,
        regla_R_FLO,
        regla_R_ICO,
        regla_R_TAB,
        regla_R_TXT,
    )


@unittest.skipUnless(QT, "requiere PySide6")
class PruebasN2C3aFlotantesYBloques(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        preparar_fuentes_offscreen()
        cls.app = HC.aplicacion()

    def tearDown(self) -> None:
        estilo.activar_escala("normal")
        self.app.processEvents()

    def _contiene_hijos(self, ventana_principal: QWidget, flotante: QWidget) -> None:
        marco_w = QRect(ventana_principal.mapToGlobal(QPoint()), ventana_principal.size())
        geo_fl = flotante.geometry()
        self.assertTrue(marco_w.contains(geo_fl), f"flotante {geo_fl} fuera de ventana {marco_w}")
        for hijo in flotante.findChildren(QWidget):
            if not hijo.isVisible() or hijo.isWindow() or hijo.width() <= 0 or hijo.height() <= 0:
                continue
            r_global = QRect(hijo.mapToGlobal(QPoint()), hijo.size())
            self.assertTrue(
                marco_w.adjusted(-1, -1, 1, 1).contains(r_global),
                f"{type(hijo).__name__}#{hijo.objectName()} {r_global} sobresale de {marco_w}",
            )

    def test_N2C3A_01_IM1_sin_variables_no_sobresale_en_640_y_853_al_150(self) -> None:
        """IM1-27nov + Decisión 10: sin variables, Acción continua y todos sus hijos caben dentro de la ventana."""
        for ancho, alto in ((640, 640), (853, 1019)):
            with self.subTest(tam=(ancho, alto)):
                estilo.activar_escala("grande")
                c = HC.Contexto(ancho, alto)
                try:
                    w = c.w
                    w.nuevo()
                    e = w.edicion
                    s1 = e.ed.add_step("g", "1", True, at=(180, 120))
                    e.cambia()
                    e.pedir_accion = lambda *args: None
                    did = e.anadir_accion(s1)
                    e.accion, e.ver_accion, e.sel = did, True, [s1]
                    e.cambiado.emit()
                    w._abrir_opciones()
                    HC._bombear(10)

                    v = w.flot.principal
                    self.assertTrue(v.isVisible())
                    self.assertEqual(v.titulo.text(), "Propiedades · Acción continua")
                    self.assertEqual(v.l_dest.text(), "Variable:")
                    combo = w.flot.panel.accion.variable
                    self.assertEqual(
                        combo.sizeAdjustPolicy(),
                        QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon,
                    )
                    self._contiene_hijos(w, v)
                finally:
                    c.cerrar()

    def test_N2C3A_02_decision_1_rotulo_variable_unificado_en_todas_las_acciones(self) -> None:
        """Decisión 1, E13, DM-43: el selector se rotula «Variable:» en todos los tipos de acción."""
        for tipo in ("continua", "condicionada", "activacion", "desactivacion", "evento"):
            with self.subTest(tipo=tipo):
                c = HC.Contexto(1280, 720)
                try:
                    HC._flotante(tipo)(c)
                    v = c.w.flot.principal
                    self.assertEqual(v.l_dest.text(), "Variable:")
                    if tipo == "evento":
                        c.w.flot.elegir_parte("accion")
                        HC._bombear(6)
                        self.assertEqual(v.l_dest.text(), "Variable:")
                finally:
                    c.cerrar()

    def test_N2C3A_03_banda_bloques_barra_adaptable_sin_solapes_ni_franja_blanca(self) -> None:
        """H-01, IA4-03, MP-18, MP-42: BarraAdaptable(salto_fila=True) evita solapes en 640 y centra comparadores."""
        fuente = lambda: ({"marcha": ("input", "bool"), "CT": ("internal", "int")}, ["0", "1"])
        prog = Programador(fuente)
        self.addCleanup(prog.close)
        prog.resize(520, 360)
        prog.show()
        HC._bombear(8)

        banda = prog.banda
        self.assertIsInstance(banda._caja_ins, BarraAdaptable)
        self.assertIsInstance(banda._caja_herr, BarraAdaptable)
        self.assertIn("background: transparent", banda.styleSheet())
        self.assertEqual(regla_M2(banda), [])
        self.assertEqual(regla_R_BAR(banda), [])
        self.assertEqual(regla_C3(banda), [])

        # En ancho muy estrecho (como a 640×640), Temporizador y = ≠ < ≥ saltan de fila sin solaparse
        banda.resize(290, banda.height())
        HC._bombear(6)
        b_temp = banda.botones["tiempo"][0]
        b_cmp = banda.botones["comparacion"][0]
        r_temp = QRect(b_temp.mapTo(banda, QPoint()), b_temp.size())
        r_cmp = QRect(b_cmp.mapTo(banda, QPoint()), b_cmp.size())
        self.assertTrue(r_temp.intersected(r_cmp).isEmpty(), (r_temp, r_cmp))
        self.assertEqual(regla_M2(banda), [])
        self.assertEqual(regla_R_BAR(banda), [])

    def test_N2C3A_04_rotulo_banda_elide_conservando_asignacion_e_iconos_deshacer_rehacer(self) -> None:
        """H-10, MP-17/PC-22/E02: rotuloBanda elide con « :=» y Deshacer/Rehacer usan iconos vectoriales."""
        fuente = lambda: ({"Contador_piezas_lote_produccion": ("internal", "int")}, [])
        prog = Programador(fuente, valor=True)
        self.addCleanup(prog.close)
        prog.banda.fijar_prefijo("Contador_piezas_lote_produccion :=")
        prog.resize(420, 320)
        prog.show()
        HC._bombear(6)

        self.assertIsInstance(prog.banda.l_prefijo, EtiquetaElidida)
        self.assertEqual(prog.banda.l_prefijo.toolTip(), "Contador_piezas_lote_produccion :=")
        self.assertEqual(regla_C2(prog.banda), [])
        self.assertEqual(regla_R_TXT(prog.banda), [])

        for boton, nombre in ((prog.b_deshacer, "Deshacer"), (prog.b_rehacer, "Rehacer")):
            self.assertEqual(boton.text(), "")
            self.assertFalse(boton.icon().isNull())
            self.assertEqual(boton.iconSize(), QSize(estilo.ICONO_MENU, estilo.ICONO_MENU))
            self.assertEqual(boton.accessibleName(), nombre)
        self.assertEqual(regla_R_ICO(prog.banda), [])

    def test_N2C3A_05_ayudas_editor_numerico_booleano_y_evento(self) -> None:
        """E14, MP-16, PC-24: ayuda propia del editor numérico y sin pista redundante en la lupa de evento."""
        fuente = lambda: ({"CT": ("internal", "int"), "marcha": ("input", "bool")}, ["1"])
        prog_num = Programador(fuente, valor=True)
        self.addCleanup(prog_num.deleteLater)
        ayuda_num = prog_num.barra_ctx.l_texto.text()
        self.assertNotIn("negar", ayuda_num.lower())
        self.assertNotIn("flanco", ayuda_num.lower())
        self.assertIn("Clic en un bloque para editar", ayuda_num)

        prog_bool = Programador(fuente, valor=False)
        self.addCleanup(prog_bool.deleteLater)
        self.assertLess(len(prog_bool.barra_ctx.l_texto.text()), 100)

        c = HC.Contexto(1280, 720)
        try:
            HC._flotante("evento")(c)
            self.assertEqual(c.w.flot.principal.lupa.pista_esquina, "")
        finally:
            c.cerrar()

    def test_N2C3A_06_popup_variable_no_pisa_borde_ni_sale_de_ventana_flotante(self) -> None:
        """H-16: la lista desplegable de selectorVariableAccion queda dentro del borde y dentro de VentanaFlotante."""
        for ancho, alto in ((640, 640), (1280, 720)):
            with self.subTest(tam=(ancho, alto)):
                c = HC.Contexto(ancho, alto)
                try:
                    HC._popup_combo_variable(c)
                    pop = next(
                        (
                            w for w in QApplication.topLevelWidgets()
                            if w.isVisible() and w.objectName() != "ventanaFlotante"
                            and w is not c.w and w.findChild(QWidget) is not None
                        ),
                        None,
                    )
                    self.assertIsNotNone(pop)
                    self.assertEqual(regla_M1(pop), [])
                    self.assertEqual(regla_R_FLO(pop), [])
                finally:
                    c.cerrar()

    def test_N2C3A_07_catalogo_variables_sin_cortes_y_sin_scroll_sobrante(self) -> None:
        """E12 (MP-14, PC-08): en pantalla amplia cabe el catálogo sin scroll; si desplaza, ninguna fila se corta."""
        casos = (
            (1920, 1032, "transicion", True),
            (1920, 1032, "condicionada", True),
            (853, 1019, "transicion", True),
            (1366, 768, "condicionada", False),
            (640, 640, "transicion", False),
        )
        for ancho, alto, tipo, cabe_entero in casos:
            with self.subTest(tam=(ancho, alto), tipo=tipo):
                c = HC.Contexto(ancho, alto)
                try:
                    HC._flotante(tipo)(c)
                    v = c.w.flot.principal
                    prog = c.w.flot._programador_activo()
                    hallazgos = regla_R_TAB(v)
                    self.assertFalse([h for h in hallazgos if "cortado" in h], hallazgos)
                    if cabe_entero:
                        self.assertEqual(prog._sc_paleta.verticalScrollBar().maximum(), 0)
                        self.assertEqual(hallazgos, [])
                finally:
                    c.cerrar()

    def test_N2C3A_08_lupa_reserva_etapa_y_encuadra_enlace_sin_cortar(self) -> None:
        """IA2-12 y H-14 (lupa): la pastilla «Etapa N» no pisa la acción y Enlace incluye sus extremos."""
        c = HC.Contexto(853, 1019)
        try:
            HC._props_elemento("accion_flotante_larga")(c)
            c.w._abrir_opciones()
            HC._bombear(10)
            lupa = c.w.flot.principal.lupa
            self.assertTrue(bool(lupa.texto_esquina))
            dibujo = lupa.transformar().mapRect(lupa.origen)
            self.assertLessEqual(dibujo.bottom(), lupa.height() - lupa.reserva_inferior() + 2)
        finally:
            c.cerrar()

        c2 = HC.Contexto(1280, 720)
        try:
            HC._props_elemento("enlace")(c2)
            c2.w._abrir_opciones()
            HC._bombear(10)
            e2 = c2.e
            ident = c2.w.flot.panel.ident
            enlace = next(l for l in e2.M["links"] if l["id"] == ident)
            z_sid = e2.zonas_propiedades(enlace["sid"])["elemento"]
            z_tid = e2.zonas_propiedades(enlace["tid"])["elemento"]
            origen = c2.w.flot.principal.lupa.origen
            self.assertTrue(origen.contains(z_sid), (origen, z_sid))
            self.assertTrue(origen.contains(z_tid), (origen, z_tid))
        finally:
            c2.cerrar()

    def test_N2C3A_09_mp19_etiqueta_en_cabecera_ancho_unificado_y_limitada_con_margenes(self) -> None:
        """MP-19 e IA4-18: Etiqueta va en cabecera en etapa/macro/transición, ancho unificado y acción limitada con margen."""
        c = HC.Contexto(1280, 720)
        try:
            HC._flotante("etapa")(c)
            v = c.w.flot.principal
            p = c.w.flot.panel
            ancho_etapa = v.width()
            self.assertTrue(v.caja_etiqueta.isVisible())
            self.assertIs(p.s_etiqueta.parentWidget(), v.caja_etiqueta)
            self.assertTrue(p.s_etiqueta.isVisible())

            HC._flotante("transicion")(c)
            self.assertEqual(v.width(), ancho_etapa)
            self.assertTrue(v.caja_etiqueta.isVisible())
            self.assertTrue(p.t_etiqueta.isVisible())
            self.assertFalse(p.s_etiqueta.isVisible())

            # Proyecto nuevo: cada `_flotante` vuelve a poner el ejemplo en el mismo lienzo, y desde ENL4
            # (P-IMP-242) no se puede añadir una acción encima de las copias anteriores.
            c.e.ed.dirty = False
            c.w.nuevo()
            c.e = c.w.edicion
            c.e.pedir_texto = lambda titulo, etiqueta, actual: actual
            HC._props_elemento("accion_limitada")(c)
            c.w._abrir_opciones()
            HC._bombear(8)
            acc = p.accion
            form = acc.findChild(QFormLayout)
            self.assertIsNotNone(form)
            self.assertGreaterEqual(form.contentsMargins().left(), estilo.E4)
            self.assertLessEqual(acc.limite.maximumWidth(), ANCHO_LIMITE_TIEMPO)
        finally:
            c.cerrar()


if __name__ == "__main__":
    unittest.main()
