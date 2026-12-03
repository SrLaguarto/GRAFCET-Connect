"""Cápsulas de valores observados en simulación."""
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from grafcet.builder import M
from grafcet.profile import normalize_options
from grafcet.view import Vista

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if Path("C:/Windows/Fonts").is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")

try:
    from PySide6.QtWidgets import QApplication, QGraphicsScene, QGraphicsTextItem

    from escritorio import diagrama as dg
except ImportError:
    dg = None

try:
    from PySide6.QtQml import QJSEngine
except ImportError:
    QJSEngine = None


def vista():
    m = M().var("p").var("CT", kind="int").var("nivel", kind="decimal", scale=1)
    m.var("mem", role="internal", kind="int").var("salida", role="output")
    m.step("A", True).step("B").step("C")
    m.cont("A", "salida", "CT > 9").stored("A", "mem", "activation", "7")
    m.trans("espera", ["A"], ["B"], "delay(3 s, p, 0 s) AND CT > 9 AND CT < 10 AND nivel < 2.0")
    m.trans("inactiva", ["A", "B"], ["C"], "CT > 9")
    pos = {"A": (100, 60), "espera": (100, 140), "B": (100, 220), "inactiva": (100, 300), "C": (100, 380)}
    v = Vista("s1", "", "", lambda: (m, pos), normalize_options(None))
    v.act("fijar", {"cambios": {"p": True, "CT": 3, "nivel": 12.5}})
    v.act("avanzar", {"us": 1_200_000})
    return v


@unittest.skipUnless(dg is not None, "requiere PySide6")
class CapsulasS1(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        v = vista()
        self.modelo = v.model
        self.estado = v.state()
        self.assertTrue(self.estado["transitions"]["espera"]["validated"])
        self.assertFalse(self.estado["transitions"]["espera"]["receptivity"])
        self.assertFalse(self.estado["transitions"]["inactiva"]["validated"])

    def dibujar(self, funcion, estado):
        escena = QGraphicsScene()
        funcion(escena, self.modelo, estado)
        textos = [it for it in escena.items() if isinstance(it, QGraphicsTextItem)]
        valores = [it for it in textos if it.defaultTextColor().name() == dg.COL["timer_text"]]
        cajas = [
            it.sceneBoundingRect() for it in escena.items()
            if callable(getattr(it, "brush", None)) and it.brush().color().name() == dg.COL["timer_bg"]
        ]
        return escena, textos, valores, cajas

    def test_S101_valores_en_qt_y_paridad_de_escena(self):
        resultados = []
        for dibujar in (dg.dibujar, dg.dibujar_directo):
            escena, _, valores, cajas = self.dibujar(dibujar, self.estado)
            self.assertCountEqual([it.toPlainText() for it in valores], ["1,20 s", "3", "12,5", "3", "7"])
            self.assertEqual(len(cajas), 5)
            self.assertEqual(len({r.height() for r in cajas}), 2)
            for it in valores:
                self.assertEqual(it.font().bold(), it.toPlainText() != "7")
                self.assertTrue(it.font().fixedPitch())
            for i, r in enumerate(cajas):
                self.assertFalse(any(r.intersects(otra) for otra in cajas[:i]))
            resultados.append((cajas, [it.sceneBoundingRect() for it in valores]))
        self.assertEqual(*resultados)
        escena, _, valores, cajas = self.dibujar(dg.dibujar, {})
        self.assertEqual((valores, cajas), ([], []))

    def test_S102_ancla_en_primera_aparicion_y_comentarios(self):
        t = self.modelo["transitions"][0]
        t.update(orient="derecha", comment="Comentario propio")
        # Fuerza un comentario de etapa a la altura de las cápsulas.
        etapa = next(s for s in self.modelo["steps"] if s["id"] == "C")
        etapa.update(y=92, x=17, comment="Comentario vecino")
        estado = {**self.estado, "temporal": {}}
        escena, textos, valores, cajas = self.dibujar(dg.dibujar, estado)
        origen, _ = dg._origen_receptividad(t, t["x"] + dg.SX, t["y"])
        formula, = [it for it in textos if it.toPlainText().count("CT") == 2]
        x = formula.sceneBoundingRect().left()
        self.assertGreater(x, origen, "el comentario de etapa desplaza también la receptividad")
        indice = next(i for i, sg in enumerate(t["cond"]) if sg["t"] == "CT")
        texto = min((it for it in valores if it.toPlainText() == "3"), key=lambda it: it.y())
        esperado = x + dg._Pintor.limites(t["cond"], 14)[indice]
        self.assertAlmostEqual(texto.sceneBoundingRect().left(), esperado, delta=0.1)
        comentarios = [it.sceneBoundingRect() for it in textos if it.toPlainText().startswith("“")]
        self.assertEqual(len(comentarios), 2)
        self.assertFalse(any(com.intersects(caja) for com in comentarios for caja in cajas))

    @unittest.skipUnless(QJSEngine is not None, "requiere QtQml")
    def test_S103_valores_y_cajas_en_svg(self):
        from test_dibujo_vista import MOCK_DOM

        fuente = (ROOT / "tools" / "dibujo.js").read_text(encoding="utf-8")
        motor = QJSEngine()
        fuente = fuente.replace("{x, y, ...attrs}", "Object.assign({x, y}, attrs)")
        datos = json.dumps([self.modelo, self.estado], ensure_ascii=True)
        expresion = """
            const svg = new MockEl("svg");
            drawDiagram(svg, modelo, estado);
            function valores(n) {
              if (n.tag === "g" && (n.attrs.class || "").includes("value-state")) {
                const {x, y, width, height} = n.children[0].attrs;
                return [[n.children[1].textContent, x, y, width, height]];
              }
              return [].concat(...n.children.map(valores));
            }
            JSON.stringify(valores(svg));
        """
        resultado = motor.evaluate(MOCK_DOM + fuente + f"\nconst [modelo, estado] = {datos};\n" + expresion)
        self.assertFalse(resultado.isError(), resultado.toString())
        cajas = json.loads(resultado.toString())
        self.assertEqual([c[0] for c in cajas], ["3", "12,5", "3", "7"])
        self.assertEqual(cajas[0][4], cajas[1][4])
        self.assertGreaterEqual(cajas[1][1], cajas[0][1] + cajas[0][3] + 4)
