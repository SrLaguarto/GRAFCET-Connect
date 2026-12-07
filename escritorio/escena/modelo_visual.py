"""Modelo visual: todo lo que se dibuja, como descriptores agrupados por elemento (V2-E3)."""
from dataclasses import dataclass, field
from typing import Any

from ..geometria.comentarios import ComentariosSimulacion
from .descriptores import Clave, Descriptor, Grabadora
from .edicion import PinturaEdicion
from .simulacion import PinturaSimulacion


@dataclass
class ModeloVisual:
    objetos: dict[Clave, tuple[Descriptor, ...]]          # un objeto por elemento: clave -> sus descriptores, en orden
    orden: tuple[Clave, ...]                              # las claves en el orden de dibujo (el de su primer descriptor)
    _secuencia: tuple[tuple[Clave, Descriptor], ...] | None = None
    cajas: list[dict[str, Any]] = field(default_factory=list)      # dónde ha quedado cada acción
    uniones: list[dict[str, Any]] = field(default_factory=list)    # los trazos de cada etapa a sus acciones
    ordenes: list[dict[str, Any]] = field(default_factory=list)    # el rectángulo de cada orden de forzado

    @property
    def secuencia(self) -> tuple[tuple[Clave, Descriptor], ...]:
        if self._secuencia is None:
            self._secuencia = tuple((c, d) for c in self.orden for d in self.objetos[c])
        return self._secuencia

    def __eq__(self, otro: object) -> bool:
        return (isinstance(otro, ModeloVisual) and self.secuencia == otro.secuencia and self.cajas == otro.cajas
                and self.uniones == otro.uniones and self.ordenes == otro.ordenes)


def desde(g: Grabadora, cajas: list[dict[str, Any]], uniones: list[dict[str, Any]],
          ordenes: list[dict[str, Any]]) -> ModeloVisual:
    orden = tuple(g._orden)
    tuplas = g.tuplas
    raw = g.objetos
    objetos = {c: tuplas[c] if c in tuplas else tuple(raw[c]) for c in orden}
    return ModeloVisual(objetos, orden, None, cajas, uniones, ordenes)


def construir(M: dict[str, Any], S: dict[str, Any], sel: set[str] | None = None, marcados: set[str] | None = None,
              naranja: set[str] | None = None, dependencias: bool = False, *,
              comentarios: ComentariosSimulacion | None = None,
              pintura: PinturaSimulacion | None = None,
              pintura_edicion: PinturaEdicion | None = None) -> ModeloVisual:
    """El modelo visual de `M` con el estado `S`: el mismo recorrido que `diagrama.dibujar`, anotado en vez de pintado."""
    from .. import diagrama as dg
    g, uniones, ordenes = Grabadora(dg.servicios()), [], []
    if comentarios is None:
        pintura = None
    cajas = dg._recorrer(g, M, S, sel, marcados, naranja, uniones, ordenes, dependencias,
                         comentarios=comentarios, pintura=pintura, pintura_edicion=pintura_edicion)
    return desde(g, cajas, uniones, ordenes)
