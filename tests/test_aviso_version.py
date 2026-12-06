"""Aviso discreto en cabecera, descarga verificada e instalación silenciosa al cerrar (E34). REQ-SIM-03."""
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

try:
    from PySide6.QtCore import QSettings, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QAbstractButton, QApplication, QLabel, QMessageBox
    from tools import hoja_contactos as HC
    from escritorio import actualizaciones, estilo
    from escritorio.aviso_version import DialogoVersionNueva
    from grafcet.profile import APP_VERSION
    QT = True
except ImportError:  # sin PySide6
    QT = False

URL = "https://github.com/SrLaguarto/GRAFCET-Connect/releases/tag/v999.0.0"
URL_DESCARGA = (
    "https://github.com/SrLaguarto/GRAFCET-Connect/releases/download/"
    "v999.0.0/GRAFCET-Connect-999.0.0-setup.exe"
)
CONTENIDO_INSTALADOR = b"MZ-instalador-simulado-grafcet-connect-999.0.0"
HUELLA_INSTALADOR = hashlib.sha256(CONTENIDO_INSTALADOR).hexdigest()


def _json(version, assets=None):
    datos = {"tag_name": version, "html_url": URL}
    if assets is not None:
        datos["assets"] = assets
    return json.dumps(datos)


def _json_con_asset(version="v999.0.0", url=URL_DESCARGA, digest=f"sha256:{HUELLA_INSTALADOR}", nombre=None):
    limpia = version.lstrip("vV")
    asset = {
        "name": nombre or f"GRAFCET-Connect-{limpia}-setup.exe",
        "browser_download_url": url,
    }
    if digest is not None:
        asset["digest"] = digest
    return _json(version, [asset])


