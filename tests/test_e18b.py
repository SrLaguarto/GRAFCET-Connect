"""Regresiones de la vuelta editada, las cápsulas en acciones y los ejemplos de aula."""
import unittest

from grafcet.builder import M
from grafcet.ejemplos_aula import DIDACTICOS
from grafcet.routing import orientacion
from test_dibujo_vista import QJS, QT, dibujar_con_js, dibujo, vista
from test_editor_cadenas import BaseQt

if QT:
    from PySide6.QtWidgets import QGraphicsPathItem
    from escritorio import diagrama as dg
    from escritorio.edicion import Edicion
    from escritorio.geometria.base import Rect
    from escritorio.geometria.receptividades import segmentos


class Ejemplos(unittest.TestCase):
    def ejemplo(self, clave):
        crear = DIDACTICOS[clave][2]
        return vista(*crear())

    def test_paro_normalmente_cerrado_y_con_prioridad(self):
        for clave, activa in (("aula_marcha", {"1"}), ("aula_encapsulada", {"H", "I"})):
            with self.subTest(clave=clave):
                v = self.ejemplo(clave)
                condiciones = {x["id"]: x["text"] for x in v.doc["expressions"]}
                pares = {t["id"]: condiciones[t["conditionRef"]] for t in v.doc["transitions"]}
                self.assertEqual(pares["t1"], "marcha AND paro")
                self.assertEqual(pares["t2"], "NOT paro")
                v.act("fijar", {"cambios": {"marcha": True}})
                self.assertEqual(v.state()["situation"], ["0"])
                v.act("fijar", {"cambios": {"paro": True}})
                self.assertEqual(set(v.state()["situation"]), activa)
                v.act("fijar", {"cambios": {"paro": False}})
                self.assertEqual(v.state()["situation"], ["0"])
                self.assertFalse(v.state()["outputs"]["motor"]["value"])
                self.assertIn("normalmente cerrado", DIDACTICOS[clave][1])

    def test_bombas_en_eleccion_y_simultaneidad(self):
        v = self.ejemplo("aula_eleccion")
        entradas_eleccion = {var["name"] for var in v.doc["variables"] if var["role"] == "input"}
        self.assertEqual(entradas_eleccion, {"puls_bomba1", "puls_bomba2", "deposito_lleno"})
        self.assertEqual(set(v.state()["outputs"]), {"Bomba1", "Bomba2"})
        v.act("fijar", {"cambios": {"puls_bomba1": True, "puls_bomba2": True}})
        self.assertEqual(v.state()["situation"], ["0"])
        self.assertFalse(v.state()["outputs"]["Bomba1"]["value"])
        self.assertFalse(v.state()["outputs"]["Bomba2"]["value"])
        v.act("fijar", {"cambios": {"puls_bomba2": False}})
        self.assertEqual(v.state()["situation"], ["1"])
        self.assertTrue(v.state()["outputs"]["Bomba1"]["value"])
        self.assertFalse(v.state()["outputs"]["Bomba2"]["value"])
        v.act("fijar", {"cambios": {"puls_bomba1": False, "deposito_lleno": True}})
        self.assertEqual(v.state()["situation"], ["0"])
        v.act("fijar", {"cambios": {"deposito_lleno": False, "puls_bomba2": True}})
        self.assertEqual(v.state()["situation"], ["2"])
        self.assertTrue(v.state()["outputs"]["Bomba2"]["value"])
        self.assertFalse(v.state()["outputs"]["Bomba1"]["value"])
        v = self.ejemplo("aula_simultaneidad")
        entradas = {var["name"] for var in v.doc["variables"] if var["role"] == "input"}
        self.assertEqual(entradas, {"marcha", "fin_bomba1", "fin_bomba2"})
        v.act("fijar", {"cambios": {"marcha": True}})
        self.assertTrue(all(v.state()["outputs"][b]["value"] for b in ("Bomba1", "Bomba2")))
        v.act("fijar", {"cambios": {"marcha": False, "fin_bomba1": True}})
        self.assertEqual(set(v.state()["situation"]), {"2", "3"})
        self.assertFalse(v.state()["outputs"]["Bomba1"]["value"])
        self.assertTrue(v.state()["outputs"]["Bomba2"]["value"])
        v.act("fijar", {"cambios": {"fin_bomba2": True}})
        self.assertEqual(v.state()["situation"], ["0"])


