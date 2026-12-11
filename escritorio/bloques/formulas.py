"""Conversión entre texto de fórmula y árbol de bloques (lectura, escritura y precedencias)."""
from __future__ import annotations

import re
from collections import Counter
from typing import Any

from grafcet.expressions import CMP, ParseError, _Parser, parse, render
from grafcet.notation import a_nucleo, a_usuario, normalizar_espacios, t_etapa, x_etapa

from .arbol import (
    HUECO,
    TIEMPO_ETAPA,
    _DURACION,
    _LETRAS,
    _RESERVADAS,
    _SIMPLE,
    _TOP_PREC,
    hijos,
    nuevo,
    operando,
    var,
)


def normalizar_duracion(texto: str) -> str | None:
    """«3 s» -> «3s»; «3» -> «3s» (asume segundos); vacío o 0 -> «» (sin retardo); lo que no es una duración, None."""
    t = texto.strip()
    if t in ("", "0"):
        return ""
    m = _DURACION.fullmatch(t)
    if not m:
        return None
    if float(m.group(1).replace(",", ".")) == 0:
        return ""
    unidad = (m.group(2) or "s").lower()
    return f"{m.group(1)}{unidad}"


def sin_comillas(texto: str) -> str:
    """El texto de una fórmula tal como se lee, sin las comillas invertidas con que el núcleo escribe un nombre que no es una
    palabra simple (`Marcha motor`, `1M1`): el usuario no las ve ni las teclea."""
    return re.sub(r"`([^`]*)`", r"\1", texto or "")


def _citar(nombre: str) -> str:
    return nombre if _SIMPLE.fullmatch(nombre) and nombre not in _RESERVADAS else f"`{nombre}`"


# -- texto -> árbol ----------------------------------------------------------------------------------------
def _etiquetas(etapas: list[str]) -> list[str]:
    """Etiquetas de etapa con que `a_nucleo` resuelve las X…: «X1» -> «1»; si hay dos («E1» y «1»), las dos."""
    out: list[str] = []
    for x, c in Counter(etapas).items():
        m = re.fullmatch(r"X(\w+)", x)
        if m:
            out += [f"E{m.group(1)}", m.group(1)] if c > 1 else [m.group(1)]
    return out


def _dur_usuario(us: int) -> str:
    """Microsegundos -> «3s» (entero en s), «500ms» (entero en ms) o «1500us»."""
    return f"{us // 1_000_000}s" if us % 1_000_000 == 0 else f"{us // 1000}ms" if us % 1000 == 0 else f"{us}us"


class _AnalizadorConGrupos(_Parser):
    """El analizador del núcleo, que descarta los paréntesis de agrupación, pero aquí cada «( … )» queda como un nodo
    `grupo` de un operando (solo para pasar a bloques, P-IMP-46): el núcleo, su significado y su forma canónica no cambian.
    Los paréntesis de una llamada (`rise(…)`, `delay(…)`) no son grupos."""

    def primary(self) -> dict[str, Any]:
        tipo, valor, _ = self.peek()
        if tipo == "op" and valor == "(":
            self.take()
            nodo = self.or_()
            self.take("op", ")")
            return {"operator": "grupo", "operands": [nodo]}
        return super().primary()


def _analizar(nucleo: str) -> dict[str, Any]:
    """Texto del núcleo -> significado con los paréntesis de agrupación como nodos `grupo`."""
    return _AnalizadorConGrupos(nucleo, lambda clase, nombre: nombre).parse()


def _render_grupos(m: dict[str, Any]) -> str:
    """`render` del núcleo, que escribe los paréntesis solo donde la precedencia los pide, más los nodos `grupo`: cada
    uno se escribe como «( … )». Los grupos se apartan con un nombre provisional (que `render` trata como un operando) y
    se vuelven a poner al final."""
    grupos: list[str] = []

    def sin_grupos(o: dict[str, Any]) -> dict[str, Any]:
        if o["operator"] == "grupo":
            grupos.append(_render_grupos(o["operands"][0]))
            return {"operator": "ref", "reference": f"__grupo{len(grupos) - 1}__"}
        return {**o, "operands": [sin_grupos(x) for x in o["operands"]]} if "operands" in o else o
    t = render(sin_grupos(m), lambda r: r)
    return re.sub(r"(?<![\w`])__grupo(\d+)__(?![\w`])", lambda mo: f"({grupos[int(mo.group(1))]})", t)


