"""Un trabajador de red; tick() y el motor pertenecen al hilo llamador.

No ejecuta el motor desde el trabajador. El hilo llamador programa los reintentos de red.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from copy import deepcopy
from collections import deque
import re
from time import perf_counter

from .adaptador import Adaptador, ErrorConversion, MonitorEntradas, escribir_salidas, leer_entradas, salidas_asignadas, valores_cero
from .emparejar import MENSAJE_SENALES_CAMBIADAS, SenalesCambiadasError, uniones_perdidas
from .http_directo import PerdidaDirecta
from .modbus import ClienteModbus, PerdidaModbus

WINERROR_CORTADA, WINERROR_RECHAZADA, WINERROR_TIEMPO = (10053, 10054), 10061, 10060
CLAVE_ANTERIOR = "anterior"  # variable de una salida del mapa anterior en un cero unido: (CLAVE_ANTERIOR, n), nunca un ID
PLAZO_RECONEXION_S = 10.0
INTERVALO_RECONEXION_S = 1.0


def explicar_fallo(exc) -> str:
    """Una primera frase corta y legible, sin códigos, para los fallos de red habituales (conexión anulada o reiniciada
    por el simulador de fábricas, rechazada, tiempo agotado); cadena vacía si no se reconoce (el mensaje sigue siendo el técnico).
    Solo explica: no decide nada del estado ni del comportamiento."""
    causa = exc.__cause__ if isinstance(exc.__cause__, OSError) else exc
    texto = str(exc)
    codigo = getattr(causa, "winerror", None)
    if codigo is None and (m := re.search(r"WinError (\d+)", texto)):
        codigo = int(m.group(1))
    if codigo in WINERROR_CORTADA or isinstance(causa, (ConnectionResetError, ConnectionAbortedError, BrokenPipeError)):
        return "El simulador de fábricas cerró la conexión"
    if codigo == WINERROR_RECHAZADA or isinstance(causa, ConnectionRefusedError):
        if isinstance(exc, PerdidaDirecta):
            return "El servidor web de conexión directa no acepta la conexión"
        return ("El simulador de fábricas no acepta la conexión: comprueba que está en marcha, "
                "que el servidor Modbus está activo y que la IP es correcta")
    if codigo == WINERROR_TIEMPO or isinstance(causa, TimeoutError) or "Tiempo de espera Modbus agotado" in texto:
        return "El simulador de fábricas no ha respondido a tiempo"
    if "El servidor cerró la conexión" in texto:
        return "El simulador de fábricas cerró la conexión"
    return ""


class Coordinador:
    @staticmethod
    def _mensaje_de_error(exc, frase) -> str:
        """El texto de la conexión detenida: la frase legible, el aviso de salidas y, si es un fallo de red, el detalle."""
        if isinstance(exc, ErrorConversion):
            return f"{frase}. Salidas no garantizadas. Pulsa Conectar para reanudar."
        if frase:
            return f"{frase}. Salidas no garantizadas. Pulsa Conectar para reanudar. Detalle: {exc}"
        return f"Conexión detenida: {exc}. Salidas no garantizadas."

    def __init__(self, notificar=None):
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="modbus")
        self.notificar = notificar
        self.medidas = {}
        self._ultima_lectura = None
        self._cambios_entradas = deque(maxlen=4)
        self.ultima_parada = None
        self.futuro = None
        self.estado = "desconectado"
        self.mensaje = "Desconectado"
        self.fase = ""
        self.adaptador = None
        self.cliente = None
        self.muestra = {}
        self.escritos = {}
        self.fallo_motor = False
        self.cero_pendiente = False
        self.proxima = 0
        self.en_marcha = False
        self._ejecutar = False
        self._descartar_lectura = False
        self._generacion = 0
        self.reiniciando = False
        self._cerrado = False
        self._salidas_seguras = None
        self._seguras_en_vuelo = None  # el cero de `_salidas_seguras` ya enviado y sin confirmar (si llega Play, no se repite)
        self._cero_al_cerrar = None  # (señales, valores) del cero que falta por escribir antes de cerrar el TCP
        self._tcp_abierto = False  # lo pone el trabajador al conectar: si falla antes, nunca hubo conexión ni se escribió nada
        self._texto_cierre = "Desconectado"
        self._mapa_pendiente = None
        self._mapa_en_vuelo = None
        self._vinculo_pendiente = None
        self._documento = None
        self._limite_reconexion = 0
        self._mensaje_caida = ""
        self._fallos_entrada_vistos = set()
        self._fallos_entrada_pendientes = []
        self._avisos_en_mensaje = ""
        self.requiere_arreglar = False
        self._estado_al_cerrar = "desconectado"

    def solicitar_ejecucion(self, ejecutar):
        if ejecutar != self._ejecutar:
            self.en_marcha = False
            if self.estado == "conectado":
                self.mensaje = ("Conectado · leyendo sensores antes de ejecutar…" if ejecutar else
                                "Conectado · En pausa · salidas a cero")
            # Una lectura enviada antes de Ejecutar no sirve para reanudar.
            self._descartar_lectura = ejecutar and self.futuro is not None and self.fase == "leer"
            self._ejecutar = ejecutar

    @property
    def activo(self):
        return self.estado in ("conectando", "conectado", "reconectando", "diagnostico", "cerrando", "probando")

    def _enviar(self, fase, funcion, *args):
        if self.futuro is not None:
            raise RuntimeError("Ya hay una petición Modbus pendiente")
        self.fase = fase
        self._generacion_peticion = self._generacion
        marcas = {}
        self._marcas_peticion = marcas
        def trabajo():
            marcas["inicio"] = perf_counter()
            try:
                return funcion(*args)
            finally:
                marcas["fin"] = perf_counter()
        self.futuro = self.executor.submit(trabajo)
        if self.notificar is not None:
            self.futuro.add_done_callback(lambda _: self.notificar())

    def reiniciar(self, sesion):
        """Cambia sesión sin cerrar TCP; descarta respuestas de la ejecución anterior."""
        if (self.estado not in ("conectado", "reconectando", "diagnostico") or self.adaptador.sesion is None
                or sesion.cm.revision != self.adaptador.sesion.cm.revision):
            raise RuntimeError("El reinicio requiere conexión estable y el mismo modelo")
        self.vincular(sesion)

    def vincular(self, sesion, config=None, documento=None):
        """Vincula la sesión al transporte. Si está preparada, su primera lectura válida la inicia en τ=0."""
        if self.estado not in ("conectando", "conectado", "reconectando", "diagnostico"):
            raise RuntimeError("Espera a que termine la conexión")
        config = config or self.adaptador.config
        self._comprobar_destino(config)
        if documento is not None:
            config.validar(documento)
        if self.estado == "conectando":
            self._vinculo_pendiente = (sesion, config, deepcopy(documento))
            self.reiniciando = True
            return
        self._mapa_pendiente = None
        self._documento = deepcopy(documento or self._documento)
        adaptador = self._adaptador(config, sesion)
        if sesion.status != "preparada":
            adaptador.valores_salida()
        self._generacion += 1
        self._cambios_entradas.clear()
        self._poner_adaptador(adaptador)
        self.reiniciando = True
        if self.estado != "reconectando":
            self.proxima = 0
            self.estado = "conectado"
            self.mensaje = "Conectado · reiniciando GRAFCET · leyendo sensores antes de ejecutar…"
            self.muestra = {}
        self.en_marcha = self._ejecutar = self.fallo_motor = self.cero_pendiente = False
        self._descartar_lectura = False

    def pausar(self, diagnostico=False):
        """Pausa: conserva el transporte, deja de ejecutar y pide cero para todas las salidas asignadas (coils y holding):
        Pausa es «todo a 0 hasta un nuevo Play». Ya en observación (sin sesión) solo vuelve a pedir el cero si se pide
        expresamente (`diagnostico`: un diagnóstico del motor o el cambio de modelo). Con la red caída el cero no se
        garantiza: es el estado «error» del tick."""
        if self._vinculo_pendiente is not None:
            self._vinculo_pendiente = None
            self.reiniciando = False
        if not self.activo or self.adaptador is None or (self.adaptador.sesion is None and not diagnostico):
            return
        anterior = self.adaptador
        salidas = salidas_asignadas(anterior)
        # Si el motor ya se había detenido, `tick` pidió el cero por su cuenta: se aprovecha en vez de repetirlo (en vuelo se
        # adopta como el de Pausa; ya confirmado no hay nada más que escribir; sin enviar, `_salidas_seguras` lo sustituye)
        cero_del_diagnostico = self.fallo_motor and not self.cero_pendiente
        self._salidas_seguras = None if cero_del_diagnostico else (salidas, valores_cero(salidas))
        self._generacion += 1
        if cero_del_diagnostico and self.futuro is not None and self.fase == "cero":
            self.fase, self._generacion_peticion = "seguras", self._generacion
        if anterior.config.modo == "directo":
            self._poner_adaptador(self._monitor(anterior.config, self._documento or anterior.documento))
        else:
            self.adaptador = MonitorEntradas.desde_adaptador(anterior)
        self.en_marcha = self._ejecutar = self.reiniciando = self.fallo_motor = self.cero_pendiente = False
        if self.estado == "diagnostico":
            self.estado = "conectado"
        if self.estado == "conectado":
            self.mensaje = "Conectado · En pausa · salidas a cero · edición habilitada"

    def reasignar(self, config, documento):
        """Publica un mapa completo entre peticiones; el TCP y la sesión se conservan."""
        config,documento=deepcopy(config),deepcopy(documento)
        config.validar(documento)
        self._comprobar_destino(config)
        self._mapa_pendiente=(config,documento)

    def _comprobar_destino(self, config):
        actual = self.adaptador.config
        destino = (config.modo, config.host, config.puerto, config.unidad)
        previo = (actual.modo, actual.host, actual.puerto, actual.unidad)
        if destino != previo:
            raise ValueError("Desconecta para cambiar la conexión; las asignaciones sí se pueden cambiar conectado")

    def _cambiar_mapa(self, nuevo, documento, retiradas):
        if nuevo.config.modo == "directo":
            self.cliente.preparar(nuevo, documento)
            variables = {v["id"]: v for v in documento["variables"]}
            for union in retiradas:
                variable = variables.get(union.variable)
                if variable is not None and not union.compatible(variable):
                    union.motivo = "El papel o el tipo de la variable ha cambiado"
        self._publicar(self.cliente,retiradas,valores_cero(retiradas))
        return nuevo,documento

    def observar(self, config, documento):
        """Cambia el mapa de lectura (otro modelo) con el GRAFCET parado, sin tocar TCP; descarta lo que estuviera en vuelo.
        Con la conexión establecida (o en curso; la prueba no escribe nada) pide también el cero de las salidas asignadas del
        mapa nuevo: se une al cero pendiente del mapa anterior, si lo hay, con un solo cero por canal."""
        if not self.activo:
            return
        self._comprobar_destino(config)
        self._vinculo_pendiente = None
        self._documento=deepcopy(documento)
        monitor = self._monitor(config, documento)
        self._generacion += 1
        self._mapa_pendiente=None
        self._poner_adaptador(monitor)
        self.muestra = {}
        self.en_marcha = self._ejecutar = self.reiniciando = self.fallo_motor = self.cero_pendiente = False
        nuevas = salidas_asignadas(monitor)
        if nuevas and self.estado in ("conectando", "conectado", "reconectando", "diagnostico"):
            self._salidas_seguras = self._unir_ceros(self._salidas_seguras, nuevas)

    @staticmethod
    def _unir_ceros(previo, nuevas):
        """El cero pendiente `previo` ((señales, valores) o None) junto con el de las salidas `nuevas`: un solo cero por canal.
        Las señales nuevas conservan su variable (es la que se muestra); las de antes, que ya no son de este modelo y cuyos ID
        podrían coincidir con los nuevos, van con una clave propia (`CLAVE_ANTERIOR`)."""
        senales, valores = list(nuevas), valores_cero(nuevas)
        canales = {(s.area, s.direccion) for s in nuevas}
        for i, s in enumerate(previo[0] if previo else ()):
            if (s.area, s.direccion) not in canales:
                clave = (CLAVE_ANTERIOR, i)
                senales.append(replace(s, variable=clave))
                valores[clave] = False if s.formato == "BOOL" else 0
        return senales, valores

    def iniciar(self, config, sesion, prueba=False, documento=None):
        """Conecta y, salvo en la prueba, deja a 0 todas las salidas asignadas (coils y holding) antes de leer las entradas:
        también sin sesión (Pausa), porque en Pausa todo está a 0. La prueba no escribe nada."""
        if self.activo or self.futuro is not None:
            raise RuntimeError("Desconecta antes de cambiar la conexión")
        self._mapa_pendiente=None
        self._vinculo_pendiente = None
        self._documento=deepcopy(documento)
        self.adaptador = self._adaptador(config, sesion) if sesion is not None else self._monitor(config, documento)
        self.cliente = self._cliente(config)
        self.estado = "probando" if prueba else "conectando"
        self.mensaje = "Probando conexión…" if prueba else "Conectando; actuadores a cero…"
        self.muestra, self.escritos = {}, {}
        self.medidas = {}
        self._ultima_lectura = None
        self._cambios_entradas = deque(maxlen=4)
        self.ultima_parada = None
        self.fallo_motor = self.cero_pendiente = False
        self.reiniciando = False
        self._salidas_seguras = self._cero_al_cerrar = self._seguras_en_vuelo = None
        self._tcp_abierto = False
        self._limite_reconexion = 0
        self._mensaje_caida = ""
        self._avisos_en_mensaje = ""
        self.requiere_arreglar = False
        self._estado_al_cerrar = "desconectado"
        self.en_marcha = self._ejecutar = self._descartar_lectura = False
        # Calcular valores del motor en el hilo propietario, antes de encolar red.
        cero = self.adaptador.valores_salida(cero=True)
        salidas = salidas_asignadas(self.adaptador)
        def conectar():
            self.cliente.conectar()
            if config.modo == "directo":
                self.cliente.preparar(self.adaptador, documento)
                if not prueba:
                    from .adaptador_directo import documento_sesion
                    doc_actual = documento if documento is not None else documento_sesion(
                        self.adaptador.config, self.adaptador.sesion
                    )
                    if uniones_perdidas(self.adaptador.config, doc_actual, list(self.cliente.senales.values())):
                        self.cliente.cerrar()
                        raise SenalesCambiadasError(MENSAJE_SENALES_CAMBIADAS)
            self._tcp_abierto = True
            try:
                if not prueba:
                    self._publicar(self.cliente, salidas, cero)
                return self._leer(self.cliente, self.adaptador.entradas)
            finally:
                if prueba:
                    self.cliente.cerrar()
        self._enviar("prueba" if prueba else "inicio", conectar)

    def _cero_de_cierre(self):
        """El cero que se intenta escribir antes de cerrar el TCP: (señales, valores) de todas las salidas asignadas, o None si
        la conexión aún no está establecida (conectando, probando) o no hay salidas asignadas."""
        if self.estado not in ("conectado", "diagnostico") or self.adaptador is None:
            return None
        salidas = salidas_asignadas(self.adaptador)
        return (salidas, valores_cero(salidas)) if salidas else None

    def desconectar(self):
        """Con la conexión establecida, escribe el cero de todas las salidas asignadas ANTES de cerrar el TCP (mejor esfuerzo:
        si la red falla, se cierra igual y el estado pasa a «error» con el aviso de salidas no garantizadas)."""
        if not self.activo or self.estado == "cerrando":
            return
        self._mapa_pendiente=None
        self._vinculo_pendiente = None
        self._cero_al_cerrar = self._cero_de_cierre()
        self._salidas_seguras = None  # el cero del cierre lo sustituye
        self._texto_cierre = ("Desconectado · salidas no garantizadas" if self.adaptador is not None
                              and salidas_asignadas(self.adaptador) else "Desconectado")
        self.estado = "cerrando"
        self.requiere_arreglar = False
        self._estado_al_cerrar = "desconectado"
        self.mensaje = "Desconectando · salidas a cero…" if self._cero_al_cerrar else "Desconectando…"
        self._limite_reconexion = 0
        self._mensaje_caida = ""
        # La respuesta pendiente se descarta; el mismo trabajador escribirá el cero y cerrará el socket.

    def _perdida_de_red(self, exc, fase):
        self.cliente.cerrar()
        if self.estado != "reconectando":
            ahora = perf_counter()
            if not self._limite_reconexion:
                self._limite_reconexion = ahora + PLAZO_RECONEXION_S
            self.proxima = min(ahora + INTERVALO_RECONEXION_S, self._limite_reconexion)
            self._mensaje_caida = self._mensaje_de_error(exc, explicar_fallo(exc))
        if fase == "cero":
            self.cero_pendiente = True
        self.estado, self.mensaje = "reconectando", "Reconectando…"

    @staticmethod
    def _sondear_reconexion(cliente, senales, limite):
        """Comprueba el transporte mediante una lectura, sin cambiar el mapa ni escribir en la planta."""
        timeout = cliente.timeout
        try:
            cliente.timeout = max(0.001, min(timeout, limite - perf_counter()))
            cliente.conectar()
            cliente.timeout = max(0.001, min(timeout, limite - perf_counter()))
            if isinstance(cliente, ClienteModbus):
                leer_entradas(cliente, senales)
            else:
                cliente.catalogo()
                cliente.ultimo_envio = None
        finally:
            cliente.timeout = timeout
            if not isinstance(cliente, ClienteModbus) and cliente.conexion is not None:
                cliente.conexion.timeout = timeout
                if cliente.conexion.sock is not None:
                    cliente.conexion.sock.settimeout(timeout)

    def _avanzar_reconexion(self):
        if self.futuro is not None:
            return
        ahora = perf_counter()
        if ahora >= self._limite_reconexion:
            self.estado, self.mensaje = "error", self._mensaje_caida
            self.en_marcha = self.reiniciando = False
            self.cliente.cerrar()
        elif ahora >= self.proxima:
            self.proxima = min(ahora + INTERVALO_RECONEXION_S, self._limite_reconexion)
            senales = self.adaptador.entradas or salidas_asignadas(self.adaptador)
            self._enviar("reconexion", self._sondear_reconexion, self.cliente, senales[:1], self._limite_reconexion)

    def _recuperar_intercambio(self):
        self.estado = "diagnostico" if self.fallo_motor else "conectado"
        if self.fallo_motor:
            self.mensaje = "Motor detenido · solicitando cero · reconecta para continuar"
        elif self._ejecutar:
            self.mensaje = "Conectado · Ejecutando · intercambio de sensores y actuadores activo"
        elif self._salidas_seguras is not None or self.escritos:
            self.mensaje = "Conectado · En pausa · observando las entradas"
        else:
            self.mensaje = "Conectado · observación de entradas · sin salidas asignadas"
        self.proxima = 0

    def _confirmar_recuperacion(self, fase):
        if not self._limite_reconexion or self.estado not in ("conectado", "diagnostico"):
            return
        # Un sondeo de lectura puede funcionar mientras las escrituras aún fallan.
        if fase == "leer" and (self._ejecutar or self._salidas_seguras is not None):
            return
        if fase in ("leer", "escribir", "seguras", "cero"):
            self._limite_reconexion = 0
            self._mensaje_caida = ""

    def _poner_adaptador(self, adaptador):
        if adaptador.config.modo == "directo":
            adaptador.conservar_lecturas(self.adaptador)
        self.adaptador = adaptador

    def _procesar_entradas_directas(self, muestra):
        visibles, valores, invalidas = self.adaptador.procesar_entradas(muestra)
        config = self.adaptador.config
        for fallo in invalidas:
            clave = (config.host, config.puerto, fallo.id, fallo.tipo, fallo.motivo)
            if clave not in self._fallos_entrada_vistos:
                self._fallos_entrada_vistos.add(clave)
                self._fallos_entrada_pendientes.append(fallo)
        return visibles, valores

    def _recoger_inicio(self, muestra):
        self.muestra = muestra
        self.estado, self.mensaje = "conectado", "Conectado · actuadores a cero · pulsa Play"
        self.escritos = self.adaptador.valores_salida(cero=True)
        if self.adaptador.sesion is None:
            self.mensaje = ("Conectado · En pausa · salidas a cero · observando las entradas" if self.escritos else
                            "Conectado · observación de entradas · sin salidas asignadas")
        if self._vinculo_pendiente is not None:
            (sesion, config, documento), self._vinculo_pendiente = self._vinculo_pendiente, None
            if config.modo == "directo":
                from .reconciliar import reconciliar
                # El catálogo puede haber actualizado las identidades desde que se pulsó Play.
                doc_actual = documento or self._documento or self.adaptador.documento
                reconciliar(config, doc_actual, self.cliente.senales.values())
            self.vincular(sesion, config, documento)

    def _aplicar_lectura(self, ejecutar, descartar, resultado, valores_entrada, inicio_lectura):
        adaptador = self.adaptador
        sesion = adaptador.sesion
        if sesion is None or not ejecutar or descartar or self.fallo_motor:
            return
        if sesion.status not in ("preparada", "pausada-estable"):
            return
        directa = adaptador.config.modo == "directo"
        if directa and sesion.status == "preparada":
            if self.cliente._catalogo_pendiente or not adaptador.tiene_lecturas_iniciales():
                return
        self._inicio_ciclo = inicio_lectura
        inicio_evolucion = perf_counter()
        if directa:
            adaptador.aplicar_valores(valores_entrada)
        else:
            adaptador.aplicar(resultado)
        self.medidas["evolucion_ms"] = (perf_counter() - inicio_evolucion) * 1000
        if sesion.status == "pausada-estable":
            self.en_marcha = True
            self.mensaje = "Conectado · Ejecutando · intercambio de sensores y actuadores activo"
            valores = adaptador.valores_salida()
            self._enviar("escribir", self._escribir, valores, list(adaptador.salidas))

    def _cortar_por_senales_perdidas(self):
        self._mapa_pendiente = None
        self._cero_al_cerrar = self._cero_de_cierre()
        self._salidas_seguras = None
        self.en_marcha = False
        self._ejecutar = False
        self.reiniciando = False
        self.requiere_arreglar = True
        self._estado_al_cerrar = "error"
        self._texto_cierre = MENSAJE_SENALES_CAMBIADAS
        self.estado = "cerrando"
        self.mensaje = "Desconectando · salidas a cero…" if self._cero_al_cerrar else "Desconectando…"
        self._limite_reconexion = 0
        self._mensaje_caida = ""

    def tomar_fallos_entrada(self):
        """Entrega al escritorio las incidencias nuevas, incluso si la señal ya se recuperó."""
        fallos, self._fallos_entrada_pendientes = self._fallos_entrada_pendientes, []
        return fallos

    def _tick_red(self, ejecutar=False):
        """Recoger red y aplicar muestras; llamar exclusivamente desde el hilo de sesión."""
        if self._cerrado:
            return
        self.solicitar_ejecucion(ejecutar and not self.reiniciando)
        if self.futuro is not None and self.futuro.done():
            futuro, fase = self.futuro, self.fase
            generacion = self._generacion_peticion
            marcas = self._marcas_peticion
            ahora = perf_counter()
            if generacion == self._generacion:
                self.medidas[f"{fase}_red_ms"] = (marcas["fin"] - marcas["inicio"]) * 1000
                self.medidas[f"{fase}_espera_ms"] = (ahora - marcas["fin"]) * 1000
            self.futuro = None
            mapa = None
            if fase == "mapa":
                mapa, self._mapa_en_vuelo = self._mapa_en_vuelo, None
            try:
                resultado = futuro.result()
                if fase == "mapa" and self.estado != "cerrando" and generacion == self._generacion:
                    nuevo,documento=resultado
                    if not self._ejecutar and nuevo.sesion is not None:
                        nuevo=self._monitor(nuevo.config, documento)
                    self._poner_adaptador(nuevo)
                    self.muestra={};self.escritos={};self.proxima=0
                    self._documento=documento
                    self._generacion+=1
                elif fase == "catalogo" and self.estado != "cerrando" and generacion == self._generacion:
                    doc_actual = self._documento or self.adaptador.documento
                    if self.cliente.actualizar_catalogo(self.adaptador, doc_actual, resultado):
                        activos = {u.variable for u in self.adaptador.config.uniones if not u.motivo}
                        self.muestra = {k: v for k, v in self.muestra.items() if k in activos}
                        self.escritos = {k: v for k, v in self.escritos.items() if k in activos}
                        sufijo = " · " + self._avisos_en_mensaje
                        if self._avisos_en_mensaje and self.mensaje.endswith(sufijo):
                            self.mensaje = self.mensaje[:-len(sufijo)]
                            self._avisos_en_mensaje = ""
                    if uniones_perdidas(self.adaptador.config, doc_actual, resultado):
                        self._cortar_por_senales_perdidas()
                elif fase == "cero-cierre":
                    self.escritos = resultado
                    if self._estado_al_cerrar != "error":
                        self._texto_cierre = "Desconectado · salidas a cero"
                elif fase == "reconexion" and self.estado == "reconectando":
                    if marcas["fin"] < self._limite_reconexion:
                        self._recuperar_intercambio()
                elif (fase == "seguras" and self.estado != "cerrando" and generacion != self._generacion
                      and self._salidas_seguras is not None and self._salidas_seguras is self._seguras_en_vuelo):
                    # Play (`vincular`) llegó con el cero de Pausa ya enviado: la respuesta es de la ejecución anterior pero
                    # confirma ese mismo cero, que no se repite (si no llega, es el fallo de red de abajo: el cero no se da por hecho)
                    self._salidas_seguras = self._seguras_en_vuelo = None
                elif self.estado != "cerrando" and generacion == self._generacion:
                    directa = self.adaptador.config.modo == "directo"
                    valores_entrada = None
                    if directa and fase in ("inicio", "leer", "prueba"):
                        resultado, valores_entrada = self._procesar_entradas_directas(resultado)
                    if fase == "prueba":
                        self.estado, self.mensaje = "desconectado", "Conexión probada; no se han escrito actuadores"
                    elif fase == "inicio":
                        self._recoger_inicio(resultado)
                    elif fase == "leer":
                        cambios = {k: v for k, v in resultado.items() if k in self.muestra and self.muestra[k] != v}
                        if cambios:
                            self._cambios_entradas.append((marcas["fin"], cambios))
                        anterior = self._ultima_lectura
                        if anterior is not None and anterior[0] == generacion:
                            self.medidas["sondeo_ms"] = (marcas["inicio"] - anterior[1]) * 1000
                            self.medidas["sondeo_max_ms"] = max(self.medidas.get("sondeo_max_ms", 0), self.medidas["sondeo_ms"])
                        self._ultima_lectura = (generacion, marcas["inicio"])
                        self.muestra = resultado
                        descartar = self._descartar_lectura
                        self._descartar_lectura = False
                        self._aplicar_lectura(ejecutar, descartar, resultado, valores_entrada, marcas["inicio"])
                    elif fase in ("escribir", "cero"):
                        apagadas = [k for k, v in resultado.items() if v is False and self.escritos.get(k) is True]
                        if fase == "escribir" and apagadas:
                            variables = self.adaptador.sesion.cm.variables
                            self.ultima_parada = {
                                "salidas": [variables[k].name for k in apagadas],
                                "entradas": [{"antes_ms": (marcas["fin"] - cuando) * 1000,
                                              "valores": {variables[k].name: v for k, v in cambios.items()}}
                                             for cuando, cambios in self._cambios_entradas],
                            }
                        self.escritos = resultado
                        if fase == "escribir":
                            self.medidas["ciclo_ms"] = (marcas["fin"] - self._inicio_ciclo) * 1000
                            self.medidas["ciclo_max_ms"] = max(self.medidas.get("ciclo_max_ms", 0), self.medidas["ciclo_ms"])
                        if fase == "cero":
                            self.mensaje = "Motor detenido · cero confirmado · desconecta y corrige el diagnóstico"
                    elif fase == "cerrar":
                        self.estado, self.mensaje = "desconectado", "Desconectado · salidas no garantizadas"
                    elif fase == "seguras":
                        # un cero unido (`observar`) también pone a cero lo del mapa anterior: eso ya no se muestra
                        self.escritos = {k: v for k, v in resultado.items() if not isinstance(k, tuple)}
                        self._salidas_seguras = self._seguras_en_vuelo = None
                self._confirmar_recuperacion(fase)
            except Exception as exc:
                if fase == "inicio":
                    self._vinculo_pendiente = None
                if isinstance(exc, SenalesCambiadasError):
                    self.estado, self.mensaje = "error", str(exc)
                    self.requiere_arreglar = True
                    self.en_marcha = False
                    self.reiniciando = False
                    self._cero_al_cerrar = None
                    self.cliente.cerrar()
                    return
                if (isinstance(exc, (PerdidaModbus, PerdidaDirecta))
                        and self.estado in ("conectado", "diagnostico", "reconectando")):
                    if mapa is not None and generacion == self._generacion and self._mapa_pendiente is None:
                        self._mapa_pendiente = mapa
                    self._perdida_de_red(exc, fase)
                    self._avanzar_reconexion()
                    return
                # También incluye conversión inválida: no seguir controlando con muestras malas.
                frase = explicar_fallo(exc)  # solo cambia el texto: una frase legible y, detrás, el detalle técnico
                if isinstance(exc, ErrorConversion):  # ya viene redactado para el usuario: sin detalle técnico detrás
                    frase = str(exc).rstrip(".")
                if self.estado == "cerrando":  # el usuario acaba de desconectar: se le dice eso, no que reconecte
                    self.requiere_arreglar = False
                    self._estado_al_cerrar = "desconectado"
                    detalle = f" Detalle: {exc}" if frase and not isinstance(exc, ErrorConversion) else ""
                    motivo = f"{frase or exc}.{detalle}"
                    if fase in ("inicio", "prueba") and not self._tcp_abierto:  # nunca hubo conexión: no se intentó ningún cero
                        texto = f"Desconectado · no se llegó a conectar: {motivo}"
                    elif fase == "prueba":  # la prueba no escribe nada: no hay salidas que garantizar
                        texto = f"Desconectado · la prueba de conexión se interrumpió: {motivo}"
                    else:
                        texto = f"Desconectado · salidas no garantizadas · no se pudo poner a cero la planta: {motivo}"
                    self.estado, self.mensaje = "error", texto
                else:
                    self.estado, self.mensaje = "error", self._mensaje_de_error(exc, frase)
                self.en_marcha = False
                self.reiniciando = False
                self._cero_al_cerrar = None
                self.cliente.cerrar()  # la petición ya ha terminado
        if self.estado == "cerrando":
            if self.futuro is None:
                if self.fase == "cerrar":
                    self.estado, self.mensaje = self._estado_al_cerrar, self._texto_cierre
                    self._estado_al_cerrar = "desconectado"
                elif self._cero_al_cerrar is not None:
                    senales, valores = self._cero_al_cerrar
                    self._cero_al_cerrar = None
                    self._enviar("cero-cierre", self._escribir, valores, senales)
                else:
                    self._enviar("cerrar", self.cliente.cerrar)
            return
        if self.estado == "reconectando":
            self._avanzar_reconexion()
            return
        if self.estado not in ("conectado", "diagnostico"):
            return
        if self._mapa_pendiente is not None and self.futuro is None:
            config,documento=self._mapa_pendiente
            self._mapa_en_vuelo = self._mapa_pendiente
            self._mapa_pendiente=None
            sesion=self.adaptador.sesion
            nuevo=self._adaptador(config, sesion) if sesion is not None else self._monitor(config, documento)
            destinos={(s.variable,s.area,s.direccion,s.formato) for s in salidas_asignadas(nuevo)}
            retiradas=[s for s in salidas_asignadas(self.adaptador) if (s.variable,s.area,s.direccion,s.formato) not in destinos]
            if sesion is None:
                previos={(s.area,s.direccion) for s in salidas_asignadas(self.adaptador)}
                retiradas += [s for s in salidas_asignadas(nuevo) if (s.area,s.direccion) not in previos]
            self._enviar("mapa",self._cambiar_mapa,nuevo,documento,retiradas)
            return
        if self._salidas_seguras is not None:
            if self.futuro is None:
                senales, valores = self._salidas_seguras
                self._seguras_en_vuelo = self._salidas_seguras
                self._enviar("seguras", self._escribir, valores, senales)
            return
        if self.reiniciando:
            # Sesión nueva: no se escribe nada hasta leer y aplicar las entradas. Mientras queda algo en vuelo de la ejecución
            # anterior (su respuesta se descarta por la generación) se espera; después se sale de aquí SIN leer en este mismo
            # tic: la lectura se pide con la ejecución ya solicitada (si no, `_descartar_lectura` la tiraría) y es la que se
            # aplica, de modo que la primera escritura ya lleva las entradas de la planta.
            if self.futuro is None:
                self.reiniciando = False
            return
        sesion = self.adaptador.sesion
        if sesion is not None and sesion.status not in ("preparada", "pausada-estable") and not self.fallo_motor:
            self.fallo_motor = self.cero_pendiente = True
            self.en_marcha = False
            self.estado, self.mensaje = "diagnostico", "Motor detenido · solicitando cero · reconecta para continuar"
        if self.futuro is not None:
            return
        if self.cero_pendiente:
            self.cero_pendiente = False
            self._enviar("cero", self._escribir, self.adaptador.valores_salida(cero=True), list(self.adaptador.salidas))
        elif (self.adaptador.config.modo == "directo" and not self.fallo_motor
              and getattr(self.cliente, "_catalogo_pendiente", False)):
            self.cliente._catalogo_pendiente = False
            self._enviar("catalogo", self.cliente.catalogo)
        elif not self.fallo_motor and perf_counter() >= self.proxima:
            self.proxima = perf_counter() + self.adaptador.config.periodo_ms / 1000
            self._enviar("leer", self._leer, self.cliente, self.adaptador.entradas)

    def _escribir(self, valores, senales=None):
        resultado = self._publicar(self.cliente, self.adaptador.salidas if senales is None else senales, valores)
        return resultado if self.adaptador.config.modo == "directo" else valores

    def renovar_trabajador(self):
        """Tras cerrar el transporte y parar el control, espera a que termine el trabajador anterior."""
        if self.activo or self.futuro is not None:
            raise RuntimeError("Espera a que se cierre la conexión")
        self.executor.shutdown()
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="modbus")

    def cerrar(self):
        # No destruir un trabajador activo: el cierre se serializa después de la petición.
        if self._cerrado:
            return
        self._cerrado = True
        cero = self._cero_al_cerrar or self._cero_de_cierre()  # el cero va antes de cerrar el TCP (mejor esfuerzo)
        self._cero_al_cerrar = None
        self.estado = "desconectado"
        if self.cliente is not None:
            self.executor.submit(self._cerrar_tras_cero, cero)
        self.executor.shutdown(wait=False, cancel_futures=False)

    def _cerrar_tras_cero(self, cero):
        """En el trabajador, tras lo pendiente: el cero, si lo hay, y el cierre del TCP pase lo que pase (si la red falla, se
        cierra igual)."""
        try:
            if cero is not None:
                self._publicar(self.cliente, *cero)
        except Exception:  # noqa: BLE001 - mejor esfuerzo: ya no hay a quién avisar
            pass
        finally:
            self.cliente.cerrar()

    @staticmethod
    def _adaptador(config, sesion):
        if config.modo == "directo":
            from .adaptador_directo import AdaptadorDirecto
            return AdaptadorDirecto(config, sesion)
        return Adaptador(config, sesion)

    @staticmethod
    def _monitor(config, documento):
        if config.modo == "directo":
            from .adaptador_directo import MonitorDirecto
            return MonitorDirecto(config, documento)
        return MonitorEntradas(config, documento)

    @staticmethod
    def _cliente(config):
        if config.modo == "directo":
            from .intercambio_directo import TransporteDirecto
            return TransporteDirecto(config)
        return ClienteModbus(config.host, config.puerto, config.unidad, config.timeout_ms / 1000)

    @staticmethod
    def _leer(cliente, senales):
        from .intercambio_directo import TransporteDirecto
        if isinstance(cliente, TransporteDirecto):
            return cliente.leer(senales)
        return leer_entradas(cliente, senales)

    def _publicar(self, cliente, senales, valores):
        from .intercambio_directo import TransporteDirecto
        if isinstance(cliente, TransporteDirecto):
            return cliente.escribir(senales, valores, forzar=self.fase != "escribir")
        return escribir_salidas(cliente, senales, valores)

    def tick(self, ejecutar=False):
        self._tick_red(ejecutar)
        from .intercambio_directo import TransporteDirecto
        if (self.estado != "reconectando" and not self.requiere_arreglar
                and isinstance(self.cliente, TransporteDirecto) and self.cliente.avisos):
            avisos = " · ".join(dict.fromkeys(self.cliente.avisos))
            if self._avisos_en_mensaje and avisos != self._avisos_en_mensaje:
                sufijo = " · " + self._avisos_en_mensaje
                if self.mensaje.endswith(sufijo):
                    self.mensaje = self.mensaje[:-len(sufijo)]
            if avisos not in self.mensaje:
                self.mensaje += " · " + avisos
            self._avisos_en_mensaje = avisos
