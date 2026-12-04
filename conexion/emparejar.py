"""Emparejamiento de señales del simulador: nombre parecido, dudas y duplicados."""
from dataclasses import dataclass
import re


MENSAJE_SENALES_CAMBIADAS = (
    "Han cambiado señales en el simulador (se ha sustituido o reconfigurado alguna pieza). "
    "Algunas variables ya no tienen señal y la planta no respondería bien."
)


class SenalesCambiadasError(RuntimeError):
    """Error al conectar cuando faltan señales unidas y no se resuelven por nombre exacto."""


@dataclass(frozen=True)
class SugerenciaReunion:
    union: object
    senal: dict
    variable: dict
    exacta: bool = False


@dataclass(frozen=True)
class ConflictoOcupada:
    union: object
    variable: dict
    senal: dict
    union_ocupante: object
    variable_ocupante: dict


def normalizar_palabras(nombre):
    """Minúsculas, sin paréntesis ni signos, palabras separadas."""
    return tuple(re.findall(r"[^\W_]+", nombre.casefold()))


def numeros_nombre(nombre):
    """Todos los números del nombre, ordenados para comparar multiplicidad."""
    return tuple(sorted(re.findall(r"\d+", nombre)))


def son_parecidas(nombre_a, nombre_b):
    """Cierto si comparten exactamente los números y las palabras de un nombre están todas en el otro."""
    palabras_a = set(normalizar_palabras(nombre_a))
    palabras_b = set(normalizar_palabras(nombre_b))
    if not palabras_a or not palabras_b:
        return False
    if numeros_nombre(nombre_a) != numeros_nombre(nombre_b):
        return False
    return palabras_a <= palabras_b or palabras_b <= palabras_a


def uniones_perdidas(config, documento, catalogo):
    """Uniones cuya variable sigue siendo compatible pero su señal ya no está en el catálogo."""
    variables = {v["id"]: v for v in documento["variables"]}
    por_id = {s["id"] for s in catalogo}
    perdidas = []
    for union in config.uniones:
        variable = variables.get(union.variable)
        if union.compatible(variable) and union.id not in por_id:
            perdidas.append(union)
    return perdidas


def resumen_reuniones(pares, *, por_nombre=True):
    """Resumen legible de señales vueltas a unir: «A» → «A», …"""
    if not pares:
        return ""
    cantidad = len(pares)
    verbo = "Se ha vuelto a unir 1 señal" if cantidad == 1 else f"Se han vuelto a unir {cantidad} señales"
    modo = " por su nombre" if por_nombre else ""
    detalle = ", ".join(f"«{origen}» → «{destino}»" for origen, destino in pares)
    return f"{verbo}{modo}: {detalle}"


def _candidatas_libres(config, documento, catalogo, *, excluir=None):
    variables = {v["id"]: v for v in documento["variables"]}
    por_id = {s["id"] for s in catalogo}
    ocupadas = {u.id for u in config.uniones}
    perdidas = [
        (u, variables[u.variable])
        for u in config.uniones
        if u.id not in por_id and u.compatible(variables.get(u.variable))
    ]
    libres = [
        s for s in catalogo
        if s["id"] not in ocupadas
        and s["name"].strip() not in ("", "-")
        and (excluir is None or not excluir(config, s))
    ]
    return perdidas, libres


def _emparejar_uno_a_uno(perdidas, libres, criterio, *, exacta=False):
    por_union = {}
    por_senal = {s["id"]: [] for s in libres}
    for union, variable in perdidas:
        candidatas = [
            s for s in libres
            if s["type"].lower() == union.tipo.lower()
            and s["kind"].lower() == union.papel
            and criterio(union.nombre, s["name"])
        ]
        por_union[id(union)] = (union, variable, candidatas)
        for senal in candidatas:
            por_senal[senal["id"]].append(union)
    sugerencias = []
    for union, variable, candidatas in por_union.values():
        if len(candidatas) != 1:
            continue
        senal = candidatas[0]
        if len(por_senal[senal["id"]]) != 1:
            continue
        sugerencias.append(SugerenciaReunion(union, senal, variable, exacta=exacta))
    return sugerencias


def coincidencias_exactas(config, documento, catalogo, *, excluir=None):
    """Emparejamientos uno a uno por nombre exacto, tipo y papel entre señales libres."""
    perdidas, libres = _candidatas_libres(config, documento, catalogo, excluir=excluir)
    return _emparejar_uno_a_uno(perdidas, libres, lambda a, b: a == b, exacta=True)


def sugerir_reuniones(config, documento, catalogo, *, excluir=None):
    """Emparejamientos uno a uno por nombre parecido, mismo tipo, papel y números iguales."""
    perdidas, libres = _candidatas_libres(config, documento, catalogo, excluir=excluir)
    return _emparejar_uno_a_uno(perdidas, libres, son_parecidas, exacta=False)


def libres_compatibles(union, config, catalogo, *, excluir=None):
    """Señales libres del catálogo compatibles en tipo y papel con la unión perdida."""
    ocupadas = {u.id for u in config.uniones}
    return [
        s for s in catalogo
        if s["id"] not in ocupadas
        and s["name"].strip() not in ("", "-")
        and s["type"].lower() == union.tipo.lower()
        and s["kind"].lower() == union.papel
        and (excluir is None or not excluir(config, s))
    ]


def detectar_ocupadas(config, documento, catalogo):
    """Detecta sin ambigüedad señales perdidas cuyo nombre exacto ya está ocupado por otra unión."""
    variables = {v["id"]: v for v in documento["variables"]}
    por_id = {s["id"] for s in catalogo}
    uniones_por_id = {}
    for union in config.uniones:
        uniones_por_id.setdefault(union.id, []).append(union)
    conflictos = []
    for union in config.uniones:
        variable = variables.get(union.variable)
        if union.id in por_id or not union.compatible(variable):
            continue
        candidatas = [
            s for s in catalogo
            if s["name"] == union.nombre
            and s["type"].lower() == union.tipo.lower()
            and s["kind"].lower() == union.papel
        ]
        if len(candidatas) != 1:
            continue
        senal = candidatas[0]
        ocupantes = [u for u in uniones_por_id.get(senal["id"], ()) if u.variable != union.variable]
        if len(ocupantes) != 1:
            continue
        var_ocupante = variables.get(ocupantes[0].variable)
        if var_ocupante is None:
            continue
        conflictos.append(ConflictoOcupada(union, variable, senal, ocupantes[0], var_ocupante))
    return conflictos
