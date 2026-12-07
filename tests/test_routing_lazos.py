"""Compara el trazado optimizado con el cálculo exhaustivo y comprueba la independencia de los circuitos."""
import copy
import json
import unittest
from pathlib import Path
from random import Random
from unittest import mock
from zipfile import ZipFile

from grafcet import routing
from grafcet.routing import H, SX
from grafcet.view import Vista, layout_from_presentation

REFERENCIA = Path(__file__).with_name("fixtures") / "referencia"


def _separar_lazos_exhaustivo(M, out, pos, circuitos):
    """Oráculo exhaustivo sin podas de `_separar_lazos` con las reglas de E19 (P3, P8, P9)."""
    lazos = [e for e in out if routing._es_lazo_enrutable(e)]
    if not lazos:
        return
    ids = {e["id"] for e in lazos}
    fijos = [e for e in out if e["id"] not in ids]
    pasos = {s["id"]: s for s in M.get("steps", [])}
    trans_por_id = {t["id"]: t for t in M["transitions"]}
    borradores = routing._borradores_por_etapa(M)
    cajas = routing._cajas_obstaculos(M, pos, borradores)

    def cortes_exhaustivo(pts, e):
        encontrados = set()
        for otro in fijos:
            extremos = {e["tid"], e["sid"]} & {otro["tid"], otro["sid"]}
            for a, b in zip(pts, pts[1:]):
                if a == b:
                    continue
                for c, d in zip(otro["pts"], otro["pts"][1:]):
                    if c == d:
                        continue
                    vertical, otra_vertical = a[0] == b[0], c[0] == d[0]
                    if vertical != otra_vertical:
                        v, w, h, j = (a, b, c, d) if vertical else (c, d, a, b)
                        punto = (v[0], h[1])
                        if min(v[1], w[1]) <= punto[1] <= max(v[1], w[1]) and min(h[0], j[0]) <= punto[0] <= max(h[0], j[0]):
                            if extremos and punto in pts and punto in otro["pts"]:
                                continue
                            encontrados.add(punto)
                    elif not extremos:
                        eje, otro_eje = (1, 0) if vertical else (0, 1)
                        if a[otro_eje] == c[otro_eje] and max(min(a[eje], b[eje]), min(c[eje], d[eje])) < min(max(a[eje], b[eje]), max(c[eje], d[eje])):
                            encontrados.add(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
        return len(encontrados)

    grupos = {}
    for e in lazos:
        clave = routing._clave_grupo_lazo(e, pos, circuitos, trans_por_id)
        grupos.setdefault(clave, []).append(e)

    def orden(item):
        grupo = item[1]
        return max(max(p[1] for p in e["pts"]) - min(p[1] for p in e["pts"]) for e in grupo), min(e["id"] for e in grupo)

    for clave_g, grupo in sorted(grupos.items(), key=orden):
        circuito = circuitos[grupo[0]["tid"]]
        xs = [x for ident, (x, _) in pos.items() if circuitos[ident] == circuito]
        izquierda = min(xs)
        derecha = max(xs + [c[4] - H if c[1] else c[4] for c in cajas if circuitos[c[0]] == circuito])
        cantidad = sum(circuitos[lazo["tid"]] == circuito for lazo in lazos)
        lado_pref = clave_g[4] if clave_g[0] == "post" else (
            "i" if grupo[0]["pts"][2][0] < min(grupo[0]["pts"][0][0], grupo[0]["pts"][-1][0]) else "d"
        )
        max_x = min((pos[e["tid"]][0] - routing.TALLO_T for e in grupo if e.get("orient") == "izquierda"), default=float("inf"))
        min_x_lim = max((pos[e["tid"]][0] + routing.TALLO_T for e in grupo if e.get("orient") == "derecha"), default=float("-inf"))
        iniciales = [e["pts"][1][0] if len(e["pts"]) == 5 else e["pts"][2][0] for e in grupo]
        crudos = list(iniciales) + [x for n in range(cantidad + 2) for x in (izquierda - 70 - 26 * n, derecha + 70 + 26 * n)]
        candidatos = list(dict.fromkeys(x for x in crudos if min_x_lim <= x <= max_x))
        if not candidatos:
            candidatos = [max_x if max_x < float("inf") else min_x_lim]
        x_ref = iniciales[0] if len(grupo) == 1 else (izquierda - 70 if lado_pref == "i" else derecha + 70)

        def puntuar(x):
            lista_pts = [routing._pts_candidato(e, x, pasos, borradores, pos) for e in grupo]
            choques = 0
            for e, pts in zip(grupo, lista_pts):
                for ident, es_acc, l, t, r, b in routing._validas_para_enlace(e, cajas, pasos, borradores, pos):
                    for a, z in zip(pts, pts[1:]):
                        if a == z:
                            continue
                        if (a[0] == z[0] and l < a[0] < r and max(min(a[1], z[1]), t) < min(max(a[1], z[1]), b)) or (
                            a[1] == z[1] and t < a[1] < b and max(min(a[0], z[0]), l) < min(max(a[0], z[0]), r)
                        ):
                            choques += 1
            cortes_tot = sum(cortes_exhaustivo(pts, e) for e, pts in zip(grupo, lista_pts))
            if lado_pref == "i":
                otro_lado = any(x >= min(e["pts"][0][0], e["pts"][-1][0]) for e in grupo)
            else:
                otro_lado = any(x <= max(e["pts"][0][0], e["pts"][-1][0]) for e in grupo)
            return (choques, cortes_tot, otro_lado, abs(x - x_ref)), lista_pts

        _, mejores_pts = min((puntuar(x) for x in candidatos), key=lambda v: v[0])
        for e, pts in zip(grupo, mejores_pts):
            e["pts"] = pts
            fijos.append(e)


def modelo_visual(nombre):
    with ZipFile(REFERENCIA / nombre) as z:
        modelo = next(json.loads(z.read(n)) for n in z.namelist() if n.startswith("model-"))
        presentacion = next(json.loads(z.read(n)) for n in z.namelist() if n.startswith("presentation-"))
    layout = layout_from_presentation(presentacion)
    return Vista(modelo["id"], "t", "", lambda: (modelo, layout), {}, presentation=presentacion).model


def barajar(M, azar, fuerza):
    """Una disposición distinta del mismo modelo: etapas y transiciones movidas por el plano a pasos de rejilla (retornos, cruces, carriles)."""
    for coleccion in ("steps", "macros", "transitions"):
        for x in M.get(coleccion, []):
            if azar.random() < 0.35:
                x["x"] = x["x"] + azar.choice((-1, 1)) * azar.randrange(0, fuerza, 10)
                x["y"] = x["y"] + azar.choice((-1, 1)) * azar.randrange(0, fuerza, 10)
    return M


class LazosIguales(unittest.TestCase):
    def comparar(self, M, etiqueta):
        nuevos = routing.enlaces(copy.deepcopy(M))
        with (
            mock.patch.object(routing, "_CACHE_ACTIVA", False),
            mock.patch.object(routing, "_separar_lazos", _separar_lazos_exhaustivo),
        ):
            antiguos = routing.enlaces(copy.deepcopy(M))
        self.assertEqual(nuevos, antiguos, etiqueta)
        return sum(1 for e in nuevos if len(e["pts"]) == 6)

    def test_SRUT01_los_recorridos_coinciden_con_el_calculo_exhaustivo_en_los_proyectos_de_referencia(self):
        """REQ-DAT-06: el cálculo optimizado y el exhaustivo coinciden en GEMMA y Linea larga."""
        for nombre in ("guia_gemma.grafnet", "linea_larga.grafnet"):
            with self.subTest(nombre):
                recorridos = self.comparar(modelo_visual(nombre), nombre)
                if nombre.startswith("linea"):
                    self.assertGreater(recorridos, 0)  # (GEMMA, tal como está, no tiene retornos: ahí solo importa que coincida)

    def test_SRUT02_los_recorridos_coinciden_con_disposiciones_al_azar(self):
        """REQ-DAT-06: lo mismo con disposiciones al azar de los dos proyectos (muchos retornos, cruces y carriles)."""
        for nombre, veces in (("guia_gemma.grafnet", 14), ("linea_larga.grafnet", 5)):
            M = modelo_visual(nombre)
            azar = Random(11)
            lazos = 0
            for k in range(veces):
                lazos += self.comparar(barajar(copy.deepcopy(M), azar, 400 if k % 2 else 900), (nombre, k))
            self.assertGreater(lazos, 0, nombre)

    def test_SRUT03_el_retorno_rodea_un_obstaculo_ajeno_solo_si_interfiere(self):
        obstaculo = {"id": "obstaculo", "x": 730, "y": 1200, "partial": "g"}
        modelo = {
            "steps": [{"id": "etapa", "x": 800, "y": 100, "partial": "g"}, obstaculo],
            "transitions": [{"id": "retorno", "x": 800, "y": 300, "partial": "g", "pre": [], "post": ["etapa"]}],
        }
        original, = routing.enlaces(modelo)
        self.assertEqual(original["pts"][2][0], obstaculo["x"] + SX)
        obstaculo["y"] = 200
        rodeo, = routing.enlaces(modelo)
        self.assertGreaterEqual(abs(rodeo["pts"][2][0] - (obstaculo["x"] + SX)), H)
        self.assertEqual((rodeo["pts"][0], rodeo["pts"][-1]), (original["pts"][0], original["pts"][-1]))


if __name__ == "__main__":
    unittest.main()
