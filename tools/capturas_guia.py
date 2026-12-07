"""Genera las capturas anotadas de la guía de uso con la ventana real de Qt.

    python tools/capturas_guia.py [--capitulo N] [--salida RUTA]
"""
from __future__ import annotations

import argparse
from contextlib import chdir
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from typing import Any, Callable

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from PySide6.QtCore import QPoint, QPointF, QRect, Qt
from PySide6.QtGui import QColor, QFont, QImage, QImageWriter, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QWidget

from escritorio.diagrama import posiciones
from escritorio.ejemplos_archivos import instalar_ejemplos, nombres_ejemplos
from tools.entorno_v2_e0 import SEGUNDO, bombear, paso, play
from tools.hoja_contactos import Contexto, SX, aplicacion, entorno_offscreen

TAMANO = (1600, 900)
SALIDA_DEFECTO = RAIZ / "web" / "guia" / "img"
COLOR_ACENTO = QColor("#0b6e75")
COLOR_BORDE = QColor("#ffffff")
COLOR_ARO = QColor("#095259")
RADIO_CIRCULO = 13


def _limitar_punto(punto: QPoint) -> QPoint:
    margen = RADIO_CIRCULO + 6
    x = max(margen, min(TAMANO[0] - margen, punto.x()))
    y = max(margen, min(TAMANO[1] - margen, punto.y()))
    return QPoint(x, y)


def _rect_en_ventana(ventana: QWidget, widget: QWidget) -> QRect:
    origen = widget.mapToGlobal(QPoint(0, 0)) - ventana.mapToGlobal(QPoint(0, 0))
    return QRect(origen, widget.size())


def _punto_widget(
    ventana: QWidget,
    widget: QWidget,
    zona: str = "top-right",
    dx: int = 0,
    dy: int = 0,
) -> QPoint:
    rect = _rect_en_ventana(ventana, widget)
    anclas = {
        "top-left": QPoint(rect.left() - 6, rect.top() - 6),
        "top-right": QPoint(rect.right() + 6, rect.top() - 6),
        "bottom-left": QPoint(rect.left() - 6, rect.bottom() + 6),
        "bottom-right": QPoint(rect.right() + 6, rect.bottom() + 6),
        "left": QPoint(rect.left() - 16, rect.center().y()),
        "right": QPoint(rect.right() + 16, rect.center().y()),
        "top": QPoint(rect.center().x(), rect.top() - 16),
        "bottom": QPoint(rect.center().x(), rect.bottom() + 16),
        "center": rect.center(),
    }
    base = anclas[zona]
    return _limitar_punto(QPoint(base.x() + dx, base.y() + dy))


def _punto_escena(ventana: QWidget, x_escena: float, y_escena: float, dx: int = 0, dy: int = 0) -> QPoint:
    vista = ventana.diagrama
    en_vista = vista.mapFromScene(QPointF(x_escena, y_escena))
    en_ventana = vista.viewport().mapTo(ventana, en_vista)
    return _limitar_punto(QPoint(en_ventana.x() + dx, en_ventana.y() + dy))


def _posicion_elemento(ventana: QWidget, ident: str, dx: int = 0, dy: int = 0) -> QPoint:
    dibujado = ventana.diagrama.dibujado
    if not dibujado:
        raise RuntimeError("El diagrama aún no se ha dibujado")
    pos = posiciones(dibujado[0])
    if ident not in pos:
        raise KeyError(f"Sin coordenadas de escena para {ident}")
    x, y = pos[ident]
    return _punto_escena(ventana, float(x), float(y), dx, dy)


def _buscar_boton_texto(raiz: QWidget, texto: str) -> QWidget | None:
    for boton in raiz.findChildren(QAbstractButton):
        if texto in boton.text():
            return boton
    return None


