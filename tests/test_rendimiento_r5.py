"""Equivalencia exacta y ráfagas de las optimizaciones de refresco en edición (tandas R5 / R5b)."""
from __future__ import annotations

import copy
import os
import sys
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from grafcet import examples, model as mod_model, routing, view as mod_view
from grafcet.editor import Editor
from grafcet.profile import normalize_options

EXAMEN_GRANDE = RAIZ / "artifacts" / "escena_examen" / "Examen grande (escalonado).grafnet"
LINEA_LARGA = RAIZ / "artifacts" / "escena_larga" / "Linea larga.grafnet"


def _limpiar_internos(M: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in M.items() if not k.startswith("_")}


def _snapshot_tabla_variables(panel: Any) -> list[list[str]]:
    tabla = panel.tabla
    filas = []
    for r in range(tabla.rowCount()):
        fila = []
        for c in range(tabla.columnCount()):
            it = tabla.item(r, c)
            fila.append("" if it is None else it.text())
        filas.append(fila)
    return filas


def _snapshot_lista_diag(lista: Any) -> list[tuple[str, str]]:
    return [
        (lista.item(i).text(), lista.item(i).toolTip())
        for i in range(lista.count())
    ]


def _vista_prueba(ed: Editor, opts: dict[str, str]) -> mod_view.Vista:
    lay = mod_view.layout_from_presentation(ed.presentation)
    return mod_view.Vista(ed.model["id"], "t", "", lambda: (ed.model, lay), opts)


class EquivalenciaNucleoR5(unittest.TestCase):
    """Equivalencia exacta en el núcleo sin Qt (routing, view, model)."""

    def test_num_y_substitute_equivalentes(self) -> None:
        from fractions import Fraction

        for val in ("0", "120", "-45.5", "3/4", "-7/2", 42, 0):
            self.assertEqual(mod_view._num(val), float(Fraction(val)))
        for malo in ("nan", "inf", "-inf", "abc", "", None):
            with self.assertRaises((ValueError, TypeError)):
                mod_view._num(malo)
        nombres = {f"s-{i:032x}": f"E{i}" for i in range(40)}
        nombres["x"] = "x"
        texto = f"Error entre s-{3:032x} y s-{17:032x} con x"
        self.assertEqual(mod_view.substitute(texto, nombres), "Error entre E3 y E17 con x")
        self.assertEqual(mod_view.substitute("sin ids", nombres), "sin ids")

    def test_vista_y_routing_cacheados_identicos_sin_cache(self) -> None:
        m, lay = examples.ej_encapsulacion()
        doc = m.doc
        ed = Editor(copy.deepcopy(doc), mod_view.presentation_for(doc, lay))
        opts = normalize_options(None)
        prev_v, prev_r = mod_view._CACHE_VISTA_ACTIVA, routing._CACHE_ACTIVA
        try:
            mod_view._CACHE_VISTA_ACTIVA = True
            routing._CACHE_ACTIVA = True
            v1 = _vista_prueba(ed, opts)
            sid = ed.add_step("g", "999", at=(800, 120))
            v2 = _vista_prueba(ed, opts)
            ed.move(sid, 860, 160)
            v3 = _vista_prueba(ed, opts)
            ed.undo()
            v4 = _vista_prueba(ed, opts)
            mod_view._CACHE_VISTA_ACTIVA = False
            routing._CACHE_ACTIVA = False
            v4_ref = _vista_prueba(ed, opts)
            self.assertEqual(v4.model, v4_ref.model)
            self.assertEqual(v4.texts, v4_ref.texts)
            self.assertEqual(v4.where, v4_ref.where)
            ed.redo()
            v3_ref = _vista_prueba(ed, opts)
            self.assertEqual(v3.model, v3_ref.model)
            self.assertEqual(len(v2.model["steps"]), len(v1.model["steps"]) + 1)
        finally:
            mod_view._CACHE_VISTA_ACTIVA = prev_v
            routing._CACHE_ACTIVA = prev_r

    def test_validacion_check_membership_y_reparseo(self) -> None:
        m, _ = examples.ej_encapsulacion()
        doc = m.doc
        opts = normalize_options(None)
        r1 = mod_model.validate_model(doc, opts)
        r2 = mod_model.validate_model(copy.deepcopy(doc), opts)
        self.assertEqual(r1.diagnostics, r2.diagnostics)
        self.assertEqual(r1.can_simulate, r2.can_simulate)
        malo = copy.deepcopy(doc)
        malo["partials"][0]["stepRefs"].pop()
        r_malo = mod_model.validate_model(malo, opts)
        self.assertTrue(any(d.code == "D-FORMATO" for d in r_malo.diagnostics))


