"""Reserva el nivel de las barras a partir del espacio que ocupan sus vecinos."""
from collections import defaultdict
from fractions import Fraction

from grafcet.editor import _niveles
from grafcet.routing import BARRA_GROSOR, orientacion

from .acciones import colocadas, extra
from .base import DISTANCIA_TRANSICION_BARRA, H, PASO, SX, posiciones
from .huecos import ALTO_TRAMO_RAMA, ramas_derechas
from .textos import ALTO_SUPERIOR_TEXTO_T


def reservar_barras(editor, vista, ids, posiciones, extensiones, margen):
    explicitas = {b["id"]: b["kind"] for b in editor.bars()}
    implicitas = {
        t["id"]: (bool(t.get("simulPre")), bool(t.get("simulPost")))
        for t in vista["transitions"]
        if orientacion(t) == "abajo" and (t.get("simulPre") or t.get("simulPost"))
    }
    if not explicitas and not implicitas:
        return
    pos = editor._positions(editor.presentation)
    for ident, (x, y) in posiciones.items():
        pos.setdefault(ident, (Fraction(str(x)), Fraction(str(y))))
    _, aristas, barras, cadenas = editor._chains(ids, pos)
    iniciales = {s["id"] for s in editor.model["steps"] if s["initial"] is True}
    for nodos, ids_barras in cadenas:
        propios = set(nodos)
        niveles = _niveles(nodos, [(a, b) for a, b in aristas if a in propios],
                           {i: pos[i][1] for i in nodos}, {i: pos[i][0] for i in nodos}, iniciales)
        por_nivel = defaultdict(list)
        for ident, nivel in niveles.items():
            por_nivel[nivel].append(ident)

        requisitos = defaultdict(set)
        for ident in ids_barras:
            arriba, _ = barras[ident]
            if arriba:
                requisitos[max(niveles[i] for i in arriba)].add(explicitas[ident])
        for ident in propios.intersection(implicitas):
            delante, detras = implicitas[ident]
            if delante:
                requisitos[niveles[ident] - 1].add("pre")
            if detras:
                requisitos[niveles[ident]].add("post")
        _reservar_niveles(por_nivel, requisitos, extensiones, margen)


def _reservar_niveles(por_nivel, requisitos, extensiones, margen):
    for nivel, tipos in requisitos.items():
        if nivel not in por_nivel or nivel + 1 not in por_nivel:
            continue
        arriba, abajo = por_nivel[nivel], por_nivel[nivel + 1]
        inferior = max(extensiones.get(i, (0, 0))[1] for i in arriba)
        superior = max(extensiones.get(i, (0, 0))[0] for i in abajo)
        exterior = DISTANCIA_TRANSICION_BARRA
        hueco = PASO + exterior
        if "pre" in tipos:
            hueco = max(hueco, exterior + BARRA_GROSOR + margen + inferior)
        if "post" in tipos:
            hueco = max(hueco, exterior + BARRA_GROSOR + margen + superior)
        if tipos.intersection(("Y", "O")):
            grosor = BARRA_GROSOR if "Y" in tipos else 0
            hueco = max(hueco, 2 * PASO, 2 * (margen + max(inferior, superior + grosor)))
        ident = arriba[0]
        alto, _ = extensiones.get(ident, (0, 0))
        # El núcleo suma ambas caras y el margen antes de redondear a rejilla.
        extensiones[ident] = alto, max(inferior, hueco - superior - margen)


def posiciones_modelo(M) -> dict[str, tuple[float, float]]:
    """La posición (x, y) del modelo de cada etapa, macroetapa y transición, tal como se dibuja (también las que no
    tienen posición guardada)."""
    return {i: (x - SX, y) for i, (x, y) in posiciones(M).items()}


def extensiones(M, medir) -> dict[str, tuple[float, float]]:
    """Cuánto sobresale, por encima y por debajo de su centro, lo que acompaña a una etapa (sus acciones y órdenes de
    forzado con sus marcas) y a una transición (su texto): lo que pide `Editor.equidistribute` para que no se solapen
    con el nivel siguiente. La etapa sin acciones no figura, y la acción que no pasa del alto de su etapa no pide nada:
    caben en la distancia estándar."""
    pos = posiciones(M)
    huella_t = (ALTO_SUPERIOR_TEXTO_T, ALTO_SUPERIOR_TEXTO_T)
    out: dict[str, tuple[float, float]] = {t["id"]: huella_t for t in M["transitions"]}
    filas = set()
    for c in colocadas(M, medir):
        if c["etapa"]:
            y, (_, ry, _, rh), marcas = pos[c["etapa"]][1], c["rect"], c["extra"]
            if ry > y - H:
                filas.add(c["etapa"])
            if c.get("evento"):  # la banderita de una acción por evento no cuenta: ocupa lo mismo que una normal
                marcas = (max(0, marcas[0] - extra({"kind": "stored", "trigger": "event"})[0]), marcas[1])
            arriba, abajo = y - (ry - marcas[0]), (ry + rh + marcas[1]) - y
            previo = out.get(c["etapa"], (0.0, 0.0))
            out[c["etapa"]] = (max(previo[0], arriba if arriba > H else 0.0), max(previo[1], abajo if abajo > H else 0.0))
    if filas:
        for _, tid in ramas_derechas(M, pos, filas):
            out[tid] = ALTO_TRAMO_RAMA, ALTO_SUPERIOR_TEXTO_T
    return out


