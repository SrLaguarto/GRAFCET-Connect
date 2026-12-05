"""Propuestas de nombres y selección de señales para traer E/S y volver a unir."""
from copy import deepcopy
from dataclasses import dataclass
import re

from conexion.catalogo_directo import de_fabrica, interna, nombre_visible
from conexion.emparejar import (
    coincidencias_exactas,
    detectar_ocupadas,
    libres_compatibles,
    resumen_reuniones,
    sugerir_reuniones,
    uniones_perdidas,
)
from conexion.filtro_directo import excluida
from conexion.uniones import TIPOS, Union
from grafcet.ids import label_key


def proponer(nombre):
    nombre = nombre.replace("&", "y")
    nombre = re.sub(r"\s*\(([+-])\)", r"\1", nombre)
    nombre = nombre.replace("(", " ").replace(")", " ")
    return " ".join(nombre.split())


@dataclass
class Fila:
    senal: dict
    nombre: str
    marcada: bool
    ya: str = ""
    cambiado: bool = False
    motivo: str = ""
    existente: str = ""
    en_sugerencia: bool = False


@dataclass
class Sugerencia:
    union: Union
    senal: dict
    variable: dict
    marcada: bool = True
    exacta: bool = False


@dataclass
class FilaArreglo:
    union: Union
    variable: dict
    opciones: list[dict]
    senal_elegida: dict | None = None
    marcada: bool = False
    es_sugerencia: bool = False
    exacta: bool = False


def _explicar_ocupadas(edicion, conflictos):
    from .escena_modelo import donde_se_usa
    mensajes = []
    for conflicto in conflictos:
        usos = donde_se_usa(edicion, conflicto.union_ocupante.variable)
        if not usos:
            mensajes.append(
                f"«{conflicto.variable['name']}» no se ha podido volver a unir porque la señal "
                f"«{conflicto.senal['name']}» ya está unida a la variable duplicada "
                f"«{conflicto.variable_ocupante['name']}» (sin uso en el GRAFCET). "
                f"Quita esa unión o elimina la variable «{conflicto.variable_ocupante['name']}» "
                "y vuelve a pulsar «Traer E/S»."
            )
        else:
            mensajes.append(
                f"«{conflicto.variable['name']}» no se ha podido volver a unir porque la señal "
                f"«{conflicto.senal['name']}» ya está unida a «{conflicto.variable_ocupante['name']}». "
                "Quita una de las dos uniones en la pestaña E/S."
            )
    return mensajes


class Propuestas:
    def __init__(self, edicion, config, catalogo, *, incluir_sugerencias=True):
        self.edicion = edicion
        self.config = config
        self.avisos = []
        self.reunidas_exactas = []
        variables = {v["id"]: v for v in edicion.ed.model["variables"]}
        unidas = {u.id: variables.get(u.variable) for u in config.uniones}
        self._motivos_ya = {u.id: u.motivo for u in config.uniones if u.motivo}
        if incluir_sugerencias:
            self.sugerencias = [
                Sugerencia(s.union, s.senal, s.variable, marcada=True, exacta=s.exacta)
                for s in sugerir_reuniones(config, edicion.ed.model, catalogo, excluir=excluida)
            ]
        else:
            self.sugerencias = []
        self.conflictos_ocupadas = detectar_ocupadas(config, edicion.ed.model, catalogo)
        self.mensajes_ocupadas = _explicar_ocupadas(edicion, self.conflictos_ocupadas)
        self.filas = []
        for senal in catalogo:
            if excluida(config, senal):
                continue
            if senal["name"].strip() in ("", "-"):
                continue
            variable = unidas.get(senal["id"])
            ya = variable["name"] if variable else ""
            nombre = ya or proponer(nombre_visible(senal))
            marcada = not bool(ya)
            self.filas.append(Fila(senal, nombre, marcada, ya))
        self.filas.sort(key=lambda fila: bool(fila.ya))
        self.validar()

    def validar(self):
        reunidas_ids = {s.senal["id"] for s in self.sugerencias if s.marcada}
        for fila in self.filas:
            fila.en_sugerencia = fila.senal["id"] in reunidas_ids
            if fila.en_sugerencia:
                fila.marcada = False
                fila.motivo = ""
                fila.existente = ""
        variables = self.edicion.ed.model["variables"]
        por_nombre = {label_key(v["name"]): v for v in variables}
        unidas = {u.variable for u in self.config.uniones}
        seleccionadas = [
            label_key(f.nombre)
            for f in self.filas
            if f.marcada and not f.ya and not f.en_sugerencia
        ]
        for fila in self.filas:
            if fila.en_sugerencia:
                continue
            fila.motivo = ""
            fila.existente = ""
            if fila.ya:
                fila.motivo = self._motivos_ya.get(fila.senal["id"], "")
                continue
            variable = por_nombre.get(label_key(fila.nombre))
            if variable:
                papel = fila.senal["kind"].lower()
                tipo = TIPOS[fila.senal["type"].lower()]
                if variable["role"] != papel or variable["type"]["kind"] != tipo or variable["id"] in unidas:
                    roles = {"input": "entrada", "output": "salida", "internal": "memoria"}
                    rol = roles.get(variable["role"], "otro papel")
                    fila.motivo = f"Ya hay una variable con ese nombre ({rol}, {variable['type']['kind']})"
                else:
                    fila.existente = variable["id"]
            else:
                fila.motivo = self.edicion.motivo_variable_nueva(fila.nombre) or ""
            if fila.marcada and seleccionadas.count(label_key(fila.nombre)) > 1:
                fila.motivo = "Hay varias señales seleccionadas con el mismo nombre de variable"

    def elegidas(self):
        return [f for f in self.filas if f.marcada and not f.ya and not f.en_sugerencia]

    def reuniones_elegidas(self):
        return [s for s in self.sugerencias if s.marcada]

    def pendientes(self):
        return sum(bool(f.motivo) for f in self.elegidas())