class EquivalenciaGeometriaR5(unittest.TestCase):
    """Equivalencia exacta en geometría pura (choques y marcos)."""

    def _medir(self, segs: Any, tam: int) -> float:
        return sum(len(str(s.get("t", ""))) for s in (segs or ())) * tam * 0.55

    def _medir_com(self, texto: str) -> tuple[float, float]:
        return max(40.0, len(texto) * 7.0), 22.0

    def test_choques_y_cajas_parciales_identicos_a_referencia(self) -> None:
        from escritorio.geometria import choques as geo_choques, enlaces as geo_enlaces
        from escritorio.geometria import marcos as geo_marcos

        m, lay = examples.ej_encapsulacion()
        doc = m.doc
        opts = normalize_options(None)
        v = mod_view.Vista(doc["id"], "t", "", lambda: (doc, lay), opts)
        M = v.model
        geo_enlaces.fijar(M)
        for s in M["steps"][:8]:
            if not s["actions"]:
                continue
            sid = s["id"]
            disp = s.get("actionLayout", "fila")
            rapido = geo_choques.choques(M, sid, disp, (), self._medir, self._medir_com)
            sit = geo_choques.situacion(M, sid)
            assert sit is not None
            x, y, accs, suelto = sit
            cajas, trazos = geo_choques.geometria_acciones(x, y, accs, disp, suelto, medir=self._medir)
            huella, lineas = geo_choques.huella_acciones(cajas, trazos, (), self._medir)
            obs = geo_choques.obstaculos_acciones(M, sid, self._medir, self._medir_com, geo_choques.BARRA_ALTO_MIN)
            ref = []
            for r, ancla, izq in obs:
                toca = [h.right() for h in huella if h.intersects(r)]
                toca += [ln.right() for ln in lineas if ln.intersects(r)]
                if toca:
                    ref.append((r, ancla, izq, max(toca)))
            self.assertEqual(rapido, ref, sid)
        cajas_1 = geo_marcos.cajas_parciales(M, medir=self._medir, medir_comentario=self._medir_com)
        geo_marcos._CACHE_CAJAS_PARCIALES.clear()
        cajas_2 = geo_marcos.cajas_parciales(M, medir=self._medir, medir_comentario=self._medir_com)
        self.assertEqual(cajas_1, cajas_2)


