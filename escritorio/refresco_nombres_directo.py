"""Relectura periódica de nombres de señales en conexión directa sin pulsar «Traer E/S»."""
from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import QEvent, QObject, QTimer
from PySide6.QtWidgets import QApplication, QDialog
from shiboken6 import isValid

from conexion.http_directo import ClienteDirecto

INTERVALO_CATALOGO_MS = 2500
TIMEOUT_CATALOGO_S = 0.5


def actualizar_nombres_catalogo(config, catalogo_actual, nuevo_catalogo):
    """Aplica solo SCD22 (mismo id, tipo y papel -> nuevo nombre) sin reunir ni añadir señales."""
    por_id = {s["id"]: s for s in nuevo_catalogo}
    cambios = {}
    for union in config.uniones:
        senal = por_id.get(union.id)
        if senal is None:
            continue
        tipo = senal["type"].lower()
        papel = senal["kind"].lower()
        if tipo != union.tipo.lower() or papel != union.papel:
            continue
        if union.nombre != senal["name"]:
            union.nombre = senal["name"]
            cambios[union.id] = (tipo, papel, senal["name"])
    for senal in catalogo_actual:
        nueva = por_id.get(senal["id"])
        if nueva is None:
            continue
        tipo = nueva["type"].lower()
        papel = nueva["kind"].lower()
        if tipo != senal["type"].lower() or papel != senal["kind"].lower():
            continue
        if senal["name"] != nueva["name"]:
            senal["name"] = nueva["name"]
            if "_nombre_original" in nueva:
                senal["_nombre_original"] = nueva["_nombre_original"]
            cambios[senal["id"]] = (tipo, papel, nueva["name"])
    return cambios


class RefrescoNombresDirecto(QObject):
    """Sondea GET /api/tags en segundo plano cada varios segundos con la pestaña E/S en pausa y sin emergentes."""

    def __init__(self, controlador, intervalo_ms=INTERVALO_CATALOGO_MS):
        super().__init__(controlador)
        self.controlador = controlador
        self.intervalo_ms = intervalo_ms
        self._reloj = QTimer(self)
        self._reloj.setInterval(self.intervalo_ms)
        self._reloj.timeout.connect(self._tick)
        self._reloj_recoger = QTimer(self)
        self._reloj_recoger.setInterval(25)
        self._reloj_recoger.timeout.connect(self._recoger)
        self._executor = None
        self._futuro = None
        self._ventana_vigilada = None
        self._cerrado = False
        panel = controlador.panel
        panel.installEventFilter(self)
        panel.destroyed.connect(self.cerrar)
        app = QApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self.cerrar)

    def establecer_intervalo(self, intervalo_ms):
        """Ajusta el periodo de sondeo en milisegundos."""
        self.intervalo_ms = max(50, int(intervalo_ms))
        self._reloj.setInterval(self.intervalo_ms)

    def _vigilar_ventana(self):
        ventana = self.controlador.panel.window()
        if ventana is self._ventana_vigilada:
            return
        if self._ventana_vigilada is not None and isValid(self._ventana_vigilada):
            self._ventana_vigilada.removeEventFilter(self)
        self._ventana_vigilada = ventana
        if ventana is not None and ventana is not self.controlador.panel:
            ventana.installEventFilter(self)

    def _vista_activa(self):
        if self._cerrado:
            return False
        panel = self.controlador.panel
        if panel.doc is None or panel.config.modo != "directo":
            return False
        if not panel.isVisible():
            return False
        ventana = panel.window()
        return not ventana.isMinimized()

    def sincronizar(self):
        """Arranca el temporizador solo mientras E/S está visible en modo directo y sin minimizar."""
        self._vigilar_ventana()
        if self._vista_activa():
            if not self._reloj.isActive():
                self._reloj.start(self.intervalo_ms)
        else:
            self._reloj.stop()

    def _hay_emergente_abierta(self, ventana):
        if QApplication.activeModalWidget() is not None or QApplication.activePopupWidget() is not None:
            return True
        for dialogo in ventana.findChildren(QDialog):
            if dialogo.isVisible():
                return True
        return False

    def _otra_lectura_pendiente(self):
        ctrl = self.controlador
        for dialogo in (ctrl.dialogo_traer, ctrl.dialogo_arreglar):
            if dialogo is not None and (dialogo.isVisible() or dialogo.futuro is not None):
                return True
        if ctrl.dialogo_otra_escena is not None and ctrl.dialogo_otra_escena.isVisible():
            return True
        if ctrl.panel.estado._estado in ("conectando", "cerrando", "reconectando"):
            return True
        if ctrl.lectura_pendiente is not None and ctrl.lectura_pendiente():
            return True
        return False

    def puede_releer(self, ignorar_futuro=False):
        """Comprueba todas las condiciones antes de lanzar GET /api/tags o aplicar su resultado."""
        if not self._vista_activa():
            return False
        if not ignorar_futuro and self._futuro is not None:
            return False
        ctrl = self.controlador
        if ctrl.en_play is not None and ctrl.en_play():
            return False
        if self._hay_emergente_abierta(ctrl.panel.window()):
            return False
        return not self._otra_lectura_pendiente()

    def _tick(self):
        if not self.puede_releer():
            self.sincronizar()
            return
        try:
            config = self.controlador.obtener()
        except ValueError:
            return
        if self._executor is None:
            self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="nombres-directo")
        timeout = min(max(config.timeout_ms / 1000, 0.1), TIMEOUT_CATALOGO_S)
        host = config.host
        puerto = config.puerto

        def trabajo():
            cliente = ClienteDirecto(host, puerto, timeout=timeout)
            try:
                return cliente.catalogo()
            finally:
                cliente.cerrar()

        self._futuro = self._executor.submit(trabajo)
        self._reloj_recoger.start()

    def _recoger(self):
        if self._futuro is None or not self._futuro.done():
            return
        self._reloj_recoger.stop()
        futuro, self._futuro = self._futuro, None
        try:
            catalogo = futuro.result()
        except (ValueError, OSError):
            return
        if not self.puede_releer(ignorar_futuro=True):
            return
        self.controlador.aplicar_nombres_catalogo(catalogo)

    def eventFilter(self, objeto, evento):  # noqa: N802
        tipo = evento.type()
        if objeto is self.controlador.panel and tipo in (QEvent.Type.Show, QEvent.Type.Hide):
            self.sincronizar()
        elif objeto is self._ventana_vigilada and tipo in (QEvent.Type.WindowStateChange, QEvent.Type.Close):
            self.sincronizar()
        return super().eventFilter(objeto, evento)

    def cerrar(self):
        """Detiene temporizadores y cierra el ejecutor al destruirse el panel o cerrarse la app."""
        self._cerrado = True
        self._reloj.stop()
        self._reloj_recoger.stop()
        self._futuro = None
        if self._executor is not None:
            self._executor.shutdown(wait=False, cancel_futures=True)
            self._executor = None
        if self._ventana_vigilada is not None and isValid(self._ventana_vigilada):
            self._ventana_vigilada.removeEventFilter(self)
        self._ventana_vigilada = None
