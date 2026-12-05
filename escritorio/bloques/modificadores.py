"""Modificadores (NOT, ↑, ↓), envolver/desenvolver y listas planas del formulador."""
from __future__ import annotations

import copy
from typing import Any

from .arbol import (
    ENVUELVEN,
    MAX_ENTRADAS,
    _LETRAS,
    con_nodo,
    hijos,
    nuevo,
    obtener,
    primer_hueco,
    retirar,
)


# -- modificadores (NOT, ↑, ↓), envolver y huecos pendientes: operaciones puras del formulador (E8) --------------------------
# NOT, ↑ y ↓ son nodos que envuelven a otro (`no`, `sube`, `baja`): no cambian el modelo ni lo que se escribe. Sobre una ficha se
# aplican en el orden en que se pulsan (`↑(NOT a)` es NOT y luego ↑; `NOT ↑a`, ↑ y luego NOT). Una «cadena» es el bloque con todos
# sus modificadores seguidos: la ficha que el usuario ve y a la que se aplican.
MODIFICADORES = ("no", "sube", "baja")


def cadena_modificadores(raiz: dict[str, Any] | None, ruta: tuple[str, ...]) -> tuple[tuple[str, ...], list[str]]:
    """La cadena de modificadores que contiene el bloque (o el hueco) de `ruta`: sube mientras el padre sea `no`, `sube` o `baja` y baja
    por los que lleva dentro. Devuelve la ruta del más externo y las clases de los modificadores de dentro afuera (vacía: el bloque no
    lleva ninguno). Desde cualquier eslabón de la cadena, o desde el bloque de dentro, da lo mismo; la ruta del bloque de dentro es
    `externa + ("a",) * len(mods)`."""
    while ruta and obtener(raiz, ruta[:-1])["k"] in MODIFICADORES:
        ruta = ruta[:-1]
    mods: list[str] = []
    n = obtener(raiz, ruta)
    while n is not None and n["k"] in MODIFICADORES:
        mods.append(n["k"])
        n = n["a"]
    return ruta, mods[::-1]


def alternar_modificador(raiz: dict[str, Any] | None, ruta: tuple[str, ...], clase: str) -> dict[str, Any] | None:
    """Pulsa NOT, ↑ o ↓ sobre la ficha de `ruta` (un bloque cualquiera, su cadena de modificadores o un hueco). NOT: si ya lo lleva, se
    quita; si no, se pone por fuera. Flanco: si ya lleva ese mismo, se quita; si lleva el otro, lo cambia (↑ por ↓) en su sitio; si no
    lleva ninguno, se pone por fuera. Sobre un hueco deja el modificador con su hueco (`NOT ?`). La ruta del bloque más externo no
    cambia. Una clase que no es modificador no hace nada. Devuelve un árbol nuevo."""
    if clase not in MODIFICADORES:
        return raiz
    externa, mods = cadena_modificadores(raiz, ruta)
    nueva = list(mods)
    if clase == "no":
        if "no" in nueva:
            nueva.remove("no")
        else:
            nueva.append("no")
    else:
        flancos = [i for i, m in enumerate(nueva) if m != "no"]
        if not flancos:
            nueva.append(clase)
        elif nueva[flancos[0]] == clase:
            del nueva[flancos[0]]
        else:
            nueva[flancos[0]] = clase
    nodo = obtener(raiz, externa + ("a",) * len(mods))
    for m in nueva:
        nodo = nuevo(m, a=copy.deepcopy(nodo))
    return con_nodo(raiz, externa, nodo)


def envolver(raiz: dict[str, Any] | None, ruta: tuple[str, ...], clase: str) -> dict[str, Any] | None:
    """Envuelve el bloque (o el hueco) de `ruta` en un bloque nuevo de `clase`, que lo lleva en su primer hueco: «Envolver ( … )»
    (`par`), «temporizar» (`temp`), NOT, ↑, ↓. Es lo que `soltar` hace con un bloque de esa clase sobre uno ocupado. Una clase sin
    huecos no hace nada."""
    envoltorio = nuevo(clase)
    h = primer_hueco(envoltorio)
    if clase not in ENVUELVEN or h is None:
        return raiz
    return con_nodo(raiz, ruta, con_nodo(envoltorio, h, obtener(raiz, ruta)))