@unittest.skipUnless(QT, "Falta PySide6")
class AvisoVersionNueva(unittest.TestCase):
    def setUp(self):
        HC.aplicacion()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = str(Path(self.tmp.name) / "a.ini")
        self.respuesta = _json("v999.0.0")
        self.ventanas = []

    def ventana(self):
        from escritorio.ventana import Ventana

        w = Ventana(QSettings(self.ruta, QSettings.Format.IniFormat), lambda *a: self._responder())
        w.comprobador.sincrono = True
        w.show()
        HC._bombear(6)
        self.ventanas.append(w)
        self.addCleanup(self._cerrar, w)
        return w

    def _responder(self):
        if isinstance(self.respuesta, Exception):
            raise self.respuesta
        return self.respuesta

    @staticmethod
    def _cerrar(w):
        if w._dialogo_version is not None:
            w._dialogo_version.reject()
        w.edicion = None
        w.hide()
        w.deleteLater()

    def test_SAVN01_sale_con_nueva_y_no_con_al_dia_ni_error(self):
        """REQ-SIM-03, E34: botón en cabecera (sin diálogo modal) solo con versión nueva."""
        w = self.ventana()
        self.assertFalse(w.b_actualizacion.isVisible())
        w.buscar_actualizaciones()
        HC._bombear(6)
        self.assertIsNone(w._dialogo_version)
        self.assertTrue(w.b_actualizacion.isVisible())
        self.assertEqual(w.b_actualizacion.text(), "Actualización disponible")
        self.assertIn("999.0.0", w.b_actualizacion.toolTip())
        for respuesta in (_json("v0.0.1"), OSError("sin conexión")):
            self.respuesta = respuesta
            w2 = self.ventana()
            w2.buscar_actualizaciones()
            HC._bombear(4)
            self.assertIsNone(w2._dialogo_version)
            self.assertFalse(w2.b_actualizacion.isVisible())

    def test_SAVN02_textos_y_versiones(self):
        """REQ-SIM-03: título, textos, versiones de la consulta real y botones del diálogo."""
        d = DialogoVersionNueva(None, APP_VERSION, "999.0.0", URL)
        d.open()
        self.addCleanup(d.reject)
        self.assertEqual(d.windowTitle(), "GRAFCET Connect")
        self.assertEqual(d.width(), 440)
        self.assertTrue(d.isModal())
        textos = {l.text() for l in d.findChildren(QLabel)}
        for t in ("Hay una versión nueva", "GRAFCET Connect tiene una actualización disponible.", "Tienes instalada", "Disponible", "→"):
            self.assertIn(t, textos)
        self.assertEqual((d.l_instalada.text(), d.l_disponible.text()), (APP_VERSION, "999.0.0"))
        self.assertEqual([b.text() for b in d.findChildren(QAbstractButton)], ["Ahora no", "Descargar"])

    def test_SAVN03_caja_ajustada_y_centrada_y_bloque_centrado(self):
        """REQ-SIM-03: la caja de versiones va ajustada a su contenido y centrada en el diálogo, y su contenido centrado en ella."""
        d = DialogoVersionNueva(None, APP_VERSION, "999.0.0", URL)
        d.show()
        self.addCleanup(d.reject)
        caja = d.caja.geometry()
        self.assertLessEqual(abs((caja.left()) - (d.width() - 1 - caja.right())), 1)
        self.assertLess(caja.width(), d.width() - 2 * estilo.E6)
        hijos = [x for x in d.caja.findChildren(QLabel) if x.isVisible()]
        izq = min(x.geometry().left() for x in hijos)
        der = max(x.geometry().right() for x in hijos)
        self.assertLessEqual(abs(izq - (d.caja.width() - 1 - der)), 1)
        self.assertEqual(izq, estilo.E6 + 1, "margen interior E6 a los lados (más el borde)")
        arriba = min(x.geometry().top() for x in hijos)
        self.assertGreaterEqual(arriba, estilo.E3)

    def test_SAVN04_descargar_es_el_predeterminado_y_abre_la_url(self):
        """REQ-SIM-03: «Descargar» es el botón por defecto y abre la URL segura; Esc equivale a «Ahora no»."""
        abiertas = []
        d = DialogoVersionNueva(None, "1.0.0", "9.9.9", URL, abrir=abiertas.append)
        d.show()
        self.assertTrue(d.b_descargar.isDefault() and not d.b_ahora_no.isDefault())
        d.b_descargar.click()
        self.assertEqual(abiertas, [URL])
        self.assertFalse(d.isVisible())
        d2 = DialogoVersionNueva(None, "1.0.0", "9.9.9", "https://otro.example/", abrir=abiertas.append)
        d2.show()
        d2.reject()  # (Esc y la ✕ llaman a reject)
        self.assertEqual(len(abiertas), 1)
        self.assertFalse(d2.isVisible())

    def test_SAVN05_aviso_no_guarda_ignorada_y_vuelve_a_salir(self):
        """REQ-SIM-03, E34: la etiqueta de cabecera no escribe `ignorada` y vuelve a salir en el siguiente arranque."""
        w = self.ventana()
        antes = {k: w.ajustes.value(k) for k in w.ajustes.allKeys()}
        w.buscar_actualizaciones()
        HC._bombear(4)
        self.assertTrue(w.b_actualizacion.isVisible())
        w.ajustes.sync()
        self.assertEqual({k: w.ajustes.value(k) for k in w.ajustes.allKeys()}, antes)
        self.assertFalse([k for k in w.ajustes.allKeys() if "ignorada" in k])
        w2 = self.ventana()
        w2.buscar_actualizaciones()
        HC._bombear(4)
        self.assertTrue(w2.b_actualizacion.isVisible())

    def test_SAVN06_un_ajuste_antiguo_no_impide_el_aviso(self):
        """REQ-SIM-03, E34: una versión «ignorada» de un ajuste antiguo ya no impide mostrar la etiqueta."""
        QSettings(self.ruta, QSettings.Format.IniFormat).setValue("actualizaciones/ignorada", "999.0.0")
        w = self.ventana()
        w.buscar_actualizaciones()
        HC._bombear(4)
        self.assertTrue(w.b_actualizacion.isVisible())

    def test_SAVN07_la_busqueda_manual_muestra_etiqueta_y_avisa_si_no_hay(self):
        """REQ-SIM-03, E34: la búsqueda manual muestra la etiqueta si hay nueva y avisa en al día o fallo."""
        w = self.ventana()
        w.buscar_actualizaciones(True)
        HC._bombear(4)
        self.assertIsNone(w._dialogo_version)
        self.assertTrue(w.b_actualizacion.isVisible())
        self.assertIn("999.0.0", w.statusBar().currentMessage())
        self.respuesta = _json("v0.0.1")
        textos = []
        with mock.patch("escritorio.ventana.QMessageBox.information", side_effect=lambda p, t, texto, *a: textos.append(texto)):
            w.buscar_actualizaciones(True)
        self.assertIn("última versión", textos[0])

    def test_SAVN08_sin_textos_recortados_y_botones_centrados(self):
        """REQ-SIM-03, guía C2 y C3: ningún texto del diálogo se corta y el contenido de sus botones va centrado."""
        from test_auditoria_maquetacion import CentradoBotones, REGLAS
        d = DialogoVersionNueva(None, APP_VERSION, "999.0.0", URL)
        d.show()
        self.addCleanup(d.reject)
        self.assertEqual(REGLAS["C2"](d), [])
        imagen = d.grab().toImage()
        for b in d.findChildren(QAbstractButton):
            self.assertEqual(b.height(), estilo.ALTO_ESTANDAR)
            h = CentradoBotones.huecos(b, imagen)
            self.assertLessEqual(abs(h[0] - h[1]), 2, (b.text(), h))
        for l in d.findChildren(QLabel):
            if l.text():
                self.assertLessEqual(l.fontMetrics().horizontalAdvance(l.text()), l.width() + 1, l.text())


