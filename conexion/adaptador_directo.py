"""Valores reales de la API, con la conversión del motor y sin registros PLC."""
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Context, Decimal
from fractions import Fraction
import json
from math import isfinite, isnan
from reprlib import repr as repr_breve

from .adaptador import (Adaptador, ErrorConversion, MonitorEntradas, aviso_dominio, limites_dominio,
                        redondear_escolar, saturar, texto_numero, valores_cero)
from grafcet.diagnostics import DiagnosticError
from grafcet.values import TypeSpec, Value, check_fits, format_value, parse_type, parse_value


_REDONDEO = Context(prec=32, rounding=ROUND_HALF_UP, traps=[])


@dataclass(frozen=True)
class LecturaInvalida:
    id: str
    senal: str
    tipo: str
    motivo: str
    valor: object


@dataclass(frozen=True)
class Entrada:
    tipo: TypeSpec
    limites: tuple[Value | None, Value | None]
    inicial: Value | None

    @classmethod
    def de_variable(cls, variable):
        tipo = parse_type(variable["type"])
        try:
            limites = limites_dominio(tipo, variable.get("domain", {}))
        except DiagnosticError:
            limites = (None, None)
        try:
            inicial = parse_value(tipo, variable.get("initialValue"))
        except DiagnosticError:
            inicial = None  # El monitor admite proyectos en edición, incluso si aún no pueden ejecutarse.
        return cls(tipo, limites, inicial)


def documento_sesion(config, sesion):
    return {"id": config.modelo or sesion.cm.id, "variables": [
        {"id": vid, "name": v.name, "role": v.role, "type": v.type.to_dict(), "domain": v.domain,
         "initialValue": format_value(v.type, sesion.scenario.initial.get(vid, v.initial))}
        for vid, v in sesion.cm.variables.items()]}


def activas(config, documento, papel):
    variables = {v["id"]: v for v in documento["variables"]}
    return [u for u in config.uniones if not u.motivo and u.papel == papel and u.compatible(variables.get(u.variable))]


def _redondear(raw, tipo):
    if type(raw) not in (int, float, Decimal):
        raise ValueError("tipo inesperado")
    decimal = Decimal(str(raw)) if type(raw) is float else Decimal(raw)
    if not decimal.is_finite():
        raise ValueError("número no finito")
    unidad = Decimal((0, (1,), -tipo.scale))
    redondeado = decimal.quantize(unidad, context=_REDONDEO)
    # Si la magnitud no cabe en el contexto, sigue sirviendo para elegir el límite del dominio.
    return redondeado if redondeado.is_finite() else decimal


def _comprobar_numero(tipo, valor):
    if isinstance(valor, Decimal):
        if valor.adjusted() > 19:
            raise ValueError("fuera del rango del tipo")
        valor = Fraction(valor)
    return check_fits(tipo, valor)


def _motivo(raw, tipo):
    if raw is None:
        return "nulo"
    if isinstance(raw, str):
        return "texto"
    if type(raw) is bool:
        return "booleano"
    if isinstance(raw, Decimal) and not raw.is_finite():
        return "NaN" if raw.is_nan() else "infinito"
    if type(raw) is float and not isfinite(raw):
        return "NaN" if isnan(raw) else "infinito"
    if tipo.kind != "bool" and type(raw) in (int, float, Decimal):
        return "fuera del rango del tipo"
    return "tipo inesperado"


def _texto_recibido(raw):
    if isinstance(raw, str):
        return json.dumps(raw[:80], ensure_ascii=False) + ("…" if len(raw) > 80 else "")
    return repr_breve(raw)


def _convertir_entrada(raw, entrada):
    tipo = entrada.tipo
    if tipo.kind == "bool":
        return check_fits(tipo, raw), False
    redondeado = _redondear(raw, tipo)
    limitado = saturar(redondeado, entrada.limites)
    return _comprobar_numero(tipo, limitado), limitado != redondeado


