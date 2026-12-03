"""Comprueba el vocabulario de los textos fijos de la interfaz de escritorio."""
from __future__ import annotations

import ast
import re
import unittest
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]

# Posiciones con texto. Los argumentos de datos de addItem y los atajos Qt de _accion se quedan fuera.
POSICIONES = dict.fromkeys((
    "setText", "setPlainText", "setHtml", "setLabelText", "setToolTip", "setStatusTip", "setWindowTitle",
    "setTitle", "setPlaceholderText",
    "setAccessibleName", "setAccessibleDescription", "setInformativeText", "setDetailedText",
    "setHorizontalHeaderLabels", "setVerticalHeaderLabels", "addItems",
    "QLabel", "QPushButton", "QRadioButton", "QCheckBox", "QGroupBox", "QTableWidgetItem",
    "QListWidgetItem", "QToolBar", "QGraphicsSimpleTextItem", "QGraphicsTextItem", "MenuGrafcet", "QMenu",
    "EtiquetaElidida",
    "_accion", "_nuevo_menu", "addMenu", "addItem", "informar", "mostrar_estado", "crear_tarjeta",
), (0,))
POSICIONES.update({
    "QAction": (0, 1),
    "addAction": (0, 1),
    "avisar": (0, 1, 2),
    "confirmar": (0, 1, 2),
    "pedir_texto": (0, 1, 2),
    "pedir_entero": (0, 1, 2),
    "pedir_opcion": (0, 1, 2),
    "information": (1, 2),
    "warning": (1, 2),
    "critical": (1, 2),
    "question": (1, 2),
    "showText": (1,),
    "setTabText": (1,),
    "setTabToolTip": (1,),
    "addTab": (1, 2),
    "drawText": (1, 2, 5),
    "_btn": (0, 1),
})
PARAMETROS = {
    "titulo", "subtitulo", "texto", "mensaje", "ayuda", "texto_aceptar", "texto_cancelar",
    "placeholder", "tooltip", "texto_corto",
}
TECLAS = re.compile(r"\b(?:Shift|Enter|Backspace|Del(?=\W*$|[+)»]|\s+(?:para|o)\b))\b|\+Del\b")
USTED = re.compile(
    r"\b(?:usted(?:es)?|pulse|haga|seleccione|introduzca|escriba|elija|compruebe|utilice|"
    r"confirme|marque|abra|guarde|cierre|desactive|ponga|pruebe|consulte|corrija|revise|"
    r"inicie|detenga|borre|bórre(?:lo|la|los|las)|elimíne(?:lo|la|los|las)|"
    r"quíte(?:lo|la|los|las|le)|vuelva|conecte|desconecte|arrástre(?:lo|la|los|las))\b",
    re.IGNORECASE,
)
TIPOS = re.compile(r"\b(?:bool|boolean|int|float|ent|dec|dur)\b", re.IGNORECASE)
PROTOCOLO = re.compile(r"\b(?:Bit|INT16|UINT16|FLOAT32|REAL32)\b")
QUITAR = re.compile(
    r"\b(?:quitar|quita)\s+(?:(?:el|la|los|las|un|una)\s+)?"
    r"(?:acción|acciones|orden(?:es)? de forzado|variable(?:s)?|etapa(?:s)?|transici[oó]n(?:es)?|"
    r"bloque(?:s)?|hueco(?:s)?|barra(?:s)?\b(?!\s+de\s+favoritos)|hoja(?:s)?)\b",
    re.IGNORECASE,
)
ELIMINAR = re.compile(
    r"\b(?:eliminar|elimina|borrar|borra)\s+(?:(?:el|la|los|las|un|una)\s+)?"
    r"(?:enlace(?:s)?|uni[oó]n(?:es)?|asignaci[oó]n(?:es)?|paréntesis|negación|"
    r"flanco(?:s)?|del plano|plantilla de la hoja)\b",
    re.IGNORECASE,
)
BORRAR = re.compile(r"\bborrar\s+(?:(?:el|la|los|las)\s+)?(?:selección|variable\w*|etapa\w*|hoja\w*)\b",
                    re.IGNORECASE)

# Clave por fichero, regla y literal completo. Si el literal cambia o desaparece, la entrada caduca.
EXCEPCIONES = {
    ("entradas_salidas.py", "tipo", "No aplica a BOOL (escala fija 1)"): "BOOL es un formato de registro Modbus.",
}


def _faltas(texto):
    limpio = re.sub(r"<[^>]+>", " ", texto)
    limpio = re.sub(r"&(?!\w+;)", "", limpio)
    if TECLAS.search(limpio):
        yield "tecla"
    if "..." in limpio:
        yield "elipsis"
    if USTED.search(limpio):
        yield "tuteo"
    if TIPOS.search(limpio) or PROTOCOLO.search(limpio) or re.search(r"\bReal\b", limpio):
        yield "tipo"
    if QUITAR.search(limpio) or ELIMINAR.search(limpio) or BORRAR.search(limpio):
        yield "eliminar/quitar"


