"""Geometría y descriptores reutilizables entre fotogramas de Play."""
from typing import Any, Callable

from .descriptores import Clave, Descriptor, Grabadora


class PinturaSimulacion:
    def __init__(self) -> None:
        self._modelo: dict[str, Any] | None = None
        self._revision: object = None
        self._fijos: dict[object, Any] = {}
        self._grupos: dict[Clave, tuple[object, tuple[Descriptor, ...], tuple[tuple[Clave, Descriptor], ...]]] = {}

    def preparar(self, modelo: dict[str, Any], revision: object) -> None:
        if modelo is not self._modelo or revision is not self._revision:
            self._modelo, self._revision = modelo, revision
            self._fijos.clear()
            self._grupos.clear()

    def fijo[T](self, clave: object, calcular: Callable[[], T]) -> T:
        if clave not in self._fijos:
            self._fijos[clave] = calcular()
        return self._fijos[clave]

    def recuperar(self, g: Grabadora, firma: object) -> bool:
        anterior = self._grupos.get(g.actual)
        if anterior is None or anterior[0] != firma:
            return False
        g.objetos[g.actual].extend(anterior[1])
        g.secuencia.extend(anterior[2])
        return True

    def guardar(self, g: Grabadora, firma: object) -> None:
        descriptores = tuple(g.objetos[g.actual])
        self._grupos[g.actual] = (firma, descriptores, tuple((g.actual, d) for d in descriptores))


def referencias(*textos: list[dict[str, Any]] | None) -> frozenset[str]:
    """Referencias que cambian el color del texto o de sus barras de negación."""
    return frozenset(
        k for segs in textos for s in segs or () for tramo in (s, *s.get("neg", ())) for k in tramo.get("eval", ())
    )
