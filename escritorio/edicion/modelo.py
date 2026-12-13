"""Preparación de la vista y del modelo editable, persistencia y altas sencillas."""
from __future__ import annotations

import copy
from fractions import Fraction
from pathlib import Path
from typing import Any
from PySide6.QtCore import QPointF
from grafcet.diagnostics import DiagnosticError
from grafcet.editor import Editor
from grafcet.persistence import Project, add_document, new_project, save_project
from grafcet.routing import orientacion
from grafcet.view import Vista, layout_from_presentation
from .. import orden_acciones
from ..geometria import enlaces as geo_enlaces
from ..geometria.marcos import parciales_con_caja
from ..geometria.base import EVOLUCION_HORIZONTAL, ajustar
from ..geometria.receptividades import buscar_colocacion
from ..anotaciones import importar_imagen, editar_texto
from ..diagrama import H, SX, VACIO_W, _Pintor, cajas_parciales, enlaces, medida_comentario, posiciones, vista_con_comentarios
from ..geometria.choques import TEXTO_H, TEXTO_W
from .constantes import MARGEN_SUELTA, MAX_ETIQUETA_ETAPA, MSG_SOLAPE, RECINTO_DX, RECINTO_PASO
from .utilidades import etiqueta_etapa_nueva, quitar_comillas_vista


