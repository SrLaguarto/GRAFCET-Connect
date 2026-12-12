"""NRM7 · El forzado que nace gana en esa misma evolución (N-109, hoja 08 7.2 A)."""
import unittest

from grafcet.profile import SEMANTIC_OPTIONS
from helpers import M, S, session


def modelo_72() -> M:
    """Hoja 08 §7.2: p activa H (t) y haría avanzar G de A a B (u); B pone n := 1; H fuerza G = {C}."""
    g = M().partial("G").var("p").var("n", "internal", "int")
    g.step("Z", True).step("H").step("A", True, partial="G").step("B", partial="G").step("C", partial="G")
    g.trans("t", ["Z"], ["H"], "p").trans("u", ["A"], ["B"], "p", partial="G").stored("B", "n", "activation", "1")
    g.force("F", "H", "G", "explicit", ["C"])
    return g


def modelo_emisora_activa() -> M:
    """La emisora H ya está activa al arrancar: G arranca forzado a {C} y u no puede franquear."""
    g = M().partial("G").var("p").var("n", "internal", "int")
    g.step("H", True).step("A", True, partial="G").step("B", partial="G").step("C", partial="G")
    g.trans("u", ["A"], ["B"], "p", partial="G").stored("B", "n", "activation", "1")
    g.force("F", "H", "G", "explicit", ["C"])
    return g


def modelo_liberacion() -> M:
    """Como el de la hoja 08, con q para retirar H y r para que G evolucione desde C a A."""
    g = modelo_72().var("q").var("r")
    g.trans("v", ["H"], ["Z"], "q").trans("w", ["C"], ["A"], "r", partial="G")
    return g


def ejecutar(m: M, lectura: str | None, instantes: list[tuple[int, dict]]) -> tuple[set, int]:
    opciones = {"7.2": lectura} if lectura else None
    s = session(m.compile(opciones), batches=[(t, 0, v) for t, v in instantes], options=opciones)
    s.advance_to(instantes[-1][0])
    return set(s.z.situation), s.z.values["n"]


class ForzadoQueNaceGana(unittest.TestCase):
    def test_SNRM701_por_defecto_es_la_lectura_a(self):
        """REQ-JER-06: N-109 fija A como valor por defecto de 7.2."""
        self.assertEqual(SEMANTIC_OPTIONS["7.2"]["default"], "A")

    def test_SNRM702_hoja_08_gana_el_forzado_en_la_misma_evolucion(self):
        """REQ-JER-06: con A, G pasa a {C}; B nunca se activa y su acción n := 1 no se ejecuta."""
        self.assertEqual(ejecutar(modelo_72(), None, [(S, {"p": True})]), ({"H", "C"}, 0))
        self.assertEqual(ejecutar(modelo_72(), "A", [(S, {"p": True})]), ({"H", "C"}, 0))

    def test_SNRM703_emisora_ya_activa_sigue_igual(self):
        """REQ-JER-06: con la emisora activa de antes, G está en {C} y u no franquea (A y B coinciden)."""
        for lectura in ("A", "B"):
            with self.subTest(lectura=lectura):
                self.assertEqual(ejecutar(modelo_emisora_activa(), lectura, [(S, {"p": True})]), ({"H", "C"}, 0))

    def test_SNRM704_al_liberar_el_forzado_g_evoluciona(self):
        """REQ-JER-06: retirada la orden, G conserva {C} y vuelve a evolucionar con normalidad."""
        m = modelo_liberacion()
        opciones = {"7.2": "A"}
        s = session(m.compile(opciones), options=opciones,
                    batches=[(S, 0, {"p": True}), (2 * S, 0, {"p": False, "q": True}), (3 * S, 0, {"r": True})])
        s.advance_to(S)
        self.assertEqual(s.z.situation, {"H", "C"})
        s.advance_to(2 * S)
        self.assertEqual(s.z.situation, {"Z", "C"})
        s.advance_to(3 * S)
        self.assertEqual(s.z.situation, {"Z", "A"})

    def test_SNRM705_la_lectura_b_elegida_a_mano_reproduce_lo_antiguo(self):
        """REQ-JER-06: con B, G evoluciona (n := 1) y el forzado se aplica en la evolución siguiente."""
        self.assertEqual(ejecutar(modelo_72(), "B", [(S, {"p": True})]), ({"H", "C"}, 1))


if __name__ == "__main__":
    unittest.main()
