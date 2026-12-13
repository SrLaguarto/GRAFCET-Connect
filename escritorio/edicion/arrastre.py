"""Grupos móviles, imanes, cambio de marco y aplicación del movimiento."""
from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from fractions import Fraction
from typing import Any
from PySide6.QtCore import QPointF, QRectF
from grafcet.view import layout_from_presentation
from .. import pegado_acciones
from ..geometria import acciones as geo_acciones, choques as geo_choques, enlaces as geo_enlaces, marcos as geo_marcos
from ..diagrama import RADIO_ANCLA, SX, cajas_parciales, posiciones


class _Arrastre:
    def _iman(self, ident: str, x: float, moviendo: set[str] | frozenset[str] = frozenset()) -> float:
        a = self.arrastre
        mat = a.get("mat_nodos") if a else None
        dx_m = (
            mat[ident][0]
            if mat and ident in mat and self._vista_sin_distribuir is not a.get("vista_sin_inicial")
            else 0.0
        )
        return geo_enlaces.iman_etapa(self._vista_sin_distribuir, ident, x + dx_m, moviendo) - dx_m

    def _parciales_materializables(
        self, ids: list[str] | set[str], excluir: set[str] | frozenset[str] = frozenset(),
    ) -> dict[str, float]:
        """Parciales con desplazamiento visual (`_dx_parcial`) que deben materializarse al mover elementos internos."""
        dx_parcial = self.M.get("_dx_parcial")
        if not dx_parcial:
            return {}
        pertenencia = geo_marcos.parciales_dibujo(self.M)
        notas_p = {n["id"]: n.get("partialRef") or self.raiz for n in self.M.get("annotations", ())}
        drafts_p = {d["id"]: d.get("partial") or self.raiz for d in self.ed.draft_actions() if not d.get("etapa")}
        semillas: set[str] = set()
        for ident in ids:
            pid = pertenencia.get(ident) or notas_p.get(ident) or drafts_p.get(ident)
            if pid is None and ident in dx_parcial:
                pid = ident
            if pid and pid != self.raiz and pid not in excluir:
                semillas.add(pid)
        if not semillas:
            return {}
        partes = self.M.get("partials") or ()
        por_id = {p["id"]: p for p in partes}
        hijos: dict[str | None, list[str]] = defaultdict(list)
        for p in partes:
            hijos[geo_marcos.padre_visual(p, por_id)].append(p["id"])
        out: dict[str, float] = {}
        for pid in semillas:
            actual = por_id.get(pid)
            while actual is not None:
                padre = geo_marcos.padre_visual(actual, por_id)
                if padre is None or padre in excluir or not dx_parcial.get(padre, 0.0):
                    break
                pid = padre
                actual = por_id.get(pid)
            for sub_pid in geo_marcos._subarbol_visual(pid, hijos):
                if sub_pid not in excluir and (dx := dx_parcial.get(sub_pid, 0.0)):
                    out[sub_pid] = dx
        return out

    def _preparar_materializacion(
        self,
        ids: list[str] | set[str],
        *,
        excluir: set[str] | frozenset[str] = frozenset(),
        omitir_barras: set[str] | frozenset[str] = frozenset(),
    ) -> dict[str, Any]:
        """Precalcula los elementos de parciales desplazados que conservarán su posición en la escena."""
        mat = self._parciales_materializables(ids, excluir)
        if not mat:
            return {}
        pos_sin = posiciones(self._vista_sin_distribuir)
        lay_pres = layout_from_presentation(self.ed.presentation)
        mat_nodos: dict[str, tuple[float, tuple[float, float]]] = {}
        for clave in ("steps", "macros", "transitions"):
            for n in self.M.get(clave, ()):
                pid = n.get("partial")
                if pid in mat and n["id"] not in excluir:
                    px, py = pos_sin[n["id"]]
                    mat_nodos[n["id"]] = (mat[pid], (px - SX, py))
        for p in self.M.get("partials", ()):
            pid = p["id"]
            if p.get("vacio") and pid in mat and pid not in excluir:
                mat_nodos[pid] = (mat[pid], lay_pres.get(pid, (p["x"] - mat[pid], p["y"])))
        pertenencia = geo_marcos.parciales_dibujo(self.M)
        mat_barras = {
            b["id"]: mat[pid]
            for b in self.ed.bars()
            if b["id"] not in omitir_barras and (pid := pertenencia.get(b["id"])) in mat
        }
        mat_notas = {n["id"]: mat[pid] for n in self.ed.annotations() if (pid := n.get("partialRef")) in mat}
        mat_borradores = {
            d["id"]: mat[pid]
            for d in self.ed.draft_actions()
            if not d.get("etapa") and (pid := d.get("partial")) in mat
        }
        salida: dict[str, Any] = {}
        if mat_nodos:
            salida["mat_nodos"] = mat_nodos
        if mat_barras:
            salida["mat_barras"] = mat_barras
        if mat_notas:
            salida["mat_notas"] = mat_notas
        if mat_borradores:
            salida["mat_borradores"] = mat_borradores
        if salida:
            salida["vista_sin_inicial"] = self._vista_sin_distribuir
        return salida

    @staticmethod
    def _tiene_materializacion(a: dict[str, Any] | None) -> bool:
        return bool(a and any(a.get(k) for k in ("mat_nodos", "mat_barras", "mat_notas", "mat_borradores")))

    def _mover_con_parciales(
        self,
        moves: dict[str, tuple[float, float]],
        a: dict[str, Any] | None,
        routes: dict[str, Any] | None = None,
    ) -> None:
        """Aplica `moves` en la presentación y materializa el `_dx_parcial` de los elementos no movidos del parcial."""
        if not self._tiene_materializacion(a):
            if routes is None and len(moves) == 1:
                ident, (x, y) = next(iter(moves.items()))
                self.ed.move(ident, x, y)
            else:
                self.ed.move_many(moves, routes)
            return
        mat_nodos = a.get("mat_nodos") if a else None
        mat_barras = a.get("mat_barras") if a else None
        mat_notas = a.get("mat_notas") if a else None
        mat_borradores = a.get("mat_borradores") if a else None
        todos: dict[str, tuple[float, float]] = {}
        lay = layout_from_presentation(self.ed.presentation)
        for ident, (dx_m, pos_base) in (mat_nodos or {}).items():
            if ident not in moves:
                x, y = lay.get(ident, pos_base)
                todos[ident] = (x + dx_m, y)
        for b in self.ed.bars():
            bid = b["id"]
            if mat_barras and bid in mat_barras and bid not in moves:
                todos[bid] = (float(Fraction(b["x"])) + mat_barras[bid], float(Fraction(b["y"])))
        for n in self.ed.annotations():
            nid = n["id"]
            if mat_notas and nid in mat_notas and nid not in moves:
                todos[nid] = (float(n["x"]) + mat_notas[nid], float(n["y"]))
        for d in self.ed.draft_actions():
            did = d["id"]
            if mat_borradores and did in mat_borradores and did not in moves:
                todos[did] = (float(Fraction(d["x"])) + mat_borradores[did], float(Fraction(d["y"])))
        for ident, (x, y) in moves.items():
            dx_m = 0.0
            if mat_nodos and ident in mat_nodos:
                dx_m = mat_nodos[ident][0]
            elif mat_barras and ident in mat_barras:
                dx_m = mat_barras[ident]
            elif mat_notas and ident in mat_notas:
                dx_m = mat_notas[ident]
            elif mat_borradores and ident in mat_borradores:
                dx_m = mat_borradores[ident]
            todos[ident] = (x + dx_m, y)
        self.ed.move_many(todos, routes)

    def _estirar_barra(self, a: dict[str, Any]) -> None:
        if not self._tiene_materializacion(a):
            self.ed.resize_bar(a["id"], a["x"], a["ancho"])
            return
        with self.ed.group("estirar barra"):
            self.ed.resize_bar(a["id"], a["x"], a["ancho"])
            self._mover_con_parciales({}, a)

    def _arrastre_grupo(self, ident: str, p: QPointF, pendiente: tuple[list[str], str | None, bool]) -> dict[str, Any] | None:
        """El arrastre de lo seleccionado que se puede mover, agarrado por `ident` (uno de ellos): etapas, macroetapas,
        transiciones, barras, marcos de recintos vacíos y acciones sueltas (cada grupo suelto entero). Las acciones unidas a
        una etapa y las órdenes de forzado van con su etapa, y el marco de un parcial con etapas es el de ellas: no se
        mueven por separado. `pendiente` es la selección en que queda (selección, acción señalada, si se muestra) si se suelta
        sin haberse movido (un clic). None si `ident` no es de lo que se mueve."""
        pos = posiciones(self.M)
        inicio: dict[str, tuple[float, float]] = {}
        tipos: dict[str, str] = {}
        ids = set(self.sel)
        modelo = self.ed.model
        marcos = ids & {q["id"] for q in self.M["partials"]}
        if marcos:
            # Clausura de pertenencia: también los hijos, expansiones y recintos contenidos.
            while True:
                antes = set(ids)
                for coll in ("steps", "transitions"):
                    ids.update(x["id"] for x in modelo[coll] if x["partialRef"] in ids)
                for x in modelo["hierarchy"]["macros"]:
                    if x["partialRef"] in ids:
                        ids.add(x["id"])
                for x in modelo["hierarchy"]["expansions"]:
                    if x["ownerMacroRef"] in ids:
                        ids.add(x["partialRef"])
                for x in modelo["hierarchy"]["enclosures"]:
                    if x["ownerStepRef"] in ids:
                        ids.add(x["partialRef"])
                ids.update(q["id"] for q in modelo["partials"] if q.get("ownerRef") in ids)
                ids.update(n["id"] for n in self.M.get("annotations",[]) if n.get("partialRef") in ids)
                if ids == antes:
                    break
            cajas = cajas_parciales(self.M)
            zonas = [QRectF(cajas[i]["x0"], cajas[i]["y0"], cajas[i]["x1"] - cajas[i]["x0"],
                            cajas[i]["y1"] - cajas[i]["y0"]) for i in marcos if i in cajas]
            for bid, r, etapa in self._elementos():
                if any(z.contains(r) for z in zonas):
                    if self._barra(bid) or (self._es_borrador(bid) and not self._borrador(bid).get("etapa")):
                        ids.add(bid)
        marcos_movidos = ids & {q["id"] for q in self.M["partials"]}
        for i in sorted(ids):
            if n := self.anotacion(i):
                despl_an = 0.0 if (n.get("partialRef") or "") in marcos_movidos else self._dx_parcial(
                    n.get("partialRef") or ""
                )
                inicio[i], tipos[i] = (n["x"] - despl_an, n["y"]), "anotacion"
            elif i in pos:
                if self.parcial_de(i) in marcos_movidos:
                    inicio[i], tipos[i] = (pos[i][0] - SX, pos[i][1]), "nodo"
                else:
                    inicio[i], tipos[i] = self._pos_modelo_de(i), "nodo"
            elif (b := self._barra(i)) is not None:
                inicio[i], tipos[i] = (b["x"], b["y"]), "barra"
            elif (q := next((q for q in self.M["partials"] if q["id"] == i and q.get("vacio")), None)) is not None:
                inicio[i], tipos[i] = (q["x"], q["y"]), "marco"
            elif self._es_borrador(i) and not self._borrador(i).get("etapa"):
                grupo = self._ids_grupo(i)
                for j in grupo:
                    inicio[j], tipos[j] = self._pos_borrador(self._borrador(grupo[0])), "suelta"
        if ident in inicio:
            x0, y0 = inicio[ident]
            despl_x = (pos[ident][0] - SX - x0) if ident in pos else 0.0
        elif inicio and (caja := cajas_parciales(self.M).get(ident)) is not None:
            # El lazo selecciona también el marco con contenido. Agarrarlo mueve sus elementos una sola vez;
            # el marco deriva de ellos y no lleva una segunda posición independiente.
            x0, y0 = next(iter(inicio.values()))
            despl_x = 0.0
        else:
            return None
        return {
            "id": ident, "tipo": "grupo", "ids": list(inicio), "inicio": inicio, "tipos": tipos, "start": p,
            "dx": p.x() - (x0 + despl_x + SX), "dy": p.y() - y0, "x": x0, "y": y0, "x0": x0, "y0": y0,
            "despl_x": despl_x, "movido": False, "pendiente": pendiente, "marcos": list(marcos_movidos),
            **self._preparar_materializacion(
                list(inicio),
                excluir=marcos_movidos,
                omitir_barras={i for i, t in tipos.items() if t == "barra"},
            ),
        }

    def _semanticos_arrastre(self, a: dict[str, Any]) -> list[str]:
        """Las etapas, transiciones y macroetapas que lleva un arrastre simple o de grupo (las barras, las acciones sueltas y los
        textos no tienen parcial; las acciones unidas van con su etapa)."""
        if a.get("tipo") == "grupo":
            ids = [i for i in a["ids"] if a["tipos"].get(i) == "nodo"]
        elif a.get("tipo") is None:
            ids = [a["id"]]
        else:
            return []
        pos = posiciones(self.M)
        return [i for i in ids if i in pos]

    def _marco_destino_arrastre(self, a: dict[str, Any], p: QPointF) -> str | None:
        """El parcial a cuyo marco pasaría lo que se arrastra si se soltara con el puntero en `p`: el más pequeño de los marcos que
        contienen el puntero (sin margen), si es el de un grafcet parcial o el recinto de una encapsulante (no el raíz ni una
        expansión), no es de lo que se arrastra (ni está dentro de ello) y alguno de los elementos que se arrastran es de otro
        parcial. None si no: se mueve como siempre (en un hueco, dentro del mismo marco, o llevando marcos enteros)."""
        if a.get("tipo") not in (None, "grupo") or a.get("marcos") or not a.get("movido"):
            return None
        ids = self._semanticos_arrastre(a)
        if not ids:
            return None
        dentro = [((b["x1"] - b["x0"]) * (b["y1"] - b["y0"]), pid) for pid, b in cajas_parciales(self.M).items()
                  if pid != self.raiz and b["x0"] <= p.x() <= b["x1"] and b["y0"] <= p.y() <= b["y1"]]
        if not dentro:
            return None
        destino = min(dentro)[1]
        if (self.ed.partial_roles().get(destino, {}).get("kind") not in ("root", "enclosure")
                or all(self.parcial_de(i) == destino for i in ids)):
            return None
        modelo, propios, contenidos = self.ed.model, set(ids), set()
        while True:  # lo que se arrastra no cabe en un recinto o una expansión suyos (ni en lo que hay dentro)
            antes = (set(propios), set(contenidos))
            contenidos.update(x["partialRef"] for x in modelo["hierarchy"]["enclosures"] if x["ownerStepRef"] in propios)
            contenidos.update(x["partialRef"] for x in modelo["hierarchy"]["expansions"] if x["ownerMacroRef"] in propios)
            contenidos.update(q["id"] for q in modelo["partials"] if q.get("ownerRef") in contenidos)
            for coll in ("steps", "transitions"):
                propios.update(x["id"] for x in modelo[coll] if x["partialRef"] in contenidos)
            if (propios, contenidos) == antes:
                break
        return None if destino in contenidos else destino

    def _marcar_marco_destino(self, a: dict[str, Any], p: QPointF) -> str | None:
        """Mientras se arrastra: recuadra el marco donde pasaría a estar lo que se suelta (`_marco_destino_arrastre`); lo quita si
        no hay. Devuelve ese parcial."""
        destino = self._marco_destino_arrastre(a, p)
        if self.diagrama is not None and hasattr(self.diagrama, "marcar_destino"):
            self.diagrama.marcar_destino(cajas_parciales(self.M).get(destino) if destino else None)
        return destino

    def _soltar_en_marco(self, a: dict[str, Any], destino: str) -> bool:
        """Termina el arrastre conservando el desplazamiento y la identidad de los elementos."""
        ids = list(a["ids"]) if a.get("tipo") == "grupo" else [a["id"]]
        dx, dy = a["x"] - a["x0"], a["y"] - a["y0"]
        nodos = set(ids)
        barras = [b["id"] for b in self.ed.bars()
                  if (extremos := set(b["arriba"] + b["abajo"])) and extremos <= nodos and b["id"] not in nodos]
        frag = self.copiar_fragmento(ids + barras)
        x0, y0 = self._esquina_fragmento(frag)
        punto = QPointF(x0 + a.get("despl_x", 0.0) + dx + SX, y0 + dy)
        motivo = self._atomico(
            "mover a otro marco",
            lambda: self._mover_fragmento(frag, punto, destino, radio=geo_choques.RADIO_HUECO_ARRASTRE),
            hueco=False, emitir=False,
        )
        if motivo:
            self.rechazar(motivo, a["id"])
        else:
            self.sel, self.accion, self.ver_accion = ids, None, False
        self.cambiado.emit()
        return True

    def _marcos_grupo(self, a: dict[str, Any]) -> list[QRectF]:
        return [QRectF(*r) for r in geo_choques.marcos_grupo(a)]

    def mover_teclado(self, dx, dy):
        if not self.sel:
            return False
        pendiente = (list(self.sel), self.accion, self.ver_accion)
        a = next((g for i in self.sel if (g := self._arrastre_grupo(i, QPointF(), pendiente)) is not None), None)
        if a is None:
            return False
        a.update(x=a["x0"] + dx, y=a["y0"] + dy, movido=True)
        self.arrastre = a
        try:
            self._fotograma()
        finally:
            self.arrastre = None
        return self._soltar_grupo(a, unir=False)  # con las flechas no se une solo: es un ajuste fino

    def _buscar_hueco_arrastre(self, a: dict[str, Any], punto: QPointF) -> bool:
        if not self._hay_solape(a):
            return True
        x, y = a["x"], a["y"]
        px, py = self._punto_arrastre(a, punto)
        candidatos = geo_choques.posiciones_hueco(
            (px, py), ancla=(x, y), radio=geo_choques.RADIO_HUECO_ARRASTRE,
        )
        self.arrastre = a
        try:
            # La rejilla no añade una separación obligatoria cuando redondear deja la pieza encima.
            preciso = (round(px - SX), round(py))
            if preciso != (x, y) and self._probar_posicion_arrastre(a, *preciso):
                return True
            return any(
                self._probar_posicion_arrastre(a, x + dx, y + dy) for dx, dy in candidatos if dx or dy
            )
        finally:
            self.arrastre = None

    @staticmethod
    def _punto_arrastre(a, punto):
        """Punto de suelta de la pieza antes del redondeo de la rejilla, en coordenadas del dibujo."""
        return punto.x() - a["dx"] - a.get("despl_x", 0.0), punto.y() - a["dy"]

    def _buscar_hueco_trazo(self, a, punto):
        """Busca el punto más cercano que pueda alcanzar el tirador o la flecha sin tapar nada."""
        if not self._hay_solape(a):
            return True
        eje = a["handle"]["axis"] if a["tipo"] == "tramo" else None
        opciones = geo_choques.posiciones_hueco(
            punto.toTuple(), ancla=(punto.x() - SX, punto.y()), radio=geo_choques.RADIO_HUECO_ARRASTRE,
        )
        vistos = [a["style"]]
        try:
            for dx, dy in opciones:
                if (dx == dy == 0) or (eje == "x" and dy) or (eje == "y" and dx):
                    continue
                candidato = {**a, "style": deepcopy(a["style"])}
                self.arrastre = candidato
                self._ajustar_trazo_arrastrado(candidato, punto + QPointF(dx, dy))
                if candidato["style"] in vistos:
                    continue
                vistos.append(candidato["style"])
                self.reconstruir()
                if not self._hay_solape(candidato):
                    a.update(candidato)
                    return True
            return False
        finally:
            self.arrastre = None

    def _probar_posicion_arrastre(self, a, x, y):
        a.update(x=x, y=y)
        self._fotograma()
        return not self._hay_solape(a)

    def _soltar_grupo(self, a: dict[str, Any], unir: bool = True, punto: QPointF | None = None) -> bool:
        """Termina el arrastre de varios seleccionados: sin haberse movido (un clic), la selección se queda en el elemento
        pulsado; encima de algo que no se mueve, vuelven a su sitio; si no, se mueven todos con una sola operación de
        deshacer, con las rutas de los enlaces entre ellos."""
        self._marcar_solape(None)
        if not a["movido"]:
            self.sel, self.accion, self.ver_accion = a["pendiente"]
        elif (a["x"], a["y"]) != (a["x0"], a["y0"]):
            cabe = self._buscar_hueco_arrastre(a, punto) if punto is not None else not self._hay_solape(a)
            if not cabe:
                return self._devolver(a["id"])
            dx, dy = a["x"] - a["x0"], a["y"] - a["y0"]
            with self.ed.group("mover"):
                self._mover_con_parciales(
                    {i: (x + dx, y + dy) for i, (x, y) in a["inicio"].items()},
                    a,
                    self._rutas_con_grupo(set(a["ids"]), dx, dy),
                )
                if unir:
                    self._unir_cercanos(set(a["ids"]), empujar=False)
                self._ajustar_orientacion_tras_mover(set(a["ids"]))
        self.cambia()
        return True

    def _buscar_iman(self, ids: list[str], x: float, y: float, ancho: float | None = None) -> dict[str, Any] | None:
        acciones = getattr(self.diagrama, "cajas_acciones", None) or []
        ordenes = getattr(self.diagrama, "cajas_ordenes", None) or []
        iman = geo_acciones.buscar_iman([*acciones, *ordenes], ids, x, y, self._colocacion_de)
        return {**iman, "linea": tuple(QPointF(*p) for p in iman["linea"])} if iman is not None else None

    def _iman_del_arrastre(self, arrastre, punto):
        ids = arrastre["ids"]
        if len(ids) > 1 and self.diagrama is not None:
            iman = pegado_acciones.iman_en_punto(self.diagrama.cajas_acciones, punto, RADIO_ANCLA, ids)
            if iman is not None:
                return iman
        return self._buscar_iman(ids, arrastre["x"], arrastre["y"])

    def mover_grupo(self, ids: list[str], x: float, y: float, unir: bool = False) -> None:
        """Mueve una acción suelta, con las que lleva pegadas, a la posición del modelo (x, y): una operación de deshacer.
        Con `unir` (al soltarla con el ratón), si su punto de unión queda muy cerca del de una etapa, se une a ella."""
        with self.ed.group("mover"):
            self.ed.update_draft_actions({i: {"x": x, "y": y} for i in ids})
            if unir:
                self._unir_cercanos(set(ids), empujar=False)
        self.cambia()
