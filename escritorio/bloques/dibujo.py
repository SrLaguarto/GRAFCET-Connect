"""Medidas, piezas, cajas y pintura de fichas del formulador (`Motor`)."""
from __future__ import annotations

from collections import Counter
from typing import Any, Callable

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPixmap, QPolygonF

from .. import estilo
from ..textos import elidir, nombre_tipo, numero
from .arbol import OP_ARIT, OP_VISIBLE, _SIMPLE, _cmp_solo_lectura, hijos, obtener
from .formulas import _atomo, _efectivo, etapa_visible
from .modificadores import MODIFICADORES, _rutas_lista, a_lista


# -- dibujo ------------------------------------------------------------------------------------------------
# Las fichas de la maqueta v3 (E8): una booleana es una ficha con chaflán de 45° y una barra de 4 px del color de su origen
# (entrada, salida, etapa o memoria); una numérica, una cápsula con su punto de origen; la comparación va entre corchetes; la
# constante, hundida; «temporizar», un contenedor discontinuo con su insignia (t/X, X/t); «y» y «o», contenedores sobrios con un
# conector de su color entre un operando y el siguiente. Cambia el dibujo, no el modelo: los huecos, las rutas y los bloques son
# los de siempre.
COLORES = {"entrada": estilo.ACENTO, "salida": estilo.SIMULACION, "interna": estilo.PAPEL_MEMORIA,
           "etapa": estilo.EDICION,
           "operador": "#486078", "comparacion": "#0369a1", "tiempo": "#b45309", "texto": "#6B7280", "error": estilo.ERROR,
           "y": "#16263a", "o": "#075985",
           "constante": "#4a5b6e"}
CATEGORIAS_BANDA = (("operador", "Operadores"), ("tiempo", "Temp."), ("comparacion", "Comp."),
                    ("constante", "Const."))
_PAPEL_CAT = {"input": "entrada", "output": "salida", "internal": "interna"}
PADX, PADX_PILA, PADV, GAP, FILA = 6, 6, 4, 6, 6
ALTO = 21
HUECO_W, HUECO_H = 34, 24
PAREN_W = 9
PAD_PAR, GAP_PAR = 7, 4
SANGRIA = {"no": 8, "sube": 8, "baja": 8, "temp": 8}
CHAFLAN = 5
BARRA = 5
RELLENO_FICHA = 7
ANCHO_MAX_FICHA = 240
R_PIEZA = 4
MARGEN = 12


def alto_ficha() -> int:
    """Alto de una ficha en el carril: 29 px a escala normal (maqueta 2.0.1)."""
    return 29 if estilo.ESCALA == "normal" else 31


def ficha_cadena(n: dict[str, Any] | None) -> tuple[list[str], dict[str, Any] | None] | None:
    """Si el bloque se dibuja como **una sola ficha** con sus modificadores: (los modificadores de fuera adentro, la variable o etapa de
    dentro o None si es un hueco pendiente). Solo si lleva como mucho un NOT y un flanco; con más (una fórmula guardada así) o sobre otra
    cosa que una variable o una etapa, se dibuja como contenedor. Un hueco sin modificadores no es una ficha."""
    mods: list[str] = []
    while n is not None and n["k"] in MODIFICADORES:
        mods.append(n["k"])
        n = n["a"]
    if (n is None and not mods) or (n is not None and n["k"] not in ("var", "etapa")):
        return None
    if mods.count("no") > 1 or sum(m != "no" for m in mods) > 1:
        return None
    return mods, n


class _Pieza:
    """Una pieza ya medida de un bloque: texto, desplegable o campo."""
    __slots__ = ("tipo", "clave", "texto", "vacio", "w", "h", "completo", "ruta", "extra")

    def __init__(self, tipo: str, clave: str, texto: str, vacio: bool, w: float, h: float, completo: str = "",
                 ruta: tuple | None = None, extra: Any = None) -> None:
        self.tipo, self.clave, self.texto, self.vacio, self.w, self.h = tipo, clave, texto, vacio, w, h
        self.completo = completo  # el texto entero, si el que se ve está recortado con «…» (sale en la ayuda emergente)
        self.ruta = ruta  # la ruta del bloque al que responde (si no es el de la caja que la contiene: una ficha con modificadores)
        self.extra = extra  # la letra de origen de una ficha con su color: (letra, color)


class _Caja:
    """Un bloque (o un hueco) ya medido, con sus piezas y cajas hijas colocadas dentro: (x, y, pieza o caja)."""

    def __init__(self, nodo: dict[str, Any] | None, ruta: tuple, w: float, h: float, cat: str = "") -> None:
        self.nodo, self.ruta, self.w, self.h, self.cat = nodo, ruta, w, h, cat
        self.items: list[tuple[float, float, Any]] = []
        self.fantasmas: list[tuple[QRectF, tuple, dict[str, Any]]] = []  # operaciones en línea: sin dibujo propio, pero con sitio
        self.sin_fondo = False  # no pinta su fondo (el de fuera ya los rodea): una operación dentro de un paréntesis
        self.forma = ""  # cómo se dibuja: ficha, hundida, capsula, pendiente, texto, y, o, temp, cadena, par, ar
        self.destino = ruta  # el sitio que recibe lo que se suelta encima (en una ficha con modificadores, la variable de dentro)
        self.mods: list[str] = []  # los modificadores de una ficha o de una cadena, de fuera adentro
        self.negada = ""  # una ficha con NOT: «todo» si la barra cubre también el flanco, «nombre» si solo la variable


