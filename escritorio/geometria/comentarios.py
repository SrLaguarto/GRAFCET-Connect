"""Distribución horizontal de la vista por comentarios y separación de recuadros."""
from collections import OrderedDict, defaultdict
from copy import deepcopy
from heapq import heapify, heappop, heappush
from typing import Any

from grafcet.routing import orientacion

from . import enlaces, marcos, textos
from .acciones import grupos_sueltos
from .base import SX, MedirComentario, MedirTexto, Rect, cruza
from .choques import MARGEN_DISTRIBUCION
from .indice_filas import IndiceFilas

_ELEMENTOS = ("steps", "macros", "transitions", "bars", "annotations")


def _corrida(r: Rect, dx: float) -> Rect:
    return Rect(r.x + dx, r.y, r.w, r.h)


def _alrededor(r: Rect) -> Rect:
    m = textos.MARGEN_COMENTARIO
    return r.adjusted(-m, -m, m, m)


def _centros(M: dict[str, Any]) -> dict[str, float]:
    return {n["id"]: n["x"] + SX for clave in ("steps", "macros", "transitions") for n in M.get(clave, [])}


def _componentes(claves, vecinos: dict[Any, list[Any]]) -> list[list[Any]]:
    grupos = []
    vistos: set[Any] = set()
    for ident in claves:
        if ident in vistos:
            continue
        grupo = [ident]
        vistos.add(ident)
        for i in grupo:
            for j in vecinos[i]:
                if j not in vistos:
                    vistos.add(j)
                    grupo.append(j)
        grupos.append(grupo)
    return grupos


def _enlazados_transicion(t: dict[str, Any], mapa: dict[str, int]) -> list[str]:
    return [
        sid
        for lado in ("pre", "post")
        for sid in t.get(lado + "Dib", t.get(lado, []))
        if sid in mapa
    ]


def _jerarquia_columnas(
    M: dict[str, Any], cajas: dict[str, list[Rect]], nodos: dict[str, float]
) -> tuple[list[list[str]], list[list[int]], list[list[int]]]:
    """Agrupa en tres niveles: ramas verticales rectas, retornos de una columna y barras con lo que cuelga."""
    vec_l1: dict[str, list[str]] = defaultdict(list)
    for t in M["transitions"]:
        tid = t["id"]
        for lado in ("pre", "post"):
            for sid in t.get(lado + "Dib", t.get(lado, [])):
                if nodos.get(sid) == nodos[tid]:
                    vec_l1[tid].append(sid)
                    vec_l1[sid].append(tid)
    bloques_l1 = _componentes(cajas, vec_l1)
    l1_de = {ident: n for n, b in enumerate(bloques_l1) for ident in b}

    vec_l2: dict[int, list[int]] = defaultdict(list)
    for t in M["transitions"]:
        tid = t["id"]
        if tid in l1_de and len(bloques_l1[l1_de[tid]]) == 1:
            cols = {l1_de[sid] for sid in _enlazados_transicion(t, l1_de)}
            if len(cols) == 1:
                col = next(iter(cols))
                vec_l2[l1_de[tid]].append(col)
                vec_l2[col].append(l1_de[tid])
    bloques_l2 = _componentes(range(len(bloques_l1)), vec_l2)
    l2_de = {ident: n2 for n2, l1s in enumerate(bloques_l2) for n1 in l1s for ident in bloques_l1[n1]}

    vec_l3: dict[int, list[int]] = defaultdict(list)
    for b in M.get("bars", []):
        bid = b["id"]
        if bid not in l2_de:
            continue
        b2 = l2_de[bid]
        for ident in list(b.get("arriba", ())) + list(b.get("abajo", ())):
            if ident in l2_de and l2_de[ident] != b2:
                vec_l3[b2].append(l2_de[ident])
                vec_l3[l2_de[ident]].append(b2)
    for t in M["transitions"]:
        tid = t["id"]
        if orientacion(t) != "abajo" and tid in l1_de and len(bloques_l1[l1_de[tid]]) == 1:
            cols2 = {l2_de[sid] for sid in _enlazados_transicion(t, l2_de)}
            if len(cols2) > 1:
                t2 = l2_de[tid]
                for c2 in cols2:
                    if c2 != t2:
                        vec_l3[t2].append(c2)
                        vec_l3[c2].append(t2)
    bloques_l3 = _componentes(range(len(bloques_l2)), vec_l3)
    return bloques_l1, bloques_l2, bloques_l3


