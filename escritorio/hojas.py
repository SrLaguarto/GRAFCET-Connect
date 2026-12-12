"""Hojas vinculadas a IDs del proyecto: la selección se vuelve a dibujar al abrirlas."""
import copy
from PySide6.QtCore import QDate
from PySide6.QtWidgets import QComboBox, QFormLayout, QLineEdit
from grafcet.editor import Editor
from grafcet.laminas import ajustes_lamina, FORMATOS
from . import estilo
from .carpetas import predeterminada, asegurar_carpetas, cargar_plantilla
from .componentes_comunes import DesplegableAcotado
from .dialogo_base import DialogoBase, avisar
from .estilo_dialogos import ajustar_dialogo_al_contenido
from .geometria.enlaces import resolver


def _ancestro_recinto(pid: str | None, por_parcial: dict[str, dict], recintos: set[str], expansiones: set[str]) -> str | None:
    actual = pid
    vistos: set[str] = set()
    while actual and actual != "g" and actual not in expansiones and actual not in vistos:
        if actual in recintos:
            return actual
        vistos.add(actual)
        parte = por_parcial.get(actual)
        actual = parte.get("ownerRef") if parte is not None else None
    return None


def expandir_recintos(edicion, refs: list[str]) -> list[str]:
    """Si `refs` toca cualquier elemento o marco de un recinto, incluye el recinto entero como unidad."""
    if not refs or edicion is None:
        return list(dict.fromkeys(refs or ()))
    m = edicion.ed.model
    vista_m = edicion.M
    recintos = {e["partialRef"] for e in m["hierarchy"]["enclosures"]}
    if not recintos:
        return list(dict.fromkeys(refs))
    expansiones = {x["partialRef"] for x in m["hierarchy"]["expansions"]}
    por_parcial = {p["id"]: p for p in m["partials"]}

    elem_parcial: dict[str, str | None] = {}
    for s in vista_m.get("steps", []):
        elem_parcial[s["id"]] = s.get("partial")
        for a in s.get("actions", []):
            elem_parcial[a["id"]] = s.get("partial")
    for mc in vista_m.get("macros", []):
        elem_parcial[mc["id"]] = mc.get("partial")
    for t in vista_m.get("transitions", []):
        elem_parcial[t["id"]] = t.get("partial")
    for d in vista_m.get("draftActions", []):
        elem_parcial[d["id"]] = elem_parcial.get(d.get("etapa"))
    for n in vista_m.get("annotations", []):
        elem_parcial[n["id"]] = n.get("partialRef")

    tocados: list[str] = []
    for ref in refs:
        pid = ref if ref in recintos else elem_parcial.get(ref)
        anc = _ancestro_recinto(pid, por_parcial, recintos, expansiones)
        if anc and anc not in tocados:
            tocados.append(anc)
    if not tocados:
        return list(dict.fromkeys(refs))

    pids_incluidos: set[str] = set()
    for p in m["partials"]:
        anc = _ancestro_recinto(p["id"], por_parcial, recintos, expansiones)
        if anc in tocados:
            pids_incluidos.add(p["id"])

    extras: list[str] = []
    for p in vista_m.get("partials", []):
        if p["id"] in pids_incluidos:
            extras.append(p["id"])
    for s in vista_m.get("steps", []):
        if s.get("partial") in pids_incluidos:
            extras.append(s["id"])
            for a in s.get("actions", []):
                extras.append(a["id"])
    for mc in vista_m.get("macros", []):
        if mc.get("partial") in pids_incluidos:
            extras.append(mc["id"])
    for t in vista_m.get("transitions", []):
        if t.get("partial") in pids_incluidos:
            extras.append(t["id"])
    incluidos = set(refs) | set(extras)
    for d in vista_m.get("draftActions", []):
        if d.get("etapa") in incluidos:
            extras.append(d["id"])
    for n in vista_m.get("annotations", []):
        if n.get("partialRef") in pids_incluidos:
            extras.append(n["id"])
    incluidos |= set(extras)
    for b in vista_m.get("bars", []):
        extremos = list(b.get("arriba", [])) + list(b.get("abajo", []))
        if extremos and any(i in incluidos for i in extremos) and all(i in incluidos for i in extremos):
            extras.append(b["id"])
    for dr in vista_m.get("drafts", []):
        if dr.get("from") in incluidos and dr.get("to") in incluidos:
            extras.append(dr["id"])
    return list(dict.fromkeys([*refs, *extras]))


