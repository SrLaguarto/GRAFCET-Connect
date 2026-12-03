"""Comprobación del servidor web antes de una conexión Modbus pedida desde el panel."""
import os

from PySide6.QtWidgets import QMessageBox

from conexion import servidor_web_simulador as servidor
from .dialogo_base import avisar, confirmar

_TITULO = "Servidor web del simulador"
_PREGUNTA = (
    "El servidor web del simulador de fábricas está activado y no es compatible con Modbus: sus señales se pisan. "
    "¿Desactivarlo? La conexión directa dejará de funcionar hasta que lo vuelvas a activar."
)
_HECHO = "Servidor web desactivado. Reinicia el simulador de fábricas y vuelve a pulsar Conectar."
_MANUAL = "Abre la consola del simulador (tecla \\), escribe app.web_server = False y reinícialo."


def permitir_modbus(ventana):
    """Se llama desde la pantalla, antes de arrancar el intercambio y con el candado libre."""
    if os.environ.get("GRAFCONNECT_SIN_SIMULADOR_REAL") == "1":
        return True  # (pruebas: no depender del simulador de fábricas instalado en el equipo que las ejecuta)
    try:
        configurado = servidor.configurado()
    except (OSError, ValueError):
        configurado = False
    if not configurado and not servidor.responde_local():
        return True
    botones = QMessageBox.StandardButton
    respuesta = confirmar(ventana, _TITULO, _PREGUNTA, botones.Yes | botones.No, botones.No)
    if respuesta == botones.Yes:
        resultado = servidor.desactivar()
        mensaje = _HECHO if resultado.correcto else f"{resultado.motivo.rstrip('.')}. {_MANUAL}"
        avisar(ventana, _TITULO, mensaje, nivel="info")
    elif respuesta == botones.No:
        selector = ventana.panel_es.directa.selector
        selector.setCurrentIndex(selector.findData("directo"))
    return False
