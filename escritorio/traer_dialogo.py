"""Ventana modal de lectura, revisión, importación y arreglo de E/S."""
from concurrent.futures import ThreadPoolExecutor

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from conexion.http_directo import AVISO_SIN_SERVIDOR, ClienteDirecto
from . import estilo
from .componentes_comunes import acotar_desplegable
from .entradas_salidas import DialogoES, ListaDentroDeVentana, _CasillaCentrada
from .medidas_propiedades import ancho_maximo
from .paneles import EtiquetaElidida
from .textos import nombre_tipo
from .traer_celdas import ROL_AUTO, NombrePropuesto, ajustar_casillas
from .traer_modelo import (
    PropuestaArreglo,
    Propuestas,
    aplicar_arreglo,
    interna,
    nombre_visible,
    traer,
)


_ETIQUETAS_TIPO = {"bit": "bool", "int": "int", "float": "decimal"}
TEXTO_EXPLICACION_ARREGLO = (
    "Han cambiado señales en el simulador (por ejemplo, al sustituir o reconfigurar una pieza). "
    "Revisa las variables afectadas para volver a unirlas con su señal actual sin cambiar tu GRAFCET:"
)


class _SelectorSenal(ListaDentroDeVentana, QComboBox):
    pass


def _repartir_tabla(tabla):
    ancho_vp = tabla.viewport().width()
    if ancho_vp <= 0:
        return
    cab = tabla.horizontalHeader()
    fm = tabla.fontMetrics()
    pide_col1 = cab.sectionSizeFromContents(1).width()
    for r in range(tabla.rowCount()):
        if tabla.isRowHidden(r):
            continue
        it = tabla.item(r, 1)
        if it is not None and it.text():
            pide_col1 = max(pide_col1, fm.horizontalAdvance(it.text()) + 16)
    fijas = tabla.columnWidth(0) + tabla.columnWidth(3) + tabla.columnWidth(4)
    disponible = max(120, ancho_vp - fijas)
    min_col2 = getattr(tabla, "_ancho_min_col2", 240)
    tabla.setColumnWidth(1, min(pide_col1, max(100, disponible - min_col2)))


def _alto_tabla_visible(tabla):
    cabecera_h = tabla.horizontalHeader()
    cabecera_h.ensurePolished()
    alto_cab = max(32, cabecera_h.height(), cabecera_h.sizeHint().height())
    alto_filas = sum(tabla.rowHeight(r) for r in range(tabla.rowCount()) if not tabla.isRowHidden(r))
    alto_tabla = alto_cab + alto_filas + 2 * tabla.frameWidth() + 6
    tabla.setMinimumHeight(min(300, max(48, alto_tabla)))
    tabla.setMaximumHeight(min(340, max(48, alto_tabla)))


def _configurar_cabeceras_tabla(tabla, etiquetas, ancho_col2_min, ancho_sentido, ancho_tipo):
    tabla.setHorizontalHeaderLabels(etiquetas)
    tabla.verticalHeader().hide()
    tabla.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    tabla.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
    tabla.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
    tabla.ensurePolished()
    cabecera_h = tabla.horizontalHeader()
    cabecera_h.ensurePolished()
    fm_cab = cabecera_h.fontMetrics()
    fm_cel = tabla.fontMetrics()
    tabla._ancho_min_col2 = fm_cab.horizontalAdvance(ancho_col2_min) + 16
    tabla.setColumnWidth(
        3, max(76, fm_cab.horizontalAdvance(etiquetas[3]) + 16, fm_cel.horizontalAdvance(ancho_sentido) + 20)
    )
    tabla.setColumnWidth(
        4, max(84, fm_cab.horizontalAdvance(etiquetas[4]) + 16, fm_cel.horizontalAdvance(ancho_tipo) + 20)
    )
    return fm_cab, fm_cel


def _texto_error_servidor(mensaje, activable):
    from .ayuda_servidor_web import MANUAL, no_responde
    if AVISO_SIN_SERVIDOR not in mensaje:
        return mensaje
    if activable:
        paso = "Pulsa «Activar el servidor web». Reinicia el simulador"
    elif MANUAL in mensaje:
        paso = "Activa el servidor web en la configuración del simulador. Reinícialo"
    else:
        paso = "Abre o reinicia el simulador"
    return f"{no_responde(mensaje)}. {paso} con el controlador en «Ninguno» y pulsa «Volver a leer»."


class _DialogoFlotanteDirecto(DialogoES):
    """Base común para los diálogos flotantes de lectura de catálogo de conexión directa."""

    def __init__(self, controlador, *, titulo, texto_aceptar, accesible_cerrar, prefijo_hilo):
        super().__init__(
            controlador.panel,
            titulo=titulo,
            texto_aceptar=texto_aceptar,
            color_borde=estilo.ACENTO,
            margen_marco=estilo.E2,
        )
        self._preferido = (ancho_maximo(), 610)
        self.anfitrion = controlador.panel.window()
        self.controlador = controlador
        self.setModal(True)
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix=prefijo_hilo)
        self.futuro = None
        self.cabecera.boton_cerrar.setAccessibleName(accesible_cerrar)
        self.timer = QTimer(self)
        self.timer.setInterval(20)
        self.finished.connect(self.cerrar_trabajo)

    def showEvent(self, evento):
        super().showEvent(evento)
        self._repartir_columnas()
        QTimer.singleShot(0, self, self._repartir_columnas)

    def _al_redimensionar_anfitrion(self):
        super()._al_redimensionar_anfitrion()
        self._repartir_columnas()

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        self._repartir_columnas()

    def _repartir_columnas(self):
        pass

    def _fuente_titulo(self):
        fuente = QFont(self.font())
        fuente.setPixelSize(estilo.T_PEQUENA)
        return fuente

    def cerrar_trabajo(self):
        self.timer.stop()
        self.executor.shutdown(wait=False, cancel_futures=True)

    def _lanzar_lectura_catalogo(self):
        config = self.controlador.obtener()

        def trabajo():
            cliente = ClienteDirecto(config.host, config.puerto, timeout=config.timeout_ms / 1000)
            try:
                return cliente.catalogo()
            finally:
                cliente.cerrar()

        self.futuro = self.executor.submit(trabajo)
        self.timer.start()
        return config


