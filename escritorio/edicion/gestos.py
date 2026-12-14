"""Eventos del lienzo, ciclo pulsar–mover–soltar, arrastre desde la paleta y vista previa."""
from __future__ import annotations

import copy
from fractions import Fraction
from typing import Any
from PySide6.QtCore import QPointF, Qt
from grafcet.routing import project_on_link
from ..geometria.base import REJILLA_Y, ajustar, punto_modelo
from ..anotaciones import rect as rect_anotacion
from ..diagrama import ACT_MIN, H, SX, ancla_en, anclas, barra, cajas_parciales, elemento_en, enlaces, posiciones
from .constantes import MSG_SOLAPE, MSG_SOLAPE_PARCIAL


class _Gestos:
    def _modelo(self, p: QPointF) -> tuple[int, int]:
        return punto_modelo(p.toTuple())

    def colocar(self, tipo: str, p: QPointF) -> None:
        """Coloca la ficha y, si ocupa sitio, aparta lo que la rodea en el mismo deshacer."""
        if tipo in ("texto", "imagen"):
            self.poner_anotacion(tipo, p)
        elif tipo == "forzado":
            self.poner_orden_ficha(p)
        elif tipo == "parcial":
            self.poner_parcial(p)
        elif tipo == "macroetapa":
            self.poner_macro(p)
        elif tipo == "accion" or tipo.startswith("accion:"):
            with self.ed.group("colocar acción"):
                did = self.poner_accion_suelta(p, tipo.partition(":")[2] or "continua", vista_actual=True)
                if did:
                    self._unir_cercanos({did}, vista_actual=True)
        else:
            self._colocar_nodo_o_barra(tipo, p)

    def _colocar_nodo_o_barra(self, tipo, p):
        nuevos = set()
        final = [None]

        def hacer():
            if tipo.startswith("simultaneidad"):
                nuevos.add(self.poner_barra(p, "Y"))
                return
            if tipo == "transicion":
                nuevo = self.poner_transicion(p)
            else:
                nuevo = self.poner_etapa(
                    p, inicial=tipo == "etapa_inicial", tipo="enclosing" if tipo == "encapsulante" else "ordinary",
                )
            nuevos.add(nuevo)
            aviso = self._mensaje if self.mensaje_info else ""
            self._unir_cercanos({nuevo}, vista_actual=True, alinear=True, separar=True, y_suelta=p.y())
            if aviso and not self._mensaje:
                self.informar(aviso)
            if self._mensaje:
                final[0] = (self._mensaje, self.mensaje_info)

        if tipo in ("etapa", "etapa_inicial", "encapsulante", "transicion") or tipo.startswith("simultaneidad"):
            motivo = self._atomico("colocar", hacer, hueco=False, piezas=nuevos, emitir=False)
            if motivo:
                self.rechazar(motivo)
            elif final[0] is not None:
                texto, info = final[0]
                if info:
                    self.informar(texto)
                else:
                    self.mensaje = texto
            self.cambiado.emit()

    def _zoom(self) -> float:
        escala = getattr(self.diagrama, "escala", None)
        return (escala() if callable(escala) else 1.0) or 1.0

    def _punto(self, p: QPointF, ident: str | None) -> dict[str, Any] | None:
        """El punto de unión bajo el puntero, salvo sobre el trazo de una transición: agarrarla la mueve, no saca una rama."""
        if ident and any(t["id"] == ident for t in self.M["transitions"]):
            return None
        return ancla_en(self.M, p)

    def pasar(self, p: QPointF) -> None:
        """Sin pulsar: marca los puntos de unión del elemento bajo el puntero y resalta el más cercano."""
        if self.diagrama is None:
            return
        ident = self._elemento_clicable(p)
        cerca = self._punto(p, ident)
        caja = (self.accion_en(p) or self.orden_en(p) or self._accion_por_borde(p)) if ident is None else None
        if caja and caja.get("suelta"):  # sobre una acción suelta: se ve el punto de unión de su grupo
            ident = caja["cabeza"]
        self.diagrama.marcar_anclas(anclas(self.M, ident or (cerca["id"] if cerca else "")), cerca)
        borde = self._borde_accion(caja, p) if caja else None
        if borde:  # en el borde derecho o inferior de una acción: el punto de donde se tira, y el cursor del sentido
            x, y, w, h = caja["rect"]
            punto = {"id": caja["id"], "lado": "nueva_" + borde,
                     "pos": QPointF(x + w, y + h / 2) if borde == "der" else QPointF(x + w / 2, y + h)}
            self.diagrama.marcar_anclas([punto], punto)
        vista = getattr(self.diagrama, "viewport", None)
        if callable(vista) and (borde or self._cursor_borde):
            vista().setCursor(Qt.CursorShape.SizeHorCursor if borde == "der" else Qt.CursorShape.SizeVerCursor if borde
                              else Qt.CursorShape.CrossCursor)
        self._cursor_borde = bool(borde)

    def prensar(self, p: QPointF, event: Any = None) -> bool:
        """Empieza el gesto del ratón y avisa a `tras_gesto(antes, despues)`: si pulsar ya cambia lo que mostraba el panel de
        opciones, la ventana lo esconde en ese momento (sin fijar), sin enseñar antes la página nueva."""
        self._clave_antes = self.clave_panel()
        self._cajas_gesto = None
        if self.mensaje in (MSG_SOLAPE, MSG_SOLAPE_PARCIAL):  # el aviso de una ficha ya soltada no sigue a la vista
            self.mensaje = ""
            self.cambiado.emit()
        resultado = self._prensar(p, event)
        if self.tras_gesto is not None:
            self.tras_gesto(self._clave_antes, self.clave_panel())
        return resultado

    def soltar(self, p: QPointF, event: Any = None) -> bool:
        """Termina el gesto del ratón y avisa a `tras_gesto(antes, despues)` de lo que mostraba el panel de opciones al
        pulsar y de lo que muestra al soltar (lo que cambia al soltar, como una selección con lazo)."""
        antes, self._clave_antes = self._clave_antes, None
        resultado = self._soltar(p, event)
        self._cajas_gesto = None
        if antes is not None and self.tras_gesto is not None:
            self.tras_gesto(antes, self.clave_panel())
        return resultado

    def _prensar(self, p: QPointF, event: Any = None) -> bool:
        ident = self._elemento_clicable(p)
        if event is not None and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            caja = (self.accion_en(p) or self.orden_en(p)) if ident is None else None
            objetivo = ident or (caja["id"] if caja else self.union_en(p))
            if objetivo:
                actual = [self.accion] if self._accion_para_quitar() else list(self.sel)
                if objetivo in actual:
                    actual.remove(objetivo)
                else:
                    actual.append(objetivo)
                self.seleccionar(actual)
                return True
        n = self.anotacion(ident)
        if n:
            if self._mayus(event):
                self.sel = [i for i in self.sel if i != ident] if ident in self.sel else self.sel+[ident]
                self.accion=None;self.cambiado.emit();return True
            if ident in self.sel and len(self.sel)>1:
                self.arrastre=self._arrastre_grupo(ident,p,([ident],None,False))
            else:
                r = rect_anotacion(n)
                tamano = ident in self.sel and (p - r.bottomRight()).manhattanLength() <= 12
                self.sel = [ident]
                self.accion = None
                despl_x = self._dx_parcial(n.get("partialRef") or "")
                self.arrastre = {
                    "tipo": "tamano_anotacion" if tamano else "anotacion", "id": ident, "original": dict(n),
                    "dx": p.x() - r.left(), "dy": p.y() - r.top(),
                    "x": n["x"] - despl_x, "y": n["y"], "despl_x": despl_x, "movido": False,
                }
            self.cambiado.emit();return True
        punto = self._punto(p, ident)
        amplia = self._mayus(event)
        if punto and punto["lado"] == "izq":  # el punto de unión de una acción suelta (o de su grupo)
            self.sel, self.accion = self._ids_grupo(punto["id"]), None
            self.enlace = punto
            self.cambiado.emit()
            self.enlace = punto
            return True
        caja = (self.accion_en(p) or self.marca_en(p) or self._accion_por_borde(p)) if ident is None else None
        if caja is None and ident is None and not punto:
            caja = self.orden_en(p)
        if caja:
            return self._prensar_caja(p, caja, amplia)
        union = self.union_en(p) if ident is None and not punto else None
        if union:  # el enlace de una etapa con sus acciones
            self.sel, self.accion = [union], None
            self.cambiado.emit()
            return True
        self.accion = None
        rutas = enlaces(self.M)
        # Las flechas se pueden agarrar directamente; los tiradores solo aparecen al seleccionar.
        for r in rutas:
            for f in r["arrows"]:
                if (p-QPointF(*f["pos"])).manhattanLength() <= 12:
                    self.sel, self.flecha = [r["id"]], f["key"]
                    puntos = r.get("ptsAntesDeComentario", r["pts"])
                    self.arrastre = {"id": r["id"], "tipo": "flecha", "pts": puntos, "movido": False,
                                     "start": p, "style": copy.deepcopy(self.ed.link_styles().get(r["id"], {}))}
                    self.cambiado.emit()
                    return True
        for r in rutas:
            if r["id"] not in self.sel:
                continue
            for handle in r["handles"]:
                if (p-QPointF(*handle["pos"])).manhattanLength() <= 12:
                    self.arrastre = self._iniciar_arrastre_tramo(r["id"], r.get("routePts", r["pts"]), handle, p)
                    return True
        for b in (self._barra(i) for i in self.sel):  # tiradores de los extremos de una barra seleccionada: se estira
            if b:
                bx, by, w, hh = barra(b)
                for lado, cx in (("izq", bx), ("der", bx + w)):
                    if abs(p.x() - cx) <= 9 and abs(p.y() - (by + hh / 2)) <= 10:
                        self.arrastre = {
                            "id": b["id"], "tipo": "estirar", "lado": lado, "x": b["x"], "ancho": b["ancho"],
                            "movido": False,
                            **self._preparar_materializacion([b["id"]], omitir_barras={b["id"]}),
                        }
                        return True
        if punto:  # de un punto de unión sale directamente el enlace
            self.enlace = punto
            self.sel = [punto["id"]]
            self.cambiado.emit()
            self.enlace = punto
            return True
        if amplia and ident:  # Mayús añade a la selección (o la quita, si ya estaba) sin arrastrar
            self.sel = [i for i in self.sel if i != ident] if ident in self.sel else self.sel + [ident]
            self.cambiado.emit()
            return True
        if ident and not amplia and ident in self.sel and len(self.sel) > 1:
            # uno de varios seleccionados: no se deshace la selección; arrastrar los mueve a todos juntos (un clic sin mover
            # lo deja en solo ese, al soltar)
            self.arrastre = self._arrastre_grupo(ident, p, ([ident], None, False))
            if self.arrastre is not None:
                self.cambiado.emit()
                return True
        previa = list(self.sel) if amplia else []
        self.sel = [ident] if ident else previa
        if ident is None:  # un hueco: arrastrar dibuja el rectángulo de selección (el lazo)
            self.lazo = {"ini": p, "movido": False, "previa": previa}
        pos = posiciones(self.M).get(ident or "")
        b = self._barra(ident)
        if ident and "|" in ident:  # un enlace: agarrarlo y arrastrar mueve el tramo agarrado (no abre ninguna rama)
            self.arrastre = self._arrastre_tramo(ident, p)
        elif pos:
            x_mod, y_mod = self._pos_modelo_de(ident)
            despl_x = pos[0] - SX - x_mod
            transicion = any(t["id"] == ident for t in self.M["transitions"])
            self.arrastre = {
                "id": ident, "dx": p.x() - pos[0], "dy": p.y() - pos[1],
                "x": x_mod, "y": y_mod, "x0": x_mod, "y0": y_mod,
                "despl_x": despl_x, "movido": False, "transicion": transicion,
                **self._preparar_materializacion([ident]),
            }
        elif b:
            self.arrastre = {
                "id": ident, "tipo": "barra", "dx": p.x() - (b["x"] + SX), "dy": p.y() - b["y"],
                "x": b["x"], "y": b["y"], "movido": False,
                **self._preparar_materializacion([ident], omitir_barras={ident}),
            }
        elif ident in cajas_parciales(self.M) and (not next((q for q in self.M["partials"] if q["id"] == ident), {}).get("vacio")
                                                  or any(n.get("partialRef") == ident for n in self.M.get("annotations",[]))):
            self.arrastre = self._arrastre_grupo(ident, p, ([ident], None, False))
        elif vacio := next((q for q in self.M["partials"] if q["id"] == ident and q.get("vacio")), None):
            # el marco de un recinto sin etapas se mueve (su posición es lo único que lo define); el de un parcial con
            # etapas es el de ellas, y solo se selecciona
            self.arrastre = {"id": ident, "tipo": "marco", "dx": p.x() - (vacio["x"] + SX), "dy": p.y() - vacio["y"],
                             "x": vacio["x"], "y": vacio["y"], "movido": False}
        self.cambiado.emit()
        return True

    def _es_orden_caja(self, caja: dict[str, Any]) -> bool:
        return bool(caja.get("forzado")) or any(f["id"] == caja["id"] for f in self.ed.model["forces"])

    def _prensar_caja(self, p: QPointF, caja: dict[str, Any], amplia: bool) -> bool:
        """Pulsación sobre una caja de acción o de orden de forzado."""
        es_orden = self._es_orden_caja(caja)
        borde = None if amplia else self._borde_accion(caja, p)
        if (
            caja.get("suelta")
            and not amplia
            and caja["id"] in self.sel
            and set(self.sel) - set(self._ids_grupo(caja["id"]))
        ):
            # una de las seleccionadas junto a otras cosas: no se deshace la selección, se mueven todas juntas
            self.accion = None
            ids = self._ids_grupo(caja["id"])
            self.arrastre = self._arrastre_grupo(ids[0], p, ([caja["id"]], caja["id"], True))
        elif caja.get("suelta"):  # se selecciona la caja pulsada y se mueve su grupo
            ids = self._ids_grupo(caja["id"])
            self.sel, self.accion = [caja["id"]], caja["id"]
            cab = self._borrador(ids[0])
            hx, hy = float(Fraction(str(cab["x"]))), float(Fraction(str(cab["y"])))
            self.arrastre = {
                "id": ids[0],
                "ids": ids,
                "tipo": "borrador",
                "dx": p.x() - (hx + SX),
                "dy": p.y() - hy,
                "x": hx,
                "y": hy,
                "movido": False,
            }
        elif borde:  # del borde derecho o inferior, arrastrar saca una acción nueva a continuación de esta
            if es_orden:
                self.sel, self.accion = [caja["id"]], None
            else:
                self.sel, self.accion, self.ver_accion = [caja["etapa"]], caja["id"], True
            self.enlace = {"id": caja["id"], "lado": "nueva_" + borde, "pos": p, "nueva": borde}
        elif not amplia and len(self.sel) > 1 and caja["etapa"] in self.sel:
            # elemento de una etapa de una selección múltiple: se mueven todas juntas, con la etapa
            pendiente = ([caja["id"]], None, False) if es_orden else ([caja["etapa"]], caja["id"], True)
            self.accion = None
            self.arrastre = self._arrastre_grupo(caja["etapa"], p, pendiente)
        elif es_orden:  # una orden de forzado se selecciona (no se mueve ni se ordena: no es una acción)
            self.sel, self.accion = [caja["id"]], None
        elif amplia:  # Mayús incluye la etapa con sus acciones; copiar conserva el conjunto.
            self.sel = list(dict.fromkeys(self.sel + [caja["etapa"]]))
            self.accion, self.ver_accion = None, False
        else:  # La etapa es el contexto de propiedades; solo se resalta la acción.
            self.sel, self.accion, self.ver_accion = [caja["etapa"]], caja["id"], True
        enlace = self.enlace
        self.cambiado.emit()
        self.enlace = enlace  # (los que atienden el cambio pueden rehacer el estado del gesto)
        return True

    def _elemento_clicable(self, p: QPointF) -> str | None:
        return elemento_en(
            self.M,
            p,
            accion_debajo=lambda: bool(self.accion_en(p) or self.marca_en(p) or self.orden_en(p)),
        )

    def cancelar_enlace(self) -> bool:
        if self.enlace is None:
            return False
        self.enlace = None
        self._clave_antes = self._cajas_gesto = None
        if self.diagrama is not None:
            self.diagrama.trazo_provisional(None)
            self.diagrama.marcar_anclas([])
        return True

    def mover(self, p: QPointF, event: Any = None) -> bool:
        if event is not None and not event.buttons() & Qt.MouseButton.LeftButton:
            if self.cancelar_enlace():
                return True
        a = self.arrastre
        if a and a.get("tipo") in ("anotacion", "tamano_anotacion"):
            if a["tipo"] == "anotacion":
                a["x"], a["y"] = self._modelo(QPointF(p.x() - a["dx"] - a.get("despl_x", 0.0), p.y() - a["dy"]))
            else:
                n = a["original"]
                w = max(20, p.x() - SX - n["x"])
                h = max(20, p.y() - n["y"])
                if n["kind"] == "image":
                    k = max(w / n["width"], h / n["height"])
                    w, h = n["width"] * k, n["height"] * k
                a.update(width=w, height=h)
            a["movido"] = True
            self.reconstruir()
            self.redibujar.emit()
            self._marcar_solape(a, p if a["tipo"] == "anotacion" else None)
            return True
        if a and a.get("tipo") in ("flecha", "tramo"):
            if (p-a["start"]).manhattanLength() < 3 and not a["movido"]:
                return True
            self._ajustar_trazo_arrastrado(a, p)
            a["movido"] = True
            self.reconstruir()
            self.redibujar.emit()
            self._marcar_solape(a)
            return True
        if a and a.get("tipo") == "borrador":  # una acción suelta que se mueve (con las que lleva pegadas)
            x, y = self._modelo(QPointF(p.x() - a["dx"], p.y() - a["dy"]))
            if (x, y) != (a["x"], a["y"]):
                a.update(x=x, y=y, movido=True)
                self.reconstruir()
                self.redibujar.emit()
            if a["movido"] and self.diagrama is not None:  # si toca otra acción, el lado donde se pegaría
                iman = self._iman_del_arrastre(a, p)
                self.diagrama.marcar_iman(iman["linea"] if iman else None)
                self._marcar_solape(None if iman else a, p)
            return True
        if a and a.get("tipo") == "estirar":
            gx = ajustar(p.x() - SX)
            b = self._barra(a["id"])
            x0, x1 = (b["x"], b["x"] + b["ancho"])
            if a["lado"] == "izq":
                x0 = min(gx, x1 - 40)
            else:
                x1 = max(gx, x0 + 40)
            if (x0, x1 - x0) != (a["x"], a["ancho"]):
                a.update(x=x0, ancho=x1 - x0, movido=True)
                self._fotograma()
                self.redibujar.emit()
                self._marcar_solape(a)
            return True
        if a and a.get("tipo") == "grupo":  # varios seleccionados que se mueven juntos
            if not a["movido"] and (p - a["start"]).manhattanLength() < 4:
                return True  # (sin mover todavía: aún puede ser un clic)
            px, py = self._punto_arrastre(a, p)
            x = self._iman(a["id"], ajustar(px - SX), set(a["ids"]))
            y = a["y0"] + ajustar(py - a["y0"])
            if (x, y) != (a["x"], a["y"]):
                a.update(x=x, y=y, movido=True)
                self._fotograma()
                self.redibujar.emit()
            if a["movido"]:
                self._marcar_solape(None if self._marcar_marco_destino(a, p) else a, p)
            return True
        if a:
            px, py = self._punto_arrastre(a, p)
            x, y = punto_modelo((px, py), REJILLA_Y) if a.get("transicion") else punto_modelo((px, py))
            if "y0" in a and abs(py - a["y0"]) < 1e-6:
                y = a["y0"]
            x = self._iman(a["id"], x)
            if (x, y) != (a["x"], a["y"]):
                a.update(x=x, y=y, movido=True)
                self._fotograma()
                self.redibujar.emit()
            if a["movido"]:
                self._marcar_solape(None if self._marcar_marco_destino(a, p) else a, p)
            return True
        if self.lazo:
            lz = self.lazo
            if not lz["movido"] and (p - lz["ini"]).manhattanLength() < 6:
                return True
            lz["movido"] = True
            sel = lz["previa"] + [i for i in self.dentro(lz["ini"], p) if i not in lz["previa"]]
            if sel != self.sel:
                self.sel = sel
                self.redibujar.emit()
            if self.diagrama is not None:
                self.diagrama.lazo(lz["ini"], p)
            return True
        if self.enlace and self.enlace.get("nueva"):  # de un borde de una acción: la acción nueva que saldrá
            if self.diagrama is not None:
                self.diagrama.trazo_provisional(self.enlace["pos"], p)
            return True
        if self.enlace and self.diagrama is not None:
            destino = self._destino(p, self.enlace)
            self.diagrama.trazo_provisional(self.enlace["pos"], destino["pos"] if destino else p)
            self.diagrama.marcar_anclas(anclas(self.M, destino["id"]) if destino else [], destino)
            return True
        if event is not None and not event.buttons():
            self.pasar(p)
        return False

    def _ajustar_trazo_arrastrado(self, a, p):
        if a["tipo"] == "flecha":
            segmento, ratio = project_on_link(a["pts"], p.toTuple())
            flecha = a["style"].setdefault("arrows", {}).setdefault(self.flecha, {})
            flecha.update(segment=segmento, ratio=str(ratio))
        else:
            self._mover_tramo(a, p)

    def _destino(self, p: QPointF, origen: dict[str, Any] | None = None) -> dict[str, Any] | None:
        """El punto de unión al que llegaría un enlace soltado en p: el más cercano, o el de una acción suelta bajo el
        puntero. El de la derecha de una etapa solo vale para el enlace de una acción."""
        destino = ancla_en(self.M, p, sin_der=origen is not None and origen["lado"] != "izq")
        if destino is None and self._elemento_sin_marco(p) is None:
            caja = self.accion_en(p)
            if caja and caja.get("suelta"):
                destino = anclas(self.M, caja["cabeza"])[0]  # una acción de un grupo suelto: el grupo entero
        return destino

    def _destino_y_elemento(
        self, p: QPointF, origen: dict[str, Any] | None = None,
    ) -> tuple[dict[str, Any] | None, str | None]:
        """Punto de unión destino y elemento (sin marco) bajo `p` en una sola búsqueda."""
        destino = ancla_en(self.M, p, sin_der=origen is not None and origen["lado"] != "izq")
        ident = self._elemento_sin_marco(p)
        if destino is None and ident is None:
            caja = self.accion_en(p)
            if caja and caja.get("suelta"):
                destino = anclas(self.M, caja["cabeza"])[0]
        return destino, ident

    def _cajas_del_gesto(self) -> dict[str, dict[str, float]]:
        """Las cajas de los parciales del dibujo de ahora, calculadas una vez por gesto: mientras se arrastra un enlace el modelo no
        cambia y en cada fotograma solo se mueve el puntero. Vale mientras `self.M` sea el mismo; `soltar` y `prensar` la sueltan."""
        memo = self._cajas_gesto
        if memo is None or memo[0] is not self.M:
            memo = self._cajas_gesto = (self.M, cajas_parciales(self.M))
        return memo[1]

    def _soltar(self, p: QPointF, event: Any = None) -> bool:
        if self.lazo:
            lz, self.lazo = self.lazo, None
            if self.diagrama is not None:
                self.diagrama.lazo(None)
            if lz["movido"]:
                self.sel = lz["previa"] + [i for i in self.dentro(lz["ini"], p) if i not in lz["previa"]]
            self.cambiado.emit()
            return True
        if self.arrastre:
            a, self.arrastre = self.arrastre, None
            if self.diagrama is not None and hasattr(self.diagrama, "marcar_destino"):
                self.diagrama.marcar_destino(None)
            if a.get("tipo") in ("anotacion","tamano_anotacion"):
                if a["movido"]:
                    if a["tipo"] == "tamano_anotacion":
                        datos = {k: a[k] for k in ("width", "height") if k in a}
                        self._aplicar_edicion_anotacion(a["id"], datos)
                        self._marcar_solape(None)
                        return True
                    if not self._buscar_hueco_arrastre(a, p):
                        return self._devolver(a["id"])
                self._marcar_solape(None)
                if a["movido"]:
                    self.ed.update_annotation(a["id"], **{k: a[k] for k in ("x", "y", "width", "height") if k in a})
                self.cambia()
                return True
            if a["movido"] and (destino := self._marco_destino_arrastre(a, p)):
                self._marcar_solape(None)
                return self._soltar_en_marco(a, destino)
            if a.get("tipo") == "grupo":
                return self._soltar_grupo(a, punto=p)
            if a.get("tipo") == "borrador" and self.diagrama is not None:
                self.diagrama.marcar_iman(None)
            if a["movido"] and a.get("tipo") == "borrador":
                iman = self._iman_del_arrastre(a, p)
                if iman:  # tocaba otra acción: se pega a ella
                    self._marcar_solape(None)
                    self.reconstruir()
                    if self.pegar(a["ids"], iman["objetivo"], empujar=False):
                        return True
                    self.arrastre = a
                    self.reconstruir()
                    self.arrastre = None
                if not self._buscar_hueco_arrastre(a, p):
                    return self._devolver(a["id"])
                self._marcar_solape(None)
                self.mover_grupo(a["ids"], a["x"], a["y"], unir=True)
                return True
            if a["movido"]:
                tipo = a.get("tipo")
                if tipo == "estirar":
                    motivo = self._atomico(
                        "estirar barra", lambda: self._estirar_barra(a),
                        hueco=False, piezas={a["id"]}, emitir=False,
                    )
                    self._marcar_solape(None)
                    if motivo:
                        return self._devolver(a["id"])
                    self.cambiado.emit()
                    return True
                cabe = (
                    self._buscar_hueco_trazo(a, p) if tipo in ("flecha", "tramo")
                    else self._buscar_hueco_arrastre(a, p)
                )
                if not cabe:
                    return self._devolver(a["id"])
            self._marcar_solape(None)
            if a["movido"]:  # un arrastre entero es una sola operación de deshacer
                if a.get("tipo") == "tramo" and (a["movimientos"] or a.get("mat_nodos") or a.get("mat_barras")):
                    self._mover_con_parciales(a["movimientos"], a, {a["id"]: a["style"]})
                elif a.get("tipo") in ("flecha", "tramo"):
                    if a["style"] != self.ed.link_styles().get(a["id"], {}):
                        self.ed.set_link_style(a["id"], a["style"])
                elif a.get("tipo") == "barra":
                    if self._tiene_materializacion(a):
                        self._mover_con_parciales({a["id"]: (a["x"], a["y"])}, a)
                    else:
                        self.ed.move_bar(a["id"], a["x"], a["y"])
                else:
                    with self.ed.group("mover"):  # (y, si queda pegado a un punto de unión libre, su enlace: un solo paso)
                        self._mover_con_parciales({a["id"]: (a["x"], a["y"])}, a)
                        unido = self._unir_cercanos({a["id"]}, empujar=False)
                        girado = self._ajustar_orientacion_tras_mover({a["id"]})
                    # `_unir_cercanos` ya reconstruyó con el elemento en su sitio: si no unió nada, esa vista es la de ahora
                    self.cambia(reconstruir=unido or girado or bool(a.get("mat_notas")))
                    return True
            self.cambia()
            return True
        if self.enlace and self.enlace.get("nueva"):
            origen, self.enlace = self.enlace, None
            if self.diagrama is not None:
                self.diagrama.trazo_provisional(None)
            if (p - origen["pos"]).manhattanLength() > 8 / self._zoom():  # un clic sin arrastrar solo selecciona
                self.anadir_accion_tras(origen["id"], origen["nueva"])
            return True
        if self.enlace:
            origen, self.enlace = self.enlace, None
            if self.diagrama is not None:
                self.diagrama.trazo_provisional(None)
                self.diagrama.marcar_anclas([])
            destino, ident = self._destino_y_elemento(p, origen)
            if ident and "|" in ident and destino and (p - destino["pos"]).manhattanLength() > 5:
                destino = None  # sobre el trazo manda el enlace, no el halo de un tirador vecino
            if origen["lado"] in ("der", "izq") and (p - origen["pos"]).manhattanLength() <= 8 / self._zoom():
                return True
            if origen["lado"] == "der" and destino is None:
                if ident is None:
                    if (p - origen["pos"]).manhattanLength() > 8:
                        self.anadir_accion(origen["id"])
                    return True
                self.rechazar("Una acción se une a una etapa, no a una transición, una barra ni otra acción.", origen["id"])
                self.cambiado.emit()
                return True
            if origen["lado"] == "izq" and destino is None:  # de una acción suelta, solo a una etapa
                if ident is not None and any(s["id"] == ident for s in self.M["steps"]):
                    destino = sorted(anclas(self.M, ident), key=lambda a: (a["pos"] - p).manhattanLength())[0]
                else:
                    self.rechazar("Una acción se une a una etapa: suelta el enlace sobre ella.", origen["id"])
                    self.cambiado.emit()
                    return True
            if destino is None and ident and "|" in ident and ident.split("|")[2] in ("pre", "post"):
                self.unir_a_enlace(origen, ident)  # soltado sobre un enlace: una rama que se une ahí
                return True
            if (destino and destino["id"] != origen["id"] and p != destino["pos"]
                    and (enlace := self._enlace_del_punto(origen, destino))):
                self.unir_a_enlace(origen, enlace)  # soltado junto al tallo de una transición: el enlace que sale de él
                return True
            if destino is None and ident is None:  # soltado en un hueco: se abre una rama con el elemento que sigue
                self.crear_desde(origen, p)
                return True
            if destino is None:  # soltado sobre el cuerpo de un elemento: se une por su punto más cercano
                cerca = sorted((a for a in anclas(self.M, ident or "") if a["lado"] != "der" or origen["lado"] == "izq"),
                               key=lambda a: (a["pos"].x() - p.x()) ** 2 + (a["pos"].y() - p.y()) ** 2)
                destino = cerca[0] if cerca else None
                # desde una barra, sin apuntar a un punto concreto, cuenta dónde está el elemento: lo de encima emite hacia la
                # barra y lo de debajo recibe de ella (soltar en la mitad baja de la etapa de debajo no es unir su salida)
                barra_, pos = self._barra(origen["id"]), posiciones(self.M)
                if barra_ and ident in pos and abs(pos[ident][1] - barra_["y"]) > H:
                    lado = "abajo" if pos[ident][1] < barra_["y"] else "arriba"
                    destino = next((a for a in cerca if a["lado"] == lado), destino)
            if destino and destino["id"] != origen["id"]:
                self.unir(origen, destino)
            return True
        return False

    def _marcar_solape(self, a: dict[str, Any] | None, punto: QPointF | None = None) -> None:
        """Mientras se arrastra `a`: en rojo (y con el cursor de prohibido) lo que no se puede colocar donde está; sin
        arrastre (None), lo quita."""
        if self.diagrama is None or not hasattr(self.diagrama, "marcar_prohibido"):
            return
        malas = self._malas_arrastre(a) if a else []
        if malas and punto is not None and a is not None:
            px, py = self._punto_arrastre(a, punto)
            preciso = round(px - SX), round(py)
            redondeado = a["x"], a["y"]
            if preciso != redondeado:
                if self._probar_posicion_arrastre(a, *preciso):
                    self.redibujar.emit()
                    malas = []
                else:
                    a.update(x=redondeado[0], y=redondeado[1])
                    self._fotograma()
        self.diagrama.marcar_prohibido(malas or None)

    def _devolver(self, ident: str) -> bool:
        """Termina un arrastre prohibido y señala el elemento devuelto a su posición."""
        self._marcar_solape(None)
        self.informar(MSG_SOLAPE)
        self.parpadeo.iniciar([ident], emitir=False)
        self.cambia()
        return True

    def sobrevolar(self, ficha: str, p: QPointF) -> bool:
        """Señala dónde se pegaría una ficha y las piezas que ocupan el lugar de suelta."""

        if self.diagrama is None:
            return True
        if ficha == "forzado" and (sid := self._etapa_para_orden(p)) is not None:
            if hasattr(self.diagrama, "marcar_destino"):
                x, y = posiciones(self.M)[sid]
                self.diagrama.marcar_destino({"x0": x - H, "y0": y - H, "x1": x + H, "y1": y + H})
            self.diagrama.marcar_iman(None)
            if hasattr(self.diagrama, "marcar_prohibido"):
                self.diagrama.marcar_prohibido(None)
            return True
        iman = None
        if ficha == "accion" or ficha.startswith("accion:") or ficha == "forzado":
            x, y = self._modelo(p)
            iman = self._buscar_iman([], x, y, ACT_MIN)
        caja_destino = None
        if ficha == "parcial":
            _, _, caja_destino, malas = self._destino_parcial(p)
        else:
            malas = []  # al soltarla se le hace sitio (`colocar`)
        aviso = MSG_SOLAPE_PARCIAL if ficha == "parcial" else MSG_SOLAPE
        if malas and self.mensaje != aviso:
            self.informar(aviso)
            self.cambiado.emit()  # (vuelve a dibujar: las marcas se ponen después)
        elif not malas and self.mensaje == aviso:  # ya está sobre un hueco: el aviso no sigue diciendo lo contrario
            self.mensaje = ""
            self.cambiado.emit()
        if hasattr(self.diagrama, "marcar_destino"):  # lo que tiene parcial se recuadra en el marco donde caería (no en el raíz)
            if ficha == "parcial":
                self.diagrama.marcar_destino(caja_destino if not malas else None)
            else:
                cae = ficha in ("etapa", "encapsulante", "macroetapa", "transicion") and not malas
                self.diagrama.marcar_destino(cajas_parciales(self.M).get(self.parcial_en(p)) if cae else None)
        self.diagrama.marcar_iman(iman["linea"] if iman else None)
        if hasattr(self.diagrama, "marcar_prohibido"):
            self.diagrama.marcar_prohibido(malas or None, cursor=ficha == "parcial")
        return not malas
