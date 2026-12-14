"""Modo Recortar GRAFCET y transacción de reparto de capas entre dos hojas."""
import copy
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QCursor, QPainterPath, QPen

from . import estilo
from .diagrama import DATO_ELEMENTOS, DATO_PARCIAL
from .laminas import CapaHoja
from .planos_colocacion import posicion_inicial
from .planos_geometria_corte import AVISO_ELEGIR, GeometriaCorte

AVISO_SOLTAR = "Suelta el clic para cortar por las líneas resaltadas (Esc cancela)"
AVISO_NADA = "No hay nada que recortar en ese recorrido"


@dataclass(frozen=True)
class PropuestaCorte:
    indice: int
    altura: float | None
    etapa: str | None
    aviso: str
    arriba: list[str]
    abajo: list[str]
    enlaces_mm: list[list[QPointF]]
    corte_linea: tuple[QPointF, QPointF] | None
    zona_abajo_mm: QRectF | None


class CortePlanos:
    def __init__(self, pagina):
        self.pagina = pagina
        self.indice = None
        self.documento = None
        self.geometrias = {}
        self.recorrido = []
        self.propuesta = None
        self.arrastrando = False
        self._cancelado_arrastre = False
        lado = 32
        punta = (round(v * lado / 24) for v in estilo.PUNTA_CUTER)
        self.cursor = QCursor(estilo.icono("cuter", "black", tam=lado).pixmap(lado, lado), *punta)

    def activar(self, indice=None):
        self.indice = indice
        self.pagina.a_cortar_grafcet.setChecked(True)

    def actualizar_cursor(self, vista):
        if self.pagina.a_cortar_grafcet.isChecked():
            vista.setCursor(self.cursor)
        else:
            vista.unsetCursor()

    def al_alternar(self, activo):
        p = self.pagina
        if not activo:
            self.indice = None
            self.documento = None
            self.geometrias.clear()
            self.recorrido.clear()
            self.propuesta = None
            self.arrastrando = False
            self._cancelado_arrastre = False
        if p.editor is None:
            return
        vista = p.editor.vista
        vista.setMouseTracking(False)
        self.actualizar_cursor(vista)
        barra = p.ventana.statusBar()
        if activo:
            vista.setFocus()
            barra.showMessage(AVISO_ELEGIR)
        else:
            vista.update()
            barra.clearMessage()
            p.actualizar_aviso_desborde()

    def cancelar(self):
        self.pagina.a_cortar_grafcet.setChecked(False)

    def evento(self, vista, event):
        tipo = event.type()
        if tipo == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Escape:
            return self._manejar_escape(vista)
        if tipo == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            if self.pagina.pan is None:
                return self._iniciar_arrastre(vista, event.position())
        if tipo == QEvent.Type.MouseMove and self.pagina.pan is None:
            if self.arrastrando:
                self._mover_arrastre(vista, event.position())
            return True
        if tipo == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
            return self._soltar_arrastre(vista, event.position())
        return False

    def _manejar_escape(self, vista):
        if self.arrastrando:
            self.arrastrando = False
            self._cancelado_arrastre = True
            self.recorrido.clear()
            self.propuesta = None
            vista.update()
            self.pagina.ventana.statusBar().showMessage(AVISO_ELEGIR)
            return True
        self.cancelar()
        return True

    def _iniciar_arrastre(self, vista, pantalla):
        vista.setFocus()
        self.arrastrando = True
        self._cancelado_arrastre = False
        self.documento = vista.documento
        self.recorrido = [vista.punto_hoja(pantalla)]
        self.propuesta = None
        vista.update()
        return True

    def _mover_arrastre(self, vista, pantalla):
        punto = vista.punto_hoja(pantalla)
        if not self.recorrido or self.recorrido[-1] != punto:
            self.recorrido.append(punto)
        self.propuesta = self._calcular_corte(vista)
        if self.propuesta is not None and self.propuesta.altura is not None:
            mensaje = AVISO_SOLTAR
        elif self.propuesta is not None and self.propuesta.aviso:
            mensaje = self.propuesta.aviso
        else:
            mensaje = AVISO_ELEGIR
        barra = self.pagina.ventana.statusBar()
        if barra.currentMessage() != mensaje:
            barra.showMessage(mensaje)
        vista.update()

    def _soltar_arrastre(self, vista, pantalla):
        if self._cancelado_arrastre:
            self._cancelado_arrastre = False
            return True
        if not self.arrastrando:
            return False
        self.arrastrando = False
        punto = vista.punto_hoja(pantalla)
        if not self.recorrido or self.recorrido[-1] != punto:
            self.recorrido.append(punto)
        propuesta = self._calcular_corte(vista)
        self.recorrido.clear()
        self.propuesta = None
        vista.update()
        if propuesta is not None and propuesta.altura is not None:
            try:
                self.cortar(propuesta)
            except ValueError as exc:
                self.pagina.ventana.statusBar().showMessage(str(exc))
            else:
                self.cancelar()
        else:
            mensaje = propuesta.aviso if propuesta is not None and propuesta.aviso else AVISO_NADA
            self.pagina.ventana.statusBar().showMessage(mensaje)
        return True

    def _calcular_corte(self, vista):
        documento = vista.documento
        if documento is not self.documento:
            self.documento = documento
            self.geometrias.clear()
        if documento is None or len(self.recorrido) < 2:
            return None
        xs = [p.x() for p in self.recorrido]
        ys = [p.y() for p in self.recorrido]
        caja_rec = QRectF(QPointF(min(xs), min(ys)), QPointF(max(xs), max(ys))).adjusted(-1.0, -1.0, 1.0, 1.0)
        capas = documento.capas
        indices = reversed(range(len(capas))) if self.indice is None else (self.indice,)
        primer_aviso = None
        for i in indices:
            if i >= len(capas):
                continue
            capa = capas[i]
            rect = capa.destino(0)
            if not rect.intersects(caja_rec):
                continue
            if i not in self.geometrias:
                self.geometrias[i] = GeometriaCorte(capa)
            geom = self.geometrias[i]
            pts_sc = [
                (
                    (pt.x() - rect.left()) / capa.factor + capa.limites.left(),
                    (pt.y() - rect.top()) / capa.factor + capa.limites.top(),
                )
                for pt in self.recorrido
            ]
            res = geom.evaluar_recorrido(pts_sc, self.pagina.graficos[i]["refs"])
            if res is None:
                continue
            if res.altura is None:
                if primer_aviso is None:
                    primer_aviso = PropuestaCorte(i, None, None, res.aviso, [], [], [], None, None)
                continue
            enlaces_mm = [
                [_a_mm(rect, capa, px, py) for px, py in pts]
                for pts in res.enlaces_cortados
            ]
            y_mm = rect.top() + (res.altura - capa.limites.top()) * capa.factor
            corte_linea = (QPointF(rect.left(), y_mm), QPointF(rect.right(), y_mm))
            zona_mm = _zona_abajo_mm(capa, rect, res.arriba, res.abajo, geom)
            return PropuestaCorte(
                i,
                res.altura,
                res.etapa,
                "",
                res.arriba,
                res.abajo,
                enlaces_mm,
                corte_linea,
                zona_mm,
            )
        return primer_aviso

    def pintar(self, pintor, escala):
        if not self.arrastrando or not self.recorrido:
            return
        if self.pagina.editor is None or self.documento is not self.pagina.editor.vista.documento:
            return
        prop = self.propuesta
        if prop is not None and prop.altura is not None:
            if prop.zona_abajo_mm is not None:
                relleno = QColor(estilo.ACENTO)
                relleno.setAlpha(24)
                pintor.save()
                pintor.setBrush(relleno)
                pintor.setPen(QPen(QColor(estilo.ACENTO_OSCURO), 1.3 / escala, Qt.PenStyle.DashLine))
                pintor.drawRect(prop.zona_abajo_mm)
                pintor.restore()
            if prop.corte_linea is not None:
                pintor.setPen(QPen(QColor(estilo.AVISO), 1.4 / escala, Qt.PenStyle.DashLine))
                pintor.drawLine(*prop.corte_linea)
            if prop.enlaces_mm:
                pen_enlace = QPen(
                    QColor(estilo.ERROR),
                    3.0 / escala,
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap,
                    Qt.PenJoinStyle.RoundJoin,
                )
                pintor.setPen(pen_enlace)
                for pts in prop.enlaces_mm:
                    _pintar_polilinea(pintor, pts)
        if len(self.recorrido) >= 2:
            color = estilo.ERROR if (prop is not None and prop.aviso) else estilo.ACENTO_OSCURO
            pen_trazo = QPen(
                QColor(color),
                1.6 / escala,
                Qt.PenStyle.DashLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )
            pintor.setPen(pen_trazo)
            _pintar_polilinea(pintor, self.recorrido)

    def cortar(self, propuesta):
        p = self.pagina
        i = propuesta.indice
        anterior = p.editor.documento.capas[i]
        arriba, abajo = propuesta.arriba, propuesta.abajo
        if not arriba or not abajo:
            raise ValueError(AVISO_NADA)
        p.aplicar()
        e = p.ventana.edicion
        ed = e.ed
        hojas = ed.sheet_links()
        indice = next(j for j, hoja in enumerate(hojas) if hoja["id"] == p.hoja_id)
        origen = hojas[indice]
        siguiente = hojas[indice + 1] if indice + 1 < len(hojas) else None
        cfg = origen["ajustes"] if siguiente is None else siguiente["ajustes"]
        nombre = p._nombre_nueva_hoja(hojas) if siguiente is None else siguiente["nombre"]
        graficos = copy.deepcopy(p.graficos)
        graficos[i]["refs"] = arriba
        otros = p.graficos_hoja(siguiente) if siguiente is not None else []
        destino = [*otros, {"refs": abajo, "porcentaje": 100.0, "offset_mm": [0.0, 0.0]}]
        self._colocar_partes(origen, cfg, anterior, graficos, destino, hojas, indice, i, propuesta.etapa)

        with ed.group("recortar GRAFCET entre hojas"):
            ident = ed.add_plan_page(None, cfg, nombre) if siguiente is None else siguiente["id"]
            ed.set_page_graphics(origen["id"], graficos)
            ed.set_page_graphics(ident, destino)
        p.graficos = graficos
        e.cambia()
        p.mostrar(origen["id"])
        p.elegir_grafico(i)

    def _colocar_partes(self, origen, cfg, anterior, graficos, destino, hojas, indice, i, etapa=None):
        p = self.pagina
        prospectivas = [p.graficos_hoja(h) for h in hojas]
        prospectivas[indice:indice + 2] = [graficos, destino]
        vinculos = p.vinculos_hojas(prospectivas)
        modelo = p.modelo_capa(graficos[i], vinculos[indice + 1, i])
        nueva = CapaHoja(modelo, {}, origen["ajustes"], graficos[i]["porcentaje"])
        delta = (nueva.limites.topLeft() - anterior.limites.topLeft()) * anterior.factor
        x, y = graficos[i]["offset_mm"]
        graficos[i]["offset_mm"] = [x + delta.x(), y + delta.y()]
        rect = nueva.destino(0).translated(*graficos[i]["offset_mm"])
        if rect.top() < nueva.contenido.top():
            rect.moveTop(nueva.contenido.top())  # Reserva sitio para la llegada de una vuelta.
        vecinas = [c.destino(0) for j, c in enumerate(p.editor.documento.capas) if j != i]
        rect = _ajustar_salida(nueva, rect, vecinas)
        graficos[i]["offset_mm"] = list((rect.topLeft() - nueva.contenido.topLeft()).toTuple())

        capas = []
        for j, g in enumerate(destino):
            modelo = p.modelo_capa(g, vinculos[indice + 2, j])
            capas.append(CapaHoja(modelo, {}, cfg, g["porcentaje"], g["offset_mm"]))
        destino[-1]["offset_mm"] = posicion_inicial(capas[-1], [c.destino(0) for c in capas[:-1]])
        if len(destino) == 1 and etapa is not None:  # La continuación sigue en la misma columna si la hoja está vacía.
            nueva = CapaHoja(capas[-1].modelo, {}, cfg, 100.0, destino[-1]["offset_mm"])
            x_arriba = _x_mm(anterior, etapa)
            x_abajo = _x_mm(nueva, etapa)
            if x_arriba is not None and x_abajo is not None:
                movida = destino[-1]["offset_mm"][0] + x_arriba - x_abajo
                prueba = CapaHoja(capas[-1].modelo, {}, cfg, 100.0, [movida, destino[-1]["offset_mm"][1]])
                if prueba.posicion_valida(prueba.destino(0)):
                    destino[-1]["offset_mm"][0] = movida