class PanelArregloSenales(QWidget):
    """Tabla compartida por «Arreglar» y el paso previo de «Traer E/S»."""

    estado_cambiado = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.propuesta = None
        self.combos = []
        self.casillas = []
        self.cambiando = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(estilo.E2)
        self.explicacion = QLabel(TEXTO_EXPLICACION_ARREGLO)
        self.explicacion.setWordWrap(True)
        self.explicacion.setStyleSheet(f"color:{estilo.TINTA}")
        layout.addWidget(self.explicacion)
        self.tabla = QTableWidget(0, 5, self)
        layout.addWidget(self.tabla)
        self.aviso_error = QLabel()
        self.aviso_error.setWordWrap(True)
        self.aviso_error.setStyleSheet(f"color:{estilo.ERROR}")
        layout.addWidget(self.aviso_error)
        self.aviso_error.hide()
        layout.addStretch(1)

    def cargar(self, propuesta):
        self.propuesta = propuesta
        self._construir_tabla()
        self._actualizar_estado()

    def puede_aplicar(self):
        return self.propuesta is not None and not self.propuesta.motivo_error()

    def altura_sugerida(self):
        return min(610, max(320, 210 + self.tabla.minimumHeight()))

    def aplicar(self, controlador):
        resumen = aplicar_arreglo(self.propuesta, controlador.historial)
        controlador.panel.config = self.propuesta.config
        controlador.catalogo = list(self.propuesta.catalogo)
        controlador.panel.actualizar(controlador.edicion.ed.model)
        controlador.aplicar()
        controlador.edicion.cambia()
        return resumen

    def repartir_columnas(self):
        tabla = self.tabla
        ancho_vp = tabla.viewport().width()
        if ancho_vp <= 0:
            return
        cab = tabla.horizontalHeader()
        fm = tabla.fontMetrics()
        pide = []
        for col in (1, 2):
            ancho = cab.sectionSizeFromContents(col).width()
            for r in range(tabla.rowCount()):
                it = tabla.item(r, col)
                if it is not None and it.text():
                    ancho = max(ancho, fm.horizontalAdvance(it.text()) + 16)
            pide.append(ancho)
        fijas = tabla.columnWidth(0) + tabla.columnWidth(4)
        disponible = max(180, ancho_vp - fijas)
        min_cab1 = cab.sectionSizeFromContents(1).width() + 8
        min_cab2 = cab.sectionSizeFromContents(2).width() + 8
        min_combo = min(200, max(120, disponible - min_cab1 - min_cab2))
        restante = max(min_cab1 + min_cab2, disponible - min_combo)
        col1 = max(min_cab1, min(pide[0], max(min_cab1, restante - max(min_cab2, pide[1]))))
        col2 = max(min_cab2, min(pide[1], max(min_cab2, restante - col1)))
        tabla.setColumnWidth(1, col1)
        tabla.setColumnWidth(2, col2)

    def _construir_tabla(self):
        filas = self.propuesta.filas
        self.combos.clear()
        self.casillas.clear()
        self.tabla.clearContents()
        self.tabla.setRowCount(len(filas))
        fm_cab, fm_cel = _configurar_cabeceras_tabla(
            self.tabla,
            ["Usar", "Variable", "Señal que tenía", "Señal actual", "Tipo"],
            "Señal actual",
            "Entrada",
            "Salida · Booleana",
        )
        self.cambiando = True
        for row, fila in enumerate(filas):
            self._poblar_fila(row, fila)
        self.cambiando = False
        ajustar_casillas(self.tabla)
        for r, combo in enumerate(self.combos):
            self.tabla.setRowHeight(r, max(self.tabla.rowHeight(r), combo.sizeHint().height() + 8))
        _alto_tabla_visible(self.tabla)
        self.tabla.setColumnWidth(0, fm_cab.horizontalAdvance("Usar") + 2 * estilo.E2)
        self.tabla.setColumnWidth(
            4, max(110, fm_cab.horizontalAdvance("Tipo") + 16, fm_cel.horizontalAdvance("Salida · Booleana") + 20)
        )
        self.tabla.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        self.tabla.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        self.tabla.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.tabla._repartir = self.repartir_columnas
        self.repartir_columnas()
        QTimer.singleShot(0, self, self.repartir_columnas)

    def _poblar_fila(self, row, fila):
        usar = QTableWidgetItem("")
        usar.setFlags(Qt.ItemFlag.ItemIsEnabled)
        casilla = _CasillaCentrada()
        casilla.setChecked(fila.marcada)
        casilla.setEnabled(bool(fila.opciones))
        casilla.toggled.connect(lambda on, r=row: self._cambiar_casilla(r, on))
        self.tabla.setCellWidget(row, 0, casilla)
        self.tabla.setItem(row, 0, usar)
        self.casillas.append(casilla)
        it_var = QTableWidgetItem(fila.variable["name"])
        it_var.setFlags(Qt.ItemFlag.ItemIsEnabled)
        it_var.setToolTip(fila.variable["name"])
        self.tabla.setItem(row, 1, it_var)
        it_ant = QTableWidgetItem(fila.union.nombre)
        it_ant.setFlags(Qt.ItemFlag.ItemIsEnabled)
        it_ant.setForeground(QColor(estilo.TINTA_2))
        it_ant.setToolTip(fila.union.nombre)
        self.tabla.setItem(row, 2, it_ant)
        combo = _SelectorSenal()
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        combo.setMinimumWidth(0)
        combo.setMaximumWidth(16777215)
        if fila.opciones:
            combo.addItem("Elige la señal…", None)
            for senal in fila.opciones:
                combo.addItem(nombre_visible(senal), senal["id"])
            if fila.senal_elegida is not None:
                idx = combo.findData(fila.senal_elegida["id"])
                if idx >= 0:
                    combo.setCurrentIndex(idx)
        else:
            combo.addItem("Sin señales libres compatibles", None)
            combo.setEnabled(False)
        acotar_desplegable(combo)
        combo.currentIndexChanged.connect(lambda _idx, r=row: self._cambiar_combo(r))
        celda_combo = QWidget()
        lay_combo = QHBoxLayout(celda_combo)
        lay_combo.setContentsMargins(4, 2, 4, 2)
        lay_combo.addWidget(combo)
        self.tabla.setCellWidget(row, 3, celda_combo)
        self.combos.append(combo)
        es_entrada = fila.union.papel == "input"
        tipo = nombre_tipo(_ETIQUETAS_TIPO[fila.union.tipo.lower()])
        texto_tipo = f"{'Entrada' if es_entrada else 'Salida'} · {tipo}"
        item_tipo = QTableWidgetItem(texto_tipo)
        item_tipo.setFlags(Qt.ItemFlag.ItemIsEnabled)
        item_tipo.setForeground(QColor(estilo.ACENTO_OSCURO if es_entrada else estilo.SIMULACION))
        item_tipo.setToolTip(texto_tipo)
        self.tabla.setItem(row, 4, item_tipo)

    def _cambiar_casilla(self, row, on):
        if self.cambiando:
            return
        fila = self.propuesta.filas[row]
        fila.marcada = on
        self._actualizar_estado()

    def _cambiar_combo(self, row):
        if self.cambiando:
            return
        fila = self.propuesta.filas[row]
        combo = self.combos[row]
        sid = combo.currentData()
        fila.senal_elegida = next((s for s in fila.opciones if s["id"] == sid), None)
        self.cambiando = True
        fila.marcada = fila.senal_elegida is not None
        self.casillas[row].setChecked(fila.marcada)
        self.cambiando = False
        self._actualizar_estado()

    def _actualizar_estado(self):
        error = self.propuesta.motivo_error() if self.propuesta is not None else ""
        self.aviso_error.setText(error)
        self.aviso_error.setVisible(bool(error))
        self.estado_cambiado.emit(self.puede_aplicar())


