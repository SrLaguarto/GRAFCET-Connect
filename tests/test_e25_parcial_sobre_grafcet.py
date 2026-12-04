"""Pruebas de E25: soltar un recinto G («parcial») sobre un GRAFCET lo encierra."""
import unittest
from pathlib import Path

from test_editor_cadenas import BaseQt, QT

if QT:
    from PySide6.QtCore import QPointF
    from PySide6.QtWidgets import QApplication
    from escritorio.diagrama import SX, cajas_parciales, posiciones
    from escritorio.edicion.constantes import MSG_SOLAPE_PARCIAL
    from grafcet.view import Vista


def _libres(e):
    """Parciales sueltos `{etiqueta: id}`."""
    roles = e.ed.partial_roles()
    return {
        p["label"]: p["id"]
        for p in e.ed.model["partials"]
        if p["id"] != e.raiz and roles.get(p["id"], {}).get("kind") == "root"
    }


def _simular(e):
    """Arranca el modelo y dispara `marcha`; devuelve la secuencia de (situación, salidas)."""
    vista = Vista("e25", "E25", "", lambda: (e.ed.model, e.layout()), e.opciones)
    nombres = {s["id"]: s["label"] for s in vista.model["steps"]}
    vars_por_id = {i: v.name for i, v in vista.s.cm.variables.items()}

    def resumen(st):
        etapas = tuple(sorted(nombres[i] for i in st["situation"]))
        salidas = {vars_por_id[k]: v["value"] for k, v in st["outputs"].items()}
        return etapas, salidas

    pasos = [resumen(vista.state())]
    vid = next(i for i, nombre in vars_por_id.items() if nombre == "marcha")
    vista.s.manual_input({vid: True})
    pasos.append(resumen(vista.state()))
    return pasos


