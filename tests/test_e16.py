"""Comentarios dentro de su recuadro, recuadros sin solapes y columnas con retornos/barras (E16)."""
import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from grafcet import routing
from test_dibujo_vista import QJS, QT, dibujar_con_js
from test_editor_cadenas import BaseQt

if QT:
    from PySide6.QtCore import QPointF
    from escritorio import diagrama as dg
    from escritorio.geometria import choques, comentarios, marcos, textos


def _nodos_svg(arbol):
    yield arbol
    for hijo in arbol.get("hijos", []):
        yield from _nodos_svg(hijo)


def _marcos_svg(arbol):
    salida = {}
    for nodo in _nodos_svg(arbol):
        cls = nodo["attrs"].get("class", "")
        if nodo["tag"] == "rect" and cls.startswith("frame"):
            a = nodo["attrs"]
            pid = a.get("data-parcial")
            x0 = float(a["x"])
            y0 = float(a["y"])
            salida[pid] = (x0, y0, x0 + float(a["width"]), y0 + float(a["height"]))
    return salida


def _medir_8px(segs, tam):
    return 8.0 * sum(len(s.get("t", "")) for s in (segs or ()))


def _medir_comentario_8px(texto):
    parrafos = f"\u201c{texto}\u201d".split("\n")
    lineas = []
    max_ancho = 0.0
    for par in parrafos:
        palabras = [p for p in par.split() if p]
        if not palabras:
            lineas.append("")
            continue
        linea = ""
        for pal in palabras:
            prueba = f"{linea} {pal}" if linea else pal
            if linea and 8.0 * len(prueba) > dg.ANCHO_COMENTARIO:
                max_ancho = max(max_ancho, 8.0 * len(linea))
                lineas.append(linea)
                linea = pal
            else:
                linea = prueba
        max_ancho = max(max_ancho, 8.0 * len(linea))
        lineas.append(linea)
    return max_ancho, float(max(1, len(lineas)) * 14)


def _son_anidados(M, a, b):
    return a in marcos.ancestros_visuales(M, b) or b in marcos.ancestros_visuales(M, a)


def _se_pisan(b1, b2, margen):
    return (
        b1["x0"] < b2["x1"] + margen
        and b2["x0"] < b1["x1"] + margen
        and b1["y0"] < b2["y1"] + margen
        and b2["y0"] < b1["y1"] + margen
    )


@unittest.skipUnless(QT, "requiere PySide6")
class BancoComentariosYMarcos(unittest.TestCase):
    def test_SE1601_todas_las_fuentes_sin_solapes_y_comentarios_dentro(self):
        """REQ-EDT-02, P-IMP-200: en todas las fuentes del banco ningún par de recuadros no anidados se toca
        ni queda a menos de MARGEN_SOLAPE, y todo comentario de etapa o transición queda dentro de su parcial."""
        from tools.banco_imagenes import _fuentes
        from tools.entorno_v2_e0 import ventana

        margen = choques.MARGEN_SOLAPE
        margen_com = textos.MARGEN_COMENTARIO
        comprobadas = 0
        with TemporaryDirectory() as tmp, ventana() as w:
            for fuente in _fuentes(Path(tmp)):
                comprobadas += 1
                with self.subTest(fuente=fuente.nombre):
                    if fuente.ruta:
                        self.assertTrue(w.abrir_ruta(fuente.ruta))
                    else:
                        w.cargar_ejemplo(fuente.clave)
                    M = w.edicion.M
                    cajas = dg.cajas_parciales(M)
                    pids = list(cajas)
                    for idx, p1 in enumerate(pids):
                        for p2 in pids[idx + 1:]:
                            if _son_anidados(M, p1, p2):
                                continue
                            self.assertFalse(
                                _se_pisan(cajas[p1], cajas[p2], margen - 1e-6),
                                f"{fuente.nombre}: {p1} {cajas[p1]} y {p2} {cajas[p2]} a menos de {margen}",
                            )
                    parcial_de = {s["id"]: s.get("partial") for s in M["steps"]}
                    parcial_de.update({t["id"]: t.get("partial") for t in M["transitions"]})
                    for ident, qr in dg.rects_comentarios(M):
                        pid = parcial_de.get(ident)
                        if not pid or pid not in cajas:
                            continue
                        b = cajas[pid]
                        self.assertGreaterEqual(qr.left(), b["x0"] + margen_com - 1e-6, f"{fuente.nombre} {ident}")
                        self.assertLessEqual(qr.right(), b["x1"] - margen_com + 1e-6, f"{fuente.nombre} {ident}")
                        self.assertGreaterEqual(qr.top(), b["y0"] + margen_com - 1e-6, f"{fuente.nombre} {ident}")
                        self.assertLessEqual(qr.bottom(), b["y1"] - margen_com + 1e-6, f"{fuente.nombre} {ident}")
        self.assertGreaterEqual(comprobadas, 10)

    def test_SE1602_linea_larga_retornos_conservan_distancia_a_su_columna(self):
        """REQ-EDT-02, P-IMP-200: en linea_larga cada transición de retorno conserva su distancia horizontal."""
        from tools.entorno_v2_e0 import FIXTURES, ventana

        with ventana() as w:
            self.assertTrue(w.abrir_ruta(FIXTURES / "referencia" / "linea_larga.grafnet"))
            M0 = w.edicion._vista_sin_distribuir
            M1 = w.edicion.M
        pos0 = dg.posiciones(M0)
        pos1 = dg.posiciones(M1)
        comprobadas = 0
        for t in M0["transitions"]:
            if t.get("orient") != "arriba":
                continue
            tid = t["id"]
            enlazados = [p for lado in ("pre", "post") for p in t.get(lado + "Dib", t.get(lado, [])) if p in pos0]
            xs0 = {pos0[p][0] for p in enlazados}
            if len(xs0) != 1:
                continue
            dist0 = next(iter(xs0)) - pos0[tid][0]
            xs1 = {pos1[p][0] for p in enlazados}
            self.assertEqual(len(xs1), 1, f"la columna de {t.get('label', tid)} se separó")
            dist1 = next(iter(xs1)) - pos1[tid][0]
            self.assertAlmostEqual(dist1, dist0, places=4, msg=f"{t.get('label', tid)} cambió distancia")
            comprobadas += 1
        self.assertGreaterEqual(comprobadas, 12)


