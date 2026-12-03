"""Reutilización del dibujo de Play con la misma geometría."""
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock, skipUnless


@skipUnless(find_spec("PySide6"), "requiere PySide6")
class DibujoEnPlay(TestCase):
    def test_el_estado_activo_no_repite_la_colocacion(self):
        from escritorio import diagrama as dg
        from escritorio.escena.modelo_visual import construir
        from escritorio.escena.simulacion import PinturaSimulacion
        from escritorio.geometria import comentarios
        from tools.entorno_v2_e0 import FIXTURES, play, ventana

        with ventana() as w:
            self.assertTrue(w.abrir_ruta(FIXTURES / "referencia" / "linea_larga.grafnet"))
            play(w)
            with w.candado:
                modelo = w.v.model
                estado = w.v.state()
            estado = {**estado, "temporal": {}, "variableReadouts": {}}
            cache = comentarios.ComentariosSimulacion(dg._Pintor.ancho, dg.medida_comentario)
            pintura = PinturaSimulacion()
            primero = construir(modelo, estado, comentarios=cache, pintura=pintura)
            dibujado = cache.modelo_dibujado(modelo)
            with (mock.patch.object(comentarios, "_desplazamientos", wraps=comentarios._desplazamientos) as colocar,
                  mock.patch.object(dg, "_pintar_etapa", wraps=dg._pintar_etapa) as pintar_etapa):
                sid = next(e["id"] for e in modelo["steps"] if e["id"] not in estado["situation"])
                nuevo = construir(modelo, {**estado, "situation": [sid]}, comentarios=cache, pintura=pintura)
            colocar.assert_not_called()
            self.assertIs(cache.modelo_dibujado(modelo), dibujado)
            self.assertLess(pintar_etapa.call_count, len(modelo["steps"]))
            self.assertNotEqual(primero.objetos[("etapa", sid)], nuevo.objetos[("etapa", sid)])

    def _comparar_fotograma(self, w):
        from escritorio.escena.modelo_visual import construir

        with w.candado:
            modelo, estado = w.v.model, w.v.state()
        actual = w.diagrama.scene().modelo
        referencia = construir(
            modelo, estado, w.diagrama.seleccion_navegacion, dependencias=w.diagrama.dependencias
        )
        self.assertTrue(actual == referencia, "el fotograma de Play difiere del recorrido desde cero")
        return {k: v for k, v in actual.objetos.items() if k[0] == "comentario"}

    def _comprobar_proyecto(self, w, ruta):
        from tools.entorno_v2_e0 import SEGUNDO, bombear, paso, play

        self.assertTrue(w.abrir_ruta(ruta))
        play(w)
        original = self._comparar_fotograma(w)
        self.assertTrue(original)
        sid = next(s["id"] for s in w.edicion.M["steps"] if s.get("comment"))
        for _ in range(3):
            paso(w, us=SEGUNDO)
            bombear()
            self._comparar_fotograma(w)
        w.a_ejecutar.trigger()

        w.edicion.poner_comentario(sid, "Un comentario distinto que vuelve a reservar espacio junto a la etapa")
        play(w)
        editado = self._comparar_fotograma(w)
        self.assertNotEqual(original[("comentario", sid)], editado[("comentario", sid)])
        w.a_ejecutar.trigger()

        etapa = next(s for s in w.edicion._vista_sin_distribuir["steps"] if s["id"] == sid)
        w.edicion.ed.move(sid, etapa["x"] + 40, etapa["y"] + 20)
        w.edicion.cambia()
        play(w)
        movido = self._comparar_fotograma(w)
        self.assertNotEqual(editado[("comentario", sid)], movido[("comentario", sid)])
        paso(w, us=SEGUNDO)
        self._comparar_fotograma(w)
        w.a_ejecutar.trigger()

    def test_equivalencia_en_play_al_editar_el_comentario_y_mover_la_etapa(self):
        from tools.entorno_v2_e0 import FIXTURES, GEMMA, archivo_referencia, ventana

        with TemporaryDirectory() as temporal, ventana() as w:
            for ruta in (GEMMA, FIXTURES / "referencia" / "linea_larga.grafnet", archivo_referencia(Path(temporal))):
                with self.subTest(proyecto=ruta.stem):
                    self._comprobar_proyecto(w, ruta)
