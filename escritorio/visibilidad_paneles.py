"""Gestiona el plegado de Variables y la visibilidad de la traza."""


class VisibilidadPaneles:
    def __init__(self, ventana):
        self.v = ventana
        self.ancho_edicion = None
        self.abiertos = {}
        for nombre in ("derecho", "inferior"):
            abierto = ventana.ajustes.value(f"paneles/{nombre}", nombre != "inferior", type=bool)
            self.abiertos[nombre] = abierto

        ventana.ajustes.remove("paneles/izquierdo")
        ventana.ajustes.remove("paneles/derecho/visible")
        self.traza_habilitada = ventana.ajustes.value("paneles/inferior/visible", self.abiertos["inferior"], type=bool)

    def activar_traza(self, visible):
        self.traza_habilitada = visible
        self.mostrar("inferior", visible)

    def mostrar(self, nombre, abierto, guardar=True):
        v = self.v
        if nombre == "derecho" and v.modo == "simular":
            guardar = False
        if guardar:
            self.abiertos[nombre] = abierto
        v._desplegar_panel(nombre, abierto, guardar)
        if nombre == "derecho":
            return

        if guardar:
            self.traza_habilitada |= abierto
            v.ajustes.setValue("paneles/inferior/visible", self.traza_habilitada)
        v._plegables[nombre].setVisible(self.traza_habilitada and v.modo == "simular")
        v.a_inferior.blockSignals(True)
        v.a_inferior.setChecked(self.traza_habilitada)
        v.a_inferior.blockSignals(False)

    def alternar(self, nombre):
        self.mostrar(nombre, not self.v._plegables[nombre].abierto)

    def reponer_modo(self, nombre, editar, guardado):
        abierto = self.abiertos[nombre]
        if nombre == "derecho":
            self._reponer_derecho(abierto)
            return
        if nombre == "inferior":
            if not editar:
                abierto = False
            elif guardado is not None:
                abierto = self.abiertos[nombre] = guardado["inferior"]
        self.mostrar(nombre, abierto, guardar=False)

    def _reponer_derecho(self, abierto):
        v = self.v
        if v.modo == "simular":
            if self.ancho_edicion is not None:
                return
            panel = v._plegables["derecho"]
            self.ancho_edicion = panel.width() if panel.abierto else v._tamanos_paneles["derecho"]
            with v.candado:
                conectado = v.modbus.estado in ("conectado", "reconectando")
            abierto, ancho = not conectado, v._minimo_panel("derecho")
        elif self.ancho_edicion is not None:
            ancho, self.ancho_edicion = self.ancho_edicion, None
            abierto = abierto and "derecho" not in v._auto_plegados
        else:
            self.mostrar("derecho", abierto, guardar=False)
            return
        self.mostrar("derecho", abierto, guardar=False)
        v._tamanos_paneles["derecho"] = ancho
        v._anchos_laterales(ancho)

    def restaurar(self):
        for nombre, abierto in self.abiertos.items():
            self.mostrar(nombre, abierto, guardar=False)
