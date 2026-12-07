"""Genera las capturas anotadas de la guía de uso con la ventana real de Qt.

    python tools/capturas_guia.py [--capitulo N] [--salida RUTA]
"""
from __future__ import annotations

import argparse
from contextlib import chdir
import os
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory
from time import sleep
from typing import Any, Callable
import zipfile
import json

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from PySide6.QtCore import QPoint, QPointF, QRect, Qt
from PySide6.QtGui import QColor, QFont, QImage, QImageWriter, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QPushButton, QWidget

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
    paso(w, "fijar", cambios={v_ids["a0"]: False, v_ids["marcha"]: False, v_ids["a1"]: True})
    paso(w, "avanzar", us=int(1.5 * SEGUNDO))
    _encuadrar(w)
    return [
        (1, _posicion_elemento(w, ids["etapas"][2], dx=-44, dy=0)),
        (2, _posicion_elemento(w, ids["transiciones"][2], dx=118, dy=-26)),
        (3, _punto_widget(w, w.c_temp, "top-left", dx=-10, dy=18)),
    ]


def _construir_cilindro_contador(ventana: QWidget) -> dict[str, Any]:
    e = ventana.edicion
    for nombre, papel, tipo in (
        ("marcha", "input", None),
        ("a0", "input", None),
        ("a1", "input", None),
        ("A_mas", "output", None),
        ("c", "internal", {"kind": "int"}),
    ):
        e.nueva_variable(nombre, papel, tipo)
    e0 = e.poner_etapa(QPointF(SX + 120, 60), True)
    t1 = e.poner_transicion(QPointF(SX + 120, 130))
    e1 = e.poner_etapa(QPointF(SX + 120, 200))
    t2 = e.poner_transicion(QPointF(SX + 120, 270))
    e2 = e.poner_etapa(QPointF(SX + 120, 340))
    t3 = e.poner_transicion(QPointF(SX + 120, 410))
    e3 = e.poner_etapa(QPointF(SX + 120, 480))
    t4 = e.poner_transicion(QPointF(SX + 10, 565))
    t5 = e.poner_transicion(QPointF(SX + 230, 565))
    for a, b in (
        (e0, t1),
        (t1, e1),
        (e1, t2),
        (t2, e2),
        (e2, t3),
        (t3, e3),
        (e3, t4),
        (e3, t5),
        (t4, e1),
        (t5, e0),
    ):
        e.conectar(a, b)
    for tid in (t4, t5):
        while e.orientacion_transicion(tid) != "abajo":
            e.girar_transiciones(1, [tid])
    e.poner_condicion(t1, "marcha AND a0")
    e.poner_condicion(t2, "a1")
    e.poner_condicion(t3, "3s/X2")
    e.poner_condicion(t4, "a0 AND c < 3")
    e.poner_condicion(t5, "a0 AND c = 3")
    e.poner_accion(e0, {"variable": "c", "tipo": "activacion", "valor": "0"})
    e.poner_accion(e1, {"variable": "A_mas", "tipo": "continua"})
    e.poner_accion(e2, {"variable": "A_mas", "tipo": "continua"})
    e.poner_accion(e2, {"variable": "c", "tipo": "activacion", "valor": "c + 1"})
    acciones = [a["id"] for a in e.ed.model["actions"]]
    _encuadrar(ventana)
    return {"etapas": [e0, e1, e2, e3], "transiciones": [t1, t2, t3, t4, t5], "acciones": acciones}