class DialogoTraer(_DialogoFlotanteDirecto):
    def __init__(self, controlador):
        super().__init__(
            controlador,
            titulo="Traer E/S del simulador de fábricas",
            texto_aceptar="Traer 0",
            accesible_cerrar="Cerrar Traer E/S",
            prefijo_hilo="traer-es",
        )
        self.propuestas = None
        self.tablas = []
        self.titulo_escena = None
        self._filas_escena = []
        self.leyenda_auto = None
        self.cambiando = False
        self.resumen = ""
        self.otra_escena = None
        self.en_paso_arreglo = False
        self._catalogo_actual = None
        self._anteriores = {}
        self._reunidas_exactas = []
        self._avisos_lectura = []
        self._resumenes_arreglo = []
        self._construir_cuerpo()
        self._construir_pie()
        self.b_leer.clicked.connect(self.leer)
        self.timer.timeout.connect(self.recoger)
        self.leer()

    def _construir_cuerpo(self):
        layout = self.cuerpo
        from .resumen_escena import ResumenEscena
        self.resumen_escena = ResumenEscena()
        self.estado = self.resumen_escena.etiqueta
        fila_aviso = QHBoxLayout()
        fila_aviso.addWidget(self.resumen_escena, 1)
        layout.addLayout(fila_aviso)
        from .ayuda_servidor_web import AyudaServidorWeb
        self.ayuda_servidor = AyudaServidorWeb(self.estado, fila_aviso, reintentar="Volver a leer")
        self.zona = self.contenedor_contenido
        self.paso_arreglo = PanelArregloSenales(self.zona)
        self.paso_arreglo.estado_cambiado.connect(self._estado_arreglo_cambiado)
        layout.addWidget(self.paso_arreglo)
        self.paso_arreglo.hide()
        self.paso_estandar = QWidget(self.zona)
        lay_estandar = QVBoxLayout(self.paso_estandar)
        lay_estandar.setContentsMargins(0, 0, 0, 0)
        lay_estandar.setSpacing(estilo.E2)
        self.grupos = QVBoxLayout()
        self.grupos.setContentsMargins(0, 0, 0, 0)
        lay_estandar.addLayout(self.grupos, 1)
        self.motivos = EtiquetaElidida()
        self.motivos.setWordWrap(False)
        self.motivos.setTextFormat(Qt.TextFormat.PlainText)
        self.motivos.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.motivos.setStyleSheet(f"color:{estilo.ERROR}")
        aviso = QHBoxLayout()
        aviso.addWidget(self.motivos, 1)
        self.b_corregir = QPushButton("Corregir nombres incompatibles")
        self.b_corregir.clicked.connect(self.corregir_nombres)
        aviso.addWidget(self.b_corregir)
        lay_estandar.addLayout(aviso)
        self.b_corregir.hide()
        self.motivos.hide()
        layout.addWidget(self.paso_estandar, 1)
        from .ayuda_lectura_es import AyudaLecturaES
        self.ayuda_lectura = AyudaLecturaES()
        layout.addWidget(self.ayuda_lectura, 1)
        self.ayuda_servidor.texto_cambiado.connect(self._mostrar_error)

    def _construir_pie(self):
        pie = self.pie
        self.b_traer = pie.boton_aceptar
        self.b_saltar = QPushButton("Saltar")
        self.b_saltar.setAutoDefault(False)
        estilo.poner(self.b_saltar, pieDialogo=estilo.ALTO_CONTROL == estilo.ALTO_ESTANDAR)
        self.b_saltar.clicked.connect(self._saltar_arreglo)
        pie.agregar_antes_aceptar(self.b_saltar)
        self.b_saltar.hide()
        self.b_leer = QPushButton("Volver a leer")
        self.b_leer.setAutoDefault(False)
        self.b_leer.setFixedHeight(estilo.ALTO_CONTROL)
        estilo.poner(self.b_leer, pieDialogo=estilo.ALTO_CONTROL == estilo.ALTO_ESTANDAR)
        pie.agregar_izquierda(self.b_leer)

    def _repartir_columnas(self):
        if self.en_paso_arreglo:
            self.paso_arreglo.repartir_columnas()
            return
        for tabla, _ in self.tablas:
            _repartir_tabla(tabla)

    def _ajustar_altos_botones(self):
        alto = estilo.ESCALAS[self.controlador.panel.escala]["ALTO_CONTROL"]
        for boton in self.findChildren(QPushButton):
            boton.setFixedHeight(alto)

    def _fijar_texto_aceptar(self, texto):
        self.b_traer.setText(texto)
        self.b_traer.setMinimumWidth(max(88, self.b_traer.sizeHint().width() + 8))

    def _estado_arreglo_cambiado(self, valido):
        if self.en_paso_arreglo:
            self.b_traer.setEnabled(valido)
            self._ajustar_altos_botones()

    def leer(self):
        if self.futuro is not None:
            return
        self.controlador._resumen_temporal = ""
        self.controlador._avisos_importantes = []
        self.controlador._reloj_resumen.stop()
        self.b_leer.setEnabled(False)
        self.b_traer.setEnabled(False)
        self.b_saltar.setEnabled(False)
        self.b_saltar.hide()
        self.paso_arreglo.hide()
        self.paso_estandar.hide()
        self.ayuda_lectura.hide()
        self.resumen_escena.show()
        self.poner_subtitulo("")
        config = self.controlador.obtener()
        self.estado.setText(self.ayuda_servidor.mostrar(f"{config.host}:{config.puerto} · Leyendo señales…"))
        self._lanzar_lectura_catalogo()

    def recoger(self):
        if self.futuro is None or not self.futuro.done():
            return
        self.timer.stop()
        futuro, self.futuro = self.futuro, None
        self.b_leer.setEnabled(True)
        try:
            catalogo = futuro.result()
        except (ValueError, OSError) as exc:
            mensaje = self.ayuda_servidor.mostrar(str(exc))
            self.estado.setText(mensaje)
            self._mostrar_error(mensaje, not self.ayuda_servidor.boton.isHidden())
            return
        from conexion.filtro_directo import actualizar
        from conexion.reconciliar import reconciliar
        uniones = self.controlador.panel.config.uniones
        self._anteriores = {u.variable: u.id for u in uniones}
        anteriores_info = {u.variable: (u.id, u.nombre) for u in uniones}
        self._avisos_lectura = reconciliar(self.controlador.panel.config, self.controlador.edicion.ed.model, catalogo)
        self._reunidas_exactas = [
            (anteriores_info[u.variable][1], u.nombre)
            for u in self.controlador.panel.config.uniones
            if u.variable in anteriores_info and u.id != anteriores_info[u.variable][0] and not u.motivo
        ]
        self._catalogo_actual = list(catalogo)
        self.controlador._nombres_recientes.clear()
        self.controlador.catalogo_leido = True
        self.controlador.avisos_lectura = self._avisos_lectura
        actualizar(self.controlador.panel.config, catalogo)
        self.controlador.catalogo = catalogo
        self.controlador.dibujar()
        self.controlador.aplicar()
        propuesta_arreglo = PropuestaArreglo(self.controlador.edicion, self.controlador.panel.config, catalogo)
        if propuesta_arreglo.filas and all(f.opciones for f in propuesta_arreglo.filas):
            self._mostrar_paso_arreglo(propuesta_arreglo)
        else:
            self._mostrar_paso_estandar()

    def _mostrar_paso_arreglo(self, propuesta_arreglo):
        self.en_paso_arreglo = True
        self.poner_subtitulo("Arreglar señales que han cambiado")
        self.resumen_escena.hide()
        self.ayuda_lectura.hide()
        self.paso_estandar.hide()
        self.paso_arreglo.cargar(propuesta_arreglo)
        self.paso_arreglo.show()
        self.b_saltar.setEnabled(True)
        self.b_saltar.show()
        self.b_saltar.setMinimumWidth(max(88, self.b_saltar.sizeHint().width() + 8))
        self._fijar_texto_aceptar("Volver a unir y seguir")
        self.b_traer.setEnabled(self.paso_arreglo.puede_aplicar())
        self._preferido = (ancho_maximo(), self.paso_arreglo.altura_sugerida())
        self._ajustar_altos_botones()
        if self.isVisible():
            self.ajustar_tamano()
        self.paso_arreglo.repartir_columnas()
        QTimer.singleShot(0, self, self._repartir_columnas)

    def _aplicar_arreglo_y_seguir(self):
        if not self.paso_arreglo.puede_aplicar():
            return
        resumen = self.paso_arreglo.aplicar(self.controlador)
        if resumen:
            self._resumenes_arreglo.append(resumen)
        self._mostrar_paso_estandar()

    def _saltar_arreglo(self):
        if self.en_paso_arreglo:
            self._mostrar_paso_estandar()

    def _mostrar_paso_estandar(self):
        from .avisos_nombres import corregir_nombres
        from .escena_modelo import contar_reunidas, resumen_lectura
        self.en_paso_arreglo = False
        self.poner_subtitulo("")
        self.paso_arreglo.hide()
        self.b_saltar.hide()
        self.ayuda_lectura.hide()
        self.paso_estandar.show()
        self.resumen_escena.show()
        self._preferido = (ancho_maximo(), 610)
        catalogo = self._catalogo_actual
        config = self.controlador.panel.config
        self.controlador.reunidas_lectura = contar_reunidas(self._anteriores, config)
        self.propuestas = Propuestas(
            self.controlador.edicion, config, catalogo, incluir_sugerencias=False
        )
        self.propuestas.reunidas_exactas = self._reunidas_exactas
        self.propuestas.avisos = self._avisos_lectura
        corregir_nombres(self.propuestas)
        texto = resumen_lectura(config, catalogo, self.controlador.reunidas_lectura)
        detalles = list(self._avisos_lectura) + list(self._resumenes_arreglo) + list(self.propuestas.mensajes_ocupadas)
        if self.propuestas.mensajes_ocupadas:
            n_dup = len(self.propuestas.mensajes_ocupadas)
            texto += " · 1 duplicada sin unir" if n_dup == 1 else f" · {n_dup} duplicadas sin unir"
        self.resumen_escena.fijar(texto, detalles)
        if self.propuestas.mensajes_ocupadas:
            self.resumen_escena.detalle.show()
            self.resumen_escena._actualizar()
        if self.otra_escena is not None:
            self.otra_escena.aviso.hide()
            self.otra_escena.rellenar()
        self.construir()
        if self.isVisible():
            self.ajustar_tamano()
            self._repartir_columnas()

    def _mostrar_error(self, mensaje, activable):
        texto = _texto_error_servidor(mensaje, activable)
        self.en_paso_arreglo = False
        self.poner_subtitulo("")
        self.paso_arreglo.hide()
        self.paso_estandar.hide()
        self.b_saltar.hide()
        self.resumen_escena.hide()
        self.ayuda_lectura.etiqueta.setText(texto)
        self.ayuda_lectura.etiqueta.setToolTip(mensaje)
        self.ayuda_lectura.show()

    def accept(self):
        if self.en_paso_arreglo:
            if self.b_traer.isEnabled() and self.paso_arreglo.puede_aplicar():
                self._aplicar_arreglo_y_seguir()
            return
        if self.b_traer.isEnabled() and self.propuestas is not None:
            self.importar()

    def construir(self):
        self.tablas.clear()
        self.titulo_escena = None
        self._filas_escena = []
        while self.grupos.count():
            item = self.grupos.takeAt(0)
            if item.widget() and item.widget() is not self.otra_escena:
                item.widget().deleteLater()
        escena = (
            [f for f in self.propuestas.filas if not interna(f.senal) and f.senal["kind"].lower() == "input"]
            + [f for f in self.propuestas.filas if not interna(f.senal) and f.senal["kind"].lower() == "output"]
        )
        escena.sort(key=lambda fila: bool(fila.ya))
        internas = [f for f in self.propuestas.filas if interna(f.senal)]
        self.grupo("Señales de la escena", escena, False, leyenda_auto=True)
        self.grupo("Del propio simulador", internas, True)
        if self.otra_escena is None:
            from .otra_escena import OtraEscena
            self.otra_escena = OtraEscena(self.controlador)
            self.controlador.preparar_limpieza(self.otra_escena)
            self.otra_escena.limpiada.connect(self.tras_limpiar)
        self.grupos.addWidget(self.otra_escena)
        self.grupos.addStretch()
        self._repartir_columnas()
        QTimer.singleShot(0, self, self._repartir_columnas)
        self.pintar()
        self._desplazar_arriba()
        QTimer.singleShot(0, self, self._desplazar_arriba)

    def _desplazar_arriba(self):
        self.area_scroll.verticalScrollBar().setValue(0)
        for tabla, _ in self.tablas:
            tabla.verticalScrollBar().setValue(0)
            tabla.scrollToTop()

    def tras_limpiar(self):
        from .escena_modelo import resumen_lectura
        controlador = self.controlador
        exactas = self.propuestas.reunidas_exactas if self.propuestas is not None else []
        self.propuestas = Propuestas(
            controlador.edicion, controlador.panel.config, controlador.catalogo, incluir_sugerencias=False
        )
        self.propuestas.reunidas_exactas = exactas
        texto = resumen_lectura(controlador.panel.config, controlador.catalogo, controlador.reunidas_lectura)
        detalles = [u.motivo for u in controlador.panel.config.uniones if u.motivo]
        detalles.extend(self._resumenes_arreglo)
        detalles.extend(self.propuestas.mensajes_ocupadas)
        self.resumen_escena.fijar(texto, detalles)
        self.construir()

    def _poner_celdas_sentido_tipo(self, tabla, row, senal):
        es_entrada = senal["kind"].lower() == "input"
        sentido = QTableWidgetItem("Entrada" if es_entrada else "Salida")
        sentido.setFlags(Qt.ItemFlag.ItemIsEnabled)
        sentido.setForeground(QColor(estilo.ACENTO_OSCURO if es_entrada else estilo.SIMULACION))
        sentido.setToolTip("Entrada (sensor)" if es_entrada else "Salida (actuador)")
        tabla.setItem(row, 3, sentido)
        tipo = QTableWidgetItem(nombre_tipo(_ETIQUETAS_TIPO[senal["type"].lower()]))
        tipo.setFlags(Qt.ItemFlag.ItemIsEnabled)
        tipo.setToolTip(tipo.text())
        tabla.setItem(row, 4, tipo)

    def grupo(self, nombre, filas, plegado, leyenda_auto=False):
        caja = QWidget(self.zona)
        layout = QVBoxLayout(caja)
        layout.setContentsMargins(0, estilo.E2, 0, 0)
        layout.setSpacing(estilo.E2)
        cabecera = QHBoxLayout()
        from .paleta_variables import TituloGrupo
        papel = "interna" if plegado else "escena"
        titulo = TituloGrupo(papel, self)
        titulo.setText(f"{nombre} · {len(filas)}")
        titulo.plegado = plegado
        if not plegado:
            self.titulo_escena = titulo
            self._filas_escena = filas
        todas = QPushButton("Marcar todas / ninguna")
        cabecera.addWidget(titulo)
        cabecera.addStretch()
        cabecera.addWidget(todas)
        todas.setVisible(bool(filas))
        layout.addLayout(cabecera)
        tabla = QTableWidget(len(filas), 5, caja)
        fm_cab, fm_cel = _configurar_cabeceras_tabla(
            tabla,
            ["Usar", "Señal de origen", "Variable del proyecto", "Sentido", "Tipo"],
            "Variable del proyecto",
            "Entrada",
            nombre_tipo("bool"),
        )
        tabla.setItemDelegateForColumn(2, NombrePropuesto(tabla))
        layout.addWidget(tabla)
        self.grupos.addWidget(caja)
        self._poner_filas(tabla, filas)
        ajustar_casillas(tabla)
        _alto_tabla_visible(tabla)
        ancho = fm_cab.horizontalAdvance("Usar") + 2 * estilo.E2
        if any(f.ya for f in filas):
            ancho = max(ancho, fm_cel.horizontalAdvance("ya traída") + 2 * estilo.E2)
        tabla.setColumnWidth(0, ancho)
        tabla._repartir = self._repartir_columnas
        tabla.itemChanged.connect(lambda item: self.editar(tabla, filas, item))
        todas.clicked.connect(lambda: self.marcar(tabla, filas))
        titulo.clicked.connect(lambda: self.plegar(titulo, tabla, titulo.plegado))
        tabla.setVisible(not plegado)
        if leyenda_auto:
            w_ley = self._crear_leyenda_auto(caja, not plegado)
            layout.addWidget(w_ley)
            tabla._leyenda = w_ley
            self.leyenda_auto = w_ley
        alto = estilo.ESCALAS[self.controlador.panel.escala]["ALTO_CONTROL"]
        titulo.setFixedHeight(alto)
        todas.setFixedHeight(alto)
        self.tablas.append((tabla, filas))
        if self.isVisible():
            caja.show()

    @staticmethod
    def _crear_leyenda_auto(caja, visible):
        w_ley = QWidget(caja)
        hl = QHBoxLayout(w_ley)
        hl.setContentsMargins(0, 2, 0, 2)
        hl.setSpacing(8)
        tag = QLabel("auto")
        tag.setObjectName("etiquetaAutoTraer")
        tag.setStyleSheet(
            f"background:{estilo.ACENTO_SUAVE}; color:{estilo.ACENTO_OSCURO}; "
            f"border:1px solid {estilo.ACENTO_BORDE}; border-radius:9px; "
            f"padding:1px 7px; font-size:11px; font-weight:700;"
        )
        desc = QLabel(
            "Los nombres con espacios, caracteres no válidos o duplicados se adaptan automáticamente "
            "(puedes retocarlos o pulsar Traer directamente)."
        )
        desc.setWordWrap(True)
        desc.setStyleSheet(f"color:{estilo.TINTA_2}; font-size:{estilo.T_PEQUENA}px;")
        hl.addWidget(tag, 0, Qt.AlignmentFlag.AlignTop)
        hl.addWidget(desc, 1)
        w_ley.setVisible(visible)
        return w_ley

    def _poner_filas(self, tabla, filas):
        self.cambiando = True
        for row, fila in enumerate(filas):
            usar = QTableWidgetItem("ya traída" if fila.ya else "")
            usar.setFlags(Qt.ItemFlag.ItemIsEnabled)
            usar.setToolTip("ya traída" if fila.ya else "Traer esta señal")
            usar.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            usar.setForeground(QColor(estilo.TINTA_2))
            if not fila.ya:
                casilla = _CasillaCentrada()
                casilla.setChecked(fila.marcada)
                casilla.toggled.connect(lambda on, fila=fila: self.cambiar_marcada(fila, on))
                tabla.setCellWidget(row, 0, casilla)
            tabla.setItem(row, 0, usar)
            senal = QTableWidgetItem(nombre_visible(fila.senal))
            senal.setFlags(Qt.ItemFlag.ItemIsEnabled)
            senal.setForeground(QColor(estilo.TINTA_2))
            senal.setToolTip(nombre_visible(fila.senal))
            tabla.setItem(row, 1, senal)
            nombre_item = QTableWidgetItem(fila.nombre)
            nombre_item.setData(ROL_AUTO, bool(fila.cambiado and not fila.ya))
            if fila.ya:
                nombre_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            tabla.setItem(row, 2, nombre_item)
            self._poner_celdas_sentido_tipo(tabla, row, fila.senal)
        self.cambiando = False

    @staticmethod
    def plegar(titulo, tabla, on):
        tabla.setVisible(on)
        if hasattr(tabla, "_leyenda"):
            tabla._leyenda.setVisible(on)
        titulo.plegado = not on
        titulo.setAccessibleName(f"{titulo.text()}: {'plegado' if titulo.plegado else 'desplegado'}")
        titulo.update()
        if on and getattr(tabla, "_repartir", None) is not None:
            QTimer.singleShot(0, tabla, tabla._repartir)

    def marcar(self, tabla, filas):
        disponibles = [f for f in filas if not f.ya]
        if not disponibles:
            return
        marcar = not all(f.marcada for f in disponibles)
        self.cambiando = True
        for row, fila in enumerate(filas):
            if not fila.ya:
                fila.marcada = marcar
                tabla.cellWidget(row, 0).setChecked(marcar)
        self.cambiando = False
        self.pintar()

    def cambiar_marcada(self, fila, on):
        fila.marcada = on
        if not self.cambiando:
            self.pintar()

    def editar(self, tabla, filas, item):
        if self.cambiando:
            return
        fila = filas[item.row()]
        if item.column() == 0:
            fila.marcada = item.checkState() == Qt.CheckState.Checked
        elif item.column() == 2:
            fila.nombre = item.text().strip()
            fila.cambiado = True
        self.pintar()

    def pintar(self):
        self.propuestas.validar()
        self.cambiando = True
        for tabla, filas in self.tablas:
            for row, fila in enumerate(filas):
                item = tabla.item(row, 2)
                color = estilo.ERROR if fila.motivo else estilo.OK if fila.cambiado else estilo.TINTA
                if fila.ya:
                    color = estilo.TINTA_2
                item.setForeground(QColor(color))
                fondo = QBrush(QColor(estilo.NOMBRE_PENDIENTE_FONDO)) if fila.motivo else QBrush()
                item.setBackground(fondo)
                item.setData(ROL_AUTO, bool(fila.cambiado and not fila.ya))
                item.setData(Qt.ItemDataRole.StatusTipRole, "unir a la variable existente" if fila.existente else "")
                item.setToolTip(fila.motivo or ("Unir a la variable existente" if fila.existente else fila.nombre))
        self.cambiando = False
        numero = len(self.propuestas.elegidas())
        pendientes = self.propuestas.pendientes()
        sufijo = f" ({pendientes} por corregir)" if pendientes else ""
        self._fijar_texto_aceptar(f"Traer {numero}{sufijo}")
        self.b_traer.setEnabled(numero > 0 and pendientes == 0)
        from .avisos_nombres import resumen_nombres
        pendientes = [f for f in self.propuestas.elegidas() if f.motivo]
        self.motivos.setText(resumen_nombres(pendientes))
        detalle = "\n".join(f"{f.nombre}: {f.motivo}" for f in pendientes)
        self.motivos.setToolTip(f"{self.motivos.text()}\n{detalle}" if detalle else "")
        self.motivos.setVisible(bool(pendientes))
        self.b_corregir.setVisible(bool(pendientes))
        self._ajustar_altos_botones()

    def corregir_nombres(self):
        from .avisos_nombres import corregir_nombres
        corregir_nombres(self.propuestas)
        self.cambiando = True
        for tabla, filas in self.tablas:
            for row, fila in enumerate(filas):
                tabla.item(row, 2).setText(fila.nombre)
        self.cambiando = False
        self.pintar()

    def importar(self):
        resumen = traer(self.propuestas, self.controlador.historial)
        if self._resumenes_arreglo:
            resumen = "\n".join(p for p in (resumen, *self._resumenes_arreglo) if p)
        self.resumen = resumen
        importantes = []
        if self.propuestas.reunidas_exactas:
            from conexion.emparejar import resumen_reuniones
            importantes.append(resumen_reuniones(self.propuestas.reunidas_exactas, por_nombre=True))
        importantes.extend(self.propuestas.mensajes_ocupadas)
        self.controlador.panel.config = self.propuestas.config
        self.controlador.panel.actualizar(self.controlador.edicion.ed.model)
        self.controlador.aplicar()
        self.controlador.edicion.cambia()
        self.controlador.panel.estado.setText(self.resumen.replace("\n", " · "))
        panel = self.controlador.panel
        super().accept()
        if panel.config.modo == "directo" and panel.b_conectar.isEnabled():
            panel.b_conectar.click()
        self.controlador.mostrar_resumen(self.resumen, importantes=importantes)


