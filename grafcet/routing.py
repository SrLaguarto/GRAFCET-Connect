"""Recorridos de enlaces compartidos por Qt, selección con ratón y banco web. Sin dependencias Qt."""
from bisect import bisect_left, bisect_right
from collections import OrderedDict
from functools import lru_cache
import math
from typing import Any

SX, H, SIMUL, BARRA_GROSOR = 100, 22, 14, 8
TALLO_E = 16  # tramo vertical mínimo de un enlace al salir de una etapa o al llegar a ella
TALLO_T = 24  # ... y a cada lado de una transición: el trazo nunca llega de lado
CRUCE = 14  # cuánto asoma por el otro lado de la barra el enlace de un elemento unido por el lado equivocado
TALLO_CORTO = 8  # si no caben los tramos enteros, se acortan hasta aquí antes de dar un rodeo
HOLGURA_BORDE = 4  # separa el trazo de un enlace del contorno de una etapa vecina

# Sentido de la evolución a través de una transición (`presentation.transitionOrientations`; en el modelo de la vista,
# `orient` de cada transición, y lo que falta o no se conoce es «abajo»): el vector (dx, dy) en el dibujo (y crece hacia
# abajo). El trazo de la transición es perpendicular a él (`NORMAL`): vertical si la evolución es horizontal.
SENTIDO = {"abajo": (0, 1), "derecha": (1, 0), "arriba": (0, -1), "izquierda": (-1, 0)}
NORMAL = {"abajo": (1, 0), "derecha": (0, -1), "arriba": (-1, 0), "izquierda": (0, 1)}  # el sentido girado 90° a la izquierda en pantalla


def orientacion(t: dict[str, Any]) -> str:
    """`abajo` (la de siempre), `derecha`, `arriba` o `izquierda` de una transición de la vista."""
    o = t.get("orient")
    return o if o in ("derecha", "arriba", "izquierda") else "abajo"


def punto_t(t: dict[str, Any], tx: float, ty: float, u: float, v: float = 0.0) -> tuple[float, float]:
    """El punto del dibujo a `u` del centro de la transición (tx, ty) en el sentido de su evolución y a `v` en el de su
    trazo (`NORMAL`)."""
    (dx, dy), (nx, ny) = SENTIDO[orientacion(t)], NORMAL[orientacion(t)]
    return tx + dx * u + nx * v, ty + dy * u + ny * v


def _mas(p: tuple[float, float], d: tuple[int, int], k: float) -> tuple[float, float]:
    return p[0] + d[0] * k, p[1] + d[1] * k


