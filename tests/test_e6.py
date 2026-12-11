"""Lecturas tolerantes, separación visual y exclusión de Modbus y servidor web."""
from decimal import Decimal
from fractions import Fraction
import os
from pathlib import Path
from time import monotonic, sleep
import unittest
from unittest.mock import patch

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QMessageBox

from conexion import servidor_web_simulador as servidor
from conexion.adaptador import Adaptador
from conexion.adaptador_directo import AdaptadorDirecto
from conexion.configuracion import Configuracion, Senal
from conexion.http_directo import ClienteDirecto
from conexion.uniones import Union
from escritorio import compatibilidad_modbus, errores, estilo
from helpers import M, session
from servidor_directo_falso import ServidorDirecto, senal
from test_editor_cadenas import BaseQt


class EntradasE6(unittest.TestCase):
    def test_modbus_satura_despues_de_aplicar_signo_escala_y_redondeo(self):
        modelo = M().var("nivel", kind="int", domain={"min": "-3", "max": "2"}).step("E0", True)
        config = Configuracion(senales=[Senal("nivel", "input-register", 0, "INT16", "100")])
        adaptador = Adaptador(config, session(modelo.compile()))
        adaptador.aplicar({"nivel": 65536 - 351})
        self.assertEqual(adaptador.sesion.z.values["nivel"], -3)
        self.assertEqual(adaptador.redondeos["nivel"], (Fraction("-3.51"), -4))
        self.assertIn("está fuera de -3–2; se usa -3", adaptador.avisos_entrada["nivel"])
        adaptador.aplicar({"nivel": 149})
        self.assertEqual(adaptador.sesion.z.values["nivel"], 1)
        self.assertFalse(adaptador.avisos_entrada)

    def test_directa_satura_frente_a_un_unico_limite_y_registra_exceso_sin_limite(self):
        modelo = M().var("nivel", kind="decimal", scale=2, domain={"max": "10"}).step("E0", True)
        config = Configuracion(modo="directo", uniones=[Union("nivel", "n", "Level meter", "Float", "input")])
        adaptador = AdaptadorDirecto(config, session(modelo.compile()))
        adaptador.aplicar({"nivel": Decimal("1E+100000000")})
        self.assertEqual(adaptador.sesion.z.values["nivel"], 10)
        self.assertIn("el máximo de 10; se usa 10", adaptador.avisos_entrada["nivel"])
        muestra, _, fallos = adaptador.procesar_entradas({"nivel": Decimal("-1E+100000000")})
        self.assertEqual(muestra["nivel"], 10)
        self.assertEqual(fallos[0].motivo, "fuera del rango del tipo")
        self.assertEqual(repr(fallos[0].valor), "Decimal('-1E+100000000')")


