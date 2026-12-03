"""Pruebas de la tanda N2-C1 (Diálogos): unificación en DialogoBase, maquetación, textos y avisos."""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtCore import QPoint, QRect, Qt
    from PySide6.QtWidgets import (
        QApplication,
        QDialogButtonBox,
        QFormLayout,
        QInputDialog,
        QLabel,
        QMessageBox,
        QPushButton,
        QWidget,
    )
    QT = True
except ImportError:
    QT = False

if QT:
    from conexion.configuracion import Configuracion
    from conexion.uniones import Union
    from grafcet.editor import Editor, new_grafcet_document
    from tools.qt_pruebas import preparar_fuentes_offscreen
    from escritorio import estilo, propiedades_archivo as pa
    from escritorio.aviso_version import DialogoVersionNueva
    from escritorio.componentes_comunes import DesplegableAcotado
    from escritorio.dialogo_base import DialogoBase
    from escritorio.edicion import Edicion
    from escritorio.estilo_dialogos import ANCHO_MIN_ENTRADA, instalar_dialogos_qt
    from escritorio.hojas import CrearHoja
    from escritorio.leyenda import Leyenda
    from escritorio.otra_escena import DialogoOtraEscena, OtraEscena
    from escritorio.ventana.constantes import ICONO_PROGRAMA
    from escritorio.ventana.dialogos import AcercaDe, DialogoForzado
    from test_auditoria_maquetacion import regla_C1, regla_R_DLG, regla_R_TXT


