"""Colocación en milímetros de las selecciones vinculadas en Planos."""

from .laminas import CapaHoja

PORCENTAJES_ENCAJE = (100.0, 90.0, 80.0, 75.0, 70.0, 65.0, 60.0, 55.0, 50.0)
AVISO_DESBORDE = "El GRAFCET se sale de la hoja: córtalo o redúcelo"


def _offset(rect, origen):
    delta = rect.topLeft() - origen.topLeft()
    return [delta.x(), delta.y()]


def posicion_inicial(capa, existentes):
    """Coloca al 100 % arriba y centrado, o en el primer hueco de la hoja."""
    rect = capa.destino(0)
    centrado = rect.translated(capa.contenido.center().x() - rect.center().x(), 0)
    if not existentes:
        return _offset(centrado, rect)

    ocupados = [c.adjusted(-2, -2, 2, 2) for c in existentes]
    obstaculos = [*ocupados, *capa.exclusiones]
    origen = capa.contenido.topLeft()
    xs = sorted({origen.x(), *(r.right() for r in obstaculos if r.right() >= origen.x())})
    ys = sorted({origen.y(), *(r.bottom() for r in obstaculos if r.bottom() >= origen.y())})
    for y in ys:
        for x in xs:
            prueba = rect.translated(x - rect.left(), y - rect.top())
            if capa.posicion_valida(prueba) and not any(r.intersects(prueba) for r in ocupados):
                return _offset(prueba, rect)
    centrado.moveTop(max(origen.y(), max(r.bottom() for r in ocupados)))
    return _offset(centrado, rect)


def calcular_encaje(modelo, cfg):
    """Busca una escala para el botón Encajar, con la geometría real de Planos."""
    capa = CapaHoja(modelo, {}, cfg)
    for porcentaje in PORCENTAJES_ENCAJE:
        capa.factor = capa.ajustes["unidad_mm"] * porcentaje / 100
        rect = capa.destino(0)
        centrado = rect.translated(capa.contenido.center() - rect.center())
        destino = capa.ajustar_posicion(centrado, rect)
        if capa.posicion_valida(destino):
            return porcentaje, _offset(destino, rect)
    return None