@unittest.skipUnless(QT, "Falta PySide6")
class ActualizacionSegundoPlano(unittest.TestCase):
    def setUp(self):
        HC.aplicacion()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.carpeta_act = Path(self.tmp.name) / "actualizaciones"
        self.ruta_ini = str(Path(self.tmp.name) / "ajustes.ini")
        self.respuesta = _json_con_asset()
        self.abiertas = []
        self.lanzadas = []
        self.instalada = True
        self.descarga_fn = self._descarga_valida

    def _descarga_valida(self, url, destino, agente, espera, al_progreso, cancelar):
        mitad = len(CONTENIDO_INSTALADOR) // 2
        with open(destino, "wb") as f:
            f.write(CONTENIDO_INSTALADOR[:mitad])
            al_progreso(mitad, len(CONTENIDO_INSTALADOR))
            f.write(CONTENIDO_INSTALADOR[mitad:])
            al_progreso(len(CONTENIDO_INSTALADOR), len(CONTENIDO_INSTALADOR))

    def _crear_ventana(self, *, sincrono_descarga=True):
        from escritorio.ventana import Ventana

        def obtener(*_args):
            if isinstance(self.respuesta, Exception):
                raise self.respuesta
            return self.respuesta

        w = Ventana(
            QSettings(self.ruta_ini, QSettings.Format.IniFormat),
            obtener,
            descargar=lambda *args: self.descarga_fn(*args),
            lanzar=lambda ruta, args: self.lanzadas.append((Path(ruta), tuple(args))),
            es_instalacion=lambda: self.instalada,
            abrir_url=self.abiertas.append,
            carpeta_actualizaciones=self.carpeta_act,
        )
        w.comprobador.sincrono = True
        w.descargador.sincrono = sincrono_descarga
        w.resize(1366, 768)
        w.show()
        HC._bombear(6)
        self.addCleanup(self._limpiar_ventana, w)
        return w

    @staticmethod
    def _limpiar_ventana(w):
        w.edicion = None
        w.hide()
        w.deleteLater()

    def test_E34_01_etiqueta_oculta_sin_nueva_y_visible_arriba_derecha_accesible(self):
        w = self._crear_ventana()
        self.assertFalse(w.b_actualizacion.isVisible())
        derecha_sin_aviso = w.estuche_vistas.geometry().right()
        self.respuesta = _json("v0.0.1")
        w.buscar_actualizaciones()
        HC._bombear(4)
        self.assertFalse(w.b_actualizacion.isVisible())
        self.assertEqual(w.estuche_vistas.geometry().right(), derecha_sin_aviso)

        self.respuesta = _json_con_asset()
        w.buscar_actualizaciones()
        HC._bombear(4)
        btn = w.b_actualizacion
        self.assertTrue(btn.isVisible())
        self.assertEqual(btn.text(), "Actualización disponible")
        self.assertEqual(btn.toolTip(), "GRAFCET Connect 999.0.0")
        self.assertTrue(btn.accessibleName())
        self.assertIn(estilo.ACENTO, w.styleSheet())
        self.assertIs(btn.parentWidget(), w.fila_pestanas)
        self.assertGreater(btn.x(), w.estuche_vistas.geometry().right())
        self.assertTrue(w.fila_pestanas.rect().contains(btn.geometry()))
        self.assertNotEqual(btn.focusPolicy(), Qt.FocusPolicy.NoFocus)

        # Accesible por teclado (foco de teclado y Espacio/Intro activa el botón)
        pulsado = []
        w.activateWindow()
        btn.setFocus(Qt.FocusReason.TabFocusReason)
        HC._bombear(2)
        self.assertTrue(btn.hasFocus())
        self.instalada = False
        w.control_actualizaciones.abrir = pulsado.append
        QTest.keyClick(btn, Qt.Key.Key_Space)
        HC._bombear(2)
        self.assertEqual(pulsado, [actualizaciones.URL_DESCARGA_WEB])

    def test_E34_02_descarga_en_hilo_progreso_limpieza_y_reapertura(self):
        self.carpeta_act.mkdir(parents=True, exist_ok=True)
        viejo = self.carpeta_act / "GRAFCET-Connect-1.0.0-setup.exe"
        viejo.write_bytes(b"instalador-viejo")
        w = self._crear_ventana(sincrono_descarga=False)
        w.buscar_actualizaciones()
        HC._bombear(4)
        avances = []
        w.descargador.progreso.connect(lambda r, t: avances.append(w.b_actualizacion.text()))
        w.b_actualizacion.click()
        if w.descargador.hilo is not None:
            w.descargador.hilo.join(5)
        for _ in range(40):
            QApplication.processEvents()
            if w.control_actualizaciones.estado == "listo":
                break
            QTest.qWait(20)
        self.assertFalse(viejo.exists())
        self.assertTrue(any("Descargando…" in t and "%" in t for t in avances), avances)
        self.assertEqual(w.b_actualizacion.text(), "Instalar ahora")
        self.assertIn("se instalará al cerrar GRAFCET Connect", w.b_actualizacion.toolTip())
        esperado = self.carpeta_act / "GRAFCET-Connect-999.0.0-setup.exe"
        self.assertTrue(esperado.is_file())
        self.assertEqual(esperado.read_bytes(), CONTENIDO_INSTALADOR)

        # En el siguiente arranque, si el instalador descargado sigue siendo válido, dice «Instalar ahora».
        w2 = self._crear_ventana()
        w2.buscar_actualizaciones()
        HC._bombear(4)
        self.assertEqual(w2.b_actualizacion.text(), "Instalar ahora")
        self.assertEqual(w2.control_actualizaciones.ruta_instalador, esperado)

    def test_E34_03_rechazos_borran_fichero_y_abren_pagina_al_pulsar(self):
        def fallo_red(*_args):
            raise OSError("corte de red")

        casos = (
            ("huella_distinta", _json_con_asset(digest="sha256:" + "0" * 64), self._descarga_valida),
            ("sin_digest", _json_con_asset(digest=None), self._descarga_valida),
            (
                "otro_repositorio",
                _json_con_asset(
                    url=(
                        "https://github.com/OtroUsuario/GRAFCET-Connect/releases/download/"
                        "v999.0.0/GRAFCET-Connect-999.0.0-setup.exe"
                    )
                ),
                self._descarga_valida,
            ),
            ("fallo_red", _json_con_asset(), fallo_red),
        )
        for nombre, json_resp, fn in casos:
            with self.subTest(caso=nombre):
                self.carpeta_act.mkdir(parents=True, exist_ok=True)
                previo = self.carpeta_act / "GRAFCET-Connect-999.0.0-setup.exe"
                previo.write_bytes(b"viejo")
                self.respuesta = json_resp
                self.descarga_fn = fn
                self.abiertas.clear()
                self.lanzadas.clear()
                w = self._crear_ventana()
                w.buscar_actualizaciones()
                HC._bombear(4)
                w.b_actualizacion.click()
                HC._bombear(4)
                self.assertEqual(w.b_actualizacion.text(), "No se pudo descargar")
                self.assertEqual(w.b_actualizacion.property("estadoAct"), "error")
                self.assertEqual(list(self.carpeta_act.glob("*")), [])
                w.b_actualizacion.click()
                self.assertEqual(self.abiertas, [actualizaciones.URL_DESCARGA_WEB])
                self.assertTrue(w.close())
                self.assertEqual(self.lanzadas, [])

    def test_E34_04_redireccion_no_https_rechazada(self):
        from urllib.request import Request

        redir = actualizaciones._SoloHttpsRedirect()
        req = Request(URL_DESCARGA)
        with self.assertRaises(ValueError):
            redir.redirect_request(req, None, 302, "Found", {}, "http://insecure.example/x.exe")

    def test_E34_05_cierre_cancelado_aceptado_y_fichero_alterado(self):
        w = self._crear_ventana()
        w.buscar_actualizaciones()
        HC._bombear(4)
        w.b_actualizacion.click()
        HC._bombear(4)
        self.assertEqual(w.b_actualizacion.text(), "Instalar ahora")

        # 1. Cierre con cambios y «Cancelar» -> no se lanza
        w.edicion.ed.dirty = True
        with mock.patch("escritorio.ventana.archivos.confirmar", return_value=QMessageBox.StandardButton.Cancel):
            self.assertFalse(w.close())
        self.assertEqual(self.lanzadas, [])
        self.assertEqual(w.b_actualizacion.text(), "Instalar ahora")

        # 2. Cierre aceptado (Descartar) -> se lanza una sola vez con los argumentos exactos
        with mock.patch("escritorio.ventana.archivos.confirmar", return_value=QMessageBox.StandardButton.Discard):
            self.assertTrue(w.close())
        self.assertEqual(len(self.lanzadas), 1)
        ruta_lanzada, args = self.lanzadas[0]
        self.assertEqual(ruta_lanzada, self.carpeta_act / "GRAFCET-Connect-999.0.0-setup.exe")
        self.assertEqual(args, ("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/NOCANCEL", "/ACTUALIZACION"))

        # Un segundo close() no vuelve a lanzar
        self.assertTrue(w.close())
        self.assertEqual(len(self.lanzadas), 1)

        # 3. Fichero alterado tras descargar -> no se lanza y se borra
        self.lanzadas.clear()
        w2 = self._crear_ventana()
        w2.buscar_actualizaciones()
        HC._bombear(4)
        # el instalador ya descargado sigue siendo válido: sale directamente «Instalar ahora» (no se pulsa)
        self.assertEqual(w2.control_actualizaciones.estado, "listo")
        destino = self.carpeta_act / "GRAFCET-Connect-999.0.0-setup.exe"
        destino.write_bytes(b"fichero-alterado")
        self.assertTrue(w2.close())
        self.assertEqual(self.lanzadas, [])
        self.assertFalse(destino.exists())

    def test_E36_instalar_ahora_pregunta_cierre_normal_y_reabre(self):
        w = self._crear_ventana()
        w.buscar_actualizaciones()
        HC._bombear(4)
        w.b_actualizacion.click()
        HC._bombear(4)
        control = w.control_actualizaciones
        self.assertEqual(control.estado, "listo")
        preguntas = []

        # 1. «No» a la pregunta -> no se cierra ni se lanza
        control.preguntar = lambda ventana, version: preguntas.append(version) or False
        w.b_actualizacion.click()
        self.assertEqual(preguntas, ["999.0.0"])
        self.assertTrue(w.isVisible())
        self.assertEqual(self.lanzadas, [])

        # 2. «Sí», pero se cancela la pregunta de guardar -> sigue abierto, sin lanzar y sin reabrir pendiente
        control.preguntar = lambda ventana, version: True
        w.edicion.ed.dirty = True
        with mock.patch("escritorio.ventana.archivos.confirmar", return_value=QMessageBox.StandardButton.Cancel):
            w.b_actualizacion.click()
        self.assertTrue(w.isVisible())
        self.assertEqual(self.lanzadas, [])
        self.assertFalse(control._reabrir)
        self.assertEqual(w.b_actualizacion.text(), "Instalar ahora")

        # 3. «Sí» y cierre aceptado -> se lanza una vez con /REABRIR al final
        with mock.patch("escritorio.ventana.archivos.confirmar", return_value=QMessageBox.StandardButton.Discard):
            w.b_actualizacion.click()
        self.assertEqual(len(self.lanzadas), 1)
        self.assertEqual(self.lanzadas[0][1], actualizaciones.ARGUMENTOS_INSTALADOR + ("/REABRIR",))

    def test_E36_instalador_reabre_solo_con_el_parametro(self):
        iss = (ROOT / "tools" / "instalador.iss").read_text(encoding="utf-8")
        linea, = [l for l in iss.splitlines() if "Check: DebeReabrir" in l]
        self.assertIn("runasoriginaluser", linea)
        self.assertNotIn("postinstall", linea)
        self.assertIn("GC_PARAM_REABRIR = '/REABRIR'", iss)
        self.assertIn("WizardSilent and EsParametroActualizacion() and TieneParametro(GC_PARAM_REABRIR)", iss)

    def test_E34_06_portable_y_deteccion_instalacion(self):
        # Portable en ventana -> abre página y no descarga ni lanza
        self.instalada = False
        llamadas_descarga = []
        self.descarga_fn = lambda *a: llamadas_descarga.append(a)
        w = self._crear_ventana()
        w.buscar_actualizaciones()
        HC._bombear(4)
        w.b_actualizacion.click()
        HC._bombear(4)
        self.assertEqual(self.abiertas, [actualizaciones.URL_DESCARGA_WEB])
        self.assertEqual(llamadas_descarga, [])
        self.assertEqual(w.b_actualizacion.text(), "Actualización disponible")
        self.assertTrue(w.close())
        self.assertEqual(self.lanzadas, [])

        # Detección desde código fuente (frozen=False) -> portable aunque haya unins000.exe y registro
        carpeta_exe = Path(self.tmp.name) / "app"
        carpeta_exe.mkdir()
        exe = carpeta_exe / "GRAFCET Connect.exe"
        exe.write_bytes(b"exe")
        unins = carpeta_exe / "unins000.exe"
        unins.write_bytes(b"unins")
        self.assertFalse(actualizaciones.es_instalacion(exe, frozen=False, leer_registro=lambda: [str(carpeta_exe)]))
        self.assertTrue(
            actualizaciones.es_instalacion(exe, frozen=True, leer_registro=lambda: [str(carpeta_exe) + "\\"])
        )
        otra = str(Path(self.tmp.name) / "otra")
        self.assertFalse(actualizaciones.es_instalacion(exe, frozen=True, leer_registro=lambda: [otra]))
        # Como en Nuitka: sin sys.frozen y con un sys.executable que no existe; el ejecutable real es sys.argv[0]
        registro = lambda: [str(carpeta_exe)]
        with mock.patch.object(actualizaciones, "EMPAQUETADO", True), \
                mock.patch.object(sys, "argv", [str(exe)]), \
                mock.patch.object(sys, "executable", str(carpeta_exe / "python.exe")):
            self.assertEqual(actualizaciones.ruta_ejecutable(), exe.resolve())
            self.assertTrue(actualizaciones.es_instalacion(leer_registro=registro))
            self.assertEqual(actualizaciones.ruta_leeme(), carpeta_exe.resolve() / "LEEME.txt")
        unins.unlink()
        self.assertFalse(actualizaciones.es_instalacion(exe, frozen=True, leer_registro=lambda: [str(carpeta_exe)]))

    def test_E34_07_primer_arranque_tras_actualizar(self):
        # 1. Primera instalación (sin clave previa): no aparece el aviso y guarda APP_VERSION
        w1 = self._crear_ventana()
        self.assertFalse(w1.b_actualizacion.isVisible())
        self.assertEqual(w1.ajustes.value(actualizaciones.CLAVE_ULTIMA_VERSION), APP_VERSION)

        # 2. Segundo arranque con la misma versión: no aparece
        w2 = self._crear_ventana()
        self.assertFalse(w2.b_actualizacion.isVisible())

        # 3. Cambio de versión: aparece una sola vez, con ✕, sin mostrar las novedades; al pulsarla las muestra
        #    dentro del programa (sin abrir nada fuera) y desaparece
        w2.ajustes.setValue(actualizaciones.CLAVE_ULTIMA_VERSION, "0.9.0")
        w2.ajustes.sync()
        with mock.patch("escritorio.aviso_version.avisar") as aviso:
            w3 = self._crear_ventana()
            self.assertTrue(w3.b_actualizacion.isVisible())
            self.assertTrue(w3.b_actualizacion.b_cerrar.isVisible())
            self.assertEqual(w3.b_actualizacion.text(), f"Actualizado a la {APP_VERSION} · Ver novedades")
            self.assertEqual(w3.b_actualizacion.property("estadoAct"), "actualizado")
            aviso.assert_not_called()
            w3.b_actualizacion.click()
        self.assertEqual(aviso.call_count, 1)
        self.assertEqual(aviso.call_args.args[1], f"Novedades de la {APP_VERSION}")
        self.assertEqual(aviso.call_args.args[2], "\n".join(actualizaciones.novedades(APP_VERSION)))
        self.assertEqual(self.abiertas, [])
        self.assertFalse(w3.b_actualizacion.isVisible())

        # 4. Siguiente arranque tras haber salido una vez: ya no vuelve a salir
        w4 = self._crear_ventana()
        self.assertFalse(w4.b_actualizacion.isVisible())

        # 5. No desaparece sola: se queda hasta cerrarla con su ✕, que no muestra las novedades
        w4.ajustes.setValue(actualizaciones.CLAVE_ULTIMA_VERSION, "0.9.0")
        w4.ajustes.sync()
        w5 = self._crear_ventana()
        QTest.qWait(50)
        self.assertTrue(w5.b_actualizacion.isVisible())
        with mock.patch("escritorio.aviso_version.avisar") as aviso:
            w5.b_actualizacion.b_cerrar.click()
        aviso.assert_not_called()
        self.assertFalse(w5.b_actualizacion.isVisible())

    def test_E34_09_novedades_del_leeme_y_entrada_en_ayuda(self):
        leeme = Path(self.tmp.name) / "LEEME.txt"
        leeme.write_text("Título\n\nNovedades 9.9.9\n- Uno.\n- Dos\n  sigue.\n\nNovedades 9.9.8\n- Viejo.\n", encoding="utf-8")
        self.assertEqual(actualizaciones.novedades("9.9.9", leeme), ["- Uno.", "- Dos", "  sigue."])
        self.assertEqual(actualizaciones.novedades("1.0.0", leeme), [])
        self.assertEqual(actualizaciones.novedades("9.9.9", leeme.with_name("no_existe.txt")), [])
        self.assertTrue(actualizaciones.novedades(APP_VERSION), "el LEEME del programa trae las novedades de esta versión")
        w = self._crear_ventana()
        accion = next(a for m in w.menuBar().actions() if m.menu() for a in m.menu().actions()
                      if a.text().replace("&", "") == "Novedades de esta versión…")
        with mock.patch("escritorio.aviso_version.avisar") as aviso:
            accion.trigger()
        self.assertEqual(aviso.call_args.args[1], f"Novedades de la {APP_VERSION}")
        self.assertEqual(self.abiertas, [])

    def test_E34_08_instalador_iss_silencioso_y_deteccion_bloqueo(self):
        iss = (ROOT / "tools" / "instalador.iss").read_text(encoding="utf-8")
        for directiva in (
            "UsePreviousAppDir=yes",
            "UsePreviousPrivileges=yes",
            "UsePreviousTasks=yes",
            "CloseApplications=no",
            "RestartApplications=no",
            "skipifsilent",
            "PrepareToInstall",
            "GC_ERROR_COMPARTICION = 32",
        ):
            self.assertIn(directiva, iss)
        self.assertNotIn("taskkill", iss.lower())

        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            k32.CreateFileW.argtypes = (
                wintypes.LPCWSTR,
                wintypes.DWORD,
                wintypes.DWORD,
                wintypes.LPVOID,
                wintypes.DWORD,
                wintypes.DWORD,
                wintypes.HANDLE,
            )
            k32.CreateFileW.restype = wintypes.HANDLE
            invalido = wintypes.HANDLE(-1).value
            ruta = Path(self.tmp.name) / "bloqueado.exe"
            ruta.write_bytes(b"exe")
            h1 = k32.CreateFileW(str(ruta), 0x80000000, 0x00000001, None, 3, 0x80, None)
            self.assertNotEqual(h1, invalido)
            try:
                h2 = k32.CreateFileW(str(ruta), 0xC0000000, 0, None, 3, 0x80, None)
                self.assertEqual(h2, invalido)
                self.assertEqual(ctypes.get_last_error(), 32)
            finally:
                k32.CloseHandle(h1)
            h3 = k32.CreateFileW(str(ruta), 0xC0000000, 0, None, 3, 0x80, None)
            self.assertNotEqual(h3, invalido)
            k32.CloseHandle(h3)