class AuditoriaMemoriasR5c(unittest.TestCase):
    """Una prueba por memoria: cada dato que influye invalida y la salida no comparte estado mutable."""

    @staticmethod
    def _medir(segs: Any, tam: int) -> float:
        return sum(len(str(s.get("t", ""))) for s in (segs or ())) * tam * 0.55

    @staticmethod
    def _medir_com(texto: str) -> tuple[float, float]:
        return max(40.0, len(texto) * 7.0), 22.0

    def _modelo_rico(self) -> tuple[Editor, dict[str, Any]]:
        from grafcet.builder import M as Builder

        b = (
            Builder("aud")
            .var("a").var("b").var("Q1", "output").var("Q2", "output")
            .partial("p1", "P1")
            .step("s0", initial=True, partial="g")
            .step("s1", partial="g")
            .step("s2", initial=True, partial="p1")
            .step("s3", partial="p1")
            .trans("t0", ["s0"], ["s1"], "a", partial="g")
            .trans("t1", ["s1"], ["s0"], "b", partial="g")
            .trans("t2", ["s2"], ["s3"], "a", partial="p1")
            .trans("t3", ["s3"], ["s2"], "b", partial="p1")
            .cont("s0", "Q1", "a")
            .stored("s1", "Q2", "event", "true", "rise(a)")
            .cont("s2", "Q1", "b")
            .force("f0", "s3", "g", "initial")
        )
        lay = {
            "s0": (100.0, 80.0), "t0": (100.0, 160.0), "s1": (100.0, 240.0), "t1": (100.0, 320.0),
            "s2": (460.0, 80.0), "t2": (460.0, 160.0), "s3": (460.0, 240.0), "t3": (460.0, 320.0),
        }
        ed = Editor(copy.deepcopy(b.doc), mod_view.presentation_for(b.doc, lay))
        opts = normalize_options(None)
        v = mod_view.Vista(
            ed.model["id"], "aud", "", lambda: (ed.model, lay), opts,
            comments={"s0": "nota etapa 0", "t0": "nota trans 0", "s2": "nota etapa 2", "t2": "nota trans 2"},
        )
        M = copy.deepcopy(v.model)
        M["bars"] = [{
            "id": "bar1", "kind": "Y", "x": 420.0, "y": 190.0, "ancho": 90.0,
            "arriba": ["t2"], "abajo": ["s3"], "label": "Simultaneidad 1",
        }]
        M["annotations"] = [{
            "id": "an1", "kind": "text", "text": "Nota", "x": 620.0, "y": 80.0,
            "width": 80.0, "height": 30.0, "partialRef": "p1",
        }]
        M["draftActions"] = [
            {"id": "da1", "kind": "continuous", "text": [{"t": "Q1"}], "etapa": "s2", "borrador": True},
            {
                "id": "da2", "kind": "continuous", "text": [{"t": "Q2"}],
                "x": 200.0, "y": 400.0, "partial": "g", "borrador": True,
            },
        ]
        return ed, M

    def test_memoria_routing_enlaces_sensible_a_cada_entrada(self) -> None:
        _, base = self._modelo_rico()
        prev = routing._CACHE_ACTIVA
        routing._CACHE_ENLACES.clear()
        try:
            def comprobar(M: dict[str, Any], etiqueta: str) -> list[dict[str, Any]]:
                routing._CACHE_ACTIVA = True
                con = routing.enlaces(M)
                routing._CACHE_ACTIVA = False
                sin = routing.enlaces(M)
                self.assertEqual(con, sin, etiqueta)
                return con

            res0 = comprobar(base, "base")
            # Mutar el resultado devuelto no debe corromper la memoria.
            res0[0]["pts"][0] = (-9999.0, -9999.0)
            res0[0]["arrows"].append({"key": "falsa", "pts": [(0.0, 0.0)]})
            comprobar(base, "tras mutar salida")

            variantes: list[tuple[str, Any]] = [
                ("pos etapa", lambda m: m["steps"][0].update(x=140.0, y=90.0)),
                ("parcial etapa", lambda m: m["steps"][1].update(partial="p1")),
                ("actionLayout", lambda m: m["steps"][0].update(actionLayout="columna")),
                (
                    "texto/ancho accion",
                    lambda m: m["steps"][0]["actions"][0].update(text=[{"t": "SALIDA_MUY_LARGA_XYZ"}]),
                ),
                ("cond/tmr accion", lambda m: m["steps"][0]["actions"][0].update(cond=[{"t": "3s/a"}], tmr=True)),
                ("trigger/event accion", lambda m: m["steps"][1]["actions"][0].update(trigger="deactivation")),
                ("pos transicion", lambda m: m["transitions"][0].update(x=130.0, y=170.0)),
                ("parcial transicion", lambda m: m["transitions"][1].update(partial="p1")),
                ("orientacion transicion", lambda m: m["transitions"][1].update(orient="derecha")),
                ("simulPre/simulPost", lambda m: m["transitions"][0].update(simulPre=True, simulPost=True)),
                ("preDib/postDib", lambda m: m["transitions"][1].update(postDib=["s1"])),
                ("barra", lambda m: m["bars"][0].update(x=440.0, ancho=140.0, kind="O")),
                ("borrador unido", lambda m: m["draftActions"][0].update(text=[{"t": "BORRADOR_LARGO_12345"}])),
                ("linkStyles ruta manual", lambda m: m.setdefault("linkStyles", {}).update({
                    "t1|s0|post": {"route": {"laneX": "-40", "exitY": "360", "entryY": "40"}},
                })),
                ("linkStyles flecha", lambda m: m.setdefault("linkStyles", {}).update({
                    "t0|s1|post": {"arrows": {"flow": {"visible": True, "segment": 0, "ratio": 0.25}}},
                })),
            ]
            for etiqueta, mutar in variantes:
                M = copy.deepcopy(base)
                mutar(M)
                comprobar(M, etiqueta)
                comprobar(M, f"{etiqueta} (segundo acierto)")
        finally:
            routing._CACHE_ACTIVA = prev

    def test_memoria_vista_doc_sensible_a_cada_entrada(self) -> None:
        ed, _ = self._modelo_rico()
        opts = normalize_options(None)
        prev = mod_view._CACHE_VISTA_ACTIVA
        mod_view._CACHE_DOC_VISTA.clear()
        try:
            def comprobar(etiqueta: str, **kwargs: Any) -> mod_view.Vista:
                lay = mod_view.layout_from_presentation(ed.presentation)
                mod_view._CACHE_VISTA_ACTIVA = True
                v_con = mod_view.Vista(ed.model["id"], "t", "", lambda: (ed.model, lay), opts, **kwargs)
                mod_view._CACHE_VISTA_ACTIVA = False
                v_sin = mod_view.Vista(ed.model["id"], "t", "", lambda: (ed.model, lay), opts, **kwargs)
                self.assertEqual(v_con.model, v_sin.model, etiqueta)
                self.assertEqual(v_con.texts, v_sin.texts, etiqueta)
                self.assertEqual(v_con.where, v_sin.where, etiqueta)
                self.assertEqual(v_con.names, v_sin.names, etiqueta)
                return v_con

            v0 = comprobar("base")
            # Mutar listas y dicts del modelo devuelto no debe corromper la caché ni el doc sellado.
            v0.model["steps"][0]["actions"].append({"id": "intrusa", "kind": "continuous", "text": [{"t": "X"}]})
            v0.model["transitions"][0]["cond"][0]["t"] = "MUTADO"
            v0.model["transitions"][0]["pre"].append("intruso")
            v0.model["partials"][0]["label"] = "MUTADO"
            comprobar("tras mutar salida")

            # Cambios de presentación sobre el mismo documento sellado.
            comprobar("etiquetas ocultas", hidden={"t0"})
            comprobar("orientacion transicion", orientations={"t1": "derecha"})
            comprobar("comentarios etapa y transicion", comments={"s0": "c etapa", "t0": "c trans"})
            comprobar("action_layouts", action_layouts={"s0": "columna"})
            comprobar("barras", bars=[{
                "id": "b1", "kind": "Y", "x": "420", "y": "190", "ancho": "90",
                "arriba": ["t2"], "abajo": ["s3"],
            }])
            comprobar("link_styles", link_styles={"t1|s0|post": {"route": {"laneX": "-50"}}})
            comprobar("draft_actions", draft_actions=[
                {"id": "d1", "kind": "continuous", "text": [{"t": "Q1"}], "etapa": "s0", "borrador": True},
            ])

            # Cambios semánticos (nuevos documentos sellados).
            ed.set_condition("t0", "a and b")
            comprobar("receptividad cambiada")
            ed.rename("s0", "E10")
            comprobar("renombrar etapa")
            ed.set_initial("s1", True)
            comprobar("etapa inicial")
            ed.add_continuous_action("s1", "Q1", "a", limit_us=2_000_000)
            comprobar("anadir accion limitada")
            ed.add_step("p1", "E99", at=(580, 120))
            comprobar("etapa en parcial")
            ed.undo()
            comprobar("tras deshacer")
        finally:
            mod_view._CACHE_VISTA_ACTIVA = prev

    def test_memoria_comentarios_distribuir_sensible_a_cada_entrada(self) -> None:
        from escritorio.geometria import comentarios as geo_com, enlaces as geo_enlaces

        _, base = self._modelo_rico()
        geo_enlaces.fijar(base)
        prev_max = geo_com._MAX_CACHE_DISTRIBUIR
        geo_com._CACHE_DISTRIBUIR.clear()
        try:
            def limpiar_privados(d: dict[str, Any]) -> dict[str, Any]:
                conservar = ("_reservas_comentarios", "_rects_comentarios")
                return {k: v for k, v in d.items() if not k.startswith("_") or k in conservar}

            def comprobar(M: dict[str, Any], etiqueta: str, **kwargs: Any) -> dict[str, Any]:
                geo_com._MAX_CACHE_DISTRIBUIR = 16
                con = geo_com.distribuir(M, self._medir, self._medir_com, **kwargs)
                geo_com._MAX_CACHE_DISTRIBUIR = -1
                sin = geo_com.distribuir(M, self._medir, self._medir_com, **kwargs)
                self.assertEqual(limpiar_privados(con), limpiar_privados(sin), etiqueta)
                return con

            res0 = comprobar(base, "base")
            res0["_reservas_comentarios"]["s0"] = res0["_reservas_comentarios"]["s0"]._replace(x=-999.0)
            res0["_rects_comentarios"].clear()
            comprobar(base, "tras mutar salida")

            variantes: list[tuple[str, Any]] = [
                ("pos etapa", lambda m: m["steps"][0].update(x=150.0)),
                (
                    "comentario etapa",
                    lambda m: m["steps"][0].update(comment="comentario mucho mas largo para desplazar"),
                ),
                ("comentario transicion", lambda m: m["transitions"][0].update(comment="comentario trans largo")),
                (
                    "texto/ancho accion",
                    lambda m: m["steps"][0]["actions"][0].update(text=[{"t": "ACCION_ANCHO_EXTREMO_123456"}]),
                ),
                ("actionLayout", lambda m: m["steps"][0].update(actionLayout="columna")),
                ("orientacion transicion", lambda m: m["transitions"][0].update(orient="derecha")),
                ("etiqueta oculta", lambda m: m["transitions"][0].update(showLabel=False)),
                ("etiqueta transicion", lambda m: m["transitions"][0].update(label="t_larga_99")),
                ("cond transicion", lambda m: m["transitions"][0].update(cond=[{"t": "a · b · c · d"}])),
                ("barra", lambda m: m["bars"][0].update(ancho=200.0)),
                ("parcial pertenencia", lambda m: m["steps"][1].update(partial="p1")),
                (
                    "parcial vacio",
                    lambda m: m["partials"].append(
                        {"id": "pv", "kind": "partial", "vacio": True, "x": 300.0, "y": 80.0}
                    ),
                ),
                ("anotacion", lambda m: m["annotations"][0].update(x=200.0, width=180.0)),
                ("borrador suelto", lambda m: m["draftActions"][1].update(x=180.0, text=[{"t": "SUELTA_LARGA"}])),
                (
                    "linkStyles",
                    lambda m: m.setdefault("linkStyles", {}).update({"t1|s0|post": {"route": {"laneX": "-60"}}}),
                ),
                ("actionOrder", lambda m: m.update(actionOrder={"s2": ["da1", m["steps"][2]["actions"][0]["id"]]})),
                (
                    "sin links previos",
                    lambda m: (m.pop("links", None), m["steps"][0].update(comment="texto muy largo " * 6)),
                ),
            ]
            for etiqueta, mutar in variantes:
                M = copy.deepcopy(base)
                mutar(M)
                comprobar(M, etiqueta)
                comprobar(M, f"{etiqueta} (segundo acierto)")
            comprobar(base, "ignorar_marcos", ignorar_marcos={"p1"})
        finally:
            geo_com._MAX_CACHE_DISTRIBUIR = prev_max

    def test_memoria_marcos_cajas_parciales_sensible_a_cada_entrada(self) -> None:
        from escritorio.geometria import enlaces as geo_enlaces, marcos as geo_marcos

        _, base = self._modelo_rico()
        geo_enlaces.fijar(base)
        prev_max = geo_marcos._MAX_CACHE_CAJAS_PARCIALES
        geo_marcos._CACHE_CAJAS_PARCIALES.clear()
        try:
            def comprobar(M: dict[str, Any], etiqueta: str) -> dict[str, dict[str, float]]:
                geo_marcos._MAX_CACHE_CAJAS_PARCIALES = 16
                con = geo_marcos.cajas_parciales(M, medir=self._medir, medir_comentario=self._medir_com)
                geo_marcos._MAX_CACHE_CAJAS_PARCIALES = -1
                sin = geo_marcos.cajas_parciales(M, medir=self._medir, medir_comentario=self._medir_com)
                self.assertEqual(con, sin, etiqueta)
                return con

            res0 = comprobar(base, "base")
            res0["p1"]["x1"] = -9999.0
            comprobar(base, "tras mutar salida")

            # Mutaciones en el sitio sobre el mismo objeto M (antes rompían la caché por identidad).
            M_mut = copy.deepcopy(base)
            comprobar(M_mut, "base mut")
            M_mut["steps"][2]["x"] += 60.0
            comprobar(M_mut, "mutacion en sitio: pos etapa")
            M_mut["steps"][2]["actions"][0]["text"] = [{"t": "TEXTO_ACCION_MUY_LARGO_123456"}]
            comprobar(M_mut, "mutacion en sitio: texto/ancho accion")
            M_mut["steps"][2]["comment"] = "comentario de etapa ampliado mucho"
            comprobar(M_mut, "mutacion en sitio: comentario etapa")
            M_mut["transitions"][2]["comment"] = "comentario de transicion ampliado mucho"
            comprobar(M_mut, "mutacion en sitio: comentario transicion")
            M_mut["transitions"][2]["orient"] = "derecha"
            comprobar(M_mut, "mutacion en sitio: orientacion transicion")
            M_mut["transitions"][2]["showLabel"] = False
            comprobar(M_mut, "mutacion en sitio: etiqueta oculta")
            M_mut["bars"][0]["ancho"] = 240.0
            comprobar(M_mut, "mutacion en sitio: barra")
            M_mut["steps"][1]["partial"] = "p1"
            comprobar(M_mut, "mutacion en sitio: parcial pertenencia")
            M_mut["partials"].append({"id": "pv", "kind": "partial", "vacio": True, "x": 700.0, "y": 100.0})
            comprobar(M_mut, "mutacion en sitio: parcial vacio")
            M_mut.setdefault("linkStyles", {})["t3|s2|post"] = {"route": {"laneX": "200"}}
            geo_enlaces.recalcular(M_mut)
            comprobar(M_mut, "estilo/recorrido enlace")
        finally:
            geo_marcos._MAX_CACHE_CAJAS_PARCIALES = prev_max

    def test_memoria_pintura_edicion_sensible_a_cada_entrada(self) -> None:
        try:
            import PySide6  # noqa: F401
        except ImportError:
            self.skipTest("PySide6 no disponible")
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        from escritorio import diagrama as dg
        from escritorio.escena.edicion import PinturaEdicion
        from escritorio.escena.modelo_visual import construir
        from escritorio.geometria import enlaces as geo_enlaces

        app = QApplication.instance() or QApplication([])
        _ = app
        _, base = self._modelo_rico()
        geo_enlaces.fijar(base)
        pe = PinturaEdicion()

        def comprobar(
            M: dict[str, Any],
            etiqueta: str,
            sel: set[str] | None = None,
            naranja: set[str] | None = None,
        ) -> Any:
            con = construir(M, {}, sel, None, naranja, False, pintura_edicion=pe)
            sin = construir(M, {}, sel, None, naranja, False, pintura_edicion=None)
            self.assertEqual(con, sin, etiqueta)
            return con

        mv0 = comprobar(base, "base")
        # Mutar cajas, uniones y ordenes devueltos no debe corromper PinturaEdicion.
        mv0.cajas[0]["rect"] = (-1.0, -1.0, 1.0, 1.0)
        mv0.uniones[0]["trazos"].clear()
        mv0.ordenes[0]["rect"] = (-1.0, -1.0, 1.0, 1.0)
        comprobar(base, "tras mutar salida")

        # Guardar con uniones=None / ordenes=None y luego pedirlos no debe omitirlos.
        g_sin = dg.Grabadora(dg.servicios())
        pe_parcial = PinturaEdicion()
        dg._recorrer(g_sin, base, {}, None, None, None, None, None, False, pintura_edicion=pe_parcial)
        con_p = construir(base, {}, None, None, None, False, pintura_edicion=pe_parcial)
        sin_p = construir(base, {}, None, None, None, False, pintura_edicion=None)
        self.assertEqual(con_p, sin_p, "guardar sin uniones/ordenes y recuperar con ellos")

        # Mutaciones una a una (incluso en el sitio sobre el mismo M).
        M = copy.deepcopy(base)
        comprobar(M, "inicio mut")
        M["steps"][0]["x"] += 20.0
        comprobar(M, "pos etapa")
        M["steps"][0]["label"] = "E99"
        comprobar(M, "etiqueta etapa")
        M["steps"][0]["initial"] = False
        comprobar(M, "inicial etapa")
        M["steps"][0]["kind"] = "enclosing"
        comprobar(M, "tipo etapa")
        M["steps"][0]["activation"] = True
        comprobar(M, "enlace activacion")
        M["steps"][0]["partial"] = "p1"
        comprobar(M, "parcial pertenencia etapa")
        M["names"]["p1"] = "Renombrado"
        comprobar(M, "nombre parcial etapa")
        M["steps"][0]["actions"][0]["text"][0]["t"] = "Q_ANCHA_XYZ"
        comprobar(M, "texto/ancho accion en sitio")
        M["steps"][0]["actions"][0]["cond"] = [{"t": "b"}]
        comprobar(M, "condicion accion")
        M["steps"][0]["actionLayout"] = "columna"
        comprobar(M, "actionLayout")
        M["steps"][0]["comment"] = "nuevo comentario etapa"
        comprobar(M, "comentario etapa")
        M["transitions"][0]["comment"] = "nuevo comentario trans"
        comprobar(M, "comentario transicion")
        M["transitions"][0]["orient"] = "derecha"
        comprobar(M, "orientacion transicion")
        M["transitions"][0]["showLabel"] = False
        comprobar(M, "etiqueta oculta transicion")
        M["transitions"][0]["cond"][0]["t"] = "a · b"
        comprobar(M, "condicion transicion en sitio")
        M["transitions"][0]["label"] = M["transitions"][1]["label"]
        comprobar(M, "transicion repetida")
        M["bars"][0]["ancho"] = 180.0
        comprobar(M, "barra")
        M.setdefault("linkStyles", {})["t1|s0|post"] = {"route": {"laneX": "-60"}}
        geo_enlaces.recalcular(M)
        comprobar(M, "estilo/recorrido enlace")
        M["enlaces"][0]["pts"][0] = (M["enlaces"][0]["pts"][0][0] + 10.0, M["enlaces"][0]["pts"][0][1])
        comprobar(M, "mutacion en sitio de enlace")
        aid = M["steps"][0]["actions"][0]["id"]
        comprobar(M, "seleccion accion", sel={f"accion:{aid}", "enlaceacc:s0"})
        comprobar(M, "parpadeo accion", naranja={aid})