def _columnas(M: dict[str, Any], cajas: dict[str, list[Rect]], nodos: dict[str, float]) -> list[list[str]]:
    """Agrupa las columnas completas (ramas verticales, transiciones de retorno y barras con sus ramas)."""
    bloques_l1, bloques_l2, bloques_l3 = _jerarquia_columnas(M, cajas, nodos)
    return [
        [i for n2 in l2s for n1 in bloques_l2[n2] for i in bloques_l1[n1]]
        for l2s in bloques_l3
    ]


def _orden_reservas(grupos: list[list[str]], siguientes: list[set[int]]) -> list[list[str]]:
    depende = [0] * len(grupos)
    for destinos in siguientes:
        for j in destinos:
            depende[j] += 1
    pendientes = dict.fromkeys(range(len(grupos)))
    libres = [i for i in pendientes if not depende[i]]
    heapify(libres)
    orden = []
    while pendientes:
        # Si varias reservas se condicionan mutuamente, conserva el orden del dibujo.
        k = heappop(libres) if libres else next(iter(pendientes))
        orden.append(grupos[k])
        del pendientes[k]
        for j in siguientes[k]:
            depende[j] -= 1
            if j in pendientes and not depende[j]:
                heappush(libres, j)
    return orden


def _separacion(rects: list[tuple[Rect, bool]], fijos: IndiceFilas) -> float:
    """Menor avance que despeja el comentario y los choques nuevos de los elementos desplazados."""
    candidatos = []
    inicial = 0.0
    for r, nota in rects:
        if not r.w or not r.h:
            continue
        limites = r.limites()
        izq, arriba, der, abajo = limites
        cercanos = [entrada for _, entrada in fijos.buscar(arriba, abajo) if entrada[0][2] > izq]
        candidatos.append((r, nota, limites, cercanos))
        for f, original, otra_nota, avance in cercanos:
            if f[0] < der and (nota or otra_nota or (avance and not cruza(limites, original))):
                inicial = max(inicial, f[2] - r.left())
    if inicial <= 1e-9:
        return 0.0
    return _despejar(candidatos, inicial)


def _despejar(candidatos, dx: float) -> float:
    # El desplazamiento solo crece. Cada obstáculo se consume una vez, al alcanzar su borde izquierdo.
    listas = []
    for r, nota, limites, cercanos in candidatos:
        bordes = sorted((f[0], f[2]) for f, original, otra_nota, _ in cercanos
                        if nota or otra_nota or not cruza(limites, original))
        listas.append((r, bordes))
    indices = [0] * len(listas)
    while True:
        tope = dx
        for i, (r, bordes) in enumerate(listas):
            x = r.x + dx
            izq, der = sorted((x, x + r.w))
            j = indices[i]
            while j < len(bordes) and bordes[j][0] < der:
                derecha = bordes[j][1]
                if izq < derecha:
                    tope = max(tope, derecha - r.left())
                j += 1
            indices[i] = j
        if tope <= dx + 1e-9:
            return dx
        dx = tope


class _IndiceReservas:
    """Cruces con las cajas reservadas por los comentarios de etapa."""

    def __init__(self, notas: dict[str, Rect], duenos: dict[str, str]) -> None:
        self._indice = IndiceFilas()
        for i, nota in notas.items():
            ampliada = _alrededor(nota).limites()
            self._indice.agregar(ampliada[1], ampliada[3], (duenos.get(i, i), nota.limites(), ampliada))

    def cruces(self, cajas):
        for ident, rects in cajas.items():
            for r in rects:
                if not r.w or not r.h:
                    continue
                limites = r.limites()
                for _, (i, _, margen) in self._indice.buscar(limites[1], limites[3]):
                    if i != ident and cruza(margen, limites):
                        yield i, ident

    def choca(self, ident: str, rect: Rect) -> bool:
        limites = rect.limites()
        ampliada = _alrededor(rect).limites()
        # Basta consultar la ampliación de la nota y la de la caja para comprobar ambos sentidos.
        return any(
            ident != i and (cruza(nota, ampliada) or (rect.w and rect.h and cruza(margen, limites)))
            for _, (i, nota, margen) in self._indice.buscar(ampliada[1], ampliada[3])
        )

    def admite(self, cajas: dict[str, list[Rect]]) -> bool:
        return not any(self.choca(i, r) for i, rects in cajas.items() for r in rects)


