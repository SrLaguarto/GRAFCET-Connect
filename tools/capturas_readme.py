"""Genera las capturas del README y de la web con la ventana real de Qt.

    python tools/capturas_readme.py
"""
from contextlib import chdir
import os
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from tools.entorno_v2_e0 import bombear, paso, play
from tools.hoja_contactos import Contexto, aplicacion, entorno_offscreen
from PySide6.QtCore import QSettings
from PySide6.QtGui import QCursor, QImage, QImageWriter
from escritorio.ejemplos_archivos import instalar_ejemplos, nombres_ejemplos

TAMANO = (1600, 900)
MARCHA = "captura_aula_marcha.png"


def variables(ventana):
    return {v["name"]: v["id"] for v in ventana.edicion.ed.model["variables"]}


def marcha(ventana):
    play(ventana)
    ventana._mostrar_panel("derecho", True)
    ids = variables(ventana)
    paso(ventana, "fijar", cambios={ids["paro"]: True, ids["marcha"]: True})
    estado = ventana.v.state()
    etapas = {e["id"]: e["label"] for e in ventana.v.doc["steps"]}
    activas = [etapas[ident] for ident in estado["situation"]]
    if activas != ["1"] or estado["outputs"][ids["motor"]]["value"] is not True:
        raise RuntimeError("Marcha y paro debe mostrar la etapa 1 activa y el motor encendido")
    encuadrar(ventana)


def encuadrar(ventana):
    bombear()
    ventana.diagrama.ajustar()


def planos(ventana):
    ventana.edicion.autor_archivo = "GRAFCET Connect"
    ventana.pestanas_vistas.setCurrentIndex(1)
    panel = ventana.panel_planos
    panel.crear_primera_con_grafcet("A4", "horizontal")
    panel.b_encajar_zoom.click()
    if panel.editor.documento is None or not panel.graficos:
        raise RuntimeError("Falta el GRAFCET encajado en la hoja")


def modbus(ventana):
    ventana.mostrar_es()
    panel = ventana.panel_es
    panel.directa.selector.setCurrentIndex(panel.directa.selector.findData("modbus"))
    ids = variables(ventana)
    for nombre, area, canal in (
        ("marcha", "discrete", 0),
        ("fin_bomba1", "discrete", 1),
        ("fin_bomba2", "discrete", 2),
        ("Bomba1", "coil", 0),
        ("Bomba2", "coil", 1),
    ):
        if not panel.asignar(ids[nombre], area, canal):
            raise RuntimeError(f"No se pudo asignar {nombre}")
    if panel.conectado:
        raise RuntimeError("La captura de E/S requiere que el panel esté desconectado")


def capturar(ruta, ejemplo, preparar):
    contexto = Contexto(*TAMANO)
    try:
        ventana = contexto.w
        if not ventana.abrir_ruta(ejemplo) or ventana.solo_lectura:
            raise RuntimeError(f"No se abrió el ejemplo editable {ejemplo.name}")
        contexto.mostrar()
        QCursor.setPos(-100, -100)
        preparar(ventana)
        bombear()
        if contexto.raices() != [ventana]:
            raise RuntimeError(f"Hay una ventana auxiliar abierta al capturar {ruta.name}")
        captura = ventana.grab()
        if captura.devicePixelRatio() != 1 or (captura.width(), captura.height()) != TAMANO:
            raise RuntimeError(f"Dimensiones o escala inesperadas al capturar {ruta.name}")
        imagen = captura.toImage().convertToFormat(QImage.Format.Format_RGB888)
        escritor = QImageWriter(str(ruta), b"png")
        escritor.setCompression(100)
        if not escritor.write(imagen):
            raise OSError(escritor.errorString())
    finally:
        contexto.cerrar()


def main():
    os.environ["USERNAME"] = "GRAFCET"  # el cajetín usa el usuario de Windows: no debe salir en una captura pública
    tomas = (
        (MARCHA, "aula_marcha", marcha),
        ("captura_aula_simultaneidad.png", "aula_simultaneidad", encuadrar),
        ("captura_planos.png", "aula_simultaneidad", planos),
        ("captura_es.png", "aula_simultaneidad", modbus),
    )
    with TemporaryDirectory(prefix="capturas-grafcet-") as temporal:
        carpeta = Path(temporal)
        entorno, _ = entorno_offscreen(1, TAMANO, carpeta)
        os.environ["QT_QPA_PLATFORM"] = entorno["QT_QPA_PLATFORM"]
        with chdir(carpeta):
            app = aplicacion()
            ajustes = QSettings(str(carpeta / "instalacion.ini"), QSettings.Format.IniFormat)
            instalar_ejemplos(carpeta, ajustes)
            nombres = nombres_ejemplos()
            for nombre, clave, preparar in tomas:
                capturar(carpeta / nombre, carpeta / "Ejemplos" / nombres[clave], preparar)
            app.processEvents()
        for nombre, _, _ in tomas:
            origen = carpeta / nombre
            for destino in ("docs/imagenes", "web/img"):
                copyfile(origen, RAIZ / destino / nombre)
            print(f"{nombre}  {origen.stat().st_size:,} bytes")
        copyfile(carpeta / MARCHA, RAIZ / "web/img/captura.png")


if __name__ == "__main__":
    main()