def _crudo_de(m: dict[str, Any]) -> str:
    """El significado como texto del usuario; las duraciones (que `render` da en µs) como las escribe quien dibuja."""
    t = re.sub(r"`[^`]*`|(?<![\w.])(\d+) us\b", lambda mo: mo.group(0) if mo.group(1) is None
               else _dur_usuario(int(mo.group(1))), _render_grupos(m))
    return a_usuario(t, lambda operando: operando).replace(HUECO, "?")


def _duracion(m: dict[str, Any]) -> str | None:
    """Duración literal (en µs) -> «3s», «500ms», «1500us»; la de 0, vacía; lo que no es una duración, None."""
    lit = m.get("literal") if m["operator"] == "lit" else None
    if not lit or lit["type"] != "duration":
        return None
    us = int(lit["value"])
    return "" if us == 0 else _dur_usuario(us)


def _operando_valor(m: dict[str, Any], variables: dict[str, tuple[str, str]]) -> str | None:
    if m["operator"] == "ref":
        return m["reference"]
    if m["operator"] == "elapsed":
        explicito = render(m, str)
        if variables.get(explicito) == (TIEMPO_ETAPA, "duration"):
            return explicito
        corto = t_etapa(m["reference"])
        if variables.get(corto) == (TIEMPO_ETAPA, "duration"):
            return corto
    return None


def etapa_visible(n: str | None) -> str | None:
    """Cómo se ve una ficha de etapa: «X1», «X0fsd»… En el árbol una etapa que no es «X<número>» va como `active(`0fsd`)`, que es lo que
    entiende el analizador pero no lo que se lee en la fórmula ni en el dibujo."""
    if n is None:
        return None
    mo = re.fullmatch(r"active\(`(.+)`\)|active\(([^\W\d]\w*(?:\.\w+)?)\)", n)
    return "X" + (mo.group(1) or mo.group(2)) if mo else n


def _desde_significado(m: dict[str, Any], variables: dict[str, tuple[str, str]], etapas: list[str]) -> dict[str, Any] | None:
    op = m["operator"]
    hijo = lambda o: _desde_significado(o, variables, etapas)  # noqa: E731
    texto = lambda: nuevo("texto", s=_crudo_de(m))  # noqa: E731
    if op == "lit":
        lit = m["literal"]
        return nuevo("const", v=1 if lit["value"] else 0) if lit["type"] == "bool" else texto()
    if op == "ref":
        nombre = m["reference"]
        if nombre == HUECO:
            return None
        if nombre in variables and variables[nombre][1] == "bool":
            return var(nombre, variables[nombre][0])
        return texto()
    if op == "active":
        x = x_etapa(m["reference"])
        if x not in etapas or (etapas.count(x) > 1 and x == "X" + m["reference"]):
            return texto()  # no existe, o es «active(`1`)» con una etapa E1 que también se escribiría X1
        return nuevo("etapa", n=x)
    if op in ("and", "or"):
        operandos: list[dict[str, Any]] = []  # una cadena del mismo operador (a OR b OR c) es un solo bloque de n huecos
        while m["operator"] == op:
            operandos.insert(0, m["operands"][1])
            m = m["operands"][0]
        operandos.insert(0, m)
        return nuevo("y" if op == "and" else "o", **{c: hijo(o) for c, o in zip(_LETRAS, operandos)})
    if op == "grupo":
        return nuevo("par", a=hijo(m["operands"][0]))
    if op in ("not", "rise", "fall"):
        return nuevo({"not": "no", "rise": "sube", "fall": "baja"}[op], a=hijo(m["operands"][0]))
    if op == "delay":
        t1, a, t2 = m["operands"]
        if all(d["operator"] == "ref" and d["reference"] == HUECO for d in (t1, t2)):
            return nuevo("temp", t1="", a=hijo(a), pendiente=True)
        if a["operator"] == "grupo":  # el paréntesis de `3s/(…)` es de la escritura de «temporizar»; uno más sería un «( )»
            a = a["operands"][0]
        d1, d2 = _duracion(t1), _duracion(t2)
        return texto() if d1 is None or d2 is None else nuevo("temp", t1=d1, t2=d2, a=hijo(a))
    if op in CMP.values():
        izq, der = m["operands"]
        op_txt = {v: k for k, v in CMP.items()}[op]
        if der["operator"] == "lit" and der["literal"]["type"] == "bool":
            val_der = "true" if der["literal"]["value"] else "false"
        elif der["operator"] == "elapsed":
            val_der = _operando_valor(der, variables) or render(der, str)
        else:
            val_der = _crudo_de(der)
        nombre = _operando_valor(izq, variables)
        if nombre == HUECO or (nombre in variables and variables[nombre][1] != "bool"):
            nodo = nuevo("cmp", op=op_txt, v=val_der)
            operando(nodo, None if nombre == HUECO else nombre, izq["operator"] == "elapsed")
            return nodo
        if izq["operator"] in ("add", "sub", "mul", "div", "neg", "grupo", "elapsed"):
            lado_izq = render(izq, str) if izq["operator"] == "elapsed" else _crudo_de(izq)
            return nuevo("cmp", n=None, izq=lado_izq, op=op_txt, v=val_der)
    return texto()


