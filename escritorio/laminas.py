"""Láminas: una misma composición vectorial para vista previa, PDF, SVG e impresión."""
from __future__ import annotations
import copy
import math
import os
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET
from PySide6.QtCore import QEvent,Qt,QRectF,QRect,QSize,QSizeF,QMarginsF,QPointF,QByteArray,QBuffer,QIODevice,Signal
from PySide6.QtGui import (
    QColor, QFont, QPageLayout, QPageSize, QPainter, QPainterPath, QPdfWriter, QPen, QTextLayout, QTextOption,
)
from PySide6.QtSvg import QSvgGenerator
from .paneles import ComboElidido
from PySide6.QtPrintSupport import QPrinter,QPrintDialog
from PySide6.QtWidgets import (
    QWidget, QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QFrame, QScrollArea,
    QComboBox, QLineEdit, QCheckBox, QPushButton, QLabel, QFileDialog, QMessageBox,
    QMenuBar, QInputDialog, QStackedWidget, QSizePolicy, QGraphicsScene, QGraphicsTextItem,
    QGraphicsRectItem, QGraphicsPathItem, QGraphicsPixmapItem, QButtonGroup, QPlainTextEdit, QToolButton,
)
from grafcet.laminas import FORMATOS, CAMPOS, ajustes_lamina
from . import estilo
from .campos_medidos import DecimalMedido as QDoubleSpinBox
from .componentes_comunes import acotar_desplegable
from .diagrama import COL, DATO_COMENTARIO, H, dibujar, Z_EDIT, Z_STEP
from .dialogo_base import DialogoBase, avisar, confirmar, pedir_entero
from .geometria.marcos import _dependencias_recinto
from .guias_planos import GuiasPlanos
from .planos_vinculos import dibujar_terminales

# 100 % = etapa de 7 mm por fuera (2 * H más el trazo exterior de 1,6).
UNIDAD_PLANOS_MM = 7 / (2 * H + 1.6)

ORDEN_FORMATOS = ("A5", "A4", "A3", "A2", "A1", "A0")
ESCALAS_ISO = (
    ("", "S/E (sin escala)"),
    ("1:1", "1:1"),
    ("1:2", "1:2"),
    ("1:5", "1:5"),
    ("1:10", "1:10"),
    ("2:1", "2:1"),
    ("5:1", "5:1"),
)
CAMPOS_CAJETIN_UI = (
    "titulo",
    "autor",
    "centro",
    "fecha",
    "comprobado",
    "fecha_comprobado",
    "firma_autor",
    "firma_comprobado",
    "numero",
    "revision",
    "sustituye",
    "sustituido_por",
)

ROTULOS={'titulo':'Título','proyecto':'Proyecto','autor':'Autor','centro':'Centro o empresa','fecha':'Fecha',
         'revision':'Revisión','escala':'Escala','hoja':'Hoja','libre':'Campo libre','comprobado':'Comprobado por','fecha_comprobado':'Fecha de comprobación','firma_autor':'Firma dibujado','firma_comprobado':'Firma comprobado','numero':'Número','sustituye':'Sustituye a','sustituido_por':'Sustituido por'}


def _texto(p,r,texto,tamano=2.5,negrita=False,centrado=False):
    p.save();p.translate(r.topLeft());p.scale(.1,.1)
    f=QFont('Arial');f.setPixelSize(round(tamano*10));f.setBold(negrita);p.setFont(f)
    p.setPen(QColor('#172e4d'))
    # Dibujar solo las líneas que caben: el generador SVG ignora el clip de QPainter.
    layout=QTextLayout(str(texto),f);opciones=QTextOption()
    opciones.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
    opciones.setAlignment(Qt.AlignmentFlag.AlignHCenter if centrado else Qt.AlignmentFlag.AlignLeft)
    layout.setTextOption(opciones);layout.beginLayout();lineas=[];y=0
    while True:
        linea=layout.createLine()
        if not linea.isValid():break
        linea.setLineWidth(r.width()*10)
        if y+linea.height()>r.height()*10:break
        linea.setPosition(QPointF(0,y));lineas.append(linea);y+=linea.height()
    layout.endLayout()
    origen=QPointF(0,(r.height()*10-y)/2)
    for linea in lineas:linea.draw(p,origen)
    p.restore()



def _letra(n):
    out=''
    while n>=0:out=chr(65+n%26)+out;n=n//26-1
    return out


def _tramos(inicio,fin,capacidad,protegidos):
    out=[];x=inicio
    while x<fin-1e-6:
        z=min(x+capacidad,fin)
        if z<fin-1e-6:
            while True:
                cortados=[a-2 for a,b in protegidos if a-1e-6<z<b+1e-6]
                if not cortados:break
                z=min(cortados)
            if z<=x+1e-6:
                raise ValueError('Un símbolo o texto no cabe a esta escala sin cortarlo. Reduce la escala o elige una hoja mayor.')
        out.append((x,z));x=z
        if len(out)>400:raise ValueError('Demasiadas hojas: reduce la escala.')
    return out


