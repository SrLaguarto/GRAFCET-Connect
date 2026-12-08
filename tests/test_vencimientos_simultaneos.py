"""Vencimientos simultáneos procesados juntos en un solo instante (P-IMP-216, decisión del 8-dic-2026)."""
import time
import unittest

from helpers import M, S, records, session


def temporizadores(m, nombres, partial_de=None, ret="2 s"):
    """Por cada nombre X: X0 (inicial) → X1 con delay(ret, active(X0))."""
    for x in nombres:
        p = (partial_de or {}).get(x, "g")
        m.step(f"{x}0", True, partial=p).step(f"{x}1", partial=p)
        m.trans(f"t{x}", [f"{x}0"], [f"{x}1"], f"delay({ret}, active({x}0), 0 s)", partial=p)
    return m


def independientes(n):
    m = M()
    for i in range(n):
        m.partial(f"P{i}")
    temporizadores(m, [f"A{i}" for i in range(n)], {f"A{i}": f"P{i}" for i in range(n)})
    return m.compile()


def ramas_paralelas(n):
    """n ramas en paralelo de un mismo parcial que convergen en Z: todas vencen a la vez."""
    m = M()
    temporizadores(m, [f"X{i}" for i in range(n)])
    m.step("Z")
    m.trans("conv", [f"X{i}1" for i in range(n)], ["Z"], "true")
    return m.compile()


