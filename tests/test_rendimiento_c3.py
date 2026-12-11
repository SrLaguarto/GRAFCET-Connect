"""Pruebas de equivalencia exacta para la tanda C3 (copia JSON y huella canónica).

Conserva copias literales de las implementaciones anteriores de:
- `grafcet.canonical._string`, `_emit`, `canonical_text`, `canonical_bytes`, `digest`
- `grafcet.model.semantic_projection`, `compute_revision`

y comprueba:
1. `_copiar_json` produce un objeto igual a `copy.deepcopy`, sin ningún subobjeto mutable
   compartido con el original, sobre todo el corpus y sobre tipos no JSON.
2. `canonical_text`, `canonical_bytes`, `digest`, `semantic_projection` y `compute_revision`
   son idénticos byte a byte (y en los casos de error) a la versión anterior sobre el corpus
   y casos difíciles.
3. Una secuencia larga de ediciones, deshacer y rehacer produce exactamente las mismas
   revisiones y documentos que la versión anterior, con sellos comprobados.
"""
from __future__ import annotations

import copy
from fractions import Fraction
import hashlib
import os
from pathlib import Path
import re
import tempfile
import unittest
from typing import Any
from unittest import mock

from grafcet import canonical, editor, model
from grafcet.canonical import CanonicalError, MAX_JSON_DEPTH, MAX_META_INT
from grafcet.contenedor import extraer
from grafcet.editor import Editor, _copiar_json, new_grafcet_document
from grafcet.examples import EJEMPLOS
from grafcet.ids import IdGenerator
from grafcet.model import COMPROBAR_SELLOS, FIELDS, validate_model
from grafcet.persistence import open_project
from grafcet.view import presentation_for

RAIZ = Path(__file__).resolve().parents[1]
EXAMEN = RAIZ / "artifacts" / "escena_examen" / "Examen grande (escalonado).grafnet"


# --- Copias literales de las implementaciones anteriores -------------------------------

_ESPECIAL_ANTERIOR = re.compile(r'["\\\x00-\x1f\ud800-\udfff]')


def _string_anterior(s: str, out: list[str]) -> None:
    if _ESPECIAL_ANTERIOR.search(s) is None:
        out.append('"' + s + '"')
        return
    out.append('"')
    for ch in s:
        o = ord(ch)
        if ch == '"':
            out.append('\\"')
        elif ch == "\\":
            out.append("\\\\")
        elif o < 0x20:
            out.append("\\u%04x" % o)
        elif 0xD800 <= o <= 0xDFFF:
            raise CanonicalError("sustituto Unicode aislado")
        else:
            out.append(ch)
    out.append('"')


def _emit_anterior(value: Any, out: list[str], depth: int) -> None:
    if depth > MAX_JSON_DEPTH:
        raise CanonicalError("profundidad excesiva")
    if value is None:
        out.append("null")
    elif value is True:
        out.append("true")
    elif value is False:
        out.append("false")
    elif isinstance(value, int):
        if not 0 <= value <= MAX_META_INT:
            raise CanonicalError(f"entero nativo fuera de metadatos: {value}")
        out.append(str(value))
    elif isinstance(value, float):
        raise CanonicalError("Guarda el número con su tipo y su valor en texto.")
    elif isinstance(value, str):
        _string_anterior(value, out)
    elif isinstance(value, (list, tuple)):
        out.append("[")
        for i, item in enumerate(value):
            if i:
                out.append(",")
            _emit_anterior(item, out, depth + 1)
        out.append("]")
    elif isinstance(value, dict):
        out.append("{")
        for i, key in enumerate(sorted(value)):
            if not isinstance(key, str):
                raise CanonicalError("clave no textual")
            if i:
                out.append(",")
            _string_anterior(key, out)
            out.append(":")
            _emit_anterior(value[key], out, depth + 1)
        out.append("}")
    else:
        raise CanonicalError(f"tipo no serializable: {type(value).__name__}")


def canonical_text_anterior(value: Any) -> str:
    out: list[str] = []
    _emit_anterior(value, out, 0)
    return "".join(out)


def canonical_bytes_anterior(value: Any) -> bytes:
    return canonical_text_anterior(value).encode("utf-8")


def digest_anterior(value: Any) -> str:
    return hashlib.sha256(canonical_bytes_anterior(value)).hexdigest()