def _marcos_recintos_necesarios(partials: list[dict], salida: dict) -> set[str]:
    """Incluye los marcos de recinto para hojas que ya tengan etapas de un recinto aunque no estén en `refs`."""
    por_id = {p["id"]: p for p in partials}
    usados = {
        x.get("partial")
        for k in ("steps", "macros", "transitions")
        for x in salida.get(k, [])
        if x.get("partial")
    }
    extras: set[str] = set()
    for pid in usados:
        cadena: list[str] = []
        actual = pid
        vistos: set[str] = set()
        while actual and actual not in vistos:
            vistos.add(actual)
            parte = por_id.get(actual)
            if parte is None:
                break
            cadena.append(actual)
            if parte.get("kind") == "enclosure":
                extras.update(cadena)
                break
            if parte.get("kind") != "partial":
                break
            actual = parte.get("owner")
    return extras


def catalogo_traer(edicion) -> dict:
    """Devuelve las opciones rápidas de «Traer GRAFCET»: todo, parciales/recintos y cadenas."""
    if edicion is None:
        return {"titulo": "", "etapas": 0, "transiciones": 0, "todo": [], "parciales": [], "cadenas": []}
    m = edicion.M
    todo: list[str] = []
    for s in m.get("steps", []):
        todo.append(s["id"])
        for a in s.get("actions", []):
            todo.append(a["id"])
    for mc in m.get("macros", []):
        todo.append(mc["id"])
    for p in m.get("partials", []):
        if not p.get("vacio"):
            todo.append(p["id"])
    for t in m.get("transitions", []):
        todo.append(t["id"])
    for k in ("drafts", "draftActions", "annotations", "bars"):
        for x in m.get(k, []):
            todo.append(x["id"])
    todo = list(dict.fromkeys(todo))

    por_parcial_refs: dict[str | None, list[str]] = {}
    for s in m.get("steps", []):
        grupo = por_parcial_refs.setdefault(s.get("partial"), [])
        grupo.append(s["id"])
        for a in s.get("actions", []):
            grupo.append(a["id"])
    for mc in m.get("macros", []):
        por_parcial_refs.setdefault(mc.get("partial"), []).append(mc["id"])
    for t in m.get("transitions", []):
        pid = None if t.get("partial") == "g" else t.get("partial")
        por_parcial_refs.setdefault(pid, []).append(t["id"])

    parciales: list[dict] = []
    if por_parcial_refs.get(None):
        refs_g = list(dict.fromkeys(por_parcial_refs[None]))
        etapas_g = [s for s in m.get("steps", []) if s.get("partial") is None]
        trans_g = [t for t in m.get("transitions", []) if t.get("partial") in (None, "g")]
        parciales.append({
            "id": "g",
            "etiqueta": "Principal (G)",
            "refs": refs_g,
            "etapas": len(etapas_g),
            "transiciones": len(trans_g),
        })
    for p in m.get("partials", []):
        if p.get("vacio"):
            continue
        pid = p["id"]
        refs_p = expandir_recintos(edicion, por_parcial_refs.get(pid, [pid]))
        if not refs_p:
            continue
        prefijo = {"enclosure": "Recinto", "expansion": "Expansión"}.get(p.get("kind"), "Parcial")
        etapas_p = [s for s in m.get("steps", []) if s["id"] in refs_p]
        trans_p = [t for t in m.get("transitions", []) if t["id"] in refs_p]
        parciales.append({
            "id": pid,
            "etiqueta": f"{prefijo} {p.get('label', pid)}",
            "refs": refs_p,
            "etapas": len(etapas_p),
            "transiciones": len(trans_p),
        })

    posiciones = {
        x["id"]: (x["x"], x["y"])
        for k in ("steps", "transitions", "macros")
        for x in m.get(k, [])
    }
    cadenas_raw = edicion.ed.chains(None, posiciones)
    cadenas: list[dict] = []
    if len(cadenas_raw) >= 2:
        etapas_por_id = {s["id"]: s for s in m.get("steps", [])}
        draft_por_etapa = {}
        for d in m.get("draftActions", []):
            draft_por_etapa.setdefault(d.get("etapa"), []).append(d["id"])
        for idx, cad in enumerate(cadenas_raw, 1):
            ids_c = list(cad)
            for sid in cad:
                st = etapas_por_id.get(sid)
                if st is not None:
                    ids_c.extend(a["id"] for a in st.get("actions", []))
                    ids_c.extend(draft_por_etapa.get(sid, []))
            ids_c = expandir_recintos(edicion, list(dict.fromkeys(ids_c)))
            etapas_c = [etapas_por_id[i]["label"] for i in cad if i in etapas_por_id]
            rango = f"{etapas_c[0]}–{etapas_c[-1]}" if len(etapas_c) >= 2 else (etapas_c[0] if etapas_c else "")
            etiqueta = f"Cadena {idx} · {rango}" if rango else f"Cadena {idx}"
            cadenas.append({"etiqueta": etiqueta, "refs": ids_c, "etapas": len(etapas_c)})

    return {
        "titulo": edicion.titulo,
        "etapas": len(m.get("steps", [])),
        "transiciones": len(m.get("transitions", [])),
        "todo": todo,
        "parciales": parciales,
        "cadenas": cadenas,
    }