class _Disposicion:
    """Medidas, ramas y cruces que se conservan aunque cambien las cápsulas."""

    def __init__(self, M: dict[str, Any], medir: MedirTexto, medir_comentario: MedirComentario) -> None:
        candidatos = dict(textos._candidatos_comentarios(M, medir, medir_comentario))
        self.duenos = textos.duenos_comentarios(M)
        transiciones = {t["id"] for t in M["transitions"] if t.get("comment")}
        self.notas = {i: r for i, r in candidatos.items() if i not in transiciones}
        self.transiciones = {i: r for i, r in candidatos.items() if i in transiciones}
        self._rects_notas = {id(r) for r in self.notas.values()}
        self._cajas: dict[str, list[Rect]] = defaultdict(list)
        for i, r in textos._obstaculos_etiquetas_comentarios(M, medir):
            self._cajas[i].append(r)
        for i, r in self.notas.items():
            self._cajas[self.duenos.get(i, i)].append(r)
        self._centros = _centros(M)
        self._l1, self._l2, self._l3 = _jerarquia_columnas(M, self._cajas, self._centros)
        self._l1_de = {i: n1 for n1, b in enumerate(self._l1) for i in b}
        self._l2_de = {i: n2 for n2, l1s in enumerate(self._l2) for n1 in l1s for i in self._l1[n1]}
        self._l3_de = {
            i: n3
            for n3, l2s in enumerate(self._l3)
            for n2 in l2s
            for n1 in self._l2[n2]
            for i in self._l1[n1]
        }
        self._reservas = _IndiceReservas(self.notas, self.duenos)
        self._cruces = set(self._reservas.cruces(self._cajas))
        self._libre = self._reservas.admite(self._cajas) and self._reservas.admite(self.moviles({}, {}))

    def es_nota(self, r: Rect) -> bool:
        return id(r) in self._rects_notas

    def moviles(self, extras: dict[str, list[Rect]], derechas: dict[str, float]) -> dict[str, list[Rect]]:
        cajas = {i: [textos.junto_a_capsula(r, derechas.get(i, 0))] for i, r in self.transiciones.items()}
        for i, rects in extras.items():
            cajas.setdefault(i, []).extend(rects)
        return cajas

    def admite(self, moviles: dict[str, list[Rect]]) -> bool:
        return self._libre and self._reservas.admite(moviles)

    def para_distribuir(self, moviles: dict[str, list[Rect]]) -> tuple[dict[str, list[Rect]], list[list[str]]]:
        cajas = {**self._cajas}
        for i, rects in moviles.items():
            cajas[i] = [*cajas.get(i, ()), *rects]
        cruces = self._cruces | set(self._reservas.cruces(moviles))
        partidas_l3 = {self._l3_de[a] for a, b in cruces if a in self._l3_de and self._l3_de[a] == self._l3_de.get(b)}
        partidas_l2 = {self._l2_de[a] for a, b in cruces if a in self._l2_de and self._l2_de[a] == self._l2_de.get(b)}
        partidas_l1 = {self._l1_de[a] for a, b in cruces if a in self._l1_de and self._l1_de[a] == self._l1_de.get(b)}
        grupos: list[list[str]] = []
        for n3, l2s in enumerate(self._l3):
            if n3 not in partidas_l3:
                grupos.append([i for n2 in l2s for n1 in self._l2[n2] for i in self._l1[n1]])
                continue
            for n2 in l2s:
                if n2 not in partidas_l2:
                    grupos.append([i for n1 in self._l2[n2] for i in self._l1[n1]])
                    continue
                for n1 in self._l2[n2]:
                    if n1 not in partidas_l1:
                        grupos.append(self._l1[n1])
                    else:
                        grupos.extend([i] for i in self._l1[n1])
        grupos.extend([i] for i in moviles if i not in self._l1_de)
        grupos.sort(key=lambda ids: min((self._centros.get(i, cajas[i][0].x), cajas[i][0].y, i) for i in ids))
        return cajas, _prioridad(grupos, cruces)


