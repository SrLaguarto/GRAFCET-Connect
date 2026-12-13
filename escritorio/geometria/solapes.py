"""Detección pura de solapes en un modelo de vista, sin dependencias de Qt ni de la ventana."""
from typing import Any, NamedTuple

from .acciones import colocadas
from .base import ANCHO_COMENTARIO, MedirComentario, MedirTexto, Rect, rect_marco
from .choques import BARRA_ALTO_MIN, elementos
from .enlaces import enlaces
from .indice_filas import IndiceFilas
from .marcos import ancestros_visuales, cajas_parciales
from .obstaculos import cruces_trazos, marcos_visibles, trazos


class PiezaSolape(NamedTuple):
    id: str
    tipo: str
    nombre: str


class Solape(NamedTuple):
    a: PiezaSolape
    b: PiezaSolape
    cajas: tuple[Rect, ...] = ()


def _medir_defecto(segs: list[dict[str, Any]] | None, tam: int, bold: bool = False) -> float:
    return sum(len(str(s.get("t", ""))) for s in (segs or ())) * tam * 0.55


def _medir_comentario_defecto(texto: str, ancho: float = ANCHO_COMENTARIO) -> tuple[float, float]:
    return min(ancho, max(20.0, len(texto) * 7.0)), 16.0


def _ascenso_defecto(tam: int, bold: bool = False) -> float:
    return float(tam) * 0.8


def _texto_accion(accion: dict[str, Any], nombres: dict[str, str]) -> str:
    txt = "".join(str(sg.get("t", "")) for sg in accion.get("text", ())).strip()
    if txt:
        return txt
    var = accion.get("variable")
    if var:
        return str(nombres.get(var, var))
    return ""


