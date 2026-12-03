"""Acciones copiadas, circuitos separados y Propiedades en un cuadrante."""
import unittest
from unittest.mock import patch

from grafcet.model import validate_model
from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import QPointF, QRect
    from escritorio.diagrama import posiciones
    from escritorio.geometria.enlaces import enlaces
    from escritorio.medidas_propiedades import ocupa_cuadrante
    from tools import hoja_contactos as hc


@unittest.skipUnless(QT, "PySide6 no está instalado")
class EditorE12(BaseQt):
    def test_accion_copiada_conserva_tipo_y_disparador(self):
        casos = [
            ({"kind": "int"}, "0"), ({"kind": "int"}, "1"),
            ({"kind": "decimal", "scale": 2}, "0"), ({"kind": "decimal", "scale": 2}, "1"),
            ({"kind": "bool"}, "0"), ({"kind": "bool"}, "1"),
            ({"kind": "int"}, "otra + 1"),
        ]
        for tipo, valor in casos:
            with self.subTest(tipo=tipo, valor=valor):
                w, e = self.vacio()
                a = e.poner_etapa(QPointF(300, 240), inicial=True)
                b = e.poner_etapa(QPointF(300, 450))
                e.ed.add_transition("g", "false", pre=[a], post=[b], label="t1", at=(300, 330))
                e.ed.add_transition("g", "false", pre=[b], post=[a], label="t2", at=(300, 540))
                e.cambia()
                e.nueva_variable("cont", "internal", tipo)
                e.nueva_variable("otra", "internal", {"kind": "int"})
                e.nueva_variable("motor", "output")
                self.assertIsNone(e.poner_accion(a, {"tipo": "activacion", "variable": "cont", "valor": valor}))
                self.assertIsNone(e.poner_accion(b, {"tipo": "continua", "variable": "motor"}))
                origen, destino = e.ed.model["actions"]
                frag = e.copiar_fragmento([origen["id"]])
                self.assertTrue(e.pegar_fragmento(frag, QPointF(700, 450)))
                suelta = e.ed.draft_actions()[0]
                frag_suelta = e.copiar_fragmento([suelta["id"]])
                self.assertEqual(frag_suelta.presentation["draftMeanings"][suelta["id"]]["valor"],
                                 frag.presentation["draftMeanings"][origen["id"]]["valor"])
                e.pegar([suelta["id"]], destino["id"])
                copia = e.ed.model["actions"][-1]
                expresiones = {e["id"]: e for e in e.ed.model["expressions"]}
                self.assertEqual(expresiones[copia["valueRef"]]["meaning"],
                                 expresiones[origen["valueRef"]]["meaning"])
                self.assertEqual((copia["targetRef"], copia["trigger"]), (origen["targetRef"], origen["trigger"]))
                self.assertFalse(validate_model(e.ed.model).diagnostics)
                e.deshacer()
                self.assertEqual(len(e.ed.model["actions"]), 2)
                e.rehacer()
                self.assertEqual(e.ed.model["actions"][-1], copia)
                if tipo["kind"] == "int" and valor == "0":
                    with patch.object(w, "_no_simulable", side_effect=AssertionError("Debe iniciar Simular")):
                        self.assertTrue(w._preparar_sesion())
                    self.assertIsNone(e.poner_accion(a, {"tipo": "activacion", "variable": "otra", "valor": "1"}))
                    grupo = e.copiar_fragmento([origen["id"], e.ed.model["actions"][-1]["id"]])
                    x, y, ancho, alto = e.accion_en_id(copia["id"])["rect"]
                    self.assertTrue(e.pegar_fragmento(grupo, QPointF(x + ancho, y + alto / 2)))
                    directas = e.ed.model["actions"][-2:]
                    self.assertEqual([d["stepRef"] for d in directas], [b, b])
                    self.assertFalse(validate_model(e.ed.model).diagnostics)

    def test_retorno_quieto_durante_y_despues_del_arrastre(self):
        w, e = self.vacio()
        grupos = []
        for grupo, x, y in (("izq", 100, 0), ("der", 800, 700)):
            a = e.ed.add_step("g", grupo + "0", True, at=(x, y + 100))
            b = e.ed.add_step("g", grupo + "1", at=(x, y + 300))
            ida, _ = e.ed.add_transition("g", "false", pre=[a], post=[b], label=grupo + "ida", at=(x, y + 200))
            vuelta, _ = e.ed.add_transition("g", "false", pre=[b], post=[a], label=grupo + "vuelta", at=(x, y + 400))
            grupos.append((a, b, ida, vuelta))
        e.cambia()
        for movil, quieto in (grupos, grupos[::-1]):
            clave = f"{quieto[-1]}|{quieto[0]}|post"

            def retorno():
                return next(r for r in enlaces(e.M) if r["id"] == clave)

            antes = retorno()
            e.seleccionar(list(movil))
            origen = QPointF(*posiciones(e.M)[movil[0]])
            destino = origen + QPointF(200, 0)
            e.prensar(origen)
            e.mover(destino)
            self.assertEqual(retorno(), antes)
            e.soltar(destino)
            self.assertEqual(posiciones(e.M)[movil[0]], destino.toTuple())
            self.assertEqual(retorno(), antes)
            e.deshacer()
            self.assertEqual(retorno(), antes)
            e.rehacer()
            self.assertEqual(retorno(), antes)

    def test_reconoce_los_cuadrantes_en_un_monitor_desplazado(self):
        pantalla = QRect(-1920, 100, 1920, 1040)
        for x in (-1920, -960):
            for y in (100, 620):
                self.assertTrue(ocupa_cuadrante(QRect(x - 6, y, 972, 520), pantalla))
        for marco in (pantalla, QRect(-1920, 100, 960, 1040), QRect(-1440, 360, 960, 520)):
            self.assertFalse(ocupa_cuadrante(marco, pantalla))

    def test_propiedades_se_amplia_y_recupera_el_tamano_sin_recrear_el_editor(self):
        c = hc.Contexto(900, 720)
        self.addCleanup(c.cerrar)
        hc._flotante("transicion")(c)
        flot = c.w.flot
        prog = c.w.props.prog
        normal = flot.principal.geometry()
        with patch("escritorio.flotantes.ocupa_cuadrante", return_value=True):
            flot.colocar()
            self.assertEqual(flot.principal.geometry(), flot._area_ampliada(flot._area()))
            self.assertGreater(flot.principal.width(), normal.width())
        flot.colocar()
        self.assertEqual(flot.principal.geometry(), normal)
        self.assertIs(c.w.props.prog, prog)
