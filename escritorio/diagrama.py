"""Dibujo del grafcet con Qt: la misma notación y proporciones que tools/dibujo.js (tablas 1–11 de la norma).

Etapa cuadrada (doble si es inicial), transición como trazo corto con su designación entre paréntesis y su
receptividad (↑ ↓ · + y sobrerrayado), sincronización y divergencia simultánea con doble trazo, enlace
ascendente con flecha, y acciones del alto de la etapa: trazo con condición, flecha al activar o al desactivar,
banderita de evento. Jerarquía: macroetapa con divisiones horizontales, encapsulante con las esquinas cortadas,
«*» de enlace de activación, recinto con la encapsulante arriba y su nombre abajo, parcial en marco redondeado y orden
de forzado «G{…}» en rectángulo doble. Las dependencias (la macroetapa unida a su expansión y la encapsulante unida a sus
recintos, por trazos discontinuos) solo se dibujan con la opción `dependencias` («Mostrar dependencias»).

Las proporciones y convenciones se tomaron por inspección visual de las imágenes de la norma aportadas por el
usuario (fuente IMG del documento 02); no se copia ningún activo y el contraste con una copia íntegra sigue
pendiente (U-01). El estado (etapas activas, inestables, transiciones validadas o franqueables, bloqueos) lo da
el motor a través de grafcet.view.Vista; aquí solo se pinta.
"""
from __future__ import annotations

import html
from collections.abc import Callable
from types import SimpleNamespace
from typing import Any, NamedTuple

from . import encuadre
from . import textos
from .anclaje import AnclajeVentana
from .barra_adaptable import PRIORIDAD_ALTA, PRIORIDAD_BAJA, PRIORIDAD_CRITICA
from .componentes_comunes import MenuGrafcet
from .zoom_cabecera import PorcentajeZoom

from grafcet import routing
from grafcet.ids import label_key
from grafcet.routing import NORMAL, SENTIDO, TALLO_T, orientacion, punto_t

from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRect, QRectF, QSize, QSettings, Qt, QTimer, Signal
from PySide6.QtGui import (QActionGroup, QBrush, QColor, QFont, QFontMetrics, QFontMetricsF, QIcon, QImage, QPainter,
                           QPainterPath, QPen, QPalette, QPixmap, QRegion)
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QComboBox, QFrame, QGraphicsScene, QGraphicsTextItem,
                               QGraphicsView, QListWidget, QHBoxLayout, QLabel, QPushButton, QStyle,
                               QStyledItemDelegate, QStyleOptionComboBox, QStyleOptionViewItem, QStylePainter,
                               QToolButton, QToolTip, QVBoxLayout, QWidget)

from . import estilo
from .estilo import estilo_barra_zoom
from .ayuda_diagnostico import AyudaDiagnostico
from .ayudas_emergentes import mostrar_ayuda
from .menu_variable import ROL_PAPEL, ComboMenu, ancho_menu
from .elementos_lupa import DATO_ELEMENTOS, DATO_PARCIAL
from .geometria import base as geo_base, marcos as geo_marcos, seleccion as geo_seleccion, textos as geo_textos
from .geometria import comentarios as geo_comentarios
from .geometria.negaciones import barras_negadas
from .geometria.acciones import (
    ALTO_TALLO_COND, acciones_etapa, ancho_accion, extra as _extra, geometria_acciones,
    geometria_bandera_evento, grupos_sueltos, linea_base_calificador, rect_marca_accion,
    rect_seleccion_accion,
)
from .geometria.base import (
    ACT_BUS, ACT_CANAL, ACT_COL, ACT_GAP, ACT_LINK, ACT_MIN, ALTO_T, ANCHO_COMENTARIO, ANCLA, ANCLA_S,
    BARRA_GROSOR, DISTANCIA_TRANSICION_BARRA, EVOLUCION_HORIZONTAL, H, MARGEN_MARCO_X,
    MARGEN_MARCO_Y, PASO, RADIO_ANCLA, REJILLA, SIMUL, SX, TB, TMR_EXTRA, VACIO_H, VACIO_W,
    barra, orientaciones, posiciones,
)
from .geometria.capsulas import separar_capsula, variables_accion
from .geometria.enlaces import _ajustar_enlaces, enlaces, simul_d, tallos_cubiertos_por_barra
from .geometria.marcos import _dependencia_cajas, _dependencias_recinto, parciales_dibujo
from .geometria.seleccion import _segmento
from .escena.descriptores import Grabadora, Servicios
from .escena.edicion import PinturaEdicion
from .escena.escena import EscenaIncremental
from .escena.simulacion import PinturaSimulacion, referencias
from .textos_diagrama import texto_nuevo

MARK = 7       # divisiones de la macroetapa

# Colores del tema claro de tools/dibujo.css: el dibujo es negro sobre blanco, como en la norma
COL = {"readout": "#326dcb", "timer_bg": "#eff6ff", "timer_border": "#93c5fd", "timer_text": "#1d4ed8",
       "panel": "#ffffff", "text": "#1d2330", "muted": "#6b7385", "accent": "#1f6feb", "accent_soft": "#dbe8ff",
       "ok": "#1a7f37", "active": "#40d641", "active_soft": "#e4f9e4", "true_text": "#40d641", "history": "#1a7f1b", "err": "#c62828", "aviso": "#eeb445", "virt": "#8250df", "glow": "#e36209"}
FONT = "Arial"
Z_FRAME, Z_LINK, Z_BAR, Z_STEP = 0, 1, 2, 3
DATO_COMENTARIO = 44
GROSOR_NEGADO = 1.25     # grosor de la barra de una variable negada (Qt no deja regular el del sobrerrayado del texto)
PASO_NEGADO = 2.5        # separación vertical entre barras de negaciones apiladas
TMR_TAM = 10            # tamaño del texto de las cápsulas de simulación
class Memoria:
    """Memoria de medidas de texto (funciones puras de su clave) con tope: al llenarse se vacía y las medidas se recalculan al pedirlas.
    La clave de cada medida lleva todo de lo que depende (contenido, tamaño, negrita, monoespaciada, ancho y `QFont.key()` de la letra con la
    que se mide). `Memoria.activa = False` mide siempre de nuevo: es el camino de referencia de la prueba de equivalencia (SESC88)."""
    activa = True
    todas: list["Memoria"] = []

    def __init__(self, tope: int) -> None:
        self.datos: dict[tuple[Any, ...], Any] = {}
        self.tope = tope
        Memoria.todas.append(self)

    def obtener(self, clave: tuple[Any, ...], medir: Callable[[], Any]) -> Any:
        if not Memoria.activa:
            return medir()
        try:
            return self.datos[clave]
        except KeyError:
            pass
        if len(self.datos) >= self.tope:
            self.datos.clear()
        valor = self.datos[clave] = medir()
        return valor

    @staticmethod
    def vaciar() -> None:
        for m in Memoria.todas:
            m.datos.clear()


_ANCHOS = Memoria(50000)  # lo que mide cada texto (`_Pintor.ancho`): los marcos lo piden a cada movimiento del ratón


def _html(segs: list[dict[str, Any]] | None, sobrerrayado: bool = True, verdaderos: set[str] | None = None) -> str:
    """Segmentos {t, o: sobrerrayado (negación), s: subíndice} como texto enriquecido de Qt. Con `sobrerrayado` (una
    etiqueta de la interfaz, que no puede dibujar nada más) la negación es el sobrerrayado del texto, de 1 px; el dibujo
    lo pide sin él y pinta la barra aparte (`_Pintor.text`), de `GROSOR_NEGADO`."""
    out = []
    for s in segs or []:
        t = html.escape(s["t"]).replace(" ", "&nbsp;")
        if s.get("s"):
            t = f"<sub>{t}</sub>"
        if s.get("o") and sobrerrayado:
            t = f'<span style="text-decoration: overline">{t}</span>'
        if verdaderos and any(k in verdaderos for k in s.get("eval", [])):
            t = f'<span style="color:{COL["true_text"]}">{t}</span>'
        out.append(t)
    return "".join(out)


def _negados(segs: list[dict[str, Any]]) -> list[tuple[int, int, int, list[str] | None]]:
    """Tramos [i, j, nivel, eval] de segmentos negados: cada tramo es una barra de negación sobre sus segmentos."""
    if any(s.get("neg") for s in segs):
        grupos: dict[int, list[Any]] = {}
        for i, s in enumerate(segs):
            for g in s.get("neg", ()):
                if g["id"] not in grupos:
                    grupos[g["id"]] = [i, i + 1, g["n"], g.get("eval", [])]
                else:
                    grupos[g["id"]][1] = i + 1
        out = [(v[0], v[1], v[2], v[3]) for v in grupos.values()]
        out.sort(key=lambda t: (t[2], t[0]))
        return out
    out_o: list[tuple[int, int, int, list[str] | None]] = []
    estrechos = {"I", "l", "i", "j", "1", "t", "f", "!"}
    for i, s in enumerate(segs):
        if s.get("o"):
            independiente = i and not s.get("s") and s["t"] in estrechos and segs[i - 1]["t"] in estrechos
            if out_o and out_o[-1][1] == i and not independiente:
                a, _b, n, ev = out_o[-1]
                out_o[-1] = (a, i + 1, n, ev)
            else:
                out_o.append((i, i + 1, 0, None))
    return out_o


def _niveles_negado(segs: list[dict[str, Any]]) -> int:
    return max((len(s.get("neg", ())) or (1 if s.get("o") else 0) for s in segs), default=0)


def limites_documento(documento, segmentos):
    linea = documento.firstBlock().layout().lineAt(0)
    n, limites = 0, []
    for segmento in segmentos:
        limites.append(float(linea.cursorToX(n)[0]))
        n += len(segmento["t"].encode("utf-16-le")) // 2
    limites.append(float(linea.cursorToX(n)[0]))
    return limites


class _Pintor:
    def __init__(self, scene: QGraphicsScene) -> None:
        self.sc = scene
        self.verdaderos: set[str] = set()
        self.parcial = None
        self.elementos = ()

    def entrar(self, clave: tuple[str, ...]) -> None:
        """Marca el elemento que se dibuja a continuación (lo usa `Grabadora`; el dibujo directo no agrupa)."""

    def notas(self, M: dict[str, Any], seleccion: set[str]) -> None:
        from .anotaciones import dibujar as dibujar_anotaciones
        dibujar_anotaciones(self.sc, M, seleccion)

    @staticmethod
    def pen(color: str, width: float = 1.6, dash: tuple[float, float] | None = None) -> QPen:
        p = QPen(QColor(COL[color]), width)
        p.setCapStyle(Qt.PenCapStyle.FlatCap)
        p.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
        if dash:
            p.setDashPattern([d / width for d in dash])  # Qt mide el discontinuo en anchos de trazo
        return p

    def _put(self, item: Any, z: float, tip: str | None) -> Any:
        item.setData(DATO_PARCIAL, self.parcial)
        item.setData(DATO_ELEMENTOS, self.elementos)
        item.setZValue(z)
        if tip:
            item.setToolTip(tip)
        return item

    def line(self, x1: float, y1: float, x2: float, y2: float, pen: QPen, z: float, tip: str | None = None) -> None:
        self._put(self.sc.addLine(x1, y1, x2, y2, pen), z, tip)

    def poly(self, pts: list[tuple[float, float]], pen: QPen | None, z: float, fill: str | None = None,
             tip: str | None = None) -> None:
        path = QPainterPath(QPointF(*pts[0]))
        for p in pts[1:]:
            path.lineTo(*p)
        if fill:
            path.closeSubpath()
        self._put(self.sc.addPath(path, pen or QPen(Qt.PenStyle.NoPen),
                                  QBrush(QColor(COL[fill])) if fill else QBrush(Qt.BrushStyle.NoBrush)), z, tip)

    def rect(self, x: float, y: float, w: float, h: float, pen: QPen | None, z: float, fill: str | None = None,
             tip: str | None = None, radius: float = 0) -> None:
        brush = QBrush(QColor(COL[fill])) if fill else QBrush(Qt.BrushStyle.NoBrush)
        pen = pen or QPen(Qt.PenStyle.NoPen)
        if radius:
            path = QPainterPath()
            path.addRoundedRect(QRectF(x, y, w, h), radius, radius)
            item = self.sc.addPath(path, pen, brush)
        else:
            item = self.sc.addRect(QRectF(x, y, w, h), pen, brush)
        self._put(item, z, tip)

    def circle(self, cx: float, cy: float, r: float, fill: str, z: float, tip: str | None = None) -> None:
        self._put(self.sc.addEllipse(QRectF(cx - r, cy - r, 2 * r, 2 * r), QPen(Qt.PenStyle.NoPen),
                                     QBrush(QColor(COL[fill]))), z, tip)

    def text(self, x: float, y: float, segs: list[dict[str, Any]] | None, size: int, color: str, z: float,
             anchor: str = "start", tip: str | None = None, bold: bool = False, halo: bool = False, mono: bool = False) -> float:
        """Texto con la línea base en y (como en SVG); devuelve su anchura."""
        if not segs:
            return 0.0
        font = _fuente(size, bold, mono)
        contenido, tinta = _html(segs, False, self.verdaderos), QColor(COL[color])
        item = texto_nuevo(contenido, tinta, font)
        w = item.boundingRect().width()
        x0 = x - w if anchor == "end" else x - w / 2 if anchor == "middle" else x
        top = y - QFontMetricsF(font).ascent()
        item.setPos(x0, top)
        item.setToolTip(tip or "")
        self.sc.addItem(item)
        self._put(item, z + 0.02, tip)
        tramos = _negados(segs)
        if tramos:
            lim = self._limites(item, segs)
            minimo = _medir_texto("n", size, bold, mono)[0]
            for inicio, fin, nivel, verde in barras_negadas(tramos, lim, minimo, segs, self.verdaderos):
                yb = top - nivel * PASO_NEGADO
                self.line(x0 + inicio, yb, x0 + fin, yb,
                          self.pen("true_text" if verde else color, GROSOR_NEGADO), z + 0.03, tip)
        if halo:  # rótulo de marco: fondo blanco que corta el trazo, como paint-order en el SVG
            self.rect(x0 - 3, top - 1, w + 6, item.boundingRect().height() + 2, None, z + 0.01, "panel")
        return w

    @staticmethod
    def ancho(segs: list[dict[str, Any]] | None, size: int, bold: bool = False) -> float:
        """Lo que ocupa un texto, sin dibujarlo."""
        if not segs:
            return 0.0
        def medir() -> float:
            return texto_nuevo(_html(segs, False), QColor(), _fuente(size, bold, False)).boundingRect().width()
        clave = (tuple((s["t"], bool(s.get("s"))) for s in segs), size, bold, _CLAVES_LETRA.get((size, bold, False)) or _letra(size, bold, False)[1])
        if Memoria.activa:  # (la ruta caliente: los marcos piden esto a cada movimiento del ratón)
            ancho = _ANCHOS.datos.get(clave)
            if ancho is not None:
                return ancho
        return _ANCHOS.obtener(clave, medir)

    @staticmethod
    def _limites(item: QGraphicsTextItem, segs: list[dict[str, Any]]) -> list[float]:
        """Dónde empieza cada segmento dentro del texto de `item` y dónde acaba el último (len(segs) + 1 posiciones)."""
        return limites_documento(item.document(), segs)

    @staticmethod
    def limites(segs: list[dict[str, Any]] | None, size: int, bold: bool = False) -> list[float]:
        """Lo mismo para un texto sin dibujar (las posiciones se miden desde su origen)."""
        if not segs:
            return [0.0]
        contenido = _html(segs, False)

        def medir() -> list[float]:
            item = texto_nuevo(contenido, QColor(), _fuente(size, bold, False))
            item.boundingRect()  # compone el texto
            return _Pintor._limites(item, segs)
        return list(_LIMITES_TEXTO.obtener(("sin dibujar", contenido, size, bold, _letra(size, bold, False)[1], tuple(len(sg["t"]) for sg in segs)), medir))

    @staticmethod
    def ascenso(size: int, bold: bool = False) -> float:
        """Lo que sube el texto de ese tamaño por encima de su línea base."""
        return _ascenso_texto(size, bold, False)

    def seg(self, t: str) -> list[dict[str, Any]]:
        return [{"t": t}]

    def comentario(self, x: float, yc: float, texto: str, z: float, ancho: float = ANCHO_COMENTARIO) -> None:
        """Comentario de una etapa o transición: el texto entre comillas tipográficas, en cursiva y discreto, a la derecha
        de `x`, centrado en vertical en `yc` y ajustado a varias líneas si pasa de `ancho`."""
        item = _item_comentario(texto, ancho)
        item.setPos(x, yc - item.boundingRect().height() / 2)
        self.sc.addItem(item)
        self._put(item, z + 0.02, None)


_LETRAS: dict[tuple[int, bool, bool], tuple[QFont, str]] = {}  # cada letra con la que se dibuja y su `QFont.key()` (la clave de sus medidas)
_CLAVES_LETRA: dict[tuple[int, bool, bool], str] = {}  # solo las claves, para la ruta caliente de `_Pintor.ancho`


def _letra(size: int, bold: bool = False, mono: bool = False) -> tuple[QFont, str]:
    clave = (size, bold, mono)
    letra = _LETRAS.get(clave)
    if letra is None:
        font = QFont("Consolas" if mono else FONT)
        if mono:
            font.setStyleHint(QFont.StyleHint.Monospace)
            font.setFixedPitch(True)
        font.setPixelSize(size)
        font.setBold(bold)
        font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
        letra = _LETRAS[clave] = (font, font.key())
        _CLAVES_LETRA[clave] = letra[1]
    return letra


def _fuente(size: int, bold: bool = False, mono: bool = False) -> QFont:
    return QFont(_letra(size, bold, mono)[0])


_MEDIDAS_TEXTO = Memoria(50000)  # ancho y alto de un texto enriquecido (función pura de su clave)
_LIMITES_TEXTO = Memoria(20000)  # dónde empieza cada segmento de un texto (depende de su contenido y de cuánto mide cada segmento)
_ASCENSOS = Memoria(1000)


def _medir_texto(contenido: str, size: int, bold: bool, mono: bool) -> tuple[float, float]:
    def medir() -> tuple[float, float]:
        r = texto_nuevo(contenido, QColor(), _fuente(size, bold, mono)).boundingRect()
        return (r.width(), r.height())
    return _MEDIDAS_TEXTO.obtener((contenido, size, bold, mono, _letra(size, bold, mono)[1]), medir)


def _limites_texto(contenido: str, size: int, bold: bool, mono: bool, segs: list[dict[str, Any]]) -> list[float]:
    medir = lambda: _Pintor._limites(texto_nuevo(contenido, QColor(), _fuente(size, bold, mono)), segs)  # noqa: E731
    return list(_LIMITES_TEXTO.obtener((contenido, size, bold, mono, _letra(size, bold, mono)[1], tuple(len(sg["t"]) for sg in segs)), medir))


def _ascenso_texto(size: int, bold: bool, mono: bool) -> float:
    return _ASCENSOS.obtener((size, bold, mono, _letra(size, bold, mono)[1]), lambda: QFontMetricsF(_fuente(size, bold, mono)).ascent())


def _letra_comentario() -> QFont:
    font = QFont(FONT)
    font.setPixelSize(12)
    font.setItalic(True)
    font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    return font


def _item_comentario(texto: str, ancho: float = ANCHO_COMENTARIO) -> QGraphicsTextItem:
    """El texto de un comentario ya compuesto (sin escena): lo dibuja `_Pintor.comentario` y lo mide `medida_comentario`."""
    item = QGraphicsTextItem()
    item.setData(DATO_COMENTARIO, True)
    item.document().setDocumentMargin(0)
    item.document().setUseDesignMetrics(True)
    item.setFont(_letra_comentario())
    item.setDefaultTextColor(QColor(COL["muted"]))
    item.setPlainText(f"“{texto}”")
    item.setTextWidth(ancho)
    w = item.document().idealWidth()
    item.setTextWidth(min(ancho, w + 2))  # sin hueco a la derecha si cabe en menos
    return item


_MEDIDAS_COMENTARIO = Memoria(5000)
_CLAVE_COMENTARIO: list[str] = []  # la `QFont.key()` de la letra de los comentarios (se calcula una vez)


def medida_comentario(texto: str, ancho: float = ANCHO_COMENTARIO) -> tuple[float, float]:
    """Ancho y alto que ocupa un comentario dibujado con `_Pintor.comentario`."""
    if not _CLAVE_COMENTARIO:
        _CLAVE_COMENTARIO.append(_letra_comentario().key())

    def medir() -> tuple[float, float]:
        r = _item_comentario(texto, ancho).boundingRect()
        return (r.width(), r.height())
    return _MEDIDAS_COMENTARIO.obtener((texto, ancho, _CLAVE_COMENTARIO[0]), medir)


def servicios() -> Servicios:
    """Lo que la `Grabadora` necesita de Qt para medir."""
    return Servicios(
        contenido=lambda segs, verdaderos: _html(segs, False, verdaderos), negados=_negados, medir=_medir_texto,
        limites_de=_limites_texto, ancho=_Pintor.ancho, limites=_Pintor.limites, ascenso=_Pintor.ascenso,
        ascenso_texto=_ascenso_texto, alto_comentario=lambda texto, ancho: medida_comentario(texto, ancho)[1],
        grosor_negado=GROSOR_NEGADO, ancho_comentario=ANCHO_COMENTARIO, paso_negado=PASO_NEGADO)


def rects_comentarios(M: dict[str, Any]) -> list[tuple[str, QRectF]]:
    rects = geo_textos.rects_comentarios(vista_con_comentarios(M), _Pintor.ancho, medida_comentario)
    return [(i, QRectF(*r)) for i, r in rects]


def vista_con_comentarios(
    M: dict[str, Any], ignorar_marcos: set[str] | frozenset[str] = frozenset()
) -> dict[str, Any]:
    return geo_comentarios.distribuir(M, _Pintor.ancho, medida_comentario, ignorar_marcos=ignorar_marcos)


