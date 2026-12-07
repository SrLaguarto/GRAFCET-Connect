"""Caché incremental de descriptores y cajas para el dibujo en modo edición (sin Qt)."""
from typing import Any

from grafcet.routing import orientacion

from .descriptores import Clave, Descriptor, Grabadora


def _emitir(g: Grabadora, clave: Clave, descs: tuple[Descriptor, ...]) -> None:
    g.emitir_tupla(clave, descs)


def _congelar_segs(segs: list[dict[str, Any]] | None) -> Any:
    if not segs:
        return None if segs is None else ()
    if len(segs) == 1:
        s = segs[0]
        if not s.get("s") and not s.get("o") and not s.get("neg"):
            return s["t"]
    return tuple(
        (
            s["t"],
            bool(s.get("s")),
            bool(s.get("o")),
            tuple((g["id"], g["n"]) for g in neg) if (neg := s.get("neg")) else None,
        )
        for s in segs
    )


def _firma_transicion(
    t: dict[str, Any],
    pre: tuple[Any, ...],
    post: tuple[Any, ...],
    repetida: bool,
) -> tuple[Any, ...]:
    return (
        t["x"],
        t["y"],
        t.get("partial") or "g",
        orientacion(t),
        t.get("label", t["id"]),
        t.get("showLabel", True),
        bool(t.get("simulPre")),
        bool(t.get("simulPost")),
        pre,
        post,
        repetida,
        _congelar_segs(t.get("cond")),
    )


def _firma_etapa(s: dict[str, Any], nom_parcial: str | None) -> tuple[Any, ...]:
    return (
        s["x"],
        s["y"],
        s.get("label", s["id"]),
        bool(s["initial"]),
        s["kind"],
        s.get("partial") or "g",
        bool(s.get("activation")),
        nom_parcial,
    )


def _firma_enlace(e: dict[str, Any], parcial: Any) -> tuple[Any, ...]:
    return (
        e.get("sid"),
        e.get("tid"),
        parcial,
        tuple(e["pts"]),
        tuple(tuple(f["pts"]) for f in e["arrows"]),
    )


def _firma_accion(a: dict[str, Any]) -> tuple[Any, ...]:
    return (
        a["id"],
        a["kind"],
        bool(a.get("borrador")),
        _congelar_segs(a["text"]),
        _congelar_segs(a.get("cond")),
        a.get("trigger"),
        _congelar_segs(a.get("event")),
        bool(a.get("tmr")),
    )


def _firma_acciones(
    x: float,
    y: float,
    parcial: Any,
    disposicion: str,
    resaltar: bool,
    marcadas_etapa: tuple[str, ...],
    acciones: list[dict[str, Any]],
) -> tuple[Any, ...]:
    return (
        x,
        y,
        parcial,
        disposicion,
        resaltar,
        marcadas_etapa,
        tuple(_firma_accion(a) for a in acciones),
    )


def _copiar_union(u: dict[str, Any]) -> dict[str, Any]:
    return {"id": u["id"], "trazos": [list(tramo) for tramo in u["trazos"]]}