@unittest.skipUnless(QT, "requiere PySide6")
class PruebasN2C1Dialogos(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        preparar_fuentes_offscreen()
        cls.app = QApplication.instance() or QApplication([])

    def tearDown(self) -> None:
        estilo.activar_escala("normal")
        self.app.processEvents()

    def _madre(self, ancho: int, alto: int) -> QWidget:
        w = QWidget()
        w.setGeometry(0, 0, ancho, alto)
        w.show()
        self.app.processEvents()
        self.addCleanup(w.close)
        self.addCleanup(w.deleteLater)
        return w

    def _edicion_vacia(self, titulo: str = "Prueba") -> Edicion:
        ed = Edicion(Editor(new_grafcet_document("p")), titulo)
        self.addCleanup(ed.deleteLater)
        return ed

    def _datos_forzado_prueba(self) -> dict:
        return {
            "origen": "E1",
            "destinos": [("p1", "recinto Recinto R"), ("p2", "recinto S"), ("p3", "expansión de M1")],
            "formas": [
                ("explicit", "Explícita"),
                ("current", "La situación actual"),
                ("empty", "Vacía"),
                ("initial", "Inicial"),
            ],
            "etapas": {"p1": [("s1", "A"), ("s2", "B")], "p2": [("s3", "C")], "p3": [("s4", "E1")]},
        }

    def _propiedades_prueba(self) -> pa.Propiedades:
        return pa.Propiedades(
            nombre="proyecto_largo.grafnet",
            ruta="C:/Usuarios/Prueba/Documentos/GRAFCET Connect/GRAFCET/proyecto_largo.grafnet",
            autor="Ana",
            creado="27/11/2026 09:15",
            modificado="27/11/2026 10:30",
            version_creacion="1.1.8",
            version_guardado="1.1.8",
            formato="1",
            sello="Firmado con esta versión de GRAFCET Connect (clave de desarrollo)",
            algoritmo=pa.ALGORITMO,
            huella="0123 4567 89ab cdef",
            programa="GRAFCET Connect 1.1.8 (versión de desarrollo)",
            instalado="Sin instalar",
        )

    def _controlador_otra_escena(self, madre: QWidget):
        ed = self._edicion_vacia("Prueba")
        v1 = ed.ed.add_variable("s_antigua", "input", {"kind": "bool"})
        ed.cambia()
        panel = QWidget(madre)
        panel.setGeometry(0, 0, madre.width(), madre.height())
        panel.config = Configuracion()
        panel.config.uniones = [Union(v1, "ant1", "Sensor antiguo", "Bit", "input")]
        panel.doc = ed.ed.model
        panel.escala = estilo.ESCALA
        panel.actualizar = lambda modelo: setattr(panel, "doc", modelo)
        ctrl = type(
            "ControladorStub",
            (),
            {
                "panel": panel,
                "edicion": ed,
                "catalogo": [],
                "historial": [],
                "aplicar": staticmethod(lambda: None),
                "dibujar": staticmethod(lambda: None),
            },
        )()
        return ctrl

    def test_N2C1_01_acerca_de_dialogo_base_enlaces_petroleo_y_sin_corte(self) -> None:
        """E01, H-13, E18: AcercaDe hereda DialogoBase, muestra licencias completas al 150 % y enlaces petróleo."""
        for escala, ancho, alto in (("normal", 1366, 768), ("grande", 1920, 1032), ("grande", 640, 640)):
            with self.subTest(escala=escala, tam=(ancho, alto)):
                estilo.activar_escala(escala)
                madre = self._madre(ancho, alto)
                dlg = AcercaDe(madre)
                self.addCleanup(dlg.close)
                dlg.show()
                self.app.processEvents()

                self.assertIsInstance(dlg, DialogoBase)
                self.assertIn(f"color:{estilo.ACENTO}", dlg.l_licencia.text())
                self.assertIn("Basado en IEC 60848", " ".join(lb.text() for lb in dlg.findChildren(QLabel)))
                self.assertTrue(dlg.b_fallo.property("primario"))
                self.assertEqual(dlg.pie.boton_aceptar.text(), "Cerrar")
                self.assertEqual(dlg.pie.boton_aceptar.height(), estilo.ALTO_ESTANDAR)
                self.assertEqual(regla_R_TXT(dlg), [])
                self.assertEqual(regla_R_DLG(dlg, (ancho, alto)), [])
                self.assertTrue(madre.frameGeometry().contains(QRect(dlg.pos(), dlg.size())))

    def test_N2C1_02_propiedades_archivo_un_formulario_sin_scroll_innecesario_y_textos(self) -> None:
        """E09, PC-29, MP-39, IA2-23: PropiedadesArchivo alinea columnas, evita scroll sobrante y normaliza textos."""
        for escala, ancho, alto in (("normal", 1366, 768), ("grande", 1920, 1032), ("grande", 640, 640)):
            with self.subTest(escala=escala, tam=(ancho, alto)):
                estilo.activar_escala(escala)
                madre = self._madre(ancho, alto)
                dlg = pa.PropiedadesArchivo(self._propiedades_prueba(), madre)
                self.addCleanup(dlg.close)
                dlg.show()
                self.app.processEvents()

                self.assertIsInstance(dlg, DialogoBase)
                forms = dlg.contenedor_contenido.findChildren(QFormLayout)
                self.assertEqual(len(forms), 1)
                textos = {lb.text() for lb in dlg.findChildren(QLabel)}
                self.assertIn("Última versión que lo guardó", textos)
                self.assertIn("Instalación", textos)
                self.assertIn("Sin instalar", textos)
                self.assertNotIn("Instalado el", textos)
                self.assertEqual(regla_R_DLG(dlg, (ancho, alto)), [])
                self.assertEqual(regla_R_TXT(dlg), [])
                self.assertTrue(madre.frameGeometry().contains(QRect(dlg.pos(), dlg.size())))
                if alto >= 768:
                    self.assertFalse(dlg.area_scroll.verticalScrollBar().isVisible())

    def test_N2C1_03_leyenda_dialogo_base_pie_margenes_y_sin_desborde(self) -> None:
        """MP-40, H-25, E18: Leyenda hereda DialogoBase, lleva pie «Cerrar», márgenes 16 px y cabe en 640×640."""
        for escala, ancho, alto in (("normal", 1366, 768), ("grande", 1920, 1032), ("grande", 640, 640)):
            with self.subTest(escala=escala, tam=(ancho, alto)):
                estilo.activar_escala(escala)
                madre = self._madre(ancho, alto)
                dlg = Leyenda(madre)
                self.addCleanup(dlg.close)
                dlg.show()
                self.app.processEvents()

                self.assertIsInstance(dlg, DialogoBase)
                margenes = dlg.cuerpo.contentsMargins()
                self.assertEqual(margenes.left(), estilo.E4)
                self.assertGreaterEqual(margenes.bottom(), estilo.E3)
                self.assertEqual(dlg.pie.boton_aceptar.text(), "Cerrar")
                self.assertEqual(dlg.pie.boton_aceptar.height(), estilo.ALTO_ESTANDAR)
                self.assertEqual(regla_R_DLG(dlg, (ancho, alto)), [])
                self.assertTrue(madre.frameGeometry().contains(QRect(dlg.pos(), dlg.size())))

    def test_N2C1_04_crear_hoja_dialogo_base_pie_y_combos_acotados(self) -> None:
        """IA2-16, E18, C1: CrearHoja en DialogoBase con Cancelar | Crear hoja (32 px) y DesplegableAcotado."""
        ed = self._edicion_vacia("Plano")
        for escala, ancho, alto in (("normal", 1366, 768), ("grande", 1920, 1032), ("grande", 640, 640)):
            with self.subTest(escala=escala, tam=(ancho, alto)):
                estilo.activar_escala(escala)
                madre = self._madre(ancho, alto)
                dlg = CrearHoja(ed, madre)
                self.addCleanup(dlg.close)
                dlg.show()
                self.app.processEvents()

                self.assertIsInstance(dlg, DialogoBase)
                for combo in (dlg.destino, dlg.formato, dlg.orientacion, dlg.plantilla):
                    self.assertIsInstance(combo, DesplegableAcotado)
                self.assertEqual(dlg.pie.boton_cancelar.text(), "Cancelar")
                self.assertEqual(dlg.pie.boton_aceptar.text(), "Crear hoja")
                self.assertLess(dlg.pie.boton_cancelar.x(), dlg.pie.boton_aceptar.x())
                self.assertTrue(dlg.pie.boton_aceptar.property("primario"))
                self.assertEqual(dlg.pie.boton_aceptar.height(), estilo.ALTO_ESTANDAR)
                self.assertEqual(regla_C1(dlg), [])
                self.assertEqual(regla_R_DLG(dlg, (ancho, alto)), [])
                self.assertTrue(madre.frameGeometry().contains(QRect(dlg.pos(), dlg.size())))

    def test_N2C1_05_otra_escena_acciones_en_misma_fila_del_pie(self) -> None:
        """IA2-17, H-12, E18: DialogoOtraEscena alinea «Quitar uniones marcadas» y «Cerrar» en el mismo pie."""
        madre = self._madre(683, 640)
        ctrl = self._controlador_otra_escena(madre)
        dlg = DialogoOtraEscena(ctrl)
        self.addCleanup(dlg.close)
        dlg.show()
        self.app.processEvents()

        self.assertIsInstance(dlg, DialogoBase)
        b_quitar = dlg.grupo.b_quitar
        b_cerrar = dlg.pie.boton_aceptar
        self.assertEqual(b_quitar.text(), "Quitar uniones marcadas")
        self.assertEqual(b_cerrar.text(), "Cerrar")
        self.assertIs(b_quitar.parentWidget(), dlg.pie)
        y_quitar = b_quitar.mapTo(dlg, QPoint(0, 0)).y()
        y_cerrar = b_cerrar.mapTo(dlg, QPoint(0, 0)).y()
        self.assertLessEqual(abs(y_quitar - y_cerrar), 2)
        self.assertEqual(b_quitar.height(), estilo.ALTO_ESTANDAR)
        self.assertEqual(b_cerrar.height(), estilo.ALTO_ESTANDAR)
        self.assertEqual(regla_R_DLG(dlg, (683, 640)), [])
        self.assertTrue(madre.frameGeometry().contains(QRect(dlg.pos(), dlg.size())))

        embebido = OtraEscena(ctrl)
        self.addCleanup(embebido.deleteLater)
        self.assertEqual(embebido.b_quitar.text(), "Quitar uniones marcadas")
        self.assertIs(embebido.b_quitar.parentWidget(), embebido.contenido)

    def test_N2C1_06_dialogo_version_nueva_en_dialogo_base_con_botones_32px(self) -> None:
        """H-26, E18: DialogoVersionNueva usa DialogoBase con pie de 32 px y respeta el tamaño de la madre."""
        for escala, ancho, alto in (("normal", 1366, 768), ("grande", 640, 640)):
            with self.subTest(escala=escala, tam=(ancho, alto)):
                estilo.activar_escala(escala)
                madre = self._madre(ancho, alto)
                dlg = DialogoVersionNueva(madre, "1.1.8", "2.0.0", "https://example.org/descarga", ICONO_PROGRAMA)
                self.addCleanup(dlg.close)
                dlg.show()
                self.app.processEvents()

                self.assertIsInstance(dlg, DialogoBase)
                self.assertEqual(dlg.b_ahora_no.height(), estilo.ALTO_ESTANDAR)
                self.assertEqual(dlg.b_descargar.height(), estilo.ALTO_ESTANDAR)
                self.assertTrue(dlg.b_descargar.property("primario"))
                self.assertEqual(regla_R_DLG(dlg, (ancho, alto)), [])
                self.assertTrue(madre.frameGeometry().contains(QRect(dlg.pos(), dlg.size())))

    def test_N2C1_07_dialogo_forzado_pie_a_sangre_y_sin_prefijo_recinto_duplicado(self) -> None:
        """H-12, DM-21, E18: DialogoForzado en DialogoBase limpia «recinto Recinto R» y conserva «recinto S»."""
        madre = self._madre(640, 640)
        dlg = DialogoForzado(madre, self._datos_forzado_prueba())
        self.addCleanup(dlg.close)
        dlg.show()
        self.app.processEvents()

        self.assertIsInstance(dlg, DialogoBase)
        self.assertIsInstance(dlg.destino, DesplegableAcotado)
        etiquetas = [dlg.destino.itemText(i) for i in range(dlg.destino.count())]
        self.assertEqual(etiquetas, ["Recinto R", "recinto S", "expansión de M1"])
        self.assertEqual(dlg.pie.width(), dlg.width())
        self.assertEqual(regla_R_DLG(dlg, (640, 640)), [])
        self.assertTrue(madre.frameGeometry().contains(QRect(dlg.pos(), dlg.size())))

    def test_N2C1_08_qinputdialog_tiene_ancho_comodo_y_combo_acotado(self) -> None:
        """H-11: _EstiloDialogosQt da a QInputDialog ancho mínimo cómodo y acota el combo sin errores."""
        instalar_dialogos_qt()
        madre = self._madre(1280, 720)
        dlg = QInputDialog(madre)
        dlg.setWindowTitle("Renombrar")
        dlg.setLabelText("Nombre")
        dlg.setTextValue("E1")
        self.addCleanup(dlg.close)
        dlg.show()
        self.app.processEvents()

        self.assertGreaterEqual(dlg.width(), ANCHO_MIN_ENTRADA)
        caja = dlg.findChild(QDialogButtonBox)
        self.assertIsNotNone(caja)
        botones = {b.text(): b for b in caja.buttons() if isinstance(b, QPushButton)}
        self.assertLess(botones["Cancelar"].x(), botones["Aceptar"].x())
        self.assertEqual(botones["Aceptar"].height(), estilo.ALTO_ESTANDAR)
        self.assertTrue(madre.frameGeometry().contains(QRect(dlg.pos(), dlg.size())))

        dlg_combo = QInputDialog(madre)
        dlg_combo.setWindowTitle("Conectar")
        dlg_combo.setLabelText("Destino")
        dlg_combo.setComboBoxItems([f"Etapa {i}" for i in range(25)])
        dlg_combo.setComboBoxEditable(False)
        self.addCleanup(dlg_combo.close)
        dlg_combo.show()
        self.app.processEvents()
        self.assertGreaterEqual(dlg_combo.width(), ANCHO_MIN_ENTRADA)

    def test_N2C1_09_avisar_en_errores_hojas_propiedades_e_instancia_respeta_parches(self) -> None:
        """ARQ02 + §8.5: los avisos migrados a avisar() siguen delegando en QMessageBox para conservar parches."""
        from escritorio import errores
        from escritorio.instancia_unica import InstanciaUnica

        # 1) propiedades_archivo.abrir sin proyecto -> QMessageBox.information
        ventana_falsa = QWidget()
        ventana_falsa.edicion = None
        self.addCleanup(ventana_falsa.deleteLater)
        with mock.patch.object(QMessageBox, "information") as m_info:
            pa.abrir(ventana_falsa)
            m_info.assert_called_once()

        # 2) hojas.CrearHoja.accept con error -> QMessageBox.warning
        ed = self._edicion_vacia("Plano")
        dlg = CrearHoja(ed)
        self.addCleanup(dlg.close)
        with mock.patch.object(dlg, "valores", side_effect=ValueError("Plantilla dañada")), \
                mock.patch.object(QMessageBox, "warning") as m_warn:
            dlg.accept()
            m_warn.assert_called_once()

        # 3) errores._avisar -> QMessageBox.warning (también interceptable desde errores.QMessageBox)
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(errores, "directorios", return_value={"raiz": Path(tmp)}), \
                    mock.patch.object(errores.QMessageBox, "warning") as m_err:
                errores._avisar(RuntimeError, RuntimeError("fallo prueba"), None)
                m_err.assert_called_once()

        # 4) InstanciaUnica.iniciar ante error -> QMessageBox.warning
        inst = InstanciaUnica(self.app)
        self.addCleanup(inst.cerrar)
        with mock.patch("escritorio.instancia_unica.directorio_instancia", side_effect=OSError("sin permiso")), \
                mock.patch.object(QMessageBox, "warning") as m_inst:
            self.assertFalse(inst.iniciar())
            self.assertEqual(inst.codigo, 2)
            m_inst.assert_called_once()


if __name__ == "__main__":
    unittest.main()