def dibujo_vinculado(edicion, refs, terminales=()):
    from .edicion import Edicion
    frag = edicion.copiar_fragmento(refs)
    elegidos = set(refs)
    # Se conserva el modelo original para resolver nombres y expresiones externas;
    # solo se filtra la representación. Las acciones seleccionadas solas utilizan
    # la conversión y las posiciones visibles que ya ofrece Copiar.
    pres = copy.deepcopy(edicion.ed.presentation)
    pres.update(copy.deepcopy(frag.presentation))
    temporal = Edicion(Editor(copy.deepcopy(edicion.ed.model), pres), edicion.titulo)
    try:
        salida = copy.deepcopy(temporal.M)
    finally:
        temporal.deleteLater()
    for k in ("steps", "macros", "transitions", "drafts", "draftActions", "annotations", "bars"):
        salida[k] = [x for x in salida.get(k, []) if x["id"] in elegidos]
    marcos_extra = _marcos_recintos_necesarios(salida.get("partials", []), salida)
    elegidos_marcos = elegidos | marcos_extra
    salida["partials"] = [x for x in salida.get("partials", []) if x["id"] in elegidos_marcos]
    for t in salida["transitions"]:
        for k in ("pre", "post", "preDib", "postDib"):
            t[k] = [i for i in t.get(k, []) if i in elegidos]
    salida["links"] = [l for l in salida.get("links", []) if l["tid"] in elegidos and l["sid"] in elegidos]
    for bar in salida.get("bars", []):
        for k in ("arriba", "abajo"):
            bar[k] = [i for i in bar[k] if i in elegidos]
    if terminales:
        salida["_terminales"] = tuple(terminales)
    _comentarios_del_plano(salida)
    resolver(salida)  # los recorridos de lo que queda (los de la vista completa ya no valen: se filtraron las listas)
    return salida


