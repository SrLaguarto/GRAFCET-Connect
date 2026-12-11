"""TMP1: las unidades de duración se leen con cualquier combinación de caja."""
import unittest

from grafcet.diagnostics import DiagnosticError
from grafcet.expressions import ParseError, parse, render
from grafcet.notation import a_nucleo, a_usuario
from grafcet.timeutil import format_duration, parse_duration

from helpers import M, records, session

try:
    from PySide6 import QtCore  # noqa: F401
except ImportError:
    QT = False
else:
    QT = True
    from escritorio.bloques import arbol_a_texto, normalizar_duracion, texto_a_arbol
    from escritorio.edicion.acciones import _Acciones
    from escritorio.edicion.variables import _Variables
    from escritorio.textos import duracion


CASOS = (
    ("5S", "5s", "s", 5_000_000),
    ("5 S", "5 s", "s", 5_000_000),
    ("500MS", "500ms", "ms", 500_000),
    ("1,5S", "1,5s", "s", 1_500_000),
    ("2Us", "2us", "us", 2),
    ("3µS", "3µs", "µs", 3),
    ("4ΜS", "4μs", "μs", 4),
    ("5Ms", "5ms", "ms", 5_000),
    ("6mS", "6ms", "ms", 6_000),
)


class DuracionesTests(unittest.TestCase):
    def test_STMP101_lectura_y_formato(self):
        """REQ-TMP-01: las unidades se leen y se escriben en su escala original."""
        for texto, esperado, unidad, micros in CASOS:
            with self.subTest(texto=texto):
                locale = "es-ES" if "," in texto else "canonical"
                self.assertEqual(parse_duration(texto, locale), micros)
                formateado = format_duration(micros, unidad[:-1] + "S", locale)
                self.assertEqual(formateado.replace(" ", ""), esperado.replace(" ", ""))
                self.assertEqual(parse_duration(formateado, locale), micros)

    def test_STMP102_receptividad_y_vencimiento(self):
        """REQ-TMP-02, REQ-DAT-08: el texto guardado conserva el instante de franqueamiento."""
        for texto in ("5S/X1", "5 S/X1", "5s/X1"):
            with self.subTest(texto=texto):
                nucleo = a_nucleo(texto, ("E1", "E2"))
                self.assertEqual(nucleo, "delay(5 s, active(E1), 0 s)")
                self.assertEqual(a_usuario("delay(5 S, active(E1), 0S)"), "5s/X1")
                modelo = M().step("E1", True).step("E2").trans("t", ["E1"], ["E2"], nucleo)
                modelo.doc["expressions"][0]["text"] = "delay(5S, active(E1), 0S)"
                simulacion = session(modelo.compile())
                simulacion.advance_to(4_999_999)
                self.assertEqual(simulacion.z.situation, {"E1"})
                simulacion.advance_to(5_000_000)
                self.assertEqual(simulacion.z.situation, {"E2"})
                self.assertEqual(records(simulacion, "evolucion")[0]["timeUs"], "5000000")

    def test_STMP103_expresiones_y_nombres(self):
        """REQ-EXP-01, REQ-DAT-08: se normaliza el literal y se conservan los nombres citados."""
        def resolver(clase, nombre):
            return nombre

        comparacion = "elapsed(E1) > 5S"
        significado = parse(comparacion, resolver)
        self.assertEqual(a_nucleo(comparacion), "elapsed(E1) > 5s")
        self.assertEqual(a_usuario(comparacion), "elapsed(E1) > 5s")
        self.assertEqual(parse(render(significado, str), resolver), significado)
        self.assertEqual(a_nucleo("1,5S/X1/500MS", ("E1",)), "delay(1.5 s, active(E1), 500 ms)")
        for nombre in ("`5 S`", "`5S/p`", "`delay(5S, p, 0S)`", "2S3", "MSaux"):
            with self.subTest(nombre=nombre):
                self.assertEqual(a_nucleo(nombre), nombre)
                self.assertEqual(a_usuario(nombre), nombre)
        self.assertEqual(parse("`5 S`", resolver)["reference"], "5 S")

    def test_STMP104_rechazos(self):
        """REQ-TMP-01: los errores de unidad, precisión, signo y rango se conservan."""
        for texto in ("5M", "5MIN", "5SS", "5ſ", "0.1US", "-1S", "9223372036854775808US", "1,5S"):
            with self.subTest(texto=texto), self.assertRaises(DiagnosticError):
                parse_duration(texto)
        for texto in ("5Ms_aux", "5S.foo", "delay(5S, p, 0S"):
            with self.subTest(texto=texto), self.assertRaises(ParseError):
                parse(a_nucleo(texto), lambda clase, nombre: nombre)


@unittest.skipUnless(QT, "PySide6 no instalado")
class DuracionesEscritorioTests(unittest.TestCase):
    def test_STMP105_campos_y_accion_limitada(self):
        """REQ-TMP-01, REQ-TMP-02: el límite de una acción usa el mismo tiempo que el campo."""
        for texto, esperado, _, micros in CASOS:
            with self.subTest(texto=texto):
                self.assertEqual(normalizar_duracion(texto), esperado.replace(" ", ""))
                self.assertEqual(duracion(texto), duracion(esperado))
                self.assertEqual(_Acciones._limite_us(texto), micros)
                self.assertIn("duración", _Variables.motivo_nombre(texto))
        limite = _Acciones._limite_us("500MS")
        modelo = M().var("y", "output").step("E1", True).cont("E1", "y", limit_us=limite)
        simulacion = session(modelo.compile())
        simulacion.advance_to(499_999)
        self.assertTrue(simulacion.z.outputs["y"])
        simulacion.advance_to(500_000)
        self.assertFalse(simulacion.z.outputs["y"])
        self.assertIsNone(normalizar_duracion("5M"))
        self.assertIsNone(_Variables.motivo_nombre("2S3"))

    def test_STMP106_ida_y_vuelta_en_bloques(self):
        """REQ-EDT-02, REQ-DAT-08: al reconstruir la fórmula se conserva su significado."""
        arbol = texto_a_arbol("5 S/X1/500MS", {}, ["X1"])
        texto = arbol_a_texto(arbol)
        self.assertEqual(texto, "5s/X1/500ms")
        self.assertEqual(texto_a_arbol(texto, {}, ["X1"]), arbol)
