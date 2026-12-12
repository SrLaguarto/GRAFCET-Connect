"""Modo Cortar y transacción de reparto de capas entre dos hojas."""
import copy

from PySide6.QtCore import Qt

from .laminas import CapaHoja
from .planos_colocacion import posicion_inicial
from .planos_vinculos import AVISO_ELEGIR, enlace_en, partir_refs


class CortePlanos:
    def __init__(self, pagina):
        self.pagina = pagina
        self.indice = None

    def activar(self, indice=None):
        self.indice = indice
        self.pagina.a_cortar_grafcet.setChecked(True)

    def al_alternar(self, activo):
        p = self.pagina
        if not activo:
            self.indice = None
        if p.editor is None:
            return
        barra = p.ventana.statusBar()
        if activo:
            p.editor.vista.setCursor(Qt.CursorShape.CrossCursor)
            p.editor.vista.setFocus()
            barra.showMessage(AVISO_ELEGIR)
        else:
            p.editor.vista.unsetCursor()
            barra.clearMessage()
            p.actualizar_aviso_desborde()

    def cancelar(self):
        self.pagina.a_cortar_grafcet.setChecked(False)

    def pulsar(self, punto):
        p = self.pagina
        vista = p.editor.vista
        capas = vista.documento.capas
        indices = reversed(range(len(capas))) if self.indice is None else (self.indice,)
        for i in indices:
            enlace = enlace_en(capas[i], punto, 6 / vista._escala_hoja())
            if enlace is not None:
                try:
                    self.cortar(i, enlace)
                except ValueError as exc:
                    p.ventana.statusBar().showMessage(str(exc))
                else:
                    self.cancelar()
                return
        p.ventana.statusBar().showMessage(AVISO_ELEGIR)

    def cortar(self, i, enlace):
        p = self.pagina
        anterior = p.editor.documento.capas[i]
        arriba, abajo = partir_refs(anterior.modelo, p.graficos[i]["refs"], enlace)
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
        self._colocar_partes(origen, cfg, anterior, graficos, destino, hojas, indice, i, enlace["sid"] if isinstance(enlace, dict) else None)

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
        colocada = CapaHoja(modelo, {}, origen["ajustes"], graficos[i]["porcentaje"], graficos[i]["offset_mm"])
        sobra = colocada.contenido.top() - colocada.destino(0).top()
        if sobra > 0:  # una etiqueta de llegada nueva (p. ej. la vuelta a la etapa 0) no cabe encima: se baja lo justo
            graficos[i]["offset_mm"][1] += sobra

        capas = []
        for j, g in enumerate(destino):
            modelo = p.modelo_capa(g, vinculos[indice + 2, j])
            capas.append(CapaHoja(modelo, {}, cfg, g["porcentaje"], g["offset_mm"]))
        destino[-1]["offset_mm"] = posicion_inicial(capas[-1], [c.destino(0) for c in capas[:-1]])
        if len(destino) == 1 and etapa is not None:  # hoja vacía: la continuación sigue en la misma columna que la parte de arriba
            nueva = CapaHoja(capas[-1].modelo, {}, cfg, 100.0, destino[-1]["offset_mm"])
            x_arriba = _x_mm(anterior, etapa)
            x_abajo = _x_mm(nueva, etapa)
            if x_arriba is not None and x_abajo is not None:
                movida = destino[-1]["offset_mm"][0] + x_arriba - x_abajo
                prueba = CapaHoja(capas[-1].modelo, {}, cfg, 100.0, [movida, destino[-1]["offset_mm"][1]])
                if prueba.posicion_valida(prueba.destino(0)):
                    destino[-1]["offset_mm"][0] = movida


def _x_mm(capa, ident):
    """La x física (mm) del elemento `ident` en una capa, o None si no está."""
    from .diagrama import posiciones
    pos = posiciones(capa.modelo).get(ident)
    if pos is None:
        return None
    return capa.destino(0).left() + (pos[0] - capa.fuente(0).left()) * capa.factor
