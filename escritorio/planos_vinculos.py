"""Terminales entre hojas y geometría del corte manual en Planos."""
from collections import defaultdict

from .diagrama import Z_LINK, _Pintor, cajas_parciales, enlaces
from .geometria.base import H, PASO, distancia_segmento, posiciones

ETIQUETA_LLEGADA = "← {etapas}, pág. {pagina}"  # decisión del responsable (12-dic): mismo formato que la salida, flecha a la izquierda
AVISO_ENLACE = (
    "Por aquí se cortaría el enlace de una etapa a su transición: "
    "corta en el enlace de una transición a una etapa"
)
AVISO_ELEGIR = "Corta en el enlace de una transición a una etapa"
LARGO_SALIDA = 2 * PASO
LARGO_LLEGADA = 34
PASO_ROTULOS = 22


def terminales_entre_hojas(modelo, capas_por_hoja):
    """Resuelve los destinos por hoja y por capa en el orden del cajetín."""
    sitios = defaultdict(lambda: defaultdict(set))
    for numero, capas in enumerate(capas_por_hoja, 1):
        for indice, capa in enumerate(capas):
            for ref in capa["refs"]:
                sitios[ref][numero].add(indice)
    nodos = {
        n["id"]: n for clave in ("steps", "macros", "transitions") for n in modelo.get(clave, [])
    }
    terminales = defaultdict(list)
    for enlace in modelo.get("links", []):
        if enlace["rol"] != "post":
            continue
        tid, sid = enlace["tid"], enlace["sid"]
        if tid not in sitios or sid not in sitios or tid not in nodos or sid not in nodos:
            continue
        origenes, destinos = sitios[tid], sitios[sid]
        etapa = nodos[sid].get("label", sid)
        transicion = nodos[tid]
        anteriores = ", ".join(nodos.get(ref, {}).get("label", ref) for ref in transicion["pre"])
        for pagina, capas in origenes.items():
            _anotar_terminales(terminales, pagina, capas, destinos, tid, True, etapa)
        for pagina, capas in destinos.items():
            _anotar_terminales(terminales, pagina, capas, origenes, sid, False, anteriores)
    return terminales


def _anotar_terminales(terminales, pagina, capas, vecinas, ident, salida, nombre):
    # Si hay una copia del otro extremo en la propia hoja, el enlace no es entre hojas.
    if pagina in vecinas:
        return
    otra = min(vecinas)
    if salida:
        texto = f"→ {nombre}, pág. {otra}"
    else:
        texto = ETIQUETA_LLEGADA.format(etapas=nombre, pagina=otra) if nombre else f"← pág. {otra}"
    for indice in capas:
        terminales[pagina, indice].append((ident, salida, texto))


def dibujar_terminales(escena, modelo):
    terminales = modelo.get("_terminales", ())
    if not terminales:
        return
    grupos = defaultdict(list)
    for ident, salida, texto in terminales:
        grupos[ident, salida].append(texto)
    pos = posiciones(modelo)
    pintor = _Pintor(escena)
    for (ident, salida), textos in grupos.items():
        x, y = pos[ident]
        if salida:
            _dibujar_salidas(pintor, x, y, textos)
        else:
            _dibujar_llegadas(pintor, x, y - H, textos)


def _dibujar_salidas(pintor, x, y, textos):
    trazo = pintor.pen("text")
    for indice, texto in enumerate(textos):
        cola = y + LARGO_SALIDA + indice * PASO_ROTULOS
        lateral = x + indice * 14
        recorrido = [(x, y), (x, y + 12), (lateral, y + 12), (lateral, cola)]
        pintor.poly(recorrido, trazo, Z_LINK)
        _flecha(pintor, lateral, cola)
        pintor.text(lateral + 9, cola + 4, pintor.seg(texto), 14, "text", Z_LINK + 0.1)


def _dibujar_llegadas(pintor, x, y, textos):
    trazo = pintor.pen("text")
    for indice, texto in enumerate(textos):
        inicio = y - LARGO_LLEGADA - indice * PASO_ROTULOS
        lateral = x - indice * 14
        recorrido = [(lateral, inicio), (lateral, y - 14), (x, y - 14), (x, y)]
        pintor.poly(recorrido, trazo, Z_LINK)
        pintor.text(lateral + 9, inicio + 9, pintor.seg(texto), 14, "text", Z_LINK + 0.1)
    _flecha(pintor, x, y)


def _flecha(pintor, x, y):
    pintor.poly([(x, y), (x - 5, y - 11), (x + 5, y - 11)], None, Z_LINK + 0.1, fill="text")


def enlace_en(capa, punto, tolerancia):
    """Identifica el recorrido visible más cercano, en coordenadas del modelo."""
    destino = capa.destino(0)
    if not destino.adjusted(-tolerancia, -tolerancia, tolerancia, tolerancia).contains(punto):
        return None
    local = (punto - destino.topLeft()) / capa.factor + capa.limites.topLeft()
    p = (local.x(), local.y())
    distancia = tolerancia / capa.factor
    elegido = None
    for enlace in enlaces(capa.modelo):
        pts = enlace["pts"]
        for a, b in zip(pts, pts[1:]):
            actual = distancia_segmento(p, a, b)
            if actual <= distancia:
                elegido, distancia = enlace, actual
    return elegido


def partir_refs(modelo, refs, elegido):
    """Reparte las referencias por la horizontal que toca la etapa de destino."""
    if elegido["rol"] != "post":
        raise ValueError(AVISO_ELEGIR)
    sid, tid = elegido["sid"], elegido["tid"]
    pos = posiciones(modelo)
    y = pos[sid][1] - H
    if pos[tid][1] >= y:
        raise ValueError(AVISO_ELEGIR)
    cajas = cajas_parciales(modelo, pos)
    for parte in modelo.get("partials", []):
        caja = cajas.get(parte["id"])
        if parte["kind"] == "expansion" or caja is None:
            continue
        if caja["y0"] < y < caja["y1"]:
            tipo = "el recinto" if parte["kind"] == "enclosure" else "el grafcet parcial"
            nombre = parte.get("label") or parte["id"]
            raise ValueError(f"Por aquí se cortaría {tipo} «{nombre}»: el marco debe quedar entero")
    alturas = _alturas_refs(modelo, pos, cajas)
    arriba, abajo = [], []
    for ref in refs:
        (abajo if alturas.get(ref, float("-inf")) >= y else arriba).append(ref)
    _validar_enlaces(modelo, set(abajo), y)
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


def _validar_enlaces(modelo, abajo, y):
    for enlace in enlaces(modelo):
        if enlace["rol"] != "pre":
            continue
        separados = (enlace["sid"] in abajo) != (enlace["tid"] in abajo)
        alturas = [p[1] for p in enlace["pts"]]
        if separados or min(alturas) < y < max(alturas):
            raise ValueError(AVISO_ENLACE)