class _BaseInterfazR5(unittest.TestCase):
    """Utilidades compartidas de comprobación de equivalencia contra el camino completo."""

    @classmethod
    def setUpClass(cls) -> None:
        try:
            import PySide6  # noqa: F401
        except ImportError:
            raise unittest.SkipTest("PySide6 no disponible")
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    def _construir_vista_referencia(self, e: Any) -> dict[str, Any]:
        from escritorio import orden_acciones
        from escritorio.diagrama import vista_con_comentarios
        from escritorio.edicion.utilidades import quitar_comillas_vista
        from escritorio.geometria import enlaces as geo_enlaces

        ed_ref = copy.deepcopy(e.ed.model)
        lay_ref = e.layout()
        v_ref = mod_view.Vista(
            ed_ref["id"], e.titulo, "", lambda: (ed_ref, lay_ref), e.opciones,
            hidden=e.ed.hidden_labels(), bars=copy.deepcopy(e._barras()),
            link_styles=copy.deepcopy(e.estilos_enlaces()), draft_actions=e._borradores(),
            action_layouts=e.ed.action_layouts(), comments=e.ed.comments(),
            orientations=e.ed.transition_orientations(),
        )
        M_ref = v_ref.model
        orden_acciones.aplicar_vista(M_ref, e.ed)
        if quitar_comillas_vista(M_ref):
            geo_enlaces.recalcular(M_ref)
        else:
            geo_enlaces.fijar(M_ref)
        M_ref["annotations"] = e.ed.annotations()
        return vista_con_comentarios(M_ref, ignorar_marcos=e._marcos_arrastrados())

    def _comprobar_todo(self, w: Any, momento: str) -> None:
        from escritorio import diagrama as mod_diagrama
        from escritorio.geometria import comentarios as geo_com, marcos as geo_marcos
        from tools import choque_escena

        choque_escena.comprobar(w, momento=momento)
        e = w.edicion
        M_actual = copy.deepcopy(_limpiar_internos(e.M))
        diags_actual = copy.deepcopy(e.diagnosticos())
        vars_actual = _snapshot_tabla_variables(w.variables)
        nav_actual = copy.deepcopy(w.navegacion.datos)
        lista_diag_actual = _snapshot_lista_diag(w.lista_diag)
        resumen_actual = w.l_resumen.text()
        sel_actual = w.l_sel.text()
        cajas_acc_actual = copy.deepcopy(w.diagrama.cajas_acciones)
        cajas_ord_actual = copy.deepcopy(w.diagrama.cajas_ordenes)
        prev_v, prev_r, prev_m = mod_view._CACHE_VISTA_ACTIVA, routing._CACHE_ACTIVA, mod_diagrama.Memoria.activa
        try:
            mod_view._CACHE_VISTA_ACTIVA = False
            routing._CACHE_ACTIVA = False
            mod_diagrama.Memoria.activa = False
            geo_com._CACHE_DISTRIBUIR.clear()
            geo_marcos._CACHE_CAJAS_PARCIALES.clear()
            M_ref = self._construir_vista_referencia(e)
            for campo in ("steps", "transitions", "bars", "enlaces", "partials", "draftActions"):
                self.assertEqual(M_actual.get(campo), M_ref.get(campo), f"{momento}: {campo}")
            w.variables._clave = ""
            w._diag_estado = None
            w._resumen_estado = None
            w._aviso_estado = None
            w.refrescar_edicion()
            self.assertEqual(vars_actual, _snapshot_tabla_variables(w.variables), f"{momento}: tabla variables")
            self.assertEqual(lista_diag_actual, _snapshot_lista_diag(w.lista_diag), f"{momento}: lista_diag")
            self.assertEqual(resumen_actual, w.l_resumen.text(), f"{momento}: l_resumen")
            self.assertEqual(sel_actual, w.l_sel.text(), f"{momento}: l_sel")
            w.navegacion._datos_pendientes = True
            self.assertEqual(nav_actual, w.navegacion.datos, f"{momento}: navegacion")
            self.assertEqual(diags_actual, e.diagnosticos(), f"{momento}: diagnosticos")
            self.assertEqual(len(cajas_acc_actual), len(w.diagrama.cajas_acciones), f"{momento}: cajas acciones")
            self.assertEqual(len(cajas_ord_actual), len(w.diagrama.cajas_ordenes), f"{momento}: cajas ordenes")
        finally:
            mod_view._CACHE_VISTA_ACTIVA = prev_v
            routing._CACHE_ACTIVA = prev_r
            mod_diagrama.Memoria.activa = prev_m

    def _punto_libre(self, e: Any) -> Any:
        from PySide6.QtCore import QPointF
        from escritorio.diagrama import posiciones

        pos = posiciones(e.M)
        x = max(p[0] for p in pos.values()) + 320.0
        y = min(p[1] for p in pos.values()) + 40.0
        return QPointF(round(x / 10) * 10, round(y / 10) * 10)

    def _soltar_enlace_desde_etapa(self, w: Any, sid: str, *, bombear_pasos: bool = True) -> None:
        from PySide6.QtCore import QPointF
        from escritorio.diagrama import anclas, elemento_en, posiciones
        from tools.entorno_v2_e0 import bombear

        e = w.edicion
        pos = posiciones(e.M)
        ancla = next(a for a in anclas(e.M, sid, pos) if a["lado"] == "abajo")
        origen = ancla["pos"]
        destino = None
        for dx, dy in ((0, 100), (150, 100), (-150, 100), (200, 60), (-200, 60)):
            cand = origen + QPointF(dx, dy)
            if elemento_en(e.M, cand) is None and e.accion_en(cand) is None and e.orden_en(cand) is None:
                destino = cand
                break
        self.assertIsNotNone(destino, "Sin hueco para soltar enlace")
        assert destino is not None
        e.prensar(origen)
        for k in range(1, 5):
            e.mover(origen + (destino - origen) * (k / 4))
        if bombear_pasos:
            bombear()
        e.soltar(destino)
        if bombear_pasos:
            bombear()