def _temporizadores(S: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """Temporizadores con algo que mostrar (contando o vencidos), por expresión que los contiene."""
    out: dict[str, list[dict[str, Any]]] = {}
    for t in (S.get("temporal") or {}).values():
        if t.get("shown"):
            out.setdefault(t["expr"], []).append(t)
    return out


def _duracion(segs: list[dict[str, Any]], t: dict[str, Any]) -> int | None:
    """El segmento que escribe la duración de un temporizador (su `token`, la `nth`-ésima vez que aparece), si está."""
    sitios = [i for i, sg in enumerate(segs) if sg["t"] == t.get("token")]
    return sitios[t.get("nth", 0)] if t.get("nth", 0) < len(sitios) else None


class _Capsula(NamedTuple):
    valor: str
    rect: geo_base.Rect
    alto_texto: float


def _medir_capsula(ancla: float, techo: float, valor: str, niveles: int, off: bool = False) -> _Capsula:
    extra = 3 + (niveles - 1) * PASO_NEGADO if niveles else 0
    tw, th = _medir_texto(_html([{"t": valor}], False), TMR_TAM, True, True)
    w, h = tw + 10.0, max(16.0, th + 4.0)
    x = ancla + 5 - w if off else ancla - 5  # El relleno de 5 px deja el texto alineado con su ancla.
    return _Capsula(valor, geo_base.Rect(x, techo - extra - 6 - h, w, h), th)


def _capsulas_temporales(
    x: float,
    y: float,
    segs: list[dict[str, Any]] | None,
    size: int,
    ref: str | None,
    tmp: dict[str, list[dict[str, Any]]],
) -> list[_Capsula]:
    lista = tmp.get(ref or "", []) if segs else []
    if not lista:
        return []
    lim = _Pintor.limites(segs, size)
    techo = y - _Pintor.ascenso(size)
    capsulas = []
    for t in lista:
        i = _duracion(segs, t)
        a, b = (lim[0], lim[-1]) if i is None else (lim[i], lim[i + 1])
        off = bool(t.get("off"))
        niveles = _niveles_negado(segs if i is None else segs[i : i + 1])
        capsulas.append(_medir_capsula(x + (b if off else a), techo, t["shown"], niveles, off))
    return capsulas


def _pintar_capsulas(pt: Any, capsulas: list[_Capsula], z: float, tip: str | None = None) -> None:
    if not capsulas:
        return
    ascenso = _ascenso_texto(TMR_TAM, True, True)
    for valor, (x, y, w, h), alto in capsulas:
        pt.rect(x, y, w, h, pt.pen("timer_border", 1.0), z + 0.01, "timer_bg", tip, radius=h / 2)
        pt.text(x + w / 2, y + (h - alto) / 2 + ascenso, pt.seg(valor), TMR_TAM, "timer_text", z + 0.01,
                "middle", tip, bold=True, mono=True)


def _estado_temporal(pt: Any, x: float, y: float, segs: list[dict[str, Any]] | None, size: int, ref: str | None,
                     tmp: dict[str, list[dict[str, Any]]], z: float) -> None:
    _pintar_capsulas(pt, _capsulas_temporales(x, y, segs, size, ref, tmp), z)


def _lecturas_acciones(M, S):
    valores = S.get("values", {})
    nombres = M.get("names", {})
    return {nombres.get(ident, ident): texto for ident, texto in S.get("variableReadouts", {}).items()
            if ident in valores and not isinstance(valores[ident], bool)}


def _pintar_capsulas_accion(pt, ax, y, accion, ancho, variables):
    if not variables:
        return
    limites = _Pintor.limites(accion["text"], 15)
    fuente = QFontMetricsF(_fuente(10, False, True))
    base = y - 10
    for i, nombre, valor in variables:
        centro = ax + 12 + limites[i] + _Pintor.ancho([{"t": nombre}], 15) / 2
        tinta = fuente.tightBoundingRect(valor)
        tw = _medir_texto(_html(pt.seg(valor), False), 10, False, True)[0]
        relleno = max(0, min(5, centro - ax - tw / 2 - 1, ax + ancho - centro - tw / 2 - 1))
        w = tw + 2 * relleno
        top = max(y - H + 1, base + tinta.top() - 1)
        bottom = base + tinta.bottom() + 1
        pt.rect(centro - w / 2, top, w, bottom - top, pt.pen("timer_border", 1.0), Z_STEP + 0.01,
                "timer_bg", radius=(bottom - top) / 2)
        pt.text(centro, base, pt.seg(valor), 10, "timer_text", Z_STEP + 0.01, "middle", mono=True)


def _capsulas_numericas(x: float, y: float, t: dict[str, Any], S: dict[str, Any], nombres: dict[str, str],
                       temporales: list[_Capsula]) -> list[_Capsula]:
    """Lee los valores de la copia de estado usada por el dibujo."""
    lecturas, segs = S.get("variableReadouts") or {}, t.get("cond")
    if not lecturas or not segs or not t.get("numericVars"):
        return []
    por_nombre = {nombres.get(vid, vid): lecturas.get(vid) for vid in t["numericVars"]}
    lim = _Pintor.limites(segs, 14)
    techo = y - _Pintor.ascenso(14)
    ocupados = [c.rect for c in temporales]
    capsulas = []
    for i, sg in enumerate(segs):
        valor = por_nombre.pop(sg["t"], None)
        if valor is None:
            continue
        cap = _medir_capsula(x + lim[i], techo, valor, _niveles_negado([sg]))
        rect = separar_capsula(cap.rect, ocupados)
        capsulas.append(cap._replace(rect=rect))
        ocupados.append(rect)
    return capsulas


def _origen_receptividad(t: dict[str, Any], tx: float, ty: float) -> tuple[float, float]:
    if orientacion(t) in EVOLUCION_HORIZONTAL:
        w = _Pintor.ancho(t["cond"], 14) if t.get("cond") else 0
        return tx - w / 2, ty - TB - 9
    return tx + TB + 8, ty + 5


def _capsulas_transiciones(
    M: dict[str, Any], S: dict[str, Any], tmp: dict[str, list[dict[str, Any]]],
) -> tuple[dict[str, list[_Capsula]], dict[str, float], list[geo_base.Rect]]:
    por_transicion: dict[str, list[_Capsula]] = {}
    derechas: dict[str, float] = {}
    obstaculos: list[geo_base.Rect] = []
    if not tmp and not S.get("variableReadouts"):
        return por_transicion, derechas, obstaculos
    for t in M["transitions"]:
        segs = t.get("cond")
        if not segs or not (t.get("numericVars") or t.get("conditionRef") in tmp):
            continue
        x, y = _origen_receptividad(t, t["x"] + SX, t["y"])
        temporales = _capsulas_temporales(x, y, segs, 14, t.get("conditionRef"), tmp)
        numericas = _capsulas_numericas(x, y, t, S, M.get("names", {}), temporales)
        capsulas = temporales + numericas
        if capsulas:
            por_transicion[t["id"]] = capsulas
            derechas[t["id"]] = max(c.rect.right() for c in capsulas)
            obstaculos.extend(c.rect for c in numericas)
    return por_transicion, derechas, obstaculos


                 # trazo, para que agarrar la transición la mueva y no saque una rama
Z_EDIT = 10    # selección, tiradores y marcas por encima de todo el dibujo


def caja_barra(o: str, x: float, y: float) -> QRectF:
    return QRectF(*geo_base.caja_barra(o, x, y))


def rects_textos_t(t: dict[str, Any], x: float, y: float) -> tuple[QRectF | None, QRectF | None]:
    etiqueta, condicion = geo_textos.rects_textos_t(t, x, y, _Pintor.ancho)
    return QRectF(*etiqueta) if etiqueta is not None else None, QRectF(*condicion) if condicion is not None else None


def _trazos_girada(pt: _Pintor, t: dict[str, Any], tx: float, ty: float, pre: list[tuple[float, float]],
                   post: list[tuple[float, float]], trazo: QPen) -> None:
    """Los tramos rectos de una transición cuya evolución no va hacia abajo (sin etapa anterior o siguiente) y los dobles
    trazos de sus simultaneidades, en el eje de su evolución: lo que hace el dibujo normal, girado."""
    n = NORMAL[orientacion(t)]

    def P(u: float, v: float = 0.0) -> tuple[float, float]:
        return punto_t(t, tx, ty, u, v)

    def doble(signo: int, otros: list[tuple[float, float]]) -> None:
        vs = [(p[0] - tx) * n[0] + (p[1] - ty) * n[1] for p in otros] + [0.0]
        lo, hi = min(vs) - 8, max(vs) + 8
        u1, u2 = signo * SIMUL, signo * (SIMUL + BARRA_GROSOR)
        for u in (u1, u2):
            pt.line(*P(u, lo), *P(u, hi), trazo, Z_LINK)
        (x0, y0), (x1, y1) = P(u1 + signo, lo), P(u2 - signo, hi)
        pt.rect(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0), None, Z_LINK + 0.1, "panel")
        pt.line(*P(u1), tx, ty, trazo, Z_LINK)
    if len(pre) > 1 or t.get("simulPre"):
        doble(-1, pre)
    if t.get("simulPost"):
        doble(1, post)
    if not pre:
        pt.line(*P(-TALLO_T), tx, ty, trazo, Z_LINK)
    if not post:
        pt.line(tx, ty, *P(TALLO_T), trazo, Z_LINK)




def anclas(
    M: dict[str, Any], ident: str, pos: dict[str, tuple[float, float]] | None = None
) -> list[dict[str, Any]]:
    return [{**a, "pos": QPointF(*a["pos"])} for a in geo_seleccion.anclas(M, ident, pos)]


def _distancia(p: QPointF, a: tuple[float, float], b: tuple[float, float]) -> float:
    return geo_seleccion._distancia(p.toTuple(), a, b)


def ancla_en(M: dict[str, Any], p: QPointF, radio: float = RADIO_ANCLA, sin_der: bool = False) -> dict[str, Any] | None:
    a = geo_seleccion.ancla_en(M, p.toTuple(), radio, sin_der)
    return {**a, "pos": QPointF(*a["pos"])} if a is not None else None


def marco_en(M: dict[str, Any], p: QPointF, borde: float = 6) -> str | None:
    return geo_seleccion.marco_en(
        M, p.toTuple(), borde, medir=_Pintor.ancho, medir_comentario=medida_comentario,
    )


def elemento_en(
    M: dict[str, Any], p: QPointF, cajas: dict[str, dict[str, float]] | None = None, *, accion_debajo=None,
) -> str | None:
    from .anotaciones import en

    def anotacion() -> str | None:
        n = en(M, p)
        return n["id"] if n else None

    return geo_seleccion.elemento_en(
        M, p.toTuple(), _Pintor.ancho, anotacion, cajas, medida_comentario, accion_debajo,
    )


def _realces(pt: _Pintor, M: dict[str, Any], sel: set[str], marcados: set[str], naranja: set[str] = frozenset(),
             marcos: dict[str, dict[str, float]] | None = None) -> None:
    """Edición: enlaces en borrador, elementos en cuestión (rojo discontinuo), selección con sus tiradores y, mientras
    parpadean tras un error, los elementos afectados en naranja (las acciones, en su caja)."""
    pos = posiciones(M)
    pertenencia = parciales_dibujo(M)
    pertenencia.update({q["id"]: q["id"] for q in M.get("partials", [])})
    pertenencia.update({a["id"]: s.get("partial") or "g" for s in M.get("steps", []) for a in s.get("actions", [])})
    for e in enlaces(M): pertenencia[e["id"]] = pertenencia.get(e.get("tid") or e.get("sid"))
    etapas = {s["id"] for s in M["steps"]} | {m["id"] for m in M.get("macros", [])}
    for d in M.get("drafts", []):
        pt.parcial = pertenencia.get(d.get("from"))
        pt.entrar(("realce", "borrador", d["id"]))
        seg = _segmento(M, pos, d)
        if seg:
            (x1, y1), (x2, y2) = seg
            mixto = d.get("from") in etapas and d.get("to") in {t["id"] for t in M["transitions"]}
            pt.line(x1, y1, x2, y2, pt.pen("err", 3 if d["id"] in sel else 1.8, (6, 4)), Z_EDIT,
                    "Enlace en borrador: una etapa llega a una transición que ya tiene otra etapa anterior; falta la barra de "
                    "simultaneidad. No es ejecutable" if mixto else
                    "Enlace en borrador: une dos elementos del mismo tipo y no es ejecutable")
    trans_dict = {t["id"]: t for t in M["transitions"]}
    rutas = {e["id"]: e for e in enlaces(M)}
    barras = {b["id"]: b for b in M.get("bars", [])}
    if marcos is None:  # (el recorrido ya los calculó: una sola vez por dibujo)
        marcos = cajas_parciales(M, pos)  # un parcial (recinto, expansión) seleccionado o en cuestión se remarca en su marco
    for ident, color, width in [(i, "err", 1.8) for i in marcados] + [(i, "accent", 1.6) for i in sel]:
        pt.parcial = pertenencia.get(ident)
        pt.entrar(("realce", "marcado" if color == "err" else "seleccion", ident))
        if ident in marcos:
            b = marcos[ident]
            pt.rect(b["x0"] - 6, b["y0"] - 6, b["x1"] - b["x0"] + 12, b["y1"] - b["y0"] + 12, pt.pen(color, width, (5, 3)), Z_EDIT)
            continue
        if ident in rutas:  # un enlace seleccionado se remarca a lo largo de su recorrido
            pt.poly([(float(x), float(y)) for x, y in rutas[ident]["pts"]], pt.pen("accent", 4), Z_EDIT)
            for h in rutas[ident]["handles"]:
                x, y = h["pos"]
                pt.rect(x-5, y-5, 10, 10, pt.pen("accent", 1.5), Z_EDIT+1, "panel",
                        "Arrastra este cuadrado para recolocar el tramo")
            for f in rutas[ident]["arrows"]:
                pt.poly(f["pts"], None, Z_EDIT+2, fill="accent", tip="Arrastra la flecha a lo largo del enlace")
            continue
        if ident in barras:
            bx, by, w, h = barra(barras[ident])
            pt.rect(bx - 5, by - 7, w + 10, h + 14, pt.pen(color, width, (5, 3)), Z_EDIT)
            if color == "accent":  # tiradores en los extremos: se estira de ellos
                for cx in (bx, bx + w):
                    pt.rect(cx - 4, by + h / 2 - 4, 8, 8, pt.pen("accent", 1.4), Z_EDIT + 0.1, "panel")
            continue
        if ident not in pos:
            continue
        x, y = pos[ident]
        if ident in trans_dict:
            r = geo_seleccion.rect_seleccion_transicion(trans_dict[ident], x, y, _Pintor.ancho)
            pt.rect(r.x, r.y, r.w, r.h, pt.pen(color, width, (5, 3)), Z_EDIT)
            if color == "accent":  # tiradores en las esquinas
                for cx, cy in (
                    (r.left(), r.top()),
                    (r.right(), r.top()),
                    (r.left(), r.bottom()),
                    (r.right(), r.bottom()),
                ):
                    pt.rect(cx - 3, cy - 3, 6, 6, pt.pen("accent", 1), Z_EDIT + 0.1, "panel")
        else:
            hx, hy = H + 6, H + 6
            pt.rect(x - hx, y - hy, 2 * hx, 2 * hy, pt.pen(color, width, (5, 3)), Z_EDIT)
            if color == "accent":  # tiradores en las esquinas
                for cx, cy in ((x - hx, y - hy), (x + hx, y - hy), (x - hx, y + hy), (x + hx, y + hy)):
                    pt.rect(cx - 3, cy - 3, 6, 6, pt.pen("accent", 1), Z_EDIT + 0.1, "panel")
    for ident in sorted(naranja):  # parpadeo naranja de un error
        pt.parcial = pertenencia.get(ident)
        pt.entrar(("realce", "parpadeo", ident))
        if ident in marcos:
            b = marcos[ident]
            pt.rect(b["x0"] - 8, b["y0"] - 8, b["x1"] - b["x0"] + 16, b["y1"] - b["y0"] + 16, pt.pen("glow", 3.5), Z_EDIT + 0.5)
        elif ident in rutas:
            pt.poly([(float(x), float(y)) for x, y in rutas[ident]["pts"]], pt.pen("glow", 5), Z_EDIT + 0.5)
        elif ident in barras:
            bx, by, w, h = barra(barras[ident])
            pt.rect(bx - 7, by - 9, w + 14, h + 18, pt.pen("glow", 3.5), Z_EDIT + 0.5)
        elif ident in pos:
            x, y = pos[ident]
            if ident in trans_dict:
                r = geo_seleccion.rect_seleccion_transicion(
                    trans_dict[ident], x, y, _Pintor.ancho
                ).adjusted(-3, -3, 3, 3)
                pt.rect(r.x, r.y, r.w, r.h, pt.pen("glow", 3.5), Z_EDIT + 0.5)
            else:
                hx, hy = H + 9, H + 9
                pt.rect(x - hx, y - hy, 2 * hx, 2 * hy, pt.pen("glow", 3.5), Z_EDIT + 0.5)


def _colores_elementos(M, S):
    if not S:
        return {}
    activos = set(S.get("situation") or []) if not S.get("blocked") else set()
    activos.update(i for i, v in (S.get("macros") or {}).items() if v)
    roles = {i: "active" for i in activos}
    for t in M["transitions"]:
        ob = (S.get("transitions") or {}).get(t["id"], {})
        if ob.get("fireable") or ob.get("validated") and (ob.get("receptivity") or
                (S.get("truth") or {}).get(t.get("conditionRef")) is True):
            roles[t["id"]] = "active"
    roles.update({i: "history" for i in S.get("lastCleared") or []})
    tids = {t["id"] for t in M["transitions"]}
    for b in M.get("bars", []):
        vecinos = set(b["arriba"]) | set(b["abajo"])
        candidatos = vecinos & tids or vecinos
        colores = {roles.get(i) for i in candidatos}
        if "active" in colores or "history" in colores:
            roles[b["id"]] = "active" if "active" in colores else "history"
    for p in M.get("partials", []):
        if p.get("ownerStep") in activos or any(e.get("partial") == p["id"] and e["id"] in activos
                                               for e in M["steps"] + M.get("macros", [])):
            roles[p["id"]] = "active"
    return roles


def _color_enlace(M, roles, e):
    # El destino activo nunca alimenta hacia atrás un enlace entrante.
    if e["rol"] == "pre":
        return roles.get(e["tid"]) or roles.get(e["sid"], "text")
    if e["rol"] == "barra":
        b = next(b for b in M.get("bars", []) if b["id"] == e["tid"])
        return (roles.get(e["sid"]) if e["sid"] in b["arriba"] else roles.get(e["tid"])) or "text"
    return roles.get(e["tid"], "text")


def dibujar(scene: QGraphicsScene, M: dict[str, Any], S: dict[str, Any], sel: set[str] | None = None,
            marcados: set[str] | None = None, naranja: set[str] | None = None,
            uniones: list[dict[str, Any]] | None = None, ordenes: list[dict[str, Any]] | None = None,
            dependencias: bool = False) -> list[dict[str, Any]]:
    """M: estructura de la vista (Vista.model); S: estado observado (Vista.state()); sel y marcados, solo al editar:
    los elementos seleccionados y los que tienen un diagnóstico; naranja, los que parpadean tras un error (en la fase
    encendida del parpadeo). Devuelve dónde ha quedado cada acción ({id, etapa, rect, …}), para que el editor las
    encuentre con el ratón; en `uniones`, si se da, los trazos que unen cada etapa con sus acciones, y en `ordenes` el
    rectángulo de cada orden de forzado ({id, etapa, rect}: no son acciones, pero también se señalan con el ratón).
    `dependencias` (como en tools/dibujo.js) dibuja los trazos discontinuos que unen una macroetapa con su expansión y una
    encapsulante con sus recintos; por defecto no se dibujan. Mostrarlos u ocultarlos no cambia ninguna otra cosa."""
    from .escena import realizador
    from .escena.modelo_visual import construir
    mv = construir(M, S, sel, marcados, naranja, dependencias)
    scene.clear()
    realizador.todo(scene, mv)
    if uniones is not None:
        uniones.extend(mv.uniones)
    if ordenes is not None:
        ordenes.extend(mv.ordenes)
    return mv.cajas


def dibujar_directo(scene: QGraphicsScene, M: dict[str, Any], S: dict[str, Any], sel: set[str] | None = None,
            marcados: set[str] | None = None, naranja: set[str] | None = None,
            uniones: list[dict[str, Any]] | None = None, ordenes: list[dict[str, Any]] | None = None,
            dependencias: bool = False) -> list[dict[str, Any]]:
    """Lo mismo que `dibujar`, pintando ítem a ítem con `_Pintor` (sin pasar por el modelo visual): es el dibujo de referencia."""
    scene.clear()
    return _recorrer(_Pintor(scene), M, S, sel, marcados, naranja, uniones, ordenes, dependencias)


def _clave_fuentes_edicion() -> tuple[str, ...]:
    return (
        _fuente(15, False, False).key(),
        _fuente(13, False, False).key(),
        _fuente(16, False, False).key(),
        _fuente(14, False, False).key(),
        _fuente(18, True, False).key(),
    )