@unittest.skipUnless(QT, "requiere PySide6")
class VueltaEditada(BaseQt):
    def vuelta(self, manual=False, bloqueo=False):
        _, e = self.vacio()
        a = e.ed.add_step("g", "1", True, at=(300, 80))
        b = e.ed.add_step("g", "4", at=(300, 240))
        otra, _ = e.ed.add_transition("g", "false", [a], [b], at=(300, 160))
        t, _ = e.ed.add_transition("g", "false", [b], [a], at=(200, 240))
        if manual:
            e.ed.set_link_style(f"{t}|{a}|post", {"route": {"laneX": 155, "entryY": 32, "exitY": 300}})
        if bloqueo:
            e.ed.add_annotation("text", (-1500, 40), text="Ocupado", width=1950, height=280)
        e.cambia()
        return e, t, (a, b, otra)

    def recorrer(self, e, t, orientaciones, tramo):
        transicion = next(x for x in e.M["transitions"] if x["id"] == t)
        self.assertIn(orientacion(transicion), orientaciones)
        enlaces = dg.enlaces(e.M)
        _, texto = dg.rects_textos_t(transicion, *dg.posiciones(e.M)[t])
        texto = Rect(*texto.getRect())
        self.assertFalse(any(texto.intersects(r) for l in enlaces for r in segmentos(l["pts"])))
        propios = {l["rol"]: l["pts"] for l in enlaces if l.get("tid") == t}
        self.assertEqual(sorted(len(pts) for pts in propios.values()), tramo)
        inicio, abajo, codo_abajo, codo_arriba, arriba, fin = propios["pre"][:-1] + propios["post"][1:]
        self.assertEqual(inicio[0], abajo[0])
        self.assertEqual(abajo[1], codo_abajo[1])
        self.assertEqual(codo_abajo[0], codo_arriba[0])
        self.assertEqual(codo_arriba[1], arriba[1])
        self.assertEqual(arriba[0], fin[0])
        self.assertLess(codo_arriba[1], codo_abajo[1])
        reabierto = Edicion.desde(e.ed.model, e.layout(), "Reabierto", presentacion=e.ed.presentation)
        self.assertEqual(dg.enlaces(reabierto.M), enlaces)
        return propios

    def test_P11_traslada_al_travesano_y_deshace_en_un_paso(self):
        e, t, ajenos = self.vuelta()
        antes = self.estado(e)
        n = len(e.ed.undo_stack)
        posiciones = {i: e.layout()[i] for i in ajenos}
        enlaces = [l for l in dg.enlaces(e.M) if l.get("tid") != t]
        e.poner_condicion(t, " AND ".join(["true"] * 5))
        self.assertEqual(e.orientacion_transicion(t), "abajo")
        self.assertLess(e.layout()[t][0], 200)
        self.assertEqual({i: e.layout()[i] for i in ajenos}, posiciones)
        self.assertEqual([l for l in dg.enlaces(e.M) if l.get("tid") != t], enlaces)
        self.assertEqual(len(e.ed.undo_stack), n + 1)
        e.deshacer()
        self.assertEqual(self.estado(e), antes)

    def test_P11_sin_travesano_util_aparta_el_carril_entero_incluso_a_mano(self):
        for manual in (False, True):
            with self.subTest(manual=manual):
                e, t, _ = self.vuelta(manual=manual)
                post = next(l for l in dg.enlaces(e.M) if l.get("tid") == t and l["rol"] == "post")
                carril = post["pts"][2][0]
                e.poner_condicion(t, " AND ".join(["true"] * 13))
                self.assertEqual(e.orientacion_transicion(t), "abajo")
                post_nuevo = next(l for l in dg.enlaces(e.M) if l.get("tid") == t and l["rol"] == "post")
                self.assertLess(post_nuevo["pts"][2][0], carril)
                if manual:
                    self.assertEqual(post_nuevo["pts"][1][1], 300)
                    self.assertEqual(post_nuevo["pts"][-2][1], 32)

    def test_P11_sin_hueco_conserva_posiciones_y_avisa(self):
        """Sin hueco no se mueve nada; desde ENL4 (P-IMP-242) se avisa de que el texto queda encima."""
        e, t, _ = self.vuelta(bloqueo=True)
        posiciones = e.layout()
        enlaces = dg.enlaces(e.M)
        formula = " AND ".join(["true"] * 13)
        e.poner_condicion(t, formula)
        self.assertEqual(e.layout(), posiciones)
        self.assertEqual(dg.enlaces(e.M), enlaces)
        self.assertEqual(e.texto_condicion(t), formula)
        self.assertEqual(e.mensaje, "El texto de la transición queda encima de otro elemento: apártalo")
        transicion = next(x for x in e.M["transitions"] if x["id"] == t)
        _, texto = dg.rects_textos_t(transicion, *dg.posiciones(e.M)[t])
        self.assertTrue(any(Rect(*texto.getRect()).intersects(r) for l in enlaces for r in segmentos(l["pts"])))


