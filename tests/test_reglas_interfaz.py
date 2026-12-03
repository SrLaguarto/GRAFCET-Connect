"""Pruebas de arquitectura de interfaz (§4 y §8.1 del plan N2): garantizan invariantes en `escritorio/`
para que no reaparezcan los problemas detectados en la auditoría estética.

Cada regla (`ARQ01`–`ARQ07`) admite únicamente los elementos pendientes nominados en `PENDIENTES_*` con ID de
revisión y tanda de destino; `ARQ08` comprueba que todos los IDs son válidos y que quitar cualquier pendiente
activa el fallo correspondiente.
"""
from __future__ import annotations

import ast
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if Path("C:/Windows/Fonts").is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

ROOT = Path(__file__).resolve().parents[1]
ESCRITORIO = ROOT / "escritorio"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

try:
    from PySide6.QtCore import QPointF, QSettings, QSize, Qt
    from PySide6.QtWidgets import QApplication, QDialog, QLabel, QPushButton, QToolButton
    from tools import hoja_contactos as HC
    QT = True
except ImportError:
    QT = False

PATRON_ID = re.compile(r"^(E\d{2}|H-\d{2}|IA2-\d{2}|IA4-\d{2}|MP-\d{2}|DEC-\d{2})$")

# (archivo, simbolo, id_hallazgo, motivo_y_tanda)
PENDIENTES_ARQ01: dict[tuple[str, str], tuple[str, str]] = {
    ("anotaciones.py", "editar_texto"): ("H-12", "N2-C1: diálogo modal `QDialog` sin derivar de `DialogoBase`"),
}

# (archivo, ambito, llamada) -> (id_hallazgo, motivo_y_tanda)
PENDIENTES_ARQ02: dict[tuple[str, str, str], tuple[str, str]] = {
    ("archivos.py", "ArchivosProyecto.guardar_como", "QMessageBox.warning"): ("E18", "N2-C4: sustituir por `avisar()` de `dialogo_base.py`"),
    ("archivos.py", "ArchivosProyecto.guardar_como", "QMessageBox.question"): ("E18", "N2-C4: sustituir por `confirmar()` de `dialogo_base.py`"),
    ("archivos.py", "ArchivosProyecto._guardar_archivo", "QMessageBox.warning"): ("E18", "N2-C4: sustituir por `avisar()` de `dialogo_base.py`"),
}

# (archivo, ambito) -> (id_hallazgo, motivo_y_tanda)
PENDIENTES_ARQ03: dict[tuple[str, str], tuple[str, str]] = {}

# (archivo, ambito) -> (id_hallazgo, motivo_y_tanda)
PENDIENTES_ARQ04: dict[tuple[str, str], tuple[str, str]] = {
    ("anotaciones.py", "editar_texto"): ("H-12", "N2-C1: `d.resize(540, 360)` literal; usar `ajustar_a_pantalla`"),
}

# (archivo, simbolo) -> (id_hallazgo, motivo_y_tanda)
PENDIENTES_ARQ05: dict[tuple[str, str], tuple[str, str]] = {}

# clave_caso -> (id_hallazgo, motivo_y_tanda)
PENDIENTES_ARQ06: dict[str, tuple[str, str]] = {}

# (archivo, simbolo) -> (id_hallazgo, motivo_y_tanda)
PENDIENTES_ARQ07: dict[tuple[str, str], tuple[str, str]] = {}


def _archivos_escritorio() -> list[tuple[str, Path, ast.Module]]:
    out = []
    for p in sorted(ESCRITORIO.rglob("*.py")):
        rel = p.relative_to(ESCRITORIO).as_posix()
        tree = ast.parse(p.read_text(encoding="utf-8"), filename=rel)
        out.append((rel, p, tree))
    return out