def desenvolver(raiz: dict[str, Any] | None, ruta: tuple[str, ...]) -> dict[str, Any] | None:
    """«Quitar paréntesis», «Quitar retardo», quitar un modificador: el bloque de `ruta` (`par`, `temp`, `no`, `sube` o `baja`) se
    sustituye por el que lleva dentro, o por un hueco si estaba vacío. Con cualquier otro bloque no hace nada."""
    n = obtener(raiz, ruta)
    if n is None or n["k"] not in ("par", "temp", *MODIFICADORES):
        return raiz
    return con_nodo(raiz, ruta, n["a"])


def a_lista(n: dict[str, Any] | None) -> tuple[list[dict[str, Any] | None], list[str]]:
    """Árbol de `y`/`o` -> (operandos, conectores entre ellos: 'y' o 'o'). Un `par` queda como un operando más."""
    if n is None or n["k"] not in ("y", "o"):
        return ([], []) if n is None else ([n], [])
    if n["k"] == "y":
        hs = [n[c] for c in hijos(n)]
        return hs, ["y"] * (len(hs) - 1)
    ops: list[dict[str, Any] | None] = []
    cons: list[str] = []
    for i, c in enumerate(hijos(n)):
        if i:
            cons.append("o")
        h = n[c]
        if h is not None and h["k"] == "y":
            sub_ops, sub_cons = a_lista(h)
            ops.extend(sub_ops)
            cons.extend(sub_cons)
        else:
            ops.append(h)
    return ops, cons


def _tramos_lista(ops: list[dict[str, Any] | None], cons: list[str]) -> list[list[dict[str, Any] | None]]:
    if not ops:
        return []
    tramos: list[list[dict[str, Any] | None]] = [[ops[0]]]
    for op, c in zip(ops[1:], cons):
        if c == "o":
            tramos.append([op])
        else:
            tramos[-1].append(op)
    return tramos


def de_lista(ops: list[dict[str, Any] | None], cons: list[str]) -> dict[str, Any] | None:
    """(operandos, conectores) -> árbol de `o` y `y` con la precedencia `OR < AND`."""
    tramos = _tramos_lista(ops, cons)
    if not tramos:
        return None
    nodos_o = [
        t[0] if len(t) == 1 else nuevo("y", **{k: v for k, v in zip(_LETRAS, t[:MAX_ENTRADAS])})
        for t in tramos
    ]
    if len(nodos_o) == 1:
        return nodos_o[0]
    return nuevo("o", **{k: v for k, v in zip(_LETRAS, nodos_o[:MAX_ENTRADAS])})


def _raiz_yo(raiz: dict[str, Any] | None, ruta: tuple[str, ...]) -> tuple[str, ...]:
    """Sube desde `ruta` mientras esté en un `y` cuyo padre sea un `o` (la misma lista plana)."""
    actual = tuple(ruta)
    while actual:
        n = obtener(raiz, actual)
        padre = obtener(raiz, actual[:-1])
        if n is not None and n["k"] == "y" and padre is not None and padre["k"] == "o":
            actual = actual[:-1]
        else:
            break
    return actual


def _rutas_lista(raiz: dict[str, Any] | None, ruta_yo: tuple[str, ...]) -> list[tuple[str, ...]]:
    """Las rutas en `raiz` de cada operando que devuelve `a_lista(obtener(raiz, ruta_yo))`."""
    n = obtener(raiz, ruta_yo)
    if n is None or n["k"] not in ("y", "o"):
        return [] if n is None else [ruta_yo]
    if n["k"] == "y":
        return [ruta_yo + (c,) for c in hijos(n)]
    out: list[tuple[str, ...]] = []
    for c in hijos(n):
        h = n[c]
        if h is not None and h["k"] == "y":
            out.extend(ruta_yo + (c, sc) for sc in hijos(h))
        else:
            out.append(ruta_yo + (c,))
    return out


def cambiar_conector_lista(raiz: dict[str, Any] | None, ruta: tuple[str, ...], indice: int) -> dict[str, Any] | None:
    """Alterna entre `y` (`·`) y `o` (`+`) el conector `indice` en la lista plana `a_lista` del bloque `y`/`o` de `ruta`."""
    n = obtener(raiz, ruta)
    if n is None or n["k"] not in ("y", "o"):
        return raiz
    ops, cons = a_lista(n)
    if not (0 <= indice < len(cons)):
        return raiz
    nuevos_cons = list(cons)
    nuevos_cons[indice] = "o" if nuevos_cons[indice] == "y" else "y"
    return con_nodo(raiz, ruta, de_lista(ops, nuevos_cons))