def _indexar_marcadas(marcadas: set[str]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for m in marcadas:
        partes = m.split(":", 2)
        if len(partes) >= 2:
            out.setdefault(partes[1], []).append(m)
    return out


def _recorrer(pt: Any, M: dict[str, Any], S: dict[str, Any], sel: set[str] | None, marcados: set[str] | None,
              naranja: set[str] | None, uniones: list[dict[str, Any]] | None, ordenes: list[dict[str, Any]] | None,
              dependencias: bool, *,
              comentarios: geo_comentarios.ComentariosSimulacion | None = None,
              pintura: PinturaSimulacion | None = None,
              pintura_edicion: PinturaEdicion | None = None) -> list[dict[str, Any]]:
    """El recorrido del dibujo, sobre un `_Pintor` (crea los ítems) o una `Grabadora` (anota descriptores): decide qué se dibuja
    y dónde; lo comparten los dos destinos."""
    cajas: list[dict[str, Any]] = []
    pe = pintura_edicion if (pintura_edicion is not None and not S and Memoria.activa) else None
    if pe is not None:
        pe.preparar(_clave_fuentes_edicion())
    tmp = _temporizadores(S)
    lecturas_acciones = _lecturas_acciones(M, S)
    capsulas, derechas, obstaculos = _capsulas_transiciones(M, S, tmp)
    extras = {ident: [c.rect for c in cs] for ident, cs in capsulas.items()}
    original = M
    if comentarios is None:
        M = geo_comentarios.distribuir(M, _Pintor.ancho, medida_comentario, extras, derechas)
    else:
        M = comentarios.distribuir(M, extras, derechas)
    if M["transitions"] is not original["transitions"] and capsulas:
        capsulas, derechas, obstaculos = _capsulas_transiciones(M, S, tmp)
    if pintura is not None:
        pintura.preparar(M, comentarios.revision)
    pt.notas(M, sel or set())
    pt.verdaderos = {k for k, v in S.get("truth", {}).items() if v is True}
    pertenencia = pintura.fijo("pertenencia", lambda: parciales_dibujo(M)) if pintura else parciales_dibujo(M)
    nombre = M.get("names", {}).get  # los ID internos nunca se muestran: etapas, parciales y macroetapas, por su nombre
    pos = pintura.fijo("posiciones", lambda: _posiciones_nodos(M)) if pintura else _posiciones_nodos(M)
    hay_elementos = pos or M["transitions"] or M.get("draftActions") or M.get("bars")
    if not hay_elementos and not any(c.get("vacio") for c in M.get("partials") or []):
        return cajas  # (un grafcet parcial recién soltado, con su marco vacío, es lo único que puede haber que dibujar)
    # Enlace ascendente: por la izquierda del parcial de la transición, no de todo el dibujo
    situation, virtual = set(S.get("situation") or []), set(S.get("virtual") or [])
    unstable, cleared = set(S.get("unstable") or []), set(S.get("lastCleared") or [])
    blk = S.get("blocked")
    reached = set(blk["reached"]) if blk else set()
    roles = _colores_elementos(M, S)
    marcos = _marcos(pt, M, pos, dependencias, roles, pintura=pintura)
    hay_comentarios = (
        any(t.get("comment") for t in M["transitions"])
        or geo_textos.hay_comentarios_anclados(M)
    )
    pos_com = {}
    if hay_comentarios:
        if comentarios is None:
            pos_com = geo_textos.posiciones_comentarios(
                M, _Pintor.ancho, medida_comentario, derechas, capsulas=obstaculos
            )
        else:
            pos_com = comentarios.resolver(M, derechas, obstaculos)
    marcadas = {i for i in (sel or set()) if i.startswith(("accion:", "parte:"))} | {f"parpadeo:{i}" for i in (naranja or ())}
    marcadas_por_aid = _indexar_marcadas(marcadas) if (pe is not None and marcadas) else {}
    rep_trans = pintura.fijo("repetidas", lambda: _transiciones_repetidas(M)) if pintura else (
        _transiciones_repetidas(M)
    )
    tallos = tallos_cubiertos_por_barra(M)
    for t in M["transitions"]:
        pt.elementos = (t["id"],)
        pt.parcial = t.get("partial") or "g"
        pt.entrar(("transicion", t["id"]))
        tid = t["id"]
        ob = (S.get("transitions") or {}).get(tid, {})
        caps = capsulas.get(tid, ())
        cubiertos = tallos.get(tid, ())
        rol, borrada, bloqueada = roles.get(tid), tid in cleared, bool(blk and blk.get("element") == tid)
        repetida = tid in rep_trans
        if pe is not None:
            pre_ids = t.get("preDib", t["pre"])
            post_ids = t.get("postDib", t["post"])
            if orientacion(t) == "abajo" and not t.get("simulPre") and not t.get("simulPost") and len(pre_ids) <= 1:
                pre_pts = (bool((pre_ids and pre_ids[0] in pos) or -1 in cubiertos),)
                post_pts = (any(p in pos for p in post_ids) or 1 in cubiertos,)
            else:
                pre_pts = (*[pos[p] for p in pre_ids if p in pos], -1 in cubiertos)
                post_pts = (*[pos[p] for p in post_ids if p in pos], 1 in cubiertos)
            if not pe.recuperar_transicion(pt, t, pre_pts, post_pts, repetida):
                _pintar_transicion(pt, t, pos, ob, caps, rol, borrada, bloqueada, repetida, cubiertos)
                pe.guardar_transicion(pt, t, pre_pts, post_pts, repetida)
        else:
            _pintar_transicion_sim(pt, t, pos, ob, caps, rol, borrada, bloqueada, repetida, cubiertos, pintura)
        if t.get("comment"):  # a la derecha de la receptividad (o de la transición, si no tiene)
            pt.entrar(("comentario", t["id"]))
            pt.comentario(*pos_com[t["id"]], t["comment"], Z_BAR)
    for b in M.get("bars", []):  # barras de simultaneidad (doble trazo) y de alternativa (trazo simple), con sus conectores
        pt.elementos = (b["id"],)
        pt.parcial = pertenencia[b["id"]]
        pt.entrar(("barra", b["id"]))
        bx, by, w, h = barra(b)
        trazo = pt.pen(roles.get(b["id"], "text"))
        tipo = "Simultaneidad" if b["kind"] == "Y" else "Alternativa"
        pt.line(bx, by, bx + w, by, trazo, Z_LINK + 0.5, tipo)
        if b["kind"] == "Y":
            pt.rect(bx, by+1, w, h-2, None, Z_LINK+0.25, "panel")
            pt.line(bx, by + h, bx + w, by + h, trazo, Z_LINK + 0.5, tipo)
    lista_enlaces = enlaces(M)
    for e in lista_enlaces:
        pt.elementos = tuple(i for i in (e.get("sid"), e.get("tid")) if i)
        pt.parcial = pertenencia.get(e.get("tid") or e.get("sid"))
        pt.entrar(("enlace", e["id"]))
        if pe is not None and pe.recuperar_enlace(pt, e, pt.parcial):
            continue
        color_enlace = _color_enlace(M, roles, e)
        if pintura and pintura.recuperar(pt, color_enlace):
            continue
        z_enlace = Z_LINK + (0.04 if color_enlace == "active" else 0.02 if color_enlace == "history" else 0.0)
        pt.poly([(float(x), float(y)) for x, y in e["pts"]], pt.pen(color_enlace), z_enlace)
        for flecha in e["arrows"]:
            pt.poly(flecha["pts"], None, Z_LINK + 0.1, fill=color_enlace)
        if pe is not None:
            pe.guardar_enlace(pt, e, pt.parcial)
        elif pintura:
            pintura.guardar(pt, color_enlace)
    borr_con_etapa = {d["etapa"] for d in M.get("draftActions", []) if d.get("etapa")}
    orden_acc = M.get("actionOrder") or {}
    sel_set = sel or ()
    for s in M["steps"]:
        pt.elementos = (s["id"],)
        pt.parcial = s.get("partial") or "g"
        pt.entrar(("etapa", s["id"]))
        x, y = pos[s["id"]]
        sid = s["id"]
        if pe is not None:
            nom_parcial = nombre(s["partial"], s["partial"]) if s.get("partial") else None
            if not pe.recuperar_etapa(pt, s, nom_parcial):
                _pintar_etapa(pt, s, x, y, nombre, (False, False, False, False, False))
                pe.guardar_etapa(pt, s, nom_parcial)
        else:
            stale, act = bool(blk) and sid in situation, not blk and sid in situation
            cand = bool(blk) and sid in reached and not stale
            vir = sid in virtual and not act
            uns = not vir and not act and not stale and not cand and sid in unstable
            estado = (stale, act, cand, vir, uns)
            if not pintura or not pintura.recuperar(pt, estado):
                _pintar_etapa(pt, s, x, y, nombre, estado)
                if pintura:
                    pintura.guardar(pt, estado)
        acciones = s["actions"] if (sid not in borr_con_etapa and sid not in orden_acc) else acciones_etapa(M, s)
        resaltar_acc = f"enlaceacc:{sid}" in sel_set
        disposicion = s.get("actionLayout", "fila")
        if pe is not None and acciones:
            marcadas_e = (
                tuple(sorted(m for a in acciones for m in marcadas_por_aid.get(a["id"], ())))
                if marcadas_por_aid
                else ()
            )
            if not pe.recuperar_acciones(
                pt, s, acciones, x, y, pt.parcial, disposicion, resaltar_acc, marcadas_e, cajas, uniones, ordenes
            ):
                ord_ini = len(pt._orden)
                c_ini = len(cajas)
                u_ini = len(uniones) if uniones is not None else 0
                o_ini = len(ordenes) if ordenes is not None else 0
                _acciones(
                    pt, x, y, acciones, S, tmp, cajas, sid, marcadas, disposicion,
                    uniones=uniones, resaltar=resaltar_acc, ordenes=ordenes, pintura=pintura,
                    lecturas=lecturas_acciones,
                )
                pe.guardar_acciones(
                    pt, s, acciones, x, y, pt.parcial, disposicion, resaltar_acc, marcadas_e, ord_ini,
                    cajas[c_ini:],
                    uniones[u_ini:] if uniones is not None else [],
                    ordenes[o_ini:] if ordenes is not None else [],
                    con_uniones=uniones is not None,
                    con_ordenes=ordenes is not None,
                )
        elif acciones:
            _acciones(pt, x, y, acciones, S, tmp, cajas, sid, marcadas, disposicion,
                      uniones=uniones, resaltar=resaltar_acc, ordenes=ordenes, pintura=pintura,
                      lecturas=lecturas_acciones)
        if s.get("comment"):  # a la derecha de la etapa, o de su última acción si las tiene
            pt.entrar(("comentario", s["id"]))
            pt.comentario(*pos_com[s["id"]], s["comment"], Z_STEP)
    for aid, (sid, texto) in M.get("actionComments", {}).items():
        if aid in pos_com:
            pt.elementos = (aid,)
            pt.parcial = pertenencia.get(sid) or "g"
            pt.entrar(("comentario", aid))
            pt.comentario(*pos_com[aid], texto, Z_STEP)
    if pe is not None:
        pe.podar(
            {t["id"] for t in M["transitions"]},
            {e["id"] for e in lista_enlaces},
            {s["id"] for s in M["steps"]},
        )
    for m in M.get("macros", []):  # macroetapa: divisiones horizontales superior e inferior
        pt.elementos = (m["id"],)
        pt.parcial = m.get("partial") or "g"
        pt.entrar(("macro", m["id"]))
        x, y = pos[m["id"]]
        act = bool((S.get("macros") or {}).get(m["id"]))
        tip = (f"Macroetapa {nombre(m['id'], m['id'])} (expansión {nombre(m['expansion'], m['expansion'])}): "
               + ("activa (alguna etapa de su expansión)" if act else "inactiva"))
        pt.rect(x - H, y - H, 2 * H, 2 * H, pt.pen("active", 2.4) if act else pt.pen("text"), Z_STEP,
                "active_soft" if act else "panel", tip)
        pt.line(x - H, y - H + MARK, x + H, y - H + MARK, pt.pen("active" if act else "text"), Z_STEP + 0.01, tip)
        pt.line(x - H, y + H - MARK, x + H, y + H - MARK, pt.pen("active" if act else "text"), Z_STEP + 0.01, tip)
        pt.text(x, y + 5, pt.seg(nombre(m["id"], m["id"])), 16, "active" if act else "text", Z_STEP, "middle", tip)
    for g, miembros in grupos_sueltos(M).items():
        pt.parcial = miembros[0].get("partial") or "g"
        _acciones(pt, miembros[0]["x"] + SX, miembros[0]["y"], miembros, S, tmp, cajas, "", marcadas,
                  (M.get("actionLayouts") or {}).get(g, "fila"), suelto=True, grupo=g, uniones=uniones,
                  pintura=pintura)
    pt.parcial = None
    if sel or marcados or naranja or M.get("drafts"):
        _realces(pt, M, set(sel or ()), set(marcados or ()), set(naranja or ()), marcos)
    return cajas




def _posiciones_nodos(M):
    return {n["id"]: (n["x"] + SX, n["y"]) for k in ("steps", "macros") for n in M.get(k, [])}


def _transiciones_repetidas(M):
    gt: dict[tuple[str, str], list[str]] = {}
    for t_ in M["transitions"]:
        lbl = t_.get("label", "")
        if lbl:
            gt.setdefault((t_.get("partial") or "g", label_key(lbl)), []).append(t_["id"])
    return {i for g in gt.values() if len(g) > 1 for i in g}


def _pintar_transicion_sim(pt, t, pos, ob, capsulas, rol, borrada, bloqueada, repetida, cubiertos, pintura):
    if pintura:
        refs = pintura.fijo(("verdad", t["id"]), lambda: referencias(t.get("cond")))
        observado = tuple(bool(ob.get(k)) for k in ("validated", "receptivity", "forced", "fireable"))
        firma = (observado, tuple(capsulas), rol, borrada, bloqueada, frozenset(cubiertos), pt.verdaderos & refs)
        if pintura.recuperar(pt, firma):
            return
    _pintar_transicion(pt, t, pos, ob, capsulas, rol, borrada, bloqueada, repetida, cubiertos)
    if pintura:
        pintura.guardar(pt, firma)


def _pintar_transicion(pt, t, pos, ob, capsulas, rol, borrada, bloqueada, repetida, cubiertos):
    tx, ty = t["x"] + SX, t["y"]
    trazo = pt.pen(rol or "text")
    pre = [pos[p] for p in t.get("preDib", t["pre"]) if p in pos]
    post = [pos[p] for p in t.get("postDib", t["post"]) if p in pos]
    giro = orientacion(t)
    if giro != "abajo":
        _trazos_girada(pt, t, tx, ty, pre, post, trazo)
    if giro == "abajo" and (len(pre) > 1 or t.get("simulPre")):
        xs, yy = [p[0] for p in pre] + [tx], ty - simul_d(t, tx, ty, pre, -1)
        pt.line(min(xs) - 8, yy, max(xs) + 8, yy, trazo, Z_LINK)
        pt.rect(min(xs)-8, yy-BARRA_GROSOR+1, max(xs)-min(xs)+16, BARRA_GROSOR-2, None, Z_LINK+0.1, "panel")
        pt.line(min(xs) - 8, yy - BARRA_GROSOR, max(xs) + 8, yy - BARRA_GROSOR, trazo, Z_LINK)
        pt.line(tx, yy, tx, ty, trazo, Z_LINK)
    if giro == "abajo" and t.get("simulPost"):
        xs, yy = [p[0] for p in post] + [tx], ty + simul_d(t, tx, ty, post, 1)
        pt.line(tx, ty, tx, yy, trazo, Z_LINK)
        pt.line(min(xs) - 8, yy, max(xs) + 8, yy, trazo, Z_LINK)
        pt.rect(min(xs)-8, yy+1, max(xs)-min(xs)+16, BARRA_GROSOR-2, None, Z_LINK+0.1, "panel")
        pt.line(min(xs) - 8, yy + BARRA_GROSOR, max(xs) + 8, yy + BARRA_GROSOR, trazo, Z_LINK)
    if giro == "abajo" and not pre and -1 not in cubiertos:
        pt.line(tx, ty - TALLO_T, tx, ty, trazo, Z_LINK)  # transición fuente: su tramo recto es parte de ella
    if giro == "abajo" and not post and 1 not in cubiertos:
        pt.line(tx, ty, tx, ty + TALLO_T, trazo, Z_LINK)  # transición sumidero
    color, width = "text", 2.4
    if ob.get("fireable"):
        color = "active"
    if rol == "active":
        color = "active"
    if borrada:
        color, width = "history", 3
    if bloqueada:
        color, width = "err", 3
    if repetida and color == "text":
        color = "glow"
    tip = (f"Transición {t.get('label', t['id'])}: validada {'sí' if ob.get('validated') else 'no'}, receptividad "
           f"{'verdadera' if ob.get('receptivity') else 'falsa'}"
           + ("; su parcial está forzado y no evoluciona" if ob.get("forced") else ""))
    if repetida:
        r_rep = geo_seleccion.rect_seleccion_transicion(t, tx, ty, _Pintor.ancho)
        pt.rect(r_rep.x, r_rep.y, r_rep.w, r_rep.h, pt.pen("glow", 2.0, (5, 3)), Z_EDIT, tip=tip)
    x0, yb = _origen_receptividad(t, tx, ty)
    if giro in EVOLUCION_HORIZONTAL:  # trazo vertical, designación debajo y receptividad encima
        pt.line(tx, ty - TB, tx, ty + TB, pt.pen(color, width), Z_BAR, tip)
        if t.get("showLabel", True):
            pt.text(tx, ty + TB + 19, pt.seg(f"({t.get('label', t['id'])})"), 13, color, Z_BAR, "middle", tip)
    else:
        pt.line(tx - TB, ty, tx + TB, ty, pt.pen(color, width), Z_BAR, tip)
        if t.get("showLabel", True):
            pt.text(tx - TB - 6, ty + 5, pt.seg(f"({t.get('label', t['id'])})"), 13, color, Z_BAR, "end", tip)
    pt.text(x0, yb, t.get("cond"), 14, "text", Z_BAR, tip=tip)
    _pintar_capsulas(pt, capsulas, Z_BAR, tip)


def _pintar_etapa(pt, s, x, y, nombre, estado):
    stale, act, cand, vir, uns = estado
    sid = s["id"]
    kind = {"enclosing": " (encapsulante)", "entry": " (entrada de la expansión)",
            "exit": " (salida de la expansión)"}.get(s["kind"], "")
    partial = f" · parcial {nombre(s['partial'], s['partial'])}" if s.get("partial") else ""
    tip = (f"Etapa {s.get('label', sid)}{' (inicial)' if s['initial'] else ''}{kind}{partial}"
           f"{' · enlace de activación' if s.get('activation') else ''}: "
           + ("último estado estable conservado" if stale else "alcanzada antes del punto en cuestión, sin confirmar"
              if cand else "activa" if act else "inestable (en recorrido)" if vir
              else "fue inestable en el último instante" if uns else "inactiva"))
    outer = pt.pen("text")
    if act:
        outer = pt.pen("active", 2.4)
    if vir or uns:
        outer = pt.pen("virt", 2, (5, 4))
    if stale:
        outer = pt.pen("muted", 2, (2, 3))
    if cand:
        outer = pt.pen("glow", 2.2, (6, 4))
    pt.rect(x - H, y - H, 2 * H, 2 * H, outer, Z_STEP, "active_soft" if act else "panel", tip)
    if s["initial"]:
        pt.rect(x - H + 4, y - H + 4, 2 * H - 8, 2 * H - 8,
                pt.pen("active" if act else "text"), Z_STEP + 0.01, None, tip)
    if s["kind"] == "enclosing":  # encapsulante: esquinas cortadas; si es inicial, las del cuadrado interior
        h = H - 4 if s["initial"] else H
        c = round(0.22 * 2 * h)
        x0, x1, y0, y1 = x - h, x + h, y - h, y + h
        for a, b in (((x0 + c, y0), (x0, y0 + c)), ((x1 - c, y0), (x1, y0 + c)),
                     ((x0, y1 - c), (x0 + c, y1)), ((x1, y1 - c), (x1 - c, y1))):
            pt.line(*a, *b, pt.pen("active" if act else "text"), Z_STEP + 0.01, tip)
    pt.text(x, y + 3, pt.seg(s.get("label", sid)), 16, "active" if act else "text", Z_STEP, "middle", tip)
    if s.get("activation"):
        pt.text(x - H - 5, y + 5, pt.seg("*"), 18, "active" if act else "text", Z_STEP, "end", tip, bold=True)
    if act:
        pt.circle(x, y + 12, 3.5, "active", Z_STEP + 0.05, tip)
    for flag, label, color in ((vir, "inestable", "virt"), (uns, "fue inestable", "virt"),
                               (stale, "último estable", "muted"), (cand, "alcanzada, sin confirmar", "glow")):
        if flag:
            pt.text(x, y + H + 13, pt.seg(label), 10, color, Z_STEP, "middle", tip)


def cajas_parciales(M: dict[str, Any], pos: dict[str, tuple[float, float]] | None = None) -> dict[str, dict[str, float]]:
    return geo_marcos.cajas_parciales(M, pos, medir=_Pintor.ancho, medir_comentario=medida_comentario)


def _marcos(pt: _Pintor, M: dict[str, Any], pos: dict[str, tuple[float, float]], dependencias: bool = False,
            roles: dict[str, str] | None = None, *,
            pintura: PinturaSimulacion | None = None) -> dict[str, dict[str, float]]:
    """Parciales según las figuras de la norma: recinto (marco continuo, con el nombre de la encapsulante arriba y el del
    recinto abajo, a caballo del trazo, sobre un fondo del color del lienzo), parcial (marco redondeado con su nombre; un hijo
    dentro de su padre) y expansión (trazos discontinuos de la macroetapa a su entrada y a su salida, sin marco). Esos trazos
    discontinuos son las dependencias: solo se dibujan con `dependencias`, y con ellas también los dos que unen una
    encapsulante con las esquinas del lado del marco de cada uno de sus recintos que mira hacia ella (`_dependencias_recinto`)."""
    parts = M.get("partials") or []
    roles = roles or {}
    cajas = pintura.fijo("marcos", lambda: cajas_parciales(M)) if pintura else cajas_parciales(M)

    for p in parts:
        pt.parcial = p["id"]
        pt.entrar(("marco", p["id"]))
        if p["kind"] == "expansion":
            m = next((x for x in M.get("macros", []) if x["id"] == p.get("macro")), None)
            if not dependencias or not m or m["entry"] not in pos or m["exit"] not in pos:
                continue
            (mx, my), (ex, ey), (sx, sy) = pos[m["id"]], pos[m["entry"]], pos[m["exit"]]
            dash = pt.pen(roles.get(m["id"], "muted"), 1.2, (5, 4))
            for n, destino in enumerate(((ex, ey), (sx, sy))):
                desde, hasta = _dependencia_cajas((mx, my), destino, n == 0, (ex + sx) / 2 - mx)
                pt.line(*desde, *hasta, dash, Z_FRAME)
            continue
        b = cajas.get(p["id"])
        if not b:
            continue
        if p["kind"] == "enclosure":
            if dependencias and p.get("ownerStep") in pos:
                ox, oy = pos[p["ownerStep"]]
                dueno = next((s for s in M["steps"] if s["id"] == p["ownerStep"]), None)
                for (x1, y1), (x2, y2) in _dependencias_recinto(b, ox, oy, bool(dueno and dueno["initial"])):
                    pt.line(x1, y1, x2, y2, pt.pen(roles.get(p["id"], "muted"), 1.2, (5, 4)), Z_FRAME)
            pt.rect(b["x0"], b["y0"], b["x1"] - b["x0"], b["y1"] - b["y0"], pt.pen(roles.get(p["id"], "text")), Z_FRAME)
            # el nombre de la encapsulante, a la izquierda a caballo del trazo de arriba, y el del recinto, a la izquierda del de abajo,
            # con un fondo del color del lienzo que corta el trazo y deja leerlos; igual en tools/dibujo.js
            pt.text(b["x0"] + 30, b["y0"] + 5, pt.seg(M.get("names", {}).get(p["ownerStep"], p["ownerStep"])), 14,
                    roles.get(p["id"], "text"), Z_FRAME, "start", halo=True)
            pt.text(b["x0"] + 30, b["y1"] + 5, pt.seg(p["label"]), 14, roles.get(p["id"], "text"), Z_FRAME, halo=True)
        else:
            pt.rect(b["x0"], b["y0"], b["x1"] - b["x0"], b["y1"] - b["y0"], pt.pen(roles.get(p["id"], "muted"), 1.2), Z_FRAME, radius=16)
            pt.text(b["x0"] + 30, b["y1"] + 5, pt.seg(p["label"]), 14, roles.get(p["id"], "text"), Z_FRAME, halo=True)
    return cajas


def _ancho_accion(a: dict[str, Any]) -> float:
    return ancho_accion(a, _Pintor.ancho)


def _geometria_acciones(x: float, y: float, actions: list[dict[str, Any]], disposicion: str, suelto: bool = False):
    return geometria_acciones(x, y, actions, disposicion, suelto, medir=_Pintor.ancho)


def _acciones(pt: _Pintor, x: float, y: float, actions: list[dict[str, Any]], S: dict[str, Any],
              tmp: dict[str, list[dict[str, Any]]], cajas: list[dict[str, Any]] | None = None, etapa: str = "",
              marcadas: set[str] = frozenset(), disposicion: str = "fila", suelto: bool = False,
              grupo: str = "", uniones: list[dict[str, Any]] | None = None, resaltar: bool = False,
              ordenes: list[dict[str, Any]] | None = None, *, pintura: PinturaSimulacion | None = None,
              lecturas: dict[str, str] | None = None) -> None:
    """Las acciones de una etapa (a la derecha de ella, del alto de la etapa) o de un grupo suelto (desde (x, y)), con la
    colocación dada (ver `_geometria_acciones`). Anota en `cajas` el rectángulo de cada una y en `uniones` los trazos de
    la etapa a sus acciones (para seleccionarlos); las de `marcadas` («accion:ID», al editar) se resaltan y, con
    `resaltar`, el enlace de la etapa a sus acciones."""
    if not actions:
        return
    anteriores = pt.elementos
    pt.elementos = tuple(a["id"] for a in actions) + ((etapa,) if etapa else ())
    pt.entrar(("acciones", etapa or f"grupo:{grupo}"))
    if pintura:
        colocadas, union = pintura.fijo(("trazos_accion", etapa, grupo),
                                        lambda: _geometria_acciones(x, y, actions, disposicion, suelto))
    else:
        colocadas, union = _geometria_acciones(x, y, actions, disposicion, suelto)
    linea = pt.pen("active" if etapa in (S.get("situation") or []) and not S.get("blocked") else "text")
    for tramo in union:
        pt.poly([(float(a), float(b)) for a, b in tramo], linea, Z_STEP)
    if uniones is not None:
        ident = f"enlacegrupo:{grupo}" if suelto else f"enlaceacc:{etapa}"
        uniones.append({"id": ident, "trazos": union})
    if resaltar:
        for tramo in union:
            pt.poly([(float(a), float(b)) for a, b in tramo], pt.pen("accent", 4), Z_EDIT)
    cabeza = actions[0].get("id", "")
    for a, ax, cy, w in colocadas:
        pt.elementos = (a["id"],)
        pt.entrar(("accion", a["id"]))
        _caja_accion(pt, ax, cy, a, S, tmp, cajas, etapa, marcadas, suelta=suelto, ancho=w, grupo=grupo, cabeza=cabeza,
                     ordenes=ordenes, pintura=pintura, lecturas=lecturas)
    pt.elementos = anteriores


def _caja_accion(pt: _Pintor, ax: float, y: float, a: dict[str, Any], S: dict[str, Any],
                 tmp: dict[str, list[dict[str, Any]]], cajas: list[dict[str, Any]] | None, etapa: str,
                 marcadas: set[str], suelta: bool = False, ancho: float = 0, grupo: str = "", cabeza: str = "",
                 ordenes: list[dict[str, Any]] | None = None, *, pintura: PinturaSimulacion | None = None,
                 lecturas: dict[str, str] | None = None) -> float:
    """Una acción con su caja (a la derecha de `ax`, centrada en `y`) y sus marcas: condición, flecha al activar o al
    desactivar, banderita de evento. Una acción suelta o sin completar se dibuja como cualquier otra, con «?» en lo que
    falta. `ancho` es el mínimo (las cajas de una columna miden lo mismo). Devuelve su ancho."""
    top = y - H
    force = a["kind"] == "force"
    borrador = bool(a.get("borrador"))
    if a["kind"] == "continuous":
        on = bool(((S.get("outputs") or {}).get(a.get("target")) or {}).get("value")) and not borrador
    else:
        on = force and any(f["order"] == a["id"] for f in S.get("forces") or [])
    if "activeActions" in S:
        on = a["id"] in S["activeActions"] and not borrador
    variables = variables_accion(a, lecturas)
    target = a.get("target")
    valor_bool = None
    if a["kind"] == "stored" and isinstance(S.get("values", {}).get(target), bool):
        valor_bool = (S.get("variableReadouts") or {}).get(target)
    if pintura:
        w, marca = pintura.fijo(("caja", a["id"]), lambda: _medidas_caja(ax, y, a, ancho))
    else:
        w, marca = _medidas_caja(ax, y, a, ancho)
    if cajas is not None and (not force or borrador):  # (una orden sin completar se mueve y se une como una acción suelta)
        cajas.append({"id": a["id"], "etapa": etapa, "rect": (ax, top, w, 2 * H), "borrador": borrador, "suelta": suelta,
                      "grupo": grupo, "cabeza": cabeza or a["id"], "forzado": force, "marca": marca})
    if ordenes is not None and force and not borrador:  # una orden de forzado no es una acción, pero se selecciona y tiene su menú
        ordenes.append({"id": a["id"], "etapa": etapa, "rect": (ax, top, w, 2 * H)})
    if pintura:
        firma = _firma_accion(pintura, pt, a, on, (tuple(variables), valor_bool), tmp, marcadas)
        if pintura.recuperar(pt, firma):
            return w
    _pintar_accion(pt, ax, y, a, w, marca, on, tmp, marcadas, force, borrador)
    _pintar_capsulas_accion(pt, ax, y, a, w, variables)
    if valor_bool is not None:
        nombre = a["text"][0]["t"].split(":=", 1)[0].rstrip()
        centro = ax + 12 + pt.ancho(pt.seg(nombre), 15) / 2
        pt.text(centro, y - 10, pt.seg(valor_bool), 10, "readout", Z_STEP, anchor="middle", mono=True)
    if pintura:
        pintura.guardar(pt, firma)
    return w


def _medidas_caja(ax, y, accion, ancho):
    w = max(ancho, _ancho_accion(accion))
    rect = rect_marca_accion(ax, y, accion, _Pintor.ancho)
    return w, tuple(rect) if rect is not None else None


def _firma_accion(pintura, pt, a, on, variables, tmp, marcadas):
    refs = pintura.fijo(("verdad_accion", a["id"]), lambda: referencias(a["text"], a.get("cond"), a.get("event")))
    tiempos = tuple((t["shown"], t.get("token"), t.get("nth", 0), bool(t.get("off")))
                    for t in tmp.get(a.get("condRef") or "", ()))
    return on, variables, pt.verdaderos & refs, tiempos, marcadas


def _pintar_accion(pt, ax, y, a, w, marca, on, tmp, marcadas, force, borrador):
    top, bottom = y - H, y + H
    pt.text(ax + 12, y + 5, a["text"], 15, "active" if on else "text", Z_STEP)
    outer = pt.pen("active", 2.6) if on else pt.pen("text")
    tip = None
    if borrador:
        tip = "Orden de forzado sin completar: no se simula" if force else "Acción sin completar: no se simula"
    pt.rect(ax, top, w, 2 * H, outer, Z_STEP + (0.005 if on else -0.02), "active_soft" if on else "panel", tip)
    if f"accion:{a.get('id')}" in marcadas:
        r_sel = rect_seleccion_accion(ax, y, w, a, _Pintor.ancho)
        pt.rect(r_sel.x, r_sel.y, r_sel.w, r_sel.h, pt.pen("accent", 1.6, (5, 3)), Z_EDIT)
    for parte in ("condicion", "evento"):  # la parte que se edita ahora en Propiedades (la ventana de la condición o del evento, o su zona del panel)
        if marca is not None and f"parte:{a.get('id')}:{parte}" in marcadas:
            pt.rect(marca[0] - 2, marca[1] - 2, marca[2] + 4, marca[3] + 4, None, Z_STEP - 0.01, "accent_soft", radius=3)  # (el fondo, tras el texto)
            pt.rect(marca[0] - 2, marca[1] - 2, marca[2] + 4, marca[3] + 4, pt.pen("accent", 2.2), Z_EDIT, radius=3)
    if f"parte:{a.get('id')}:accion" in marcadas:
        pt.rect(ax - 4, top - 4, w + 8, 2 * H + 8, pt.pen("accent", 3.2), Z_EDIT, radius=2)
    if f"parpadeo:{a.get('id')}" in marcadas:  # parpadeo naranja de un error
        pt.rect(ax - 4, top - 4, w + 8, 2 * H + 8, pt.pen("glow", 3.5), Z_EDIT + 0.5)
    if force:  # orden de forzado: rectángulo doble
        pt.rect(ax + 3, top + 3, w - 6, 2 * H - 6, pt.pen("active" if on else "text", 1.2), Z_STEP + (0.006 if on else -0.01))
    mx = ax + 12
    y_base = linea_base_calificador(y)
    mark = pt.pen("active" if on else "text")
    if a["kind"] == "continuous" and a.get("cond"):  # acción condicionada: trazo y condición
        pt.line(mx, top, mx, top - ALTO_TALLO_COND, mark, Z_STEP)
        pt.text(mx + 5, y_base, a["cond"], 13, "text", Z_STEP)
        _estado_temporal(pt, mx + 5, y_base, a["cond"], 13, a.get("condRef"), tmp, Z_STEP)
    elif a.get("trigger") == "activation":  # memorizada al activar: flecha hacia arriba
        pt.line(mx, top, mx, top - 11, mark, Z_STEP)
        pt.poly([(mx - 5, top - 10), (mx, top - 19), (mx + 5, top - 10)], None, Z_STEP, fill="active" if on else "text")
    elif a.get("trigger") == "deactivation":  # memorizada al desactivar: flecha hacia abajo
        pt.line(mx, bottom, mx, bottom + 11, mark, Z_STEP)
        pt.poly([(mx - 5, bottom + 10), (mx, bottom + 19), (mx + 5, bottom + 10)], None, Z_STEP, fill="active" if on else "text")
    elif a.get("trigger") == "event":  # memorizada por evento: banderita y evento
        (m1, m2), bandera = geometria_bandera_evento(ax, y)
        pt.line(*m1, *m2, mark, Z_STEP)
        pt.poly(bandera, None, Z_STEP, fill="active" if on else "text")
        pt.text(mx + 5, y_base, a.get("event"), 13, "text", Z_STEP)
        _estado_temporal(pt, mx + 5, y_base, a.get("event"), 13, a.get("condRef"), tmp, Z_STEP)


# Los cinco tipos de acción del menú «Tipo de acción» (botón derecho) y de la ficha «Acción» de la paleta (la continua): nombre y la
# acción de ejemplo que se dibuja
FICHAS_ACCION = (("continua", "Continua"), ("condicionada", "Condicionada"), ("activacion", "Al activar"),
                 ("desactivacion", "Al desactivar"), ("evento", "Por evento"))


def _accion_ficha(tipo: str) -> dict[str, Any]:
    if tipo == "forzado":  # la orden de forzado (rectángulo doble) del menú «Tipo de acción»; no es ficha de la paleta
        return {"id": "ficha", "kind": "force", "text": [{"t": "G{ }"}]}
    q = [{"t": "Q"}]
    if tipo in ("continua", "condicionada"):
        return {"id": "ficha", "kind": "continuous", "text": q, "cond": [{"t": "c"}] if tipo == "condicionada" else None}
    asigna = [{"t": "Q := 1"}]
    return {"id": "ficha", "kind": "stored", "text": asigna,
            "trigger": {"activacion": "activation", "desactivacion": "deactivation", "evento": "event"}[tipo],
            "event": [{"t": "↑a"}] if tipo == "evento" else None}


def _escena_ficha(tipo: str) -> QGraphicsScene:
    sc = QGraphicsScene()
    _caja_accion(_Pintor(sc), 0, 0, _accion_ficha(tipo), {}, {}, None, "", frozenset())
    return sc


def ficha_accion(tipo: str, escala: float = 1.0, dpr: float = 1.0, opacidad: float = 1.0,
                 comun: bool = False) -> tuple[QPixmap, QPoint]:
    """Una acción de ese tipo dibujada con la misma función que el diagrama (`_caja_accion`), a la escala dada, y el punto
    de la imagen que va bajo el puntero al arrastrarla (el centro de su lado izquierdo, que es donde se coloca). Con
    `comun`, el lienzo es el mismo para los cinco tipos (la caja queda en el mismo sitio en todos: así se alinean los
    iconos de una lista)."""
    sc = _escena_ficha(tipo)
    r = sc.itemsBoundingRect()
    if comun:
        for t, _ in (*FICHAS_ACCION, ("forzado", "")):
            r = r.united(_escena_ficha(t).itemsBoundingRect())
    r = r.adjusted(-4, -4, 4, 4)
    pm = QPixmap(max(1, round(r.width() * escala * dpr)), max(1, round(r.height() * escala * dpr)))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
    p.setOpacity(opacidad)
    sc.render(p, QRectF(0, 0, r.width() * escala, r.height() * escala), r)
    p.end()
    return pm, QPoint(round(-r.left() * escala), round(-r.top() * escala))


def icono_accion(tipo: str, ancho: int = 84, alto: int = 64) -> QIcon:
    """El icono de una ficha de acción (el mismo lienzo para todas), ajustado a ese tamaño."""
    pm, _ = ficha_accion(tipo, 1.0, 2.0, comun=True)
    return QIcon(pm.scaled(ancho * 2, alto * 2, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))


class _ControlZoomPrioritario(PorcentajeZoom):
    """Reduce la barra ocultando «Centrar selección» y conserva el porcentaje."""

    def mostrar(self, visible: bool) -> None:
        d = self.diagrama
        if self.ayudas is None:
            self.ayudas = (d.b_menos.toolTip(), d.b_mas.toolTip())
        cambio = self.visible != visible or d.l_zoom.isHidden()
        self.visible = visible
        d.l_zoom.setVisible(True)
        if d.barra_integrada:
            if d.b_seleccion.isHidden() == visible:
                d.b_seleccion.setVisible(self.visible)
                cambio = True
            if cambio:
                d.barra.layout().invalidate()
                d.barra.adjustSize()
        elif cambio:
            d._colocar()
        self.actualizar_ayudas()

    def actualizar_ayudas(self, *_: Any) -> None:
        if self.ayudas is None:
            return
        d = self.diagrama
        sufijo = f" · zoom {d.l_zoom.text()}" if d.l_zoom.isHidden() else ""
        for boton, ayuda in zip((d.b_menos, d.b_mas), self.ayudas):
            boton.setToolTip(ayuda + sufijo)


ZOOM_MIN, ZOOM_MAX, ZOOM_PASO = 0.1, 8.0, 1.15
PASO_RUEDA = 60   # px que desplaza un giro de rueda (120 unidades de `angleDelta`) cuando no hace zoom


def modo_rueda(event: Any) -> str:
    """Qué hace un evento de rueda: «zoom» o «desplaza». Solo Ctrl + rueda hace zoom (también el pellizco de un panel táctil de
    Windows, que llega así); la rueda sola desplaza en vertical, Mayús + rueda en horizontal y el gesto de dos dedos de un panel
    táctil, en los dos ejes."""
    return "zoom" if event.modifiers() & Qt.KeyboardModifier.ControlModifier else "desplaza"


def factor_zoom_rueda(event: Any) -> float:
    """El factor de zoom de un giro de rueda. Con Ctrl (o el pellizco de un panel táctil de Windows): `ZOOM_PASO` por cada 120
    unidades de `angleDelta`, así que los giros finos acercan o alejan en proporción. 1 si no hay giro."""
    ang = event.angleDelta()
    d = ang.y() or ang.x()
    if not d:
        return 1.0
    if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
        return ZOOM_PASO ** (max(-720, min(720, d)) / 120)
    return ZOOM_PASO if d > 0 else 1 / ZOOM_PASO


def desplazamiento_rueda(event: Any) -> tuple[int, int]:
    """Lo que hay que mover el contenido (px; positivo = a la derecha, abajo) con una rueda sin Ctrl o con el gesto de dos dedos
    de un panel táctil: `pixelDelta` si lo da el sistema; si no, `angleDelta` a `PASO_RUEDA` px por giro de rueda, con Mayús para
    desplazar en horizontal. Un panel táctil puede mover en los dos ejes a la vez. Las barras de desplazamiento restan esto."""
    pix = event.pixelDelta()
    if not pix.isNull():
        return pix.x(), pix.y()
    ang = event.angleDelta()
    dx, dy = ang.x() * PASO_RUEDA / 120, ang.y() * PASO_RUEDA / 120
    if event.modifiers() & Qt.KeyboardModifier.ShiftModifier and not dx:
        dx, dy = dy, 0
    return round(dx), round(dy)
ZOOM_AJUSTE_MAX = 1.6   # lo más que se amplía al encajar algo (centrar todo, encuadrar): un dibujo pequeño no se agranda sin límite
MARGEN_AJUSTE = 24   # px libres alrededor del dibujo al centrarlo todo
CLAVE_DEPENDENCIAS = "dibujo/mostrar_dependencias"  # dónde recuerda QSettings si se muestran las dependencias
VISIBLE_MIN = 80     # px del dibujo que, como mínimo, siguen a la vista al desplazarse o alejar (nunca se pierde del todo)
ESTILO_FLECHA = (f"QToolButton {{ background: rgba(255,255,255,235); border: 1px solid {estilo.BORDE_CONTROL}; border-radius: {estilo.R_S}px; "
                 f"color: {estilo.TINTA}; font-size: 13px }} QToolButton:hover {{ background: {estilo.ACENTO_SUAVE} }}")


class _BarraZoom(QFrame):
    """El recuadro de los controles del zoom: se vuelve a medir cuando cambian la hoja de estilo, la letra o el contenido
    (si no, quedaba tan estrecho como con la letra por defecto y los botones mostraban «Cent…todo»).
    Integrado en la cabecera de la ventana **no cuenta para su ancho mínimo** (`integrada`): la ventana decide si caben sus palabras, y si
    ni los iconos caben vuelve a flotar sobre el dibujo; nunca impide que la ventana baje a media pantalla."""
    integrada = False

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        tam = super().minimumSizeHint()
        return QSize(0, tam.height()) if self.integrada else tam

    def event(self, e: QEvent) -> bool:  # noqa: N802
        resultado = super().event(e)
        if e.type() in (QEvent.Type.LayoutRequest, QEvent.Type.StyleChange, QEvent.Type.FontChange, QEvent.Type.Polish):
            vista = self.parentWidget()
            if vista is not None and getattr(vista, "_colocando_barra", False):
                return resultado
            tam = self.layout().totalSizeHint() if self.layout() is not None else self.sizeHint()
            if tam.isValid() and tam != self.size():
                self.resize(tam)
                if vista is not None and hasattr(vista, "_colocar"):
                    vista._colocar()
        return resultado


MARCADORES_SELECTOR = ("Elige la variable…", "Elige variable…", "Variable…", "…")  # el marcador del desplegable sin variable: el primero que cabe
# Sangría del texto y zona de la flecha del desplegable sobre la acción.
SELECTOR_PAD_IZQ, SELECTOR_FLECHA = estilo.E2, 18


class SelectorAccion(ComboMenu):
    """El desplegable que sale sobre una acción del dibujo (doble clic en una continua). Se cierra solo al elegir, con Esc, con un clic fuera o al
    perder el foco; `cerrado` avisa de ello para quitarlo. Su lista es el menú común de variable (`menu_variable`): Salidas y Memorias, con la
    barra de origen y, con más de 12, filtro."""
    cerrado = Signal()

    def __init__(self, parent=None):
        super().__init__(parent, rotulos_propios=True)
        from .cierre_selector_accion import CierreSelectorAccion
        self.cierre = CierreSelectorAccion(self)
        self._reclamado = False

    def paintEvent(self, ev: Any) -> None:  # noqa: N802
        """Como un desplegable normal, pero lo que no cabe se acorta con «…» (la ayuda emergente da el nombre entero) y no se corta a medias."""
        p = QStylePainter(self)
        opt = QStyleOptionComboBox()
        self.initStyleOption(opt)
        p.drawComplexControl(QStyle.ComplexControl.CC_ComboBox, opt)
        if self.currentIndex() < 0 and self.placeholderText():  # (el marcador: Qt lo pone en su propio `paintEvent`, no en `initStyleOption`)
            opt.currentText = self.placeholderText()
            opt.palette.setBrush(QPalette.ColorRole.ButtonText, opt.palette.placeholderText())
        campo = self.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, opt, QStyle.SubControl.SC_ComboBoxEditField, self)
        opt.currentText = self.fontMetrics().elidedText(opt.currentText, Qt.TextElideMode.ElideRight, max(0, campo.width() - 4))
        p.drawControl(QStyle.ControlElement.CE_ComboBoxLabel, opt)

    def ancho_lista(self) -> int:
        """El ancho de la lista desplegada: el del cuadro, o lo justo para el nombre más largo (con su barra y su tipo, y el margen). Nunca reserva huecos."""
        return ancho_menu(self)

    def showPopup(self) -> None:  # noqa: N802
        """La lista desplegada empieza donde el cuadro y mide lo que él, salvo que un nombre no quepa: entonces lo justo para el más largo
        (decisión del responsable, 12-nov-2026)."""
        super().showPopup()
        self.cierre.suelta_pendiente()  # (la suelta del doble clic que abrió la lista no la cierra ni elige)

    def hidePopup(self) -> None:  # noqa: N802
        super().hidePopup()
        QTimer.singleShot(0, self, self.cerrado.emit)

    def keyPressEvent(self, ev: Any) -> None:  # noqa: N802
        if ev.key() == Qt.Key.Key_Escape:
            ev.accept()
            self.cerrado.emit()
            return
        super().keyPressEvent(ev)

    def focusOutEvent(self, ev: Any) -> None:  # noqa: N802
        super().focusOutEvent(ev)
        r = ev.reason()
        if r in (Qt.FocusReason.MouseFocusReason, Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason, Qt.FocusReason.ActiveWindowFocusReason):
            QTimer.singleShot(0, self, self.cerrado.emit)
        elif r == Qt.FocusReason.OtherFocusReason and not self._reclamado:  # el dibujo repinta y se queda el foco: se recupera una vez
            self._reclamado = True
            QTimer.singleShot(0, self, self._recuperar_foco)

    def _recuperar_foco(self) -> None:
        if self.isVisible():
            self.setFocus(Qt.FocusReason.OtherFocusReason)


