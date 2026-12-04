"""Presentación incremental de la conexión; la red sigue en el trabajador del coordinador."""
from copy import copy, deepcopy
from time import perf_counter

from .errores import registrar_lecturas_invalidas


class RefrescoConexion:
    def __init__(self, ventana):
        self.w = ventana
        self.estado = None
        self.ocupacion = None
        self.tiempos = None
        self.tablas = None
        self._firma_uniones = None
        self._uniones = []
        self._cliente_descartado = None
        self.catalogo_pendiente = False

    def descartar_cliente(self, cliente):
        """Evita volver a pintar el catálogo del proyecto anterior mientras termina de desconectar o tras cerrarse."""
        self._cliente_descartado = cliente

    def actualizar(self):
        w = self.w
        m = w.modbus
        ahora = perf_counter()
        arrastrando = w.edicion is not None and w.edicion.arrastre is not None
        periodo = .2 if arrastrando else .1
        if m.activo and ahora - w._ultimo_refresco_modbus < periodo:
            return
        w._ultimo_refresco_modbus = ahora
        p = w.panel_es
        # E7: lo que el hilo de control puede estar cambiando se copia con el candado cogido; después se pinta sin él (nunca se retiene en un dibujo)
        with w.candado:
            copia = {"estado": m.estado, "mensaje": m.mensaje, "activo": m.activo, "medidas": dict(m.medidas),
                     "parada": deepcopy(m.ultima_parada), "muestra": dict(m.muestra), "escritos": dict(m.escritos),
                     "adaptador": m.adaptador is not None,
                     "redondeos": (
                dict(m.adaptador.redondeos)
                if m.activo and m.estado != "cerrando" and m.adaptador is not None
                else {}
            ),
                     "entradas": list(m.adaptador.entradas) if m.adaptador is not None else [],
                     "salidas_control": list(getattr(m.adaptador, "salidas_control", [])) if m.adaptador is not None else [],
                     "requiere_arreglar": m.requiere_arreglar}
            avisos_entrada = dict(m.adaptador.avisos_entrada) if copia["activo"] and copia["adaptador"] else {}
            fallos_entrada = m.tomar_fallos_entrada()
            foto_catalogo = self._foto_catalogo()
            self.catalogo_pendiente = bool(
                m.activo
                and (
                    m.estado in ("conectando", "cerrando", "reconectando")
                    or (m.futuro is not None and m.fase in ("inicio", "mapa", "catalogo") and not m.futuro.done())
                    or getattr(m.cliente, "_catalogo_pendiente", False)
                )
            )
        registrar_lecturas_invalidas(fallos_entrada)
        if foto_catalogo is not None:
            p.directa.refrescar_catalogo(foto_catalogo)
        ocupacion = (copia["activo"], p.directa.revision_dibujo, p.config.modo)
        if ocupacion != self.ocupacion:
            self.ocupacion = ocupacion
            p.ocupado(copia["activo"])
        estado = (copia["estado"], copia["mensaje"], copia["requiere_arreglar"], p.escala, p.letra)
        if estado != self.estado:
            self.estado = estado
            w._recordar_conexion()
            p.mostrar_estado(copia["estado"], copia["mensaje"], arreglar=copia["requiere_arreglar"])
        if not copia["activo"]:
            w._sincronizar_es()
        tiempos = (copia["medidas"], copia["parada"])
        if tiempos != self.tiempos:
            self.tiempos = tiempos
            p.mostrar_tiempos(*tiempos)
        p.mostrar_redondeos(copia["redondeos"], avisos_entrada)
        if w.modo == "simular" and w.paginas_es.currentIndex() == 0:
            w.refrescar()
        elif copia["adaptador"] and copia["activo"] and copia["estado"] != "cerrando":
            p.mostrar_muestra(copia["muestra"], copia["entradas"], copia["escritos"], copia["salidas_control"])
        # Deja tiempo a Qt para atender otros eventos aunque un dibujo tarde más que el periodo de refresco.
        w._ultimo_refresco_modbus = perf_counter()

    def _foto_catalogo(self):
        m = self.w.modbus
        # Preparar un catálogo o un mapa publica estructuras de Python desde el trabajador.
        # Se copian con el candado cogido después de completar la petición; el redibujo se hace fuera del candado.
        arreglar = m.estado == "error" and m.requiere_arreglar
        if m.estado in ("cerrando", "conectando") or (m.estado == "error" and not arreglar):
            return None
        if m.futuro is not None and (arreglar or m.fase in ("inicio", "mapa", "catalogo")) and not m.futuro.done():
            return None
        from conexion.intercambio_directo import TransporteDirecto
        cliente = m.cliente
        if not isinstance(cliente, TransporteDirecto) or cliente is self._cliente_descartado:
            return None
        if getattr(cliente, "_catalogo_pendiente", False) and not arreglar:
            return None
        if not m.activo and not cliente.senales and not arreglar:
            return None
        cfg = m.adaptador.config if m.adaptador is not None else cliente.config
        mapa_pendiente = not m.activo or m._mapa_pendiente is not None or (m.futuro is not None and m.fase == "mapa")
        return {
            "cliente": cliente,
            "modelo": cfg.modelo,
            "uniones": self._copia_uniones(cfg.uniones),
            "senales": [dict(s) for s in list(cliente.senales.values())],
            "avisos": list(cliente.avisos),
            "mapa_pendiente": mapa_pendiente,
        }

    def _copia_uniones(self, uniones):
        """(Con el candado cogido.) Las uniones cambian rara vez: se copian solo cuando cambia su firma y, si no, vale la
        copia anterior, que nadie modifica (`refrescar_catalogo` hace su propia copia antes de guardarlas en el panel).
        Copiarlas con deepcopy en cada refresco lo hacía unas cuatro veces más lento (SX11). Cada unión es un dataclass
        de textos: una copia superficial por unión equivale a deepcopy."""
        firma = tuple(tuple(vars(u).values()) for u in uniones)
        if firma != self._firma_uniones:
            self._firma_uniones, self._uniones = firma, [copy(u) for u in uniones]
        return self._uniones

    def tablas_cambiadas(self, modelo, estado):
        if self.w.panel_es.config.modo != "directo":
            return True
        firma = (id(modelo), estado.get("outputs"), estado.get("values"),
                 estado.get("temporal"), self.w._escala)
        if firma == self.tablas:
            return False
        self.tablas = firma  # (sin copia: `Vista.state()` da objetos nuevos cada vez y nadie los cambia después)
        return True
