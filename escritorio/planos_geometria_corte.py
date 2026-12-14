"""Geometría de corte por arrastre o línea horizontal sobre una capa de Planos."""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass

from PySide6.QtWidgets import QGraphicsPathItem

from grafcet.routing import TALLO_T, orientacion, punto_t

from .diagrama import DATO_ELEMENTOS, Z_LINK, cajas_parciales, enlaces, rects_textos_t
from .geometria.base import BARRA_GROSOR, TB, caja_barra, distancia_segmento, posiciones
from .geometria.enlaces import cajas_simultaneidad
from .geometria.indice_filas import IndiceFilas

AVISO_ENLACE = "Por aquí se cortaría el enlace de una etapa a su transición"
AVISO_ELEGIR = "Mantén pulsado el clic y arrastra el ratón cruzando las líneas por donde quieras cortar (Esc cancela)"
AVISO_DIBUJO = "Por aquí se cortaría un símbolo, texto o divergencia"
AVISO_RECORRIDO = "Por aquí se cortaría un enlace que no puede continuar en otra hoja"
MARGEN_TRAZO = 0.8
TOLERANCIA_CRUCE = 0.8


@dataclass(frozen=True)
class _TramoCorte:
    tid: str
    sid: str
    pts_post: list[tuple[float, float]]
    polilineas: tuple[list[tuple[float, float]], ...]
    cajas: tuple[tuple[float, float, float, float], ...]
    intervalos: tuple[tuple[float, float], ...]
    y_corte: float | None
    aviso: str


@dataclass(frozen=True)
class ResultadoRecorrido:
    altura: float | None
    etapa: str | None
    aviso: str
    arriba: list[str]
    abajo: list[str]
    enlaces_cortados: list[list[tuple[float, float]]]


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


def _interseccion_intervalos(grupos):
    comun = list(grupos[0])
    for grupo in grupos[1:]:
        siguiente = []
        for a0, a1 in comun:
            for b0, b1 in grupo:
                lo, hi = max(a0, b0), min(a1, b1)
                if hi - lo > 1e-6:
                    siguiente.append((lo, hi))
        comun = siguiente
        if not comun:
            return []
    return comun


def _caja_expandida(rect, margen=2.0):
    return (rect.left() - margen, rect.top() - margen, rect.right() + margen, rect.bottom() + margen)