class _FiltroGesto(QObject):
    """El pellizco de un panel táctil (gesto nativo de zoom, macOS y Linux) acerca o aleja anclado a los dedos.

    Es un filtro de eventos del visor y no una sobrecarga de `viewportEvent`: esa obligaba a que todo el pintado de la vista
    (unos 12 ms) pasara por una llamada de Python, que retiene el GIL, y con una conexión el hilo de control no avanzaba
    mientras tanto (E7). Del resto de eventos, incluido el pintado, no se ocupa: devuelve False y sigue su curso en C++."""

    def __init__(self, vista: "VistaDiagrama") -> None:
        super().__init__(vista)
        self._vista = vista

    def eventFilter(self, obj: Any, event: Any) -> bool:  # noqa: N802
        if event.type() == QEvent.Type.UngrabMouse:
            self._vista._cancelar_enlace()
        if event.type() == QEvent.Type.NativeGesture and event.gestureType() == Qt.NativeGestureType.ZoomNativeGesture:
            self._vista._origen = False
            self._vista.zoom(max(0.2, 1.0 + event.value()), event.position())
            event.accept()
            return True
        return False


ROL_DIAG_OBJETIVO = Qt.ItemDataRole.UserRole
ROL_DIAG_TITULO = Qt.ItemDataRole.UserRole + 1
ROL_DIAG_DETALLE = Qt.ItemDataRole.UserRole + 2
ROL_DIAG_GRAVEDAD = Qt.ItemDataRole.UserRole + 3
ROL_DIAG_TARGETS = Qt.ItemDataRole.UserRole + 4


