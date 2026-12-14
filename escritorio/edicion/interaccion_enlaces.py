"""Anclas libres, enlaces, vías manuales, saltos, retorno, giros y flechas."""
from __future__ import annotations

import copy
from typing import Any
from PySide6.QtCore import QPointF, QRectF
from grafcet.diagnostics import DiagnosticError
from ..geometria import enlaces as geo_enlaces
from ..geometria.acciones import acciones_etapa, extra as extra_accion
from ..geometria.base import REJILLA_Y, ajustar, separacion_transicion_etapa
from ..geometria.enlaces import IMAN
from ..geometria.orientacion import orientacion_automatica
from ..geometria.textos import rects_textos_t
from ..diagrama import SX, _Pintor, anclas, enlaces, posiciones
from .constantes import DY, RADIO_UNION, RADIO_UNION_MAX
from .utilidades import etiqueta_etapa_nueva


class _Enlaces:
    def estilos_enlaces(self) -> dict[str, Any]:
        a = self.arrastre
        if not a or a.get("tipo") not in ("flecha", "tramo", "grupo"):
            return dict(self.ed.link_styles())
        styles = copy.deepcopy(self.ed.link_styles())
        if a.get("tipo") in ("flecha", "tramo"):
            styles[a["id"]] = a["style"]
        elif a.get("tipo") == "grupo":
            # los enlaces con sus dos extremos en lo que se mueve llevan su recorrido manual (alturas y carril absolutos) con
            # ellos, como se guardará al soltar; los de un extremo solo se recalculan con la posición nueva
            styles.update(self._rutas_con_grupo(set(a["ids"]), a["x"] - a["x0"], a["y"] - a["y0"]))
        return styles

    def ajustar_flecha(self, **cambios: Any) -> None:
        if len(self.sel) != 1:
            return
        ident = self.sel[0]
        style = copy.deepcopy(self.ed.link_styles().get(ident, {}))
        style.setdefault("arrows", {}).setdefault(self.flecha, {}).update(cambios)
        self.ed.set_link_style(ident, style)
        self.cambia()

    def restablecer_flecha(self) -> None:
        """Quita el ajuste manual de la flecha elegida del enlace seleccionado (el recorrido se recoloca a mano)."""
        if len(self.sel) != 1:
            return
        ident = self.sel[0]
        style = copy.deepcopy(self.ed.link_styles().get(ident, {}))
        style.get("arrows", {}).pop(self.flecha, None)
        self.ed.set_link_style(ident, style)
        self.cambia()

    def _ancla_libre(self, a: dict[str, Any]) -> bool:
        """Si el punto de unión `a` (de `anclas`) está libre: una transición, sin etapa anterior (arriba) o siguiente
        (abajo); una etapa, sin transición que llegue a ella (arriba) o salga de ella (abajo) y, a la derecha, sin acciones;
        el de una acción suelta, siempre."""
        M, ident, lado = self.M, a["id"], a["lado"]
        t = next((t for t in M["transitions"] if t["id"] == ident), None)
        if t is not None:
            return not t["pre" if lado == "arriba" else "post"]
        if lado == "izq":
            return True
        if lado == "der":
            return not any(s["id"] == ident and s["actions"] for s in M["steps"]) and not any(
                d.get("etapa") == ident for d in M.get("draftActions", []))
        clave = "post" if lado == "arriba" else "pre"
        return not any(ident in u[clave] for u in M["transitions"])

    def _par_union(self, a: dict[str, Any], b: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]] | None:
        """Los dos puntos, en el orden de `unir` (el que emite, de abajo, primero), si forman un par válido: salida de
        transición con entrada de etapa, salida de etapa con entrada de transición, o el punto de una acción suelta con el
        de las acciones de una etapa. Cualquier otro: None."""
        pasos, trans = self._pasos(), {t["id"] for t in self.M["transitions"]}
        for x, y in ((a, b), (b, a)):
            if x["lado"] == "izq" and y["lado"] == "der" and y["id"] in pasos and x["id"] not in pasos | trans:
                return x, y
            if x["lado"] == "abajo" and y["lado"] == "arriba" and (
                    (x["id"] in trans and y["id"] in pasos) or (x["id"] in pasos and y["id"] in trans)):
                return x, y
        return None

    def _hueco_etapa_transicion(self, tid: str | None, sid: str) -> int:
        """Separación vertical en rejilla entre una transición y una etapa o barra."""
        abajo_t = 0.0
        arriba_s = 0.0
        if tid is not None:
            t = next((u for u in self.M["transitions"] if u["id"] == tid), None)
            if t is not None:
                pos = posiciones(self.M)
                if tid in pos:
                    tx, ty = pos[tid]
                    etq, cond = rects_textos_t(t, tx, ty, _Pintor.ancho)
                    abajo_t = max(
                        [0.0] + [rect.bottom() - ty for rect in (etq, cond) if rect is not None]
                    )
        etapa = next((s for s in self.M["steps"] if s["id"] == sid), None)
        if etapa is not None:
            arriba_s = max((extra_accion(a)[0] for a in acciones_etapa(self.M, etapa)), default=0)
        return separacion_transicion_etapa(abajo_t, arriba_s)

    def _colocar_junto_a_union(
        self, nuevo: str, otro: str, signo: int, alinear: bool, separar: bool,
    ) -> None:
        """Alinea en columna y/o ajusta la separación vertical de un elemento recién unido desde la paleta."""
        x_n, y_n = self._pos_modelo_de(nuevo)
        x_dest, y_dest = x_n, y_n
        if alinear:
            parcial = self.parcial_de(nuevo)
            if parcial == self.parcial_de(otro):
                pos_dib = posiciones(self.M)
                pos_sin = posiciones(self._vista_sin_distribuir)
                if nuevo in pos_dib and otro in pos_dib and otro in pos_sin:
                    dx_otro = pos_dib[otro][0] - pos_sin[otro][0]
                    extra_dx = dx_otro - self._dx_parcial(parcial)
                    if abs(extra_dx) > 1e-6:
                        x_o, _ = self._pos_modelo_de(otro)
                        if abs(pos_dib[nuevo][0] - pos_dib[otro][0]) <= RADIO_UNION:
                            x_dest = x_o
                        else:
                            x_dest = ajustar(x_n - extra_dx)
        if separar:
            _, y_o = self._pos_modelo_de(otro)
            if signo > 0:
                hueco = self._hueco_etapa_transicion(otro, nuevo) if nuevo in self._pasos() else DY
            else:
                hueco = self._hueco_etapa_transicion(nuevo, otro) if otro in self._pasos() else DY
            y_dest = y_o + signo * hueco
        if x_dest != x_n or y_dest != y_n:
            self.ed.move(nuevo, x_dest, y_dest)

    def _unir_cercanos(
        self,
        ids: set[str],
        *,
        vista_actual: bool = False,
        alinear: bool = False,
        separar: bool = False,
        empujar: bool = True,
        y_suelta: float | None = None,
    ) -> bool:
        """Une el par de puntos libres compatibles más cercano, dentro del mismo paso de deshacer."""
        if not vista_actual and not self._vista_al_dia():
            self.reconstruir()
        radio = min(RADIO_UNION / self._zoom(), RADIO_UNION_MAX)
        pos = posiciones(self.M)
        borradores = self.M.get("draftActions", [])
        presentes = set(pos) | {d["id"] for d in borradores}
        propios = [a for i in ids if i in presentes for a in anclas(self.M, i, pos) if self._ancla_libre(a)]
        if not propios:
            return False
        margen = radio + 80.0
        xmin = min(p["pos"].x() for p in propios) - margen
        xmax = max(p["pos"].x() for p in propios) + margen
        ymin = min(p["pos"].y() for p in propios) - margen
        ymax = max(p["pos"].y() for p in propios) + margen
        cercanos = [
            i for i, (cx, cy) in pos.items()
            if i not in ids and xmin <= cx <= xmax and ymin <= cy <= ymax
        ]
        for d in borradores:
            did = d["id"]
            if did not in ids and not d.get("etapa") and d.get("cabeza", True):
                dx, dy = d["x"] + SX, d["y"]
                if xmin <= dx <= xmax and ymin <= dy <= ymax:
                    cercanos.append(did)
        ajenos = [a for i in cercanos for a in anclas(self.M, i, pos)]
        menor = radio * radio
        mejor = None
        for punto in propios:
            for otro in ajenos:
                diferencia = punto["pos"] - otro["pos"]
                dx, dy = diferencia.x(), diferencia.y()
                if y_suelta is not None and punto["id"] in pos:
                    dy_suelta = dy + y_suelta - pos[punto["id"]][1]
                    dy = min(abs(dy), abs(dy_suelta))
                distancia = dx ** 2 + dy ** 2
                if distancia > menor or (distancia == menor and mejor is not None):
                    continue
                par = self._par_union(punto, otro)
                if par and self._ancla_libre(otro):
                    menor, mejor = distancia, par
        if mejor is None:
            return False
        if (alinear or separar) and {mejor[0]["lado"], mejor[1]["lado"]} == {"abajo", "arriba"}:
            a, b = mejor
            if a["id"] in ids and b["id"] not in ids:
                self._colocar_junto_a_union(a["id"], b["id"], -1, alinear, separar)
            elif b["id"] in ids and a["id"] not in ids:
                self._colocar_junto_a_union(b["id"], a["id"], 1, alinear, separar)
        if mejor[0]["lado"] == "izq":
            return self.unir_accion(mejor[0]["id"], mejor[1]["id"], empujar=empujar)
        return self.conectar(mejor[0]["id"], mejor[1]["id"], empujar=empujar)

    @staticmethod
    def _num(v: float) -> str:
        return str(int(v)) if v == int(v) else str(v)

    def _pegar_a_paralelo(self, valor: float, vertical: bool, propio: str, rango: tuple[float, float]) -> float:
        return geo_enlaces.pegar_a_paralelo(enlaces(self.M), valor, vertical, propio, rango)

    def _arrastre_tramo(self, enlace: str, p: QPointF) -> dict[str, Any] | None:
        """Agarrar el cuerpo de un enlace y arrastrar mueve el tramo de su recorrido que se agarra (como su tirador, sin
        seleccionarlo antes): None si el punto no cae en un tramo movible (el primero y el último, que unen con la etapa o la
        transición, no se mueven; un enlace recto no tiene ninguno): entonces solo se selecciona."""
        tramo = geo_enlaces.tramo_en(enlaces(self.M), enlace, p.toTuple())
        if tramo is None:
            return None
        pts, marca = tramo
        return self._iniciar_arrastre_tramo(enlace, pts, marca, p)

    def _iniciar_arrastre_tramo(self, enlace, pts, marca, p):
        tid = enlace.split("|")[0]
        return {"id": enlace, "tipo": "tramo", "pts": pts, "handle": marca, "movido": False, "start": p,
                "style": copy.deepcopy(self.ed.link_styles().get(enlace, {})), "vista0": self.M, "movimientos": {},
                **self._preparar_materializacion([tid])}

    def _mover_tramo(self, a, p):
        marca = a["handle"]
        ruta = a["style"].get("route")
        anterior = a.setdefault("tramos0", (ruta or {}).get("tramos", {})) if marca.get("orient") else None
        tid, etapa, rol = a["id"].split("|")
        if rol == "pre" and not marca.get("orient"):
            base = geo_enlaces.transicion_base_rama(self.M, etapa, tid)
            marca = {**marca, "rama": True, "base_rama": base}

        def alinear(valor, vertical, rango):
            return self._pegar_a_paralelo(valor, vertical, a["id"], rango)

        ajustada = geo_enlaces.ajustar_tramo(a["pts"], marca, ruta, anterior, p.toTuple(), alinear)
        if ajustada is None:
            return
        resultado = geo_enlaces.seguir_transicion(a["vista0"], a["id"], a["pts"], marca, anterior, ajustada)
        if resultado is None:
            return
        dx, a["style"]["route"] = resultado
        a["movimientos"] = {}
        if dx:
            if "pos0" not in a:
                a["pos0"] = self._pos_modelo_de(tid)
            x, y = a["pos0"]
            a["movimientos"][tid] = (x + dx, y)

    def _barra(self, ident: str | None) -> dict[str, Any] | None:
        return next((b for b in self.M.get("bars", []) if b["id"] == ident), None)

    def _rutas_con_grupo(self, ids: set[str], dx: float, dy: float) -> dict[str, dict[str, Any]]:
        return geo_enlaces.rutas_con_grupo(self.ed.link_styles(), ids, dx, dy)

    def _enlace_del_punto(self, origen: dict[str, Any], destino: dict[str, Any]) -> str | None:
        """Soltar la salida de una transición sobre la salida de otra que ya tiene su etapa siguiente (o la entrada sobre la
        entrada de una que ya tiene su etapa anterior) es unirse a ese enlace, como si se soltara sobre él: una convergencia
        (O) en esa etapa. Cerca del tallo de la transición, su punto de unión gana al enlace que sale de él (P-IMP-118).
        Devuelve el ID de ese enlace. Soltar en el propio punto lo gestiona `unir`."""
        ts = {t["id"] for t in self.M["transitions"]}
        if origen["id"] not in ts or destino["id"] not in ts or origen["lado"] != destino["lado"]:
            return None
        ini, fin = origen["id"], destino["id"]
        if origen["lado"] == "arriba":
            ini, fin = fin, ini
        if self._extremos_libres(ini, fin):
            return None
        rol = {"abajo": "post", "arriba": "pre"}.get(origen["lado"])
        propios = [e["id"] for e in enlaces(self.M) if e["tid"] == destino["id"] and e["rol"] == rol]
        return propios[0] if rol and len(propios) == 1 else None

    def unir_a_enlace(self, origen: dict[str, Any], enlace: str) -> None:
        """Arrastrar de un punto de unión al **enlace** de una transición con su etapa siguiente construye una rama
        (alternativa, O) que se une ahí: de una transición, su etapa siguiente pasa a ser la de ese enlace (la rama
        vuelve y lleva flecha hacia abajo); de una etapa, un salto de secuencia: una transición nueva de la etapa a
        la que llega el enlace, por el lado."""
        tid, sid, rol = enlace.split("|")
        src = origen["id"]
        recibe = origen["lado"] == "arriba"
        if recibe and rol == "pre":
            if any(t["id"] == src for t in self.M["transitions"]):
                self.conectar(sid, src)
            elif src != sid:
                self.saltar(sid, src)
            return
        if not recibe and rol == "pre" and src in self._pasos():  # una etapa a una transición que ya tiene etapa anterior
            self.conectar(src, tid)
        elif recibe or rol != "post":
            self.rechazar("Una rama se une a un enlace que llega a una etapa (de una transición a su etapa siguiente).",
                          src, enlace)
            self.cambiado.emit()
        elif any(t["id"] == src for t in self.M["transitions"]):
            self.conectar(src, sid)
        elif src == sid:
            self.rechazar("Una etapa no salta a sí misma.", src)
            self.cambiado.emit()
        elif src in self._pasos():
            self.saltar(src, sid)

    def crear_desde(self, origen: dict[str, Any], p: QPointF) -> str | None:
        """Arrastrar de un punto de unión a un hueco crea lo que sigue y lo enlaza: de una etapa, una transición (una rama
        nueva si ya tenía otra); de una transición, una etapa. Hacia arriba, lo que va antes."""
        base, abajo = origen["id"], origen["lado"] == "abajo"
        x_dib, _ = self._modelo(p)
        es_paso = base in self._pasos()  # una macroetapa se enlaza como una etapa
        t = next((t for t in self.ed.model["transitions"] if t["id"] == base), None)
        if t is not None and not abajo and t["preRefs"]:
            self.rechazar(f"«{self._nom(base)}» ya tiene una etapa anterior: "
                          "para otra más usa una barra de simultaneidad.", base)
            self.cambiado.emit()
            return None
        if not es_paso and t is None:
            self.rechazar("De una barra se enlaza con las etapas y transiciones existentes.", base)
            self.cambiado.emit()
            return None
        ed, parcial = self.ed, self.parcial_de(base)  # lo que nace de un elemento es de su parcial
        bx, by = posiciones(self.M)[base]
        en_eje = abs(p.x() - bx) <= IMAN
        if en_eje:
            x_dib = bx - SX
        if es_paso and not abajo:
            paso = -self._hueco_etapa_transicion(None, base)
        else:
            paso = DY if abajo else -DY
        y = by + paso
        salidas = self._salidas_rama(base) if abajo else []
        if salidas:
            x = self._columna_rama(base, salidas, y, x_dib)
        else:
            while self._ocupado(x_dib, y, margen=min(45, abs(paso)), origen=base):
                y += paso
            if en_eje:
                x = self._pos_modelo_de(base)[0]
            elif es_paso:
                dx = bx - posiciones(self._vista_sin_distribuir)[base][0]
                x = ajustar(x_dib - dx) if dx else x_dib
            else:
                x = self._x_en_parcial(x_dib, parcial)
        visibles = self.etiquetas_visibles()
        route_pre = None
        if es_paso and abajo:
            altura = self._altura_centrar_rama(base, (x, y))
            if altura is not None:
                route_pre = {"middleY": self._num(altura)}
        hechos = []

        def abrir():
            if es_paso:
                nuevo, _ = ed.add_transition(
                    parcial, "", [base] if abajo else [], [] if abajo else [base],
                    at=(x, y), label_visible=visibles, route_pre=route_pre,
                )
            else:
                refs = t["preRefs"] if abajo else t["postRefs"]
                nuevo = ed.add_step(
                    parcial, etiqueta_etapa_nueva(ed.model, refs), at=(x, y),
                    from_transition=base if abajo else None,
                    to_transition=None if abajo else base,
                )
            # y, si su otro punto queda muy cerca de uno libre compatible, también se une (P-IMP-114)
            self._unir_cercanos({nuevo})
            hechos.append(nuevo)
        motivo = self._atomico("abrir rama", abrir, hueco=False, piezas=lambda: set(hechos), emitir=False)
        if motivo:
            self._rechazar_enlace(motivo, base, base)
            return None
        nuevo, = hechos
        self.sel = [nuevo]
        self.informar("Rama abierta: " + ("escribe la receptividad en las propiedades (doble clic en la transición)." if es_paso else "etapa nueva."))
        self.cambiado.emit()
        return nuevo

    def _salidas_rama(self, origen: str) -> list[str]:
        transiciones = self.ed.model["transitions"]
        t = next((t for t in transiciones if t["id"] == origen), None)
        if t is not None:
            return t["postRefs"]
        return [t["id"] for t in transiciones if origen in t["preRefs"]]

    def _dx_salto(self, origen: str, destino: str) -> float:
        """Desplazamiento horizontal que recibirá una transición suelta entre `origen` y `destino`."""
        pos_sin = posiciones(self._vista_sin_distribuir)
        if pos_sin[origen][0] == pos_sin[destino][0]:
            return posiciones(self.M)[origen][0] - pos_sin[origen][0]
        return self._dx_parcial(self.parcial_de(origen))

    def _columna_rama(
        self, origen: str, salidas: list[str], y: float, preferida: float, alto: float = 46,
        *, dx: float | None = None,
    ) -> float:
        """Busca a ambos lados de la divergencia, empezando junto a la última rama."""
        pos = posiciones(self.M)
        eje = pos[origen][0] - SX
        columnas = [pos[i][0] - SX for i in salidas]
        izq, der = min(eje, *columnas), max(eje, *columnas)
        ultima = columnas[-1]
        lado = 1 if ultima > eje or (ultima == eje and preferida > eje) else -1
        ejes = [px - SX for px, _ in pos.values()]
        parcial = self.parcial_de(origen)
        despl = self._dx_parcial(parcial) if dx is None else dx
        while True:
            izq, der = ajustar(izq - 160), ajustar(der + 160)
            for x in (der, izq) if lado > 0 else (izq, der):
                huella = QRectF(x + SX - 23, y - 23, 46, alto)
                if all(abs(x - otro) >= 45 for otro in ejes) and self._libre(huella, parcial):
                    return ajustar(x - despl) if despl else x

    def _ocupado(self, x: float, y: float, margen: float = 45, *, origen: str | None = None) -> bool:
        """Busca otros nodos dentro del margen horizontal y vertical del punto del modelo."""
        return any(
            ident != origen and abs(px - SX - x) < margen and abs(py - y) < margen
            for ident, (px, py) in posiciones(self.M).items()
        )

    def _insertar_entre(self, origen: str, destino: str, crear_etapa: bool) -> None:
        """Completa la alternancia bajo el origen, como una sola operación de deshacer."""
        ed = self.ed
        parcial = self.parcial_de(origen)
        if origen == destino or parcial != self.parcial_de(destino):
            self._rechazar_enlace("Une dos elementos distintos del mismo grafcet parcial.", origen, destino)
            return
        if crear_etapa:
            t = next(t for t in self.M["transitions"] if t["id"] == destino)
            if t["pre"] or t.get("preDib") or t.get("simulPre"):
                self._rechazar_enlace("La entrada de la transición ya está unida a una etapa.", origen, destino)
                return
        pos = posiciones(self.M)
        x_dib = pos[origen][0] - SX
        y = pos[origen][1] + DY
        salidas = self._salidas_rama(origen)
        dx = None if crear_etapa else self._dx_salto(origen, destino)
        if salidas:
            x = self._columna_rama(origen, salidas, y, pos[destino][0] - SX, dx=dx)
        elif self._ocupado(x_dib, y, margen=DY, origen=origen):
            # El lugar natural ya lo ocupa otra rama. Se deja intacta y se abre sitio por el lado.
            izquierda = min(x_dib, pos[destino][0] - SX)
            candidatos = (izquierda - 160 * i for i in range(1, len(pos) + 2))
            elegida = next(c for c in candidatos if not self._ocupado(c, y, origen=origen))
            despl = self._dx_parcial(parcial) if dx is None else dx
            x = ajustar(elegida - despl) if despl else elegida
        else:
            x, _ = self._pos_modelo_de(origen)
        def insertar():
            if crear_etapa:
                t_orig = next(t for t in ed.model["transitions"] if t["id"] == origen)
                t_dest = next(t for t in ed.model["transitions"] if t["id"] == destino)
                refs = t_orig["preRefs"] or t_dest["postRefs"]
                nuevo = ed.add_step(
                    parcial, etiqueta_etapa_nueva(ed.model, refs), at=(x, y),
                    from_transition=origen, to_transition=destino,
                )
                self._ajustar_orientacion((destino,) if salidas else (origen, destino), reconstruir_final=False)
            else:
                nuevo, _ = ed.add_transition(
                    parcial, "", [origen], [destino], at=(x, y), label_visible=self.etiquetas_visibles(),
                )
                self._ajustar_orientacion((nuevo,), despejar_rama=True, reconstruir_final=False)
                self._centrar_rama(origen, nuevo, (x, y))
            self.sel = [nuevo]

        motivo = self._atomico(
            "insertar elemento intermedio", insertar, hueco=False, vista_actual=True,
            emitir=False, piezas=lambda: {origen, *self.sel},
        )
        if motivo:
            self._rechazar_enlace(motivo, origen, destino)
            return
        texto = ("Etapa nueva entre las dos transiciones." if crear_etapa
                 else "Escribe la receptividad de la transición nueva.")
        self.informar(texto)
        self.cambiado.emit()

    def _extremos_libres(self, origen: str, destino: str) -> bool:
        transiciones = {t["id"]: t for t in self.M["transitions"]}
        a, b = transiciones[origen], transiciones[destino]
        return not (a["post"] or a.get("postDib") or a.get("simulPost")
                    or b["pre"] or b.get("preDib") or b.get("simulPre"))

    def _rechazar_enlace(self, motivo: str, origen: str, destino: str) -> None:
        self.rechazar(motivo, origen, destino)
        self.cambiado.emit()
        if self.diagrama is not None:
            pos = posiciones(self.M)
            if origen in pos and destino in pos:
                from ..trazo_rechazado import parpadear_trazo
                parpadear_trazo(self.diagrama, QPointF(*pos[origen]), QPointF(*pos[destino]))

    def saltar(self, origen: str, destino: str) -> str:
        """Salto de secuencia: una transición nueva (receptividad pendiente) de la etapa origen a la etapa destino, junto
        a las transiciones que se saltan."""
        parcial = self.parcial_de(origen)
        pos = posiciones(self.M)
        x_dib = min(pos[origen][0], pos[destino][0]) - SX - 160
        y = pos[origen][1] + DY
        dx = self._dx_salto(origen, destino)
        salidas = self._salidas_rama(origen)
        if salidas:
            x = self._columna_rama(origen, salidas, y, x_dib, dx=dx)
        else:
            x = ajustar(x_dib - dx) if dx else x_dib
            ocupados = {tuple(p) for p in self.layout().values()}
            while (x, y) in ocupados:
                x -= 160
        visibles = self.etiquetas_visibles()
        with self.ed.group("crear transición"):
            tid, _ = self.ed.add_transition(
                parcial, "", [origen], [destino], at=(x, y), label_visible=visibles,
            )
            self._ajustar_orientacion((tid,), despejar_rama=True, reconstruir_final=False)
            self._centrar_rama(origen, tid, (x, y))
        self.sel = [tid]
        tipo = "Repetición de secuencia" if pos[destino][1] <= pos[origen][1] else "Salto de secuencia"
        self.informar(tipo + ": escribe su receptividad en las propiedades (doble clic en ella).")
        self.cambia()
        return tid

    def _lado_en_barra(self, barra_: dict[str, Any], otro: dict[str, Any]) -> str:
        """Por qué lado de la barra queda unido el elemento `otro`: lo da su punto de unión, no la punta de la barra elegida ni
        dónde está dibujado. El punto de abajo del elemento emite hacia la barra (queda por `arriba` de ella) y el de arriba
        recibe de la barra (queda por `abajo`). Así una etapa encima de la barra se une por arriba si se arrastra desde su
        salida, aunque se suelte en la punta inferior de la barra (P-IMP-125), y por abajo si se arrastra a su entrada
        (un retorno o una divergencia hacia atrás, que se dibuja cruzando la barra). Sin punto de arriba o de abajo, manda la
        punta de la barra."""
        return {"abajo": "arriba", "arriba": "abajo"}.get(otro["lado"], barra_["lado"])

    def unir(self, origen: dict[str, Any], destino: dict[str, Any]) -> None:
        """Enlaza dos puntos de unión. Manda el punto del que se arrastra: el de abajo emite el enlace (va hacia el otro
        elemento) y el de arriba lo recibe (viene del otro). Si el enlace queda de abajo arriba, se dibuja con flecha. Con una
        barra, el lado lo da el punto de unión del elemento: el de abajo emite hacia la barra (queda por arriba de ella) y el de
        arriba recibe de ella (queda por abajo), sea cual sea la punta de la barra elegida y dónde esté dibujado
        (`_lado_en_barra`)."""
        if {origen["lado"], destino["lado"]} & {"izq", "der"}:  # una acción suelta con una etapa
            acc = next((x for x in (origen, destino) if x["lado"] == "izq"), None)
            otro = destino if acc is origen else origen
            if acc is not None and otro["lado"] != "izq" and any(s["id"] == otro["id"] for s in self.M["steps"]):
                self.unir_accion(acc["id"], otro["id"])
            else:
                self.rechazar("Una acción se une a una etapa, no a una transición, una barra ni otra acción.",
                              origen["id"], destino["id"])
                self.cambiado.emit()
            return
        ba, bb = self._barra(origen["id"]), self._barra(destino["id"])
        if ba and bb:
            self.rechazar("Una barra no se une a otra barra.", origen["id"], destino["id"])
            self.cambiado.emit()
        elif ba or bb:
            barra_, otro = (origen, destino) if ba else (destino, origen)
            lado = self._lado_en_barra(barra_, otro)
            self._unir_barra(barra_, otro, lado)
        elif origen["lado"] == "abajo":  # el punto de abajo emite el enlace
            self.conectar(origen["id"], destino["id"])
        else:  # el punto de arriba lo recibe: se arrastra de la entrada de un elemento a lo que va antes
            self.conectar(destino["id"], origen["id"])

    def _unir_barra(self, barra_, otro, lado):
        bid, ident = barra_["id"], otro["id"]
        resultado = []

        def crear():
            resultado.append(self.ed.bar_link(bid, lado, ident))

        motivo = self._atomico("enlazar barra", crear, hueco=False, piezas={bid, ident}, emitir=False)
        if motivo:
            self._rechazar_enlace(motivo, bid, ident)
            return
        diag, = resultado
        self.mensaje = f"{diag.code}: {self.sust(diag.message)}" if diag else ""
        if lado != barra_["lado"] and not diag:
            sentido = "sale hacia la barra" if lado == "arriba" else "recibe de la barra"
            self.informar(f"«{self._nom(ident)}» {sentido}: se ha unido por {lado}.")
        self.cambiado.emit()

    def flecha_visible(self, ident: str) -> bool | None:
        """Si el enlace `ident` se dibuja ahora con su flecha de recorrido; None si no es un enlace."""
        ruta = next((r for r in enlaces(self.M) if r["id"] == ident), None)
        return None if ruta is None else any(f["key"] == "flow" for f in ruta["arrows"])

    def alternar_flecha(self, ident: str) -> bool:
        """«Mostrar flecha» / «Quitar flecha» del enlace `ident`: fija a mano `linkStyles[ident].arrows.flow.visible` (sin la
        clave, la decide el programa: enlaces que suben, transiciones giradas). Una sola operación de deshacer; solo
        presentación. Devuelve si cambió algo."""
        visible = self.flecha_visible(ident)
        if visible is None:
            return False
        style = copy.deepcopy(self.ed.link_styles().get(ident, {}))
        style.setdefault("arrows", {}).setdefault("flow", {})["visible"] = not visible
        self.ed.set_link_style(ident, style)
        self.cambia()
        return True

    def orientacion_transicion(self, tid: str) -> str:
        """El sentido de la evolución a través de la transición: «abajo» (por defecto), «derecha», «arriba» o «izquierda»."""
        valor = self.ed.transition_orientations().get(tid, "abajo")
        return valor if valor in self.ed.TRANSITION_ORIENTATIONS else "abajo"

    def girar_transiciones(self, sentido: int | str, transiciones: list[str] | None = None) -> bool:
        """«Girar en sentido horario» (positivo, o «horario»/«derecha») o «antihorario» (negativo, o «antihorario»/«izquierda») las transiciones
        seleccionadas (o `transiciones`): el sentido de la evolución a través de la transición pasa al siguiente a derechas
        (como las agujas del reloj en pantalla) abajo → izquierda → arriba → derecha → abajo, o al anterior a izquierdas. El
        trazo se coloca perpendicular a la evolución y el texto sigue horizontal. Es una operación de vista (no cambia el
        modelo ni la simulación) y una sola de deshacer. Devuelve si giró algo."""
        paso = 1 if sentido in ("horario", "derecha", "der") or (isinstance(sentido, int) and sentido > 0) else -1
        ids = self._transiciones_sel(transiciones)
        if not ids:
            self.informar("Selecciona una transición para girarla.")
            self.cambiado.emit()
            return False
        orden = self.ed.TRANSITION_ORIENTATIONS
        nuevos = {i: orden[(orden.index(self.orientacion_transicion(i)) + paso) % len(orden)] for i in ids}
        motivo = self._atomico("girar las transiciones", lambda: self.ed.set_transition_orientations(nuevos), hueco=False)
        self._decir(motivo)
        if motivo:
            self.parpadear(ids)
        return motivo is None

    def _separar_ramas(self, origen: str, destino: str) -> tuple[str, float, float] | None:
        nueva = geo_enlaces.separar_ramas(self.ed.model["transitions"], posiciones(self.M), origen, destino)
        if nueva is None:
            return None
        ident, x_dib, y = nueva
        etapa = origen if ident == destino else destino
        t = next((x for x in self.ed.model["transitions"] if x["id"] == ident), None)
        otros = [s for s in (t["preRefs"] + t["postRefs"]) if s != etapa] if t is not None else []
        pos_sin = posiciones(self._vista_sin_distribuir)
        if otros and all(pos_sin.get(s, (None,))[0] == pos_sin[etapa][0] for s in otros):
            dx = posiciones(self.M)[etapa][0] - pos_sin[etapa][0]
            x = ajustar(x_dib - dx) if dx else x_dib
        else:
            x = self._x_en_parcial(x_dib, self.parcial_de(ident))
        self.ed.move(ident, x, y)
        return ident, x, y

    def _despejar_rama_horizontal(self, tid: str) -> None:
        """Si una transición horizontal recién creada coincide en altura con la transición del tallo, la sube a media altura."""
        t = next((x for x in self.ed.model["transitions"] if x["id"] == tid), None)
        if t is None or len(t["preRefs"]) != 1:
            return
        etapa = t["preRefs"][0]
        base = geo_enlaces.transicion_base_rama(self.M, etapa, tid)
        if base is None:
            return
        pos = posiciones(self.M)
        tx, ty = pos[tid]
        y_etapa = pos[etapa][1]
        if ty == y_etapa + DY:
            return
        salida = y_etapa + geo_enlaces.routing.H
        lo = salida + geo_enlaces.routing.TALLO_E
        hi = base - geo_enlaces.routing.TALLO_CORTO
        if lo > hi or ty < hi:
            return
        objetivo = ajustar((salida + base) / 2, REJILLA_Y)
        if not (lo <= objetivo <= hi):
            objetivo = round((lo + hi) / 2)
        x_dib = tx - SX
        ocupado = any(
            abs(px - SX - x_dib) < 45 and abs(py - objetivo) < 45
            for ident, (px, py) in pos.items() if ident != tid
        )
        if not ocupado:
            x_mod, _ = self._pos_modelo_de(tid)
            self.ed.move(tid, x_mod, objetivo)

    def _puede_ajustar_orientacion(self, t: dict[str, Any] | None, despejar_rama: bool) -> bool:
        """Si `orientacion_automatica` o `_despejar_rama_horizontal` pueden modificar esta transición."""
        if t is None:
            return False
        actual = self.orientacion_transicion(t["id"])
        if despejar_rama and actual in ("izquierda", "derecha") and len(t["preRefs"]) == 1:
            return True
        if actual == "arriba":
            return False
        return bool(t["preRefs"]) and bool(t["postRefs"])

    def _ajustar_orientacion(
        self, tids: Any, *, despejar_rama: bool = False, reconstruir_final: bool = True,
    ) -> bool:
        """Elige orientación vertical u horizontal según quiebros para las transiciones indicadas."""
        trans_por_id = {t["id"]: t for t in self.ed.model["transitions"]}
        ids = [tid for tid in tids if self._puede_ajustar_orientacion(trans_por_id.get(tid), despejar_rama)]
        if not ids:
            return False
        if not self._vista_al_dia():
            self.reconstruir()
        cambiado = False
        for tid in ids:
            nuevo = orientacion_automatica(self._vista_sin_distribuir, tid)
            if nuevo != self.orientacion_transicion(tid):
                self.ed.set_transition_orientation(tid, nuevo)
                for lid, st in list(self.ed.link_styles().items()):
                    if lid.startswith(f"{tid}|") and isinstance(st, dict) and "route" in st:
                        limpio = {k: v for k, v in st.items() if k != "route"}
                        self.ed.set_link_style(lid, limpio)
                cambiado = True
            if despejar_rama and nuevo in ("izquierda", "derecha"):
                self._despejar_rama_horizontal(tid)
                cambiado = True
        if cambiado and reconstruir_final:
            self.reconstruir()
        return cambiado

    def _ajustar_orientacion_tras_mover(self, movidos: set[str]) -> bool:
        """Reevalúa la orientación solo de las transiciones movidas respecto a alguno de sus extremos."""
        candidatas = [
            t["id"] for t in self.ed.model["transitions"]
            if t["id"] in movidos and not (set(t["preRefs"]) | set(t["postRefs"])) <= movidos
        ]
        return self._ajustar_orientacion(candidatas, reconstruir_final=False)

    def _altura_centrar_rama(self, etapa: str, destino: tuple[float, float], tid: str = "") -> float | None:
        pos = posiciones(self._vista_sin_distribuir)
        base = geo_enlaces.transicion_base_rama(self._vista_sin_distribuir, etapa, tid)
        return geo_enlaces.altura_rama(pos[etapa], (destino[0] + SX, destino[1]), base)

    def _centrar_rama(self, etapa: str, tid: str, destino: tuple[float, float]) -> None:
        altura = self._altura_centrar_rama(etapa, destino, tid)
        if altura is None or self.orientacion_transicion(tid) != "abajo":
            return
        ident = f"{tid}|{etapa}|pre"
        estilo = copy.deepcopy(self.ed.link_styles().get(ident, {}))
        estilo.setdefault("route", {})["middleY"] = self._num(altura)
        self.ed.set_link_style(ident, estilo)

    def conectar(self, origen: str, destino: str, *, empujar: bool = True) -> bool:
        """Une elementos alternos o inserta el elemento que falta entre dos del mismo tipo."""
        m = self.ed.model
        ids_t = {t["id"] for t in m["transitions"]}
        if (origen in ids_t and destino in ids_t) or (origen in self._pasos() and destino in self._pasos()):
            self._insertar_entre(origen, destino, origen in ids_t)
            return True
        t = next((t for t in m["transitions"] if t["id"] in (origen, destino)), None)
        if t is not None:
            v = next(v for v in self.M["transitions"] if v["id"] == t["id"])
            pre = destino == t["id"]
            refs, otra = (t["preRefs"], origen) if pre else (t["postRefs"], destino)
            if refs and otra not in refs and not v["simulPre" if pre else "simulPost"]:
                self._rechazar_enlace(
                    f"«{self._nom(t['id'])}» ya tiene una etapa {'anterior' if pre else 'siguiente'}: "
                    "varias en una misma transición son una simultaneidad; usa una barra de «Simultaneidad».",
                    origen, destino,
                )
                return False
        diagnosticos = []

        def crear():
            diagnosticos.append(self.ed.connect(origen, destino))
            movida = self._separar_ramas(origen, destino)
            tid_c = destino if destino in ids_t else origen if origen in ids_t else None
            if tid_c is not None:
                self._ajustar_orientacion((tid_c,), despejar_rama=True, reconstruir_final=False)
            if destino in ids_t and origen in self._pasos() and not v["simulPre"]:
                self._centrar_rama(origen, destino, tuple(movida[1:]) if movida else self.layout()[destino])

        motivo = self._atomico(
            "conectar", crear, hueco=False, piezas={origen, destino}, empujar=empujar, emitir=False,
        )
        if motivo and empujar:
            self._rechazar_enlace(motivo, origen, destino)
        if motivo:
            return False
        diag, = diagnosticos
        self.mensaje = f"{diag.code}: {self.sust(diag.message)}" if diag else ""
        self.cambiado.emit()
        return True

    def _crear_debajo(self, ident: str, extra: float) -> list[str] | None:
        """Lo que crea «Añadir debajo» bajo `ident`, `extra` más abajo de lo normal: sus ID (el último, lo que queda
        seleccionado), o None si no se puede añadir nada debajo (ya se avisó)."""
        x_dib, y_origen = posiciones(self.M)[ident]
        y = y_origen + extra + DY
        ed, parcial = self.ed, self.parcial_de(ident)  # lo de debajo es del parcial de lo seleccionado
        salidas = self._salidas_rama(ident)
        es_paso = ident in self._pasos()
        if salidas:
            x = self._columna_rama(ident, salidas, y, x_dib - SX, alto=46 + (DY if es_paso else 0))
        else:
            x, _ = self._pos_modelo_de(ident)
        if es_paso:
            visibles = self.etiquetas_visibles()
            route_pre = None
            if salidas:
                altura = self._altura_centrar_rama(ident, (x, y))
                if altura is not None:
                    route_pre = {"middleY": self._num(altura)}
            with ed.group("añadir debajo"):
                tid, _ = ed.add_transition(
                    parcial, "", [ident], at=(x, y), label_visible=visibles, route_pre=route_pre,
                )
                nid = ed.add_step(
                    parcial, etiqueta_etapa_nueva(ed.model, ident), at=(x, y + DY), from_transition=tid,
                )
            return [tid, nid]
        t_orig = next((t for t in self.ed.model["transitions"] if t["id"] == ident), None)
        if t_orig is not None:
            with ed.group("añadir debajo"):
                nid = ed.add_step(
                    parcial, etiqueta_etapa_nueva(ed.model, t_orig["preRefs"]), at=(x, y),
                    from_transition=ident,
                )
            return [nid]
        self.rechazar("No se puede añadir nada debajo de este elemento.", ident)
        self.cambiado.emit()
        return None

    def anadir_debajo(self) -> str | None:
        """Añade a la distancia estándar y aparta lo que ocupa el hueco, en un solo deshacer."""
        if len(self.sel) != 1 or self.sel[0] not in posiciones(self.M):
            self.mensaje = "Selecciona una etapa o una transición."
            self.cambiado.emit()
            return None
        ident = self.sel[0]
        nuevos = []

        def hacer():
            nuevos.extend(self._crear_debajo(ident, 0) or ())

        motivo = self._atomico(
            "añadir debajo", hacer, hueco=False, piezas=lambda: set(nuevos), emitir=False,
        )
        if motivo:
            self.rechazar(motivo, ident)
        elif nuevos:
            self.sel = [nuevos[-1]]
        self.cambiado.emit()
        return nuevos[-1] if nuevos and not motivo else None
