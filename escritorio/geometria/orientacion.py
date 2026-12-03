"""Orientación automática de transiciones en ramas y vueltas por número de quiebros (sin Qt)."""
from typing import Any

from grafcet import routing


def _quiebros(pts: list[tuple[float, float]]) -> int:
    limpios = routing._limpia(pts)
    return max(0, len(limpios) - 2)


def _largo(pts: list[tuple[float, float]]) -> float:
    return sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def _evaluar(M: dict[str, Any], tid: str, sentido: str) -> tuple[int, int, float] | None:
    transiciones = []
    for t in M["transitions"]:
        if t["id"] == tid:
            copia = {k: v for k, v in t.items() if k != "orient"}
            if sentido != "abajo":
                copia["orient"] = sentido
            transiciones.append(copia)
        else:
            transiciones.append(t)
    estilos = {}
    for lid, st in (M.get("linkStyles") or {}).items():
        if lid.startswith(f"{tid}|"):
            nuevo = {k: v for k, v in st.items() if k != "route"}
            if nuevo:
                estilos[lid] = nuevo
        else:
            estilos[lid] = st
    prueba = {**M, "transitions": transiciones, "linkStyles": estilos}
    propios = [e for e in routing.enlaces(prueba) if e.get("tid") == tid and e["rol"] in ("pre", "post")]
    if len(propios) < 2:
        return None
    lista_quiebros = [_quiebros(e["pts"]) for e in propios]
    return sum(lista_quiebros), min(lista_quiebros), sum(_largo(e["pts"]) for e in propios)


def orientacion_automatica(M: dict[str, Any], tid: str) -> str:
    """Decide entre «abajo» (vertical) y horizontal («izquierda»/«derecha») al crear, insertar o mover una transición.

    Pasa a horizontal solo si dejarla vertical produce MÁS quiebros (escalones/zigzags) y al menos uno de sus enlaces
    queda en L limpia sobre el tramo horizontal; a igualdad, vertical («abajo»). Conserva «arriba» si se eligió a mano.
    """
    t = next((x for x in M.get("transitions", []) if x["id"] == tid), None)
    if t is None:
        return "abajo"
    actual = routing.orientacion(t)
    if actual == "arriba":
        return "arriba"
    if t.get("simulPre") or t.get("simulPost"):
        return actual
    if not t.get("preDib", t.get("pre")) or not t.get("postDib", t.get("post")):
        return actual
    vertical = _evaluar(M, tid, "abajo")
    if vertical is None:
        return actual
    quiebros_v = vertical[0]
    mejor_h: tuple[tuple[int, float, str], str] | None = None
    for sentido in ("izquierda", "derecha"):
        res = _evaluar(M, tid, sentido)
        if res is None:
            continue
        total_h, min_h, largo_h = res
        if min_h <= 1 and total_h < quiebros_v:
            clave = (total_h, largo_h, sentido)
            if mejor_h is None or clave < mejor_h[0]:
                mejor_h = (clave, sentido)
    return mejor_h[1] if mejor_h is not None else "abajo"
