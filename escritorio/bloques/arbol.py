"""Modelo puro del árbol de bloques: nodos, huecos y operaciones básicas sin Qt."""
from __future__ import annotations

import copy
import re
from typing import Any

from grafcet.expressions import CMP, FUNCS_EXPR, FUNCS_REF, KEYWORDS
from grafcet.timeutil import DURATION_LITERAL, DURATION_UNIT


# -- modelo: el árbol de bloques --------------------------------------------------------------------------
# Un nodo es un diccionario con su clase en "k"; un hueco es None:
#   var(n, papel)  etapa(n)  const(v)  y(a, b, c…)  o(a, b, c…)  no(a)  sube(a)  baja(a)  temp(t1, t2, a)
#   cmp(n, op, v)  par(a)  texto(s)  (lo que no se representa con bloques: aritmética, nombres que no existen)
# par(a) es un paréntesis de agrupación (P-IMP-46): se escribe «(…)» y solo agrupa, no cambia lo que significa.
# Solo el programador de valores de una acción (modo «valor», P-IMP-44): num(v)  vnum(n)  ar(op, a, b)
HIJOS = {"y": ("a", "b"), "o": ("a", "b"), "no": ("a",), "sube": ("a",), "baja": ("a",), "temp": ("a",),
         "ar": ("a", "b"), "par": ("a",)}
ENVUELVEN = frozenset(HIJOS)  # soltados sobre un hueco ocupado, el bloque que había entra en su primer hueco
HUECO = "__hueco__"  # nombre reservado con que se lee un «?» (hueco) del texto
OPERADORES_CMP = ("=", "!=", "<", "<=", ">", ">=")
OP_VISIBLE = {"=": "=", "!=": "≠", "<": "<", "<=": "≤", ">": ">", ">=": "≥"}
OP_ARIT = {"+": "+", "-": "−", "*": "×", "/": "÷"}  # operadores del programador de valores: texto escrito -> el que se ve
PAPEL = {"entrada": "input", "salida": "output", "interna": "internal"}  # categoría de la paleta -> papel
_SIMPLE = re.compile(r"[^\W\d]\w*(?:\.[^\W\d]\w*)*")
_RESERVADAS = KEYWORDS | set(FUNCS_REF) | set(FUNCS_EXPR) | {"delay"}
_DURACION = re.compile(rf"(\d+(?:[.,]\d+)?)\s*({DURATION_UNIT})?")
_TOP_PREC = {"or": 1, "and": 2, "not": 3, **{c: 4 for c in CMP.values()}}
AVISO_FLANCO_TEMP = (
    "Un flanco (↑a) no puede usarse en una temporización, "
    "ni a la conexión ni a la desconexión, porque dura un instante."
)


def _contiene_flanco(n: dict[str, Any] | None) -> bool:
    if n is None:
        return False
    if n["k"] in ("sube", "baja"):
        return True
    if n["k"] == "texto":
        s = n.get("s", "")
        return "↑" in s or "↓" in s or bool(re.search(r"\b(?:rise|fall)\s*\(", s))
    return any(_contiene_flanco(n[c]) for c in hijos(n))


def _es_dentro_de_temp(raiz: dict[str, Any] | None, ruta: tuple[str, ...]) -> bool:
    """True si `ruta` apunta dentro de la condición base (`a`) de un temporizador."""
    if raiz is None or not ruta:
        return False
    for k in range(1, len(ruta) + 1):
        if ruta[k - 1] != "a":
            continue
        try:
            padre = obtener(raiz, ruta[:k - 1])
        except KeyError:
            return False
        if padre is not None and padre["k"] == "temp":
            return True
    return False


TIEMPO_ETAPA = "tiempo_etapa"
TITULO_TIEMPOS = "Tiempos de etapa"


def operando(n: dict[str, Any], nombre: str | None, es_tiempo: bool) -> None:
    """Conserva una llamada explícita a elapsed cuando el nombre no puede abreviarse."""
    n["n"] = nombre
    if es_tiempo and nombre and nombre.startswith("elapsed("):
        n["explicito"] = True
    else:
        n.pop("explicito", None)


def _cmp_solo_lectura(n: dict[str, Any]) -> bool:
    """True si una comparación guardada excede `[variable | operador | número]` y se abre en solo lectura."""
    if n.get("izq"):
        return True
    v = (n.get("v") or "").strip()
    return bool(v) and not bool(re.fullmatch(rf"-?\d+(?:[.,]\d+)?|{DURATION_LITERAL}", v))


