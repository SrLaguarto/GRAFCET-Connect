"""Huellas de marcos y enlaces visibles que intervienen en los choques del editor."""
from typing import NamedTuple

from grafcet.routing import TALLO_T, orientacion, punto_t

from .acciones import rect_marca_accion
from .base import H, SX, Punto, Rect, posiciones
from .choques import caja_trazo
from .enlaces import enlaces, simul_d, tallos_cubiertos_por_barra
from .indice_filas import IndiceFilas
from .marcos import _dependencia_cajas, _dependencias_recinto, ancestros_visuales, parciales_dibujo
from .seleccion import _segmento


class Trazo(NamedTuple):
    id: str
    extremos: frozenset[str]
    cajas: tuple[Rect, ...]
    diagonales: tuple[tuple[Punto, Punto], ...] = ()


def marcos_visibles(M, cajas, medir, ascenso):
    """Contorno y fondo de los rótulos. Una expansión tiene dependencias, sin marco."""
    if not cajas:
        return
    nombres = M.get("names", {})
    alto = 21
    arriba = 4 - ascenso(14)
    for p in M["partials"]:
        pid = p["id"]
        b = cajas.get(pid)
        if b is None or p["kind"] == "expansion":
            continue
        x0, x1, y0, y1 = b["x0"], b["x1"], b["y0"], b["y1"]
        yield pid, Rect(x0 - 1, y0, 2, y1 - y0), ""
        yield pid, Rect(x1 - 1, y0, 2, y1 - y0), ""
        yield pid, Rect(x0, y0 - 1, x1 - x0, 2), ""
        yield pid, Rect(x0, y1 - 1, x1 - x0, 2), ""
        yield pid, Rect(x0 + 27, y1 + arriba, medir([{"t": p["label"]}], 14) + 6, alto), ""
        if p["kind"] == "enclosure":
            nombre = nombres.get(p["ownerStep"], p["ownerStep"])
            yield pid, Rect(x0 + 27, y0 + arriba, medir([{"t": nombre}], 14) + 6, alto), ""


def marcos_de_trazos(M, trazos):
    """Marcos que el trazo atraviesa al entrar en un parcial o al salir de él."""
    pertenencia = parciales_dibujo(M)
    parciales = {pid: {pid} | ancestros_visuales(M, pid) for pid in set(pertenencia.values()) if pid}
    marcos = {ident: parciales.get(pid, set()) for ident, pid in pertenencia.items()}
    for b in M.get("bars", ()):
        extremos = b["arriba"] + b["abajo"]
        marcos[b["id"]] = set().union(*(marcos.get(ident, set()) for ident in extremos))
    resultado = {}
    for trazo in trazos:
        grupos = [marcos.get(i, set()) for i in trazo.extremos]
        if len(grupos) < 2:
            continue
        union = set.union(*grupos)
        if trazo.id.endswith("|barra") or trazo.id.startswith("dependencia:"):
            resultado[trazo.id] = union
        else:
            resultado[trazo.id] = union - set.intersection(*grupos)
    return resultado


def marca_ficha(tipo, x, y, medir):
    clase = tipo.partition(":")[2]
    if clase in ("condicionada", "limitada"):
        texto = "?" if clase == "condicionada" else "NOT ?/X?"
        a = {"kind": "continuous", "cond": [{"t": texto}]}
    else:
        disparador = {"activacion": "activation", "desactivacion": "deactivation", "evento": "event"}.get(clase)
        a = {"kind": "stored", "trigger": disparador, "event": [{"t": "?"}]}
    if marca := rect_marca_accion(x, y, a, medir):
        yield marca


def huella_ruta(ruta, flecha=None):
    if flecha is not None:
        return [caja_trazo(f["pts"]) for f in ruta["arrows"] if f["key"] == flecha]
    return [*cajas_tramos(ruta["pts"]), *(caja_trazo(f["pts"]) for f in ruta["arrows"])]


def cajas_tramos(puntos):
    return [caja_trazo((a, b)) for a, b in zip(puntos, puntos[1:]) if a != b]


def _trazo_segmentos(ident, extremos, segmentos):
    cajas = []
    diagonales = []
    for a, b in segmentos:
        if a[0] == b[0] or a[1] == b[1]:
            cajas.append(caja_trazo((a, b)))
        else:
            diagonales.append((a, b))
    return Trazo(ident, frozenset(extremos), tuple(cajas), tuple(diagonales))