def _alturas(editor, posiciones):
    alturas = {i: y for i, (_, y) in editor._positions(editor.presentation).items()}
    for ident, (_, y) in posiciones.items():
        alturas.setdefault(ident, Fraction(str(y)))
    alturas.update((b["id"], Fraction(str(b["y"]))) for b in editor.bars())
    return alturas


def _acercar_barras(editor, ids, posiciones, extensiones, margen, rejilla):
    """Deja cada barra de simultaneidad a `DISTANCIA_TRANSICION_BARRA` del centro de su transición y a `PASO` del de sus
    etapas (más, si lo piden sus acciones o textos), y sube lo que queda debajo."""
    pos = editor._positions(editor.presentation)
    for ident, (x, y) in posiciones.items():
        pos.setdefault(ident, (Fraction(str(x)), Fraction(str(y))))
    tipos = {b["id"]: b["kind"] for b in editor.bars()}
    transiciones = {t["id"] for t in editor.model["transitions"]}
    iniciales = {s["id"] for s in editor.model["steps"] if s["initial"] is True}
    _, aristas, barras, cadenas = editor._chains(ids, pos)
    bpos = {b["id"]: (Fraction(str(b["x"])), Fraction(str(b["y"]))) for b in editor.bars()}

    def hueco(minimo, pide):
        return -(-max(minimo, pide + margen) // rejilla) * rejilla

    movidos = {}
    for nodos, ids_barras in cadenas:
        propios = set(nodos)
        niveles = _niveles(nodos, [(a, b) for a, b in aristas if a in propios],
                           {i: pos[i][1] for i in nodos}, {i: pos[i][0] for i in nodos}, iniciales)
        por_nivel = defaultdict(list)
        for ident, nivel in niveles.items():
            por_nivel[nivel].append(ident)
        fronteras = defaultdict(list)
        for ident in ids_barras:
            if barras[ident][0]:
                fronteras[max(niveles[i] for i in barras[ident][0])].append(ident)
        dy = 0
        for nivel in sorted(por_nivel):
            for ident in por_nivel[nivel]:
                if dy:
                    movidos[ident] = pos[ident][0], pos[ident][1] + dy
            arriba, abajo = por_nivel[nivel], por_nivel.get(nivel + 1)
            suyas = fronteras.get(nivel, ())
            subir = 0
            if abajo and suyas and all(tipos[i] == "Y" for i in suyas):
                y, distancia = pos[arriba[0]][1], pos[abajo[0]][1] - pos[arriba[0]][1]
                desde = max(extensiones.get(i, (0, 0))[1] for i in arriba)
                hasta = max(extensiones.get(i, (0, 0))[0] for i in abajo) + BARRA_GROSOR
                minimos = [PASO, PASO]
                if transiciones.issuperset(arriba):
                    minimos[0] = DISTANCIA_TRANSICION_BARRA
                elif transiciones.issuperset(abajo):
                    minimos[1] = DISTANCIA_TRANSICION_BARRA
                encima, debajo = hueco(minimos[0], desde), hueco(minimos[1], hasta)
                if encima + debajo <= distancia:
                    subir = encima + debajo - distancia
                    for ident in suyas:
                        bpos[ident] = bpos[ident][0], y + encima
            for ident in suyas:
                x, y = bpos[ident]
                movidos[ident] = x, y + dy
            dy += subir
    if movidos:
        editor.move_many(movidos)


def equidistribuir(editor, vista, ids, pos, extensiones, paso, margen, rejilla):
    """Equidistancia las cadenas y devuelve los ID de lo que acaba en otra altura."""
    antes, propias = _alturas(editor, pos), dict(extensiones)
    reservar_barras(editor, vista, ids, pos, extensiones, margen)
    movidos = editor.equidistribute(ids, paso, extensiones, margen, rejilla, pos)
    if editor.bars():
        _acercar_barras(editor, ids, pos, propias, margen, rejilla)
        movidos = [i for i, y in _alturas(editor, pos).items() if antes.get(i) != y]
    return movidos