class _DelegadoDiagnostico(QStyledItemDelegate):
    """Pinta cada entrada de diagnóstico en dos líneas con franja roja (error) o ámbar (aviso)."""

    @staticmethod
    def _partes(index: Any) -> tuple[str, str]:
        titulo = index.data(ROL_DIAG_TITULO) or ""
        detalle = index.data(ROL_DIAG_DETALLE) or ""
        if not titulo and not detalle:
            bruto = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
            if "\n" in bruto:
                titulo, detalle = bruto.split("\n", 1)
            else:
                titulo = bruto
        return str(titulo), str(detalle)

    def _ancho_disponible(self, option: QStyleOptionViewItem) -> int:
        ancho = option.rect.width()
        if ancho > 0:
            return ancho
        vista = self.parent()
        if isinstance(vista, QAbstractItemView):
            return max(160, vista.viewport().width())
        return 320

    def sizeHint(self, option: QStyleOptionViewItem, index: Any) -> QSize:  # noqa: N802
        titulo, detalle = self._partes(index)
        ancho = self._ancho_disponible(option)
        w_txt = max(60, ancho - 28)
        fm_tit = QFontMetrics(estilo.fuente(px=estilo.T_PEQUENA, negrita=True))
        fm_det = QFontMetrics(estilo.fuente(px=estilo.T_PEQUENA))
        h_tit = fm_tit.height()
        h_det = fm_det.boundingRect(QRect(0, 0, w_txt, 10000), Qt.TextFlag.TextWordWrap, detalle).height()
        return QSize(ancho, 8 + h_tit + (2 + max(fm_det.height(), h_det) if detalle else 0) + 8)

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: Any) -> None:  # noqa: N802
        titulo, detalle = self._partes(index)
        gravedad = index.data(ROL_DIAG_GRAVEDAD) or "error"
        color_franja = estilo.AVISO_BORDE if gravedad == "aviso" else estilo.ERROR
        if option.state & QStyle.StateFlag.State_Selected:
            fondo = estilo.ACENTO_SUAVE
        elif option.state & QStyle.StateFlag.State_MouseOver:
            fondo = estilo.HOVER
        else:
            fondo = estilo.SUPERFICIE
        painter.save()
        painter.fillRect(option.rect, QColor(fondo))
        painter.setPen(QColor(estilo.BORDE))
        painter.drawLine(option.rect.left(), option.rect.bottom(), option.rect.right(), option.rect.bottom())
        franja = QRectF(option.rect.left() + 8, option.rect.top() + 7, 3.0, max(12.0, option.rect.height() - 14.0))
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(color_franja))
        painter.drawRoundedRect(franja, 1.5, 1.5)
        x_txt = option.rect.left() + 18
        w_txt = max(40, option.rect.right() - x_txt - 10)
        f_tit = estilo.fuente(px=estilo.T_PEQUENA, negrita=True)
        fm_tit = QFontMetrics(f_tit)
        y_tit = option.rect.top() + 7
        painter.setFont(f_tit)
        painter.setPen(QColor(estilo.TINTA))
        tit_elid = textos.elidir(titulo, w_txt, fm_tit, modo=Qt.TextElideMode.ElideRight)
        painter.drawText(
            QRect(x_txt, y_tit, w_txt, fm_tit.height()),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            tit_elid,
        )
        if detalle:
            painter.setFont(estilo.fuente(px=estilo.T_PEQUENA))
            painter.setPen(QColor(estilo.TINTA_2))
            y_det = y_tit + fm_tit.height() + 2
            h_det = max(1, option.rect.bottom() - y_det - 5)
            painter.drawText(
                QRect(x_txt, y_det, w_txt, h_det),
                Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
                detalle,
            )
        painter.restore()


class _PanelDiagnosticos(QFrame):
    """Panel desplegable sobre la pastilla de estado (abajo a la izquierda del dibujo)."""

    cerrar_pedido = Signal()
    resaltar_pedido = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("tarjetaDiagnosticos")
        self._modo = ""
        self._escala = ""
        self._texto_titulo = ""
        self._vacio = False
        self._ancho_base = 380
        self._ayuda = None
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(1, 1, 1, 1)
        raiz.setSpacing(0)

        self.cabecera = QFrame(self)
        self.cabecera.setObjectName("cabeceraDiagnosticos")
        cab_lay = QHBoxLayout(self.cabecera)
        cab_lay.setContentsMargins(estilo.E3, estilo.E1, estilo.E2, estilo.E1)
        cab_lay.setSpacing(estilo.E2)
        self.titulo = QLabel(self.cabecera)
        self.titulo.setObjectName("tituloDiagnosticos")
        self.titulo.setMinimumWidth(0)
        self.titulo.setAccessibleName("Resumen de incidencias")
        self.b_cerrar = estilo.boton_icono(
            "cerrar",
            "Cerrar panel de errores (Esc)",
            tam=estilo.ICONO_MENU,
            color=estilo.TINTA_2,
            parent=self.cabecera,
        )
        self.b_cerrar.setObjectName("cerrarDiagnosticos")
        self.b_cerrar.setCursor(Qt.CursorShape.PointingHandCursor)
        self.b_cerrar.setAccessibleName("Cerrar errores")
        self.b_cerrar.setFixedSize(estilo.ALTO_BARRA_COMPACTA, estilo.ALTO_BARRA_COMPACTA)
        self.b_cerrar.clicked.connect(self.cerrar_pedido.emit)
        cab_lay.addWidget(self.titulo, 1)
        cab_lay.addWidget(self.b_cerrar)
        raiz.addWidget(self.cabecera)

        self.lista = QListWidget(self)
        self.lista.setObjectName("listaDiagnosticos")
        self.lista.setFrameShape(QFrame.Shape.NoFrame)
        self.lista.setWordWrap(True)
        self.lista.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.lista.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.lista.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.lista.setMouseTracking(True)
        self.lista.viewport().setMouseTracking(True)
        self.lista.viewport().setProperty("ayudaEmergenteLocal", True)
        self.lista.setCursor(Qt.CursorShape.PointingHandCursor)
        self._delegado = _DelegadoDiagnostico(self.lista)
        self.lista.setItemDelegate(self._delegado)
        self.lista.itemEntered.connect(self._al_entrar_item)
        self.lista.viewportEntered.connect(self._limpiar_resalte)
        self.lista.viewport().installEventFilter(self)
        self.lista.verticalScrollBar().valueChanged.connect(self._ocultar_ayuda)
        self.lista.model().modelAboutToBeReset.connect(self._ocultar_ayuda)
        raiz.addWidget(self.lista, 1)

        self.etiqueta_vacio = QLabel("No hay errores ni avisos en el grafcet.", self)
        self.etiqueta_vacio.setObjectName("vacioDiagnosticos")
        self.etiqueta_vacio.setWordWrap(True)
        self.etiqueta_vacio.hide()
        raiz.addWidget(self.etiqueta_vacio)

        self.escalar()
        self.aplicar_estilo("vacio")
        self.hide()

    def ancho_ideal(self) -> int:
        return self._ancho_base if estilo.ESCALA == "normal" else 420

    def _al_entrar_item(self, item: Any) -> None:
        self._ocultar_ayuda()
        targets = item.data(ROL_DIAG_TARGETS)
        if targets:
            self.resaltar_pedido.emit(list(targets))
            return
        objetivo = item.data(ROL_DIAG_OBJETIVO)
        self.resaltar_pedido.emit([objetivo] if objetivo else [])

    def _limpiar_resalte(self) -> None:
        self._ocultar_ayuda()
        self.resaltar_pedido.emit([])

    def _ocultar_ayuda(self) -> None:
        if self._ayuda is not None:
            self._ayuda.hide()

    def _mostrar_ayuda(self, evento) -> None:
        item = self.lista.itemAt(evento.pos())
        texto = item.toolTip() if item is not None else ""
        if not texto:
            self._ocultar_ayuda()
            return
        if self._ayuda is None:
            self._ayuda = AyudaDiagnostico(self.window())
        self._ayuda.mostrar(self, texto)

    def eventFilter(self, obj: Any, evento: Any) -> bool:  # noqa: N802
        if obj is self.lista.viewport():
            if evento.type() == QEvent.Type.ToolTip:
                self._mostrar_ayuda(evento)
                return True
            if evento.type() == QEvent.Type.Leave:
                self._limpiar_resalte()
        return super().eventFilter(obj, evento)

    def leaveEvent(self, evento: Any) -> None:  # noqa: N802
        self._limpiar_resalte()
        super().leaveEvent(evento)

    def hideEvent(self, evento: Any) -> None:  # noqa: N802
        self._limpiar_resalte()
        super().hideEvent(evento)

    def keyPressEvent(self, evento: Any) -> None:  # noqa: N802
        if evento.key() == Qt.Key.Key_Escape:
            self.cerrar_pedido.emit()
            evento.accept()
            return
        super().keyPressEvent(evento)

    def escalar(self) -> None:
        self.b_cerrar.setFixedSize(estilo.ALTO_BARRA_COMPACTA, estilo.ALTO_BARRA_COMPACTA)
        self.titulo.setFont(estilo.fuente(px=estilo.T_BASE, negrita=True, titulo=True))
        self.etiqueta_vacio.setFont(estilo.fuente(px=estilo.T_PEQUENA))
        modo = self._modo or "vacio"
        self._modo = ""
        self.aplicar_estilo(modo)

    def aplicar_estilo(self, modo: str) -> None:
        if self._modo == modo and self._escala == estilo.ESCALA:
            return
        self._modo = modo
        self._escala = estilo.ESCALA
        paleta = {
            "error": (estilo.PELIGRO_FONDO, estilo.PELIGRO_BORDE, estilo.PELIGRO_TEXTO),
            "aviso": (estilo.AVISO_FONDO, estilo.AVISO_BORDE, estilo.AVISO),
            "vacio": (estilo.SUPERFICIE_2, estilo.BORDE_SUAVE, estilo.TINTA_2),
        }
        fondo_cab, borde, tinta = paleta[modo]
        self.setStyleSheet(
            f"QFrame#tarjetaDiagnosticos {{ background:{estilo.SUPERFICIE};"
            f" border:1px solid {borde}; border-radius:{estilo.R_M}px; }}"
            f"QFrame#cabeceraDiagnosticos {{ background:{fondo_cab}; border:0;"
            f" border-bottom:1px solid {borde};"
            f" border-top-left-radius:{estilo.R_M}px; border-top-right-radius:{estilo.R_M}px; }}"
            f"QLabel#tituloDiagnosticos {{ color:{tinta}; font-family:{estilo.FAMILIA_TITULO};"
            f" font-size:{estilo.T_BASE}px; font-weight:700; background:transparent; border:0; }}"
            f"QToolButton#cerrarDiagnosticos {{ background:transparent; border:1px solid transparent;"
            f" border-radius:{estilo.R_S}px; padding:0; }}"
            f"QToolButton#cerrarDiagnosticos:hover {{ background:{estilo.HOVER}; }}"
            f'QToolButton#cerrarDiagnosticos[tecl="true"]:focus {{ border:2px solid {estilo.FOCO}; }}'
            f"QListWidget#listaDiagnosticos {{ background:{estilo.SUPERFICIE}; border:0; outline:0; }}"
            f'QListWidget#listaDiagnosticos[tecl="true"]:focus {{ border:2px solid {estilo.FOCO}; }}'
            f"QLabel#vacioDiagnosticos {{ color:{estilo.TINTA_2}; padding:{estilo.E3}px;"
            f" background:transparent; border:0; }}"
        )

    def actualizar(
        self,
        visible: bool,
        resumen: str = "",
        vacio: bool = False,
        *,
        errores: int = 0,
        avisos: int = 0,
    ) -> None:
        self._vacio = bool(visible and vacio)
        if vacio:
            self._texto_titulo = "Sin errores"
            modo = "vacio"
        else:
            if resumen:
                self._texto_titulo = resumen
            else:
                partes = []
                if errores:
                    partes.append(f"{errores} {'error' if errores == 1 else 'errores'}")
                if avisos:
                    partes.append(f"{avisos} {'aviso' if avisos == 1 else 'avisos'}")
                self._texto_titulo = " · ".join(partes) or "Incidencias"
            hay_err = errores > 0 or "error" in self._texto_titulo.lower() or "detenida" in self._texto_titulo.lower()
            modo = "error" if hay_err else "aviso"
        self.aplicar_estilo(modo)
        self.titulo.setText(self._texto_titulo)
        self.titulo.setToolTip(self._texto_titulo)
        self.lista.setVisible(bool(visible and not vacio))
        self.etiqueta_vacio.setVisible(bool(visible and vacio))
        self.setVisible(bool(visible))
        if not visible:
            self._limpiar_resalte()

    def ajustar_cabecera(self) -> None:
        ancho_cab = max(1, self.width() - 2)
        libre = max(24, ancho_cab - self.b_cerrar.width() - estilo.E3 - estilo.E2 * 2)
        textos.aplicar_elision(self.titulo, self._texto_titulo, libre, modo=Qt.TextElideMode.ElideRight)

    def alto_contenido(self, ancho: int) -> int:
        alto_cab = max(estilo.ALTO_BARRA_COMPACTA, self.titulo.fontMetrics().height() + 4) + 2 * estilo.E1
        if self._vacio:
            w_vacio = max(80, ancho - 2 * estilo.E3 - 2)
            h_vacio = max(self.etiqueta_vacio.fontMetrics().height(), self.etiqueta_vacio.heightForWidth(w_vacio))
            return alto_cab + h_vacio + 2 * estilo.E3 + 4
        ancho_lista = max(120, ancho - 2)
        opt = QStyleOptionViewItem()
        opt.rect = QRect(0, 0, ancho_lista, 0)
        total = 2
        for i in range(self.lista.count()):
            idx = self.lista.model().index(i, 0)
            tam = self._delegado.sizeHint(opt, idx)
            self.lista.item(i).setSizeHint(tam)
            total += tam.height()
        self.lista.doItemsLayout()
        return alto_cab + max(36, total) + 4