def cambiar_conector(raiz: dict[str, Any] | None, ruta: tuple[str, ...], indice: int) -> dict[str, Any] | None:
    """Alterna entre `y` (· Y) y `o` (+ O) el conector `indice` del bloque `y`/`o` de `ruta` (`OR < AND`)."""
    n = obtener(raiz, ruta)
    if n is None or n["k"] not in ("y", "o"):
        return raiz
    hs = hijos(n)
    if not (0 <= indice < len(hs) - 1):
        return raiz
    if n["k"] == "o":
        base = ruta
        ops, cons = a_lista(n)
        anteriores = sum(
            len(hijos(n[c])) if n[c] is not None and n[c]["k"] == "y" else 1
            for c in hs[:indice + 1]
        )
        pos = anteriores - 1
    else:
        base = _raiz_yo(raiz, ruta)
        nodo_base = obtener(raiz, base)
        ops, cons = a_lista(nodo_base)
        desplazamiento = 0
        if base != ruta:
            clave_rama = ruta[len(base)]
            for c in hijos(nodo_base):
                if c == clave_rama:
                    break
                h = nodo_base[c]
                desplazamiento += len(hijos(h)) if h is not None and h["k"] == "y" else 1
        pos = desplazamiento + indice
    if not (0 <= pos < len(cons)):
        return raiz
    nuevos_cons = list(cons)
    nuevos_cons[pos] = "o" if nuevos_cons[pos] == "y" else "y"
    tramos = _tramos_lista(ops, nuevos_cons)
    if len(tramos) > MAX_ENTRADAS or any(len(t) > MAX_ENTRADAS for t in tramos):
        return raiz
    return con_nodo(raiz, base, de_lista(copy.deepcopy(ops), nuevos_cons))


def a_lista_ar(n: dict[str, Any] | None) -> tuple[list[dict[str, Any] | None], list[str]]:
    """Operación aritmética en línea -> (operandos, operadores entre ellos: '+', '-', '*', '/')."""
    if n is None or n["k"] != "ar":
        return ([], []) if n is None else ([n], [])
    ops: list[dict[str, Any] | None] = []
    cons: list[str] = []

    def rec(m: dict[str, Any]) -> None:
        pr = 5 if m["op"] in "+-" else 6
        for clave, req in (("a", pr), ("b", pr + 1)):
            if clave == "b":
                cons.append(m["op"])
            h = m[clave]
            if h is not None and h["k"] == "ar" and (5 if h["op"] in "+-" else 6) >= req:
                rec(h)
            else:
                ops.append(h)

    rec(n)
    return ops, cons


def de_lista_ar(ops: list[dict[str, Any] | None], cons: list[str]) -> dict[str, Any] | None:
    """(operandos, operadores) -> árbol de `ar` con precedencia (*, / antes que +, -) y asociatividad izquierda."""
    if not ops:
        return None
    tramos: list[dict[str, Any] | None] = [ops[0]]
    sumas: list[str] = []
    for op, c in zip(ops[1:], cons):
        if c in "+-":
            sumas.append(c)
            tramos.append(op)
        else:
            tramos[-1] = nuevo("ar", op=c, a=tramos[-1], b=op)
    res = tramos[0]
    for op, c in zip(tramos[1:], sumas):
        res = nuevo("ar", op=c, a=res, b=op)
    return res


def cambiar_operador_ar(raiz: dict[str, Any] | None, ruta: tuple[str, ...], indice: int) -> dict[str, Any] | None:
    """Cicla el operador `indice` (+ -> - -> * -> /) de la operación aritmética en línea de `ruta`."""
    n = obtener(raiz, ruta)
    if n is None or n["k"] != "ar":
        return raiz
    ops, cons = a_lista_ar(n)
    if not (0 <= indice < len(cons)):
        return raiz
    orden = ("+", "-", "*", "/")
    nuevos_cons = list(cons)
    nuevos_cons[indice] = orden[(orden.index(nuevos_cons[indice]) + 1) % len(orden)]
    return con_nodo(raiz, ruta, de_lista_ar(copy.deepcopy(ops), nuevos_cons))


