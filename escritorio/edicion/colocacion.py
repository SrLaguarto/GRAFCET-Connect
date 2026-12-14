"""Adaptadores a la geometría E1 para obstáculos, huecos y equidistancia."""
from __future__ import annotations

from collections import defaultdict
from typing import Any
from PySide6.QtCore import QPointF, QRectF
from grafcet.diagnostics import Diagnostic, DiagnosticError
from ..geometria import acciones as geo_acciones, choques as geo_choques, marcos as geo_marcos
from ..geometria import equidistancia as geo_equidistancia, textos as geo_textos
from ..anotaciones import rect as rect_anotacion
from ..geometria import huecos as geo_huecos, obstaculos as geo_obstaculos
from ..geometria.base import REJILLA_Y, Rect, barra, esquina_parcial, rect_marco
from ..geometria.choques import MARGEN_DISTRIBUCION, MARGEN_SOLAPE
from ..geometria.seleccion import anclas
from ..diagrama import (
    ACT_MIN, H, SX, VACIO_H, VACIO_W, _Pintor, cajas_parciales, enlaces, medida_comentario, posiciones,
)
from .constantes import DY, MSG_EQUIDISTANCIA, MSG_SOLAPE, RADIO_UNION, RADIO_UNION_MAX


class _Colocacion:
    def _elementos(self) -> list[tuple[str, QRectF, str]]:
        return [(i, QRectF(*r), etapa) for i, r, etapa in self._elementos_geometricos()]

    def _geometria_acciones(self):
        vista = self.diagrama
        if (dibujado := getattr(vista, "dibujado", None)) and dibujado[0] is self.M:
            return [*vista.cajas_acciones, *vista.cajas_ordenes], vista.uniones_acciones
        uniones = []
        return geo_acciones.colocadas(self.M, _Pintor.ancho, uniones), uniones

    def _elementos_geometricos(self, acciones=None):
        if acciones is None:
            acciones, _ = self._geometria_acciones()
        return geo_choques.elementos(self.M, acciones, _Pintor.ancho, medida_comentario, self._alto_minimo_barra)

    def _marcos_visibles(self):
        return list(geo_obstaculos.marcos_visibles(
            self.M, self._cajas_del_gesto(), _Pintor.ancho, _Pintor.ascenso,
        ))

    def _trazos(self, uniones=None, zona=None, propios=None):
        if uniones is None:
            _, uniones = self._geometria_acciones()
        dependencias = bool(getattr(self.diagrama, "dependencias", False))
        return geo_obstaculos.trazos(self.M, uniones, dependencias, self._cajas_del_gesto, zona, propios)

    def _solapa(self, huella: list[QRectF], propios: set[str]) -> list[QRectF]:
        cajas = [Rect(*r.getRect()) for r in huella]
        malas = self._choques_huella(cajas, propios)
        return [QRectF(*r) for r in malas]

    def _choques_huella(
        self, huella, propios, margen=MARGEN_SOLAPE, *, geometria=None, marcos_propios=(), trazos_propios=(),
    ):
        if not huella:
            return []
        if geometria is None:
            acciones, uniones = self._geometria_acciones()
            solidos = self._elementos_geometricos(acciones)
        else:
            solidos, uniones = geometria
        malas = geo_choques.solapa(solidos, huella, propios, margen)
        if malas:
            return malas
        malas = geo_choques.solapa(self._marcos_visibles(), huella, propios | set(marcos_propios), margen=0)
        if malas:
            return malas
        zona = geo_choques._limites_zona(huella)
        return geo_obstaculos.choca_trazos(self._trazos(uniones, zona), huella, propios | set(trazos_propios))

    def _colocadas(self) -> list[dict[str, Any]]:
        return geo_acciones.colocadas(self.M, _Pintor.ancho)

    def _textos_transiciones(self) -> list[tuple[QRectF, str]]:
        return [(QRectF(*r), tid) for r, tid in geo_textos.textos_transiciones(self.M, _Pintor.ancho)]

    def _vista_hueco(self, sin_distribuir):
        return self._vista_sin_distribuir if sin_distribuir else self.M

    def _desplazar(self, corte, d, excluidos, eje=0, sin_distribuir=False):
        plan = geo_choques.plan_desplazamiento(
            self._vista_sin_distribuir, geo_choques.anclas_desplazamiento(self._vista_hueco(sin_distribuir)),
            self.ed.link_styles(), corte, d, excluidos, eje,
        )
        if plan.nodos or plan.estilos:
            self.ed.move_many(plan.nodos, plan.estilos)
        for ident, x, ancho in plan.barras:
            self.ed.resize_bar(ident, x, ancho)
        return bool(plan.nodos or plan.barras or plan.estilos)

    def _despejar(self, clave: str) -> bool:
        """Abre hueco para un bloque de acciones que ya está colocado."""
        punto = self._punto_de_deshacer()
        self.reconstruir()
        catalogo = self._catalogo_hueco(self.M)
        actuales = list(geo_huecos.choques(*catalogo))
        propios = {clave}
        choques = [ch for ch in actuales if (ch.a.duenos | ch.b.duenos) & propios]
        anteriores = [ch for ch in actuales if ch not in choques]
        if self._resolver_hueco(choques, propios, {}, anteriores):
            return True
        self._deshacer_hasta(punto)
        return False

    def _firmas(self) -> dict[str, tuple[Any, ...]]:
        return geo_acciones.firmas(geo_acciones.colocadas(self._vista_sin_distribuir, _Pintor.ancho))

    def _catalogo_hueco(self, M):
        uniones = []
        acciones = geo_acciones.colocadas(M, _Pintor.ancho, uniones)
        solidos = geo_choques.elementos(M, acciones, _Pintor.ancho, medida_comentario, self._alto_minimo_barra)
        cajas = cajas_parciales(M)
        solidos.extend(geo_obstaculos.marcos_visibles(M, cajas, _Pintor.ancho, _Pintor.ascenso))
        # Las líneas de dependencia entre grafcets se redibujan solas: ni apartan piezas ni impiden el gesto.
        trazos = list(geo_obstaculos.trazos(M, uniones, False, lambda: cajas))
        cruces_de_marco = geo_obstaculos.marcos_de_trazos(M, trazos) if cajas else {}
        hermanas = defaultdict(set)
        for t in M["transitions"]:
            for sid in t["pre"]:
                hermanas[sid].add(t["id"])
        for sid, ids in hermanas.items():  # las ramas de una divergencia comparten la bajada de su etapa
            for tid in ids if len(ids) > 1 else ():
                ident = f"{tid}|{sid}|pre"
                cruces_de_marco[ident] = cruces_de_marco.get(ident, set()) | ids
        return solidos, trazos, cruces_de_marco

    def _asegurar_hueco(
        self, vista_anterior, acciones_antes, piezas=(), *, empujar=True, sin_distribuir_antes=None, textos=(),
    ):
        """Conserva el gesto y abre hueco en la misma operación de deshacer."""
        if not self._vista_al_dia():
            self.reconstruir()
        propios = set(piezas)
        M = self._vista_sin_distribuir
        crecidos = set(geo_textos.textos_crecidos(sin_distribuir_antes, M, textos, _Pintor.ancho)) if textos else set()
        propios.update(crecidos)
        if acciones_antes is not None or crecidos:
            despues = self._firmas()
            cambiadas = {k for k, v in despues.items() if acciones_antes is not None and acciones_antes.get(k) != v}
            propios.update(cambiadas)
            if empujar and (cambiadas or crecidos):
                filas = geo_huecos.filas_crecidas(acciones_antes or {}, despues, cambiadas)
                if crecidos:
                    filas.update(geo_huecos.filas_con_texto(M, crecidos, despues, _Pintor.ancho))
                propios.update(self._reservar_filas(filas))
        if not propios:
            return
        if empujar and (acciones_antes is not None or textos) and self.M is not self._vista_sin_distribuir:
            # El reparto visual de columnas sacaría la etapa al otro lado de su vecina: antes se aparta la vecina.
            punto = self._punto_de_deshacer()
            if not self._hueco_en_vista(sin_distribuir_antes or vista_anterior, propios, sin_distribuir=True):
                self._deshacer_hasta(punto)
        if not self._hueco_en_vista(vista_anterior, propios, empujar=empujar):
            raise DiagnosticError(Diagnostic("D-FORMATO", MSG_SOLAPE))

    def _reservar_filas(self, filas):
        movidos = set()
        total = 0
        while filas:
            M = self._vista_sin_distribuir
            cortes = tuple(geo_huecos.cortes_filas(M, filas))
            if not cortes:
                break
            nivel = min(y for y, _ in cortes)
            distancia = max(d for y, d in cortes if y == nivel)
            total += distancia
            if total > self._desplazamiento_maximo:
                raise DiagnosticError(Diagnostic("D-FORMATO", MSG_SOLAPE))
            movidos.update(i for i, (_, y) in geo_choques.anclas_desplazamiento(M).items() if y >= nivel)
            self._desplazar(nivel, distancia, (), eje=1, sin_distribuir=True)
            self.reconstruir()
        return movidos | self._bajar_travesanos(filas)

    def _bajar_travesanos(self, filas):
        if not filas:
            return set()
        rutas = geo_huecos.rutas_bajo_filas(self._vista_sin_distribuir, filas)
        if rutas:
            self.ed.move_many({}, rutas)
            self.reconstruir()
        return {ident.split("|", 1)[0] for ident in rutas}

    def _hueco_en_vista(self, vista_anterior, propios, *, empujar=True, sin_distribuir=False):
        actuales = [
            ch for ch in geo_huecos.choques(*self._catalogo_hueco(self._vista_hueco(sin_distribuir)))
            if (ch.a.duenos | ch.b.duenos) & propios
        ]
        if not actuales:
            return True
        previo = self._catalogo_hueco(vista_anterior)
        solidos_antes = previo[0]
        anteriores = list(geo_huecos.choques(*previo))
        antes = defaultdict(list)
        for ident, r, dueno in solidos_antes:
            antes[dueno or ident].append(r)
        choques = geo_huecos.nuevos_choques(anteriores, actuales)
        return not choques or (
            empujar and self._resolver_hueco(choques, propios, antes, anteriores, sin_distribuir)
        )

    def _resolver_hueco(self, choques, propios, antes, anteriores, sin_distribuir=False):
        total = [0, 0]
        while choques:
            for choque in choques:
                nuevos = self._abrir_corte(choque, propios, antes, anteriores, total, sin_distribuir)
                if nuevos is not None:
                    choques = nuevos
                    break
            else:
                return False
        return True

    def _abrir_corte(self, choque, propios, antes, anteriores, total, sin_distribuir=False):
        M = self._vista_hueco(sin_distribuir)
        anclas = geo_choques.anclas_desplazamiento(M)
        cajas = cajas_parciales(M) if sin_distribuir else self._cajas_del_gesto()
        anclas.update((pid, (b["x0"], b["y0"])) for pid, b in cajas.items() if pid not in anclas)
        solidos, trazos, _ = self._catalogo_hueco(M)
        barras = {b["id"] for b in M.get("bars", ())}
        rutas = (t for t in trazos if t.id in (choque.a.id, choque.b.id))
        barras_fijas = {i for _, i, _, _, _ in geo_obstaculos.cruces_trazos(solidos, rutas) if i in barras}
        origen = choque.a if choque.a.duenos & propios else choque.b
        precedentes = next((t["pre"] for t in M["transitions"] if t["id"] in origen.duenos), ())
        opciones = (
            op for op in geo_huecos.cortes(choque, anclas, propios, antes, solidos, barras_fijas, precedentes)
            if op is not None
        )
        for eje, corte, d, excluidos in dict.fromkeys(opciones):
            if total[eje] + d > self._desplazamiento_maximo:
                continue
            if geo_huecos.rompe_cadena(M, anclas, eje, corte, excluidos):
                continue
            punto = self._punto_de_deshacer()
            if self._desplazar(corte, d, excluidos, eje, sin_distribuir):
                self.reconstruir()
                actuales = geo_huecos.choques(*self._catalogo_hueco(self._vista_hueco(sin_distribuir)))
                nuevos = geo_huecos.nuevos_choques(anteriores, actuales)
                if choque.clave() not in {ch.clave() for ch in nuevos}:
                    total[eje] += d
                    return nuevos
            self._deshacer_hasta(punto)
        return None

    def _obstaculos_trazo(self, extremos: set[str]):
        """Los trazos solo chocan con piezas sólidas; las acciones de sus extremos también cuentan."""
        for i, r, dueno in self._elementos_geometricos():
            if dueno not in extremos or not i.startswith(("coment:", "texto:")):
                yield i, r, ""
        yield from self._marcos_visibles()

    @staticmethod
    def _huella_ruta(ruta: dict[str, Any], flecha: str | None = None) -> list[Rect]:
        """Tramos y puntas visibles. Al mover una punta solo cuenta esa posición nueva de la punta."""
        return geo_obstaculos.huella_ruta(ruta, flecha)

    def _malas_trazo(self, a: dict[str, Any]) -> list[QRectF]:
        ident, tipo = a["id"], a["tipo"]
        if tipo == "estirar":
            b = self._barra(ident)
            huella = [geo_choques.caja_obstaculo_barra(*barra(b), self._alto_minimo_barra)]
            extremos = {ident}
        else:
            ruta = next((r for r in enlaces(self.M) if r["id"] == ident), None)
            if ruta is None:
                return []
            huella = self._huella_ruta(ruta, self.flecha if tipo == "flecha" else None)
            extremos = {ruta["tid"], ruta["sid"]}

        # Se comprueba el cruce con la caja visible; un trazo paralelo puede pasar junto a ella.
        if tipo == "estirar":
            return [QRectF(*r) for r in self._choques_huella(huella, extremos, margen=0)]
        cajas = self._obstaculos_trazo(extremos)
        return [QRectF(*r) for r in geo_choques.solapa(cajas, huella, extremos, margen=0)]

    def _encima_de_rutas(self, rutas: list[dict[str, Any]], propios: set[str]) -> dict[str, list[QRectF]]:
        """Los tramos de `rutas` que quedan encima de un elemento ajeno (la misma comprobación que `_malas_trazo`, de una vez
        para varios enlaces): ID del enlace -> cajas de sus tramos que cruzan. No cuentan `propios` ni los extremos."""
        if not rutas:
            return {}
        extremos = set(propios).union(*({r["tid"], r["sid"]} for r in rutas))
        duenos: dict[int, str] = {}
        huella: list[Rect] = []
        for r in rutas:
            for caja in self._huella_ruta(r):
                duenos[id(caja)] = r["id"]
                huella.append(caja)
        malas: dict[str, list[QRectF]] = {}
        for caja in geo_choques.solapa(list(self._obstaculos_trazo(extremos)), huella, extremos, margen=0):
            malas.setdefault(duenos[id(caja)], []).append(QRectF(*caja))
        return malas

    def _tramos_encima(self, propios: set[str], completos: bool = True) -> dict[str, list[QRectF]]:
        """De los enlaces entre `propios` (con `completos` falso, los que tienen al menos un extremo en `propios`), los que
        quedan encima de un elemento ajeno: los tramos que se mueven con un grupo, los de una copia, los de una cadena."""
        def es_suyo(ruta: dict[str, Any]) -> bool:
            extremos = {ruta["tid"], ruta["sid"]}
            return extremos <= propios if completos else bool(extremos & propios)

        return self._encima_de_rutas([r for r in enlaces(self.M) if es_suyo(r)], propios)

    def _malas_nota(self, a: dict[str, Any]) -> list[QRectF]:
        n = self.anotacion(a["id"])
        return self._solapa([QRectF(rect_anotacion(n))], {a["id"]}) if n is not None else []

    def _malas_arrastre(self, a: dict[str, Any]) -> list[QRectF]:
        tipo = a.get("tipo")
        if tipo in ("tramo", "flecha", "estirar"):
            return self._malas_trazo(a)
        if tipo in ("anotacion", "tamano_anotacion"):
            return self._malas_nota(a)
        propios = set(a["ids"]) if tipo in ("borrador", "grupo") else {a["id"]}
        acciones, uniones = self._geometria_acciones()
        elementos = self._elementos_geometricos(acciones)
        propios.update(c["grupo"] for c in acciones if c["id"] in propios and not c["etapa"] and c.get("grupo"))
        huella = geo_choques.huella_arrastre(a, elementos, propios)
        tallos = self._tallos_union_arrastre(propios) if tipo != "marco" else set()
        if tipo in ("marco", "grupo"):
            marco_ids = set(a.get("marcos", ())) if tipo == "grupo" else propios
            huella.extend(r for i, r, _ in self._marcos_visibles() if i in marco_ids)
            propios.update(marco_ids)
        rects = self._choques_huella(huella, propios, geometria=(elementos, uniones), trazos_propios=tallos)
        if not rects:
            fijos = elementos + self._marcos_visibles()
            movidos = [t for t in self._trazos(uniones, propios=propios) if t.id not in tallos]
            rects = geo_obstaculos.chocan_trazos_movidos(fijos, movidos, propios)
        malas = [QRectF(*r) for r in rects]
        if malas or tipo not in ("marco", "grupo"):
            return malas
        cajas_m = self._cajas_del_gesto()
        if tipo == "grupo":
            marcos = list(a.get("marcos", []))
            huella_m = [Rect(*r.getRect()) for r in self._marcos_grupo(a)]
            for pid in marcos:
                if a["tipos"].get(pid) != "marco" and pid in cajas_m:
                    huella_m.append(rect_marco(cajas_m[pid]))
            propios.update(marcos)
            for pid in marcos:
                propios.update(geo_marcos.ancestros_visuales(self.M, pid))
        else:
            huella_m = huella
            propios.update(geo_marcos.ancestros_visuales(self.M, a["id"]))
        cajas = geo_choques.solapa_marcos(huella_m, cajas_m, propios, margen=MARGEN_SOLAPE)
        return [QRectF(*r) for r in cajas]

    def _hay_solape(self, a: dict[str, Any]) -> bool:
        return bool(self._malas_arrastre(a))

    def _caja_parcial_prevista(self, grupo_nodos: set[str]) -> dict[str, float] | None:
        """Rectángulo que tendría un parcial nuevo si contuviera `grupo_nodos`."""
        m_prev = dict(self.M)
        m_prev["partials"] = list(self.M.get("partials") or []) + [{"id": "__preview__", "kind": "partial"}]
        for clave in ("steps", "transitions", "macros"):
            m_prev[clave] = [
                {**item, "partial": "__preview__"} if item["id"] in grupo_nodos else item
                for item in self.M.get(clave, [])
            ]
        return cajas_parciales(m_prev).get("__preview__")

    def _componente_raiz(self, semillas: set[str]) -> tuple[set[str], set[str]]:
        """Nodos y barras conexos en el parcial raíz a partir de `semillas`."""
        adyacentes: dict[str, set[str]] = {}
        for t in self.ed.model["transitions"]:
            tid = t["id"]
            if self.parcial_de(tid) != self.raiz:
                continue
            for nid in t.get("preRefs", []) + t.get("postRefs", []):
                if self.parcial_de(nid) == self.raiz:
                    adyacentes.setdefault(tid, set()).add(nid)
                    adyacentes.setdefault(nid, set()).add(tid)
        for lnk in self.ed.model.get("draftLinks", []):
            a, b = lnk.get("fromRef"), lnk.get("toRef")
            if a and b and self.parcial_de(a) == self.raiz and self.parcial_de(b) == self.raiz:
                adyacentes.setdefault(a, set()).add(b)
                adyacentes.setdefault(b, set()).add(a)
        for bar in self.M.get("bars", []):
            extremos = [i for i in bar.get("arriba", []) + bar.get("abajo", []) if self.parcial_de(i) == self.raiz]
            for a in extremos:
                adyacentes.setdefault(a, set()).update(extremos)
        visitados: set[str] = set(semillas)
        pendientes = list(semillas)
        while pendientes:
            actual = pendientes.pop()
            for vecino in adyacentes.get(actual, ()):
                if vecino not in visitados:
                    visitados.add(vecino)
                    pendientes.append(vecino)
        barras = {
            b["id"]
            for b in self.M.get("bars", [])
            if any(i in visitados for i in b.get("arriba", []) + b.get("abajo", []))
        }
        return visitados, barras

    def _destino_parcial(self, p: QPointF) -> tuple[set[str], set[str], dict[str, float] | None, list[QRectF]]:
        """Evalúa soltar un parcial G en `p`: `(nodos, barras, caja_prevista, zonas_prohibidas)`."""
        x, y = self._esquina_parcial(p)
        caja_vacia = geo_choques.huella_ficha("parcial", x, y)
        if geo_choques.solapa_marcos([caja_vacia], cajas_parciales(self.M), margen=MARGEN_SOLAPE):
            return set(), set(), None, [QRectF(*caja_vacia)]
        rect_cubierta = Rect(x + SX, y, VACIO_W, VACIO_H)
        pos = posiciones(self.M)
        barras_por_id = {b["id"]: b for b in self.M.get("bars", [])}
        semillas: set[str] = set()
        for eid, r, etapa in self._elementos_geometricos():
            if not rect_cubierta.intersects(r):
                continue
            if eid in pos:
                semillas.add(eid)
            elif etapa and etapa in pos:
                semillas.add(etapa)
            elif eid in barras_por_id:
                extremos = [i for i in barras_por_id[eid].get("arriba", []) + barras_por_id[eid].get("abajo", [])
                            if i in pos]
                if not extremos:
                    return set(), set(), None, [QRectF(*caja_vacia)]
                semillas.update(extremos)
            else:
                return set(), set(), None, [QRectF(*caja_vacia)]
        if not semillas:
            return set(), set(), None, self._solapa([QRectF(*caja_vacia)], set())
        if any(self.parcial_de(nid) != self.raiz for nid in semillas):
            return set(), set(), None, [QRectF(*caja_vacia)]
        grupo_nodos, grupo_barras = self._componente_raiz(semillas)
        caja_destino = self._caja_parcial_prevista(grupo_nodos)
        if caja_destino is None:
            return set(), set(), None, [QRectF(*caja_vacia)]
        rect_dest = Rect(
            caja_destino["x0"], caja_destino["y0"],
            caja_destino["x1"] - caja_destino["x0"], caja_destino["y1"] - caja_destino["y0"] + 20,
        )
        if geo_choques.solapa_marcos([rect_dest], cajas_parciales(self.M), margen=MARGEN_SOLAPE):
            return set(), set(), None, [QRectF(*rect_dest)]
        qt_dest = QRectF(
            caja_destino["x0"], caja_destino["y0"],
            caja_destino["x1"] - caja_destino["x0"], caja_destino["y1"] - caja_destino["y0"],
        )
        malas_dest = self._solapa([qt_dest], grupo_nodos | grupo_barras)
        if malas_dest:
            return set(), set(), None, malas_dest
        return grupo_nodos, grupo_barras, caja_destino, []

    def _huella_ficha(self, tipo: str, p: QPointF) -> list[QRectF]:
        if tipo == "parcial":
            return self._destino_parcial(p)[3]
        x, y = self._modelo(p)
        caja = geo_choques.huella_ficha(tipo, x, y)
        if caja is None:
            return []
        if (
            (tipo == "accion" or tipo.startswith("accion:") or tipo == "forzado")
            and self._buscar_iman([], x, y, ACT_MIN)
        ):
            return []
        huella = [caja]
        if tipo.startswith("accion:"):
            huella.extend(geo_obstaculos.marca_ficha(tipo, x + SX, y, _Pintor.ancho))
        nodo = tipo in ("etapa", "etapa_inicial", "encapsulante", "transicion", "macroetapa")
        marcos_propios = self._marcos_de_ficha(p) if nodo else ()
        etapa = tipo in ("etapa", "etapa_inicial", "encapsulante")
        tallos_propios = self._tallos_de_union(QPointF(x + SX, y)) if etapa else ()
        malas = self._choques_huella(huella, set(), marcos_propios=marcos_propios, trazos_propios=tallos_propios)
        return [QRectF(*r) for r in malas]

    def _marcos_de_ficha(self, p):
        if not self.M["partials"]:
            return ()
        parcial = self.parcial_en(p)
        return {parcial} | geo_marcos.ancestros_visuales(self.M, parcial)

    def _tallos_union_arrastre(self, propios: set[str]) -> set[str]:
        """Tallos libres de las transiciones que se unirán al soltar el arrastre (como `_unir_cercanos`): son el
        enlace que va a nacer, no un obstáculo."""
        radio = min(RADIO_UNION / self._zoom(), RADIO_UNION_MAX)
        pos = posiciones(self.M)
        mios = [x for i in propios if i in pos for x in anclas(self.M, i, pos) if self._ancla_libre(x)]
        if not mios:
            return set()
        margen = radio + 80.0
        xs, ys = [x["pos"][0] for x in mios], [x["pos"][1] for x in mios]
        cerca = [i for i, (cx, cy) in pos.items() if i not in propios
                 and min(xs) - margen <= cx <= max(xs) + margen and min(ys) - margen <= cy <= max(ys) + margen]
        tallos = set()
        for otro in (o for i in cerca for o in anclas(self.M, i, pos)):
            for punto in mios:
                dx, dy = punto["pos"][0] - otro["pos"][0], punto["pos"][1] - otro["pos"][1]
                if dx * dx + dy * dy <= radio * radio and self._par_union(punto, otro) and self._ancla_libre(otro):
                    tallos.update(f"tallos:{x['id']}" for x in (punto, otro))
        return tallos

    def _tallos_de_union(self, p):
        radio = min(RADIO_UNION / self._zoom(), RADIO_UNION_MAX)
        candidatos = {"arriba": p + QPointF(0, H), "abajo": p - QPointF(0, H)}
        for t in self.M["transitions"]:
            if abs(t["y"] - p.y()) > 60 or abs(t["x"] + SX - p.x()) > 60:
                continue
            for a in anclas(self.M, t["id"]):
                q = candidatos.get(a["lado"])
                if q is None or not self._ancla_libre(a):
                    continue
                x, y = a["pos"]
                if (q.x() - x) ** 2 + (q.y() - y) ** 2 <= radio ** 2:
                    yield f"tallos:{t['id']}"

    def _libre(self, zona: QRectF, parcial: str | None = None) -> bool:
        """Comprueba los elementos y los marcos ajenos al parcial indicado."""
        rect = Rect(*zona.getRect())
        if any(geo_choques.toca(rect, r) for _, r, _ in self._elementos_geometricos()):
            return False
        propios = {parcial} | geo_marcos.ancestros_visuales(self.M, parcial) if parcial is not None else set()
        return not geo_choques.solapa_marcos([rect], cajas_parciales(self.M), propios)

    def _columna_expansion(self, x: int, y: int) -> int | None:
        return geo_choques.columna_expansion(x, y, lambda zona: self._libre(QRectF(*zona)))

    def _esquina_parcial(self, p: QPointF) -> tuple[int, int]:
        """La esquina superior izquierda (x, y del modelo, en la rejilla) del marco de un grafcet parcial nuevo soltado en p: el
        marco queda centrado en el punto, como una etapa."""
        return esquina_parcial(p.toTuple())

    def _posiciones_modelo(self) -> dict[str, tuple[float, float]]:
        return geo_equidistancia.posiciones_modelo(self.M)

    def _extensiones(self) -> dict[str, tuple[float, float]]:
        return geo_equidistancia.extensiones(self.M, _Pintor.ancho)

    def _pares_solape(self, propios: set[str], ajuste_vertical: bool = False) -> set[tuple[str, str]]:
        acciones, uniones = self._geometria_acciones()
        solidos = self._elementos_geometricos(acciones)
        marcas = {Rect(*c["marca"]) for c in acciones if c.get("marca")}
        pares = geo_choques.pares_solape(self.M, solidos, propios, ajuste_vertical, marcas)
        marcos = self._marcos_visibles()
        pares.update(geo_obstaculos.pares_marcos(solidos, marcos, propios))
        pares.update(geo_obstaculos.pares_trazos(solidos + marcos, self._trazos(uniones), propios))
        return pares

    def equidistanciar(self, ids: list[str] | None = None) -> list[str] | None:
        """«Equidistanciar alturas de la cadena», «…de la selección» o «…de todo el lienzo» (con `ids` None):
        `Editor.equidistribute` con la distancia estándar DY entre etapas y transiciones, que aumenta donde las acciones de
        una etapa lo piden (`_extensiones`). Una sola operación de deshacer, solo presentación: el modelo no cambia. Si con
        ello algo quedara encima de otro elemento, se abre hueco en la misma operación. Devuelve los ID de lo que
        se movió (vacío si ya estaba así, o no hay cadenas), o None si se rechazó."""
        self.reconstruir()
        pos = self._posiciones_modelo()
        cadenas = self.ed.chains(ids, pos)
        if not cadenas:
            self.informar("No hay una cadena de elementos enlazados que equidistanciar")
            self.cambiado.emit()
            return []
        propios = {i for c in cadenas for i in c}
        movidos: list[str] = []

        def hacer() -> None:
            extensiones = self._extensiones()
            punto = self._punto_de_deshacer()
            movidos.extend(geo_equidistancia.equidistribuir(
                self.ed, self.M, ids, pos, extensiones, DY, MARGEN_DISTRIBUCION, REJILLA_Y,
            ))
            if self.ed.action_layouts():
                if movidos:
                    self.reconstruir()
                firmas = self._firmas()
                filas = geo_huecos.filas_crecidas({}, firmas, propios)
                movidos.extend(sorted(self._bajar_travesanos(filas).difference(movidos)))
            if not movidos:  # ya estaba así: ni paso de deshacer ni cambio sin guardar
                self._deshacer_hasta(punto)
        motivo = self._atomico(
            "equidistanciar alturas", hacer, hueco=False, vista_actual=True, emitir=False, piezas=propios,
        )
        if motivo:
            motivo = MSG_EQUIDISTANCIA
            self.mensaje = motivo
            self.cambiado.emit()
            return None
        self.informar("Alturas equidistanciadas" if movidos else "Las alturas ya estaban equidistanciadas")
        self.cambiado.emit()
        return movidos