def _dibujar_circulos(imagen: QImage, marcas: list[tuple[int, QPoint]]) -> None:
    pintor = QPainter(imagen)
    pintor.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pintor.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    fuente = QFont("IBM Plex Sans", 11)
    if not fuente.exactMatch():
        fuente = QFont("Arial", 11)
    fuente.setBold(True)
    pintor.setFont(fuente)
    for numero, centro in marcas:
        r = RADIO_CIRCULO
        rect = QRect(centro.x() - r, centro.y() - r, 2 * r, 2 * r)
        pintor.setPen(QPen(COLOR_ARO, 3.0))
        pintor.setBrush(COLOR_ACENTO)
        pintor.drawEllipse(rect.adjusted(-1, -1, 1, 1))
        pintor.setPen(QPen(COLOR_BORDE, 2.0))
        pintor.setBrush(COLOR_ACENTO)
        pintor.drawEllipse(rect)
        pintor.setPen(COLOR_BORDE)
        pintor.drawText(rect, int(Qt.AlignmentFlag.AlignCenter), str(numero))
    pintor.end()


def _componer_ventana(contexto: Contexto) -> QImage:
    ventana = contexto.w
    base = ventana.grab().toImage().convertToFormat(QImage.Format.Format_RGB888)
    if base.devicePixelRatio() != 1 or (base.width(), base.height()) != TAMANO:
        raise RuntimeError(f"Dimensiones inesperadas: {(base.width(), base.height())}, dpr={base.devicePixelRatio()}")
    extras = contexto.raices()[1:]
    if extras:
        pintor = QPainter(base)
        origen_ventana = ventana.mapToGlobal(QPoint(0, 0))
        for extra in extras:
            desplazamiento = extra.mapToGlobal(QPoint(0, 0)) - origen_ventana
            capa = extra.grab().toImage().convertToFormat(QImage.Format.Format_RGB888)
            pintor.drawImage(desplazamiento, capa)
        pintor.end()
    return base


def _guardar_png(ruta: Path, imagen: QImage) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    escritor = QImageWriter(str(ruta), b"png")
    escritor.setCompression(100)
    if not escritor.write(imagen):
        raise OSError(escritor.errorString())


def _variables_por_nombre(ventana: QWidget) -> dict[str, str]:
    return {v["name"]: v["id"] for v in ventana.edicion.ed.model["variables"]}


def _encuadrar(ventana: QWidget) -> None:
    bombear()
    ventana.diagrama.ajustar()
    bombear()


def _construir_cilindro_simple(ventana: QWidget) -> dict[str, Any]:
    e = ventana.edicion
    for nombre, papel in (("marcha", "input"), ("a0", "input"), ("a1", "input"), ("A_mas", "output")):
        e.nueva_variable(nombre, papel, None)
    e0 = e.poner_etapa(QPointF(SX + 120, 80), True)
    t1 = e.poner_transicion(QPointF(SX + 120, 165))
    e1 = e.poner_etapa(QPointF(SX + 120, 250))
    t2 = e.poner_transicion(QPointF(SX + 120, 335))
    e.conectar(e0, t1)
    e.conectar(t1, e1)
    e.conectar(e1, t2)
    e.conectar(t2, e0)
    e.poner_condicion(t1, "marcha AND a0")
    e.poner_condicion(t2, "a1")
    e.poner_accion(e1, {"variable": "A_mas", "tipo": "continua"})
    acciones = [a["id"] for a in e.ed.model["actions"]]
    _encuadrar(ventana)
    return {"etapas": [e0, e1], "transiciones": [t1, t2], "acciones": acciones}


