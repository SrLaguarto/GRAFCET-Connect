"""Pruebas de equivalencia exacta y no regresión para la tanda C4 (apertura perezosa E/S y tabla de simulación)."""
from __future__ import annotations

import gc
import json
import os
from pathlib import Path
import sys
import time
import unittest
import weakref

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
os.environ.setdefault("GRAFCONNECT_SIN_SIMULADOR_REAL", "1")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))
if str(RAIZ / "tests") not in sys.path:
    sys.path.insert(0, str(RAIZ / "tests"))

from PySide6.QtGui import QFont, QFontMetrics
from PySide6.QtWidgets import QApplication
from conexion.uniones import Union
from escritorio import paneles
from escritorio.directa_marco import TerminalDirecto
from escritorio.entradas_salidas import NIVEL_ACTIVO, PanelES
from grafcet.builder import M
from servidor_directo_falso import ServidorDirecto, senal
from tools.entorno_v2_e0 import bombear, paso, play, ventana

EXAMEN = RAIZ / "artifacts" / "escena_examen" / "Examen grande (escalonado).grafnet"
GUION = RAIZ / "artifacts" / "v2_cierre" / "rendimiento_E37" / "banco_examen" / "rendimiento.json"


def _partir_nombre_referencia(nombre: str, fm: QFontMetrics, ancho: int, sufijo: str = "") -> list[str]:
    ancho = max(ancho, 2 * fm.horizontalAdvance("W"))
    piezas = [p for pieza in paneles._trozos(nombre) for p in paneles._subdividir(pieza, fm, ancho)] or [""]
    piezas[-1] += sufijo
    return [linea.rstrip() for linea in paneles._empaquetar(piezas, fm, ancho)]


def _buscar_ancho_referencia(delegado: paneles.DelegadoNombres, lineas: int, fm: QFontMetrics,
                             nombres: tuple[str, ...]) -> int:
    margen = delegado._margen()

    def cabe(w: int) -> bool:
        return all(len(_partir_nombre_referencia(n, fm, w - margen)) <= lineas for n in nombres)

    bajo, alto = 40, 420
    if not cabe(alto):
        return alto
    while alto - bajo > 1:
        medio = (bajo + alto) // 2
        if cabe(medio):
            alto = medio
        else:
            bajo = medio
    return alto


def _foto_tabla(w) -> tuple:
    t = w.t_vars
    anchos = tuple(t.columnWidth(c) for c in range(t.columnCount()))
    altos = tuple(t.rowHeight(r) for r in range(t.rowCount()))
    txt0 = tuple(w._del_vars[0].texto_visible(t, r, 0) for r in range(t.rowCount()))
    txt3 = tuple(w._del_vars[1].texto_visible(t, r, 3) for r in range(t.rowCount()))
    tt = w.t_temp
    anchos_t = tuple(tt.columnWidth(c) for c in range(tt.columnCount()))
    altos_t = tuple(tt.rowHeight(r) for r in range(tt.rowCount()))
    txt_t0 = tuple(w._del_temp.texto_visible(tt, r, 0) for r in range(tt.rowCount()))
    return (anchos, altos, txt0, txt3, t.height(), anchos_t, altos_t, txt_t0, tt.height())


def _foto_esquema(dibujo) -> dict:
    filas = {}
    for identidad, t in dibujo._terminales.items():
        filas[identidad] = (
            t.area,
            t.canal.text(),
            t.nombre.text(),
            t.valor.isVisibleTo(t),
            t.toolTip(),
            t.separar_grupo,
        )
    return {
        "izq": dibujo.fila_izq.count(),
        "der": dibujo.fila_der.count(),
        "filas": filas,
    }


