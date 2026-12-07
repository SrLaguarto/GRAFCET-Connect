"""Navegación de la vista: búsqueda compacta, filtros y lista textual, sin editar el modelo."""
from PySide6.QtCore import QEvent, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QApplication, QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QSizePolicy, QToolButton, QWidget)

from . import estilo
from .componentes_comunes import acotar_desplegable
from .dialogo_base import DialogoBase
from .estilo_dialogos import aplicar_escala_dialogo

PARCIAL_ITEM = 42


def _icono_lupa() -> QIcon:
    """Icono de lupa de un solo trazo a 2× DPR con aire a la derecha antes del texto."""
    ancho, alto = 22, 16
    pm = QPixmap(ancho * 2, alto * 2)
    pm.setDevicePixelRatio(2)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor(estilo.TINTA_2), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawEllipse(QRectF(2.5, 2.5, 7.5, 7.5))
    p.drawLine(QPointF(8.8, 8.8), QPointF(13.2, 13.2))
    p.end()
    return QIcon(pm)


class _DialogoNavegacion(DialogoBase):
    """Diálogo estándar de filtros y lista estructural de elementos del GRAFCET."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(
            parent,
            titulo='Navegación del GRAFCET',
            subtitulo='Filtra parciales y recorre elementos sin alterar la simulación',
            solo_cerrar=True,
            espaciado=estilo.E2,
            preferido=(600, 210),
        )


def _elementos_con_parcial(M, partes, marcos):
    """Recorrido único de elementos y parciales visibles usado por los registros y el desplegable de parciales."""
    for tipo, clave in (('Etapa', 'steps'), ('Transición', 'transitions'), ('Macroetapa', 'macros')):
        for e in M.get(clave, []):
            yield tipo, e, e.get('partial')
    for b in M.get('bars', []):
        yield 'Barra', b, partes[b['id']]
    for p in M.get('partials', []):
        if p['id'] in marcos:
            yield 'Parcial', p, p['id']
    for a in M.get('draftActions', []):
        if not a.get('etapa'):
            yield 'Acción en borrador', a, a.get('partial')


def registros_base(M):
    """Lo de los registros que solo depende del documento (identificador, nombre, tipo, parcial y caja de cada elemento; de las etapas,
    transiciones y macroetapas, también el propio elemento, para decir su estado): es lo caro y no cambia al simular."""
    from .diagrama import SX, H, cajas_parciales, _ancho_accion, _geometria_acciones, parciales_dibujo
    nombres = M.get('names', {})
    salida = []
    def agregar(i, nombre, tipo, parcial, caja, elemento=None):
        salida.append(dict(id=i, nombre=str(nombre), tipo=tipo, parcial=parcial or 'g', caja=caja, elemento=elemento, enparcial=parcial))
    partes = parciales_dibujo(M)
    marcos = cajas_parciales(M)
    for tipo, e, parcial in _elementos_con_parcial(M, partes, marcos):
        if tipo in ('Etapa', 'Transición', 'Macroetapa'):
            agregar(e['id'], e.get('label', nombres.get(e['id'], e['id'])), tipo, parcial,
                    QRectF(e['x']+SX-H, e['y']-H, 2*H, 2*H), e)
            if tipo == 'Etapa':
                geom = _geometria_acciones(
                    e['x'] + SX, e['y'], e.get('actions', []), e.get('actionLayout', 'fila')
                )[0]
                for a, x, y, w in geom:
                    texto_acc = ''.join(t['t'] for t in a.get('text', []))
                    agregar(a['id'], texto_acc, 'Acción', parcial, QRectF(x, y - H, w, 2 * H))
        elif tipo == 'Barra':
            agregar(e['id'], e.get('label', 'Simultaneidad'), tipo, parcial, QRectF(e['x']+SX, e['y'], e['ancho'], 10))
        elif tipo == 'Parcial':
            b = marcos[e['id']]
            agregar(e['id'], e['label'], tipo, parcial, QRectF(b['x0'], b['y0'], b['x1']-b['x0'], b['y1']-b['y0']))
        else:
            agregar(e['id'], ''.join(t['t'] for t in e.get('text', [])) or '?', tipo, parcial,
                    QRectF(e['x']+SX, e['y']-H, _ancho_accion(e), 2*H))
    return salida


def registros(M, S, base=None):
    """Los registros de la navegación (uno por elemento, con su texto y su caja). `base` es `registros_base(M)` si ya se calculó."""
    nombres = M.get('names', {})
    base_datos = registros_base(M) if base is None else base
    varios_parciales = bool(M.get('partials')) or any((b['enparcial'] or 'g') != 'g' for b in base_datos)
    activos, virtuales = set(S.get('situation') or []), set(S.get('virtual') or [])
    forzados = {f['target'] for f in S.get('forces', [])}
    salida = []
    for b in base_datos:
        e, tipo, parcial = b['elemento'], b['tipo'], b['enparcial']
        estado = []
        if e is not None:
            if e.get('initial'): estado.append('inicial')
            if (e.get('partial') or 'g') in forzados: estado.append('parcial forzado')
            if e['id'] in activos: estado.append('activa')
            if e['id'] in virtuales: estado.append('transitoria')
            if tipo == 'Transición':
                estado += ['antes: ' + ', '.join(nombres.get(i, i) for i in e.get('pre', [])),
                           'después: ' + ', '.join(nombres.get(i, i) for i in e.get('post', []))]
                if S.get('transitions', {}).get(e['id'], {}).get('forced'): estado.append('parcial forzado')
        estado = ', '.join(estado)
        nombre_parcial = nombres.get(parcial, 'Principal' if parcial == 'g' else parcial) if parcial else ''
        if nombre_parcial == 'g':
            nombre_parcial = 'Principal'
        sufijo_parcial = f' · parcial {nombre_parcial}' if (parcial and varios_parciales) else ''
        salida.append(dict(id=b['id'], nombre=b['nombre'], tipo=tipo, parcial=b['parcial'], caja=b['caja'],
                           texto=f"{tipo} {b['nombre']}" + (f' · {estado}' if estado else '') + sufijo_parcial))
    return salida


class Navegacion(QFrame):
    def __init__(self, vista):
        super().__init__()
        self.vista = vista
        self._datos = []
        self._datos_pendientes = False
        self._registrado = None
        self._partes = None
        self._filtrado = False
        self.M = None
        self.S = None
        self.actual = None
        self.setAccessibleName('Navegación del GRAFCET')
        self.setAccessibleDescription('Buscar y recorrer elementos; filtrar parciales sin alterar la simulación.')
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        fila = QHBoxLayout(self); fila.setContentsMargins(0,0,0,0); fila.setSpacing(4)
        self.buscador = QFrame()
        self.buscador.setObjectName('buscadorNavegacion')
        self.buscador.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        controles = QHBoxLayout(self.buscador); controles.setContentsMargins(2, 0, 2, 0); controles.setSpacing(2)
        self.buscar = QLineEdit(); self.buscar.setFixedWidth(210); self.buscar.setPlaceholderText('Buscar elemento… (Ctrl+F)')
        self._accion_lupa = self.buscar.addAction(_icono_lupa(), QLineEdit.ActionPosition.LeadingPosition)
        self.buscar.setAccessibleName('Buscar elemento por nombre')
        self.buscar.setAccessibleDescription('Intro o flecha abajo: siguiente resultado. Mayús+Intro o flecha arriba: anterior. Esc cierra.')
        self.buscar.installEventFilter(self); controles.addWidget(self.buscar)
        self.contador = QLabel('')
        self.contador.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.contador.hide()
        controles.addWidget(self.contador)
        self.anterior = QToolButton(); self.anterior.setText('↑'); self.anterior.setToolTip('Resultado anterior (Mayús+Intro)')
        self.siguiente = QToolButton(); self.siguiente.setText('↓'); self.siguiente.setToolTip('Resultado siguiente (Intro)')
        self.cerrar = QToolButton(); self.cerrar.setText('×'); self.cerrar.setToolTip('Cerrar búsqueda (Esc)')
        for boton in (self.anterior,self.siguiente,self.cerrar):
            boton.setAccessibleName(boton.toolTip()); boton.setAccessibleDescription(boton.toolTip()); controles.addWidget(boton)
        fila.addWidget(self.buscador)
        self.aviso_corto=QToolButton(); self.aviso_corto.setToolTip('Ver filtro y lista de elementos'); fila.addWidget(self.aviso_corto)
        self.aviso_corto.clicked.connect(self.abrir_opciones)
        self.opciones = _DialogoNavegacion(self)
        self.cabecera_opciones = self.opciones.cabecera
        l = self.opciones.cuerpo
        filtros=QHBoxLayout(); filtros.setSpacing(estilo.E2); l.addLayout(filtros)
        self.parcial=QComboBox(); self.parcial.addItem('Todos los parciales',None); self.parcial.setAccessibleName('Parcial visible'); acotar_desplegable(self.parcial); filtros.addWidget(self.parcial)
        self.modo=QComboBox(); self.modo.addItem('Atenuar el resto','atenuar'); self.modo.addItem('Mostrar solo este parcial','ocultar'); self.modo.setAccessibleName('Modo de filtro'); acotar_desplegable(self.modo); filtros.addWidget(self.modo)
        self.b_lista=QToolButton(); self.b_lista.setText('▸ Lista de elementos'); self.b_lista.setCheckable(True)
        self.b_lista.setAccessibleName('Lista de elementos')
        self.b_lista.setAccessibleDescription('Mostrar u ocultar la lista estructural de elementos del GRAFCET')
        l.addWidget(self.b_lista)
        self.aviso=QLabel(); self.aviso.setWordWrap(True); self.aviso.hide(); l.addWidget(self.aviso)
        self.lista=QListWidget(); self.lista.setObjectName('listaNavegacion')
        self.lista.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.lista.setAccessibleName('Lista estructural de elementos y relaciones')
        self.lista.setAccessibleDescription('Estados y relaciones de cada elemento. Intro selecciona.'); self.lista.hide(); l.addWidget(self.lista, 1)
        self._aplicar_estilos_navegacion()
        self.buscar.textChanged.connect(self._buscar_cambio)
        self.buscar.returnPressed.connect(lambda:self.avanzar(-1 if QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier else 1))
        self.anterior.clicked.connect(lambda:self.avanzar(-1)); self.siguiente.clicked.connect(lambda:self.avanzar(1)); self.cerrar.clicked.connect(self.cerrar_busqueda)
        self.lista.itemActivated.connect(self._activar); self.lista.itemClicked.connect(self._activar)
        self.b_lista.toggled.connect(self._listar)
        self.parcial.currentIndexChanged.connect(self.filtrar); self.modo.currentIndexChanged.connect(self.filtrar)
        self.buscador.hide(); self.aviso_corto.hide(); self.hide(); self.resultados=[]; self.indice=-1
        vista.navegacion = self

    def _aplicar_estilos_navegacion(self):
        """Aplica la estética Carbon y las cotas actuales de escala a la búsqueda, el diálogo y su lista."""
        alto_ctrl = estilo.ALTO_CONTROL_COMPACTO or 30
        self.buscador.setFixedHeight(alto_ctrl + 2)
        self.buscar.setFixedHeight(alto_ctrl)
        self.buscador.setStyleSheet(
            f'QFrame#buscadorNavegacion {{ background: {estilo.SUPERFICIE}; border: 1px solid {estilo.BORDE_FUERTE}; border-radius: {estilo.R_M}px; }}'
        )
        self.buscar.setStyleSheet(
            f'QLineEdit {{ min-height: 0px; border: 0; border-radius: {estilo.R_S}px; padding: 0 8px 0 6px; background: transparent; }} '
            f'QLineEdit:focus {{ border: 2px solid {estilo.FOCO}; padding: 0 6px 0 4px; }}'
        )
        alto_btn = max(24, alto_ctrl - 4)
        for boton in (self.anterior, self.siguiente, self.cerrar):
            boton.setFixedSize(alto_btn, alto_btn)
            boton.setStyleSheet(
                f'QToolButton {{ font-size: 15px; font-weight: 600; border: 1px solid transparent; border-radius: {estilo.R_S}px; '
                f'background: transparent; color: {estilo.TINTA}; min-height: 0px; min-width: 0px; padding: 0; }} '
                f'QToolButton:hover {{ background: {estilo.ACENTO_SUAVE}; border-color: {estilo.ACENTO_BORDE}; }} '
                f'QToolButton:disabled {{ color: {estilo.DESHABILITADO}; border-color: transparent; background: transparent; }} '
                f'QToolButton[tecl="true"]:focus {{ border: 2px solid {estilo.FOCO}; }}'
            )
        alto_combo = estilo.ALTO_CONTROL or 30
        self.parcial.setMinimumHeight(alto_combo)
        self.modo.setMinimumHeight(alto_combo)
        acotar_desplegable(self.parcial)
        acotar_desplegable(self.modo)
        self.b_lista.setStyleSheet(
            f'QToolButton {{ border: 1px solid {estilo.BORDE_CONTROL}; border-radius: {estilo.R_CONTROL}px; '
            f'background: {estilo.SUPERFICIE}; color: {estilo.TINTA}; padding: 0 {estilo.E3}px; '
            f'min-height: {estilo.ALTO_CONTROL_COMPACTO}px; text-align: left; font-weight: 600; }} '
            f'QToolButton:hover {{ background: {estilo.HOVER}; }} '
            f'QToolButton:checked {{ background: {estilo.ACENTO_SUAVE}; border-color: {estilo.ACENTO_BORDE}; }} '
            f'QToolButton[tecl="true"]:focus {{ border: 2px solid {estilo.FOCO}; }}'
        )
        self.lista.setStyleSheet(
            f'QListWidget#listaNavegacion {{ background: {estilo.SUPERFICIE}; border: 1px solid {estilo.BORDE}; '
            f'border-radius: {estilo.R_M}px; outline: 0; }} '
            f'QListWidget#listaNavegacion::item {{ padding: 6px 10px; border-bottom: 1px solid {estilo.BORDE_SUAVE}; '
            f'color: {estilo.TINTA}; min-height: 22px; }} '
            f'QListWidget#listaNavegacion::item:hover {{ background: {estilo.HOVER}; }} '
            f'QListWidget#listaNavegacion::item:selected {{ background: {estilo.ACENTO_SUAVE}; color: {estilo.TINTA}; }} '
            f'QListWidget#listaNavegacion[tecl="true"]:focus {{ border: 2px solid {estilo.FOCO}; outline: 0; }}'
        )
        aplicar_escala_dialogo(self.opciones)

    @staticmethod
    def _del_estado(S):
        """De lo que da el estado, lo único que usan los registros (`registros`): activas, transitorias, parciales forzados y transiciones forzadas."""
        return (tuple(S.get('situation') or ()), tuple(S.get('virtual') or ()), tuple(f['target'] for f in S.get('forces', [])),
                tuple(i for i, t in (S.get('transitions') or {}).items() if t.get('forced')))

    @property
    def datos(self):
        if self._datos_pendientes:
            self._asegurar_datos()
        return self._datos

    @datos.setter
    def datos(self, valor):
        self._datos = valor
        self._datos_pendientes = False

    def _asegurar_datos(self):
        self._datos_pendientes = False
        M, S = self.M, self.S
        if M is None or S is None:
            return
        previo, clave = self._registrado, self._del_estado(S)
        if previo is None or previo[0] is not M or previo[1] != clave:
            base = previo[2] if previo is not None and previo[0] is M else registros_base(M)
            self._datos = registros(M, S, base)
            self._registrado = (M, clave, base)

    @staticmethod
    def _firma_parciales(M):
        from .geometria.marcos import parciales_con_caja, parciales_dibujo
        partes = parciales_dibujo(M) if M.get('bars') else {}
        con_caja = parciales_con_caja(M)
        pids = dict.fromkeys(parcial or 'g' for _, _, parcial in _elementos_con_parcial(M, partes, con_caja))
        nombres = M.get('names', {})
        return tuple(
            (pid, 'Principal' if pid == 'g' and nombres.get(pid, pid) == 'g' else nombres.get(pid, pid))
            for pid in pids
        )

    def actualizar(self, M, S):
        self.M, self.S = M, S
        firma = self._firma_parciales(M)
        if firma != self._partes:
            anterior = self.parcial.currentData()
            self.parcial.blockSignals(True)
            self.parcial.clear()
            self.parcial.addItem('Todos los parciales', None)
            for pid, nombre in firma:
                self.parcial.addItem(str(nombre), pid)
            self.parcial.setCurrentIndex(max(0, self.parcial.findData(anterior)))
            self.parcial.blockSignals(False)
            self._partes = firma
        activa = (
            not self.buscador.isHidden()
            or self.opciones.isVisible()
            or bool(self.buscar.text())
            or bool(self.parcial.currentData())
            or self._filtrado
        )
        if not activa:
            self._datos_pendientes = True
            return
        self._asegurar_datos()
        self._listar()
        self.filtrar()

    def _reajustar_opciones(self):
        """Ajusta el alto de `Navegación` sin huecos al plegar la lista y con filas enteras al desplegarla."""
        dlg = self.opciones
        desplegada = self.b_lista.isChecked()
        self.b_lista.setText(('▾ ' if desplegada else '▸ ') + 'Lista de elementos')
        if not desplegada:
            self.lista.setMinimumHeight(0)
            self.lista.setMaximumHeight(16777215)
        dlg.cuerpo.activate()
        dlg.layout().activate()
        cab_h = dlg.cabecera.sizeHint().height()
        pie_h = dlg.pie.sizeHint().height()
        marg = dlg.cuerpo.contentsMargins()
        esp = dlg.cuerpo.spacing()
        fijos = [dlg.cuerpo.itemAt(i) for i in range(dlg.cuerpo.count())]
        alto_fijos = marg.top() + marg.bottom()
        vis_fijos = 0
        for item in fijos:
            w = item.widget()
            l = item.layout()
            if w is self.lista:
                continue
            if (w is not None and not w.isHidden()) or l is not None:
                alto_fijos += (w.sizeHint().height() if w is not None else l.sizeHint().height())
                vis_fijos += 1
        alto_fijos += max(0, vis_fijos - 1) * esp
        base_h = cab_h + pie_h + alto_fijos + 4
        if not desplegada:
            dlg.layout().invalidate()
            dlg.layout().activate()
            alto_compacto = max(dlg.minimumSizeHint().height(), dlg.sizeHint().height())
            dlg._preferido = (600, alto_compacto)
            dlg.ajustar_tamano((600, alto_compacto))
            return
        scr = (dlg.window().screen() or QApplication.primaryScreen()).availableGeometry()
        tope_h = max(220, scr.height() - 32)
        alto_fila = max(30, self.lista.sizeHintForRow(0) if self.lista.count() else 34)
        fw = self.lista.frameWidth()
        disp_lista = max(alto_fila + 2 * fw, min(280, tope_h - base_h - esp))
        n_vis = max(1, (disp_lista - 2 * fw) // alto_fila)
        if self.lista.count() > 0:
            n_vis = min(n_vis, max(1, self.lista.count()))
        alto_lista = n_vis * alto_fila + 2 * fw
        self.lista.setFixedHeight(alto_lista)
        dlg.ajustar_tamano((600, base_h + esp + alto_lista))

    def escalar(self):
        """Con la escala de ahora (pantalla completa o no): actualiza búsqueda, botones, desplegables y diálogo."""
        self._aplicar_estilos_navegacion()
        if self.opciones.isVisible():
            self._reajustar_opciones()

    def abrir(self):
        if self._datos_pendientes:
            self._asegurar_datos()
            self._listar()
        alto_ctrl = estilo.ALTO_CONTROL_COMPACTO or 30
        if self.buscador.height() != alto_ctrl + 2 or self.buscar.height() != alto_ctrl:
            self._aplicar_estilos_navegacion()
        self.show(); self.buscador.show(); self.buscar.setFocus(); self.buscar.selectAll()
        if hasattr(self.vista, '_recolocar_barra_diferido'):
            self.vista._recolocar_barra_diferido()

    def cerrar_busqueda(self):
        self.buscar.clear(); self.buscador.hide(); self.setVisible(bool(self.parcial.currentData())); self.vista.setFocus()
        if hasattr(self.vista, '_recolocar_barra_diferido'):
            self.vista._recolocar_barra_diferido()

    def abrir_opciones(self):
        if self._datos_pendientes:
            self._asegurar_datos()
            self._listar()
            self.filtrar()
        self._aplicar_estilos_navegacion()
        self._reajustar_opciones()
        self.opciones.show(); self.opciones.raise_(); self.opciones.activateWindow(); self.parcial.setFocus()

    def eventFilter(self,objeto,evento):
        if objeto is self.buscar:
            if evento.type()==QEvent.Type.ShortcutOverride and evento.key()==Qt.Key.Key_Escape:
                evento.accept(); return True
            if evento.type()==QEvent.Type.KeyPress:
                if evento.key()==Qt.Key.Key_Escape: self.cerrar_busqueda(); return True
                if evento.key() in (Qt.Key.Key_Up,Qt.Key.Key_Down): self.avanzar(-1 if evento.key()==Qt.Key.Key_Up else 1); return True
        return super().eventFilter(objeto,evento)

    def _actualizar_contador(self, texto_buscado, total):
        if not texto_buscado:
            self.contador.setText('')
            self.contador.setAccessibleName('Sin búsqueda activa')
            self.contador.hide()
        elif total == 0:
            self.contador.setText('Sin resultados')
            self.contador.setAccessibleName('Sin resultados')
            self.contador.setStyleSheet(
                f'QLabel {{ font-size: 11px; font-weight: 600; color: {estilo.AVISO}; '
                f'background: {estilo.AVISO_FONDO}; border: 1px solid {estilo.AVISO_BORDE}; '
                f'border-radius: 9px; padding: 1px 8px; }}'
            )
            self.contador.show()
        else:
            self.contador.setText(f'{self.indice + 1}/{total}')
            self.contador.setAccessibleName(f'Resultado {self.indice + 1} de {total}')
            self.contador.setStyleSheet(
                f'QLabel {{ font-family: {estilo.FAMILIA_TABULAR}; font-size: {estilo.T_PEQUENA}px; '
                f'color: {estilo.TINTA_2}; background: transparent; border: 0; padding: 0 4px; }}'
            )
            self.contador.show()

    def _listar(self,*args):
        texto=self.buscar.text().casefold().strip()
        self.resultados=[d for d in self.datos if texto and texto in d['nombre'].casefold()]
        ids=[d['id'] for d in self.resultados]
        self.indice=ids.index(self.actual) if self.actual in ids else (-1 if not ids else 0)
        self._actualizar_contador(texto, len(ids))
        for boton in (self.anterior,self.siguiente): boton.setEnabled(bool(ids))
        self.lista.clear()
        if not self.b_lista.isChecked():
            self.lista.hide()
            self._reajustar_opciones()
            return
        for d in self.datos:
            item=QListWidgetItem(d['texto']); item.setData(Qt.ItemDataRole.UserRole,d['id']); self.lista.addItem(item)
        self.lista.show()
        self._reajustar_opciones()

    def _buscar_cambio(self,*args):
        self._listar()
        if self.resultados:
            self.indice=0; self._mostrar_resultado()

    def _mostrar_resultado(self):
        self.ir(self.resultados[self.indice]['id'],enfocar=False)
        self._actualizar_contador(self.buscar.text().casefold().strip(), len(self.resultados))

    def avanzar(self,paso):
        if self.resultados:
            self.indice=(self.indice+paso)%len(self.resultados); self._mostrar_resultado()

    def _activar(self, item): self.ir(item.data(Qt.ItemDataRole.UserRole))

    def ir(self, ident, enfocar=True):
        d = next((d for d in self.datos if d['id'] == ident), None)
        if d is None: return
        if self.parcial.currentData() and self.parcial.currentData() != d['parcial']: self.parcial.setCurrentIndex(0)
        self.actual = ident
        caja = d['caja']
        if self.vista.controlador: self.vista.controlador.seleccionar([ident])
        else:
            self.vista.seleccion_navegacion = {ident}
            M, S, _, marcados, naranja = self.vista._ultimo
            self.vista.mostrar(M, S, {ident}, marcados, naranja)
            caja = self.vista._caja_ids(M, {ident}) or caja
        self.vista.asegurar_visible(caja.adjusted(-24, -24, 24, 24), conservar_zoom=False)
        if enfocar: self.vista.setFocus()
        self.vista.setAccessibleDescription(d['texto']+' · Ctrl+Tab sale del dibujo hacia los controles.')

    def recorrer(self, siguiente):
        pid = self.parcial.currentData()
        datos = [d for d in self.datos if not pid or self.modo.currentData() != 'ocultar' or d['parcial'] == pid]
        if not datos: return False
        seleccion = getattr(self.vista.controlador, 'sel', [])
        actual = seleccion[-1] if seleccion else self.actual
        ids = [d['id'] for d in datos]; k = ids.index(actual) if actual in ids else (-1 if siguiente else 0)
        self.ir(ids[(k+(1 if siguiente else -1)) % len(ids)]); return True

    def filtrar(self, *args):
        pid, modo = self.parcial.currentData(), self.modo.currentData()
        # Sin filtro, ni ahora ni antes, todo ítem de la escena está tal como se creó (visible y opaco): no hay nada que recorrer.
        if pid or getattr(self, '_filtrado', False):
            for item in self.vista.scene().items():
                fuera = bool(pid and item.data(PARCIAL_ITEM) and item.data(PARCIAL_ITEM) != pid)
                item.setVisible(not (fuera and modo == 'ocultar')); item.setOpacity(.18 if fuera and modo == 'atenuar' else 1)
        self._filtrado = bool(pid)
        cantidad = sum(d['parcial'] != pid for d in self.datos) if pid else 0
        self.aviso.setText((f'{cantidad} elementos '+('ocultos' if modo == 'ocultar' else 'atenuados')+' · El filtro solo afecta a la vista; se simula todo el GRAFCET.') if pid else '')
        self.aviso.setVisible(bool(pid))
        self.vista.filtro_parcial = pid if modo == 'ocultar' else None
        c = self.vista.controlador
        if c and pid and modo == 'ocultar':
            permitidos = {d['id'] for d in self.datos if d['parcial'] == pid}
            if any(i not in permitidos for i in c.sel): c.seleccionar([i for i in c.sel if i in permitidos])
        self.aviso_corto.setText(f'Filtro: {cantidad} '+('ocultos' if modo=='ocultar' else 'atenuados'))
        self.aviso_corto.setAccessibleName(self.aviso.text()); self.aviso_corto.setVisible(bool(pid))
        self.setVisible(not self.buscador.isHidden() or bool(pid))
        if self.opciones.isVisible():
            self._reajustar_opciones()
