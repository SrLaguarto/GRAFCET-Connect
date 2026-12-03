"""Hoja de contactos de la interfaz de escritorio: todas las pantallas que audita `tests/test_auditoria_maquetacion.py`, a cada tamaño.

    python tools/hoja_contactos.py CARPETA [ANCHOxALTO ...]

Escribe en CARPETA, por tamaño, `hoja_<ancho>x<alto>.png` (una miniatura de cada pantalla con su nombre debajo) y, en `<ancho>x<alto>/`, cada
pantalla suelta a tamaño real. Sin tamaños, los tres de la auditoría (1366×768, 2000×1250 y media pantalla, 960×1032). Usa la plataforma
`offscreen` de Qt y no toca el repositorio ni los ajustes del usuario (cada ventana lleva unos `QSettings` temporales).

`recorrer(ancho, alto)` es la fuente de las pantallas: la prueba de auditoría la usa para medirlas.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if Path("C:/Windows/Fonts").is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
os.environ.setdefault("GRAFCONNECT_SIN_ACTUALIZAR", "1")

from PySide6.QtCore import QEvent, QPoint, QPointF, QRect, QSettings, Qt  # noqa: E402
from PySide6.QtGui import QColor, QFont, QImage, QPainter  # noqa: E402
from PySide6.QtWidgets import QApplication, QComboBox, QDialog, QInputDialog, QMenu, QWidget  # noqa: E402

TAMANOS = ((1366, 768), (2000, 1250), (960, 1032))
SX = 100  # margen izquierdo del dibujo (escritorio.diagrama.SX)

# Perfiles reales de Windows (100 %, 125 %, 150 %) + aula y proyectores: (nombre, ancho_log, alto_log, escala, pantalla_fisica).
PERFILES: tuple[tuple[str, int, int, float, tuple[int, int]], ...] = (
    ("14_150_completa", 1280, 640, 1.5, (1920, 960)),
    ("14_150_media", 640, 640, 1.5, (1920, 960)),
    ("16_150_completa", 1707, 1019, 1.5, (2561, 1529)),
    ("16_150_media", 853, 1019, 1.5, (2561, 1529)),
    ("16_125_completa", 1536, 826, 1.25, (1920, 1033)),
    ("16_125_media", 768, 826, 1.25, (1920, 1033)),
    ("24_100_completa", 1920, 1032, 1.0, (1920, 1032)),
    ("24_100_media", 960, 1032, 1.0, (1920, 1032)),
    ("aula_100_completa", 1366, 720, 1.0, (1366, 720)),
    ("aula_100_media", 683, 720, 1.0, (1366, 720)),
    ("proyector_1280x720", 1280, 720, 1.0, (1280, 720)),
    ("proyector_1024x768", 1024, 768, 1.0, (1024, 768)),
)
EXTREMOS_SUITE: tuple[tuple[str, int, int, float, tuple[int, int]], ...] = (PERFILES[1], PERFILES[6])


def entorno_offscreen(escala: float, pantalla_fisica: tuple[int, int], carpeta_cfg: Path) -> tuple[dict[str, str], str]:
    """Prepara `QT_QPA_PLATFORM=offscreen:configfile=...` (ruta relativa para evitar `C:` en Windows) y `QT_SCALE_FACTOR`."""
    carpeta_cfg.mkdir(parents=True, exist_ok=True)
    w_fis, h_fis = pantalla_fisica
    nombre = f"qt_scr_{w_fis}x{h_fis}.json"
    (carpeta_cfg / nombre).write_text(
        json.dumps({"screens": [{"name": "S1", "x": 0, "y": 0, "width": w_fis, "height": h_fis,
                                 "logicalDpi": 96, "logicalBaseDpi": 96, "dpi": 96}]}),
        encoding="utf-8",
    )
    env = os.environ.copy()
    env["QT_QPA_PLATFORM"] = f"offscreen:configfile={nombre}"
    escala_txt = str(int(escala)) if float(escala).is_integer() else str(escala)
    env["QT_SCALE_FACTOR"] = escala_txt
    if Path("C:/Windows/Fonts").is_dir():
        env["QT_QPA_FONTDIR"] = "C:/Windows/Fonts"
    env["GRAFCONNECT_SIN_ACTUALIZAR"] = "1"
    ruta_tests = str(RAIZ / "tests")
    rutas = [str(RAIZ), ruta_tests]
    if env.get("PYTHONPATH"):
        rutas.append(env["PYTHONPATH"])
    env["PYTHONPATH"] = os.pathsep.join(rutas)
    return env, str(carpeta_cfg)


def _bombear(n: int = 8) -> None:
    for _ in range(n):
        QApplication.processEvents()


def aplicacion() -> QApplication:
    from tools.qt_pruebas import preparar_fuentes_offscreen
    preparar_fuentes_offscreen()
    return QApplication.instance() or QApplication([])


# ----------------------------------------------------------------------------------------------------- el grafcet de ejemplo
def grafcet_de_ejemplo(e: Any, con_error: bool = False) -> dict[str, Any]:
    """Un grafcet pequeño y realista: cinco variables, cuatro etapas con sus transiciones, una acción continua y una condicionada. Con
    `con_error`, una transición sin receptividad ni enlaces (un error que impide simular)."""
    for nombre, papel, tipo in (("marcha", "input", None), ("paro", "input", None), ("motor", "output", None), ("luz", "output", None),
                                ("aux", "internal", None)):
        e.nueva_variable(nombre, papel, tipo)
    ids = []
    for y, etapa in ((60, "0"), (140, None), (220, "1"), (300, None), (380, "2"), (460, None)):
        ids.append(e.poner_etapa(QPointF(SX, y)) if etapa is not None else e.poner_transicion(QPointF(SX, y)))
    e.tipo_etapa(ids[0], True)
    for k, ident in enumerate(ids):
        if k:
            e.conectar(ids[k - 1], ident)
    for ident, cond in zip((ids[1], ids[3], ids[5]), ("marcha", "paro", "NOT marcha")):
        e.poner_condicion(ident, cond)
    e.conectar(ids[5], ids[0])
    e.poner_accion(ids[2], {"variable": "motor", "tipo": "continua"})
    e.poner_accion(ids[4], {"variable": "luz", "tipo": "condicionada", "condicion": "marcha"})
    if con_error:
        e.ed.add_transition("g", "", label="t_sin_receptividad", at=(300, 200))
        e.cambia()
    return {"etapas": [ids[0], ids[2], ids[4]], "transiciones": [ids[1], ids[3], ids[5]]}


class Contexto:
    """Una ventana principal nueva y aislada, con un grafcet nuevo, y los diálogos o menús que se abran desde ella."""

    def __init__(self, ancho: int, alto: int) -> None:
        aplicacion()
        self.ancho = ancho
        self.alto = alto
        self._tmp_docs = tempfile.TemporaryDirectory()
        self._parche_docs = mock.patch("escritorio.carpetas.QStandardPaths.writableLocation", return_value=self._tmp_docs.name)
        self._parche_docs.start()
        self._limpiezas: list[Callable[[], None]] = []
        self._refs: list[Any] = []
        from escritorio.ventana import Ventana
        self.tmp = tempfile.TemporaryDirectory()
        self.w = Ventana(QSettings(str(Path(self.tmp.name) / "a.ini"), QSettings.Format.IniFormat))
        self.w.nuevo()
        self.e = self.w.edicion
        self.e.ed.dirty = False
        self.e.pedir_texto = lambda titulo, etiqueta, actual: actual
        self.ids: dict[str, Any] = {}
        self.extras: list[QWidget] = []
        self.w.resize(ancho, alto)

    def mostrar(self) -> None:
        self.w.show()
        _bombear()

    def raices(self) -> list[QWidget]:
        """Ventana principal y cualquier diálogo, flotante o menú abierto visible como raíz propia."""
        salida: list[QWidget] = [self.w]
        vistos = {id(self.w)}
        candidatos: list[Any] = [*self.extras, getattr(self.w.flot, "principal", None)]
        for widget in QApplication.topLevelWidgets():
            padre = widget.parentWidget()
            while padre is not None and padre is not self.w:
                padre = padre.parentWidget()
            if padre is self.w:
                candidatos.append(widget)
        for x in candidatos:
            if isinstance(x, QWidget) and x.isVisible() and id(x) not in vistos:
                vistos.add(id(x))
                salida.append(x)
        return salida

    def cerrar(self) -> None:
        for fn in reversed(self._limpiezas):
            try:
                fn()
            except Exception:  # noqa: BLE001
                pass
        self._limpiezas.clear()
        for x in self.extras:
            if isinstance(x, QWidget):
                x.hide()
                x.close()
                x.deleteLater()
        self._refs.clear()
        self.w.a_ejecutar.setChecked(False)
        self.w.edicion = None  # sin preguntar al cerrar
        self.w.hide()
        self.w.deleteLater()
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        _bombear(2)
        self._parche_docs.stop()
        self._tmp_docs.cleanup()
        self.tmp.cleanup()


# ----------------------------------------------------------------------------------------------------- las pantallas
def _edicion(c: Contexto, error: bool = False) -> None:
    c.ids = grafcet_de_ejemplo(c.e, con_error=error)
    c.mostrar()


def _con_seleccion(que: str) -> Callable[[Contexto], None]:
    def preparar(c: Contexto) -> None:
        _edicion(c)
        e, w = c.e, c.w
        if que == "etapa":
            sel = [c.ids["etapas"][0]]
        elif que == "transicion":
            sel = [c.ids["transiciones"][0]]
        elif que == "accion":
            aid = next(a["id"] for a in e.ed.model["actions"] if e.datos_accion(a["id"])["tipo"] == "condicionada")
            sel = [aid]
        elif que == "macroetapa":
            sel = [e.poner_macro(QPointF(SX + 300, 120))]
        else:  # varios
            sel = [c.ids["etapas"][0], c.ids["transiciones"][0]]
        e.seleccionar(sel)
        w._abrir_opciones()
        _bombear(10)
    return preparar


def _flotante(que: str) -> Callable[[Contexto], None]:
    """Propiedades sobre el área de trabajo completa, con una vista previa del elemento."""
    def preparar(c: Contexto) -> None:
        _edicion(c)
        e, w = c.e, c.w
        sid = c.ids["etapas"][1 if que == "continua" else 2]
        if que == "continua":  # con la ventana de una etapa abierta y fijada, se selecciona una acción continua
            e.seleccionar([c.ids["etapas"][0]])
            w._abrir_opciones()
        nuevas = ("evento", "activacion", "desactivacion", "activacion_numerica", "evento_numerico")
        if que in nuevas:
            tipo = que.split("_")[0]
            numerica = "_" in que
            variable = "Contador_piezas_lote_produccion" if que == "activacion_numerica" else ("CT" if numerica else "aux")
            if numerica:
                e.nueva_variable(variable, "internal", {"kind": "int"})
            e.poner_accion(sid, {"tipo": tipo, "variable": variable, "valor": "1", "evento": "↑marcha"})
        if que in ("condicionada", "continua", *nuevas):
            tipo = que.split("_")[0]
            aid = next(a["id"] for a in e.ed.model["actions"] if e.datos_accion(a["id"])["tipo"] == tipo)
            e.accion, e.ver_accion, e.sel = aid, True, [sid]
            e.cambiado.emit()
        else:
            e.seleccionar([c.ids["etapas"][0]] if que == "etapa" else [c.ids["transiciones"][0]])
        w._abrir_opciones()
        _bombear(10)
    return preparar


def _resaltado(c: Contexto) -> None:
    """Barra inferior con una acción condicionada: la condición se resalta en el dibujo mientras el foco está en los bloques."""
    _con_seleccion("accion")(c)
    c.w.props.prog.lienzo.setFocus()
    _bombear(10)


def _props_plegado(c: Contexto) -> None:
    _edicion(c)
    c.e.seleccionar([c.ids["etapas"][0]])
    c.w._abrir_opciones()
    _bombear(6)
    c.w.flot.cerrar()
    _bombear(8)


def _simulacion(c: Contexto) -> None:
    _edicion(c)
    c.w.cambiar_modo("simular")
    _bombear(10)


def _variables(n: int) -> Callable[[Contexto], None]:
    def preparar(c: Contexto) -> None:
        if n:
            for k in range(n):
                c.e.nueva_variable(f"variable_{k + 1}", ("input", "output", "internal")[k % 3])
        c.mostrar()
        c.w._mostrar_panel("derecho", True)
        _bombear(8)
    return preparar


def _es(conectado: bool) -> Callable[[Contexto], None]:
    def preparar(c: Contexto) -> None:
        _edicion(c)
        c.w.mostrar_es()
        c.w.panel_es.directa.selector.setCurrentIndex(0)
        _bombear(8)
        if conectado:
            c.w.panel_es.mostrar_estado("conectado", "Conectado")
            _bombear(8)
    return preparar


def _configuracion(c: Contexto, avanzado: bool = True, realista: bool = False) -> None:
    if realista:
        _ejemplo_realista(c)
    else:
        for n, papel in (("marcha", "input"), ("paro", "input"), ("motor", "output")):
            c.e.nueva_variable(n, papel)
        c.mostrar()
    c.w.mostrar_es()
    _bombear(8)
    p = c.w.panel_es
    p.directa.selector.setCurrentIndex(0)
    _bombear(2)
    ventana = c.w.geometry()
    p._pantalla_libre = lambda: QRect(0, 0, ventana.width(), ventana.height())  # (emula el límite de la ventana)
    p.abrir_configuracion()
    if avanzado:
        p._alternar_avanzado()
    _bombear(10)
    c.extras.append(p.dialogo_config)


def _planos(con_hoja: bool) -> Callable[[Contexto], None]:
    def preparar(c: Contexto) -> None:
        from PySide6.QtTest import QTest
        from escritorio.carpetas import predeterminada
        from grafcet.laminas import ajustes_lamina
        _edicion(c)
        barra = c.w.pestanas_vistas
        QTest.mouseClick(barra, Qt.MouseButton.LeftButton, pos=barra.tabRect(1).center())
        _bombear(8)
        if con_hoja:
            plan = c.e.ed.add_sheet_plan("Plano de pruebas")
            ident = c.e.ed.add_plan_page(plan, ajustes_lamina({"plantilla": predeterminada()}))
            c.e.ed.set_page_graphics(ident, [{"refs": [c.ids["etapas"][0]], "porcentaje": 100., "offset_mm": [0., 0.]}])
            c.e.cambia()
            QTest.mouseClick(barra, Qt.MouseButton.LeftButton, pos=barra.tabRect(0).center())
            QTest.mouseClick(barra, Qt.MouseButton.LeftButton, pos=barra.tabRect(1).center())
            _bombear(10)
    return preparar


def _planos_ajustada(c: Contexto) -> None:
    _planos(True)(c)
    p = c.w.panel_planos
    if getattr(p, "b_encajar_zoom", None) is not None:
        p.b_encajar_zoom.click()
        _bombear(10)


def _planos_texto(c: Contexto) -> None:
    from PySide6.QtTest import QTest
    _planos(True)(c)
    p = c.w.panel_planos
    p.editor.a_quitar_plantilla.trigger()
    p.aplicar()
    _bombear(6)
    p.a_texto.trigger()
    v = p.editor.vista
    d = v.documento
    k = min((v.width() - 24) / d.ancho, (v.height() - 24) / d.alto)
    pos = QPoint(round((v.width() - d.ancho * k) / 2 + 40 * k), round((v.height() - d.alto * k) / 2 + 60 * k))
    QTest.mouseClick(v, Qt.MouseButton.LeftButton, pos=pos)
    _bombear(6)
    t = p.editor.editor_textos
    if t.actual is not None:
        t.contenido.setPlainText("Texto de ejemplo seleccionado en el plano para comprobar ajuste de líneas")
    _bombear(8)


def _ejemplo_realista(c: Contexto, largo: bool = False) -> tuple[str, str, str]:
    LARGA = "cinta_transportadora_entrada_principales"  # 40 caracteres
    COND_LARGA = f"marcha AND NOT paro AND ({LARGA} OR aux) AND NOT motor AND (luz OR marcha)"
    COMENTARIO = ("Esta etapa espera a que la cinta transportadora termine de desplazar la pieza hasta el tope.\n"
                  "Segunda línea del comentario: se revisa el sensor de presencia antes de continuar.\n"
                  "Tercera línea, bastante más larga que las anteriores, para comprobar cómo se corta el texto.\n"
                  "Cuarta línea.")
    _edicion(c)
    c.e.nueva_variable("caudal", "input", {"kind": "decimal", "scale": 2})
    c.e.nueva_variable("CT", "internal", {"kind": "int"})
    if largo:
        c.e.nueva_variable(LARGA, "output")
    return LARGA, COND_LARGA, COMENTARIO


def _asegurar_tests_en_path() -> None:
    ruta_tests = str(RAIZ / "tests")
    if ruta_tests not in sys.path:
        sys.path.insert(0, ruta_tests)


def _directo(c: Contexto, servidor: Any = None, uniones_ajenas: bool = False) -> Any:
    _asegurar_tests_en_path()
    from servidor_directo_falso import senal
    from conexion.uniones import Union
    _ejemplo_realista(c)
    c.w.mostrar_es()
    _bombear(8)
    p = c.w.panel_es
    directa = p.directa
    directa.selector.setCurrentIndex(1)
    _bombear(6)
    if servidor is not None:
        p.config.host, p.config.puerto = "127.0.0.1", servidor.puerto
    else:
        directa.catalogo = [
            senal("a", "Marcha", "Bit", "Input", 0),
            senal("b", "Paro", "Bit", "Input", 1),
            senal("c", "Motor", "Bit", "Output", 0),
            senal("d", "Peso_bascula_gramos_entrada", "Float", "Input", 4),
            senal("e", "Simulador I/O (Running)", "Bit", "Output", 496),
        ]
        directa.catalogo_leido = True
    if uniones_ajenas:
        p.config.uniones = [
            Union("marcha", "z1", "Sensor de otra escena", "Bit", "input"),
            Union("motor", "z2", "Cinta de otra escena", "Bit", "output"),
            Union("paro", "a", "Marcha", "Bit", "input"),
        ]
    elif servidor is None:
        vid_caudal = next(v["id"] for v in c.e.ed.model["variables"] if v["name"] == "caudal")
        p.config.uniones = [Union(vid_caudal, "d", "Peso_bascula_gramos_entrada", "Float", "input")]
        directa.dibujar()
        directa.reunidas_lectura = 1
        directa.avisos_lectura = ["caudal se ha vuelto a unir"]
        directa.avisar_escena([])
    return p


def _es_directa(conectado: bool) -> Callable[[Contexto], None]:
    def preparar(c: Contexto) -> None:
        p = _directo(c)
        if conectado:
            p.mostrar_estado("conectado", "Conectado")
        _bombear(10)
    return preparar


def _d_traer(con_senales: bool) -> Callable[[Contexto], None]:
    def preparar(c: Contexto) -> None:
        import time
        _asegurar_tests_en_path()
        from conexion.http_directo import ClienteDirecto, ErrorDirecto, sin_servidor
        from servidor_directo_falso import senal
        from escritorio.traer_dialogo import DialogoTraer
        p = _directo(c)
        p.directa.edicion = c.e
        if con_senales:
            datos = [
                senal("a", "Marcha"),
                senal("b", "Xmotor inicio"),
                senal("c", "Simulador I/O (Running)", direccion=496),
                senal("d", "Paro", papel="Input"),
                senal("e", "Cinta", papel="Output", direccion=3),
            ]
            parche = mock.patch.object(ClienteDirecto, "pedir", return_value=datos)
        else:
            parche = mock.patch.object(ClienteDirecto, "catalogo", side_effect=ErrorDirecto(sin_servidor("localhost", 7410)))
        with parche:
            d = DialogoTraer(p.directa)
            limite = time.monotonic() + 4.0
            while d.futuro is not None and time.monotonic() < limite:
                _bombear(2)
                time.sleep(0.005)
        d.show()
        c.extras.append(d)
        _bombear(10)
    return preparar


def _dialogo(cual: str) -> Callable[[Contexto], None]:
    def preparar(c: Contexto) -> None:
        _edicion(c)
        w = c.w
        d: QWidget
        if cual == "propiedades_archivo":
            from escritorio import propiedades_archivo
            base = propiedades_archivo.recopilar(c.e)
            datos = propiedades_archivo.Propiedades(
                nombre="cinta_transportadora.grafnet",
                ruta=str(Path(c.tmp.name) / "cinta_transportadora.grafnet"),
                autor=base.autor,
                creado="26/11/2026 19:00",
                modificado="26/11/2026 22:15",
                version_creacion="1.1.8",
                version_guardado="1.1.8",
                formato=base.formato,
                sello="Firmado con esta versión de GRAFCET Connect (clave de desarrollo)",
                algoritmo=propiedades_archivo.ALGORITMO,
                huella="a1b2 c3d4 e5f6 0123",
                programa=base.programa,
                instalado=base.instalado,
                historial=("Autor A · 20-11-2026 → 25-11-2026", "Autor B · 26-11-2026 → 26-11-2026"),
            )
            d = propiedades_archivo.PropiedadesArchivo(datos, w)
        elif cual == "leyenda":
            from escritorio.leyenda import Leyenda
            d = Leyenda(w)
        elif cual == "version_nueva":
            from escritorio.aviso_version import DialogoVersionNueva
            from escritorio.ventana.constantes import ICONO_PROGRAMA
            d = DialogoVersionNueva(w, "2.0.0", "2.1.0", "https://example.org/descarga", ICONO_PROGRAMA)
        elif cual == "configuracion_directa":
            from escritorio.filtro_senales import ConfiguracionDirecta
            d = ConfiguracionDirecta(_directo(c).directa)
        elif cual == "otra_escena":
            from escritorio.otra_escena import DialogoOtraEscena
            directa = _directo(c, uniones_ajenas=True).directa
            directa.edicion = c.e
            d = DialogoOtraEscena(directa)
        elif cual == "crear_hoja":
            from escritorio.hojas import CrearHoja
            c.e.seleccionar([c.ids["etapas"][0]])
            d = CrearHoja(c.e, w)
        elif cual == "laminas":
            from escritorio.laminas import DialogoLaminas
            d = DialogoLaminas(c.e.M, {}, c.e.ed.sheet_settings(), c.e.ed.set_sheet_settings, w)
        elif cual == "editor_plantilla":
            from escritorio.carpetas import predeterminada
            from escritorio.plantillas import EditorPlantilla
            d = EditorPlantilla(predeterminada(), {"hoja": "2 de 8", "proyecto": "Cinta transportadora"}, w)
            if d.lista.count():
                d.lista.setCurrentRow(min(2, d.lista.count() - 1))
        elif cual == "forzado":
            from escritorio.diagrama import cajas_parciales
            from escritorio.ventana import DialogoForzado
            e = c.e
            e.colocar("encapsulante", QPointF(SX + 420, 300))
            e0 = e.sel[0]
            r = e.anadir_recinto(e0)
            cj = cajas_parciales(e.M)[r]
            e.colocar("etapa", QPointF((cj["x0"] + cj["x1"]) / 2, (cj["y0"] + cj["y1"]) / 2))
            e.anadir_debajo()
            d = DialogoForzado(w, e._datos_forzado(c.ids["etapas"][0]))
        elif cual == "navegacion_lista":
            w.buscar_elemento()
            _bombear(4)
            nav = w.navegacion
            nav.buscar.setText("1")
            nav.abrir_opciones()
            nav.b_lista.setChecked(True)
            _bombear(8)
            if nav.opciones is not None:
                c.extras.append(nav.opciones)
            return
        elif cual == "conectar_elementos":
            qd = QInputDialog(w)
            qd.setWindowTitle("Conectar elementos")
            qd.setLabelText("Destino del enlace")
            qd.setComboBoxItems([d_item["texto"] for d_item in w.navegacion.datos][:8] or ["Etapa 0", "Transición t1"])
            qd.setComboBoxEditable(False)
            d = qd
        else:
            from escritorio.ventana import AcercaDe
            d = AcercaDe(w)
        d.show()
        d.raise_()
        _bombear(10)
        c.extras.append(d)
    return preparar


def _buscar(sin_resultados: bool = False) -> Callable[[Contexto], None]:
    def preparar(c: Contexto) -> None:
        _edicion(c)
        c.w.buscar_elemento()
        if sin_resultados:
            c.w.navegacion.buscar.setText("zzzzzz_inexistente")
        _bombear(8)
    return preparar


def _sim_avanzada(trazas: int = 0, valor_invalido: bool = False, tarjetas_aviso: bool = False) -> Callable[[Contexto], None]:
    def preparar(c: Contexto) -> None:
        from tools.entorno_v2_e0 import paso, play
        _ejemplo_realista(c)
        e = c.e
        e.poner_accion(c.ids["etapas"][1], {"tipo": "activacion", "variable": "CT", "valor": "3"})
        e.poner_condicion(c.ids["transiciones"][1], "5s/X1")
        e.poner_barra(QPointF(SX + 300, 300), "Y")
        c.mostrar()
        _bombear(8)
        if tarjetas_aviso:
            c.w._marcar_errores(True, False)
            c.w.diagrama.diagnosticos_abiertos = True
            c.w.refrescar_edicion()
            _bombear(10)
            return
        vid = {v["name"]: v["id"] for v in e.ed.model["variables"]}
        play(c.w)
        paso(c.w, "entrada", var=vid["marcha"])
        paso(c.w, "avanzar", us=2_000_000)
        c.w._act("valor", var=vid["caudal"], texto="abc" if valor_invalido else "12,5")
        for k in range(trazas):
            c.w._act("entrada", var=vid["paro" if k % 2 else "marcha"])
            c.w._act("avanzar", us=(1 + k % 4) * 1_500_000)
        c.w._mostrar_panel("inferior", True)
        c.w._mostrar_panel("derecho", True)
        _bombear(6)
        c.w.diagrama.b_ajustar.click()
        _bombear(10)
    return preparar


def _abrir_menu(c: Contexto, menu: QMenu, donde: QPoint) -> None:
    menu.popup(donde)
    _bombear(6)
    c.extras.append(menu)


def _menu_barra(cual: str) -> Callable[[Contexto], None]:
    def preparar(c: Contexto) -> None:
        _ejemplo_realista(c)
        barra = c.w.menuBar()
        for acc in barra.actions():
            menu = acc.menu()
            if menu is None:
                continue
            limpio = acc.text().replace("&", "").strip().lower()
            if cual in limpio:
                r = barra.actionGeometry(acc)
                _abrir_menu(c, menu, barra.mapToGlobal(QPoint(r.left(), r.bottom())))
                return
    return preparar


def _menu_dibujo(cual: str) -> Callable[[Contexto], None]:
    def preparar(c: Contexto) -> None:
        _ejemplo_realista(c, largo=True)
        e, d = c.e, c.w.diagrama
        if "accion" in cual:
            aid = next(a["id"] for a in e.ed.model["actions"] if e.datos_accion(a["id"])["tipo"] == "condicionada")
            x, y, w, h = e.accion_en_id(aid)["rect"]
            punto = QPointF(x + w / 2, y + h / 2)
        else:
            punto = QPointF(SX, 220)
        opciones = e.menu(punto)
        menu = d.menu_contextual(opciones)
        c._refs.append(menu)
        if cual == "tipo_etapa":
            sub = next((a.menu() for a in menu.actions() if a.menu() is not None and "Tipo de etapa" in a.text()), None)
            if sub is not None:
                _abrir_menu(c, sub, c.w.mapToGlobal(QPoint(180, 180)))
                return
        elif cual == "tipo_accion":
            sub = next((a.menu() for a in menu.actions() if a.menu() is not None and "Tipo de acción" in a.text()), None)
            if sub is not None:
                _abrir_menu(c, sub, c.w.mapToGlobal(QPoint(180, 180)))
                return
        _abrir_menu(c, menu, c.w.mapToGlobal(QPoint(180, 180)))
    return preparar


def _favoritos(c: Contexto) -> None:
    _ejemplo_realista(c)
    barra = c.w.favoritos
    menu = barra.crear_menu_desborde()
    c._refs.append(menu)
    _abrir_menu(c, menu, c.w.mapToGlobal(QPoint(120, 120)))


def _props_elemento(cual: str) -> Callable[[Contexto], None]:
    def preparar(c: Contexto) -> None:
        larga, cond_larga, comentario = _ejemplo_realista(c, largo=True)
        e, w = c.e, c.w
        if cual in ("barra_o", "barra_y"):
            bid = e.poner_barra(QPointF(SX + 320, 180), "O" if cual == "barra_o" else "Y")
            e.seleccionar([bid])
        elif cual == "encapsulante":
            sid = e.poner_etapa(QPointF(SX + 320, 140), tipo="enclosing")
            e.anadir_recinto(sid)
            e.seleccionar([sid])
        elif cual == "expansion":
            mid = e.poner_macro(QPointF(SX + 320, 140))
            if mid:
                e.seleccionar([e.ed.macro_info(mid).expansion])
        elif cual == "enlace":
            e.seleccionar([f"{c.ids['transiciones'][0]}|{c.ids['etapas'][0]}|pre"])
        elif cual == "accion_limitada":
            e.poner_accion(c.ids["etapas"][1], {"tipo": "limitada", "variable": "motor", "limite": "3s", "condicion": "marcha"})
            aid = next(a["id"] for a in e.ed.model["actions"] if e.datos_accion(a["id"])["tipo"] == "limitada")
            e.seleccionar([aid])
        elif cual == "orden_suelta":
            did = e.poner_orden_ficha(QPointF(SX + 340, 260))
            if did:
                e.seleccionar([did])
        elif cual == "orden_forzado":
            par = e.poner_parcial(QPointF(SX + 420, 140))
            if par:
                e.pedir_forzado = lambda datos: {"destino": par, "forma": "initial", "etapas": []}
                fid = e.forzar(c.ids["etapas"][1])
                if fid:
                    e.seleccionar([fid])
        elif cual == "crear_faltan":
            tid = c.ids["transiciones"][0]
            e.poner_condicion(tid, "sensor_falta AND marcha", crear=False)
            e.seleccionar([tid])
        elif cual == "accion_flotante_larga":
            sid = c.ids["etapas"][1]
            e.poner_accion(sid, {"variable": larga, "tipo": "condicionada", "condicion": cond_larga})
            aid = next(a["id"] for a in e.ed.model["actions"] if e.datos_accion(a["id"])["variable"] == larga)
            e.accion, e.ver_accion, e.sel = aid, True, [sid]
            e.cambiado.emit()
        elif cual == "etapa_comentario_largo":
            sid = c.ids["etapas"][1]
            e.poner_accion(sid, {"variable": larga, "tipo": "condicionada", "condicion": cond_larga})
            e.poner_comentario(sid, comentario)
            e.seleccionar([sid])
        elif cual == "transicion_larga":
            tid = c.ids["transiciones"][0]
            e.poner_comentario(tid, comentario)
            e.poner_condicion(tid, cond_larga)
            e.seleccionar([tid])
        elif cual == "variables_largo":
            w._mostrar_panel("derecho", True)
            _bombear(8)
            return
        w._abrir_opciones()
        _bombear(10)
    return preparar


def _escenario_carga(c: Contexto) -> None:
    from escritorio.carpetas import predeterminada
    from grafcet.laminas import ajustes_lamina
    e, w = c.e, c.w
    ed = e.ed
    roles = ("input", "output", "internal")
    tipos = ({"kind": "bool"}, {"kind": "int"}, {"kind": "decimal", "scale": 2})
    for k in range(60):
        prefijo = f"var_larga_{k:02d}_"
        nombre = prefijo + "x" * max(0, 40 - len(prefijo)) if k < 6 else f"senal_{k:02d}"
        ed.add_variable(nombre, roles[k % 3], tipos[k % 3])
    paso_prev = None
    etapas = []
    trans = []
    for k in range(40):
        col, fila = k // 10, k % 10
        x = SX + col * 240
        y_s = 60 + fila * 150
        sid = ed.add_step(e.raiz, str(k), k == 0, "ordinary", at=(x - SX, y_s))
        tid, _ = ed.add_transition(e.raiz, "var_larga_00_" + "x" * 27 if k % 2 == 0 else "senal_06", at=(x - SX, y_s + 75))
        ed.connect(sid, tid)
        if paso_prev is not None and fila > 0:
            ed.connect(paso_prev, sid)
        paso_prev = tid
        etapas.append(sid)
        trans.append(tid)
    plantilla = predeterminada()
    for k in range(10):
        plan = ed.add_sheet_plan(f"Plano de carga {k + 1:02d}")
        ident = ed.add_plan_page(plan, ajustes_lamina({"plantilla": plantilla}))
        ed.set_page_graphics(ident, [{"refs": [etapas[k * 2]], "porcentaje": 100., "offset_mm": [0., 0.]}])
    e.cambia()
    c.ids = {"etapas": etapas, "transiciones": trans}
    c.mostrar()
    w._mostrar_panel("derecho", True)
    e.seleccionar([trans[0]])
    w._abrir_opciones()
    _bombear(10)


def _sin_variables(c: Contexto) -> None:
    e, w = c.e, c.w
    etapa = e.ed.add_step("g", "1", True, at=(180, 120))
    e.cambia()
    e.pedir_accion = lambda *args: None
    accion = e.anadir_accion(etapa)
    e.accion, e.ver_accion, e.sel = accion, True, [etapa]
    e.cambiado.emit()
    w._abrir_opciones()
    _bombear(10)
    combo = w.flot.panel.accion.variable
    combo.showPopup()
    c._limpiezas.append(combo.hidePopup)
    _bombear(6)


def _popup_combo_variable(c: Contexto) -> None:
    """Abre el desplegable de variable en la ventana flotante con una variable salida larga (H-16)."""
    _ejemplo_realista(c, largo=True)
    e, w = c.e, c.w
    e.nueva_variable("Consigna_velocidad_rodillo_principal", "output", {"kind": "decimal", "scale": 2})
    aid = next(a["id"] for a in e.ed.model["actions"] if e.datos_accion(a["id"])["tipo"] == "condicionada")
    e.accion, e.ver_accion, e.sel = aid, True, [c.ids["etapas"][2]]
    e.cambiado.emit()
    w._abrir_opciones()
    _bombear(8)
    fl = getattr(w.flot, "principal", None)
    if fl is None:
        return
    cb = fl.findChild(QComboBox, "selectorVariableAccion")
    if cb is not None:
        cb.showPopup()
        _bombear(6)
        c._limpiezas.append(cb.hidePopup)
        pop = cb.view().window()
        if pop is not None and pop.isVisible() and pop not in (w, fl):
            c.extras.append(pop)


PANTALLAS: list[tuple[str, Callable[[Contexto], None]]] = [
    ("edicion", _edicion),
    ("flot_sin_variables", _sin_variables),
    ("edicion_con_errores", lambda c: (_edicion(c, True), c.w.a_ver_errores.setChecked(True), _bombear(8))),
    ("edicion_avisos_desplegados", _sim_avanzada(tarjetas_aviso=True)),
    ("simulacion", _simulacion),
    ("sim_temporizador", _sim_avanzada(trazas=2)),
    ("sim_traza_llena", _sim_avanzada(trazas=14)),
    ("sim_aviso_valor", _sim_avanzada(valor_invalido=True)),
    ("props_etapa", _con_seleccion("etapa")),
    ("props_transicion", _con_seleccion("transicion")),
    ("props_accion_condicionada", _con_seleccion("accion")),
    ("props_accion_limitada", _props_elemento("accion_limitada")),
    ("props_accion_resaltada", _resaltado),
    ("props_barra_o", _props_elemento("barra_o")),
    ("props_barra_y", _props_elemento("barra_y")),
    ("props_encapsulante", _props_elemento("encapsulante")),
    ("props_expansion", _props_elemento("expansion")),
    ("props_enlace", _props_elemento("enlace")),
    ("props_orden_suelta", _props_elemento("orden_suelta")),
    ("props_orden_forzado", _props_elemento("orden_forzado")),
    ("props_crear_faltan", _props_elemento("crear_faltan")),
    ("props_accion_flotante_larga", _props_elemento("accion_flotante_larga")),
    ("props_etapa_comentario_largo", _props_elemento("etapa_comentario_largo")),
    ("props_transicion_larga", _props_elemento("transicion_larga")),
    ("flot_etapa", _flotante("etapa")),
    ("flot_transicion", _flotante("transicion")),
    ("flot_accion_condicionada", _flotante("condicionada")),
    ("flot_accion_evento", _flotante("evento")),
    ("flot_al_activar", _flotante("activacion")),
    ("flot_al_desactivar", _flotante("desactivacion")),
    ("flot_activar_valor", _flotante("activacion_numerica")),
    ("flot_evento_valor", _flotante("evento_numerico")),
    ("flot_accion_continua", _flotante("continua")),
    ("flot_popup_variable", _popup_combo_variable),
    ("props_macroetapa", _con_seleccion("macroetapa")),
    ("props_varios", _con_seleccion("varios")),
    ("props_plegado", _props_plegado),
    ("variables_vacia", _variables(0)),
    ("variables_12", _variables(12)),
    ("variables_nombre_largo", _props_elemento("variables_largo")),
    ("es_desconectada", _es(False)),
    ("es_conectada", _es(True)),
    ("es_directa_desconectada", _es_directa(False)),
    ("es_directa_conectada", _es_directa(True)),
    ("configuracion_basica", lambda c: _configuracion(c, False)),
    ("configuracion_avanzada", lambda c: _configuracion(c, True, realista=True)),
    ("planos_sin_hoja", _planos(False)),
    ("planos_con_hoja", _planos(True)),
    ("planos_hoja_ajustada", _planos_ajustada),
    ("planos_texto_inspector", _planos_texto),
    ("dialogo_propiedades_archivo", _dialogo("propiedades_archivo")),
    ("dialogo_leyenda", _dialogo("leyenda")),
    ("dialogo_acerca", _dialogo("acerca")),
    ("dialogo_version_nueva", _dialogo("version_nueva")),
    ("dialogo_configuracion_directa", _dialogo("configuracion_directa")),
    ("dialogo_otra_escena", _dialogo("otra_escena")),
    ("dialogo_traer_con_senales", _d_traer(True)),
    ("dialogo_traer_sin_senales", _d_traer(False)),
    ("dialogo_crear_hoja", _dialogo("crear_hoja")),
    ("dialogo_laminas", _dialogo("laminas")),
    ("dialogo_editor_plantilla", _dialogo("editor_plantilla")),
    ("dialogo_forzado", _dialogo("forzado")),
    ("dialogo_navegacion_lista", _dialogo("navegacion_lista")),
    ("dialogo_conectar_elementos", _dialogo("conectar_elementos")),
    ("menu_barra_ver", _menu_barra("ver")),
    ("menu_barra_edicion", _menu_barra("edici")),
    ("menu_dibujo_etapa", _menu_dibujo("etapa_menu")),
    ("menu_dibujo_tipo_etapa", _menu_dibujo("tipo_etapa")),
    ("menu_dibujo_tipo_accion", _menu_dibujo("tipo_accion")),
    ("favoritos_desborde", _favoritos),
    ("buscar_elemento", _buscar(False)),
    ("buscar_sin_resultados", _buscar(True)),
    ("escenario_carga", _escenario_carga),
]


@contextmanager
def _sin_cuadros() -> Iterator[None]:
    """Ningún cuadro de mensaje bloquea: la auditoría no los abre, y si algo los pide se contesta lo más inocuo."""
    from PySide6.QtWidgets import QMessageBox
    with mock.patch.object(QMessageBox, "warning"), mock.patch.object(QMessageBox, "information"), \
            mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
        yield


def recorrer(ancho: int, alto: int, nombres: list[str] | None = None) -> Iterator[tuple[str, Contexto]]:
    """Cada pantalla, ya preparada, en una ventana nueva de `ancho`×`alto`; al pedir la siguiente se cierra la anterior."""
    with _sin_cuadros():
        for nombre, preparar in PANTALLAS:
            if nombres and nombre not in nombres:
                continue
            c = Contexto(ancho, alto)
            try:
                preparar(c)
                yield nombre, c
            finally:
                c.cerrar()


def imagenes(c: Contexto) -> list[QImage]:
    """La ventana principal y, si hay, cada diálogo abierto (cada uno a su tamaño real)."""
    return [r.grab().toImage() for r in c.raices()]


def _hoja(tarjetas: list[tuple[str, QImage]], ancho_tarjeta: int = 640, columnas: int = 3) -> QImage:
    margen, rotulo = 16, 34
    filas = []
    for i in range(0, len(tarjetas), columnas):
        grupo = tarjetas[i:i + columnas]
        alto = max(im.height() * ancho_tarjeta // max(1, im.width()) for _, im in grupo)
        filas.append((grupo, alto))
    total = sum(alto + rotulo + margen for _, alto in filas) + margen
    hoja = QImage(columnas * (ancho_tarjeta + margen) + margen, total, QImage.Format.Format_RGB32)
    hoja.fill(QColor("#9aa5b1"))
    p = QPainter(hoja)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
    y = margen
    for grupo, alto in filas:
        for j, (nombre, im) in enumerate(grupo):
            x = margen + j * (ancho_tarjeta + margen)
            h = im.height() * ancho_tarjeta // max(1, im.width())
            p.drawImage(x, y, im.scaled(ancho_tarjeta, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation))
            p.setPen(QColor("white"))
            p.drawText(x, y + alto + 4, ancho_tarjeta, rotulo - 4, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, nombre)
        y += alto + rotulo + margen
    p.end()
    return hoja


def generar(carpeta: Path, tamanos: tuple[tuple[int, int], ...] = TAMANOS) -> list[Path]:
    """Una hoja por tamaño y cada pantalla suelta a tamaño real; devuelve las rutas de las hojas."""
    aplicacion()
    carpeta.mkdir(parents=True, exist_ok=True)
    hojas = []
    for ancho, alto in tamanos:
        sueltas = carpeta / f"{ancho}x{alto}"
        sueltas.mkdir(exist_ok=True)
        tarjetas = []
        for nombre, c in recorrer(ancho, alto):
            for k, im in enumerate(imagenes(c)):
                etiqueta = nombre if k == 0 else f"{nombre}_{k}"
                im.save(str(sueltas / f"{etiqueta}.png"))
                tarjetas.append((f"{etiqueta}  ({im.width()}×{im.height()})", im))
        ruta = carpeta / f"hoja_{ancho}x{alto}.png"
        _hoja(tarjetas, ancho_tarjeta=640 if ancho < 1500 else 720).save(str(ruta))
        hojas.append(ruta)
    return hojas


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    tamanos = tuple(tuple(int(x) for x in a.lower().replace("×", "x").split("x")) for a in argv[1:]) or TAMANOS
    for ruta in generar(Path(argv[0]), tamanos):  # type: ignore[arg-type]
        print(ruta)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