def _construir_cilindro_temporizado(ventana: QWidget) -> dict[str, Any]:
    e = ventana.edicion
    for nombre, papel in (("marcha", "input"), ("a0", "input"), ("a1", "input"), ("A_mas", "output")):
        e.nueva_variable(nombre, papel, None)
    e0 = e.poner_etapa(QPointF(SX + 120, 70), True)
    t1 = e.poner_transicion(QPointF(SX + 120, 145))
    e1 = e.poner_etapa(QPointF(SX + 120, 220))
    t2 = e.poner_transicion(QPointF(SX + 120, 295))
    e2 = e.poner_etapa(QPointF(SX + 120, 370))
    t3 = e.poner_transicion(QPointF(SX + 120, 445))
    for a, b in ((e0, t1), (t1, e1), (e1, t2), (t2, e2), (e2, t3), (t3, e0)):
        e.conectar(a, b)
    e.poner_condicion(t1, "marcha AND a0")
    e.poner_condicion(t2, "a1")
    e.poner_condicion(t3, "3s/X2")
    e.poner_accion(e1, {"variable": "A_mas", "tipo": "continua"})
    e.poner_accion(e2, {"variable": "A_mas", "tipo": "continua"})
    acciones = [a["id"] for a in e.ed.model["actions"]]
    _encuadrar(ventana)
    return {"etapas": [e0, e1, e2], "transiciones": [t1, t2, t3], "acciones": acciones}


