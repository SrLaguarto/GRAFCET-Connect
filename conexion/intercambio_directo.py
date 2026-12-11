"""Lectura y escritura por lotes, con un catálogo validado al conectar."""
from decimal import Decimal
from fractions import Fraction
import time

from .adaptador import redondear_escolar
from .adaptador_directo import activas, documento_sesion
from .http_directo import ClienteDirecto, ErrorDirecto
from .reconciliar import reconciliar

REFRESCO_S = 1.0  # sin cambios, las salidas se reenvían igualmente cada segundo: si el simulador las pone a 0 por su
#                   cuenta (al reiniciar la escena), vuelven a su valor sin esperar a que cambien en el GRAFCET


def _valor_envio(union, valor):
    """A una señal Int se envía siempre un entero, redondeando mitades lejos de cero si llega un decimal."""
    if union.tipo.lower() == "int" and type(valor) is not bool:
        if isinstance(valor, float):
            return redondear_escolar(Decimal(str(valor)))
        if isinstance(valor, (Decimal, Fraction)):
            return redondear_escolar(valor)
    return valor


class TransporteDirecto(ClienteDirecto):
    def __init__(self, config):
        super().__init__(config.host, config.puerto, config.unidad, config.timeout_ms / 1000)
        self.config = config
        self.ultimos = {}
        self.ultimo_envio = None
        self.senales = {}
        self._catalogo_pendiente = False

    def preparar(self, adaptador, documento=None):
        if documento is None:
            documento = documento_sesion(adaptador.config, adaptador.sesion)
        self.config = adaptador.config
        catalogo = self.catalogo()
        self.senales = {s["id"]: s for s in catalogo}
        self._catalogo_pendiente = False
        self.avisos.extend(reconciliar(adaptador.config, documento, catalogo))
        adaptador.entradas[:] = activas(adaptador.config, documento, "input")
        salidas = activas(adaptador.config, documento, "output")
        if adaptador.sesion is None:
            adaptador.salidas_control[:] = salidas
        else:
            adaptador.salidas[:] = salidas

    @staticmethod
    def _firma_senales(senales):
        return tuple((s["id"], s["name"], s["type"], s["kind"]) for s in senales)

    def actualizar_catalogo(self, adaptador, documento, catalogo):
        """Reconcilia un catálogo recién leído en vivo y actualiza entradas, salidas y avisos."""
        self._catalogo_pendiente = False
        if self._firma_senales(catalogo) == self._firma_senales(self.senales.values()):
            return False
        previos = {u.variable: (u.id, u.nombre, u.motivo) for u in adaptador.config.uniones}
        variables = {v["id"]: v for v in documento["variables"]}
        self.senales = {s["id"]: s for s in catalogo}
        avisos = reconciliar(adaptador.config, documento, catalogo)
        for union in adaptador.config.uniones:
            anterior_id, anterior_nombre, anterior_motivo = previos.get(union.variable, ("", "", ""))
            if anterior_id and (anterior_id != union.id or (anterior_motivo and not union.motivo)):
                self.ultimos.pop(anterior_id, None)
                self.ultimo_envio = None
            if anterior_motivo and not union.motivo:
                nombre_var = variables.get(union.variable, {}).get("name", union.nombre)
                prefijos = (f"«{anterior_nombre}»: {anterior_motivo}", f"«{nombre_var}»: {anterior_motivo}")
                self.avisos[:] = [a for a in self.avisos if a not in prefijos]
        for aviso in avisos:
            if aviso not in self.avisos:
                self.avisos.append(aviso)
        adaptador.entradas[:] = activas(adaptador.config, documento, "input")
        salidas = activas(adaptador.config, documento, "output")
        if adaptador.sesion is None:
            adaptador.salidas_control[:] = salidas
        else:
            adaptador.salidas[:] = salidas
        if hasattr(adaptador, "sincronizar_lecturas"):
            adaptador.sincronizar_lecturas(documento)
        return True

    def permitida(self, union, papel):
        senal = self.senales.get(union.id)
        return (not union.motivo and senal is not None and union.papel == papel
                and senal["kind"].lower() == papel and senal["type"].lower() == union.tipo.lower())

    def perder(self, union):
        """Una señal unida ya no está en el simulador: su unión queda marcada y la conexión sigue con las demás."""
        self.senales.pop(union.id, None)
        self._catalogo_pendiente = True
        if union.motivo != "señal no encontrada":
            union.motivo = "señal no encontrada"
            aviso = f"«{union.nombre}»: {union.motivo}"
            if aviso not in self.avisos:
                self.avisos.append(aviso)

    def leer(self, uniones):
        validas = [u for u in uniones if self.permitida(u, "input")]
        if not validas:
            return {}
        datos = self.pedir("GET", "/api/tag/values", [u.id for u in validas])
        if not isinstance(datos, list):
            raise ErrorDirecto("El servidor no parece el del simulador: valores inválidos")
        valores = {}
        vistos = set()
        for dato in datos:
            if not isinstance(dato, dict) or "id" not in dato:
                raise ErrorDirecto("Respuesta de valores inválida")
            if dato["id"] in vistos:
                raise ErrorDirecto("Señal repetida en la respuesta de valores")
            vistos.add(dato["id"])
            if dato.get("error") or dato.get("code", 200) >= 400:
                if dato["id"] not in {u.id for u in validas}:
                    raise ErrorDirecto(f"HTTP {dato.get('code', '?')}: no se pudo leer una señal")
                continue  # error de esa señal: se marca más abajo, como una ausente
            valores[dato["id"]] = dato.get("value")
        if not vistos <= {u.id for u in validas}:
            raise ErrorDirecto("El simulador de fábricas no ha enviado todas las entradas unidas")
        for union in validas:
            if union.id not in valores:  # con error o ausente de la respuesta
                self.perder(union)
        return {u.variable: valores[u.id] for u in validas if u.id in valores}

    def escribir(self, uniones, valores, forzar=False):
        validas = [u for u in uniones if u.variable in valores and self.permitida(u, "output")]
        enviados = {u.variable: _valor_envio(u, valores[u.variable]) for u in validas}
        ahora = time.monotonic()
        forzar = forzar or self.ultimo_envio is None or ahora - self.ultimo_envio >= REFRESCO_S
        cambios = [u for u in validas if forzar or self.ultimos.get(u.id) != enviados[u.variable]]
        if not cambios:
            return {u.variable: enviados[u.variable] for u in validas}
        cuerpo = [{"id": u.id, "value": enviados[u.variable]} for u in cambios]
        try:
            datos = self.pedir("PUT", "/api/tag/values", cuerpo)
        except ErrorDirecto as exc:
            if "HTTP 406:" not in str(exc):
                raise
            self.avisos.append("HTTP 406: unión mal hecha; una entrada no puede usarse como salida")
            return {}
        if not isinstance(datos, list):
            raise ErrorDirecto("Respuesta de escritura inválida")
        self.ultimo_envio = ahora
        errores = {
            d.get("id"): d
            for d in datos
            if isinstance(d, dict) and (d.get("error") or d.get("code", 200) >= 400)
        }
        for union in cambios:
            if union.id in errores:
                dato = errores[union.id]
                codigo = dato.get("code", "?")
                if codigo != 406:
                    self.perder(union)
                    continue
                union.motivo = "HTTP 406: unión mal hecha; una entrada no puede usarse como salida"
                aviso = f"«{union.nombre}»: {union.motivo}"
                if aviso not in self.avisos:
                    self.avisos.append(aviso)
            else:
                self.ultimos[union.id] = enviados[union.variable]
        return {
            u.variable: enviados[u.variable]
            for u in validas
            if u.id not in errores
        }
