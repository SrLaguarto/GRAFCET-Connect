"""Regresión de N2-C4d en el encuadre al entrar en simulación."""

from importlib.util import find_spec
from unittest import TestCase, mock, skipUnless


@skipUnless(find_spec("PySide6"), "requiere PySide6")
class EncuadreSimulacionTest(TestCase):
    def test_SN2C4D01_play_encuadra_fuera_del_candado(self):
        """REQ-SIM-01: con la guarda activa se encuadra tras copiar la situación de Play."""
        from tools.choque_escena import reiniciar
        from tools.entorno_v2_e0 import GEMMA, bombear, ventana

        with mock.patch.dict("os.environ", {"GRAFCONNECT_COMPROBAR_HILOS": "1"}), ventana() as w:
            reiniciar(w, GEMMA)
            w.diagrama._al_origen()
            encuadres = []

            def anotar_encuadre(*, activas, permitir_activas):
                encuadres.append((activas, permitir_activas, w.candado.cogido_por_este_hilo()))

            with w.candado.hilo_de_control(), mock.patch.object(
                w.diagrama, "asegurar_encuadre_simulacion", side_effect=anotar_encuadre
            ):
                w._ejecutar(True)
                w.rt.stop()
                with w.candado:
                    activas = w.v.state()["situation"]
                self.assertTrue(activas)
                self.assertEqual(encuadres, [(activas, True, False)])

                bombear()
                self.assertEqual(encuadres, [(activas, True, False), (activas, True, False)])