def texto_a_arbol(texto: str, variables: dict[str, tuple[str, str]], etapas: list[str]) -> dict[str, Any] | None:
    """Texto en la notación del usuario -> árbol de bloques (vacío: sin raíz). Un «?» es un hueco. Si no se puede
    analizar, lanza ValueError con el motivo, breve."""
    t = texto.strip()
    if not t:
        return None
    t = re.sub(r"`[^`]*`|\?", lambda m: HUECO if m.group(0) == "?" else m.group(0), t)
    try:
        nucleo = a_nucleo(t, _etiquetas(etapas), variables.keys(), True)
        return _desde_significado(_analizar(nucleo), variables, etapas)
    except ParseError as e:
        raise ValueError(re.sub(r"\s*\(posición \d+\)$", "", str(e)).replace(HUECO, "?")) from e
    except Exception as e:  # noqa: BLE001 - un texto a medias no debe romper la interfaz
        raise ValueError(str(e).replace(HUECO, "?")) from e


_ARIT_OP = {"add": "+", "sub": "-", "mul": "*", "div": "/"}


def _desde_valor(m: dict[str, Any], variables: dict[str, tuple[str, str]], etapas: list[str]) -> dict[str, Any] | None:
    """Significado de un valor numérico -> árbol de bloques de valor (número, variable numérica, operación)."""
    op = m["operator"]
    texto = lambda: nuevo("texto", s=_crudo_de(m))  # noqa: E731
    if op == "lit":
        return nuevo("num", v=_crudo_de(m)) if m["literal"]["type"] != "bool" else texto()
    if op == "neg" and m["operands"][0]["operator"] == "lit" and m["operands"][0]["literal"]["type"] != "bool":
        return nuevo("num", v="-" + _crudo_de(m["operands"][0]))
    if op in ("ref", "elapsed"):
        nombre = _operando_valor(m, variables)
        if nombre == HUECO:
            return None
        if nombre in variables and variables[nombre][1] != "bool":
            nodo = nuevo("vnum")
            operando(nodo, nombre, op == "elapsed")
            return nodo
        return nuevo("texto", s=render(m, str)) if op == "elapsed" else texto()
    if op == "grupo":
        return nuevo("par", a=_desde_valor(m["operands"][0], variables, etapas))
    if op in _ARIT_OP:
        a, b = m["operands"]
        return nuevo("ar", op=_ARIT_OP[op], a=_desde_valor(a, variables, etapas), b=_desde_valor(b, variables, etapas))
    return texto()


def texto_a_arbol_valor(texto: str, variables: dict[str, tuple[str, str]], etapas: list[str]) -> dict[str, Any] | None:
    """Texto de un valor numérico (`CT + 1`, `5`, `CT * 2 - 1`) -> árbol de bloques de valor (vacío: sin raíz). Un «?» es
    un hueco. Si no se puede analizar, lanza ValueError con el motivo, breve."""
    t = texto.strip()
    if not t:
        return None
    t = re.sub(r"`[^`]*`|\?", lambda m: HUECO if m.group(0) == "?" else m.group(0), t)
    try:
        nucleo = a_nucleo(t, _etiquetas(etapas), variables.keys(), False)
        return _desde_valor(_analizar(nucleo), variables, etapas)
    except ParseError as e:
        raise ValueError(re.sub(r"\s*\(posición \d+\)$", "", str(e)).replace(HUECO, "?")) from e
    except Exception as e:  # noqa: BLE001 - un texto a medias no debe romper la interfaz
        raise ValueError(str(e).replace(HUECO, "?")) from e


# -- árbol -> texto ----------------------------------------------------------------------------------------
_PREC_TEXTO: dict[str, int] = {}


def _prec_texto(s: str) -> int:
    """Precedencia (OR 1, AND 2, NOT 3, comparación 4, el resto 9) del texto crudo de un bloque de texto."""
    if s not in _PREC_TEXTO:
        try:
            top = parse(a_nucleo(re.sub(r"`[^`]*`|\?", lambda m: HUECO if m.group(0) == "?" else m.group(0), s)),
                        lambda clase, nombre: nombre)["operator"]
            _PREC_TEXTO[s] = _TOP_PREC.get(top, 9)
        except Exception:  # noqa: BLE001
            _PREC_TEXTO[s] = 0
    return _PREC_TEXTO[s]