class _CatalogoPiezas:
    """Resuelve ID, tipo y nombre visible de cada pieza dibujada en `M`."""

    def __init__(self, M: dict[str, Any]) -> None:
        self.nombres = dict(M.get("names") or {})
        self.etapas = {s["id"]: s for s in M.get("steps", ())}
        self.macros = {m["id"]: m for m in M.get("macros", ())}
        self.transiciones = {t["id"]: t for t in M.get("transitions", ())}
        self.barras = {b["id"]: b for b in M.get("bars", ())}
        self.anotaciones = {n["id"]: n for n in M.get("annotations", ())}
        self.parciales = {p["id"]: p for p in M.get("partials", ())}
        self.borradores_enlace = {d["id"]: d for d in M.get("drafts", ())}
        self.rutas = {e["id"]: e for e in enlaces(M)}
        self.acciones: dict[str, tuple[dict[str, Any], str]] = {}
        for s in M.get("steps", ()):
            for a in s.get("actions", ()):
                self.acciones[a["id"]] = (a, s["id"])
        for d in M.get("draftActions", ()):
            self.acciones[d["id"]] = (d, d.get("etapa") or "")
        self._cache: dict[str, PiezaSolape] = {}

    def _nom(self, ident: str) -> str:
        if ident in self.nombres:
            return str(self.nombres[ident])
        for tabla in (self.etapas, self.macros, self.transiciones, self.parciales):
            if ident in tabla:
                return str(tabla[ident].get("label") or ident)
        if ident in self.barras:
            b = self.barras[ident]
            return str(b.get("label") or ("barra Y" if b.get("kind") == "Y" else "barra O"))
        return ident

    def pieza(self, ident: str, dueno: str = "") -> PiezaSolape:
        if ident in self._cache:
            return self._cache[ident]
        res = self._construir(ident, dueno)
        self._cache[ident] = res
        return res

    def _construir(self, ident: str, dueno: str) -> PiezaSolape:
        if ident.startswith("texto:"):
            tid = ident.partition(":")[2]
            return PiezaSolape(ident, "texto", f"texto de {self._nom(tid)}")
        if ident.startswith("coment:"):
            eid = ident.partition(":")[2]
            desc = f"la etapa {self._nom(eid)}" if eid in self.etapas else self._nom(eid)
            return PiezaSolape(ident, "comentario", f"comentario de {desc}")
        if ident in self.etapas:
            return PiezaSolape(ident, "etapa", f"etapa {self._nom(ident)}")
        if ident in self.macros:
            return PiezaSolape(ident, "macroetapa", f"macroetapa {self._nom(ident)}")
        if ident in self.transiciones:
            return PiezaSolape(ident, "transicion", f"transición {self._nom(ident)}")
        if ident in self.barras:
            return PiezaSolape(ident, "barra", self._nom(ident))
        if ident in self.anotaciones:
            return self._pieza_anotacion(ident, self.anotaciones[ident])
        if ident in self.parciales:
            p = self.parciales[ident]
            lbl = p.get("label") or self._nom(ident)
            nombre = f"recinto {lbl}" if p.get("kind") == "enclosure" else f"grafcet parcial {lbl}"
            return PiezaSolape(ident, "marco", nombre)
        if ident in self.acciones:
            return self._pieza_accion(ident, *self.acciones[ident], dueno)
        return self._pieza_trazo(ident)

    def _pieza_anotacion(self, ident: str, n: dict[str, Any]) -> PiezaSolape:
        if n.get("kind") == "image":
            nom = n.get("name")
            return PiezaSolape(ident, "imagen", f'imagen "{nom}"' if nom else "imagen")
        texto = str(n.get("text") or "").strip().splitlines()
        linea = texto[0][:30] if texto else ""
        return PiezaSolape(ident, "anotacion", f'anotación "{linea}"' if linea else "anotación")

    def _pieza_accion(self, ident: str, acc: dict[str, Any], etapa_id: str, dueno: str) -> PiezaSolape:
        sid = etapa_id or (dueno if dueno in self.etapas else "")
        es_forzado = acc.get("kind") == "force" or acc.get("tipo") == "forzado"
        tipo = "forzado" if es_forzado else "accion"
        base = "orden de forzado" if es_forzado else "acción"
        txt = _texto_accion(acc, self.nombres)
        cabeza = f'{base} "{txt}"' if txt else base
        if sid:
            return PiezaSolape(ident, tipo, f"{cabeza} de la etapa {self._nom(sid)}")
        return PiezaSolape(ident, tipo, f"{cabeza} suelta")

    def _pieza_trazo(self, ident: str) -> PiezaSolape:
        if ident in self.rutas:
            r = self.rutas[ident]
            tid, sid, rol = r["tid"], r["sid"], r["rol"]
            if rol == "barra":
                return PiezaSolape(ident, "enlace", f"enlace {self._nom(sid)} — {self._nom(tid)}")
            a, b = (sid, tid) if rol == "pre" else (tid, sid)
            return PiezaSolape(ident, "enlace", f"enlace {self._nom(a)} → {self._nom(b)}")
        if ident.startswith("enlaceacc:"):
            sid = ident.partition(":")[2]
            return PiezaSolape(ident, "enlace_acciones", f"enlace de acciones de la etapa {self._nom(sid)}")
        if ident.startswith("enlacegrupo:"):
            return PiezaSolape(ident, "enlace_acciones", "enlace de acciones sueltas")
        if ident.startswith("tallos:"):
            tid = ident.partition(":")[2]
            return PiezaSolape(ident, "tallo", f"tallo de {self._nom(tid)}")
        if ident in self.borradores_enlace:
            d = self.borradores_enlace[ident]
            return PiezaSolape(
                ident,
                "enlace_borrador",
                f"enlace en borrador {self._nom(d['from'])} → {self._nom(d['to'])}",
            )
        if ident.startswith("dependencia:"):
            partes = ident.split(":")
            if len(partes) == 3:
                nom = f"dependencia de {self._nom(partes[1])} → {self._nom(partes[2])}"
                return PiezaSolape(ident, "dependencia", nom)
            pid = partes[1]
            dueno = self.parciales.get(pid, {}).get("ownerStep")
            if dueno:
                return PiezaSolape(ident, "dependencia", f"dependencia de {self._nom(dueno)} → {self._nom(pid)}")
            return PiezaSolape(ident, "dependencia", f"dependencia de {self._nom(pid)}")
        return PiezaSolape(ident, "elemento", self._nom(ident))


def _registrar_par(
    encontrados: dict[tuple[tuple[str, str], tuple[str, str]], tuple[PiezaSolape, PiezaSolape, list[Rect]]],
    pa: PiezaSolape,
    pb: PiezaSolape,
    cajas: tuple[Rect, ...] | list[Rect],
) -> None:
    ka = (pa.tipo, pa.id)
    kb = (pb.tipo, pb.id)
    if ka <= kb:
        clave = (ka, kb)
        p1, p2 = pa, pb
    else:
        clave = (kb, ka)
        p1, p2 = pb, pa
    entrada = encontrados.get(clave)
    if entrada is None:
        encontrados[clave] = (p1, p2, list(cajas))
    else:
        entrada[2].extend(cajas)


