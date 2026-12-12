"""Pruebas de la extensión .gcnet y compatibilidad con .grafnet (tanda GCN1)."""
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch

from test_editor_cadenas import BaseQt, QT
from escritorio import sello
from escritorio.ejemplos_archivos import instalar_ejemplos
from escritorio.proyecto_archivo import EXTENSION, EXTENSIONES, FILTRO_ABRIR, abrir_grafnet

if QT:
    from PySide6.QtCore import QEvent
    from PySide6.QtWidgets import QApplication


@unittest.skipUnless(QT, "requiere PySide6")
class ExtensionGcnet(BaseQt):
    def tearDown(self):
        self.w.hide()
        super().tearDown()
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    def _preparar(self):
        w, e = self.vacio()
        e.ed.add_step("g", "1", True)
        e.cambia()
        w.resize(1366, 768)
        w.show()
        QApplication.processEvents()
        return w, e

    def test_GCN1_a_guardar_nuevo_deja_gcnet_con_firma_valida(self):
        """(a) Guardar un proyecto nuevo deja un .gcnet que se abre con firma válida."""
        w, _ = self._preparar()
        ruta = Path(self.tmp.name) / f"nuevo{EXTENSION}"
        with patch("escritorio.archivos.QFileDialog.getSaveFileName", return_value=(str(ruta), "")) as dlg:
            self.assertTrue(w.guardar_como())
        self.assertTrue(dlg.call_args.args[2].endswith(EXTENSION))
        self.assertTrue(ruta.is_file())
        abierto = abrir_grafnet(ruta, sello.CLAVE, "rechazar")
        try:
            self.assertEqual(abierto.firma, "valida")
            self.assertTrue(abierto.sello_valido)
        finally:
            abierto.cerrar()
        self.assertTrue(w.abrir_ruta(ruta))

    def test_GCN1_b_grafnet_abre_y_guardar_conserva_el_mismo_grafnet(self):
        """(b) Un .grafnet se abre igual y «Guardar» lo deja en el mismo .grafnet."""
        w, e = self._preparar()
        ruta_gcnet = Path(self.tmp.name) / f"origen{EXTENSION}"
        with patch("escritorio.archivos.QFileDialog.getSaveFileName", return_value=(str(ruta_gcnet), "")):
            self.assertTrue(w.guardar_como())
        ruta_grafnet = Path(self.tmp.name) / "antiguo.grafnet"  # un archivo de una versión anterior
        shutil.copyfile(ruta_gcnet, ruta_grafnet)
        self.assertTrue(w.abrir_ruta(ruta_grafnet))
        self.assertEqual(w.edicion.archivo, ruta_grafnet)
        w.edicion.ed.add_annotation("text", (120, 120), text="Editado")
        w.edicion.cambia()
        self.assertTrue(w.guardar())
        self.assertEqual(w.edicion.archivo, ruta_grafnet)
        self.assertFalse(ruta_grafnet.with_suffix(EXTENSION).exists())
        abierto = abrir_grafnet(ruta_grafnet, sello.CLAVE, "rechazar")
        try:
            self.assertEqual(abierto.firma, "valida")
        finally:
            abierto.cerrar()

    def test_GCN1_c_renombrar_entre_gcnet_y_grafnet_conserva_firma_y_contenido(self):
        """(c) Copiar un .gcnet a .grafnet (y al revés) se abre con firma válida y mismo contenido."""
        w, _ = self._preparar()
        ruta_gcnet = Path(self.tmp.name) / "origen.gcnet"
        with patch("escritorio.archivos.QFileDialog.getSaveFileName", return_value=(str(ruta_gcnet), "")):
            self.assertTrue(w.guardar_como())
        copia_grafnet = Path(self.tmp.name) / "copia.grafnet"
        shutil.copyfile(ruta_gcnet, copia_grafnet)
        copia_gcnet = Path(self.tmp.name) / "vuelta.gcnet"
        shutil.copyfile(copia_grafnet, copia_gcnet)

        a = abrir_grafnet(ruta_gcnet, sello.CLAVE, "rechazar")
        b = abrir_grafnet(copia_grafnet, sello.CLAVE, "rechazar")
        c = abrir_grafnet(copia_gcnet, sello.CLAVE, "rechazar")
        try:
            self.assertEqual((a.firma, b.firma, c.firma), ("valida", "valida", "valida"))
            self.assertEqual(a.proyecto.documents, b.proyecto.documents)
            self.assertEqual(a.proyecto.documents, c.proyecto.documents)
        finally:
            a.cerrar()
            b.cerrar()
            c.cerrar()

    def test_GCN1_d_guardar_como_sin_extension_anade_gcnet(self):
        """(d) «Guardar como» sin extensión añade .gcnet."""
        w, _ = self._preparar()
        sin_ext = Path(self.tmp.name) / "sin_extension"
        with patch("escritorio.archivos.QFileDialog.getSaveFileName", return_value=(str(sin_ext), "")):
            self.assertTrue(w.guardar_como())
        esperado = Path(self.tmp.name) / "sin_extension.gcnet"
        self.assertTrue(esperado.is_file())
        self.assertEqual(w.edicion.archivo, esperado)

    def test_GCN1_e_filtro_abrir_contiene_ambas_extensiones(self):
        """(e) El filtro del diálogo de abrir contiene las dos extensiones."""
        w, _ = self._preparar()
        with patch("escritorio.ventana.archivos.QFileDialog.getOpenFileName", return_value=("", "")) as dlg:
            w.abrir()
        filtro = dlg.call_args.args[3]
        self.assertEqual(filtro, FILTRO_ABRIR)
        for ext in EXTENSIONES:
            self.assertIn(f"*{ext}", filtro)

    def test_GCN1_f_otra_extension_se_rechaza_con_mensaje_adaptado(self):
        """(f) Un fichero con otra extensión se sigue rechazando con el mensaje adaptado."""
        w, _ = self._preparar()
        ajeno = Path(self.tmp.name) / "otro.txt"
        ajeno.write_text("no es un proyecto", encoding="utf-8")
        with patch("escritorio.ventana.archivos.avisar") as aviso:
            self.assertFalse(w.abrir_ruta(ajeno))
        aviso.assert_called_once()
        mensaje = aviso.call_args.args[2]
        self.assertIn(".gcnet", mensaje)
        self.assertIn(".grafnet", mensaje)
        self.assertIn("No se admiten carpetas ni archivos JSON sueltos.", mensaje)

    def test_GCN1_d2_guardar_como_grafnet_escrito_a_mano_guarda_gcnet(self):
        """(d2) A mano no se crea un .grafnet: «Guardar como» con .grafnet escrito guarda .gcnet."""
        w, _ = self._preparar()
        escrito = Path(self.tmp.name) / "practica.grafnet"
        with patch("escritorio.archivos.QFileDialog.getSaveFileName", return_value=(str(escrito), "")):
            self.assertTrue(w.guardar_como())
        esperado = Path(self.tmp.name) / f"practica{EXTENSION}"
        self.assertEqual((esperado.is_file(), escrito.exists(), w.edicion.archivo), (True, False, esperado))

    def test_GCN1_g_ejemplos_grafnet_previos_pasan_a_gcnet(self):
        """Un ejemplo .grafnet de antes en Ejemplos pasa a .gcnet con el mismo contenido, sin duplicarse."""
        w, _ = self._preparar()
        carpeta = Path(self.tmp.name) / "usuario"
        ejemplos = carpeta / "Ejemplos"
        ejemplos.mkdir(parents=True)
        previo = ejemplos / "Ejemplo - Marcha y paro.grafnet"
        previo.write_bytes(b"viejo")
        w.ajustes.setValue("ejemplos/copied", [])
        creados = instalar_ejemplos(carpeta, w.ajustes)
        self.assertTrue(all(p.suffix == EXTENSION for p in creados))
        nuevo = ejemplos / "Ejemplo - Marcha y paro.gcnet"
        self.assertEqual((previo.exists(), nuevo.read_bytes()), (False, b"viejo"))
        self.assertNotIn(nuevo, creados)


if __name__ == "__main__":
    unittest.main()