def semantic_projection_anterior(doc: dict[str, Any]) -> dict[str, Any]:
    def by_id(items: list[dict[str, Any]], drop: set[str], set_fields: set[str]) -> list[dict[str, Any]]:
        out = []
        for it in sorted((i for i in items if isinstance(i, dict)), key=lambda i: str(i.get("id"))):
            d = {k: (sorted(v) if k in set_fields and isinstance(v, list) else v)
                 for k, v in it.items() if k not in drop}
            out.append(d)
        return out

    exprs = []
    for e in sorted((i for i in doc.get("expressions", []) if isinstance(i, dict)), key=lambda i: str(i.get("id"))):
        if e.get("mode") == "executable":
            exprs.append({
                "id": e.get("id"),
                "mode": "executable",
                "meaning": e.get("meaning"),
                "boundIds": sorted(set((e.get("bindings") or {}).values())),
            })
        else:
            exprs.append({"id": e.get("id"), "mode": e.get("mode"), "text": e.get("text")})
    h = doc.get("hierarchy") or {}
    proj = {
        "id": doc.get("id"),
        "partials": by_id(doc.get("partials", []), {"label"}, {"stepRefs", "transitionRefs"}),
        "steps": by_id(doc.get("steps", []), {"label"}, {"actionRefs"}),
        "transitions": by_id(doc.get("transitions", []), {"label"}, {"preRefs", "postRefs"}),
        "variables": by_id(doc.get("variables", []), {"name"}, set()),
        "expressions": exprs,
        "actions": by_id(doc.get("actions", []), set(), set()),
        "forces": by_id(doc.get("forces", []), set(), {"targetSteps"}),
        "macros": by_id(h.get("macros", []), {"label"}, set()),
        "expansions": by_id(h.get("expansions", []), set(), set()),
        "enclosures": by_id(h.get("enclosures", []), set(), {"activationRefs"}),
        "draftLinks": by_id(doc.get("draftLinks", []), set(), set()),
    }
    known = FIELDS["model"][0] | FIELDS["model"][1]
    unknown = {k: v for k, v in doc.items() if k not in known}
    if unknown:
        proj["unknown"] = unknown
    ext = {k: v for k, v in (doc.get("extensions") or {}).items()
           if not (isinstance(v, dict) and v.get("affectsSemantics") is False)}
    if ext:
        proj["semanticExtensions"] = ext
    return proj


def compute_revision_anterior(doc: dict[str, Any]) -> str:
    return "rev-" + digest_anterior(semantic_projection_anterior(doc))[:24]


# --- Ayudantes de carga e inspección ---------------------------------------------------

def _cargar_grafnet(ruta: Path) -> list[dict[str, Any]]:
    with tempfile.TemporaryDirectory() as tmp:
        extraer(ruta.read_bytes(), Path(tmp), b"0" * 32, "importar")
        proyecto = open_project(Path(tmp))
        return list(proyecto.documents.values())


def _corpus_documentos() -> list[tuple[str, dict[str, Any]]]:
    docs: list[tuple[str, dict[str, Any]]] = []
    for clave, (_titulo, _ayuda, construir) in EJEMPLOS.items():
        modelo, pos = construir()
        doc = modelo.doc if hasattr(modelo, "doc") else modelo
        docs.append((f"ejemplo:{clave}:model", copy.deepcopy(doc)))
        docs.append((f"ejemplo:{clave}:presentation", presentation_for(doc, pos)))
    for ruta in sorted((RAIZ / "tests").rglob("*.grafnet")):
        rel = ruta.relative_to(RAIZ).as_posix()
        for doc in _cargar_grafnet(ruta):
            docs.append((f"tests:{rel}:{doc.get('family')}", doc))
    if EXAMEN.exists():
        for doc in _cargar_grafnet(EXAMEN):
            docs.append((f"examen:{doc.get('family')}", doc))
    return docs


def _ids_mutables(obj: Any) -> set[int]:
    ids: set[int] = set()
    pila = [obj]
    while pila:
        actual = pila.pop()
        if isinstance(actual, (str, int, float, bool, type(None), Fraction)):
            continue
        if isinstance(actual, tuple):
            pila.extend(actual)
            continue
        oid = id(actual)
        if oid in ids:
            continue
        ids.add(oid)
        if isinstance(actual, dict):
            pila.extend(actual.values())
        elif isinstance(actual, (list, set)):
            pila.extend(actual)
    return ids


def _resultado(fn: Any, valor: Any) -> tuple[str, Any]:
    try:
        return ("ok", fn(valor))
    except CanonicalError as exc:
        return ("canonical_error", str(exc))
    except TypeError as exc:
        return ("type_error", type(exc).__name__)


