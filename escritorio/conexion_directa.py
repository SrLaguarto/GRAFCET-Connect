"""Selector de modo y lista de uniones de la vista de E/S."""
from copy import copy, deepcopy
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QObject, QSignalBlocker, Qt, QTimer, Signal
from PySide6.QtWidgets import QDialog, QLabel, QHBoxLayout, QLineEdit, QListWidgetItem, QMainWindow, QPushButton
from PySide6.QtWidgets import QStackedWidget, QVBoxLayout, QWidget

from conexion.configuracion import Configuracion, Senal
from conexion.uniones import Union
from grafcet.diagnostics import DiagnosticError
from . import estilo
from .campos_medidos import ComboMedido
from .entradas_salidas import ListaDentroDeVentana

AYUDA_MODBUS = "Arrastra una variable a su canal o haz clic en la variable y luego en el canal."
PAPELES_MODBUS = (
    "GRAFCET Connect actúa como maestro (cliente Modbus); el simulador de procesos, como esclavo (servidor): "
    "en Factory I/O, driver «Modbus TCP/IP Server»."
)
AYUDA_DIRECTA = ("Arrastra una variable a su señal o haz clic en la variable y luego en la señal. "
                "En el simulador de fábricas, elige el controlador «Ninguno».")


class _SelectorModo(ListaDentroDeVentana, ComboMedido):
    pass


class PilaModos(QStackedWidget):
    def minimumSizeHint(self):
        return self.currentWidget().minimumSizeHint() if self.currentWidget() else super().minimumSizeHint()

    def sizeHint(self):
        return self.currentWidget().sizeHint() if self.currentWidget() else super().sizeHint()

    def heightForWidth(self, ancho):
        widget = self.currentWidget()
        if widget is None:
            return super().heightForWidth(ancho)
        alto = widget.heightForWidth(ancho)
        return alto if alto >= 0 else widget.minimumSizeHint().height()


@dataclass
class _BorradoVariables:
    asiento: tuple
    variables: set[str]
    asignaciones: dict[str, list[Senal | Union]]
    aplicado: bool = False


