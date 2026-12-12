"""N-75: comentarios asociados al recuadro de una acción."""
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from grafcet.diagnostics import DiagnosticError, codes
from grafcet.editor import Editor, new_grafcet_document
from grafcet.view import Vista
from test_editor_cadenas import QT

if QT:
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QGraphicsScene, QGraphicsTextItem

    from escritorio.diagrama import dibujar, vista_con_comentarios
    from escritorio.hojas import dibujo_vinculado
    from escritorio.proyecto_archivo import abrir_grafnet, guardar_grafnet
    from escritorio.sello import CLAVE
    from grafcet.persistence import add_document, new_project
    from tools import hoja_contactos as hc


def modelo():
    ed = Editor(new_grafcet_document("nrm10"))
    sid = ed.add_step("g", "1", True, at=(0, 0))
    aids = [
        ed.add_continuous_action(sid, ed.add_variable(nombre, "output", {"kind": "bool"}))
        for nombre in ("Motor", "Luz")
    ]
    return ed, sid, aids


class ComentariosAccionNucleo(unittest.TestCase):
    def test_SNRM1001_edicion_y_borrado(self):
        """REQ-DAT-01, REQ-EDT-14: la nota se guarda en la presentación y se deshace."""
        ed, sid, (aid, _) = modelo()
        original = deepcopy(ed.model)
        revision = ed.revision
        ed.set_comment(aid, "  Arranca el motor  ")
        self.assertEqual(ed.comments(), {aid: "Arranca el motor"})
        nota, = ed.presentation["notes"]
        self.assertEqual((nota["kind"], nota["elementRef"], nota["text"]), ("comment", aid, "Arranca el motor"))
        ed.set_comment(aid, "Mover la pieza")
        self.assertEqual(ed.comments()[aid], "Mover la pieza")
        self.assertEqual((ed.model, ed.revision), (original, revision))
        ed.undo()
        self.assertEqual(ed.comments()[aid], "Arranca el motor")
        ed.set_comment(aid, " ")
        self.assertEqual(ed.comments(), {})
        ed.undo()
        with self.assertRaises(DiagnosticError) as error:
            ed.set_comment("accion-inexistente", "Texto")
        self.assertEqual(codes(error.exception.diagnostics), ["D-REF"])
        ed.delete([aid])
        self.assertEqual(ed.comments(), {})
        ed.undo()
        self.assertEqual(ed.comments()[aid], "Arranca el motor")
        ed.delete([sid])
        self.assertEqual(ed.comments(), {})