class InstaladorVentanaActualizacion(unittest.TestCase):
    """Pruebas estáticas y de compilación del instalador Inno Setup para E35."""

    def test_E35_01_instalador_iss_ventana_pequena_actualizacion(self):
        iss = (ROOT / "tools" / "instalador.iss").read_text(encoding="utf-8")
        self.assertIn("[Code]", iss)
        cabecera, codigo = iss.split("[Code]", 1)
        for directiva in (
            "UsePreviousAppDir=yes",
            "UsePreviousPrivileges=yes",
            "UsePreviousTasks=yes",
            "CloseApplications=no",
            "RestartApplications=no",
            "skipifsilent",
        ):
            self.assertIn(directiva, cabecera)
        for marca in (
            "/ACTUALIZACION",
            "CreateCustomForm",
            "TSetupForm",
            "TNewStaticText",
            "TNewProgressBar",
            "CurInstallProgressChanged",
            "CurStepChanged",
            "InitializeWizard",
            "DeinitializeSetup",
            "PrepareToInstall",
            "EstaBloqueado",
            "ParamCount",
            "ParamStr",
            "BorderIcons := []",
            "Actualizando {#Nombre} a la versión {#Version}…",
            "Esperando a que se cierre {#Nombre}…",
            "Instalando…",
            "Terminando…",
        ):
            self.assertIn(marca, codigo)
        for prohibido in ("TNewButton", "TBitmapButton", "TButton", "taskkill"):
            self.assertNotIn(prohibido.lower(), codigo.lower())

    def test_E35_02_compilar_instalador_iss_con_iscc(self):
        import subprocess
        from tools.construir_ejecutable import _iscc

        iscc = _iscc()
        if iscc is None:
            self.skipTest("ISCC.exe de Inno Setup 6 no está instalado")
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            origen = base / "origen"
            salida = base / "salida"
            origen.mkdir()
            salida.mkdir()
            (origen / "GRAFCET Connect.exe").write_bytes(b"MZ-prueba-e35")
            (origen / "LEEME.txt").write_text("GRAFCET Connect 9.9.9\n", encoding="utf-8")
            orden = [
                str(iscc),
                "/Q",
                "/DVersion=9.9.9",
                f"/DOrigen={origen}",
                f"/DSalida={salida}",
                f"/DRaiz={ROOT}",
                str(ROOT / "tools" / "instalador.iss"),
            ]
            res = subprocess.run(orden, capture_output=True, text=True, timeout=60)
            self.assertEqual(res.returncode, 0, res.stdout + "\n" + res.stderr)
            self.assertEqual(res.stderr.strip(), "")
            self.assertTrue((salida / "GRAFCET-Connect-9.9.9-setup.exe").is_file())


if __name__ == "__main__":
    unittest.main()