class PropuestaArreglo:
    """Filas para la ventana «Arreglar» tras cambiar señales en el simulador."""

    def __init__(self, edicion, config, catalogo):
        self.edicion = edicion
        self.config = config
        self.catalogo = list(catalogo)
        variables = {v["id"]: v for v in edicion.ed.model["variables"]}
        perdidas = uniones_perdidas(config, edicion.ed.model, catalogo)
        exactas = {
            id(s.union): s
            for s in coincidencias_exactas(config, edicion.ed.model, catalogo, excluir=excluida)
        }
        usadas_exactas = {s.senal["id"] for s in exactas.values()}
        catalogo_restante = [s for s in catalogo if s["id"] not in usadas_exactas]
        parecidas = {
            id(s.union): s
            for s in sugerir_reuniones(config, edicion.ed.model, catalogo_restante, excluir=excluida)
            if id(s.union) not in exactas
        }
        self.filas = []
        for union in perdidas:
            variable = variables[union.variable]
            opciones = libres_compatibles(union, config, catalogo, excluir=excluida)
            sug = exactas.get(id(union)) or parecidas.get(id(union))
            elegida = sug.senal if sug is not None else None
            self.filas.append(
                FilaArreglo(
                    union=union,
                    variable=variable,
                    opciones=opciones,
                    senal_elegida=elegida,
                    marcada=sug is not None,
                    es_sugerencia=sug is not None,
                    exacta=bool(sug is not None and sug.exacta),
                )
            )

    def motivo_error(self):
        if not self.filas:
            return ""
        elegidas = []
        for fila in self.filas:
            if not fila.marcada or fila.senal_elegida is None:
                return "Elige una señal del simulador para cada variable afectada."
            elegidas.append(fila.senal_elegida["id"])
        if len(set(elegidas)) != len(elegidas):
            return "No puedes unir dos variables a la misma señal."
        return ""


class HistorialUniones:
    """Las uniones acompañan al asiento de deshacer del editor, sin modificar el núcleo."""

    def __init__(self):
        self.operaciones = []

    def registrar(self, editor, asiento, antes, despues):
        self.operaciones.append([editor, asiento, antes, despues, True])

    def sincronizar(self, editor, config):
        operaciones = [o for o in self.operaciones if o[0] is editor]
        vigentes = []
        deshechas_en_llamada = []
        rehechas_en_llamada = []
        cambio = False
        for operacion in operaciones:
            origen, asiento, antes, despues, aplicada = operacion
            ahora = any(x[1] is asiento[1] and x[2] is asiento[2] for x in editor.undo_stack)
            deshecha = any(x[1] is asiento[1] and x[2] is asiento[2] for x in editor.redo_stack)
            if not ahora and not deshecha:
                continue
            vigentes.append(operacion)
            if ahora != aplicada:
                operacion[4] = ahora
                cambio = True
                if ahora:
                    rehechas_en_llamada.append(operacion)
                else:
                    deshechas_en_llamada.append(operacion)
        if len(vigentes) != len(operaciones):
            self.operaciones = [o for o in self.operaciones if o[0] is not editor] + vigentes
        if cambio:
            if deshechas_en_llamada and not rehechas_en_llamada:
                config.uniones = deepcopy(deshechas_en_llamada[0][2])
            else:
                aplicadas = [o for o in vigentes if o[4]]
                config.uniones = deepcopy(aplicadas[-1][3] if aplicadas else vigentes[0][2])
        return cambio


