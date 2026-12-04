"""Pruebas unitarias (sin Qt) del emparejamiento de señales del simulador."""
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from conexion.configuracion import Configuracion
from conexion.emparejar import (
    coincidencias_exactas,
    detectar_ocupadas,
    libres_compatibles,
    normalizar_palabras,
    numeros_nombre,
    resumen_reuniones,
    son_parecidas,
    sugerir_reuniones,
    uniones_perdidas,
)
from conexion.filtro_directo import excluida
from conexion.reconciliar import reconciliar
from conexion.uniones import Union
from grafcet.builder import M
from servidor_directo_falso import senal


class EmparejarDirectoTest(unittest.TestCase):
    def test_normalizar_y_numeros(self):
        self.assertEqual(normalizar_palabras("Pusher 1 (Back Limit)"), ("pusher", "1", "back", "limit"))
        self.assertEqual(normalizar_palabras("Pusher 1 back"), ("pusher", "1", "back"))
        self.assertEqual(numeros_nombre("Pusher 1 (Back Limit)"), ("1",))
        self.assertTrue(son_parecidas("Pusher 1 back", "Pusher 1 (Back Limit)"))
        self.assertTrue(son_parecidas("Pusher 1 (Back Limit)", "Pusher 1 back"))
        self.assertFalse(son_parecidas("Pusher 1 back", "Pusher 2 (Back Limit)"))
        self.assertFalse(son_parecidas("Pusher 1", "Pusher 1 (2)"))
        self.assertFalse(son_parecidas("Pusher", "Pusher 1"))
        self.assertFalse(son_parecidas("---", "Pusher 1"))

    def test_resumen_exacto_uno_y_varios(self):
        self.assertEqual(
            resumen_reuniones([("A", "A")], por_nombre=True),
            "Se ha vuelto a unir 1 señal por su nombre: «A» → «A»",
        )
        self.assertEqual(
            resumen_reuniones([("A", "A"), ("B", "B")], por_nombre=True),
            "Se han vuelto a unir 2 señales por su nombre: «A» → «A», «B» → «B»",
        )

    def test_sugerencias_caso_real_y_siete_senales(self):
        m = (
            M()
            .var("p1b", "input")
            .var("p1f", "input")
            .var("p1", "output")
            .var("p2b", "input")
            .var("p2f", "input")
            .var("p2", "output")
            .var("c1", "output")
            .step("0", True)
        )
        config = Configuracion(host="localhost", puerto=7410, modo="directo", modelo=m.doc["id"])
        config.uniones = [
            Union("p1b", "old-1", "Pusher 1 back", "Bit", "input"),
            Union("p1f", "old-2", "Pusher 1 front", "Bit", "input"),
            Union("p1", "old-3", "Pusher 1", "Bit", "output"),
            Union("p2b", "old-4", "Pusher 2 back", "Bit", "input"),
            Union("p2f", "old-5", "Pusher 2 front", "Bit", "input"),
            Union("p2", "old-6", "Pusher 2", "Bit", "output"),
            Union("c1", "old-7", "Roller Conveyor 1", "Bit", "output"),
        ]
        catalogo = [
            senal("new-1", "Pusher 1 (Back Limit)", papel="Input"),
            senal("new-2", "Pusher 1 (Front Limit)", papel="Input"),
            senal("new-3", "Pusher 1 (Push)", papel="Output"),
            senal("new-4", "Pusher 2 (Back Limit)", papel="Input"),
            senal("new-5", "Pusher 2 (Front Limit)", papel="Input"),
            senal("new-6", "Pusher 2 (Push)", papel="Output"),
            senal("new-7", "Roller Conveyor 1 (Forward)", papel="Output"),
            senal("sys-1", "Simulador I/O (Running)", papel="Output", direccion=496),
        ]
        sugerencias = sugerir_reuniones(config, m.doc, catalogo, excluir=excluida)
        emparejadas = {s.union.variable: s.senal["name"] for s in sugerencias}
        self.assertEqual(
            emparejadas,
            {
                "p1b": "Pusher 1 (Back Limit)",
                "p1f": "Pusher 1 (Front Limit)",
                "p1": "Pusher 1 (Push)",
                "p2b": "Pusher 2 (Back Limit)",
                "p2f": "Pusher 2 (Front Limit)",
                "p2": "Pusher 2 (Push)",
                "c1": "Roller Conveyor 1 (Forward)",
            },
        )
        self.assertEqual(len(uniones_perdidas(config, m.doc, catalogo)), 7)

    def test_ambiguedades_no_sugieren(self):
        m = M().var("a", "input").var("b", "input").step("0", True)
        config = Configuracion(host="localhost", puerto=7410, modo="directo", modelo=m.doc["id"])
        config.uniones = [Union("a", "old-a", "Pusher 1", "Bit", "input")]
        # Una perdida con dos candidatas.
        catalogo_dos = [
            senal("n1", "Pusher 1 (Back Limit)", papel="Input"),
            senal("n2", "Pusher 1 (Front Limit)", papel="Input"),
        ]
        self.assertEqual(sugerir_reuniones(config, m.doc, catalogo_dos), [])
        self.assertEqual([s["id"] for s in libres_compatibles(config.uniones[0], config, catalogo_dos)], ["n1", "n2"])

        # Una nueva que sirve a dos perdidas.
        config.uniones.append(Union("b", "old-b", "Pusher 1 back", "Bit", "input"))
        catalogo_una = [senal("n1", "Pusher 1 (Back Limit)", papel="Input")]
        self.assertEqual(sugerir_reuniones(config, m.doc, catalogo_una), [])

        # Distinto tipo o distinto papel.
        config.uniones = [Union("a", "old-a", "Pusher 1 back", "Bit", "input")]
        self.assertEqual(
            sugerir_reuniones(
                config,
                m.doc,
                [
                    senal("n1", "Pusher 1 (Back Limit)", tipo="Int", papel="Input"),
                    senal("n2", "Pusher 1 (Back Limit)", tipo="Bit", papel="Output"),
                ],
            ),
            [],
        )

    def test_reconciliar_exactas_y_detectar_ocupadas(self):
        m = M().var("v_old", "input").var("v_dup", "input").step("0", True)
        m.doc["variables"][0]["name"] = "Pusher 1 back"
        m.doc["variables"][1]["name"] = "Pusher 1 Back Limit"
        config = Configuracion(host="localhost", puerto=7410, modo="directo", modelo=m.doc["id"])
        config.uniones = [
            Union("v_old", "old-1", "Pusher 1 back", "Bit", "input"),
            Union("v_dup", "new-1", "Pusher 1 (Back Limit)", "Bit", "input"),
        ]
        catalogo = [senal("new-1", "Pusher 1 back", papel="Input")]
        avisos = reconciliar(config, m.doc, catalogo)
        self.assertIn("no encontrada", avisos[0])
        self.assertEqual(config.uniones[0].id, "old-1")
        self.assertEqual(config.uniones[1].nombre, "Pusher 1 back")
        conflictos = detectar_ocupadas(config, m.doc, catalogo)
        self.assertEqual(len(conflictos), 1)
        self.assertEqual(conflictos[0].variable["name"], "Pusher 1 back")
        self.assertEqual(conflictos[0].variable_ocupante["name"], "Pusher 1 Back Limit")

    def test_coincidencias_exactas_y_reconciliar_resumen(self):
        m = M().var("v1", "input").var("v2", "output").step("0", True)
        m.doc["variables"][0]["name"] = "Pusher 1 back"
        m.doc["variables"][1]["name"] = "Pusher 1"
        config = Configuracion(host="localhost", puerto=7410, modo="directo", modelo=m.doc["id"])
        config.uniones = [
            Union("v1", "o1", "Pusher 1 back", "Bit", "input"),
            Union("v2", "o2", "Pusher 1", "Bit", "output"),
        ]
        catalogo = [senal("n1", "Pusher 1 back", papel="Input"), senal("n2", "Pusher 1", papel="Output")]
        self.assertEqual(len(coincidencias_exactas(config, m.doc, catalogo)), 2)
        avisos = reconciliar(config, m.doc, catalogo)
        self.assertEqual(
            avisos,
            [
                "Se han vuelto a unir 2 señales por su nombre: "
                "«Pusher 1 back» → «Pusher 1 back», «Pusher 1» → «Pusher 1»"
            ],
        )


if __name__ == "__main__":
    unittest.main()