def nuevo(k: str, **campos: Any) -> dict[str, Any]:
    """Un bloque nuevo de la clase `k`, con sus huecos vacíos."""
    base: dict[str, Any] = {
        "var": {"n": None, "papel": "input"}, "etapa": {"n": None}, "const": {"v": 1}, "y": {"a": None, "b": None},
        "o": {"a": None, "b": None}, "no": {"a": None}, "sube": {"a": None}, "baja": {"a": None},
        "temp": {"t1": "3s", "t2": "", "a": None}, "cmp": {"n": None, "op": "=", "v": "0"}, "texto": {"s": ""},
        "num": {"v": "1"}, "vnum": {"n": None}, "ar": {"op": "+", "a": None, "b": None}, "par": {"a": None}}[k]
    return {"k": k, **copy.deepcopy(base), **campos}


def var(nombre: str | None, papel: str = "input") -> dict[str, Any]:
    return nuevo("var", n=nombre, papel=papel)


MAX_ENTRADAS = 26  # un «y» o un «o» llega a tantos huecos como letras (a…z)
_LETRAS = "abcdefghijKlmnopqrstuvwxyz"  # claves de operando; la «k» minúscula es la clase del nodo, no puede ser un hueco


def hijos(n: dict[str, Any] | None) -> tuple[str, ...]:
    """Las claves de los huecos de un bloque. Un «y» o un «o» tiene dos o más (a, b, c…), uno por operando."""
    if not n:
        return ()
    if n["k"] in ("y", "o"):
        out: list[str] = []
        for c in _LETRAS:
            if c not in n:
                break
            out.append(c)
        return tuple(out)
    return HIJOS.get(n["k"], ())


def obtener(raiz: dict[str, Any] | None, ruta: tuple[str, ...]) -> dict[str, Any] | None:
    """El nodo (o el hueco) que hay en `ruta`, una tupla de claves de hijo ("a", "b") desde la raíz."""
    n = raiz
    for c in ruta:
        if n is None or c not in hijos(n):
            raise KeyError(ruta)
        n = n[c]
    return n


def con_nodo(raiz: dict[str, Any] | None, ruta: tuple[str, ...], nodo: dict[str, Any] | None) -> dict[str, Any] | None:
    """Copia del árbol con `nodo` en `ruta` (la raíz, si la ruta es vacía)."""
    nodo = copy.deepcopy(nodo)
    if not ruta:
        return nodo
    r = copy.deepcopy(raiz)
    obtener(r, ruta[:-1])[ruta[-1]] = nodo
    return r


def primer_hueco(n: dict[str, Any] | None, ruta: tuple[str, ...] = ()) -> tuple[str, ...] | None:
    """Ruta del primer hueco vacío del nodo, en orden (primero «a», luego «b», y dentro de cada uno, sus huecos)."""
    for c in hijos(n):
        if n[c] is None:
            return ruta + (c,)
        h = primer_hueco(n[c], ruta + (c,))
        if h is not None:
            return h
    return None


def anadir_hueco(raiz: dict[str, Any] | None, ruta: tuple[str, ...]) -> dict[str, Any] | None:
    """Copia del árbol con otro hueco al final del «y» o el «o» que hay en `ruta` (sin cambio si no lo es o ya tiene
    MAX_ENTRADAS)."""
    nueva = copy.deepcopy(raiz)
    n = obtener(nueva, ruta)
    if n is None or n["k"] not in ("y", "o") or len(hijos(n)) >= MAX_ENTRADAS:
        return raiz
    n[_LETRAS[len(hijos(n))]] = None
    return nueva


def quitar_hueco(raiz: dict[str, Any] | None, ruta: tuple[str, ...], clave: str) -> dict[str, Any] | None:
    """Copia del árbol sin el hueco `clave` del «y» o el «o» de `ruta`, si está vacío y quedan al menos dos más: los de
    detrás pasan a ocupar su lugar. Si no se puede, sin cambio."""
    nueva = copy.deepcopy(raiz)
    n = obtener(nueva, ruta)
    if n is None or n["k"] not in ("y", "o") or clave not in hijos(n) or n[clave] is not None or len(hijos(n)) <= 2:
        return raiz
    cs = list(hijos(n))
    valores = [n[c] for c in cs if c != clave]
    for c in cs:
        del n[c]
    for c, v in zip(_LETRAS, valores):
        n[c] = v
    return nueva


_SENTINELA = {"k": "texto", "s": "\0retirado"}  # marca el sitio de un bloque que sale, mientras se coloca en otro


def _ruta_de(n: dict[str, Any] | None, objeto: dict[str, Any], ruta: tuple[str, ...] = ()) -> tuple[str, ...] | None:
    """La ruta del nodo `objeto` (por identidad) dentro de `n`."""
    if n is objeto:
        return ruta
    for c in hijos(n):
        r = _ruta_de(n[c], objeto, ruta + (c,))
        if r is not None:
            return r
    return None


def _buscar_marca(raiz: dict[str, Any] | None) -> dict[str, Any] | None:
    """El nodo marcado (el único con la sentinela) de un árbol."""
    if raiz is None:
        return None
    if raiz["k"] == "texto" and raiz["s"] == _SENTINELA["s"]:
        return raiz
    return next((x for x in (_buscar_marca(raiz[c]) for c in hijos(raiz)) if x is not None), None)