class EquivalenciaInterfazR5(_BaseInterfazR5):
    """Equivalencia incremental frente a completo tras cada operación y su deshacer/rehacer."""

    def _op_acciones(self, w: Any, etiqueta: str) -> None:
        from PySide6.QtCore import QPointF
        from tools.entorno_v2_e0 import bombear

        e = w.edicion
        accion = next(a for a in e.ed.model["actions"] if e.accion_en_id(a["id"]))
        cajas = [e.accion_en_id(a["id"]) for a in e.acciones(accion["stepRef"])]
        x, y, ancho, alto = max((k for k in cajas if k), key=lambda k: k["rect"][0] + k["rect"][2])["rect"]
        origen = QPointF(x + ancho, y + alto / 2)
        w.diagrama.centrar_en(origen)
        e.seleccionar([])
        e.prensar(origen)
        e.mover(origen + QPointF(50, 0))
        e.soltar(origen + QPointF(50, 0))
        bombear()
        self._comprobar_todo(w, f"{etiqueta}: anadir_accion")
        e.deshacer()
        bombear()
        self._comprobar_todo(w, f"{etiqueta}: deshacer anadir_accion")
        e.rehacer()
        bombear()
        self._comprobar_todo(w, f"{etiqueta}: rehacer anadir_accion")
        e.deshacer()
        bombear()

        datos_acc = dict(e.datos_accion(accion["id"]))
        salidas = [
            v["name"] for v in e.ed.model["variables"]
            if v.get("role") in ("output", "internal")
            and (v.get("type") or {}).get("kind") == "bool"
            and v["name"] != datos_acc.get("variable")
        ]
        if salidas:
            datos_acc["variable"] = salidas[0]
        else:
            datos_acc["condicion"] = "1"
        self.assertIsNone(e.cambiar_accion(accion["id"], datos_acc))
        bombear()
        self._comprobar_todo(w, f"{etiqueta}: cambiar_accion")
        e.deshacer()
        bombear()
        self._comprobar_todo(w, f"{etiqueta}: deshacer cambiar_accion")
        e.rehacer()
        bombear()
        self._comprobar_todo(w, f"{etiqueta}: rehacer cambiar_accion")
        e.deshacer()
        bombear()

    def _op_etapas_y_enlaces(self, w: Any, etiqueta: str) -> None:
        from tools.entorno_v2_e0 import bombear

        e = w.edicion
        sid_n = e.poner_etapa(self._punto_libre(e))
        self.assertIsNotNone(sid_n)
        bombear()
        self._comprobar_todo(w, f"{etiqueta}: crear_etapa")
        self._soltar_enlace_desde_etapa(w, sid_n, bombear_pasos=True)
        self._comprobar_todo(w, f"{etiqueta}: soltar_enlace")
        e.deshacer()
        bombear()
        self._comprobar_todo(w, f"{etiqueta}: deshacer soltar_enlace")
        e.rehacer()
        bombear()
        self._comprobar_todo(w, f"{etiqueta}: rehacer soltar_enlace")
        e.deshacer()
        bombear()
        e.seleccionar([sid_n])
        bombear()
        self.assertTrue(e.borrar())
        bombear()
        self._comprobar_todo(w, f"{etiqueta}: borrar_etapa")
        e.deshacer()
        bombear()
        self._comprobar_todo(w, f"{etiqueta}: deshacer borrar_etapa")
        e.rehacer()
        bombear()
        self._comprobar_todo(w, f"{etiqueta}: rehacer borrar_etapa")

    def _op_receptividad_y_arrastre(self, w: Any, etiqueta: str) -> None:
        from PySide6.QtCore import QPointF
        from escritorio.bloques import nuevo
        from escritorio.diagrama import posiciones
        from tools.entorno_v2_e0 import bombear

        e = w.edicion
        tid = e.ed.model["transitions"][0]["id"]
        w.editar_condicion(tid)
        bombear()
        w.props_activo().prog.lienzo.soltar((), nuevo("no"))
        bombear()
        self._comprobar_todo(w, f"{etiqueta}: cambiar_receptividad")
        e.deshacer()
        bombear()
        self._comprobar_todo(w, f"{etiqueta}: deshacer receptividad")
        e.rehacer()
        bombear()
        self._comprobar_todo(w, f"{etiqueta}: rehacer receptividad")
        e.deshacer()
        e.seleccionar([])
        w.flot.cerrar()
        bombear()

        sid_m = e.M["steps"][0]["id"]
        p0 = QPointF(*posiciones(e.M)[sid_m])
        w.diagrama.centrar_en(p0)
        e.seleccionar([])
        e.prensar(p0)
        for dx, dy in ((20, 0), (40, 20), (60, 20)):
            e.mover(p0 + QPointF(dx, dy))
            bombear()
            self._comprobar_todo(w, f"{etiqueta}: mover_fotograma ({dx},{dy})")
        e.soltar(p0 + QPointF(60, 20))
        bombear()
        self._comprobar_todo(w, f"{etiqueta}: mover_soltar")
        e.deshacer()
        bombear()
        self._comprobar_todo(w, f"{etiqueta}: deshacer mover_soltar")

    def _ejecutar_bateria(self, w: Any, etiqueta: str) -> None:
        self._op_acciones(w, etiqueta)
        self._op_etapas_y_enlaces(w, etiqueta)
        self._op_receptividad_y_arrastre(w, etiqueta)

    def test_equivalencia_ejemplo_pequeno(self) -> None:
        from tools.entorno_v2_e0 import GEMMA, bombear, ventana

        with ventana() as w:
            self.assertTrue(w.abrir_ruta(GEMMA))
            bombear()
            self._ejecutar_bateria(w, "guia_gemma")

    def test_equivalencia_examen_grande(self) -> None:
        if not EXAMEN_GRANDE.exists():
            self.skipTest("Examen grande no disponible en este clon")
        from tools.entorno_v2_e0 import bombear, ventana

        with ventana() as w:
            self.assertTrue(w.abrir_ruta(EXAMEN_GRANDE))
            bombear()
            self._ejecutar_bateria(w, "examen_grande")

    def test_equivalencia_linea_larga(self) -> None:
        if not LINEA_LARGA.exists():
            self.skipTest("Linea larga no disponible en este clon")
        from tools.entorno_v2_e0 import bombear, ventana

        with ventana() as w:
            self.assertTrue(w.abrir_ruta(LINEA_LARGA))
            bombear()
            self._ejecutar_bateria(w, "linea_larga")


