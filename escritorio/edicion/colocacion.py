"""Adaptadores a la geometría E1 para obstáculos, huecos y equidistancia."""
from __future__ import annotations

from typing import Any
from PySide6.QtCore import QPointF, QRectF
from grafcet.diagnostics import Diagnostic, DiagnosticError
from ..geometria import acciones as geo_acciones, choques as geo_choques, marcos as geo_marcos
from ..geometria import equidistancia as geo_equidistancia, textos as geo_textos
from ..anotaciones import rect as rect_anotacion
from ..geometria import obstaculos as geo_obstaculos
from ..geometria.base import Rect, barra, esquina_parcial, rect_marco
from ..geometria.choques import DESPLAZA_PASADAS, MARGEN_SOLAPE
from ..geometria.seleccion import anclas
from ..diagrama import (
    ACT_MIN, H, REJILLA, SX, VACIO_H, VACIO_W, _Pintor, cajas_parciales, enlaces, medida_comentario, posiciones,
)
from .constantes import DY, MSG_EQUIDISTANCIA, MSG_SOLAPE, MSG_TEXTO_ENCIMA, RADIO_UNION, RADIO_UNION_MAX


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

    def _poner_comentario_sin_solape(self, ident: str, texto: str) -> None:
        self.ed.set_comment(ident, texto)
        self.reconstruir()
        dueno = geo_textos.duenos_comentarios(self.M).get(ident, ident)
        posiciones_com = geo_textos.posiciones_comentarios(self.M, _Pintor.ancho, medida_comentario)
        if ident not in posiciones_com:
            return
        x, y = posiciones_com[ident]
        w, h = medida_comentario(texto.strip())
        huella = [Rect(x, y - h / 2, w, h)]
        if self._choques_huella(huella, {dueno}, margen=0):
            raise DiagnosticError(Diagnostic("D-FORMATO", MSG_SOLAPE))

    def _notificar_textos_transicion(self, tid: str, *, reconstruir: bool = True, comprobar: bool = True) -> None:
        self.cambia(reconstruir=reconstruir, emitir=False)
        encima = self._aviso_textos_transicion(tid) if comprobar else []
        self.cambiado.emit()
        self._marcar_encima(encima)

    def _aviso_textos_transicion(self, tid: str) -> list[QRectF]:
        huella = [Rect(*r.getRect()) for r, i in self._textos_transiciones() if i == tid]
        huella.extend(r for i, r in geo_choques.comentarios_dibujados(self.M, _Pintor.ancho, medida_comentario)
                      if i == tid)
        malas = self._choques_huella(huella, {tid}, margen=0)
        if malas:
            self.informar(MSG_TEXTO_ENCIMA)
            self.parpadeo.iniciar([tid], emitir=False)
        return [QRectF(*r) for r in malas]

    def _situacion(self, clave: str) -> tuple[float, float, list[dict[str, Any]], bool] | None:
        return geo_acciones.situacion(self.M, clave)

    def _choques(self, clave: str, disposicion: str) -> list[tuple[QRectF, float, float, float]]:
        choques = geo_choques.choques(
            self._vista_sin_distribuir, clave, disposicion, self._previas,
            _Pintor.ancho, medida_comentario, self._alto_minimo_barra,
        )
        return [(QRectF(*r), ancla, izq, derecha) for r, ancla, izq, derecha in choques]

    def _desplazar(self, corte: float, d: int, propio: str) -> None:
        ed = self.ed
        plan = geo_choques.plan_desplazamiento(
            self._vista_sin_distribuir, ed.bars(), ed.draft_actions(), ed.link_styles(), corte, d, propio,
        )
        for ident, x, y in plan.nodos:
            ed.move(ident, x, y)
        for ident, x, medida, ensanchar in plan.barras:
            if ensanchar:
                ed.resize_bar(ident, x, medida)
            else:
                ed.move_bar(ident, x, medida)
        if plan.sueltas:
            ed.update_draft_actions(plan.sueltas)
        for ident, estilo in plan.estilos.items():
            ed.set_link_style(ident, estilo)

    def _despejar(self, clave: str, reconstruir: bool = True) -> bool:
        """Que las acciones de la etapa (o del grupo suelto) `clave`, con la colocación elegida, no queden encima de otro
        elemento. Si ya caben, no hace nada. Si no, abre hueco: desplaza a la derecha, con sus enlaces, todo lo que empieza
        donde empieza el primer obstáculo o más allá (`_desplazar`), lo justo para dejar el margen y en pasos de rejilla, hasta
        DESPLAZA_MAX. Si no se consigue (el obstáculo está a la izquierda de la etapa o debajo de ella, o pide más de
        DESPLAZA_MAX), deshace lo desplazado y lo deja como está. Devuelve si cabe. Va dentro de una operación atómica."""
        if reconstruir:
            self.reconstruir()
        disposicion = self.colocacion(clave)
        choques = self._choques(clave, disposicion)
        if not choques:
            return True
        x, _, _, suelto = geo_acciones.situacion(self._vista_sin_distribuir, clave)
        n, rehacer, total = len(self.ed.undo_stack), list(self.ed.redo_stack), 0
        for _ in range(DESPLAZA_PASADAS):
            limites = [(r.left(), ancla, izq, derecha) for r, ancla, izq, derecha in choques]
            siguiente = geo_choques.proximo_desplazamiento(
                limites, x if suelto else x + H, total, self._desplazamiento_maximo,
            )
            if siguiente is None:
                break
            corte, d = siguiente
            total += d
            self._desplazar(corte, d, clave)
            self.reconstruir()
            choques = self._choques(clave, disposicion)
            if not choques:
                return True
        while len(self.ed.undo_stack) > n:  # no se pudo: ningún desplazamiento a medias
            self.ed.undo()
        self.ed.redo_stack[:] = rehacer  # (lo deshecho no se puede rehacer: la pila de rehacer, como estaba)
        self.reconstruir()
        return False

    def _firmas(self) -> dict[str, tuple[Any, ...]]:
        return geo_acciones.firmas(geo_acciones.colocadas(self._vista_sin_distribuir, _Pintor.ancho))

    def _asegurar_hueco(self, antes: dict[str, tuple[Any, ...]]) -> None:
        """Aparta los obstáculos que se pueden desplazar en la misma operación de deshacer."""
        self.reconstruir()
        despues = self._firmas()
        etapas = {s["id"] for s in self.M["steps"]}
        for clave in geo_choques.candidatos_hueco(antes, despues, etapas):
            self._previas = antes.get(clave, ())
            try:
                self._despejar(clave, reconstruir=False)
            finally:
                self._previas = ()

    def _acciones_encima(self, antes: dict[str, tuple[Any, ...]], uniones_antes) -> bool:
        """Comprueba solo las cajas y marcas creadas o cambiadas en la edición de acciones."""
        anteriores = {f[0]: f[1:] for fs in antes.values() for f in fs}
        actuales = {f[0]: (dueno, f[1:]) for dueno, fs in self._firmas().items() for f in fs}
        reemplazadas = {forma for ident, forma in anteriores.items() if ident not in actuales}
        nuevos = {
            ident: dueno for ident, (dueno, forma) in actuales.items()
            if forma != anteriores.get(ident) and forma not in reemplazadas
        }
        acciones, uniones = self._geometria_acciones()
        uniones_nuevas = [u for u in uniones if u not in uniones_antes]
        if not nuevos and not uniones_nuevas:
            return False
        solidos = self._elementos_geometricos(acciones) + self._marcos_visibles()
        trazos = list(self._trazos(uniones)) if nuevos else []
        for caja in acciones:
            ident = caja["id"]
            if ident not in nuevos:
                continue
            propios = {nuevos[ident], ident}
            huella = list(geo_choques.cajas_accion(caja))
            if geo_choques.solapa(solidos, huella, propios, margen=0):
                return True
            if geo_obstaculos.choca_trazos(trazos, huella, propios):
                return True
        return any(geo_obstaculos.chocan_trazos_movidos(solidos, [t], t.extremos)
                   for t in geo_obstaculos.trazos_acciones(uniones_nuevas))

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

    def _nota_cabe(self, x: float, y: float, ancho: float, alto: float) -> bool:
        """Si un texto o una imagen con su esquina en (x, y) del modelo invadiría otro elemento."""
        return not self._solapa([QRectF(x + SX, y, ancho, alto)], set())

    def _editar_anotacion_sin_solape(self, ident, anterior, datos):
        self.ed.update_annotation(ident, **datos)
        self.reconstruir()
        nueva = self.anotacion(ident)
        if rect_anotacion(nueva) != rect_anotacion(anterior) and self._malas_nota({"id": ident}):
            raise DiagnosticError(Diagnostic("D-FORMATO", MSG_SOLAPE))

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
        ello algo quedara encima de otro elemento que antes no tocaba, no cambia nada y se avisa. Devuelve los ID de lo que
        se movió (vacío si ya estaba así, o no hay cadenas), o None si se rechazó."""
        self.reconstruir()
        pos = self._posiciones_modelo()
        cadenas = self.ed.chains(ids, pos)
        if not cadenas:
            self.informar("No hay una cadena de elementos enlazados que equidistanciar")
            self.cambiado.emit()
            return []
        propios = {i for c in cadenas for i in c}
        antes, sucio = self._pares_solape(propios, True), self.ed.dirty
        trazos_antes = set(self._tramos_encima(propios, completos=False))
        movidos: list[str] = []

        def hacer() -> None:
            extensiones = self._extensiones()
            movidos.extend(geo_equidistancia.equidistribuir(
                self.ed, self.M, ids, pos, extensiones, DY, MARGEN_SOLAPE, REJILLA,
            ))
            self.reconstruir()
            trazos = set(self._tramos_encima(propios, completos=False))
            if self._pares_solape(propios, True) - antes or trazos - trazos_antes:
                raise DiagnosticError(Diagnostic("D-FORMATO", MSG_EQUIDISTANCIA))
        # La vista ya es la de ahora al empezar (arriba) y al acabar `hacer`; el refresco de la ventana, uno solo, tras el mensaje.
        motivo = self._atomico("equidistanciar alturas", hacer, hueco=False, vista_actual=True, vista_al_final=True, emitir=False)
        if motivo:
            self.ed.dirty = sucio  # lo que se deshizo no cuenta como un cambio sin guardar
            self.mensaje = motivo
            self.cambiado.emit()
            return None
        self.informar("Alturas equidistanciadas" if movidos else "Las alturas ya estaban equidistanciadas")
        self.cambiado.emit()
        return movidos