def _efectivo(n: dict[str, Any] | None) -> dict[str, Any] | None:
    """Un «temporizar» sin retardos no cambia el texto: se escribe lo que lleva dentro."""
    while n is not None and n["k"] == "temp" and not (n["t1"] or n["t2"] or n.get("pendiente")):
        n = n["a"]
    return n


def _prec(n: dict[str, Any] | None) -> int:
    n = _efectivo(n)
    if n is None:
        return 9
    if n["k"] == "ar":
        return 5 if n["op"] in "+-" else 6
    if n["k"] == "num" and n["v"].startswith("-"):
        return 7
    return {"y": 2, "o": 1, "no": 3, "cmp": 4}.get(n["k"]) or (_prec_texto(n["s"]) if n["k"] == "texto" else 9)


def _atomo(n: dict[str, Any] | None) -> bool:
    """Un nombre o una etapa: lo que puede ir tras ↑, ↓ o la barra de un retardo sin paréntesis."""
    n = _efectivo(n)
    return n is None or n["k"] in ("etapa", "const") or (n["k"] == "var" and (n["n"] is None or _citar(n["n"]) == n["n"])) \
        or (n["k"] == "texto" and bool(_SIMPLE.fullmatch(n["s"])) and n["s"] not in _RESERVADAS)


def _t(n: dict[str, Any] | None, req: int = 0) -> str:
    """Texto del nodo; entre paréntesis si su precedencia es menor que la que exige el sitio donde va."""
    n = _efectivo(n)
    s = _crudo(n)
    return f"({s})" if _prec(n) < req else s


def _texto_operando(n: dict[str, Any]) -> str:
    nombre = n.get("n")
    if not nombre:
        return "?"
    return nombre if n.get("explicito") else _citar(nombre)


def _crudo(n: dict[str, Any] | None) -> str:
    if n is None:
        return "?"
    k = n["k"]
    if k == "var":
        return _citar(n["n"]) if n["n"] else "?"
    if k == "etapa":
        return n["n"] or "?"
    if k == "const":
        return str(n["v"])
    if k in ("y", "o"):  # el primer operando, a su precedencia; los demás, a una más (un «o» dentro de un «o» va entre paréntesis)
        req = 2 if k == "y" else 1
        return (" AND " if k == "y" else " OR ").join(_t(n[c], req if i == 0 else req + 1) for i, c in enumerate(hijos(n)))
    if k == "no":
        a = _efectivo(n["a"])
        return f"NOT ({_t(a)})" if a is not None and a["k"] == "temp" else f"NOT {_t(a, 3)}"
    if k in ("sube", "baja"):
        a = _efectivo(n["a"])
        s = _t(a, 9) if a is None or a["k"] in ("sube", "baja") or _atomo(a) else f"({_t(a)})"
        return ("↑" if k == "sube" else "↓") + s
    if k == "temp":
        if n.get("pendiente"):
            return f"delay(?, {_t(n['a'])}, ?)"
        a = _efectivo(n["a"])
        if _atomo(a) or (a is not None and a["k"] in ("no", "sube", "baja") and _atomo(a["a"])):
            base = _t(a, 0)
        else:
            base = f"({_t(a)})"
        return "/".join(([n["t1"]] if n["t1"] else []) + [base] + ([n["t2"]] if n["t2"] else []))
    if k == "cmp":
        lado_izq = n.get("izq") or _texto_operando(n)
        val_der = (n.get("v") or "").strip() or "?"
        return f"{lado_izq} {n['op']} {val_der}"
    if k == "num":
        return n["v"].strip() or "0"
    if k == "vnum":
        return _texto_operando(n)
    if k == "par":  # el bloque «( )»: siempre se escribe con sus paréntesis
        return f"({_t(n['a'])})"
    if k == "ar":  # izquierda a su precedencia; derecha a una más (a - (b - c) lleva paréntesis)
        pr = 5 if n["op"] in "+-" else 6
        return f"{_t(n['a'], pr)} {n['op']} {_t(n['b'], pr + 1)}"
    return n["s"].strip() or "?"


def arbol_a_texto(n: dict[str, Any] | None) -> str:
    """Árbol -> texto en la notación del usuario, con paréntesis solo donde la precedencia lo exige (OR < AND < NOT <
    comparación) y en el operando derecho de igual precedencia; los huecos, como «?»."""
    return "" if n is None else _t(n)