class RafagasR5(_BaseInterfazR5):
    """Ráfagas sin esperar entre pasos: el estado final coincide con el camino completo."""

    def _rafaga_accion_y_play(self, w: Any, etiqueta: str) -> None:
        from PySide6.QtCore import QPointF
        from tools import choque_escena
        from tools.entorno_v2_e0 import bombear

        e = w.edicion
        sid = e.ed.model["steps"][0]["id"]
        salidas = [
            v["name"] for v in e.ed.model["variables"]
            if v.get("role") in ("output", "internal") and (v.get("type") or {}).get("kind") == "bool"
        ]
        self.assertTrue(salidas, "Se necesita al menos una variable booleana de salida o memoria")
        n_acciones_antes = len(e.ed.model["actions"])

        # Ráfaga 1a (acción completa): añadir acción -> deshacer -> rehacer -> Play, sin bombear entre pasos
        motivo = e.poner_accion(sid, {"tipo": "continua", "variable": salidas[0], "condicion": ""})
        self.assertIsNone(motivo)
        e.deshacer()
        e.rehacer()
        w.a_ejecutar.trigger()
        w.rt.stop()
        bombear()
        self.assertEqual(w.modo, "simular", f"{etiqueta}: Play tras ráfaga completa")
        self.assertEqual(len(e.ed.model["actions"]), n_acciones_antes + 1)
        choque_escena.comprobar_objetos(w, f"{etiqueta}: rafaga_play_simulando")
        choque_escena.comprobar_navegacion(w, f"{etiqueta}: rafaga_play_simulando")
        choque_escena.comprobar_huella(w, f"{etiqueta}: rafaga_play_simulando")
        choque_escena.comprobar_tablas(w, f"{etiqueta}: rafaga_play_simulando")
        choque_escena.comprobar_entradas(w, f"{etiqueta}: rafaga_play_simulando")
        choque_escena.comprobar_atajo(w, f"{etiqueta}: rafaga_play_simulando")
        w.a_ejecutar.trigger()
        bombear()
        self.assertEqual(w.modo, "editar")
        self._comprobar_todo(w, f"{etiqueta}: rafaga_accion_completa_tras_play")
        e.deshacer()
        bombear()

        # Ráfaga 1b (acción borrador desde el borde): añadir acción -> deshacer -> rehacer -> Play (bloquea)
        accion = next(a for a in e.ed.model["actions"] if e.accion_en_id(a["id"]))
        cajas = [e.accion_en_id(a["id"]) for a in e.acciones(accion["stepRef"])]
        x, y, ancho, alto = max((k for k in cajas if k), key=lambda k: k["rect"][0] + k["rect"][2])["rect"]
        origen = QPointF(x + ancho, y + alto / 2)
        avisos: list[str] = []
        with patch("escritorio.ventana.simulacion.avisar", side_effect=lambda _p, _t, txt: avisos.append(txt)):
            e.prensar(origen)
            e.mover(origen + QPointF(50, 0))
            e.soltar(origen + QPointF(50, 0))
            e.deshacer()
            e.rehacer()
            w.a_ejecutar.trigger()
        bombear()
        self.assertEqual(w.modo, "editar", f"{etiqueta}: Play debe bloquearse con acción borrador")
        self.assertTrue(avisos, f"{etiqueta}: Play bloqueado debe avisar")
        self.assertGreater(w.lista_diag.count(), 0, f"{etiqueta}: lista de errores debe reflejar el borrador")
        self._comprobar_todo(w, f"{etiqueta}: rafaga_accion_borrador_play_bloqueado")
        e.deshacer()
        bombear()

    def _rafaga_etapa_y_enlace(self, w: Any, etiqueta: str) -> None:
        from tools.entorno_v2_e0 import bombear

        e = w.edicion
        n_etapas_antes = len(e.ed.model["steps"])
        n_trans_antes = len(e.ed.model["transitions"])
        p = self._punto_libre(e)
        e.seleccionar([])

        # Ráfaga 2: crear etapa -> soltar enlace -> deshacer -> deshacer -> rehacer, sin bombear entre pasos
        sid = e.poner_etapa(p)
        self.assertIsNotNone(sid)
        self._soltar_enlace_desde_etapa(w, sid, bombear_pasos=False)
        e.deshacer()
        e.deshacer()
        e.rehacer()
        bombear()
        self.assertEqual(len(e.ed.model["steps"]), n_etapas_antes + 1)
        self.assertEqual(len(e.ed.model["transitions"]), n_trans_antes)
        self._comprobar_todo(w, f"{etiqueta}: rafaga_etapa_enlace")

    def test_rafagas_ejemplo_pequeno(self) -> None:
        from tools.entorno_v2_e0 import GEMMA, bombear, ventana

        with ventana() as w:
            self.assertTrue(w.abrir_ruta(GEMMA))
            bombear()
            self._rafaga_accion_y_play(w, "guia_gemma")
            self._rafaga_etapa_y_enlace(w, "guia_gemma")

    def test_rafagas_examen_grande(self) -> None:
        if not EXAMEN_GRANDE.exists():
            self.skipTest("Examen grande no disponible en este clon")
        from tools.entorno_v2_e0 import bombear, ventana

        with ventana() as w:
            self.assertTrue(w.abrir_ruta(EXAMEN_GRANDE))
            bombear()
            self._rafaga_accion_y_play(w, "examen_grande")
            self._rafaga_etapa_y_enlace(w, "examen_grande")


if __name__ == "__main__":
    unittest.main()