class RendimientoC4(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    @unittest.skipUnless(EXAMEN.exists(), "falta artifacts/escena_examen/Examen grande (escalonado).grafnet")
    def test_apertura_perezosa_sin_terminales_y_esquema_identico_al_mostrar_es(self) -> None:
        with ventana() as w:
            self.assertTrue(w.abrir_ruta(EXAMEN))
            bombear()
            panel = w.panel_es
            dibujo = panel.directa.dibujo
            self.assertEqual(panel.config.modo, "directo")
            self.assertTrue(dibujo._pendiente)
            self.assertEqual(dibujo._terminales, {})
            self.assertEqual(dibujo.fila_izq.count(), 0)
            self.assertEqual(dibujo.fila_der.count(), 0)
            self.assertEqual(len(dibujo.findChildren(TerminalDirecto)), 0)
            self.assertEqual(panel.lista_entradas.count() + panel.lista_salidas.count(), len(panel.variables))
            config_oculta = panel.obtener()
            self.assertEqual(len(config_oculta.uniones), 349)
            self.assertEqual(panel.variables_asignadas(), {u.variable for u in config_oculta.uniones})

            w.mostrar_es()
            bombear()
            self.assertFalse(dibujo._pendiente)
            self.assertEqual(len(dibujo._terminales), 349)
            self.assertEqual(len(dibujo.findChildren(TerminalDirecto)), 349)
            self.assertEqual(panel.obtener(), config_oculta)
            foto_perezosa = _foto_esquema(dibujo)

            # Referencia construida directamente (PanelES independiente, sin diferir).
            ref = PanelES()
            self.addCleanup(ref.close)
            self.addCleanup(ref.dialogo_config.close)
            ref.cargar(panel.doc, config_oculta)
            self.assertFalse(ref.directa.dibujo._pendiente)
            self.assertEqual(foto_perezosa, _foto_esquema(ref.directa.dibujo))

    @unittest.skipUnless(EXAMEN.exists(), "falta artifacts/escena_examen/Examen grande (escalonado).grafnet")
    def test_reapertura_10_veces_sin_acumular_terminales_hijos(self) -> None:
        with ventana() as w:
            refs_previas = []
            for i in range(1, 11):
                self.assertTrue(w.abrir_ruta(EXAMEN))
                bombear()
                dibujo = w.panel_es.directa.dibujo
                self.assertEqual(len(dibujo.findChildren(TerminalDirecto)), 0)
                if refs_previas:
                    gc.collect()
                    self.assertTrue(all(r() is None for r in refs_previas))
                w.mostrar_es()
                bombear()
                self.assertEqual(len(dibujo._terminales), 349)
                self.assertEqual(len(dibujo.findChildren(TerminalDirecto)), 349)
                refs_previas = [weakref.ref(t) for t in list(dibujo._terminales.values())[:5]]
                w._mostrar_pagina(False)
                bombear()
                if i == 10:
                    w.panel_es.reiniciar()
                    gc.collect()
                    self.assertEqual(len(dibujo.findChildren(TerminalDirecto)), 0)
                    self.assertTrue(all(r() is None for r in refs_previas))

    def _esperar(self, condicion, detalle=None) -> None:
        limite = time.monotonic() + 4.0
        while not condicion():
            QApplication.processEvents()
            self.assertLess(time.monotonic(), limite, detalle)
            time.sleep(0.005)

    def test_simulacion_conectada_oculta_deshabilita_entradas_y_sincroniza_al_mostrar(self) -> None:
        servidor = ServidorDirecto([
            senal("s1", "Pulsador marcha", valor=False),
            senal("q1", "Motor cinta", papel="Output", valor=False),
        ])
        self.addCleanup(servidor.cerrar)
        with ventana() as w:
            self.addCleanup(w.modbus.cerrar)
            e = w.edicion
            v_in = e.ed.add_variable("Marcha", "input", {"kind": "bool"})
            v_out = e.ed.add_variable("Motor", "output", {"kind": "bool"})
            s0 = e.ed.add_step("g", "0", True, at=(100, 80))
            s1 = e.ed.add_step("g", "1", False, at=(100, 180))
            e.ed.add_transition("g", "Marcha", pre=[s0], post=[s1])
            e.ed.add_continuous_action(s1, v_out, "true")
            e.cambia()
            bombear()

            panel = w.panel_es
            panel.directa.selector.setCurrentIndex(1)
            panel.directa.host.setText("127.0.0.1")
            panel.directa.puerto.setValue(servidor.puerto)
            panel.config.uniones = [
                Union(v_in, "s1", "Pulsador marcha", "Bit", "input"),
                Union(v_out, "q1", "Motor cinta", "Bit", "output"),
            ]
            panel.directa.aplicar()
            panel.directa.dibujar()
            self.assertTrue(panel.directa.dibujo._pendiente)
            self.assertEqual(panel.directa.dibujo._terminales, {})

            w._conectar_modbus()
            self._esperar(lambda: w.modbus.estado == "conectado", (w.modbus.estado, w.modbus.mensaje))

            play(w)
            bombear()
            self.assertTrue(panel.directa.dibujo._pendiente)
            self.assertFalse(w.botones[v_in].isEnabled())

            servidor.senales[0]["value"] = True
            self._esperar(
                lambda: (
                    servidor.senales[1]["value"]
                    and panel._ultimos_valores.get(v_in) is True
                    and panel._ultimos_valores.get(v_out) is True
                )
            )
            self.assertTrue(panel.directa.dibujo._pendiente)

            w.mostrar_es()
            bombear()
            self.assertFalse(panel.directa.dibujo._pendiente)
            self.assertEqual(panel.directa.dibujo._terminales["s1"].led.nivel, NIVEL_ACTIVO)
            self.assertEqual(panel.directa.dibujo._terminales["q1"].led.nivel, NIVEL_ACTIVO)

            w._desconectar_modbus()
            self._esperar(lambda: not w.modbus.activo)

    @unittest.skipUnless(EXAMEN.exists() and GUION.exists(), "faltan artefactos de Examen grande")
    def test_tabla_simulacion_identica_paso_a_paso_examen_grande(self) -> None:
        guion = json.loads(GUION.read_text(encoding="utf-8"))
        pasos_seq = [
            (op, args)
            for p in guion["proyectos"]["Examen grande (escalonado)"]["cambios_situacion"][:20]
            for op, args in p["estimulos"]
        ]
        with ventana() as w:
            self.assertTrue(w.abrir_ruta(EXAMEN))
            bombear()
            play(w)
            bombear()
            for idx, (op, args) in enumerate(pasos_seq):
                paso(w, op, **args)
                bombear()
                inc = _foto_tabla(w)
                paneles._CACHE_PARTIR.clear()
                w._del_vars[0]._anchos_para.clear()
                w._del_temp._anchos_para.clear()
                with w.candado:
                    M_doc, S_est = w.v.model, w.v.state()
                w._variables_completo(M_doc, S_est)
                bombear()
                ref = _foto_tabla(w)
                self.assertEqual(inc, ref, f"diferencia en paso {idx} ({op} {args})")

    def test_tabla_simulacion_identica_paso_a_paso_ejemplo_pequeno(self) -> None:
        m = (
            M()
            .var("sensor_inicio_ciclo_largo")
            .var("motor_cinta_principal_estacion_1", "output")
            .var("contador_piezas_totales", "internal", "int", init="0")
            .var("temperatura_horno_zona_2", "internal", "decimal", scale=1, init="0")
            .step("E0", True)
            .step("E1")
            .step("E2")
            .trans("T1", ["E0"], ["E1"], "sensor_inicio_ciclo_largo")
            .trans("T2", ["E1"], ["E2"], "delay(1 s, active(E1), 0 s)")
            .trans("T3", ["E2"], ["E0"], "NOT sensor_inicio_ciclo_largo")
            .cont("E1", "motor_cinta_principal_estacion_1", "true")
            .cont("E2", "motor_cinta_principal_estacion_1", "true")
            .stored("E1", "contador_piezas_totales", "activation", "contador_piezas_totales + 100")
            .stored("E2", "temperatura_horno_zona_2", "activation", "1234.5")
        )
        with ventana() as w:
            w.fuente = {
                "tipo": "fichero",
                "ruta": RAIZ / "tests" / "ejemplo_c4.json",
                "doc": m.doc,
                "layout": {},
                "titulo": "Ejemplo pequeño C4",
                "ayuda": "",
                "raiz": None,
            }
            w._cargar()
            bombear()
            play(w)
            bombear()
            v_in = m.doc["variables"][0]["id"]
            secuencia = [
                ("fijar", {"cambios": {v_in: True}}),
                ("avanzar", {"us": 500_000}),
                ("avanzar", {"us": 600_000}),
                ("fijar", {"cambios": {v_in: False}}),
                ("fijar", {"cambios": {v_in: True}}),
            ]
            for idx, (op, args) in enumerate(secuencia):
                paso(w, op, **args)
                bombear()
                inc = _foto_tabla(w)
                paneles._CACHE_PARTIR.clear()
                w._del_vars[0]._anchos_para.clear()
                w._del_temp._anchos_para.clear()
                with w.candado:
                    M_doc, S_est = w.v.model, w.v.state()
                w._variables_completo(M_doc, S_est)
                bombear()
                ref = _foto_tabla(w)
                self.assertEqual(inc, ref, f"diferencia en paso pequeño {idx}")

    def test_partir_nombre_y_buscar_ancho_equivalentes_con_cache(self) -> None:
        muestras = [
            "",
            "M1",
            "final_carrera_cilindro_A_avance",
            "FinalCarrera2XMLParser",
            "posición_válvula_señal_100",
            "sensor-zona:3/estación.principal_extremo",
        ]
        if EXAMEN.exists():
            import zipfile
            with zipfile.ZipFile(EXAMEN) as zf:
                nombre_modelo = next(n for n in zf.namelist() if n.startswith("model-") and n.endswith(".json"))
                doc = json.loads(zf.read(nombre_modelo).decode("utf-8"))
            muestras.extend(v["name"] for v in doc["variables"])
        nombres = tuple(sorted({n for n in muestras if n}))
        fuentes = [QFont("Segoe UI", 9), QFont("Segoe UI", 11), QFont("Segoe UI", 9, QFont.Weight.Bold)]
        delegado = paneles.DelegadoNombres(None)
        delegado.fijar(nombres)
        paneles._CACHE_PARTIR.clear()
        for fuente in fuentes:
            fm = QFontMetrics(fuente)
            for ancho in (40, 72, 108, 124, 200):
                for n in nombres[:60]:
                    ref = _partir_nombre_referencia(n, fm, ancho)
                    self.assertEqual(paneles.partir_nombre(n, fm, ancho), ref)
                    self.assertEqual(paneles.partir_nombre(n, fm, ancho), ref)
            for lineas in (1, 2, 3):
                ref_w = _buscar_ancho_referencia(delegado, lineas, fm, nombres)
                self.assertEqual(delegado.ancho_para(lineas, fm), ref_w)
                self.assertEqual(delegado.ancho_para(lineas, fm), ref_w)


if __name__ == "__main__":
    unittest.main()