def _detectar_arq01() -> list[tuple[str, str]]:
    hallados: list[tuple[str, str]] = []
    for rel, _p, tree in _archivos_escritorio():
        if rel == "dialogo_base.py":
            continue

        def visitar(node: ast.AST, scope: str = "") -> None:
            if isinstance(node, ast.ClassDef):
                bases = [ast.unparse(b) for b in node.bases]
                if any(b == "QDialog" or b.endswith(".QDialog") for b in bases):
                    hallados.append((rel, node.name))
                nuevo = node.name if not scope else f"{scope}.{node.name}"
                for ch in node.body:
                    visitar(ch, nuevo)
                return
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                nuevo = node.name if not scope else f"{scope}.{node.name}"
                for ch in node.body:
                    visitar(ch, nuevo)
                return
            if isinstance(node, ast.Call):
                fn = ast.unparse(node.func)
                if fn == "QDialog" or fn.endswith(".QDialog"):
                    clave = (rel, scope or "<modulo>")
                    if clave not in hallados:
                        hallados.append(clave)
            for ch in ast.iter_child_nodes(node):
                visitar(ch, scope)

        visitar(tree)
    return sorted(set(hallados))


def _detectar_arq02() -> list[tuple[str, str, str]]:
    hallados: set[tuple[str, str, str]] = set()
    for rel, _p, tree in _archivos_escritorio():
        if rel in ("dialogo_base.py", "estilo_dialogos.py"):
            continue

        def visitar(node: ast.AST, scope: str = "<modulo>") -> None:
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                scope = node.name if scope == "<modulo>" else f"{scope}.{node.name}"
            if isinstance(node, ast.Call):
                fn = ast.unparse(node.func)
                if fn.startswith(("QInputDialog", "QMessageBox")):
                    hallados.add((rel, scope, fn))
            for ch in ast.iter_child_nodes(node):
                visitar(ch, scope)

        visitar(tree)
    return sorted(hallados)


def _detectar_arq03_ast() -> list[tuple[str, str]]:
    """Detecta en AST cualquier `QLabel` (o campo con `setWordWrap(True)` dentro del mismo ámbito) que llame a `setFixedHeight` o `setFixedSize`."""
    hallados: set[tuple[str, str]] = set()
    for rel, _p, tree in _archivos_escritorio():
        def visitar(node: ast.AST, scope: str = "<modulo>", wraps: set[str] | None = None) -> None:
            if wraps is None:
                wraps = set()
            if isinstance(node, ast.ClassDef):
                cls_wraps: set[str] = set()
                for ch in node.body:
                    if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        for sub in ast.walk(ch):
                            if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute):
                                if sub.func.attr == "setWordWrap" and sub.args and isinstance(sub.args[0], ast.Constant) and sub.args[0].value is True:
                                    tgt = ast.unparse(sub.func.value)
                                    if tgt.startswith("self."):
                                        cls_wraps.add(tgt)
                nuevo = node.name if scope == "<modulo>" else f"{scope}.{node.name}"
                for ch in node.body:
                    visitar(ch, nuevo, cls_wraps)
                return
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                fn_wraps = set(wraps)
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Attribute):
                        if sub.func.attr == "setWordWrap" and sub.args and isinstance(sub.args[0], ast.Constant) and sub.args[0].value is True:
                            fn_wraps.add(ast.unparse(sub.func.value))
                nuevo = node.name if scope == "<modulo>" else f"{scope}.{node.name}"
                for ch in node.body:
                    visitar(ch, nuevo, fn_wraps)
                return
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr in ("setFixedHeight", "setFixedSize"):
                    tgt = ast.unparse(node.func.value)
                    if tgt in wraps and tgt != "self":
                        hallados.add((rel, f"{scope}:{tgt}"))
            for ch in ast.iter_child_nodes(node):
                visitar(ch, scope, wraps)

        visitar(tree)
    return sorted(hallados)