class Motor:
    """Mide y dibuja bloques. Un bloque se dibuja en línea si cabe; si no, «y»/«o» apilan primer operando, rótulo y
    segundo operando, y los que envuelven ponen su hijo debajo, con sangría. `fuente()` da las variables
    {nombre: (papel, tipo)} y las etapas (en notación X) del modelo."""

    def __init__(self, fuente: Callable[[], tuple[dict[str, tuple[str, str]], list[str]]]) -> None:
        self.fuente = fuente
        self.vars: dict[str, tuple[str, str]] = {}
        self.etapas: list[str] = []
        self.resaltar_huecos = False  # los huecos vacíos de una fórmula a medias se remarcan (en gris azulado, no en rojo)
        # La letra de las fichas lleva su familia explícita: con `QFont()` (la de la plataforma) se medía con una y se pintaba con
        # otra (en el pintor, el dispositivo le pone la de la hoja de estilo) y el texto se salía de la ficha: «ʼin», «narch».
        self.f = QFont(estilo.FUENTE)
        self.f.setPixelSize(12)
        self.fb = QFont(self.f)
        self.fb.setBold(True)
        self.fs = QFont(self.f)  # el nombre de una variable: seminegrita, como la maqueta
        self.fs.setWeight(QFont.Weight.DemiBold)
        self.fm = QFont(estilo.FUENTE_MONO)  # cifras, insignias y campos
        self.fm.setPixelSize(12)
        self.fm.setBold(True)
        self.fg = QFont(self.fm)
        self.fg.setPixelSize(14)
        self.fp = QFont(self.fm)  # el paréntesis de un temporizador
        self.fp.setPixelSize(17)
        self.m, self.mb, self.ms = QFontMetricsF(self.f), QFontMetricsF(self.fb), QFontMetricsF(self.fs)
        self.mm, self.mg, self.mp = QFontMetricsF(self.fm), QFontMetricsF(self.fg), QFontMetricsF(self.fp)
        # la letra de cada estilo de texto suelto: (fuente, medidas, ancho extra de la caja que lo lleva)
        self._est = {"": (self.fb, self.mb, 0), "y": (self.fg, self.mg, 14), "o": (self.fg, self.mg, 14),
                     "barra": (self.fg, self.mg, 0), "pp": (self.fp, self.mp, 0), "br": (self.fg, self.mg, 0),
                     "op": (self.fg, self.mg, 14), "ins": (self.fm, self.mm, 12), "insw": (self.fm, self.mm, 12),
                     "pf": (self.fm, self.mm, 10), "pend": (self.fb, self.mb, 0), "const": (self.fg, self.mg, 0)}
        self.nat: dict[tuple, float] = {}
        self.conectores: list[tuple[QRectF, tuple, str, int]] = []
        self.botones = False  # sin botón «+»: las fichas se añaden directamente al carril
        self.fijo = False  # en el catálogo: fila plana (.var-row) sin chaflán ni desplegable
        self.activo: tuple | None = None
        self.seleccionados: set[tuple] = set()
        self.destino_par: tuple | None = None
        self.hover_ruta: tuple | None = None
        self.valor_modo: bool = False

    def reiniciar(self) -> None:
        self.vars, self.etapas = self.fuente()
        self.nat = {}
        self.recortadas: list[tuple[QRectF, str]] = []  # (sitio, texto entero) de las piezas con el texto recortado
        self.conectores = []  # (sitio, ruta del contenedor, clave 'y'/'o'/'op', índice del conector)

    # -- qué lleva cada bloque
    def elementos(self, n: dict[str, Any]) -> list[tuple]:
        k = n["k"]
        visible = etapa_visible(n["n"]) if k == "etapa" else n.get("n")  # (una etapa se ve «X1», «X0fsd», como en la fórmula y en el dibujo)
        if k in ("var", "etapa", "vnum") and self.fijo and n["n"]:
            return [("txt", "", visible)]
        if k in ("var", "etapa"):
            return [("drop", "n", visible or "elegir")]
        if k == "const":
            return [("txt", "const", str(n["v"]))]
        if k in ("y", "o"):
            hs = hijos(n)
            out: list[tuple] = []
            for i, c in enumerate(hs):
                if i:
                    out.append(("txt", k, "·" if k == "y" else "+", i - 1))
                out.append(("hijo", c))
            return out
        if k in MODIFICADORES:  # una cadena de modificadores sobre algo que no es una variable: sus insignias y, a su lado, lo que modifica
            mods, _ = self._cadena(n)
            return [("mod", m, {"no": "NOT", "sube": "↑", "baja": "↓"}[m]) for m in mods] + [("hijo", ("a",) * len(mods))]
        if k == "temp":
            base = _efectivo(n["a"])
            parens = not (_atomo(base) or (base is not None and base["k"] in MODIFICADORES and _atomo(base["a"])))
            return ([("campo", "t1", n["t1"], "t1"), ("txt", "barra", "/")]
                    + ([("txt", "pp", "(")] if parens else []) + [("hijo", "a")] + ([("txt", "pp", ")")] if parens else [])
                    + [("txt", "barra", "/"), ("campo", "t2", n["t2"], "t2")])
        if k == "cmp":
            op_v = OP_VISIBLE.get(n["op"], n["op"])
            if _cmp_solo_lectura(n):
                izq_txt = n.get("izq") or (etapa_visible(n["n"]) if n.get("n") in self.etapas else n.get("n")) or "?"
                der_txt = numero(n.get("v") or "") or "0"
                return [("txt", "br", "["), ("txt", "ro", f"{izq_txt} {op_v} {der_txt}"), ("txt", "br", "]")]
            val_vis = numero(n.get("v") or "")
            tipo = self.vars.get(n["n"], ("", ""))[1]
            return [("txt", "br", "["), ("drop", "n", n["n"] or "elegir"), ("drop", "op", op_v),
                    ("campo", "v", val_vis, "Tiempo" if tipo == "duration" else "Núm"), ("txt", "br", "]")]
        if k == "num":
            return [("campo", "v", numero(n["v"]), "0")]
        if k == "vnum":
            return [("txt", "nom", n["n"] or "elegir")] if not self.fijo else [("txt", "", n["n"] or "elegir")]
        if k == "ar":
            return self._plano(n)[0]
        if k == "par":
            return [("paren", "izq", "("), ("hijo", "a"), ("paren", "der", ")")]
        return [("campo", "s", n["s"], "texto")]

    @staticmethod
    def _cadena(n: dict[str, Any] | None) -> tuple[list[str], dict[str, Any] | None]:
        """Los modificadores de fuera adentro y el bloque (o el hueco) que modifican."""
        mods: list[str] = []
        while n is not None and n["k"] in MODIFICADORES:
            mods.append(n["k"])
            n = n["a"]
        return mods, n

    def categoria(self, n: dict[str, Any]) -> str:
        k = n["k"]
        if k == "var":
            v = self.vars.get(n["n"]) if n["n"] else None
            if n["n"] and v is None:
                return "error"
            return _PAPEL_CAT.get(v[0] if v else n.get("papel"), "texto")
        if k == "etapa":
            return "etapa" if n["n"] is None or n["n"] in self.etapas else "error"
        if k == "cmp":
            return "error" if n["n"] and n["n"] not in self.vars else "comparacion"
        if k == "num":
            return "comparacion"
        if k == "vnum":
            v = self.vars.get(n["n"]) if n["n"] else None
            return "error" if n["n"] and v is None else _PAPEL_CAT.get(v[0], "texto") if v else "interna"
        if k == "ar":
            return "operador"
        if k == "temp":
            return "tiempo"
        if k == "const":
            return "constante"
        if k == "texto":
            return "error" if _SIMPLE.fullmatch(n["s"]) else "texto"
        return k if k in ("y", "o") else "operador"

    # -- medidas
    def pieza(self, e: tuple, maxw: float = 100000) -> _Pieza:
        tipo = e[0]
        if tipo == "txt":
            fuente, medidas, extra = self._est.get(e[1], self._est[""])
            vis = medidas.elidedText(e[2], Qt.TextElideMode.ElideRight, maxw) if maxw < 100000 else e[2]
            w = max(22.0, medidas.horizontalAdvance(vis) + extra) if e[1] in ("y", "o", "op") else medidas.horizontalAdvance(vis) + extra
            h = 22.0 if e[1] in ("y", "o", "op") else ALTO
            return _Pieza("txt", e[1], vis, False, w, h, e[2] if vis != e[2] else "",
                          extra=e[3] if len(e) > 3 else None)
        if tipo == "boton":
            return _Pieza("boton", e[1], e[2], False, 22, 22)
        if tipo == "mod":  # la insignia de un flanco (↑, ↓) o de una negación sobre una cadena
            return _Pieza("mod", e[1], e[2], False, max(19.0, self.mm.horizontalAdvance(e[2]) + 10), 19.0)
        if tipo == "paren":
            return _Pieza("paren", e[1], e[2], False, PAREN_W, 18)
        texto = e[2] or (e[3] if tipo == "campo" else "")
        vacio = tipo == "campo" and not e[2]
        if tipo == "campo":
            vis = self.mm.elidedText(texto, Qt.TextElideMode.ElideRight, max(maxw - 14, 20))
            min_w = 38.0 if e[1] in ("t1", "t2") else 40.0
            return _Pieza(tipo, e[1], vis, vacio, max(min_w, self.mm.horizontalAdvance(vis) + 12), ALTO, texto if vis != texto else "")
        metricas = self.mm if e[1] == "op" else self.ms
        extra = 14 if e[1] == "op" else 16
        vis = metricas.elidedText(texto, Qt.TextElideMode.ElideRight, max(maxw - extra, 20))
        return _Pieza(tipo, e[1], vis, vacio, metricas.horizontalAdvance(vis) + extra + (6 if e[1] == "op" else 0), ALTO,
                      texto if vis != texto else "")

    def natural(self, n: dict[str, Any] | None, ruta: tuple) -> float:
        if n is None:
            return HUECO_W
        if ruta not in self.nat:
            if n["k"] == "no" and n["a"] is not None and n["a"]["k"] in ("par", "temp", "cmp"):
                w = self.natural(n["a"], ruta + ("a",))
            elif n["k"] == "par":
                extra_caret = 8.0 if ruta == self.destino_par else 0.0
                inner_w = 22.0 if n["a"] is None else self.natural(n["a"], ruta + ("a",))
                w = 2 * PAD_PAR + 2 * PAREN_W + 2 * GAP_PAR + inner_w + extra_caret
            elif n["k"] in ("y", "o"):
                ops, cons = a_lista(n)
                rutas_ops = _rutas_lista(n, ())
                ws = [self.natural(op, ruta + ro) for op, ro in zip(ops, rutas_ops)]
                w = sum(ws) + len(cons) * 22.0 + GAP * (len(ws) + len(cons) - 1)
            elif n["k"] == "temp":
                w = self._caja_temp(n, ruta, 10 ** 6).w
            elif self._es_simple(n):
                w = self._caja_simple(n, ruta, 10 ** 6).w
            elif n["k"] == "ar":
                elems, _ = self._plano(n)
                ws = [self.natural(*self._sub(n, e[1], ruta)) if e[0] == "hijo" else self.pieza(e).w for e in elems]
                w = sum(ws) + GAP * (len(ws) - 1)
            else:
                ws = [self.natural(*self._sub(n, e[1], ruta)) if e[0] == "hijo" else self.pieza(e).w for e in self.elementos(n)]
                w = 2 * PADX + sum(ws) + GAP * (len(ws) - 1)
            self.nat[ruta] = w
        return self.nat[ruta]

    @staticmethod
    def _es_simple(n: dict[str, Any]) -> bool:
        """Si el bloque se dibuja como una ficha o una cápsula de una sola fila (sin bloques dentro)."""
        return n["k"] in ("const", "cmp", "num", "vnum", "texto") or ficha_cadena(n) is not None

    def _caja_lista(self, n: dict[str, Any], ruta: tuple, ancho: float) -> _Caja:
        """Flujo plano de operandos separados por botones conectores cuadrados `·` / `+` (sin caja contenedora)."""
        ops, cons = a_lista(n)
        rutas_ops = _rutas_lista(n, ())
        c = _Caja(n, ruta, 0, 0, self.categoria(n))
        c.forma = n["k"]
        c.sin_fondo = True
        partes: list[Any] = []
        interior = max(ancho, 40.0)
        for i, (op, ro) in enumerate(zip(ops, rutas_ops)):
            if i > 0:
                con_k = cons[i - 1]
                partes.append(self.pieza(("txt", con_k, "·" if con_k == "y" else "+", i - 1)))
            r_op = ruta + ro
            partes.append(self.caja(op, r_op, min(self.natural(op, r_op), interior)))
        lineas: list[list[Any]] = [[]]
        x = 0.0
        for p in partes:
            if lineas[-1] and x + p.w > interior:
                lineas.append([])
                x = 0.0
            lineas[-1].append(p)
            x += p.w + GAP
        y, derecha = 0.0, 0.0
        for linea in lineas:
            h = max(p.h for p in linea)
            x = 0.0
            for p in linea:
                c.items.append((x, y + (h - p.h) / 2, p))
                x += p.w + GAP
            derecha = max(derecha, x - GAP)
            y += h + FILA
        c.h, c.w = max(0.0, y - FILA), derecha
        return c

    def _caja_temp(self, n: dict[str, Any], ruta: tuple, ancho: float) -> _Caja:
        """Temporizador en ficha achaflanada: `[t1] / [hueco o expresión] / [t2]`."""
        alto = alto_ficha()
        base = n["a"]
        c = _Caja(n, ruta, 0, 0, "tiempo")
        c.forma = "ficha"
        p_t1 = self.pieza(("campo", "t1", n["t1"], "?" if n.get("pendiente") else "t1"))
        p_s1 = self.pieza(("txt", "barra", "/"))
        p_s2 = self.pieza(("txt", "barra", "/"))
        p_t2 = self.pieza(("campo", "t2", n["t2"], "?" if n.get("pendiente") else "t2"))
        fijo = 2 * RELLENO_FICHA + p_t1.w + p_s1.w + p_s2.w + p_t2.w + 12
        hijo = self.caja(base, ruta + ("a",), max(ancho - fijo, 40.0))
        partes = [p_t1, p_s1, hijo, p_s2, p_t2]
        c.h = max(alto, max(p.h for p in partes) + 6)
        x = float(RELLENO_FICHA)
        for p in partes:
            c.items.append((x, (c.h - p.h) / 2, p))
            x += p.w + 3
        c.w = x - 3 + RELLENO_FICHA
        return c

    def caja(self, n: dict[str, Any] | None, ruta: tuple, ancho: float) -> _Caja:
        if n is None:
            return _Caja(None, ruta, HUECO_W, HUECO_H)
        if n["k"] == "no" and n["a"] is not None and n["a"]["k"] in ("par", "temp", "cmp"):
            inner_k = n["a"]["k"]
            if inner_k == "par":
                c = self._caja_par(n["a"], ruta + ("a",), ancho)
            elif inner_k == "temp":
                c = self._caja_temp(n["a"], ruta + ("a",), ancho)
            else:
                c = self._caja_simple(n["a"], ruta + ("a",), ancho)
            for _x, _y, it in c.items:
                if isinstance(it, _Pieza) and it.ruta is None:
                    it.ruta = ruta + ("a",)
            c.ruta, c.nodo, c.negada = ruta, n, "todo"
            return c
        if n["k"] == "par":
            return self._caja_par(n, ruta, ancho)
        if n["k"] in ("y", "o"):
            return self._caja_lista(n, ruta, ancho)
        if n["k"] == "ar":
            return self._caja_ar(n, ruta, ancho)
        if n["k"] == "temp":
            return self._caja_temp(n, ruta, ancho)
        if self._es_simple(n):
            return self._caja_simple(n, ruta, ancho)
        elems = self.elementos(n)
        c = _Caja(n, ruta, 0, 0, self.categoria(n))
        c.forma = "cadena" if n["k"] in MODIFICADORES else n["k"]
        if n["k"] in MODIFICADORES:
            c.mods = self._cadena(n)[0]
        if self.natural(n, ruta) <= ancho:  # todo en una fila
            x, partes = PADX, []
            for e in elems:
                p = self.caja(*self._sub(n, e[1], ruta), self.natural(*self._sub(n, e[1], ruta))) if e[0] == "hijo" \
                    else self.pieza(e)
                partes.append((x, p))
                x += p.w + GAP
            c.h = max(p.h for _, p in partes) + 2 * PADV
            c.w = x - GAP + PADX
            c.items = [(x, (c.h - p.h) / 2, p) for x, p in partes]
            return c
        px = PADX_PILA
        interior = max(ancho - 2 * px, 40)
        sangria = SANGRIA.get(n["k"], 0)
        y, derecha, grupo = float(PADV), 0.0, []

        def vaciar() -> None:
            nonlocal y, derecha
            lineas: list[list[_Pieza]] = [[]]
            x = 0.0
            for p in grupo:
                if lineas[-1] and x + p.w > interior:
                    lineas.append([])
                    x = 0.0
                lineas[-1].append(p)
                x += p.w + GAP
            for linea in lineas:
                if not linea:
                    continue
                h, x = max(p.h for p in linea), float(px)
                for p in linea:
                    c.items.append((x, y + (h - p.h) / 2, p))
                    x += p.w + GAP
                derecha = max(derecha, x - GAP)
                y += h + FILA
            grupo.clear()
        for e in elems:
            if e[0] == "hijo":
                vaciar()
                h = self.caja(*self._sub(n, e[1], ruta), interior - sangria)
                c.items.append((px + sangria, y, h))
                derecha = max(derecha, px + sangria + h.w)
                y += h.h + FILA
            else:
                grupo.append(self.pieza(e, interior))
        vaciar()
        c.h, c.w = y - FILA + PADV, derecha + px
        return c

    def _caja_simple(self, n: dict[str, Any], ruta: tuple, ancho: float) -> _Caja:
        """Una ficha, constante, comparación, cápsula numérica o fila plana del catálogo."""
        k = n["k"]
        alto = 26 if self.fijo else alto_ficha()
        if k in MODIFICADORES or k in ("var", "etapa"):
            return self._caja_ficha(n, ruta, min(ancho, ANCHO_MAX_FICHA), alto)
        if k == "vnum":
            ancho = min(ancho, ANCHO_MAX_FICHA)
        if self.fijo and k == "vnum":  # fila plana del catálogo numérico (.var-row)
            c = _Caja(n, ruta, 0, alto, self.categoria(n))
            c.forma = "catalogo"
            nombre = n.get("n") or "elegir"
            tipo_raw = self.vars.get(nombre, ("", ""))[1]
            etiqueta_tipo = nombre_tipo(tipo_raw)
            ancho_tipo = (self.mb.horizontalAdvance(etiqueta_tipo) + 8) if etiqueta_tipo else 0.0
            x = 27.0
            disp = max(ancho - x - 8 - ancho_tipo, 24.0)
            vis = elidir(nombre, int(disp), self.m)
            p_nom = _Pieza("txt", "nom", vis, False, self.m.horizontalAdvance(vis), ALTO, nombre if vis != nombre else "")
            c.items.append((x, (alto - p_nom.h) / 2, p_nom))
            c.w = max(x + p_nom.w + 8 + ancho_tipo, ancho if ancho < 10 ** 5 else 0.0)
            if etiqueta_tipo:
                p_t = _Pieza("txt", "tagd", etiqueta_tipo, False, ancho_tipo - 4, ALTO, extra=(etiqueta_tipo, "#5b6b7d"))
                c.items.append((c.w - 6 - p_t.w, (alto - p_t.h) / 2, p_t))
            return c
        c = _Caja(n, ruta, 0, alto, self.categoria(n))
        elems = self.elementos(n)
        if k == "const":
            c.forma, x0 = "hundida", 11
        elif k == "cmp":
            c.forma, x0 = "ficha", RELLENO_FICHA
        elif k == "num":
            c.forma, x0 = "numconst", 4
        elif k == "vnum":
            c.forma, x0 = "capsula", 18  # punto azul + hueco
        else:
            c.forma, x0 = "texto", 6
        hueco = ancho - x0 - 10 if k == "vnum" else ancho - 2 * x0 - 6
        piezas = [self.pieza(e, max(hueco, 24) if k != "cmp" else 100000) for e in elems]
        x = float(x0)
        for p in piezas:
            c.items.append((x, (alto - p.h) / 2, p))
            x += p.w + (4 if k == "cmp" else 0)
        c.w = x - (4 if k == "cmp" else 0) + (x0 if k in ("const", "cmp", "texto", "num") else 10)
        return c

    def _caja_ficha(self, n: dict[str, Any], ruta: tuple, ancho: float, alto: float) -> _Caja:
        mods, hoja = self._cadena(n)
        destino = ruta + ("a",) * len(mods)
        c = _Caja(n, ruta, 0, alto, self.categoria(hoja) if hoja is not None else "operador")
        c.destino, c.mods = destino, mods
        flanco = next((m for m in mods if m != "no"), None)
        if hoja is None:
            c.forma = "pendiente"
            sufijo = " ".join({"no": "NOT", "sube": "↑", "baja": "↓"}[m] for m in mods)
            p1 = self.pieza(("txt", "pf", sufijo))
            p2 = self.pieza(("txt", "pend", "pulsa o arrastra variable…"), max(ancho - p1.w - 24, 40))
            c.items = [(8, (alto - p1.h) / 2, p1), (8 + p1.w + 6, (alto - p2.h) / 2, p2)]
            c.w = 8 + p1.w + 6 + p2.w + 8
            return c
        nombre = etapa_visible(hoja["n"]) if hoja["k"] == "etapa" else hoja["n"]
        if self.fijo and bool(hoja["n"]):  # catálogo izquierdo: fila plana (.var-row) sin chaflán ni letra derecha
            c.forma = "catalogo"
            x = 27.0  # 6 px margen + grip ⋮⋮ + 3 px barra + 7 px hueco
            disponible = max(ancho - x - 8, 24.0)
            vis = self.m.elidedText(nombre, Qt.TextElideMode.ElideRight, disponible)
            p = _Pieza("txt", "nom", vis, False, self.m.horizontalAdvance(vis), ALTO, nombre if vis != nombre else "", ruta=destino)
            c.items.append((x, (alto - p.h) / 2, p))
            c.w = max(x + p.w + 8, ancho if ancho < 10 ** 5 else 0.0)
            return c
        # Carril derecho: ficha achaflanada limpia (barra de color + opcional ↑/↓ + nombre sin letra E/S/M ni ▾)
        c.forma = "ficha"
        if "no" in mods:
            c.negada = "todo" if flanco is not None and mods.index("no") < mods.index(flanco) else "nombre"
        x = float(BARRA + RELLENO_FICHA)
        if flanco is not None:
            ins = _Pieza("mod", flanco, "↑" if flanco == "sube" else "↓", False, 19.0, 19.0, ruta=destino)
            c.items.append((x, (alto - ins.h) / 2, ins))
            x += ins.w + 5
        disponible = max(ancho - x - RELLENO_FICHA - 4, 20.0)
        texto = nombre or "elegir"
        vis = self.ms.elidedText(texto, Qt.TextElideMode.ElideRight, disponible)
        w = self.ms.horizontalAdvance(vis) + 2
        p = _Pieza("txt", "nom", vis, not nombre, w, ALTO, texto if vis != texto else "", ruta=destino, extra=("", COLORES.get(c.cat, estilo.TINTA)))
        c.items.append((x, (alto - p.h) / 2, p))
        c.w = x + p.w + RELLENO_FICHA + 2
        return c

    def _caja_par(self, n: dict[str, Any], ruta: tuple, ancho: float) -> _Caja:
        """Grupo `( … )` recursivo con tinte azulado suave, paréntesis altos y caret turquesa si es el destino activo."""
        clave = ruta + ("a",)
        es_dest = ruta == self.destino_par
        caret_w = 8.0 if es_dest else 0.0
        interior = max(ancho - 2 * PAD_PAR - 2 * PAREN_W - 2 * GAP_PAR - caret_w, 40)
        if n["a"] is None:
            h = _Pieza("boton", "vacio_par", "…", True, 22.0, 22.0)
            hw, hh = h.w, h.h
        else:
            h = self.caja(n["a"], clave, min(self.natural(n["a"], clave), interior))
            h.sin_fondo = True
            hw, hh = h.w, h.h
        alto = max(hh, 29.0) + 2 * PADV
        c = _Caja(n, ruta, 2 * PAD_PAR + 2 * PAREN_W + 2 * GAP_PAR + hw + caret_w, alto, self.categoria(n))
        c.forma = "par"
        items: list[tuple[float, float, Any]] = [
            (PAD_PAR, (alto - max(hh, 22.0)) / 2, _Pieza("paren", "izq", "(", False, PAREN_W, max(hh, 22.0))),
            (PAD_PAR + PAREN_W + GAP_PAR, (alto - hh) / 2, h),
        ]
        x_der = PAD_PAR + PAREN_W + 2 * GAP_PAR + hw
        if es_dest:
            items.append((x_der, (alto - 18.0) / 2, _Pieza("txt", "caret", "|", False, 4.0, 18.0)))
            x_der += caret_w
        items.append((x_der, (alto - max(hh, 22.0)) / 2, _Pieza("paren", "der", ")", False, PAREN_W, max(hh, 22.0))))
        c.items = items
        return c

    @staticmethod
    def _sub(n: dict[str, Any], clave: str | tuple, ruta: tuple) -> tuple[dict[str, Any] | None, tuple]:
        """El bloque (o hueco) de un hijo y su ruta. La clave es la del hijo, o un camino de claves (las operaciones
        aritméticas puestas en línea, ver `_plano`; los modificadores de una cadena)."""
        camino = clave if isinstance(clave, tuple) else (clave,)
        return obtener(n, camino), ruta + camino

    @staticmethod
    def _prec_ar(n: dict[str, Any]) -> int:
        return 5 if n["op"] in "+-" else 6

    def _plano(self, n: dict[str, Any]) -> tuple[list[tuple], list[tuple]]:
        """Los elementos de una operación aritmética, con puestas en línea las operaciones encadenadas que, escritas, no
        llevan paréntesis (la de la izquierda de igual o mayor precedencia, la de la derecha de mayor): `a - b + c` se ve
        «a − b + c», de izquierda a derecha, y no con bloques uno dentro de otro. Una que sí los lleva queda como un bloque
        dentro. Devuelve los elementos (`("hijo", camino)` o `("txt", "op", operador)`) y las operaciones en línea
        (camino, nodo, primer elemento, último + 1)."""
        elems: list[tuple] = []
        fantasmas: list[tuple] = []

        def rec(m: dict[str, Any], camino: tuple) -> None:
            pr, desde = self._prec_ar(m), len(elems)
            for clave, req in (("a", pr), ("b", pr + 1)):
                if clave == "b":
                    idx_op = sum(1 for x in elems if x[0] == "txt" and x[1] == "op")
                    elems.append(("txt", "op", OP_ARIT[m["op"]], idx_op))
                h = m[clave]
                if h is not None and h["k"] == "ar" and self._prec_ar(h) >= req:
                    rec(h, camino + (clave,))
                else:
                    elems.append(("hijo", camino + (clave,)))
            if camino:
                fantasmas.append((camino, m, desde, len(elems)))
        rec(n, ())
        return elems, fantasmas

    def _caja_ar(self, n: dict[str, Any], ruta: tuple, ancho: float) -> _Caja:
        """Flujo plano de operandos aritméticos separados por botones conectores (+, −, ×, ÷), sin caja externa."""
        elems, fantasmas = self._plano(n)
        c = _Caja(n, ruta, 0, 0, self.categoria(n))
        c.forma = "ar"
        c.sin_fondo = True
        interior = max(ancho, 40.0)
        partes: list[Any] = []
        for e in elems:
            if e[0] == "hijo":
                nodo, r = self._sub(n, e[1], ruta)
                partes.append(self.caja(nodo, r, min(self.natural(nodo, r), interior)))
            else:
                partes.append(self.pieza(e))
        unidades: list[list[int]] = []
        for i, e in enumerate(elems):
            if unidades and elems[unidades[-1][-1]][0] == "txt":
                unidades[-1].append(i)
            else:
                unidades.append([i])
        lineas: list[list[int]] = [[]]
        x = 0.0
        for u in unidades:
            ancho_u = sum(partes[i].w for i in u) + GAP * (len(u) - 1)
            if lineas[-1] and x + ancho_u > interior:
                lineas.append([])
                x = 0.0
            lineas[-1].extend(u)
            x += ancho_u + GAP
        rects: dict[int, tuple[float, float, float, float]] = {}
        y, derecha = 0.0, 0.0
        for linea in lineas:
            h = max(partes[i].h for i in linea)
            x = 0.0
            for i in linea:
                p = partes[i]
                c.items.append((x, y + (h - p.h) / 2, p))
                rects[i] = (x, y + (h - p.h) / 2, p.w, p.h)
                x += p.w + GAP
            derecha = max(derecha, x - GAP)
            y += h + FILA
        c.h, c.w = max(0.0, y - FILA), derecha
        for camino, nodo, desde, hasta in fantasmas:
            rs = [rects[i] for i in range(desde, hasta)]
            x0, y0 = min(r[0] for r in rs) - 3, min(r[1] for r in rs) - 2
            x1, y1 = max(r[0] + r[2] for r in rs) + 3, max(r[1] + r[3] for r in rs) + 2
            c.fantasmas.append((QRectF(x0, y0, x1 - x0, y1 - y0), ruta + camino, nodo))
        return c

    # -- registro de lo que hay en cada sitio (para el ratón)
    def registrar(self, c: _Caja, ox: float, oy: float, bloques: list, piezas: list) -> None:
        bloques.append((QRectF(ox, oy, c.w, c.h), c.ruta, c.nodo))
        bloques.extend((r.translated(ox, oy), ruta, nodo) for r, ruta, nodo in c.fantasmas)
        for x, y, it in c.items:
            if isinstance(it, _Caja):
                self.registrar(it, ox + x, oy + y, bloques, piezas)
                continue
            if it.completo:
                self.recortadas.append((QRectF(ox + x, oy + y, it.w, it.h), it.completo))
            if it.tipo == "txt" and it.clave in ("y", "o", "op") and isinstance(it.extra, int):
                self.conectores.append((QRectF(ox + x, oy + y, it.w, it.h), c.ruta, it.clave, it.extra))
            if it.tipo not in ("txt", "paren"):
                piezas.append((QRectF(ox + x, oy + y, it.w, it.h), it.tipo, it.ruta or c.ruta, it.clave))

    # -- dibujo
    @staticmethod
    def poligono_ficha(r: QRectF) -> QPolygonF:
        """El contorno de una ficha: un rectángulo con los cuatro vértices cortados a 45°."""
        ch = min(CHAFLAN, r.height() / 2, r.width() / 2)
        return QPolygonF([QPointF(r.left() + ch, r.top()), QPointF(r.right() - ch, r.top()), QPointF(r.right(), r.top() + ch),
                          QPointF(r.right(), r.bottom() - ch), QPointF(r.right() - ch, r.bottom()),
                          QPointF(r.left() + ch, r.bottom()), QPointF(r.left(), r.bottom() - ch), QPointF(r.left(), r.top() + ch)])

    @staticmethod
    def trazo_seleccion(p: QPainter, r: QRectF, grosor: float = 2.4) -> None:
        """El contorno de lo seleccionado o de donde caería lo que se arrastra: el trazo del acento."""
        p.setPen(QPen(QColor(estilo.ACENTO), grosor))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(r, 6, 6)

    def _fondo_hijo(self, padre: QColor | None) -> QColor:
        """Los contenedores anidados alternan dos fondos para distinguirse unos de otros."""
        return QColor(estilo.FONDO if padre is not None and QColor(padre) == QColor(estilo.SUPERFICIE_2) else estilo.SUPERFICIE_2)

    def pintar(self, p: QPainter, c: _Caja, ox: float, oy: float, padre: QColor | None = None,
               objetivo: tuple | None = None) -> None:
        r = QRectF(ox, oy, c.w, c.h)
        if c.nodo is None:
            if c.ruta != (0,):  # el hueco raíz vacío lo pinta AreaBloques._extra como `.rail-empty-hint`
                p.setPen(QPen(QColor(estilo.ACENTO if self.resaltar_huecos else estilo.BORDE_CONTROL), 1.8 if self.resaltar_huecos else 1.2,
                              Qt.PenStyle.DashLine))
                p.setBrush(QColor(estilo.ACENTO_SUAVE if self.resaltar_huecos else estilo.SUPERFICIE))
                p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), R_PIEZA, R_PIEZA)
        else:
            fondo = self._pintar_caja(p, c, r, padre)
            for x, y, it in c.items:
                if isinstance(it, _Caja):
                    self.pintar(p, it, ox + x, oy + y, fondo, objetivo)
                else:
                    self._pintar_pieza(p, it, QRectF(ox + x, oy + y, it.w, it.h), c)
        if objetivo is not None and (c.ruta == objetivo or c.destino == objetivo):  # el sitio donde caería lo que se arrastra
            self.trazo_seleccion(p, r.adjusted(-0.5, -0.5, 0.5, 0.5), 2.6)
        for fr, ruta, _ in c.fantasmas:  # una operación puesta en línea que recibiría lo arrastrado: se remarca su tramo
            if objetivo is not None and ruta == objetivo:
                self.trazo_seleccion(p, fr.translated(ox, oy), 2.6)

    def _estado_sel(self, ruta: tuple) -> str:
        """Estado visual de un bloque en el carril: 'multi', 'active' o ''."""
        if len(self.seleccionados) > 1 and ruta in self.seleccionados:
            return "multi"
        if ruta == self.activo or ruta in self.seleccionados:
            return "active"
        return ""

    def _pintar_caja(self, p: QPainter, c: _Caja, r: QRectF, padre: QColor | None) -> QColor | None:
        """El fondo y el contorno del bloque según el diseño 2.0.1."""
        forma, cat = c.forma, c.cat
        error = cat == "error"
        ra = r.adjusted(0.5, 0.5, -0.5, -0.5)
        sel = self._estado_sel(c.ruta)
        if forma == "catalogo":  # fila plana del catálogo izquierdo (.var-row)
            if c.ruta == self.hover_ruta:
                p.setPen(QPen(QColor("#cdd6e0"), 1))
                p.setBrush(QColor("#e4ecf3"))
                p.drawRoundedRect(ra, 4, 4)
            # grip ⋮⋮ (6 puntitos discretos)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#9aa9ba"))
            cy = r.center().y()
            for gx in (r.left() + 6.5, r.left() + 10.0):
                for gy in (cy - 3.5, cy, cy + 3.5):
                    p.drawEllipse(QPointF(gx, gy), 0.9, 0.9)
            # franja vertical de 3×14 px del color del origen
            p.setBrush(QColor(COLORES.get(cat, estilo.ACENTO)))
            p.drawRoundedRect(QRectF(r.left() + 17.5, cy - 7.0, 3.0, 14.0), 1.5, 1.5)
            return padre
        if forma in ("ficha", "hundida"):
            borde_col = (estilo.ERROR if error else "#075985" if sel == "multi"
                         else estilo.ACENTO if sel == "active" else "#aebfd1")
            fondo_col = (estilo.ERROR_FONDO if error else "#edf6fc" if sel == "multi"
                         else "#eef9f6" if sel == "active"
                         else "#f6f8fb" if forma == "hundida" else "#ffffff")
            p.setPen(QPen(QColor(borde_col), 1.5 if sel else 1.0))
            p.setBrush(QColor(fondo_col))
            contorno = self.poligono_ficha(ra)
            p.drawPolygon(contorno)
            # Franja lateral de color para variables y etapas booleanas
            if forma == "ficha" and c.nodo is not None and c.cat in ("entrada", "salida", "interna", "etapa"):
                camino = QPainterPath()
                camino.addPolygon(contorno)
                p.save()
                p.setClipPath(camino)
                p.fillRect(QRectF(r.left(), r.top(), BARRA, r.height()), QColor(COLORES[cat]))
                p.restore()
            if c.negada == "todo":  # barra superior sobre toda la ficha (NOT ↑x, NOT temp, NOT cmp)
                x_ini = r.left() + (BARRA + 5 if c.cat in ("entrada", "salida", "interna", "etapa") else 7)
                p.fillRect(QRectF(x_ini, r.top() + 3.0, max(4.0, r.right() - x_ini - 7.0), 1.8), QColor("#16263a"))
            return padre
        if forma == "numconst":  # constante numérica en el carril (`.num-const-wrap`)
            if sel:
                p.setPen(QPen(QColor("#075985" if sel == "multi" else estilo.ACENTO), 1.2))
                p.setBrush(QColor("#edf6fc" if sel == "multi" else "#eef9f6"))
                p.drawRoundedRect(ra, 14, 14)
            return padre
        if forma == "capsula":
            borde_col = (estilo.ERROR if error else "#075985" if sel == "multi"
                         else estilo.ACENTO if sel == "active" else "#96bdd6")
            fondo_col = (estilo.ERROR_FONDO if error else "#edf6fc" if sel == "multi"
                         else "#eef9f6" if sel == "active" else "#ffffff")
            p.setPen(QPen(QColor(borde_col), 1.5 if sel else 1.0))
            p.setBrush(QColor(fondo_col))
            p.drawRoundedRect(ra, 14, 14)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(COLORES.get(cat, estilo.TINTA_2)))
            p.drawEllipse(QPointF(r.left() + 10.5, r.center().y()), 3.0, 3.0)
            return padre
        if forma == "pendiente":
            p.setPen(QPen(QColor(estilo.ACENTO), 1.5, Qt.PenStyle.DashLine))
            p.setBrush(QColor(estilo.ACENTO_SUAVE))
            p.drawRoundedRect(ra, R_PIEZA, R_PIEZA)
            return padre
        if forma == "texto":
            p.setPen(QPen(QColor(estilo.ERROR if error else "#aebfd1"), 1))
            p.setBrush(QColor(estilo.ERROR_FONDO if error else "#f6f8fb"))
            p.drawRoundedRect(ra, R_PIEZA, R_PIEZA)
            return padre
        if c.sin_fondo:
            return padre
        if forma == "par":  # grupo entre paréntesis recursivo (`.paren-group`)
            es_dest = c.ruta == self.destino_par or (c.nodo is not None and c.nodo["k"] == "no" and c.ruta + ("a",) == self.destino_par)
            odd = padre is not None and padre == QColor(232, 240, 248, 184)
            if sel == "multi":
                fondo = QColor(232, 244, 252, 217)
                borde_col = "#075985"
            elif es_dest:
                fondo = QColor(235, 248, 246, 204)
                borde_col = estilo.ACENTO
            elif sel == "active":
                fondo = QColor(235, 248, 246, 204)
                borde_col = estilo.ACENTO_OSCURO
            elif self.valor_modo:
                fondo = QColor(229, 242, 250, 184)
                borde_col = "#9bc0da"
            else:
                fondo = QColor(223, 234, 245, 199) if odd else QColor(232, 240, 248, 184)
                borde_col = "#9db3ca" if odd else "#b3c4d6"
            radio = 14 if self.valor_modo else 6
            p.setPen(QPen(QColor(borde_col), 1.6 if (sel or es_dest) else 1.0))
            p.setBrush(fondo)
            p.drawRoundedRect(ra, radio, radio)
            if c.negada == "todo":  # NOT ( … ): barra sólida de 2.8 px en el borde superior
                p.fillRect(QRectF(r.left() + 2, r.top(), r.width() - 4, 2.8), QColor("#16263a"))
            return fondo
        fondo = self._fondo_hijo(padre)
        p.setPen(QPen(QColor("#b3c4d6"), 1))
        p.setBrush(fondo)
        p.drawRoundedRect(ra, 6, 6)
        if forma == "cadena" and "no" in c.mods:
            p.fillRect(QRectF(r.left() + 3, r.top(), r.width() - 6, 2.8), QColor("#16263a"))
        return fondo

    def _pintar_pieza(self, p: QPainter, it: _Pieza, r: QRectF, c: _Caja | None = None) -> None:
        tinta, borde = QColor("#16263a"), QColor("#b5c4d4")
        centro = Qt.AlignmentFlag.AlignCenter
        if it.tipo == "txt" and it.clave == "caret":  # cursor vertical turquesa dentro de un ( … ) activo
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(estilo.ACENTO))
            p.drawRoundedRect(QRectF(r.left() + 0.5, r.top(), 2.5, r.height()), 1.2, 1.2)
            return
        if it.tipo == "txt" and it.clave == "tagd":  # tipo numérico (INT / DEC) a la derecha en el catálogo
            f = QFont(self.f)
            f.setPixelSize(10)
            f.setWeight(QFont.Weight.DemiBold)
            p.setFont(f)
            p.setPen(QColor(it.extra[1] if it.extra else "#5b6b7d"))
            p.drawText(r, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, it.texto)
            return
        if it.tipo == "txt" and it.clave == "nom":
            self._pintar_nombre(p, it, r, c, False)
            return
        if it.tipo == "txt":
            fuente = self._est.get(it.clave, self._est[""])[0]
            p.setFont(fuente)
            if it.clave in ("y", "o", "op"):  # botón conector cuadrado `.conn-btn` (`·`, `+`, `−`, `×`, `÷`)
                es_or = it.clave == "o"
                p.setPen(QPen(QColor("#93b5d1" if es_or else "#c1cedc"), 1))
                p.setBrush(QColor("#eef4fa" if es_or else "#e7eef5"))
                p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 4, 4)
                p.setPen(QColor("#075985" if es_or else "#16263a"))
            elif it.clave in ("ins", "insw", "pf"):
                aviso = it.clave == "insw"
                p.setPen(QPen(QColor(estilo.AVISO_BORDE), 1) if aviso else Qt.PenStyle.NoPen)
                p.setBrush(QColor(estilo.AVISO_FONDO if aviso else estilo.EDICION if it.clave == "ins" else estilo.SUPERFICIE))
                p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 3, 3)
                p.setPen(QColor(estilo.AVISO if aviso else "#FFFFFF" if it.clave == "ins" else estilo.TINTA))
            elif it.clave in ("barra", "pp", "br"):
                p.setPen(QColor("#5b6b7d"))
            elif it.clave == "pend":
                p.setPen(QColor(estilo.ACENTO_OSCURO))
            else:
                p.setPen(tinta)
            p.drawText(r, centro, it.texto)
            return
        if it.tipo == "paren":  # paréntesis curvos sobrios (`.paren-sym`)
            izq = it.clave == "izq"
            punta, panza = (r.right() - 2, r.left() + 1.5) if izq else (r.left() + 2, r.right() - 1.5)
            camino = QPainterPath(QPointF(punta, r.top() + 1))
            camino.cubicTo(QPointF(panza, r.top() + r.height() * 0.28), QPointF(panza, r.bottom() - r.height() * 0.28),
                           QPointF(punta, r.bottom() - 1))
            p.setPen(QPen(QColor("#5b6b7d"), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(camino)
            return
        if it.tipo == "boton":  # `…` dentro de un grupo vacío (`.paren-add`)
            p.setPen(QPen(QColor("#8fa0b3"), 1, Qt.PenStyle.DashLine))
            p.setBrush(QColor(255, 255, 255, 224))
            p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 4, 4)
            p.setFont(self.fb)
            p.setPen(QColor("#4a5b6e"))
            p.drawText(r, centro, it.texto)
            return
        if it.tipo == "mod":  # insignia turquesa `.mod-chip` (↑, ↓)
            p.setPen(QPen(QColor("#9fd4d0"), 1))
            p.setBrush(QColor("#e6f4f1"))
            p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 3, 3)
            p.setFont(self.fm)
            p.setPen(QColor(estilo.ACENTO_OSCURO))
            p.drawText(r, centro, it.texto)
            return
        if it.tipo == "campo":  # pastilla editable in-situ (`.inline-input`, discontinua cuando está vacía)
            es_num_cmp = c is not None and c.nodo is not None and c.nodo["k"] == "cmp" and it.clave == "v"
            pen_style = Qt.PenStyle.DashLine if it.vacio else Qt.PenStyle.SolidLine
            borde_c = QColor("#96bdd6") if es_num_cmp else borde
            fondo_c = QColor("#ffffff" if es_num_cmp else "#fafcff" if it.vacio else "#f4f7fa")
            p.setPen(QPen(borde_c, 1, pen_style))
            p.setBrush(fondo_c)
            p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), r.height() / 2, r.height() / 2)
            f = QFont(self.fm)
            f.setBold(not it.vacio)
            p.setFont(f)
            p.setPen(QColor("#7b8a9c" if it.vacio else "#16263a"))
            p.drawText(r.adjusted(4, 0, -4, 0), centro, it.texto)
            return
        if it.clave == "op":  # operador de comparación en pastilla azul (`.mini-badge.cmp`)
            p.setPen(QPen(QColor("#7dd3fc"), 1))
            p.setBrush(QColor("#e0f2fe"))
            p.drawRoundedRect(r.adjusted(0.5, 1.5, -0.5, -1.5), 3, 3)
            p.setFont(self.fm)
            p.setPen(QColor("#075985"))
            p.drawText(QRectF(r.left() + 2, r.top(), r.width() - 12, r.height()), centro, it.texto)
            p.setFont(self.f)
            p.setPen(QColor("#075985"))
            p.drawText(QRectF(r.right() - 12, r.top(), 10, r.height()), centro, "▾")
            return
        self._pintar_nombre(p, it, r, c, True)

    def _pintar_nombre(self, p: QPainter, it: _Pieza, r: QRectF, c: _Caja | None, desplegable: bool) -> None:
        """Nombre limpio (sin letra E/S/M); sobrerrayado si está negado y ▾ solo en desplegables de temp/cmp."""
        x = r.left()
        es_cat = c is not None and c.forma == "catalogo"
        p.setFont(self.f if es_cat else self.fs)
        p.setPen(QColor(estilo.ERROR if c is not None and c.cat == "error" and c.forma in ("ficha", "capsula") else "#16263a"))
        fin = r.right() - (14 if desplegable else 0)
        texto = QRectF(x, r.top(), max(fin - x, 1), r.height())
        p.drawText(texto, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, it.texto)
        if c is not None and c.negada == "nombre":  # barra superior solo sobre el nombre de la variable
            medidas = p.fontMetrics()
            ancho_texto = min(medidas.horizontalAdvance(it.texto), texto.width())
            ancho_barra = max(ancho_texto, medidas.horizontalAdvance("n"))
            p.fillRect(QRectF(x + (ancho_texto - ancho_barra) / 2, r.top() + 2.0, ancho_barra, 1.7), QColor("#16263a"))
        if desplegable:
            p.setFont(self.f)
            p.setPen(QColor("#64748b"))
            p.drawText(QRectF(r.right() - 14, r.top(), 12, r.height()), Qt.AlignmentFlag.AlignCenter, "▾")

    def pixmap(self, n: dict[str, Any], ancho: float = 240, dpr: float = 1.0) -> QPixmap:
        """El bloque tal como se ve, para llevarlo pegado al puntero al arrastrarlo."""
        self.reiniciar()
        c = self.caja(n, ("arrastre",), ancho)
        pm = QPixmap(round((c.w + 4) * dpr), round((c.h + 4) * dpr))
        pm.setDevicePixelRatio(dpr)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setOpacity(0.9)
        self.pintar(p, c, 2, 2)
        p.end()
        return pm


GUIA = "Pulsa o arrastra variables desde la paleta izquierda para construir la fórmula…"
_REJILLA: list[QPixmap] = []


def _rejilla() -> QPixmap:
    """El mosaico de 16 px con un punto sutil (`#fbfdff` + `#d5dfe9`), como `.block-rail`."""
    if not _REJILLA:
        pm = QPixmap(16, 16)
        pm.fill(QColor("#fbfdff"))
        p = QPainter(pm)
        p.setPen(QColor("#d5dfe9"))
        p.drawPoint(1, 1)
        p.end()
        _REJILLA.append(pm)
    return _REJILLA[0]