class VencimientosSimultaneos(unittest.TestCase):
    def test_SVSIM14_quince_transiciones_desde_etapa_inicial_en_un_instante(self):
        """REQ-TMP-02, REQ-TMP-03: X0 inicial y 15 transiciones 1s/X0 → las 15 activas a 1 000 000 µs en < 1 s."""
        m = M().step("X0", True)
        for i in range(1, 16):
            m.step(f"X{i}")
            m.trans(f"t{i}", ["X0"], [f"X{i}"], "delay(1 s, active(X0), 0 s)")
        s = session(m.compile())
        t0 = time.perf_counter()
        s.advance_to(1_000_000)
        elapsed = time.perf_counter() - t0
        self.assertEqual(s.status, "pausada-estable")
        self.assertEqual(s.diagnostics, [])
        self.assertEqual(s.z.time, 1_000_000)
        self.assertNotIn("X0", s.z.situation)
        self.assertEqual(s.z.situation, {f"X{i}" for i in range(1, 16)})
        self.assertLess(elapsed, 1.0)

    def test_SVSIM03_vencimientos_antes_dependientes_del_orden_se_aplican_juntos(self):
        """REQ-TMP-02, REQ-TMP-03: vencimientos simultáneos que antes bloqueaban por orden ahora se aplican juntos."""
        m1 = M().step("A", True).step("B").step("C")
        m1.trans("t1", ["A"], ["B"], "delay(2 s, active(A), 0 s)")
        m1.trans("t2", ["A"], ["C"], "delay(2 s, active(A) AND true, 0 s)")
        s1 = session(m1.compile())
        s1.run()
        self.assertEqual(s1.status, "finalizada")
        self.assertEqual(s1.diagnostics, [])
        self.assertEqual(s1.z.situation, {"B", "C"})

        m2 = M().step("A", True).step("B").step("C", True).step("D")
        m2.trans("t", ["A"], ["B"], "delay(2 s, active(A), 0 s)")
        m2.trans("u", ["C"], ["D"], "delay(2 s, active(C), 0 s) AND active(A)")
        s2 = session(m2.compile())
        s2.run()
        self.assertEqual(s2.status, "finalizada")
        self.assertEqual(s2.diagnostics, [])
        self.assertEqual(s2.z.situation, {"B", "D"})

        m3 = M().partial("Q").var("v", "internal")
        temporizadores(m3, ["A"])
        m3.stored("A1", "v", "activation", "true")
        m3.step("B0", True, partial="Q").step("B1", partial="Q")
        m3.trans("tB", ["B0"], ["B1"], "delay(2 s, active(B0), 0 s) AND NOT v", partial="Q")
        s3 = session(m3.compile())
        s3.run()
        self.assertEqual(s3.status, "finalizada")
        self.assertEqual(s3.diagnostics, [])
        self.assertEqual(s3.z.situation, {"A1", "B1"})

    def test_SVSIM04_conflicto_de_escritura_en_vencimientos_juntos_sigue_diagnosticando(self):
        """REQ-TMP-02, REQ-ACT-03: dos vencimientos simultáneos con conflicto de escritura dan el fallo real."""
        m = M().partial("Q").var("v", "internal", "int")
        temporizadores(m, ["A"])
        temporizadores(m, ["B"], {"B": "Q"})
        m.stored("A1", "v", "activation", "1").stored("B1", "v", "activation", "2")
        s = session(m.compile())
        s.run()
        self.assertEqual(s.status, "error")
        self.assertEqual(s.diagnostics[-1].code, "D-ESCRITURA-CONFLICTO")
        self.assertNotEqual(s.diagnostics[-1].evidence.get("capacidad"), "temporal.coincidencias")

    def test_SVSIM05_parciales_independientes_pasan_juntos(self):
        """REQ-TMP-02, REQ-TMP-03: 6 y 8 vencimientos en parciales independientes siguen funcionando juntos."""
        for n in (6, 8):
            with self.subTest(n=n):
                s = session(independientes(n))
                s.run()
                self.assertEqual(s.status, "finalizada")
                self.assertEqual(s.diagnostics, [])
                self.assertEqual(s.z.situation, {f"A{i}1" for i in range(n)})

    def test_SVSIM06_ramas_paralelas_convergen(self):
        """REQ-TMP-02, REQ-TMP-03: ramas paralelas de un mismo parcial vencen juntas y convergen."""
        s = session(ramas_paralelas(6))
        s.run()
        self.assertEqual(s.status, "finalizada")
        self.assertEqual(s.diagnostics, [])
        self.assertEqual(s.z.situation, {"Z"})

    def test_SVSIM15_coincidencia_lote_y_vencimiento_se_mantiene(self):
        """REQ-TMP-03: un vencimiento que coincide con un lote conserva 4.1 A y 4.3 A (y sus opciones detener)."""
        m41 = M().var("p").step("A", True).step("B").trans("t", ["A"], ["B"], "delay(2 s, p, 0 s)")
        cm41 = m41.compile()
        s = session(cm41, init={"p": True}, batches=[(2 * S, 0, {"p": False})])
        s.run()
        self.assertEqual((s.status, s.z.situation), ("finalizada", {"B"}))
        at2 = [r["stimulus"] for r in records(s, "contexto") if r["timeUs"] == str(2 * S)]
        self.assertEqual(at2, ["vencimiento", "lote"])

        s_det = session(cm41, init={"p": True}, batches=[(2 * S, 0, {"p": False})], options={"4.1": "detener"})
        s_det.run()
        self.assertEqual(s_det.status, "error")
        self.assertEqual(s_det.diagnostics[-1].evidence.get("capacidad"), "temporal.coincidencias")

        m43 = M().var("q").step("A", True).step("B").step("C", True).step("D")
        m43.trans("t", ["A"], ["B"], "delay(2 s, active(A), 0 s)").trans("u", ["C"], ["D"], "q")
        cm43 = m43.compile()
        s = session(cm43, batches=[(2 * S, 0, {"q": True})])
        s.run()
        self.assertEqual((s.status, s.z.situation), ("finalizada", {"B", "D"}))
        at2 = [r["stimulus"] for r in records(s, "contexto") if r["timeUs"] == str(2 * S)]
        self.assertEqual(at2, ["lote"])

        s_det = session(cm43, batches=[(2 * S, 0, {"q": True})], options={"4.3": "detener"})
        s_det.run()
        self.assertEqual(s_det.status, "error")
        self.assertEqual(s_det.diagnostics[-1].evidence.get("capacidad"), "temporal.coincidencias")

    def test_SVSIM13_otros_diagnosticos_no_se_tocan(self):
        """REQ-TMP-02: vencimientos_en_palabras traduce lote–vencimiento e ignora otros (incluido el antiguo)."""
        from escritorio.mensajes import vencimientos_en_palabras
        from grafcet.view import display_names

        self.assertIsNone(vencimientos_en_palabras({"code": "D-SEM-PENDIENTE", "message": "otra cosa"}, {}, {}))
        self.assertIsNone(
            vencimientos_en_palabras(
                {
                    "code": "D-SEM-PENDIENTE",
                    "message": "vencimientos simultáneos cuyo resultado depende del orden (e2, e1 frente a e1, e2)",
                },
                {},
                {},
            )
        )
        m = M().var("a").step("E0", True).step("E1").trans("t1", ["E0"], ["E1"], "delay(2 s, a, 0 s)")
        eid = m.doc["transitions"][0]["conditionRef"]
        d = {
            "code": "D-SEM-PENDIENTE",
            "message": (
                f"lote manual y vencimientos [{eid!r}] en el mismo instante 2000000 µs: "
                "no se fija orden de cola"
            ),
        }
        llano = vencimientos_en_palabras(d, m.doc, display_names(m.doc))
        self.assertIsNotNone(llano)
        assert llano is not None
        self.assertIn("la transición t1 (tras X0)", llano[0])


if __name__ == "__main__":
    unittest.main()