@unittest.skipUnless(QT, "PySide6 no está instalado")
class ComentariosAccionEscritorio(unittest.TestCase):
    def test_SNRM1002_guarda_y_abre_gcnet(self):
        """REQ-DAT-01: se recupera la nota de una acción al abrir un .gcnet."""
        ed, _, (aid, _) = modelo()
        ed.set_comment(aid, "Mueve la pieza")
        p = new_project("nrm10", "Comentarios de acciones")
        add_document(p, ed.model)
        ruta_presentacion = add_document(p, ed.presentation)
        with TemporaryDirectory() as temporal:
            destino = Path(temporal) / "proyecto.gcnet"
            guardado = guardar_grafnet(destino, p, CLAVE)
            guardado.cerrar()
            abierto = abrir_grafnet(destino, CLAVE)
            self.addCleanup(abierto.cerrar)
            doc, = abierto.proyecto.models()
            recargado = Editor(doc, abierto.proyecto.documents[ruta_presentacion])
            self.assertEqual(recargado.comments(), {aid: "Mueve la pieza"})

    def test_SNRM1003_geometria_y_cache(self):
        """REQ-EDT-14, REQ-SIM-03: conserva la altura de la caja y despeja otros comentarios."""
        hc.aplicacion()
        ed, sid, (aid, otro) = modelo()
        ed.set_comment(sid, "Nota de la etapa")
        ed.set_comment(aid, "Nota del motor")
        ed.set_comment(otro, "Nota de la luz")
        escena = QGraphicsScene()
        for disposicion in ("fila", "fila-separada", "matriz-2", "columna"):
            with self.subTest(disposicion=disposicion):
                ed.set_action_layout(sid, disposicion)
                vista = Vista(
                    "nrm10", "", "", lambda: (ed.model, {sid: (0, 0)}), {},
                    presentation=ed.presentation, action_layouts=ed.action_layouts(),
                )
                m = vista_con_comentarios(vista.model)
                self.assertEqual(vista_con_comentarios(vista.model), m)
                cajas = {c["id"]: QRectF(*c["rect"]) for c in dibujar(escena, m, vista.state())}
                textos = {
                    i.toPlainText(): i.sceneBoundingRect() for i in escena.items()
                    if isinstance(i, QGraphicsTextItem) and i.toPlainText().startswith("“")
                }
                r_motor = textos["“Nota del motor”"]
                r_luz = textos["“Nota de la luz”"]
                for ident, rect in ((aid, r_motor), (otro, r_luz)):
                    self.assertGreater(rect.left(), cajas[ident].right())
                    self.assertAlmostEqual(rect.center().y(), cajas[ident].center().y())
                    self.assertFalse(rect.intersects(textos["“Nota de la etapa”"]))
                self.assertFalse(r_motor.intersects(r_luz))
                notas = {**vista.model["actionComments"], aid: (sid, "Comentario largo " * 23)}
                cambiada = vista_con_comentarios({**vista.model, "actionComments": notas})
                self.assertGreater(cambiada["_reservas_comentarios"][aid].h, m["_reservas_comentarios"][aid].h)

    def test_SNRM1005_accion_enviada_sola_al_plano(self):
        """REQ-EDT-14: la acción vinculada sola al plano conserva su nota."""
        c = hc.Contexto(860, 680)
        self.addCleanup(c.cerrar)
        hc._flotante("continua")(c)
        aid = c.e.accion_activa()
        c.e.poner_comentario(aid, "Revisa la pieza")
        m = dibujo_vinculado(c.e, [aid])
        escena = QGraphicsScene()
        caja, = dibujar(escena, m, {})
        nota, = [
            item.sceneBoundingRect() for item in escena.items()
            if isinstance(item, QGraphicsTextItem) and item.toPlainText() == "“Revisa la pieza”"
        ]
        self.assertEqual(caja["id"], aid)
        rect = QRectF(*caja["rect"])
        self.assertGreater(nota.left(), rect.right())
        self.assertAlmostEqual(nota.center().y(), rect.center().y())

    def test_SNRM1004_propiedades_de_la_accion_seleccionada(self):
        """REQ-EDT-14: propiedades permite confirmar, cancelar o quitar la nota."""
        c = hc.Contexto(860, 680)
        self.addCleanup(c.cerrar)
        for tipo in ("continua", "condicionada"):
            with self.subTest(tipo=tipo):
                if tipo == "continua":
                    hc._flotante("continua")(c)
                else:
                    c.e.seleccionar([c.ids["etapas"][2]])
                    aid = next(a["id"] for a in c.e.ed.model["actions"] if c.e.datos_accion(a["id"])["tipo"] == tipo)
                    c.e.seleccionar([aid])
                    c.w._abrir_opciones()
                    hc._bombear()
                aid = c.e.accion_activa()
                campo = c.w.props.a_comentario
                self.assertTrue(campo.isVisible())
                campo.setFocus()
                QTest.keyClicks(campo, "Revisa la pieza")
                QTest.keyClick(campo, Qt.Key.Key_Return)
                self.assertEqual(c.e.comentario(aid), "Revisa la pieza")
                c.w._abrir_opciones()
                hc._bombear()
                campo.setFocus()
                campo.setText("Pendiente")
                QTest.keyClick(campo, Qt.Key.Key_Escape)
                self.assertEqual(c.e.comentario(aid), "Revisa la pieza")
                c.w._abrir_opciones()
                hc._bombear()
                campo.setFocus()
                campo.clear()
                c.w.flot.principal.b_aceptar.click()
                self.assertEqual(c.e.comentario(aid), "")