# -- Capturas Capítulo 1: La pantalla ------------------------------------------------------------------
def _cap1_pantalla(c: Contexto, ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    w.abrir_ruta(ejemplos["aula_marcha"])
    w._mostrar_panel("derecho", True)
    _encuadrar(w)
    return [
        (1, _punto_widget(w, w.menuBar(), "top-left", dx=390, dy=20)),
        (2, _punto_widget(w, w.tb_sim, "top-right", dx=-4, dy=0)),
        (3, _punto_widget(w, w.tb_edit, "right", dx=6, dy=0)),
        (4, _punto_widget(w, w.estuche_vistas, "left", dx=-4, dy=0)),
        (5, _punto_widget(w, w.favoritos, "bottom", dx=0, dy=6)),
        (6, _punto_widget(w, w.diagrama.viewport(), "center", dx=-140, dy=-20)),
        (7, _punto_widget(w, w.diagrama.barra, "top-left", dx=-12, dy=-4)),
        (8, _punto_widget(w, w._plegables["derecho"], "top-left", dx=-12, dy=20)),
        (9, _punto_widget(w, w.l_aviso, "top-right", dx=12, dy=-6)),
    ]


def _cap1_propiedades(c: Contexto, ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    w.abrir_ruta(ejemplos["aula_marcha"])
    w._mostrar_panel("derecho", True)
    _encuadrar(w)
    t1 = w.edicion.ed.model["transitions"][0]["id"]
    w.edicion.seleccionar([t1])
    w._abrir_opciones()
    bombear()
    flot = w.flot.principal
    props = w._props
    return [
        (1, _punto_widget(w, flot.lupa, "top-left", dx=24, dy=24)),
        (2, _punto_widget(w, props.t_etiqueta, "right", dx=6, dy=0)),
        (3, _punto_widget(w, props.prog, "bottom-right", dx=-18, dy=-18)),
    ]


def _cap1_consola(c: Contexto, ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    w.abrir_ruta(ejemplos["aula_marcha"])
    w._mostrar_panel("derecho", True)
    play(w)
    ids = _variables_por_nombre(w)
    paso(w, "fijar", cambios={ids["paro"]: True, ids["marcha"]: True})
    _encuadrar(w)
    e1 = next(s["id"] for s in w.edicion.ed.model["steps"] if s["label"] == "1")
    return [
        (1, _punto_widget(w, w.tb_sim.widgetForAction(w.a_ejecutar), "bottom", dx=0, dy=6)),
        (2, _posicion_elemento(w, e1, dx=-44, dy=0)),
        (3, _punto_widget(w, w.cont_rejilla, "top-left", dx=-10, dy=16)),
        (4, _punto_widget(w, w.t_vars, "top-left", dx=-10, dy=16)),
    ]


# -- Capturas Capítulo 2: Primer GRAFCET (el cilindro) ------------------------------------------------
def _cap2_variables(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    _construir_cilindro_simple(w)
    w._mostrar_panel("derecho", True)
    bombear()
    return [
        (1, _punto_widget(w, w.variables.tabla, "top-left", dx=-12, dy=24)),
        (2, _punto_widget(w, w.variables.b_nuevas["input"], "top", dx=0, dy=-8)),
        (3, _punto_widget(w, w.variables.b_nuevas["output"], "top", dx=0, dy=-8)),
        (4, _punto_widget(w, w.variables.b_quitar, "left", dx=-12, dy=0)),
    ]


def _cap2_etapa_inicial(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    ids = _construir_cilindro_simple(w)
    e0 = ids["etapas"][0]
    w.edicion.seleccionar([e0])
    w._abrir_opciones()
    bombear()
    props = w._props
    return [
        (1, _punto_widget(w, props.s_etiqueta, "right", dx=6, dy=0)),
        (2, _punto_widget(w, props.s_tipo, "left", dx=-10, dy=0)),
        (3, _punto_widget(w, props.s_inicial, "right", dx=10, dy=0)),
    ]


def _cap2_receptividad(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    ids = _construir_cilindro_simple(w)
    t1 = ids["transiciones"][0]
    w.edicion.seleccionar([t1])
    w._abrir_opciones()
    bombear()
    prog = w._props.prog
    return [
        (1, _punto_widget(w, prog._col_catalogo, "top-left", dx=18, dy=18)),
        (2, _punto_widget(w, prog.banda, "top", dx=40, dy=0)),
        (3, _punto_widget(w, prog.lienzo, "center", dx=0, dy=-24)),
        (4, _punto_widget(w, prog.barra_ctx, "bottom-left", dx=22, dy=-12)),
    ]


def _cap2_accion(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    ids = _construir_cilindro_simple(w)
    a1 = ids["acciones"][0]
    w.edicion.seleccionar([a1])
    w._abrir_opciones()
    bombear()
    return [
        (1, _punto_widget(w, w.flot.principal.lupa, "top-left", dx=24, dy=24)),
        (2, _punto_widget(w, w._props.accion.frase, "top-left", dx=18, dy=-12)),
        (3, _punto_widget(w, w._props.accion.variable, "left", dx=-60, dy=0)),
    ]


def _cap2_simulacion(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    ids = _construir_cilindro_simple(w)
    w._mostrar_panel("derecho", True)
    play(w)
    v_ids = _variables_por_nombre(w)
    paso(w, "fijar", cambios={v_ids["marcha"]: True, v_ids["a0"]: True})
    _encuadrar(w)
    return [
        (1, _punto_widget(w, w.cont_rejilla, "top-left", dx=-10, dy=18)),
        (2, _posicion_elemento(w, ids["etapas"][1], dx=-44, dy=0)),
        (3, _punto_widget(w, w.t_vars, "top-left", dx=-10, dy=18)),
    ]


# -- Capturas Capítulo 3: Temporizador ----------------------------------------------------------------
def _cap3_bloque_temporizador(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    ids = _construir_cilindro_temporizado(w)
    t3 = ids["transiciones"][2]
    w.edicion.seleccionar([t3])
    w._abrir_opciones()
    bombear()
    prog = w._props.prog
    b_temp = _buscar_boton_texto(prog.banda, "Temporizador")
    marcas = [
        (1, _punto_widget(w, b_temp, "top", dx=0, dy=-4) if b_temp is not None else _punto_widget(w, prog.banda, "top", dx=-60, dy=0)),
        (2, _punto_widget(w, prog.lienzo, "center", dx=0, dy=-22)),
        (3, _punto_widget(w, w.flot.principal.lupa, "top-left", dx=24, dy=24)),
    ]
    return marcas


def _cap3_simulacion_temporizador(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    ids = _construir_cilindro_temporizado(w)
    w._mostrar_panel("derecho", True)
    play(w)
    v_ids = _variables_por_nombre(w)
    paso(w, "fijar", cambios={v_ids["marcha"]: True, v_ids["a0"]: True})
    paso(w, "fijar", cambios={v_ids["a1"]: True})
    paso(w, "avanzar", us=int(1.5 * SEGUNDO))
    _encuadrar(w)
    return [
        (1, _posicion_elemento(w, ids["etapas"][2], dx=-44, dy=0)),
        (2, _posicion_elemento(w, ids["transiciones"][2], dx=118, dy=-26)),
        (3, _punto_widget(w, w.c_temp, "top-left", dx=-10, dy=18)),
    ]


CAPTURAS: dict[int, tuple[tuple[str, Callable[[Contexto, dict[str, Path]], list[tuple[int, QPoint]]]], ...]] = {
    1: (
        ("cap1_pantalla.png", _cap1_pantalla),
        ("cap1_propiedades.png", _cap1_propiedades),
        ("cap1_consola.png", _cap1_consola),
    ),
    2: (
        ("cap2_variables.png", _cap2_variables),
        ("cap2_etapa_inicial.png", _cap2_etapa_inicial),
        ("cap2_receptividad.png", _cap2_receptividad),
        ("cap2_accion.png", _cap2_accion),
        ("cap2_simulacion.png", _cap2_simulacion),
    ),
    3: (
        ("cap3_bloque_temporizador.png", _cap3_bloque_temporizador),
        ("cap3_simulacion_temporizador.png", _cap3_simulacion_temporizador),
    ),
}


def generar(capitulos: list[int] | None = None, salida: Path = SALIDA_DEFECTO) -> list[Path]:
    """Genera las capturas PNG de los capítulos indicados (o todos los definidos) en `salida`."""
    seleccion = sorted(CAPTURAS) if not capitulos else sorted(set(capitulos))
    for cap in seleccion:
        if cap not in CAPTURAS:
            raise ValueError(f"Capítulo sin capturas configuradas: {cap}")
    generadas: list[Path] = []
    os.environ["USERNAME"] = "GRAFCET"
    os.environ["GRAFCONNECT_SIN_SIMULADOR_REAL"] = "1"
    os.environ["GRAFCONNECT_SIN_ACTUALIZAR"] = "1"
    with TemporaryDirectory(prefix="capturas-guia-") as temporal:
        carpeta = Path(temporal)
        entorno, _ = entorno_offscreen(1, TAMANO, carpeta)
        os.environ["QT_QPA_PLATFORM"] = entorno["QT_QPA_PLATFORM"]
        with chdir(carpeta):
            app = aplicacion()
            from PySide6.QtCore import QSettings
            ajustes = QSettings(str(carpeta / "instalacion.ini"), QSettings.Format.IniFormat)
            instalar_ejemplos(carpeta, ajustes)
            ejemplos = {clave: carpeta / "Ejemplos" / nombre for clave, nombre in nombres_ejemplos().items()}
            for cap in seleccion:
                for nombre_png, preparar in CAPTURAS[cap]:
                    contexto = Contexto(*TAMANO)
                    try:
                        contexto.mostrar()
                        marcas = preparar(contexto, ejemplos)
                        bombear()
                        imagen = _componer_ventana(contexto)
                        _dibujar_circulos(imagen, marcas)
                        destino = salida / nombre_png
                        _guardar_png(destino, imagen)
                        generadas.append(destino)
                    finally:
                        contexto.cerrar()
            app.processEvents()
    return generadas


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Genera capturas anotadas para la guía de GRAFCET Connect.")
    parser.add_argument("--capitulo", type=int, action="append", help="Capítulo a generar (repetible).")
    parser.add_argument("--salida", type=Path, default=SALIDA_DEFECTO, help="Carpeta de salida para los PNG.")
    args = parser.parse_args(argv)
    rutas = generar(args.capitulo, args.salida)
    for ruta in rutas:
        print(f"{ruta.name}  {ruta.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