def _aplicar_reuniones(uniones, pares_reunion):
    por_variable = {id(u): u for u in uniones}
    for union_objetivo, senal in pares_reunion:
        destino = por_variable.get(id(union_objetivo))
        if destino is None:
            destino = next((u for u in uniones if u.variable == union_objetivo.variable), None)
        if destino is not None:
            destino.id = senal["id"]
            destino.nombre = senal["name"]
            destino.motivo = ""


def traer(propuestas, historial):
    propuestas.validar()
    if propuestas.pendientes():
        raise ValueError("Hay nombres por corregir")
    filas = propuestas.elegidas()
    reuniones = propuestas.reuniones_elegidas()
    partes_extra = []
    if propuestas.reunidas_exactas:
        partes_extra.append(resumen_reuniones(propuestas.reunidas_exactas, por_nombre=True))
    if not filas and not reuniones:
        base = f"0 creadas, 0 unidas a variables existentes, {len(propuestas.avisos)} avisos"
        partes = [base, *partes_extra, *propuestas.mensajes_ocupadas]
        return "\n".join(p for p in partes if p)
    edicion = propuestas.edicion
    editor = edicion.ed
    antes = deepcopy(propuestas.config.uniones)
    from .variables import TIPOS as TIPOS_VARIABLES
    tipos_variables = {tipo["kind"]: tipo for tipo, etiqueta in TIPOS_VARIABLES}
    nuevas = [
        (f.nombre, f.senal["kind"].lower(), dict(tipos_variables[TIPOS[f.senal["type"].lower()]]))
        for f in filas if not f.existente
    ]
    if nuevas:
        motivos = edicion.nuevas_variables(nuevas)
        if any(motivos):
            raise ValueError("; ".join(m for m in motivos if m))
    else:
        editor._txn("Traer E/S", lambda modelo, presentacion: None, view_only=True)
    if reuniones:
        nombres_reuniones = [(s.union.nombre, s.senal["name"]) for s in reuniones]
        _aplicar_reuniones(propuestas.config.uniones, [(s.union, s.senal) for s in reuniones])
        partes_extra.append(resumen_reuniones(nombres_reuniones, por_nombre=False))
    if filas:
        variables = {label_key(v["name"]): v for v in editor.model["variables"]}
        uniones = [
            Union(
                variables[label_key(f.nombre)]["id"],
                f.senal["id"],
                f.senal["name"],
                f.senal["type"],
                f.senal["kind"].lower(),
            )
            for f in filas
        ]
        propuestas.config.uniones.extend(uniones)
    asiento = editor.undo_stack[-1]
    historial.registrar(editor, asiento, antes, deepcopy(propuestas.config.uniones))
    existentes = sum(bool(f.existente) for f in filas)
    base = f"{len(nuevas)} creadas, {existentes} unidas a variables existentes, {len(propuestas.avisos)} avisos"
    partes = [base, *partes_extra, *propuestas.mensajes_ocupadas]
    return "\n".join(p for p in partes if p)


def aplicar_arreglo(propuesta, historial):
    """Aplica las uniones corregidas en una operación deshacible sin modificar variables ni el GRAFCET."""
    error = propuesta.motivo_error()
    if error:
        raise ValueError(error)
    if not propuesta.filas:
        return ""
    edicion = propuesta.edicion
    editor = edicion.ed
    antes = deepcopy(propuesta.config.uniones)
    editor._txn("Volver a unir señales", lambda modelo, presentacion: None, view_only=True)
    pares = [(f.union, f.senal_elegida) for f in propuesta.filas]
    nombres = [(f.union.nombre, f.senal_elegida["name"]) for f in propuesta.filas]
    _aplicar_reuniones(propuesta.config.uniones, pares)
    asiento = editor.undo_stack[-1]
    historial.registrar(editor, asiento, antes, deepcopy(propuesta.config.uniones))
    return resumen_reuniones(nombres, por_nombre=False)
