"""Fuente única de textos visibles, formato numérico, elisión y glosario de la interfaz."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from fractions import Fraction
import math
import re
from typing import Any, Iterable

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QFontMetrics, QFontMetricsF
from PySide6.QtWidgets import QAbstractButton, QLabel, QWidget

from grafcet.timeutil import DURATION_UNIT

from . import estilo

# Vocabulario de la interfaz. Los nombres de señales de los protocolos se muestran tal como llegan.
_TIPOS = {"bool": "Booleana", "int": "Entera", "decimal": "Decimal", "duration": "Duración"}

TERMINOS: dict[str, Any] = {
    "tipos": _TIPOS,
    "tipos_cortos": _TIPOS,
    "papeles": {
        "input": "Entrada",
        "output": "Salida",
        "internal": "Memoria",
    },
    "papeles_plural": {
        "input": "Entradas",
        "output": "Salidas",
        "internal": "Memorias",
    },
    "acciones": {
        "eliminar": "Eliminar",
        "quitar": "Quitar",
    },
    "teclas": {
        "intro": "Intro",
        "mayus": "Mayús",
        "supr": "Supr",
        "retroceso": "Retroceso",
        "esc": "Esc",
        "ctrl": "Ctrl",
    },
    "puntuacion": {
        "elipsis": "…",
        "separador_decimal": ",",
    },
    "campos": {
        "variable_accion": "Variable",
        "id_esclavo": "Esclavo ID",
        "desplazamiento": "Desplazamiento",
        "predeterminado": "predeterminado",
    },
    "tratamiento": "tú",
    "prohibidos": ("Shift", "Enter", "Del", "Backspace", "...", "usted", "ustedes"),
}

_RE_NUMERO = re.compile(r"^[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)$")
_RE_DURACION = re.compile(rf"^\s*([+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+))\s*({DURATION_UNIT})?\s*$")


def termino(categoria: str, clave: str, por_defecto: str = "") -> str:
    """Devuelve un término del glosario `TERMINOS`."""
    grupo = TERMINOS.get(categoria)
    if isinstance(grupo, dict) and clave in grupo:
        return str(grupo[clave])
    return por_defecto


def nombre_tipo(tipo: str | dict[str, Any], *, corto: bool = False) -> str:
    """Nombre visible de un tipo de variable desde `TERMINOS`."""
    clave = tipo.get("kind", "") if isinstance(tipo, dict) else str(tipo)
    tabla = "tipos_cortos" if corto else "tipos"
    base = termino(tabla, clave.strip().lower(), str(clave))
    # «Decimal» es el de 2 decimales, el único que se ofrece (decisiones 3 y 15); otra precisión, de un fichero antiguo,
    # se distingue con su número: «Decimal (3)».
    if isinstance(tipo, dict) and clave == "decimal" and "scale" in tipo and tipo["scale"] != 2:
        return f"{base} ({tipo['scale']})"
    return base


def atajo_visible(atajo: str) -> str:
    """Rótulo de un atajo. La secuencia que entiende Qt conserva sus nombres técnicos."""
    claves = {"Shift": "mayus", "Enter": "intro", "Return": "intro", "Del": "supr", "Backspace": "retroceso"}
    return "+".join(termino("teclas", claves.get(parte, parte.lower()), parte) for parte in atajo.split("+"))


def _resolver_metricas(
    fm: QFontMetrics | QFontMetricsF | QFont | QWidget | None,
    widget: QWidget | None,
) -> tuple[QFontMetrics | QFontMetricsF, QWidget | None]:
    if isinstance(fm, QWidget):
        destino = fm if widget is None else widget
        return fm.fontMetrics(), destino
    if isinstance(fm, (QFontMetrics, QFontMetricsF)):
        return fm, widget
    if isinstance(fm, QFont):
        return QFontMetrics(fm), widget
    if widget is not None:
        return widget.fontMetrics(), widget
    return QFontMetrics(estilo.fuente()), None


def elidir(
    nombre: str,
    ancho: int,
    fm: QFontMetrics | QFontMetricsF | QFont | QWidget | None = None,
    *,
    widget: QWidget | None = None,
    modo: Qt.TextElideMode = Qt.TextElideMode.ElideMiddle,
) -> str:
    """Elide `nombre` por el centro si supera `ancho` px y pone el nombre entero en `toolTip` si hay widget."""
    texto = "" if nombre is None else str(nombre)
    metricas, destino = _resolver_metricas(fm, widget)
    if destino is not None:
        destino.setToolTip(texto)
    if not texto or ancho <= 0:
        return ""
    if metricas.horizontalAdvance(texto) <= ancho:
        return texto
    return metricas.elidedText(texto, modo, int(ancho))


def elidir_con_ayuda(
    nombre: str,
    ancho: int,
    fm: QFontMetrics | QFontMetricsF | QFont | None = None,
    *,
    modo: Qt.TextElideMode = Qt.TextElideMode.ElideMiddle,
) -> tuple[str, str]:
    """Devuelve `(texto_elidido, ayuda_completa)` para celdas o listas sin widget directo."""
    texto = "" if nombre is None else str(nombre)
    return elidir(texto, ancho, fm, modo=modo), texto


def aplicar_elision(
    widget: QWidget,
    nombre: str,
    ancho: int | None = None,
    *,
    modo: Qt.TextElideMode = Qt.TextElideMode.ElideMiddle,
) -> str:
    """Actualiza el texto elidido y el `toolTip` completo de `widget`."""
    disponible = widget.width() if ancho is None else int(ancho)
    corto = elidir(nombre, disponible, widget.fontMetrics(), widget=widget, modo=modo)
    if isinstance(widget, (QLabel, QAbstractButton)):
        widget.setText(corto)
    return corto


def _limpiar_decimal(dec: Decimal, decimales: int | None) -> str:
    if decimales is not None:
        cuant = Decimal(1) if decimales <= 0 else Decimal("1." + "0" * decimales)
        dec = dec.quantize(cuant, rounding=ROUND_HALF_UP)
        texto = format(dec, "f")
    else:
        texto = format(dec, "f")
        if "." in texto:
            texto = texto.rstrip("0").rstrip(".")
    if texto in ("-0", "-0.0", ""):
        texto = "0"
    elif texto.startswith("-0.") and Decimal(texto) == 0:
        texto = texto[1:]
    sep = TERMINOS["puntuacion"]["separador_decimal"]
    return texto.replace(".", sep)


def _a_decimal(valor: int | float | Decimal | Fraction | str) -> Decimal:
    if isinstance(valor, Decimal):
        return valor
    if isinstance(valor, int):
        return Decimal(valor)
    if isinstance(valor, float):
        if not math.isfinite(valor):
            return Decimal(0)
        return Decimal(f"{valor:.15g}")
    if isinstance(valor, Fraction):
        return Decimal(valor.numerator) / Decimal(valor.denominator)
    limpio = valor.strip().replace(",", ".")
    return Decimal(limpio)


def numero(
    valor: bool | int | float | Decimal | Fraction | str,
    decimales: int | None = None,
) -> str:
    """Formatea un número siempre con coma decimal y sin ceros ni ruido binario innecesarios."""
    if isinstance(valor, bool):
        return "1" if valor else "0"
    if isinstance(valor, str):
        texto = valor.strip()
        if not _RE_NUMERO.match(texto):
            return texto
        try:
            return _limpiar_decimal(_a_decimal(texto), decimales)
        except InvalidOperation:
            return texto
    if isinstance(valor, int):
        return _limpiar_decimal(Decimal(valor), decimales)
    if isinstance(valor, Fraction) and decimales is None:
        exacto = _decimal_exacto_fraccion(valor)
        if exacto is not None:
            return _limpiar_decimal(exacto, None)
        return _limpiar_decimal(_a_decimal(valor), 6)
    return _limpiar_decimal(_a_decimal(valor), decimales)


def _decimal_exacto_fraccion(frac: Fraction) -> Decimal | None:
    d = frac.denominator
    exp2 = 0
    while d % 2 == 0:
        d //= 2
        exp2 += 1
    exp5 = 0
    while d % 5 == 0:
        d //= 5
        exp5 += 1
    if d != 1:
        return None
    escala = max(exp2, exp5)
    if escala > 12:
        return None
    factor = 10**escala
    entero = (frac.numerator * factor) // frac.denominator
    return Decimal(entero) / Decimal(factor)


def duracion(
    s: int | float | Decimal | Fraction | str,
    *,
    decimales: int | None = None,
    unidad: str = "s",
) -> str:
    """Formatea una duración en segundos (o cadena con unidad) usando coma decimal y espacio."""
    if isinstance(s, str):
        coinc = _RE_DURACION.match(s)
        if coinc is None:
            return s.strip()
        num_txt, sufijo = coinc.groups()
        unidad_txt = sufijo.lower() if sufijo else ("s" if unidad == "auto" else unidad)
        if unidad_txt == "us":
            unidad_txt = "µs"
        if unidad_txt == "μs":
            unidad_txt = "µs"
        return f"{numero(num_txt, decimales=decimales)} {unidad_txt}"

    valor_dec = _a_decimal(s)
    # Redondeo al microsegundo evita artefactos binarios de float (0.1 + 0.2 -> 0,3 s).
    micros = int((valor_dec * Decimal(1_000_000)).to_integral_value(rounding=ROUND_HALF_UP))
    valor_s = Fraction(micros, 1_000_000)

    unidad_final = unidad
    if unidad == "auto":
        abs_s = abs(valor_s)
        if 0 < abs_s < Fraction(1, 1_000):
            unidad_final = "µs"
        elif Fraction(1, 1_000) <= abs_s < 1:
            unidad_final = "ms"
        else:
            unidad_final = "s"

    escala_unidad = {"s": 1, "ms": 1_000, "µs": 1_000_000, "μs": 1_000_000, "us": 1_000_000}.get(
        unidad_final,
        1,
    )
    valor_mostrar = valor_s * escala_unidad
    if unidad_final in ("us", "μs"):
        unidad_final = "µs"
    return f"{numero(valor_mostrar, decimales=decimales)} {unidad_final}"


def _capitalizar_primera(texto: str) -> str:
    if not texto:
        return ""
    return texto[0].upper() + texto[1:]


def _empieza_por_sonido_i(frase: str) -> bool:
    limpia = frase.lstrip().lower()
    if limpia.startswith("i"):
        return True
    if len(limpia) >= 3 and limpia.startswith("hi") and limpia[2] not in "aeo":
        return True
    return False


def _unir_elementos(frases: list[str], max_detallados: int) -> str:
    if not frases:
        return ""
    if len(frases) == 1:
        return frases[0]
    if len(frases) > max_detallados:
        visibles = frases[: max(1, max_detallados - 1)]
        restantes = len(frases) - len(visibles)
        return ", ".join(visibles) + f" y {restantes} más"
    ultimo = frases[-1]
    conj = " e " if _empieza_por_sonido_i(ultimo) else " y "
    return ", ".join(frases[:-1]) + conj + ultimo


def _mapa_modelo(modelo: dict[str, Any]) -> dict[str, Any]:
    pasos = {s["id"]: s for s in modelo.get("steps", ()) if "id" in s}
    trans = {t["id"]: t for t in modelo.get("transitions", ()) if "id" in t}
    acciones = {a["id"]: a for a in modelo.get("actions", ()) if "id" in a}
    fuerzas = {f["id"]: f for f in modelo.get("forces", ()) if "id" in f}
    pres = modelo.get("presentation") or {}
    barras_lista = modelo.get("bars") or modelo.get("barras") or pres.get("barras") or ()
    barras = {b["id"]: b for b in barras_lista if "id" in b}
    parciales = {p["id"]: p for p in modelo.get("partials", ()) if "id" in p}
    vars_dict = {v["id"]: v for v in modelo.get("variables", ()) if "id" in v}
    anotaciones = {n["id"]: n for n in modelo.get("annotations", ()) if "id" in n}

    jer = modelo.get("hierarchy") or {}
    macros_lista = jer.get("macros") or modelo.get("macros") or ()
    macros = {m["id"]: m for m in macros_lista if "id" in m}
    recintos = {r["partialRef"]: r for r in jer.get("enclosures", ()) if "partialRef" in r}
    expansiones = {x["partialRef"]: x for x in jer.get("expansions", ()) if "partialRef" in x}

    borradores = {b["id"]: b for b in pres.get("draftActions", ()) if "id" in b}

    return {
        "steps": pasos,
        "transitions": trans,
        "actions": acciones,
        "forces": fuerzas,
        "bars": barras,
        "partials": parciales,
        "variables": vars_dict,
        "annotations": anotaciones,
        "macros": macros,
        "enclosures": recintos,
        "expansions": expansiones,
        "drafts": borradores,
    }


def _etiqueta_en_mapa(mapa: dict[str, Any], ident: str) -> str:
    for clave in ("steps", "transitions", "macros", "partials", "variables", "bars"):
        elem = mapa[clave].get(ident)
        if elem is not None:
            return str(elem.get("label") or elem.get("name") or ident)
    return ident


def _describir_por_id(ident: str, mapa: dict[str, Any]) -> str:
    if ident in mapa["macros"]:
        return f"macroetapa {_etiqueta_en_mapa(mapa, ident)}"
    if ident in mapa["steps"]:
        paso = mapa["steps"][ident]
        etiq = str(paso.get("label") or ident)
        if paso.get("kind") == "enclosing":
            return f"etapa encapsulante {etiq}"
        return f"etapa {etiq}"
    if ident in mapa["transitions"]:
        trans = mapa["transitions"][ident]
        etiq = str(trans.get("label") or ident)
        return f"transición {etiq}"
    if ident in mapa["actions"]:
        acc = mapa["actions"][ident]
        var_id = acc.get("targetRef") or ""
        var_nom = _etiqueta_en_mapa(mapa, var_id) if var_id else ""
        etapa_id = acc.get("stepRef") or ""
        etapa_nom = _etiqueta_en_mapa(mapa, etapa_id) if etapa_id else ""
        return _frase_accion(var_nom, etapa_nom)
    if ident in mapa["drafts"]:
        borr = mapa["drafts"][ident]
        etapa_id = borr.get("etapa") or ""
        etapa_nom = _etiqueta_en_mapa(mapa, etapa_id) if etapa_id else ""
        if borr.get("tipo") == "forzado":
            dest = _etiqueta_en_mapa(mapa, borr.get("destino") or "") if borr.get("destino") else ""
            return _frase_orden(dest, etapa_nom)
        var_id = borr.get("variable") or ""
        var_nom = _etiqueta_en_mapa(mapa, var_id) if var_id else ""
        return _frase_accion(var_nom, etapa_nom)
    if ident in mapa["forces"]:
        fz = mapa["forces"][ident]
        dest = _etiqueta_en_mapa(mapa, fz.get("targetPartialRef") or "")
        origen = _etiqueta_en_mapa(mapa, fz.get("sourceStepRef") or "")
        return _frase_orden(dest, origen)
    if ident in mapa["bars"]:
        barra = mapa["bars"][ident]
        return "barra Y" if barra.get("kind") in ("and", "Y") else "barra O"
    if ident in mapa["partials"]:
        if ident in mapa["enclosures"]:
            return f"recinto {_etiqueta_en_mapa(mapa, ident)}"
        if ident in mapa["expansions"]:
            macro = _etiqueta_en_mapa(mapa, mapa["expansions"][ident].get("ownerMacroRef") or ident)
            return f"expansión de {macro}"
        return f"grafcet parcial {_etiqueta_en_mapa(mapa, ident)}"
    if ident in mapa["annotations"]:
        return "comentario"
    if ident.startswith("enlaceacc:"):
        sid = ident.split(":", 1)[1]
        return f"enlace de acciones (etapa {_etiqueta_en_mapa(mapa, sid)})"
    if "|" in ident:
        tid, sid, rol = ident.split("|", 2)
        if rol == "barra":
            return f"enlace {_etiqueta_en_mapa(mapa, sid)} — barra"
        origen, destino = (sid, tid) if rol == "pre" else (tid, sid)
        return f"enlace {_etiqueta_en_mapa(mapa, origen)} → {_etiqueta_en_mapa(mapa, destino)}"
    return str(ident)


def _frase_accion(variable: str, etapa: str) -> str:
    base = f"acción {variable}" if variable else "acción sin variable"
    if etapa:
        return f"{base} (etapa {etapa})"
    return base


def _frase_orden(destino: str, etapa: str) -> str:
    base = f"orden de forzado {destino}" if destino else "orden de forzado"
    if etapa:
        return f"{base} (etapa {etapa})"
    return base


def _describir_descriptor(item: dict[str, Any], mapa: dict[str, Any] | None) -> str:
    tipo = str(item.get("tipo") or item.get("kind") or "").strip().lower()
    if not tipo:
        if "preRefs" in item or "postRefs" in item:
            tipo = "transicion"
        elif "isInitial" in item:
            tipo = "etapa"
        elif "stepRef" in item or "targetRef" in item:
            tipo = "accion"
    nombre = str(
        item.get("nombre")
        or item.get("etiqueta")
        or item.get("label")
        or item.get("variable")
        or item.get("targetRef")
        or item.get("id")
        or ""
    )
    etapa = str(item.get("etapa") or item.get("step") or item.get("stepRef") or "")
    if mapa is not None and etapa in mapa["steps"]:
        etapa = _etiqueta_en_mapa(mapa, etapa)
    if tipo in ("etapa", "step"):
        return f"etapa {nombre}".strip()
    if tipo in ("encapsulante", "enclosing"):
        return f"etapa encapsulante {nombre}".strip()
    if tipo in ("macro", "macroetapa"):
        return f"macroetapa {nombre}".strip()
    if tipo in ("transicion", "transición", "transition"):
        return f"transición {nombre}".strip()
    if tipo in ("accion", "acción", "action"):
        return _frase_accion(nombre, etapa)
    if tipo in ("barra_y", "and"):
        return "barra Y"
    if tipo in ("barra_o", "or"):
        return "barra O"
    if tipo in ("orden", "forzado", "force"):
        return _frase_orden(nombre, etapa)
    if tipo in ("recinto", "enclosure"):
        return f"recinto {nombre}".strip()
    if tipo in ("expansion", "expansión"):
        return f"expansión de {nombre}".strip()
    return nombre


def _describir_tupla(item: tuple[Any, ...]) -> str:
    tipo = str(item[0]).strip().lower() if item else ""
    nombre = str(item[1]) if len(item) > 1 and item[1] is not None else ""
    etapa = str(item[2]) if len(item) > 2 and item[2] is not None else ""
    if tipo in ("accion", "acción", "action"):
        return _frase_accion(nombre, etapa)
    if tipo in ("etapa", "step"):
        return f"etapa {nombre}".strip()
    if tipo in ("transicion", "transición", "transition"):
        return f"transición {nombre}".strip()
    if tipo in ("macro", "macroetapa"):
        return f"macroetapa {nombre}".strip()
    if tipo in ("orden", "forzado", "force"):
        return _frase_orden(nombre, etapa)
    return " ".join(str(p) for p in item if p)


def _es_objeto_edicion(obj: Any) -> bool:
    return (
        not isinstance(obj, (dict, str, bytes, list, tuple, set))
        and hasattr(obj, "sel")
        and (hasattr(obj, "ed") or hasattr(obj, "M"))
    )


def _normalizar_entrada(
    sel: Any,
    modelo: dict[str, Any] | None,
) -> tuple[list[Any], dict[str, Any] | None]:
    if sel is None:
        return [], modelo
    if _es_objeto_edicion(sel):
        accion = getattr(sel, "accion", None)
        ids = [accion] if accion else list(sel.sel)
        mod = modelo
        if mod is None:
            ed = getattr(sel, "ed", None)
            mod = ed.model if ed is not None else getattr(sel, "M", None)
        return ids, mod
    if (
        modelo is None
        and isinstance(sel, tuple)
        and len(sel) == 2
        and isinstance(sel[1], dict)
        and ("steps" in sel[1] or "transitions" in sel[1])
    ):
        elementos = sel[0]
        if isinstance(elementos, (str, dict)):
            return [elementos], sel[1]
        return list(elementos) if elementos else [], sel[1]
    if isinstance(sel, (str, dict)):
        return [sel], modelo
    if isinstance(sel, tuple) and sel and isinstance(sel[0], str) and sel[0].lower() in (
        "etapa",
        "step",
        "transicion",
        "transición",
        "transition",
        "accion",
        "acción",
        "action",
        "macro",
        "macroetapa",
        "orden",
        "forzado",
        "force",
    ):
        return [sel], modelo
    if isinstance(sel, Iterable):
        return list(sel), modelo
    return [sel], modelo


def describir_seleccion(
    sel: Any,
    modelo: dict[str, Any] | None = None,
    *,
    max_detallados: int = 3,
    con_prefijo: bool = False,
) -> str:
    """Devuelve una descripción uniforme de la selección («Etapa 2», «Etapa 0 y transición t1», ...)."""
    elementos, mod = _normalizar_entrada(sel, modelo)
    if not elementos:
        return ""
    mapa = _mapa_modelo(mod) if mod is not None else None
    frases: list[str] = []
    for elem in elementos:
        if isinstance(elem, dict):
            frase = _describir_descriptor(elem, mapa)
        elif isinstance(elem, tuple):
            frase = _describir_tupla(elem)
        elif isinstance(elem, str) and mapa is not None:
            frase = _describir_por_id(elem, mapa)
        else:
            frase = str(elem)
        if frase:
            frases.append(frase)
    cuerpo = _unir_elementos(frases, max_detallados)
    if not cuerpo:
        return ""
    if con_prefijo:
        return f"Selección: {cuerpo}"
    return _capitalizar_primera(cuerpo)


def rotulo_seleccion(sel: Any, modelo: dict[str, Any] | None = None) -> str:
    """Rótulo completo para la barra de estado: «Selección: etapa 2» o vacío."""
    return describir_seleccion(sel, modelo=modelo, con_prefijo=True)
