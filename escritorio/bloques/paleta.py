"""Catálogo de bloques (`PaletaBloques`) para variables, etapas y variables numéricas."""
from __future__ import annotations

import copy
import re
from typing import Any, Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter

from .arbol import PAPEL, nuevo, obtener, var
from .dibujo import GAP, _Caja
from .superficie import _Superficie


class PaletaBloques(_Superficie):
    """El catálogo izquierdo: filas planas limpias (.var-row) que se pulsan para insertar o se arrastran al carril."""
    margen: int = 6

    def __init__(self, fuente: Callable[[], tuple[dict[str, tuple[str, str]], list[str]]], grupo: str = "",
                 columna: bool = False, valor: bool = False) -> None:
        super().__init__(fuente, grupo)
        self.motor.botones = False
        self.motor.fijo = True
        self.valor = valor
        self.clave = "vnum" if valor else "entrada"
        self.columna = columna
        self.una_fila = False
        self._filtro_texto = ""
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cargar(self.clave)

    def _fondo(self, p: QPainter) -> None:
        p.fillRect(self.rect(), QColor("#ffffff"))

    def mouseMoveEvent(self, event: Any) -> None:  # noqa: N802
        super().mouseMoveEvent(event)
        b = self._bloque_en(event.position())
        if b != self.motor.hover_ruta:
            self.motor.hover_ruta = b
            self.update()

    def leaveEvent(self, event: Any) -> None:  # noqa: N802
        super().leaveEvent(event)
        if self.motor.hover_ruta is not None:
            self.motor.hover_ruta = None
            self.update()

    def filtrar_texto(self, texto: str) -> None:
        """Filtra la paleta numérica por texto (para el cuadro «Filtrar numéricas…»)."""
        self._filtro_texto = texto.strip().casefold()
        self.cargar(self.clave)

    def _maqueta(self, ancho: float) -> tuple[list[tuple[_Caja, float, float]], float]:
        margen = 6.0
        x, y, lh, out = margen, margen, 0.0, []
        for i, n in enumerate(self._raices):
            w_caja = (ancho - 2 * margen) if self.columna else min(self.motor.natural(n, (i,)), ancho - 2 * margen)
            c = self.motor.caja(n, (i,), w_caja)
            if x > margen and (self.columna or (not self.una_fila and x + c.w > ancho - margen)):
                x, y, lh = margen, y + lh + (2 if self.columna else GAP * 2), 0.0
            out.append((c, x, y))
            x += c.w + GAP * 2
            lh = max(lh, c.h)
        return out, y + lh + margen

    @staticmethod
    def _orden(nombre: str) -> list[Any]:
        """Orden natural y sin distinguir mayúsculas: I2 antes que I10; las etapas, por su número."""
        return [(0, int(x), "") if x.isdigit() else (1, 0, x.lower()) for x in re.split(r"(\d+)", nombre) if x]

    def cargar(self, clave: str) -> None:
        """Pone las filas del catálogo (entradas, salidas, memorias, etapas o variables numéricas)."""
        self.clave = clave
        self.motor.reiniciar()
        v, etapas = self.motor.vars, list(dict.fromkeys(self.motor.etapas))
        if clave == "vnum":
            numericas = sorted((nom for nom, (_, t) in v.items() if t != "bool"), key=self._orden)
            if self._filtro_texto:
                numericas = [nom for nom in numericas if self._filtro_texto in nom.casefold()]
            nodos = [nuevo("vnum", n=nom) for nom in numericas] or ([nuevo("vnum", n=None)] if not self._filtro_texto else [])
        elif clave in PAPEL:
            validas = sorted((nom for nom, (r, t) in v.items() if r == PAPEL[clave] and t == "bool"), key=self._orden)
            nodos = [var(nom, PAPEL[clave]) for nom in validas] or [var(None, PAPEL[clave])]
        else:
            por_numero = lambda x: (0, int(x[1:]), "") if re.fullmatch(r"X\d+", x) else (1, 0, x.lower())  # noqa: E731
            nodos = [nuevo("etapa", n=x) for x in sorted(etapas, key=por_numero)] or [nuevo("etapa", n=None)]
        self._raices = nodos
        self.invalidar()

    def _pulsado_bloque(self, ruta: tuple) -> None:
        i, r = self._partir(ruta)
        nodo = obtener(self._raices[i], r)
        if nodo is not None and (nodo.get("n") or nodo["k"] not in ("var", "etapa", "vnum")):
            self.elegido.emit(copy.deepcopy(nodo))

    def bloques(self) -> list[dict[str, Any]]:
        return copy.deepcopy([n for n in self._raices if n is not None])
