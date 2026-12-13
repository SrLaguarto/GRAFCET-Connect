"""Geometría de la línea horizontal de corte sobre una capa de Planos."""
from bisect import bisect_left, bisect_right
from collections import Counter

from PySide6.QtWidgets import QGraphicsPathItem

from .diagrama import DATO_ELEMENTOS, Z_LINK, cajas_parciales, enlaces
from .geometria.base import posiciones
from .geometria.indice_filas import IndiceFilas

AVISO_ENLACE = "Por aquí se cortaría el enlace de una etapa a su transición"
AVISO_ELEGIR = "Acerca la línea al enlace de una transición a una etapa"
AVISO_DIBUJO = "Por aquí se cortaría un símbolo, texto o divergencia"
AVISO_RECORRIDO = "Por aquí se cortaría un enlace que no puede continuar en otra hoja"
MARGEN_TRAZO = 0.8


class GeometriaCorte:
    """Indexa el dibujo una vez y consulta solo lo que toca la horizontal."""

    def __init__(self, capa):
        modelo = capa.modelo
        self.pos = posiciones(modelo)
        cajas = cajas_parciales(modelo, self.pos)
        self.alturas = _alturas_refs(modelo, self.pos, cajas)
        self.enlaces = enlaces(modelo)
        self.obstaculos = IndiceFilas()
        self.tramos = IndiceFilas()
        bordes = set()
        self._indexar_obstaculos(capa, cajas, bordes)
        self._indexar_enlaces(bordes)
        self.bordes = sorted(bordes)

    @staticmethod
    def _agregar(indice, bordes, arriba, abajo, valor):
        indice.agregar(arriba, abajo, valor)
        bordes.update((arriba, abajo))

    def _indexar_obstaculos(self, capa, cajas, bordes):
        for parte in capa.modelo.get("partials", []):
            caja = cajas.get(parte["id"])
            if caja is not None and parte["kind"] != "expansion":
                tipo = "el recinto" if parte["kind"] == "enclosure" else "el grafcet parcial"
                nombre = parte.get("label") or parte["id"]
                aviso = f"Por aquí se cortaría {tipo} «{nombre}»: el marco debe quedar entero"
                self._agregar(self.obstaculos, bordes, caja["y0"], caja["y1"], aviso)

        # Los recorridos se consultan tramo a tramo. El resto son símbolos, textos y terminales visibles.
        extremos = {(l["sid"], l["tid"]) for l in self.enlaces}
        for item in capa.escena.items():
            es_enlace = (
                isinstance(item, QGraphicsPathItem) and Z_LINK <= item.zValue() <= Z_LINK + 0.1
                and tuple(item.data(DATO_ELEMENTOS) or ()) in extremos
            )
            if item.isVisible() and not es_enlace:
                caja = item.sceneBoundingRect()
                if not caja.isEmpty():
                    self._agregar(self.obstaculos, bordes, caja.top(), caja.bottom(), AVISO_DIBUJO)

    def _indexar_enlaces(self, bordes):
        for i, enlace in enumerate(self.enlaces):
            ys = [y for _, y in enlace["pts"]]
            nodos = [self.pos[ref][1] for ref in (enlace["sid"], enlace["tid"]) if ref in self.pos]
            if enlace["rol"] == "pre":
                alturas = ys + nodos
                self._agregar(self.obstaculos, bordes, min(alturas), max(alturas), AVISO_ENLACE)
            for a, b in zip(ys, ys[1:]):
                if a == b:
                    aviso = AVISO_ENLACE if enlace["rol"] == "pre" else AVISO_DIBUJO
                    self._agregar(self.obstaculos, bordes, a - MARGEN_TRAZO, a + MARGEN_TRAZO, aviso)
                else:
                    self._agregar(self.tramos, bordes, min(a, b), max(a, b), i)
            bordes.update(nodos)

    def _estado(self, y):
        avisos = self.obstaculos.buscar(y - 1e-6, y + 1e-6)
        primero = min(avisos, default=None)
        if primero is not None:
            return None, primero[1]

        cruces = Counter(i for _, i in self.tramos.buscar(y, y))
        destino = None
        for i in sorted(cruces):
            enlace = self.enlaces[i]
            if enlace["rol"] != "post":
                return None, AVISO_RECORRIDO
            sid, tid = enlace["sid"], enlace["tid"]
            a, b = self.pos[tid][1], self.pos[sid][1]
            if cruces[i] != 1 or (a < y) == (b < y):
                return None, AVISO_RECORRIDO
            if a < b and destino is None:
                destino = sid
        return destino, "" if destino is not None else AVISO_ELEGIR

    def linea(self, y, tolerancia):
        destino, aviso = self._estado(y)
        if destino is not None:
            # Fija la línea en el centro del tramo libre si está cerca. En tramos largos puede deslizarse.
            indice = bisect_right(self.bordes, y)
            centro = (self.bordes[indice - 1] + self.bordes[indice]) / 2
            if abs(centro - y) <= tolerancia:
                y = centro
        elif aviso == AVISO_ELEGIR:
            y, destino, aviso = self._enganchar(y, tolerancia)
        return y, destino, aviso

    def _enganchar(self, y, tolerancia):
        inicio = max(0, bisect_left(self.bordes, y - tolerancia) - 1)
        fin = bisect_right(self.bordes, y + tolerancia)
        candidatos = []
        for i in range(inicio, min(fin, len(self.bordes) - 1)):
            a, b = self.bordes[i], self.bordes[i + 1]
            margen = min((b - a) / 2, MARGEN_TRAZO)
            altura = max(a + margen, min(y, b - margen))
            distancia = abs(altura - y)
            if distancia <= tolerancia:
                candidatos.append((distancia, altura))
        for _, altura in sorted(candidatos):
            destino, _ = self._estado(altura)
            if destino is not None:
                return altura, destino, ""
        return y, None, AVISO_ELEGIR

    def partir_refs(self, refs, y):
        arriba, abajo = [], []
        for ref in refs:
            (abajo if self.alturas.get(ref, float("-inf")) >= y else arriba).append(ref)
        return arriba, abajo


def _alturas_refs(modelo, pos, cajas):
    alturas = {ref: punto[1] for ref, punto in pos.items()}
    for clave in ("bars", "annotations", "draftActions", "drafts", "partials"):
        for n in modelo.get(clave, []):
            altura = n.get("y")
            if n["id"] in cajas:
                altura = cajas[n["id"]]["y0"]
            elif n.get("etapa") in alturas:
                altura = alturas[n["etapa"]]
            elif n.get("from") in alturas and altura is None:
                altura = alturas[n["from"]]
            if altura is not None:
                alturas[n["id"]] = altura
    for etapa in modelo["steps"]:
        for accion in etapa.get("actions", []):
            alturas[accion["id"]] = alturas[etapa["id"]]
    return alturas
