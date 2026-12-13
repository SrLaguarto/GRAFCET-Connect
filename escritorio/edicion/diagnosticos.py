"""Avisos, resaltado, diagnóstico y parpadeo. Incluye la clase Parpadeo."""
from __future__ import annotations

import re
from typing import Any
from PySide6.QtCore import QObject, QTimer, Signal
from grafcet.ids import label_key, transition_effective_label
from grafcet.view import display_names, force_situation, substitute
from .. import textos
from ..mensajes import amable, mezcla_acciones
from ..bloques import sin_comillas
from ..diagrama import cajas_parciales, posiciones
from .constantes import INTERNO, MSG_ENCIMA, PARPADEO_MS, PARPADEO_PASOS

from .utilidades import sin_codigos

_RE_TIPO_DUPLICADO = re.compile(
    r"\b(recinto|etapa|macroetapa|transición|grafcet parcial)\s+(?=\1\b)",
    re.IGNORECASE,
)

_FALTAN_ACCION_TEXTO = {
    "variable": "No tiene variable",
    "condición": "Falta la condición",
    "valor": "Falta el valor",
    "evento": "Falta el evento",
    "límite": "Falta el límite de tiempo",
}

_FALTAN_FORZADO_TEXTO = {
    "parcial destino": "el grafcet parcial de destino",
    "forma": "la forma de forzado",
    "etapas": "las etapas de destino",
}


class Parpadeo(QObject):
    """Parpadeo naranja de lo que da error (REQ-EDT-09): un conjunto de ID (elementos del dibujo o filas de variables) que
    se enciende y se apaga unas veces con un temporizador. No sabe de aspecto: quien dibuja pregunta `activos()` y
    redibuja cuando `cambia` avisa. Sin pantalla, se comprueba el estado (`ids`, `fase`, `t.isActive()`)."""

    cambia = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.ids: set[str] = set()
        self.fase = False
        self.restan = 0
        self.t = QTimer(self)
        self.t.setInterval(PARPADEO_MS)
        self.t.timeout.connect(self.paso)

    def iniciar(self, ids: Any) -> None:
        """Empieza a parpadear con estos ID (si ya parpadeaba otra cosa, la sustituye)."""
        self.ids, self.fase, self.restan = set(ids), True, PARPADEO_PASOS
        self.t.start()
        self.cambia.emit()

    def paso(self) -> None:
        self.restan -= 1
        if self.restan <= 0:
            self.parar()
            return
        self.fase = not self.fase
        self.cambia.emit()

    def parar(self) -> None:
        self.t.stop()
        hubo = self.fase or bool(self.ids)
        self.ids, self.fase, self.restan = set(), False, 0
        if hubo:
            self.cambia.emit()

    def activos(self) -> set[str]:
        """Los que se dibujan en naranja ahora (vacío en la fase apagada)."""
        return set(self.ids) if self.fase else set()