class DocumentoLaminas:
    def __init__(self,modelo,estado,ajustes,dependencias=False, *, paginar=True):
        self.ajustes=ajustes_lamina(ajustes);self.modelo=copy.deepcopy(modelo)
        self.estado=copy.deepcopy(estado) if self.ajustes['con_estado'] else {}
        self.escena=QGraphicsScene();dibujar(self.escena,self.modelo,self.estado,dependencias=dependencias)
        for item in list(self.escena.items()):
            if item.zValue()>=Z_EDIT:self.escena.removeItem(item)
        limites = self.escena.itemsBoundingRect()
        self.limites_sin_terminales = limites.adjusted(-4, -4, 4, 4)
        if not paginar and self.modelo.get("_terminales"):
            dibujar_terminales(self.escena, self.modelo)
            limites = self.escena.itemsBoundingRect()
        self.limites=limites.adjusted(-4,-4,4,4) if not limites.isEmpty() else QRectF(0,0,1,1)
        plantilla=self.ajustes['plantilla']
        if plantilla:w,h=plantilla['size']
        else:
            from grafcet.plantillas_tecnicas import plantilla_tecnica
            w,h=FORMATOS[self.ajustes['formato']]
            if self.ajustes['orientacion']=='horizontal':w,h=h,w
            plantilla=plantilla_tecnica(w,h,self.ajustes['margen_mm'])
        from .plantillas import FondoPlantilla
        self.plantilla=FondoPlantilla(plantilla)
        self.ancho,self.alto=w,h;m=self.ajustes['margen_mm']
        self.marco=QRectF(*plantilla.get('inner_frame',[m,m,w-2*m,h-2*m]))
        zona=plantilla.get('zone') or plantilla.get('detected_zone')
        self.exclusiones=[QRectF(*plantilla['title_box'])] if plantilla.get('title_box') and ajustes.get('_interior_completo') else []
        self.contenido=QRectF(*zona) if zona else self.marco.adjusted(2,2,-2,-2)
        if not ajustes.get('_interior_completo') and not plantilla.get('zone') and plantilla.get('title_box'):self.contenido.setBottom(float(plantilla['title_box'][1])-2)
        if self.contenido.width()<=0 or self.contenido.height()<=0:raise ValueError('Los márgenes no dejan espacio para el dibujo')
        if self.ajustes['modo']=='ajustar':
            self.factor=min(self.contenido.width()/self.limites.width(),self.contenido.height()/self.limites.height())
            self.xs=[(self.limites.left(),self.limites.right())];self.ys=[(self.limites.top(),self.limites.bottom())]
        else:
            unidad=self.ajustes['unidad_mm']
            if unidad is None:raise ValueError('Elige la referencia física para la escala fija')
            self.factor=unidad/self.ajustes['escala']
            self.xs, self.ys = self._paginas() if paginar else (
                [(self.limites.left(), self.limites.right())], [(self.limites.top(), self.limites.bottom())]
            )
        self.total=len(self.xs)*len(self.ys)
        if self.total > 400:
            raise ValueError('El dibujo requiere más de 400 hojas; reduce la escala')
        for i in range(self.total):self.destino(i)
        if self.ajustes.get('mostrar_comentarios') is False:
            for item in self.escena.items():
                if item.data(DATO_COMENTARIO):
                    item.hide()

    def _paginas(self):
        protegidos = []
        for item in self.escena.items():
            es_texto_o_imagen = isinstance(item, (QGraphicsTextItem, QGraphicsPixmapItem))
            es_simbolo = isinstance(item, (QGraphicsRectItem, QGraphicsPathItem)) and (
                item.zValue() >= Z_STEP - .1 or item.zValue() == .2
            )
            if es_texto_o_imagen or es_simbolo:
                r = item.sceneBoundingRect()
                if not r.isEmpty():
                    protegidos.append(r)
        xs = _tramos(self.limites.left(), self.limites.right(), self.contenido.width() / self.factor,
                     [(r.left(), r.right()) for r in protegidos])
        ys = _tramos(self.limites.top(), self.limites.bottom(), self.contenido.height() / self.factor,
                     [(r.top(), r.bottom()) for r in protegidos])
        return xs, ys


    @property
    def escala_rotulo(self):
        if self.ajustes["campos"]["escala"]:
            return self.ajustes["campos"]["escala"]
        return "S/E"

    def fuente(self,indice):
        y,x=divmod(indice,len(self.xs));a,b=self.xs[x];c,d=self.ys[y]
        return QRectF(a,c,b-a,d-c)

    def destino(self,indice):
        fuente=self.fuente(indice)
        r=QRectF(self.contenido.topLeft(),fuente.size()*self.factor)
        if self.ajustes['modo']=='ajustar':r.moveCenter(self.contenido.center())
        r.translate(*self.ajustes['offset_mm'])
        if not self.posicion_valida(r):raise ValueError('El GRAFCET no cabe en esa posición: debe quedar dentro del marco o zona de dibujo, sin ocupar el cajetín')
        return r

    def posicion_valida(self,rect):
        return self.contenido.adjusted(-.001,-.001,.001,.001).contains(rect) and not any(r.intersects(rect) for r in self.exclusiones)

    def ajustar_posicion(self,rect,anterior):
        if self.posicion_valida(rect):return rect
        candidatos=[]
        for caja in self.exclusiones:
            for borde,valor in (('moveRight',caja.left()),('moveLeft',caja.right()),('moveBottom',caja.top()),('moveTop',caja.bottom())):
                r=QRectF(rect);getattr(r,borde)(valor)
                if self.posicion_valida(r):candidatos.append(r)
        return min(candidatos,key=lambda r:(r.center()-rect.center()).manhattanLength()) if candidatos else anterior

    def _dibujo(self,p,indice):
        destino=self.destino(indice)
        p.save();p.setClipRect(destino)
        self.escena.render(p,destino,self.fuente(indice),Qt.AspectRatioMode.IgnoreAspectRatio)
        p.restore()

    def campos(self,indice):
        campos=dict(self.ajustes['campos']);campos['escala']=self.escala_rotulo
        campos['hoja']=campos['hoja'].replace('{n}',str(indice+1)).replace('{m}',str(self.total))
        return campos

    def _fondo_plantilla(self,p,indice):
        if self.plantilla:self.plantilla.pintar(p,self.campos(indice))

    def _decoracion(self,p,indice):
        if self.estado and self.plantilla.p.get('source')=='GrafConnect':
            _texto(p,QRectF(self.contenido.left(),self.contenido.bottom(),self.contenido.width(),2),f"Estado de simulación · t = {self.estado.get('time','')}",1.5)
        if self.total>1:self._continuaciones(p,indice)

    def pintar(self,p,indice):
        self._pintar(p, indice, recortar_papel=True)

    def _pintar(self, p, indice, *, recortar_papel):
        if not 0 <= indice < self.total:
            raise IndexError("Hoja inexistente")
        p.save()
        p.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing
                         | QPainter.RenderHint.SmoothPixmapTransform)
        papel = QRectF(0, 0, self.ancho, self.alto)
        if recortar_papel:
            p.setClipRect(papel, Qt.ClipOperation.IntersectClip)
        p.fillRect(papel, QColor("white"))
        self._fondo_plantilla(p, indice)
        self._dibujo(p, indice)
        self._decoracion(p, indice)
        p.restore()

    def _continuaciones(self,p,indice):
        fila,col=divmod(indice,len(self.xs));r=self.contenido
        vecinos=[]
        if col:vecinos.append((QRectF(r.left()-8,r.center().y()-5,8,10),'← '+str(indice)))
        if col+1<len(self.xs):vecinos.append((QRectF(r.right(),r.center().y()-5,8,10),str(indice+2)+' →'))
        if fila:vecinos.append((QRectF(r.center().x()-8,r.top()-4,16,4),'↑ '+str(indice-len(self.xs)+1)))
        if fila+1<len(self.ys):vecinos.append((QRectF(r.center().x()-8,r.bottom(),16,4),'↓ '+str(indice+len(self.xs)+1)))
        for caja,texto in vecinos:
            p.fillRect(caja,QColor('white'));_texto(p,caja,texto,2.5,True,True)

    def layout(self):
        tamanio=QPageSize(QSizeF(min(self.ancho,self.alto),max(self.ancho,self.alto)),QPageSize.Unit.Millimeter,
                         self.ajustes['formato'],QPageSize.SizeMatchPolicy.ExactMatch)
        orientacion=QPageLayout.Orientation.Landscape if self.ancho>=self.alto else QPageLayout.Orientation.Portrait
        return QPageLayout(tamanio,orientacion,QMarginsF(0,0,0,0),QPageLayout.Unit.Millimeter)

    def pintar_dispositivo(self,dispositivo,indices=None):
        p=QPainter()
        if not p.begin(dispositivo):
            raise OSError('No se pudo iniciar la salida del plano')
        try:
            for n,i in enumerate(range(self.total) if indices is None else indices):
                if n and not dispositivo.newPage():raise OSError('No se pudo crear una nueva hoja')
                p.save();p.scale(dispositivo.logicalDpiX()/25.4,dispositivo.logicalDpiY()/25.4);self.pintar(p,i);p.restore()
        finally:p.end()

    def _atomico(self,ruta,escribir):
        ruta=Path(ruta);ruta.parent.mkdir(parents=True,exist_ok=True)
        fd,tmp=tempfile.mkstemp(prefix='.lamina-',suffix=ruta.suffix,dir=ruta.parent);os.close(fd)
        try:escribir(tmp);os.replace(tmp,ruta)
        finally:Path(tmp).unlink(missing_ok=True)

    def exportar_pdf(self,ruta):
        def escribir(tmp):
            writer=QPdfWriter(tmp);writer.setResolution(300);writer.setPageLayout(self.layout())
            writer.setTitle(self.ajustes['campos']['titulo']);writer.setCreator('GRAFCET Connect')
            self.pintar_dispositivo(writer)
            del writer
        self._atomico(ruta,escribir)
        return [Path(ruta)]

    def rutas_svg(self,ruta):
        ruta=Path(ruta)
        return [ruta] if self.total==1 else [ruta.with_name(f'{ruta.stem}_hoja_{i+1:03d}.svg') for i in range(self.total)]

    def _svg(self,indice,dibujar):
        datos=QByteArray();buffer=QBuffer(datos);buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        g=QSvgGenerator();g.setOutputDevice(buffer);g.setResolution(254)
        g.setSize(QSize(round(self.ancho*10),round(self.alto*10)))
        g.setViewBox(QRect(0,0,round(self.ancho*10),round(self.alto*10)))
        g.setTitle(self.ajustes['campos']['titulo'])
        g.setDescription(f'Plano {indice + 1} de {self.total}')
        p=QPainter(g)
        try:
            p.setRenderHints(QPainter.RenderHint.Antialiasing|QPainter.RenderHint.TextAntialiasing|QPainter.RenderHint.SmoothPixmapTransform)
            p.scale(10,10);dibujar(p,indice)
        finally:p.end()
        buffer.close()
        return ET.fromstring(bytes(datos))

    def exportar_svg(self,ruta):
        # QSvgGenerator no conserva el clip de QPainter. Se añade el recorte SVG
        # al dibujo vectorial para que los enlaces del mosaico no invadan el marco.
        ns='http://www.w3.org/2000/svg';ET.register_namespace('',ns)
        ET.register_namespace('xlink','http://www.w3.org/1999/xlink')
        rutas=self.rutas_svg(ruta)
        for i,destino in enumerate(rutas):
            raiz=self._svg(i,self._decoracion);raiz.set('version','1.1');raiz.attrib.pop('baseProfile',None)
            decoracion=[e for e in raiz if e.tag not in {f'{{{ns}}}defs',f'{{{ns}}}title',f'{{{ns}}}desc'}]
            for e in decoracion:raiz.remove(e)
            defs=raiz.find(f'{{{ns}}}defs')
            clip=ET.SubElement(defs,f'{{{ns}}}clipPath',id='zona-dibujo',clipPathUnits='userSpaceOnUse')
            r=self.destino(i)
            ET.SubElement(clip,f'{{{ns}}}rect',x=str(r.x()*10),y=str(r.y()*10),width=str(r.width()*10),height=str(r.height()*10))
            ET.SubElement(raiz,f'{{{ns}}}rect',width='100%',height='100%',fill='white')
            if self.plantilla:
                fondo=self._svg(i,self._fondo_plantilla)
                for e in fondo:
                    if e.tag not in {f'{{{ns}}}title',f'{{{ns}}}desc'}:raiz.append(e)
            grupo=ET.SubElement(raiz,f'{{{ns}}}g',{'clip-path':'url(#zona-dibujo)'})
            grafico=self._svg(i,self._dibujo)
            for e in grafico:
                if e.tag not in {f'{{{ns}}}title',f'{{{ns}}}desc'}:grupo.append(e)
            for e in decoracion:raiz.append(e)
            contenido=ET.tostring(raiz,encoding='utf-8',xml_declaration=True)
            self._atomico(destino,lambda tmp,datos=contenido:Path(tmp).write_bytes(datos))
        return rutas

    def imprimir(self,parent=None):
        printer=QPrinter(QPrinter.PrinterMode.HighResolution);printer.setFullPage(True);printer.setPageLayout(self.layout())
        printer.setDocName(self.ajustes['campos']['titulo'])
        dialogo=QPrintDialog(printer,parent);dialogo.setWindowTitle('Imprimir plano');dialogo.setMinMax(1,self.total)
        if dialogo.exec()!=QDialog.DialogCode.Accepted:return False
        if not printer.setPageLayout(self.layout()):
            raise ValueError('La impresora no admite el formato del plano')
        printer.setFullPage(True)
        desde,hasta=0,self.total
        if printer.printRange()==QPrinter.PrintRange.PageRange:desde=max(0,printer.fromPage()-1);hasta=min(self.total,printer.toPage())
        self.pintar_dispositivo(printer,range(desde,hasta));return True


class CapaHoja(DocumentoLaminas):
    """Una colocación de Planos con una única escena y escala física fija."""

    def __init__(self, modelo, estado, ajustes, porcentaje=100.0, offset_mm=(0.0, 0.0)):
        cfg = dict(ajustes, modo="escala", escala=100 / porcentaje, unidad_mm=UNIDAD_PLANOS_MM,
                   offset_mm=list(offset_mm), _interior_completo=True)
        super().__init__(modelo, estado, cfg, False, paginar=False)

    def destino(self, indice):
        rect = QRectF(self.contenido.topLeft(), self.limites.size() * self.factor)
        rect.translate(*self.ajustes["offset_mm"])
        return rect