def _prioridad(grupos: list[list[str]], cruces: set[tuple[str, str]]) -> list[list[str]]:
    grupo_de = {i: n for n, grupo in enumerate(grupos) for i in grupo}
    entre_grupos = {(grupo_de[i], grupo_de[j]) for i, j in cruces if grupo_de[i] != grupo_de[j]}
    siguientes: list[set[int]] = [set() for _ in grupos]
    for i, j in entre_grupos:
        # En un cruce en ambos sentidos, el grupo anterior tiene prioridad.
        if i < j or (j, i) not in entre_grupos:
            siguientes[i].add(j)
    return _orden_reservas(grupos, siguientes)


def _desplazamientos(
    disposicion: _Disposicion, moviles: dict[str, list[Rect]],
) -> tuple[dict[str, float], dict[str, Rect]]:
    cajas, grupos = disposicion.para_distribuir(moviles)
    dxs: dict[str, float] = {}
    fijos = IndiceFilas()
    for grupo in grupos:
        rects = [(r, disposicion.es_nota(r)) for i in grupo for r in cajas[i]]
        dx = _separacion(rects, fijos)
        if dx:
            dxs.update((i, dx) for i in grupo)
        for r, nota in rects:
            original = _alrededor(r)
            fija = _corrida(original, dx)
            if fija.w and fija.h:
                fijos.agregar(fija.top(), fija.bottom(), (fija.limites(), original.limites(), nota, dx))
    reservas = {
        i: _corrida(r, dxs.get(disposicion.duenos.get(i, i), 0.0))
        for i, r in disposicion.notas.items()
    }
    return dxs, reservas


def _necesita_distribucion(M: dict[str, Any]) -> bool:
    if "_reservas_comentarios" in M:
        return False
    return textos.hay_comentarios_anclados(M) or len(M.get("partials") or ()) >= 2


_CACHE_DISTRIBUIR: OrderedDict[tuple[Any, ...], tuple[Any, ...]] = OrderedDict()
_MAX_CACHE_DISTRIBUIR = 16


def _congelar_com(valor: Any) -> Any:
    if isinstance(valor, dict):
        return tuple(sorted((k, _congelar_com(v)) for k, v in valor.items()))
    if isinstance(valor, list):
        return tuple(_congelar_com(v) for v in valor)
    return valor


def _firma_distribuir(
    M: dict[str, Any],
    medir: MedirTexto,
    medir_comentario: MedirComentario,
    ignorar_marcos: set[str] | frozenset[str],
) -> tuple[Any, ...]:
    pasos = tuple(
        (s["id"], s["x"], s["y"], s.get("partial"), s.get("comment"), s.get("actionLayout", "fila"),
         tuple(marcos._firma_accion_marco(a) for a in s.get("actions", ())))
        for s in M.get("steps", ())
    )
    trans = tuple(
        (t["id"], t["x"], t["y"], t.get("partial"), t.get("label", t["id"]), t.get("showLabel", True),
         orientacion(t), t.get("comment"), tuple(t.get("preDib", t.get("pre", ()))),
         tuple(t.get("postDib", t.get("post", ()))), bool(t.get("simulPre")), bool(t.get("simulPost")),
         marcos._firma_segs_marco(t.get("cond")))
        for t in M.get("transitions", ())
    )
    macros = tuple((m["id"], m["x"], m["y"], m.get("partial")) for m in M.get("macros", ()))
    barras = tuple(
        (b["id"], b["x"], b["y"], b["ancho"], b["kind"], tuple(b.get("arriba", ())), tuple(b.get("abajo", ())))
        for b in M.get("bars", ())
    )
    notas = tuple(
        (n["id"], n["x"], n["y"], n["width"], n["height"], n.get("partialRef"))
        for n in M.get("annotations", ())
    )
    parciales = tuple(
        (p["id"], p.get("kind"), p.get("owner"), p.get("vacio"), p.get("x"), p.get("y"))
        for p in M.get("partials") or ()
    )
    return (
        medir, medir_comentario, frozenset(ignorar_marcos),
        pasos, trans, macros, barras, notas, parciales,
        tuple(M.get("actionComments", {}).items()),
        _congelar_com(M.get("draftActions")) if M.get("draftActions") else (),
        _congelar_com(M.get("linkStyles")) if M.get("linkStyles") else (),
        _congelar_com(M.get("actionOrder")) if M.get("actionOrder") else (),
        _congelar_com(M.get("actionLayouts")) if M.get("actionLayouts") else (),
    )