class _Modelo:
    def _sanear_borradores(self) -> int:
        """Al abrir: descarta los borradores de acción dañados (no son un diccionario, sin id, de tipo desconocido, con la
        posición ausente o no numérica) y devuelve cuántos. Una etapa inexistente deja el borrador suelto; una variable
        inexistente, con «?». Una orden de forzado sin completar (tipo «forzado») pierde el destino o las etapas que no existen."""
        p, m = self.ed.presentation, self.ed.model
        if "draftActions" not in p:
            return 0
        crudos = p["draftActions"] if isinstance(p["draftActions"], list) else []
        buenos, malos = [], 0 if isinstance(p["draftActions"], list) else 1
        etapas, variables = {s["id"] for s in m["steps"]}, {v["id"] for v in m["variables"]}
        parciales = {q["id"] for q in m["partials"]}
        for b in crudos:
            try:
                ok = isinstance(b, dict) and isinstance(b.get("id"), str) and b.get("tipo") in Editor.DRAFT_TIPOS
                if ok:
                    float(Fraction(str(b["x"]))), float(Fraction(str(b["y"])))
            except (KeyError, ValueError, ZeroDivisionError):
                ok = False
            if not ok:
                malos += 1
                continue
            for k in ("variable", "condicion", "valor", "evento", "limite", "etapa", "grupo", "destino", "forma"):
                if k in b and not isinstance(b[k], str):
                    del b[k]
            if "etapas" in b and not (isinstance(b["etapas"], list) and all(isinstance(i, str) for i in b["etapas"])):
                del b["etapas"]
            if "orden" in b and (not isinstance(b["orden"], int) or isinstance(b["orden"], bool)):
                del b["orden"]
            if b.get("etapa") not in etapas:
                b.pop("etapa", None)
            if b.get("variable") not in variables:
                b.pop("variable", None)
            if b.get("destino") not in parciales:  # una orden de forzado sin completar: lo que ya no existe, se quita
                b.pop("destino", None)
            if b.get("forma") not in Editor.DRAFT_FORMAS:
                b.pop("forma", None)
            if "etapas" in b:
                b["etapas"] = [i for i in b["etapas"] if i in etapas]
                if not b["etapas"]:
                    del b["etapas"]
            buenos.append(b)
        p["draftActions"] = buenos
        return malos

    def layout(self) -> dict[str, tuple[float, float]]:
        lay = layout_from_presentation(self.ed.presentation)
        a = self.arrastre
        if a and a.get("tipo") in (None, "marco"):  # una etapa o macroetapa, o el marco de un recinto vacío
            lay[a["id"]] = (a["x"], a["y"])
        elif a and a.get("tipo") == "grupo":  # varios seleccionados que se mueven juntos: cada uno, con el mismo desplazamiento
            dx, dy = a["x"] - a["x0"], a["y"] - a["y0"]
            lay.update({i: (x + dx, y + dy) for i, (x, y) in a["inicio"].items() if a["tipos"][i] in ("nodo", "marco")})
        elif a and a.get("tipo") == "tramo":
            lay.update(a["movimientos"])
        if a and (mat := a.get("mat_nodos")):
            for ident, (dx_m, pos_base) in mat.items():
                x, y = lay.get(ident, pos_base)
                lay[ident] = (x + dx_m, y)
        return lay

    def _barras(self) -> list[dict[str, Any]]:
        """Las barras de la presentación, con el arrastre en curso aplicado."""
        a = self.arrastre
        mat_barras = a.get("mat_barras") if a else None
        if not a or (a.get("tipo") not in ("estirar", "barra", "grupo") and not mat_barras):
            return self.ed.bars()
        out = copy.deepcopy(self.ed.bars())
        for b in out:
            if a["id"] == b["id"] and a.get("tipo") == "estirar":
                b["x"], b["ancho"] = str(a["x"]), str(a["ancho"])
            elif a["id"] == b["id"] and a.get("tipo") == "barra":
                b["x"], b["y"] = str(a["x"]), str(a["y"])
            elif a.get("tipo") == "grupo" and a["tipos"].get(b["id"]) == "barra":
                x0, y0 = a["inicio"][b["id"]]
                b["x"], b["y"] = str(x0 + a["x"] - a["x0"]), str(y0 + a["y"] - a["y0"])
            if mat_barras and b["id"] in mat_barras:
                vx = float(Fraction(b["x"])) + mat_barras[b["id"]]
                b["x"] = str(int(vx)) if vx == int(vx) else str(vx)
        return out

    def reconstruir(self) -> None:
        """Rehace la estructura que se dibuja (Vista) a partir del modelo y las posiciones actuales."""
        ed = self.ed
        lay = self.layout()
        comentarios = ed.comments()
        hay_com_etapa = bool(comentarios) and any(s["id"] in comentarios for s in ed.model["steps"])
        self.vista = Vista(
            ed.model["id"], self.titulo, "", lambda: (ed.model, lay), self.opciones,
            hidden=ed.hidden_labels(), bars=self._barras(), link_styles=self.estilos_enlaces(),
            draft_actions=self._borradores(), action_layouts=ed.action_layouts(),
            comments=comentarios, orientations=ed.transition_orientations(),
            con_enlaces=not hay_com_etapa,
        )
        self.M = self.vista.model
        self._base_vista = (ed.model, ed.presentation)  # de qué documentos viene M (ver `_fotograma`)
        self._vista_limpia = (not self.arrastre, self.titulo, dict(self.opciones))
        orden_acciones.aplicar_vista(self.M, ed)
        cambio_comillas = quitar_comillas_vista(self.M)
        if hay_com_etapa and any(s.get("comment") for s in self.M["steps"]):
            self.M["_recalcular_links"] = True
        elif cambio_comillas or (hay_com_etapa and "links" not in self.M):
            # el ancho de las cajas cambió o se aplazó el trazado
            geo_enlaces.recalcular(self.M)
        else:
            geo_enlaces.fijar(self.M)
        self.M["annotations"] = self.ed.annotations()
        if self.arrastre:
            a = self.arrastre
            mat_notas = a.get("mat_notas") or {}
            for n in self.M["annotations"]:
                if a.get("tipo") in ("anotacion","tamano_anotacion") and a["id"] == n["id"]:
                    n.update({k:a[k] for k in ("x","y","width","height") if k in a})
                elif a.get("tipo") == "grupo" and n["id"] in a["inicio"]:
                    x, y = a["inicio"][n["id"]]
                    n.update(x=x + a["x"] - a["x0"] + mat_notas.get(n["id"], 0.0), y=y + a["y"] - a["y0"])
                elif n["id"] in mat_notas:
                    n.update(x=n["x"] + mat_notas[n["id"]])
        self.nombres = self.M.get("names", {})
        self._marcos_vacios(lay)
        self._vista_sin_distribuir = self.M
        self.M = vista_con_comentarios(self.M, ignorar_marcos=self._marcos_arrastrados())
        vivos = set(posiciones(self.M)) | {d["id"] for d in self.M.get("drafts", [])} | {e["id"] for e in enlaces(self.M)} | {b["id"] for b in self.M.get("bars", [])}
        vivos |= {n["id"] for n in self.M.get("annotations",[])}
        self.nombres.update({n["id"]:("Texto" if n["kind"] == "text" else n.get("name","Imagen")) for n in self.M.get("annotations",[])})
        self.nombres.update({b["id"]: b["label"] for b in self.M.get("bars", [])})  # los avisos de una barra la llaman «Simultaneidad 2»
        # Los parciales con marco (un recinto, una expansión) también se seleccionan.
        vivos |= parciales_con_caja(self.M)
        vivos |= {f["id"] for f in ed.model["forces"]}  # y las órdenes de forzado
        vivos |= {a["id"] for a in ed.model["actions"]} | {d["id"] for d in ed.draft_actions()}
        vivos |= {f"enlaceacc:{s['id']}" for s in self.M["steps"]
                  if s["actions"] or any(d.get("etapa") == s["id"] for d in self.M.get("draftActions", []))}
        self.sel = [i for i in self.sel if i in vivos]
        if self.accion not in vivos:  # la acción señalada ya no existe (se deshizo, cambió de ID al completarse…)
            self.accion = None

    def _fotograma(self) -> None:
        """Un fotograma de un arrastre de etapas, transiciones, macroetapas, marcos o barras: el modelo y su significado no cambian,
        solo posiciones, así que no se rehace `Vista` (validar, huella, sesión) y se parte del `M` anterior, con las posiciones
        del arrastre, los estilos de los enlaces del grupo y los recorridos recalculados. Cualquier otro arrastre, o un `M` que no
        venga de los documentos de ahora, rehace la vista entera."""
        a, ed, base = self.arrastre, self.ed, self._base_vista
        tipo = a.get("tipo") if a else None
        simple = (
            tipo in (None, "marco", "barra", "estirar")
            or (tipo == "grupo" and set(a["tipos"].values()) <= {"nodo", "marco", "barra"})
        ) and not (a and a.get("mat_borradores"))
        if not simple or base is None or base[0] is not ed.model or base[1] is not ed.presentation or "links" not in self.M:
            self.reconstruir()
            return
        lay = self.layout()

        def en_su_sitio(lista: list[dict[str, Any]]) -> list[dict[str, Any]]:
            out = []
            for n in lista:
                p = lay.get(n["id"])
                out.append(n if p is None or (n["x"], n["y"]) == p else {**n, "x": p[0], "y": p[1]})
            return out
        M = dict(self._vista_sin_distribuir)
        M["steps"], M["macros"], M["transitions"] = (en_su_sitio(M[k]) for k in ("steps", "macros", "transitions"))
        if a and (mat_notas := a.get("mat_notas")):
            M["annotations"] = [
                {**n, "x": n["x"] + mat_notas[n["id"]]} if n["id"] in mat_notas else n
                for n in M.get("annotations", ())
            ]
        if a and (a.get("tipo") in ("estirar", "barra", "grupo") or a.get("mat_barras")):
            barras = {b["id"]: b for b in self._barras()}
            nuevas = []
            for b in M["bars"]:
                n = barras[b["id"]]
                pos = (float(Fraction(n["x"])), float(Fraction(n["y"])), float(Fraction(n["ancho"])))
                if pos == (b["x"], b["y"], b["ancho"]):
                    nuevas.append(b)
                else:
                    nuevas.append({**b, "x": pos[0], "y": pos[1], "ancho": pos[2]})
            M["bars"] = nuevas
        M["linkStyles"] = self.estilos_enlaces()
        M["partials"] = [p for p in M.get("partials", []) if not p.get("vacio")]  # (los marcos vacíos se vuelven a poner abajo)
        self.M = M
        hay_com_etapa = any(s.get("comment") for s in M["steps"])
        if hay_com_etapa:
            M.pop("links", None)
            M.pop("enlaces", None)
            M.pop("_enlaces_de", None)
            M["_recalcular_links"] = True
        else:
            geo_enlaces.recalcular(M)
        self._marcos_vacios(lay)
        self._vista_sin_distribuir = M
        self._vista_limpia = None
        self.M = vista_con_comentarios(M, ignorar_marcos=self._marcos_arrastrados())

    def _vista_al_dia(self) -> bool:
        base = self._base_vista
        return (
            base is not None
            and base[0] is self.ed.model
            and base[1] is self.ed.presentation
            and not self.arrastre
            and self._vista_limpia == (True, self.titulo, self.opciones)
        )

    def _marcos_arrastrados(self) -> frozenset[str]:
        a = self.arrastre
        if not a:
            return frozenset()
        if a.get("tipo") == "marco":
            return frozenset({a["id"]})
        if a.get("tipo") == "grupo":
            return frozenset(a.get("marcos", ()))
        return frozenset()

    def _marcos_vacios(self, lay: dict[str, tuple[float, float]] | None = None) -> None:
        """Un recinto sin etapas (el que acaba de crear «Añadir recinto…») no lo dibuja Vista, que solo lleva los parciales con
        etapas: aquí se anota en `M["partials"]` con `vacio`, para que el dibujo le ponga un marco vacío que se vea, se
        seleccione y reciba lo que se suelte dentro. Su esquina superior izquierda es la que se guardó en la presentación al
        crearlo (la posición del ID del parcial); sin ella, queda a la derecha de su encapsulante. Lo mismo para un grafcet
        parcial suelto sin etapas, que lleva el marco redondeado de los parciales. Si solo tiene transiciones, estas
        delimitan su marco. Si está vacío, el marco usa la posición guardada. Solo lo hace el editor: el banco y el
        simulador no dibujan un parcial sin etapas."""
        m = self.ed.model
        puestos = {p["id"] for p in self.M.get("partials", [])}
        jerarquicos = ({e["partialRef"] for e in m["hierarchy"]["enclosures"]}
                       | {x["partialRef"] for x in m["hierarchy"]["expansions"]})
        hay_sueltos = any(
            parte["id"] != self.raiz and parte["id"] not in puestos and parte["id"] not in jerarquicos
            for parte in m["partials"]
        )
        hay_recintos = any(e["partialRef"] not in puestos for e in m["hierarchy"]["enclosures"])
        if not hay_sueltos and not hay_recintos:
            return
        pos = posiciones(self.M)
        lay = self.layout() if lay is None else lay
        for parte in m["partials"]:
            pid = parte["id"]
            if pid == self.raiz or pid in puestos or pid in jerarquicos:
                continue
            if pid not in lay and not parte["transitionRefs"]:
                continue
            marco = {"id": pid, "label": parte["label"], "owner": parte.get("ownerRef"), "kind": "partial"}
            if pid in lay:
                x, y = lay[pid]
                marco.update(vacio=True, x=x, y=y)
            self.M.setdefault("partials", []).append(marco)
        huecos: dict[str, int] = {}
        for e in m["hierarchy"]["enclosures"]:
            pid, dueno = e["partialRef"], e["ownerStepRef"]
            parte = next((p for p in m["partials"] if p["id"] == pid), None)
            if pid in puestos or parte is None:
                continue
            k = huecos[dueno] = huecos.get(dueno, -1) + 1
            if pid in lay:
                x, y = lay[pid]
            elif dueno in pos:
                x = ajustar(pos[dueno][0] + RECINTO_DX + k * (VACIO_W + RECINTO_PASO) - SX)
                y = ajustar(pos[dueno][1] - H - 22)
            else:
                continue
            self.M.setdefault("partials", []).append({"id": pid, "label": parte["label"], "owner": parte.get("ownerRef"),
                                                      "kind": "enclosure", "ownerStep": dueno, "vacio": True, "x": x, "y": y})

    def cambia(self, reconstruir: bool = True, emitir: bool = True) -> None:
        """Avisa de un cambio: rehace la vista (si `reconstruir`) y emite `cambiado`, que refresca la ventana. Con `emitir` falso no
        emite: quien llama lo hará él, una sola vez, cuando acabe de poner su mensaje."""
        if self.vigencia_aviso.cambio():
            self._mensaje, self.mensaje_info = "", False
        if reconstruir and not self._vista_al_dia():
            self.reconstruir()
        self.control_solapes.actualizar(self)
        if emitir:
            self.cambiado.emit()

    def anotacion(self, ident):
        return next((n for n in self.M.get("annotations",[]) if n["id"] == ident),None)

    def poner_anotacion(self, tipo, p):
        datos = {"text": "Texto", "font": "Arial", "size": 18, "color": "#172e4d"}
        if tipo == "imagen":
            try:
                datos = importar_imagen(self.diagrama.window() if self.diagrama else None)
            except (OSError, ValueError) as exc:
                self.informar(str(exc))
                return None
            if datos is None:
                return None
        parcial = self.parcial_en(p)
        x, y = self._modelo_en(p, parcial)
        if not self._nota_cabe(x, y, datos.get("width", TEXTO_W), datos.get("height", TEXTO_H)):
            self.informar(MSG_SOLAPE)  # encima de otro elemento: no se pone
            self.cambiado.emit()
            return None
        ident = self.ed.add_annotation(
            "text" if tipo == "texto" else "image", (x, y), partialRef=parcial, **datos,
        )
        self.sel = [ident]
        self.accion = None
        self.cambia()
        return ident

    def editar_anotacion(self, ident):
        nota = self.anotacion(ident)
        if nota is None:
            return
        ventana = self.diagrama.window() if self.diagrama else None
        try:
            datos = editar_texto(nota, ventana) if nota["kind"] == "text" else importar_imagen(ventana)
        except (OSError, ValueError) as exc:
            self.informar(str(exc))
            return
        if datos is None:
            return
        motivo = self._atomico(
            "editar anotación", lambda: self._editar_anotacion_sin_solape(ident, nota, datos),
            hueco=False, vista_al_final=True, emitir=False,
        )
        if motivo:
            self.rechazar(motivo, ident)
        self.cambiado.emit()

    def parcial_en(self, p: QPointF) -> str:
        """El parcial en cuyo marco cae el punto del dibujo (el más pequeño, si hay varios). La expansión de una macroetapa
        no se dibuja con marco, pero cuenta como el rectángulo de sus etapas y transiciones. Si no cae en ningún marco pero
        sí en el margen que se le da a un parcial que no es el raíz (MARGEN_SUELTA, a su derecha y debajo: sitio para la etapa
        o la transición que sigue), es de ese parcial; con varios márgenes a la vez, el del más cercano. El margen nunca
        quita lo que cae dentro del marco de otro parcial. En cualquier otro punto, el raíz."""
        x, y, cajas = p.x(), p.y(), cajas_parciales(self.M)
        dentro = [((b["x1"] - b["x0"]) * (b["y1"] - b["y0"]), pid) for pid, b in cajas.items()
                  if b["x0"] <= x <= b["x1"] and b["y0"] <= y <= b["y1"]]
        if dentro:
            return min(dentro)[1]
        cerca = [(max(0.0, x - b["x1"]) ** 2 + max(0.0, y - b["y1"]) ** 2,  # lo que dista del marco; el más cercano manda
                  (b["x1"] - b["x0"]) * (b["y1"] - b["y0"]), pid)
                 for pid, b in cajas.items()
                 if pid != self.raiz and b["x0"] <= x <= b["x1"] + MARGEN_SUELTA and b["y0"] <= y <= b["y1"] + MARGEN_SUELTA]
        return min(cerca)[2] if cerca else self.raiz

    def parcial_de(self, ident: str) -> str:
        """El parcial de una etapa, una transición o una macroetapa (el raíz si no se conoce)."""
        m = self.ed.model
        for x in m["steps"] + m["transitions"] + m["hierarchy"]["macros"]:
            if x["id"] == ident:
                return x["partialRef"]
        return self.raiz

    def _pasos(self) -> set[str]:
        """Las etapas y las macroetapas: lo que se enlaza con las transiciones como una etapa."""
        return {s["id"] for s in self.M["steps"]} | {x["id"] for x in self.M.get("macros", [])}

    def _referencia_etapa_en(self, p: QPointF, parcial: str) -> list[str] | None:
        """Etapas de referencia para numerar una etapa suelta en `p`: las del recinto/parcial si no es el raíz, o las
        del GRAFCET conexo cuyo entorno contiene `p` en el raíz; None si cae en un sitio vacío."""
        m = self.ed.model
        if parcial != self.raiz:
            return [s["id"] for s in m["steps"] if s["partialRef"] == parcial]
        pasos_raiz = {s["id"] for s in m["steps"] if s["partialRef"] == parcial}
        trans_raiz = [t for t in m["transitions"] if t["partialRef"] == parcial]
        macros_raiz = {x["id"] for x in m["hierarchy"]["macros"] if x["partialRef"] == parcial}
        nodos = pasos_raiz | {t["id"] for t in trans_raiz} | macros_raiz
        if not nodos:
            return None
        vecinos: dict[str, set[str]] = {nid: set() for nid in nodos}
        for t in trans_raiz:
            tid = t["id"]
            for ref in t["preRefs"] + t["postRefs"]:
                if ref in nodos:
                    vecinos[tid].add(ref)
                    vecinos[ref].add(tid)
        for d in m.get("draftLinks", []):
            a, b = d["fromRef"], d["toRef"]
            if a in nodos and b in nodos:
                vecinos[a].add(b)
                vecinos[b].add(a)
        pos = posiciones(self.M)
        vistos: set[str] = set()
        candidatas: list[tuple[float, list[str]]] = []
        x, y, margen = p.x(), p.y(), H + MARGEN_SUELTA
        for inicio in nodos:
            if inicio in vistos:
                continue
            comp, pila = [], [inicio]
            vistos.add(inicio)
            while pila:
                actual = pila.pop()
                comp.append(actual)
                for vec in vecinos[actual]:
                    if vec not in vistos:
                        vistos.add(vec)
                        pila.append(vec)
            pts = [pos[i] for i in comp if i in pos]
            if not pts:
                continue
            x0, x1 = min(pt[0] for pt in pts) - margen, max(pt[0] for pt in pts) + margen
            y0, y1 = min(pt[1] for pt in pts) - margen, max(pt[1] for pt in pts) + margen
            if x0 <= x <= x1 and y0 <= y <= y1:
                candidatas.append(((x1 - x0) * (y1 - y0), [i for i in comp if i in pasos_raiz]))
        return min(candidatas, key=lambda item: item[0])[1] if candidatas else None

    def _dx_parcial(self, parcial: str) -> float:
        """Desplazamiento horizontal que aplicó la separación de recuadros al parcial indicado."""
        return float(self.M.get("_dx_parcial", {}).get(parcial, 0.0))

    def _x_en_parcial(self, x_dib: float, parcial: str) -> float:
        """Convierte una X del dibujo (sin SX) a coordenada del modelo dentro de `parcial`."""
        dx = self._dx_parcial(parcial)
        return ajustar(x_dib - dx) if dx else x_dib

    def _modelo_en(self, p: QPointF, parcial: str) -> tuple[int, int]:
        """Punto del modelo para un punto del dibujo `p` dentro de `parcial`."""
        dx = self._dx_parcial(parcial)
        if dx:
            return ajustar(p.x() - SX - dx), ajustar(p.y())
        return self._modelo(p)

    def _pos_modelo_de(self, ident: str) -> tuple[float, float]:
        """Posición (x, y) del modelo sin distribuir de un elemento ya dibujado."""
        px, py = posiciones(self._vista_sin_distribuir)[ident]
        return px - SX, py

    def poner_etapa(self, p: QPointF, inicial: bool = False, tipo: str = "ordinary") -> str:
        """Una etapa (o, con `tipo` «enclosing», una encapsulante) en el punto dado, en el parcial de su marco."""
        parcial = self.parcial_en(p)
        etiqueta = etiqueta_etapa_nueva(self.ed.model, self._referencia_etapa_en(p, parcial))
        nombre = ""
        with self.ed.group("colocar encapsulante"):
            sid = self.ed.add_step(parcial, etiqueta, inicial, tipo, at=self._modelo_en(p, parcial))
            if tipo == "enclosing":
                self.reconstruir()
                nombre = self._nombre_recinto_libre()
                self._crear_recinto(sid, nombre)
        self.sel = [sid]
        self.cambia(emitir=not nombre)
        if nombre:
            self.informar(self._aviso_primer_recinto(sid, nombre))
            self.cambiado.emit()
        return sid

    def poner_transicion(self, p: QPointF, pedir: bool = False) -> str:
        """Una transición sin receptividad (pendiente: D-EXP-PENDIENTE) en el punto dado, en el parcial de su marco. La
        receptividad se escribe después, en el panel de propiedades o con doble clic."""
        parcial = self.parcial_en(p)
        visibles = self.etiquetas_visibles()
        tid, _ = self.ed.add_transition(parcial, "", at=self._modelo_en(p, parcial), label_visible=visibles)
        self.sel = [tid]
        self.cambia()
        if pedir:
            self.pedir_condicion(tid)
        return tid

    def nombre(self, ident: str) -> str:
        """Nombre visible de un elemento o de un enlace («E0 → t1»)."""
        barra_ = next((b for b in self.M.get("bars", []) if b["id"] == ident), None)
        if barra_:
            return barra_["label"]
        if self.es_orden_suelta(ident):
            return f"orden de forzado {self._texto_orden(self._borrador(ident), self._nombres_vivos())}"
        if self._es_borrador(ident) or any(a["id"] == ident for a in self.ed.model["actions"]):
            d = self.datos_accion(ident)
            return f"acción {d['variable'] or '?'}" + ("" if self._es_borrador(ident) else
                                                      f" ({self.nombres.get(self.ed.get(ident)['stepRef'], '')})")
        if ident.startswith("enlaceacc:"):
            sid = ident.split(":", 1)[1]
            return f"enlace de las acciones de la etapa {self._nom(sid)}"
        if any(p["id"] == ident for p in self.ed.model["partials"]):  # un parcial con marco: «recinto G1» o «expansión de M1»
            rol = self.ed.partial_roles()[ident]
            if rol["kind"] == "enclosure":
                return f"recinto {self._nom(ident)}"
            if rol["kind"] == "expansion":
                return f"expansión de {self._nom(rol['macro'])}"
        if "|" in ident:
            tid, sid, rol = ident.split("|")
            if rol == "barra":
                b = next((b for b in self.M.get("bars", []) if b["id"] == tid), None)
                return f"{self._nom(sid)} — {b['label'] if b else 'barra'}"
            a, b = (sid, tid) if rol == "pre" else (tid, sid)
            return f"{self._nom(a)} → {self._nom(b)}"
        return self._nom(ident)

    def poner_barra(self, p: QPointF, tipo: str) -> str:
        """Una barra de simultaneidad (Y, doble trazo) o de alternativa (O, trazo simple) centrada en el punto dado."""
        x, y = self._modelo(p)
        bid = self.ed.add_bar(tipo, (ajustar(x - 60), y))
        self.sel = [bid]
        self.cambia()
        return bid

    def renombrar(self, ident: str, nuevo: str) -> str | None:
        """Cambia la etiqueta de una etapa o transición; devuelve el motivo si no se pudo. La de una etapa admite `MAX_ETIQUETA_ETAPA` caracteres
        (más no cabe en su cuadro); lo ya guardado con más se abre y se dibuja como siempre."""
        if len(nuevo) > MAX_ETIQUETA_ETAPA and any(s["id"] == ident for s in self.ed.model["steps"]):
            return f"El nombre de una etapa admite {MAX_ETIQUETA_ETAPA} caracteres como máximo; más no cabe en su cuadro."
        es_transicion = any(t["id"] == ident for t in self.ed.model["transitions"])
        if not nuevo and es_transicion:
            self.ed.clear_transition_label(ident)
            self.cambia()
            return None
        try:
            self.ed.rename(ident, nuevo, repetida=True)  # solo las transiciones admiten repetidas como borrador (P-IMP-118)
        except DiagnosticError as exc:
            self.parpadear([ident])
            return "; ".join(" ".join(filter(None, (self.sust(d.message), self.sust(d.correction))))
                             for d in exc.diagnostics)
        if es_transicion:
            self._notificar_textos_transicion(ident)
        else:
            self.cambia()
        return None

    def comentario(self, ident: str) -> str:
        """El comentario de un elemento (vacío si no tiene)."""
        return self.ed.comments().get(ident, "")

    def admite_comentario_accion(self, ident: str) -> bool:
        return any(a["id"] == ident for a in self.ed.model["actions"])

    def poner_comentario(self, ident: str, texto: str) -> None:
        """Pone el comentario de un elemento (vacío lo quita) como operación de vista que se deshace."""
        if texto.strip() == self.comentario(ident):
            return
        if ident not in self.nombres and not self.admite_comentario_accion(ident):
            return
        transicion = next((t for t in self.M["transitions"] if t["id"] == ident), None)
        if not texto.strip():
            self.ed.set_comment(ident, texto)
            self.cambia()
            return
        if transicion is None:
            motivo = self._atomico(
                "editar comentario", lambda: self._poner_comentario_sin_solape(ident, texto),
                hueco=False, vista_al_final=True, emitir=False,
            )
            if motivo:
                self.rechazar(motivo, ident)
            self.cambiado.emit()
            return
        if orientacion(transicion) not in EVOLUCION_HORIZONTAL:
            self.ed.set_comment(ident, texto)
            self._notificar_textos_transicion(ident)
            return
        vista_anterior = self.M
        with self.ed.group("editar comentario"):
            self.ed.set_comment(ident, texto)
            self.reconstruir()
            ajuste, _ = buscar_colocacion(
                self._vista_sin_distribuir, vista_anterior, self.M, ident, _Pintor.ancho, medida_comentario,
            )
            if ajuste:
                x, y = ajuste.centro
                self.ed.move(ident, x - SX, y)
                for lid, estilo in ajuste.estilos.items():
                    self.ed.set_link_style(lid, estilo)
                self.reconstruir()
        self._notificar_textos_transicion(ident, reconstruir=False)

    def tipo_etapa(self, sid: str, inicial: bool) -> None:
        self.ed.set_initial(sid, inicial)
        self.cambia()

    def etiquetas_visibles(self) -> bool:
        """El estado de «Etiquetas de transiciones» (menú Ver), derivado del dibujo: marcado si hay transiciones y todas dibujan su etiqueta."""
        ocultas = self.ed.hidden_labels()
        ids = [t["id"] for t in self.M["transitions"]]
        return bool(ids) and not any(i in ocultas for i in ids)

    def poner_etiquetas(self, visible: bool) -> None:
        """«Etiquetas de transiciones»: muestra u oculta la etiqueta de todas las transiciones, como una sola operación de deshacer. Es solo
        dibujo (`labelVisible` de la presentación): el modelo no cambia."""
        pos = posiciones(self.M)
        ocultas = self.ed.hidden_labels()
        cambiar = [t["id"] for t in self.M["transitions"] if (t["id"] in ocultas) == visible and t["id"] in pos]
        if not cambiar:
            return
        with self.ed.group("mostrar las etiquetas de las transiciones" if visible else "ocultar las etiquetas de las transiciones"):
            for tid in cambiar:
                self.ed.set_label_visible(tid, visible, (pos[tid][0] - SX, pos[tid][1]))
        self.cambia()

    def etiqueta_como_las_demas(self, tid: str, visibles: bool, at: tuple[float, float]) -> None:
        """La transición nueva nace como estén las demás: con la etiqueta a la vista si todas las demás la tienen (`visibles`, calculado antes de
        crearla) y oculta si no hay otras o alguna la oculta. Se llama dentro de la misma operación que la crea."""
        if visibles:
            self.ed.set_label_visible(tid, True, at)

    def proyecto(self) -> Project:
        project = copy.deepcopy(self.proyecto_base) if self.proyecto_base else new_project(self.ed.model["id"], self.titulo)
        add_document(project, self.ed.model)
        add_document(project, self.ed.presentation)
        return project

    def guardar(self, destino: Path) -> None:
        save_project(destino, self.proyecto())
        self.ruta = destino
        self.ed.dirty = False