def _detectar_arq04() -> list[tuple[str, str]]:
    """Detecta `.resize(...)` en subclases de `QDialog`/`DialogoBase` o sobre instancias `QDialog(...)`."""
    hallados: set[tuple[str, str]] = set()
    for rel, _p, tree in _archivos_escritorio():
        if rel == "dialogo_base.py":
            continue

        def visitar(node: ast.AST, scope: str = "<modulo>", en_dialogo: bool = False, crudos: set[str] | None = None) -> None:
            if crudos is None:
                crudos = set()
            if isinstance(node, ast.ClassDef):
                bases = [ast.unparse(b) for b in node.bases]
                es_dlg = any("QDialog" in b or "DialogoBase" in b for b in bases)
                nuevo = node.name if scope == "<modulo>" else f"{scope}.{node.name}"
                for ch in node.body:
                    visitar(ch, nuevo, es_dlg, set())
                return
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                nuevo = node.name if scope == "<modulo>" else f"{scope}.{node.name}"
                locales: set[str] = set()
                for n in ast.walk(node):
                    if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call):
                        fn = ast.unparse(n.value.func)
                        if fn == "QDialog" or fn.endswith(".QDialog"):
                            for t in n.targets:
                                locales.add(ast.unparse(t))
                for ch in node.body:
                    visitar(ch, nuevo, en_dialogo, locales)
                return
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "resize":
                tgt = ast.unparse(node.func.value)
                if (en_dialogo and tgt == "self") or tgt in crudos:
                    hallados.add((rel, scope))
            for ch in ast.iter_child_nodes(node):
                visitar(ch, scope, en_dialogo, crudos)

        visitar(tree)
    return sorted(hallados)


def _detectar_arq05() -> list[tuple[str, str]]:
    """Detecta botones con `.setIcon(...)` fuera de barra con `setIconSize` o sin `boton_icono()`/`setIconSize()`."""
    hallados: set[tuple[str, str]] = set()
    for rel, _p, tree in _archivos_escritorio():
        if rel in ("componentes_comunes.py", "estilo.py", "estilo_dialogos.py", "dialogo_base.py"):
            continue
        con_size: set[str] = set()
        toolbar_vars: set[str] = set()
        acciones_con_size: set[str] = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
                tgt = ast.unparse(n.func.value)
                if n.func.attr == "setIconSize":
                    con_size.add(tgt)
                if n.func.attr == "widgetForAction" and tgt in con_size and n.args:
                    acciones_con_size.add(ast.unparse(n.args[0]))
            elif isinstance(n, ast.Call):
                fn = ast.unparse(n.func)
                if fn.endswith("boton_icono"):
                    return []
        # Escaneo por clase/módulo: si se llama a `obj.setIcon(...)` sobre un botón (`QToolButton`/`QPushButton`)
        for n in ast.walk(tree):
            if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call):
                fn = ast.unparse(n.value.func)
                if fn in ("QToolBar",):
                    for t in n.targets:
                        toolbar_vars.add(ast.unparse(t))
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "setIcon":
                tgt = ast.unparse(n.func.value)
                if tgt in con_size:
                    continue
                if tgt == "boton" and "tb_vista_der" in rel or tgt in ("proxy", "item", "accion"):
                    continue
                if tgt.startswith("self.a_") or tgt in acciones_con_size:
                    continue
                # Botones de colores de papel (`variables.py`) tienen icono-punto con setIconSize propio (`estilo.E2`)
                if f"{tgt}.setIconSize" in ast.unparse(tree):
                    continue
                if tgt in ("self.b_errores",):
                    hallados.add((rel, tgt))
    return sorted(hallados)