def _aplicar_plan_distribuir(
    M: dict[str, Any],
    plan: tuple[Any, ...],
    medir: MedirTexto,
    medir_comentario: MedirComentario,
) -> dict[str, Any]:
    dxs, reservas, dx_parcial, dx_elems, rects_com, rects_fin = plan
    vista = _aplicar(M, dxs, reservas, recalcular_enlaces=not dx_parcial)
    if not dx_parcial:
        _fijar_rects_comentarios(vista, rects_com, medir, medir_comentario)
        return vista
    nueva = _aplicar_marcos(vista, dx_parcial, dx_elems)
    _fijar_rects_comentarios(nueva, rects_fin, medir, medir_comentario)
    return nueva


def distribuir(
    M: dict[str, Any], medir: MedirTexto, medir_comentario: MedirComentario,
    extras: dict[str, list[Rect]] | None = None, derechas: dict[str, float] | None = None,
    *, ignorar_marcos: set[str] | frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """Aplica los desplazamientos por comentarios y separación de recuadros sin escribir en la presentación."""
    if not _necesita_distribucion(M):
        return M
    hay_anclados = textos.hay_comentarios_anclados(M)
    usar_cache = not extras and not derechas and hay_anclados and _MAX_CACHE_DISTRIBUIR > 0
    firma: tuple[Any, ...] | None = None
    if usar_cache:
        firma = _firma_distribuir(M, medir, medir_comentario, ignorar_marcos)
        plan = _CACHE_DISTRIBUIR.get(firma)
        if plan is not None:
            _CACHE_DISTRIBUIR.move_to_end(firma)
            return _aplicar_plan_distribuir(M, plan, medir, medir_comentario)
    if hay_anclados:
        disposicion = _Disposicion(M, medir, medir_comentario)
        dxs, reservas = _desplazamientos(disposicion, disposicion.moviles(extras or {}, derechas or {}))
    else:
        dxs, reservas = {}, {}
    vista, plan_out = _aplicar_con_marcos_y_plan(M, dxs, reservas, medir, medir_comentario, ignorar_marcos)
    if usar_cache and firma is not None:
        _CACHE_DISTRIBUIR[firma] = plan_out
        if len(_CACHE_DISTRIBUIR) > _MAX_CACHE_DISTRIBUIR:
            _CACHE_DISTRIBUIR.popitem(last=False)
    return vista


def _mover_barra(b: dict[str, Any], dxs: dict[str, float], nodos: dict[str, float]) -> dict[str, Any]:
    dx_b = dxs.get(b["id"], 0.0)
    conectados = [i for i in list(b.get("arriba", ())) + list(b.get("abajo", ())) if i in nodos]
    if conectados and any(dxs.get(i, 0.0) != dx_b for i in conectados):
        izq0 = float(b["x"]) + SX
        der0 = izq0 + float(b["ancho"])
        holgura_izq = max(0.0, min(nodos[i] for i in conectados) - izq0)
        holgura_der = max(0.0, der0 - max(nodos[i] for i in conectados))
        nueva_izq = min(izq0 + dx_b, min(nodos[i] + dxs.get(i, 0.0) for i in conectados) - holgura_izq)
        nueva_der = max(der0 + dx_b, max(nodos[i] + dxs.get(i, 0.0) for i in conectados) + holgura_der)
        return {**b, "x": nueva_izq - SX, "ancho": nueva_der - nueva_izq}
    return _mover(b, dx_b)


def _aplicar(
    M: dict[str, Any],
    dxs: dict[str, float],
    reservas: dict[str, Rect],
    *,
    recalcular_enlaces: bool = True,
) -> dict[str, Any]:
    vista = {**M, "_reservas_comentarios": dict(reservas)}
    recalc_pendiente = bool(vista.pop("_recalcular_links", False))
    if dxs:
        nodos = _centros(M)
        for clave in _ELEMENTOS:
            if clave in M:
                if clave == "bars":
                    vista[clave] = [_mover_barra(b, dxs, nodos) for b in M[clave]]
                else:
                    vista[clave] = [_mover(n, dxs.get(n["id"], 0)) for n in M[clave]]
        if M.get("draftActions"):
            sueltas = {a["id"]: dxs.get(g, 0) for g, miembros in grupos_sueltos(M).items() for a in miembros}
            vista["draftActions"] = [_mover(a, sueltas.get(a["id"], 0)) for a in M["draftActions"]]
        if recalcular_enlaces:
            enlaces.recalcular(vista)
        else:
            vista["_recalcular_links"] = True
    elif not recalcular_enlaces:
        if recalc_pendiente:
            vista["_recalcular_links"] = True
    elif recalc_pendiente:
        enlaces.recalcular(vista)
    elif not reservas and enlaces._vigentes(M):
        pass
    elif "links" in vista:
        enlaces.fijar(vista)
    else:
        enlaces.resolver(vista)
    return vista


def _desplazamientos_raiz_en_franja(
    vista: dict[str, Any],
    cajas: dict[str, dict[str, float]],
    dx_parcial: dict[str, float],
    medir: MedirTexto,
    medir_comentario: MedirComentario,
    rects_com: list[tuple[str, Rect]] | None = None,
) -> dict[str, float]:
    """Desplaza elementos del parcial raíz a la derecha de un recuadro movido si quedarían pisados en su franja."""
    pertenencia = marcos.parciales_dibujo(vista)
    cajas_elem: dict[str, list[Rect]] = defaultdict(list)
    for ident, r in textos._obstaculos_etiquetas_comentarios(vista, medir):
        if pertenencia.get(ident, "g") == "g":
            cajas_elem[ident].append(r)
    fuente_com = textos.rects_comentarios(vista, medir, medir_comentario) if rects_com is None else rects_com
    for ident, r in fuente_com:
        if pertenencia.get(ident, "g") == "g":
            cajas_elem[ident].append(r)
    if not cajas_elem:
        return {}
    grupos = _columnas(vista, cajas_elem, _centros(vista))
    movidos = [
        (cajas[pid]["x0"], cajas[pid]["y0"], cajas[pid]["x1"] + dx, cajas[pid]["y1"])
        for pid, dx in dx_parcial.items()
    ]
    dxs: dict[str, float] = {}
    for grupo in grupos:
        rects = [r for i in grupo for r in cajas_elem[i]]
        x0 = min(r.left() for r in rects)
        y0 = min(r.top() for r in rects)
        y1 = max(r.bottom() for r in rects)
        dx = 0.0
        for orig_x0, fy0, fx1, fy1 in movidos:
            if x0 >= orig_x0 and y0 < fy1 + MARGEN_DISTRIBUCION and fy0 < y1 + MARGEN_DISTRIBUCION:
                if x0 + dx < fx1 + MARGEN_DISTRIBUCION:
                    dx = max(dx, fx1 + MARGEN_DISTRIBUCION - x0)
        if dx:
            for ident in grupo:
                dxs[ident] = dx
    return dxs


def _aplicar_marcos(
    vista: dict[str, Any],
    dx_parcial: dict[str, float],
    dx_elems: dict[str, float],
) -> dict[str, Any]:
    nueva = {**vista, "_dx_parcial": dict(dx_parcial)}
    nodos = _centros(vista)
    for clave in _ELEMENTOS:
        if clave in vista:
            if clave == "bars":
                nueva[clave] = [_mover_barra(b, dx_elems, nodos) for b in vista[clave]]
            else:
                nueva[clave] = [_mover(n, dx_elems.get(n["id"], 0.0)) for n in vista[clave]]
    if vista.get("draftActions"):
        sueltas_con_nota = set(textos.duenos_comentarios(vista).values())
        dx_grupos = {g: dx_elems[g] for g in sueltas_con_nota if g in dx_elems}
        nueva["draftActions"] = [
            _mover(a, dx_grupos.get(a.get("grupo") or a["id"], dx_parcial.get(a.get("partial", ""), 0.0)))
            if not a.get("etapa") else a
            for a in vista["draftActions"]
        ]
    if vista.get("partials"):
        nueva["partials"] = [
            _mover(p, dx_parcial.get(p["id"], 0.0)) if p.get("vacio") else p
            for p in vista["partials"]
        ]
    reservas = vista.get("_reservas_comentarios", {})
    if reservas:
        duenos = textos.duenos_comentarios(vista)
        nueva["_reservas_comentarios"] = {
            i: _corrida(r, dx_elems.get(duenos.get(i, i), 0.0)) for i, r in reservas.items()
        }
    recalc = nueva.pop("_recalcular_links", False)
    if "links" in vista or recalc:
        enlaces.recalcular(nueva)
    else:
        enlaces.resolver(nueva)
    return nueva


def _fijar_rects_comentarios(
    vista: dict[str, Any],
    rects: list[tuple[str, Rect]] | tuple[tuple[str, Rect], ...],
    medir: MedirTexto,
    medir_comentario: MedirComentario,
) -> None:
    vista["_rects_comentarios"] = list(rects)
    vista["_rects_comentarios_de"] = marcos.firma_comentarios_modelo(vista, medir, medir_comentario)


def _aplicar_con_marcos_y_plan(
    M: dict[str, Any],
    dxs: dict[str, float],
    reservas: dict[str, Rect],
    medir: MedirTexto,
    medir_comentario: MedirComentario,
    ignorar_marcos: set[str] | frozenset[str] = frozenset(),
) -> tuple[dict[str, Any], tuple[Any, ...]]:
    vista = _aplicar(M, dxs, reservas)
    hay_trans = any(t.get("comment") for t in vista["transitions"])
    hay_anclados = textos.hay_comentarios_anclados(vista)
    rects_com = textos.rects_comentarios(vista, medir, medir_comentario) if (hay_trans or hay_anclados) else []
    _fijar_rects_comentarios(vista, rects_com, medir, medir_comentario)
    if len(vista.get("partials") or ()) < 2:
        rects_t = tuple(rects_com)
        return vista, (dict(dxs), dict(reservas), {}, {}, rects_t, rects_t)
    cajas = marcos.cajas_parciales(
        vista, medir=medir, medir_comentario=medir_comentario, comentarios=vista["_rects_comentarios"],
    )
    dx_parcial = marcos.desplazamientos_marcos(vista, cajas, ignorar=ignorar_marcos)
    if not dx_parcial:
        rects_t = tuple(rects_com)
        return vista, (dict(dxs), dict(reservas), {}, {}, rects_t, rects_t)
    pertenencia = marcos.parciales_dibujo(vista)
    dx_elems: dict[str, float] = {}
    for ident, pid in pertenencia.items():
        if pid in dx_parcial:
            dx_elems[ident] = dx_parcial[pid]
    for n in vista.get("annotations", []):
        pid = n.get("partialRef")
        if pid in dx_parcial:
            dx_elems[n["id"]] = dx_parcial[pid]
    dx_elems.update(_desplazamientos_raiz_en_franja(vista, cajas, dx_parcial, medir, medir_comentario, rects_com))
    nueva = _aplicar_marcos(vista, dx_parcial, dx_elems)
    if hay_trans:
        rects_fin = textos.rects_comentarios(nueva, medir, medir_comentario)
    else:
        rects_fin = [(i, _corrida(r, dx_elems[i]) if i in dx_elems else r) for i, r in rects_com]
    _fijar_rects_comentarios(nueva, rects_fin, medir, medir_comentario)
    return nueva, (dict(dxs), dict(reservas), dict(dx_parcial), dict(dx_elems), tuple(rects_com), tuple(rects_fin))


def _aplicar_con_marcos(
    M: dict[str, Any],
    dxs: dict[str, float],
    reservas: dict[str, Rect],
    medir: MedirTexto,
    medir_comentario: MedirComentario,
    ignorar_marcos: set[str] | frozenset[str] = frozenset(),
) -> dict[str, Any]:
    return _aplicar_con_marcos_y_plan(M, dxs, reservas, medir, medir_comentario, ignorar_marcos)[0]


def _mover(n: dict[str, Any], dx: float) -> dict[str, Any]:
    return {**n, "x": float(n["x"]) + dx} if dx else n


class ComentariosSimulacion:
    """Reutiliza el dibujo y las posiciones de los comentarios cuando su geometría coincide."""

    def __init__(self, medir: MedirTexto, medir_comentario: MedirComentario) -> None:
        self._medir = medir
        self._medir_comentario = medir_comentario
        self._entrada: dict[str, Any] | None = None
        self._modelo: dict[str, Any] | None = None
        self._disposicion: _Disposicion | None = None
        self._distribuciones: OrderedDict[tuple, tuple] = OrderedDict()
        self._distribuido: dict[str, Any] = {}
        self._sin_desplazar: dict[str, Any] | None = None
        self._modelo_colocacion: dict[str, Any] | None = None
        self._colocacion: textos.ColocacionComentarios | None = None
        self._firma_colocacion: tuple | None = None
        self._posiciones: dict[str, tuple[float, float]] = {}

    def distribuir(
        self, M: dict[str, Any], extras: dict[str, list[Rect]], derechas: dict[str, float]
    ) -> dict[str, Any]:
        if M != self._modelo:
            self._preparar_modelo(M)
        self._entrada = None
        disposicion = self._disposicion
        if disposicion is None:
            return M
        self._entrada = M
        moviles = disposicion.moviles(extras, derechas)
        if disposicion.admite(moviles):
            if self._sin_desplazar is None:
                self._sin_desplazar = _aplicar_con_marcos(
                    M, {}, disposicion.notas, self._medir, self._medir_comentario,
                )
            self._distribuido = self._sin_desplazar
        else:
            self._distribuido = self._variante(M, disposicion, moviles)
        return self._distribuido

    def _preparar_modelo(self, M: dict[str, Any]) -> None:
        self._modelo = deepcopy(M)
        self._distribuciones.clear()
        self._modelo_colocacion = None
        self._sin_desplazar = None
        if _necesita_distribucion(M):
            self._disposicion = _Disposicion(M, self._medir, self._medir_comentario)
        else:
            self._disposicion = None

    def _variante(
        self, M: dict[str, Any], disposicion: _Disposicion, moviles: dict[str, list[Rect]]
    ) -> dict[str, Any]:
        clave = tuple((i, tuple(rs)) for i, rs in moviles.items())
        if clave in self._distribuciones:
            distribucion = self._distribuciones[clave]
        else:
            dxs, reservas = _desplazamientos(disposicion, moviles)
            igual = next((d for d in self._distribuciones.values() if d[0] == dxs and d[1] == reservas), None)
            if igual is not None:
                distribucion = igual
            else:
                vista = _aplicar_con_marcos(M, dxs, reservas, self._medir, self._medir_comentario)
                distribucion = (dxs, reservas, vista)
            self._distribuciones[clave] = distribucion
        self._distribuciones.move_to_end(clave)
        if len(self._distribuciones) > 8:
            self._distribuciones.popitem(last=False)
        return distribucion[2]

    def modelo_dibujado(self, M: dict[str, Any]) -> dict[str, Any]:
        return self._distribuido if M is self._entrada else M

    @property
    def revision(self) -> object:
        return self._modelo

    def resolver(
        self, M: dict[str, Any], derechas: dict[str, float], capsulas: list[Rect]
    ) -> dict[str, tuple[float, float]]:
        if self._colocacion is None or M is not self._modelo_colocacion:
            self._modelo_colocacion = M
            self._colocacion = textos.ColocacionComentarios(M, self._medir, self._medir_comentario)
            self._firma_colocacion = None
        firma = self._colocacion.firma(derechas, capsulas)
        if firma != self._firma_colocacion:
            self._posiciones = self._colocacion.posiciones(firma, textos.MARGEN_COMENTARIO)
            self._firma_colocacion = firma
        return self._posiciones
