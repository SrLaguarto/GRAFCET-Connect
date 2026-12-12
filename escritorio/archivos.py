"""Operaciones del archivo único (.gcnet / .grafnet) de la ventana."""
from pathlib import Path
from PySide6.QtWidgets import QFileDialog,QMessageBox
from conexion.configuracion import ARCHIVO
from grafcet.diagnostics import DiagnosticError
from . import sello
from .estilo_dialogos import instalar_dialogos_qt
from .propiedades_archivo import autor_por_defecto
from .proyecto_archivo import (
    EXTENSION,
    EXTENSIONES,
    FILTRO_GUARDAR,
    abrir_grafnet,
    guardar_grafnet,
)


class ArchivosProyecto:
    CLAVE_CARPETA='archivos/ultima_carpeta'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        instalar_dialogos_qt()

    def carpeta_proyectos(self):
        """Donde empiezan «Abrir» y «Guardar como»: la última carpeta con la que se abrió o guardó un proyecto; si ya no existe
        (una unidad desconectada), la de siempre (AA5)."""
        from .carpetas import asegurar_carpetas
        guardada=self.ajustes.value(self.CLAVE_CARPETA,'',str)
        try:
            if guardada and Path(guardada).is_dir():return Path(guardada)
        except OSError:pass
        return asegurar_carpetas()['grafcet']

    def _recordar_carpeta(self,ruta):
        self.ajustes.setValue(self.CLAVE_CARPETA,str(Path(ruta).parent))

    def _leer_grafnet_gui(self,ruta):
        return abrir_grafnet(ruta,sello.CLAVE,sello.POLITICA_SELLO,None if sello.DESARROLLO else sello.CLAVE_DESARROLLO)

    def guardar_como(self):
        if getattr(self,"solo_lectura",False):return False
        e=self.edicion
        if e is None or self._variables_sin_nombre():return False
        actual=getattr(e,'archivo',None)
        from .carpetas import nombre_proyecto
        try:inicial=actual or self.carpeta_proyectos()/nombre_proyecto(e.titulo)
        except OSError as exc:QMessageBox.warning(self,'Guardar proyecto',str(exc));return False
        ruta, _ = QFileDialog.getSaveFileName(self, 'Guardar proyecto como', str(inicial), FILTRO_GUARDAR)
        if not ruta:
            return False
        destino = Path(ruta)
        if destino.suffix.lower() != EXTENSION:  # a mano solo se crean .gcnet; un .grafnet escrito pasa a .gcnet
            base = destino.with_suffix('') if destino.suffix.lower() in EXTENSIONES else destino
            destino = base.with_name(base.name + EXTENSION)
            if destino.exists() and QMessageBox.question(self,'Sobrescribir proyecto',f'{destino.name} ya existe. ¿Sobrescribirlo?')!=QMessageBox.StandardButton.Yes:return False
        return self._guardar_archivo(destino)

    def guardar_proyecto(self):
        if getattr(self,"solo_lectura",False):return False
        e=self.edicion
        archivo=getattr(e,'archivo',None)
        return self._guardar_archivo(archivo) if archivo else self.guardar_como()

    def _guardar_archivo(self,destino):
        if getattr(self,"solo_lectura",False):return False
        if hasattr(self,"panel_planos"):self.panel_planos.aplicar()
        e=self.edicion
        if e is None or self._variables_sin_nombre():return False
        try:
            config=self._configuracion_para_guardar(e.ed.model)
            archivo = guardar_grafnet(
                destino, e.proyecto(), sello.CLAVE if e.puede_firmarse else None, e.ruta,
                lambda raiz: config.guardar(raiz / ARCHIVO, e.ed.model),
                e.info_archivo, autor_por_defecto(), conservar_autor=True,
            )
        except (OSError,ValueError,DiagnosticError) as exc:
            QMessageBox.warning(self,'Guardar proyecto',f'No se pudo guardar:\n\n{exc}');return False
        self._adoptar_archivo(e,archivo)
        e.ed.dirty=False
        self._recordar_carpeta(destino)
        self._recordar_parametros(config);self._titulo_ventana()
        self.statusBar().showMessage(f'Proyecto guardado en {destino}',10000)
        return True

    @staticmethod
    def _adoptar_archivo(e,archivo):
        e.contenedor = archivo
        e.archivo = archivo.archivo
        e.info_archivo = dict(archivo.info)
        e.puede_firmarse=archivo.firma=='valida'  # un archivo abierto sin firma válida sigue sin firma al guardarlo
        e.ruta=archivo.raiz;e.proyecto_base=archivo.proyecto