def _literales(nodo, constantes, vistos=frozenset()):
    if isinstance(nodo, ast.Constant) and isinstance(nodo.value, str):
        yield nodo.lineno, nodo.value
    elif isinstance(nodo, ast.Name) and nodo.id in constantes and nodo.id not in vistos:
        yield from _literales(constantes[nodo.id], constantes, vistos | {nodo.id})
    elif isinstance(nodo, ast.JoinedStr):
        partes = [p.value if isinstance(p, ast.Constant) else "{}" for p in nodo.values]
        yield nodo.lineno, "".join(partes)
    elif isinstance(nodo, ast.IfExp):
        yield from _literales(nodo.body, constantes, vistos)
        yield from _literales(nodo.orelse, constantes, vistos)
    elif isinstance(nodo, ast.BinOp) and isinstance(nodo.op, ast.Add):
        yield from _literales(nodo.left, constantes, vistos)
        yield from _literales(nodo.right, constantes, vistos)
    elif isinstance(nodo, (ast.List, ast.Tuple)):
        for hijo in nodo.elts:
            yield from _literales(hijo, constantes, vistos)


def _nombre(nodo):
    if isinstance(nodo, ast.Attribute):
        return nodo.attr
    if isinstance(nodo, ast.Name):
        return nodo.id
    return ""


def _argumentos_texto(nodo):
    nombre = _nombre(nodo.func)
    for i in POSICIONES.get(nombre, ()):
        if i < len(nodo.args):
            yield nodo.args[i]
    inicializador = (
        nombre == "__init__" and isinstance(nodo.func, ast.Attribute) and isinstance(nodo.func.value, ast.Call)
    )
    if nombre in POSICIONES or (inicializador and _nombre(nodo.func.value.func) == "super"):
        for kw in nodo.keywords:
            if kw.arg in PARAMETROS:
                yield kw.value


def _constantes(sentencias):
    return {
        dest.id: n.value
        for n in sentencias if isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value is not None
        for dest in (n.targets if isinstance(n, ast.Assign) else (n.target,))
        if isinstance(dest, ast.Name)
    }


def _cadenas(nodo, constantes=None, menu=False):
    if isinstance(nodo, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
        constantes = (constantes or {}) | _constantes(nodo.body)
    if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)):
        menu = nodo.name == "menu" or nodo.name.startswith("_menu") or nodo.name == "acciones_jerarquia"
    if isinstance(nodo, ast.Call):
        for argumento in _argumentos_texto(nodo):
            yield from _literales(argumento, constantes)
    if menu and isinstance(nodo, ast.Tuple) and len(nodo.elts) >= 2:
        yield from _literales(nodo.elts[0], constantes)
    for hijo in ast.iter_child_nodes(nodo):
        yield from _cadenas(hijo, constantes, menu)


class Vocabulario(unittest.TestCase):
    def test_vocabulario_de_escritorio(self):
        hallazgos = {}
        escritorio = RAIZ / "escritorio"
        for archivo in sorted(escritorio.rglob("*.py")):
            ruta = archivo.relative_to(escritorio).as_posix()
            arbol = ast.parse(archivo.read_text(encoding="utf-8-sig"), filename=ruta)
            for linea, literal in _cadenas(arbol):
                for regla in _faltas(literal):
                    hallazgos.setdefault((ruta, regla, literal), linea)

        obsoletas = EXCEPCIONES.keys() - hallazgos.keys()
        pendientes = hallazgos.keys() - EXCEPCIONES.keys()
        for clave in sorted(obsoletas):
            with self.subTest(excepcion=clave):
                self.fail("Quita la excepción obsoleta.")
        for ruta, regla, literal in sorted(pendientes):
            with self.subTest(archivo=ruta, linea=hallazgos[ruta, regla, literal], regla=regla):
                self.fail(repr(literal))

    def test_detecta_rotulos_y_respeta_los_atajos_de_qt(self):
        arbol = ast.parse(
            'rotulo = QLabel("Shift")\n'
            'def ejemplo(self):\n'
            '    ayuda = "Haga clic..."\n'
            '    self.setToolTip(ayuda)\n'
            '    self._accion("Guardar", guardar, "Ctrl+Shift+S")\n'
            '    self.setText(f"Tipo: Bool ({escala})")\n'
            '    confirmar(self, "Quitar variable", "Eliminar el enlace")\n'
            '    QLabel("Pulsa Enter")\n'
            '    QPushButton("Cambia el valor con Ctrl+Del")\n'
            '    QPushButton("Quitar asignación")\n'
        )
        faltas = {texto: set(_faltas(texto)) for _, texto in _cadenas(arbol) if set(_faltas(texto))}
        self.assertEqual(faltas, {
            "Shift": {"tecla"},
            "Haga clic...": {"elipsis", "tuteo"},
            "Tipo: Bool ({})": {"tipo"},
            "Quitar variable": {"eliminar/quitar"},
            "Eliminar el enlace": {"eliminar/quitar"},
            "Pulsa Enter": {"tecla"},
            "Cambia el valor con Ctrl+Del": {"tecla"},
        })
