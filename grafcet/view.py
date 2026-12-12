"""Vista de un modelo en simulación: lo que dibujan el simulador de escritorio, el banco y el comparador.

Una `Vista` es un modelo (documento 09) con su sesión bajo unas lecturas dadas. Ofrece la estructura que se dibuja
(etapas, transiciones con su receptividad en la notación de la norma, acciones, jerarquía) y el estado observado del
motor; toda la semántica la decide grafcet/engine.py, sin aproximaciones. Si el modelo no compila, se dibuja lo que
se pueda y se listan los errores.

Notación: la de las tablas 1–11 de la norma, tomada por inspección visual de las imágenes aportadas por el usuario
(fuente IMG del documento 02): receptividad con ↑ ↓ · + y sobrerrayado, comparaciones entre corchetes y retardos
t1/condición/t2 sin los tiempos de 0 s (respuesta 4.4 revisada). No se copia ningún activo; el contraste con una
copia íntegra sigue pendiente (U-01).

Para un modelo abierto sin presentación, o con elementos sin posición, `auto_layout` los coloca por niveles.
"""
from __future__ import annotations

import functools
import re
from collections import Counter, OrderedDict, deque
from fractions import Fraction
from typing import Any, Callable

from .builder import M, scenario
from .diagnostics import Diagnostic, DiagnosticError
from .editor import _coord, new_presentation
from .engine import Session, _Env
from . import expressions as ex
from .ids import INTERNAL_ID_RE, label_key, transition_effective_label
from .model import ELAPSED_WAKE_PREFIX, esta_sellado, validate_model
from .notation import t_etapa
from .timeutil import format_duration
from .values import format_value, parse_value

Layout = dict[str, tuple[float, float]]
# Construcción de una vista: el modelo (M o documento 09) y las posiciones que se conozcan (o None)
Build = Callable[[], tuple["M | dict[str, Any]", "Layout | None"]]

# --- Notación de la norma para mostrar expresiones -------------------------------------
# Segmento: {"t": texto, "o": sobrerrayado, "s": subíndice}

_CMP = {"eq": "=", "ne": "≠", "lt": "<", "le": "≤", "gt": ">", "ge": "≥"}
_ARITH = {"add": " + ", "sub": " − ", "mul": "·", "div": "/"}
_PREC = {"or": 1, "and": 2, **{c: 4 for c in _CMP}, "add": 5, "sub": 5, "mul": 6, "div": 6}


def _seg(t: str, **f: bool) -> dict[str, Any]:
    return {"t": t, **{k: True for k, v in f.items() if v}}