# -- Capturas Capítulo 4: Contador --------------------------------------------------------------------
def _cap4_accion_memorizada(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    ids = _construir_cilindro_contador(w)
    a_sumar = ids["acciones"][-1]
    w.edicion.seleccionar([a_sumar])
    w._abrir_opciones()
    bombear()
    acc = w._props.accion
    return [
        (1, _punto_widget(w, acc.variable, "left", dx=-76, dy=0)),
        (2, _punto_widget(w, acc.prog.lienzo, "center", dx=0, dy=-16)),
        (3, _punto_widget(w, w.flot.principal.lupa, "top-left", dx=24, dy=24)),
    ]


def _cap4_comparacion(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    ids = _construir_cilindro_contador(w)
    t4 = ids["transiciones"][3]
    w.edicion.seleccionar([t4])
    w._abrir_opciones()
    bombear()
    prog = w._props.prog
    b_cmp = _buscar_boton_texto(prog.banda, "=")
    return [
        (1, _punto_widget(w, b_cmp, "top", dx=0, dy=-4) if b_cmp is not None else _punto_widget(w, prog.banda, "top")),
        (2, _punto_widget(w, prog.lienzo, "center", dx=0, dy=-20)),
        (3, _punto_widget(w, w.flot.principal.lupa, "top-left", dx=24, dy=24)),
    ]


def _cap4_simulacion_contador(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    ids = _construir_cilindro_contador(w)
    w._mostrar_panel("derecho", True)
    play(w)
    v_ids = _variables_por_nombre(w)
    paso(w, "fijar", cambios={v_ids["marcha"]: True, v_ids["a0"]: True})
    paso(w, "fijar", cambios={v_ids["marcha"]: False, v_ids["a0"]: False, v_ids["a1"]: True})
    paso(w, "avanzar", us=int(3.1 * SEGUNDO))
    paso(w, "fijar", cambios={v_ids["a1"]: False, v_ids["a0"]: True})
    paso(w, "fijar", cambios={v_ids["a0"]: False, v_ids["a1"]: True})
    paso(w, "avanzar", us=int(0.8 * SEGUNDO))
    _encuadrar(w)
    return [
        (1, _posicion_elemento(w, ids["etapas"][2], dx=-44, dy=0)),
        (2, _posicion_elemento(w, ids["transiciones"][3], dx=-64, dy=-22)),
        (3, _punto_widget(w, w.t_vars, "top-left", dx=-10, dy=24)),
    ]


# -- Capturas Capítulo 5: Jerarquías y forzado --------------------------------------------------------
def _cap5_forzado(c: Contexto, ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    w.abrir_ruta(ejemplos["forzado"])
    w.a_ver_dependencias.setChecked(True)
    _encuadrar(w)
    fuerza = w.edicion.ed.model["forces"][0]
    parcial = fuerza["targetPartialRef"]
    etapa_parcial = next(s["id"] for s in w.edicion.ed.model["steps"] if s["partialRef"] == parcial)
    w.edicion.seleccionar([fuerza["id"]])
    w._abrir_opciones()
    bombear()
    w.flot.principal.move(28, 540)
    bombear()
    return [
        (1, _posicion_elemento(w, etapa_parcial, dx=-54, dy=-48)),
        (2, _posicion_elemento(w, fuerza["sourceStepRef"], dx=68, dy=0)),
        (3, _punto_widget(w, w.flot.principal, "top-left", dx=240, dy=22)),
    ]


# -- Capturas Capítulo 6: Encapsulación ---------------------------------------------------------------
def _cap6_encapsulacion(c: Contexto, ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    w.abrir_ruta(ejemplos["aula_encapsulada"])
    _encuadrar(w)
    m = w.edicion.ed.model
    enc = m["hierarchy"]["enclosures"][0]
    etapa_enc = enc["ownerStepRef"]
    etapa_act = enc["activationRefs"][0]
    return [
        (1, _posicion_elemento(w, etapa_enc, dx=-44, dy=0)),
        (2, _posicion_elemento(w, etapa_act, dx=110, dy=-50)),
        (3, _posicion_elemento(w, etapa_act, dx=-44, dy=0)),
    ]


def _cap6_macroetapa(c: Contexto, ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    w.abrir_ruta(ejemplos["aula_macro"])
    _encuadrar(w)
    m = w.edicion.ed.model
    macro = m["hierarchy"]["macros"][0]
    exp = m["hierarchy"]["expansions"][0]
    entrada = exp["entryRef"]
    return [
        (1, _posicion_elemento(w, macro["id"], dx=-48, dy=0)),
        (2, _posicion_elemento(w, entrada, dx=-48, dy=0)),
    ]


# -- Capturas Capítulo 7: Simular y conectar ----------------------------------------------------------
def _cap7_consola_traza(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    _construir_cilindro_temporizado(w)
    w._mostrar_panel("derecho", True)
    play(w)
    w.a_inferior.trigger()
    v_ids = _variables_por_nombre(w)
    paso(w, "fijar", cambios={v_ids["marcha"]: True, v_ids["a0"]: True})
    paso(w, "fijar", cambios={v_ids["marcha"]: False, v_ids["a0"]: False, v_ids["a1"]: True})
    paso(w, "avanzar", us=int(1.5 * SEGUNDO))
    _encuadrar(w)
    return [
        (1, _punto_widget(w, w.cont_rejilla, "top-left", dx=-10, dy=18)),
        (2, _punto_widget(w, w.t_vars, "top-left", dx=-10, dy=18)),
        (3, _punto_widget(w, w._plegables["inferior"], "top-left", dx=82, dy=16)),
    ]


def _senales_ejemplo_guia() -> list[dict[str, Any]]:
    from tests.servidor_directo_falso import senal
    ruta = RAIZ / "artifacts" / "v2_cierre" / "referencias_3dic" / "Ejemplo guia.grafnet"
    with zipfile.ZipFile(ruta) as zf:
        nombre = next(n for n in zf.namelist() if n.startswith("conexion-directa-"))
        datos = json.loads(zf.read(nombre).decode("utf-8"))
    return [
        senal(u["id"], u["nombre"], u["tipo"], "Input" if u["papel"] == "input" else "Output")
        for u in datos["uniones"]
    ]


def _bombear_hasta(condicion: Callable[[], bool], pasos_max: int = 120) -> None:
    for _ in range(pasos_max):
        bombear()
        sleep(0.02)
        if condicion():
            return


def _preparar_directa(w: QWidget, servidor: Any) -> Any:
    w.mostrar_es()
    directo = w.panel_es.directa
    idx = directo.selector.findData("directo")
    directo.selector.setCurrentIndex(idx)
    directo.host.setText("127.0.0.1")
    directo.puerto.setValue(servidor.puerto)
    directo.aplicar()
    bombear()
    directo.abrir_traer()
    _bombear_hasta(lambda: directo.dialogo_traer is not None and directo.dialogo_traer.b_traer.isEnabled())
    return directo


def _cap7_directa_traer(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    from tests.servidor_directo_falso import ServidorDirecto
    w = c.w
    servidor = ServidorDirecto(_senales_ejemplo_guia())
    c._servidor_guia = servidor
    directo = _preparar_directa(w, servidor)
    dlg = directo.dialogo_traer
    return [
        (1, _punto_widget(w, directo.selector, "bottom-left", dx=30, dy=10)),
        (2, _punto_widget(w, directo.b_traer, "top", dx=0, dy=-8)),
        (3, _punto_widget(w, dlg.b_traer, "top-left", dx=-10, dy=-10)),
    ]


def _aceptar_traer(w: QWidget, directo: Any) -> None:
    directo.dialogo_traer.b_traer.click()
    _bombear_hasta(lambda: directo.dialogo_traer is None)
    for dlg in (directo.dialogo_resumen, directo.dialogo_arreglar):
        if dlg is not None and dlg.isVisible():
            dlg.accept()
            bombear()
    if w.panel_es.estado._estado != "conectado":
        w._conectar_modbus()
    _bombear_hasta(lambda: w.panel_es.estado._estado == "conectado")


def _cap7_directa_conectada(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    from tests.servidor_directo_falso import ServidorDirecto
    w = c.w
    servidor = ServidorDirecto(_senales_ejemplo_guia())
    c._servidor_guia = servidor
    directo = _preparar_directa(w, servidor)
    _aceptar_traer(w, directo)
    return [
        (1, _punto_widget(w, w.panel_es.estado, "left", dx=-10, dy=0)),
        (2, _punto_widget(w, directo.dibujo, "center", dx=-10, dy=-120)),
    ]


def _cap7_directa_variables_formula(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    from tests.servidor_directo_falso import ServidorDirecto
    w = c.w
    servidor = ServidorDirecto(_senales_ejemplo_guia())
    c._servidor_guia = servidor
    directo = _preparar_directa(w, servidor)
    _aceptar_traer(w, directo)
    w._mostrar_pagina(False)
    w._mostrar_panel("derecho", True)
    e0 = w.edicion.poner_etapa(QPointF(SX + 120, 80), True)
    t1 = w.edicion.poner_transicion(QPointF(SX + 120, 165))
    w.edicion.conectar(e0, t1)
    _encuadrar(w)
    w.edicion.seleccionar([t1])
    w._abrir_opciones()
    bombear()
    return [
        (1, _punto_widget(w, w._plegables["derecho"], "top-left", dx=-12, dy=24)),
        (2, _punto_widget(w, w._props.prog._col_catalogo, "top-left", dx=18, dy=18)),
    ]


def _cap7_modbus(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[int, QPoint]]:
    w = c.w
    _construir_cilindro_simple(w)
    w.mostrar_es()
    idx = w.panel_es.directa.selector.findData("modbus")
    w.panel_es.directa.selector.setCurrentIndex(idx)
    bombear()
    es = w.panel_es
    return [
        (1, _punto_widget(w, es.lienzo, "top-left", dx=220, dy=28)),
        (2, _punto_widget(w, es.lienzo, "center", dx=0, dy=-20)),
        (3, _punto_widget(w, es.b_conectar, "bottom", dx=-40, dy=10)),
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
    4: (
        ("cap4_accion_memorizada.png", _cap4_accion_memorizada),
        ("cap4_comparacion.png", _cap4_comparacion),
        ("cap4_simulacion_contador.png", _cap4_simulacion_contador),
    ),
    5: (
        ("cap5_forzado.png", _cap5_forzado),
    ),
    6: (
        ("cap6_encapsulacion.png", _cap6_encapsulacion),
        ("cap6_macroetapa.png", _cap6_macroetapa),
    ),
    7: (
        ("cap7_consola_traza.png", _cap7_consola_traza),
        ("cap7_directa_traer.png", _cap7_directa_traer),
        ("cap7_directa_conectada.png", _cap7_directa_conectada),
        ("cap7_directa_variables_formula.png", _cap7_directa_variables_formula),
        ("cap7_modbus.png", _cap7_modbus),
    ),
}


def _recortar_qimage(imagen: QImage, recorte: QRect | None = None) -> QImage:
    if recorte is not None:
        r = recorte.intersected(QRect(0, 0, imagen.width(), imagen.height()))
        return imagen.copy(r)
    return imagen


def _lzw_gif(indices: bytes, min_code_size: int = 8) -> bytes:
    """Codificador LZW estándar para GIF89a."""
    clear = 1 << min_code_size
    eoi = clear + 1
    code_size = min_code_size + 1
    next_code = eoi + 1
    tabla: dict[bytes, int] = {bytes([i]): i for i in range(clear)}
    salida = bytearray()
    buf = 0
    bits = 0

    def emitir(codigo: int, nbits: int) -> None:
        nonlocal buf, bits
        buf |= codigo << bits
        bits += nbits
        while bits >= 8:
            salida.append(buf & 0xFF)
            buf >>= 8
            bits -= 8

    emitir(clear, code_size)
    prefijo = b""
    for b in indices:
        cand = prefijo + bytes((b,))
        if cand in tabla:
            prefijo = cand
        else:
            emitir(tabla[prefijo], code_size)
            if next_code < 4096:
                tabla[cand] = next_code
                next_code += 1
                if next_code > (1 << code_size) and code_size < 12:
                    code_size += 1
            else:
                emitir(clear, code_size)
                tabla = {bytes([i]): i for i in range(clear)}
                code_size = min_code_size + 1
                next_code = eoi + 1
            prefijo = bytes((b,))
    if prefijo:
        emitir(tabla[prefijo], code_size)
    emitir(eoi, code_size)
    if bits > 0:
        salida.append(buf & 0xFF)

    subbloques = bytearray([min_code_size])
    for i in range(0, len(salida), 255):
        trozo = salida[i : i + 255]
        subbloques.append(len(trozo))
        subbloques.extend(trozo)
    subbloques.append(0)
    return bytes(subbloques)


def _guardar_gif(ruta: Path, fotogramas: list[tuple[QImage, int]]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ancho = fotogramas[0][0].width()
    alto = fotogramas[0][0].height()
    datos = bytearray(b"GIF89a")
    datos.extend(struct.pack("<HHBBB", ancho, alto, 0x70, 0, 0))
    datos.extend(b"\x21\xFF\x0BNETSCAPE2.0\x03\x01\x00\x00\x00")
    for img, ms in fotogramas:
        indexada = img.convertToFormat(QImage.Format.Format_Indexed8)
        tabla_col = indexada.colorTable()
        paleta = bytearray(256 * 3)
        for i, argb in enumerate(tabla_col[:256]):
            c = QColor.fromRgba(argb)
            paleta[3 * i : 3 * i + 3] = bytes((c.red(), c.green(), c.blue()))
        delay_cs = max(1, ms // 10)
        datos.extend(b"\x21\xF9\x04\x04")
        datos.extend(struct.pack("<HBB", delay_cs, 0, 0))
        datos.extend(struct.pack("<BHHHHB", 0x2C, 0, 0, ancho, alto, 0x87))
        datos.extend(paleta)
        bpl = indexada.bytesPerLine()
        raw = bytes(indexada.constBits())
        if bpl == ancho:
            pix = raw[: ancho * alto]
        else:
            pix = b"".join(raw[y * bpl : y * bpl + ancho] for y in range(alto))
        datos.extend(_lzw_gif(pix, 8))
    datos.append(0x3B)
    ruta.write_bytes(bytes(datos))


def _anim_arrastrar_unir(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[QImage, int]]:
    w = c.w
    e = w.edicion
    e0 = e.poner_etapa(QPointF(SX + 160, 120), True)
    t1 = e.poner_transicion(QPointF(SX + 160, 290))
    _encuadrar(w)
    zona = QRect(380, 130, 560, 440)
    frames: list[tuple[QImage, int]] = []
    frames.append((_recortar_qimage(_componer_ventana(c), zona), 900))
    e1 = e.poner_etapa(QPointF(SX + 310, 380))
    bombear()
    frames.append((_recortar_qimage(_componer_ventana(c), zona), 700))
    e.ed.move(e1, SX + 160, 380)
    e.reconstruir()
    bombear()
    frames.append((_recortar_qimage(_componer_ventana(c), zona), 700))
    e.conectar(e0, t1)
    e.conectar(t1, e1)
    bombear()
    frames.append((_recortar_qimage(_componer_ventana(c), zona), 1300))
    return frames


def _anim_anadir_debajo(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[QImage, int]]:
    w = c.w
    e = w.edicion
    e0 = e.poner_etapa(QPointF(SX + 160, 100), True)
    _encuadrar(w)
    zona = QRect(380, 120, 540, 460)
    frames: list[tuple[QImage, int]] = []
    e.seleccionar([e0])
    bombear()
    frames.append((_recortar_qimage(_componer_ventana(c), zona), 900))
    w.a_debajo.trigger()
    bombear()
    frames.append((_recortar_qimage(_componer_ventana(c), zona), 1000))
    w.a_debajo.trigger()
    _encuadrar(w)
    frames.append((_recortar_qimage(_componer_ventana(c), zona), 1300))
    return frames


def _anim_receptividad(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[QImage, int]]:
    w = c.w
    e = w.edicion
    for nombre, papel in (("marcha", "input"), ("a0", "input")):
        e.nueva_variable(nombre, papel, None)
    e0 = e.poner_etapa(QPointF(SX + 120, 80), True)
    t1 = e.poner_transicion(QPointF(SX + 120, 165))
    e.conectar(e0, t1)
    _encuadrar(w)
    e.seleccionar([t1])
    w._abrir_opciones()
    bombear()
    rect = _rect_en_ventana(w, w.flot.principal).adjusted(-10, -10, 10, 10)
    frames: list[tuple[QImage, int]] = []
    frames.append((_recortar_qimage(_componer_ventana(c), rect), 900))
    e.poner_condicion(t1, "marcha")
    bombear()
    frames.append((_recortar_qimage(_componer_ventana(c), rect), 800))
    e.poner_condicion(t1, "marcha AND a0")
    bombear()
    frames.append((_recortar_qimage(_componer_ventana(c), rect), 1400))
    return frames


def _anim_simulacion(c: Contexto, _ejemplos: dict[str, Path]) -> list[tuple[QImage, int]]:
    w = c.w
    _construir_cilindro_temporizado(w)
    w._mostrar_panel("derecho", True)
    play(w)
    _encuadrar(w)
    zona = QRect(440, 130, 1140, 680)
    v_ids = _variables_por_nombre(w)
    frames: list[tuple[QImage, int]] = []
    frames.append((_recortar_qimage(_componer_ventana(c), zona), 900))
    paso(w, "fijar", cambios={v_ids["marcha"]: True, v_ids["a0"]: True})
    bombear()
    frames.append((_recortar_qimage(_componer_ventana(c), zona), 900))
    paso(w, "fijar", cambios={v_ids["marcha"]: False, v_ids["a0"]: False, v_ids["a1"]: True})
    bombear()
    frames.append((_recortar_qimage(_componer_ventana(c), zona), 700))
    for _ in range(3):
        paso(w, "avanzar", us=int(0.8 * SEGUNDO))
        bombear()
        frames.append((_recortar_qimage(_componer_ventana(c), zona), 700))
    w._act("avanzar", us=int(0.7 * SEGUNDO))
    bombear()
    frames.append((_recortar_qimage(_componer_ventana(c), zona), 1300))
    return frames


def _anim_forzado_dependencias(c: Contexto, ejemplos: dict[str, Path]) -> list[tuple[QImage, int]]:
    w = c.w
    w.abrir_ruta(ejemplos["forzado"])
    _encuadrar(w)
    zona = QRect(120, 60, 1440, 740)
    frames: list[tuple[QImage, int]] = []
    frames.append((_recortar_qimage(_componer_ventana(c), zona), 1000))
    w.a_ver_dependencias.setChecked(True)
    bombear()
    frames.append((_recortar_qimage(_componer_ventana(c), zona), 1400))
    return frames


ANIMACIONES: tuple[tuple[str, Callable[[Contexto, dict[str, Path]], list[tuple[QImage, int]]]], ...] = (
    ("anim_arrastrar_unir.gif", _anim_arrastrar_unir),
    ("anim_anadir_debajo.gif", _anim_anadir_debajo),
    ("anim_receptividad.gif", _anim_receptividad),
    ("anim_simulacion.gif", _anim_simulacion),
    ("anim_forzado_dependencias.gif", _anim_forzado_dependencias),
)


def generar(capitulos: list[int] | None = None, salida: Path = SALIDA_DEFECTO, incluir_animaciones: bool = True) -> list[Path]:
    """Genera las capturas PNG de los capítulos indicados (o todos los definidos) y los GIFs en `salida`."""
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
                        srv = getattr(contexto, "_servidor_guia", None)
                        if srv is not None:
                            srv.cerrar()
                        contexto.cerrar()
            if incluir_animaciones and not capitulos:
                for nombre_gif, preparar_gif in ANIMACIONES:
                    contexto = Contexto(*TAMANO)
                    try:
                        contexto.mostrar()
                        fotogramas = preparar_gif(contexto, ejemplos)
                        destino = salida / nombre_gif
                        _guardar_gif(destino, fotogramas)
                        generadas.append(destino)
                    finally:
                        contexto.cerrar()
            app.processEvents()
    return generadas


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Genera capturas anotadas para la guía de GRAFCET Connect.")
    parser.add_argument("--capitulo", type=int, action="append", help="Capítulo a generar (repetible).")
    parser.add_argument("--salida", type=Path, default=SALIDA_DEFECTO, help="Carpeta de salida para los PNG.")
    parser.add_argument("--sin-animaciones", action="store_true", help="Omitir la generación de GIFs animados.")
    args = parser.parse_args(argv)
    rutas = generar(args.capitulo, args.salida, incluir_animaciones=not args.sin_animaciones)
    for ruta in rutas:
        print(f"{ruta.name}  {ruta.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
