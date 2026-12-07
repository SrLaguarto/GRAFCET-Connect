"""Genera la versión PDF de la guía de uso (`web/guia/guia-grafcet-connect.pdf`) desde las páginas HTML.

    python tools/guia_pdf.py [--salida RUTA]

Usa Microsoft Edge en modo `--headless --print-to-pdf` sobre un HTML combinado temporal dentro de `web/guia/`
para conservar exactamente los estilos de `guia.css` (`@media print`), las imágenes relativas y los saltos de página.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import subprocess
import sys
import tempfile

RAIZ = Path(__file__).resolve().parents[1]
GUIA = RAIZ / "web" / "guia"
SALIDA_DEFECTO = GUIA / "guia-grafcet-connect.pdf"
EDGE_RUTAS = (
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
)
PAGINAS = (
    "index.html",
    "cap1_pantalla.html",
    "cap2_cilindro.html",
    "cap3_temporizador.html",
    "cap4_contador.html",
    "cap5_jerarquias.html",
    "cap6_encapsulacion.html",
    "cap7_conectar.html",
)


def _buscar_edge() -> Path:
    for ruta in EDGE_RUTAS:
        if ruta.is_file():
            return ruta
    raise FileNotFoundError("No se encontró Microsoft Edge (msedge.exe) para generar el PDF.")


def _extraer_main(html: str) -> str:
    m = re.search(r"<main\b[^>]*>(.*)</main>", html, flags=re.DOTALL | re.IGNORECASE)
    if not m:
        raise ValueError("No se encontró el bloque <main> en la página HTML.")
    cuerpo = m.group(1)
    cuerpo = re.sub(r"<details\b", "<details open", cuerpo, flags=re.IGNORECASE)
    return cuerpo


def construir_html_combinado(directorio: Path = GUIA) -> str:
    bloques: list[str] = []
    for i, nombre in enumerate(PAGINAS):
        contenido = (directorio / nombre).read_text(encoding="utf-8")
        cuerpo = _extraer_main(contenido)
        if i > 0:
            bloques.append('<div class="salto-capitulo"></div>')
        bloques.append(f'<article class="contenido-guia">{cuerpo}</article>')
    return (
        "<!doctype html>\n"
        '<html lang="es">\n'
        "<head>\n"
        '  <meta charset="utf-8">\n'
        "  <title>Guía de uso | GRAFCET Connect</title>\n"
        '  <link rel="stylesheet" href="./guia.css">\n'
        "</head>\n"
        "<body>\n"
        f'  <div class="contenedor">{"".join(bloques)}</div>\n'
        "</body>\n"
        "</html>\n"
    )


def generar_pdf(salida: Path = SALIDA_DEFECTO, directorio: Path = GUIA) -> Path:
    edge = _buscar_edge()
    salida.parent.mkdir(parents=True, exist_ok=True)
    html = construir_html_combinado(directorio)
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        suffix=".html",
        prefix="_guia_pdf_",
        dir=directorio,
        delete=False,
    ) as tmp:
        tmp.write(html)
        ruta_tmp = Path(tmp.name)
    try:
        with tempfile.TemporaryDirectory(prefix="edge-pdf-") as perfil:
            url_entrada = ruta_tmp.resolve().as_uri()
            cmd = [
                str(edge),
                "--headless",
                "--disable-gpu",
                "--no-sandbox",
                "--no-pdf-header-footer",
                f"--user-data-dir={perfil}",
                f"--print-to-pdf={salida.resolve()}",
                url_entrada,
            ]
            res = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if res.returncode != 0 or not salida.is_file() or salida.stat().st_size == 0:
                raise RuntimeError(f"Error al generar PDF ({res.returncode}): {res.stderr.strip()}")
    finally:
        ruta_tmp.unlink(missing_ok=True)
    return salida


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Genera el PDF completo de la guía de uso.")
    parser.add_argument("--salida", type=Path, default=SALIDA_DEFECTO, help="Ruta de salida del PDF.")
    args = parser.parse_args(argv)
    ruta = generar_pdf(args.salida)
    print(f"{ruta.name}  {ruta.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