def envolver_varios(
    raiz: dict[str, Any] | None,
    rutas: list[tuple[str, ...]],
) -> tuple[dict[str, Any] | None, tuple[str, ...] | None]:
    """Envuelve entre paréntesis (`par`) varios operandos contiguos seleccionados de una misma lista `y`/`o`."""
    limpias = [tuple(r) for r in rutas if r is not None]
    if not limpias:
        return raiz, None
    if len(limpias) == 1:
        r = limpias[0]
        return (envolver(raiz, r, "par"), r) if obtener(raiz, r) is not None else (raiz, None)
    base = _raiz_yo(raiz, limpias[0][:-1])
    rutas_op = _rutas_lista(raiz, base)
    indices = sorted(i for i, ro in enumerate(rutas_op) if any(ro == r or r[:len(ro)] == ro for r in limpias))
    if len(indices) < 2:
        return raiz, None
    i0, i1 = indices[0], indices[-1]
    if indices != list(range(i0, i1 + 1)):
        return raiz, None
    nodo_base = obtener(raiz, base)
    ops, cons = a_lista(nodo_base)
    if len(indices) == len(ops):
        return envolver(raiz, base, "par"), base
    sub_ops = copy.deepcopy(ops[i0:i1 + 1])
    sub_cons = list(cons[i0:i1])
    grupo = nuevo("par", a=de_lista(sub_ops, sub_cons))
    nuevos_ops = copy.deepcopy(ops[:i0]) + [grupo] + copy.deepcopy(ops[i1 + 1:])
    nuevos_cons = list(cons[:i0]) + list(cons[i1:])
    nuevo_base = de_lista(nuevos_ops, nuevos_cons)
    nueva_raiz = con_nodo(raiz, base, nuevo_base)
    rutas_nuevas = _rutas_lista(nueva_raiz, base)
    ruta_grupo = rutas_nuevas[i0] if i0 < len(rutas_nuevas) else base
    return nueva_raiz, ruta_grupo


def desenvolver_en(raiz: dict[str, Any] | None, ruta: tuple[str, ...]) -> dict[str, Any] | None:
    """Quita los paréntesis del `par` de `ruta`; si está dentro de un `y`/`o` y encierra un `y`/`o`, lo integra."""
    n = obtener(raiz, ruta)
    if n is None or n["k"] != "par":
        return desenvolver(raiz, ruta)
    hijo = n["a"]
    if ruta and hijo is not None and hijo["k"] in ("y", "o"):
        padre = obtener(raiz, ruta[:-1])
        if padre is not None and padre["k"] in ("y", "o"):
            base = _raiz_yo(raiz, ruta[:-1])
            rutas_op = _rutas_lista(raiz, base)
            if ruta in rutas_op:
                idx = rutas_op.index(ruta)
                ops, cons = a_lista(obtener(raiz, base))
                sub_ops, sub_cons = a_lista(hijo)
                nuevos_ops = copy.deepcopy(ops[:idx]) + copy.deepcopy(sub_ops) + copy.deepcopy(ops[idx + 1:])
                nuevos_cons = list(cons[:idx]) + list(sub_cons) + list(cons[idx:])
                tramos = _tramos_lista(nuevos_ops, nuevos_cons)
                if len(tramos) <= MAX_ENTRADAS and all(len(t) <= MAX_ENTRADAS for t in tramos):
                    return con_nodo(raiz, base, de_lista(nuevos_ops, nuevos_cons))
    return desenvolver(raiz, ruta)


def _rutas_ar(raiz: dict[str, Any] | None, base: tuple[str, ...]) -> list[tuple[str, ...]]:
    """Las rutas en `raiz` de cada operando que devuelve `a_lista_ar(obtener(raiz, base))`."""
    n = obtener(raiz, base)
    if n is None or n["k"] != "ar":
        return [] if n is None else [base]
    out: list[tuple[str, ...]] = []

    def rec(m: dict[str, Any], camino: tuple[str, ...]) -> None:
        pr = 5 if m["op"] in "+-" else 6
        for clave, req in (("a", pr), ("b", pr + 1)):
            h = m[clave]
            if h is not None and h["k"] == "ar" and (5 if h["op"] in "+-" else 6) >= req:
                rec(h, camino + (clave,))
            else:
                out.append(camino + (clave,))

    rec(n, base)
    return out


