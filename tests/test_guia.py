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


class TestGeneradorCapturasGuia(unittest.TestCase):
    def test_generar_capitulo_en_temporal(self) -> None:
        try:
            import PySide6  # noqa: F401
        except ImportError:
            self.skipTest("Falta PySide6")
        from tools.capturas_guia import CAPTURAS, generar

        with tempfile.TemporaryDirectory(prefix="test-guia-png-") as tmp:
            salida = Path(tmp)
            generadas = generar([3], salida=salida)
            esperadas = [salida / nombre for nombre, _ in CAPTURAS[3]]
            self.assertEqual(generadas, esperadas)
            for ruta in esperadas:
                self.assertTrue(ruta.is_file(), f"No se generó {ruta.name}")
                self.assertGreater(ruta.stat().st_size, 1024, f"PNG vacío o corrupto: {ruta.name}")


if __name__ == "__main__":
    unittest.main()
