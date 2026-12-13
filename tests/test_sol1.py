"""SOL1: detección de solapes, aviso al abrir sin cambiar el fichero y herramienta de revisión."""
from __future__ import annotations

import copy
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_editor_cadenas import QT, BaseQt

from escritorio.geometria.base import SX
from escritorio.geometria.solapes import solapes_modelo
from grafcet.editor import Editor, new_grafcet_document
from grafcet.profile import normalize_options
from grafcet.view import Vista, layout_from_presentation

if QT:
    from PySide6.QtCore import QEvent, QPointF
    from PySide6.QtWidgets import QApplication, QMessageBox


ROOT = Path(__file__).resolve().parents[1]


def _vista_desde_editor(ed: Editor) -> dict:
    lay = layout_from_presentation(ed.presentation)
    v = Vista(
        ed.model["id"],
        "SOL1",
        "",
        lambda: (ed.model, lay),
        normalize_options(None),
        presentation=ed.presentation,
    )
    return v.model


def _aviso_error(_, titulo, mensaje, *args, **kwargs):
    raise AssertionError(f"Diálogo inesperado: {titulo} — {mensaje}")


class SolapesPuros(unittest.TestCase):
    def test_etapa_sobre_accion_se_lista_con_nombres(self):
        ed = Editor(new_grafcet_document("m"))
        s14 = ed.add_step("g", "14", True, at=(100, 100))
        var = ed.add_variable("Rodillos carga", "output", {"kind": "bool"})
        aid = ed.add_continuous_action(s14, var)
        s16 = ed.add_step("g", "16", at=(180, 100))
        M = _vista_desde_editor(ed)

        sols = solapes_modelo(M)
        self.assertEqual(len(sols), 1)
        nombres = {sols[0].a.nombre, sols[0].b.nombre}
        tipos = {sols[0].a.tipo, sols[0].b.tipo}
        ids = {sols[0].a.id, sols[0].b.id}
        self.assertEqual(ids, {s16, aid})
        self.assertEqual(tipos, {"etapa", "accion"})
        self.assertEqual(nombres, {"etapa 16", 'acción "Rodillos carga" de la etapa 14'})

    def test_texto_transicion_bajo_accion_se_lista(self):
        ed = Editor(new_grafcet_document("m"))
        s1 = ed.add_step("g", "14", True, at=(100, 100))
        var = ed.add_variable("Rodillos carga", "output", {"kind": "bool"})
        aid = ed.add_continuous_action(s1, var)
        ed.add_variable("Marcha", "input", {"kind": "bool"})
        t13, _ = ed.add_transition("g", "Marcha", at=(140, 100), label="t13")
        M = _vista_desde_editor(ed)

        sols = solapes_modelo(M)
        pares = {(s.a.id, s.b.id) for s in sols} | {(s.b.id, s.a.id) for s in sols}
        self.assertIn((aid, f"texto:{t13}"), pares)
        sol_texto = next(s for s in sols if {s.a.id, s.b.id} == {aid, f"texto:{t13}"})
        self.assertEqual(
            {sol_texto.a.nombre, sol_texto.b.nombre},
            {'acción "Rodillos carga" de la etapa 14', "texto de t13"},
        )

    def test_enlace_sobre_enlace_no_se_lista(self):
        ed = Editor(new_grafcet_document("m"))
        s1 = ed.add_step("g", "1", True, at=(100, 80))
        t1, _ = ed.add_transition("g", "true", pre=[s1], at=(300, 260), label="t1")
        s2 = ed.add_step("g", "2", at=(300, 80))
        t2, _ = ed.add_transition("g", "true", pre=[s2], at=(100, 260), label="t2")
        ed.set_link_style(f"{t1}|{s1}|pre", {"route": {"middleY": "170"}})
        ed.set_link_style(f"{t2}|{s2}|pre", {"route": {"middleY": "170"}})
        M = _vista_desde_editor(ed)

        self.assertEqual(solapes_modelo(M), [])


