"""Apertura de la guía de uso local o en la web desde el menú Ayuda."""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices

from . import actualizaciones

URL_GUIA_WEB = "https://grafcetconnect.com/guia/"


def ruta_guia_local() -> Path:
    """Ruta a `guia/index.html` junto al ejecutable compilado o en `web/guia/index.html` desde fuentes."""
    if actualizaciones.EMPAQUETADO:
        return actualizaciones.ruta_ejecutable().parent / "guia" / "index.html"
    return Path(__file__).resolve().parents[1] / "web" / "guia" / "index.html"


def abrir_guia(abrir: Callable[[QUrl], bool] | None = None) -> QUrl:
    """Abre la copia local de la guía si existe; si falta, abre la guía en la web."""
    ruta = ruta_guia_local()
    destino = QUrl.fromLocalFile(str(ruta.resolve())) if ruta.is_file() else QUrl(URL_GUIA_WEB)
    lanzador = abrir or QDesktopServices.openUrl
    lanzador(destino)
    return destino