class DocumentoHoja(DocumentoLaminas):
    """Una hoja física con varias selecciones vinculadas, cada una a escala propia."""

    def __init__(self, modelo, estado, ajustes, dependencias=False):
        vacio = copy.deepcopy(modelo)
        for k in ("steps", "macros", "partials", "transitions", "drafts", "draftActions", "annotations", "links", "bars"):
            vacio[k] = []
        vacio.pop("_graficos", None)
        cfg = copy.deepcopy(ajustes)
        cfg.update(modo="escala", escala=1.0, unidad_mm=UNIDAD_PLANOS_MM, offset_mm=[0.0, 0.0], _interior_completo=True)
        self.nombre = modelo.get("_nombre_hoja", "Hoja 1")
        self.numero = modelo.get("_numero_hoja", 1)
        self.hojas = modelo.get("_total_hojas", 1)
        self.capas = []
        super().__init__(vacio, estado, cfg, False)
        for g in modelo["_graficos"]:
            self.capas.append(CapaHoja(g["modelo"], estado, cfg, g["porcentaje"], g["offset_mm"]))
        self.total = 1
        self._actualizar_dependencias(dependencias)

    def _actualizar_dependencias(self, dependencias=False):
        mostrar_dep = bool(self.ajustes.get("mostrar_dependencias", dependencias))
        raw_exc = self.ajustes.get("dependencias_excepciones") or {}
        excepciones = {str(k): v for k, v in raw_exc.items() if v in ("mostrar", "ocultar")}
        activas = mostrar_dep or "mostrar" in excepciones.values()
        self._lineas_dependencia = self._construir_lineas_dependencia(mostrar_dep, excepciones) if activas else []

    def actualizar_posiciones(self, graficos):
        for capa, g in zip(self.capas, graficos):
            capa.ajustes["escala"] = 100 / g["porcentaje"]
            capa.ajustes["offset_mm"] = list(g["offset_mm"])
            capa.factor = capa.ajustes["unidad_mm"] / capa.ajustes["escala"]
        self._actualizar_dependencias()

    def rectangulos_fuera(self):
        for capa in self.capas:
            rect = capa.destino(0)
            if not self.posicion_valida(rect):
                yield rect

    def se_sale(self):
        return next(self.rectangulos_fuera(), None) is not None

    def comprobar_salida(self):
        if self.se_sale():
            raise ValueError(
                f"La hoja «{self.nombre}» tiene un GRAFCET que se sale: córtalo o redúcelo antes de exportar"
            )

    def exportar_pdf(self, ruta):
        self.comprobar_salida()
        return super().exportar_pdf(ruta)

    def exportar_svg(self, ruta):
        self.comprobar_salida()
        return super().exportar_svg(ruta)

    def imprimir(self, parent=None):
        self.comprobar_salida()
        return super().imprimir(parent)

    def limites_vista(self):
        rect = QRectF(0, 0, self.ancho, self.alto)
        for capa in self.capas:
            rect = rect.united(capa.destino(0))
        return rect

    def pintar_vista(self, p, indice):
        self._pintar(p, indice, recortar_papel=False)
        fuera = list(self.rectangulos_fuera())
        if not fuera:
            return
        permitido = QPainterPath()
        permitido.addRect(self.contenido)
        for exclusion in self.exclusiones:
            zona = QPainterPath()
            zona.addRect(exclusion)
            permitido = permitido.subtracted(zona)
        marca = QPainterPath()
        marca.setFillRule(Qt.FillRule.WindingFill)
        for rect in fuera:
            marca.addRect(rect)
        rojo = QColor(estilo.ERROR)
        rojo.setAlpha(72)
        p.fillPath(marca.subtracted(permitido), rojo)

    @staticmethod
    def _punto_mm(capa, x: float, y: float) -> tuple[float, float]:
        dest = capa.destino(0)
        src = capa.fuente(0)
        f = capa.factor
        return (dest.left() + (x - src.left()) * f, dest.top() + (y - src.top()) * f)

    def _construir_lineas_dependencia(self, mostrar_dep: bool, excepciones: dict[str, str]):
        from .diagrama import SX, cajas_parciales, posiciones
        etapas: dict[str, tuple[DocumentoLaminas, float, float, bool]] = {}
        macros: list[tuple[DocumentoLaminas, dict]] = []
        recintos: list[tuple[DocumentoLaminas, dict, dict[str, float]]] = []
        for capa in self.capas:
            mod = capa.modelo
            pos = posiciones(mod)
            for s in mod.get("steps", []):
                if s["id"] in pos and s["id"] not in etapas:
                    sx, sy = pos[s["id"]]
                    etapas[s["id"]] = (capa, sx, sy, bool(s.get("initial")))
            for m in mod.get("macros", []):
                if m["id"] in pos:
                    macros.append((capa, m))
            cajas = cajas_parciales(mod, pos)
            for p in mod.get("partials", []):
                if p.get("kind") == "enclosure" and p["id"] in cajas:
                    recintos.append((capa, p, cajas[p["id"]]))

        lineas: list[tuple[QPointF, QPointF, float]] = []
        for capa_r, p, box in recintos:
            pid = p["id"]
            pref = excepciones.get(pid)
            visible = pref == "mostrar" if pref is not None else mostrar_dep
            dueno_id = p.get("ownerStep")
            if not visible or dueno_id not in etapas:
                continue
            capa_o, ox, oy, inicial = etapas[dueno_id]
            x0, y0 = self._punto_mm(capa_r, box["x0"], box["y0"])
            x1, y1 = self._punto_mm(capa_r, box["x1"], box["y1"])
            b_mm = {"x0": x0, "y0": y0, "x1": x1, "y1": y1}
            ox_mm, oy_mm = self._punto_mm(capa_o, ox, oy)
            dx = ox_mm - (x0 + x1) / 2.0
            dy = oy_mm - (y0 + y1) / 2.0
            c_esc = H if inicial else H - round(0.22 * 2 * H) / 2.0
            c_mm = c_esc * capa_o.factor
            pares = _dependencias_recinto(b_mm, ox_mm, oy_mm, inicial)
            # Reemplazar los extremos en la encapsulante usando su propio radio en mm.
            if abs(dy) >= abs(dx):
                y_dest = y0 if dy <= 0 else y1
                destinos = [(x0, y_dest), (x1, y_dest)]
            else:
                x_dest = x0 if dx < 0 else x1
                destinos = [(x_dest, y0), (x_dest, y1)]
            esquinas = [(ox_mm + sx_ * c_mm, oy_mm + sy_ * c_mm) for sy_ in (-1, 1) for sx_ in (-1, 1)]
            del pares
            grosor = 1.2 * capa_r.factor
            for dest in destinos:
                origen = min(esquinas, key=lambda e: (e[0] - dest[0]) ** 2 + (e[1] - dest[1]) ** 2)
                lineas.append((QPointF(*origen), QPointF(*dest), grosor))

        for capa_m, m in macros:
            mid = m["id"]
            pref = excepciones.get(mid)
            visible = pref == "mostrar" if pref is not None else mostrar_dep
            en_id = m.get("entry")
            sa_id = m.get("exit")
            if not visible or en_id not in etapas or sa_id not in etapas:
                continue
            capa_e, ex, ey, _ = etapas[en_id]
            capa_s, sx_e, sy_e, _ = etapas[sa_id]
            mx, my = self._punto_mm(capa_m, m["x"] + SX, m["y"])
            ex_mm, ey_mm = self._punto_mm(capa_e, ex, ey)
            sx_mm, sy_mm = self._punto_mm(capa_s, sx_e, sy_e)
            hm = H * capa_m.factor
            he = H * capa_e.factor
            hs = H * capa_s.factor
            lado = (ex_mm + sx_mm) / 2.0 - mx
            grosor = 1.2 * capa_m.factor
            for n, (dest, hd) in enumerate((((ex_mm, ey_mm), he), ((sx_mm, sy_mm), hs))):
                dx, dy = dest[0] - mx, dest[1] - my
                if lado == 0:
                    denom = max(abs(dx), abs(dy))
                    km = min(0.5, hm / denom) if (dx or dy) else 0.0
                    kd = min(0.5, hd / denom) if (dx or dy) else 0.0
                    desde = (mx + dx * km, my + dy * km)
                    hasta = (dest[0] - dx * kd, dest[1] - dy * kd)
                else:
                    hx_m = hm if lado > 0 else -hm
                    hx_d = hd if lado > 0 else -hd
                    hy_m = -hm if n == 0 else hm
                    hy_d = -hd if n == 0 else hd
                    desde = (mx + hx_m, my + hy_m)
                    hasta = (dest[0] - hx_d, dest[1] + hy_d)
                lineas.append((QPointF(*desde), QPointF(*hasta), grosor))
        return lineas

    @property
    def escala_rotulo(self):
        if self.ajustes["campos"]["escala"]:
            return self.ajustes["campos"]["escala"]
        return "S/E"

    def campos(self, indice):
        campos = super().campos(indice)
        campos["hoja"] = self.ajustes["campos"]["hoja"].replace("{n}", str(self.numero)).replace("{m}", str(self.hojas))
        return campos

    def destino(self, indice):
        return QRectF(self.contenido)

    def _dibujo(self, p, indice):
        for d in self.capas:
            d._dibujo(p, 0)
        if self._lineas_dependencia:
            p.save()
            p.setClipRect(self.contenido)
            for origen, destino, grosor in self._lineas_dependencia:
                pluma = QPen(QColor(COL["muted"]), grosor)
                pluma.setCapStyle(Qt.PenCapStyle.FlatCap)
                pluma.setJoinStyle(Qt.PenJoinStyle.MiterJoin)
                pluma.setDashPattern([5.0 / 1.2, 4.0 / 1.2])
                p.setPen(pluma)
                p.drawLine(origen, destino)
            p.restore()


def exportar_pdf_documentos(documentos, ruta, titulo=""):
    """Exporta una lista de documentos de hoja en un único archivo PDF multipágina."""
    if not documentos:
        raise ValueError("No hay hojas para exportar")
    for doc in documentos:
        if isinstance(doc, DocumentoHoja):
            doc.comprobar_salida()

    def escribir(tmp):
        writer = QPdfWriter(tmp)
        writer.setResolution(300)
        writer.setPageLayout(documentos[0].layout())
        writer.setTitle(titulo)
        writer.setCreator("GRAFCET Connect")
        p = QPainter()
        if not p.begin(writer):
            raise OSError("No se pudo iniciar la salida del plano")
        try:
            primera = True
            for doc in documentos:
                for indice in range(doc.total):
                    if not primera:
                        writer.setPageLayout(doc.layout())
                        if not writer.newPage():
                            raise OSError("No se pudo crear una nueva hoja")
                    primera = False
                    p.save()
                    p.scale(writer.logicalDpiX() / 25.4, writer.logicalDpiY() / 25.4)
                    doc.pintar(p, indice)
                    p.restore()
        finally:
            p.end()
        del writer

    documentos[0]._atomico(ruta, escribir)
    return [Path(ruta)]


class _TextoEnHoja(QPlainTextEdit):
    """Campo temporal que confirma el texto en bloque al salir."""

    def __init__(self, vista, texto, terminar):
        super().__init__(vista)
        self.terminar = terminar
        self.setAccessibleName("Editar texto del plano")
        self.setPlainText(texto)
        self.selectAll()

    def event(self, evento):
        if evento.type() == QEvent.Type.ShortcutOverride and evento.key() in (
            Qt.Key.Key_Escape, Qt.Key.Key_Return, Qt.Key.Key_Enter,
        ):
            evento.accept()
            return True
        return super().event(evento)

    def keyPressEvent(self, evento):
        if evento.key() == Qt.Key.Key_Escape:
            self.terminar(False)
        elif evento.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and not (
            evento.modifiers() & Qt.KeyboardModifier.ShiftModifier
        ):
            self.terminar(True)
        else:
            super().keyPressEvent(evento)
            return
        self.parentWidget().setFocus()
        evento.accept()

    def focusOutEvent(self, evento):
        super().focusOutEvent(evento)
        if evento.reason() != Qt.FocusReason.PopupFocusReason:
            self.terminar(True)


