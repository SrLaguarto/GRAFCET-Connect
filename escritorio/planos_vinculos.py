"""Terminales de los enlaces cortados entre hojas de Planos."""
from collections import defaultdict

from .diagrama import Z_LINK, _Pintor
from .geometria.base import H, posiciones

ETIQUETA_LLEGADA = "← {etapas}, pág. {pagina}"  # decisión del responsable (12-dic): mismo formato que la salida, flecha a la izquierda
LARGO_LLEGADA = 34
LARGO_SALIDA = LARGO_LLEGADA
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
    cola = y + LARGO_SALIDA
    lateral = x
    for texto in textos:
        rotulo = pintor.seg(texto)
        recorrido = [(x, y), (x, y + 12), (lateral, y + 12), (lateral, cola)]
        pintor.poly(recorrido, trazo, Z_LINK)
        _flecha(pintor, lateral, cola)
        pintor.text(lateral + 9, cola + 4, rotulo, 14, "text", Z_LINK + 0.1)
        lateral += pintor.ancho(rotulo, 14) + 18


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