class PanelDirecto(QObject):
    traer = Signal()

    @staticmethod
    def _estado_neutro(panel):
        """Tras activar el servidor web, el aviso deja de verse como error (queda en tinta, con el punto neutro)."""
        estilo.poner(panel.fila_estado, fallo=False)
        panel.check.setText("●")
        panel.check.setStyleSheet(f"background:transparent; color:{estilo.TINTA_3}; border-radius:{estilo.R_M}px; "
                                  f"font-size:{panel.letra}px; font-weight:600")

    def __init__(self, panel):
        super().__init__(panel)
        self.panel = panel
        from .ayuda_servidor_web import AyudaServidorWeb
        self.ayuda_servidor = AyudaServidorWeb(panel.estado, panel.fila_estado.layout(), panel.fila_estado,
                                               al_activar=lambda: self._estado_neutro(panel))
        self.catalogo = []
        self.revision_dibujo = 0
        self._firma_dibujo = None
        self._valores_presentados = {}
        self._clave_variables = None
        self._uniones_pendientes = None
        self.edicion = None
        self.editable = None
        self._borrados: list[_BorradoVariables] = []
        self.dialogo_traer = None
        self.dialogo_arreglar = None
        self.dialogo_resumen = None
        self.firma_catalogo = None
        self.catalogo_leido = False
        self.cliente_catalogo = None
        self.reunidas_lectura = 0
        self.avisos_lectura = []
        self.dialogo_otra_escena = None
        self.en_play = None
        self.lectura_pendiente = None
        self._nombres_recientes = {}
        self._resumen_temporal = ""
        self._avisos_importantes = []
        self._ultimos_motivos = []
        self._reloj_resumen = QTimer(self)
        self._reloj_resumen.setSingleShot(True)
        self._reloj_resumen.timeout.connect(self._expirar_resumen)
        from .refresco_nombres_directo import RefrescoNombresDirecto
        self.refresco_nombres = RefrescoNombresDirecto(self)
        from .traer_modelo import HistorialUniones
        self.historial = HistorialUniones()
        self.traer.connect(self.abrir_traer)
        self.config_modbus = None
        self.config_directa = Configuracion(host="localhost", puerto=7410, modo="directo")
        self.modo_pendiente = None
        self.cargando = False
        self.selector = _SelectorModo()
        self.selector.addItem("Modbus TCP/IP", "modbus")
        self.selector.addItem("Conexión directa (simulador de fábricas)", "directo")
        self.selector.setAccessibleName("Modo de conexión")
        panel._slot_selector.addWidget(self.selector)
        self.ayuda_modbus = QLabel(PAPELES_MODBUS)
        self.ayuda_modbus.setWordWrap(True)
        self.ayuda_modbus.setMargin(estilo.E2)
        panel.cabecera.layout().addWidget(self.ayuda_modbus)
        self.paginas = PilaModos()
        scroll = panel._partes[1]
        self.scroll = scroll
        self.viewport = scroll.viewport()
        self.viewport.installEventFilter(self)
        scroll.takeWidget()
        self.paginas.addWidget(panel.lienzo)
        self.widget = QWidget()
        self.paginas.addWidget(self.widget)
        contenedor = QWidget()
        layout = QVBoxLayout(contenedor)
        layout.setContentsMargins(12, 10, 12, 12)
        layout.setSpacing(8)
        layout.addWidget(self.paginas, 1)
        scroll.setWidget(contenedor)
        panel.lienzo.layout().itemAtPosition(0, 0).widget().hide()
        panel.lienzo.layout().setContentsMargins(0, 4, 0, 4)
        self._crear_panel()
        self._crear_escena()
        self._conectar_listas()

    def _conectar_listas(self):
        entradas, salidas = self.panel.lista_entradas, self.panel.lista_salidas
        for lista, otra in ((entradas, salidas), (salidas, entradas)):
            lista.seleccion_simple.connect(otra.clearSelection)
            lista.puede_eliminar = self.puede_eliminar
            lista.eliminar.connect(self.eliminar_seleccion)
            lista.historial.connect(self.editar_historial)

    def _crear_escena(self):
        panel = self.panel
        from .resumen_escena import ResumenEscena
        self.resumen_escena = ResumenEscena(panel)
        self.resumen_escena.layout().setContentsMargins(estilo.E3, 0, estilo.E3, 0)
        panel.cabecera.layout().addWidget(self.resumen_escena)
        self.resumen_escena.hide()
        self.b_quitar_sin_senal = QPushButton("Quitar uniones sin señal")
        self.b_quitar_sin_senal.clicked.connect(self.abrir_otra_escena)
        self.b_quitar_sin_senal.hide()
        from .pie_escena import PieEscena
        self.pie_escena = PieEscena(panel, self.b_quitar_sin_senal)
        self.selector.currentIndexChanged.connect(self.cambiar_modo)

    def _crear_panel(self):
        from .directa_marco import MarcoDirecto
        layout = QVBoxLayout(self.widget)
        layout.setContentsMargins(0, 0, 0, 0)
        self.dibujo = MarcoDirecto(self)
        layout.addWidget(self.dibujo)
        self.b_traer.clicked.connect(self.traer)
        self.host.editingFinished.connect(self.aplicar)
        self.puerto.editingFinished.connect(self.aplicar)

    def ajustar_selector(self, compacto):
        texto = "Conexión directa" if compacto else "Conexión directa (simulador de fábricas)"
        if self.selector.itemText(1) != texto:
            self.selector.setItemText(1, texto)
            self.selector.medir()

    def cambiar_modo(self):
        if self.cargando or self.panel.doc is None:
            return
        modo = self.selector.currentData()
        if modo == self.panel.config.modo:
            return
        if self.panel.conectado:
            self.modo_pendiente = modo
            with QSignalBlocker(self.selector):
                self.selector.setCurrentIndex(self.selector.findData(self.panel.config.modo))
            self.panel.desconectar.emit()
            return
        self._cargar_modo(modo)

    def completar_cambio(self):
        if self.modo_pendiente is None or self.panel.conectado:
            return
        modo, self.modo_pendiente = self.modo_pendiente, None
        aviso = self.panel.estado._texto if self.panel.estado._estado == "error" else ""
        self._cargar_modo(modo, aviso)

    def _cargar_modo(self, modo, aviso=""):
        try:
            actual = self.panel.obtener()
        except ValueError:
            actual = self.panel.config
        if actual.modo == "directo":
            self.config_directa = actual
        else:
            self.config_modbus = actual
        if self.config_directa.modelo and self.config_directa.modelo != self.panel.doc["id"]:
            self.config_directa = Configuracion(host="localhost", puerto=7410, modo="directo")
        nuevo = self.config_directa if modo == "directo" else self.config_modbus
        if nuevo is not None:
            nuevo.modelo = self.panel.doc["id"]
        self.panel.cargar(self.panel.doc, deepcopy(nuevo))
        self.panel.mostrar_estado("error" if aviso else "desconectado", aviso or "Desconectado", reintentar=False)
        self.panel.aplicar.emit(self.panel.config)

    def seleccionar(self, modo):
        self.cargando = True
        self.ayuda_modbus.setVisible(modo == "modbus")
        self.selector.setCurrentIndex(1 if modo == "directo" else 0)
        self.paginas.setCurrentIndex(1 if modo == "directo" else 0)
        self.panel.ayuda_vacio.setText(AYUDA_DIRECTA if modo == "directo" else AYUDA_MODBUS)
        self.paginas.updateGeometry()
        self.paginas.parentWidget().layout().invalidate()
        self.ajustar_alto()
        self.cargando = False
        self.aplicar_estilo()
        if modo == "modbus":
            self._clave_variables = None
            self.dibujo._clave_layout = None
            self.dibujo._pendiente = False
            self._uniones_pendientes = None
            self.resumen_escena.hide()
            self.b_quitar_sin_senal.hide()
        self.refresco_nombres.sincronizar()

    def eventFilter(self, objeto, evento):
        if evento.type() == QEvent.Type.Resize and objeto is self.viewport:
            self.ajustar_alto()
        return super().eventFilter(objeto, evento)

    def ajustar_alto(self):
        contenedor = self.scroll.widget()
        if contenedor is None:
            return
        if self.selector.currentData() == "directo":
            alto = max(self.scroll.viewport().height(), contenedor.minimumSizeHint().height())
            contenedor.setMaximumHeight(alto)
        else:
            contenedor.setMaximumHeight(16777215)

    def reiniciar(self):
        """Descarta el catálogo, las señales, los valores y los mapas en memoria del proyecto anterior."""
        self.catalogo = []
        self.catalogo_leido = False
        self.firma_catalogo = None
        self.cliente_catalogo = None
        self.reunidas_lectura = 0
        self.avisos_lectura = []
        self._uniones_pendientes = None
        self._nombres_recientes.clear()
        self._resumen_temporal = ""
        self._avisos_importantes = []
        self._ultimos_motivos = []
        self._reloj_resumen.stop()
        self._valores_presentados.clear()
        self._clave_variables = None
        self._firma_dibujo = None
        self.panel.terminales.clear()
        self.panel.indicadores.clear()
        self.dibujo._terminales.clear()
        self.dibujo._limpiar_terminales(inmediato=True)
        self.dibujo._clave_layout = None
        self.dibujo._eleccion = None
        self.dibujo._pendiente = False
        self.resumen_escena.hide()
        self.b_quitar_sin_senal.hide()
        self.config_modbus = None
        self.config_directa = Configuracion(host="localhost", puerto=7410, modo="directo")

    def cargar(self, doc, config):
        if self.edicion is not None:
            self.historial.sincronizar(self.edicion.ed, config)
        self.panel.doc = doc
        self.panel.config = deepcopy(config)
        self.panel.variables = [v for v in doc["variables"] if v["role"] in ("input", "output")]
        self.panel.firma_modelo = self.panel.firma(doc)
        self._uniones_pendientes = None
        self.seleccionar("directo")
        self.host.setText(config.host)
        self.puerto.setValue(config.puerto)
        self.dibujar()
        return []

    def _firma(self, doc):
        uniones = self.panel.config.uniones
        return (doc["id"], self.panel.firma(doc),
                tuple((u.variable, u.id, u.nombre, u.tipo, u.papel, u.motivo) for u in uniones))

    def actualizar(self, doc):
        if self.edicion is not None and self.historial.sincronizar(self.edicion.ed, self.panel.config):
            resultado = self.cargar(doc, self.panel.config)
            self.aplicar()
            return resultado
        if self._firma(doc) == self._firma_dibujo:
            self.panel.doc = doc
            return []
        return self.cargar(doc, self.panel.config)

    def obtener(self):
        config = deepcopy(self.panel.config)
        config.host = self.host.text().strip()
        config.puerto = self.puerto.value()
        config.validar(self.panel.doc)
        return config

    def aplicar(self):
        try:
            self.panel.config = self.obtener()
        except ValueError as exc:
            self.panel.estado.setText(str(exc))
            return
        if self.firma_catalogo is not None and self.panel.config.modo == "directo":
            firma_u = tuple(
                (u.variable, u.id, u.nombre, u.tipo, u.papel, u.motivo)
                for u in self.panel.config.uniones
            )
            self._uniones_pendientes = firma_u
            self.firma_catalogo = (self.firma_catalogo[0], firma_u)
        self.panel.aplicar.emit(self.panel.config)

    def dibujar(self):
        self.revision_dibujo += 1
        self.panel.indicadores.clear()
        self.panel.indicadores_listas.clear()
        self._variables()
        en_sitio = self.dibujo.dibujar()
        if not en_sitio:
            self._valores_presentados.clear()
        if self.panel.redondeos or self.panel.avisos_entrada:
            self.panel._pintar_redondeos()
        cuenta = len(self.panel.config.uniones)
        self.panel.resumen.fijar((str(cuenta), "unión" if cuenta == 1 else "uniones"))
        self.panel.ayuda_vacio.show()
        self.aplicar_estilo()
        self._firma_dibujo = self._firma(self.panel.doc)

    def aplicar_estilo(self):
        alto = estilo.ESCALAS[self.panel.escala]["ALTO_CONTROL"]
        for control in (self.selector, self.host, self.puerto, self.b_traer, self.b_quitar_sin_senal):
            control.setFixedHeight(alto)
        self.selector.medir()

    def _variables(self):
        from .entradas_salidas import ALTO_VARIABLE, ROL_ASIGNADA, ROL_COLOR, COLOR_TIPO
        from PySide6.QtCore import QSize
        alto_var = ALTO_VARIABLE + (2 if self.panel.escala == "grande" else 0)
        conectadas = {u.variable for u in self.panel.config.uniones}
        clave = (alto_var, tuple((v["id"], v["name"], v["role"], v["type"]["kind"]) for v in self.panel.variables))
        total_items = self.panel.lista_entradas.count() + self.panel.lista_salidas.count()
        if clave == self._clave_variables and total_items == len(self.panel.variables):
            for lista in (self.panel.lista_entradas, self.panel.lista_salidas):
                for idx in range(lista.count()):
                    it = lista.item(idx)
                    vid = it.data(Qt.ItemDataRole.UserRole)
                    it.setData(ROL_ASIGNADA, vid in conectadas)
                    self.panel.indicadores_listas[vid] = it
                lista.viewport().update()
            return
        self._clave_variables = clave
        for papel, lista in (("input", self.panel.lista_entradas), ("output", self.panel.lista_salidas)):
            lista.clear()
            nombres = [v["name"] for v in self.panel.variables if v["role"] == papel]
            lista.contexto.fijar(nombres)
            titulo = "Sensores" if papel == "input" else "Actuadores"
            self.panel.cuentas[papel].setText(titulo)
            self.panel.badges[papel].setText(str(len(nombres)))
            for variable in self.panel.variables:
                if variable["role"] != papel:
                    continue
                item = QListWidgetItem(variable["name"])
                item.setSizeHint(QSize(0, alto_var))
                item.setData(Qt.ItemDataRole.UserRole, variable["id"])
                item.setData(ROL_COLOR, COLOR_TIPO.get(variable["type"]["kind"]))
                item.setData(ROL_ASIGNADA, variable["id"] in conectadas)
                item.setToolTip(variable["name"])
                lista.addItem(item)
                self.panel.indicadores_listas[variable["id"]] = item

    def resolver_senal(self, senal_id):
        """Busca una señal por id en el catálogo actual o por nombre/papel si su unión quedó con un id antiguo."""
        senal = next((s for s in self.catalogo if s["id"] == senal_id), None)
        if senal is not None:
            return senal
        union = next((u for u in self.panel.config.uniones if u.id == senal_id), None)
        if union is None:
            return None
        candidatas = [
            s for s in self.catalogo
            if s["name"] == union.nombre and s["kind"].lower() == union.papel
        ]
        return candidatas[0] if len(candidatas) == 1 else None

    def aviso_incompatibilidad(self, variable_id, senal_id):
        variable = next((v for v in self.panel.variables if v["id"] == variable_id), None)
        senal = self.resolver_senal(senal_id)
        if variable is None:
            return
        if senal is None:
            self.panel.estado.setText("La señal ya no está en el simulador; pulsa «Traer E/S» para actualizar.")
            return
        from .textos import nombre_tipo
        from conexion.uniones import TIPOS
        tipo_var = nombre_tipo(variable["type"]["kind"])
        tipo_sig = nombre_tipo(TIPOS.get(senal["type"].lower(), senal["type"].lower()))
        self.panel.estado.setText(
            f"«{variable['name']}» ({tipo_var}) no es compatible con «{senal['name']}» ({tipo_sig})."
        )

    def unir(self, variable_id, senal_id):
        variable = next((v for v in self.panel.variables if v["id"] == variable_id), None)
        senal = self.resolver_senal(senal_id)
        if variable is None or senal is None:
            if variable is not None:
                self.aviso_incompatibilidad(variable_id, senal_id)
            return
        actual_id = senal["id"]
        union = Union(variable_id, actual_id, senal["name"], senal["type"], senal["kind"].lower())
        if not union.compatible(variable):
            self.aviso_incompatibilidad(variable_id, actual_id)
            return
        self.panel.config.uniones = [
            u for u in self.panel.config.uniones
            if u.variable != variable_id and u.id not in (senal_id, actual_id)
        ] + [union]
        self.aplicar()
        self.dibujar()
        if union.redondea_salida(variable):
            from conexion.uniones import aviso_decimal_entero
            self.mostrar_resumen(aviso_decimal_entero(variable["name"], senal["name"]))

    def quitar(self, identidad):
        self.panel.config.uniones = [u for u in self.panel.config.uniones if u.id != identidad]
        if "se enviará redondeado" in self._resumen_temporal:
            self.mostrar_resumen("")
        self.aplicar()
        self.dibujar()

    def configuracion(self):
        from .filtro_senales import ConfiguracionDirecta
        dialogo = ConfiguracionDirecta(self)
        if dialogo.exec() == QDialog.DialogCode.Accepted:
            self.panel.config = dialogo.config
            self.aplicar()
            self.dibujar()

    def ocupado(self, on):
        self.actualizar_selector(on)
        self.host.setEnabled(not on)
        self.puerto.setEnabled(not on)
        if not on:
            self._uniones_pendientes = None

    def actualizar_selector(self, ocupado):
        cambiable = self.panel.estado._estado in ("conectado", "reconectando")
        self.selector.setEnabled(self.modo_pendiente is None and (not ocupado or cambiable))

    def abrir_traer(self):
        if self.edicion is None:
            self.panel.estado.setText("Abre un proyecto editable para traer E/S")
            return
        from .traer_dialogo import DialogoTraer
        self.dialogo_traer = DialogoTraer(self)
        self.dialogo_traer.open()

    def abrir_arreglar(self):
        if self.edicion is None:
            self.panel.estado.setText("Abre un proyecto editable para arreglar las señales")
            return
        from .traer_dialogo import DialogoArreglar
        self.dialogo_arreglar = DialogoArreglar(self)
        self.dialogo_arreglar.open()

    def mostrar_valores(self, valores):
        from decimal import Decimal
        from fractions import Fraction
        from .entradas_salidas import NIVEL_ACTIVO, NIVEL_ASIGNADO
        from .textos import numero
        for identidad, terminal in self.dibujo._terminales.items():
            variable = terminal.variable
            valor = valores.get(variable["id"]) if variable else None
            firma = (terminal, valor)
            if self._valores_presentados.get(identidad) == firma:
                continue
            self._valores_presentados[identidad] = firma
            numerica = terminal.senal["type"].lower() != "bit"
            texto = str(valor) if numerica and valor is not None else ""
            # Las enteras tal cual; las que traen parte decimal, siempre con 2 decimales (petición del responsable, 10-dic).
            if texto and not isinstance(valor, (bool, int)):
                if isinstance(valor, (float, Decimal, Fraction)) or "." in texto or "," in texto:
                    texto = numero(valor.replace(",", ".") if isinstance(valor, str) else valor, 2)
            if terminal.valor.text() != texto:
                terminal.valor.setText(texto)
            if variable is not None:
                try:
                    activo = bool(Fraction(valor)) if isinstance(valor, str) else bool(valor)
                except (ValueError, TypeError, ZeroDivisionError):
                    activo = False
                terminal.led.fijar_nivel(NIVEL_ACTIVO if activo else NIVEL_ASIGNADO)

    def establecer_edicion(self, edicion, editable=None):
        self.editable = editable
        if self.edicion is edicion:
            return
        if self.edicion is not None:
            self.edicion.cambiado.disconnect(self.editor_cambiado)
        self.edicion = edicion
        self._borrados.clear()
        if edicion is not None:
            edicion.cambiado.connect(self.editor_cambiado)

    def editor_cambiado(self):
        if self.edicion is None or self.panel.doc is None:
            return
        if self.panel.config.modelo != self.edicion.ed.model["id"]:
            return
        self.panel.actualizar(self.edicion.ed.model)

    def puede_eliminar(self):
        return (self.edicion is not None and (self.editable is None or self.editable())
                and self.panel.config.modelo == self.edicion.ed.model["id"])

    def editar_historial(self, rehacer):
        if self.puede_eliminar():
            if rehacer:
                self.edicion.rehacer()
            else:
                self.edicion.deshacer()

    def eliminar_seleccion(self):
        if not self.puede_eliminar():
            return
        listas = (self.panel.lista_entradas, self.panel.lista_salidas)
        ids = {it.data(Qt.ItemDataRole.UserRole) for lista in listas for it in lista.selectedItems()}
        edicion = self.edicion
        variables = {v["id"]: v["name"] for v in edicion.ed.model["variables"] if v["id"] in ids}
        if not variables:
            return
        # Sin confirmación, como en Variables: se deshace con Ctrl+Z (decisión del responsable, 27-nov).
        self.panel.cancelar_eleccion()
        self._borrar_variables(edicion, variables)

    def _borrar_variables(self, edicion, variables):
        borradas, avisos = set(), []
        editor = edicion.ed

        def borrar():
            for vid, nombre in variables.items():
                try:
                    editor.delete_variable(vid)
                except DiagnosticError as exc:
                    detalle = ", ".join(edicion.sust(d.message) for d in exc.diagnostics)
                    avisos.append(f"«{nombre}»: {detalle}")
                else:
                    borradas.add(vid)

        def registrar():
            if borradas:
                mapas = self._mapas_del_modelo(editor.model["id"])
                asignaciones = {modo: deepcopy([s for s in senales if s.variable in borradas])
                                for modo, senales in mapas.items()}
                self._borrados.append(_BorradoVariables(editor.undo_stack[-1], borradas, asignaciones))
            if avisos:
                edicion.informar(avisos[0])

        edicion._atomico("Eliminar variables", borrar, hueco=False, antes_de_notificar=registrar)

    def _mapas_del_modelo(self, modelo):
        actual = self.panel.config
        modbus = actual if actual.modo == "modbus" else self.config_modbus
        directa = actual if actual.modo == "directo" else self.config_directa
        mapas = {}
        if modbus is not None and modbus.modelo == modelo:
            mapas["modbus"] = modbus.senales
        if directa.modelo == modelo:
            mapas["directo"] = directa.uniones
        return mapas

    def sincronizar_borrados(self, doc):
        """Deshacer y rehacer acompañan a las variables con sus asignaciones de ambos modos."""
        if not self._borrados or self.edicion.ed.model["id"] != doc["id"]:
            return None
        editor = self.edicion.ed
        activas = {id(a[2]) for a in editor.undo_stack}
        deshechas = {id(a[2]) for a in editor.redo_stack}
        vigentes = activas | deshechas
        self._borrados[:] = [op for op in self._borrados if id(op.asiento[2]) in vigentes]
        mapas = self._mapas_del_modelo(doc["id"])
        actual = self.panel.config
        recargar = False
        for op in self._borrados:
            ahora = id(op.asiento[2]) in activas
            if ahora == op.aplicado:
                continue
            op.aplicado = ahora
            for modo, senales in mapas.items():
                antes = list(senales)
                if ahora:
                    senales[:] = [s for s in senales if s.variable not in op.variables]
                else:
                    self._restaurar_asignaciones(senales, op.asignaciones.get(modo, ()))
                recargar |= modo == actual.modo and senales != antes
        return actual if recargar else None

    @staticmethod
    def _restaurar_asignaciones(actuales, retiradas):
        variables = {s.variable for s in actuales}
        destinos = {(s.area, s.direccion) for s in actuales}
        actuales.extend(deepcopy(s) for s in retiradas
                        if s.variable not in variables and (s.area, s.direccion) not in destinos)

    def _expirar_resumen(self):
        self._resumen_temporal = ""
        self.avisar_escena(self._ultimos_motivos)

    def mostrar_resumen(self, texto, importantes=None, duracion_ms=8000):
        self.dialogo_resumen = None
        linea = " · ".join(p.strip() for p in texto.splitlines() if p.strip())
        self._resumen_temporal = linea
        self._avisos_importantes = list(importantes) if importantes else []
        if linea:
            self._reloj_resumen.start(max(50, int(duracion_ms)))
        else:
            self._reloj_resumen.stop()
        ventana = self.panel.window()
        if isinstance(ventana, QMainWindow) and linea:
            ventana.statusBar().showMessage(linea, max(50, int(duracion_ms)))
        self.avisar_escena(self._ultimos_motivos)

    def aplicar_nombres_catalogo(self, nuevo_catalogo):
        """Actualiza solo nombres de señales de mismo id (SCD22) y repinta si hubo cambios."""
        from .refresco_nombres_directo import actualizar_nombres_catalogo
        cambios = actualizar_nombres_catalogo(self.panel.config, self.catalogo, nuevo_catalogo)
        if not cambios:
            return False
        if self.cliente_catalogo is not None:
            self._nombres_recientes.update(cambios)
        if self.firma_catalogo is not None:
            firma_senales = tuple((s["id"], s["name"], s["type"], s["kind"]) for s in self.catalogo)
            firma_uniones = tuple(
                (u.variable, u.id, u.nombre, u.tipo, u.papel, u.motivo) for u in self.panel.config.uniones
            )
            if self._uniones_pendientes is not None:
                self._uniones_pendientes = firma_uniones
            self.firma_catalogo = (firma_senales, firma_uniones)
        self.dibujar()
        if self.panel.conectado and self.panel._ultimos_valores:
            self.mostrar_valores(self.panel._ultimos_valores)
        return True

    def _aplicar_nombres_recientes(self, uniones_origen, senales_lista):
        if not self._nombres_recientes:
            return uniones_origen, senales_lista
        uniones = [copy(u) for u in uniones_origen]
        senales = [dict(s) for s in senales_lista]
        for union in uniones:
            dato = self._nombres_recientes.get(union.id)
            if dato is not None and dato[:2] == (union.tipo.lower(), union.papel):
                union.nombre = dato[2]
        for senal in senales:
            dato = self._nombres_recientes.get(senal["id"])
            if dato is not None and dato[:2] == (senal["type"].lower(), senal["kind"].lower()):
                senal["name"] = dato[2]
        return uniones, senales

    def refrescar_catalogo(self, origen):
        from conexion.intercambio_directo import TransporteDirecto
        if self.panel.doc is None or self.panel.config.modo != "directo":
            return
        if isinstance(origen, dict):
            cliente = origen["cliente"]
            modelo = origen["modelo"]
            uniones_origen = origen["uniones"]
            senales_lista = origen["senales"]
            avisos_origen = origen["avisos"]
            mapa_pendiente = origen.get("mapa_pendiente", False)
        elif isinstance(origen, TransporteDirecto):
            cliente = origen
            modelo = origen.config.modelo
            uniones_origen = origen.config.uniones
            senales_lista = list(origen.senales.values())
            avisos_origen = list(origen.avisos)
            mapa_pendiente = True
        else:
            return
        if cliente is not self.cliente_catalogo:
            self._nombres_recientes.clear()
        else:
            uniones_origen, senales_lista = self._aplicar_nombres_recientes(uniones_origen, senales_lista)
        anteriores = {u.variable: u.id for u in self.panel.config.uniones}
        mismo_modelo = modelo == self.panel.doc["id"]
        uniones = uniones_origen if mismo_modelo else self.panel.config.uniones
        firma_u = tuple((u.variable, u.id, u.nombre, u.tipo, u.papel, u.motivo) for u in uniones)
        if self._uniones_pendientes is not None:
            if mapa_pendiente and firma_u != self._uniones_pendientes:
                uniones = self.panel.config.uniones
                firma_u = self._uniones_pendientes
                mismo_modelo = False
            else:
                self._uniones_pendientes = None
        firma = (tuple((s["id"], s["name"], s["type"], s["kind"]) for s in senales_lista), firma_u)
        lectura = cliente is not self.cliente_catalogo or self.firma_catalogo is None
        lectura = lectura or firma[0] != self.firma_catalogo[0]
        if lectura or firma != self.firma_catalogo:
            if mismo_modelo:
                self.panel.config.uniones = deepcopy(uniones)
            self.firma_catalogo = firma
            self.catalogo = list(senales_lista)
            from .escena_modelo import contar_reunidas
            self.catalogo_leido = True
            if lectura:
                self.cliente_catalogo = cliente
                self.reunidas_lectura = contar_reunidas(anteriores, self.panel.config)
                self.avisos_lectura = list(avisos_origen)
                from conexion.filtro_directo import actualizar
                actualizar(self.panel.config, self.catalogo)
            self.dibujar()

    def avisar_escena(self, motivos):
        from .escena_modelo import de_otra_escena, resumen_lectura
        self._ultimos_motivos = list(motivos)
        config = self.panel.config
        ausentes = de_otra_escena(config, self.catalogo) if self.catalogo_leido else []
        self.b_quitar_sin_senal.setVisible(bool(ausentes) and self.edicion is not None)
        reunidas = [a for a in self.avisos_lectura if "vuelto a unir" in a.lower()]
        importantes = list(dict.fromkeys([*self._avisos_importantes, *reunidas]))
        detalles = list(dict.fromkeys([*importantes, *motivos]))
        mostrar = bool(self._resumen_temporal) or bool(importantes) or (
            self.catalogo_leido and bool(motivos or self.reunidas_lectura)
        )
        self.resumen_escena.setVisible(mostrar)
        if not mostrar:
            return
        if self._resumen_temporal:
            texto = self._resumen_temporal
        elif self.catalogo_leido:
            texto = resumen_lectura(config, self.catalogo, self.reunidas_lectura)
            if importantes and not self.reunidas_lectura:
                texto = " · ".join([texto, *importantes])
        else:
            texto = " · ".join(importantes)
        self.resumen_escena.fijar(texto, detalles)
        if any("ya está unida" in a for a in importantes):
            self.resumen_escena.detalle.show()
            self.resumen_escena._actualizar()

    @staticmethod
    def preparar_limpieza(grupo):
        tabla = grupo.tabla
        tabla.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        vacio = QLabel("No hay uniones sin señal.")
        grupo.contenido.layout().insertWidget(0, vacio)

        def actualizar():
            hay_filas = tabla.rowCount() > 0
            vacio.setVisible(not hay_filas)
            tabla.setVisible(hay_filas)
            grupo.borrar_variables.setEnabled(hay_filas)

        tabla.model().rowsInserted.connect(actualizar)
        tabla.model().rowsRemoved.connect(actualizar)
        actualizar()

    def abrir_otra_escena(self):
        if self.edicion is None:
            return
        from .otra_escena import DialogoOtraEscena
        self.dialogo_otra_escena = DialogoOtraEscena(self)
        self.preparar_limpieza(self.dialogo_otra_escena.grupo)
        self.dialogo_otra_escena.open()


def configuracion_inicial(proyecto, documento, canales):
    """Solo un proyecto nuevo nace directo; un archivo anterior sigue usando Modbus."""
    if proyecto[0] == "nuevo":
        return Configuracion(host="localhost", puerto=7410, modo="directo", modelo=documento["id"])
    return Configuracion(modelo=documento["id"], canales=deepcopy(canales))