def _comentarios_del_plano(modelo):
    """Una acción enviada sola al plano conserva la nota al dibujarse suelta."""
    notas = modelo.get("actionComments")
    if not notas:
        return
    sueltas = {
        a["id"]: a.get("grupo") or a["id"]
        for a in modelo["draftActions"] if not a.get("etapa")
    }
    etapas = {s["id"] for s in modelo["steps"]}
    modelo["actionComments"] = {
        aid: (sueltas.get(aid, sid), texto)
        for aid, (sid, texto) in notas.items()
        if sid in etapas or aid in sueltas
    }
    for clave in ("_reservas_comentarios", "_rects_comentarios", "_rects_comentarios_de"):
        modelo.pop(clave, None)


class CrearHoja(DialogoBase):
    """Diálogo «Enviar selección a plano»: destino (hoja nueva o existente), formato, orientación y plantilla."""

    ANCHO_PREFERIDO = 440

    def __init__(self, edicion, parent=None):
        super().__init__(
            parent,
            titulo="Enviar selección a plano",
            texto_aceptar="Crear hoja",
            texto_cancelar="Cancelar",
            margen_contenido=estilo.E4,
            espaciado=estilo.E3,
        )
        self.edicion = edicion
        form = QFormLayout()
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setHorizontalSpacing(estilo.E3)
        form.setVerticalSpacing(estilo.E2)

        self.destino = self._crear_combo()
        self.destino.addItem("Crear hoja nueva", None)
        for h in edicion.ed.sheet_links():
            self.destino.addItem(h["nombre"], h["id"])
        form.addRow("Destino", self.destino)

        self.nombre = QLineEdit(f"Hoja {len(edicion.ed.sheet_links()) + 1}")
        form.addRow("Nombre", self.nombre)

        self.formato = self._crear_combo()
        self.formato.addItems(["A4", "A3", "A2", "A1", "A0"])
        form.addRow("Tamaño", self.formato)

        self.orientacion = self._crear_combo()
        self.orientacion.addItem("Vertical", "vertical")
        self.orientacion.addItem("Horizontal", "horizontal")
        form.addRow("Orientación", self.orientacion)

        self.plantilla = self._crear_combo()
        self.plantilla.addItem("Técnica predeterminada", None)
        self.actual = edicion.ed.sheet_settings().get("plantilla")
        if self.actual and self.actual.get("source") != "GrafConnect":
            self.plantilla.addItem("Plantilla actual del proyecto", "actual")
        for archivo in asegurar_carpetas()["plantillas"].rglob("*.json"):
            es_base = archivo.parent.name in ("A4_vertical", "A3_horizontal", "A3_vertical")
            if not es_base or archivo.name != "plantilla.json":
                self.plantilla.addItem(archivo.stem, str(archivo))
        form.addRow("Plantilla", self.plantilla)

        self.cuerpo.addLayout(form)
        self.cuerpo.addStretch(1)

        self.formato.currentIndexChanged.connect(self.actualizar)
        self.plantilla.currentIndexChanged.connect(self.actualizar)
        self.actualizar()
        self.configuracion = None
        self.destino.currentIndexChanged.connect(self.actualizar_destino)
        self.actualizar_destino()
        self.ajustar_tamano()

    def _crear_combo(self) -> DesplegableAcotado:
        combo = DesplegableAcotado(self)
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(12)
        return combo

    def ajustar_tamano(self, preferido=None):
        if preferido is not None:
            return super().ajustar_tamano(preferido)
        return ajustar_dialogo_al_contenido(self, self.ANCHO_PREFERIDO)

    def actualizar_destino(self):
        nueva = self.destino.currentData() is None
        for w in (self.nombre, self.plantilla):
            w.setEnabled(nueva)
        self.actualizar()
        if not nueva:
            self.formato.setEnabled(False)
            self.orientacion.setEnabled(False)

    def actualizar(self):
        tecnica = self.plantilla.currentData() is None
        self.formato.setEnabled(tecnica)
        self.orientacion.setEnabled(tecnica)
        self.orientacion.model().item(1).setEnabled(not (tecnica and self.formato.currentText() == "A4"))
        if tecnica and self.formato.currentText() == "A4":
            self.orientacion.setCurrentIndex(0)

    def valores(self):
        datos = self.plantilla.currentData()
        f = self.formato.currentText()
        o = self.orientacion.currentData()
        if datos is None:
            p = predeterminada(f, o)
        elif datos == "actual":
            p = copy.deepcopy(self.actual)
        else:
            p = cargar_plantilla(datos)
            p["source"] = "Personalizada"
        if datos is not None:
            from .importar_plantillas import formato_iso
            f, o = formato_iso(*p["size"])
        campos = self.edicion.ed.sheet_settings()["campos"]
        por_defecto = (
            ("titulo", self.edicion.titulo),
            ("proyecto", self.edicion.titulo),
            ("fecha", QDate.currentDate().toString("yyyy-MM-dd")),
        )
        for k, v in por_defecto:
            if not campos[k]:
                campos[k] = v
        return ajustes_lamina({"formato": f, "orientacion": o, "modo": "escala", "plantilla": p, "campos": campos})

    def accept(self):
        try:
            self.configuracion = self.valores()
        except (OSError, ValueError) as exc:
            avisar(self, "Crear hoja", str(exc))
            return
        super().accept()