class VistaDiagrama(QGraphicsView):
    """Vista del dibujo. Se ajusta a la ventana hasta que se hace zoom; desde entonces el zoom se mantiene al
    refrescar y solo «Centrar todo» (`ajustar`: Ctrl+0, o el doble clic al simular) vuelve a encajar y centrar todo lo
    dibujado. La rueda acerca o aleja anclada al puntero: el punto del dibujo que tiene debajo no se mueve.

    La escena es el dibujo con un margen de una vista menos `VISIBLE_MIN` a cada lado, a cualquier zoom: se puede anclar
    y desplazar en cualquier sentido sin que el dibujo llegue a salirse del todo de la vista. Las barras de desplazamiento
    solo se ven con zoom manual (al ajustar solo hay que ver el dibujo).

    Junto a los controles del zoom hay «Centrar selección» (al editar: encuadra con `encuadrar` la caja de lo seleccionado, que
    da el controlador con `caja_seleccion`; sin selección, o al simular, está desactivado). En la barra de herramientas está el botón conmutable «Mostrar
    dependencias» (`dependencias`, apagado por defecto): con él se dibujan los trazos discontinuos que unen una macroetapa con
    su expansión y una encapsulante con sus recintos. Se recuerda entre sesiones en los `QSettings` de la ventana que contiene
    la vista (o en `ajustes`, si se le da uno). Con el botón central del ratón (la rueda) pulsado, arrastrar desplaza el dibujo
    como si se agarrara ese punto, al editar y al simular, sin seleccionar ni editar nada: la vista queda en zoom manual."""

    zoomCambiado = Signal(float)
    vista_cambiada = Signal()  # lo que se ve cambió (zoom, desplazamiento, tamaño o dibujo nuevo): las ventanas flotantes de Propiedades se recolocan junto a su elemento

    def __init__(self) -> None:
        super().__init__()
        self.anclaje = None
        self._filtro_gesto = _FiltroGesto(self)  # el pellizco del panel táctil, sin sobrecargar `viewportEvent` (ver _FiltroGesto)
        self.viewport().installEventFilter(self._filtro_gesto)
        self.setScene(EscenaIncremental(self, al_limpiar=self._vaciar_provisionales))
        self.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        # Repintado completo (P-IMP-171, AA2/AA3): con escala fraccionaria el repintado parcial dejaba cajas y textos
        # sin pintar. Medido en artifacts/aa_117/MEDICION_REPINTADO.md: nunca pasa de 10 ms por fotograma.
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.setBackgroundBrush(QColor(COL["panel"]))
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.NoAnchor)  # el zoom lo ancla `zoom`, no Qt
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.NoAnchor)
        self._manual = False
        self._contenido: QRectF | None = None  # lo dibujado, sin márgenes (None si no hay nada)
        self._bordes: list[tuple[QWidget, str]] = []
        self.barra_integrada = False  # los controles del zoom van en la cabecera de la ventana (integrar_barra), no encima del dibujo
        self._solo_iconos = False  # con los controles en la cabecera y poco sitio: solo iconos y el porcentaje (`solo_iconos`)
        self._estrecho = self._bajo = False  # lo último que pidió `compactar`
        # Anchos con texto o iconos por escala (siempre con los 5 controles para no oscilar).
        self._anchos_barra: dict[tuple[bool, str], int] = {}
        self.dependencias = True  # trazos de macroetapa a expansión y de encapsulante a recinto
        self.ajustes: QSettings | None = None  # dónde se recuerda; sin él, los `ajustes` de la ventana que contiene la vista
        self._dependencias_leidas = False
        self._ultimo: tuple[Any, ...] | None = None  # lo último que se dibujó: lo repinta el botón de dependencias
        self._comentarios_simulacion = geo_comentarios.ComentariosSimulacion(_Pintor.ancho, medida_comentario)
        self._pintura_simulacion = PinturaSimulacion()
        self._pintura_edicion = PinturaEdicion()
        self.dibujado: tuple[Any, ...] | None = None  # (M, huella del estado) de lo que la escena tiene dibujado, lo pida quien lo pida (H5)
        self._firma_encuadre: tuple[Any, ...] | None = None  # con qué se encuadró la última vez (al simular): si no cambia, no se vuelve a encuadrar
        self._ajuste_pendiente = False  # se encajó el dibujo antes de que la vista se mostrara (con su tamaño final): al mostrarse o al primer cambio de tamaño se encaja de nuevo
        self._origen_pendiente = False
        self._encuadrando: QRectF | None = None  # lo que acaba de encuadrarse, hasta que la ventana termina de recolocarse
        self._colocando_barra = False
        self._ids_previos: set[str] | None = None
        self._macros_previos: set[str] = set()
        self._sel_previa: tuple[str, ...] = ()
        self._marcados_previos: set[str] = set()
        self.diagnosticos_abiertos = False
        self.vacio_diagnosticos = False
        self.tarjeta_diagnosticos = _PanelDiagnosticos(self)
        self.lista_diagnosticos = self.tarjeta_diagnosticos.lista
        self.cerrar_diagnosticos_pedido = self.tarjeta_diagnosticos.cerrar_pedido
        self._barra_zoom()
        self.controlador: Any = None  # al editar: recibe prensar / mover / soltar / doble con puntos del dibujo
        self.rejilla = False
        self.area_minima: QRectF | None = None
        self.goma = None  # línea provisional de un enlace que se está trazando
        self.cuadro = None  # rectángulo del lazo de selección que se está trazando
        self._marcas: list[Any] = []
        self.iman: Any = None  # el resalte del lado donde se pegaría una acción
        self.destino: Any = None  # el recuadro del parcial (recinto, expansión) donde caería lo que se arrastra desde la paleta
        self.prohibidos: list[Any] = []  # cajas en rojo: lo que se arrastra y no se puede colocar donde está
        self.uniones_acciones: list[dict[str, Any]] = []  # los trazos de cada etapa a sus acciones (para seleccionarlos)
        self.cajas_acciones: list[dict[str, Any]] = []
        self.cajas_ordenes: list[dict[str, Any]] = []  # el rectángulo de cada orden de forzado dibujada
        self._origen = False  # en edición, hasta que se usa el ratón, el dibujo se queda arriba a la izquierda
        self._pulsado = QPoint()  # dónde se pulsó el botón izquierdo: un arrastre de la vista empieza pasada la distancia de arrastre
        self._pan: tuple[QPointF, int, int] | None = None  # el botón central pulsado: dónde, y las barras de desplazamiento entonces
        self._barras()
        self.navegacion = None; self.filtro_parcial = None; self.seleccion_navegacion = set()
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAccessibleName("Dibujo del GRAFCET")
        self.setAccessibleDescription("Tab y Mayús+Tab recorren elementos; flechas mueven; Intro edita; Esc deselecciona. Ctrl+Tab sale hacia los controles.")

        self.anclaje = AnclajeVentana(self)

    def focusNextPrevChild(self, siguiente):
        if self.hasFocus() and self.navegacion and not QApplication.keyboardModifiers() & Qt.KeyboardModifier.ControlModifier:
            if self.navegacion.recorrer(siguiente): return True
        return super().focusNextPrevChild(siguiente)

    def keyPressEvent(self, e):
        c = self.controlador
        if e.key() in (Qt.Key.Key_Tab, Qt.Key.Key_Backtab) and e.modifiers() & Qt.KeyboardModifier.ControlModifier:
            super().focusNextPrevChild(e.key() == Qt.Key.Key_Tab); e.accept(); return
        delta = {Qt.Key.Key_Left:(-REJILLA,0), Qt.Key.Key_Right:(REJILLA,0), Qt.Key.Key_Up:(0,-REJILLA), Qt.Key.Key_Down:(0,REJILLA)}.get(e.key())
        if c and delta and not e.modifiers():
            c.mover_teclado(*delta); e.accept(); return
        if c and hasattr(c, "girar_transiciones") and not getattr(c, "solo_seleccion", False) and e.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right) and e.modifiers() == (
                Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier):
            c.girar_transiciones(-1 if e.key() == Qt.Key.Key_Left else 1); e.accept(); return  # girar las transiciones seleccionadas
        if e.key() == Qt.Key.Key_Escape and self.diagnosticos_abiertos:
            self.tarjeta_diagnosticos.cerrar_pedido.emit()
            e.accept()
            return
        if c and e.key() == Qt.Key.Key_Escape:
            c.seleccionar([]); e.accept(); return
        tecla = e.key()
        sin_mod = not (e.modifiers() & ~Qt.KeyboardModifier.KeypadModifier)
        editar_accion = tecla == Qt.Key.Key_F2 and c and not getattr(c, "solo_seleccion", False) and c.accion_activa()
        if c and sin_mod and (tecla in (Qt.Key.Key_Return, Qt.Key.Key_Enter) or editar_accion):
            (c.explicito if hasattr(c, "explicito") else lambda f: f())(self.editar_propiedades_teclado)
            e.accept()
            return
        super().keyPressEvent(e)

    def editar_propiedades_teclado(self):
        c = self.controlador
        if not c or not c.sel or getattr(c,"solo_seleccion",False): return
        ident = c.accion_activa() or c.sel[-1]
        if any(t['id'] == ident for t in c.M['transitions']):
            c.pedir_condicion(ident)
            if hasattr(self.window(), 'props_activo'): self.window().props_activo().prog.setFocus()
        elif any(s['id'] == ident for s in c.M['steps']): c.pedir_etiqueta(ident)
        elif any(a['id'] == ident for a in c.ed.model['actions']) or c._es_borrador(ident):
            sid = next((s["id"] for s in c.M["steps"] if any(a["id"] == ident for a in s.get("actions", []))), None)
            c.pedir_accion(sid, ident)
            if hasattr(self.window(), "props_activo"): self.window().props_activo().accion.variable.setFocus()
        else:
            c.seleccionar([ident]); c.diagrama.window()._abrir_opciones()

    def modo_edicion(self, on: bool, controlador: Any = None, conservar: bool = False) -> None:
        """Al editar: sin arrastre de mano, rejilla, el zoom manual y un dibujo que no se recoloca al añadir elementos (la
        vista conserva lo que se ve aunque la escena cambie de tamaño); al simular, el comportamiento de siempre."""
        self.cerrar_selector()
        self.controlador = controlador if on else None
        self.rejilla = on
        self.area_minima = QRectF(0, 0, 1100, 760) if on else None  # solo da la zona de un dibujo vacío y el origen al abrir
        self.setDragMode(QGraphicsView.DragMode.NoDrag if on else QGraphicsView.DragMode.ScrollHandDrag)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop if on else Qt.AlignmentFlag.AlignCenter)
        self.setMouseTracking(on)
        self.setAcceptDrops(on)
        self.viewport().setCursor(Qt.CursorShape.CrossCursor if on else Qt.CursorShape.ArrowCursor)
        if conservar:
            self._manual, self._origen, self._encuadrando = True, False, None
            self._barras()
        elif on:
            self.resetTransform()
            self._origen = True  # el primer dibujo en edición empieza arriba a la izquierda
            self._manual = True
            self._barras()
            self._actualizar_escena()
            self._notificar()
        else:
            self._manual = False
            self._origen = False
            self._barras()
        self._ids_previos = None
        self._macros_previos = set()
        self._sel_previa = ()
        self._marcados_previos = set()
        self._origen_pendiente = False
        self.goma = None
        self.cuadro = None
        self._actualizar_seleccion()

    def _vaciar_provisionales(self) -> None:
        """Olvida las referencias a marcas provisionales cuando la escena se vacía por completo."""
        self.goma = None
        self.cuadro = None
        self._marcas = []
        self.iman = None
        self.destino = None
        self.prohibidos = []

    def _en_escena(self, it: Any) -> bool:
        """True si el ítem sigue vivo en C++ y pertenece a la escena actual."""
        try:
            return it is not None and it.scene() is self.scene()
        except RuntimeError:
            return False

    def _retirar_provisional(self, it: Any) -> None:
        """Quita un ítem provisional de la escena sin fallar si Qt ya lo destruyó."""
        sc = self.scene()
        try:
            if it is not None and it.scene() is sc:
                sc.removeItem(it)
        except RuntimeError:
            pass  # ya destruido con la escena

    def marcar_anclas(self, anclas_: list[dict[str, Any]], destacada: dict[str, Any] | None = None) -> None:
        """Puntos de unión del elemento bajo el puntero; el más cercano, resaltado (como el ajuste a puntos del CAD)."""
        for it in self._marcas:
            self._retirar_provisional(it)
        self._marcas = []
        for a in anclas_:
            r = 6 if destacada and a["id"] == destacada["id"] and a["lado"] == destacada["lado"] else 4
            it = self.scene().addEllipse(
                a["pos"].x() - r, a["pos"].y() - r, 2 * r, 2 * r, _Pintor.pen("accent", 1.6),
                QBrush(QColor(COL["accent"] if r == 6 else COL["panel"])),
            )
            it.setZValue(Z_EDIT + 2)
            self._marcas.append(it)

    def marcar_iman(self, lado: tuple[QPointF, QPointF] | None) -> None:
        """Resalta el lado de una acción donde se pegaría la que se arrastra (None lo quita)."""
        self._retirar_provisional(self.iman)
        self.iman = None
        if lado is not None:
            a, b = lado
            self.iman = self.scene().addLine(a.x(), a.y(), b.x(), b.y(), _Pintor.pen("accent", 5))
            self.iman.setZValue(Z_EDIT + 2)

    def marcar_destino(self, caja: dict[str, float] | None) -> None:
        """Recuadra el parcial (su marco, o la zona de una expansión, que no tiene) donde caería una etapa, una transición o
        una macroetapa soltada ahora desde la paleta; None lo quita. Fuera de todo marco cae en el parcial raíz: no se marca."""
        self._retirar_provisional(self.destino)
        self.destino = None
        if caja is not None:
            self.destino = self.scene().addRect(
                QRectF(caja["x0"] - 4, caja["y0"] - 4, caja["x1"] - caja["x0"] + 8, caja["y1"] - caja["y0"] + 8),
                _Pintor.pen("accent", 2, (6, 4)),
                QBrush(QColor(31, 111, 235, 18)),
            )
            self.destino.setZValue(Z_EDIT + 2)

    def marcar_prohibido(self, cajas: list[QRectF] | None, cursor: bool = True) -> None:
        """Pone en rojo las cajas de lo que se arrastra y no se puede colocar donde está (encima de otro elemento), con el
        cursor de prohibido (salvo `cursor` falso: lo que ya está colocado y se avisa); None lo quita."""
        for it in self.prohibidos:
            self._retirar_provisional(it)
        self.prohibidos = []
        for r in cajas or []:
            it = self.scene().addRect(
                r.adjusted(-3, -3, 3, 3), _Pintor.pen("err", 2.2), QBrush(QColor(192, 57, 43, 70)),
            )
            it.setZValue(Z_EDIT + 3)
            self.prohibidos.append(it)
        if self.controlador is not None:
            self.viewport().setCursor(Qt.CursorShape.ForbiddenCursor if cajas and cursor else Qt.CursorShape.CrossCursor)

    def trazo_provisional(self, a: QPointF | None, b: QPointF | None = None) -> None:
        """Línea de ayuda mientras se traza un enlace (None la quita)."""
        if a is not None and b is not None:
            if self._en_escena(self.goma):
                self.goma.setLine(a.x(), a.y(), b.x(), b.y())
                return
            self.goma = self.scene().addLine(a.x(), a.y(), b.x(), b.y(), _Pintor.pen("accent", 2, (6, 4)))
            self.goma.setZValue(Z_EDIT + 1)
            return
        self._retirar_provisional(self.goma)
        self.goma = None

    def lazo(self, a: QPointF | None, b: QPointF | None = None) -> None:
        """Rectángulo de selección mientras se arrastra desde un hueco (None lo quita)."""
        self._retirar_provisional(self.cuadro)
        self.cuadro = None
        if a is not None and b is not None:
            self.cuadro = self.scene().addRect(
                QRectF(a, b).normalized(), _Pintor.pen("accent", 1.2, (5, 3)), QBrush(QColor(31, 111, 235, 28)),
            )
            self.cuadro.setZValue(Z_EDIT + 3)

    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:  # noqa: N802
        super().drawBackground(painter, rect)
        if not self.rejilla or self.escala() < 0.45:
            return
        painter.setPen(QPen(QColor("#e3e6ec"), 0))
        x0 = int(rect.left() // REJILLA) * REJILLA + (SX % REJILLA)
        y0 = int(rect.top() // REJILLA) * REJILLA
        for gx in range(x0, int(rect.right()) + 1, REJILLA):
            for gy in range(y0, int(rect.bottom()) + 1, REJILLA):
                painter.drawPoint(gx, gy)

    def _evento(self, nombre: str, event: Any) -> bool:
        if self.controlador is None or event.button() != Qt.MouseButton.LeftButton and nombre != "mover":
            return False
        return bool(getattr(self.controlador, nombre)(self.mapToScene(event.position().toPoint()), event))

    def _empezar_pan(self, event: Any) -> None:
        """El botón central (la rueda) pulsado: empieza a desplazar el dibujo, agarrado por el punto pulsado. No llega al
        controlador (no selecciona ni edita nada) y deja la vista en zoom manual, también al simular."""
        self._origen = False
        self._manual = True
        self._barras()
        self._pan = (event.position(), self.horizontalScrollBar().value(), self.verticalScrollBar().value())
        self.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)
        event.accept()

    def _terminar_pan(self) -> None:
        self._pan = None
        self.viewport().setCursor(Qt.CursorShape.CrossCursor if self.controlador is not None else Qt.CursorShape.ArrowCursor)

    def focusOutEvent(self, event: Any) -> None:  # noqa: N802
        self._cancelar_enlace()
        super().focusOutEvent(event)

    def _cancelar_enlace(self) -> bool:
        cancelar = getattr(self.controlador, "cancelar_enlace", None)
        return bool(cancelar and cancelar())

    def mousePressEvent(self, event: Any) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.MiddleButton:
            self._empezar_pan(event)
            return
        if self.filtro_parcial and self.controlador and self.navegacion:
            ident = elemento_en(self.controlador.M, self.mapToScene(event.position().toPoint()))
            d = next((d for d in self.navegacion.datos if d['id'] == ident), None)
            if d and d['parcial'] != self.filtro_parcial: event.accept(); return
        self.setFocus()
        self._origen = False
        self._pulsado = event.position().toPoint()
        if not self._evento("prensar", event):
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event: Any) -> None:  # noqa: N802
        if self._pan is not None:
            if event.buttons() & Qt.MouseButton.MiddleButton:  # el punto agarrado sigue bajo el puntero
                origen, h, v = self._pan
                self.horizontalScrollBar().setValue(h - round(event.position().x() - origen.x()))
                self.verticalScrollBar().setValue(v - round(event.position().y() - origen.y()))
                event.accept()
            else:  # se soltó fuera de la vista
                self._terminar_pan()
            return
        if not self._evento("mover", event):
            if self.controlador is None and not self._manual and event.buttons() & Qt.MouseButton.LeftButton:
                if (event.position().toPoint() - self._pulsado).manhattanLength() < QApplication.startDragDistance():
                    return  # un clic con algo de temblor no es arrastrar: la vista ni se mueve ni deja de reencajarse
                self._manual = True  # arrastrar el dibujo con la mano es mover la vista: ya no se reencaja sola
                self._barras()
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: Any) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.MiddleButton and self._pan is not None:
            self._terminar_pan()
            event.accept()
            return
        fuera = not self.viewport().rect().contains(event.position().toPoint())
        if fuera and event.button() == Qt.MouseButton.LeftButton and self._cancelar_enlace():
            event.accept()
            return
        if not self._evento("soltar", event):
            super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event: Any) -> None:  # noqa: N802
        """Al editar, el botón derecho ofrece lo que se puede hacer con lo que hay debajo (añadir acción, editarla…)."""
        self.setFocus(Qt.FocusReason.MouseFocusReason)
        punto = self.mapToScene(event.pos())
        controlador = self.controlador
        if getattr(controlador,"solo_seleccion",False):return
        seleccion = list(controlador.sel) if controlador is not None else []
        caja = (controlador.accion_en(punto) or controlador.orden_en(punto)) if controlador is not None else None
        ident = (caja["id"] if caja else elemento_en(controlador.M, punto)) if controlador is not None else None
        if self.filtro_parcial and self.navegacion:
            d = next((d for d in self.navegacion.datos if d["id"] == ident), None)
            if d and d["parcial"] != self.filtro_parcial: event.accept(); return
        opciones = controlador.menu(punto) if controlador is not None else []
        if controlador is not None and ident in seleccion and len(seleccion) > 1:
            controlador.sel, controlador.accion = seleccion, None
            controlador.cambiado.emit()
        elif controlador is not None and ident is not None and caja is None and "|" not in ident and ident not in controlador.sel:
            controlador.seleccionar([ident])
        if controlador is not None and hasattr(self, "menu_portapapeles"):
            extras=self.menu_portapapeles(punto, ident is not None)
            finales=[x for x in extras if x[0]=='Enviar a plano…'];extras=[x for x in extras if x[0]!='Enviar a plano…']
            opciones=extras+([('-',None)]+opciones if opciones else [])
            if finales:opciones+=[('-',None)]+finales
        if not opciones:
            super().contextMenuEvent(event)
            return
        menu = self.menu_contextual(opciones)
        menu.exec(event.globalPos())

    def menu_contextual(self, opciones: list[tuple[str, Any]]) -> MenuGrafcet:
        """El menú del botón derecho con `MenuGrafcet`: ● para opciones excluyentes (`menu_exclusivas`), ✓ para casillas
        independientes (`menu_marcadas`/`menu_desmarcadas`) y secciones homogéneas de iconos."""
        con_iconos_raiz = any(isinstance(o, tuple) and len(o) > 2 for o in opciones)
        menu = MenuGrafcet(self, tam_icono=20 if con_iconos_raiz else estilo.ICONO_MENU)
        marcadas = getattr(self.controlador, "menu_marcadas", set())
        desmarcadas = getattr(self.controlador, "menu_desmarcadas", set())
        exclusivas = getattr(self.controlador, "menu_exclusivas", set())

        def poblar(destino: MenuGrafcet, entradas: list[tuple[str, Any]]) -> None:
            limpias: list[tuple[str, Any]] = []
            for item in entradas:
                if item[0] == "-":
                    if limpias and limpias[-1][0] != "-":
                        limpias.append(item)
                else:
                    limpias.append(item)
            if limpias and limpias[-1][0] == "-":
                limpias.pop()

            grupo_exclusivo: QActionGroup | None = None
            for entrada in limpias:
                texto, accion, *icono = entrada
                if texto == "-":
                    destino.addSeparator()
                    grupo_exclusivo = None
                    continue
                if isinstance(accion, list):
                    tam = 20 if any(len(o) > 2 for o in accion) else estilo.ICONO_MENU
                    sub = MenuGrafcet(texto, destino, tam_icono=tam)
                    destino.addMenu(sub)
                    poblar(sub, accion)
                    grupo_exclusivo = None
                    continue
                a = (
                    destino.addAction(icono[0], texto, accion)
                    if icono
                    else (destino.addAction(texto, accion) if accion is not None else destino.addAction(texto))
                )
                a.setEnabled(accion is not None)
                if texto in exclusivas:
                    if grupo_exclusivo is None:
                        grupo_exclusivo = QActionGroup(destino)
                        grupo_exclusivo.setExclusive(True)
                    a.setCheckable(True)
                    a.setChecked(texto in marcadas)
                    grupo_exclusivo.addAction(a)
                elif texto in marcadas or texto in desmarcadas:
                    a.setCheckable(True)
                    a.setChecked(texto in marcadas)
                    grupo_exclusivo = None
                else:
                    grupo_exclusivo = None

        poblar(menu, opciones)
        menu.normalizar_secciones()
        return menu

    def _barra_zoom(self) -> None:
        """Controles del zoom sobre el dibujo, arriba a la derecha: «−», porcentaje, «+», «Centrar todo» y «Centrar selección».
        Los dos últimos llevan icono y texto; en una ventana estrecha (pantalla partida) solo el icono, con su ayuda. La
        ventana aloja «Mostrar dependencias» en su barra de herramientas."""
        self.barra = _BarraZoom(self)
        self.barra.setObjectName("barraZoom")
        self.barra.setStyleSheet(estilo_barra_zoom())
        lay = QHBoxLayout(self.barra)
        lay.setContentsMargins(4, 3, 4, 3)
        lay.setSpacing(2)
        self.b_menos = QToolButton()
        self.b_menos.setObjectName("pasoZoom")
        self.b_menos.setText("−")
        self.b_menos.setToolTip("Alejar (Ctrl+−)")
        self.b_menos.clicked.connect(self.alejar)
        self.l_zoom = QLabel("100 %")
        self.l_zoom.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.b_mas = QToolButton()
        self.b_mas.setObjectName("pasoZoom")
        self.b_mas.setText("+")
        self.b_mas.setToolTip("Acercar (Ctrl+=)")
        self.b_mas.clicked.connect(self.acercar)
        self.porcentaje_zoom = _ControlZoomPrioritario(self)
        self.b_ajustar = QToolButton()
        self.b_ajustar.setText("Centrar todo")
        self.b_ajustar.setIcon(estilo.icono("ajustar", estilo.TINTA, tam=20))
        self.b_ajustar.setIconSize(QSize(20, 20))
        self.b_ajustar.setToolTip("Centrar todo el dibujo en la ventana (Ctrl+0; en simulación, también doble clic)")
        self.b_ajustar.clicked.connect(self.ajustar)
        self.b_seleccion = QToolButton()
        self.b_seleccion.setText("Centrar selección")
        self.b_seleccion.setIcon(estilo.icono("centrar", estilo.TINTA, tam=20))
        self.b_seleccion.setIconSize(QSize(20, 20))
        self.b_seleccion.setToolTip("Centrar selección: encaja y centra en la ventana lo que hay seleccionado (solo al editar). "
                                    "Sin nada seleccionado, o al simular, no hace nada")
        self.b_seleccion.setEnabled(False)
        self.b_seleccion.clicked.connect(self.centrar_seleccion)
        for b in (self.b_menos, self.b_mas, self.b_ajustar, self.b_seleccion):
            b.setAccessibleName(b.toolTip().split(" (")[0].split(":")[0])
        self.b_dependencias = QToolButton()
        self.b_dependencias.setText("Mostrar dependencias")
        self.b_dependencias.setCheckable(True)
        self.b_dependencias.setChecked(self.dependencias)
        self.b_dependencias.setToolTip("Mostrar dependencias: dibuja los trazos discontinuos que unen una macroetapa con su "
                                       "expansión y una encapsulante con sus recintos. Apagado por defecto; se recuerda")
        self.b_dependencias.clicked.connect(self.mostrar_dependencias)
        for w in (self.b_menos, self.l_zoom, self.b_mas, self.b_ajustar, self.b_seleccion):
            lay.addWidget(w)
        self.barra.elementos = [
            SimpleNamespace(widget=self.b_menos, prioridad=PRIORIDAD_CRITICA, opcional=False),
            SimpleNamespace(widget=self.l_zoom, prioridad=PRIORIDAD_CRITICA, opcional=False),
            SimpleNamespace(widget=self.b_mas, prioridad=PRIORIDAD_CRITICA, opcional=False),
            SimpleNamespace(widget=self.b_ajustar, prioridad=PRIORIDAD_ALTA, opcional=True),
            SimpleNamespace(widget=self.b_seleccion, prioridad=PRIORIDAD_BAJA, opcional=True),
        ]
        self.b_dependencias.setParent(self)
        self.b_dependencias.hide()  # la ventana la aloja en la barra de herramientas
        encuadre.registrar_flotante(self, self.barra, borde="arriba", separacion=estilo.E1)
        self.compactar(False, False)
        self.barra.adjustSize()

    def escalar(self) -> None:
        """Cambió la escala de letra y de controles (pantalla completa o no): la barra del zoom vuelve a medirse con la suya."""
        self.barra.setStyleSheet(estilo_barra_zoom())
        self.barra.layout().invalidate()
        self.barra.adjustSize()
        self.tarjeta_diagnosticos.escalar()
        self._colocar()

    def compactar(self, estrecho: bool, bajo: bool) -> None:
        """Ventana estrecha: «Centrar todo» y «Centrar selección» pasan a solo icono; baja: los controles se quedan en 32 px. Con los
        controles en la cabecera y sin sitio para sus palabras (`solo_iconos`), también solo el icono, con su ayuda."""
        self._estrecho, self._bajo = bool(estrecho), bool(bajo)
        self._estilo_barra(self._estrecho or self._bajo or self._solo_iconos)
        self.barra.layout().invalidate()
        self.barra.adjustSize()
        self._colocar()

    def _estilo_barra(self, iconos: bool) -> None:
        """Los botones de «Centrar» con su texto o solo con su icono, y el recuadro con sus márgenes normales o los compactos."""
        estilo_boton = Qt.ToolButtonStyle.ToolButtonIconOnly if iconos else Qt.ToolButtonStyle.ToolButtonTextBesideIcon
        for b in (self.b_ajustar, self.b_seleccion):
            b.setToolButtonStyle(estilo_boton)
        self._compacta = iconos
        estilo.poner(self.barra, compacta=iconos)
        for hijo in self.barra.findChildren(QWidget):  # (la regla `[compacta="true"] QToolButton` mira a un ascendiente: cada hijo vuelve a aplicarla)
            estilo.repulir(hijo)
        self._margenes_barra()
        self.barra.layout().setSpacing(0 if iconos else 2)

    def solo_iconos(self, on: bool) -> None:
        """Con los controles del zoom en la cabecera y poco sitio: solo iconos y el porcentaje (cada botón con su ayuda). Así el recuadro mide
        lo justo (≈ 160 px) y **nunca impone ancho** a la ventana: con las palabras pedía 242 px más y la ventana no bajaba de 848 px."""
        if bool(on) != self._solo_iconos:
            self._solo_iconos = bool(on)
            self.compactar(self._estrecho, self._bajo)

    def ancho_barra(self, iconos: bool) -> int:
        """Lo que mide el recuadro del zoom con solo iconos o con palabras (se mide una vez por escala con los 5 controles)."""
        clave = (iconos, estilo.ESCALA)
        if clave not in self._anchos_barra:
            ahora = self._compacta
            vis_sel = not self.b_seleccion.isHidden()
            vis_zoom = not self.l_zoom.isHidden()
            self.b_seleccion.setVisible(True)
            self.l_zoom.setVisible(True)
            self._estilo_barra(iconos)
            self.barra.layout().invalidate()
            self.barra.layout().activate()
            self._anchos_barra[clave] = self.barra.layout().totalSizeHint().width()
            self._estilo_barra(ahora)
            self.b_seleccion.setVisible(vis_sel)
            self.l_zoom.setVisible(vis_zoom)
            self.barra.layout().invalidate()
            self.barra.layout().activate()
        return self._anchos_barra[clave]

    def _margenes_barra(self) -> None:
        """Los márgenes del recuadro: apretados si es compacto y, integrado en la cabecera, también arriba y abajo (así sube lo mínimo la
        fila del título y el dibujo conserva su alto)."""
        self.barra.layout().setContentsMargins(*((2, 2, 2, 2) if getattr(self, "_compacta", False) else
                                                 (4, 1, 4, 1) if self.barra_integrada else (4, 3, 4, 3)))

    def integrar_barra(self, diseno: Any = None) -> None:
        """Con `diseno` (un QBoxLayout de la cabecera de la ventana), los controles del zoom se mueven allí y dejan de flotar
        sobre el dibujo (ni lo tapan ni reservan su franja al centrar todo); con None, vuelven a flotar arriba a la derecha.
        La ventana lo pide con la ventana estrecha o baja."""
        if diseno is not None and not self.barra_integrada:
            encuadre.desregistrar_flotante(self, self.barra)
            diseno.addWidget(self.barra, 0, Qt.AlignmentFlag.AlignRight)
            self.barra_integrada = self.barra.integrada = True
        elif diseno is None and self.barra_integrada:
            self.barra.setParent(self)
            self.barra_integrada = self.barra.integrada = False
            encuadre.registrar_flotante(self, self.barra, borde="arriba", separacion=estilo.E1)
            self.solo_iconos(False)  # (flotando sobre el dibujo vuelve a llevar sus palabras)
        else:
            return
        self._margenes_barra()
        self.barra.layout().invalidate()
        self.barra.show()
        self.barra.adjustSize()
        self._colocar()
        if not self.barra_integrada:
            self._recolocar_barra_diferido()
        if not self._manual:
            self.ajustar()

    def _recolocar_barra_diferido(self) -> None:
        """Recoloca `_BarraZoom` tras finalizar los eventos de maquetación pendientes (`Ctrl+F`, cabecera)."""
        QTimer.singleShot(0, self, self._colocar)

    def _ajustes(self) -> QSettings | None:
        """Dónde se recuerda el estado de las dependencias: los `ajustes` propios o, si no hay, los de la ventana que contiene
        la vista (la ventana principal los llama así); sin ninguno, no se recuerda."""
        a = self.ajustes if self.ajustes is not None else getattr(self.window(), "ajustes", None)
        return a if isinstance(a, QSettings) else None

    def _leer_dependencias(self) -> None:
        """Lee la preferencia de dependencias una vez. Si falta, las muestra."""
        a = self._ajustes()
        if a is None or self._dependencias_leidas:
            return
        self._dependencias_leidas = True
        self.dependencias = bool(a.value(CLAVE_DEPENDENCIAS, True, type=bool))
        self.b_dependencias.setChecked(self.dependencias)

    def mostrar_dependencias(self, on: bool) -> None:
        """Muestra u oculta los trazos discontinuos de las dependencias (macroetapa-expansión, encapsulante-recinto), recuerda
        el estado y repinta lo último dibujado. Solo cambia esos trazos: ni la disposición, ni los marcos, ni la selección."""
        self.dependencias, self._dependencias_leidas = bool(on), True
        self.b_dependencias.setChecked(self.dependencias)
        a = self._ajustes()
        if a is not None:
            a.setValue(CLAVE_DEPENDENCIAS, self.dependencias)
            a.sync()
        if self._ultimo is not None:
            self.mostrar(*self._ultimo)

    def borde(self, boton: QToolButton, lugar: str) -> None:
        """Flecha pegada a un borde del dibujo («izquierda», «derecha» o «abajo»): pliega el panel que hay al otro lado."""
        boton.setParent(self)
        boton.setStyleSheet(ESTILO_FLECHA)
        boton.setFixedSize(*((54, 18) if lugar == "abajo" else (18, 54)))
        boton.show()
        self._bordes.append((boton, lugar))
        self._colocar()

    def _colocar(self) -> None:
        w, h = self.width(), self.height()
        vp_w = max(1, self.viewport().width())
        sb = self.verticalScrollBar().width() if self.verticalScrollBar().isVisible() else 0
        sh = self.horizontalScrollBar().height() if self.horizontalScrollBar().isVisible() else 0
        if not self.barra_integrada and not self._colocando_barra:
            self._colocando_barra = True
            try:
                max_barra = max(1, vp_w - 2 * estilo.E2)
                self._estilo_barra(self._estrecho or self._bajo or self._solo_iconos)
                self.b_seleccion.setVisible(bool(self.porcentaje_zoom.visible))
                self.barra.layout().invalidate()
                self.barra.layout().activate()
                if vp_w >= 140:
                    if self.barra.layout().totalSizeHint().width() > max_barra and not self._compacta:
                        self._estilo_barra(True)
                        self.barra.layout().invalidate()
                        self.barra.layout().activate()
                    if self.barra.layout().totalSizeHint().width() > max_barra and self.b_seleccion.isVisibleTo(self.barra):
                        self.b_seleccion.setVisible(False)
                        self.barra.layout().invalidate()
                        self.barra.layout().activate()
                tam = self.barra.layout().totalSizeHint()
                if tam.isValid():
                    self.barra.resize(min(tam.width(), max_barra) if vp_w >= 140 else tam.width(), tam.height())
                encuadre.colocar_flotante(self, self.barra, "arriba_derecha", estilo.E2)
            finally:
                self._colocando_barra = False
        for b, lugar in self._bordes:
            if lugar == "izquierda":
                b.move(0, (h - b.height()) // 2)
            elif lugar == "derecha":
                b.move(w - b.width() - sb, (h - b.height()) // 2)
            else:
                b.move((w - b.width()) // 2, h - b.height() - sh)
            b.raise_()
        if not self.barra_integrada:
            self.barra.raise_()
        encuadre.desregistrar_flotante(self, self.tarjeta_diagnosticos)
        tarjeta = self.tarjeta_diagnosticos
        if self.diagnosticos_abiertos and tarjeta.isVisibleTo(self):
            util = encuadre.zona_util(self, margen=estilo.E2)
            origen_vp = self.viewport().mapTo(self, QPoint(0, 0))
            ancho = min(tarjeta.ancho_ideal(), max(1, util.width()))
            alto_vp = max(1, self.viewport().height())
            max_alto = min(util.height(), max(110, round(alto_vp * 0.40)))
            alto = min(max_alto, max(64, tarjeta.alto_contenido(ancho)), util.height())
            x = origen_vp.x() + util.left()
            y_top = origen_vp.y() + util.top()
            techo_abajo = origen_vp.y() + util.bottom()
            for b, lugar in self._bordes:
                if lugar == "abajo" and b.isVisibleTo(self):
                    if x + ancho > b.x() - 4 and x < b.geometry().right() + 4:
                        techo_abajo = min(techo_abajo, b.y() - 4)
            alto = min(alto, max(64, techo_abajo - y_top + 1))
            y = max(y_top, techo_abajo - alto + 1)
            tarjeta.setGeometry(x, y, ancho, alto)
            tarjeta.ajustar_cabecera()
            tarjeta.raise_()
            encuadre.registrar_flotante(self, tarjeta, borde="abajo", separacion=estilo.E1)

    def actualizar_diagnosticos(
        self,
        visible: bool,
        resumen: str = "",
        vacio: bool = False,
        *,
        errores: int = 0,
        avisos: int = 0,
    ) -> None:
        """Muestra u oculta el panel de errores abierto sobre la pastilla de estado (abajo a la izquierda)."""
        self.diagnosticos_abiertos = bool(visible)
        self.vacio_diagnosticos = bool(visible and vacio)
        self.tarjeta_diagnosticos.actualizar(visible, resumen, vacio, errores=errores, avisos=avisos)
        self._colocar()

    def escala(self) -> float:
        return self.transform().m11()

    def _notificar(self) -> None:
        if self.anclaje is not None:
            self.anclaje.registrar()
        self.l_zoom.setText(f"{round(self.escala() * 100)} %")
        self.zoomCambiado.emit(self.escala())
        self.vista_cambiada.emit()

    def _a_escena(self, c: QPointF) -> QPointF:
        """El punto de la escena que está en el punto `c` de la vista (sin redondear a píxeles)."""
        inversa, _ = self.viewportTransform().inverted()
        return inversa.map(c)

    def _situar(self, p: QPointF, c: QPointF) -> None:
        """Desplaza la vista para que el punto `p` de la escena quede en el punto `c` de la vista (±0,5 px)."""
        q = self.viewportTransform().map(p)
        hb, vb = self.horizontalScrollBar(), self.verticalScrollBar()
        hb.setValue(hb.value() + round(q.x() - c.x()))
        vb.setValue(vb.value() + round(q.y() - c.y()))

    def _base(self) -> QRectF | None:
        """Lo que hay que mantener a la vista: lo dibujado o, si no hay nada, el área mínima de edición."""
        return self._contenido if self._contenido is not None else self.area_minima

    def _actualizar_escena(self, esquina: QPointF | None = None) -> None:
        """La escena es lo dibujado con, a cada lado, lo que cabe en la vista menos `VISIBLE_MIN` px (en unidades del
        dibujo, al zoom actual): así se puede anclar el zoom en cualquier punto y desplazarse hasta el borde sin perder
        del todo el dibujo. Lo que se ve no se mueve aunque la escena cambie de tamaño."""
        base = self._base()
        if base is None:
            return
        esquina = esquina if esquina is not None else self._a_escena(QPointF(0, 0))
        k = self.escala() or 1.0
        vw, vh = self.viewport().width(), self.viewport().height()
        mx, my = max(vw - VISIBLE_MIN, vw // 2) / k, max(vh - VISIBLE_MIN, vh // 2) / k
        visible = QRectF(esquina.x(), esquina.y(), vw / k, vh / k)
        self.scene().setSceneRect(base.adjusted(-mx, -my, mx, my).united(visible))
        self._situar(esquina, QPointF(0, 0))

    def _barras(self) -> None:
        """Las barras de desplazamiento solo cuando el dibujo desborda con zoom manual (edición y simulación)."""
        horizontal, vertical = encuadre.politicas_barras(
            self, self._contenido, manual=self._manual, escala=self.escala() or 1.0, margen=0.0
        )
        self.setHorizontalScrollBarPolicy(horizontal)
        self.setVerticalScrollBarPolicy(vertical)
        self._colocar()

    @staticmethod
    def _unir_rects(rects: list[QRectF]) -> QRectF | None:
        """Une una lista de rectángulos válidos en un único `QRectF`, o devuelve `None` si está vacía."""
        caja: QRectF | None = None
        for r in rects:
            if not r.isNull() and (r.width() > 0 or r.height() > 0):
                caja = QRectF(r) if caja is None else caja.united(r)
        return caja

    def _caja_ids(self, M: dict[str, Any], ids: set[str] | list[str] | tuple[str, ...]) -> QRectF | None:
        """Rectángulo en coordenadas de escena de los elementos indicados por `ids`."""
        M = self._comentarios_simulacion.modelo_dibujado(M)
        objetivo = set(ids)
        if not objetivo:
            return None
        rects: list[QRectF] = []
        for s in M.get("steps", []):
            if s["id"] in objetivo:
                rects.append(QRectF(s["x"] + SX - H, s["y"] - H, 2 * H, 2 * H))
        for m in M.get("macros", []):
            if m["id"] in objetivo:
                rects.append(QRectF(m["x"] + SX - H, m["y"] - H, 2 * H, 2 * H))
        for t in M.get("transitions", []):
            if t["id"] in objetivo:
                rects.append(QRectF(t["x"] + SX - H, t["y"] - H, 2 * H, 2 * H))
        for b in M.get("bars", []):
            if b["id"] in objetivo:
                rects.append(QRectF(b["x"] + SX, b["y"] - 8, max(20.0, float(b.get("ancho", 40))), 16.0))
        if any(p["id"] in objetivo for p in M.get("partials", [])):
            marcos = cajas_parciales(M)
            for p in M.get("partials", []):
                if p["id"] in objetivo and p["id"] in marcos:
                    c = marcos[p["id"]]
                    rects.append(QRectF(c["x0"], c["y0"], c["x1"] - c["x0"], c["y1"] - c["y0"]))
        for c in (*self.cajas_acciones, *self.cajas_ordenes):
            if c.get("id") in objetivo:
                x, y, w, h = c["rect"]
                rects.append(QRectF(x, y, w, h))
        return self._unir_rects(rects)

    def _caja_macro_y_expansion(self, M: dict[str, Any], mid: str) -> QRectF | None:
        """Rectángulo conjunto de la macroetapa `mid` y su parcial de expansión."""
        exp_ids = [
            p["id"] for p in M.get("partials", [])
            if p.get("kind") == "expansion" and p.get("macro") == mid
        ]
        return self._caja_ids(M, {mid, *exp_ids})

    def asegurar_visible(self, r: QRectF | None, margen: int | None = None, conservar_zoom: bool = True) -> bool:
        """Desplaza o ajusta lo mínimo para que `r` quede visible en `zona_util`, sin superar nunca el zoom actual."""
        if r is None or not self.isVisible() or self.viewport().width() < 20 or self.viewport().height() < 20:
            return False
        m = estilo.E4 if margen is None else int(margen)
        movido = encuadre.asegurar_visible(self, r, conservar_zoom=conservar_zoom, margen=m)
        if movido:
            self._manual = True
            self._origen = False
            self._barras()
            self._actualizar_escena()
            self._notificar()
        return movido

    def asegurar_encuadre_simulacion(
        self,
        activas: list[str] | tuple[str, ...] | set[str] | None = None,
        permitir_activas: bool = False,
    ) -> None:
        """Al entrar a simulación, asegura que el dibujo entero (si cabe) o las etapas activas queden a la vista."""
        if self._contenido is None or not self.isVisible():
            return
        if self.viewport().width() <= 1 or self.viewport().height() <= 1:
            return
        self._barras()
        vp = self.viewport().rect()
        en_vp = self.mapFromScene(self._contenido).boundingRect()
        if en_vp.width() <= vp.width() and en_vp.height() <= vp.height():
            if vp.contains(en_vp):
                self._notificar()
                return
            util0 = encuadre.zona_util(self, margen=0)
            m = estilo.E2 if (en_vp.width() + 2 * estilo.E2 <= util0.width()
                              and en_vp.height() + 2 * estilo.E2 <= util0.height()) else 0
            util = encuadre.zona_util(self, margen=m)
            if en_vp.width() <= util.width() and en_vp.height() <= util.height():
                self.asegurar_visible(self._contenido, margen=m, conservar_zoom=True)
            else:
                dx = 0.0
                if en_vp.left() < vp.left():
                    dx = float(en_vp.left() - vp.left())
                elif en_vp.right() > vp.right():
                    dx = float(en_vp.right() - vp.right())
                dy = 0.0
                if en_vp.top() < vp.top():
                    dy = float(en_vp.top() - vp.top())
                elif en_vp.bottom() > vp.bottom():
                    dy = float(en_vp.bottom() - vp.bottom())
                if abs(dx) >= 0.5 or abs(dy) >= 0.5:
                    self._actualizar_escena()
                    self._situar(self._contenido.center(), QPointF(en_vp.center()) - QPointF(dx, dy))
            self._barras()
            self._notificar()
            return
        if (permitir_activas or not vp.intersects(en_vp)) and activas and self._ultimo is not None:
            caja_act = self._caja_ids(self._ultimo[0], set(activas))
            if caja_act is not None:
                self.asegurar_visible(caja_act.adjusted(-16, -16, 16, 16), conservar_zoom=True)
        self._barras()
        self._notificar()

    def _al_origen(self) -> None:
        """Al abrir un documento en edición, centra lo dibujado sin superar 100 %; vacío, queda arriba a la izquierda."""
        if self._contenido is None:
            base = self.area_minima
            if base is not None:
                self.resetTransform()
                self._actualizar_escena()
                self._situar(base.adjusted(-14, -14, 14, 14).topLeft(), QPointF(0, 0))
            self._origen_pendiente = False
            return
        if not self.isVisible() or self.viewport().width() < 40 or self.viewport().height() < 40:
            self._origen_pendiente = True
            return
        self._origen_pendiente = False
        util = encuadre.zona_util(self, margen=estilo.E4)
        k_fit = min(
            util.width() / max(1.0, self._contenido.width()),
            util.height() / max(1.0, self._contenido.height()),
            1.0,
        )
        if k_fit >= encuadre.ZOOM_MIN_ENCUADRE:
            encuadre.encajar_en_zona_util(self, self._contenido, margen=estilo.E4, zoom_max=1.0)
        else:
            # Dibujo demasiado extenso para encajar entero (< 20 %): abrir al 100 % centrado arriba
            self.resetTransform()
            self._actualizar_escena()
            self._situar(
                QPointF(self._contenido.center().x(), self._contenido.top()),
                QPointF(util.center().x(), float(util.top())),
            )
        self._barras()
        self._actualizar_escena()
        self._notificar()

    def mostrar(self, M: dict[str, Any], S: dict[str, Any], sel: set[str] | None = None,
                marcados: set[str] | None = None, naranja: set[str] | None = None, solo_realces: bool = False) -> None:
        """Dibuja `M` con el estado `S`. Con `solo_realces` (un paso del parpadeo, en edición) solo se aplica a la escena lo que cambia, sin
        retirar las marcas provisionales de un gesto en curso ni reencajar la vista."""
        self._leer_dependencias()
        if self.controlador is None and sel is None: sel = self.seleccion_navegacion
        self._ultimo = (M, S, sel, marcados, naranja)
        escena = self.scene()
        incremental = isinstance(escena, EscenaIncremental)  # (en edición y en simulación)
        if incremental:
            from .escena.modelo_visual import construir
            comentarios = self._comentarios_simulacion if self.controlador is None else None
            pintura_ed = self._pintura_edicion if (self.controlador is not None and not S) else None
            mv = construir(M, S, sel, marcados, naranja, self.dependencias,
                           comentarios=comentarios, pintura=self._pintura_simulacion,
                           pintura_edicion=pintura_ed)
            if solo_realces:
                escena.aplicar(mv)
                self.dibujado = (M, self.huella_estado(S))
                self.cajas_acciones, self.uniones_acciones, self.cajas_ordenes = mv.cajas, mv.uniones, mv.ordenes
                if self.navegacion and self.navegacion.parcial.currentData():
                    self.navegacion.filtrar()  # (con un filtro puesto, los realces nuevos también lo cumplen)
                r = escena.itemsBoundingRect()
                self._contenido = r if not r.isEmpty() else None
                return
            self._quitar_provisionales()
        self._vaciar_provisionales()
        self.uniones_acciones = []
        self.cajas_ordenes = []
        if incremental:
            escena.aplicar(mv)
            self.cajas_acciones, self.uniones_acciones, self.cajas_ordenes = mv.cajas, mv.uniones, mv.ordenes
        else:
            self.cajas_acciones = dibujar(self.scene(), M, S, sel, marcados, naranja, self.uniones_acciones, self.cajas_ordenes,
                                          self.dependencias)
        self.dibujado = (M, self.huella_estado(S))
        if self.navegacion:
            self.navegacion.actualizar(M, S)
        r = self.scene().itemsBoundingRect()
        self._contenido = r if not r.isEmpty() else None
        self._actualizar_seleccion()
        firma = self._firma_vista() if self.controlador is None else None
        if firma is not None and firma == self._firma_encuadre:
            pass  # al simular, si lo dibujado y la vista no cambian, el encuadre es el de antes (rehacerlo repinta y renotifica)
        else:
            self._actualizar_escena()
            if not self._manual:
                self.ajustar()
            elif self._origen:
                self._al_origen()
            self._firma_encuadre = self._firma_vista() if self.controlador is None else None
        if self._manual:
            self._barras()  # lo dibujado cambió: puede haber dejado de caber, o de sobrar la barra
        if self.controlador is not None:
            ids_actuales = (
                {s["id"] for s in M.get("steps", [])}
                | {m["id"] for m in M.get("macros", [])}
                | {t["id"] for t in M.get("transitions", [])}
                | {b["id"] for b in M.get("bars", [])}
                | {p["id"] for p in M.get("partials", [])}
                | {a["id"] for s in M.get("steps", []) for a in s.get("actions", [])}
                | {d["id"] for d in M.get("draftActions", [])}
            )
            macros_actuales = {m["id"] for m in M.get("macros", [])}
            sel_tuple = tuple(sorted(sel or ()))
            marcados_actuales = set(naranja or ()) | set(marcados or ())
            pulsando = (
                bool(QApplication.mouseButtons() & (Qt.MouseButton.LeftButton | Qt.MouseButton.MiddleButton))
                or bool(getattr(self.controlador, "_arrastre", False))
                or self._pan is not None
            )
            if self._ids_previos is not None and not pulsando:
                nuevas_macros = macros_actuales - self._macros_previos
                nuevos_ids = ids_actuales - self._ids_previos
                nuevos_marcados = marcados_actuales - self._marcados_previos
                if nuevas_macros:
                    cajas = [c for mid in nuevas_macros if (c := self._caja_macro_y_expansion(M, mid)) is not None]
                    caja = self._unir_rects(cajas)
                    if caja is not None:
                        self.asegurar_visible(caja.adjusted(-16, -16, 16, 16), conservar_zoom=False)
                elif nuevos_ids:
                    obj = {i for i in (sel or set()) if i in nuevos_ids} or nuevos_ids
                    caja = self._caja_ids(M, obj)
                    if caja is not None:
                        self.asegurar_visible(caja, conservar_zoom=True)
                elif sel and sel_tuple != self._sel_previa:
                    caja = self._caja_ids(M, sel)
                    if caja is not None:
                        self.asegurar_visible(caja, conservar_zoom=True)
                elif nuevos_marcados:
                    caja = self._caja_ids(M, nuevos_marcados)
                    if caja is not None:
                        self.asegurar_visible(caja, conservar_zoom=True)
            self._ids_previos = ids_actuales
            self._macros_previos = macros_actuales
            self._sel_previa = sel_tuple
            self._marcados_previos = marcados_actuales
        else:
            self._ids_previos = None
            self._macros_previos = set()
            self._sel_previa = ()
            self._marcados_previos = set()
        self.vista_cambiada.emit()

    @staticmethod
    def huella_estado(S: dict[str, Any]) -> dict[str, Any]:
        """Lo que del estado de la simulación cambia el dibujo (el reloj y la traza se muestran fuera de él). Sin copia profunda: cada
        `Vista.state()` da objetos nuevos y el motor no cambia en el sitio los que comparte (ni nadie cambia el estado que recibe); lo prueban
        SESC86 y SESC87."""
        return {k: v for k, v in S.items() if k not in ("time", "timeUs", "trace", "nextEvent", "nextEventUs")}

    def _firma_vista(self) -> tuple[Any, ...]:
        """Todo de lo que depende el encuadre automático: lo dibujado, el tamaño de la vista, su zoom y su estado."""
        c, a = self._contenido, self.area_minima
        rect = lambda r: None if r is None else (r.x(), r.y(), r.width(), r.height())  # noqa: E731
        v = self.viewport()
        return (rect(c), rect(a), v.width(), v.height(), self.isVisible(), self._manual, self._origen, self.transform().m11())

    def _quitar_provisionales(self) -> None:
        """Las marcas provisionales (lazo, imán, destino, cajas rojas, anclas) viven en la escena fuera del modelo visual: el dibujo
        completo las destruía con `clear`; aquí se retiran a mano."""
        for it in [*self._marcas, self.goma, self.cuadro, self.iman, self.destino, *self.prohibidos]:
            self._retirar_provisional(it)
        self._vaciar_provisionales()

    def guardar_encuadre(self) -> tuple:
        """Fija el zoom y un punto en coordenadas de pantalla durante un cambio de paneles/modo."""
        estado = (self.transform(), self._a_escena(QPointF(0, 0)), self.viewport().mapToGlobal(QPoint(0, 0)))
        self._manual, self._origen, self._encuadrando = True, False, None
        return estado

    def restaurar_encuadre(self, estado: tuple) -> None:
        transformacion, punto, pantalla = estado
        self._manual, self._origen, self._encuadrando = True, False, None
        self.setTransform(transformacion)
        self._barras()
        self._actualizar_escena()
        local = QPointF(self.viewport().mapFromGlobal(pantalla))
        k = self.escala() or 1.0
        visible = QRectF(punto.x() - local.x() / k, punto.y() - local.y() / k,
                         self.viewport().width() / k, self.viewport().height() / k)
        self.scene().setSceneRect(self.sceneRect().united(visible.adjusted(-1, -1, 1, 1)))
        self._situar(punto, local)
        self._notificar()

    def ajustar(self) -> None:
        """«Centrar todo»: encaja y centra lo dibujado (no el área mínima vacía de edición), con un margen y, arriba, el alto
        de los controles del zoom de más (para que no tapen el dibujo). Al editar, el zoom queda manual; al simular, vuelve a
        ajustarse solo con cada cambio de tamaño del dibujo."""
        self._manual = self.controlador is not None  # al editar, el zoom no se recoloca solo
        self._origen = False
        self._ajuste_pendiente = not self.isVisible()
        self._barras()
        self._encajar(self._base(), reservar_barra=True)
        if self._manual and self.controlador is not None:
            # al editar, las barras se decidieron con el zoom de antes: con el nuevo puede sobrar una (al pasar de una ventana grande a una
            # pequeña quedaba una barra vertical inútil hasta el siguiente Play/Stop) o hacer falta otra; se revisan y, si cambian, se reencaja
            antes = (self.horizontalScrollBarPolicy(), self.verticalScrollBarPolicy())
            self._barras()
            if (self.horizontalScrollBarPolicy(), self.verticalScrollBarPolicy()) != antes:
                self._encajar(self._base(), reservar_barra=True)

    def _caja_seleccion(self) -> QRectF | None:
        """El rectángulo de la selección del controlador (`caja_seleccion`, con las cajas de lo seleccionado), o None si no hay
        controlador (al simular) ni selección."""
        caja = getattr(self.controlador, "caja_seleccion", None)
        r = caja() if callable(caja) else None
        return r if r is not None and not r.isEmpty() else None

    def _actualizar_seleccion(self) -> None:
        self.b_seleccion.setEnabled(self._caja_seleccion() is not None)

    def centrar_seleccion(self) -> None:
        """«Centrar selección»: encuadra (`encuadrar`) lo que hay seleccionado; sin selección, no hace nada."""
        r = self._caja_seleccion()
        if r is not None:
            self.encuadrar(r)

    def encuadrar(self, r: QRectF) -> None:
        """«Encuadrar» (la expansión de una macroetapa, un recinto…): encaja y centra en la vista el rectángulo `r` de la escena,
        con el mismo margen y el mismo tope de zoom (`ZOOM_AJUSTE_MAX`) que «Centrar todo». El zoom queda manual, también al
        simular: la vista se queda donde se ha puesto hasta «Centrar todo»."""
        self._manual = True
        self._origen = False
        self._barras()
        self._encajar(r)
        self._encuadrando = r  # (al avisar de lo encuadrado, la ventana puede recolocar sus paneles y cambiar el tamaño de la vista)
        QTimer.singleShot(0, self, self._terminar_encuadre)

    def _terminar_encuadre(self) -> None:
        self._encuadrando = None

    def _encajar(self, r: QRectF | None, reservar_barra: bool = False) -> None:
        """Pone el zoom que hace caber `r` con `MARGEN_AJUSTE` alrededor (sin pasar de `ZOOM_AJUSTE_MAX`) y lo centra. Con
        `reservar_barra`, arriba se deja además el alto de los controles del zoom, que están encima del dibujo."""
        if r is None or r.width() <= 0 or r.height() <= 0:
            return
        vw, vh = self.viewport().width(), self.viewport().height()
        arriba = MARGEN_AJUSTE + (self.barra.height() if reservar_barra and not self.barra_integrada else 0)
        k = min(max(vw - 2 * MARGEN_AJUSTE, 1) / r.width(), max(vh - arriba - MARGEN_AJUSTE, 1) / r.height(), ZOOM_AJUSTE_MAX)
        self.resetTransform()
        self.scale(k, k)
        self._actualizar_escena()
        self._situar(r.center(), QPointF(self.viewport().width() / 2,
                                          (arriba + self.viewport().height() - MARGEN_AJUSTE) / 2))
        self._notificar()

    def zoom(self, factor: float, ancla: QPointF | None = None) -> None:
        """Zoom manual: queda fijo hasta «Centrar todo» o doble clic. El punto de la vista `ancla` (por defecto el
        centro) no se mueve: el que tiene debajo del dibujo sigue debajo."""
        self.cerrar_selector()
        k = min(max(self.escala() * factor, ZOOM_MIN), ZOOM_MAX) / self.escala()
        self._manual = True
        self._origen = False
        c = ancla if ancla is not None else QPointF(self.viewport().width() / 2, self.viewport().height() / 2)
        p = self._a_escena(c)
        self.scale(k, k)
        self._actualizar_escena()
        self._barras()  # evaluar políticas tras cambiar la escala para no ir un paso por detrás
        self._situar(p, c)
        self._notificar()

    def abrir_selector(self, rect: Any, opciones: list[tuple[Any, ...]], actual: str, al_elegir: Any) -> None:
        """Un desplegable abierto sobre el rectángulo `rect` (x, y, ancho, alto del dibujo) con las `opciones` (texto, dato, habilitada[, papel: se
        pinta a la derecha]). Va **dentro** de la caja de la acción: mide a lo sumo su ancho interior a la escala de la vista (lo que pide su opción
        más larga, si cabe); un nombre que no cabe se acorta con «…» y su ayuda emergente lo da entero. Cerrado muestra la variable actual o, si no
        hay, el marcador «Elija la variable…» (no es una opción; con poco sitio, uno más corto, ver `MARCADORES_SELECTOR`). Elegir una llama a
        `al_elegir(dato)` y cierra. Esc, un clic fuera, desplazar o hacer zoom lo cierran sin cambiar nada."""
        self.cerrar_selector()
        x, y, w, h = rect
        r = self.mapFromScene(QRectF(x, y, w, h)).boundingRect()
        cb = SelectorAccion(self.viewport())
        cb.setAccessibleName("Variable de la acción")
        for texto, dato, habilitada, *papel in opciones:
            cb.addItem(texto, dato)
            if papel and papel[0]:
                cb.setItemData(cb.count() - 1, papel[0], ROL_PAPEL)
            if not habilitada:
                cb.model().item(cb.count() - 1).setEnabled(False)
        cb.setStyleSheet(f"QComboBox {{ padding:0 2px 0 {SELECTOR_PAD_IZQ}px; }} QComboBox:focus {{ padding:0 1px 0 {SELECTOR_PAD_IZQ - 1}px; }} "
                         f"QComboBox::drop-down {{ width:{SELECTOR_FLECHA}px; }}")
        cb.setFixedHeight(estilo.ALTO_CONTROL)
        # El cuadro sigue a la acción a la escala de la vista, pero nunca mide menos que ella a zoom 100 %: alejando se queda de ese ancho (sobresale de la
        # acción, alineado a su izquierda) para poder leerse. La letra es siempre la de la interfaz.
        margen = max(2, round(2 * max(self.escala(), 1.0)))  # (el trazo de la caja)
        interior = max(SELECTOR_FLECHA, round(w * max(self.escala(), 1.0)) - 2 * margen)
        fm = cb.fontMetrics()
        util = interior - SELECTOR_PAD_IZQ - SELECTOR_FLECHA - 4  # (borde y foco)
        marcador = next((m for m in MARCADORES_SELECTOR if fm.horizontalAdvance(m) <= util), MARCADORES_SELECTOR[-1])
        cb.setPlaceholderText(actual or marcador)
        cb.setCurrentIndex(cb.findData(actual) if actual else -1)
        texto_actual = cb.currentText() if actual else ""
        pide = max([fm.horizontalAdvance(cb.itemText(i)) for i in range(cb.count())] + [0 if actual else fm.horizontalAdvance(marcador)]) + SELECTOR_PAD_IZQ + SELECTOR_FLECHA + 4
        cb.setMinimumWidth(0)
        ancho = max(SELECTOR_FLECHA, min(interior, pide))
        cb.setToolTip(texto_actual if texto_actual and fm.horizontalAdvance(texto_actual) > ancho - SELECTOR_PAD_IZQ - SELECTOR_FLECHA - 4
                      else "Variable de la acción")
        cb.setGeometry(r.left() + margen, r.center().y() - estilo.ALTO_CONTROL // 2, ancho, estilo.ALTO_CONTROL)
        cb.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        cb.setMinimumContentsLength(1)
        cb.view().setMinimumWidth(0)  # (la lista mide lo que el cuadro: `showPopup`; el nombre largo se acorta con «…» y su ayuda lo da entero)

        def elegido(i: int) -> None:
            dato = cb.itemData(i)
            self.cerrar_selector()
            if dato:
                al_elegir(dato)
        cb.activated.connect(elegido)
        cb.cerrado.connect(self.cerrar_selector)
        self._selector = cb
        cb.show()
        cb.raise_()
        cb.setFocus(Qt.FocusReason.OtherFocusReason)
        QTimer.singleShot(0, cb, lambda: cb.showPopup() if self._selector is cb and cb.isVisible() else None)

    def cerrar_selector(self) -> None:
        """Quita el desplegable de la acción, si hay uno."""
        cb, self._selector = getattr(self, "_selector", None), None
        if cb is not None:
            cb.hide()
            cb.deleteLater()

    def scrollContentsBy(self, dx: int, dy: int) -> None:  # noqa: N802
        if getattr(self, "_selector", None) is not None:
            self.cerrar_selector()  # (el desplegable va sobre la acción: si el dibujo se mueve, se cierra)
        super().scrollContentsBy(dx, dy)
        self.vista_cambiada.emit()

    def acercar(self) -> None:
        self.zoom(ZOOM_PASO)

    def alejar(self) -> None:
        self.zoom(1 / ZOOM_PASO)

    def showEvent(self, event: Any) -> None:  # noqa: N802
        """Al mostrarse (ya dentro de su ventana) lee el estado guardado de las dependencias, si no lo había leído, y repinta."""
        super().showEvent(event)
        if self._ajuste_pendiente:
            self.ajustar()
        antes = self.dependencias
        self._leer_dependencias()
        if self.dependencias != antes and self._ultimo is not None:
            self.mostrar(*self._ultimo)

        self.anclaje.conectar()
        if self._origen_pendiente and self._origen:
            self._al_origen()

    def resizeEvent(self, event: Any) -> None:  # noqa: N802
        """Con zoom manual conserva el punto respecto a la ventana, incluso si la vista cambia de origen."""
        anclaje = self.anclaje
        corrigiendo = anclaje.corrigiendo if anclaje is not None else False
        if anclaje is not None:
            anclaje.corrigiendo = True
        try:
            esquina = self._a_escena(QPointF())
            super().resizeEvent(event)
            if (self._ajuste_pendiente and self.isVisible()) or not self._manual:
                self.ajustar()  # REQ-SIM-03: sin zoom manual se sigue reencajando.
            else:
                self._barras()
                self._actualizar_escena(esquina)
                if self._encuadrando is not None:
                    self._encajar(self._encuadrando)
        finally:
            if anclaje is not None:
                anclaje.corrigiendo = corrigiendo
                if not corrigiendo:
                    anclaje.restaurar(forzar=True)
        if self._origen_pendiente and self._origen and self.isVisible() and self.viewport().width() >= 40:
            self._al_origen()
        self._colocar()
        self.vista_cambiada.emit()

    def wheelEvent(self, event: Any) -> None:  # noqa: N802
        """Ctrl + rueda acerca o aleja anclado al puntero, y el pellizco de un panel táctil también; la rueda sola desplaza en
        vertical, Mayús + rueda en horizontal y el gesto de dos dedos de un panel táctil, en los dos ejes (`modo_rueda`)."""
        self._origen = False
        if modo_rueda(event) == "zoom":
            if (f := factor_zoom_rueda(event)) != 1.0:
                self.zoom(f, event.position())
            event.accept()
            return
        dx, dy = desplazamiento_rueda(event)
        if dx or dy:
            self._manual = True  # mover la vista a mano: ya no se reencaja sola (como arrastrar con el botón central)
            self._barras()
            h, v = self.horizontalScrollBar(), self.verticalScrollBar()
            h.setValue(h.value() - dx)
            v.setValue(v.value() - dy)
        event.accept()

    def mouseDoubleClickEvent(self, event: Any) -> None:  # noqa: N802
        if self.controlador is not None:
            if self._evento("doble", event):
                return
        else:
            self.ajustar()

    def dragEnterEvent(self, event: Any) -> None:  # noqa: N802
        if self.controlador is not None and event.mimeData().hasText():
            event.acceptProposedAction()

    def dragMoveEvent(self, event: Any) -> None:  # noqa: N802
        if self.controlador is not None and event.mimeData().hasText():
            libre = True
            if hasattr(self.controlador, "sobrevolar"):  # una acción que se acerca a otra: el lado donde se pegaría
                libre = self.controlador.sobrevolar(event.mimeData().text(), self.mapToScene(event.position().toPoint()))
            if libre is False:  # encima de otro elemento: el cursor de prohibido, y no se puede soltar
                event.ignore()
            else:
                event.acceptProposedAction()

    def dragLeaveEvent(self, event: Any) -> None:  # noqa: N802
        self.marcar_iman(None)
        self.marcar_destino(None)
        self.marcar_prohibido(None)
        super().dragLeaveEvent(event)

    def dropEvent(self, event: Any) -> None:  # noqa: N802
        """Un elemento arrastrado desde la paleta se coloca donde se suelta."""
        self.marcar_iman(None)
        self.marcar_destino(None)
        self.marcar_prohibido(None)
        if self.controlador is not None and event.mimeData().hasText():
            self.controlador.colocar(event.mimeData().text(), self.mapToScene(event.position().toPoint()))
            event.acceptProposedAction()

    def centrar_en(self, p: QPointF) -> None:
        self.centerOn(p)

    def centrar_si_fuera(self, p: QPointF) -> bool:
        """Lleva a la vista el punto si queda fuera de la zona útil; devuelve si se desplazó."""
        return self.asegurar_visible(QRectF(p.x() - H, p.y() - H, 2 * H, 2 * H), conservar_zoom=True)


def imagen(M: dict[str, Any], S: dict[str, Any], escala: float = 2.0, dependencias: bool = False) -> QImage:
    """El dibujo como imagen (para pruebas y para guardar una figura)."""
    scene = QGraphicsScene()
    dibujar(scene, M, S, dependencias=dependencias)
    r = scene.itemsBoundingRect().adjusted(-14, -14, 14, 14)
    img = QImage(max(1, int(r.width() * escala)), max(1, int(r.height() * escala)), QImage.Format.Format_ARGB32)
    img.fill(QColor(COL["panel"]))
    p = QPainter(img)
    p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
    scene.render(p, QRectF(0, 0, img.width(), img.height()), r)
    p.end()
    return img