def _pintar_polilinea(pintor, pts):
    if len(pts) < 2:
        return
    trazo = QPainterPath(pts[0])
    for punto in pts[1:]:
        trazo.lineTo(punto)
    pintor.drawPath(trazo)


def _a_mm(rect, capa, x_sc, y_sc):
    return QPointF(
        rect.left() + (x_sc - capa.limites.left()) * capa.factor,
        rect.top() + (y_sc - capa.limites.top()) * capa.factor,
    )


def _zona_abajo_mm(capa, rect, arriba, abajo, geom):
    set_arriba = set(arriba)
    set_abajo = set(abajo)
    extremos_corte = {
        (l["sid"], l["tid"])
        for l in geom.enlaces
        if l["rol"] == "post"
        and ((l["tid"] in set_arriba and l["sid"] in set_abajo)
             or (l["tid"] in set_abajo and l["sid"] in set_arriba))
    }
    zona_sc = QRectF()
    for item in capa.escena.items():
        if not item.isVisible():
            continue
        elems = tuple(item.data(DATO_ELEMENTOS) or ())
        if not elems:
            if item.data(DATO_PARCIAL) in set_abajo:
                zona_sc = zona_sc.united(item.sceneBoundingRect())
            continue
        if elems in extremos_corte or elems[::-1] in extremos_corte:
            continue
        if any(e in set_abajo for e in elems) and not any(e in set_arriba for e in elems):
            zona_sc = zona_sc.united(item.sceneBoundingRect())
    if zona_sc.isEmpty():
        return None
    esquina = _a_mm(rect, capa, zona_sc.left(), zona_sc.top())
    return QRectF(esquina, zona_sc.size() * capa.factor).adjusted(-1.5, -1.5, 1.5, 1.5)


def _ajustar_salida(capa, rect, vecinas):
    """Sube lo justo si solo los terminales nuevos rebasan el límite inferior."""
    if capa.posicion_valida(rect):
        return rect
    base = capa.limites_sin_terminales
    esquina = rect.topLeft() + (base.topLeft() - capa.limites.topLeft()) * capa.factor
    if not capa.posicion_valida(QRectF(esquina, base.size() * capa.factor)):
        return rect
    fondos = [capa.contenido.bottom(), *(c.top() for c in capa.exclusiones if c.intersects(rect))]
    ajuste = min(fondos) - rect.bottom()
    if ajuste >= 0:
        return rect
    propuesta = rect.translated(0, ajuste - 1e-6)
    if capa.posicion_valida(propuesta) and not any(c.intersects(propuesta) for c in vecinas):
        return propuesta
    return rect


def _x_mm(capa, ident):
    """La x física (mm) del elemento `ident` en una capa, o None si no está."""
    from .diagrama import posiciones
    pos = posiciones(capa.modelo).get(ident)
    if pos is None:
        return None
    return capa.destino(0).left() + (pos[0] - capa.fuente(0).left()) * capa.factor
