"""Regresiones de las decisiones N-95 y N-99 del 11-dic-2026."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from escritorio.proyecto_archivo import abrir_grafnet, guardar_grafnet
from escritorio.sello import CLAVE
from grafcet.declaration import coverage_declaration
from grafcet.model import validate_model
from grafcet.persistence import add_document, new_project
from helpers import M, S, records, session


def contador_temporizado():
    m = M().var("marcha").var("C", "internal", "int")
    m.step("E1", True).step("E2").step("E3").step("E4")
    m.trans("inicio", ["E1"], ["E2"], "marcha")
    m.trans("vence", ["E2"], ["E3"], "delay(4 s, active(E2), 0 s)")
    m.stored("E3", "C", "activation", "C + 1")
    m.trans("repite", ["E3"], ["E2"], "C < 3").trans("fin", ["E3"], ["E4"], "C >= 3")
    return m


def reentrada_por_pulso():
    m = M().var("p").step("X2", True).step("X3")
    return m.trans("sale", ["X2"], ["X3"], "rise(p)").trans("vuelve", ["X3"], ["X2"], "true")


def simular_contador(cm, *lotes):
    return session(cm, batches=[(0, 0, {"marcha": True}), *lotes], budget=20)


class NormaNrm1(unittest.TestCase):
    def test_SNRM101_contador_en_tres_vencimientos(self):
        """REQ-TMP-02, REQ-SEM-06: el contador incrementa una vez por cada intervalo de 4 s."""
        s = simular_contador(contador_temporizado().compile())
        for instante, etapa, cuenta in [(3_900_000, "E2", 0), (4 * S, "E2", 1), (8 * S, "E2", 2), (12 * S, "E4", 3)]:
            with self.subTest(instante=instante):
                s.advance_to(instante)
                self.assertEqual((s.z.situation, s.z.values["C"]), ({etapa}, cuenta))
        self.assertFalse(s.diagnostics)

    def test_SNRM102_vencimiento_con_reentrada_periodica(self):
        """REQ-TMP-02, REQ-SEM-07: cada vencimiento causa una única vuelta por X3."""
        for base in ("active(X2)", "active(X2) AND a"):
            with self.subTest(base=base):
                m = M().var("a").step("X2", True).step("X3")
                m.trans("sale", ["X2"], ["X3"], f"delay(2 s, {base}, 0 s)")
                m.trans("vuelve", ["X3"], ["X2"], "true")
                s = session(m.compile(), init={"a": True}, budget=10)
                s.advance_to(7 * S)
                salida = [int(e["timeUs"]) for e in records(s, "evolucion") if e["cleared"] == ["sale"]]
                self.assertEqual(salida, [2 * S, 4 * S, 6 * S])
                self.assertEqual(s.z.situation, {"X2"})
                self.assertFalse(s.diagnostics)

    def test_SNRM103_accion_limitada_reinicia_su_intervalo(self):
        """REQ-TMP-02, REQ-ACT-01: una acción ya vencida vuelve a estar activa durante su límite."""
        m = reentrada_por_pulso().var("y", "output").cont("X2", "y", limit_us=2 * S)
        s = session(m.compile(), batches=[(3 * S, 0, {"p": True})])
        for instante, activa in [(0, True), (2 * S, False), (3 * S, True), (5 * S - 1, True), (5 * S, False)]:
            with self.subTest(instante=instante):
                s.advance_to(instante)
                self.assertEqual(s.z.outputs["y"], activa)

    def test_SNRM104_reinicia_base_compuesta_con_etapa(self):
        """REQ-TMP-02: el retardo 5s/(X2·a) vuelve a contar al reentrar X2 y 5s/a vence a su hora."""
        m = reentrada_por_pulso().var("a").var("y", "output").var("z", "output").step("Observa", True)
        m.cont("Observa", "y", "delay(5 s, active(X2) AND a, 0 s)")
        m.cont("Observa", "z", "delay(5 s, a, 0 s)")
        s = session(m.compile(), init={"a": True}, batches=[(2 * S, 0, {"p": True})])
        for instante, valores in [(5 * S - 1, (False, False)), (5 * S, (False, True)), (7 * S, (True, True))]:
            with self.subTest(instante=instante):
                s.advance_to(instante)
                self.assertEqual((s.z.outputs["y"], s.z.outputs["z"]), valores)

    def test_SNRM105_una_entrada_no_cuenta_y_ambas_salidas_cuentan(self):
        """REQ-EVT-03, REQ-ACT-02: la acción por ↑p depende de que su etapa esté activa antes del pulso."""
        for caso, portadora, final, cuenta in [
            ("salida directa", "A", {"B"}, 1),
            ("salida indirecta", "X5", {"B", "Fin"}, 1),
            ("entrada", "B", {"B"}, 0),
        ]:
            with self.subTest(caso=caso):
                m = M().var("p").var("C", "internal", "int").step("A", True).step("B")
                m.trans("pulso", ["A"], ["B"], "rise(p)")
                if caso == "salida indirecta":
                    m.step("X5", True).step("Fin").trans("sale", ["X5"], ["Fin"], "active(B)")
                m.stored(portadora, "C", "event", "C + 1", event="rise(p)")
                s = session(m.compile(), batches=[(S, 0, {"p": True})])
                s.advance_to(S)
                self.assertEqual((s.z.situation, s.z.values["C"]), (final, cuenta))
                self.assertEqual(len(records(s, "evolucion")), 2 if caso == "salida indirecta" else 1)

    def test_SNRM106_ida_y_vuelta_grafnet_y_perfil(self):
        """REQ-DAT-01, REQ-TMP-02, REQ-EVT-03: el grafnet conserva modelo, recorrido y lecturas efectivas."""
        m = contador_temporizado().var("p").var("pulsos", "internal", "int")
        m.step("Pulso", True).step("FinPulso").trans("sale", ["Pulso"], ["FinPulso"], "rise(p)")
        m.stored("Pulso", "pulsos", "event", "pulsos + 1", event="rise(p)")
        proyecto = new_project("nrm1", "NRM1")
        add_document(proyecto, m.doc)
        with TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "nrm1.grafnet"
            guardar_grafnet(ruta, proyecto, CLAVE).cerrar()
            abierto = abrir_grafnet(ruta, CLAVE)
            self.addCleanup(abierto.cerrar)
            modelo, = abierto.proyecto.models()
            self.assertEqual(modelo, m.doc)
        pulso = (S, 0, {"p": True})
        antes = simular_contador(m.compile(), pulso)
        cargado = validate_model(modelo).model
        self.assertIsNotNone(cargado)
        despues = simular_contador(cargado, pulso)
        for s in (antes, despues):
            s.advance_to(12 * S)
            self.assertEqual((s.z.values["C"], s.z.values["pulsos"]), (3, 1))
            self.assertEqual(s.trace.header["semanticProfile"]["options"]["5.2"], "A")
        self.assertEqual(despues.trace.records, antes.trace.records)
        perfil = coverage_declaration()
        self.assertEqual(perfil["selectableReadings"]["5.2"]["default"], "A")
        self.assertEqual(perfil["selectableReadings"]["5.3"]["default"], "A")
        capacidades = {c["id"]: c for c in perfil["capabilities"]}
        for clave in ("temporal.reentrada-virtual", "temporal.base-compuesta"):
            self.assertIn("N-95", capacidades[clave]["reason"])
            self.assertIn("reinicia", capacidades[clave]["description"])
        self.assertIn("N-99", capacidades["eventos.recorrido"]["reason"])

    def test_SNRM107_desconexion_por_actividad_reinicia(self):
        """REQ-TMP-02: tras reentrar, una salida real cuenta desde su propia desactivación."""
        m = reentrada_por_pulso().var("fin").var("y", "output").step("Fin").step("Observa", True)
        m.trans("para", ["X2"], ["Fin"], "fin")
        m.cont("Observa", "y", "delay(0 s, active(X2), 4 s)")
        s = session(m.compile(), batches=[(S, 0, {"p": True}), (3 * S, 0, {"fin": True})], options={"4.2": "B"})
        s.advance_to(S)
        estado, = s.z.temporal.values()
        self.assertEqual((estado.phase, estado.start), ("on", S))
        for instante, activa in [(3 * S, True), (5 * S, True), (7 * S, False)]:
            with self.subTest(instante=instante):
                s.advance_to(instante)
                self.assertEqual(s.z.outputs["y"], activa)

    def test_SNRM108_base_compuesta_que_queda_falsa_con_desconexion(self):
        """REQ-TMP-02: si a cae y X2 reentra, la desconexión empieza al cierre del instante."""
        m = reentrada_por_pulso().var("a").var("y", "output").step("Observa", True)
        m.cont("Observa", "y", "delay(1 s, active(X2) AND a, 3 s)")
        s = session(m.compile(), init={"a": True}, batches=[(2 * S, 0, {"p": True, "a": False})])
        for instante, activa in [(S, True), (2 * S, True), (5 * S - 1, True), (5 * S, False)]:
            with self.subTest(instante=instante):
                s.advance_to(instante)
                self.assertEqual(s.z.outputs["y"], activa)