def _secuencia_ediciones(ed: Editor) -> list[str]:
    revisiones: list[str] = [ed.revision]

    def anotar() -> None:
        revisiones.append(ed.revision)
        validate_model(ed.model)

    v_m = ed.add_variable("marcha", "input", {"kind": "bool"})
    anotar()
    v_p = ed.add_variable("paro", "input", {"kind": "bool"})
    anotar()
    v_k = ed.add_variable("motor", "output", {"kind": "bool"})
    anotar()
    v_c = ed.add_variable("cuenta", "internal", {"kind": "int"})
    anotar()

    s0 = ed.add_step("g", "0", initial=True, at=(100, 100))
    anotar()
    s1 = ed.add_step("g", "1", at=(100, 260))
    anotar()
    s2 = ed.add_step("g", "2", at=(260, 260))
    anotar()

    t1, _ = ed.add_transition("g", "marcha", [s0], [s1], at=(100, 180))
    anotar()
    t2, _ = ed.add_transition("g", "paro", [s1], [s0], at=(100, 340))
    anotar()
    ed.connect(t1, s2)
    anotar()

    a1 = ed.add_continuous_action(s1, v_k, "true", limit_us=500_000)
    anotar()
    ed.add_stored_action(s2, v_c, "activation", "cuenta + 1")
    anotar()
    ed.update_action(a1, v_k, "continuous", "NOT paro", limit_us=250_000)
    anotar()

    ed.set_condition(t2, "X1 AND paro")
    anotar()
    ed.rename(s1, "10")
    anotar()
    def cargar_etiqueta_repetida(modelo: dict[str, Any], _presentacion: dict[str, Any]) -> None:
        etapa = next(s for s in modelo["steps"] if s["id"] == s2)
        etapa["label"] = "10"

    ed._txn("editar un documento antiguo", cargar_etiqueta_repetida)
    anotar()
    ed.rename(s2, "2")
    anotar()
    ed.rename(v_k, "bomba")
    anotar()
    ed.set_initial(s2, True)
    anotar()
    ed.set_initial(s2, False)
    anotar()

    ed.move(s0, 120, 100)
    anotar()
    ed.move_many({s1: (120, 260), s2: (280, 260)})
    anotar()
    ed.set_comment(s0, "Línea 1\nLínea 2\t\"comillas\"\\barra")
    anotar()
    did = ed.add_draft_action((360, 260), {"tipo": "continua", "variable": v_k, "orden": 0})
    anotar()
    bid = ed.add_bar("Y", (180, 220), 160)
    anotar()
    ed.bar_link(bid, "arriba", t1)
    anotar()

    mac = ed.add_macro("g", "M1", at=(420, 100))
    anotar()
    ed.set_step_kind(s2, "enclosing")
    anotar()
    enc = ed.new_enclosure(s2, "R1")
    anotar()
    sr = ed.add_step(enc.partial, "20", at=(420, 320))
    anotar()
    ed.set_activation(sr, True)
    anotar()
    p2 = ed.add_partial("G2")
    anotar()
    s30 = ed.add_step(p2, "30", initial=True, at=(600, 100))
    anotar()
    ed.add_force(s0, p2, "explicit", [s30])
    anotar()

    frag = ed.copy([s0, t1, s1])
    ed.paste(frag, "g", at=(100, 500))
    anotar()
    ed.delete([mac.macro])
    anotar()
    ed.delete_draft_actions([did])
    anotar()

    total_deshacer = len(ed.undo_stack)
    for _ in range(total_deshacer):
        ed.undo()
        anotar()
    for _ in range(total_deshacer):
        ed.redo()
        anotar()
    for _ in range(5):
        ed.undo()
        anotar()
    ed.add_step("g", "99", at=(700, 700))
    anotar()
    return revisiones


class _MiStr(str):
    pass


class _MiInt(int):
    pass


class _MiDict(dict):
    pass


class _MiList(list):
    pass


