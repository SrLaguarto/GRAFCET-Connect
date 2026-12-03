"""Comprobaciones compartidas de la banda de inserción y sus herramientas."""
from PySide6.QtCore import QPoint, QRect

from escritorio.medidas_botones import ancho_boton


def comprobar_insercion(prueba, prog):
    banda = prog.banda
    botones = [b for grupo in banda.botones.values() for b in grupo]
    compacto = botones[0].text() == "(…)"
    if prog.valor:
        prueba.assertEqual(list(banda.botones), ["aritm", "numero"])
        prueba.assertEqual([b.text() for b in botones], ["(…)" if compacto else "( … )", "Número"])
    else:
        prueba.assertEqual(list(banda.botones), ["operador", "tiempo", "comparacion", "constante"])
        esperado = ["(…)", "", "≥", "1", "0"] if compacto else ["( … )", "Temporizador", "= ≠ < ≥", "1", "0"]
        prueba.assertEqual([b.text() for b in botones], esperado)
        prueba.assertFalse(botones[1].icon().isNull())
        prueba.assertEqual(botones[1].accessibleName(), "Temporizador")
    for boton in botones:
        prueba.assertTrue(boton.accessibleName() and boton.toolTip(), boton.clave)
    return botones, compacto


def comprobar_fila(prueba, prog):
    banda = prog.banda
    botones, compacto = comprobar_insercion(prueba, prog)
    prueba.assertTrue(banda.isVisible())
    posiciones = sorted(botones, key=lambda b: b.mapTo(banda, QPoint()).x())
    esperado = [*botones[:3], botones[4], botones[3]] if compacto and not prog.valor else botones
    prueba.assertEqual(posiciones, esperado)
    prueba.assertEqual(len({b.mapTo(banda, QPoint()).y() for b in botones}), 1)

    prefijo = banda.l_prefijo
    prueba.assertEqual(prefijo.isVisible(), not compacto or prefijo.text() != "Insertar:")
    herramienta_mas = banda._caja_herr.boton_mas
    herramientas = [b for b in banda._herramientas if b.isVisible()]
    ocultas = [b.accessibleName() for b in banda._herramientas if not b.isVisible()]
    prueba.assertEqual(herramienta_mas.isVisible(), bool(ocultas))
    if ocultas:
        menu = banda._caja_herr.menu_mas
        menu.aboutToShow.emit()
        prueba.assertEqual([a.text() for a in menu.actions()], ocultas)

    controles = [*botones, *herramientas]
    controles += [w for w in (prefijo, herramienta_mas) if w.isVisible()]
    rectangulos = []
    for control in controles:
        prueba.assertTrue(control.isVisible(), control.accessibleName())
        rect = QRect(control.mapTo(banda, QPoint()), control.size())
        prueba.assertTrue(banda.rect().contains(rect), control.accessibleName())
        if control in botones or control in herramientas:
            prueba.assertGreaterEqual(control.width(), ancho_boton(control), control.accessibleName())
        prueba.assertFalse(any(rect.intersects(otro) for otro in rectangulos), control.accessibleName())
        rectangulos.append(rect)
    centros = [rect.center().y() for rect in rectangulos]
    prueba.assertLessEqual(max(centros) - min(centros), 2)
