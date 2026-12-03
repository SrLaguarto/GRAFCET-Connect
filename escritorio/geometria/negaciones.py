"""Geometría de las barras de negación sobre texto medido."""


def barras_negadas(tramos, limites, minimo, segmentos, verdaderos):
    """Devuelve los extremos, nivel y color de cada barra, con separación entre las del mismo nivel."""
    anteriores = {}
    for tramo in tramos:
        i, j = tramo[:2]
        nivel, evaluacion = tramo[2:] if len(tramo) == 4 else (0, None)
        izquierda, derecha = limites[i], limites[j]
        extra = max(0, minimo - (derecha - izquierda)) / 2
        izquierda -= extra
        derecha += extra
        if nivel in anteriores:
            ajuste = max(0, anteriores[nivel] + 1.5 - izquierda)
            izquierda += ajuste
            derecha += ajuste
        anteriores[nivel] = derecha
        if evaluacion is not None:
            yield izquierda, derecha, nivel, any(k in verdaderos for k in evaluacion)
            continue
        # Los segmentos antiguos pueden colorearse por separado dentro de una misma negación.
        inicio = izquierda
        for k in range(i, j):
            verde = any(v in verdaderos for v in segmentos[k].get("eval", ()))
            if k + 1 == j:
                yield inicio, derecha, nivel, verde
            elif verde != any(v in verdaderos for v in segmentos[k + 1].get("eval", ())):
                extremo = limites[k + 1] + izquierda - limites[i] + extra
                yield inicio, extremo, nivel, verde
                inicio = extremo