def _sin_marca(raiz: dict[str, Any] | None) -> dict[str, Any] | None:
    """Copia sin el sitio de la marca: su hueco desaparece si estaba en un «y» o un «o» de más de dos huecos; si no, queda
    vacío."""
    marca = _buscar_marca(raiz)
    ruta = None if marca is None else _ruta_de(raiz, marca)
    if ruta is None:
        return raiz
    vacio = con_nodo(raiz, ruta, None)
    return vacio if not ruta else quitar_hueco(vacio, ruta[:-1], ruta[-1])


def retirar(raiz: dict[str, Any] | None, ruta: tuple[str, ...]) -> dict[str, Any] | None:
    """Saca el bloque de `ruta`: si estaba en un «y» o un «o» de más de dos huecos, su hueco desaparece (nunca baja de
    dos); si no, queda su hueco vacío."""
    return _sin_marca(con_nodo(raiz, ruta, copy.deepcopy(_SENTINELA)))


def soltar_en_mas(raiz: dict[str, Any] | None, ruta: tuple[str, ...], nodo: dict[str, Any],
                  origen: tuple[str, ...] | None = None) -> dict[str, Any] | None:
    """Suelta un bloque sobre el «+» del «y» o el «o» de `ruta`: lo añade en un hueco nuevo al final. Con `origen`, el
    bloque ya estaba en el árbol y se mueve (se quita de allí); soltarlo sobre algo suyo no cambia nada."""
    base = raiz
    if origen is not None:
        if ruta[:len(origen)] == origen:
            return raiz
        nodo, base = obtener(raiz, origen), con_nodo(raiz, origen, copy.deepcopy(_SENTINELA))
    con_hueco = anadir_hueco(base, ruta)
    if con_hueco is base:
        return raiz
    puesto = con_nodo(con_hueco, ruta + (hijos(obtener(con_hueco, ruta))[-1],), nodo)
    return _sin_marca(puesto) if origen is not None else puesto


def soltar(raiz: dict[str, Any] | None, ruta: tuple[str, ...], nodo: dict[str, Any]) -> dict[str, Any] | None:
    """Suelta un bloque en un hueco o sobre un bloque. Un hueco vacío lo recibe. Sobre uno ocupado: si el bloque
    envuelve (no, ↑, ↓, temporizar, y, o) y tiene un hueco, el bloque que había entra en su primer hueco; si no, lo
    sustituye."""
    actual = obtener(raiz, ruta)
    nodo = copy.deepcopy(nodo)
    if actual is not None and nodo["k"] in ENVUELVEN:
        h = primer_hueco(nodo)
        if h is not None:
            nodo = con_nodo(nodo, h, actual)
    return con_nodo(raiz, ruta, nodo)


def quitar(raiz: dict[str, Any] | None, ruta: tuple[str, ...]) -> dict[str, Any] | None:
    """Quita el bloque (con lo que lleva dentro) y deja su hueco: los demás huecos no cambian de sitio."""
    return con_nodo(raiz, ruta, None)


def mover(raiz: dict[str, Any] | None, origen: tuple[str, ...], destino: tuple[str, ...]) -> dict[str, Any] | None:
    """Lleva el bloque de `origen` a `destino`; su hueco de origen desaparece si era de un «y» o un «o» de más de dos.
    Soltarlo sobre sí mismo o sobre algo suyo no cambia nada."""
    if destino[:len(origen)] == origen:
        return raiz
    marcada = con_nodo(raiz, origen, copy.deepcopy(_SENTINELA))
    return _sin_marca(soltar(marcada, destino, obtener(raiz, origen)))


def faltan(raiz: dict[str, Any] | None) -> int:
    """Cuántos huecos le faltan a la fórmula: los que `arbol_a_texto` escribe como «?» (huecos vacíos y fichas sin nombre). Sin fórmula
    (raíz vacía) no falta nada: no hay qué completar."""
    def cuenta(n: dict[str, Any] | None) -> int:
        if n is None:
            return 1
        k = n["k"]
        propio = (
            (k in ("var", "etapa", "vnum") and not n["n"])
            or (k == "cmp" and not n.get("izq") and (not n["n"] or not (n.get("v") or "").strip()))
            or (k == "texto" and not n["s"].strip())
        )
        tiempos = 2 if k == "temp" and n.get("pendiente") else 0
        return int(propio) + tiempos + sum(cuenta(n[c]) for c in hijos(n))
    return 0 if raiz is None else cuenta(raiz)


def con_texto(n: dict[str, Any] | None) -> bool:
    """Si el árbol tiene algún bloque de texto (para releerlo cuando cambian las variables)."""
    return n is not None and (n["k"] == "texto" or any(con_texto(n[c]) for c in hijos(n)))
