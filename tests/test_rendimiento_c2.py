"""Pruebas de equivalencia exacta para la tanda C2 (trazado de enlaces en `grafcet/routing.py`).

Conserva copias literales de las funciones anteriores modificadas en `grafcet/routing.py`
(`_ancho_texto_aprox`, `_envolver_pts`, `_cuenta_choques_tramo`, `_contar_cortes`,
`_choques_fijos_y_filtros`, `_separar_lazos`) y verifica que `routing.enlaces(M)` produce
exactamente los mismos recorridos, puntos, tiradores, flechas y orden en:
- todos los ejemplos incluidos (`grafcet.examples.EJEMPLOS`);
- todos los `.grafnet` de `tests/`;
- «Examen grande (escalonado).grafnet», «Linea larga.grafnet» y «sintetico_300.grafnet»;
- secuencias de arrastre simuladas (20 posiciones en varias etapas con lazos de retorno,
  divergencias, barras y transiciones giradas de 5 puntos).
"""
from __future__ import annotations

import copy
import math
from pathlib import Path
import tempfile
import unittest
from typing import Any
from unittest import mock

from grafcet import routing
from grafcet.contenedor import extraer
from grafcet.examples import EJEMPLOS
from grafcet.persistence import open_project
from grafcet.routing import H, TALLO_T
from grafcet.view import Vista, layout_from_presentation

RAIZ = Path(__file__).resolve().parents[1]
EXAMEN = RAIZ / "artifacts" / "escena_examen" / "Examen grande (escalonado).grafnet"
LINEA_ART = RAIZ / "artifacts" / "escena_larga" / "Linea larga.grafnet"
SINTETICO_300 = RAIZ / "artifacts" / "v2_cierre" / "rendimiento_E37" / "sintetico_300.grafnet"


# --- Copias literales de las implementaciones anteriores de grafcet/routing.py ---

def _ancho_texto_aprox_anterior(segs: list[dict[str, Any]] | None, tam: float) -> float:
    if not segs:
        return 0.0
    txt = "".join(str(tok.get("t", "")) for tok in segs)
    total = 0.0
    for ch in txt:
        if ch in routing._ESTRECHOS_TXT:
            total += 0.38 * tam
        elif ch in routing._ANCHOS_TXT:
            total += 0.94 * tam
        elif "A" <= ch <= "Z":
            total += 0.74 * tam
        else:
            total += 0.56 * tam
    return float(math.ceil(total * 1.04))


def _envolver_pts_anterior(pts: list[tuple[float, float]]) -> tuple[float, float, float, float]:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _cuenta_choques_tramo_anterior(
    a: tuple[float, float],
    z: tuple[float, float],
    lista: list[tuple[str, bool, float, float, float, float]],
) -> int:
    n = 0
    for _i, _acc, l, t, r, b in lista:
        vertical = a[0] == z[0] and l < a[0] < r and max(min(a[1], z[1]), t) < min(max(a[1], z[1]), b)
        horizontal = a[1] == z[1] and t < a[1] < b and max(min(a[0], z[0]), l) < min(max(a[0], z[0]), r)
        if vertical or horizontal:
            n += 1
    return n


