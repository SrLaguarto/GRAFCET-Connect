"""Geometría de corte por arrastre sobre una capa de Planos."""
from collections import defaultdict
from dataclasses import dataclass

from PySide6.QtWidgets import QGraphicsPathItem

from grafcet.routing import orientacion

from .diagrama import DATO_ELEMENTOS, Z_LINK, cajas_parciales, enlaces, rects_textos_t
from .geometria.base import H, barra, caja_barra, distancia_segmento, posiciones
from .geometria.enlaces import cajas_simultaneidad

AVISO_ELEGIR = "Mantén pulsado el clic y arrastra el ratón cruzando las líneas por donde quieras cortar (Esc cancela)"
AVISO_DIBUJO = "Por aquí se cortaría un símbolo, texto o divergencia"
AVISO_RECORRIDO = "Por aquí se cortaría un enlace que no puede continuar en otra hoja"
TOLERANCIA_CRUCE = 0.8


@dataclass(frozen=True)
class ResultadoRecorrido:
    altura: float | None
    etapa: str | None
    aviso: str
    arriba: list[str]
    abajo: list[str]
    enlaces_cortados: list[list[tuple[float, float]]]
    es_horizontal: bool = False


def _orientacion_2d(a, b, c):
    val = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if abs(val) <= 1e-9:
        return 0
    return 1 if val > 0 else -1


def _segmentos_cruzan(p1, p2, q1, q2, tol=TOLERANCIA_CRUCE):
    if max(p1[0], p2[0]) + tol < min(q1[0], q2[0]) or max(q1[0], q2[0]) + tol < min(p1[0], p2[0]):
        return False
    if max(p1[1], p2[1]) + tol < min(q1[1], q2[1]) or max(q1[1], q2[1]) + tol < min(p1[1], p2[1]):
        return False
    o1 = _orientacion_2d(p1, p2, q1)
    o2 = _orientacion_2d(p1, p2, q2)
    o3 = _orientacion_2d(q1, q2, p1)
    o4 = _orientacion_2d(q1, q2, p2)
    if o1 != o2 and o3 != o4:
        return True
    return min(
        distancia_segmento(p1, q1, q2),
        distancia_segmento(p2, q1, q2),
        distancia_segmento(q1, p1, p2),
        distancia_segmento(q2, p1, p2),
    ) <= tol


def _segmento_cruza_caja(a, b, caja):
    x0, y0, x1, y1 = caja
    if (x0 <= a[0] <= x1 and y0 <= a[1] <= y1) or (x0 <= b[0] <= x1 and y0 <= b[1] <= y1):
        return True
    esquinas = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    return any(_segmentos_cruzan(a, b, esquinas[k], esquinas[(k + 1) % 4], 0.0) for k in range(4))


def _segmento_cruza_polilinea(a, b, pts):
    return any(_segmentos_cruzan(a, b, c, d) for c, d in zip(pts, pts[1:]))


def _recorrido_cruza_polilinea(recorrido, pts):
    return any(_segmento_cruza_polilinea(a, b, pts) for a, b in zip(recorrido, recorrido[1:]))


def _recorrido_cruza_caja(recorrido, caja):
    return any(_segmento_cruza_caja(a, b, caja) for a, b in zip(recorrido, recorrido[1:]))


def _caja_expandida(rect, margen=2.0):
    return (rect.left() - margen, rect.top() - margen, rect.right() + margen, rect.bottom() + margen)


def _segmento_en_otro(a, b, segmentos_no_cortados):
    if a == b:
        return False
    for u, v in segmentos_no_cortados:
        if a[0] == b[0] == u[0] == v[0]:
            lo, hi = min(a[1], b[1]), max(a[1], b[1])
            ulo, uhi = min(u[1], v[1]), max(u[1], v[1])
            if ulo - 1e-6 <= lo and hi <= uhi + 1e-6:
                return True
        elif a[1] == b[1] == u[1] == v[1]:
            lo, hi = min(a[0], b[0]), max(a[0], b[0])
            ulo, uhi = min(u[0], v[0]), max(u[0], v[0])
            if ulo - 1e-6 <= lo and hi <= uhi + 1e-6:
                return True
    return False