def _quitar_limpio(raiz: dict[str, Any] | None, ruta: tuple[str, ...]) -> dict[str, Any] | None:
    """Elimina el bloque de `ruta` del carril SIN dejar huecos `?`: colapsa `y`/`o`/`ar` de 1 elemento, deja
    `par(a=None)` si se vacía un grupo `( … )` y devuelve `None` si se quita la raíz."""
    ruta = tuple(ruta)
    if raiz is None or not ruta:
        return None
    try:
        padre = obtener(raiz, ruta[:-1])
    except KeyError:
        return raiz
    if padre is None:
        return raiz
    pk = padre["k"]
    if pk in ("y", "o"):
        base = _raiz_yo(raiz, ruta[:-1])
        rutas_op = _rutas_lista(raiz, base)
        if ruta in rutas_op:
            idx = rutas_op.index(ruta)
            ops, cons = a_lista(obtener(raiz, base))
            ops = [copy.deepcopy(o) for i, o in enumerate(ops) if i != idx]
            cons = list(cons)
            if cons:
                del cons[0 if idx == 0 else idx - 1]
            nuevo_sub = de_lista(ops, cons) if ops else None
            return con_nodo(raiz, base, nuevo_sub)
    if pk == "ar":
        otro = "b" if ruta[-1] == "a" else "a"
        restante = copy.deepcopy(padre[otro])
        return con_nodo(raiz, ruta[:-1], restante)
    if pk == "par":
        return con_nodo(raiz, ruta, None)
    if pk == "temp":
        return con_nodo(raiz, ruta, None)
    if pk in MODIFICADORES:
        ext, _ = cadena_modificadores(raiz, ruta)
        return _quitar_limpio(raiz, ext)
    return retirar(raiz, ruta)


def _insertar_en_posicion(
    raiz: dict[str, Any] | None,
    base_cont: tuple[str, ...],
    indice: int,
    nodo: dict[str, Any],
    valor: bool = False,
) -> dict[str, Any] | None:
    """Inserta `nodo` en el contenedor `base_cont` (`()` para raíz, `r_par + ('a',)` o `r_temp + ('a',)` para interior)
    en la posición `indice` (`0..len`), conectándolo automáticamente con `·` (booleano) o `+` (aritmético)."""
    copia = copy.deepcopy(nodo)
    sub = raiz if not base_cont else obtener(raiz, base_cont)
    if sub is None:
        nuevo_sub = copia
    elif valor:
        ops, cons = a_lista_ar(sub)
        idx = max(0, min(indice, len(ops)))
        ops = [copy.deepcopy(o) for o in ops]
        cons = list(cons)
        ops.insert(idx, copia)
        cons.insert(0 if idx == 0 else idx - 1, "+")
        nuevo_sub = de_lista_ar(ops, cons)
    else:
        ops, cons = a_lista(sub)
        idx = max(0, min(indice, len(ops)))
        ops = [copy.deepcopy(o) for o in ops]
        cons = list(cons)
        ops.insert(idx, copia)
        cons.insert(0 if idx == 0 else idx - 1, "y")
        nuevo_sub = de_lista(ops, cons)
    return nuevo_sub if not base_cont else con_nodo(raiz, base_cont, nuevo_sub)


def _buscar_etiqueta(n: dict[str, Any] | None, ruta: tuple[str, ...] = ()) -> tuple[str, ...] | None:
    if n is None:
        return None
    if n.get("_tag_mov"):
        return ruta
    for c in hijos(n):
        hit = _buscar_etiqueta(n[c], ruta + (c,))
        if hit is not None:
            return hit
    return None


def _mover_en_posicion(
    raiz: dict[str, Any] | None,
    origen: tuple[str, ...],
    base_cont: tuple[str, ...],
    indice: int,
    valor: bool = False,
) -> dict[str, Any] | None:
    """Mueve el bloque de `origen` al contenedor `base_cont` en la posición `indice` sin dejar huecos `?`."""
    origen, base_cont = tuple(origen), tuple(base_cont)
    if raiz is None or base_cont[:len(origen)] == origen:
        return raiz
    try:
        nodo = copy.deepcopy(obtener(raiz, origen))
    except KeyError:
        return raiz
    if nodo is None:
        return raiz
    rutas_dest = _rutas_ar(raiz, base_cont) if valor else _rutas_lista(raiz, base_cont)
    if origen in rutas_dest:
        orig_idx = rutas_dest.index(origen)
        if orig_idx < indice:
            indice -= 1
        if orig_idx == indice:
            return raiz
    copia = copy.deepcopy(raiz)
    etiquetado = False
    if base_cont:
        padre_cont = obtener(copia, base_cont[:-1])
        if padre_cont is not None:
            padre_cont["_tag_mov"] = True
            etiquetado = True
    sin_orig = _quitar_limpio(copia, origen)
    if etiquetado:
        ruta_padre = _buscar_etiqueta(sin_orig)
        if ruta_padre is None:
            return raiz
        obtener(sin_orig, ruta_padre).pop("_tag_mov", None)
        nuevo_base = ruta_padre + (base_cont[-1],)
    else:
        nuevo_base = ()
    return _insertar_en_posicion(sin_orig, nuevo_base, indice, nodo, valor)