class PinturaEdicion:
    """Reutiliza tuplas de descriptores y cajas de los elementos intactos entre ediciones."""

    def __init__(self) -> None:
        self._clave_fuente: Any = None
        self._trans: dict[str, tuple[tuple[Any, ...], tuple[Descriptor, ...]]] = {}
        self._enlaces: dict[str, tuple[tuple[Any, ...], tuple[Descriptor, ...]]] = {}
        self._etapas: dict[str, tuple[tuple[Any, ...], tuple[Descriptor, ...]]] = {}
        self._acciones: dict[str, tuple[Any, ...]] = {}

    def preparar(self, clave_fuente: Any) -> None:
        if clave_fuente != self._clave_fuente:
            self._clave_fuente = clave_fuente
            self._trans.clear()
            self._enlaces.clear()
            self._etapas.clear()
            self._acciones.clear()

    def recuperar_transicion(
        self,
        g: Grabadora,
        t: dict[str, Any],
        pre: tuple[Any, ...],
        post: tuple[Any, ...],
        repetida: bool,
    ) -> bool:
        tid = t["id"]
        clave = ("transicion", tid)
        if g.actual != clave:
            return False
        prev = self._trans.get(tid)
        if prev is None or prev[0] != _firma_transicion(t, pre, post, repetida):
            return False
        _emitir(g, clave, prev[1])
        return True

    def guardar_transicion(
        self,
        g: Grabadora,
        t: dict[str, Any],
        pre: tuple[Any, ...],
        post: tuple[Any, ...],
        repetida: bool,
    ) -> None:
        tid = t["id"]
        clave = ("transicion", tid)
        if g.actual != clave:
            return
        descs = tuple(g.objetos.get(clave, ()))
        if descs:
            g.tuplas[clave] = descs
        self._trans[tid] = (_firma_transicion(t, pre, post, repetida), descs)

    def recuperar_enlace(self, g: Grabadora, e: dict[str, Any], parcial: Any) -> bool:
        eid = e["id"]
        clave = ("enlace", eid)
        if g.actual != clave:
            return False
        prev = self._enlaces.get(eid)
        if prev is None or prev[0] != _firma_enlace(e, parcial):
            return False
        _emitir(g, clave, prev[1])
        return True

    def guardar_enlace(self, g: Grabadora, e: dict[str, Any], parcial: Any) -> None:
        eid = e["id"]
        clave = ("enlace", eid)
        if g.actual != clave:
            return
        descs = tuple(g.objetos.get(clave, ()))
        if descs:
            g.tuplas[clave] = descs
        self._enlaces[eid] = (_firma_enlace(e, parcial), descs)

    def recuperar_etapa(self, g: Grabadora, s: dict[str, Any], nom_parcial: str | None) -> bool:
        sid = s["id"]
        clave = ("etapa", sid)
        if g.actual != clave:
            return False
        prev = self._etapas.get(sid)
        if prev is None or prev[0] != _firma_etapa(s, nom_parcial):
            return False
        _emitir(g, clave, prev[1])
        return True

    def guardar_etapa(self, g: Grabadora, s: dict[str, Any], nom_parcial: str | None) -> None:
        sid = s["id"]
        clave = ("etapa", sid)
        if g.actual != clave:
            return
        descs = tuple(g.objetos.get(clave, ()))
        if descs:
            g.tuplas[clave] = descs
        self._etapas[sid] = (_firma_etapa(s, nom_parcial), descs)

    def recuperar_acciones(
        self,
        g: Grabadora,
        s: dict[str, Any],
        acciones: list[dict[str, Any]],
        x: float,
        y: float,
        parcial: Any,
        disposicion: str,
        resaltar: bool,
        marcadas_etapa: tuple[str, ...],
        cajas: list[dict[str, Any]],
        uniones: list[dict[str, Any]] | None,
        ordenes: list[dict[str, Any]] | None,
    ) -> bool:
        sid = s["id"]
        prev = self._acciones.get(sid)
        if prev is None:
            return False
        firma_prev, con_uniones, con_ordenes, grupos, cajas_e, uniones_e, ordenes_e = prev
        if (uniones is not None and not con_uniones) or (ordenes is not None and not con_ordenes):
            return False
        if firma_prev != _firma_acciones(x, y, parcial, disposicion, resaltar, marcadas_etapa, acciones):
            return False
        if any(clave in g._cerradas or clave in g.tuplas or g.objetos.get(clave) for clave, _ in grupos):
            return False
        for clave, descs in grupos:
            g.entrar(clave)
            g.emitir_tupla(clave, descs)
        cajas.extend(dict(c) for c in cajas_e)
        if uniones is not None:
            uniones.extend(_copiar_union(u) for u in uniones_e)
        if ordenes is not None:
            ordenes.extend(dict(o) for o in ordenes_e)
        return True

    def guardar_acciones(
        self,
        g: Grabadora,
        s: dict[str, Any],
        acciones: list[dict[str, Any]],
        x: float,
        y: float,
        parcial: Any,
        disposicion: str,
        resaltar: bool,
        marcadas_etapa: tuple[str, ...],
        ord_ini: int,
        cajas_e: list[dict[str, Any]],
        uniones_e: list[dict[str, Any]],
        ordenes_e: list[dict[str, Any]],
        *,
        con_uniones: bool = True,
        con_ordenes: bool = True,
    ) -> None:
        sid = s["id"]
        claves = tuple(g._orden[ord_ini:])
        if not all(c == ("acciones", sid) or (len(c) == 2 and c[0] == "accion") for c in claves):
            return
        grupos = []
        for c in claves:
            descs = g.tuplas[c] if c in g.tuplas else tuple(g.objetos[c])
            g.tuplas[c] = descs
            grupos.append((c, descs))
        firma = _firma_acciones(x, y, parcial, disposicion, resaltar, marcadas_etapa, acciones)
        self._acciones[sid] = (
            firma,
            con_uniones,
            con_ordenes,
            tuple(grupos),
            tuple(dict(c) for c in cajas_e),
            tuple(_copiar_union(u) for u in uniones_e),
            tuple(dict(o) for o in ordenes_e),
        )

    def podar(self, tids: set[str], eids: set[str], sids: set[str]) -> None:
        for tabla, vivos in ((self._trans, tids), (self._enlaces, eids), (self._etapas, sids), (self._acciones, sids)):
            if len(tabla) > len(vivos):
                for k in [k for k in tabla if k not in vivos]:
                    del tabla[k]