class VistaLamina(QWidget):
    def __init__(self, parent=None, *, guias=False):
        super().__init__(parent)
        self.documento = None
        self.indice = 0
        self.setMinimumSize(120, 120)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.colocar = lambda offset: None
        self.arrastre = None
        self.seleccionado = False
        self.capa = 0
        self.elegir_capa = lambda i: None
        self.eliminar_grafico = lambda: None
        self.textos = None
        self.nuevo_texto = False
        self.zona = False
        self.inicio_texto = None
        self.inicio_zona = None
        self.campo_en_hoja = None
        self.guias = GuiasPlanos() if guias else None
        self.grupo = set()
        self.lazo = None
        self.arrastre_grupo = None
        self.desplazar_grupo = None
        self.editable = True
        self.menu_contextual = None
        self.accion_portapapeles = None
        self.deseleccionar_todo = None
        self.limites_planos = None
        self.al_mover_capa = None
        self.pintar_corte = None

    def paintEvent(self, event):
        self._pintar_hoja()
        if self.hasFocus() and self.property("tecl") == True:
            p = QPainter(self)
            p.setPen(QPen(QColor(estilo.FOCO), 2, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(self.rect().adjusted(1, 1, -1, -1))
            p.end()

    def _pintar_hoja(self):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(estilo.MESA))
        d = self.documento
        if d is None:
            return
        escala, origen = self.transformacion_hoja()
        p.translate(origen)
        p.scale(escala, escala)
        if isinstance(d, DocumentoHoja):
            d.pintar_vista(p, self.indice)
        else:
            d.pintar(p, self.indice)
        if self.textos and self.textos.actual:
            p.save()
            item = self.textos.actual
            p.translate(item.pos())
            p.rotate(item.rotation())
            p.setPen(QPen(QColor("#326dcb"), 1 / escala, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRect(item.boundingRect())
            p.restore()
            p.save()
            pos = item.pos()
            p.setPen(QPen(QColor(estilo.ERROR), 1.2 / escala))
            p.drawLine(QPointF(pos.x() - 1.8, pos.y()), QPointF(pos.x() + 1.8, pos.y()))
            p.drawLine(QPointF(pos.x(), pos.y() - 1.8), QPointF(pos.x(), pos.y() + 1.8))
            p.restore()
        if self.zona and self.textos:
            r = self.textos.plantilla.get("zone") or self.textos.plantilla.get("detected_zone")
            if r:
                p.setPen(QPen(QColor("#326dcb"), 1 / escala, Qt.PenStyle.DashLine))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRect(QRectF(*r))
        if self.inicio_zona:
            p.setPen(QPen(QColor("#326dcb"), 1 / escala, Qt.PenStyle.DashLine))
            p.drawRect(QRectF(*self.inicio_zona).normalized())
        if self.seleccionado:
            p.setPen(QPen(QColor("#326dcb"), 1 / escala, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            caja = d.capas[self.capa].destino(0) if hasattr(d, "capas") and d.capas else d.destino(self.indice)
            p.drawRect(caja)
        if self.grupo or self.lazo is not None:
            p.setPen(QPen(QColor(estilo.FOCO), 1 / escala, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            delta = self.arrastre_grupo[1] if self.arrastre_grupo else QPointF()
            for clave, caja in self.cajas_elementos().items():
                if clave in self.grupo:
                    p.drawRect(caja.translated(delta))
            if self.lazo is not None:
                p.drawRect(QRectF(*self.lazo).normalized())
        if self.guias is not None:
            self.guias.pintar(p, d.ancho, d.alto)
        if self.pintar_corte is not None:
            self.pintar_corte(p, escala)

    def transformacion_hoja(self):
        d = self.documento
        r = self.limites_planos or QRectF(0, 0, d.ancho, d.alto)
        escala = min((self.width() - 24) / r.width(), (self.height() - 24) / r.height())
        centro = QPointF(self.width() / 2, self.height() / 2)
        return escala, centro - r.center() * escala

    def _escala_hoja(self):
        return self.transformacion_hoja()[0]

    def punto_hoja(self, punto):
        if self.documento is None:
            return QPointF(-1e9, -1e9)
        escala, origen = self.transformacion_hoja()
        return (QPointF(punto) - origen) / escala

    def cajas_elementos(self):
        cajas = {
            ("grafcet", i): capa.destino(0)
            for i, capa in enumerate(getattr(self.documento, "capas", ()))
        }
        if self.textos is not None:
            cajas.update({
                ("texto", i): item.sceneBoundingRect() for i, item in enumerate(self.textos.items)
                if not item.sceneBoundingRect().isEmpty()
            })
        return cajas

    def elemento_en(self, punto):
        if self.textos is not None:
            for i in reversed(range(len(self.textos.items))):
                item = self.textos.items[i]
                if item.contains(item.mapFromScene(punto)):
                    return "texto", i
        capas = getattr(self.documento, "capas", ())
        return next((("grafcet", i) for i in reversed(range(len(capas))) if capas[i].destino(0).contains(punto)), None)

    def limpiar_grupo(self):
        self.grupo.clear()
        self.lazo = self.arrastre_grupo = None
        self.update()

    def gesto_grupo(self, evento):
        return (
            self.desplazar_grupo is not None and self.editable and self.documento is not None
            and not self.zona and not self.nuevo_texto
            and bool(evento.modifiers() & Qt.KeyboardModifier.ShiftModifier)
        )

    def _pulsar_grupo(self, evento, punto):
        if not self.gesto_grupo(evento):
            clave = self.elemento_en(punto) if self.grupo else None
            if self.editable and clave in self.grupo and len(self.grupo) > 1:
                self.arrastre_grupo = (punto, QPointF())
                return True
            if self.grupo:
                self.limpiar_grupo()
            return False
        self.setFocus()
        clave = self.elemento_en(punto)
        if clave is None:
            self.lazo = (punto, punto)
        else:
            if self.seleccionado:
                self.grupo.add(("grafcet", self.capa))
            if self.textos is not None and self.textos.actual is not None:
                self.grupo.add(("texto", self.textos.items.index(self.textos.actual)))
            self.grupo.symmetric_difference_update((clave,))
        self._marcar_grupo()
        return True

    def _marcar_grupo(self):
        self.seleccionado = False
        if self.textos is not None:
            self.textos.elegir(-1)
        self.update()

    def mousePressEvent(self, event):
        d = self.documento
        if d and d.total == 1 and event.button() == Qt.MouseButton.LeftButton:
            p = self.punto_hoja(event.position())
            if self._pulsar_grupo(event, p):
                return
            if self.textos:
                t = self.textos
                if self.nuevo_texto and self.editable:
                    t.blockSignals(True)
                    t.anadir()
                    t.actual.t.update(x=p.x(), y=p.y())
                    t.actual.sincronizar()
                    t.blockSignals(False)
                    self.seleccionado = False
                    t.movido()
                    self.nuevo_texto = False
                    self.unsetCursor()
                    return
                if self.zona and t.vista.zona and self.editable:
                    self.inicio_zona = (p, p)
                    return
                item = next((i for i in reversed(t.items) if i.contains(i.mapFromScene(p))), None)
                t.elegir(t.items.index(item) if item else -1)
                if item:
                    if self.editable:
                        self.inicio_texto = (p, item.pos(), item.sceneBoundingRect())
                        if self.guias is not None:
                            self.guias.empezar(d, self.indice, t, texto=item)
                    self.seleccionado = False
                    self.update()
                    return
            self._seleccionar_grafcet_en(d, p)
            if self.seleccionado:
                return
        super().mousePressEvent(event)

    def _seleccionar_grafcet_en(self, d, p):
        if hasattr(d, "capas"):
            self.capa = next((i for i in reversed(range(len(d.capas))) if d.capas[i].destino(0).contains(p)), -1)
            self.seleccionado = self.capa >= 0
            if self.seleccionado:
                self.elegir_capa(self.capa)
        else:
            self.seleccionado = d.destino(0).contains(p)
        self.update()
        if self.seleccionado and self.editable:
            capa = d.capas[self.capa] if hasattr(d, "capas") else d
            self.arrastre = (p, capa.destino(0), list(capa.ajustes["offset_mm"]))
            if self.guias is not None:
                self.guias.empezar(d, self.indice, self.textos, capa=capa)
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseDoubleClickEvent(self, event):
        d = self.documento
        if d and d.total == 1 and event.button() == Qt.MouseButton.LeftButton and self.editable and self.textos:
            p = self.punto_hoja(event.position())
            t = self.textos
            item = next((i for i in reversed(t.items) if i.contains(i.mapFromScene(p))), None)
            if item is not None:
                self.inicio_texto = None
                self._limpiar_guias()
                self.limpiar_grupo()
                self.seleccionado = False
                t.elegir(t.items.index(item))
                self._editar_texto_en_hoja(item)
                self.update()
                event.accept()
                return
        super().mouseDoubleClickEvent(event)

    def _editar_texto_en_hoja(self, item):
        from .plantillas import valor_texto

        textos = self.textos
        original = valor_texto(item.t, textos.campos)
        caja = item.sceneBoundingRect()
        escala = self._escala_hoja()
        ancho = max(160, round(caja.width() * escala) + 24)
        alto = max(50, round(caja.height() * escala) + 24)
        origen = self.punto_hoja(QPointF())
        visible = self.visibleRegion().boundingRect()
        ancho, alto = min(ancho, visible.width()), min(alto, visible.height())
        posicion = (caja.topLeft() - origen) * escala
        x = max(visible.left(), min(round(posicion.x()), visible.right() - ancho + 1))
        y = max(visible.top(), min(round(posicion.y()), visible.bottom() - alto + 1))

        def terminar(guardar):
            if self.campo_en_hoja is not campo:
                return
            self.campo_en_hoja = None
            nuevo = campo.toPlainText()
            campo.hide()
            campo.deleteLater()
            if guardar and nuevo != original and self.textos is textos and item in textos.items:
                textos.elegir(textos.items.index(item))
                textos.actualizar_contenido(nuevo)

        campo = _TextoEnHoja(self, original, terminar)
        self.campo_en_hoja = campo
        campo.setGeometry(x, y, ancho, alto)
        campo.show()
        campo.setFocus()

    def mouseMoveEvent(self, event):
        if self.documento is None:
            self.inicio_zona = self.inicio_texto = self.arrastre = None
            self._limpiar_guias()
            super().mouseMoveEvent(event)
            return
        if self.lazo is not None:
            self.lazo = (self.lazo[0], self.punto_hoja(event.position()))
            self.update()
            return
        if self.arrastre_grupo is not None:
            origen = self.arrastre_grupo[0]
            self.arrastre_grupo = (origen, self.punto_hoja(event.position()) - origen)
            self.update()
            return
        if self.inicio_zona:
            self.inicio_zona = (self.inicio_zona[0], self.punto_hoja(event.position()))
            self.update()
            return
        if self.inicio_texto:
            p, origen, caja = self.inicio_texto
            delta = self.punto_hoja(event.position()) - p
            destino = self._ajustar_guias(event, caja.translated(delta), delta)
            posicion = origen + destino.topLeft() - caja.topLeft()
            t = self.textos.actual
            t.t.update(x=posicion.x(), y=posicion.y())
            t.sincronizar()
            self.documento.plantilla.p = self.textos.plantilla
            self.update()
            return
        if self.arrastre:
            p, r, offset = self.arrastre
            d = self.documento
            if hasattr(d, "capas"):
                d = d.capas[self.capa]
            delta = self.punto_hoja(event.position()) - p
            if isinstance(d, CapaHoja):
                nuevo = self._ajustar_guias(event, r.translated(delta), delta)
            else:
                dx = max(d.contenido.left() - r.left(), min(delta.x(), d.contenido.right() - r.right()))
                dy = max(d.contenido.top() - r.top(), min(delta.y(), d.contenido.bottom() - r.bottom()))
                nuevo = d.ajustar_posicion(r.translated(dx, dy), r)
                nuevo = self._ajustar_guias(event, nuevo, delta, d.posicion_valida)
            delta = nuevo.topLeft() - r.topLeft()
            d.ajustes["offset_mm"] = [offset[0] + delta.x(), offset[1] + delta.y()]
            if self.al_mover_capa is not None:
                self.al_mover_capa()
            self.update()
            return
        super().mouseMoveEvent(event)

    def _ajustar_guias(self, evento, rect, delta, valida=None):
        if self.guias is None:
            return rect
        libre = delta.isNull() or bool(evento.modifiers() & Qt.KeyboardModifier.AltModifier)
        return self.guias.ajustar(rect, self._escala_hoja(), libre, valida)

    def _limpiar_guias(self):
        if self.guias is not None:
            self.guias.terminar()
            self.update()

    def mouseReleaseEvent(self, event):
        if self.documento is None:
            self.inicio_zona = self.inicio_texto = self.arrastre = None
            self._limpiar_guias()
            super().mouseReleaseEvent(event)
            return
        if self.lazo is not None:
            caja = QRectF(self.lazo[0], self.punto_hoja(event.position())).normalized()
            self.lazo = None
            self.grupo.update(clave for clave, rect in self.cajas_elementos().items() if caja.contains(rect))
            self._marcar_grupo()
            return
        if self.arrastre_grupo is not None:
            delta = self.punto_hoja(event.position()) - self.arrastre_grupo[0]
            self.arrastre_grupo = None
            self.desplazar_grupo({clave: delta for clave in self.grupo})
            self.update()
            return
        if self.inicio_zona:
            self.mouseMoveEvent(event)
            caja_hoja = QRectF(0, 0, self.documento.ancho, self.documento.alto)
            r = QRectF(*self.inicio_zona).normalized().intersected(caja_hoja)
            self.inicio_zona = None
            if r.width() >= 5 and r.height() >= 5:
                self.textos.poner_zona(list(r.getRect()))
            self.update()
            return
        if self.inicio_texto:
            _, origen, _ = self.inicio_texto
            self.mouseMoveEvent(event)
            self.inicio_texto = None
            self._limpiar_guias()
            actual = self.textos.actual
            if actual and (actual.pos() - origen).manhattanLength() > 1e-9:
                self.textos.movido()
            return
        if self.arrastre:
            self.mouseMoveEvent(event)
            self.arrastre = None
            self._limpiar_guias()
            self.unsetCursor()
            d = self.documento.capas[self.capa] if hasattr(self.documento, "capas") else self.documento
            self.colocar(list(d.ajustes["offset_mm"]))
            return
        super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event):
        if self.menu_contextual is not None:
            self.menu_contextual(event.pos(), event.globalPos())
            event.accept()
            return
        super().contextMenuEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape and self.deseleccionar_todo is not None:
            self.deseleccionar_todo()
            event.accept()
            return
        if self.editable and self._manejar_tecla_edicion(event):
            event.accept()
            return
        super().keyPressEvent(event)

    def _manejar_tecla_edicion(self, event):
        clave = event.key()
        flechas = (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down)
        if self.textos and self.textos.actual and clave in flechas:
            paso = 10.0 if (event.modifiers() & Qt.KeyboardModifier.ShiftModifier) else 1.0
            dx, dy = {
                Qt.Key.Key_Left: (-paso, 0.0),
                Qt.Key.Key_Right: (paso, 0.0),
                Qt.Key.Key_Up: (0.0, -paso),
                Qt.Key.Key_Down: (0.0, paso),
            }[clave]
            self.textos.desplazar_actual(dx, dy)
            if self.documento is not None:
                self.documento.plantilla.p = self.textos.plantilla
            self.update()
            return True
        if self.accion_portapapeles is not None and (event.modifiers() & Qt.KeyboardModifier.ControlModifier):
            op = {Qt.Key.Key_C: "copiar", Qt.Key.Key_X: "cortar", Qt.Key.Key_V: "pegar"}.get(clave)
            if op is not None:
                self.accion_portapapeles(op)
                return True
        if self.textos and self.textos.actual and clave in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            self.textos.eliminar()
            return True
        if self.seleccionado and clave == Qt.Key.Key_Delete:
            self.eliminar_grafico()
            return True
        return False

    def sizeHint(self):
        return QSize(640, 480)


class _ScrollPanelLamina(QScrollArea):
    """Panel lateral desplazable que pide el ancho de su formulario sin bloquear pantallas estrechas."""

    def sizeHint(self):  # noqa: N802
        w = self.widget()
        ancho = min(444, max(380, (w.sizeHint().width() if w is not None else 380) + 36))
        return QSize(ancho, 420)

    def minimumSizeHint(self):  # noqa: N802
        return QSize(260, 120)


class DialogoLaminas(DialogoBase):
    modificado = Signal()
    seleccion_texto_cambiada = Signal()

    def __init__(self, modelo, estado, ajustes, aplicar, parent=None, dependencias=False, integrado=False):
        super().__init__(
            parent,
            titulo="Planos · vista previa",
            solo_cerrar=True,
            margen_contenido=(0, 0, 0, 0) if integrado else estilo.E3,
            espaciado=estilo.E1 if integrado else estilo.E2,
        )
        self.integrado = integrado
        self.documentos_proyecto = None
        self._es_personalizado = False
        self._indice_plantilla_activo = 0
        self.panel_hoja_tabs = None
        self.b_tab_formato = None
        self.b_tab_cajetin = None
        self.paginas_hoja = None
        self.form_cajetin = None
        self.dependencias_excepciones = {
            str(k): v
            for k, v in (ajustes.get("dependencias_excepciones") or {}).items()
            if v in ("mostrar", "ocultar")
        } if isinstance(ajustes, dict) else {}
        self.area_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.area_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        if integrado:
            self._ajustado_inicial = True
            self.setParent(parent, Qt.WindowType.Widget)
            self.setWindowFlags(Qt.WindowType.Widget)
            self.cabecera.hide()
            self.pie.hide()
            self.area_scroll.setFrameShape(QFrame.Shape.NoFrame)
            self.setSizeGripEnabled(False)
        else:
            self.pie.aceptado.disconnect(self.accept)
            self.pie.aceptado.connect(self.close)
        self.modelo = copy.deepcopy(modelo)
        self.estado = copy.deepcopy(estado)
        self.aplicar_callback = aplicar
        self.dependencias = dependencias
        self.ajustes = ajustes_lamina(ajustes)
        if not self.ajustes['plantilla'] or self.ajustes['plantilla'].get('source') == 'GrafConnect':
            self.ajustes['margen_mm'] = 10.
        from grafcet.plantillas_tecnicas import sin_rotulos_auxiliares
        self.ajustes['plantilla'] = sin_rotulos_auxiliares(self.ajustes['plantilla'])
        p = self.ajustes['plantilla']
        if p and p.get('source') != 'GrafConnect' and not p.get('zone') and not p.get('inner_frame'):
            from .importar_plantillas import zona_detectada
            zona_detectada(p)
        self.documento = None
        self.indice = 0
        self.plantilla = copy.deepcopy(self.ajustes['plantilla'])
        self.offset = list(self.ajustes['offset_mm'])
        self.aviso_biblioteca = ''
        self.editor_textos = None
        self.editando_plantilla = False
        if self.plantilla is None:
            self.cargar_tecnica(self.ajustes['formato'], self.ajustes['orientacion'], self.ajustes['margen_mm'])
        raiz = self.cuerpo
        barra = QMenuBar(self)
        if integrado:
            barra.hide()
        else:
            raiz.addWidget(barra)
        menu = barra.addMenu('Plano')
        self.menu_plantilla = menu
        self.a_importar = menu.addAction('Importar plantilla…', self.importar_plantilla)
        self.a_editar_plantilla = menu.addAction('Editar plantilla', self.editar_plantilla)
        self.a_editar_plantilla.setCheckable(True)
        self.a_estandar = menu.addAction('Volver a la estándar', lambda: self.establecer_plantilla(None))
        self.a_quitar_plantilla = menu.addAction('Quitar plantilla', self.quitar_plantilla)
        menu.addAction('Guardar plantilla en biblioteca…', self.guardar_en_biblioteca)
        menu.addAction('Restaurar plantilla predeterminada…', self.restaurar_predeterminada)
        centro = QHBoxLayout()
        centro.setContentsMargins(0, 0, 0, 0)
        centro.setSpacing(estilo.E2 if integrado else estilo.E3)
        raiz.addLayout(centro, 1)
        scroll = QScrollArea() if integrado else _ScrollPanelLamina()
        scroll.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setMinimumHeight(0)
        if not integrado:
            scroll.setMinimumWidth(260)
            scroll.setMaximumWidth(444)
            scroll.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        panel = QWidget()
        caja_panel = QVBoxLayout(panel)
        caja_panel.setContentsMargins(0, 0, 0, 0)
        caja_panel.setSpacing(0)
        form = QFormLayout()
        form.setContentsMargins(estilo.E3, estilo.E3, estilo.E3, estilo.E3)
        form.setHorizontalSpacing(estilo.E3)
        form.setVerticalSpacing(estilo.E2)
        self.form_hoja = form
        caja_panel.addLayout(form)
        caja_panel.addStretch(1)
        scroll.setWidget(panel)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        if integrado:
            scroll.setObjectName("scrollPropiedadesPlanos")
            panel.setObjectName("panelHojaPlanos")
            panel.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        else:
            centro.addWidget(scroll)
        from .planos_plantillas import ComboPlantillas, anadir_acciones_plantilla
        self.predeterminadas = ComboPlantillas()
        self.predeterminadas.addItem('Elegir plantilla…', None)
        self.predeterminadas.addItem('A4 vertical — predeterminada', ('A4', 'vertical'))
        self.predeterminadas.addItem('A3 horizontal', ('A3', 'horizontal'))
        self.predeterminadas.addItem('A3 vertical', ('A3', 'vertical'))
        for f in ('A2', 'A1', 'A0'):
            for o in ('vertical', 'horizontal'):
                self.predeterminadas.addItem(f + ' ' + o, (f, o))
        from .carpetas import asegurar_carpetas
        try:
            for archivo in asegurar_carpetas()['plantillas'].rglob('*.json'):
                if (archivo.parent.name not in ('A4_vertical', 'A3_horizontal', 'A3_vertical')
                        or archivo.name != 'plantilla.json'):
                    self.predeterminadas.addItem(archivo.stem, str(archivo))
        except OSError:
            pass
        if not integrado:
            anadir_acciones_plantilla(self.predeterminadas, self.plantilla is not None)
        cabecera_plantilla = QLabel("Plantilla")
        cabecera_plantilla.setObjectName("seccionPropiedadesPlanos")
        form.addRow(cabecera_plantilla)
        if integrado:
            from .planos_plantillas import fila_plantilla
            form.addRow(fila_plantilla(self))
        else:
            self.predeterminadas.setMinimumContentsLength(8)
            self.predeterminadas.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
            )
            self.predeterminadas.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            form.addRow(self.predeterminadas)
        formatos_ordenados = [f for f in ORDEN_FORMATOS if f in FORMATOS]
        self.formato = ComboElidido()
        self.formato.addItems(formatos_ordenados)
        acotar_desplegable(self.formato)
        self.formato_personalizado = QLabel()
        self.formato_personalizado.setObjectName("formatoPersonalizadoPlanos")
        self.formato_personalizado.setWordWrap(True)
        self.formato_personalizado.setStyleSheet(f"color:{estilo.TINTA_2}; background:transparent;")
        self.formato_personalizado.hide()
        caja_formato = QWidget()
        lay_formato = QHBoxLayout(caja_formato)
        lay_formato.setContentsMargins(0, 0, 0, 0)
        lay_formato.setSpacing(0)
        lay_formato.addWidget(self.formato, 1)
        lay_formato.addWidget(self.formato_personalizado, 1)
        self.orientacion = ComboElidido()
        self.orientacion.addItem('Horizontal', 'horizontal')
        self.orientacion.addItem('Vertical', 'vertical')
        acotar_desplegable(self.orientacion)
        medida_ini = self.plantilla['size'] if self.plantilla else None
        self._aplicar_formato_ui(self.ajustes['formato'], self.ajustes['orientacion'], medida_ini)
        self.margen = QDoubleSpinBox(self)
        self.margen.setRange(5, 40)
        self.margen.setSuffix(' mm')
        self.margen.setValue(self.ajustes['margen_mm'])
        self.margen.setEnabled(False)
        self.margen.setToolTip('Margen definido por la plantilla; no se modifica desde la hoja')
        self.margen.hide()
        self.margen_info = QLabel()
        self.margen_info.setObjectName("margenInfoPlanos")
        self.margen_info.setWordWrap(True)
        self.margen_info.setStyleSheet(
            f"QLabel#margenInfoPlanos {{ background:{estilo.SUPERFICIE_2}; border:1px solid {estilo.BORDE};"
            f" border-radius:{estilo.R_S}px; color:{estilo.TINTA_2}; padding:5px 8px; }}"
        )
        self.escala_cajetin = ComboElidido()
        self.escala_cajetin.setMinimumContentsLength(14)
        self.escala_cajetin.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        for valor_esc, rotulo_esc in ESCALAS_ISO:
            self.escala_cajetin.addItem(rotulo_esc, valor_esc)
        esc_actual = self.ajustes['campos'].get('escala', '')
        if esc_actual and self.escala_cajetin.findData(esc_actual) < 0:
            self.escala_cajetin.addItem(esc_actual, esc_actual)
        self.escala_cajetin.setCurrentIndex(max(0, self.escala_cajetin.findData(esc_actual)))
        acotar_desplegable(self.escala_cajetin)
        self.escala_cajetin.setToolTip("Escala anotada en el cajetín (S/E por defecto para esquemas)")
        self.modo = ComboElidido()
        self.modo.addItem('Ajustar a una hoja', 'ajustar')
        self.modo.addItem('Escala fija / mosaico', 'escala')
        acotar_desplegable(self.modo)
        self.modo.setCurrentIndex(self.modo.findData(self.ajustes['modo']))
        self.escala = QDoubleSpinBox()
        self.escala.setRange(.01, 10000)
        self.escala.setDecimals(2)
        self.escala.setSingleStep(.1)
        self.escala.setToolTip(
            'A 1:1 una etapa mide 11,64 mm. Bajar el denominador aumenta el dibujo; subirlo lo reduce.'
        )
        self.escala.setPrefix('1 : ')
        self.escala.setValue(self.ajustes['escala'])
        self.unidad = QComboBox()
        self.unidad.addItem('Elegir referencia…', None)
        self.unidad.addItem('96 ppp (44 u = 11,64 mm)', 25.4 / 96)
        self.unidad.addItem('1 unidad = 1 mm', 1.0)
        acotar_desplegable(self.unidad)
        for i in range(self.unidad.count()):
            if self.unidad.itemData(i) == self.ajustes['unidad_mm']:
                self.unidad.setCurrentIndex(i)
        self.mostrar_dependencias = QCheckBox('Mostrar dependencias')
        self.mostrar_dependencias.setToolTip('Dibuja en esta hoja las líneas discontinuas de recintos y macroetapas')
        self.mostrar_dependencias.setChecked(bool(self.ajustes.get('mostrar_dependencias', False)))
        self.mostrar_comentarios = QCheckBox('Mostrar comentarios')
        self.mostrar_comentarios.setChecked(self.ajustes.get('mostrar_comentarios', True) is not False)
        self.con_estado = QCheckBox('Incluir estado de simulación')
        self.con_estado.setEnabled(bool(estado))
        self.con_estado.setChecked(bool(estado) and self.ajustes['con_estado'])
        for nombre, w in (
            ('Formato', caja_formato),
            ('Orientación', self.orientacion),
            ('Márgenes', self.margen_info),
            ('Escala en cajetín', self.escala_cajetin),
            ('Colocación', self.modo),
            ('Escala fija', self.escala),
            ('Referencia', self.unidad),
        ):
            form.addRow(nombre, w)
        form.addRow(self.mostrar_dependencias)
        if self.integrado:
            form.addRow(self.mostrar_comentarios)
        else:
            self.mostrar_comentarios.hide()
        form.addRow(self.con_estado)
        self.campos = {}
        for k in CAMPOS:
            campo = QLineEdit(self.ajustes['campos'][k])
            campo.setMaxLength(1000)
            self.campos[k] = campo
            if not integrado:
                form.addRow(ROTULOS[k], campo)
        self.campos['hoja'].setToolTip('{n}: número de hoja; {m}: total de hojas')
        self.campos['escala'].setPlaceholderText('S/E si se deja vacío')
        if integrado:
            self._crear_subpestanas_inspector(scroll)
        self.guardar_ajustes = QPushButton('Aplicar al proyecto')
        if not integrado:
            form.addRow(self.guardar_ajustes)
        from .campos_medidos import ajustar_boton
        ajustar_boton(self.guardar_ajustes)
        self.vista = VistaLamina(guias=self.integrado)
        self.vista.setMinimumSize(180, 140)
        self.vista.colocar = self.colocar
        self.vista.deseleccionar_todo = self.deseleccionar
        self.anterior = QPushButton('← Anterior')
        self.siguiente = QPushButton('Siguiente →')
        self.pagina = QLabel()
        self.b_centrar = QPushButton("Centrar")
        self.b_centrar.clicked.connect(self.centrar)
        self.b_exportar = QPushButton('Exportar…')
        self.b_imprimir = QPushButton('Imprimir…')
        self.navegacion_fila = None
        if integrado:
            from .planos_plantillas import area_integrada
            area_integrada(self, centro, scroll)
            for w in (
                self.b_exportar, self.b_imprimir, self.b_centrar,
                self.guardar_ajustes, self.anterior, self.pagina, self.siguiente,
            ):
                w.setParent(self)
                w.hide()
        else:
            col_der = QVBoxLayout()
            col_der.setContentsMargins(0, 0, 0, 0)
            col_der.setSpacing(estilo.E2)
            col_der.addWidget(self.vista, 1)
            self.navegacion_fila = QWidget()
            nav = QHBoxLayout(self.navegacion_fila)
            nav.setContentsMargins(0, 0, 0, 0)
            nav.setSpacing(estilo.E1)
            for btn in (self.b_centrar, self.anterior, self.siguiente):
                btn.setFixedHeight(estilo.ALTO_CONTROL_COMPACTO)
                btn.setStyleSheet("padding:0 6px;")
            nav.addWidget(self.b_centrar)
            nav.addStretch(1)
            nav.addWidget(self.anterior)
            nav.addWidget(self.pagina)
            nav.addWidget(self.siguiente)
            col_der.addWidget(self.navegacion_fila)
            centro.addLayout(col_der, 1)
            estilo.poner(self.b_exportar, primario=True)
            for btn in (self.b_exportar, self.b_imprimir):
                btn.setFixedHeight(estilo.ALTO_ESTANDAR)
                ajustar_boton(btn)
                self.pie.agregar_izquierda(btn)
        self._texto_error = ""
        self._aviso_desborde = ""
        self._marco_error = QFrame()
        self._marco_error.setObjectName("avisoPlanos")
        self._marco_error.setStyleSheet(
            f"QFrame#avisoPlanos {{ background:{estilo.AVISO_FONDO};"
            f" border:1px solid {estilo.AVISO_BORDE}; border-radius:{estilo.R_M}px; }}"
            f"QFrame#avisoPlanos QLabel {{ color:{estilo.TINTA}; background:transparent; }}"
        )
        lay_err = QHBoxLayout(self._marco_error)
        lay_err.setContentsMargins(estilo.E3, estilo.E2, estilo.E3, estilo.E2)
        self.error = QLabel(self._marco_error)
        self.error.setWordWrap(True)
        lay_err.addWidget(self.error, 1)
        self.b_cortar_aviso = QToolButton(self._marco_error)
        self.b_cortar_aviso.hide()
        lay_err.addWidget(self.b_cortar_aviso)
        self._marco_error.hide()
        raiz.addWidget(self._marco_error)
        self.anterior.clicked.connect(lambda: self.ir(self.indice - 1))
        self.siguiente.clicked.connect(lambda: self.ir(self.indice + 1))
        self.b_exportar.clicked.connect(self.exportar)
        self.b_imprimir.clicked.connect(self.imprimir)
        self.guardar_ajustes.clicked.connect(lambda: self.aplicar(True))
        for w in (self.formato, self.orientacion, self.modo, self.unidad):
            w.currentIndexChanged.connect(self.actualizar)
        for w in (self.margen, self.escala):
            w.valueChanged.connect(self.actualizar)
        self.mostrar_dependencias.toggled.connect(self.actualizar)
        self.mostrar_comentarios.toggled.connect(self.actualizar)
        self.con_estado.toggled.connect(self.actualizar)
        self.escala_cajetin.currentIndexChanged.connect(self._al_cambiar_escala_cajetin)
        self.campos['escala'].textChanged.connect(self._sincronizar_escala_cajetin)
        for w in self.campos.values():
            w.textChanged.connect(self.actualizar)
        if self.plantilla and self.plantilla.get('source') == 'GrafConnect':
            i = self.indice_predeterminada(self.ajustes['formato'], self.ajustes['orientacion'])
            if i >= 0:
                self.predeterminadas.setCurrentIndex(i)
                self._indice_plantilla_activo = i
        self.predeterminadas.currentIndexChanged.connect(self.elegir_predeterminada)
        self.selector_plantillas = None
        guardada = copy.deepcopy(self.valores())
        if integrado:
            from .planos_plantillas import PlantillasHoja
            self.selector_plantillas = PlantillasHoja(self)
        from .sesion_plantilla import SesionPlantilla
        self.sesion_plantilla = SesionPlantilla(self)
        self.inicial = guardada
        self.actualizar()
        if integrado:
            self.preparar_textos()
        else:
            alto_panel = panel.sizeHint().height() + 2 * estilo.E3
            alto_pref = max(
                720,
                alto_panel + self.cabecera.sizeHint().height() + self.pie.sizeHint().height() + 64,
            )
            self._preferido = QSize(1160, alto_pref)
            self.ajustar_tamano(self._preferido)

    def _crear_subpestanas_inspector(self, scroll_formato: QScrollArea) -> None:
        cont = QWidget(self)
        cont.setObjectName("panelHojaTabsPlanos")
        raiz = QVBoxLayout(cont)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)

        barra = QFrame(cont)
        barra.setObjectName("barraTabsHojaPlanos")
        barra.setStyleSheet(
            f"QFrame#barraTabsHojaPlanos {{ background:{estilo.SUPERFICIE_2};"
            f" border-bottom:1px solid {estilo.BORDE}; }}"
            f"QPushButton#tabFormatoPlanos, QPushButton#tabCajetinPlanos {{"
            f" background:transparent; border:1px solid transparent; border-radius:{estilo.R_CONTROL}px;"
            f" color:{estilo.TINTA_2}; font-weight:600; padding:0 10px;"
            f" min-height:{estilo.ALTO_CONTROL_COMPACTO - 2}px; }}"
            f"QPushButton#tabFormatoPlanos:hover, QPushButton#tabCajetinPlanos:hover {{"
            f" background:{estilo.HOVER}; color:{estilo.TINTA}; }}"
            f"QPushButton#tabFormatoPlanos:checked, QPushButton#tabCajetinPlanos:checked {{"
            f" background:{estilo.SUPERFICIE}; color:{estilo.ACENTO_OSCURO};"
            f" border-color:{estilo.ACENTO_BORDE}; }}"
        )
        bl = QHBoxLayout(barra)
        bl.setContentsMargins(estilo.E2, estilo.E2, estilo.E2, estilo.E2)
        bl.setSpacing(estilo.E1)

        self.b_tab_formato = QPushButton("Formato", barra)
        self.b_tab_formato.setObjectName("tabFormatoPlanos")
        self.b_tab_formato.setCheckable(True)
        self.b_tab_formato.setChecked(True)
        self.b_tab_formato.setToolTip("Formato, orientación y plantilla de la hoja")
        self.b_tab_cajetin = QPushButton("Cajetín", barra)
        self.b_tab_cajetin.setObjectName("tabCajetinPlanos")
        self.b_tab_cajetin.setCheckable(True)
        self.b_tab_cajetin.setToolTip("Datos del cajetín compartidos en el proyecto")
        grupo = QButtonGroup(self)
        grupo.setExclusive(True)
        grupo.addButton(self.b_tab_formato, 0)
        grupo.addButton(self.b_tab_cajetin, 1)
        bl.addWidget(self.b_tab_formato, 1)
        bl.addWidget(self.b_tab_cajetin, 1)
        raiz.addWidget(barra)

        self.paginas_hoja = QStackedWidget(cont)
        self.paginas_hoja.addWidget(scroll_formato)

        scroll_caj = QScrollArea(cont)
        scroll_caj.setObjectName("scrollPropiedadesPlanos")
        scroll_caj.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        scroll_caj.setWidgetResizable(True)
        scroll_caj.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_caj.setMinimumHeight(0)
        panel_caj = QWidget()
        panel_caj.setObjectName("panelHojaPlanos")
        panel_caj.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        caja_caj = QVBoxLayout(panel_caj)
        caja_caj.setContentsMargins(0, 0, 0, 0)
        caja_caj.setSpacing(0)
        form_caj = QFormLayout()
        form_caj.setContentsMargins(estilo.E3, estilo.E3, estilo.E3, estilo.E3)
        form_caj.setHorizontalSpacing(estilo.E3)
        form_caj.setVerticalSpacing(estilo.E2)
        form_caj.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        nota = QLabel("Estos datos se guardan para todas las hojas del proyecto.")
        nota.setWordWrap(True)
        nota.setStyleSheet(f"color:{estilo.TINTA_2}; font-size:{estilo.T_PEQUENA}px;")
        form_caj.addRow(nota)
        for k in CAMPOS_CAJETIN_UI:
            form_caj.addRow(ROTULOS[k], self.campos[k])
        for k in CAMPOS:
            if k not in CAMPOS_CAJETIN_UI:
                self.campos[k].setParent(self)
                self.campos[k].hide()
        caja_caj.addLayout(form_caj)
        caja_caj.addStretch(1)
        scroll_caj.setWidget(panel_caj)
        self.form_cajetin = form_caj
        self.paginas_hoja.addWidget(scroll_caj)
        raiz.addWidget(self.paginas_hoja, 1)
        self.panel_hoja_tabs = cont
        grupo.idClicked.connect(self.paginas_hoja.setCurrentIndex)

    def _al_cambiar_escala_cajetin(self) -> None:
        dato = self.escala_cajetin.currentData()
        texto = "" if dato is None else str(dato)
        if self.campos["escala"].text() != texto:
            self.campos["escala"].setText(texto)

    def _sincronizar_escala_cajetin(self, texto: str = "") -> None:
        valor = texto.strip()
        self.escala_cajetin.blockSignals(True)
        idx = self.escala_cajetin.findData(valor)
        if idx < 0 and valor:
            self.escala_cajetin.addItem(valor, valor)
            idx = self.escala_cajetin.findData(valor)
        self.escala_cajetin.setCurrentIndex(max(0, idx))
        self.escala_cajetin.blockSignals(False)

    def _actualizar_margen_info(self) -> None:
        p = self.plantilla
        if p is None or p.get("source") == "Hoja sin plantilla":
            self.margen_info.setText("Sin marco de plantilla (margen 10 mm)")
            return
        if p.get("source") == "GrafConnect":
            m = float(p.get("margin_mm", self.margen.value()))
            self.margen_info.setText(f"Izq. {m + 10:g} mm (encuadernación) · Resto {m:g} mm")
            return
        marco = p.get("inner_frame")
        medida = p.get("size")
        if marco and len(marco) == 4 and medida and len(medida) == 2:
            w, h = float(medida[0]), float(medida[1])
            ix, iy, iw, ih = map(float, marco)
            izq = max(0.0, ix)
            arr = max(0.0, iy)
            der = max(0.0, w - ix - iw)
            aba = max(0.0, h - iy - ih)
            self.margen_info.setText(f"Izq. {izq:g} · Sup. {arr:g} · Der. {der:g} · Inf. {aba:g} mm")
            return
        self.margen_info.setText(f"Definidos por la plantilla ({p.get('source', 'Personalizada')})")

    def ajustar_tamano(self, preferido=None):
        objetivo = self._preferido if preferido is None else preferido
        padre = self.parentWidget()
        madre = padre.window() if padre is not None else None
        if objetivo is not None and madre is not None and madre.isVisible() and madre.width() >= 452:
            w_p = objetivo.width() if isinstance(objetivo, QSize) else int(objetivo[0])
            h_p = objetivo.height() if isinstance(objetivo, QSize) else int(objetivo[1])
            objetivo = QSize(min(w_p, madre.width() - 32), min(h_p, madre.height() - 32))
        return super().ajustar_tamano(objetivo)

    def showEvent(self, evento):  # noqa: N802
        if self.integrado:
            QDialog.showEvent(self, evento)
            return
        super().showEvent(evento)

    def _formato_actual(self) -> str:
        return 'Personalizado' if self._es_personalizado else self.formato.currentText()

    def _aplicar_formato_ui(self, formato: str, orientacion: str, medida=None) -> None:
        self._es_personalizado = formato == 'Personalizado' or formato not in FORMATOS
        self.formato.blockSignals(True)
        self.orientacion.blockSignals(True)
        if self._es_personalizado:
            if medida and len(medida) == 2:
                texto = f"Personalizado · {float(medida[0]):g} × {float(medida[1]):g} mm"
            else:
                texto = "Personalizado"
            self.formato_personalizado.setText(texto)
            self.formato.hide()
            self.formato_personalizado.show()
        else:
            self.formato.setCurrentText(formato)
            self.formato_personalizado.hide()
            self.formato.show()
        idx_o = self.orientacion.findData(orientacion)
        if idx_o >= 0:
            self.orientacion.setCurrentIndex(idx_o)
        self.formato.blockSignals(False)
        self.orientacion.blockSignals(False)

    def valores(self):
        return ajustes_lamina({
            'formato': self._formato_actual(),
            'orientacion': self.orientacion.currentData(),
            'margen_mm': self.margen.value(),
            'modo': self.modo.currentData(),
            'escala': self.escala.value(),
            'unidad_mm': self.unidad.currentData(),
            'con_estado': self.con_estado.isChecked(),
            'mostrar_dependencias': self.mostrar_dependencias.isChecked(),
            'mostrar_comentarios': self.mostrar_comentarios.isChecked(),
            'dependencias_excepciones': {
                k: v for k, v in self.dependencias_excepciones.items() if v in ('mostrar', 'ocultar')
            },
            'plantilla': self.plantilla,
            'offset_mm': self.offset,
            'campos': {k: w.text() for k, w in self.campos.items()},
        })

    def _actualizar_biblioteca_independiente(self):
        tecnica = self.plantilla is None or self.plantilla.get('source') == 'GrafConnect'
        formato = self._formato_actual()
        if tecnica:
            f, o, m = formato, self.orientacion.currentData(), self.margen.value()
            w, h = FORMATOS.get(f, (0, 0))
            w, h = (h, w) if o == 'horizontal' else (w, h)
            if (self.plantilla is None or self.plantilla['size'] != [w, h]
                    or abs(float(self.plantilla.get('margin_mm', 10)) - m) > .001):
                self.cargar_tecnica(f, o, m)
        for campo in (self.formato, self.orientacion):
            campo.setEnabled(tecnica and not self._es_personalizado)
        self.predeterminadas.blockSignals(True)
        if tecnica:
            indice = self.indice_predeterminada(formato, self.orientacion.currentData())
            self.predeterminadas.setCurrentIndex(max(0, indice))
        else:
            self.predeterminadas.setItemText(0, self.plantilla.get('source', 'Personalizada') + ' — proyecto')
            self.predeterminadas.setCurrentIndex(0)
        self._indice_plantilla_activo = self.predeterminadas.currentIndex()
        self.predeterminadas.blockSignals(False)

    def actualizar(self, *args):
        if self.integrado:
            self.selector_plantillas.preparar()
        else:
            self._actualizar_biblioteca_independiente()
        self._actualizar_margen_info()
        self.a_editar_plantilla.setEnabled(self.plantilla is not None)
        self.a_quitar_plantilla.setEnabled(self.plantilla is not None)
        fijo = self.modo.currentData() == 'escala'
        self.escala.setEnabled(fijo)
        self.unidad.setEnabled(fijo)
        try:
            clase = DocumentoHoja if '_graficos' in self.modelo else DocumentoLaminas
            dep_efectiva = self.mostrar_dependencias.isChecked()
            self.documento = clase(self.modelo, self.estado, self.valores(), dep_efectiva)
            self._fijar_error(self.aviso_biblioteca)
        except (ValueError, OverflowError) as exc:
            self.documento = None
            self._fijar_error(str(exc))
        self.b_exportar.setEnabled(self.documento is not None)
        self.b_imprimir.setEnabled(self.documento is not None)
        if self.editor_textos and self.documento:
            self.editor_textos.campos.update(self.documento.campos(0))
            self.editor_textos.refrescar_campos()
        self.guardar_ajustes.setEnabled(self.documento is not None)
        self.b_centrar.setEnabled(self.documento is None or self.documento.total == 1)
        self.ir(self.indice)
        if self.integrado and self.selector_plantillas.cambio and self.editor_textos is not None:
            self.preparar_textos()
        self.modificado.emit()

    def _fijar_error(self, texto: str = '') -> None:
        self._texto_error = texto
        self._refrescar_aviso()

    def aviso_desborde(self, texto):
        if self._aviso_desborde != texto:
            self._aviso_desborde = texto
            self._refrescar_aviso()

    def _refrescar_aviso(self):
        texto = self._texto_error or self._aviso_desborde
        self.error.setText(texto)
        self.b_cortar_aviso.setVisible(bool(self._aviso_desborde and not self._texto_error))
        self._marco_error.setVisible(bool(texto))

    def ir(self,indice):
        d=self.documento;self.indice=max(0,min(indice,d.total-1)) if d else 0
        self.vista.documento=d;self.vista.indice=self.indice;self.vista.update()
        self.pagina.setText(f'Hoja {self.indice+1} de {d.total}' if d else 'Sin vista previa')
        self.anterior.setEnabled(bool(d and self.indice));self.siguiente.setEnabled(bool(d and self.indice+1<d.total))

    def aplicar(self,forzar=False):
        if self.documento is None or self.editando_plantilla:return
        cfg=self.valores()
        if forzar or cfg!=self.inicial:self.aplicar_callback(cfg);self.inicial=copy.deepcopy(cfg)

    def exportar(self):
        d = self.documento
        if d is None:
            return
        if isinstance(d, DocumentoHoja):
            try:
                d.comprobar_salida()
            except ValueError as exc:
                avisar(self, "Exportar plano", str(exc))
                return
        from .carpetas import asegurar_carpetas, directorios
        try:
            inicial = str(asegurar_carpetas()["laminas"] / "plano.pdf")
        except OSError:
            try:
                inicial = str(directorios()["laminas"] / "plano.pdf")
            except OSError:
                inicial = "plano.pdf"
        varias = self.integrado and self.documentos_proyecto is not None
        filtro_def = (
            "Documento PDF — todas las hojas (*.pdf);;Documento PDF — hoja actual (*.pdf);;Dibujo SVG (*.svg)"
            if varias else
            "Documento PDF (*.pdf);;Dibujo SVG (*.svg)"
        )
        nombre, filtro = QFileDialog.getSaveFileName(self, "Exportar plano", inicial, filtro_def)
        if not nombre:
            return
        ruta = Path(nombre)
        svg = "SVG" in filtro
        extension = ".svg" if svg else ".pdf"
        if ruta.suffix.lower() in (".pdf", ".svg"):
            ruta = ruta.with_suffix(extension)
        elif ruta.suffix.lower() != extension:
            ruta = ruta.with_name(ruta.name + extension)
        rutas = d.rutas_svg(ruta) if svg else [ruta]
        if any(p.exists() for p in rutas):
            aviso = "Se sobrescribirán archivos existentes. ¿Continuar?"
            pregunta = confirmar(self, "Exportar plano", aviso)
            if pregunta != QMessageBox.StandardButton.Yes:
                return
        self._ejecutar_exportacion(d, ruta, svg, varias and "hoja actual" not in filtro.lower())

    def _ejecutar_exportacion(self, d, ruta, svg, todas_pdf):
        try:
            if svg:
                d.exportar_svg(ruta)
                total = d.total
            elif todas_pdf:
                docs = self.documentos_proyecto()
                exportar_pdf_documentos(docs, ruta, self.ajustes["campos"]["titulo"])
                total = sum(doc.total for doc in docs)
            else:
                d.exportar_pdf(ruta)
                total = d.total
            self.aplicar()
            if total == 1:
                self._fijar_error(f"Exportada 1 hoja en {ruta.parent}")
            else:
                extra = " (un SVG por hoja)" if svg else ""
                self._fijar_error(f"Exportadas {total} hojas en {ruta.parent}{extra}")
        except (OSError, ValueError, RuntimeError) as exc:
            avisar(self, "Exportar plano", str(exc))

    def imprimir(self):
        if self.documento is None:
            return
        try:
            if self.documento.imprimir(self):
                self.aplicar()
        except (OSError, ValueError, RuntimeError) as exc:
            avisar(self, 'Imprimir plano', str(exc))

    def establecer_plantilla(self, plantilla):
        from .importar_plantillas import formato_iso
        from grafcet.plantillas_tecnicas import sin_rotulos_auxiliares
        self.plantilla = sin_rotulos_auxiliares(plantilla)
        self.offset = [0., 0.]
        if plantilla:
            nombre, orientacion = formato_iso(*plantilla['size'])
            medida = plantilla['size']
        else:
            actual = self._formato_actual()
            nombre = actual if actual in FORMATOS else 'A4'
            orientacion = self.orientacion.currentData()
            medida = None
        self._aplicar_formato_ui(nombre, orientacion, medida)
        self.actualizar()
        if self.integrado:
            self.preparar_textos()
            self.actualizar_campos()

    def importar_plantilla(self):
        from .importar_plantillas import importar, paginas_pdf
        from .plantillas import EditorPlantilla
        from .carpetas import asegurar_carpetas, cargar_plantilla, directorios
        try:
            inicial = str(asegurar_carpetas()['plantillas'])
        except OSError:
            try:
                inicial = str(directorios()['plantillas'])
            except OSError:
                inicial = ''
        nombre, _ = QFileDialog.getOpenFileName(
            self,
            'Importar plantilla de plano',
            inicial,
            'Plantillas (*.dxf *.DXF *.pdf *.svg *.json);;Plantilla GRAFCET Connect (*.json);;'
            'DXF (*.dxf *.DXF);;PDF (*.pdf);;SVG (*.svg);;Todos los archivos (*)',
        )
        if not nombre:
            return
        try:
            pagina = 0
            if Path(nombre).suffix.lower() == '.pdf':
                total = paginas_pdf(nombre)
                if total > 1:
                    pagina, ok = pedir_entero(self, 'Página de la plantilla', 'Página que se importa', 1, 1, total)
                    if not ok:
                        return
                    pagina -= 1
            plantilla = (
                cargar_plantilla(nombre)
                if Path(nombre).suffix.lower() == '.json'
                else importar(nombre, pagina, campos=not self.integrado)
            )
            if Path(nombre).suffix.lower() == '.json':
                plantilla['source'] = 'Personalizada'
            if plantilla.get('warnings'):
                avisar(self, 'Importar plantilla', '\n'.join(plantilla['warnings']), nivel='info')
            if self.integrado:
                self.establecer_plantilla(plantilla)
            else:
                editor = EditorPlantilla(
                    plantilla,
                    self.documento.campos(self.indice) if self.documento else {},
                    self,
                )
                try:
                    if editor.exec() == QDialog.DialogCode.Accepted:
                        self.establecer_plantilla(editor.plantilla)
                finally:
                    editor.deleteLater()
        except (ValueError, OSError, RuntimeError, ImportError) as exc:
            avisar(self, 'Importar plantilla', str(exc))

    def preparar_textos(self):
        from .plantillas import EditorPlantilla
        self.vista.limpiar_grupo()
        if self.editor_textos:
            viejo = self.editor_textos
            self.propiedades.removeWidget(viejo.panel_propiedades)
            viejo.panel_propiedades.deleteLater()
            viejo.deleteLater()
        campos = self.documento.campos(0) if self.documento else {k: w.text() for k, w in self.campos.items()}
        t = EditorPlantilla(self.plantilla, campos, self, solo_texto=True)
        t.hide()
        t.vista.hide()
        scroll = t._panel_scroll
        t._raiz_contenido.removeWidget(scroll)
        t.panel_propiedades = scroll
        scroll.setFixedWidth(self.propiedades.width() - 4)
        self.propiedades.addWidget(scroll)
        self.editor_textos = t
        self.vista.textos = t
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        form_texto = t.form_campos
        form_texto.setRowWrapPolicy(QFormLayout.RowWrapPolicy.DontWrapRows)
        for fila in (t.lista, t._fila_botones, t.enlace, t.sugerencia):
            form_texto.setRowVisible(fila, False)
        t.fuente.setMinimumContentsLength(8)
        t.fuente.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        t.fuente.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        t.nuevo.clicked.disconnect()
        t.nuevo.clicked.connect(self.anadir_texto)
        t.modificado.connect(self.textos_cambiados)
        t.seleccionado.connect(self._al_seleccionar_texto)
        t.seleccionado.connect(self.seleccion_texto_cambiada.emit)
        t.elegir(-1)
        self.propiedades.setCurrentIndex(0)
        self.vista.zona = self.editando_plantilla
        t.controles.mostrar_zona(self.editando_plantilla)
        self.actualizar_campos()

    def _al_seleccionar_texto(self):
        t = self.editor_textos
        if t is None:
            return
        if t.actual or self.editando_plantilla:
            self.propiedades.setCurrentWidget(t.panel_propiedades)
        else:
            self.propiedades.setCurrentIndex(0)

    def deseleccionar(self):
        """Quita la selección activa en el lienzo y vuelve a las propiedades de la hoja."""
        if self.vista.nuevo_texto:
            self.vista.nuevo_texto = False
            self.vista.unsetCursor()
            self._fijar_error(self.aviso_biblioteca)
        if self.editor_textos and self.editor_textos.actual is not None:
            self.editor_textos.elegir(-1)
        self.vista.seleccionado = False
        self.vista.limpiar_grupo()
        if self.integrado and not self.editando_plantilla:
            self.propiedades.setCurrentIndex(0)
        self.vista.setFocus()
        self.vista.update()

    def actualizar_campos(self):
        if not self.integrado:
            return
        for k, w in self.campos.items():
            visible = k in CAMPOS_CAJETIN_UI
            w.setVisible(visible)
            if self.form_cajetin is not None:
                label = self.form_cajetin.labelForField(w)
                if label is not None:
                    label.setVisible(visible)

    def textos_cambiados(self):
        self.plantilla = copy.deepcopy(self.editor_textos.plantilla)
        self.actualizar()
        self.aplicar()
        self._al_seleccionar_texto()

    def anadir_texto(self):
        self.vista.nuevo_texto = True
        self.vista.setCursor(Qt.CursorShape.CrossCursor)
        self._fijar_error('Pulsa en la hoja para colocar el texto.')
        self.vista.setFocus()

    def editar_plantilla(self):
        if self.integrado:
            self.sesion_plantilla.comenzar()
            return
        if self.plantilla is None:return
        from .plantillas import EditorPlantilla
        editor=EditorPlantilla(self.plantilla,self.documento.campos(self.indice) if self.documento else {},self)
        try:
            if editor.exec()==QDialog.DialogCode.Accepted:self.establecer_plantilla(editor.plantilla)
        finally:editor.deleteLater()

    def quitar_plantilla(self):
        w,h=self.plantilla['size'];self.establecer_plantilla({'version':1,'size':[w,h],'source':'Hoja sin plantilla','primitives':[]})

    def cargar_tecnica(self,f,o,m):
        from .carpetas import predeterminada
        try:
            from grafcet.plantillas_tecnicas import sin_rotulos_auxiliares
            self.plantilla=sin_rotulos_auxiliares(predeterminada(f,o,m));self.aviso_biblioteca=''
            self.plantilla['primitives']=[t for t in self.plantilla['primitives'] if not(t.get('omit_empty') and t.get('field') in ('proyecto','revision','hoja','libre'))]
        except (OSError,ValueError) as exc:
            from grafcet.plantillas_tecnicas import plantilla_tecnica
            w,h=FORMATOS.get(f,FORMATOS['A4']);w,h=(h,w) if o=='horizontal' else (w,h)
            try:self.plantilla=plantilla_tecnica(w,h,m)
            except ValueError:self.plantilla=None
            self.aviso_biblioteca=str(exc)+' · No se ha sobrescrito ningún archivo.'

    def indice_predeterminada(self,formato,orientacion):
        for i in range(self.predeterminadas.count()):
            v=self.predeterminadas.itemData(i)
            if isinstance(v,(list,tuple)) and list(v)==[formato,orientacion]:return i
        return -1

    def elegir_predeterminada(self, indice):
        datos = self.predeterminadas.itemData(indice)
        if isinstance(datos, tuple) and len(datos) == 2 and datos[0] == "__accion__":
            self.predeterminadas.blockSignals(True)
            prev = max(0, min(self._indice_plantilla_activo, self.predeterminadas.count() - 1))
            self.predeterminadas.setCurrentIndex(prev)
            self.predeterminadas.blockSignals(False)
            acciones = {
                "importar": self.a_importar,
                "editar": self.a_editar_plantilla,
                "estandar": self.a_estandar,
                "quitar": self.a_quitar_plantilla,
            }
            accion = acciones.get(datos[1])
            if accion is not None and accion.isEnabled():
                accion.trigger()
            return
        if datos is None:
            return
        self._indice_plantilla_activo = indice
        try:
            if isinstance(datos, (list, tuple)):
                f, o = datos
                self.cargar_tecnica(f, o, 10.)
                if self.plantilla is None:
                    raise ValueError(self.aviso_biblioteca)
                p = self.plantilla
                self.margen.blockSignals(True)
                self.margen.setValue(10.)
                self.margen.blockSignals(False)
                self.establecer_plantilla(p)
            else:
                from .carpetas import cargar_plantilla
                p = cargar_plantilla(datos)
                p['source'] = 'Personalizada'
                self.establecer_plantilla(p)
        except (OSError, ValueError) as exc:
            avisar(self, 'Plantillas', str(exc))

    def colocar(self,offset):self.offset=offset;self.actualizar()

    def centrar(self):
        d=self.documento
        if d is None:
            self.colocar([0.,0.]);d=self.documento
        if d is None or d.total!=1:return
        if hasattr(d,'capas'):
            if not d.capas:return
            d=d.capas[max(0,self.vista.capa)]
        r=d.destino(0);delta=d.contenido.center()-r.center()
        self.colocar([self.offset[0]+delta.x(),self.offset[1]+delta.y()])

    def guardar_en_biblioteca(self):
        from .carpetas import asegurar_carpetas, guardar_plantilla
        try:
            inicial = asegurar_carpetas()['plantillas'] / 'plantilla_personalizada.json'
            nombre, _ = QFileDialog.getSaveFileName(
                self,
                'Guardar plantilla en biblioteca',
                str(inicial),
                'Plantilla GRAFCET Connect (*.json)',
                options=QFileDialog.Option.DontConfirmOverwrite,
            )
            if not nombre:
                return
            destino = Path(nombre)
            if destino.suffix.lower() != '.json':
                destino = destino.with_name(destino.name + '.json')
            if (destino.exists()
                    and confirmar(self, 'Plantilla', 'El archivo ya existe. ¿Sobrescribirlo?')
                    != QMessageBox.StandardButton.Yes):
                return
            guardar_plantilla(destino, self.plantilla or self.documento.plantilla.p)
        except (OSError, ValueError) as exc:
            avisar(self, 'Guardar plantilla', str(exc))

    def restaurar_predeterminada(self):
        from .carpetas import asegurar_carpetas, guardar_plantilla
        from grafcet.plantillas_tecnicas import PREDETERMINADAS, plantilla_tecnica
        nombre = self._formato_actual() + '_' + self.orientacion.currentData()
        if nombre not in PREDETERMINADAS:
            avisar(
                self,
                'Plantillas',
                'Elige A4 vertical, A3 horizontal o A3 vertical para restaurar su archivo predeterminado',
                nivel='info',
            )
            return
        try:
            rutas = asegurar_carpetas()
            destino = rutas['plantillas'] / nombre / 'plantilla.json'
            if (confirmar(
                self,
                'Restaurar plantilla',
                f'Se sustituirá {destino}. ¿Restaurar la plantilla original?',
            ) != QMessageBox.StandardButton.Yes):
                return
            p = plantilla_tecnica(*PREDETERMINADAS[nombre])
            guardar_plantilla(destino, p)
            self.establecer_plantilla(p)
        except (OSError, ValueError) as exc:
            avisar(self, 'Restaurar plantilla', str(exc))

    def keyPressEvent(self, event):
        if self.integrado:
            if event.key() == Qt.Key.Key_Escape and not self.editando_plantilla:
                self.deseleccionar()
                event.accept()
                return
            QWidget.keyPressEvent(self, event)
            return
        super().keyPressEvent(event)

    def closeEvent(self,event):
        self.aplicar();super().closeEvent(event)
