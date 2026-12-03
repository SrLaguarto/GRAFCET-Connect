"""Índice de intervalos verticales para las búsquedas de solapes."""
from collections import defaultdict
from collections.abc import Iterator
from math import floor


class IndiceFilas[T]:
    """Devuelve candidatos cercanos en altura, con sus índices de inserción."""

    def __init__(self) -> None:
        self._filas: dict[int, list[int]] = defaultdict(list)
        self._largos: list[int] = []
        self._entradas: list[tuple[float, float, T]] = []

    @staticmethod
    def _rango(arriba: float, abajo: float) -> range:
        return range(floor(arriba / 128), floor(abajo / 128) + 1)

    def agregar(self, arriba: float, abajo: float, valor: T) -> None:
        indice = len(self._entradas)
        self._entradas.append((arriba, abajo, valor))
        filas = self._rango(arriba, abajo)
        if len(filas) > 32:
            self._largos.append(indice)
        else:
            for fila in filas:
                self._filas[fila].append(indice)

    def buscar(self, arriba: float, abajo: float) -> Iterator[tuple[int, T]]:
        filas = self._rango(arriba, abajo)
        if len(filas) > 32:
            candidatos = range(len(self._entradas))
        elif len(filas) == 1 and not self._largos:
            candidatos = self._filas.get(filas.start, ())
        else:
            indices = set(self._largos)
            for fila in filas:
                indices.update(self._filas.get(fila, ()))
            candidatos = indices
        for i in candidatos:
            a, b, valor = self._entradas[i]
            if a < abajo and b > arriba:
                yield i, valor
