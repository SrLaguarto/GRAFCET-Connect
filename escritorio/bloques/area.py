"""Área de trabajo (`AreaBloques`): edición, selección, portapapeles y arrastre en el carril."""
from __future__ import annotations

import copy
import json
from typing import Any, Callable

from PySide6.QtCore import QEvent, QMimeData, QPoint, QPointF, QRectF, Qt
from PySide6.QtCore import Signal
from PySide6.QtGui import QColor, QKeySequence, QPainter, QPen
from PySide6.QtWidgets import QApplication, QMenu

from .. import estilo
from .arbol import (
    AVISO_FLANCO_TEMP,
    _contiene_flanco,
    _es_dentro_de_temp,
    anadir_hueco,
    con_nodo,
    hijos,
    mover,
    nuevo,
    obtener,
    primer_hueco,
    quitar_hueco,
    soltar,
    soltar_en_mas,
)
from .arrastre import MIME, MIME_FORMULA, MIME_TIPO, _ARRASTRE
from .dibujo import GUIA, MARGEN, Motor, _Caja, _rejilla, ficha_cadena
from .formulas import arbol_a_texto, etapa_visible, texto_a_arbol, texto_a_arbol_valor
from .modificadores import (
    MODIFICADORES,
    _buscar_etiqueta,
    _insertar_en_posicion,
    _mover_en_posicion,
    _quitar_limpio,
    _raiz_yo,
    _rutas_ar,
    _rutas_lista,
    a_lista,
    a_lista_ar,
    alternar_modificador,
    cadena_modificadores,
    cambiar_conector_lista,
    cambiar_operador_ar,
    de_lista,
    desenvolver_en,
    envolver,
    envolver_varios,
)
from .superficie import _Superficie