def contador(tipo="activation"):
    m = M().var("p").var("Cont", "internal", "int").var("Suma", "input", "int").step("A", True)
    evento = "rise(p)" if tipo == "event" else None
    m.stored("A", "Cont", tipo, "Cont + Suma + Suma", event=evento)
    return vista(m, {"A": (100, 150)})


def nodos(arbol):
    yield arbol
    for hijo in arbol["hijos"]:
        yield from nodos(hijo)


@unittest.skipUnless(QT, "requiere PySide6")
class CapsulasAccion(BaseQt):
    def test_P13_capsulas_en_escritorio_sin_solapes_ni_cambio_de_caja(self):
        for tipo in ("activation", "event", "deactivation"):
            with self.subTest(tipo=tipo):
                v = contador(tipo)
                v.act("fijar", {"cambios": {"p": True, "Suma": 7}})
                escena, cajas = dibujo(v)
                rects = [Rect(*i.sceneBoundingRect().getRect()) for i in escena.items()
                         if isinstance(i, QGraphicsPathItem) and i.brush().color().name() == dg.COL["timer_bg"]]
                self.assertEqual(len(rects), 2)
                accion, = cajas
                caja = Rect(*accion["rect"])
                marca = Rect(*accion["marca"])
                self.assertTrue(all(caja.top() < r.top() < r.bottom() < caja.bottom() and not r.intersects(marca) for r in rects))
                self.assertFalse(rects[0].intersects(rects[1]))
                editar, cajas_edicion = dibujo(v, {})
                self.assertEqual(cajas_edicion, cajas)
                self.assertFalse(any(isinstance(i, QGraphicsPathItem) and i.brush().color().name() == dg.COL["timer_bg"]
                                     for i in editar.items()))

    @unittest.skipUnless(QJS, "requiere QtQml")
    def test_P13_capsulas_en_web_con_solo_el_valor(self):
        v = contador("event")
        v.act("fijar", {"cambios": {"p": True, "Suma": 7}})
        arbol = dibujar_con_js(v.model, v.state())
        accion = next(n for n in nodos(arbol) if n["attrs"].get("class", "").startswith("act "))
        caja = accion["hijos"][0]["attrs"]
        capsulas = [n for n in nodos(accion) if n["attrs"].get("class") == "timer-state run value-state"]
        self.assertEqual([c["hijos"][1]["texto"] for c in capsulas], ["14", "7"])
        for c in capsulas:
            fondo = c["hijos"][0]["attrs"]
            self.assertEqual(fondo["class"], "timer-pill")
            self.assertGreater(fondo["y"], caja["y"])
            self.assertLess(fondo["y"] + fondo["height"], caja["y"] + caja["height"])
        edicion = dibujar_con_js(v.model, {})
        self.assertFalse(any("value-state" in n["attrs"].get("class", "") for n in nodos(edicion)))