def _contar_cortes_anterior(
    pts: list[tuple[float, float]],
    e: dict[str, Any],
    fijos: list[dict[str, Any]],
    envolventes: dict[int, tuple[float, float, float, float]],
) -> int:
    encontrados = set()
    x0_, y0_, x1_, y1_ = _envolver_pts_anterior(pts)
    for otro in fijos:
        ox0, oy0, ox1, oy1 = envolventes[id(otro)]
        if ox1 < x0_ or ox0 > x1_ or oy1 < y0_ or oy0 > y1_:
            continue
        extremos = {e["tid"], e["sid"]} & {otro["tid"], otro["sid"]}
        for a, b in zip(pts, pts[1:]):
            if a == b:
                continue
            for c, d in zip(otro["pts"], otro["pts"][1:]):
                if c == d:
                    continue
                vertical = a[0] == b[0]
                otra_vertical = c[0] == d[0]
                if vertical != otra_vertical:
                    v, w, h, j = (a, b, c, d) if vertical else (c, d, a, b)
                    punto = (v[0], h[1])
                    en_v = min(v[1], w[1]) <= punto[1] <= max(v[1], w[1])
                    en_h = min(h[0], j[0]) <= punto[0] <= max(h[0], j[0])
                    if en_v and en_h:
                        if extremos and punto in pts and punto in otro["pts"]:
                            continue
                        encontrados.add(punto)
                elif not extremos:
                    eje, otro_eje = (1, 0) if vertical else (0, 1)
                    if a[otro_eje] == c[otro_eje]:
                        solapa = max(min(a[eje], b[eje]), min(c[eje], d[eje])) < min(
                            max(a[eje], b[eje]), max(c[eje], d[eje])
                        )
                        if solapa:
                            encontrados.add(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
    return len(encontrados)


def _choques_fijos_y_filtros_anterior(
    e: dict[str, Any],
    validas: list[tuple[str, bool, float, float, float, float]],
    pasos: dict[str, dict[str, Any]],
    borradores: dict[str, list[dict[str, Any]]],
    pos: dict[str, tuple[float, float]],
):
    orig = e["pts"]
    if len(orig) == 5:
        o0, _o1, o2, _o3, o4 = orig
        y_ent_i = o2[1]
        y_ent_d = routing._altura_entrada_segura(pasos, borradores, pos, e["sid"], o2[1])
        h_sal = [c for c in validas if c[3] < o0[1] < c[5]]
        h_ent_i = [c for c in validas if c[3] < y_ent_i < c[5]]
        h_ent_d = h_ent_i if y_ent_d == y_ent_i else [c for c in validas if c[3] < y_ent_d < c[5]]
        v_i = [c for c in validas if max(min(o0[1], y_ent_i), c[3]) < min(max(o0[1], y_ent_i), c[5])]
        v_d = v_i if y_ent_d == y_ent_i else [
            c for c in validas if max(min(o0[1], y_ent_d), c[3]) < min(max(o0[1], y_ent_d), c[5])
        ]
        fijo_i = _cuenta_choques_tramo_anterior((o4[0], y_ent_i), o4, validas)
        fijo_d = fijo_i if y_ent_d == y_ent_i else _cuenta_choques_tramo_anterior((o4[0], y_ent_d), o4, validas)

        def cuenta_5(x: float) -> int:
            der = x > o4[0] + H
            y_e = y_ent_d if der else y_ent_i
            h_e = h_ent_d if der else h_ent_i
            v_l = v_d if der else v_i
            n = fijo_d if der else fijo_i
            p1, p2, p3 = (x, o0[1]), (x, y_e), (o4[0], y_e)
            n += _cuenta_choques_tramo_anterior(o0, p1, h_sal) if x != o0[0] else 0
            n += _cuenta_choques_tramo_anterior(p1, p2, v_l) if o0[1] != y_e else 0
            n += _cuenta_choques_tramo_anterior(p2, p3, h_e) if x != o4[0] else 0
            return n

        return cuenta_5

    o0, o1, o2, o3, o4, o5 = orig
    y2, y3 = o2[1], o3[1]
    y3_d = routing._altura_entrada_segura(pasos, borradores, pos, e["sid"], y3) if e["rol"] == "post" else y3
    fijo_0 = _cuenta_choques_tramo_anterior(o0, o1, validas)
    fijo_i = fijo_0 + _cuenta_choques_tramo_anterior((o4[0], y3), o5, validas)
    fijo_d = fijo_i if y3_d == y3 else fijo_0 + _cuenta_choques_tramo_anterior((o4[0], y3_d), o5, validas)
    h1 = [c for c in validas if c[3] < y2 < c[5]] if o1[1] == y2 else validas
    h3_i = [c for c in validas if c[3] < y3 < c[5]]
    h3_d = h3_i if y3_d == y3 else [c for c in validas if c[3] < y3_d < c[5]]
    v_i = [c for c in validas if max(min(y2, y3), c[3]) < min(max(y2, y3), c[5])] if y2 != y3 else validas
    v_d = v_i if y3_d == y3 else (
        [c for c in validas if max(min(y2, y3_d), c[3]) < min(max(y2, y3_d), c[5])] if y2 != y3_d else validas
    )

    def cuenta_6(x: float) -> int:
        der = e["rol"] == "post" and x > o5[0] + H
        ye = y3_d if der else y3
        h3 = h3_d if der else h3_i
        vl = v_d if der else v_i
        n = fijo_d if der else fijo_i
        p2, p3, p4 = (x, y2), (x, ye), (o4[0], ye)
        if x != o1[0]:
            n += _cuenta_choques_tramo_anterior(o1, p2, h1)
        if y2 != ye:
            n += _cuenta_choques_tramo_anterior(p2, p3, vl)
        if x != o4[0]:
            n += _cuenta_choques_tramo_anterior(p3, p4, h3)
        return n

    return cuenta_6


def _separar_lazos_anterior(M, out, pos, circuitos):
    lazos = [e for e in out if routing._es_lazo_enrutable(e)]
    if not lazos:
        return
    ids = {e["id"] for e in lazos}
    fijos = [e for e in out if e["id"] not in ids]
    pasos = {s["id"]: s for s in M.get("steps", [])}
    trans_por_id = {t["id"]: t for t in M["transitions"]}
    borradores = routing._borradores_por_etapa(M)
    cajas = routing._cajas_obstaculos(M, pos, borradores)
    limites: dict[str, tuple[float, float]] = {}
    for ident, (x, _) in pos.items():
        k = circuitos[ident]
        izq, der = limites.get(k, (x, x))
        limites[k] = min(izq, x), max(der, x)
    for ident, es_acc, _l, _t, x, _b in cajas:
        k = circuitos[ident]
        izq, der = limites[k]
        limites[k] = izq, max(der, x - H if es_acc else x)
    cantidad: dict[str, int] = {}
    for e in lazos:
        k = circuitos[e["tid"]]
        cantidad[k] = cantidad.get(k, 0) + 1

    envolventes = {id(o): _envolver_pts_anterior(o["pts"]) for o in fijos}
    grupos_mapa: dict[tuple[Any, ...], list[dict[str, Any]]] = {}
    for e in lazos:
        clave = routing._clave_grupo_lazo(e, pos, circuitos, trans_por_id)
        grupos_mapa.setdefault(clave, []).append(e)

    def orden_grupo(item):
        grupo = item[1]
        max_span = max(max(p[1] for p in e["pts"]) - min(p[1] for p in e["pts"]) for e in grupo)
        min_id = min(e["id"] for e in grupo)
        return max_span, min_id

    for clave_g, grupo in sorted(grupos_mapa.items(), key=orden_grupo):
        k = circuitos[grupo[0]["tid"]]
        izquierda, derecha = limites[k]
        lado_pref = clave_g[4] if clave_g[0] == "post" else (
            "i" if grupo[0]["pts"][2][0] < min(grupo[0]["pts"][0][0], grupo[0]["pts"][-1][0]) else "d"
        )
        max_x = min(
            (pos[e["tid"]][0] - TALLO_T for e in grupo if e.get("orient") == "izquierda"),
            default=float("inf"),
        )
        min_x_lim = max(
            (pos[e["tid"]][0] + TALLO_T for e in grupo if e.get("orient") == "derecha"),
            default=float("-inf"),
        )
        iniciales = [e["pts"][1][0] if len(e["pts"]) == 5 else e["pts"][2][0] for e in grupo]
        crudos = list(iniciales) + [
            x for n in range(cantidad[k] + 2)
            for x in (izquierda - 70 - 26 * n, derecha + 70 + 26 * n)
        ]
        candidatos = list(dict.fromkeys(x for x in crudos if min_x_lim <= x <= max_x))
        if not candidatos:
            candidatos = [max_x if max_x < float("inf") else min_x_lim]

        if len(grupo) == 1:
            x_ref = iniciales[0]
        else:
            x_ref = izquierda - 70 if lado_pref == "i" else derecha + 70

        contadores = [
            _choques_fijos_y_filtros_anterior(
                e, routing._validas_para_enlace(e, cajas, pasos, borradores, pos), pasos, borradores, pos
            )
            for e in grupo
        ]
        choques_de = [sum(fn(x) for fn in contadores) for x in candidatos]
        minimo = min(choques_de)
        mejor = None
        for x, n in zip(candidatos, choques_de):
            if n != minimo:
                continue
            lista_pts = [routing._pts_candidato(e, x, pasos, borradores, pos) for e in grupo]
            cortes_tot = sum(_contar_cortes_anterior(pts, e, fijos, envolventes) for e, pts in zip(grupo, lista_pts))
            if lado_pref == "i":
                otro_lado = any(x >= min(e["pts"][0][0], e["pts"][-1][0]) for e in grupo)
            else:
                otro_lado = any(x <= max(e["pts"][0][0], e["pts"][-1][0]) for e in grupo)
            puntuacion = (n, cortes_tot, otro_lado, abs(x - x_ref))
            if mejor is None or puntuacion < mejor[0]:
                mejor = (puntuacion, lista_pts)
        for e, pts in zip(grupo, mejor[1]):
            e["pts"] = pts
            fijos.append(e)
            envolventes[id(e)] = _envolver_pts_anterior(pts)


def enlaces_anterior(M: dict[str, Any]) -> list[dict[str, Any]]:
    with (
        mock.patch.object(routing, "_CACHE_ACTIVA", False),
        mock.patch.object(routing, "_separar_lazos", _separar_lazos_anterior),
        mock.patch.object(routing, "_ancho_texto_aprox", _ancho_texto_aprox_anterior),
    ):
        return routing.enlaces(copy.deepcopy(M))


# --- Carga de modelos visuales del corpus ----------------------------------------

def _cargar_grafnet_visual(ruta: Path) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        extraer(ruta.read_bytes(), Path(tmp), b"0" * 32, "importar")
        proy = open_project(Path(tmp))
    doc = next(d for d in proy.documents.values() if d["family"] == "model")
    pres = next((d for d in proy.documents.values() if d["family"] == "presentation"), None)
    lay = layout_from_presentation(pres) if pres else None
    return Vista(doc["id"], ruta.stem, "", lambda: (doc, lay), {}, presentation=pres).model


def _modelos_ejemplos() -> list[tuple[str, dict[str, Any]]]:
    out = []
    for clave, (titulo, _desc, fn) in EJEMPLOS.items():
        mb, lay = fn()
        doc = copy.deepcopy(mb.doc if hasattr(mb, "doc") else mb)
        vista = Vista(doc["id"], titulo, "", lambda d=doc, l=lay: (d, l), {})
        out.append((f"ejemplo:{clave}", vista.model))
    return out


def _modelos_grafnet() -> list[tuple[str, dict[str, Any]]]:
    rutas = sorted((RAIZ / "tests").rglob("*.grafnet"))
    for extra in (EXAMEN, LINEA_ART, SINTETICO_300):
        if extra.exists():
            rutas.append(extra)
    return [(str(r.relative_to(RAIZ)), _cargar_grafnet_visual(r)) for r in rutas]


def _pasos_arrastre_20() -> list[tuple[int, int]]:
    return [
        (-20, 0), (-40, 0), (-80, 0), (-140, 0), (-200, 0),
        (20, 0), (60, 0), (120, 0), (180, 0), (260, 0),
        (0, -40), (0, -120), (0, -240), (0, 60), (0, 160),
        (-80, -120), (80, -160), (-100, 120), (120, 180), (-160, 220),
    ]


def _seleccionar_etapas_clave(M: dict[str, Any]) -> list[tuple[str, str]]:
    """Elige etapas con lazos de retorno, divergencias, barras y la primera etapa."""
    seleccion: list[tuple[str, str]] = []
    usados: set[str] = set()
    pasos_ids = {s["id"] for s in M["steps"]}

    def agregar(motivo: str, sid: str) -> None:
        if sid in pasos_ids and sid not in usados:
            usados.add(sid)
            seleccion.append((motivo, sid))

    # 1) Etapa destino de un lazo de retorno
    for e in M.get("links", []):
        if routing._es_lazo_enrutable(e) and e["sid"] in pasos_ids:
            agregar("lazo_retorno", e["sid"])
            break

    # 2) Etapa con divergencia (más de una transición saliente)
    salientes: dict[str, int] = {}
    for t in M["transitions"]:
        for sid in t.get("preDib", t["pre"]):
            salientes[sid] = salientes.get(sid, 0) + 1
    for sid, cnt in salientes.items():
        if cnt > 1:
            agregar("divergencia", sid)
            break

    # 3) Etapa conectada a una barra (o simultaneidad)
    for b in M.get("bars", []):
        for sid in list(b.get("arriba", ())) + list(b.get("abajo", ())):
            if sid in pasos_ids:
                agregar("barra", sid)
                break
        if any(m == "barra" for m, _ in seleccion):
            break
    if not any(m == "barra" for m, _ in seleccion):
        for t in M["transitions"]:
            if t.get("simulPre") or t.get("simulPost"):
                for sid in list(t.get("preDib", t["pre"])) + list(t.get("postDib", t["post"])):
                    if sid in pasos_ids and sid not in usados:
                        agregar("simultaneidad", sid)
                        break
            if any(m == "simultaneidad" for m, _ in seleccion):
                break

    # 4) Primera etapa disponible del modelo (o una etapa adicional distinta)
    for s in M["steps"]:
        if s["id"] not in usados:
            agregar("etapa_extra", s["id"])
            if len(seleccion) >= 4:
                break
    return seleccion


class EquivalenciaC2(unittest.TestCase):
    def _comparar(self, M: dict[str, Any], etiqueta: str) -> None:
        nuevo = routing.enlaces(copy.deepcopy(M))
        anterior = enlaces_anterior(M)
        self.assertEqual(nuevo, anterior, etiqueta)

    def test_equivalencia_todos_los_ejemplos(self) -> None:
        modelos = _modelos_ejemplos()
        self.assertGreater(len(modelos), 0)
        for nombre, M in modelos:
            with self.subTest(nombre):
                self._comparar(M, nombre)

    def test_equivalencia_corpus_grafnet_completo(self) -> None:
        modelos = _modelos_grafnet()
        nombres = {n for n, _ in modelos}
        self.assertTrue(any("Examen grande" in n for n in nombres), "falta Examen grande")
        self.assertTrue(any("Linea larga" in n for n in nombres), "falta Linea larga")
        self.assertTrue(any("sintetico_300" in n for n in nombres), "falta sintetico_300")
        for nombre, M in modelos:
            with self.subTest(nombre):
                self._comparar(M, nombre)

    def test_equivalencia_secuencia_arrastre_20_posiciones_examen_y_linea(self) -> None:
        desplazamientos = _pasos_arrastre_20()
        self.assertEqual(len(desplazamientos), 20)
        for etiqueta_proy, ruta in (("examen_grande", EXAMEN), ("linea_larga", LINEA_ART)):
            if not ruta.exists():
                continue
            M_base = _cargar_grafnet_visual(ruta)
            objetivos = _seleccionar_etapas_clave(M_base)
            self.assertGreaterEqual(len(objetivos), 3, etiqueta_proy)
            for motivo, sid in objetivos:
                idx = next(i for i, s in enumerate(M_base["steps"]) if s["id"] == sid)
                x0 = M_base["steps"][idx]["x"]
                y0 = M_base["steps"][idx]["y"]
                for paso_i, (dx, dy) in enumerate(desplazamientos):
                    M_mov = copy.deepcopy(M_base)
                    M_mov["steps"][idx]["x"] = x0 + dx
                    M_mov["steps"][idx]["y"] = y0 + dy
                    with self.subTest(proy=etiqueta_proy, motivo=motivo, sid=sid, paso=paso_i):
                        self._comparar(M_mov, f"{etiqueta_proy}:{motivo}:{paso_i}")

    def test_equivalencia_transiciones_giradas_5_puntos_acciones_y_carril_manual(self) -> None:
        """Cubre enlaces de 5 puntos (orient izquierda/derecha), acciones con marcas, borradores y laneX manual."""
        M_base: dict[str, Any] = {
            "steps": [
                {
                    "id": "s0", "x": 100, "y": 80, "partial": "g",
                    "actionLayout": "fila",
                    "actions": [
                        {
                            "kind": "continuous",
                            "text": [{"t": "Motor_principal"}],
                            "cond": [{"t": "Permiso"}],
                            "tmr": True,
                        }
                    ],
                },
                {"id": "s1", "x": 100, "y": 240, "partial": "g", "actions": []},
                {"id": "s2", "x": 320, "y": 160, "partial": "g", "actions": []},
                {"id": "s3", "x": 320, "y": 320, "partial": "g", "actions": []},
            ],
            "macros": [],
            "transitions": [
                {"id": "t0", "x": 100, "y": 160, "partial": "g", "pre": ["s0"], "post": ["s1"]},
                {"id": "t1", "x": 200, "y": 280, "partial": "g", "pre": ["s1"], "post": ["s0"], "orient": "izquierda"},
                {"id": "t2", "x": 260, "y": 300, "partial": "g", "pre": ["s1"], "post": ["s0"], "orient": "derecha"},
                {"id": "t3", "x": 320, "y": 240, "partial": "g", "pre": ["s2"], "post": ["s3"]},
                {"id": "t4", "x": 320, "y": 380, "partial": "g", "pre": ["s3"], "post": ["s2"]},
            ],
            "bars": [],
            "draftActions": [
                {
                    "id": "d1", "etapa": "s2", "kind": "stored", "trigger": "event",
                    "text": [{"t": "Alarma"}], "event": [{"t": "Fallo"}],
                }
            ],
            "linkStyles": {
                "t4|s2|post": {"route": {"laneX": "360", "exitY": "410", "entryY": "120"}},
            },
        }
        for paso_i, (dx, dy) in enumerate(_pasos_arrastre_20()):
            M_mov = copy.deepcopy(M_base)
            M_mov["steps"][0]["x"] += dx
            M_mov["steps"][0]["y"] += dy
            with self.subTest(paso=paso_i):
                self._comparar(M_mov, f"giradas_5pts:{paso_i}")

    def test_equivalencia_fotograma_arrastre_examen_grande(self) -> None:
        """Verifica fotogramas reales de `Edicion._fotograma` en Examen grande (20 posiciones)."""
        if not EXAMEN.exists():
            self.skipTest("Examen grande no disponible")
        try:
            from PySide6.QtCore import QPointF
            from escritorio.diagrama import posiciones as pos_diagrama
            from tools.entorno_v2_e0 import bombear, ventana
        except ImportError:
            self.skipTest("PySide6 no disponible")

        with ventana() as w:
            self.assertTrue(w.abrir_ruta(EXAMEN))
            bombear()
            e = w.edicion
            sid = e.ed.model["steps"][0]["id"]
            origen = QPointF(*pos_diagrama(e.M)[sid])
            e.prensar(origen)
            try:
                for paso_i, (dx, dy) in enumerate(_pasos_arrastre_20()):
                    e.mover(origen + QPointF(dx, dy))
                    with self.subTest(paso=paso_i, dx=dx, dy=dy):
                        self.assertEqual(e._vista_sin_distribuir["links"], enlaces_anterior(e._vista_sin_distribuir))
                        self.assertEqual(e.M["links"], enlaces_anterior(e.M))
            finally:
                e.arrastre = None


if __name__ == "__main__":
    unittest.main()