def _paren(segs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [_seg("(")] + segs + [_seg(")")]


def _dur(us: int) -> str:
    return format_duration(us, "s", "es-ES").replace(" ", "")


_INTERNO = INTERNAL_ID_RE  # el ID que crea grafcet.ids.IdGenerator: no es para mostrar


def force_situation(f: dict[str, Any], names: dict[str, str]) -> str:
    """La situación que impone una orden de forzado, como se dibuja: «{B,C}», «{*}», «{ }» o «{INIT}»."""
    return {"explicit": "{" + ",".join(names.get(i, i) for i in f.get("targetSteps", [])) + "}", "current": "{*}",
            "empty": "{ }", "initial": "{INIT}"}[f["targetKind"]]


def display_names(doc: dict[str, Any]) -> dict[str, str]:
    """Nombre visible de cada elemento: variable → name, etapa → label, parcial y macroetapa → label, transición →
    label si lo tiene o, si no, t1, t2… cuando su ID es interno. Un nombre repetido en otro parcial lleva el del parcial delante, como en el texto de las
    expresiones (grafcet/editor.py). Una expansión es «expansión de <macroetapa>», un recinto «recinto <parcial>» y una
    orden de forzado «orden G{…} de <etapa>», las tres solo si su ID es interno (el de un ejemplo o el de un modelo
    escrito a mano sigue siendo su nombre). El dibujo y las tablas nunca muestran los ID internos que crea el editor."""
    if _CACHE_VISTA_ACTIVA and esta_sellado(doc):
        en_cache = _CACHE_DOC_VISTA.get(id(doc))
        if en_cache is not None and en_cache[0] is doc:
            return dict(en_cache[1]["names"])
    plabel = {p["id"]: p["label"] for p in doc["partials"]}
    out: dict[str, str] = {}
    for coll, key, scope in (("variables", "name", "scopeRef"), ("steps", "label", "partialRef")):
        counts = Counter(x[key] for x in doc[coll])
        for x in doc[coll]:
            name = x[key]
            out[x["id"]] = name if counts[name] == 1 else f"{plabel.get(x[scope], x[scope])}.{name}"
    out.update({p["id"]: p["label"] for p in doc["partials"]})
    out.update({x["id"]: x.get("label", x["id"]) for x in doc["hierarchy"]["macros"]})
    out.update({x["id"]: f"expansión de {out.get(x['ownerMacroRef'], x['ownerMacroRef'])}"
                for x in doc["hierarchy"]["expansions"] if _INTERNO.fullmatch(x["id"])})
    out.update({x["id"]: f"recinto {plabel.get(x['partialRef'], x['partialRef'])}"
                for x in doc["hierarchy"]["enclosures"] if _INTERNO.fullmatch(x["id"])})
    for f in doc["forces"]:  # una forma desconocida no impide nombrar las demás (el modelo la diagnostica)
        if _INTERNO.fullmatch(f["id"]):
            try:
                sit = force_situation(f, out)
            except KeyError:
                sit = "{?}"
            out[f["id"]] = f"orden {plabel.get(f['targetPartialRef'], f['targetPartialRef'])}{sit} de "                            f"{out.get(f['sourceStepRef'], f['sourceStepRef'])}"
    taken = {label_key(lbl) for t in doc["transitions"] if (lbl := transition_effective_label(t))}
    auto = 1
    for t in doc["transitions"]:  # sin etiqueta, una transición del editor se numera: t1, t2…
        name = transition_effective_label(t)
        if not name:
            while f"t{auto}" in taken:
                auto += 1
            name = f"t{auto}"
            taken.add(name)
            auto += 1
        out[t["id"]] = name or t["id"]
    for a in doc["actions"]:  # una acción del editor se nombra por su etapa (columna «Contribuyen»)
        if _INTERNO.fullmatch(a["id"]) and a["stepRef"] in out:
            out[a["id"]] = out[a["stepRef"]]
    # Una referencia eliminada sigue siendo inválida, pero conserva el nombre escrito en sus bindings.
    # No se vuelve a enlazar por nombre: el diagnóstico debe seguir señalando la referencia ausente.
    for expression in doc.get("expressions", []):
        for alias, ident in expression.get("bindings", {}).items():
            if isinstance(alias, str) and isinstance(ident, str):
                out.setdefault(ident, alias)
    return out


def substitute(text: str, names: dict[str, str]) -> str:
    """Sustituye en un texto (mensajes del motor) los ID internos por sus nombres visibles."""
    presentes = [i for i, n in names.items() if i != n and i in text]
    if not presentes:
        return text
    ids = tuple(sorted(presentes, key=lambda i: (-len(i), i)))
    return _patron_ids(ids).sub(lambda mo: names[mo.group(1)], text)


@functools.lru_cache(maxsize=32)
def _patron_ids(ids: tuple[str, ...]) -> "re.Pattern[str]":
    """La expresión de los ID, una vez por conjunto de ID: rehacerla en cada texto costaba O(n²) al redibujar (con 90
    elementos, ~15 000 `re.escape` por cambio, y el editor se notaba lento al soltar). El orden (más largo primero) se conserva."""
    return re.compile(r"(?<!\w)(" + "|".join(re.escape(i) for i in ids) + r")(?!\w)")


def _base_simple(x: dict[str, Any]) -> bool:
    """La base de un retardo se escribe sin paréntesis si es un operando simple: una variable, una etapa, un valor, una comparación (ya va entre
    corchetes), un flanco (que lleva los suyos) o la negación de un operando simple."""
    op = x["operator"]
    if op == "not":
        return _base_simple(x["operands"][0])
    return op in ("ref", "active", "activePartial", "activeMacro", "lit", "rise", "fall", *_CMP)


def norm(m: dict[str, Any], top: bool = True, names: dict[str, str] | None = None,
         key: str | None = None) -> list[dict[str, Any]]:
    """Notación estática; con `key`, añade referencias de lectura para el color de cada subexpresión."""
    out = _norm(m, top, names or {}, key, [0])
    if any(g["n"] > 0 for s in out for g in s.get("neg", ())):
        return out
    return [{k: v for k, v in s.items() if k != "neg"} for s in out]


def _norm(m: dict[str, Any], top: bool, names: dict[str, str],
          key: str | None, seq: list[int]) -> list[dict[str, Any]]:
    op = m["operator"]

    def hijo(i: int) -> list[dict[str, Any]]:
        return _norm(m["operands"][i], False, names, None if key is None else f"{key}.{i}", seq)

    def lado(i: int) -> list[dict[str, Any]]:
        x = m["operands"][i]
        segs = hijo(i)
        pc, pp = _PREC.get(x["operator"], 9), _PREC.get(op, 0)
        # Con la misma precedencia, el hijo derecho de una operación no asociativa lleva paréntesis (a − (b + c), a / (b · c), a · (b / c)):
        # sin ellos se leería de izquierda a derecha y cambiaría el valor.
        derecho = i == 1 and pc == pp and (op in ("sub", "div") or (op == "mul" and x["operator"] == "div"))
        return _paren(segs) if pc < pp or derecho else segs
    if op == "lit":
        lit = m["literal"]
        if lit["type"] == "bool":
            out = [_seg("= 1" if top and lit["value"] else "1" if lit["value"] else "0")]
        elif lit["type"] == "duration":
            out = [_seg(_dur(int(lit["value"])))]
        else:
            out = [_seg(lit["value"].replace(".", ","))]
    elif op == "ref":
        out = [_seg(names.get(m["reference"], m["reference"]))]
    elif op == "elapsed":
        out = [_seg(t_etapa(names.get(m["reference"], m["reference"])))]
    elif op in ("active", "activePartial", "activeMacro"):
        nombre = names.get(m["reference"], m["reference"])
        num = re.fullmatch(r"E(\d+)", nombre) if op == "active" else None
        out = [_seg("X" + (num.group(1) if num else nombre))]  # X3, sin subíndice (así se escribe la variable de etapa)
    elif op in ("rise", "fall"):
        cuerpo = hijo(0)
        if m["operands"][0]["operator"] not in ("ref", "active", "lit"):
            cuerpo = _paren(cuerpo)
        out = [_seg("↑" if op == "rise" else "↓")] + cuerpo
        if key is not None:
            out = [
                dict(
                    s,
                    eval=[],
                    **({"neg": [dict(g, eval=[key]) for g in s["neg"]]} if "neg" in s else {}),
                )
                for s in out
            ]
    elif op == "not":
        # La barra representa toda la negación: su color usa ese valor, no el del operando.
        h = hijo(0)
        nivel = max((max((g["n"] for g in s.get("neg", ())), default=-1) for s in h), default=-1) + 1
        seq[0] += 1
        marca = {"id": seq[0], "n": nivel, "eval": [key] if key is not None else []}
        out = [
            dict(s, o=True, neg=[*s.get("neg", ()), marca], **({"eval": [key]} if key is not None else {}))
            for s in h
        ]
    elif op == "delay":
        d1, base, d2 = m["operands"]
        out = hijo(1)
        if not _base_simple(base):  # 3s/(a + b), no 3s/a + b
            out = _paren(out)
        if int(d1["literal"]["value"]):
            out = hijo(0) + [_seg("/")] + out
        if int(d2["literal"]["value"]):
            out += [_seg("/")] + hijo(2)
    elif op == "neg":
        out = [_seg("−")] + (_paren(hijo(0)) if m["operands"][0]["operator"] in _PREC and m["operands"][0]["operator"] not in _CMP else hijo(0))
    elif op in _CMP:
        out = [_seg("[")] + lado(0) + [_seg(f" {_CMP[op]} ")] + lado(1) + [_seg("]")]
    else:
        out = lado(0) + [_seg({"and": " · ", "or": " + ", **_ARITH}[op])] + lado(1)
    if key is not None and (op in (*_CMP, "delay", "ref", "active", "activePartial", "activeMacro", "rise", "fall")
                            or op == "lit" and m["literal"]["type"] == "bool"):
        out = [dict(s, eval=[*s.get("eval", []), key]) for s in out]
    return out


def _tiene_retardo(m: dict[str, Any]) -> bool:
    return m["operator"] == "delay" or any(_tiene_retardo(o) for o in m.get("operands", []))


def _con_retardo(e: dict[str, Any] | None) -> dict[str, bool]:
    """{"tmr": True} si la expresión de una condición o un evento lleva un retardo t1/condición/t2; el dibujo reserva
    sitio encima para el tiempo transcurrido del temporizador (no depende del estado: la disposición no cambia al simular)."""
    return {"tmr": True} if e is not None and e["mode"] == "executable" and _tiene_retardo(e["meaning"]) else {}


def _numericas(e: dict[str, Any] | None, numericas: set[str]) -> dict[str, list[str]]:
    """Las variables numéricas (enteras o decimales) que usa una receptividad, por orden de aparición (`numericVars`, solo si
    hay alguna): en la simulación se dibuja su valor junto a la transición."""
    ids = list(dict.fromkeys(i for i in ((e or {}).get("bindings") or {}).values() if i in numericas))
    return {"numericVars": ids} if ids else {}


def t_s(us: str | int) -> str:
    return format_duration(int(us), "s", "es-ES")


def t_trunc(us: str | int) -> str:
    """Tiempo para mostrar: truncado a la baja a 2 decimales (el valor exacto no cambia, solo cómo se escribe)."""
    us = int(us)
    return t_s(us - us % 10_000)


def describe(r: dict[str, Any], texts: dict[str, str], names: dict[str, str] | None = None) -> dict[str, str] | None:
    names = names or {}

    def lst(ids: list[str]) -> str:
        return ", ".join(names.get(i, i) for i in ids)
    k = r["kind"]
    when = t_s(r.get("timeUs", 0))
    if k == "inicio":
        return {"kind": k, "time": when, "text": f"Inicio · S = {{{lst(r['situation'])}}}"}
    if k == "contexto":
        what = ", ".join(f"{names.get(v, v)}={str(x).lower()}" for v, x in r["inputChanges"].items()) or "sin cambio de entradas"
        src = "vencimiento temporal" if r["stimulus"] == "vencimiento" else f"lote {r['origin']}"
        names = sorted({texts.get(e.split(".")[0], e) for e in r["events"]})
        ev = f" · eventos: {', '.join(names)}" if names else ""
        return {"kind": k, "time": when, "text": f"{src}: {what}{ev}"}
    if k == "evolucion":
        asg = "; ".join(f"{names.get(a['target'], a['target'])}:={a['value']}" for a in r["assignments"])
        if r["evolutionIndex"] == 0:
            return {"kind": k, "time": when, "text": f"Arranque: acciones al activar las etapas iniciales · {asg}"}
        perm = f" · permanece {lst(r['permanent'])}" if r["permanent"] else ""
        return {"kind": k, "time": when, "text": f"Evolución {r['evolutionIndex']}: franquea {{{lst(r['cleared'])}}}"
                f" → S = {{{lst(r['situation'])}}}{perm}" + (f" · {asg}" if asg else "")}
    if k == "estable":
        if "reason" in r:
            return None
        virt = f" · inestables: {lst(r['virtualSteps'])}" if r.get("virtualSteps") else ""
        hyp = "".join(f" · hipótesis {h['question']} ({h['reading']}) aplicada a {names.get(h['transition'], h['transition'])}"
                      for h in r.get("hypotheses", []))
        return {"kind": k, "time": when, "text": f"Estable · S = {{{lst(r['situation'])}}}{virt}{hyp}"}
    if k == "advertencia":
        messages = " · ".join(substitute(d["message"], names) for d in r["diagnostics"])
        return {"kind": k, "time": when, "text": f"Advertencia · {messages}"}
    if k in ("fallo", "limite"):
        d = r["diagnostics"][0]
        q = f" ({d['question']})" if d.get("question") else ""
        return {"kind": "fallo", "time": when, "text": f"{d['code']}{q}: {substitute(d['message'], names)}"}
    return None


_CACHE_VISTA_ACTIVA = True
_CACHE_DOC_VISTA: OrderedDict[int, tuple[dict[str, Any], dict[str, Any]]] = OrderedDict()
_MAX_CACHE_DOC_VISTA = 16


def _num(v: Any) -> float:
    if isinstance(v, str) and "/" not in v:
        x = float(v)
        if x != x or x in (float("inf"), float("-inf")):
            raise ValueError(v)
        return x
    if isinstance(v, int) and not isinstance(v, bool):
        return float(v)
    return float(Fraction(v))


def _cond_limitada_doc(
    a: dict[str, Any],
    plain: bool,
    disp: Callable[..., Any],
    exprs: dict[str, dict[str, Any]],
    names: dict[str, str],
) -> Any:
    base = None if plain else disp(a["conditionRef"])
    if "limitUs" not in a:
        return base
    lit = lambda v: {"operator": "lit", "literal": {"type": "duration", "value": str(v)}}  # noqa: E731
    m = {
        "operator": "not",
        "operands": [{
            "operator": "delay",
            "operands": [lit(int(a["limitUs"])), {"operator": "active", "reference": a["stepRef"]}, lit(0)],
        }],
    }
    c = exprs.get(a["conditionRef"])
    limite = norm(m, False, names, f"@limit:{a['id']}")
    if base is not None and c is not None and c["mode"] == "executable" and c["meaning"]["operator"] == "or":
        base = _paren(base)
    return limite if base is None else base + [_seg(" · ")] + limite


def _accion_doc(
    a: dict[str, Any],
    exprs: dict[str, dict[str, Any]],
    names: dict[str, str],
    disp: Callable[..., Any],
    where: dict[str, str],
) -> dict[str, Any]:
    target = names.get(a["targetRef"], a["targetRef"])
    etapa = names.get(a["stepRef"], a["stepRef"])
    if a["mode"] == "continuous":
        cond = exprs[a["conditionRef"]]
        plain = (
            cond["mode"] == "executable"
            and cond["meaning"] == {"operator": "lit", "literal": {"type": "bool", "value": True}}
        )
        where.setdefault(a["conditionRef"], f"acción {target} ({etapa})")
        return {
            "kind": "continuous", "id": a["id"], "target": a["targetRef"],
            "text": [_seg(target)], "cond": _cond_limitada_doc(a, plain, disp, exprs, names),
            "condRef": a["conditionRef"], **_con_retardo(cond),
        }
    trig = a["trigger"]
    if trig.get("expressionRef"):
        where.setdefault(trig["expressionRef"], f"evento de {target} ({etapa})")
    return {
        "kind": "stored", "id": a["id"], "target": a["targetRef"], "trigger": trig["kind"],
        "text": [_seg(f"{target} := ")] + disp(a["valueRef"], color=False),
        "event": disp(trig.get("expressionRef")), "condRef": trig.get("expressionRef"),
        **_con_retardo(exprs.get(trig.get("expressionRef"))),
    }


def _copiar_segs(segs: list[dict[str, Any]] | None) -> list[dict[str, Any]] | None:
    if segs is None:
        return None
    return [
        dict(s) if ("eval" not in s and "neg" not in s) else {
            **s,
            **({"eval": list(s["eval"])} if "eval" in s else {}),
            **(
                {"neg": [{**g, "eval": list(g["eval"])} if "eval" in g else dict(g) for g in s["neg"]]}
                if "neg" in s else {}
            ),
        }
        for s in segs
    ]


def _copiar_accion(a: dict[str, Any]) -> dict[str, Any]:
    copia = dict(a)
    if "text" in a:
        copia["text"] = _copiar_segs(a["text"])
    if "cond" in a:
        copia["cond"] = _copiar_segs(a["cond"])
    if "event" in a:
        copia["event"] = _copiar_segs(a["event"])
    return copia


def _copiar_trans_sem(ts: dict[str, Any]) -> dict[str, Any]:
    copia = dict(ts)
    if "cond" in ts:
        copia["cond"] = _copiar_segs(ts["cond"])
    if "numericVars" in ts:
        copia["numericVars"] = list(ts["numericVars"])
    return copia


def _construir_acciones_doc(
    doc: dict[str, Any],
    exprs: dict[str, dict[str, Any]],
    names: dict[str, str],
    disp: Callable[..., Any],
    where: dict[str, str],
) -> dict[str, list[dict[str, Any]]]:
    acts: dict[str, list[dict[str, Any]]] = {}
    for a in doc["actions"]:
        acts.setdefault(a["stepRef"], []).append(_accion_doc(a, exprs, names, disp, where))
    orden = {aid: i for st in doc["steps"] for i, aid in enumerate(st["actionRefs"])}
    for lista in acts.values():
        lista.sort(key=lambda a: orden.get(a["id"], 0))
    labels = {p["id"]: p["label"] for p in doc["partials"]}
    for f in doc["forces"]:
        sit = force_situation(f, names)
        acts.setdefault(f["sourceStepRef"], []).append({
            "kind": "force", "id": f["id"], "target": f["targetPartialRef"],
            "text": [_seg(f"{labels[f['targetPartialRef']]}{sit}")],
        })
    return acts


def _hacer_disp_doc(
    exprs: dict[str, dict[str, Any]],
    names: dict[str, str],
    prev_base: dict[str, Any] | None,
) -> tuple[Callable[..., Any], dict[tuple[str, bool, bool], list[dict[str, Any]]]]:
    mismos = prev_base is not None and prev_base["names"] == names
    prev_exprs = prev_base["exprs"] if mismos else {}
    prev_disp = prev_base["disp_cache"] if mismos else {}
    disp_cache: dict[tuple[str, bool, bool], list[dict[str, Any]]] = {}

    def disp(eid: str | None, top: bool = False, color: bool = True) -> list[dict[str, Any]] | None:
        if eid is None:
            return None
        clave = (eid, top, color)
        if clave in disp_cache:
            return disp_cache[clave]
        e = exprs[eid]
        if mismos and clave in prev_disp and prev_exprs.get(eid) == e:
            res = prev_disp[clave]
        elif e["mode"] == "executable":
            res = norm(e["meaning"], top, names, eid if color else None)
        else:
            res = [_seg(e["text"])]
        disp_cache[clave] = res
        return res

    return disp, disp_cache


def _construir_base_doc(
    doc: dict[str, Any],
    names: dict[str, str],
    prev_base: dict[str, Any] | None,
) -> dict[str, Any]:
    exprs = {e["id"]: e for e in doc["expressions"]}
    numericas = {v["id"] for v in doc["variables"] if v["type"]["kind"] in ("int", "decimal")}
    texts = {eid: e["text"] for eid, e in exprs.items()}
    where = {t["conditionRef"]: f"transición {names[t['id']]}" for t in doc["transitions"]}
    disp, disp_cache = _hacer_disp_doc(exprs, names, prev_base)
    acts = _construir_acciones_doc(doc, exprs, names, disp, where)
    hier = doc["hierarchy"]
    marked = frozenset(sid for e in hier["enclosures"] for sid in e["activationRefs"])
    kinds: dict[str, dict[str, Any]] = {
        x["partialRef"]: {"kind": "expansion", "macro": x["ownerMacroRef"]} for x in hier["expansions"]
    }
    kinds.update({e["partialRef"]: {"kind": "enclosure", "ownerStep": e["ownerStepRef"]} for e in hier["enclosures"]})
    trans_sem = {
        t["id"]: {
            "cond": disp(t["conditionRef"], top=True), "conditionRef": t["conditionRef"],
            **_con_retardo(exprs.get(t["conditionRef"])), **_numericas(exprs.get(t["conditionRef"]), numericas),
        }
        for t in doc["transitions"]
    }
    partials = tuple(
        {"id": p["id"], "label": p["label"], "owner": p.get("ownerRef"), **kinds.get(p["id"], {"kind": "partial"})}
        for p in doc["partials"] if p["id"] != "g" and p["stepRefs"]
    )
    macros_base = tuple(
        (x["id"], e["partialRef"], e["entryRef"], e["exitRef"], None if x["partialRef"] == "g" else x["partialRef"])
        for x in hier["macros"] for e in hier["expansions"] if e["id"] == x["expansionRef"]
    )
    drafts = tuple({"id": d["id"], "from": d["fromRef"], "to": d["toRef"]} for d in doc.get("draftLinks", []))
    inputs = tuple(sorted((v["id"] for v in doc["variables"] if v["role"] == "input"), key=lambda i: (names[i], i)))
    numeric_inputs = {
        v["id"]: v["type"]["kind"] for v in doc["variables"] if v["role"] == "input" and v["type"]["kind"] != "bool"
    }
    tr_ids = frozenset(t["id"] for t in doc["transitions"])
    vivos = frozenset(s["id"] for s in doc["steps"]) | tr_ids | frozenset(x["id"] for x in hier["macros"])
    return {
        "names": names, "exprs": exprs, "disp_cache": disp_cache, "texts": texts, "where": where,
        "acts": acts, "marked": marked, "trans_sem": trans_sem, "partials": partials,
        "macros_base": macros_base, "drafts": drafts, "inputs": inputs, "numericInputs": numeric_inputs,
        "tr_ids": tr_ids, "vivos": vivos,
    }


def _obtener_base_doc(doc: dict[str, Any], names: dict[str, str]) -> dict[str, Any]:
    usar_cache = _CACHE_VISTA_ACTIVA and esta_sellado(doc)
    if usar_cache:
        en_cache = _CACHE_DOC_VISTA.get(id(doc))
        if en_cache is not None and en_cache[0] is doc:
            _CACHE_DOC_VISTA.move_to_end(id(doc))
            return en_cache[1]
    prev_base = next(reversed(_CACHE_DOC_VISTA.values()))[1] if (usar_cache and _CACHE_DOC_VISTA) else None
    base = _construir_base_doc(doc, names, prev_base)
    if usar_cache:
        _CACHE_DOC_VISTA[id(doc)] = (doc, base)
        if len(_CACHE_DOC_VISTA) > _MAX_CACHE_DOC_VISTA:
            _CACHE_DOC_VISTA.popitem(last=False)
    return base


class Vista:
    """Un modelo con su sesión bajo unas lecturas dadas: lo que se dibuja en una ventana o en un panel."""

    def __init__(self, key: str, title: str, help_text: str, build: Build,
                 options: dict[str, str], init: dict[str, Any] | None = None,
                 batches: list[tuple[int, int, dict[str, Any]]] = (), budget: int = 10_000,
                 hidden: frozenset[str] | set[str] = frozenset(), bars: list[dict[str, Any]] | None = None,
                 presentation: dict[str, Any] | None = None, link_styles: dict[str, Any] | None = None,
                 draft_actions: list[dict[str, Any]] | None = None,
                 action_layouts: dict[str, str] | None = None, comments: dict[str, str] | None = None,
                 orientations: dict[str, str] | None = None, *, con_enlaces: bool = True) -> None:
        m, layout = build()
        # comentarios de etapas y transiciones (presentación: nunca entran en el significado ni en la simulación)
        self.comments = {n["elementRef"]: n["text"] for n in (presentation or {}).get("notes", [])
                         if isinstance(n, dict) and n.get("kind") == "comment" and isinstance(n.get("text"), str)
                         and n["text"] and isinstance(n.get("elementRef"), str)} if comments is None else dict(comments)
        self.draft_actions = draft_actions or []  # acciones sueltas o sin completar, ya con su texto (editor; no se simulan)
        self.hidden = set(hidden)  # transiciones cuya etiqueta no se dibuja (presentación)
        self.bars = bars or []     # barras de simultaneidad y de alternativa (presentación)
        if presentation is not None:
            self.hidden = {l["elementRef"] for l in presentation.get("elementLayouts", []) if l.get("labelVisible") is False}
            self.bars = presentation.get("barras", [])
        styles = link_styles if link_styles is not None else (presentation or {}).get("linkStyles", {})
        crudos = action_layouts if action_layouts is not None else (presentation or {}).get("actionLayouts", {})
        # colocación de las acciones de cada etapa (presentación); lo que no se conoce vale «fila»
        self.action_layouts = {k: v for k, v in (crudos if isinstance(crudos, dict) else {}).items()
                               if v in ("fila", "fila-separada", "matriz-2", "columna")}
        # sentido de la evolución a través de cada transición (presentación); lo que no se conoce vale «abajo»
        giros = orientations if orientations is not None else (presentation or {}).get("transitionOrientations", {})
        self.orientations = {k: v for k, v in (giros if isinstance(giros, dict) else {}).items()
                             if v in ("derecha", "arriba", "izquierda")}
        doc = m.doc if isinstance(m, M) else m
        self.key, self.options, self.doc = key, options, doc
        self.texts: dict[str, str] = {}
        self.where: dict[str, str] = {}
        try:
            self.names = display_names(doc)
        except (KeyError, TypeError, AttributeError):
            self.names = {}  # documento dañado: se muestran los ID tal cual
        res = validate_model(doc, options)
        from .routing import validar_barras
        res.diagnostics.extend(validar_barras(doc, self.bars))
        self.compile_diags = [d for d in res.diagnostics if d.blocks_start]
        self._s: Session | None = None
        self._evo: tuple[list[dict[str, Any]], int, dict[str, Any] | None, dict[str, Any] | None] | None = None  # ver _ultima_evolucion
        self._start_diags: list = []
        self._arrancada = True  # (nada que arrancar si no hay sesión)
        if res.can_simulate:
            cm = res.model
            # Entradas: su valor inicial del modelo, salvo lo que fije el guion
            start = {v["id"]: v["initialValue"] for v in doc["variables"] if v["role"] == "input"}
            start.update(init or {})
            self._s = Session(cm, scenario(cm, start, batches, max_contexts=1_000_000), budget=budget, options=options)
            self._arrancada = False  # `Session.start` es lo que cuesta: se hace al usar la sesión (`s` o `start_diags`), no al construir
        try:
            self.model = self._structure(key, title, help_text, doc, res.can_simulate, layout)
            self.names.update({b["id"]: b["label"] for b in self.model["bars"]})  # «Simultaneidad 1», no el ID de la barra
            from .annotations import visual_notes
            self.model["annotations"] = visual_notes(presentation or {})
            if self.comments:
                action_comments = {
                    a["id"]: (a["stepRef"], self.comments[a["id"]])
                    for a in doc["actions"] if a["id"] in self.comments
                }
                if action_comments:
                    self.model["actionComments"] = action_comments
            self.model["linkStyles"] = styles
            self.model["draftActions"] = self.draft_actions
            self.model["actionLayouts"] = self.action_layouts  # colocación de las acciones de cada etapa o grupo suelto
            if con_enlaces:
                from .routing import enlaces
                self.model["links"] = enlaces(self.model)
        except (KeyError, TypeError, ValueError, AttributeError, IndexError):
            # Documento demasiado dañado para dibujarlo: no se dibuja nada y se listan los errores
            self.texts = {}
            self.model = {"key": key, "names": self.names, "title": title, "help": help_text, "compilable": False, "steps": [],
                          "macros": [], "partials": [], "transitions": [], "inputs": [], "numericInputs": {}}

    # La sesión se crea al construir la vista (mismos errores, mismo momento) pero se arranca al primer uso: quien solo dibuja o valida
    # (el editor) no paga el arranque, y quien simula lo paga al pedir `s` o `start_diags`, con el mismo resultado de siempre.
    def _arrancar(self) -> None:
        if not self._arrancada:
            self._arrancada = True
            self._start_diags = self._s.start()

    @property
    def s(self) -> Session | None:
        self._arrancar()
        return self._s

    @s.setter
    def s(self, sesion: Session | None) -> None:
        self._s, self._arrancada = sesion, True

    @property
    def start_diags(self) -> list:
        self._arrancar()
        return self._start_diags

    @start_diags.setter
    def start_diags(self, diagnosticos: list) -> None:
        self._arrancar()  # (como antes: el arranque ya se había hecho cuando alguien reemplazaba los diagnósticos)
        self._start_diags = diagnosticos

    def _construir_barras(
        self, vivos: frozenset[str], tr_ids: frozenset[str]
    ) -> tuple[list[dict[str, Any]], set[tuple[str, str, str]]]:
        barras, cubiertos = [], set()
        for n, b in enumerate(self.bars, 1):
            arriba = [i for i in b.get("arriba", []) if i in vivos]
            abajo = [i for i in b.get("abajo", []) if i in vivos]
            barras.append({
                "id": b["id"], "kind": b["kind"], "x": _num(b["x"]), "y": _num(b["y"]),
                "ancho": _num(b["ancho"]), "arriba": arriba, "abajo": abajo,
                "label": f"{'Simultaneidad' if b['kind'] == 'Y' else 'Alternativa'} {n}",
            })
            for a_ in arriba:
                for z in abajo:
                    if a_ in tr_ids and z not in tr_ids:
                        cubiertos.add((a_, z, "post"))
                    elif z in tr_ids and a_ not in tr_ids:
                        cubiertos.add((z, a_, "pre"))
        return barras, cubiertos

    def _structure(self, key: str, title: str, help_text: str, doc: dict[str, Any], compilable: bool,
                   layout: Layout | None) -> dict[str, Any]:
        lay = layout or {}
        faltan = any(
            x["id"] not in lay
            for x in (*doc["steps"], *doc["hierarchy"]["macros"], *doc["transitions"])
        )
        layout = {**auto_layout(doc), **lay} if faltan else lay
        base = _obtener_base_doc(doc, self.names)
        self.texts = dict(base["texts"])
        self.where = dict(base["where"])
        barras, cubiertos = self._construir_barras(base["vivos"], base["tr_ids"])
        acts, marked, trans_sem = base["acts"], base["marked"], base["trans_sem"]
        steps = [
            {
                "id": s["id"], "label": s["label"], "initial": s["initial"],
                "x": layout[s["id"]][0], "y": layout[s["id"]][1],
                "partial": None if s["partialRef"] == "g" else s["partialRef"],
                "kind": s["kind"], "activation": s["id"] in marked,
                "actions": [_copiar_accion(a) for a in acts.get(s["id"], ())],
                "actionLayout": self.action_layouts.get(s["id"], "fila"),
                **({"comment": self.comments[s["id"]]} if s["id"] in self.comments else {}),
            }
            for s in doc["steps"]
        ]
        transitions = []
        for t in doc["transitions"]:
            tid = t["id"]
            pre_dib = (
                [s for s in t["preRefs"] if (tid, s, "pre") not in cubiertos]
                if cubiertos else list(t["preRefs"])
            )
            post_dib = (
                [s for s in t["postRefs"] if (tid, s, "post") not in cubiertos]
                if cubiertos else list(t["postRefs"])
            )
            transitions.append({
                "id": tid, "label": self.names[tid], "showLabel": tid not in self.hidden,
                "preDib": pre_dib, "postDib": post_dib,
                "simulPre": len(pre_dib) > 1, "simulPost": len(post_dib) > 1,
                "pre": list(t["preRefs"]), "post": list(t["postRefs"]), "partial": t["partialRef"],
                **_copiar_trans_sem(trans_sem[tid]), "x": layout[tid][0], "y": layout[tid][1],
                **({"orient": self.orientations[tid]} if tid in self.orientations else {}),
                **({"comment": self.comments[tid]} if tid in self.comments else {}),
            })
        macros = [
            {
                "id": mid, "x": layout[mid][0], "y": layout[mid][1],
                "expansion": exp, "entry": ent, "exit": sal, "partial": par,
            }
            for mid, exp, ent, sal, par in base["macros_base"]
        ]
        return {
            "key": key, "title": title, "help": help_text, "compilable": compilable, "names": self.names,
            "bars": barras, "steps": steps, "macros": macros,
            "partials": [dict(p) for p in base["partials"]],
            "transitions": transitions, "drafts": [dict(d) for d in base["drafts"]],
            "inputs": list(base["inputs"]), "numericInputs": dict(base["numericInputs"]),
        }

    def _verdades(self, eventos: dict[str, bool] | None = None) -> dict[str, bool]:
        """Lectura pura de los nodos con el mismo entorno efectivo que Session.observe()."""
        if self.s is None or self.s.z is None:
            return {}
        env = _Env(self.s.cm, self.s.z, eventos, self.s.options)
        valores = {}
        for expresion in self.s.cm.exprs.values():
            pendientes = [expresion.node]
            while pendientes:
                nodo = pendientes.pop()
                pendientes.extend(nodo.kids)
                if nodo.op not in (*_CMP, "delay", "ref", "active", "activePartial", "activeMacro", "lit", "rise", "fall", "not", "and", "or"):
                    continue
                try:
                    valor = ex.evaluate(nodo, env)
                except (DiagnosticError, KeyError, ArithmeticError):
                    continue  # un cálculo no definido no se presenta como verdadero
                if type(valor) is bool:
                    valores[nodo.key] = valor
        # El límite de una acción se presenta como NOT d/X, aunque no sea un nodo compilado.
        w = self.s.z
        for a in self.doc["actions"]:
            if "limitUs" not in a:
                continue
            key = f"@limit:{a['id']}.0"
            sid = a["stepRef"]
            activa = env.active(sid)
            now = w.frozen.get(self.s.cm.steps[sid].partial, w.time)
            valores[key] = activa and now - w.since.get(sid, now) >= int(a["limitUs"])
            valores[key + ".1"] = activa
            valores[f"@limit:{a['id']}"] = not valores[key]
        return valores

    def _ultima_evolucion(self, registros: list[dict[str, Any]]) -> dict[str, Any] | None:
        """Último registro `evolucion` de la traza sin recorrerla entera en cada refresco (la traza llega a 10^6): se recuerda
        hasta dónde se ha mirado y cuál fue la última; solo se examinan los registros añadidos desde entonces. La memoria vale
        mientras sea la misma lista y su último registro mirado siga en su sitio; con otra sesión, un reinicio o una traza
        sustituida o acortada se busca de nuevo desde el final, como siempre."""
        n = len(registros)
        c = self._evo
        if c is not None and c[0] is registros and c[1] <= n and (c[1] == 0 or registros[c[1] - 1] is c[2]):
            desde, ultima = c[1], c[3]
        else:
            desde, ultima = 0, None
        i = n - 1
        while i >= desde:
            if registros[i]["kind"] == "evolucion":
                ultima = registros[i]
                break
            i -= 1
        self._evo = (registros, n, registros[n - 1] if n else None, ultima)
        return ultima

    def state(self) -> dict[str, Any]:
        s = self.s
        out: dict[str, Any] = {"truth": {}}
        if s is None:  # no compila: se dibuja la estructura y se listan los errores
            out.update({"status": "no-compilable", "diagnostics": [self._diag(d) for d in self.compile_diags],
                        "time": "—", "situation": [], "transitions": {}, "outputs": {}, "values": {}, "temporal": {},
                        "lastCleared": [], "trace": [], "nextEvent": None, "blocked": None})
            return out
        out.update({"status": s.status, "diagnostics": [self._diag(d) for d in (self.start_diags or s.diagnostics)[-2:]]})
        if s.z is None:
            return out
        obs = s.observe()
        ultima_evolucion = self._ultima_evolucion(s.trace.records)
        closed = next((r["kind"] for r in reversed(s.trace.records) if r["kind"] in ("estable", "fallo", "limite")), None)
        last_stable = next((r for r in reversed(s.trace.records) if r["kind"] == "estable" and "reason" not in r), None)
        contexto = next((r for r in reversed(s.trace.records) if r["kind"] == "contexto"), None)
        mismo_instante = contexto is not None and int(contexto["timeUs"]) == int(obs["timeUs"])
        recientes = []
        if mismo_instante:
            for r in reversed(s.trace.records):
                if r["kind"] == "contexto":
                    break
                recientes.extend(a for asignacion in r.get("assignments", []) for a in asignacion.get("authors", []))
        acciones = {a for o in obs["outputs"].values() for a in o.get("contributors", [])}
        if closed == "estable":
            acciones.update(recientes)
        acciones.update(f["order"] for f in obs.get("forces", []))
        out.update({
            "activeActions": sorted(acciones),
            "truth": self._verdades({k: True for k in contexto.get("events", [])} if mismo_instante and closed == "estable" else None),
            "time": t_s(obs["timeUs"]), "timeUs": obs["timeUs"], "situation": obs["situation"],
            "macros": obs.get("macros", {}), "forces": obs.get("forces", []),
            "virtual": obs.get("recorrido", {}).get("virtualSituation"),
            "unstable": last_stable.get("virtualSteps", []) if last_stable and closed == "estable" else [],
            "transitions": obs["transitions"], "outputs": obs["outputs"],
            "values": {k: v for k, v in obs["values"].items()},
            "variableReadouts": {k: ("1" if v else "0") if isinstance(v, bool) else str(v).replace(".", ",")
                                 for k, v in obs["values"].items()},
            "temporal": self._ocurrencias({k: self._temporizador(k, v, obs["timeUs"])
                                           for k, v in obs["temporal"].items()
                                           if not k.startswith(ELAPSED_WAKE_PREFIX)}),
            "lastCleared": ultima_evolucion["cleared"] if ultima_evolucion and closed == "estable" else [],  # un contexto fallido no franquea
            "trace": [x for x in (describe(r, self.texts, self.names) for r in s.trace.records[-60:]) if x],
            "nextEvent": self._next(), "nextEventUs": self._next_us(),
            "blocked": self._blocked(closed),
        })
        return out

    def _diag(self, d: Any) -> dict[str, Any]:
        """Diagnóstico para mostrar: el elemento sigue siendo su ID (el dibujo lo busca), el texto (también el de la
        evidencia) usa nombres."""
        x = d.to_dict()
        out = {**x, **{k: substitute(x[k], self.names) for k in ("message", "correction") if isinstance(x.get(k), str)}}
        if isinstance(x.get("evidence"), dict):
            out["evidence"] = {k: substitute(v, self.names) if isinstance(v, str) else v for k, v in x["evidence"].items()}
        return out

    def _blocked(self, closed: str | None) -> dict[str, Any] | None:
        """Contexto rechazado: hasta dónde el recorrido está determinado y qué elemento queda en cuestión
        (documento 04, fila «Incidencia»: diagnóstico con valores candidatos, nunca estable por omisión)."""
        if self.s.status != "error" or closed != "fallo":
            return None
        rec = next(r for r in reversed(self.s.trace.records) if r["kind"] == "fallo")
        if "situationCandidate" not in rec:
            return None
        d = rec["diagnostics"][0]
        return {"reached": rec["situationCandidate"], "proposed": rec.get("proposedSet", []),
                "element": d.get("element"), "question": d.get("question"), "lastStable": sorted(self.s.z.situation)}

    def _ocurrencias(self, temporal: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
        """Añade a cada temporizador `nth`: cuál de las apariciones de su `token` (la duración como se escribe en la
        receptividad, «3s») en el texto de su expresión es la suya, para que el dibujo ponga el tiempo transcurrido
        encima de esa duración. Los retardos de una expresión se escriben en el orden de su árbol y cada uno escribe su
        t1 y su t2, salvo los que valen 0 s."""
        por_expr: dict[str, list[str]] = {}
        for k, t in temporal.items():
            por_expr.setdefault(t["expr"], []).append(k)
        for claves in por_expr.values():
            vistos: dict[str, int] = {}  # cuántas veces se ha escrito ya cada duración en esta expresión
            for k in sorted(claves, key=lambda c: [int(n) for n in c.split(".")[1:]]):
                spec, t = self.s.cm.temporals[k], temporal[k]
                escritas = []
                for d in (spec.d1, spec.d2):
                    if d:
                        escritas.append(vistos.get(_dur(d), 0))
                        vistos[_dur(d)] = vistos.get(_dur(d), 0) + 1
                t["nth"] = escritas[-1 if t["off"] else 0] if escritas else 0
        return temporal

    def _temporizador(self, key: str, v: dict[str, Any], now: int) -> dict[str, Any]:
        """Un retardo t1/condición/t2 como temporizador: dónde está, en qué estado, cuánto lleva y su preset (el de
        conexión mientras cuenta o ya venció; el de desconexión mientras se mantiene tras desaparecer la base). `shown` es
        lo que se dibuja encima de la duración: solo el tiempo transcurrido mientras cuenta, «3,00 s ✓» al vencer y nada
        antes de empezar."""
        spec = self.s.cm.temporals[key]
        expr = key.split(".")[0]
        phase = v["phase"]
        off = phase == "off_pending"
        preset = spec.d2 if off else spec.d1
        counting = phase in ("on_pending", "off_pending")
        done = phase == "on"
        lleva = int(now) - int(v["intervalStart"]) if counting else (spec.d1 if done else None)
        estado = "contando" if counting else "vencido" if done else "parado"
        shown = ""
        if counting:
            shown = f"{lleva // 1000000},{(lleva % 1000000) // 10000:02d} s"
        elif done and spec.d1:
            shown = f"{spec.d1 // 1000000},{(spec.d1 % 1000000) // 10000:02d} s ✓"
        return {**v, "label": self.texts.get(expr, key), "expr": expr, "where": self.where.get(expr, expr),
                "deadlineS": None if v["deadline"] == "inactive" else t_s(v["deadline"]),
                "estado": estado, "lleva": "—" if lleva is None else t_trunc(lleva), "preset": t_s(preset),
                "shown": shown, "off": off, "token": _dur(preset), "nth": 0}

    def _next_us(self) -> int | None:
        if self.s.status != "pausada-estable":
            return None
        nxt = self.s.next_stimulus()
        return int(nxt.time) if hasattr(nxt, "time") and nxt.kind == "vencimiento" else None

    def _next(self) -> str | None:
        us = self._next_us()
        return None if us is None else t_s(us)

    def act(self, op: str, body: dict[str, Any]) -> None:
        if self.s is None:
            raise RuntimeError("Revisa los errores para poder simular.")
        if op == "entrada":
            var = body["var"]
            self.s.manual_input({var: not self.s.z.values[var]})
            self.s.step_evolution() if body.get("paso") else self.s.step_external()
        elif op == "valor":  # entrada numérica escrita por el usuario (admite coma decimal)
            var = body["var"]
            self.s.manual_input({var: input_value(self.s.cm.variables[var].type, body["texto"])})
            self.s.step_evolution() if body.get("paso") else self.s.step_external()
        elif op == "fijar":  # guion del comparador: fija entradas y procesa todo lo que ocurre en ese instante
            changes = {k: v for k, v in body["cambios"].items() if self.s.z.values.get(k) != v}
            if changes:
                self.s.manual_input(changes)
            self.s.advance_to(self.s.z.time)
        elif op == "avanzar":
            self.s.advance_to(self.s.z.time + int(body["us"]))
        elif op == "hasta":
            self.s.advance_to(max(int(body["us"]), self.s.z.time))
        elif op == "evolucion":
            self.s.step_evolution()
        elif op == "estabilizar":
            self.s.run_to_stable()
        else:
            raise ValueError(f"operación desconocida: {op}")


def input_value(t: Any, text: str) -> Any:
    """Valor de una entrada escrito a mano: «3», «-2», «2,5» o «2.5»; con el tipo y la escala de la variable."""
    raw = text.strip().replace(",", ".")
    try:
        f = Fraction(raw)
    except (ValueError, ZeroDivisionError):
        raise DiagnosticError(Diagnostic("D-TIPO", "Escribe un número.")) from None
    if t.kind == "bool":
        raise DiagnosticError(Diagnostic("D-TIPO", "Cambia esta entrada Booleana con su botón."))
    if t.kind in ("int", "duration") and f.denominator != 1:
        raise DiagnosticError(Diagnostic("D-TIPO", "Escribe un número entero."))
    if t.kind == "decimal" and (f * 10**t.scale).denominator != 1:
        raise DiagnosticError(Diagnostic(
            "D-TIPO", f"Escribe un número con un máximo de {t.scale} {'decimal' if t.scale == 1 else 'decimales'}."))
    return parse_value(t, format_value(t, f))  # forma canónica; parse_value comprueba el rango


# --- Posiciones ------------------------------------------------------------------------------

STEP_DY = 120     # entre etapas: la transición queda a 60 (tres pasos de rejilla)
BRANCH_DX = 150   # entre ramas
PARTIAL_GAP = 260  # entre parciales, para que quepan las acciones


def auto_layout(doc: dict[str, Any]) -> Layout:
    """Coloca por niveles las etapas, macroetapas y transiciones de cada parcial: las etapas iniciales arriba y
    cada transición bajo sus etapas anteriores. Es un dibujo de reserva para modelos sin presentación: no
    pretende la disposición que elegiría una persona."""
    hier = doc.get("hierarchy") or {}
    nodes = [(s["id"], s.get("partialRef"), s.get("initial") or s.get("kind") == "entry") for s in doc.get("steps", [])]
    nodes += [(x["id"], x.get("partialRef"), False) for x in hier.get("macros", [])]
    trans = doc.get("transitions", [])
    order = [p["id"] for p in doc.get("partials", [])]
    order = [p for p in order if p == "g"] + [p for p in order if p != "g"]
    out: Layout = {}
    x0 = 60.0
    for pid in order + [None]:
        mine = [n for n in nodes if (n[1] == pid if pid is not None else n[1] not in order)]
        if not mine:
            continue
        ids = [n[0] for n in mine]
        succ: dict[str, list[str]] = {i: [] for i in ids}
        for t in trans:
            for a in t.get("preRefs", []):
                if a in succ:
                    succ[a] += [b for b in t.get("postRefs", []) if b in succ and b not in succ[a]]
        rank: dict[str, int] = {}
        roots = [n[0] for n in mine if n[2]] or ids[:1]
        while len(rank) < len(ids):
            base = max(rank.values(), default=-1) + 1
            queue = deque()
            for r in roots:
                if r not in rank:
                    rank[r] = base
                    queue.append(r)
            while queue:
                a = queue.popleft()
                for b in succ[a]:
                    if b not in rank:
                        rank[b] = rank[a] + 1
                        queue.append(b)
            roots = [i for i in ids if i not in rank][:1]
        rows: dict[int, list[str]] = {}
        for i in ids:
            rows.setdefault(rank[i], []).append(i)
        width = max(len(r) for r in rows.values())
        cx = x0 + (width - 1) * BRANCH_DX / 2
        for k, row in rows.items():
            for j, i in enumerate(row):
                out[i] = (cx + (j - (len(row) - 1) / 2) * BRANCH_DX, 60.0 + k * STEP_DY)
        # Cada transición, bajo sus etapas anteriores (o sobre las siguientes si no tiene); las que salen de las
        # mismas etapas se reparten a lo ancho
        groups: dict[tuple[str, ...], list[dict[str, Any]]] = {}
        for t in trans:
            if t.get("id") in out:
                continue
            pre = [p for p in t.get("preRefs", []) if p in out and p in succ]
            post = [p for p in t.get("postRefs", []) if p in out and p in succ]
            if pre or post:
                groups.setdefault(tuple(pre) if pre else ("→",) + tuple(post), []).append(t)
        for key, ts in groups.items():
            for j, t in enumerate(ts):
                ref = [p for p in t.get("preRefs", []) if p in out] or [p for p in t.get("postRefs", []) if p in out]
                x = sum(out[p][0] for p in ref) / len(ref) + (j - (len(ts) - 1) / 2) * BRANCH_DX
                y = (max(out[p][1] for p in ref) + STEP_DY / 2) if key[0] != "→" else (min(out[p][1] for p in ref) - STEP_DY / 2)
                out[t["id"]] = (x, y)
        x0 += (width - 1) * BRANCH_DX + PARTIAL_GAP + 2 * 44
    for t in trans:  # sin etapas conocidas: abajo a la izquierda, para que al menos se vean
        out.setdefault(t["id"], (60.0, 60.0 + (len(out) + 1) * STEP_DY / 2))
    return out


def layout_from_presentation(pres: dict[str, Any], view: str | None = None) -> Layout:
    """Posiciones de una presentación (documento 09, elementLayouts); por defecto, las de su primera vista."""
    views = [v["id"] for v in pres.get("views", [])]
    view = view or (views[0] if views else None)
    out: Layout = {}
    for lay in pres.get("elementLayouts", []):
        if view is None or lay.get("viewRef") == view:
            try:
                out[lay["elementRef"]] = (_num(lay["x"]), _num(lay["y"]))
            except (KeyError, TypeError, ValueError, ZeroDivisionError):
                continue  # posición ilegible: el elemento se coloca solo
    return out


def presentation_for(doc: dict[str, Any], layout: Layout) -> dict[str, Any]:
    """Presentación con las posiciones dadas, en la vista principal (el formato de grafcet/editor.py)."""
    pres = new_presentation(doc["id"])
    view = pres["views"][0]["id"]
    known = {s["id"] for s in doc["steps"]} | {t["id"] for t in doc["transitions"]}
    known |= {x["id"] for x in doc["hierarchy"]["macros"]}
    pres["elementLayouts"] = [{"elementRef": i, "viewRef": view, "x": _coord(x), "y": _coord(y)}
                              for i, (x, y) in layout.items() if i in known]
    return pres