@unittest.skipUnless(QT, "Falta PySide6")
class SoltarParcialSobreGrafcet(BaseQt):
    def setUp(self):
        super().setUp()
        self.w.resize(1360, 860)
        self.w.show()
        self.w, self.e = self.vacio()
        QApplication.processEvents()
        self.addCleanup(self.w.hide)

    @staticmethod
    def _captura(w, nombre, encajar=True):
        carpeta = Path(__file__).resolve().parent.parent / "build" / "e25-capturas"
        carpeta.mkdir(parents=True, exist_ok=True)
        w.resize(1360, 860)
        QApplication.processEvents()
        if encajar:
            w.diagrama.ajustar()
            QApplication.processEvents()
        w.grab().save(str(carpeta / f"{nombre}.png"))

    def _grafcet_dos_etapas_completo(self, x_modelo=200):
        """Crea un GRAFCET de dos etapas (0 inicial, 1) con acciones, transición con condición y comentario."""
        e = self.e
        ids = self.cadena(
            e,
            filas=((80, "0"), (160, None), (240, "1")),
            entradas=("marcha",),
            x=x_modelo,
        )
        s0, t0, s1 = ids
        e.ed.set_initial(s0, True)
        self.assertIsNone(e.poner_accion(s0, {"tipo": "continua", "variable": "M1"}, crear=("output", "bool")))
        self.assertIsNone(e.poner_accion(s1, {"tipo": "continua", "variable": "M2"}, crear=("output", "bool")))
        self.assertEqual(len(e.ed.model["actions"]), 2)
        e.ed.set_comment(s0, "Inicio ciclo")
        e.ed.set_comment(t0, "Condición de paso")
        e.cambia()
        e.seleccionar([])
        return s0, t0, s1

    def test_E25_01_soltar_G_sobre_grafcet_dos_etapas_lo_encierra_y_simula_igual(self):
        """Soltar un parcial G sobre un GRAFCET de dos etapas con acciones, transición y comentario lo encierra entero,
        valida sin errores, simula igual y deshacer/rehacer funciona en una sola operación."""
        w, e = self.w, self.e
        s0, t0, s1 = self._grafcet_dos_etapas_completo()
        antes = self.estado(e)
        sim_antes = _simular(e)
        n_undo = len(e.ed.undo_stack)
        self._captura(w, "antes")

        # Cubre a medias (la huella 180x120 sobre la etapa 0 y transición, con etapa 1 fuera de 180x120):
        # amplía al GRAFCET conexo entero y muestra la vista previa en azul (no en rojo).
        pos_t0 = posiciones(e.M)[t0]
        punto = QPointF(pos_t0[0], pos_t0[1] - 30)
        self.assertTrue(e.sobrevolar("parcial", punto))
        self.assertEqual(w.diagrama.prohibidos, [])
        self.assertIsNotNone(w.diagrama.destino)
        self._captura(w, "arrastre_encierra", encajar=False)

        self.soltar_ficha("parcial", punto)
        self.assertIsNone(w.diagrama.destino)
        self.assertEqual(w.diagrama.prohibidos, [])
        self.assertEqual(len(e.ed.undo_stack), n_undo + 1)
        self.assertEqual(list(_libres(e)), ["G1"])
        g1 = _libres(e)["G1"]
        self.assertEqual(e.sel, [g1])
        self._captura(w, "resultado", encajar=False)

        # Todos los elementos del GRAFCET quedan dentro de G1
        self.assertEqual(len(e.ed.model["steps"]), 2)
        self.assertEqual(len(e.ed.model["transitions"]), 1)
        for sid in e.ed.model["steps"]:
            self.assertEqual(sid["partialRef"], g1)
        for tid in e.ed.model["transitions"]:
            self.assertEqual(tid["partialRef"], g1)
        comentarios = set(e.ed.comments().values())
        self.assertIn("Inicio ciclo", comentarios)
        self.assertIn("Condición de paso", comentarios)
        acciones = {a["id"]: a for a in e.ed.model["actions"]}
        self.assertEqual(len(acciones), 2)

        # El marco de G1 contiene todas las cajas de los elementos
        caja = cajas_parciales(e.M)[g1]
        for nid, (nx, ny) in posiciones(e.M).items():
            self.assertLessEqual(caja["x0"], nx)
            self.assertGreaterEqual(caja["x1"], nx)
            self.assertLessEqual(caja["y0"], ny)
            self.assertGreaterEqual(caja["y1"], ny)

        # Validación sin errores y simulación idéntica
        diags = [d for d in e.ed.validate().diagnostics if d.severity == "error"]
        self.assertEqual(diags, [])
        self.assertEqual(_simular(e), sim_antes)

        # Deshacer y rehacer en una sola operación
        hecho = self.estado(e)
        e.deshacer()
        self.assertEqual(self.estado(e), antes)
        self.assertEqual(len(e.ed.undo_stack), n_undo)
        self.assertEqual(_libres(e), {})
        e.rehacer()
        self.assertEqual(self.estado(e), hecho)
        self.assertEqual(len(e.ed.undo_stack), n_undo + 1)
        self.assertEqual(list(_libres(e)), ["G1"])

    def test_E25_02_cubre_entero_una_etapa_con_accion_y_comentario(self):
        """Caso cubre entero: una etapa con acción y comentario cabe entera en la huella del parcial."""
        w, e = self.w, self.e
        e.colocar("etapa_inicial", QPointF(SX + 200, 160))
        s0 = e.sel[0]
        self.assertIsNone(e.poner_accion(s0, {"tipo": "continua", "variable": "A1"}, crear=("output", "bool")))
        e.ed.set_comment(s0, "Nota")
        e.cambia()
        e.seleccionar([])

        punto = QPointF(SX + 230, 160)
        self.assertTrue(e.sobrevolar("parcial", punto))
        self.assertEqual(w.diagrama.prohibidos, [])
        self.assertIsNotNone(w.diagrama.destino)

        self.soltar_ficha("parcial", punto)
        g1 = _libres(e)["G1"]
        self.assertEqual(e.ed.model["steps"][0]["partialRef"], g1)
        self.assertIn("Nota", e.ed.comments().values())

    def test_E25_03_solapa_otro_recinto_sale_en_rojo_y_rechaza(self):
        """Caso solapa otro recinto: si la huella o la caja ampliada solapa otro recinto existente,
        la vista previa sale en rojo y al soltar no crea nada."""
        w, e = self.w, self.e
        self._grafcet_dos_etapas_completo(x_modelo=200)
        # Colocamos un recinto G1 muy cerca por la derecha, de modo que ampliar al GRAFCET lo solaparía
        pos_s0 = posiciones(e.M)[e.ed.model["steps"][0]["id"]]
        e.poner_parcial(QPointF(pos_s0[0] + 190, pos_s0[1] + 40))
        antes, n = self.estado(e), len(e.ed.undo_stack)
        self._captura(w, "arrastre_antes_solape")

        punto = QPointF(pos_s0[0], pos_s0[1] + 30)
        e.mensaje = ""
        self.assertFalse(e.sobrevolar("parcial", punto))
        self.assertTrue(w.diagrama.prohibidos)
        self.assertIsNone(w.diagrama.destino)
        self._captura(w, "arrastre_solapa_recinto", encajar=False)

        self.soltar_ficha("parcial", punto)
        self.assertEqual((self.estado(e), len(e.ed.undo_stack), e.mensaje), (antes, n, MSG_SOLAPE_PARCIAL))

    def test_E25_04_macroetapa_y_encapsulante_siguen_siendo_etapas(self):
        """Comprobación de los demás elementos jerárquicos de la paleta: macroetapa y encapsulante son etapas,
        no recintos contenedores, y encima de una etapa siguen marcando solape."""
        w, e = self.w, self.e
        e.colocar("etapa", QPointF(SX + 200, 160))
        punto = QPointF(SX + 200, 160)
        for ficha in ("encapsulante", "macroetapa"):
            self.assertFalse(e.sobrevolar(ficha, punto), ficha)
            self.assertTrue(w.diagrama.prohibidos, ficha)
            self.assertIsNone(w.diagrama.destino, ficha)


if __name__ == "__main__":
    unittest.main()