def _solapes_solidos(activos, catalogo, encontrados) -> None:
    n_activos = len(activos)
    for idx in range(n_activos):
        i1, r1, d1, lim1 = activos[idx]
        prop1 = d1 or i1
        x1_der = lim1[2]
        for j in range(idx + 1, n_activos):
            i2, r2, d2, lim2 = activos[j]
            if lim2[0] >= x1_der:
                break
            if prop1 == (d2 or i2):
                continue
            if lim1[1] < lim2[3] and lim2[1] < lim1[3]:
                _registrar_par(encontrados, catalogo.pieza(i1, d1), catalogo.pieza(i2, d2), (r1, r2))


def _solapes_marcos(M, activos, marcos, cajas_p, catalogo, encontrados) -> None:
    indice_solidos: IndiceFilas[tuple[str, Rect, str, tuple[float, float, float, float]]] = IndiceFilas()
    for ident, rect, dueno, lim in activos:
        indice_solidos.agregar(lim[1], lim[3], (ident, rect, dueno, lim))
    for pid, contorno, _ in marcos:
        if not contorno.w or not contorno.h:
            continue
        clim = contorno.limites()
        for _, (ident, rect, dueno, lim) in indice_solidos.buscar(clim[1], clim[3]):
            if lim[0] >= clim[2] or lim[2] <= clim[0] or pid == (dueno or ident):
                continue
            _registrar_par(encontrados, catalogo.pieza(pid), catalogo.pieza(ident, dueno), (contorno, rect))
    marcos_con_borde = [
        (p["id"], cajas_p[p["id"]])
        for p in M.get("partials", ())
        if p.get("kind") != "expansion" and p["id"] in cajas_p
    ]
    ancestros = {pid: ancestros_visuales(M, pid) for pid, _ in marcos_con_borde}
    for i, (p1, b1) in enumerate(marcos_con_borde):
        r1 = rect_marco(b1)
        for p2, b2 in marcos_con_borde[i + 1:]:
            if p2 in ancestros[p1] or p1 in ancestros[p2]:
                continue
            r2 = rect_marco(b2)
            if r1.intersects(r2):
                _registrar_par(encontrados, catalogo.pieza(p1), catalogo.pieza(p2), (r1, r2))


def solapes_modelo(
    M: dict[str, Any],
    *,
    medir: MedirTexto | None = None,
    medir_comentario: MedirComentario | None = None,
    ascenso=None,
    acciones: list[dict[str, Any]] | None = None,
    uniones: list[dict[str, Any]] | None = None,
    dependencias: bool = False,
    alto_barra: float = BARRA_ALTO_MIN,
) -> list[Solape]:
    """Lista los pares de piezas del dibujo que se tapan (sin margen extra, excluyendo enlace sobre enlace)."""
    medir_fn = medir or _medir_defecto
    medir_com_fn = medir_comentario or _medir_comentario_defecto
    ascenso_fn = ascenso or _ascenso_defecto
    if acciones is None or uniones is None:
        uniones_calc: list[dict[str, Any]] = []
        acciones_calc = colocadas(M, medir_fn, uniones_calc)
        if acciones is None:
            acciones = acciones_calc
        if uniones is None:
            uniones = uniones_calc
    solidos = elementos(M, acciones, medir_fn, medir_com_fn, alto_barra)
    cajas_p = cajas_parciales(M, medir=medir_fn, medir_comentario=medir_com_fn) if M.get("partials") else {}
    marcos = list(marcos_visibles(M, cajas_p, medir_fn, ascenso_fn)) if cajas_p else []
    catalogo = _CatalogoPiezas(M)
    encontrados: dict[tuple[tuple[str, str], tuple[str, str]], tuple[PiezaSolape, PiezaSolape, list[Rect]]] = {}
    activos = sorted(
        ((ident, rect, dueno, rect.limites()) for ident, rect, dueno in solidos if rect.w and rect.h),
        key=lambda item: item[3][0],
    )
    _solapes_solidos(activos, catalogo, encontrados)
    if marcos:
        _solapes_marcos(M, activos, marcos, cajas_p, catalogo, encontrados)
    lista_trazos = trazos(M, uniones, dependencias, lambda: cajas_p)
    for trazo, ident, rect, dueno, cajas_trazo in cruces_trazos(solidos + marcos, lista_trazos):
        _registrar_par(
            encontrados,
            catalogo.pieza(trazo.id),
            catalogo.pieza(ident, dueno),
            [*cajas_trazo, rect],
        )
    return [Solape(a, b, tuple(dict.fromkeys(cajas))) for a, b, cajas in encontrados.values()]