@unittest.skipUnless(QT, "requiere PySide6")
class ColumnasEdicionYEquivalencia(BaseQt):
    def test_SE1603_barra_y_ramas_se_desplazan_con_la_columna(self):
        """REQ-EDT-02, P-IMP-200: una barra y las ramas que cuelgan de ella se mueven como bloque."""
        m = {
            "steps": [
                {"id": "s0", "label": "0", "x": 100, "y": 100, "actions": [],
                 "comment": "Comentario suficientemente largo para desplazar el bloque vecino"},
                {"id": "s1", "label": "1", "x": 220, "y": 100, "actions": []},
                {"id": "s2", "label": "2", "x": 220, "y": 240, "actions": []},
                {"id": "s3", "label": "3", "x": 340, "y": 240, "actions": []},
            ],
            "transitions": [
                {"id": "t1", "label": "t1", "x": 220, "y": 150, "pre": ["s1"], "post": [], "cond": []},
            ],
            "bars": [
                {"id": "b1", "kind": "Y", "x": 200, "y": 190, "ancho": 160, "arriba": ["t1"], "abajo": ["s2", "s3"]},
            ],
            "partials": [],
        }
        m["links"] = routing.enlaces(m)
        vista = comentarios.distribuir(m, _medir_8px, _medir_comentario_8px)
        dx_s1 = next(s for s in vista["steps"] if s["id"] == "s1")["x"] - 220
        dx_t1 = next(t for t in vista["transitions"] if t["id"] == "t1")["x"] - 220
        dx_b1 = next(b for b in vista["bars"] if b["id"] == "b1")["x"] - 200
        dx_s2 = next(s for s in vista["steps"] if s["id"] == "s2")["x"] - 220
        dx_s3 = next(s for s in vista["steps"] if s["id"] == "s3")["x"] - 340
        self.assertGreater(dx_s1, 0)
        self.assertEqual((dx_t1, dx_b1, dx_s2, dx_s3), (dx_s1, dx_s1, dx_s1, dx_s1))

    def test_SE1604_editar_comentario_crece_recuadro_aparta_vecino_y_vuelve(self):
        """REQ-EDT-02, P-IMP-200: alargar un comentario crece su recuadro y aparta al vecino;
        acortarlo lo devuelve."""
        _, e = self.vacio()
        g1 = e.poner_parcial(QPointF(260, 160))
        c1 = dg.cajas_parciales(e.M)[g1]
        s1 = e.poner_etapa(QPointF(c1["x0"] + 60, c1["y0"] + 60), inicial=True)
        c1 = dg.cajas_parciales(e.M)[g1]
        g2 = e.poner_parcial(QPointF(c1["x1"] + 120, 160))
        c2 = dg.cajas_parciales(e.M)[g2]
        s2 = e.poner_etapa(QPointF(c2["x0"] + 60, c2["y0"] + 60))

        cajas_ini = dg.cajas_parciales(e.M)
        layout_ini = copy.deepcopy(e.layout())
        self.assertLessEqual(cajas_ini[g1]["x1"] + choques.MARGEN_SOLAPE, cajas_ini[g2]["x0"] + 1e-6)

        e.poner_comentario(s1, "Comentario extenso que obliga a ensanchar el primer recuadro")
        cajas_largo = dg.cajas_parciales(e.M)
        self.assertGreater(cajas_largo[g1]["x1"], cajas_ini[g1]["x1"])
        self.assertGreater(cajas_largo[g2]["x0"], cajas_ini[g2]["x0"])
        self.assertGreaterEqual(cajas_largo[g2]["x0"] - cajas_largo[g1]["x1"], choques.MARGEN_SOLAPE - 1e-6)
        r_com = dict(dg.rects_comentarios(e.M))[s1]
        self.assertLessEqual(r_com.right(), cajas_largo[g1]["x1"] - textos.MARGEN_COMENTARIO + 1e-6)
        # La presentación solo cambia el comentario, no la posición guardada de s2.
        self.assertEqual(e.layout()[s2], layout_ini[s2])

        # Soltar un parcial nuevo sobre la zona ocupada por el comentario de g1 se rechaza por solape.
        punto_com = QPointF(r_com.center().x(), r_com.center().y())
        self.assertTrue(e._huella_ficha("parcial", punto_com))

        # Arrastrar g2 hacia la zona ocupada por el comentario de g1 también se rechaza por solape.
        e.seleccionar([g2])
        a = e._arrastre_grupo(g2, QPointF(cajas_largo[g2]["x0"], cajas_largo[g2]["y0"]), ([g2], None, False))
        self.assertIsNotNone(a)
        dx_malo = r_com.center().x() - cajas_largo[g2]["x0"]
        a["x"] = a["x0"] + dx_malo
        a["movido"] = True
        e.arrastre = a
        e._fotograma()
        self.assertTrue(e._hay_solape(a))
        e.arrastre = None
        e.reconstruir()

        e.poner_comentario(s1, "")
        cajas_fin = dg.cajas_parciales(e.M)
        self.assertAlmostEqual(cajas_fin[g1]["x1"], cajas_ini[g1]["x1"], places=4)
        self.assertAlmostEqual(cajas_fin[g2]["x0"], cajas_ini[g2]["x0"], places=4)

    @unittest.skipUnless(QJS, "requiere PySide6 con QtQml")
    def test_SE1605_equivalencia_escritorio_y_web_de_recuadros_con_comentarios_y_retornos(self):
        """REQ-EDT-02, P-IMP-200: escritorio y tools/dibujo.js calculan los mismos recuadros sin solapes."""
        m = {
            "steps": [
                {"id": "s1", "label": "1", "initial": True, "kind": "ordinary", "x": 140, "y": 100,
                 "partial": "G1", "actions": [], "comment": "Nota larga que ensancha G1 hacia la derecha"},
                {"id": "s2", "label": "2", "initial": False, "kind": "ordinary", "x": 140, "y": 220,
                 "partial": "G1", "actions": []},
                {"id": "s3", "label": "3", "initial": True, "kind": "ordinary", "x": 420, "y": 100,
                 "partial": "G2", "actions": [], "comment": "Nota de G2"},
                {"id": "s4", "label": "4", "initial": False, "kind": "ordinary", "x": 420, "y": 220,
                 "partial": "G2", "actions": []},
            ],
            "macros": [],
            "transitions": [
                {"id": "t1", "label": "t1", "x": 140, "y": 160, "partial": "G1",
                 "pre": ["s1"], "post": ["s2"], "cond": [{"t": "a"}], "showLabel": True},
                {"id": "t2", "label": "t2", "orient": "arriba", "x": 40, "y": 160, "partial": "G1",
                 "pre": ["s2"], "post": ["s1"], "cond": [{"t": "b"}], "showLabel": True},
                {"id": "t3", "label": "t3", "x": 420, "y": 160, "partial": "G2",
                 "pre": ["s3"], "post": ["s4"], "cond": [{"t": "c"}], "showLabel": True},
                {"id": "t4", "label": "t4", "orient": "arriba", "x": 320, "y": 160, "partial": "G2",
                 "pre": ["s4"], "post": ["s3"], "cond": [{"t": "d"}], "showLabel": True},
            ],
            "bars": [],
            "partials": [
                {"id": "G1", "label": "G1", "owner": None, "kind": "partial"},
                {"id": "G2", "label": "G2", "owner": None, "kind": "partial"},
            ],
            "names": {"G1": "G1", "G2": "G2"},
        }
        m["links"] = routing.enlaces(m)
        vista_py = comentarios.distribuir(m, _medir_8px, _medir_comentario_8px)
        cajas_py = marcos.cajas_parciales(vista_py, medir=_medir_8px, medir_comentario=_medir_comentario_8px)
        arbol_js = dibujar_con_js(copy.deepcopy(m), {}, dependencias=False)
        cajas_js = _marcos_svg(arbol_js)
        self.assertEqual(set(cajas_py), set(cajas_js))
        for pid in ("G1", "G2"):
            b = cajas_py[pid]
            py_tupla = (b["x0"], b["y0"], b["x1"], b["y1"])
            for v_py, v_js in zip(py_tupla, cajas_js[pid]):
                self.assertAlmostEqual(
                    v_py, v_js, places=3, msg=f"diferencia en {pid}: py={py_tupla} js={cajas_js[pid]}",
                )
        # Ningún solape entre G1 y G2, y t4 conserva la distancia de 100 a su columna en escritorio.
        self.assertGreaterEqual(cajas_py["G2"]["x0"] - cajas_py["G1"]["x1"], choques.MARGEN_SOLAPE - 1e-6)
        pos_py = dg.posiciones(vista_py)
        self.assertAlmostEqual(pos_py["s3"][0] - pos_py["t4"][0], 100.0, places=4)

    def test_SE1606_anidados_y_dependencias_recalculadas_tras_separar(self):
        """REQ-EDT-02, REQ-JER-05, P-IMP-200: hijos anidados no se pisan, el padre los rodea y las
        dependencias de recinto apuntan a las esquinas del recuadro desplazado."""
        m = {
            "steps": [
                {"id": "enc", "label": "0", "initial": True, "kind": "enclosing", "x": 100, "y": 80,
                 "partial": "P", "actions": [], "comment": "Comentario largo que hace crecer el parcial P"},
                {"id": "c1", "label": "1", "initial": True, "kind": "ordinary", "x": 100, "y": 240,
                 "partial": "H1", "actions": [], "comment": "Comentario largo en el hijo izquierdo"},
                {"id": "c2", "label": "2", "initial": True, "kind": "ordinary", "x": 260, "y": 240,
                 "partial": "H2", "actions": []},
                {"id": "r1", "label": "10", "initial": True, "kind": "ordinary", "x": 380, "y": 140,
                 "partial": "R", "actions": []},
            ],
            "macros": [],
            "transitions": [],
            "bars": [],
            "partials": [
                {"id": "P", "label": "P", "owner": None, "kind": "partial"},
                {"id": "H1", "label": "H1", "owner": "P", "kind": "partial"},
                {"id": "H2", "label": "H2", "owner": "P", "kind": "partial"},
                {"id": "R", "label": "R", "owner": "P", "kind": "enclosure", "ownerStep": "enc"},
            ],
            "names": {"P": "P", "H1": "H1", "H2": "H2", "R": "R", "enc": "0"},
        }
        m["links"] = routing.enlaces(m)
        vista = comentarios.distribuir(m, _medir_8px, _medir_comentario_8px)
        cajas = marcos.cajas_parciales(vista, medir=_medir_8px, medir_comentario=_medir_comentario_8px)
        # H1 y H2 no se pisan; ambos quedan dentro de P; P y R no se pisan (R no está anidado en P).
        self.assertGreaterEqual(cajas["H2"]["x0"] - cajas["H1"]["x1"], choques.MARGEN_SOLAPE - 1e-6)
        self.assertLessEqual(cajas["P"]["x0"], cajas["H1"]["x0"])
        self.assertGreaterEqual(cajas["P"]["x1"], cajas["H2"]["x1"])
        self.assertGreaterEqual(cajas["R"]["x0"] - cajas["P"]["x1"], choques.MARGEN_SOLAPE - 1e-6)
        # Dependencias del recinto R apuntan a las esquinas del R ya desplazado.
        pos = dg.posiciones(vista)
        trazos = marcos._dependencias_recinto(cajas["R"], *pos["enc"], inicial=True)
        destinos_x = {round(d[0], 3) for _, d in trazos}
        self.assertEqual(destinos_x, {round(cajas["R"]["x0"], 3)})


if __name__ == "__main__":
    unittest.main()