class GeometriaCorte:
    """Indexa el dibujo una vez y resuelve cortes horizontales o por arrastre."""

    def __init__(self, capa):
        modelo = capa.modelo
        self.modelo = modelo
        self.pos = posiciones(modelo)
        self.cajas_parcial = cajas_parciales(modelo, self.pos)
        self.alturas = _alturas_refs(modelo, self.pos, self.cajas_parcial)
        self.enlaces = enlaces(modelo)
        self.obstaculos = IndiceFilas()
        self.tramos = IndiceFilas()
        self._marcos = []
        self._dibujos = []
        self._pre_sueltos = []
        self._vueltas = []
        bordes = set()
        self._indexar_obstaculos(capa, self.cajas_parcial, bordes)
        self._indexar_enlaces(bordes)
        self.bordes = sorted(bordes)
        self._tramos_corte = self._construir_tramos_corte()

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
                self._marcos.append(((caja["x0"], caja["y0"], caja["x1"], caja["y1"]), aviso))

        # Los recorridos se consultan tramo a tramo. El resto son símbolos, textos y terminales visibles.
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
                    self._agregar(self.obstaculos, bordes, caja.top(), caja.bottom(), AVISO_DIBUJO)
                    self._dibujos.append((caja.left(), caja.top(), caja.right(), caja.bottom()))

    def _indexar_enlaces(self, bordes):
        for i, enlace in enumerate(self.enlaces):
            ys = [y for _, y in enlace["pts"]]
            nodos = [self.pos[ref][1] for ref in (enlace["sid"], enlace["tid"]) if ref in self.pos]
            if enlace["rol"] == "pre":
                alturas = ys + nodos
                self._agregar(self.obstaculos, bordes, min(alturas), max(alturas), AVISO_ENLACE)
            for (x0, a), (x1, b) in zip(enlace["pts"], enlace["pts"][1:]):
                if a == b:
                    if x0 != x1:
                        aviso = AVISO_ENLACE if enlace["rol"] == "pre" else AVISO_DIBUJO
                        self._agregar(self.obstaculos, bordes, a - MARGEN_TRAZO, a + MARGEN_TRAZO, aviso)
                else:
                    self._agregar(self.tramos, bordes, min(a, b), max(a, b), i)
            bordes.update(nodos)

    def _construir_tramos_corte(self):
        transiciones = {t["id"]: t for t in self.modelo.get("transitions", [])}
        pre_por_tid = defaultdict(list)
        post_validos = set()
        for enlace in self.enlaces:
            tid, sid = enlace["tid"], enlace["sid"]
            if enlace["rol"] == "post" and tid in self.pos and sid in self.pos:
                if self.pos[tid][1] < self.pos[sid][1]:
                    post_validos.add(tid)
                else:
                    self._vueltas.append(enlace["pts"])
            elif enlace["rol"] == "barra":
                self._vueltas.append(enlace["pts"])
        for enlace in self.enlaces:
            if enlace["rol"] == "pre":
                tid, sid = enlace["tid"], enlace["sid"]
                if tid in post_validos and sid in self.pos and self.pos[sid][1] < self.pos[tid][1]:
                    pre_por_tid[tid].append(enlace["pts"])
                else:
                    self._pre_sueltos.append(enlace["pts"])

        geometria_t = {tid: self._geometria_transicion(t) for tid, t in transiciones.items() if tid in post_validos}
        tramos = []
        for enlace in self.enlaces:
            if enlace["rol"] != "post":
                continue
            tid, sid = enlace["tid"], enlace["sid"]
            if tid not in self.pos or sid not in self.pos or self.pos[tid][1] >= self.pos[sid][1]:
                continue
            intervalos, y_corte, aviso = self._intervalos_post(enlace["pts"])
            polilineas_t, cajas_t = geometria_t.get(tid, ((), ()))
            polilineas = (enlace["pts"], *pre_por_tid[tid], *polilineas_t)
            tramos.append(_TramoCorte(
                tid=tid,
                sid=sid,
                pts_post=enlace["pts"],
                polilineas=polilineas,
                cajas=cajas_t,
                intervalos=tuple(intervalos),
                y_corte=y_corte,
                aviso=aviso,
            ))
        return tramos

    def _geometria_transicion(self, t):
        tid = t["id"]
        tx, ty = self.pos[tid]
        orient = orientacion(t)
        cajas = [_caja_expandida(caja_barra(orient, tx, ty), 3.0)]
        etq, cond = rects_textos_t(t, tx, ty)
        for rect in (etq, cond):
            if rect is not None:
                cajas.append(_caja_expandida(rect, 1.0))
        pre_pts = [self.pos[p] for p in t.get("preDib", t["pre"]) if p in self.pos]
        post_pts = [self.pos[p] for p in t.get("postDib", t["post"]) if p in self.pos]
        for barra_sim in cajas_simultaneidad(t, tx, ty, pre_pts, post_pts):
            cajas.append(_caja_expandida(barra_sim, 2.0))
        polilineas = []
        if orient == "abajo":
            arriba = TALLO_T if t.get("simulPre") or len(pre_pts) > 1 else TB
            abajo = TALLO_T + BARRA_GROSOR if t.get("simulPost") else TB
            polilineas.append([(tx, ty - arriba), (tx, ty + abajo)])
        else:
            polilineas.append([punto_t(t, tx, ty, -TALLO_T), punto_t(t, tx, ty, TALLO_T)])
        return tuple(polilineas), tuple(cajas)

    def _intervalos_post(self, pts):
        ys = [y for _, y in pts]
        y_min, y_max = min(ys), max(ys)
        inicio = max(0, bisect_left(self.bordes, y_min))
        fin = min(len(self.bordes) - 1, bisect_right(self.bordes, y_max))
        validos = []
        bloqueos = Counter()
        for k in range(inicio, fin):
            a, b = self.bordes[k], self.bordes[k + 1]
            if b - a <= 1e-6:
                continue
            mid = (a + b) / 2
            if not (y_min - 1e-6 <= mid <= y_max + 1e-6):
                continue
            destino, aviso = self._estado(mid)
            if destino is not None:
                if validos and abs(validos[-1][1] - a) <= 1e-6:
                    validos[-1] = (validos[-1][0], b)
                else:
                    validos.append((a, b))
            elif aviso and aviso != AVISO_ELEGIR:
                bloqueos[aviso] += b - a
        if validos:
            lo, hi = max(validos, key=lambda par: par[1] - par[0])
            return validos, (lo + hi) / 2, ""
        marco = next((av for av in bloqueos if "el marco debe quedar entero" in av), "")
        mayor = max(bloqueos, key=bloqueos.get, default="")
        return [], None, marco or mayor or AVISO_DIBUJO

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

    def evaluar_recorrido(self, recorrido, refs):
        """Evalúa el recorrido de arrastre y devuelve el corte propuesto o el motivo de rechazo."""
        if len(recorrido) < 2 or not any(a != b for a, b in zip(recorrido, recorrido[1:])):
            return None
        cruzados = self._tramos_cruzados(recorrido)
        validos = [t for t in cruzados if t.y_corte is not None]
        bloqueados = [t for t in cruzados if t.y_corte is None]
        if validos:
            return self._resolver_validos(validos, refs)
        if bloqueados:
            marco = next((b.aviso for b in bloqueados if "el marco debe quedar entero" in b.aviso), "")
            return ResultadoRecorrido(None, None, marco or bloqueados[0].aviso, [], [], [])
        aviso = self._explicar_obstaculo(recorrido)
        if aviso:
            return ResultadoRecorrido(None, None, aviso, [], [], [])
        return None

    def _tramos_cruzados(self, recorrido):
        vistos = set()
        cruzados = []
        for a, b in zip(recorrido, recorrido[1:]):
            if a == b:
                continue
            for tramo in self._tramos_corte:
                clave = (tramo.tid, tramo.sid)
                if clave in vistos:
                    continue
                if any(_segmento_cruza_polilinea(a, b, p) for p in tramo.polilineas) or any(
                    _segmento_cruza_caja(a, b, c) for c in tramo.cajas
                ):
                    vistos.add(clave)
                    cruzados.append(tramo)
        return cruzados

    def _resolver_validos(self, validos, refs):
        comun = _interseccion_intervalos([t.intervalos for t in validos])
        if comun:
            lo, hi = max(comun, key=lambda par: par[1] - par[0])
            altura = (lo + hi) / 2
            arriba, abajo = self.partir_refs(refs, altura)
            if arriba and abajo:
                return self._resultado(altura, validos[0].sid, arriba, abajo)
        if len(validos) > 1:
            partido = self._partir_por_tramos(refs, validos)
            if partido is not None:
                arriba, abajo = partido
                altura = min(t.y_corte for t in validos)
                return self._resultado(altura, validos[0].sid, arriba, abajo)
        altura = validos[0].y_corte
        arriba, abajo = self.partir_refs(refs, altura)
        if arriba and abajo:
            return self._resultado(altura, validos[0].sid, arriba, abajo)
        return None

    def _resultado(self, altura, etapa, arriba, abajo):
        set_arriba = set(arriba)
        set_abajo = set(abajo)
        cortados = [
            e["pts"] for e in self.enlaces
            if e["rol"] == "post"
            and ((e["tid"] in set_arriba and e["sid"] in set_abajo)
                 or (e["tid"] in set_abajo and e["sid"] in set_arriba))
        ]
        return ResultadoRecorrido(altura, etapa, "", arriba, abajo, cortados)

    def _partir_por_tramos(self, refs, validos):
        cortes = {(t.tid, t.sid) for t in validos}
        ady = defaultdict(set)
        for e in self.enlaces:
            tid, sid = e["tid"], e["sid"]
            if e["rol"] == "pre":
                ady[sid].add(tid)
            elif e["rol"] == "post" and tid in self.pos and sid in self.pos:
                if self.pos[tid][1] < self.pos[sid][1] and (tid, sid) not in cortes:
                    ady[tid].add(sid)
            elif e["rol"] == "barra":
                ady[sid].add(tid)
                ady[tid].add(sid)
        abajo_nodos = set()
        cola = [t.sid for t in validos]
        while cola:
            actual = cola.pop()
            if actual in abajo_nodos:
                continue
            abajo_nodos.add(actual)
            cola.extend(ady[actual] - abajo_nodos)
        if not self._corte_topologico_valido(abajo_nodos):
            return None
        alturas_abajo = set(abajo_nodos)
        for etapa in self.modelo.get("steps", []):
            if etapa["id"] in abajo_nodos:
                for accion in etapa.get("actions", []):
                    alturas_abajo.add(accion["id"])
        for clave in ("bars", "annotations", "draftActions", "drafts"):
            for n in self.modelo.get(clave, []):
                if n.get("etapa") in abajo_nodos or n.get("from") in abajo_nodos:
                    alturas_abajo.add(n["id"])
        for parte in self.modelo.get("partials", []):
            if parte["id"] in self.cajas_parcial and parte["kind"] != "expansion":
                if self._parcial_en_abajo(parte["id"], abajo_nodos):
                    alturas_abajo.add(parte["id"])
        arriba, abajo = [], []
        for ref in refs:
            (abajo if ref in alturas_abajo else arriba).append(ref)
        if not arriba or not abajo:
            return None
        return arriba, abajo

    def _corte_topologico_valido(self, abajo_nodos):
        for e in self.enlaces:
            if e["rol"] == "pre" and (e["sid"] in abajo_nodos) != (e["tid"] in abajo_nodos):
                return False
            if e["rol"] == "barra" and (e["sid"] in abajo_nodos) != (e["tid"] in abajo_nodos):
                return False
        for b in self.modelo.get("bars", []):
            extremos = [i for i in (*b.get("arriba", ()), *b.get("abajo", ())) if i in self.pos]
            if extremos and any(i in abajo_nodos for i in extremos) and not all(i in abajo_nodos for i in extremos):
                return False
        por_parcial = defaultdict(list)
        for k in ("steps", "macros", "transitions"):
            for n in self.modelo.get(k, []):
                if n.get("partial"):
                    por_parcial[n["partial"]].append(n["id"])
        for parte in self.modelo.get("partials", []):
            if parte["kind"] == "expansion":
                continue
            miembros = por_parcial.get(parte["id"], [])
            if miembros and any(m in abajo_nodos for m in miembros) and not all(m in abajo_nodos for m in miembros):
                return False
        return True

    def _parcial_en_abajo(self, pid, abajo_nodos):
        miembros = [
            n["id"]
            for k in ("steps", "macros", "transitions")
            for n in self.modelo.get(k, [])
            if n.get("partial") == pid
        ]
        return bool(miembros) and all(m in abajo_nodos for m in miembros)

    def _explicar_obstaculo(self, recorrido):
        for caja, aviso in self._marcos:
            if _recorrido_cruza_caja(recorrido, caja):
                return aviso
        if any(_recorrido_cruza_polilinea(recorrido, pts) for pts in self._pre_sueltos):
            return AVISO_ENLACE
        if any(_recorrido_cruza_polilinea(recorrido, pts) for pts in self._vueltas):
            return AVISO_RECORRIDO
        if any(_recorrido_cruza_caja(recorrido, caja) for caja in self._dibujos):
            return AVISO_DIBUJO
        return ""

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
