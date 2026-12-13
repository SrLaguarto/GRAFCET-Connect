"""Modo Cortar y transacción de reparto de capas entre dos hojas."""
import copy
from dataclasses import dataclass

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QCursor, QPen

from . import estilo
from .laminas import CapaHoja
from .planos_colocacion import posicion_inicial
from .planos_geometria_corte import AVISO_ELEGIR, GeometriaCorte

AVISO_CLIC = "Haz clic para cortar por la línea"


@dataclass(frozen=True)
class LineaCorte:
    indice: int
    altura: float
    etapa: str | None
    aviso: str
    inicio: QPointF
    fin: QPointF


class CortePlanos:
    def __init__(self, pagina):
        self.pagina = pagina
        self.indice = None
        self.documento = None
        self.geometrias = {}
        self.linea = None
        self.cursor = QCursor(estilo.icono("cortar").pixmap(24, 24), 12, 12)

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
        if p.editor is None:
            return
        vista = p.editor.vista
        vista.setMouseTracking(activo)
        self.actualizar_cursor(vista)
        barra = p.ventana.statusBar()
        if activo:
            vista.setFocus()
            barra.showMessage(AVISO_ELEGIR)
        else:
            self._mostrar_linea(vista, None)
            barra.clearMessage()
            p.actualizar_aviso_desborde()

    def cancelar(self):
        self.pagina.a_cortar_grafcet.setChecked(False)

    def evento(self, vista, event):
        tipo = event.type()
        if tipo == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Escape:
            self.cancelar()
            return True
        if tipo == QEvent.Type.Leave:
            self._mostrar_linea(vista, None)
            self.pagina.ventana.statusBar().showMessage(AVISO_ELEGIR)
        if tipo == QEvent.Type.MouseMove and self.pagina.pan is None:
            self._mover(vista, event.position())
            return True
        if tipo == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
            self.pulsar(vista, event.position())
            return True
        return False

    def _calcular_linea(self, vista, pantalla):
        documento = vista.documento
        if documento is not self.documento:
            self.documento = documento
            self.geometrias.clear()
        if documento is None:
            return None
        punto = vista.punto_hoja(pantalla)
        capas = documento.capas
        indices = reversed(range(len(capas))) if self.indice is None else (self.indice,)
        for i in indices:
            if i >= len(capas):
                continue
            capa = capas[i]
            rect = capa.destino(0)
            if not rect.contains(punto):
                continue
            if i not in self.geometrias:
                self.geometrias[i] = GeometriaCorte(capa)
            y = (punto.y() - rect.top()) / capa.factor + capa.limites.top()
            tolerancia = 6 / (vista._escala_hoja() * capa.factor)
            altura, etapa, aviso = self.geometrias[i].linea(y, tolerancia)
            y_mm = rect.top() + (altura - capa.limites.top()) * capa.factor
            return LineaCorte(i, altura, etapa, aviso, QPointF(rect.left(), y_mm), QPointF(rect.right(), y_mm))
        return None

    def _mover(self, vista, pantalla):
        linea = self._calcular_linea(vista, pantalla)
        self._mostrar_linea(vista, linea)
        mensaje = (linea.aviso or AVISO_CLIC) if linea is not None else AVISO_ELEGIR
        barra = self.pagina.ventana.statusBar()
        if barra.currentMessage() != mensaje:
            barra.showMessage(mensaje)

    def _mostrar_linea(self, vista, linea):
        if linea == self.linea:
            return
        anterior, self.linea = self.linea, linea
        if vista.documento is None:
            vista.update()
            return
        escala, origen = vista.transformacion_hoja()
        for tramo in (anterior, linea):
            if tramo is not None:
                rect = QRectF(origen + tramo.inicio * escala, origen + tramo.fin * escala)
                vista.update(rect.adjusted(-3, -3, 3, 3).toAlignedRect())

    def pintar(self, pintor, escala):
        linea = self.linea
        if linea is not None and self.documento is self.pagina.editor.vista.documento:
            color = estilo.ERROR if linea.aviso else estilo.ACENTO_OSCURO
            pintor.setPen(QPen(QColor(color), 1.6 / escala, Qt.PenStyle.DashLine))
            pintor.drawLine(linea.inicio, linea.fin)

    def pulsar(self, vista, pantalla):
        self._mover(vista, pantalla)
        linea = self.linea
        if linea is not None and linea.etapa is not None:
            try:
                self.cortar(linea)
            except ValueError as exc:
                self.pagina.ventana.statusBar().showMessage(str(exc))
            else:
                self.cancelar()

    def cortar(self, linea):
        p = self.pagina
        i = linea.indice
        anterior = p.editor.documento.capas[i]
        arriba, abajo = self.geometrias[i].partir_refs(p.graficos[i]["refs"], linea.altura)
        if not arriba or not abajo:
            raise ValueError(AVISO_ELEGIR)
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
        self._colocar_partes(origen, cfg, anterior, graficos, destino, hojas, indice, i, linea.etapa)

        with ed.group("cortar GRAFCET entre hojas"):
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
    propuesta = rect.translated(0, ajuste)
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