class LecturasDirectas:
    def _iniciar_lecturas(self):
        unidas = {u.variable for u in self.config.uniones if u.papel == "input"}
        self._entradas = {v["id"]: Entrada.de_variable(v) for v in self.documento["variables"] if v["id"] in unidas}
        self._ultimas = {}
        self.redondeos = {}
        self.avisos_entrada = {}

    def sincronizar_lecturas(self, documento=None):
        """Actualiza los descriptores de entrada tras releer el catálogo sin perder valores válidos."""
        if documento is not None:
            self.documento = documento
        unidas = {u.variable for u in self.config.uniones if u.papel == "input" and not u.motivo}
        nuevas = {v["id"]: Entrada.de_variable(v) for v in self.documento["variables"] if v["id"] in unidas}
        for vid in list(self._ultimas):
            previa = self._entradas.get(vid)
            actual = nuevas.get(vid)
            if actual is None or previa is None or (actual.tipo, actual.limites) != (previa.tipo, previa.limites):
                self._ultimas.pop(vid, None)
                self.avisos_entrada.pop(vid, None)
                self.redondeos.pop(vid, None)
        self._entradas = nuevas

    def conservar_lecturas(self, anterior):
        if not isinstance(anterior, LecturasDirectas) or anterior.documento["id"] != self.documento["id"]:
            return
        anteriores = {u.variable: u.id for u in anterior.entradas if not u.motivo}
        for u in self.entradas:
            vid = u.variable
            entrada = self._entradas[vid]
            previa = anterior._entradas.get(vid)
            if u.id == anteriores.get(vid) and (entrada.tipo, entrada.limites) == (previa.tipo, previa.limites):
                for origen, destino in ((anterior._ultimas, self._ultimas),
                                         (anterior.avisos_entrada, self.avisos_entrada),
                                         (anterior.redondeos, self.redondeos)):
                    if vid in origen:
                        destino[vid] = origen[vid]

    def tiene_lecturas_iniciales(self):
        return all(u.variable in self._ultimas for u in self.entradas)

    def procesar_entradas(self, muestra):
        visibles, valores, invalidas, avisos = {}, {}, [], {}
        self.entradas[:] = [u for u in self.entradas if not u.motivo]
        for senal in self.entradas:
            vid = senal.variable
            if vid not in muestra:
                continue
            raw, entrada = muestra[vid], self._entradas[vid]
            try:
                valor, saturado = _convertir_entrada(raw, entrada)
            except (ValueError, OverflowError, DiagnosticError):
                valor, aviso, incidencia = self._lectura_invalida(senal, entrada, raw)
                avisos[vid] = aviso
                invalidas.append(incidencia)
                self.redondeos.pop(vid, None)
            else:
                self._ultimas[vid] = valor
                if saturado:
                    recibido = str(raw).replace(".", ",")
                    avisos[vid] = aviso_dominio(senal.nombre, recibido, entrada.limites, valor)
                    self.redondeos.pop(vid, None)
                elif entrada.tipo.kind == "int" and raw != valor:
                    self.redondeos[vid] = (str(raw).replace(".", ","), valor)
                else:
                    self.redondeos.pop(vid, None)
            if valor is not None:
                valores[vid] = valor
                visibles[vid] = valor if vid in avisos else raw
        self.avisos_entrada = avisos
        return visibles, valores, invalidas

    def _lectura_invalida(self, senal, entrada, raw):
        valor = self._ultimas.get(senal.variable, entrada.inicial)
        motivo = _motivo(raw, entrada.tipo)
        recibido = _texto_recibido(raw)
        accion = (f"se mantiene {texto_numero(valor)}" if valor is not None else "no hay valor inicial disponible")
        aviso = f"{senal.nombre}: ha llegado {recibido} ({motivo}); {accion}"
        return valor, aviso, LecturaInvalida(senal.id, senal.nombre, type(raw).__name__, motivo, raw)


class MonitorDirecto(LecturasDirectas, MonitorEntradas):
    def __init__(self, config, documento):
        config.validar(documento)
        self.config = config
        self.sesion = None
        self.documento = documento
        self.entradas = activas(config, documento, "input")
        self.salidas = []
        self.salidas_control = activas(config, documento, "output")
        self._iniciar_lecturas()


class AdaptadorDirecto(LecturasDirectas, Adaptador):
    def __init__(self, config, sesion):
        self.config = config
        self.sesion = sesion
        self.documento = documento_sesion(config, sesion)
        config.validar(self.documento)
        self.entradas = activas(config, self.documento, "input")
        self.salidas = activas(config, self.documento, "output")
        self._iniciar_lecturas()

    def aplicar(self, muestra):
        if set(muestra) != {u.variable for u in self.entradas if not u.motivo}:
            raise ErrorConversion("El simulador de fábricas no ha enviado todas las entradas asignadas")
        _, valores, _ = self.procesar_entradas(muestra)
        self.aplicar_valores(valores)

    def valores_salida(self, cero=False):
        if cero:
            return valores_cero(self.salidas)
        resultado = {}
        for union in self.salidas:
            vid = union.variable
            variable = self.sesion.cm.variables[vid]
            valor = (self.sesion.z.outputs[vid] if vid in self.sesion.cm.continuous_by_target
                     else self.sesion.z.values[vid])
            if union.tipo.lower() == "bit":
                if type(valor) is not bool:
                    raise ErrorConversion(f"«{variable.name}» requiere un valor booleano")
                resultado[vid] = valor
            elif union.tipo.lower() == "int":
                resultado[vid] = redondear_escolar(valor)
            else:
                resultado[vid] = float(valor)
        return resultado