def _tallos_transicion(t, pos, cubiertos):
    tid = t["id"]
    x, y = pos[tid]
    pre = [pos[p] for p in t.get("preDib", t["pre"]) if p in pos]
    post = [pos[p] for p in t.get("postDib", t["post"]) if p in pos]
    for signo, otros, doble in ((-1, pre, len(pre) > 1 or t.get("simulPre")), (1, post, t.get("simulPost"))):
        if doble:
            distancia = simul_d(t, x, y, otros, signo)
            yield (x, y), punto_t(t, x, y, signo * distancia)
        if not otros and (orientacion(t) != "abajo" or signo not in cubiertos):
            yield (x, y), punto_t(t, x, y, signo * TALLO_T)


def _ruta_en_zona(ruta, zona):
    puntos = ruta["pts"]
    if not puntos:
        return False
    margen = 14 if ruta["arrows"] else 1
    izq, sup, der, inf = zona
    xs, ys = zip(*puntos)
    return min(xs) - margen < der and max(xs) + margen > izq and min(ys) - margen < inf and max(ys) + margen > sup


def trazos_acciones(uniones, propios=None):
    for union in uniones:
        dueno = union["id"].partition(":")[2]
        if propios is not None and dueno not in propios:
            continue
        cajas = tuple(r for tramo in union["trazos"] for r in cajas_tramos(tramo))
        if cajas:
            yield Trazo(union["id"], frozenset((dueno,)), cajas)


def trazos(M, uniones, dependencias, cajas_parciales, zona=None, propios=None):
    for ruta in enlaces(M):
        if propios is not None and (ruta["tid"] not in propios or ruta["sid"] not in propios):
            continue
        if zona is None or _ruta_en_zona(ruta, zona):
            extremos = frozenset((ruta["tid"], ruta["sid"]))
            yield Trazo(ruta["id"], extremos, tuple(huella_ruta(ruta)))
    yield from trazos_acciones(uniones, propios)
    pos = posiciones(M)
    cubiertos = tallos_cubiertos_por_barra(M)
    for t in M["transitions"]:
        tid = t["id"]
        if propios is not None and tid not in propios:
            continue
        tallos = tuple(_tallos_transicion(t, pos, cubiertos.get(tid, ())))
        if tallos:
            yield _trazo_segmentos(f"tallos:{tid}", (tid,), tallos)
    for d in M.get("drafts", ()):
        extremos = d["from"], d["to"]
        if propios is not None and not set(extremos) <= propios:
            continue
        if tramo := _segmento(M, pos, d):
            yield _trazo_segmentos(d["id"], extremos, (tramo,))
    if dependencias and M.get("partials"):
        for trazo in _trazos_dependencias(M, pos, cajas_parciales()):
            if propios is None or trazo.extremos <= propios:
                yield trazo


def _trazos_dependencias(M, pos, cajas):
    for macro in M.get("macros", ()):
        mid, entrada, salida = macro["id"], macro["entry"], macro["exit"]
        if not all(i in pos for i in (mid, entrada, salida)):
            continue
        centro = (pos[entrada][0] + pos[salida][0]) / 2 - pos[mid][0]
        for destino, arriba in ((entrada, True), (salida, False)):
            tramo = _dependencia_cajas(pos[mid], pos[destino], arriba, centro)
            yield _trazo_segmentos(f"dependencia:{mid}:{destino}", (mid, destino), (tramo,))
    for s in M["steps"]:
        for p in M["partials"]:
            pid = p["id"]
            if pid in cajas and p.get("ownerStep") == s["id"]:
                tramos = _dependencias_recinto(cajas[pid], *pos[s["id"]], s["initial"])
                yield _trazo_segmentos(f"dependencia:{pid}", (s["id"], pid), tramos)


def _diagonal_interseca(a, b, rect):
    """Intersección con el segmento, sin convertir la diagonal en todo su rectángulo."""
    l, t, r, f = rect.adjusted(-1, -1, 1, 1).limites()
    ax, ay = a
    bx, by = b
    if max(ax, bx) <= l or min(ax, bx) >= r or max(ay, by) <= t or min(ay, by) >= f:
        return False
    dx, dy = bx - ax, by - ay
    lados = [dx * (y - ay) - dy * (x - ax) for x in (l, r) for y in (t, f)]
    return min(lados) < 0 < max(lados)