class DialogoArreglar(_DialogoFlotanteDirecto):
    """Ventana emergente para volver a unir variables afectadas y reconectar."""

    def __init__(self, controlador, catalogo=None):
        super().__init__(
            controlador,
            titulo="Arreglar señales del simulador",
            texto_aceptar="Volver a unir y conectar",
            accesible_cerrar="Cerrar Arreglar señales",
            prefijo_hilo="arreglar-es",
        )
        self._preferido = (ancho_maximo(), 360)
        self.estado = QLabel()
        self.estado.setWordWrap(True)
        self.cuerpo.addWidget(self.estado)
        from .ayuda_servidor_web import AyudaServidorWeb
        fila_ayuda = QHBoxLayout()
        self.cuerpo.addLayout(fila_ayuda)
        self.ayuda_servidor = AyudaServidorWeb(self.estado, fila_ayuda, reintentar="Volver a leer")
        self.ayuda_servidor.texto_cambiado.connect(self._mostrar_error)
        self.zona = self.contenedor_contenido
        self.panel_arreglo = PanelArregloSenales(self.zona)
        self.cuerpo.addWidget(self.panel_arreglo, 1)
        self.b_aceptar = self.pie.boton_aceptar
        self.panel_arreglo.estado_cambiado.connect(self._estado_cambiado)
        self.b_leer = QPushButton("Volver a leer")
        self.b_leer.setAutoDefault(False)
        self.b_leer.setFixedHeight(estilo.ALTO_CONTROL)
        estilo.poner(self.b_leer, pieDialogo=estilo.ALTO_CONTROL == estilo.ALTO_ESTANDAR)
        self.pie.agregar_izquierda(self.b_leer)
        self.b_leer.clicked.connect(self.leer)
        self.timer.timeout.connect(self.recoger)
        if catalogo is not None:
            self._cargar_catalogo(catalogo)
        else:
            self.leer()

    @property
    def propuesta(self):
        return self.panel_arreglo.propuesta

    @property
    def tabla(self):
        return self.panel_arreglo.tabla

    @property
    def combos(self):
        return self.panel_arreglo.combos

    @property
    def casillas(self):
        return self.panel_arreglo.casillas

    @property
    def explicacion(self):
        return self.panel_arreglo.explicacion

    @property
    def aviso_error(self):
        return self.panel_arreglo.aviso_error

    def _repartir_columnas(self):
        self.panel_arreglo.repartir_columnas()

    def _estado_cambiado(self, valido):
        self.b_aceptar.setEnabled(valido)
        alto = estilo.ESCALAS[self.controlador.panel.escala]["ALTO_CONTROL"]
        for boton in self.findChildren(QPushButton):
            boton.setFixedHeight(alto)

    def leer(self):
        if self.futuro is not None:
            return
        self.controlador._resumen_temporal = ""
        self.controlador._avisos_importantes = []
        self.controlador._reloj_resumen.stop()
        self.b_leer.setEnabled(False)
        self.b_aceptar.setEnabled(False)
        self.panel_arreglo.aviso_error.hide()
        config = self.controlador.obtener()
        self.estado.setText(self.ayuda_servidor.mostrar(f"{config.host}:{config.puerto} · Leyendo señales…"))
        self.estado.show()
        self._lanzar_lectura_catalogo()

    def recoger(self):
        if self.futuro is None or not self.futuro.done():
            return
        self.timer.stop()
        futuro, self.futuro = self.futuro, None
        self.b_leer.setEnabled(True)
        try:
            catalogo = futuro.result()
        except (ValueError, OSError) as exc:
            mensaje = self.ayuda_servidor.mostrar(str(exc))
            self._mostrar_error(mensaje, not self.ayuda_servidor.boton.isHidden())
            return
        self._cargar_catalogo(catalogo)

    def _mostrar_error(self, mensaje, activable):
        self.estado.setText(_texto_error_servidor(mensaje, activable))
        self.estado.setStyleSheet(f"color:{estilo.ERROR}")
        self.estado.show()
        self.b_aceptar.setEnabled(False)

    def _cargar_catalogo(self, catalogo):
        from conexion.filtro_directo import actualizar
        config = self.controlador.panel.config
        actualizar(config, catalogo)
        self.controlador._nombres_recientes.clear()
        self.controlador.catalogo = list(catalogo)
        self.controlador.catalogo_leido = True
        self.estado.hide()
        propuesta = PropuestaArreglo(self.controlador.edicion, config, catalogo)
        self.panel_arreglo.cargar(propuesta)
        self._preferido = (ancho_maximo(), self.panel_arreglo.altura_sugerida())
        if self.isVisible():
            self.ajustar_tamano()
        self._repartir_columnas()
        QTimer.singleShot(0, self, self._repartir_columnas)

    def accept(self):
        if not self.b_aceptar.isEnabled() or not self.panel_arreglo.puede_aplicar():
            return
        resumen = self.panel_arreglo.aplicar(self.controlador)
        if resumen:
            self.controlador.panel.estado.setText(resumen)
        panel = self.controlador.panel
        super().accept()
        if panel.config.modo == "directo" and panel.b_conectar.isEnabled():
            panel.b_conectar.click()