class VentanaE6(BaseQt):
    def setUp(self):
        super().setUp()
        # Otras pruebas aíslan el simulador real con esta variable; aquí se ejercita la comprobación de verdad.
        entorno = patch.dict(os.environ)
        entorno.start()
        self.addCleanup(entorno.stop)
        os.environ.pop("GRAFCONNECT_SIN_SIMULADOR_REAL", None)

    def abrir(self, modelo, config):
        w = self.w
        ruta = Path(self.tmp.name) / "modelo.json"
        w.fuente = {"tipo": "fichero", "ruta": ruta, "doc": modelo.doc, "layout": {}, "titulo": "Prueba E6",
                    "ayuda": "", "raiz": None}
        w._cargar()
        w.show()
        w.mostrar_es()
        config.modelo = modelo.doc["id"]
        w.panel_es.cargar(modelo.doc, config)
        return w

    def tearDown(self):
        self.w.ciclo.parar()
        self.w.modbus.cerrar()
        super().tearDown()

    def esperar(self, condicion):
        limite = monotonic() + 4
        while not condicion():
            if monotonic() >= limite:
                panel = self.w.panel_es
                self.fail(f"{panel.estado._estado}: {panel.estado.text()}")
            self.app.processEvents()
            sleep(.005)

    def leer(self, comprobar):
        with self.w.candado:
            return comprobar(self.w.modbus)

    def test_directa_mantiene_el_valor_en_pausa_y_play_y_registra_cada_tipo_una_vez(self):
        modelo = (M().var("nivel", kind="decimal", scale=2, init="3.5", domain={"min": "0", "max": "10"})
                  .var("marcha").var("motor", "output").step("E0", True).cont("E0", "motor", "marcha"))
        nivel = senal("n", "Level meter", "Float", valor="NaN")
        marcha = senal("m", "Start")
        http = ServidorDirecto([nivel, marcha, senal("q", "Motor", papel="Output")])
        self.addCleanup(http.cerrar)
        nivel, marcha, _ = http.senales
        config = Configuracion(host="127.0.0.1", puerto=http.puerto, modo="directo", uniones=[
            Union("nivel", "n", "Level meter", "Float", "input"), Union("marcha", "m", "Start", "Bit", "input"),
            Union("motor", "q", "Motor", "Bit", "output")])
        w = self.abrir(modelo, config)
        panel = w.panel_es
        ruta = Path(self.tmp.name) / errores.NOMBRE_REGISTRO

        def ruta_sin_candado():
            self.assertFalse(w.candado.cogido_por_este_hilo())
            return ruta

        with patch.object(errores, "ruta_registro", side_effect=ruta_sin_candado):
            panel.b_conectar.click()
            self.esperar(lambda: '"NaN" (texto); se mantiene 3,5' in panel.estado.text())
            self.assertEqual(panel.estado._estado, "conectado")
            self.assertIn(estilo.AVISO, panel.estado.styleSheet())
            self.assertNotIn(estilo.ERROR, panel.estado.styleSheet())
            self.assertFalse(panel.fila_estado.isHidden())
            self.assertEqual(self.leer(lambda c: c.muestra["nivel"]), Fraction("3.5"))
            nivel["value"] = 6.24
            self.esperar(lambda: not panel.avisos_entrada)
            nivel["value"] = "otra cadena"
            self.esperar(lambda: "se mantiene 6,24" in panel.estado.text())
            w.a_ejecutar.setChecked(True)
            w.mostrar_es()
            self.esperar(lambda: self.leer(lambda c: c.en_marcha and self.valor_motor(c) == Fraction("6.24")))
            self.comprobar_lecturas_malas(panel, nivel, marcha)
            nivel["value"] = 12.3
            self.esperar(lambda: "12,3 está fuera de 0–10; se usa 10" in panel.estado.text())
            self.assertEqual(self.leer(self.valor_motor), 10)
            self.assertEqual(panel.directa.dibujo.terminales["n"].valor.text(), "10,00")  # variable decimal: siempre 2 decimales (10-dic)
            nivel["value"] = 7.1
            self.esperar(lambda: not panel.avisos_entrada)
            self.assertEqual(self.leer(self.valor_motor), Fraction("7.1"))
            self.assertTrue(panel.directa.dibujo.terminales["n"].marca.isHidden())
            self.assertNotIn(estilo.AVISO, panel.estado.styleSheet())
        self.comprobar_registro(ruta)

    @staticmethod
    def valor_motor(coordinador):
        return coordinador.adaptador.sesion.z.values["nivel"]

    def comprobar_lecturas_malas(self, panel, nivel, marcha):
        malos = (("otra cadena", "texto"), (None, "nulo"), (float("nan"), "NaN"),
                 (float("inf"), "infinito"), (True, "booleano"))
        for valor, motivo in malos:
            nivel["value"] = valor
            self.esperar(lambda: f"({motivo}); se mantiene 6,24" in panel.estado.text())
            self.assertEqual(self.leer(self.valor_motor), Fraction("6.24"))
            self.assertTrue(self.leer(lambda c: c.en_marcha))
            terminal = panel.directa.dibujo.terminales["n"]
            self.assertIn(estilo.AVISO, terminal.marca.styleSheet())
            self.assertIn("se mantiene 6,24", terminal.marca.toolTip())
            self.assertEqual(terminal.valor.text(), "6,24")
        marcha["value"] = True
        self.esperar(lambda: self.leer(lambda c: c.escritos.get("motor") is True))
        marcha["value"] = "false"
        self.esperar(lambda: 'Start: ha llegado "false" (texto); se mantiene 1' in panel.estado.text())
        self.assertTrue(self.leer(lambda c: c.escritos["motor"]))
        marcha["value"] = False
        self.esperar(lambda: self.leer(lambda c: c.escritos.get("motor") is False))

    def comprobar_registro(self, ruta):
        texto = ruta.read_text(encoding="utf-8")
        self.assertEqual(texto.count("Lectura directa inválida"), 6)
        self.assertEqual(texto.count("'Level meter' (id='n'): tipo Python str"), 1)
        for detalle in ("str, texto, valor='NaN'", "NoneType, nulo, valor=None", "float, NaN, valor=nan",
                        "float, infinito, valor=inf", "bool, booleano, valor=True",
                        "'Start' (id='m'): tipo Python str, texto, valor='false'"):
            self.assertIn(detalle, texto)

    def test_separadores_en_el_primer_numerico_de_cada_lado_solo_con_ambos_grupos(self):
        modelo = M().step("E0", True)
        w = self.abrir(modelo, Configuracion(modo="directo"))
        directa = w.panel_es.directa
        directa.catalogo = [senal("i2", "I2", "Float"), senal("i1", "I1"),
                            senal("i3", "I3"), senal("i4", "I4", "Int"),
                            senal("q2", "Q2", "Int", "Output"), senal("q1", "Q1", papel="Output")]
        directa.dibujar()
        self.app.processEvents()
        filas = directa.dibujo.terminales
        self.assertEqual({k for k, t in filas.items() if t.separar_grupo}, {"i2", "q2"})
        self.assertEqual(filas["i2"].y(), filas["q2"].y())
        self.assertEqual(filas["i2"].y(), filas["i3"].geometry().bottom() + 1)
        for clave in ("i2", "q2"):
            fila = filas[clave]
            imagen = fila.grab().toImage()
            self.assertEqual(imagen.pixelColor(fila.interior.geometry().center().x(), 0), QColor(estilo.BORDE_SUAVE))
        directa.catalogo = [s for s in directa.catalogo if s["id"] in ("i1", "q2")]
        directa.dibujar()
        self.assertFalse(any(t.separar_grupo for t in directa.dibujo.terminales.values()))

    def abrir_modbus(self):
        return self.abrir(M().step("E0", True), Configuracion())

    def auto_cfg(self, datos):
        carpeta = Path(self.tmp.name) / "planta"
        (carpeta / "My Scenes").mkdir(parents=True)
        cfg = carpeta / "auto.cfg"
        cfg.write_bytes(datos)
        return cfg

    def test_modbus_si_desactiva_auto_cfg_y_no_conecta(self):
        w = self.abrir_modbus()
        texto = "# café\r\napp.web_server = True  # ajuste\notro = 2\r\n"
        cfg = self.auto_cfg(texto.encode("utf-16"))
        with (patch.object(servidor, "documentos_usuario", return_value=cfg.parent.parent),
              patch.object(compatibilidad_modbus, "confirmar",
                           return_value=QMessageBox.StandardButton.Yes) as confirmar,
              patch.object(compatibilidad_modbus, "avisar") as avisar,
              patch.object(w.modbus, "iniciar") as iniciar):
            w.panel_es.b_conectar.click()
            self.assertIn("sus señales se pisan", confirmar.call_args.args[2])
            self.assertIn("Reinicia el simulador de fábricas y vuelve a pulsar Conectar", avisar.call_args.args[2])
            iniciar.assert_not_called()
        self.assertEqual(cfg.read_bytes(), texto.replace("True", "False").encode("utf-16"))
        self.assertFalse(w.ciclo.vivo)

    def test_modbus_no_cambia_el_selector_a_directa_y_no_conecta(self):
        w = self.abrir_modbus()
        cfg = self.auto_cfg(b"app.web_server = True\r\n")
        with (patch.object(servidor, "documentos_usuario", return_value=cfg.parent.parent),
              patch.object(compatibilidad_modbus, "confirmar", return_value=QMessageBox.StandardButton.No),
              patch.object(w.modbus, "iniciar") as iniciar):
            w.panel_es.b_conectar.click()
            iniciar.assert_not_called()
        self.assertEqual(w.panel_es.directa.selector.currentData(), "directo")
        self.assertEqual(w.panel_es.config.modo, "directo")
        self.assertEqual(cfg.read_bytes(), b"app.web_server = True\r\n")

    def test_modbus_detecta_la_api_sin_auto_cfg_y_explicita_la_consola(self):
        w = self.abrir_modbus()
        (Path(self.tmp.name) / "planta" / "My Scenes").mkdir(parents=True)
        http = ServidorDirecto([senal("entrada", "Start")])
        self.addCleanup(http.cerrar)

        def cliente_local(**kw):
            self.assertFalse(w.candado.cogido_por_este_hilo())
            self.assertLessEqual(kw["timeout"], .5)
            return ClienteDirecto(puerto=http.puerto, **kw)

        with (patch.object(servidor, "documentos_usuario", return_value=Path(self.tmp.name)),
              patch.object(servidor, "ClienteDirecto", side_effect=cliente_local),
              patch.object(compatibilidad_modbus, "confirmar", return_value=QMessageBox.StandardButton.Yes),
              patch.object(compatibilidad_modbus, "avisar") as avisar,
              patch.object(w.modbus, "iniciar") as iniciar):
            w.panel_es.b_conectar.click()
            iniciar.assert_not_called()
        self.assertIn(("GET", "/api/tags", None), http.peticiones)
        self.assertIn("No se encontró auto.cfg", avisar.call_args.args[2])
        self.assertIn("(tecla \\), escribe app.web_server = False y reinícialo", avisar.call_args.args[2])
        self.assertFalse(list(Path(self.tmp.name).rglob("auto.cfg")))

    def test_desactivar_no_sobrescribe_auto_cfg_si_cambia_durante_la_operacion(self):
        cfg = self.auto_cfg(b"app.web_server = True\r\n")
        abrir = servidor.tempfile.NamedTemporaryFile

        def cambiar(*args, **kwargs):
            cfg.write_bytes(b"app.web_server = True\r\n# cambio externo\r\n")
            return abrir(*args, **kwargs)

        with patch.object(servidor.tempfile, "NamedTemporaryFile", side_effect=cambiar):
            resultado = servidor.desactivar(cfg.parent.parent)
        self.assertFalse(resultado.correcto)
        self.assertIn("cambió", resultado.motivo)
        self.assertTrue(cfg.read_bytes().endswith(b"# cambio externo\r\n"))
        self.assertFalse(list(cfg.parent.glob(".auto-*.tmp")))