def _interseca(trazo, rect):
    return any(rect.intersects(caja) for caja in trazo.cajas) or any(
        _diagonal_interseca(a, b, rect) for a, b in trazo.diagonales
    )


def choca_trazos(trazos, huella, propios):
    ajenos = [t for t in trazos if t.id not in propios and t.extremos.isdisjoint(propios)]
    return [r for r in huella if any(_interseca(t, r) for t in ajenos)]


def chocan_trazos_movidos(solidos, trazos, propios):
    movidos = list(trazos)
    if not movidos:
        return []
    return [r for i, r, dueno in solidos if i not in propios and dueno not in propios
            and any(_interseca(trazo, r) for trazo in movidos)]


def _es_propio_trazo(trazo, ident: str, dueno: str, propietario: str) -> bool:
    if ident in trazo.extremos or (dueno in trazo.extremos and ident.startswith(("coment:", "texto:"))):
        return True
    return trazo.id.startswith(("enlaceacc:", "enlacegrupo:")) and propietario in trazo.extremos


def cajas_diagonales(trazo: Trazo, rect: Rect):
    for a, b in trazo.diagonales:
        if _diagonal_interseca(a, b, rect):
            x0, x1 = sorted((a[0], b[0]))
            y0, y1 = sorted((a[1], b[1]))
            yield Rect(x0 - 1, y0 - 1, x1 - x0 + 2, y1 - y0 + 2), (a, b)


def _cajas_intersecan(trazo: Trazo, rect: Rect) -> list[Rect]:
    return [caja for caja in trazo.cajas if rect.intersects(caja)] + [r for r, _ in cajas_diagonales(trazo, rect)]


def _limites_trazo(trazo: Trazo) -> tuple[float, float, float, float] | None:
    xs: list[float] = []
    ys: list[float] = []
    for caja in trazo.cajas:
        l, t, r, b = caja.limites()
        xs.extend((l, r))
        ys.extend((t, b))
    for a, b in trazo.diagonales:
        xs.extend((a[0] - 1, a[0] + 1, b[0] - 1, b[0] + 1))
        ys.extend((a[1] - 1, a[1] + 1, b[1] - 1, b[1] + 1))
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def cruces_trazos(solidos, trazos):
    """Cruces exactos entre cada trazo y las piezas sólidas o marcos ajenos."""
    indice: IndiceFilas[tuple[str, Rect, str, tuple[float, float, float, float]]] = IndiceFilas()
    for ident, rect, dueno in solidos:
        if rect.w and rect.h:
            lim = rect.limites()
            indice.agregar(lim[1], lim[3], (ident, rect, dueno, lim))
    for trazo in trazos:
        zona = _limites_trazo(trazo)
        if zona is None:
            continue
        zx0, zy0, zx1, zy1 = zona
        for _, (ident, rect, dueno, lim) in indice.buscar(zy0, zy1):
            if lim[0] >= zx1 or lim[2] <= zx0:
                continue
            propietario = dueno or ident
            if _es_propio_trazo(trazo, ident, dueno, propietario):
                continue
            cajas = _cajas_intersecan(trazo, rect)
            if cajas:
                yield trazo, ident, rect, dueno, cajas


def pares_trazos(solidos, trazos, propios):
    pares = set()
    for trazo in trazos:
        # ENL3 comprueba los recorridos que se mueven por su propio camino. Aquí también se
        # comprueba el cruce en sentido inverso: una caja móvil sobre un trazo quieto.
        movil = bool(trazo.extremos & propios) or trazo.id in propios
        for ident, rect, dueno in solidos:
            propietario = dueno or ident
            if movil == (propietario in propios):
                continue
            if _es_propio_trazo(trazo, ident, dueno, propietario):
                continue
            if _interseca(trazo, rect):
                pares.add(tuple(sorted((propietario, trazo.id))))
    return pares


def pares_marcos(solidos, marcos, propios):
    pares = set()
    for pid, contorno, _ in marcos:
        for ident, r, dueno in solidos:
            propietario = dueno or ident
            if (pid in propios or propietario in propios) and contorno.intersects(r):
                pares.add(tuple(sorted((pid, propietario))))
    return pares