class SeleccionParaHoja:
    """Controlador temporal que solo selecciona; nunca mueve ni modifica el GRAFCET."""
    solo_seleccion=True
    def __init__(self,edicion):self.edicion=edicion;self.inicio=None;self.previos=[]
    @property
    def M(self):return self.edicion.M
    @property
    def sel(self):return self.edicion.sel
    @sel.setter
    def sel(self,valor):self.edicion.sel=valor
    @property
    def accion(self):return self.edicion.accion
    @accion.setter
    def accion(self,valor):self.edicion.accion=valor
    @property
    def caja_seleccion(self):return self.edicion.caja_seleccion
    def seleccionar(self,ids):self.edicion.seleccionar(ids)
    def mover_teclado(self,*args):return False
    def _cadena(self, ident):
        e = self.edicion
        posiciones = {x["id"]: (x["x"], x["y"]) for k in ("steps", "transitions", "macros") for x in e.M.get(k, [])}
        cadenas = e.ed.chains([ident], posiciones)
        ids = list(dict.fromkeys(i for cadena in cadenas for i in cadena)) or [ident]
        ids += [a["id"] for etapa in e.M["steps"] if etapa["id"] in ids for a in etapa.get("actions", [])]
        ids += [a["id"] for a in e.M.get("draftActions", []) if a.get("etapa") in ids]
        return expandir_recintos(e, list(dict.fromkeys(ids)))
    def prensar(self,p,event=None):
        from .diagrama import elemento_en
        from PySide6.QtCore import Qt
        e=self.edicion;caja=e.accion_en(p) or e.orden_en(p);ident=caja['id'] if caja else elemento_en(e.M,p)
        amplia=bool(event and event.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        individual=bool(event and event.modifiers() & Qt.KeyboardModifier.ControlModifier)
        if ident:
            grupo=self._cadena(ident) if caja is None else [ident]
            if individual: ids=[i for i in e.sel if i!=ident] if ident in e.sel else e.sel+[ident]
            else: ids=list(dict.fromkeys(e.sel+grupo)) if amplia else grupo
            e.seleccionar(ids)
        else:
            self.inicio=p;self.previos=list(e.sel) if amplia else [];e.seleccionar(self.previos)
        return True
    def mover(self,p,event=None):
        if self.inicio is not None:self.edicion.diagrama.lazo(self.inicio,p)
        return True
    def soltar(self,p,event=None):
        if self.inicio is not None:
            self.edicion.seleccionar(list(dict.fromkeys(self.previos+self.edicion.dentro(self.inicio,p))))
            self.inicio=None;self.edicion.diagrama.lazo(None)
        return True
    def doble(self,*args):return True
    def menu(self,*args):return []
    def colocar(self,*args):return None
