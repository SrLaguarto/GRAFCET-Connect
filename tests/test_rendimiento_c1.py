"""Pruebas de equivalencia exacta para la tanda C1 (mejoras 4, 5 y 7 de E37).

Conserva copias literales de las implementaciones anteriores de:
- `Editor.usages` / `_expr_owners`
- `grafcet.view.display_names`
- `Session._limited_ends` / `Session.next_stimulus`

y comprueba que los resultados, el orden y las trazas de simulación son idénticos
en todos los ejemplos del programa, los `.grafnet` de `tests/`, «Examen grande»
y escenarios con temporizadores, acciones limitadas y forzados que congelan parciales (7.3 B).
"""
from __future__ import annotations

import copy
from pathlib import Path
import tempfile
import unittest
from typing import Any

from helpers import M, S, session
from grafcet.contenedor import extraer
from grafcet.editor import Editor
from grafcet.engine import MAX_US, Session, Stimulus
from grafcet.examples import EJEMPLOS
from grafcet.ids import INTERNAL_ID_RE, label_key, transition_effective_label
from grafcet.persistence import open_project
from grafcet.view import display_names, force_situation

RAIZ = Path(__file__).resolve().parents[1]
EXAMEN = RAIZ / "artifacts" / "escena_examen" / "Examen grande (escalonado).grafnet"


# --- Copias literales de las implementaciones anteriores -------------------------------

def _expr_owners_anterior(m: dict[str, Any], eid: str) -> list[str]:
    owners = [t["id"] for t in m["transitions"] if t["conditionRef"] == eid]
    for a in m["actions"]:
        if eid in (a.get("conditionRef"), a.get("valueRef"), (a.get("trigger") or {}).get("expressionRef")):
            owners.append(a["id"])
    return owners


def usages_anterior(m: dict[str, Any], ident: str) -> list[dict[str, str]]:
    users = []
    for e in m["expressions"]:
        if ident in e.get("bindings", {}).values():
            for owner in _expr_owners_anterior(m, e["id"]):
                users.append({"expression": e["id"], "owner": owner, "text": e["text"]})
    return users


def display_names_anterior(doc: dict[str, Any]) -> dict[str, str]:
    plabel = {p["id"]: p["label"] for p in doc["partials"]}
    out: dict[str, str] = {}
    for coll, key, scope in (("variables", "name", "scopeRef"), ("steps", "label", "partialRef")):
        for x in doc[coll]:
            same = [o for o in doc[coll] if o[key] == x[key]]
            out[x["id"]] = x[key] if len(same) == 1 else f"{plabel.get(x[scope], x[scope])}.{x[key]}"
    out.update({p["id"]: p["label"] for p in doc["partials"]})
    out.update({x["id"]: x.get("label", x["id"]) for x in doc["hierarchy"]["macros"]})
    out.update({
        x["id"]: f"expansión de {out.get(x['ownerMacroRef'], x['ownerMacroRef'])}"
        for x in doc["hierarchy"]["expansions"] if INTERNAL_ID_RE.fullmatch(x["id"])
    })
    out.update({
        x["id"]: f"recinto {plabel.get(x['partialRef'], x['partialRef'])}"
        for x in doc["hierarchy"]["enclosures"] if INTERNAL_ID_RE.fullmatch(x["id"])
    })
    for f in doc["forces"]:
        if INTERNAL_ID_RE.fullmatch(f["id"]):
            try:
                sit = force_situation(f, out)
            except KeyError:
                sit = "{?}"
            out[f["id"]] = (
                f"orden {plabel.get(f['targetPartialRef'], f['targetPartialRef'])}{sit} de "
                f"{out.get(f['sourceStepRef'], f['sourceStepRef'])}"
            )
    taken = {label_key(lbl) for t in doc["transitions"] if (lbl := transition_effective_label(t))}
    auto = 1
    for t in doc["transitions"]:
        name = transition_effective_label(t)
        if not name:
            while f"t{auto}" in taken:
                auto += 1
            name = f"t{auto}"
            taken.add(name)
            auto += 1
        out[t["id"]] = name or t["id"]
    for a in doc["actions"]:
        if INTERNAL_ID_RE.fullmatch(a["id"]) and a["stepRef"] in out:
            out[a["id"]] = out[a["stepRef"]]
    for expression in doc.get("expressions", []):
        for alias, ident in expression.get("bindings", {}).items():
            if isinstance(alias, str) and isinstance(ident, str):
                out.setdefault(ident, alias)
    return out


