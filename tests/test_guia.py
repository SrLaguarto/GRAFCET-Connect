"""Pruebas estructurales de la guía de uso (`web/guia/`) y del generador de capturas."""
from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
import tempfile
import unittest

RAIZ = Path(__file__).resolve().parents[1]
GUIA = RAIZ / "web" / "guia"

PAGINAS_CAPITULOS = (
    "cap1_pantalla.html",
    "cap2_cilindro.html",
    "cap3_temporizador.html",
    "cap4_contador.html",
    "cap5_jerarquias.html",
    "cap6_encapsulacion.html",
    "cap7_conectar.html",
)

TODAS_LAS_PAGINAS = ("index.html", *PAGINAS_CAPITULOS)


class _AnalizadorHtml(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.enlaces: list[tuple[str, str, str]] = []
        self.imagenes: list[tuple[str, str]] = []
        self.hojas_estilo: list[str] = []
        self._href_actual: str | None = None
        self._clase_actual = ""
        self._texto_actual: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        mapa = dict(attrs)
        if tag == "link" and mapa.get("rel") == "stylesheet" and mapa.get("href"):
            self.hojas_estilo.append(mapa["href"])
        elif tag == "img":
            self.imagenes.append((mapa.get("src") or "", mapa.get("alt") or ""))
        elif tag == "a" and mapa.get("href"):
            self._href_actual = mapa["href"]
            self._clase_actual = mapa.get("class") or ""
            self._texto_actual = []

    def handle_data(self, data: str) -> None:
        if self._href_actual is not None:
            self._texto_actual.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self._href_actual is not None:
            texto = "".join(self._texto_actual).strip()
            self.enlaces.append((self._href_actual, self._clase_actual, texto))
            self._href_actual = None
            self._clase_actual = ""
            self._texto_actual = []


def _parsear(ruta: Path) -> _AnalizadorHtml:
    parser = _AnalizadorHtml()
    parser.feed(ruta.read_text(encoding="utf-8"))
    return parser


def _resolver_relativo(base: Path, destino: str) -> Path:
    limpio = destino.split("#", 1)[0].split("?", 1)[0]
    return (base.parent / limpio).resolve()


class TestGuiaHtml(unittest.TestCase):
    def test_existen_todas_las_paginas(self) -> None:
        for nombre in TODAS_LAS_PAGINAS:
            ruta = GUIA / nombre
            self.assertTrue(ruta.is_file(), f"Falta la página {ruta}")

    def test_enlaces_imagenes_y_alt(self) -> None:
        for nombre in TODAS_LAS_PAGINAS:
            ruta = GUIA / nombre
            doc = _parsear(ruta)
            for css in doc.hojas_estilo:
                self.assertFalse(css.startswith(("http://", "https://", "/")), f"CSS no relativo en {nombre}: {css}")
                self.assertTrue(_resolver_relativo(ruta, css).is_file(), f"Falta CSS {css} en {nombre}")
            for href, _clase, _texto in doc.enlaces:
                if href.startswith("#"):
                    continue
                self.assertFalse(href.startswith(("http://", "https://", "/")), f"Enlace no relativo en {nombre}: {href}")
                destino = _resolver_relativo(ruta, href)
                self.assertTrue(destino.is_file(), f"Enlace roto en {nombre}: {href} -> {destino}")
            for src, alt in doc.imagenes:
                self.assertFalse(src.startswith(("http://", "https://", "/")), f"Imagen no relativa en {nombre}: {src}")
                self.assertTrue(alt.strip(), f"Falta texto alternativo en imagen {src} de {nombre}")
                destino = _resolver_relativo(ruta, src)
                self.assertTrue(destino.is_file(), f"Imagen no encontrada en {nombre}: {src} -> {destino}")

    def test_cadena_anterior_siguiente_completa(self) -> None:
        portada = _parsear(GUIA / "index.html")
        siguientes_portada = [h for h, clase, _ in portada.enlaces if "siguiente" in clase]
        self.assertEqual([Path(h).name for h in siguientes_portada], [PAGINAS_CAPITULOS[0]])

        for i, nombre in enumerate(PAGINAS_CAPITULOS):
            doc = _parsear(GUIA / nombre)
            anteriores = [
                Path(h).name for h, clase, texto in doc.enlaces
                if "boton-nav" in clase and "siguiente" not in clase and "Anterior" in texto
            ]
            siguientes = [
                Path(h).name for h, clase, _ in doc.enlaces
                if "boton-nav" in clase and "siguiente" in clase
            ]
            if i == 0:
                self.assertEqual(anteriores, ["index.html"], f"Anterior incorrecto en {nombre}")
            else:
                self.assertEqual(anteriores, [PAGINAS_CAPITULOS[i - 1]], f"Anterior incorrecto en {nombre}")
            if i < len(PAGINAS_CAPITULOS) - 1:
                self.assertEqual(siguientes, [PAGINAS_CAPITULOS[i + 1]], f"Siguiente incorrecto en {nombre}")
            else:
                self.assertEqual(siguientes, [], f"Último capítulo no debe tener Siguiente: {nombre}")

    def test_sin_en_preparacion_ni_pronto(self) -> None:
        for nombre in TODAS_LAS_PAGINAS:
            texto = (GUIA / nombre).read_text(encoding="utf-8")
            self.assertNotIn("En preparación", texto, f"Queda 'En preparación' en {nombre}")
            self.assertNotIn("Pronto", texto, f"Queda 'Pronto' en {nombre}")

    def test_sin_menus_inventados(self) -> None:
        for nombre in TODAS_LAS_PAGINAS:
            texto = (GUIA / nombre).read_text(encoding="utf-8")
            self.assertNotIn("Archivo ›", texto, f"Menú inventado 'Archivo ›' en {nombre}")
            self.assertNotIn("› Ejemplos ›", texto, f"Submenú inventado '› Ejemplos ›' en {nombre}")

    def test_pdf_existe_y_enlazado(self) -> None:
        pdf = GUIA / "guia-grafcet-connect.pdf"
        self.assertTrue(pdf.is_file(), "Falta guia-grafcet-connect.pdf")
        self.assertGreater(pdf.stat().st_size, 10_000, "El PDF parece vacío")
        for nombre in TODAS_LAS_PAGINAS:
            doc = _parsear(GUIA / nombre)
            enlaces_pdf = [h for h, _c, _t in doc.enlaces if h.endswith("guia-grafcet-connect.pdf")]
            self.assertTrue(enlaces_pdf, f"Falta enlace al PDF en {nombre}")

    def test_gifs_tamano_acotado(self) -> None:
        gifs = list((GUIA / "img").glob("*.gif"))
        self.assertGreaterEqual(len(gifs), 4, "Debe haber al menos 4 GIFs en la guía")
        self.assertLessEqual(len(gifs), 8, "Debe haber como máximo 8 GIFs en la guía")
        for gif in gifs:
            self.assertLessEqual(gif.stat().st_size, 1_500_000, f"GIF demasiado pesado: {gif.name}")

    def test_web_y_sitemap_enlazados(self) -> None:
        web_index = _parsear(RAIZ / "web" / "index.html")
        enlaces_guia = [(h, t) for h, _c, t in web_index.enlaces if h == "./guia/" and "Guía" in t]
        self.assertTrue(enlaces_guia, "Falta enlace 'Guía' hacia ./guia/ en web/index.html")
        sitemap = (RAIZ / "web" / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn("https://grafcetconnect.com/guia/", sitemap)
        for cap in PAGINAS_CAPITULOS:
            self.assertIn(f"https://grafcetconnect.com/guia/{cap}", sitemap)


class TestIntegracionMenuGuia(unittest.TestCase):
    def test_abrir_guia_local_y_reserva(self) -> None:
        try:
            from PySide6.QtCore import QUrl  # noqa: F401
        except ImportError:
            self.skipTest("Falta PySide6")
        from unittest.mock import patch
        from escritorio import guia_uso

        abiertas: list[QUrl] = []
        destino = guia_uso.abrir_guia(abrir=lambda url: abiertas.append(url) or True)
        self.assertEqual(abiertas, [destino])
        self.assertTrue(destino.isLocalFile())
        self.assertEqual(Path(destino.toLocalFile()).resolve(), (GUIA / "index.html").resolve())

        abiertas.clear()
        with patch.object(guia_uso, "ruta_guia_local", return_value=GUIA / "_no_existe_guia_.html"):
            reserva = guia_uso.abrir_guia(abrir=lambda url: abiertas.append(url) or True)
        self.assertEqual(abiertas, [reserva])
        self.assertEqual(reserva.toString(), guia_uso.URL_GUIA_WEB)

    def test_menu_ayuda_tiene_guia_de_uso(self) -> None:
        try:
            from PySide6.QtWidgets import QMenu
        except ImportError:
            self.skipTest("Falta PySide6")
        from tools.hoja_contactos import Contexto

        c = Contexto(1280, 800)
        try:
            menus = [a.menu() for a in c.w.menuBar().actions() if isinstance(a.menu(), QMenu)]
            ayuda = next(m for m in menus if "Ayuda" in m.title().replace("&", ""))
            textos = [a.text().replace("&", "") for a in ayuda.actions() if not a.isSeparator()]
            self.assertIn("Guía de uso", textos)
            self.assertLess(textos.index("Guía de uso"), textos.index("Novedades de esta versión…"))
        finally:
            c.cerrar()


class TestGeneradorCapturasGuia(unittest.TestCase):
    def test_generar_capitulo_en_temporal(self) -> None:
        try:
            import PySide6  # noqa: F401
        except ImportError:
            self.skipTest("Falta PySide6")
        import os
        from unittest.mock import patch
        from tools.capturas_guia import CAPTURAS, generar

        # generar() cambia USERNAME y QT_QPA_PLATFORM (con un configfile en una carpeta que se borra): sin devolverlos,
        # los subprocesos Qt de las pruebas siguientes caen (0xC0000409 con PySide6 6.12)
        with patch.dict(os.environ), tempfile.TemporaryDirectory(prefix="test-guia-png-") as tmp:
            salida = Path(tmp)
            generadas = generar([3], salida=salida)
            esperadas = [salida / nombre for nombre, _ in CAPTURAS[3]]
            self.assertEqual(generadas, esperadas)
            for ruta in esperadas:
                self.assertTrue(ruta.is_file(), f"No se generó {ruta.name}")
                self.assertGreater(ruta.stat().st_size, 1024, f"PNG vacío o corrupto: {ruta.name}")


if __name__ == "__main__":
    unittest.main()