def _limpia(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Sin puntos repetidos ni intermedios de un tramo recto."""
    out: list[tuple[float, float]] = []
    for p in pts:
        if out and out[-1] == p:
            continue
        if len(out) > 1:
            a, b = out[-2:]
            alineados = a[0] == b[0] == p[0] or a[1] == b[1] == p[1]
            if alineados and all(min(i, j) <= k <= max(i, j) for i, k, j in zip(a, b, p)):
                out[-1] = p
                continue
        out.append(p)
    return out


def _ruta_t(a: tuple[float, float], da: tuple[int, int], ta: float, b: tuple[float, float], db: tuple[int, int],
            tb: float) -> list[tuple[float, float]]:
    """Recorrido ortogonal de `a` (una etapa: sale en vertical, sentido `da`, con al menos `ta` de tramo recto) a `b` (llega en
    el sentido `db`, con al menos `tb`): una «L» si cabe; si no, un rodeo. `db` es perpendicular a `da` (evolución
    horizontal) u opuesto (evolución hacia arriba: el enlace da la vuelta, por debajo de los dos o por un carril al lado)."""
    a0, b0 = _mas(a, da, ta), _mas(b, db, -tb)
    if db[1] == 0:  # llega en horizontal
        k = (a0[0], b0[1])
        if (k[1] - a0[1]) * da[1] >= 0 and (b0[0] - k[0]) * db[0] >= 0:
            return _limpia([a, k, b])
        carril = b0[0]
        if carril == a0[0]:
            carril -= db[0] * TALLO_T
        if a0[1] == b0[1]:
            y = a0[1] + da[1] * TALLO_E
            return _limpia([a, (a[0], y), (carril, y), (carril, b0[1]), b])
        return _limpia([a, a0, (carril, a0[1]), (carril, b0[1]), b])
    lejos = max(a0[1] * da[1], b0[1] * da[1]) * da[1]
    if abs(a[0] - b[0]) >= H + 10:
        return _limpia([a, (a[0], lejos), (b[0], lejos), b])
    carril = max(a[0], b[0]) + H + 26
    return _limpia([a, a0, (carril, a0[1]), (carril, b0[1]), b0, b])


def _enlace_t(t: dict[str, Any], tx: float, ty: float, px: float, py: float, rol: str, simul: bool,
              entrada: float | None = None) -> list[tuple[float, float]]:
    """El recorrido de un enlace de una transición girada (`orient` ≠ «abajo»): sale de la etapa (px, py) por abajo y llega
    a la transición en el sentido de su evolución, o sale de la transición en ese sentido y llega a la etapa por arriba. Con
    una simultaneidad en ese lado, llega al doble trazo (a la altura de la etapa, medida sobre el trazo)."""
    o = orientacion(t)
    d, n = SENTIDO[o], NORMAL[o]
    v = (px - tx) * n[0] + (py - ty) * n[1]
    if rol == "pre":
        fin = punto_t(t, tx, ty, -(SIMUL + BARRA_GROSOR), v) if simul else (tx, ty)
        return _ruta_t((px, py + H), (0, 1), TALLO_E, fin, d, 0 if simul else TALLO_T)
    ini = punto_t(t, tx, ty, SIMUL + BARRA_GROSOR, v) if simul else (tx, ty)
    tallo_ent = max(TALLO_E, py - H - entrada) if entrada is not None and not simul and o in ("izquierda", "derecha") else TALLO_E
    return _ruta_t((px, py - H), (0, -1), tallo_ent, ini, (-d[0], -d[1]), 0 if simul else TALLO_T)[::-1]


def desplazar_tramos(pts: list[tuple[float, float]], tramos: Any) -> list[tuple[float, float]]:
    """Aplica a un recorrido ortogonal el ajuste manual de `route["tramos"]` ({"n": nº de puntos con que se guardó, "<i>":
    desplazamiento del tramo i}): cada tramo interior se corre en perpendicular a su eje, con sus dos puntos (los vecinos,
    perpendiculares, se alargan o acortan). Los desplazamientos son relativos al recorrido automático, así que siguen valiendo
    si se mueve lo que enlaza; si el recorrido cambia de forma (otro nº de puntos), el ajuste ya no se aplica."""
    if not isinstance(tramos, dict) or str(tramos.get("n")) != str(len(pts)):
        return pts
    out = list(pts)
    for clave, valor in tramos.items():
        try:
            i, d = int(clave), float(valor)
        except (TypeError, ValueError):
            continue  # "n" y lo que no sea un número
        if not 0 < i < len(pts) - 2:
            continue
        a, b = out[i], out[i + 1]
        if a[0] == b[0]:
            out[i], out[i + 1] = (a[0] + d, a[1]), (b[0] + d, b[1])
        elif a[1] == b[1]:
            out[i], out[i + 1] = (a[0], a[1] + d), (b[0], b[1] + d)
    return out


def posiciones(M):
    return {n["id"]: (n["x"] + SX, n["y"]) for key in ("steps", "macros", "transitions") for n in M.get(key, [])}

def barra(b):
    return b["x"] + SX, b["y"], b["ancho"], BARRA_GROSOR if b["kind"] == "Y" else 0

def _parcial(pid):
    return "" if pid in (None, "g") else pid

def _circuitos(M, pos):
    """Agrupa etapas, transiciones y barras que comparten enlaces en el dibujo."""
    vecinos = {i: [] for i in pos}
    conexiones = [(t["id"], (*t.get("preDib", t["pre"]), *t.get("postDib", t["post"])))
                  for t in M["transitions"]]
    conexiones.extend((b["id"], (*b["arriba"], *b["abajo"])) for b in M.get("bars", []))
    for ident, otros in conexiones:
        vecinos.setdefault(ident, [])
        for otro in otros:
            if otro in pos:
                vecinos[ident].append(otro)
                vecinos[otro].append(ident)
    circuitos = {}
    for ident in vecinos:
        if ident in circuitos:
            continue
        circuitos[ident] = ident
        pendientes = [ident]
        while pendientes:
            for otro in vecinos[pendientes.pop()]:
                if otro not in circuitos:
                    circuitos[otro] = ident
                    pendientes.append(otro)
    return circuitos


def _izquierda(M, pos, circuitos):
    """Borde izquierdo de las etapas de cada circuito, con las transiciones como reserva."""
    left = {}
    min_x = {}
    for ident, (x, _) in pos.items():
        k = circuitos[ident]
        min_x[k] = min(min_x.get(k, x), x)
    for s in M["steps"]:
        k = (circuitos[s["id"]], _parcial(s.get("partial")))
        x = pos[s["id"]][0]
        left[k] = min(left.get(k, x), x)
    for m in M.get("macros", []):
        k = (circuitos[m["id"]], "")
        x = pos[m["id"]][0]
        left[k] = min(left.get(k, x), x)
    return left, min_x


def _carril(lanes, left, min_x, circuito, t, tx, px, sid=None):
    """Por dónde sube un enlace ascendente: por la derecha si su transición está a la derecha de la etapa a la que vuelve
    (la rama vuelve por su lado, como una C), y si no, por la izquierda del parcial. Las vueltas al mismo destino por el
    mismo lado comparten el mismo número de carril."""
    k = (circuito, _parcial(t.get("partial")))
    lado = "d" if tx > px + 30 else "i"
    if sid is not None:
        grupo = (lado, k, sid)
        if grupo in lanes:
            n = lanes[grupo]
        else:
            n = lanes.get((lado, k), 0)
            lanes[(lado, k)] = n + 1
            lanes[grupo] = n
    else:
        n = lanes.get((lado, k), 0)
        lanes[(lado, k)] = n + 1
    if lado == "d":
        return max(tx, px) + 70 + 26 * n
    return min(left.get(k, min_x[circuito]), tx) - 70 - 26 * n


def _bajada(a: tuple[float, float], b: tuple[float, float], tallo_a: float, tallo_b: float, comun: float | None,
            comun_en_a: bool) -> list[tuple[float, float]]:
    """Enlace descendente de `a` (salida inferior) a `b` (entrada superior) con su tramo horizontal a media altura, sin
    comerse el tramo vertical mínimo de cada extremo. `comun` es la línea horizontal que comparten las ramas (del lado de
    `a` o de `b`). Si no caben los dos tramos enteros, se acortan hasta TALLO_CORTO; solo si `b` está casi a la altura de
    `a` (o por encima), el enlace baja su tramo desde `a`, cruza por en medio, sube hasta encima de `b` y entra por arriba
    (con flecha, porque sube): así nunca queda un escalón de pocos puntos en el tramo horizontal."""
    mid = comun if comun is not None else (a[1] + b[1]) / 2
    if a[0] == b[0] and b[1] - a[1] >= TALLO_CORTO:
        return [a, (a[0], mid), (b[0], mid), b]
    for ta, tb in ((tallo_a, tallo_b), (TALLO_CORTO, TALLO_CORTO)):
        if a[1] + ta <= b[1] - tb:
            mid = min(max(mid, a[1] + ta), b[1] - tb)
            return [a, (a[0], mid), (b[0], mid), b]
    lo, hi = a[1] + tallo_a, b[1] - tallo_b
    y1, y2 = (max(mid, lo), hi) if comun is not None and comun_en_a else (lo, min(mid, hi)) if comun is not None else (lo, hi)
    xm = (a[0] + b[0]) / 2 if a[0] != b[0] else a[0] + H + TALLO_E
    return [a, (a[0], y1), (xm, y1), (xm, y2), (b[0], y2), b]


def _conector_etapa(a, b, sale: bool) -> list[tuple[float, float]]:
    """Conector corto a una barra, conservando el tramo de la etapa aunque estén casi a la misma altura."""
    hueco = b[1] - a[1]
    if a[0] == b[0] and hueco >= TALLO_CORTO:
        return [a, b]
    if hueco >= TALLO_CORTO and a[0] != b[0]:
        minimo = min(TALLO_E, hueco)
        y = max((a[1] + b[1]) / 2, a[1] + minimo) if sale else min((a[1] + b[1]) / 2, b[1] - minimo)
        return [a, (a[0], y), (b[0], y), b]
    return _bajada(a, b, TALLO_E if sale else CRUCE, CRUCE if sale else TALLO_E, None, sale)


def _tallo_valido(pts, rol, largo):
    if rol == "pre":
        a, b = pts[:2]
    else:
        a, b = pts[-2:]
    return a[0] == b[0] and b[1] - a[1] >= largo


def _separar_bordes(pts, cajas, tallos):
    """Aleja un travesaño del borde de una etapa, manteniendo sus dos tramos verticales contiguos."""
    out = list(pts)
    for i in range(1, len(out) - 2):
        (x0, y), (x1, y1) = out[i:i + 2]
        if x0 == x1 or y != y1:
            continue
        if out[i - 1][0] != x0 or out[i + 2][0] != x1:
            continue
        izq, der = sorted((x0, x1))
        bordes = [cy for x, cy in cajas if izq < x + H and x - H < der
                  and H - HOLGURA_BORDE < abs(y - cy) < H + HOLGURA_BORDE]
        if not bordes:
            continue
        menor = out[0][1] + tallos[0] if i == 1 and tallos[0] else float("-inf")
        mayor = out[-1][1] - tallos[1] if i == len(out) - 3 and tallos[1] else float("inf")
        candidatos = (cy - H - HOLGURA_BORDE if y < cy else cy + H + HOLGURA_BORDE for cy in bordes)
        libres = [
            v for v in candidatos if menor <= v <= mayor and all(abs(v - cy) >= H + HOLGURA_BORDE for cy in bordes)
        ]
        if libres:
            v = min(libres, key=lambda v: (abs(v - y), v))
            out[i:i + 2] = [(x0, v), (x1, v)]
    return out


def _borradores_por_etapa(M: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    por_etapa: dict[str, list[dict[str, Any]]] = {}
    for borrador in M.get("draftActions", []):
        etapa = borrador.get("etapa")
        if etapa:
            por_etapa.setdefault(etapa, []).append(borrador)
    return por_etapa


def _extras_acciones(acciones: list[dict[str, Any]]) -> tuple[int, int]:
    """Altura extra de marcas (condiciones, flechas y temporizadores) sobre y bajo una fila de acciones."""
    arriba = 0
    abajo = 0
    for a in acciones:
        if a.get("kind") == "continuous" and a.get("cond"):
            extra = 20 + (16 if a.get("tmr") else 0)
            if extra > arriba:
                arriba = extra
            continue
        trig = a.get("trigger")
        if trig == "event":
            extra = 24 + (16 if a.get("tmr") else 0)
            if extra > arriba:
                arriba = extra
        elif trig == "activation":
            if 20 > arriba:
                arriba = 20
        elif trig == "deactivation":
            if 20 > abajo:
                abajo = 20
    return arriba, abajo


def _altura_entrada_segura(
    pasos: dict[str, dict[str, Any]],
    borradores: dict[str, list[dict[str, Any]]],
    pos: dict[str, tuple[float, float]],
    sid: str,
    y_actual: float,
) -> float:
    """Altura libre por encima de las condiciones y flechas de la fila de acciones de `sid`."""
    paso = pasos.get(sid)
    if paso is None:
        return y_actual
    acciones = list(paso.get("actions", [])) + borradores.get(sid, [])
    arriba, _ = _extras_acciones(acciones)
    if not arriba:
        return y_actual
    return min(y_actual, pos[sid][1] - H - arriba - 8)


_ESTRECHOS_TXT = "iIljtfr!|.,:;() "
_ANCHOS_TXT = "WMm@#%"


@lru_cache(maxsize=2048)
def _ancho_cadena_aprox(txt: str, tam: float) -> float:
    total = 0.0
    for ch in txt:
        if ch in _ESTRECHOS_TXT:
            total += 0.38 * tam
        elif ch in _ANCHOS_TXT:
            total += 0.94 * tam
        elif "A" <= ch <= "Z":
            total += 0.74 * tam
        else:
            total += 0.56 * tam
    return float(math.ceil(total * 1.04))


def _ancho_texto_aprox(segs: list[dict[str, Any]] | None, tam: float) -> float:
    """Anchura aproximada en Arial a tamaño `tam`, ligeramente conservadora para no pisar acciones."""
    if not segs:
        return 0.0
    txt = "".join(str(tok.get("t", "")) for tok in segs)
    return _ancho_cadena_aprox(txt, tam)


def _ancho_accion_aprox(a: dict[str, Any]) -> float:
    """Ancho aproximado de una caja de acción, alineado con `escritorio/geometria/acciones.py`."""
    w = max(80.0, 24.0 + _ancho_texto_aprox(a.get("text"), 15.0))
    marca = (
        a.get("cond")
        if a.get("kind") == "continuous"
        else a.get("event")
        if a.get("trigger") == "event"
        else None
    )
    if marca:
        w = max(w, 25.0 + _ancho_texto_aprox(marca, 13.0))
    return w


def _cajas_obstaculos(
    M: dict[str, Any],
    pos: dict[str, tuple[float, float]],
    borradores: dict[str, list[dict[str, Any]]],
) -> list[tuple[str, bool, float, float, float, float]]:
    """Cajas (dueno, es_acciones, izq, arriba, der, abajo). Las filas de acciones cuentan para cualquier vuelta."""
    cajas: list[tuple[str, bool, float, float, float, float]] = []
    for coll in ("steps", "macros"):
        for n in M.get(coll, []):
            x, y = pos[n["id"]]
            cajas.append((n["id"], False, x - H, y - H, x + H, y + H))
    for t in M["transitions"]:
        x, y = pos[t["id"]]
        if orientacion(t) in ("izquierda", "derecha"):
            cajas.append((t["id"], False, x - 3, y - 8, x + 3, y + 8))
        else:
            cajas.append((t["id"], False, x - 8, y - 3, x + 8, y + 3))
    for paso in M.get("steps", []):
        sid = paso["id"]
        acciones = list(paso.get("actions", [])) + borradores.get(sid, [])
        if not acciones:
            continue
        x, y = pos[sid]
        anchos = [_ancho_accion_aprox(a) for a in acciones]
        disposicion = paso.get("actionLayout", "fila")
        if disposicion == "columna":
            filas = len(acciones)
            ancho = max(anchos)
        elif disposicion == "matriz-2":
            filas = (len(acciones) + 1) // 2
            w1 = max(anchos[0::2])
            w2 = max(anchos[1::2], default=0.0)
            ancho = w1 + (36.0 + w2 if w2 else 0.0)
        elif disposicion == "fila-separada":
            filas = 1
            ancho = sum(anchos) + 36.0 * (len(anchos) - 1)
        else:
            filas = 1
            ancho = sum(anchos)
        arriba, abajo = _extras_acciones(acciones)
        extra_abajo = max(abajo, 28 if disposicion == "fila-separada" and len(acciones) > 1 else 0)
        bajo_caja = y + H + (filas - 1) * 96 + max(24, extra_abajo + 4)
        cajas.append((sid, True, x + H, y - H - max(40, arriba + 4), x + H + 26 + ancho, bajo_caja))
    return cajas


def _validas_para_enlace(
    e: dict[str, Any],
    cajas: list[tuple[str, bool, float, float, float, float]],
    pasos: dict[str, dict[str, Any]],
    borradores: dict[str, list[dict[str, Any]]],
    pos: dict[str, tuple[float, float]],
) -> list[tuple[str, bool, float, float, float, float]]:
    """Cajas obstáculo para un enlace: incluye las filas de acciones de todas las etapas, ajustando el techo de la
    propia etapa destino a sus marcas reales para no bloquear su entrada horizontal superior."""
    out: list[tuple[str, bool, float, float, float, float]] = []
    for c in cajas:
        ident, es_acc, l, t, r, b = c
        if not es_acc:
            if ident not in (e["tid"], e["sid"]):
                out.append(c)
            continue
        if e["rol"] == "post" and ident == e["sid"] and ident in pasos:
            acciones = list(pasos[ident].get("actions", [])) + borradores.get(ident, [])
            arriba, _ = _extras_acciones(acciones)
            t = pos[ident][1] - H - arriba - 4
        out.append((ident, True, l, t, r, b))
    return out


def _largo_trazo(pts: list[tuple[float, float]]) -> float:
    return sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(pts, pts[1:]))


def _tramo_subida(pts: list[tuple[float, float]]) -> tuple[int, float, float, float] | None:
    """Índice, x, y_inf e y_sup del tramo vertical ascendente más largo de `pts`."""
    mejor: tuple[float, int, float, float, float] | None = None
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        if a[0] == b[0] and b[1] < a[1]:
            alto = a[1] - b[1]
            if mejor is None or alto > mejor[0]:
                mejor = (alto, i, a[0], a[1], b[1])
    if mejor is None:
        return None
    return mejor[1], mejor[2], mejor[3], mejor[4]


def _agrupar_solapados(
    miembros: list[tuple[dict[str, Any], int, float, float, float]],
) -> list[list[tuple[dict[str, Any], int, float, float, float]]]:
    """Agrupa tramos ascendentes del mismo x cuyos intervalos verticales se solapan."""
    ordenados = sorted(miembros, key=lambda m: (m[4], -m[3], m[0]["id"]))
    grupos: list[list[tuple[dict[str, Any], int, float, float, float]]] = []
    actual: list[tuple[dict[str, Any], int, float, float, float]] = []
    fin_actual = float("-inf")
    for item in ordenados:
        y_bot, y_top = item[3], item[4]
        if not actual or y_top < fin_actual:
            actual.append(item)
            if y_bot > fin_actual:
                fin_actual = y_bot
        else:
            grupos.append(actual)
            actual = [item]
            fin_actual = y_bot
    if actual:
        grupos.append(actual)
    return grupos


def _flecha_tramo_propio(
    e: dict[str, Any],
    subida_idx: int,
    cluster: list[tuple[dict[str, Any], int, float, float, float]],
) -> tuple[int, float] | None:
    """Tramo propio no común al principio de `e` antes de unirse al carril compartido (P17)."""
    pts = e["pts"]
    if e["rol"] == "post" and e.get("orient") is not None:
        primero = ((pts[1][0] - pts[0][0]) ** 2 + (pts[1][1] - pts[0][1]) ** 2) ** 0.5
        return 0, min(0.5, 16 / primero) if primero else 0.5
    seg = subida_idx - 1
    if seg >= 0 and pts[seg] != pts[seg + 1]:
        a, b = pts[seg], pts[seg + 1]
        if a[1] == b[1] and a[0] != b[0]:
            y = a[1]
            lo, hi = (a[0], b[0]) if a[0] < b[0] else (b[0], a[0])
            cortes = []
            for otro, o_idx, _ox, _oyb, _oyt in cluster:
                if otro["id"] == e["id"]:
                    continue
                o_seg = o_idx - 1
                if o_seg >= 0 and o_seg + 1 < len(otro["pts"]):
                    oa, ob = otro["pts"][o_seg], otro["pts"][o_seg + 1]
                    if oa[1] == y and ob[1] == y and lo < oa[0] < hi:
                        cortes.append(oa[0])
            if cortes:
                limite = min(cortes, key=lambda cx: abs(cx - a[0]))
                return seg, 0.5 * abs(limite - a[0]) / abs(b[0] - a[0])
        return seg, 0.5
    if seg > 0 and pts[seg - 1] != pts[seg]:
        return seg - 1, 0.5
    return None


def _flechas_y_compartidos(
    out: list[dict[str, Any]],
) -> tuple[set[str], dict[str, list[str]], dict[str, tuple[int, float]]]:
    """Todo enlace que sube lleva flecha salvo el enlace corto del lazo directo etapa↔transición (`7 → t3 → 7`).
    Cuando varias vueltas comparten un carril común (P17), cada una lleva su flecha en su tramo propio no común
    antes de unirse al carril, y en el tramo común no va ninguna flecha automática."""
    auto = {e["id"] for e in out if e["arriba"]}
    pares: dict[tuple[str, str], dict[str, dict[str, Any]]] = {}
    for e in out:
        if e["arriba"] and e["rol"] in ("pre", "post") and not e.get("orient"):
            pares.setdefault((e["tid"], e["sid"]), {})[e["rol"]] = e
    for grupo in pares.values():
        if "pre" in grupo and "post" in grupo:
            corto = min((grupo["pre"], grupo["post"]), key=lambda x: (_largo_trazo(x["pts"]), x["id"]))
            auto.discard(corto["id"])

    por_carril: dict[tuple[str, float], list[tuple[dict[str, Any], int, float, float, float]]] = {}
    for e in out:
        if not e["arriba"] or e["rol"] != "post":
            continue
        subida = _tramo_subida(e["pts"])
        if subida is not None:
            por_carril.setdefault((e["sid"], round(subida[1], 3)), []).append((e, *subida))

    compartidos: dict[str, list[str]] = {}
    flecha_propia: dict[str, tuple[int, float]] = {}
    for lista in por_carril.values():
        if len(lista) < 2:
            continue
        for cluster in _agrupar_solapados(lista):
            if len(cluster) < 2:
                continue
            for m in cluster:
                eid = m[0]["id"]
                compartidos[eid] = [o[0]["id"] for o in cluster if o[0]["id"] != eid]
                propia = _flecha_tramo_propio(m[0], m[1], cluster)
                if propia is not None:
                    flecha_propia[eid] = propia
    return auto, compartidos, flecha_propia


def _flechas_de_lazo(out: list[dict[str, Any]]) -> set[str]:
    """Qué enlaces que suben llevan flecha por defecto."""
    return _flechas_y_compartidos(out)[0]


def _pts_candidato(
    e: dict[str, Any],
    x: float,
    pasos: dict[str, dict[str, Any]],
    borradores: dict[str, list[dict[str, Any]]],
    pos: dict[str, tuple[float, float]],
) -> list[tuple[float, float]]:
    orig = e["pts"]
    if len(orig) == 5:
        o0, _o1, o2, o3, o4 = orig
        y_ent = _altura_entrada_segura(pasos, borradores, pos, e["sid"], o2[1]) if x > o4[0] + H else o2[1]
        return [o0, (x, o0[1]), (x, y_ent), (o3[0], y_ent), o4]
    o0, o1, o2, o3, o4, o5 = orig
    y_ent = o3[1]
    if e["rol"] == "post" and x > o5[0] + H:
        y_ent = _altura_entrada_segura(pasos, borradores, pos, e["sid"], o3[1])
    return [o0, o1, (x, o2[1]), (x, y_ent), (o4[0], y_ent), o5]


def _geometria_lazo(
    e: dict[str, Any],
    pasos: dict[str, dict[str, Any]],
    borradores: dict[str, list[dict[str, Any]]],
    pos: dict[str, tuple[float, float]],
) -> tuple[Any, ...]:
    """Parámetros geométricos comunes a choques y cortes de un enlace candidato (5 o 6 puntos)."""
    orig = e["pts"]
    sid = e["sid"]
    if len(orig) == 5:
        o0, _o1, o2, o3, o4 = orig
        y_ent_i = o2[1]
        y_ent_d = _altura_entrada_segura(pasos, borradores, pos, sid, y_ent_i)
        return (
            True, True, o0[0], o0[1], o0[1], o0[1], o3[0], o4[0] + H,
            y_ent_i, y_ent_d, None, o4,
        )
    o0, o1, o2, o3, o4, o5 = orig
    es_post = e["rol"] == "post"
    y_ent_i = o3[1]
    y_ent_d = _altura_entrada_segura(pasos, borradores, pos, sid, y_ent_i) if es_post else y_ent_i
    return (
        False, es_post, o1[0], o1[1], o2[1], (o1[1] + o2[1]) / 2, o4[0], o5[0] + H,
        y_ent_i, y_ent_d, (o0, o1), o5,
    )


def _registrar_fijo(
    e: dict[str, Any],
    all_v: list[tuple[float, float, float, str, str, list[tuple[float, float]]]],
    all_h: list[tuple[float, float, float, str, str, list[tuple[float, float]]]],
    v_by_x: dict[float, list[tuple[float, float, str, str]]],
    h_by_y: dict[float, list[tuple[float, float, str, str]]],
) -> None:
    """Indexa los tramos verticales y horizontales de un enlace fijo para contar cortes."""
    pts = e["pts"]
    tid, sid = e["tid"], e["sid"]
    ax, ay = pts[0]
    for bx, by in pts[1:]:
        if ax != bx or ay != by:
            if ax == bx:
                lo, hi = (ay, by) if ay < by else (by, ay)
                all_v.append((ax, lo, hi, tid, sid, pts))
                v_by_x.setdefault(ax, []).append((lo, hi, tid, sid))
            else:
                lo, hi = (ax, bx) if ax < bx else (bx, ax)
                all_h.append((ay, lo, hi, tid, sid, pts))
                h_by_y.setdefault(ay, []).append((lo, hi, tid, sid))
        ax, ay = bx, by


def _preparar_tramo_fijo(
    a: tuple[float, float],
    b: tuple[float, float],
    e_tid: str,
    e_sid: str,
    all_v: list[tuple[float, float, float, str, str, list[tuple[float, float]]]],
    all_h: list[tuple[float, float, float, str, str, list[tuple[float, float]]]],
    v_by_x: dict[float, list[tuple[float, float, str, str]]],
    h_by_y: dict[float, list[tuple[float, float, str, str]]],
) -> tuple[list[tuple[tuple[float, float], list[tuple[float, float]] | None]], tuple[float, float] | None]:
    """Cruces y solape colineal prefiltrados para un tramo de extremo que no depende de `x`."""
    if a == b:
        return [], None
    ax, ay = a
    bx, by = b
    if ax == bx:
        lo, hi = (ay, by) if ay < by else (by, ay)
        cruces = [
            ((ax, oy), o_pts if (e_tid == ot or e_tid == os or e_sid == ot or e_sid == os) else None)
            for oy, ox0, ox1, ot, os, o_pts in all_h
            if lo <= oy <= hi and ox0 <= ax <= ox1
        ]
        solapa = any(
            lo < oy1 and oy0 < hi and not (e_tid == ot or e_tid == os or e_sid == ot or e_sid == os)
            for oy0, oy1, ot, os in v_by_x.get(ax, ())
        )
        return cruces, (ax, (ay + by) / 2) if solapa else None
    lo, hi = (ax, bx) if ax < bx else (bx, ax)
    cruces = [
        ((ox, ay), o_pts if (e_tid == ot or e_tid == os or e_sid == ot or e_sid == os) else None)
        for ox, oy0, oy1, ot, os, o_pts in all_v
        if oy0 <= ay <= oy1 and lo <= ox <= hi
    ]
    solapa = any(
        lo < ox1 and ox0 < hi and not (e_tid == ot or e_tid == os or e_sid == ot or e_sid == os)
        for ox0, ox1, ot, os in h_by_y.get(ay, ())
    )
    return cruces, ((ax + bx) / 2, (ay + by) / 2) if solapa else None


def _anadir_cortes_h(
    xa: float,
    xb: float,
    hy: float,
    mid_y: float,
    v_en_y: list[tuple[float, list[tuple[float, float]] | None]],
    h_en_y: list[tuple[float, float]],
    pts: list[tuple[float, float]],
    encontrados: set[tuple[float, float]],
) -> None:
    if xa == xb:
        return
    lo, hi = (xa, xb) if xa < xb else (xb, xa)
    for ox, o_pts in v_en_y:
        if lo <= ox <= hi:
            punto = (ox, hy)
            if o_pts is None or punto not in pts or punto not in o_pts:
                encontrados.add(punto)
    for ox0, ox1 in h_en_y:
        if lo < ox1 and ox0 < hi:
            encontrados.add(((xa + xb) / 2, mid_y))
            break


def _filtrar_verticales_cortes(
    all_v: list[tuple[float, float, float, str, str, list[tuple[float, float]]]],
    e_tid: str,
    e_sid: str,
    y_sal: float,
    y_ent_i: float,
    y_ent_d: float,
    usa_d: bool,
) -> tuple[
    list[tuple[float, list[tuple[float, float]] | None]],
    list[tuple[float, list[tuple[float, float]] | None]],
    list[tuple[float, list[tuple[float, float]] | None]],
]:
    v_sal: list[tuple[float, list[tuple[float, float]] | None]] = []
    v_ent_i: list[tuple[float, list[tuple[float, float]] | None]] = []
    v_ent_d: list[tuple[float, list[tuple[float, float]] | None]] = []
    for ox, oy0, oy1, ot, os, o_pts in all_v:
        en_s = oy0 <= y_sal <= oy1
        en_i = oy0 <= y_ent_i <= oy1
        en_d = usa_d and oy0 <= y_ent_d <= oy1
        if not (en_s or en_i or en_d):
            continue
        par = (ox, o_pts if (e_tid == ot or e_tid == os or e_sid == ot or e_sid == os) else None)
        if en_s:
            v_sal.append(par)
        if en_i:
            v_ent_i.append(par)
        if en_d:
            v_ent_d.append(par)
    return v_sal, v_ent_i, v_ent_d if usa_d else v_ent_i


def _filtrar_bandas_h(
    all_h: list[tuple[float, float, float, str, str, list[tuple[float, float]]]],
    e_tid: str,
    e_sid: str,
    y_v_top: float,
    y_ent_i: float,
    y_ent_d: float,
    usa_d: bool,
) -> tuple[
    list[tuple[float, float, float, list[tuple[float, float]] | None]],
    list[tuple[float, float, float, list[tuple[float, float]] | None]],
]:
    hay_vi, hay_vd = y_v_top != y_ent_i, usa_d and y_v_top != y_ent_d
    if not (hay_vi or hay_vd):
        return [], []
    lo_i, hi_i = (y_v_top, y_ent_i) if y_v_top < y_ent_i else (y_ent_i, y_v_top)
    lo_d, hi_d = (y_v_top, y_ent_d) if y_v_top < y_ent_d else (y_ent_d, y_v_top)
    hb_i: list[tuple[float, float, float, list[tuple[float, float]] | None]] = []
    hb_d: list[tuple[float, float, float, list[tuple[float, float]] | None]] = []
    for oy, ox0, ox1, ot, os, o_pts in all_h:
        en_i = hay_vi and lo_i <= oy <= hi_i
        en_d = hay_vd and lo_d <= oy <= hi_d
        if not (en_i or en_d):
            continue
        item = (oy, ox0, ox1, o_pts if (e_tid == ot or e_tid == os or e_sid == ot or e_sid == os) else None)
        if en_i:
            hb_i.append(item)
        if en_d:
            hb_d.append(item)
    return hb_i, hb_d if usa_d else hb_i


def _crear_contador_cortes(
    e: dict[str, Any],
    geom: tuple[Any, ...],
    all_v: list[tuple[float, float, float, str, str, list[tuple[float, float]]]],
    all_h: list[tuple[float, float, float, str, str, list[tuple[float, float]]]],
    v_by_x: dict[float, list[tuple[float, float, str, str]]],
    h_by_y: dict[float, list[tuple[float, float, str, str]]],
):
    """Precalcula los tramos fijos relevantes para contar cortes de cualquier candidato `x` de `e`."""
    _es_5, es_post, x_sal, y_sal, y_v_top, y_mid_sal, x_ent, x_umbral, y_ent_i, y_ent_d, seg_ini, o_fin = geom
    e_tid, e_sid = e["tid"], e["sid"]
    usa_d = y_ent_d != y_ent_i
    fijo_ini = (
        ([], None)
        if seg_ini is None
        else _preparar_tramo_fijo(seg_ini[0], seg_ini[1], e_tid, e_sid, all_v, all_h, v_by_x, h_by_y)
    )
    fijo_fin_i = _preparar_tramo_fijo((x_ent, y_ent_i), o_fin, e_tid, e_sid, all_v, all_h, v_by_x, h_by_y)
    fijo_fin_d = (
        _preparar_tramo_fijo((x_ent, y_ent_d), o_fin, e_tid, e_sid, all_v, all_h, v_by_x, h_by_y)
        if usa_d else fijo_fin_i
    )
    v_sal, v_ent_i, v_ent_d = _filtrar_verticales_cortes(all_v, e_tid, e_sid, y_sal, y_ent_i, y_ent_d, usa_d)
    h_sal = [
        (ox0, ox1) for ox0, ox1, ot, os in h_by_y.get(y_sal, ())
        if not (e_tid == ot or e_tid == os or e_sid == ot or e_sid == os)
    ]
    h_ent_i = [
        (ox0, ox1) for ox0, ox1, ot, os in h_by_y.get(y_ent_i, ())
        if not (e_tid == ot or e_tid == os or e_sid == ot or e_sid == os)
    ]
    h_ent_d = (
        [
            (ox0, ox1) for ox0, ox1, ot, os in h_by_y.get(y_ent_d, ())
            if not (e_tid == ot or e_tid == os or e_sid == ot or e_sid == os)
        ]
        if usa_d else h_ent_i
    )
    hb_i, hb_d = _filtrar_bandas_h(all_h, e_tid, e_sid, y_v_top, y_ent_i, y_ent_d, usa_d)

    def contar(x: float, pts: list[tuple[float, float]], limite: int | None = None) -> int:
        der = es_post and x > x_umbral
        y_e = y_ent_d if der else y_ent_i
        encontrados: set[tuple[float, float]] = set()
        for cruces, solape in (fijo_ini, fijo_fin_d if der else fijo_fin_i):
            for punto, o_pts in cruces:
                if o_pts is None or punto not in pts or punto not in o_pts:
                    encontrados.add(punto)
            if solape is not None:
                encontrados.add(solape)
        _anadir_cortes_h(x_sal, x, y_sal, y_mid_sal, v_sal, h_sal, pts, encontrados)
        _anadir_cortes_h(
            x, x_ent, y_e, y_e,
            v_ent_d if der else v_ent_i,
            h_ent_d if der else h_ent_i,
            pts, encontrados,
        )
        if limite is not None and len(encontrados) >= limite:
            return len(encontrados)
        if y_v_top != y_e:
            lo, hi = (y_v_top, y_e) if y_v_top < y_e else (y_e, y_v_top)
            for oy0, oy1, ot, os in v_by_x.get(x, ()):
                if lo < oy1 and oy0 < hi and not (e_tid == ot or e_tid == os or e_sid == ot or e_sid == os):
                    encontrados.add((x, (y_v_top + y_e) / 2))
                    break
            if limite is not None and len(encontrados) >= limite:
                return len(encontrados)
            for oy, ox0, ox1, o_pts in (hb_d if der else hb_i):
                if ox0 <= x <= ox1:
                    punto = (x, oy)
                    if o_pts is None or punto not in pts or punto not in o_pts:
                        encontrados.add(punto)
                        if limite is not None and len(encontrados) >= limite:
                            return len(encontrados)
        return len(encontrados)

    return contar


def _es_lazo_enrutable(e: dict[str, Any]) -> bool:
    pts = e["pts"]
    if not any(b[1] < a[1] for a, b in zip(pts, pts[1:])):
        return False
    if len(pts) == 6 and (e["rol"] in ("pre", "post") or e.get("cruza")) and not e.get("orient"):
        return True
    return (
        len(pts) == 5
        and e["rol"] == "post"
        and not e.get("simul")
        and e.get("orient") in ("izquierda", "derecha")
    )


def _clave_grupo_lazo(
    e: dict[str, Any],
    pos: dict[str, tuple[float, float]],
    circuitos: dict[str, str],
    trans_por_id: dict[str, dict[str, Any]],
) -> tuple[Any, ...]:
    if e["rol"] != "post" or e.get("simul"):
        return ("unico", e["id"])
    orient = e.get("orient")
    tx = pos[e["tid"]][0]
    px = pos[e["sid"]][0]
    if orient == "izquierda":
        lado = "i"
    elif orient == "derecha":
        lado = "d"
    else:
        lado = "d" if tx > px + 30 else "i"
    parcial = _parcial(trans_por_id[e["tid"]].get("partial"))
    return ("post", circuitos[e["tid"]], parcial, e["sid"], lado)


def _indice_intervalos(pares: list[tuple[float, float]]) -> tuple[list[float], list[float]] | None:
    if not pares:
        return None
    return sorted(l for l, _ in pares), sorted(r for _, r in pares)


def _cuenta_h(xa: float, xb: float, idx: tuple[list[float], list[float]] | None) -> int:
    if idx is None:
        return 0
    lo, hi = (xa, xb) if xa < xb else (xb, xa)
    return bisect_left(idx[0], hi) - bisect_right(idx[1], lo)


def _cuenta_v(x: float, idx: tuple[list[float], list[float]] | None) -> int:
    if idx is None:
        return 0
    return bisect_left(idx[0], x) - bisect_right(idx[1], x)


def _choques_fijos_y_filtros(
    e: dict[str, Any],
    geom: tuple[Any, ...],
    cajas: list[tuple[str, bool, float, float, float, float]],
    pos: dict[str, tuple[float, float]],
    arriba_etapa: dict[str, int],
):
    es_5, es_post, x_sal, y_sal, y_v_top, _ym, x_ent, x_umbral, y_ent_i, y_ent_d, seg_ini, o_fin = geom
    tid, sid = e["tid"], e["sid"]
    t_acc_sid = pos[sid][1] - H - arriba_etapa[sid] - 4 if es_post and sid in arriba_etapa else None
    usa_d = y_ent_d != y_ent_i
    hay_h1 = es_5 or y_sal == y_v_top
    hay_vi, hay_vd = y_v_top != y_ent_i, usa_d and y_v_top != y_ent_d
    v_lo_i, v_hi_i = (y_v_top, y_ent_i) if y_v_top < y_ent_i else (y_ent_i, y_v_top)
    v_lo_d, v_hi_d = (y_v_top, y_ent_d) if y_v_top < y_ent_d else (y_ent_d, y_v_top)
    x_fin, y_fin = o_fin[0] if es_5 else x_ent, o_fin[1]
    ff_v = x_fin == o_fin[0]
    ff_lo_i, ff_hi_i = (y_ent_i, y_fin) if y_ent_i < y_fin else (y_fin, y_ent_i)
    ff_lo_d, ff_hi_d = (y_ent_d, y_fin) if y_ent_d < y_fin else (y_fin, y_ent_d)
    ff_xlo, ff_xhi = (x_fin, o_fin[0]) if x_fin < o_fin[0] else (o_fin[0], x_fin)
    hay_f0 = seg_ini is not None and seg_ini[0] != seg_ini[1]
    f0x, f0y = seg_ini[0] if hay_f0 else (0.0, 0.0)
    f0_v = hay_f0 and seg_ini[0][0] == seg_ini[1][0]
    f0_h = hay_f0 and seg_ini[0][1] == seg_ini[1][1]
    f0_lo, f0_hi = (
        ((seg_ini[0][1], seg_ini[1][1]) if seg_ini[0][1] < seg_ini[1][1] else (seg_ini[1][1], seg_ini[0][1]))
        if f0_v else
        ((seg_ini[0][0], seg_ini[1][0]) if seg_ini[0][0] < seg_ini[1][0] else (seg_ini[1][0], seg_ini[0][0]))
        if hay_f0 else (0.0, 0.0)
    )
    h1_p: list[tuple[float, float]] = []
    h3_i_p: list[tuple[float, float]] = []
    h3_d_p: list[tuple[float, float]] = []
    v_i_p: list[tuple[float, float]] = []
    v_d_p: list[tuple[float, float]] = []
    fijo_0 = fijo_fi = fijo_fd = 0
    for ident, es_acc, l, t, r, b in cajas:
        if not es_acc:
            if ident == tid or ident == sid:
                continue
        elif ident == sid and t_acc_sid is not None:
            t = t_acc_sid
        if hay_f0 and (
            (f0_v and l < f0x < r and f0_lo < b and t < f0_hi)
            or (f0_h and t < f0y < b and f0_lo < r and l < f0_hi)
        ):
            fijo_0 += 1
        if ff_v and l < x_fin < r:
            if y_ent_i != y_fin and ff_lo_i < b and t < ff_hi_i:
                fijo_fi += 1
            if usa_d and y_ent_d != y_fin and ff_lo_d < b and t < ff_hi_d:
                fijo_fd += 1
        elif not ff_v:
            if y_ent_i == y_fin and t < y_ent_i < b and ff_xlo < r and l < ff_xhi:
                fijo_fi += 1
            if usa_d and y_ent_d == y_fin and t < y_ent_d < b and ff_xlo < r and l < ff_xhi:
                fijo_fd += 1
        if hay_h1 and t < y_v_top < b:
            h1_p.append((l, r))
        if t < y_ent_i < b:
            h3_i_p.append((l, r))
        if usa_d and t < y_ent_d < b:
            h3_d_p.append((l, r))
        if hay_vi and v_lo_i < b and t < v_hi_i:
            v_i_p.append((l, r))
        if hay_vd and v_lo_d < b and t < v_hi_d:
            v_d_p.append((l, r))
    fijo_i = fijo_0 + fijo_fi
    fijo_d = fijo_0 + fijo_fd if usa_d else fijo_i
    h1_idx = _indice_intervalos(h1_p)
    h3_i_idx = _indice_intervalos(h3_i_p)
    h3_d_idx = _indice_intervalos(h3_d_p) if usa_d else h3_i_idx
    v_i_idx = _indice_intervalos(v_i_p)
    v_d_idx = _indice_intervalos(v_d_p) if usa_d else v_i_idx

    def cuenta(x: float) -> int:
        der = es_post and x > x_umbral
        ye = y_ent_d if der else y_ent_i
        n = fijo_d if der else fijo_i
        if x != x_sal and h1_idx is not None:
            n += _cuenta_h(x_sal, x, h1_idx)
        vl = v_d_idx if der else v_i_idx
        if y_v_top != ye and vl is not None:
            n += _cuenta_v(x, vl)
        h3 = h3_d_idx if der else h3_i_idx
        if x != x_fin and h3 is not None:
            n += _cuenta_h(x, x_fin, h3)
        return n

    return cuenta


def _candidatos_grupo(
    clave_g: tuple[Any, ...],
    grupo: list[dict[str, Any]],
    izquierda: float,
    derecha: float,
    cantidad_k: int,
    pos: dict[str, tuple[float, float]],
) -> tuple[str, list[float], float]:
    lado_pref = clave_g[4] if clave_g[0] == "post" else (
        "i" if grupo[0]["pts"][2][0] < min(grupo[0]["pts"][0][0], grupo[0]["pts"][-1][0]) else "d"
    )
    max_x = min(
        (pos[e["tid"]][0] - TALLO_T for e in grupo if e.get("orient") == "izquierda"),
        default=float("inf"),
    )
    min_x_lim = max(
        (pos[e["tid"]][0] + TALLO_T for e in grupo if e.get("orient") == "derecha"),
        default=float("-inf"),
    )
    iniciales = [e["pts"][1][0] if len(e["pts"]) == 5 else e["pts"][2][0] for e in grupo]
    crudos = list(iniciales) + [
        x for n in range(cantidad_k + 2)
        for x in (izquierda - 70 - 26 * n, derecha + 70 + 26 * n)
    ]
    candidatos = list(dict.fromkeys(x for x in crudos if min_x_lim <= x <= max_x))
    if not candidatos:
        candidatos = [max_x if max_x < float("inf") else min_x_lim]
    x_ref = iniciales[0] if len(grupo) == 1 else (izquierda - 70 if lado_pref == "i" else derecha + 70)
    return lado_pref, candidatos, x_ref


def _elegir_carril_grupo(
    clave_g: tuple[Any, ...],
    grupo: list[dict[str, Any]],
    limites: dict[str, tuple[float, float]],
    cantidad: dict[str, int],
    circuitos: dict[str, str],
    cajas: list[tuple[str, bool, float, float, float, float]],
    arriba_etapa: dict[str, int],
    pasos: dict[str, dict[str, Any]],
    borradores: dict[str, list[dict[str, Any]]],
    pos: dict[str, tuple[float, float]],
    all_v: list[tuple[float, float, float, str, str, list[tuple[float, float]]]],
    all_h: list[tuple[float, float, float, str, str, list[tuple[float, float]]]],
    v_by_x: dict[float, list[tuple[float, float, str, str]]],
    h_by_y: dict[float, list[tuple[float, float, str, str]]],
) -> list[list[tuple[float, float]]]:
    k = circuitos[grupo[0]["tid"]]
    izquierda, derecha = limites[k]
    lado_pref, candidatos, x_ref = _candidatos_grupo(clave_g, grupo, izquierda, derecha, cantidad[k], pos)
    geoms = [_geometria_lazo(e, pasos, borradores, pos) for e in grupo]
    contadores = [_choques_fijos_y_filtros(e, g, cajas, pos, arriba_etapa) for e, g in zip(grupo, geoms)]
    choques_de = [sum(fn(x) for fn in contadores) for x in candidatos]
    minimo = min(choques_de)
    if lado_pref == "i":
        umbral_lado = min(min(e["pts"][0][0], e["pts"][-1][0]) for e in grupo)
        empates = [
            (x >= umbral_lado, abs(x - x_ref), idx, x)
            for idx, (x, n) in enumerate(zip(candidatos, choques_de))
            if n == minimo
        ]
    else:
        umbral_lado = max(max(e["pts"][0][0], e["pts"][-1][0]) for e in grupo)
        empates = [
            (x <= umbral_lado, abs(x - x_ref), idx, x)
            for idx, (x, n) in enumerate(zip(candidatos, choques_de))
            if n == minimo
        ]
    if len(empates) == 1:
        return [_pts_candidato(e, empates[0][3], pasos, borradores, pos) for e in grupo]
    # Al recorrer en orden estricto de desempate (otro_lado, distancia, orden original),
    # un candidato posterior solo puede ganar si mejora estrictamente `mejor_cortes` (y 0 corta de inmediato).
    empates.sort()
    cont_cortes = [
        _crear_contador_cortes(e, g, all_v, all_h, v_by_x, h_by_y)
        for e, g in zip(grupo, geoms)
    ]
    mejor_cortes: int | None = None
    mejor_pts: list[list[tuple[float, float]]] = []
    for _otro, _dist, _idx, x in empates:
        lista_pts = [_pts_candidato(e, x, pasos, borradores, pos) for e in grupo]
        cortes_tot = 0
        for fn_cortes, pts in zip(cont_cortes, lista_pts):
            limite = None if mejor_cortes is None else mejor_cortes - cortes_tot
            cortes_tot += fn_cortes(x, pts, limite)
            if mejor_cortes is not None and cortes_tot >= mejor_cortes:
                break
        if mejor_cortes is None or cortes_tot < mejor_cortes:
            mejor_cortes = cortes_tot
            mejor_pts = lista_pts
            if mejor_cortes == 0:
                break
    return mejor_pts


def _separar_lazos(M, out, pos, circuitos):
    """Preferir carriles sin cruces con enlaces y cajas. Las vueltas automáticas a la misma etapa por el mismo lado
    comparten el carril exterior (P3). Las filas de acciones (incluidos borradores) cuentan como obstáculo para
    cualquier vuelta (P8). Los recorridos manuales se superponen después (P-IMP-113 y P-IMP-118)."""
    lazos = [e for e in out if _es_lazo_enrutable(e)]
    if not lazos:
        return None
    ids = {e["id"] for e in lazos}
    all_v: list[tuple[float, float, float, str, str, list[tuple[float, float]]]] = []
    all_h: list[tuple[float, float, float, str, str, list[tuple[float, float]]]] = []
    v_by_x: dict[float, list[tuple[float, float, str, str]]] = {}
    h_by_y: dict[float, list[tuple[float, float, str, str]]] = {}
    for e in out:
        if e["id"] not in ids:
            _registrar_fijo(e, all_v, all_h, v_by_x, h_by_y)
    pasos = {s["id"]: s for s in M.get("steps", [])}
    trans_por_id = {t["id"]: t for t in M["transitions"]}
    borradores = _borradores_por_etapa(M)
    cajas = _cajas_obstaculos(M, pos, borradores)
    arriba_etapa: dict[str, int] = {}
    for e in lazos:
        sid = e["sid"]
        if e["rol"] == "post" and sid not in arriba_etapa and sid in pasos:
            acciones = list(pasos[sid].get("actions", [])) + borradores.get(sid, [])
            arriba_etapa[sid] = _extras_acciones(acciones)[0]
    limites: dict[str, tuple[float, float]] = {}
    for ident, (x, _) in pos.items():
        k = circuitos[ident]
        izq, der = limites.get(k, (x, x))
        limites[k] = min(izq, x), max(der, x)
    for ident, es_acc, _l, _t, x, _b in cajas:
        k = circuitos[ident]
        izq, der = limites[k]
        limites[k] = izq, max(der, x - H if es_acc else x)
    cantidad: dict[str, int] = {}
    for e in lazos:
        k = circuitos[e["tid"]]
        cantidad[k] = cantidad.get(k, 0) + 1

    grupos_mapa: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    for e in lazos:
        clave = _clave_grupo_lazo(e, pos, circuitos, trans_por_id)
        grupos_mapa.setdefault(clave, []).append(e)

    def orden_grupo(item):
        grupo = item[1]
        max_span = max(max(p[1] for p in e["pts"]) - min(p[1] for p in e["pts"]) for e in grupo)
        min_id = min(e["id"] for e in grupo)
        return max_span, min_id

    for clave_g, grupo in sorted(grupos_mapa.items(), key=orden_grupo):
        mejor_pts = _elegir_carril_grupo(
            clave_g, grupo, limites, cantidad, circuitos, cajas, arriba_etapa,
            pasos, borradores, pos, all_v, all_h, v_by_x, h_by_y,
        )
        for e, pts in zip(grupo, mejor_pts):
            e["pts"] = pts
            _registrar_fijo(e, all_v, all_h, v_by_x, h_by_y)
    return cajas


def _apartar_manual_de_acciones(
    pts: list[tuple[float, float]],
    cajas_acc: list[tuple[str, bool, float, float, float, float]],
) -> list[tuple[float, float]]:
    """Si un carril colocado a mano choca con una fila de acciones, lo aparta lo justo a la derecha."""
    if len(pts) != 6 or not cajas_acc:
        return pts
    x = pts[2][0]
    y1, y2 = pts[2][1], pts[3][1]
    ymin, ymax = min(y1, y2), max(y1, y2)
    for _ in range(len(cajas_acc)):
        tocadas = [r for _i, _a, l, t, r, b in cajas_acc if l < x < r and max(ymin, t) < min(ymax, b)]
        if not tocadas:
            break
        x = max(tocadas) + 12
    if x == pts[2][0]:
        return pts
    return [pts[0], pts[1], (x, pts[2][1]), (x, pts[3][1]), pts[4], pts[5]]


_CACHE_ACTIVA = True
_CACHE_ENLACES: OrderedDict[tuple[Any, ...], tuple[dict[str, Any], ...]] = OrderedDict()
_MAX_CACHE_ENLACES = 16


def _congelar(valor: Any) -> Any:
    if isinstance(valor, dict):
        return tuple(sorted((k, _congelar(v)) for k, v in valor.items()))
    if isinstance(valor, list):
        return tuple(_congelar(v) for v in valor)
    return valor


def _copiar_enlace(e: dict[str, Any]) -> dict[str, Any]:
    copia = dict(e)
    copia["pts"] = list(e["pts"])
    if "handles" in e:
        copia["handles"] = [dict(h) for h in e["handles"]]
    if "arrows" in e:
        copia["arrows"] = [{**f, "pts": list(f["pts"])} for f in e["arrows"]]
    if "arrowKinds" in e:
        copia["arrowKinds"] = list(e["arrowKinds"])
    if "compartidoCon" in e:
        copia["compartidoCon"] = list(e["compartidoCon"])
    return copia


def _firma_accion_enrutado(a: dict[str, Any]) -> tuple[Any, ...]:
    return (
        _ancho_accion_aprox(a),
        a.get("kind"),
        bool(a.get("cond")),
        a.get("trigger"),
        bool(a.get("tmr")),
    )


def _firma_enrutado(M: dict[str, Any]) -> tuple[Any, ...]:
    steps = tuple(
        (
            s["id"],
            s["x"],
            s["y"],
            _parcial(s.get("partial")),
            s.get("actionLayout", "fila"),
            tuple(_firma_accion_enrutado(a) for a in s.get("actions", ())),
        )
        for s in M.get("steps", ())
    )
    macros = tuple((m["id"], m["x"], m["y"]) for m in M.get("macros", ()))
    transitions = tuple(
        (
            t["id"],
            t["x"],
            t["y"],
            _parcial(t.get("partial")),
            orientacion(t),
            tuple(t.get("preDib", t["pre"])),
            tuple(t.get("postDib", t["post"])),
            bool(t.get("simulPre")),
            bool(t.get("simulPost")),
        )
        for t in M["transitions"]
    )
    bars = tuple(
        (b["id"], b["x"], b["y"], b["ancho"], b["kind"], tuple(b["arriba"]), tuple(b["abajo"]))
        for b in M.get("bars", ())
    )
    drafts = tuple(
        (d["etapa"], _firma_accion_enrutado(d))
        for d in M.get("draftActions", ())
        if d.get("etapa")
    )
    estilos = _congelar(M.get("linkStyles")) if M.get("linkStyles") else ()
    return steps, macros, transitions, bars, drafts, estilos


def enlaces(M: dict[str, Any]) -> list[dict[str, Any]]:
    """Cada enlace entre una transición y una etapa, con su recorrido en el dibujo y su rol («pre»: la etapa es anterior)."""
    firma: tuple[Any, ...] | None = None
    if _CACHE_ACTIVA:
        firma = _firma_enrutado(M)
        en_cache = _CACHE_ENLACES.get(firma)
        if en_cache is not None:
            _CACHE_ENLACES.move_to_end(firma)
            return [_copiar_enlace(e) for e in en_cache]
    out = _enlaces_sin_cache(M)
    if _CACHE_ACTIVA and firma is not None:
        _CACHE_ENLACES[firma] = tuple(_copiar_enlace(e) for e in out)
        if len(_CACHE_ENLACES) > _MAX_CACHE_ENLACES:
            _CACHE_ENLACES.popitem(last=False)
    return out


def _enlaces_sin_cache(M: dict[str, Any]) -> list[dict[str, Any]]:
    pos = posiciones(M)
    circuitos = _circuitos(M, pos)
    left, min_x = _izquierda(M, pos, circuitos)
    out, lanes = [], {}
    # Una misma etapa comparte la línea de selección/convergencia entre todas sus ramas.
    salidas, entradas = {}, {}
    # (solo rendimiento: se indexan una vez las transiciones de cada etapa, en el mismo orden, en vez de recorrerlas todas por etapa)
    salen_de: dict[str, list[dict[str, Any]]] = {}
    llegan_a: dict[str, list[dict[str, Any]]] = {}
    for t in M["transitions"]:
        if orientacion(t) != "abajo":
            continue
        if not t.get("simulPre"):
            for sid in dict.fromkeys(t.get("preDib", t["pre"])):
                salen_de.setdefault(sid, []).append(t)
        if not t.get("simulPost"):
            for sid in dict.fromkeys(t.get("postDib", t["post"])):
                llegan_a.setdefault(sid, []).append(t)
    for sid, (px, py) in pos.items():
        salen = salen_de.get(sid, [])
        llegan = llegan_a.get(sid, [])
        if len(salen) > 1:
            limites = [t["y"] - TALLO_T for t in salen if t["y"] > py + H]
            salidas[sid] = max(py + H + TALLO_E, min([py + H + 20] + limites))
        if len(llegan) > 1:
            limites = [t["y"] + TALLO_T for t in llegan if t["y"] < py - H]
            entradas[sid] = min(py - H - TALLO_E, max([py - H - 20] + limites))
    for t in M["transitions"]:
        tx, ty = pos[t["id"]]
        giro = orientacion(t)
        for sid in t.get("preDib", t["pre"]):
            if sid not in pos:
                continue
            px, py = pos[sid]
            if giro != "abajo":  # evolución girada: recorrido propio, sin carriles (tiradores en sus tramos interiores)
                simul = bool(t.get("simulPre"))
                out.append({"id": f"{t['id']}|{sid}|pre", "tid": t["id"], "sid": sid, "rol": "pre", "orient": giro,
                            "pts": _enlace_t(t, tx, ty, px, py, "pre", simul), "tallos": (TALLO_E, 0 if simul else TALLO_T),
                            "simul": simul})
                continue
            if py > ty:  # retorno: salir por debajo de la etapa y entrar por encima de la transición o su barra
                fin = ty - SIMUL - BARRA_GROSOR if t.get("simulPre") else ty
                alto = fin - 30
                lx = _carril(lanes, left, min_x, circuitos[t["id"]], t, tx, px)
                bajo = salidas.get(sid, py + H + TALLO_E)
                destino_x = px if t.get("simulPre") else tx
                pts = [(px, py + H), (px, bajo), (lx, bajo), (lx, alto), (destino_x, alto), (destino_x, fin)]
            elif t.get("simulPre"):
                pts = _conector_etapa((px, py + H), (px, ty - SIMUL - BARRA_GROSOR), True)
            else:
                pts = _bajada((px, py + H), (tx, ty), TALLO_E, TALLO_T, salidas.get(sid), True)
            out.append({"id": f"{t['id']}|{sid}|pre", "tid": t["id"], "sid": sid, "rol": "pre", "pts": pts,
                        "tallos": (TALLO_E, 0 if t.get("simulPre") else TALLO_T),
                        "simul": bool(t.get("simulPre"))})
        for sid in t.get("postDib", t["post"]):
            if sid not in pos:
                continue
            px, py = pos[sid]
            if giro != "abajo":
                simul = bool(t.get("simulPost"))
                entrada = entradas.get(sid) if not simul else None
                out.append({"id": f"{t['id']}|{sid}|post", "tid": t["id"], "sid": sid, "rol": "post", "orient": giro,
                            "pts": _enlace_t(t, tx, ty, px, py, "post", simul, entrada),
                            "tallos": (0 if simul else TALLO_T, TALLO_E), "simul": simul})
                continue
            if py <= ty:  # enlace ascendente, por la izquierda del parcial
                lx = _carril(lanes, left, min_x, circuitos[t["id"]], t, tx, px, sid=sid)
                top = entradas.get(sid, py - H - TALLO_E)
                pts = [(tx, ty), (tx, ty + TALLO_T), (lx, ty + TALLO_T), (lx, top), (px, top), (px, py - H)]
                out.append({"id": f"{t['id']}|{sid}|post", "tid": t["id"], "sid": sid, "rol": "post", "pts": pts,
                            "tallos": (TALLO_T, TALLO_E), "simul": False})
                continue
            if t.get("simulPost"):
                pts = _conector_etapa((px, ty + SIMUL + BARRA_GROSOR), (px, py - H), False)
            else:
                pts = _bajada((tx, ty), (px, py - H), TALLO_T, TALLO_E, entradas.get(sid), False)
            out.append({"id": f"{t['id']}|{sid}|post", "tid": t["id"], "sid": sid, "rol": "post", "pts": pts,
                        "tallos": (0 if t.get("simulPost") else TALLO_T, TALLO_E),
                        "simul": bool(t.get("simulPost"))})
    steps = {s["id"] for s in M["steps"] + M.get("macros", [])}
    for b in M.get("bars", []):  # conectores de las barras: del elemento de arriba a la barra y de la barra al de abajo
        bx, by, w, h = barra(b)
        for lado, ids in (("arriba", b["arriba"]), ("abajo", b["abajo"])):
            for ident in ids:
                if ident not in pos:
                    continue
                ex, ey = pos[ident]
                cx = min(max(ex, bx), bx + w)
                cruza = (ey > by) if lado == "arriba" else (ey < by)  # unido por el lado contrario al que está dibujado
                lx = min(ex, cx) - 70  # (por si cruza: el carril lateral de partida; `_separar_lazos` lo recoloca)
                if lado == "arriba":
                    y0 = ey + (H if ident in steps else 0)
                    mid = (y0 + by) / 2
                    if cruza:  # el elemento está debajo de la barra y emite hacia ella: sale por abajo, rodea y llega a su cara de arriba
                        sal = y0 + (TALLO_E if ident in steps else TALLO_T)
                        pts = [(ex, y0), (ex, sal), (lx, sal), (lx, by - CRUCE), (cx, by - CRUCE), (cx, by)]
                    elif ident in steps and (by - y0 < 2 * TALLO_E or ex != cx):
                        pts = _conector_etapa((ex, y0), (cx, by), True)
                    else:
                        pts = [(ex, y0), (ex, mid), (cx, mid), (cx, by)]
                else:
                    y0 = ey - (H if ident in steps else 0)
                    mid = (by + h + y0) / 2
                    if cruza:  # el elemento está encima de la barra y recibe de ella (un retorno): sale de su cara de abajo, rodea
                        # por un carril lateral y entra por arriba, sin atravesar lo que hay en medio
                        ent = y0 - (TALLO_E if ident in steps else TALLO_T)
                        pts = [(cx, by + h), (cx, by + h + CRUCE), (lx, by + h + CRUCE), (lx, ent), (ex, ent), (ex, y0)]
                    elif ident in steps and (y0 - by - h < 2 * TALLO_E or ex != cx):
                        pts = _conector_etapa((cx, by + h), (ex, y0), False)
                    else:
                        pts = [(cx, by + h), (cx, mid), (ex, mid), (ex, y0)]
                tallo = TALLO_E if ident in steps else TALLO_T  # (lo que da la vuelta conserva sus tramos mínimos si se coloca a mano)
                tallo_barra = CRUCE if cruza else 0
                tallo_elemento = tallo if cruza or ident in steps else 0
                tallos = (tallo_elemento, tallo_barra) if lado == "arriba" else (tallo_barra, tallo_elemento)
                out.append({"id": f"{b['id']}|{ident}|barra", "tid": b["id"], "sid": ident, "rol": "barra", "pts": pts,
                            "tallos": tallos, "simul": False, **({"cruza": True} if cruza else {})})
    llegadas = {}
    for e in out:
        if e["rol"] == "post":
            llegadas.setdefault(e["sid"], []).append(e["id"])
    cajas_lazos = _separar_lazos(M, out, pos, circuitos)  # primero los carriles automáticos; encima, lo colocado a mano
    cajas_etapas = [pos[sid] for sid in steps]
    pasos_por_id = {s["id"]: s for s in M.get("steps", [])}
    borradores = _borradores_por_etapa(M)
    cajas_acc: list[tuple[str, bool, float, float, float, float]] | None = None
    for e in out:
        style = M.get("linkStyles", {}).get(e["id"], {})
        pts = e["pts"]
        route = style.get("route", {})
        # Un tramo fijado a mano tampoco se come el tramo vertical mínimo de cada extremo
        bajo, alto = pts[0][1] + e["tallos"][0], pts[-1][1] - e["tallos"][1]
        if e.get("orient"):  # una transición girada tiene su propio recorrido; a mano solo se corren sus tramos interiores
            nuevos = desplazar_tramos(pts, route.get("tramos"))
            if _tallo_valido(nuevos, e["rol"], TALLO_E):
                pts = nuevos
        elif "laneX" in route and len(pts) == 6:
            x = float(route["laneX"]) + SX
            y1 = max(float(route.get("exitY", bajo)), bajo)
            y2 = min(float(route.get("entryY", alto)), alto)
            a, b = pts[0], pts[-1]
            pts = [a, (a[0], y1), (x, y1), (x, y2), (b[0], y2), b]
            if cajas_acc is None:
                fuente_cajas = cajas_lazos if cajas_lazos is not None else _cajas_obstaculos(M, pos, borradores)
                cajas_acc = [c for c in fuente_cajas if c[1]]
            pts = _apartar_manual_de_acciones(pts, cajas_acc)
        elif ("middleY" in route or "laneX" in route) and len(pts) == 4:
            # Un carril guardado cuando el enlace daba un rodeo ya no hace falta: queda su altura de salida, sin escalón
            y = float(route.get("middleY", route.get("exitY", pts[1][1])))
            if bajo > alto:
                bajo = pts[0][1] + min(e["tallos"][0], TALLO_CORTO)
                alto = pts[-1][1] - min(e["tallos"][1], TALLO_CORTO)
            if bajo <= alto:
                y = min(max(y, bajo), alto)
                pts = [pts[0], (pts[0][0], y), (pts[-1][0], y), pts[-1]]
        pts = _separar_bordes(pts, cajas_etapas, e["tallos"])
        if e["rol"] == "post" and len(pts) in (5, 6) and pts[-3][0] > pts[-1][0] + H:
            # P9: entrar por arriba sin escalones, subiendo en vertical hasta la altura libre sobre acciones y marcas.
            seguro = _altura_entrada_segura(pasos_por_id, borradores, pos, e["sid"], pts[-2][1])
            if seguro < pts[-2][1]:
                pts = list(pts)
                pts[-3] = (pts[-3][0], seguro)
                pts[-2] = (pts[-2][0], seguro)
        e["pts"] = pts
        # Sube (y por tanto lleva flecha según la norma) si algún tramo va hacia arriba, ya recolocado
        e["arriba"] = e["rol"] != "barra" and any(b[1] < a[1] for a, b in zip(pts, pts[1:]))
        e["handles"] = [{"segment": i, "pos": (a[0]+0.35*(b[0]-a[0]), a[1]+0.35*(b[1]-a[1])),
                          "axis": "x" if a[0] == b[0] else "y"}
                         for i, (a, b) in enumerate(zip(pts, pts[1:]))
                         if 0 < i < len(pts)-2 and a != b]
        if e.get("orient"):
            e["handles"] = [dict(h, orient=True) for h in e["handles"]]
    auto, compartidos, flecha_propia = _flechas_y_compartidos(out)
    for e in out:
        if e["id"] in compartidos:
            e["compartidoCon"] = compartidos[e["id"]]
        style = M.get("linkStyles", {}).get(e["id"], {})
        pts = e["pts"]
        segments = [(i, a, b) for i, (a, b) in enumerate(zip(pts, pts[1:])) if a != b]
        e["arrows"] = []
        if not segments:
            continue
        upward = [(i, a, b) for i, a, b in segments if b[1] < a[1]]
        default = max(upward or segments, key=lambda s: abs(s[2][0]-s[1][0])+abs(s[2][1]-s[1][1]))[0]
        joins = llegadas.get(e["sid"], [])
        has_join = e["rol"] == "post" and len(joins) > 1 and joins[0] == e["id"]
        e["arrowKinds"] = ["flow"] + (["join"] if has_join or "join" in style.get("arrows", {}) else [])
        girado = e["rol"] == "post" and e.get("orient") is not None
        primero = ((pts[1][0]-pts[0][0])**2 + (pts[1][1]-pts[0][1])**2)**0.5 if girado else 0
        seg_flow = 0 if girado else default
        ratio_flow = min(0.5, 16 / primero) if primero else 0.5
        if e["id"] in flecha_propia:
            seg_flow, ratio_flow = flecha_propia[e["id"]]
        for key, visible, segment, ratio in (
            ("flow", girado or e["id"] in auto or bool(e.get("cruza")), seg_flow, ratio_flow),
            ("join", False, len(pts) - 2, 0.5),
        ):
            config = style.get("arrows", {}).get(key, {})
            if not config.get("visible", visible):
                continue
            index = max(0, min(int(config.get("segment", segment)), len(pts)-2))
            if pts[index] == pts[index+1]:
                index = default
            a, b = pts[index:index+2]
            k = max(0.0, min(1.0, float(config.get("ratio", ratio))))
            dx, dy = b[0]-a[0], b[1]-a[1]
            length = (dx*dx+dy*dy)**0.5
            ux, uy = dx/length, dy/length  # la punta sigue el sentido del enlace
            x, y = a[0]+k*dx, a[1]+k*dy
            triangle = [(x+6*ux, y+6*uy), (x-5*ux-5*uy, y-5*uy+5*ux), (x-5*ux+5*uy, y-5*uy-5*ux)]
            e["arrows"].append({"key": key, "pos": (x, y), "segment": index, "ratio": k, "pts": triangle})
    return out


def project_on_link(pts, point):
    """Proyección más cercana sobre el enlace; mantiene la flecha pegada al recorrido."""
    best = None
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        dx, dy = b[0]-a[0], b[1]-a[1]
        length2 = dx*dx+dy*dy
        if not length2:
            continue
        k = max(0.0, min(1.0, ((point[0]-a[0])*dx+(point[1]-a[1])*dy)/length2))
        distance = (point[0]-a[0]-k*dx)**2+(point[1]-a[1]-k*dy)**2
        if best is None or distance < best[0]:
            best = (distance, i, k)
    return (best[1], best[2]) if best else (0, 0.5)




def _quienes(ids, pasos, macros):
    """«la etapa 3», «las etapas 3 y 4», «la transición t1»… (con los ID: quien muestra el aviso los cambia por los nombres)."""
    ids = sorted(ids)
    grupos = (("etapa", "etapas", [i for i in ids if i in pasos and i not in macros]),
              ("macroetapa", "macroetapas", [i for i in ids if i in macros]),
              ("transición", "transiciones", [i for i in ids if i not in pasos]))
    partes = []
    for uno, varios, lista in grupos:
        if lista:
            partes.append(f"{'la ' + uno if len(lista) == 1 else 'las ' + varios} " +
                          (lista[0] if len(lista) == 1 else ", ".join(lista[:-1]) + " y " + lista[-1]))
    return " y ".join(partes)


def validar_barras(modelo, barras):
    """La barra Y representa los precedentes o siguientes de una sola transición (REQ-MOD-03). El aviso dice qué lleva unido
    cada lado de la barra (con ID, que quien lo muestra cambia por los nombres) y qué debe quedar."""
    from .diagnostics import Diagnostic
    diagnosticos = []
    macros = {m["id"] for m in modelo.get("hierarchy", {}).get("macros", [])}
    pasos = {s["id"] for s in modelo.get("steps", [])} | macros
    transiciones = {t["id"] for t in modelo.get("transitions", [])}
    enlaces_modelo = {(s, t["id"]) for t in modelo.get("transitions", []) for s in t["preRefs"]} |                      {(t["id"], s) for t in modelo.get("transitions", []) for s in t["postRefs"]}
    for b in barras:
        # lo que ya no existe no se dibuja (Vista lo ignora) y tampoco cuenta aquí
        a, z = {i for i in b["arriba"] if i in pasos | transiciones}, {i for i in b["abajo"] if i in pasos | transiciones}
        # la barra dibuja unida cada pareja de arriba con abajo: si el grafcet no la tiene unida, el dibujo no es el modelo
        sueltas = sorted((x, y) for x in a for y in z if (x in pasos) != (y in pasos) and (x, y) not in enlaces_modelo)
        if sueltas:
            nombres = ", ".join(f"{x}→{y}" for x, y in sueltas)
            diagnosticos.append(Diagnostic("D-SIMULTANEIDAD", f"{b['id']} muestra enlaces que faltan ({nombres}). "
                                           "Quita de la barra uno de los extremos y vuelve a unirlo.", element=b["id"]))
        if not a or not z:  # una barra aún sin conectar se conserva como elemento de edición, con un aviso que no bloquea
            que = "nada conectado" if not a and not z else f"nada conectado por {'arriba' if not a else 'abajo'}"
            diagnosticos.append(Diagnostic("D-BARRA-SUELTA", f"{b['id']} no tiene {que}. Únela o elimínala.",
                                           element=b["id"]))
            continue
        if b["kind"] != "Y":
            continue
        if (a | z) <= pasos or (a | z) <= transiciones:
            continue  # la alternancia ya diagnostica estas parejas sin transición o sin etapa
        divergencia = len(a) == 1 and a <= transiciones and z <= pasos
        convergencia = a <= pasos and len(z) == 1 and z <= transiciones
        if not (divergencia or convergencia):
            lados = (("por arriba", a), ("por abajo", z))
            mezclados = [f"a la vez {_quienes(ids, pasos, macros)} {lado}" for lado, ids in lados
                         if ids & transiciones and ids - transiciones]
            if mezclados:
                motivo = "tiene " + " y ".join(mezclados)
            else:
                motivo = f"tiene {_quienes(a, pasos, macros)} por arriba y {_quienes(z, pasos, macros)} por abajo"
            varias = len(a & transiciones) > 1 or len(z & transiciones) > 1
            arreglo = ("Una barra de simultaneidad une etapas con una sola transición. Quita las uniones sobrantes"
                       + (" o usa una barra de alternativa para las transiciones alternativas." if varias else "."))
            diagnosticos.append(Diagnostic("D-SIMULTANEIDAD", f"{b['id']} {motivo}. {arreglo}", element=b["id"]))
    return diagnosticos