def limited_ends_anterior(s: Session) -> dict[int, list[str]]:
    ends: dict[int, list[str]] = {}
    for acts in s.cm.continuous_by_target.values():
        for a in acts:
            if (
                a.limit_us is not None
                and a.step in s.z.situation
                and s.cm.steps[a.step].partial not in s.z.frozen
            ):
                end = s.z.since[a.step] + a.limit_us
                if end > s.z.time and end <= MAX_US:
                    ends.setdefault(end, []).append(f"limit:{a.id}")
    return ends


def next_stimulus_anterior(s: Session) -> Any:
    z = s.z
    deadlines: dict[int, list[str]] = limited_ends_anterior(s)
    for key, st in z.temporal.items():
        spec = s.cm.temporals[key]
        congelado = bool(spec.base_steps) and all(
            s.cm.steps[sid].partial in z.frozen for sid in spec.base_steps
        )
        if congelado:
            continue
        if st.deadline is not None:
            deadlines.setdefault(st.deadline, []).append(key)
    nd = min(deadlines) if deadlines else None
    nb = s.batches[z.next_batch] if z.next_batch < len(s.batches) else None
    horizon = s.scenario.horizon
    if nd is not None and (nb is None or nd < nb.time):
        if horizon is not None and nd > horizon:
            return None
        return Stimulus("vencimiento", nd, None, tuple(sorted(deadlines[nd])))
    if nb is not None and nd == nb.time:
        if horizon is not None and nd > horizon:
            return None
        return s._coincidence(nb, nd, tuple(sorted(deadlines[nd])))
    if nb is not None:
        if horizon is not None and nb.time > horizon:
            return None
        return Stimulus("lote", nb.time, nb)
    return None


# --- Carga de modelos de corpus --------------------------------------------------------

def _cargar_grafnet(ruta: Path) -> tuple[dict[str, Any], dict[str, Any] | None]:
    with tempfile.TemporaryDirectory() as tmp:
        extraer(ruta.read_bytes(), Path(tmp), b"0" * 32, "importar")
        proyecto = open_project(Path(tmp))
        modelo = next(d for d in proyecto.documents.values() if d["family"] == "model")
        pres = next((d for d in proyecto.documents.values() if d["family"] == "presentation"), None)
        return modelo, pres


def _corpus_documentos() -> list[tuple[str, dict[str, Any], dict[str, Any] | None]]:
    docs: list[tuple[str, dict[str, Any], dict[str, Any] | None]] = []
    for clave, (_titulo, _ayuda, construir) in EJEMPLOS.items():
        modelo, _pos = construir()
        doc = modelo.doc if hasattr(modelo, "doc") else modelo
        docs.append((f"ejemplo:{clave}", copy.deepcopy(doc), None))
    for ruta in sorted((RAIZ / "tests").rglob("*.grafnet")):
        modelo, pres = _cargar_grafnet(ruta)
        docs.append((f"tests:{ruta.relative_to(RAIZ).as_posix()}", modelo, pres))
    if EXAMEN.exists():
        modelo, pres = _cargar_grafnet(EXAMEN)
        docs.append(("examen_grande", modelo, pres))
    return docs