class AreaBloques(_Superficie):
    """El área de trabajo: el árbol de bloques, con un hueco como raíz si está vacía. Recibe los bloques que se sueltan
    (de la paleta o de ella misma) y los arrastres de una pieza a otra. `modificado` se emite en cada cambio hecho
    con el ratón o con las operaciones de abajo; `poner_arbol` no lo emite."""
    modificado = Signal()
    seleccion_cambiada = Signal()  # se eligió o se dejó de elegir un bloque
    mueve = True

    def __init__(self, fuente: Callable[[], tuple[dict[str, tuple[str, str]], list[str]]], grupo: str = "",
                 valor: bool = False) -> None:
        super().__init__(fuente, grupo)
        self.valor = valor  # el área de un valor numérico: su texto se lee con las reglas de los valores
        self.motor.valor_modo = valor
        self._raices = [None]
        self.previo: dict[str, Any] | None = None
        self._bloque_sel: tuple | None = None
        self._bloques_sel: list[tuple] = []
        self._hueco_sel: tuple | None = None
        self._destino_par: tuple | None = None  # grupo `( … )` enfocado donde se insertan los siguientes bloques
        self._marca_drop: dict[str, Any] | None = None  # guía visual de inserción (antes / después / dentro)
        self._resalte_mas: QRectF | None = None
        self._propio = False
        self._fuera = False
        self.arrastrando.connect(self._al_arrastrar)
        self.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)
        self.setAcceptDrops(True)
        self.setToolTip("Para eliminar un bloque, arrástralo fuera o pulsa Supr")

    @property
    def arbol(self) -> dict[str, Any] | None:
        return self._raices[0]

    def marcar_huecos(self, resaltar: bool) -> None:
        """Remarca (o no) los huecos vacíos del área: la fórmula está a medias y se avisa de lo que falta."""
        if resaltar != self.motor.resaltar_huecos:
            self.motor.resaltar_huecos = resaltar
            self.update()

    def _sincronizar_motor(self) -> None:
        self.motor.activo = self._bloque_sel
        self.motor.seleccionados = set(self._bloques_sel) if self._bloques_sel else ({self._bloque_sel} if self._bloque_sel else set())
        self.motor.destino_par = self._destino_par

    def poner_arbol(self, arbol: dict[str, Any] | None) -> None:
        if arbol != self.arbol:
            self.terminar_campo()
        self._raices = [copy.deepcopy(arbol)]
        self._bloque_sel = None
        self._bloques_sel = []
        self._destino_par = None
        self._sincronizar_motor()
        self.invalidar()

    def texto(self) -> str:
        return arbol_a_texto(self.arbol)

    def _maqueta(self, ancho: float) -> tuple[list[tuple[_Caja, float, float]], float]:
        self._sincronizar_motor()
        if self.arbol is None:
            w_hint = min(max(200.0, self.motor.m.horizontalAdvance(GUIA) + 32.0), max(80.0, ancho - 2 * MARGEN))
            c = _Caja(None, (0,), w_hint, 36.0)
        else:
            c = self.motor.caja(self.arbol, (0,), ancho - 2 * MARGEN)
        return [(c, float(MARGEN), float(MARGEN))], c.h + 2 * MARGEN

    def _validar(self, i: int, nueva: dict[str, Any] | None) -> str:
        """Un valor escrito a mano debe poder leerse otra vez como bloques."""
        try:
            (texto_a_arbol_valor if self.valor else texto_a_arbol)(arbol_a_texto(nueva), *self._datos())
        except ValueError as e:
            return f"No válido: {e}"
        return ""

    def _datos(self) -> tuple[dict[str, tuple[str, str]], list[str]]:
        return self.motor.fuente()

    # -- operaciones (lo que hacen el ratón y las pruebas)
    def _rechazar_flanco_en_temp(self, ruta: tuple | None, nodo: dict[str, Any] | None) -> bool:
        """IM1 (24-nov-2026): impide usar o soltar un flanco dentro de la base de un temporizador."""
        if ruta is None or nodo is None:
            return False
        pos = tuple(ruta)
        if _es_dentro_de_temp(self.arbol, pos) and _contiene_flanco(nodo):
            self.avisa.emit(AVISO_FLANCO_TEMP)
            return True
        if nodo.get("k") == "temp" and nodo.get("a") is None and self.arbol is not None:
            try:
                destino = obtener(self.arbol, pos)
            except KeyError:
                destino = None
            if _contiene_flanco(destino):
                self.avisa.emit(AVISO_FLANCO_TEMP)
                return True
        return False

    def soltar(self, ruta: tuple | None, nodo: dict[str, Any], origen: tuple | None = None) -> bool:
        """Suelta `nodo` en la `ruta` (hueco o bloque; sin ruta, lo añade al final del carril o al grupo activo)."""
        if ruta is None:
            if self.arbol is None:
                ruta = ()
            elif origen is None:
                # Arrastrar una nueva variable u operador sobre cualquier zona libre del carril lo añade directamente
                return self.insertar(nodo)
            else:
                return False
        ruta = tuple(ruta)
        if self._rechazar_flanco_en_temp(ruta, nodo):
            return False
        try:
            if origen is None and nodo["k"] in MODIFICADORES and nodo["a"] is None \
                    and ficha_cadena(obtener(self.arbol, ruta)) is not None:
                nueva = alternar_modificador(self.arbol, ruta, nodo["k"])
            else:
                nueva = mover(self.arbol, tuple(origen), ruta) if origen is not None else soltar(self.arbol, ruta, nodo)
        except KeyError:
            return False
        if nueva == self.arbol:
            return False
        self._fijar(0, nueva)
        return True

    def sustituir(self, nodo: dict[str, Any] | None) -> bool:
        """Pone `nodo` como toda la fórmula (Pegar, Limpiar, una constante sola). Devuelve si cambió algo."""
        if nodo == self.arbol:
            return False
        self._fijar(0, nodo)
        return True

    def limpiar(self) -> bool:
        """Vacía la fórmula."""
        return self.sustituir(None)

    def _sitio_elegido(self) -> tuple | None:
        """La ruta del modelo del hueco o del bloque seleccionado (con su variable, si es una ficha con modificadores), o None."""
        sel = self._hueco_sel if self._hueco_sel is not None else self._bloque_sel
        return None if sel is None else tuple(self._destino(sel)[1:])

    def _elegir_ficha(self, ruta: tuple, siempre: bool = False) -> None:
        """Deja seleccionada la ficha con modificadores que contiene `ruta` (para seguir aplicándole modificadores o rellenar su hueco). Con
        `siempre`, también la que se quedó sin ellos."""
        try:
            externa, mods = cadena_modificadores(self.arbol, tuple(ruta))
            ficha = ficha_cadena(obtener(self.arbol, externa))
        except KeyError:
            return
        if (mods or siempre) and ficha is not None:
            self._bloque_sel = (0,) + tuple(externa)
            self._bloques_sel = [self._bloque_sel]
            self.setFocus()
            self.update()
            self.seleccion_cambiada.emit()

    def _anadir_en_contenedor(self, subarbol: dict[str, Any] | None, nodo: dict[str, Any]) -> dict[str, Any]:
        """Añade `nodo` al final de un contenedor (raíz o grupo `( … )`) conectado con `·` (AND) o `+` (aritmético)."""
        copia = copy.deepcopy(nodo)
        if subarbol is None:
            return copia
        if self.valor:
            return nuevo("ar", op="+", a=copy.deepcopy(subarbol), b=copia)
        ops, cons = a_lista(subarbol)
        return de_lista(ops + [copia], cons + ["y"])

    def _ruta_par_valido(self) -> tuple | None:
        if self._destino_par is None or self.arbol is None:
            return None
        r = tuple(self._partir(self._destino_par)[1])
        try:
            n = obtener(self.arbol, r)
        except KeyError:
            return None
        if n is not None and n["k"] == "par":
            return r
        return None

    def _envolver_en_temp(self, envoltorio: dict[str, Any]) -> bool:
        """Envuelve el bloque o los bloques seleccionados en un temporizador `t1/…/t2`."""
        if self.arbol is None:
            return False
        if len(self._bloques_sel) > 1:
            rutas = [tuple(self._partir(s)[1]) for s in self._bloques_sel]
            if any(_contiene_flanco(obtener(self.arbol, r)) for r in rutas):
                self.avisa.emit(AVISO_FLANCO_TEMP)
                return False
            nueva_par, ruta_grupo = envolver_varios(self.arbol, rutas)
            if nueva_par == self.arbol or ruta_grupo is None:
                return False
            par_nodo = obtener(nueva_par, ruta_grupo)
            temp_nodo = {**envoltorio, "a": par_nodo["a"]}
            nueva = con_nodo(nueva_par, ruta_grupo, temp_nodo)
            self._fijar(0, nueva)
            self._bloque_sel = (0,) + tuple(ruta_grupo)
            self._bloques_sel = [self._bloque_sel]
            self._sincronizar_motor()
            self.invalidar()
            self.seleccion_cambiada.emit()
            return True
        if self._bloque_sel is None:
            return False
        r = tuple(self._partir(self._bloque_sel)[1])
        nodo = obtener(self.arbol, r)
        if nodo is None:
            return False
        if _contiene_flanco(nodo):
            self.avisa.emit(AVISO_FLANCO_TEMP)
            return False
        inner = copy.deepcopy(nodo["a"]) if nodo["k"] == "par" and nodo["a"] is not None else copy.deepcopy(nodo)
        temp_nodo = {**envoltorio, "a": inner}
        nueva = con_nodo(self.arbol, r, temp_nodo)
        self._fijar(0, nueva)
        self._bloque_sel = (0,) + r
        self._bloques_sel = [self._bloque_sel]
        self._sincronizar_motor()
        self.invalidar()
        self.seleccion_cambiada.emit()
        return True

    def _seleccion_con_flanco(self) -> bool:
        if self.arbol is None:
            return False
        sels = self._bloques_sel or ([self._bloque_sel] if self._bloque_sel is not None else [])
        return any(_contiene_flanco(obtener(self.arbol, tuple(self._partir(s)[1]))) for s in sels)

    def insertar(self, nodo: dict[str, Any]) -> bool:
        """Inserción directa en el carril (o en el grupo `( … )` activo), sin exigir huecos `?` previos.
        Si hay un hueco `?` seleccionado explícitamente, lo rellena; si se pulsa `( … )` o `Temporizador` con bloques
        seleccionados, los envuelve; `1`/`0` en raíz sustituye la fórmula entera (como en la maqueta)."""
        if nodo["k"] in MODIFICADORES and nodo["a"] is None:
            return self.aplicar_modificador(nodo["k"])
        if nodo["k"] == "par" and nodo["a"] is None and self.hay_seleccion():
            return self.envolver_elegido()
        if nodo["k"] == "temp" and self.hay_seleccion() and not self.valor:
            if self._envolver_en_temp(nodo):
                return True
            if self._seleccion_con_flanco():
                return False
        if self._hueco_sel is not None:
            ruta_h = tuple(self._partir(self._hueco_sel)[1])
            return self.soltar(ruta_h, nodo)
        r_par = self._ruta_par_valido()
        if r_par is not None:
            if self._rechazar_flanco_en_temp(r_par + ("a",), nodo):
                return False
            par_actual = obtener(self.arbol, r_par)
            if par_actual["a"] is not None and nodo["k"] in ("var", "etapa", "vnum", "num", "const"):
                hueco_par = primer_hueco(par_actual["a"])
                if hueco_par is not None:
                    return self.soltar(r_par + ("a",) + hueco_par, nodo)
            nuevo_dentro = self._anadir_en_contenedor(par_actual["a"], nodo)
            nueva = con_nodo(self.arbol, r_par + ("a",), nuevo_dentro)
            self._fijar(0, nueva)
            self._destino_par = (0,) + r_par
            self._sincronizar_motor()
            self.invalidar()
            self.seleccion_cambiada.emit()
            return True
        # Si hay un hueco pendiente en la fórmula (por ej. un NOT ? o `a AND ?`) y se inserta una variable/constante, rellénalo
        if self.arbol is not None:
            hueco = primer_hueco(self.arbol)
            if hueco is not None and nodo["k"] in ("var", "etapa", "vnum", "num", "const"):
                return self.soltar(hueco, nodo)
        if not self.valor and nodo["k"] == "const":
            # Constante 1 o 0 en la raíz: sustituye la fórmula completa (maqueta `setRootConst`)
            self._fijar(0, copy.deepcopy(nodo))
            self._bloque_sel = (0,)
            self._bloques_sel = [(0,)]
            self._sincronizar_motor()
            self.update()
            self.seleccion_cambiada.emit()
            return True
        if self.arbol is None or (not self.valor and self.arbol["k"] == "const"):
            nueva = copy.deepcopy(nodo)
            self._fijar(0, nueva)
            if nodo["k"] == "par":
                self._destino_par = (0,)
                self._sincronizar_motor()
                self.invalidar()
                self.seleccion_cambiada.emit()
            return True
        # Inserción directa al final del carril raíz (conectada automáticamente con `·` o `+`)
        nueva = self._anadir_en_contenedor(self.arbol, nodo)
        self._fijar(0, nueva)
        if nodo["k"] == "par":
            rutas_r = _rutas_lista(nueva, ()) if not self.valor else [("b",)]
            if rutas_r:
                self._destino_par = (0,) + tuple(rutas_r[-1])
                self._sincronizar_motor()
                self.invalidar()
                self.seleccion_cambiada.emit()
        return True

    def quitar_modificadores(self) -> bool:
        """Botón «Normal» de la barra contextual: quita NOT, ↑ y ↓ de los bloques seleccionados."""
        sels = list(self._bloques_sel) if self._bloques_sel else ([self._bloque_sel] if self._bloque_sel else [])
        if not sels or self.arbol is None:
            return False
        nueva = self.arbol
        nuevas_sel: list[tuple] = []
        for sel in sels:
            r = tuple(self._partir(sel)[1])
            try:
                ext, mods = cadena_modificadores(nueva, r)
                if mods:
                    hoja = obtener(nueva, ext + ("a",) * len(mods))
                    nueva = con_nodo(nueva, ext, copy.deepcopy(hoja))
                nuevas_sel.append((0,) + tuple(ext))
            except KeyError:
                continue
        if nueva == self.arbol:
            return False
        self._fijar(0, nueva)
        self._bloques_sel = nuevas_sel
        self._bloque_sel = nuevas_sel[-1] if nuevas_sel else None
        self._sincronizar_motor()
        self.invalidar()
        self.seleccion_cambiada.emit()
        return True

    def alternar_not_interior_temp(self) -> bool:
        """Alterna NOT sobre la señal/fórmula interior de un temporizador seleccionado (`5s/X0` ↔ `5s/NOT X0`)."""
        if self._bloque_sel is None or self.arbol is None:
            return False
        r = tuple(self._partir(self._bloque_sel)[1])
        try:
            ext, mods = cadena_modificadores(self.arbol, r)
            r_temp = ext + ("a",) * len(mods)
            nodo = obtener(self.arbol, r_temp)
        except KeyError:
            return False
        if nodo is None or nodo["k"] != "temp":
            return False
        nueva = alternar_modificador(self.arbol, r_temp + ("a",), "no")
        if nueva == self.arbol:
            return False
        sel_antes = self._bloque_sel
        self._fijar(0, nueva)
        self._bloque_sel = sel_antes
        self._bloques_sel = [sel_antes]
        self._sincronizar_motor()
        self.invalidar()
        self.seleccion_cambiada.emit()
        return True

    def salir_a_raiz(self) -> None:
        """Sale del grupo `( … )` activo para volver a insertar en la raíz."""
        if self._destino_par is not None:
            self._destino_par = None
            self._sincronizar_motor()
            self.invalidar()
            self.seleccion_cambiada.emit()

    def info_seleccion(self) -> dict[str, Any]:
        """Resumen de la selección actual para la barra contextual `.ctx-bar`."""
        sels = list(self._bloques_sel) if self._bloques_sel else ([self._bloque_sel] if self._bloque_sel else [])
        en_grupo = self._ruta_par_valido() is not None
        if not sels or self.arbol is None:
            return {"count": 0, "en_grupo": en_grupo, "es_valor": self.valor}
        if len(sels) > 1:
            mods_union: set[str] = set()
            for sel in sels:
                try:
                    _, ms = cadena_modificadores(self.arbol, tuple(self._partir(sel)[1]))
                    mods_union.update(ms)
                except KeyError:
                    pass
            return {
                "count": len(sels),
                "nombre": f"{len(sels)} bloques",
                "mods": mods_union,
                "es_par": False,
                "es_temp": False,
                "es_cmp": False,
                "temp_neg_int": False,
                "puede_mod": not self.valor,
                "en_grupo": en_grupo,
                "es_valor": self.valor,
            }
        r = tuple(self._partir(sels[0])[1])
        try:
            nodo = obtener(self.arbol, r)
            ext, mods = cadena_modificadores(self.arbol, r)
            hoja = obtener(self.arbol, ext + ("a",) * len(mods))
        except KeyError:
            return {"count": 0, "en_grupo": en_grupo, "es_valor": self.valor}
        if nodo is None:
            return {"count": 0, "en_grupo": en_grupo, "es_valor": self.valor}
        es_par = hoja is not None and hoja["k"] == "par"
        es_temp = hoja is not None and hoja["k"] == "temp"
        es_cmp = hoja is not None and hoja["k"] == "cmp"
        temp_neg_int = bool(es_temp and hoja.get("a") is not None and "no" in Motor._cadena(hoja["a"])[0])
        if es_par:
            nombre = "Grupo ( … )"
        elif es_temp:
            nombre = "Temporizador"
        elif es_cmp:
            lado = hoja.get("izq") or hoja.get("n") or "?"
            nombre = f"Comparación ({lado})"
        elif hoja is not None and hoja["k"] == "etapa":
            nombre = etapa_visible(hoja["n"]) if hoja.get("n") else "Etapa"
        elif hoja is not None and hoja["k"] in ("var", "vnum"):
            nombre = hoja.get("n") or "?"
        elif hoja is not None and hoja["k"] in ("const", "num"):
            nombre = str(hoja.get("v", ""))
        else:
            nombre = arbol_a_texto(nodo) or "Bloque"
        return {
            "count": 1,
            "nombre": nombre,
            "mods": set(mods),
            "es_par": es_par,
            "es_temp": es_temp,
            "es_cmp": es_cmp,
            "temp_neg_int": temp_neg_int,
            "puede_mod": not self.valor and hoja is not None and hoja["k"] not in ("const",),
            "en_grupo": en_grupo,
            "es_valor": self.valor,
        }

    def aplicar_modificador(self, clase: str) -> bool:
        """NOT, ↑ o ↓ sobre la ficha elegida (o sobre una multiselección: NOT envuelve y niega el grupo).
        Sin elección, deja un modificador con su hueco pendiente en el primer hueco libre («NOT ?»)."""
        if len(self._bloques_sel) > 1:
            rutas = [tuple(self._partir(s)[1]) for s in self._bloques_sel]
            if clase == "no":
                nueva_par, ruta_grupo = envolver_varios(self.arbol, rutas)
                if nueva_par == self.arbol or ruta_grupo is None:
                    self.avisa.emit("Para negar varios bloques a la vez, elige operandos seguidos.")
                    return False
                nueva = alternar_modificador(nueva_par, ruta_grupo, "no")
                self._fijar(0, nueva)
                self._bloque_sel = (0,) + tuple(ruta_grupo)
                self._bloques_sel = [self._bloque_sel]
                self._sincronizar_motor()
                self.invalidar()
                self.seleccion_cambiada.emit()
                return True
            if clase in ("sube", "baja") and any(_es_dentro_de_temp(self.arbol, r) for r in rutas):
                self.avisa.emit(AVISO_FLANCO_TEMP)
                return False
            nueva = self.arbol
            nuevas_sel: list[tuple] = []
            for sel in self._bloques_sel:
                r = tuple(self._destino(sel)[1:])
                try:
                    ext = cadena_modificadores(nueva, r)[0]
                    nueva = alternar_modificador(nueva, r, clase)
                    nuevas_sel.append((0,) + tuple(ext))
                except KeyError:
                    continue
            if nueva == self.arbol:
                return False
            self._fijar(0, nueva)
            self._bloques_sel = nuevas_sel
            self._bloque_sel = nuevas_sel[-1] if nuevas_sel else None
            self.setFocus()
            self.update()
            self.seleccion_cambiada.emit()
            return True
        ruta = self._sitio_elegido()
        if ruta is None:
            ruta = () if self.arbol is None else primer_hueco(self.arbol)
            if ruta is None:
                self.avisa.emit("No queda ningún hueco libre: elige una ficha para aplicarle el modificador.")
                return False
        if clase in ("sube", "baja") and _es_dentro_de_temp(self.arbol, ruta):
            self.avisa.emit(AVISO_FLANCO_TEMP)
            return False
        try:
            nueva = alternar_modificador(self.arbol, ruta, clase)
            externa = cadena_modificadores(self.arbol, ruta)[0]
        except KeyError:
            return False
        if nueva == self.arbol:
            return False
        self._fijar(0, nueva)
        self._elegir_ficha(externa, True)
        if self._bloque_sel is None and obtener(self.arbol, externa) is not None:
            self._bloque_sel = (0,) + tuple(externa)
            self._bloques_sel = [self._bloque_sel]
            self.setFocus()
            self.update()
            self.seleccion_cambiada.emit()
        return True

    def _modificador(self, ruta: tuple, clase: str) -> None:
        """Se pulsó la insignia de una ficha: un flanco pasa al otro (↑ por ↓), la negación se quita."""
        r = tuple(self._partir(ruta)[1])
        if clase != "no" and _es_dentro_de_temp(self.arbol, r):
            self.avisa.emit(AVISO_FLANCO_TEMP)
            return
        if clase != "no":
            clase = "baja" if clase == "sube" else "sube"
        nueva = alternar_modificador(self.arbol, r, clase)
        if nueva != self.arbol:
            externa = cadena_modificadores(self.arbol, r)[0]
            self._fijar(0, nueva)
            self._elegir_ficha(externa, True)

    def _ruta_arrastre(self, ruta: tuple) -> tuple:
        """Una ficha con modificadores se lleva entera, venga el arrastre de donde venga de ella."""
        i, r = self._partir(ruta)
        try:
            externa, mods = cadena_modificadores(self._raices[i], tuple(r))
            if mods and ficha_cadena(obtener(self._raices[i], externa)) is not None:
                return (i,) + tuple(externa)
        except (KeyError, IndexError):
            pass
        return ruta

    def quitar(self, ruta: tuple) -> None:
        ruta = tuple(ruta)
        if ruta and ruta[0] == 0:
            ruta = ruta[1:]  # las rutas de la superficie llevan el índice de la raíz; las del modelo, no
        if obtener(self.arbol, ruta) is not None:
            self._fijar(0, _quitar_limpio(self.arbol, ruta))

    def anadir_hueco(self, ruta: tuple) -> bool:
        """El «+» de un «y» o un «o»: otro hueco al final. Devuelve si cambió algo."""
        nueva = anadir_hueco(self.arbol, tuple(self._partir(ruta)[1]))
        if nueva is self.arbol:
            return False
        self._fijar(0, nueva)
        return True

    def quitar_hueco(self, ruta: tuple, clave: str) -> bool:
        """Elimina un hueco vacío de un «y» o un «o» de más de dos con «Eliminar hueco» o Supr."""
        nueva = quitar_hueco(self.arbol, tuple(self._partir(ruta)[1]), clave)
        if nueva is self.arbol:
            return False
        self._fijar(0, nueva)
        return True

    def hueco_quitable(self, ruta: tuple) -> bool:
        """Si el sitio de `ruta` (de la superficie) es un hueco vacío de un «y» o un «o» de más de dos huecos."""
        r = self._partir(ruta)[1]
        if not r:
            return False
        try:
            padre = obtener(self.arbol, r[:-1])
            return obtener(self.arbol, r) is None and padre is not None and padre["k"] in ("y", "o") \
                and len(hijos(padre)) > 2
        except KeyError:
            return False

    def quitar_hueco_en(self, ruta: tuple) -> bool:
        r = self._partir(ruta)[1]
        return self.hueco_quitable(ruta) and self.quitar_hueco(r[:-1], r[-1])

    def _fijar(self, i: int, nueva: dict[str, Any] | None) -> None:
        self.terminar_campo()
        self._hueco_sel = None
        self._bloque_sel = None
        self._bloques_sel = []
        self._destino_par = None
        self.previo = self._raices[i]
        self._sincronizar_motor()
        super()._fijar(i, nueva)
        self.modificado.emit()
        self.seleccion_cambiada.emit()

    def envolver_elegido(self) -> bool:
        """«Envolver ( … )»: envuelve el bloque elegido (o varios operandos seguidos con Ctrl+clic / Shift+clic)
        entre paréntesis; si lo elegido es ya un grupo `( … )`, le quita los paréntesis."""
        if len(self._bloques_sel) > 1:
            rutas = [tuple(self._partir(s)[1]) for s in self._bloques_sel]
            nueva, ruta_grupo = envolver_varios(self.arbol, rutas)
            if nueva == self.arbol or ruta_grupo is None:
                self.avisa.emit("Para envolver varios bloques entre paréntesis, elige operandos seguidos.")
                return False
            self._fijar(0, nueva)
            self._bloque_sel = (0,) + tuple(ruta_grupo)
            self._bloques_sel = [self._bloque_sel]
            self.seleccion_cambiada.emit()
            self.update()
            return True
        if self._bloque_sel is not None:
            r_sel = tuple(self._partir(self._bloque_sel)[1])
            nodo_sel = obtener(self.arbol, r_sel)
            if nodo_sel is not None and nodo_sel["k"] == "par":
                return self.desenvolver_elegido(r_sel)
        ruta = self._sitio_elegido()
        if ruta is None or obtener(self.arbol, ruta) is None:
            return False
        nueva = envolver(self.arbol, ruta, "par")
        self._fijar(0, nueva)
        self._bloque_sel = (0,) + tuple(ruta)
        self._bloques_sel = [self._bloque_sel]
        self.seleccion_cambiada.emit()
        self.update()
        return True

    def desenvolver_elegido(self, ruta: tuple | None = None) -> bool:
        """Quita los paréntesis del grupo `( … )` de `ruta` (o del bloque elegido)."""
        if ruta is None:
            if self._bloque_sel is None:
                return False
            ruta = tuple(self._partir(self._bloque_sel)[1])
        else:
            ruta = tuple(self._partir(ruta)[1])
        nueva = desenvolver_en(self.arbol, ruta)
        if nueva == self.arbol:
            return False
        self._fijar(0, nueva)
        if obtener(self.arbol, ruta) is not None:
            self._bloque_sel = (0,) + tuple(ruta)
            self._bloques_sel = [self._bloque_sel]
        self.seleccion_cambiada.emit()
        self.update()
        return True

    def quitar_elegido(self) -> bool:
        """«Quitar (Supr)»: quita el bloque elegido (o todos los de una selección múltiple) sin dejar huecos `?`."""
        if len(self._bloques_sel) > 1 and self.arbol is not None:
            copia = copy.deepcopy(self.arbol)
            etiquetados = 0
            for sel in self._bloques_sel:
                r = tuple(self._partir(sel)[1])
                try:
                    n = obtener(copia, r)
                    if n is not None:
                        n["_tag_mov"] = True
                        etiquetados += 1
                except KeyError:
                    continue
            if not etiquetados:
                return False
            nueva = copia
            while True:
                r_tag = _buscar_etiqueta(nueva)
                if r_tag is None:
                    break
                obtener(nueva, r_tag).pop("_tag_mov", None)
                nueva = _quitar_limpio(nueva, r_tag)
            if nueva == self.arbol:
                return False
            self._fijar(0, nueva)
            return True
        sel = self._bloque_sel
        if sel is None:
            return False
        self.quitar(sel)
        return True

    def hay_seleccion(self) -> bool:
        return self._bloque_sel is not None or bool(self._bloques_sel)

    def supr_quita_bloque(self) -> bool:
        return self.hay_seleccion() or self._hueco_sel is not None

    def campo_en_raiz(self) -> bool:
        return self._campo_elegido is not None and self._campo_elegido[0] == (0,)

    def borrar_seleccion_formula(self) -> None:
        if self._hueco_sel is not None:
            ruta, self._hueco_sel = self._hueco_sel, None
            self.quitar_hueco_en(ruta)
            self.update()
        else:
            self.quitar_elegido()

    def _conector_en(self, pos: QPointF) -> tuple[QRectF, tuple, str, int] | None:
        self._calcular(self.width())
        return next((c for c in self.motor.conectores if c[0].contains(pos)), None)

    def alternar_conector(self, ruta: tuple, clave: str, indice: int) -> bool:
        """Pulsa un conector `·` / `+` (o un operador aritmético +, −, ×, ÷) para alternarlo."""
        r = tuple(self._partir(ruta)[1])
        try:
            if clave == "op":
                nueva = cambiar_operador_ar(self.arbol, r, indice)
            else:
                nueva = cambiar_conector_lista(self.arbol, r, indice)
        except (KeyError, IndexError):
            return False
        if nueva == self.arbol:
            return False
        self._fijar(0, nueva)
        return True

    def _actualizar_multiseleccion(self, pulsado: tuple | None, mods: Qt.KeyboardModifier) -> None:
        if pulsado is None:
            self._bloque_sel = None
            self._bloques_sel = []
            return
        r_pulsado = tuple(self._partir(pulsado)[1])
        base_pulsado = _raiz_yo(self.arbol, r_pulsado[:-1]) if r_pulsado else ()
        rutas_lista = [(0,) + ro for ro in _rutas_lista(self.arbol, base_pulsado)] if r_pulsado else []
        if self._bloques_sel:
            actuales = list(self._bloques_sel)
        elif self._bloque_sel is not None:
            actuales = [self._bloque_sel]
        else:
            actuales = []
        misma_lista = bool(
            rutas_lista and pulsado in rutas_lista and actuales and all(a in rutas_lista for a in actuales)
        )
        if (mods & Qt.KeyboardModifier.ShiftModifier) and misma_lista and self._bloque_sel in rutas_lista:
            i0, i1 = rutas_lista.index(self._bloque_sel), rutas_lista.index(pulsado)
            lo, hi = min(i0, i1), max(i0, i1)
            self._bloques_sel = rutas_lista[lo:hi + 1]
            return
        if (mods & Qt.KeyboardModifier.ControlModifier) and misma_lista:
            if pulsado in actuales:
                nuevas = [a for a in actuales if a != pulsado]
            else:
                nuevas = [r for r in rutas_lista if r in actuales or r == pulsado]
            self._bloques_sel = nuevas
            self._bloque_sel = nuevas[-1] if nuevas else None
            return
        self._bloque_sel = pulsado
        self._bloques_sel = [pulsado]

    def _par_ancestro(self, ruta: tuple[str, ...]) -> tuple[str, ...] | None:
        """El grupo `( … )` más interior que contiene `ruta` (o `ruta` misma si es un `par`), o None si está en la raíz."""
        if self.arbol is None:
            return None
        try:
            nodo_p = obtener(self.arbol, ruta)
        except KeyError:
            return None
        if nodo_p is not None and nodo_p["k"] == "par":
            return ruta
        if nodo_p is not None and nodo_p["k"] == "no" and nodo_p["a"] is not None and nodo_p["a"]["k"] == "par":
            return ruta + ("a",)
        for k in range(len(ruta) - 1, -1, -1):
            pref = ruta[:k]
            try:
                anc = obtener(self.arbol, pref)
            except KeyError:
                continue
            if anc is not None and anc["k"] == "par":
                return pref
        return None

    def mousePressEvent(self, event: Any) -> None:  # noqa: N802
        super().mousePressEvent(event)
        if event.button() != Qt.MouseButton.LeftButton:
            return
        self._hueco_sel = None
        if self._conector_en(event.position()) is not None:
            return
        prev_dest = self._destino_par
        pulsado = self._bloque_en(event.position())
        self._actualizar_multiseleccion(pulsado, event.modifiers())
        # Como en la maqueta (`targetContainerId = node.type === 'group' ? node.id : parent.id`):
        # pulsar un `( … )` o un bloque dentro de él mantiene el foco dentro del grupo; pulsar en raíz o fondo vuelve a raíz.
        if pulsado is None:
            self._destino_par = None
        else:
            r_p = tuple(self._partir(pulsado)[1])
            anc = self._par_ancestro(r_p)
            self._destino_par = None if anc is None else (0,) + anc
        if self._bloque_sel is not None:
            self.setFocus()
        if self._pieza_en(event.position()) is None:
            ruta = self.ruta_en(event.position())
            if ruta is not None and self.hueco_quitable(ruta):
                self._hueco_sel = tuple(ruta)
                self.setFocus()
        self._sincronizar_motor()
        if self._destino_par != prev_dest:
            self.invalidar()
        else:
            self.update()
        self.seleccion_cambiada.emit()

    def mouseReleaseEvent(self, event: Any) -> None:  # noqa: N802
        if self._pulsado is not None:
            pos_ini = self._pulsado[0]
            con = self._conector_en(event.position())
            if con is not None and (event.position() - pos_ini).manhattanLength() < 6:
                self._pulsado = None
                self.alternar_conector(con[1], con[2], con[3])
                return
        super().mouseReleaseEvent(event)

    def copiar_formula(self) -> bool:
        """Copia la fórmula entera al portapapeles (el formato que lee «Pegar» y Ctrl+V, en esta y en otras ventanas)."""
        if self.arbol is None:
            return False
        datos = QMimeData()
        datos.setData(MIME_FORMULA, arbol_a_texto(self.arbol).encode("utf-8"))
        datos.setData(MIME_TIPO, self._tipo().encode())
        QApplication.clipboard().setMimeData(datos)
        return True

    def _tipo(self) -> str:
        return "valor" if self.valor else "condicion"

    def formula_del_portapapeles(self, estricto: bool = True) -> dict[str, Any] | None:
        """El bloque que hay copiado, leído con las reglas de esta área (una condición no se pega en un valor ni al revés). None si no hay
        nada copiado o no vale aquí."""
        datos = QApplication.clipboard().mimeData()
        if datos is None or not datos.hasFormat(MIME_FORMULA):
            return None
        if estricto and datos.hasFormat(MIME_TIPO) and bytes(datos.data(MIME_TIPO)).decode() != self._tipo():
            return None  # (el botón Pegar no pega una condición en un valor ni al revés)
        analizar = texto_a_arbol_valor if self.valor else texto_a_arbol
        try:
            return analizar(bytes(datos.data(MIME_FORMULA)).decode("utf-8"), *self._datos())
        except ValueError:
            return None

    def puede_pegar(self) -> bool:
        return self.formula_del_portapapeles() is not None

    def pegar_formula(self) -> bool:
        """El botón «Pegar»: la fórmula copiada sustituye a la entera (Ctrl+V pega en el hueco o el bloque elegido)."""
        nodo = self.formula_del_portapapeles()
        return nodo is not None and self.sustituir(nodo)

    def _portapapeles_formula(self, evento: Any) -> bool:
        portapapeles = QApplication.clipboard()
        if evento.matches(QKeySequence.StandardKey.Copy):
            ruta = self._bloque_sel[1:] if self._bloque_sel else ()
            bloque = obtener(self.arbol, ruta)
            if bloque is not None:
                datos = QMimeData()
                datos.setData(MIME_FORMULA, arbol_a_texto(bloque).encode("utf-8"))
                datos.setData(MIME_TIPO, self._tipo().encode())
                portapapeles.setMimeData(datos)
            return True
        if not evento.matches(QKeySequence.StandardKey.Paste):
            return False
        nodo = self.formula_del_portapapeles(False)  # (Ctrl+V pega lo que haya, como siempre)
        if nodo is not None:
            ruta = self._hueco_sel or self._bloque_sel or (0,)
            self.soltar(ruta[1:], nodo)
        return True

    def keyPressEvent(self, event: Any) -> None:  # noqa: N802
        tecla = event.key()
        sin_mod = not (event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier)
        if sin_mod and tecla in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_F2) and self.editar_campo_elegido():
            event.accept()
            return
        if self._portapapeles_formula(event):
            event.accept()
            return
        if sin_mod and tecla in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace) and self.supr_quita_bloque():
            self.borrar_seleccion_formula()
            event.accept()
            return
        super().keyPressEvent(event)

    def event(self, ev: Any) -> bool:
        if ev.type() == QEvent.Type.ShortcutOverride and (
            ev.matches(QKeySequence.StandardKey.Copy) or ev.matches(QKeySequence.StandardKey.Paste)
        ):
            ev.accept()
            return True
        if ev.type() == QEvent.Type.ShortcutOverride and (self._hueco_sel is not None or self.hay_seleccion()) \
                and ev.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            ev.accept()  # Supr con un hueco seleccionado es para el hueco, no para el atajo «Borrar» de la ventana
            return True
        return super().event(ev)

    def contextMenuEvent(self, ev: Any) -> None:  # noqa: N802
        pos = QPointF(ev.pos())
        pieza = self._pieza_en(pos) if self.campos_con_doble_clic else None
        if pieza is not None and pieza[1] == "campo":
            self._campo_elegido = (pieza[2], pieza[3])
            menu = QMenu(self)
            editar = menu.addAction("Editar…")
            elegida = menu.exec(ev.globalPos())
            menu.deleteLater()
            if elegida is editar:
                self.editar_campo_elegido()
            return
        ruta = self.ruta_en(pos)
        if ruta is not None and self.hueco_quitable(ruta):
            menu = QMenu(self)
            menu.addAction("Eliminar hueco", lambda: self.quitar_hueco_en(ruta))
            menu.exec(ev.globalPos())
            return
        bloque = self._bloque_en(pos)
        if bloque is not None:
            r = tuple(self._partir(bloque)[1])
            nodo = obtener(self.arbol, r)
            if nodo is not None and nodo["k"] == "par":
                menu = QMenu(self)
                menu.addAction("Quitar paréntesis", lambda: self.desenvolver_elegido(r))
                menu.exec(ev.globalPos())

    def soltar_en_mas(self, ruta: tuple, nodo: dict[str, Any], origen: tuple | None = None) -> bool:
        """Suelta un bloque sobre el «+» del «y» o el «o» de `ruta`: lo añade en un hueco nuevo."""
        r_dest = tuple(self._partir(ruta)[1])
        if self._rechazar_flanco_en_temp(r_dest, nodo):
            return False
        try:
            nueva = soltar_en_mas(self.arbol, r_dest, nodo,
                                  None if origen is None else tuple(origen))
        except KeyError:
            return False
        if nueva == self.arbol:
            return False
        self._fijar(0, nueva)
        return True

    def _boton(self, ruta: tuple, clave: str) -> None:
        if clave == "mas":
            self.anadir_hueco(ruta)

    def _partir(self, ruta: tuple) -> tuple[int, tuple]:
        return (0, tuple(ruta)) if not ruta or ruta[0] != 0 else (0, tuple(ruta[1:]))

    # -- arrastres que llegan
    def _datos_mime(self, mime: QMimeData) -> dict[str, Any] | None:
        return json.loads(bytes(mime.data(MIME)).decode()) if mime.hasFormat(MIME) else None

    def dragEnterEvent(self, event: Any) -> None:  # noqa: N802
        if event.mimeData().hasFormat(MIME):
            self._fuera = False
            self.update()
            event.acceptProposedAction()

    def _al_arrastrar(self, en_curso: bool) -> None:
        """Empieza o acaba el arrastre de un bloque de esta área: mientras dura, el borde se pone rojo si el puntero sale (soltarlo fuera
        lo quita)."""
        self._propio, self._fuera = en_curso, False
        self.update()

    def _contenedor_de_operando(self, ruta_op: tuple[str, ...]) -> tuple[tuple[str, ...], int]:
        """Dada la ruta de un bloque operando en el carril, devuelve `(base_contenedor, indice)` dentro de su lista plana."""
        if self.arbol is None:
            return (), 0
        if not ruta_op:
            return (), 0
        padre = obtener(self.arbol, ruta_op[:-1])
        if padre is not None and padre["k"] in ("y", "o"):
            base = _raiz_yo(self.arbol, ruta_op[:-1])
            rutas_l = _rutas_lista(self.arbol, base)
            if ruta_op in rutas_l:
                return base, rutas_l.index(ruta_op)
        if padre is not None and padre["k"] == "ar":
            # Sube hasta la raíz de la cadena aritmética del mismo contenedor (raíz o hijo de `par`)
            base = ruta_op[:-1]
            while base and obtener(self.arbol, base[:-1])["k"] == "ar":
                base = base[:-1]
            rutas_a = _rutas_ar(self.arbol, base)
            if ruta_op in rutas_a:
                return base, rutas_a.index(ruta_op)
        if padre is not None and padre["k"] in ("par", "temp"):
            return ruta_op, 0
        return (), 0

    def _calcular_destino_arrastre(
        self, pos: QPointF, nodo: dict[str, Any], origen: tuple | None
    ) -> dict[str, Any] | None:
        """Calcula el destino exacto de soltar en `pos` siguiendo la maqueta (`antes`, `despues`, `dentro`, `hueco`, `final`):
        nunca destruye un grupo `( … )` ni deja huecos `?`."""
        self._calcular(self.width())
        if self.arbol is None:
            return {"tipo": "final", "base": (), "indice": 0, "rect": None}
        # Bloques concretos bajo el puntero (excluyendo contenedores invisibles `y`/`o`/`ar`)
        candidatos = [
            (r.width() * r.height(), r, ruta, n)
            for r, ruta, n in self._bloques
            if r.contains(pos) and (n is None or n["k"] not in ("y", "o", "ar"))
        ]
        if not candidatos:
            # Zona libre del carril: al final del grupo activo (si hay) o de la raíz
            r_par = self._ruta_par_valido() if origen is None else None
            base = (r_par + ("a",)) if r_par is not None else ()
            sub = self.arbol if not base else obtener(self.arbol, base)
            ops = a_lista_ar(sub)[0] if self.valor else a_lista(sub)[0]
            return {"tipo": "final", "base": base, "indice": len(ops), "rect": None}
        _, rect, ruta_full, target = min(candidatos, key=lambda x: x[0])
        r = tuple(self._partir(ruta_full)[1])
        if origen is not None and r[:len(origen)] == tuple(origen):
            return None
        # Hueco vacío explícito (p. ej. interior vacío de `( … )` o `NOT ?`)
        if target is None:
            return {"tipo": "hueco", "ruta": r, "rect": rect}
        # Ficha pendiente con modificadores sin operando (`NOT ?`, `↑ ?`, `↓ ?`): soltar encima rellena su hueco
        if target["k"] in MODIFICADORES and ficha_cadena(target) is not None and Motor._cadena(target)[1] is None:
            mods_p = Motor._cadena(target)[0]
            return {"tipo": "hueco", "ruta": r + ("a",) * len(mods_p), "rect": rect}
        # Modificador soltado desde fuera sobre un bloque: envuelve/alterna el modificador
        if origen is None and nodo["k"] in MODIFICADORES and nodo["a"] is None:
            return {"tipo": "mod", "ruta": r, "rect": rect}
        # Grupo `( … )` (o `NOT ( … )`): zona central 20 %–80 % inserta DENTRO al final; bordes insertan antes/después
        es_par = target["k"] == "par" or (target["k"] == "no" and target.get("a") is not None and target["a"]["k"] == "par")
        r_par = r + ("a",) if (target["k"] == "no" and es_par) else r
        if es_par:
            en_centro = (rect.left() + rect.width() * 0.18) <= pos.x() <= (rect.right() - rect.width() * 0.18)
            if en_centro or target.get("a") is None:
                base_in = r_par + ("a",)
                sub = obtener(self.arbol, base_in)
                ops = a_lista_ar(sub)[0] if self.valor else a_lista(sub)[0]
                return {"tipo": "dentro", "base": base_in, "indice": len(ops), "r_par": r_par, "rect": rect}
        # Temporizador: zona central permite insertar/encadenar dentro de la fórmula evaluada del temporizador
        es_temp = target["k"] == "temp" or (target["k"] == "no" and target.get("a") is not None and target["a"]["k"] == "temp")
        r_temp = r + ("a",) if (target["k"] == "no" and es_temp) else r
        if es_temp and not self.valor:
            en_centro = (rect.left() + rect.width() * 0.25) <= pos.x() <= (rect.right() - rect.width() * 0.25)
            if en_centro:
                base_in = r_temp + ("a",)
                sub = obtener(self.arbol, base_in)
                ops = a_lista(sub)[0]
                return {"tipo": "dentro", "base": base_in, "indice": len(ops), "r_par": None, "rect": rect}
        # Cualquier otro bloque (o los bordes izq/der de `( … )`): insertar ANTES o DESPUÉS en su lista
        # Si `r` es el interior de una cadena de modificadores, subir al exterior de la ficha
        try:
            r_ext, _ = cadena_modificadores(self.arbol, r)
        except KeyError:
            r_ext = r
        base_c, idx = self._contenedor_de_operando(r_ext)
        despues = pos.x() >= rect.center().x()
        return {
            "tipo": "despues" if despues else "antes",
            "base": base_c,
            "indice": idx + (1 if despues else 0),
            "rect": rect,
        }

    def dragMoveEvent(self, event: Any) -> None:  # noqa: N802
        d = self._datos_mime(event.mimeData())
        if d is None:
            return
        origen = tuple(d["origen"]) if d.get("origen") is not None and d["grupo"] == self.grupo else None
        mas = self._mas_en(event.position())
        self._resalte_mas = mas[0] if mas else None
        self._marca_drop = None if mas else self._calcular_destino_arrastre(event.position(), d["nodo"], origen)
        self._objetivo = (
            (0,) + tuple(self._marca_drop["ruta"])
            if self._marca_drop is not None and self._marca_drop["tipo"] in ("hueco", "mod")
            else None
        )
        self.update()
        event.setDropAction(Qt.DropAction.MoveAction if origen is not None else Qt.DropAction.CopyAction)
        event.accept()

    def dragLeaveEvent(self, event: Any) -> None:  # noqa: N802
        self._objetivo = None
        self._resalte_mas = None
        self._marca_drop = None
        self._fuera = self._propio
        self.update()

    def _mas_en(self, pos: QPointF) -> tuple | None:
        """El «+» de un «y» o un «o» bajo el puntero, si lo hay: (su rectángulo, la ruta del bloque)."""
        pieza = self._pieza_en(pos)
        return (pieza[0], pieza[2]) if pieza and pieza[1] == "boton" and pieza[3] == "mas" else None

    def dropEvent(self, event: Any) -> None:  # noqa: N802
        d = self._datos_mime(event.mimeData())
        self._objetivo = None
        self._resalte_mas = None
        self._marca_drop = None
        if d is None:
            return
        mas = self._mas_en(event.position())
        origen = tuple(d["origen"]) if d.get("origen") is not None and d["grupo"] == self.grupo else None
        _ARRASTRE["resuelto"] = True
        event.setDropAction(Qt.DropAction.MoveAction if origen is not None else Qt.DropAction.CopyAction)
        event.accept()
        if mas:  # sobre el «+»: en un hueco nuevo
            self.soltar_en_mas(mas[1], d["nodo"], origen)
            self.update()
            return
        dest = self._calcular_destino_arrastre(event.position(), d["nodo"], origen)
        if dest is None:
            self.update()
            return
        tipo = dest["tipo"]
        if tipo in ("hueco", "mod"):
            self.soltar(dest["ruta"], d["nodo"], origen)
        elif self._rechazar_flanco_en_temp(dest["base"], d["nodo"]):
            self.update()
            return
        elif origen is not None:
            nueva = _mover_en_posicion(self.arbol, origen, dest["base"], dest["indice"], self.valor)
            if nueva != self.arbol:
                self._fijar(0, nueva)
        else:
            nodo_ins = d["nodo"]
            # Reemplazar constante raíz 1/0 sola al soltar un bloque nuevo (maqueta)
            if not self.valor and dest["base"] == () and self.arbol is not None and self.arbol["k"] == "const":
                self._fijar(0, copy.deepcopy(nodo_ins))
            else:
                nueva = _insertar_en_posicion(self.arbol, dest["base"], dest["indice"], nodo_ins, self.valor)
                if nueva != self.arbol:
                    self._fijar(0, nueva)
                    if dest.get("r_par") is not None:
                        self._destino_par = (0,) + tuple(dest["r_par"])
                        self._sincronizar_motor()
                        self.invalidar()
                        self.seleccion_cambiada.emit()
        self.update()

    def _fondo(self, p: QPainter) -> None:
        """Lienzo `.block-rail` limpio de borde a borde (`#fbfdff` + puntos de 16 px, sin marco exterior)."""
        self._sincronizar_motor()
        p.fillRect(self.rect(), QColor("#fbfdff"))
        p.drawTiledPixmap(self.rect(), _rejilla(), QPoint(0, 0))
        if self._propio and self._fuera:
            p.setPen(QPen(QColor("#c62828"), 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(self.rect().adjusted(1, 1, -1, -1))

    def _extra(self, p: QPainter) -> None:
        if self._hueco_sel is not None:
            r = next((r for r, ruta, n in self._bloques if ruta == self._hueco_sel), None)
            if r is not None:
                self.motor.trazo_seleccion(p, r.adjusted(-0.5, -0.5, 0.5, 0.5), 2.0)
        if self._resalte_mas is not None:
            self.motor.trazo_seleccion(p, self._resalte_mas.adjusted(-1, -1, 1, 1), 2.4)
        md = self._marca_drop
        if md is not None and md.get("rect") is not None:
            rect: QRectF = md["rect"]
            tipo = md["tipo"]
            if tipo in ("antes", "despues"):
                lx = rect.left() - 3.0 if tipo == "antes" else rect.right() + 3.0
                p.setPen(QPen(QColor(estilo.ACENTO), 2.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawLine(QPointF(lx, rect.top() - 2.0), QPointF(lx, rect.bottom() + 2.0))
            elif tipo in ("dentro", "hueco", "mod"):
                p.setPen(QPen(QColor(estilo.ACENTO), 2.0))
                p.setBrush(QColor(11, 110, 117, 26))
                p.drawRoundedRect(rect.adjusted(-1, -1, 1, 1), 6, 6)
        if self.arbol is None and self._cajas:
            c, x, y = self._cajas[0]
            r_hint = QRectF(x, y, c.w, c.h)
            p.setPen(QPen(QColor("#b9c7d6"), 1.5, Qt.PenStyle.DashLine))
            p.setBrush(QColor(255, 255, 255, 204))
            p.drawRoundedRect(r_hint.adjusted(0.5, 0.5, -0.5, -0.5), 6, 6)
            p.setFont(self.motor.f)
            p.setPen(QColor("#5b6b7d"))
            p.drawText(r_hint.adjusted(10, 0, -10, 0), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, GUIA)