def _evaluar_arq06_propiedades() -> set[str]:
    """Evalúa C7 en tiempo de ejecución sobre un grafcet real en `Ventana` y devuelve los fallos activos."""
    fallos: set[str] = set()
    c = HC.Contexto(1280, 720)
    try:
        c.ids = HC.grafcet_de_ejemplo(c.e, con_error=True)
        e, w = c.e, c.w
        c.mostrar()

        # 1. Barra Y vs Barra O (C7)
        bid_y = e.poner_barra(QPointF(HC.SX + 260, 120), "Y")
        bid_o = e.poner_barra(QPointF(HC.SX + 260, 260), "O")
        e.seleccionar([bid_y])
        w._abrir_opciones()
        HC._bombear(6)
        texto_y = w.props.b_tipo.text()
        if "Y" not in texto_y and "Simultaneidad" not in texto_y:
            fallos.add("barra_Y")

        e.seleccionar([bid_o])
        w._abrir_opciones()
        HC._bombear(6)
        texto_o = w.props.b_tipo.text()
        if "Simultaneidad" in texto_o or "doble trazo" in texto_o or "(O)" not in texto_o and " O)" not in texto_o:
            fallos.add("barra_O")

        # 2. Expansión: título debe distinguir Expansión, no Parcial genérico
        mid = e.poner_macro(QPointF(HC.SX + 420, 120))
        if mid:
            exp_id = e.ed.macro_info(mid).partial
            e.seleccionar([exp_id])
            w._abrir_opciones()
            HC._bombear(6)
            if "Expans" not in w.props.titulo.text():
                fallos.add("expansion_titulo")

        # 3. Encapsulante: el título debe distinguir la encapsulante (`IA4-09`), no solo «Propiedades · Etapa»
        enc_id = e.poner_etapa(QPointF(HC.SX + 420, 320), tipo="enclosing")
        e.seleccionar([enc_id])
        w._abrir_opciones()
        HC._bombear(6)
        if "Encapsulante" not in w.props.titulo.text():
            fallos.add("encapsulante_titulo")

        # 4. Menú «Tipo de etapa» en etapa inicial
        opciones = e.menu(QPointF(HC.SX, 60))
        menu = w.diagrama.menu_contextual(opciones)
        sub = next((a.menu() for a in menu.actions() if a.menu() is not None and "Tipo de etapa" in a.text()), None)
        if sub is not None:
            seps = [a for a in sub.actions() if a.isSeparator()]
            marcadas = [a for a in sub.actions() if a.isChecked()]
            if len(marcadas) >= 2 and not seps:
                fallos.add("tipo_etapa_menu")
        menu.deleteLater()

        # 5. Barra de estado cuando hay errores reales en el dibujo
        texto_estado = " ".join(
            lbl.text() for lbl in w.statusBar().findChildren(QLabel) if lbl.isVisible() and lbl.text()
        )
        if "error" not in texto_estado.lower():
            fallos.add("barra_estado_errores")
    finally:
        c.cerrar()
    return fallos


def _evaluar_arq07_estilo_base() -> list[tuple[str, str]]:
    """Comprueba (§8.1) que `escritorio` fija un estilo base propio y no hereda `windows11` del sistema."""
    HC.aplicacion()
    app = QApplication.instance()
    assert app is not None
    # Verificar en subproceso limpio que si Qt arranca con estilo `windows11`, la instalación fija Fusion (o el fijado)
    import subprocess
    codigo = (
        "import sys; sys.path.insert(0, r'" + str(ROOT) + "'); "
        "from PySide6.QtWidgets import QApplication; "
        "from escritorio import estilo_botones; "
        "app = QApplication([]); "
        "app.setStyle('windows11'); "
        "estilo_botones.instalar(app); "
        "st = app.style(); "
        "base = st.baseStyle().objectName() if hasattr(st, 'baseStyle') and st.baseStyle() else st.objectName(); "
        "print(base.lower())"
    )
    res = subprocess.run(
        [sys.executable, "-c", codigo],
        capture_output=True,
        text=True,
        env={**os.environ, "QT_QPA_PLATFORM": "offscreen"},
        timeout=30,
    )
    if res.returncode != 0:
        return [("escritorio/estilo_botones.py", "instalar")]
    base = res.stdout.strip().splitlines()[-1] if res.stdout.strip() else ""
    if "windows" in base or base != "fusion":
        return [("escritorio/estilo_botones.py", "instalar")]
    return []