class RendimientoC3Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus = _corpus_documentos()
        assert cls.corpus

    def test_copia_json_equivalente_y_sin_subobjetos_compartidos_en_todo_el_corpus(self) -> None:
        for nombre, doc in self.corpus:
            esperado = copy.deepcopy(doc)
            copia = _copiar_json(doc)
            self.assertEqual(copia, esperado, nombre)
            self.assertTrue(_ids_mutables(copia).isdisjoint(_ids_mutables(doc)), nombre)

    def test_copia_json_tipos_no_json_y_casos_especiales(self) -> None:
        caso = {
            "tupla_con_mutables": ([1, {"a": "b"}], {"k": [2, 3]}),
            "fraccion": Fraction(3, 7),
            "conjunto": {1, 2, 3},
            "flotantes": [0.1, 1e-7, 1e21, -0.0, float("inf"), float("-inf")],
            "sub_dict": _MiDict({"x": [1, 2]}),
            "sub_list": _MiList([{"y": 3}]),
            "sub_str": _MiStr("hola"),
            "sub_int": _MiInt(7),
            "vacios": [{}, [], (), None, True, False, 0, -42],
        }
        esperado = copy.deepcopy(caso)
        copia = _copiar_json(caso)
        self.assertEqual(copia, esperado)
        self.assertTrue(_ids_mutables(copia).isdisjoint(_ids_mutables(caso)))
        self.assertIs(type(copia["sub_dict"]), _MiDict)
        self.assertIs(type(copia["sub_list"]), _MiList)
        self.assertIs(type(copia["sub_str"]), _MiStr)
        self.assertIs(type(copia["sub_int"]), _MiInt)
        self.assertIs(type(copia["tupla_con_mutables"]), tuple)
        copia["tupla_con_mutables"][0].append(99)
        self.assertEqual(caso["tupla_con_mutables"][0], [1, {"a": "b"}])

    def test_canonico_y_proyeccion_identicos_byte_a_byte_en_todo_el_corpus(self) -> None:
        for nombre, doc in self.corpus:
            self.assertEqual(canonical.canonical_text(doc), canonical_text_anterior(doc), nombre)
            self.assertEqual(canonical.canonical_bytes(doc), canonical_bytes_anterior(doc), nombre)
            self.assertEqual(canonical.digest(doc), digest_anterior(doc), nombre)
            if doc.get("family") == "model":
                self.assertEqual(model.semantic_projection(doc), semantic_projection_anterior(doc), nombre)
                self.assertEqual(model.compute_revision(doc), compute_revision_anterior(doc), nombre)

    def test_canonico_casos_dificiles_identicos_byte_a_byte(self) -> None:
        anidado_vacio_limite: Any = {}
        for _ in range(MAX_JSON_DEPTH):
            anidado_vacio_limite = {"a": anidado_vacio_limite}
        anidado_excesivo: Any = {"a": 1}
        for _ in range(MAX_JSON_DEPTH):
            anidado_excesivo = [anidado_excesivo]
        circular: dict[str, Any] = {}
        circular["self"] = circular

        casos: list[tuple[str, Any]] = [
            # Flotantes (todos deben rechazarse igual que antes)
            ("float_0.1", 0.1),
            ("float_1e-7", 1e-7),
            ("float_1e21", 1e21),
            ("float_-0.0", -0.0),
            ("float_en_dict", {"a": [1, 0.1]}),
            ("float_nan", float("nan")),
            ("float_inf", float("inf")),
            # Enteros frontera y grandes
            ("int_0", 0),
            ("int_max", MAX_META_INT),
            ("int_negativo", -1),
            ("int_overflow", MAX_META_INT + 1),
            ("int_grande", 10**40),
            ("int_grande_en_lista", [0, 1, 2**64]),
            # Cadenas con comillas, barras, controles, emojis, no BMP, sustitutos
            ("str_vacia", ""),
            ("str_comillas_barras", 'a"b\\c\\"d\\\\n\\t'),
            ("str_controles_todos", "".join(chr(c) for c in range(0x20))),
            ("str_bs_tab_nl_ff_cr", "a\bb\tc\nd\fe\rf"),
            ("str_literal_barra_n", r"\n\t\r\b\f"),
            ("str_unicode_emojis_no_bmp", "ñ€Ω中😀🚀\U0010ffff\u2028\u2029\x7f"),
            ("str_sustituto_alto", "ok\ud800"),
            ("str_sustituto_bajo", "\udfff"),
            ("str_sustituto_en_clave", {"\ud83d": 1}),
            # Claves desordenadas, vacíos, tuplas y subclases
            ("claves_desordenadas", {"z": 1, "a": 2, "😀": 3, "B": 4, "": 5, "a\nb": 6, '"': 7, "\\": 8}),
            ("clave_int", {1: "a"}),
            ("clave_bool", {True: "a"}),
            ("clave_none", {None: "a"}),
            ("claves_mixtas", {1: "a", "b": "c"}),
            ("listas_y_dicts_vacios", {"a": [], "b": {}, "c": [(), {}, [[]]], "d": None, "e": True, "f": False}),
            ("tupla_anidada", ("x", [1, (2, 3)], {"k": ()})),
            ("subclases", _MiDict({_MiStr("k"): _MiList([_MiInt(3), _MiStr("v")])})),
            ("tipo_no_serializable", {"f": Fraction(1, 2)}),
            # Anidamiento profundo y referencia circular
            ("anidado_limite_valido", anidado_vacio_limite),
            ("anidado_excesivo", anidado_excesivo),
            ("circular", circular),
        ]
        for etiqueta, valor in casos:
            self.assertEqual(
                _resultado(canonical.canonical_text, valor),
                _resultado(canonical_text_anterior, valor),
                f"canonical_text:{etiqueta}",
            )
            self.assertEqual(
                _resultado(canonical.canonical_bytes, valor),
                _resultado(canonical_bytes_anterior, valor),
                f"canonical_bytes:{etiqueta}",
            )
            self.assertEqual(
                _resultado(canonical.digest, valor),
                _resultado(digest_anterior, valor),
                f"digest:{etiqueta}",
            )

    def test_semantic_projection_casos_limite(self) -> None:
        doc = {
            "id": "m-borde",
            "partials": [
                {"id": 10, "label": "P10", "stepRefs": ["s2", "s1"], "transitionRefs": ["t1"]},
                {"id": 2, "label": "P2", "stepRefs": [], "transitionRefs": []},
                "no-es-dict",
                {"label": "sin-id"},
            ],
            "steps": [{"id": "s1", "label": "1", "actionRefs": ["a2", "a1"]}],
            "transitions": [{"id": "t1", "label": "T1", "preRefs": ["s1"], "postRefs": ["s2", "s1"]}],
            "variables": [{"id": "v1", "name": "x"}],
            "expressions": [
                {"id": "e1", "mode": "executable", "meaning": {"operator": "lit"}, "bindings": {}},
                {"id": "e2", "mode": "executable", "meaning": {"operator": "ref"}, "bindings": {"a": "v1"}},
                {
                    "id": "e3",
                    "mode": "executable",
                    "meaning": {"operator": "and"},
                    "bindings": {"b": "v2", "a": "v1", "c": "v1"},
                },
                {"id": "e4", "mode": "descriptive", "text": "texto libre"},
            ],
            "actions": [{"id": "a2", "mode": "continuous"}, {"id": "a1", "mode": "continuous"}],
            "forces": [{"id": "f1", "targetSteps": ["s2", "s1"]}],
            "hierarchy": {"macros": [], "expansions": [], "enclosures": []},
            "draftLinks": [],
            "campoDesconocido": {"k": "v"},
            "extensions": {
                "visual": {"affectsSemantics": False, "dato": "x"},
                "sem": {"affectsSemantics": True, "dato": "y"},
            },
        }
        self.assertEqual(model.semantic_projection(doc), semantic_projection_anterior(doc))
        self.assertEqual(model.compute_revision(doc), compute_revision_anterior(doc))

    def test_secuencia_larga_ediciones_deshacer_rehacer_mismas_revisiones(self) -> None:
        with mock.patch.dict(os.environ, {COMPROBAR_SELLOS: "1"}):
            ed_nuevo = Editor(new_grafcet_document("m-seq"), ids=IdGenerator("seq"))
            revs_nuevo = _secuencia_ediciones(ed_nuevo)

            with (
                mock.patch.object(editor, "_copiar_json", copy.deepcopy),
                mock.patch.object(editor, "compute_revision", compute_revision_anterior),
                mock.patch.object(model, "compute_revision", compute_revision_anterior),
            ):
                ed_antes = Editor(new_grafcet_document("m-seq"), ids=IdGenerator("seq"))
                revs_antes = _secuencia_ediciones(ed_antes)

            self.assertEqual(revs_nuevo, revs_antes)
            self.assertEqual(ed_nuevo.model, ed_antes.model)
            self.assertEqual(ed_nuevo.presentation, ed_antes.presentation)
            self.assertEqual(len(ed_nuevo.undo_stack), len(ed_antes.undo_stack))
            self.assertEqual(len(ed_nuevo.redo_stack), len(ed_antes.redo_stack))
            # El documento actual no comparte subobjetos mutables con el estado anterior de la pila
            anterior_m, anterior_p = ed_nuevo.undo_stack[-1][1]
            self.assertTrue(_ids_mutables(ed_nuevo.model).isdisjoint(_ids_mutables(anterior_m)))
            self.assertTrue(_ids_mutables(ed_nuevo.presentation).isdisjoint(_ids_mutables(anterior_p)))


if __name__ == "__main__":
    unittest.main()
