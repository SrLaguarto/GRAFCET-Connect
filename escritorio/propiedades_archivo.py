"""Proyecto > Propiedades del archivo…: autor, fechas, versiones, sello y programa del proyecto abierto."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
import getpass
import os
from pathlib import Path
import sys
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QWidget,
)
from grafcet.contenedor import FORMATO_VERSION, HISTORIAL_AUTORES, MAX_AUTOR
from . import VERSION, estilo, sello
from .dialogo_base import DialogoBase, avisar
from .estilo_dialogos import ajustar_dialogo_al_contenido
from .paneles import EtiquetaElidida, TituloSeccion

ALGORITMO = "HMAC-SHA256"
ANTIGUO = "Desconocida (archivo anterior a la 1.0)"
SIN_GUARDAR = "Sin guardar"
# Nuitka marca cada módulo compilado con `__compiled__`; PyInstaller pone `sys.frozen`.
EMPAQUETADO = bool(getattr(sys, "frozen", False)) or "__compiled__" in globals()


@dataclass
class Propiedades:
    """Lo que muestra el diálogo, ya como texto."""
    nombre: str
    ruta: str
    autor: str
    creado: str
    modificado: str
    version_creacion: str
    version_guardado: str
    formato: str
    sello: str
    algoritmo: str
    huella: str
    programa: str
    instalado: str
    historial: tuple[str, ...] = ()


def autor_por_defecto() -> str:
    """Identidad local con el usuario y el nombre del equipo disponibles."""
    nombre = os.environ.get("USERNAME", "").strip()
    if not nombre:
        try:
            nombre = getpass.getuser().strip()
        except (OSError, KeyError, ImportError):
            pass
    equipo = os.environ.get("COMPUTERNAME", "").strip()
    return " · ".join(filter(None, (nombre, equipo)))[:MAX_AUTOR].rstrip()


def autor_del_archivo(e) -> str:
    """Muestra el autor guardado o la identidad local si el archivo aún carece de autor."""
    info = e.info_archivo or {}
    return info.get("autor") or autor_por_defecto()


def _fecha(iso: str | None, falta: str) -> str:
    if not iso:
        return falta
    try:
        return datetime.fromisoformat(iso).astimezone().strftime("%d/%m/%Y %H:%M")
    except ValueError:
        return falta


def _linea_autor(entrada: dict) -> str:
    desde = datetime.fromisoformat(entrada['desde']).strftime('%d-%m-%Y')
    hasta = datetime.fromisoformat(entrada['hasta']).strftime('%d-%m-%Y')
    autor = entrada['autor'] or 'Sin autor'
    return f'{autor} · {desde} → {hasta}'


def huella_agrupada(huella: str) -> str:
    """Los 16 primeros hexadecimales, de 4 en 4, para comparar copias a simple vista."""
    corta = huella[:16]
    return " ".join(corta[i:i + 4] for i in range(0, len(corta), 4))


def _texto_sello(e) -> tuple[str, str, str]:
    if e.contenedor is None:
        return "Se firmará al guardar", "", ""
    if e.contenedor.firma == "valida":
        clave = "de desarrollo" if sello.DESARROLLO else "de distribución"
        texto = f"Firmado con esta versión de GRAFCET Connect (clave {clave})"
    elif e.contenedor.firma == "desarrollo":
        texto = "Firmado con la versión de desarrollo: no es una firma de esta versión"
    else:
        texto = ("Sin firma válida: sin sello, de otra versión o modificado fuera del programa. "
                 "Al guardarlo seguirá sin firma.")
    return texto, ALGORITMO, huella_agrupada(e.contenedor.huella)


def descripcion_programa() -> tuple[str, str]:
    """(texto de la versión, fecha de instalación): la del ejecutable si está empaquetado."""
    tipo = "versión de desarrollo" if sello.DESARROLLO else "versión de distribución"
    texto = f"GRAFCET Connect {VERSION} ({tipo})"
    if not EMPAQUETADO:
        return texto, "Sin instalar"
    # Con Nuitka, sys.executable apunta a un «python.exe» que no existe; el ejecutable real es sys.argv[0].
    for candidato in (sys.argv[0] if sys.argv else "", sys.executable):
        ruta = Path(candidato) if candidato else None
        if ruta is not None and ruta.is_file():
            modificado = datetime.fromtimestamp(ruta.stat().st_mtime)
            return texto, modificado.strftime("%d/%m/%Y %H:%M")
    return texto, "Desconocida"


def recopilar(e) -> Propiedades:
    """Propiedades del proyecto de la edición `e`; los datos aún sin guardar se describen como tales."""
    info = e.info_archivo
    nuevo = info is None
    info = info or {}
    sello_texto, algoritmo, huella = _texto_sello(e)
    programa, instalado = descripcion_programa()
    return Propiedades(
        nombre=e.archivo.name if e.archivo else SIN_GUARDAR,
        ruta=str(e.archivo) if e.archivo else SIN_GUARDAR,
        autor=autor_del_archivo(e),
        creado=_fecha(info.get("creado"), "Se fijará al guardar" if nuevo else ANTIGUO),
        modificado=_fecha(info.get("modificado"), SIN_GUARDAR if nuevo else ANTIGUO),
        version_creacion=info.get("version_creacion") or ("Se fijará al guardar" if nuevo else ANTIGUO),
        version_guardado=info.get("version_guardado") or (SIN_GUARDAR if nuevo else ANTIGUO),
        formato=str(FORMATO_VERSION),
        sello=sello_texto,
        algoritmo=algoritmo,
        huella=huella,
        programa=programa,
        instalado=instalado,
        historial=tuple(_linea_autor(entrada) for entrada in info.get(HISTORIAL_AUTORES, ())),
    )


def _etiqueta(texto: str) -> QLabel:
    et = QLabel(texto)
    et.setTextFormat(Qt.TextFormat.PlainText)
    et.setWordWrap(True)
    et.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
    et.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return et


class PropiedadesArchivo(DialogoBase):
    """Datos y sello del archivo, de solo lectura."""

    ANCHO_PREFERIDO = 500

    def __init__(self, datos: Propiedades, parent: QWidget | None = None) -> None:
        super().__init__(
            parent,
            titulo="Propiedades del archivo",
            solo_cerrar=True,
            mostrar_cerrar_cabecera=True,
            margen_contenido=(estilo.E4, estilo.E3, estilo.E4, estilo.E4),
            espaciado=estilo.E2,
        )
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.DontWrapRows)
        form.setHorizontalSpacing(estilo.E3)
        form.setVerticalSpacing(estilo.E2)
        self._agregar_proyecto(form, datos)
        form.addRow(TituloSeccion("Datos técnicos"))
        self._agregar_tecnicos(form, datos)
        self.cuerpo.addLayout(form)
        self.cuerpo.addStretch(1)
        self.ajustar_tamano()

    def ajustar_tamano(self, preferido=None):
        if preferido is not None:
            return super().ajustar_tamano(preferido)
        return ajustar_dialogo_al_contenido(self, self.ANCHO_PREFERIDO)

    def _agregar_proyecto(self, form: QFormLayout, datos: Propiedades) -> None:
        archivo = EtiquetaElidida(datos.nombre, modo=Qt.TextElideMode.ElideMiddle)
        archivo.setTextFormat(Qt.TextFormat.PlainText)
        archivo.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        form.addRow("Archivo", archivo)
        fila_ruta = QHBoxLayout()
        fila_ruta.setSpacing(estilo.E2)
        self.ruta = EtiquetaElidida(datos.ruta, modo=Qt.TextElideMode.ElideMiddle)
        self.ruta.setTextFormat(Qt.TextFormat.PlainText)
        fila_ruta.addWidget(self.ruta, 1)
        self.b_copiar = QPushButton("Copiar")
        self.b_copiar.setAccessibleName("Copiar la ruta del archivo")
        self.b_copiar.setAutoDefault(False)
        self.b_copiar.setEnabled(datos.ruta != SIN_GUARDAR)
        self.b_copiar.clicked.connect(lambda: QApplication.clipboard().setText(datos.ruta))
        fila_ruta.addWidget(self.b_copiar)
        form.addRow("Ruta", fila_ruta)

        self.c_autor = _etiqueta(datos.autor)
        self.c_autor.setAccessibleName("Autor")
        form.addRow("Autor", self.c_autor)
        if datos.historial:
            historial = _etiqueta("\n".join(datos.historial))
            historial.setAccessibleName("Historial de autores")
            form.addRow("Historial de autores", historial)

    @staticmethod
    def _agregar_tecnicos(form: QFormLayout, datos: Propiedades) -> None:
        filas = [
            ("Fecha de creación", datos.creado),
            ("Última edición", datos.modificado),
            ("Creado con la versión", datos.version_creacion),
            ("Última versión que lo guardó", datos.version_guardado),
            ("Versión del formato .grafnet", datos.formato),
            ("Sello", datos.sello),
        ]
        if datos.algoritmo:
            filas += [("Algoritmo del sello", datos.algoritmo), ("Huella del contenido", datos.huella)]
        filas += [("Este programa", datos.programa), ("Instalación", datos.instalado)]
        for nombre, valor in filas:
            form.addRow(nombre, _etiqueta(valor))


def abrir(ventana) -> None:
    """Abre el diálogo para la edición en curso."""
    e = ventana.edicion
    if e is None:
        avisar(ventana, "Propiedades del archivo", "No hay ningún proyecto abierto.", nivel="info")
        return
    PropiedadesArchivo(recopilar(e), ventana).exec()