def _recortar_compartidos(pts, segmentos_no_cortados):
    """Omite de la vista previa los tramos comunes que siguen activos en un enlace no cortado."""
    if not segmentos_no_cortados or len(pts) < 2:
        return pts
    tramos = [(a, b) for a, b in zip(pts, pts[1:]) if not _segmento_en_otro(a, b, segmentos_no_cortados)]
    if not tramos:
        return pts
    salida = [tramos[0][0], tramos[0][1]]
    for a, b in tramos[1:]:
        if a != salida[-1]:
            salida.append(a)
        salida.append(b)
    return salida


class GeometriaCorte:
    """Indexa el dibujo una vez y resuelve cortes topológicos por arrastre."""

    def __init__(self, capa):
        modelo = capa.modelo
        self.modelo = modelo
        self.pos = posiciones(modelo)
        self.cajas_parcial = cajas_parciales(modelo, self.pos)
        self.enlaces = enlaces(modelo)
        self._pos_nodos = dict(self.pos)
        self._barras = {b["id"]: b for b in modelo.get("bars", [])}
        for b in self._barras.values():
            bx, by, w, h = barra(b)
            self._pos_nodos[b["id"]] = (bx + w / 2, by + h / 2)
        self._transiciones = {t["id"]: t for t in modelo.get("transitions", [])}
        self._etapas_ids = {s["id"] for s in modelo.get("steps", [])}
        self._macros_ids = {m["id"] for m in modelo.get("macros", [])}
        self._marcos = []
        self._dibujos = []
        self._indexar_obstaculos(capa, self.cajas_parcial)
        self._aristas, self._forward, self._vueltas, self._raices = self._construir_grafo()
        self._transiciones_disparo = self._construir_disparos_transicion()
        self._miembros_parcial = self._indexar_parciales()

    def _indexar_obstaculos(self, capa, cajas):
        for parte in capa.modelo.get("partials", []):
            caja = cajas.get(parte["id"])
            if caja is not None and parte["kind"] != "expansion":
                tipo = "el recinto" if parte["kind"] == "enclosure" else "el grafcet parcial"
                nombre = parte.get("label") or parte["id"]
                aviso = f"Por aquí se cortaría {tipo} «{nombre}»: el marco debe quedar entero"
                self._marcos.append(((caja["x0"], caja["y0"], caja["x1"], caja["y1"]), aviso))

        extremos = {(l["sid"], l["tid"]) for l in self.enlaces}
        for item in capa.escena.items():
            es_enlace = (
                isinstance(item, QGraphicsPathItem)
                and Z_LINK <= item.zValue() <= Z_LINK + 0.1
                and tuple(item.data(DATO_ELEMENTOS) or ()) in extremos
            )
            if item.isVisible() and not es_enlace:
                caja = item.sceneBoundingRect()
                if not caja.isEmpty():
                    self._dibujos.append((caja.left(), caja.top(), caja.right(), caja.bottom()))

        for t in self.modelo.get("transitions", []):
            tid = t["id"]
            if tid not in self.pos:
                continue
            tx, ty = self.pos[tid]
            pre_pts = [self.pos[p] for p in t.get("preDib", t["pre"]) if p in self.pos]
            post_pts = [self.pos[p] for p in t.get("postDib", t["post"]) if p in self.pos]
            for barra_sim in cajas_simultaneidad(t, tx, ty, pre_pts, post_pts):
                self._dibujos.append(_caja_expandida(barra_sim, 1.5))

    def _arista_de_enlace(self, enlace):
        tid, sid, rol = enlace["tid"], enlace["sid"], enlace["rol"]
        if rol == "pre":
            u, v = sid, tid
        elif rol == "post":
            u, v = tid, sid
        elif rol == "barra":
            b = self._barras.get(tid)
            if b is None:
                return None
            if sid in b.get("arriba", ()):
                u, v = sid, tid
            elif sid in b.get("abajo", ()):
                u, v = tid, sid
            else:
                return None
        else:
            return None
        if u not in self._pos_nodos or v not in self._pos_nodos:
            return None
        return u, v

    def _construir_grafo(self):
        aristas = {}
        salientes = defaultdict(list)
        recibe_abajo = {n: 0 for n in self._pos_nodos}
        for idx, e in enumerate(self.enlaces):
            par = self._arista_de_enlace(e)
            if par is None:
                continue
            u, v = par
            aristas[idx] = (u, v)
            salientes[u].append((v, idx, e))
            if self._pos_nodos[v][1] > self._pos_nodos[u][1]:
                recibe_abajo[v] += 1

        iniciales = {s["id"] for s in self.modelo.get("steps", []) if s.get("initial") is True}
        orden_nodos = sorted(
            self._pos_nodos,
            key=lambda n: (recibe_abajo[n] > 0, n not in iniciales, self._pos_nodos[n][1], self._pos_nodos[n][0], n),
        )
        for u in salientes:
            yu = self._pos_nodos[u][1]
            salientes[u].sort(
                key=lambda item: (
                    self._pos_nodos[item[0]][1] <= yu,
                    self._pos_nodos[item[0]][1],
                    self._pos_nodos[item[0]][0],
                    item[0],
                    item[1],
                )
            )

        estado = {}
        vueltas = set()
        for raiz in orden_nodos:
            if raiz in estado:
                continue
            estado[raiz] = 1
            pila = [(raiz, iter(salientes[raiz]))]
            while pila:
                u, it = pila[-1]
                for v, idx, _ in it:
                    if estado.get(v) == 1:
                        vueltas.add(idx)
                    elif v not in estado:
                        estado[v] = 1
                        pila.append((v, iter(salientes[v])))
                        break
                else:
                    estado[u] = 2
                    pila.pop()

        for idx, (u, v) in aristas.items():
            e = self.enlaces[idx]
            if e["rol"] == "post":
                t = self._transiciones.get(u)
                ori = orientacion(t) if t else "abajo"
                if ori in ("izquierda", "derecha"):
                    if self._pos_nodos[v][1] < self._pos_nodos[u][1] - H:
                        vueltas.add(idx)
                elif self._pos_nodos[v][1] < self._pos_nodos[u][1]:
                    vueltas.add(idx)
            elif e["rol"] == "barra" and e.get("cruza"):
                vueltas.add(idx)

        forward = set(aristas) - vueltas
        tiene_entrada = {aristas[idx][1] for idx in forward}
        raices = {n for n in self._pos_nodos if n not in tiene_entrada}
        return aristas, forward, vueltas, raices

    def _construir_disparos_transicion(self):
        salidas_por_t = defaultdict(list)
        vueltas_por_t = defaultdict(list)
        for idx, (u, _v) in self._aristas.items():
            if u in self._transiciones:
                if idx in self._forward:
                    salidas_por_t[u].append(idx)
                else:
                    vueltas_por_t[u].append(idx)

        disparos = []
        for tid, t in self._transiciones.items():
            if tid not in self.pos:
                continue
            tx, ty = self.pos[tid]
            orient = orientacion(t)
            cajas = [_caja_expandida(caja_barra(orient, tx, ty), 3.0)]
            etq, cond = rects_textos_t(t, tx, ty)
            for rect in (etq, cond):
                if rect is not None:
                    cajas.append(_caja_expandida(rect, 1.0))
            disparos.append((tid, tuple(cajas), tuple(salidas_por_t[tid]), tuple(vueltas_por_t[tid])))
        return disparos

    def _indexar_parciales(self):
        por_parcial = defaultdict(list)
        for k in ("steps", "macros", "transitions"):
            for n in self.modelo.get(k, []):
                if n.get("partial"):
                    por_parcial[n["partial"]].append(n["id"])
        for b in self._barras.values():
            miembros_b = [i for i in (*b.get("arriba", ()), *b.get("abajo", ())) if i in self._pos_nodos]
            if miembros_b:
                for k in ("steps", "macros", "transitions"):
                    for n in self.modelo.get(k, []):
                        if n["id"] == miembros_b[0] and n.get("partial"):
                            por_parcial[n["partial"]].append(b["id"])
                            break
        return por_parcial

    def evaluar_recorrido(self, recorrido, refs):
        """Evalúa el recorrido de arrastre y devuelve el corte propuesto o el motivo de rechazo."""
        if len(recorrido) < 2 or not any(a != b for a, b in zip(recorrido, recorrido[1:])):
            return None

        cruzados = set()
        for idx, e in enumerate(self.enlaces):
            if idx in self._aristas and _recorrido_cruza_polilinea(recorrido, e["pts"]):
                cruzados.add(idx)
        for _tid, cajas_t, salidas_t, vueltas_t in self._transiciones_disparo:
            if any(_recorrido_cruza_caja(recorrido, c) for c in cajas_t):
                cruzados.update(salidas_t or vueltas_t)

        if not cruzados:
            aviso = self._explicar_obstaculo(recorrido)
            return ResultadoRecorrido(None, None, aviso, [], [], []) if aviso else None

        cortes_fwd = cruzados & self._forward
        if not cortes_fwd:
            return ResultadoRecorrido(None, None, AVISO_RECORRIDO, [], [], [])

        quedan_nodos = self._alcanzables_sin(cortes_fwd)
        abajo_nodos = set(self._pos_nodos) - quedan_nodos
        if not abajo_nodos:
            aviso = self._aviso_sin_separar(cortes_fwd, quedan_nodos)
            return ResultadoRecorrido(None, None, aviso, [], [], [])

        aviso_marco = self._validar_marcos(abajo_nodos)
        if aviso_marco:
            return ResultadoRecorrido(None, None, aviso_marco, [], [], [])

        abajo_refs = set(abajo_nodos)
        for etapa in self.modelo.get("steps", []):
            if etapa["id"] in abajo_nodos:
                for accion in etapa.get("actions", []):
                    abajo_refs.add(accion["id"])
        for clave in ("annotations", "draftActions", "drafts"):
            for n in self.modelo.get(clave, []):
                if n.get("etapa") in abajo_nodos or n.get("from") in abajo_nodos:
                    abajo_refs.add(n["id"])
        for parte in self.modelo.get("partials", []):
            pid = parte["id"]
            if parte["kind"] == "expansion":
                if parte.get("macro") in abajo_nodos:
                    abajo_refs.add(pid)
            elif pid in self.cajas_parcial:
                miembros = self._miembros_parcial.get(pid, [])
                if miembros and all(m in abajo_nodos for m in miembros):
                    abajo_refs.add(pid)

        arriba = [r for r in refs if r not in abajo_refs]
        abajo = [r for r in refs if r in abajo_refs]
        if not arriba or not abajo:
            return ResultadoRecorrido(None, None, AVISO_RECORRIDO, [], [], [])

        return self._resultado(arriba, abajo, abajo_nodos, cortes_fwd)

    def _alcanzables_sin(self, cortes):
        ady = defaultdict(list)
        for idx in self._forward:
            if idx not in cortes:
                u, v = self._aristas[idx]
                ady[u].append(v)
        vistos = set(self._raices)
        cola = list(self._raices)
        while cola:
            actual = cola.pop()
            for nxt in ady[actual]:
                if nxt not in vistos:
                    vistos.add(nxt)
                    cola.append(nxt)
        return vistos

    def _nombre_nodo(self, ident):
        if ident in self._etapas_ids:
            etiqueta = self.modelo.get("names", {}).get(ident)
            if not etiqueta:
                etiqueta = next((s.get("label", ident) for s in self.modelo.get("steps", []) if s["id"] == ident), ident)
            return f"la etapa {etiqueta}"
        if ident in self._macros_ids:
            return f"la macroetapa {self.modelo.get('names', {}).get(ident, ident)}"
        if ident in self._transiciones:
            return f"la transición {self._transiciones[ident].get('label', ident)}"
        if ident in self._barras:
            return self._barras[ident].get("label", ident)
        return ident

    def _aviso_sin_separar(self, cortes_fwd, quedan_nodos):
        entrantes = defaultdict(list)
        for idx in self._forward:
            if idx not in cortes_fwd:
                u, v = self._aristas[idx]
                if u in quedan_nodos:
                    entrantes[v].append(u)
        for idx in sorted(cortes_fwd):
            _u, v = self._aristas[idx]
            alternativos = list(dict.fromkeys(entrantes.get(v, ())))
            if alternativos:
                nombres = ", ".join(self._nombre_nodo(w) for w in alternativos)
                enlace_txt = "ese enlace" if len(alternativos) == 1 else "esos enlaces"
                return f"No se separa nada: a {self._nombre_nodo(v)} también se llega desde {nombres} (cruza también {enlace_txt})"
        return AVISO_RECORRIDO

    def _validar_marcos(self, abajo_nodos):
        for parte in self.modelo.get("partials", []):
            if parte["kind"] == "expansion":
                continue
            miembros = self._miembros_parcial.get(parte["id"], [])
            if miembros and any(m in abajo_nodos for m in miembros) and not all(m in abajo_nodos for m in miembros):
                tipo = "el recinto" if parte["kind"] == "enclosure" else "el grafcet parcial"
                nombre = parte.get("label") or parte["id"]
                return f"Por aquí se cortaría {tipo} «{nombre}»: el marco debe quedar entero"
        return ""

    def _etapa_referencia(self, cortes_fwd, abajo_nodos):
        for idx in sorted(cortes_fwd):
            _u, v = self._aristas[idx]
            if v in self._etapas_ids or v in self._macros_ids:
                return v
            if v in self._transiciones:
                for s in self._transiciones[v].get("post", ()):
                    if s in abajo_nodos:
                        return s
                return v
            if v in self._barras:
                for s in self._barras[v].get("abajo", ()):
                    if s in abajo_nodos:
                        return s
                return v
        return next(iter(abajo_nodos), None)

    def _caja_vertical_nodo(self, ident):
        if ident in self._etapas_ids or ident in self._macros_ids:
            y = self._pos_nodos[ident][1]
            return y - H, y + H
        if ident in self._barras:
            _bx, by, _w, h = barra(self._barras[ident])
            return by, by + h
        y = self._pos_nodos[ident][1]
        return y, y

    def _resultado(self, arriba, abajo, abajo_nodos, cortes_fwd):
        set_arriba = set(arriba)
        set_abajo = set(abajo)
        no_cortados_seg = [
            (a, b)
            for e in self.enlaces
            if not ((e["tid"] in set_arriba and e["sid"] in set_abajo)
                    or (e["tid"] in set_abajo and e["sid"] in set_arriba))
            for a, b in zip(e["pts"], e["pts"][1:])
            if a != b
        ]
        cortados = [
            _recortar_compartidos(e["pts"], no_cortados_seg)
            for e in self.enlaces
            if (e["tid"] in set_arriba and e["sid"] in set_abajo)
            or (e["tid"] in set_abajo and e["sid"] in set_arriba)
        ]
        nodos_arriba = [n for n in self._pos_nodos if n not in abajo_nodos]
        max_arriba = max((self._caja_vertical_nodo(n)[1] for n in nodos_arriba), default=float("-inf"))
        min_abajo = min((self._caja_vertical_nodo(n)[0] for n in abajo_nodos), default=float("inf"))
        es_horizontal = max_arriba < min_abajo
        altura = (max_arriba + min_abajo) / 2 if es_horizontal else min(self._pos_nodos[n][1] for n in abajo_nodos)
        etapa = self._etapa_referencia(cortes_fwd, abajo_nodos)
        return ResultadoRecorrido(altura, etapa, "", arriba, abajo, cortados, es_horizontal=es_horizontal)

    def _explicar_obstaculo(self, recorrido):
        for caja, aviso in self._marcos:
            if _recorrido_cruza_caja(recorrido, caja):
                return aviso
        if any(_recorrido_cruza_caja(recorrido, caja) for caja in self._dibujos):
            return AVISO_DIBUJO
        return ""