class AvisoSenalesCambiadas(QWidget):
    """Franja superior de error con botón «Arreglar» cuando el alumno está fuera de la pestaña E/S."""

    def __init__(self, al_arreglar, parent=None):
        super().__init__(parent)
        self.setObjectName("avisoSenalesCambiadas")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet(
            f"QWidget#avisoSenalesCambiadas {{ background:{estilo.ERROR_FONDO}; "
            f"border-bottom:1px solid {estilo.PELIGRO_BORDE}; }}"
            f"QWidget#avisoSenalesCambiadas QLabel {{ color:{estilo.ERROR}; font-weight:600; background:transparent; }}"
        )
        fila = QHBoxLayout(self)
        fila.setContentsMargins(12, estilo.E1, 12, estilo.E1)
        fila.setSpacing(estilo.E2)
        self.etiqueta = QLabel()
        self.etiqueta.setWordWrap(True)
        self.boton = QPushButton("Arreglar")
        self.boton.setProperty("primario", True)
        self.boton.setFixedHeight(estilo.ALTO_CONTROL_COMPACTO)
        self.boton.clicked.connect(al_arreglar)
        fila.addWidget(self.etiqueta, 1)
        fila.addWidget(self.boton, 0, Qt.AlignmentFlag.AlignVCenter)
        self.hide()

    def actualizar(self, visible, mensaje="", habilitado=True):
        if visible and mensaje:
            self.etiqueta.setText(mensaje)
            self.boton.setEnabled(habilitado)
            self.show()
        else:
            self.hide()
