"""Desvíos visuales alrededor del espacio reservado para el texto."""
from .base import Punto, Rect


def _trocear(a: Punto, b: Punto, r: Rect) -> list[Punto]:
    eje = int(a[0] == b[0])
    lo, hi = sorted((a[eje], b[eje]))
    bordes = (r.top(), r.bottom()) if eje else (r.left(), r.right())
    cortes = sorted((v for v in bordes if lo < v < hi), reverse=a[eje] > b[eje])
    return [(a[0], v) if eje else (v, a[1]) for v in cortes] + [b]


def _arco(a: Punto, b: Punto, r: Rect) -> list[Punto]:
    w, h = r.w, r.h
    perimetro = 2 * (w + h)
    esquinas = [(0, (r.left(), r.top())), (w, (r.right(), r.top())),
                (w + h, (r.right(), r.bottom())), (2 * w + h, (r.left(), r.bottom()))]

    def abscisa(p: Punto) -> float:
        x, y = p
        if y == r.top():
            return x - r.left()
        if x == r.right():
            return w + y - r.top()
        if y == r.bottom():
            return w + h + r.right() - x
        return perimetro - (y - r.top())

    u, v = abscisa(a), abscisa(b)
    giro = (v - u) % perimetro
    vertical = {a[1], b[1]} == {r.top(), r.bottom()}
    if giro > perimetro / 2 and not vertical or vertical and a[1] == r.bottom():
        return [*_arco_horario(v, u, esquinas, perimetro)[::-1], b]
    return [*_arco_horario(u, v, esquinas, perimetro), b]


def _arco_horario(u, v, esquinas, perimetro):
    largo = (v - u) % perimetro
    pasos = [((t - u) % perimetro, p) for t, p in esquinas]
    return [p for d, p in sorted(pasos) if 0 < d < largo]


def rodear(pts: list[Punto], r: Rect) -> list[Punto]:
    """Rodea una reserva en su perímetro, por la derecha si el enlace la atraviesa en vertical."""
    if (max(x for x, _ in pts) <= r.left() or min(x for x, _ in pts) >= r.right()
            or max(y for _, y in pts) <= r.top() or min(y for _, y in pts) >= r.bottom()):
        return pts

    def interior(x, y):
        return r.left() < x < r.right() and r.top() < y < r.bottom()

    if interior(*pts[0]) or interior(*pts[-1]):
        return pts
    pts = _apartar_vertical(pts, r)
    cortados = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        cortados.extend(_trocear(a, b, r))
    salida = [pts[0]]
    entrada = None
    cambiado = False
    for a, b in zip(cortados, cortados[1:]):
        dentro = interior((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if dentro and entrada is None:
            entrada = a
            cambiado = True
        if not dentro:
            if entrada is not None:
                salida.extend(_arco(entrada, a, r))
                entrada = None
            salida.append(b)
    if entrada is not None:
        salida.extend(_arco(entrada, pts[-1], r))
    return _sin_intermedios(salida) if cambiado else pts


def _apartar_vertical(pts: list[Punto], r: Rect) -> list[Punto]:
    """Si dos travesaños ya dan espacio, mueve el tramo entre ellos sin crear dos codos adicionales."""
    ajustados = pts
    for i in range(1, len(pts) - 2):
        (x, y), (otro_x, otra_y) = ajustados[i:i + 2]
        if x != otro_x or not r.left() < x < r.right():
            continue
        arriba, abajo = sorted((y, otra_y))
        if arriba > r.top() or abajo < r.bottom():
            continue
        if ajustados[i - 1][1] == y and ajustados[i + 2][1] == otra_y:
            ajustados = list(ajustados)
            ajustados[i:i + 2] = [(r.right(), y), (r.right(), otra_y)]
    return ajustados


def _sin_intermedios(pts):
    out = []
    for p in pts:
        if out and p == out[-1]:
            continue
        if len(out) > 1:
            a, b = out[-2:]
            alineados = a[0] == b[0] == p[0] or a[1] == b[1] == p[1]
            if alineados and all(min(i, j) <= k <= max(i, j) for i, k, j in zip(a, b, p)):
                out.pop()
        out.append(p)
    return out