class _Diagnosticos:
    @property
    def mensaje(self) -> str:
        return self._mensaje

    @mensaje.setter
    def mensaje(self, texto: str) -> None:
        # por defecto, un error o un rechazo
        self._mensaje, self.mensaje_info = sin_codigos(self.sin_internos(texto)), False
        self.vigencia_aviso.registrar()
        from ..vigencia_avisos import seleccion_actual
        self.seleccion_aviso = seleccion_actual(self)

    def informar(self, texto: str) -> None:
        """Un aviso informativo (no un error): se muestra sin el rojo de los rechazos."""
        self._mensaje, self.mensaje_info = sin_codigos(self.sin_internos(texto)), True
        self.vigencia_aviso.registrar()
        from ..vigencia_avisos import seleccion_actual
        self.seleccion_aviso = seleccion_actual(self)

    def texto_estado(self) -> tuple[str, bool]:
        """Lo que dice la barra de estado ahora: el mensaje de la última operación (con `mensaje_info`: informativo, no un error) y, si no
        hay ninguno, el de lo seleccionado, **calculado del estado de ahora** y no al cambiar la selección: una acción suelta dice cómo
        unirla mientras siga suelta (al unirla el texto se va y, al deshacer, vuelve)."""
        from ..vigencia_avisos import texto_estado
        return texto_estado(self)

    def _nombres_vivos(self) -> dict[str, str]:
        """El nombre visible de cada elemento del modelo tal como está ahora (no como se dibujó por última vez), con el de los
        enlaces en borrador («enlace en borrador 2→0»); los de la última vista siguen valiendo para lo que ya no está."""
        try:
            nombres = display_names(self.ed.model)
        except (KeyError, TypeError, AttributeError):
            nombres = {}
        for d in self.ed.model.get("draftLinks", []):
            nombres[d["id"]] = f"enlace en borrador {nombres.get(d['fromRef'], '?')}→{nombres.get(d['toRef'], '?')}"
        return {**self.nombres, **nombres}

    def sust(self, texto: str) -> str:
        """El texto de un diagnóstico del núcleo (mensaje, corrección, `DiagnosticError`) sin ID: el núcleo escribe los ID de
        los elementos y aquí se cambian por sus nombres (los de la última vista dibujada; el ID interno que falte, por el del
        modelo de ahora, y el que ya no existe se llama «un elemento»). Solo para lo que trae ID del núcleo: sustituye palabras
        enteras, así que un texto de la aplicación (que no los trae) no debe pasar por aquí; esos interpolan el nombre en origen
        (`_nom`). Quita las comillas invertidas de los nombres con espacios, que el usuario no ve."""
        if not texto:
            return texto
        return amable(sin_codigos(self.sin_internos(sin_comillas(substitute(texto, self.nombres)))))

    def sin_internos(self, texto: str) -> str:
        """Lo último que se hace con un mensaje antes de enseñarlo: cada ID interno que haya quedado en él (el que crea el
        editor, de la forma `s-<32 cifras hexadecimales>`) se cambia por el nombre de su elemento (el de la última vista; si no,
        el del modelo de ahora) o por «un elemento» si ya no existe. Solo toca esos ID: ni una palabra más del texto, de modo que
        el texto fijo de la aplicación no cambia aunque el ID de una variable de un fichero externo sea «a»."""
        if not texto or not INTERNO.search(texto):
            return texto
        dibujados, vivos = self.nombres, None

        def nombre(mo: re.Match[str]) -> str:
            nonlocal vivos
            ident = mo.group(0)
            n = dibujados.get(ident)
            if n is None:
                vivos = self._nombres_vivos() if vivos is None else vivos  # (solo si hace falta: recorre el modelo)
                n = vivos.get(ident)
            return "un elemento" if n is None or INTERNO.fullmatch(n) else n
        return INTERNO.sub(nombre, texto)

    def _nom(self, ident: str) -> str:
        """El nombre de un elemento para un texto de la aplicación, que lo interpola en origen en vez de sustituir después: el
        de la última vista dibujada o, si no está, el del modelo de ahora; el ID interno que ya no existe se llama «un elemento»
        y el que no es interno (el de un ejemplo o de un fichero externo) es su propio nombre."""
        n = self.nombres.get(ident)
        if n is None:
            n = self._nombres_vivos().get(ident)
        if n is None:
            return "un elemento" if INTERNO.fullmatch(ident) else ident
        return n

    def _modelo_para_textos(self) -> dict[str, Any]:
        """Vista ligera del modelo con etiquetas visibles de transición para `textos.describir_seleccion`."""
        mod = self.ed.model
        trans = [
            {**t, "label": t.get("label") or self._nom(t["id"])}
            for t in mod.get("transitions", ())
        ]
        return {**mod, "transitions": trans, "presentation": self.ed.presentation}

    def _titulo_elemento(self, target: str | None) -> str:
        """Título corto del elemento para la primera línea del panel de errores."""
        if not target:
            return "Grafcet"
        for b in self.ed.draft_actions():
            if b["id"] != target:
                continue
            etapa = self._nom(b["etapa"]) if b.get("etapa") else ""
            if b["tipo"] == "forzado":
                return f"Orden de forzado de la etapa {etapa}" if etapa else "Orden de forzado suelta"
            var = self._nom(b["variable"]) if b.get("variable") else ""
            if etapa:
                return f"Acción {var} (etapa {etapa})" if var else f"Acción de la etapa {etapa}"
            return f"Acción {var} suelta" if var else "Acción suelta"
        barra = next((b for b in self.M.get("bars", []) if b["id"] == target), None)
        if barra is not None:
            return str(barra["label"])
        borr_enlace = next((d for d in self.ed.model.get("draftLinks", []) if d["id"] == target), None)
        if borr_enlace is not None:
            origen = self._nom(borr_enlace["fromRef"])
            destino = self._nom(borr_enlace["toRef"])
            return f"Enlace {origen} → {destino}"
        desc = textos.describir_seleccion(target, modelo=self._modelo_para_textos())
        desc = _RE_TIPO_DUPLICADO.sub("", desc)
        if desc and desc != target and not INTERNO.fullmatch(desc):
            return desc[0].upper() + desc[1:]
        nombre = self.nombre(target)
        return nombre[0].upper() + nombre[1:] if nombre else "Grafcet"

    def _detalle_accion_pendiente(self, b: dict[str, Any]) -> str:
        """Descripción clara de lo que le falta a un borrador de acción."""
        if not b.get("etapa"):
            return "No está unida a ninguna etapa"
        faltan = self.faltan(self._datos_borrador(b), self._parcial_borrador(b))
        if len(faltan) == 1:
            return _FALTAN_ACCION_TEXTO.get(faltan[0], f"Falta: {faltan[0]}")
        if not faltan:
            return "Falta completar la configuración"
        lista = ", ".join(faltan[:-1]) + " y " + faltan[-1]
        return f"Falta completar: {lista}"

    def _detalle_forzado_pendiente(self, b: dict[str, Any]) -> str:
        """Descripción clara de lo que le falta a un borrador de orden de forzado."""
        if not b.get("etapa"):
            return "No está unida a ninguna etapa"
        faltan = [_FALTAN_FORZADO_TEXTO.get(x, x) for x in self._faltan_orden(b)]
        if not faltan:
            return "Falta completar la configuración"
        if len(faltan) == 1:
            return f"Falta elegir {faltan[0]}"
        lista = ", ".join(faltan[:-1]) + " y " + faltan[-1]
        return f"Falta elegir {lista}"

    def _limpiar_detalle(self, mensaje: str, target: str | None) -> str:
        """Limpia prefijos redundantes del elemento y capitaliza la segunda línea del panel."""
        texto = mensaje.strip()
        if target:
            etiq = self.nombre(target)
            if etiq and texto.lower().startswith(etiq.lower() + ": "):
                texto = texto[len(etiq) + 2:].strip()
        return texto[:1].upper() + texto[1:] if texto else ""

    def diagnosticos(self) -> list[dict[str, Any]]:
        """Los diagnósticos del modelo para el panel (REQ-EDT-09): código, texto con nombres, corrección y elemento."""
        out = []
        repetidas = self._grupos_repetidos()
        for grupo in repetidas:  # un solo aviso por número repetido, con todas sus etapas marcadas en el dibujo (P-IMP-118)
            n = len(grupo)
            etiqueta = self.ed.get(grupo[0])["label"]
            que = "número" if etiqueta.isdigit() else "nombre"
            mensaje = (f"Hay dos etapas con el {que} {etiqueta}: cambia una." if n == 2 else
                       f"Hay {n} etapas con el {que} {etiqueta}: deja solo una con ese {que}.")
            out.append({"code": "D-NOMBRE-COLISION", "message": mensaje,
                        "titulo": f"Etapa {etiqueta}", "detalle": mensaje,
                        "correction": "Cambia el número de una de las etapas marcadas (en Propiedades, o con doble clic en ella)",
                        "severity": "error", "blocks": True, "question": None, "element": grupo[0], "target": grupo[0],
                        "targets": list(grupo), "completo": True})
        rep_t = self._grupos_transiciones_repetidas()
        for grupo in rep_t:
            etiqueta = transition_effective_label(self.ed.get(grupo[0]))
            tras = [self._tras_etapas(tid) for tid in grupo]
            y = ", y " if any(" y " in x for x in tras) else " y "
            lista = f"{', '.join(tras[:-1])}{y}{tras[-1]}"
            mensaje = f"Transición {etiqueta} repetida {lista}."
            out.append({"code": "D-NOMBRE-COLISION", "message": mensaje,
                        "titulo": f"Transición {etiqueta}", "detalle": mensaje,
                        "correction": "Cambia la etiqueta de una de ellas (doble clic en la transición, o en Propiedades) "
                                      "o vacíala para que se numere sola",
                        "severity": "error", "blocks": True, "question": None, "element": grupo[0], "target": grupo[0],
                        "targets": list(grupo), "completo": True})
        enrepetidas = {i for g in (*repetidas, *rep_t) for i in g}
        for d in self.ed.validate().diagnostics:  # (la memoria de la validación es la del núcleo: `grafcet.model.sellar`)
            colision = d.code == "D-NOMBRE-COLISION"
            if colision and d.blocks_start and d.element in enrepetidas:
                continue
            mensaje = d.message if colision and not d.blocks_start else self.sust(d.message)
            correccion = d.correction
            evento = next((a for a in self.ed.model["actions"] if a.get("trigger", {}).get("kind") == "event" and d.element in (a["id"],a["trigger"].get("expressionRef"))), None)
            if d.code == "D-TIPO-EVENTO" and evento:
                texto = sin_comillas(self.texto_accion(evento["id"], "evento"))
                mensaje = (f"Acción por evento de {self._nom(evento['targetRef'])} en la etapa {self._nom(evento['stepRef'])}: "
                           f"el disparador «{texto}» debe ser un evento, no solo una condición booleana.")
                correccion = "Elige el evento que deba disparar la acción: flanco de subida (↑) o de bajada (↓) de la variable."
                mensaje += " Usa un flanco de subida (↑) o de bajada (↓), según lo que necesites."
            if d.code == "D-EXP-PENDIENTE":
                mensaje = self._texto_expresion_pendiente(mensaje, self.dibujable(d.element))
            if d.code == "D-SIMULTANEIDAD":
                mensaje += self._lados_cruzados(d.element)
            if d.code == "D-MODO-SALIDA":
                mensaje = mezcla_acciones(self.ed.model, self.nombres, d.element)
            mensaje = sin_codigos(mensaje)
            objetivo = (
                evento["id"]
                if d.code == "D-TIPO-EVENTO" and evento
                else self.dibujable(d.element)
            )
            if d.code == "D-TIPO-EVENTO" and evento:
                texto_ev = sin_comillas(self.texto_accion(evento["id"], "evento"))
                titulo = f"Acción {self._nom(evento['targetRef'])} (etapa {self._nom(evento['stepRef'])})"
                detalle = f"El disparador «{texto_ev}» debe ser un flanco (↑ o ↓), no una condición."
            else:
                titulo = self._titulo_elemento(objetivo)
                detalle = self._limpiar_detalle(mensaje, objetivo)
            out.append({"code": d.code, "message": mensaje, "correction": correccion,
                        "titulo": titulo, "detalle": detalle,
                        "severity": d.severity, "blocks": d.blocks_start, "question": d.question,
                        "element": d.element, "target": objetivo,
                        "completo": d.code in ("D-SIMULTANEIDAD", "D-BARRA-SUELTA", "D-MODO-SALIDA")
                        or (d.code == "D-ALTERNANCIA" and self._es_enlace_borrador(d.element))})
        if self.ignorados:
            msg_ig = ("Se ignoró un borrador de acción dañado" if self.ignorados == 1
                      else f"Se ignoraron {self.ignorados} borradores de acción dañados")
            tit_ig = "Borrador descartado" if self.ignorados == 1 else "Borradores descartados"
            out.append({"code": "AVISO", "severity": "advertencia", "blocks": False, "question": None, "element": None,
                        "target": None, "titulo": tit_ig, "detalle": msg_ig,
                        "correction": "Se descartó al abrir; vuelve a colocar la acción si hacía falta",
                        "message": msg_ig})
        for b in self.ed.draft_actions():  # diagnósticos de la edición: los borradores no están en el modelo ejecutable
            suelta = not b.get("etapa")
            if b["tipo"] == "forzado":
                falta = self._faltan_orden(b)
                out.append({"code": "D-FORZADO-PENDIENTE", "severity": "bloqueo", "blocks": True, "question": None, "element": b["id"],
                            "target": b["id"],
                            "titulo": self._titulo_elemento(b["id"]),
                            "detalle": self._detalle_forzado_pendiente(b),
                            "message": "Orden de forzado sin configurar suelta" if suelta else
                            f"Orden de forzado sin configurar en la etapa {self.nombre(b['etapa'])} ({', '.join(falta)})",
                            "correction": "Une la orden a una etapa con un enlace desde su punto de unión izquierdo"
                            if suelta else "Elige su parcial destino y su forma con «Configurar orden de forzado…» (botón derecho "
                            "en ella, o doble clic)"})
                continue
            out.append({"code": "D-ACCION-PENDIENTE", "severity": "bloqueo",
                        "blocks": True, "question": None, "element": b["id"], "target": b["id"],
                        "titulo": self._titulo_elemento(b["id"]),
                        "detalle": self._detalle_accion_pendiente(b),
                        "message": "Acción sin configurar suelta" if suelta else
                        f"Acción sin configurar en la etapa {self.nombre(b['etapa'])} "
                        f"({', '.join(self.faltan(self._datos_borrador(b), self._parcial_borrador(b)))})",
                        "correction": "Une la acción a una etapa con un enlace desde su punto de unión izquierdo"
                        if suelta else "Completa la acción con «Editar…» (botón derecho en ella)"})
        return out

    def _lados_cruzados(self, barra_id: str | None) -> str:
        """Si algo está unido a la barra por el lado contrario al que se ve (encima, por abajo; debajo, por arriba): una frase
        que lo dice, para añadir al aviso de la barra (su enlace da la vuelta en el dibujo); si no, vacío."""
        b = next((b for b in self.M.get("bars", []) if b["id"] == barra_id), None)
        if b is None:
            return ""
        pos = posiciones(self.M)
        mal = [(i, lado) for lado, ids in (("arriba", b["arriba"]), ("abajo", b["abajo"])) for i in ids
               if i in pos and (pos[i][1] > b["y"] if lado == "arriba" else pos[i][1] < b["y"])]
        if not mal:
            return ""
        quien = ", ".join(self._nom(i) for i, _ in mal)
        return (f" {quien} {'está' if len(mal) == 1 else 'están'} unida{'' if len(mal) == 1 else 's'} por el lado contrario al que "
                "se ve (su línea da la vuelta a la barra): quítala de la barra y vuelve a unirla desde su salida, si va antes de la "
                "barra, o a su entrada, si va después.")

    def _es_enlace_borrador(self, ident: str | None) -> bool:
        return any(d["id"] == ident for d in self.ed.model.get("draftLinks", []))

    def _texto_expresion_pendiente(self, mensaje: str, objetivo: str | None) -> str:
        """D-EXP-PENDIENTE en palabras normales: «la receptividad está vacía» o «no es válida: «texto»» (de una
        transición; de una acción, «la condición o el valor»)."""
        es_transicion = any(t["id"] == objetivo for t in self.ed.model["transitions"])
        que = "la receptividad" if es_transicion else "la condición o el valor"
        texto = re.search(r"«(.*)»", mensaje)
        if mensaje.startswith("Falta completar la expresión") and (texto is None or not texto.group(1).strip()):
            return f"{que} está vacía" if es_transicion else f"falta {que}"
        adjetivo = "válida" if es_transicion else "válido"
        sufijo = f": «{sin_comillas(texto.group(1))}»" if texto and texto.group(1).strip() else ""
        return f"{que} no es {adjetivo}{sufijo}"

    def dibujable(self, elemento: str | None) -> str | None:
        """El elemento del dibujo al que se refiere un diagnóstico (una receptividad, la transición que la usa)."""
        if elemento is None:
            return None
        m = self.ed.model
        if elemento in posiciones(self.M) or any(d["id"] == elemento for d in m["draftLinks"]) \
                or any(d["id"] == elemento for d in self.ed.draft_actions()):
            return elemento
        for t in m["transitions"]:
            if t["conditionRef"] == elemento:
                return t["id"]
        for a in m["actions"]:
            if a.get("trigger", {}).get("expressionRef") == elemento:
                return a["id"]
            if a["id"] == elemento or elemento in (a.get("conditionRef"), a.get("valueRef")):
                return a["stepRef"]
        for r in m["hierarchy"]["enclosures"]:  # un recinto: su encapsulante; una expansión: su macroetapa
            if r["id"] == elemento:
                return r["ownerStepRef"]
        for x in m["hierarchy"]["expansions"]:
            if x["id"] == elemento:
                return x["ownerMacroRef"]
        if any(f["id"] == elemento for f in m["forces"]):  # una orden de forzado: su caja, en la fila de su etapa
            return elemento
        return elemento if elemento in cajas_parciales(self.M) or any(b["id"] == elemento for b in self.M.get("bars", [])) else None

    def marcados(self) -> set[str]:
        return self.marcados_de(self.diagnosticos())

    @staticmethod
    def marcados_de(diags: list[dict[str, Any]]) -> set[str]:
        """Los elementos del dibujo que se marcan en rojo: el de cada diagnóstico que impide simular (un aviso puede
        marcar varios, como las etapas con el mismo número)."""
        return {t for d in diags if d["blocks"] for t in (d.get("targets") or [d["target"]]) if t}

    def _tras_etapas(self, tid: str) -> str:
        """Cómo se nombra una transición en un aviso: por las etapas que tiene encima («tras X11», «tras X11 y X12») o, si no tiene,
        «en una transición fuente». La etapa se escribe como su variable (X + nombre; «E11» es X11), igual que en las receptividades."""
        previas = []
        for sid in self.ed.get(tid).get("preRefs", []):
            nombre = self._nom(sid)
            num = re.fullmatch(r"E(\d+)", nombre)
            previas.append("X" + (num.group(1) if num else nombre))
        if not previas:
            return "en una transición fuente"
        return "tras " + (previas[0] if len(previas) == 1 else ", ".join(previas[:-1]) + " y " + previas[-1])

    def _grupos_repetidos(self) -> list[list[str]]:
        """Las etapas de cada parcial que comparten número o nombre, agrupadas en el orden del modelo."""
        grupos: dict[tuple[str, str], list[str]] = {}
        for s in self.ed.model["steps"]:
            grupos.setdefault((s["partialRef"], label_key(s["label"])), []).append(s["id"])
        return [g for g in grupos.values() if len(g) > 1]

    def _grupos_transiciones_repetidas(self) -> list[list[str]]:
        """Las transiciones de cada parcial con la misma etiqueta, agrupadas en orden del modelo."""
        grupos: dict[tuple[str, str], list[str]] = {}
        for t in self.ed.model["transitions"]:
            lbl = transition_effective_label(t)
            if lbl:
                grupos.setdefault((t["partialRef"], label_key(lbl)), []).append(t["id"])
        return [g for g in grupos.values() if len(g) > 1]

    def parpadear(self, ids: Any, centrar: bool = True) -> None:
        """Un error que se refiere a estos elementos (etapas, transiciones, barras, acciones, enlaces): parpadean en naranja
        y el primero se lleva a la vista si queda fuera."""
        ids = [i for i in dict.fromkeys(ids) if i]
        if not ids:
            return
        self.parpadeo.iniciar(ids)
        c = self.centro(ids[0]) if centrar else None
        if c is not None and hasattr(self.diagrama, "centrar_si_fuera"):
            self.diagrama.centrar_si_fuera(c)

    def rechazar(self, texto: str, *ids: str | None) -> None:
        """Un rechazo de una operación: el mensaje (en rojo) y el parpadeo de los elementos a los que se refiere."""
        self.mensaje = texto
        self.parpadear([i for i in ids if i])

    def _decir(self, motivo: str | None) -> None:
        """El mensaje tras una operación atómica: su motivo si falló; si no, el aviso de que quedó encima de algo (si es el
        caso) o nada."""
        self.mensaje = motivo or ""
        if not motivo and self._encima:
            self.informar(MSG_ENCIMA)

    def avisos_borrado(self, plan: dict[str, list[str]]) -> list[str]:
        """Lo que borrar deja cambiado en la jerarquía (`affectedHierarchy` del plan), con nombres: un recinto que pierde su
        enlace de activación en las etapas que se van y una orden de forzado que pierde etapas de su conjunto explícito
        («la orden G{B,C} de H pierde la etapa B»); si no le queda ninguna, que pasa a ser una orden explícita sin etapas, que
        fuerza el parcial a vacío. El borrado sigue siendo el de `delete` (se queda el conjunto reducido)."""
        m, nom, doomed = self.ed.model, self._nom, set(plan["elements"])
        afectados, out = set(plan["affectedHierarchy"]), []
        separados = set(plan["detachedEnclosures"])
        for x in m["hierarchy"]["enclosures"]:
            if x["id"] in separados:
                out.append(f"etapa {nom(x['ownerStepRef'])} borrada. "
                           f"El recinto {nom(x['partialRef'])} queda como grafcet parcial suelto")
            elif x["id"] in afectados:
                perdidas = [s for s in x["activationRefs"] if s in doomed]
                out.append(f"el recinto {nom(x['partialRef'])} pierde su enlace de activación en "
                           f"{', '.join(nom(s) for s in perdidas)}")
        for f in m["forces"]:
            if f["id"] in afectados:
                perdidas = [s for s in f.get("targetSteps", []) if s in doomed]
                texto = (f"la orden {nom(f['targetPartialRef'])}{force_situation(f, self.nombres)} de {nom(f['sourceStepRef'])} "
                         f"pierde {'la etapa' if len(perdidas) == 1 else 'las etapas'} {', '.join(nom(s) for s in perdidas)}")
                if f["targetKind"] == "explicit" and len(perdidas) == len(set(f.get("targetSteps", []))):
                    texto += " y pasa a ser una orden explícita sin etapas: fuerza el parcial a vacío"
                out.append(texto)
        return out

    def resumen(self, diags: list[dict[str, Any]]) -> list[str]:
        """Lo que impide simular, en pocas líneas: las receptividades vacías o con errores de sintaxis, juntas."""
        malas = [d["target"] for d in diags if d["blocks"] and d["code"] == "D-EXP-PENDIENTE" and d["target"]]
        out = []
        if malas:
            nombres = [self.nombre(i) for i in dict.fromkeys(malas)]
            out.append("Receptividades vacías o con errores de sintaxis: " + ", ".join(nombres[:-1])
                       + (" y " if len(nombres) > 1 else "") + nombres[-1] + ".")
        out += [self.sust(d["message"])[:1].upper() + self.sust(d["message"])[1:]
                for d in diags if d["blocks"] and d["code"] != "D-EXP-PENDIENTE"]
        return out