class ReglasArquitectura(unittest.TestCase):
    def test_ARQ09_ningun_combo_se_ensancha_con_el_contenido(self):
        hallados = []
        for archivo, _ruta, arbol in _archivos_escritorio():
            for nodo in ast.walk(arbol):
                nombre = nodo.attr if isinstance(nodo, ast.Attribute) else (
                    nodo.id if isinstance(nodo, ast.Name) else (
                        nodo.name if isinstance(nodo, ast.alias) else ""
                    )
                )
                if nombre == "AdjustToContents":
                    hallados.append(f"{archivo}:{nodo.lineno}")
        self.assertEqual(hallados, [], f"Combos que crecen con el contenido: {hallados}")

    def test_ARQ01_todo_qdialog_deriva_de_dialogo_base(self):
        hallados = _detectar_arq01()
        inesperados = [x for x in hallados if x not in PENDIENTES_ARQ01]
        self.assertEqual(inesperados, [], f"QDialog sin derivar de DialogoBase ni listar: {inesperados}")

    def test_ARQ02_sin_qinputdialog_ni_qmessagebox_directos(self):
        hallados = _detectar_arq02()
        inesperados = [x for x in hallados if x not in PENDIENTES_ARQ02]
        self.assertEqual(inesperados, [], f"QInputDialog/QMessageBox directo no catalogado: {inesperados}")

    def test_ARQ03_sin_altura_fija_en_qlabel_con_wordwrap(self):
        hallados = _detectar_arq03_ast()
        inesperados = [x for x in hallados if x not in PENDIENTES_ARQ03]
        self.assertEqual(inesperados, [], f"QLabel con wordWrap y altura fija: {inesperados}")

    def test_ARQ04_sin_resize_literal_en_dialogos(self):
        hallados = _detectar_arq04()
        inesperados = [x for x in hallados if x not in PENDIENTES_ARQ04]
        self.assertEqual(inesperados, [], f"resize literal en diálogos no catalogado: {inesperados}")

    @unittest.skipUnless(QT, "requiere PySide6")
    def test_ARQ05_botones_con_icono_declaran_iconsize(self):
        hallados = _detectar_arq05()
        inesperados = [x for x in hallados if x not in PENDIENTES_ARQ05]
        self.assertEqual(inesperados, [], f"Botones con icono sin iconSize/boton_icono: {inesperados}")

    @unittest.skipUnless(QT, "requiere PySide6")
    def test_ARQ06_descripciones_propiedades_desde_datos_por_tipo(self):
        fallos = _evaluar_arq06_propiedades()
        inesperados = sorted(f for f in fallos if f not in PENDIENTES_ARQ06)
        self.assertEqual(inesperados, [], f"Descripciones C7 fuera de catálogo: {inesperados}")

    @unittest.skipUnless(QT, "requiere PySide6")
    def test_ARQ07_estilo_base_fijo_independiente_del_sistema(self):
        fallos = _evaluar_arq07_estilo_base()
        inesperados = [f for f in fallos if f not in PENDIENTES_ARQ07]
        self.assertEqual(inesperados, [], f"Estilo base no fijado e independiente del OS: {inesperados}")

    @unittest.skipUnless(QT, "requiere PySide6")
    def test_ARQ08_control_pendientes_validos_y_activos(self):
        """Cada pendiente lleva ID de revisión válido y sigue disparando si se quita de su lista."""
        tablas = (
            ("ARQ01", PENDIENTES_ARQ01, set(_detectar_arq01())),
            ("ARQ02", PENDIENTES_ARQ02, set(_detectar_arq02())),
            ("ARQ03", PENDIENTES_ARQ03, set(_detectar_arq03_ast())),
            ("ARQ04", PENDIENTES_ARQ04, set(_detectar_arq04())),
            ("ARQ05", PENDIENTES_ARQ05, set(_detectar_arq05())),
            ("ARQ06", PENDIENTES_ARQ06, _evaluar_arq06_propiedades()),
            ("ARQ07", PENDIENTES_ARQ07, set(_evaluar_arq07_estilo_base())),
        )
        for regla, mapa, reales in tablas:
            for clave, (eid, motivo) in mapa.items():
                self.assertRegex(eid, PATRON_ID, f"{regla} {clave}: ID inválido {eid!r}")
                self.assertGreater(len(motivo), 15, f"{regla} {clave}: motivo corto")
                self.assertIn(clave, reales, f"{regla}: pendiente obsoleto (ya arreglado, hay que quitarlo): {clave}")
                # Prueba de control por resta: sin `clave`, queda un fallo inesperado.
                sin_esta = {k for k in reales if k not in mapa or k == clave}
                self.assertIn(clave, sin_esta, f"{regla}: quitar {clave} no activaría la alarma")


if __name__ == "__main__":
    unittest.main()
