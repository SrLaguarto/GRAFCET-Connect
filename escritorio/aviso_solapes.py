"""Aviso y marcas en rojo de los solapes detectados al abrir un archivo."""
from __future__ import annotations

from typing import Any

from PySide6.QtCore import QRectF

from .diagrama import _Pintor, medida_comentario
from .geometria.solapes import Solape, solapes_modelo


def solapes_edicion(edicion: Any) -> list[Solape]:
    """Solapes actuales del modelo editado, con las mismas medidas del lienzo."""
    acciones, uniones = edicion._geometria_acciones()
    dependencias = bool(edicion.diagrama.dependencias) if edicion.diagrama is not None else False
    return solapes_modelo(
        edicion.M,
        medir=_Pintor.ancho,
        medir_comentario=medida_comentario,
        ascenso=_Pintor.ascenso,
        acciones=acciones,
        uniones=uniones,
        dependencias=dependencias,
        alto_barra=edicion._alto_minimo_barra,
    )


def texto_aviso_solapes(solapes: list[Solape]) -> str:
    piezas = {(p.tipo, p.id) for s in solapes for p in (s.a, s.b)}
    n = len(piezas)
    return f"{n} elementos se tapan: se marcan en rojo; muévelos para separarlos"


def cajas_solapes(solapes: list[Solape]) -> list[QRectF]:
    unicas = dict.fromkeys(r for s in solapes for r in s.cajas)
    return [QRectF(*r) for r in unicas]


class ControlSolapes:
    """Mantiene las marcas rojas de los solapes presentes al abrir hasta que dejan de taparse."""

    def __init__(self) -> None:
        self.activo = False
        self.clave_historial: tuple[Any, int, int] | None = None
        self.cajas: list[QRectF] = []

    @staticmethod
    def _clave(ed: Any) -> tuple[Any, int, int]:
        return (ed.undo_stack[-1] if ed.undo_stack else None, len(ed.undo_stack), len(ed.redo_stack))

    def iniciar(self, edicion: Any) -> str:
        solapes = solapes_edicion(edicion)
        if not solapes:
            self.limpiar()
            return ""
        self.activo = True
        self.clave_historial = self._clave(edicion.ed)
        self.cajas = cajas_solapes(solapes)
        return texto_aviso_solapes(solapes)

    def actualizar(self, edicion: Any) -> None:
        if not self.activo or edicion.arrastre:
            return
        clave = self._clave(edicion.ed)
        if clave == self.clave_historial:
            return
        solapes = solapes_edicion(edicion)
        if not solapes:
            self.limpiar()
            return
        self.clave_historial = clave
        self.cajas = cajas_solapes(solapes)

    def limpiar(self) -> None:
        self.activo = False
        self.clave_historial = None
        self.cajas = []