@unittest.skipUnless(QT, "PySide6 no está instalado")
class SolapesEnVentana(BaseQt):
    def setUp(self):
        super().setUp()
        p1 = patch.object(QMessageBox, "warning", _aviso_error)
        p2 = patch.object(QMessageBox, "critical", _aviso_error)
        p3 = patch.object(QMessageBox, "question", _aviso_error)
        p1.start()
        p2.start()
        p3.start()
        self.addCleanup(p3.stop)
        self.addCleanup(p2.stop)
        self.addCleanup(p1.stop)

    def tearDown(self):
        self.w.hide()
        super().tearDown()
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    def _guardar_actual(self, ruta: Path, *, autor: str = "prueba") -> None:
        with (
            patch("escritorio.archivos.autor_por_defecto", return_value=autor),
            patch("grafcet.contenedor.datetime") as mock_dt,
        ):
            mock_dt.now.return_value = datetime(2026, 12, 13, 12, 0, 0, tzinfo=timezone.utc)
            mock_dt.fromisoformat.side_effect = datetime.fromisoformat
            self.assertTrue(self.w._guardar_archivo(ruta))

    def _crear_con_solape(self, ruta: Path, *, segundo_solape: bool = False) -> tuple[str, str]:
        w, e = self.vacio()
        s14 = e.ed.add_step("g", "14", True, at=(100, 100))
        var = e.ed.add_variable("Rodillos carga", "output", {"kind": "bool"})
        e.ed.add_continuous_action(s14, var)
        s16 = e.ed.add_step("g", "16", at=(180, 100))
        s21 = ""
        if segundo_solape:
            e.ed.add_step("g", "20", at=(100, 320))
            s21 = e.ed.add_step("g", "21", at=(120, 320))
        e.cambia()
        self._guardar_actual(ruta)
        return s16, s21

    def test_abrir_avisa_marca_no_modifica_y_guardar_mantiene_bytes(self):
        ruta = Path(self.tmp.name) / "solapado.gcnet"
        self._crear_con_solape(ruta)
        bytes_antes = ruta.read_bytes()
        modelo_antes = copy.deepcopy(self.w.edicion.ed.model)
        pres_antes = copy.deepcopy(self.w.edicion.ed.presentation)

        w, _ = self.vacio()
        self.assertTrue(w.abrir_ruta(ruta))

        e = w.edicion
        esperado = "2 elementos se tapan: se marcan en rojo; muévelos para separarlos"
        self.assertEqual(w.statusBar().currentMessage(), esperado)
        self.assertEqual(w.ayuda.text(), esperado)
        self.assertTrue(w.diagrama.prohibidos)
        self.assertEqual(e.ed.model, modelo_antes)
        self.assertEqual(e.ed.presentation, pres_antes)
        self.assertFalse(e.ed.dirty)
        self.assertEqual(e.ed.undo_stack, [])
        self.assertEqual(e.ed.redo_stack, [])

        with (
            patch("escritorio.archivos.autor_por_defecto", return_value="prueba"),
            patch("grafcet.contenedor.datetime") as mock_dt,
        ):
            mock_dt.now.return_value = datetime(2026, 12, 13, 12, 0, 0, tzinfo=timezone.utc)
            mock_dt.fromisoformat.side_effect = datetime.fromisoformat
            self.assertTrue(w.guardar())
        self.assertEqual(ruta.read_bytes(), bytes_antes)

    def test_mover_pieza_quita_su_marca(self):
        ruta = Path(self.tmp.name) / "dos_solapes.gcnet"
        s16, s21 = self._crear_con_solape(ruta, segundo_solape=True)

        w, _ = self.vacio()
        self.assertTrue(w.abrir_ruta(ruta))
        e = w.edicion
        self.assertEqual(len(w.diagrama.prohibidos), 4)

        p16 = QPointF(180 + SX, 100)
        destino16 = QPointF(420 + SX, 100)
        e.prensar(p16)
        e.mover(destino16)
        e.soltar(destino16)
        self.assertEqual(len(w.diagrama.prohibidos), 2)

        p21 = QPointF(120 + SX, 320)
        destino21 = QPointF(420 + SX, 320)
        e.prensar(p21)
        e.mover(destino21)
        e.soltar(destino21)
        self.assertEqual(w.diagrama.prohibidos, [])
        self.assertFalse(e.control_solapes.activo)
        self.assertIn(s16, {s["id"] for s in e.M["steps"]})
        self.assertIn(s21, {s["id"] for s in e.M["steps"]})

    def test_revisar_solapes_herramienta_solo_lectura(self):
        with tempfile.TemporaryDirectory(dir=self.tmp.name) as carpeta_tmp:
            carpeta = Path(carpeta_tmp)
            sub = carpeta / "sub"
            sub.mkdir()
            con_solape = carpeta / "con_solape.gcnet"
            limpio = sub / "limpio.grafnet"
            roto = sub / "roto.gcnet"
            informe = Path(self.tmp.name) / "informe.md"

            self._crear_con_solape(con_solape)
            w, e = self.vacio()
            e.ed.add_step("g", "0", True, at=(100, 100))
            e.cambia()
            self._guardar_actual(limpio)
            roto.write_bytes(b"no es un zip")

            huellas = {
                p: (p.read_bytes(), p.stat().st_mtime_ns)
                for p in (con_solape, limpio, roto)
            }

            proc = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "revisar_solapes.py"), str(carpeta), "--salida", str(informe)],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=30,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            texto = informe.read_text(encoding="utf-8")
            self.assertIn("## con_solape.gcnet", texto)
            self.assertIn('acción "Rodillos carga" de la etapa 14', texto)
            self.assertIn("etapa 16", texto)
            self.assertIn("## sub/limpio.grafnet\n\nsin solapes", texto)
            self.assertIn("## sub/roto.gcnet\n\nNo se pudo abrir:", texto)

            for p, (datos, mtime) in huellas.items():
                self.assertEqual(p.read_bytes(), datos)
                self.assertEqual(p.stat().st_mtime_ns, mtime)


if __name__ == "__main__":
    unittest.main()