def _with_force(m: M, fid: str, src: str, dst: str, kind: str, steps: list[str] | None = None) -> M:
    f: dict[str, Any] = {"id": fid, "sourceStepRef": src, "targetPartialRef": dst, "targetKind": kind}
    if steps is not None:
        f["targetSteps"] = steps
    m.doc["forces"].append(f)
    return m


# --- Pruebas ---------------------------------------------------------------------------

class TestEquivalenciaC1(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.corpus = _corpus_documentos()

    def test_usages_y_all_usages_equivalentes_en_todo_el_corpus(self) -> None:
        self.assertGreater(len(self.corpus), 10)
        for nombre, doc, pres in self.corpus:
            with self.subTest(modelo=nombre):
                ed = Editor(copy.deepcopy(doc), copy.deepcopy(pres) if pres is not None else None)
                todos = ed.all_usages()
                identificadores = [
                    *(v["id"] for v in ed.model["variables"]),
                    *(s["id"] for s in ed.model["steps"]),
                    *(p["id"] for p in ed.model["partials"]),
                    *(mc["id"] for mc in ed.model["hierarchy"]["macros"]),
                    "id_inexistente_c1",
                ]
                for ident in identificadores:
                    esperado = usages_anterior(ed.model, ident)
                    self.assertEqual(ed.usages(ident), esperado, f"{nombre}:{ident}")
                    self.assertEqual(todos.get(ident, []), esperado, f"all_usages:{nombre}:{ident}")
                # Ninguna clave sobrante con lista vacía o distinta en all_usages
                for ident, lista in todos.items():
                    self.assertEqual(lista, usages_anterior(ed.model, ident))

    def test_usages_cache_invalida_en_txn_undo_redo_y_aisla_mutaciones(self) -> None:
        m = M().var("a").var("b").step("E0", True).step("E1").trans("t0", ["E0"], ["E1"], "a")
        ed = Editor(copy.deepcopy(m.doc))
        inicial_a = ed.usages("a")
        self.assertEqual(inicial_a, usages_anterior(ed.model, "a"))
        # Mutar el resultado devuelto no corrompe la memoria interna
        inicial_a.append({"expression": "x", "owner": "y", "text": "z"})
        inicial_a[0]["text"] = "mutado"
        self.assertEqual(ed.usages("a"), usages_anterior(ed.model, "a"))

        # Cambio semántico invalida el caché
        ed.set_condition("t0", "b")
        self.assertEqual(ed.usages("a"), [])
        self.assertEqual(ed.usages("b"), usages_anterior(ed.model, "b"))
        self.assertEqual(ed.all_usages().get("b", []), usages_anterior(ed.model, "b"))

        # Operación solo de vista mantiene el mismo self.model y los mismos usos
        ed.move("E0", 10, 20)
        self.assertEqual(ed.usages("b"), usages_anterior(ed.model, "b"))

        # Undo / Redo reflejan el modelo restaurado
        ed.undo()  # deshace move
        self.assertEqual(ed.usages("b"), usages_anterior(ed.model, "b"))
        ed.undo()  # deshace set_transition_condition
        self.assertEqual(ed.usages("a"), usages_anterior(ed.model, "a"))
        self.assertEqual(ed.usages("b"), [])
        ed.redo()
        self.assertEqual(ed.usages("a"), [])
        self.assertEqual(ed.usages("b"), usages_anterior(ed.model, "b"))

    def test_usages_casos_limite_bindings_duplicados_y_doble_ref_accion(self) -> None:
        m = M().var("v1").var("y", "output").step("E0", True).step("E1").trans("t0", ["E0"], ["E1"], "v1")
        doc = copy.deepcopy(m.doc)
        # Expresión con dos alias apuntando al mismo identificador
        doc["expressions"][0]["bindings"] = {"v1": "v1", "alias_v1": "v1"}
        # Acción con la misma expresión en conditionRef y valueRef
        eid = doc["expressions"][0]["id"]
        doc["actions"].append({
            "id": "a_doble",
            "stepRef": "E0",
            "mode": "stored",
            "targetRef": "y",
            "conditionRef": eid,
            "valueRef": eid,
            "trigger": {"kind": "event", "expressionRef": eid},
        })
        ed = Editor(doc)
        self.assertEqual(ed.usages("v1"), usages_anterior(ed.model, "v1"))
        self.assertEqual(ed.all_usages().get("v1", []), usages_anterior(ed.model, "v1"))

    def test_display_names_equivalente_con_orden_en_todo_el_corpus(self) -> None:
        for nombre, doc, _pres in self.corpus:
            with self.subTest(modelo=nombre):
                nuevo = display_names(doc)
                anterior = display_names_anterior(doc)
                self.assertEqual(list(nuevo.items()), list(anterior.items()), nombre)

    def test_display_names_nombres_repetidos_en_varios_parciales(self) -> None:
        m = M().partial("P1").partial("P2")
        m.step("S1", True, partial="P1").step("S2", partial="P2")
        m.doc["steps"][0]["label"] = "10"
        m.doc["steps"][1]["label"] = "10"
        m.doc["variables"].append({
            "id": "v_p1", "name": "dup", "role": "input", "type": {"kind": "bool"},
            "initialValue": "false", "scopeRef": "P1",
        })
        m.doc["variables"].append({
            "id": "v_p2", "name": "dup", "role": "input", "type": {"kind": "bool"},
            "initialValue": "false", "scopeRef": "P2",
        })
        m.var("unica")
        self.assertEqual(
            list(display_names(m.doc).items()),
            list(display_names_anterior(m.doc).items()),
        )

    def _comparar_simulacion_paso_a_paso(
        self,
        cm: Any,
        *,
        init: dict[str, Any] | None = None,
        batches: list[tuple[int, int, dict[str, Any]]] = (),
        options: dict[str, str] | None = None,
        horizonte: int | None = None,
    ) -> None:
        s_nuevo = session(cm, init=init, batches=batches, options=options)
        s_viejo = session(cm, init=init, batches=batches, options=options)
        if horizonte is not None:
            s_nuevo.scenario.horizon = horizonte
            s_viejo.scenario.horizon = horizonte

        estimulos_nuevos: list[Any] = []
        estimulos_viejos: list[Any] = []
        for _ in range(200):
            # Comprobación sobre el mismo estado en ambos sentidos
            self.assertEqual(s_nuevo._limited_ends(), limited_ends_anterior(s_nuevo))
            st_n = s_nuevo.next_stimulus()
            st_n_ref = next_stimulus_anterior(s_nuevo)
            self.assertEqual(st_n, st_n_ref)

            st_v = next_stimulus_anterior(s_viejo)
            self.assertEqual(st_n, st_v)
            estimulos_nuevos.append(st_n)
            estimulos_viejos.append(st_v)
            if st_n is None or hasattr(st_n, "code"):
                break
            s_nuevo.step_external()
            s_viejo.step_external()
            if s_nuevo.status != "pausada-estable" or s_viejo.status != "pausada-estable":
                break

        self.assertEqual(estimulos_nuevos, estimulos_viejos)
        self.assertEqual(s_nuevo.status, s_viejo.status)
        self.assertEqual(s_nuevo.trace.records, s_viejo.trace.records)

    def test_next_stimulus_forzado_7_3_B_temporizadores_y_acciones_limitadas(self) -> None:
        # Escenario con parcial forzado (7.3 B: congela los temporizadores y acciones limitadas
        # cuyas etapas están dentro del parcial forzado), temporizador fuera del parcial,
        # temporizador mixto (una etapa congelada y otra no), temporizador inactivo (deadline None)
        # y retirada posterior del forzado.
        m = M().partial("G").var("f").var("p").var("y_g", "output").var("y_r", "output")
        m.step("H0", True).step("H1").step("H2")
        m.step("A", True, partial="G").step("B", partial="G").step("C", partial="G")
        m.cont("A", "y_g", limit_us=3 * S)
        m.cont("H0", "y_r", limit_us=4 * S)
        _with_force(m, "F1", "H1", "G", "current")
        m.trans("th1", ["H0"], ["H1"], "f")
        m.trans("th2", ["H1"], ["H2"], "delay(5 s, active(H1), 0 s)")
        m.trans("ta", ["A"], ["B"], "delay(2 s, active(A), 0 s)", partial="G")
        m.trans("tb", ["B"], ["C"], "delay(1 s, active(B), 1 s)", partial="G")
        # Temporizador con base mixta (G y raíz) + temporizador inactivo (deadline None mientras p=False)
        m.step("K0", True).step("K1").step("K2")
        m.trans("tk1", ["K0"], ["K1"], "delay(3 s, active(A) AND active(H1), 0 s)")
        m.trans("tk2", ["K1"], ["K2"], "delay(2 s, p, 0 s)")

        cm = m.compile()
        batches = [
            (1 * S, 0, {"f": True}),   # activa H1 → congela G a t=1 s
            (8 * S, 0, {"p": True}),   # tras retirarse F1 en t=6 s, activa retardo de K1→K2
        ]
        self._comparar_simulacion_paso_a_paso(
            cm,
            batches=batches,
            options={"7.3": "B"},
            horizonte=15 * S,
        )

    def test_next_stimulus_modelos_temporales_y_limitadas_existentes(self) -> None:
        # 1. Retardo conexión/desconexión (estilo T12e)
        m1 = M().var("a").step("A", True).step("B")
        m1.trans("t", ["A"], ["B"], "delay(2 s, a, 1 s)")
        self._comparar_simulacion_paso_a_paso(
            m1.compile(),
            batches=[(1 * S, 0, {"a": True}), (2 * S, 0, {"a": False}), (4 * S, 0, {"a": True})],
            horizonte=10 * S,
        )

        # 2. Acción continua limitada leída en receptividad (estilo SH10 / T12c)
        m2 = M().var("p").var("y", "output").step("A", True).step("B").step("C")
        m2.cont("A", "y", limit_us=2 * S)
        m2.trans("t", ["A"], ["B"], "NOT y").trans("u", ["B"], ["C"], "p")
        self._comparar_simulacion_paso_a_paso(
            m2.compile(),
            batches=[(3 * S, 0, {"p": True})],
            options={"8.2": "B"},
            horizonte=6 * S,
        )

        # 3. Forzado explícito + retirada (estilo T17a) con temporizador en el parcial
        m3 = M().partial("G").var("q").step("H", True).step("H2")
        m3.step("A", True, partial="G").step("B", partial="G").step("C", partial="G")
        m3.trans("t", ["B"], ["C"], "delay(2 s, active(B), 0 s)", partial="G")
        m3.trans("v", ["H"], ["H2"], "q")
        _with_force(m3, "F", "H", "G", "explicit", ["B"])
        self._comparar_simulacion_paso_a_paso(
            m3.compile(),
            batches=[(1 * S, 0, {"q": True})],
            options={"7.3": "B"},
            horizonte=6 * S,
        )

        # 4. Vencimientos simultáneos independientes (sin acciones limitadas)
        m4 = M().partial("P1").partial("P2")
        m4.step("A0", True, partial="P1").step("A1", partial="P1")
        m4.step("B0", True, partial="P2").step("B1", partial="P2")
        m4.trans("ta", ["A0"], ["A1"], "delay(2 s, active(A0), 0 s)", partial="P1")
        m4.trans("tb", ["B0"], ["B1"], "delay(2 s, active(B0), 0 s)", partial="P2")
        self._comparar_simulacion_paso_a_paso(m4.compile(), horizonte=5 * S)


if __name__ == "__main__":
    unittest.main()
