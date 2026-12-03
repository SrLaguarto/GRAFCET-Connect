"""Edición explícita de una plantilla incorporada en la hoja del proyecto."""
import base64
import copy
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QApplication, QFileDialog, QHBoxLayout, QLabel, QMessageBox, QPushButton, QWidget

from . import estilo
from .componentes_comunes import MenuGrafcet
from .dialogo_base import avisar, confirmar
from .plantillas import MAX_BYTES_ESCUDO, cargar_escudo


class SesionPlantilla(QObject):
    def __init__(self, editor):
        super().__init__(editor)
        self.e = editor
        self.original = None
        self.seleccion = False
        self.inspector_anterior = True
        self.pagina_anterior = None
        self.texto_anterior = None
        self.indice_texto_anterior = -1
        self.barra = QWidget(editor)
        self.barra.setObjectName("edicionPlantilla")
        fila = QHBoxLayout(self.barra)
        fila.setContentsMargins(estilo.E2, estilo.E2, estilo.E2, estilo.E2)
        fila.setSpacing(estilo.E2)
        self.titulo = QLabel()
        self.titulo.setWordWrap(True)
        fila.addWidget(self.titulo, 1)
        self.guardar = QPushButton("Guardar plantilla")
        estilo.poner(self.guardar, primario=True)
        self.cancelar_boton = QPushButton("Cancelar")
        self.b_escudo = QPushButton("Escudo")
        menu_escudo = MenuGrafcet(self.b_escudo)
        self.a_cargar_escudo = menu_escudo.addAction("Cargar PNG o SVG…", self.elegir_escudo)
        self.a_quitar_escudo = menu_escudo.addAction("Quitar escudo", self.quitar_escudo)
        self.b_escudo.setMenu(menu_escudo)
        fila.addWidget(self.b_escudo)
        fila.addWidget(self.guardar)
        fila.addWidget(self.cancelar_boton)
        self.guardar.clicked.connect(self.aceptar)
        self.cancelar_boton.clicked.connect(self.cancelar)
        editor.layout().insertWidget(1, self.barra)
        self.barra.hide()

    def eventFilter(self, objeto, evento):
        tipos = (QEvent.Type.ShortcutOverride, QEvent.Type.KeyPress)
        if self.e.editando_plantilla and evento.type() in tipos and isinstance(objeto, QWidget):
            if (evento.key() == Qt.Key.Key_Escape and objeto is not self.e.vista.campo_en_hoja
                    and (objeto is self.e or self.e.isAncestorOf(objeto))):
                evento.accept()
                if evento.type() == QEvent.Type.KeyPress:
                    self.cancelar()
                return True
        return False

    def comenzar(self):
        e = self.e
        if e.editando_plantilla:
            e.a_editar_plantilla.setChecked(True)
            return
        if e.plantilla is None:
            return
        self.original = copy.deepcopy(e.plantilla)
        self.seleccion = e.vista.seleccionado
        self.inspector_anterior = e.inspector_abierto
        textos = e.editor_textos
        pagina = e.propiedades.currentWidget()
        self.pagina_anterior = pagina if pagina is not textos.panel_propiedades else None
        self.texto_anterior = textos.actual.t if textos.actual is not None else None
        self.indice_texto_anterior = textos.items.index(textos.actual) if textos.actual is not None else -1
        e.editando_plantilla = True
        e.vista.limpiar_grupo()
        e.a_editar_plantilla.setChecked(True)
        nombre = e.predeterminadas.currentText().partition(" — ")[0]
        self.titulo.setText(f"Editando la plantilla «{nombre}»")
        e.vista.zona = True
        e.editor_textos.controles.mostrar_zona(True)
        e.panel_inspector.show()
        e.b_plegar_inspector.show()
        e.mostrar_inspector(True)
        e.propiedades.setCurrentWidget(e.editor_textos.panel_propiedades)
        self.barra.show()
        self.a_quitar_escudo.setEnabled(bool(e.plantilla.get("logo")))
        QApplication.instance().installEventFilter(self)

    def elegir_escudo(self):
        ruta, _ = QFileDialog.getOpenFileName(self.e, "Elegir escudo del centro", "", "Imágenes (*.png *.svg)")
        if not ruta:
            return
        try:
            with Path(ruta).open("rb") as archivo:
                datos = archivo.read(MAX_BYTES_ESCUDO + 1)
            if len(datos) > MAX_BYTES_ESCUDO:
                raise ValueError("La imagen del escudo debe ocupar como máximo 4 MB.")
            tipo = Path(ruta).suffix.lower().removeprefix(".")
            cargar_escudo(datos, tipo)
        except (OSError, ValueError) as error:
            avisar(self.e, "Escudo del centro", str(error))
            return
        self.e.editor_textos.plantilla["logo"] = {"kind": tipo, "data": base64.b64encode(datos).decode("ascii")}
        self.a_quitar_escudo.setEnabled(True)
        self.e.textos_cambiados()

    def quitar_escudo(self):
        self.e.editor_textos.plantilla.pop("logo", None)
        self.a_quitar_escudo.setEnabled(False)
        self.e.textos_cambiados()

    def aceptar(self):
        if not self.e.editando_plantilla:
            return
        self.terminar()
        self.e.aplicar()

    def cancelar(self):
        e = self.e
        if not e.editando_plantilla:
            return True
        cambiado = e.plantilla != self.original
        if cambiado:
            respuesta = confirmar(
                e,
                "Cancelar edición",
                "¿Descartar los cambios de la plantilla?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if respuesta != QMessageBox.StandardButton.Yes:
                return False
        self.terminar(descartar=cambiado)
        return True

    def terminar(self, *, descartar=False):
        e = self.e
        e.editando_plantilla = False
        e.a_editar_plantilla.setChecked(False)
        e.vista.zona = False
        e.vista.nuevo_texto = False
        e.vista.inicio_zona = None
        if descartar:
            e.plantilla = self.original
            e.preparar_textos()
            e.actualizar()
        textos = e.editor_textos
        textos.controles.mostrar_zona(False)
        e.vista.seleccionado = self.seleccion
        indice = self.indice_texto_anterior if descartar else next(
            (i for i, item in enumerate(textos.items) if item.t is self.texto_anterior), -1
        )
        textos.elegir(indice)
        if indice < 0 and self.pagina_anterior is not None:
            e.propiedades.setCurrentWidget(self.pagina_anterior)
        e.mostrar_inspector(self.inspector_anterior)
        self.original = self.pagina_anterior = self.texto_anterior = None
        self.barra.hide()
        QApplication.instance().removeEventFilter(self)
        e.vista.update()
