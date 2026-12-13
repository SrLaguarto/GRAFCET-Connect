"""Revisión de solo lectura de solapes en archivos .gcnet y .grafnet de una carpeta.

Uso:
  python tools/revisar_solapes.py CARPETA [--salida informe.md]
"""
from __future__ import annotations

from argparse import ArgumentParser
import copy
import os
from pathlib import Path
import sys
from typing import Any

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from escritorio import sello  # noqa: E402
from escritorio.geometria import acciones as geo_acciones  # noqa: E402
from escritorio.geometria.solapes import Solape, solapes_modelo  # noqa: E402
from escritorio.mensajes import amable  # noqa: E402
from escritorio.proyecto_archivo import EXTENSIONES, abrir_grafnet  # noqa: E402
from grafcet.diagnostics import DiagnosticError  # noqa: E402
from grafcet.persistence import open_model  # noqa: E402
from grafcet.profile import normalize_options  # noqa: E402
from grafcet.view import Vista, layout_from_presentation  # noqa: E402

try:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QEvent  # noqa: E402
    from PySide6.QtWidgets import QApplication  # noqa: E402
    from escritorio.diagrama import _Pintor, medida_comentario  # noqa: E402
    from escritorio.edicion import Edicion, quitar_valores_iniciales  # noqa: E402
    from tools.qt_pruebas import preparar_fuentes_offscreen  # noqa: E402
    QT = True
except ImportError:
    QT = False


def _asegurar_qt() -> Any:
    if not QT:
        return None
    preparar_fuentes_offscreen()
    return QApplication.instance() or QApplication([])


def _solapes_archivo(ruta: Path) -> list[Solape]:
    contenedor = None
    try:
        contenedor = abrir_grafnet(
            ruta,
            sello.CLAVE,
            "importar",
            None if sello.DESARROLLO else sello.CLAVE_DESARROLLO,
        )
        op = open_model(contenedor.raiz)
        if not op.executable:
            detalle = "; ".join(amable(d.message, d.code) for d in op.diagnostics)
            raise ValueError(f"El modelo no se puede simular: {detalle}")
        doc = copy.deepcopy(op.doc)
        presentacion = op.presentations[0] if op.presentations else None
        layout = layout_from_presentation(presentacion) if presentacion else {}
        if QT:
            quitar_valores_iniciales(doc)
            edicion = Edicion.desde(doc, layout, op.title, presentacion=presentacion)
            try:
                uniones: list[dict[str, Any]] = []
                acciones = geo_acciones.colocadas(edicion.M, _Pintor.ancho, uniones)
                return solapes_modelo(
                    edicion.M,
                    medir=_Pintor.ancho,
                    medir_comentario=medida_comentario,
                    ascenso=_Pintor.ascenso,
                    acciones=acciones,
                    uniones=uniones,
                    dependencias=True,
                )
            finally:
                edicion.deleteLater()
        vista = Vista(
            ruta.stem,
            op.title,
            "",
            lambda: (doc, layout),
            normalize_options(None),
            presentation=presentacion,
        )
        return solapes_modelo(vista.model, dependencias=True)
    finally:
        if contenedor is not None:
            contenedor.cerrar()


def _archivos_proyecto(carpeta: Path) -> list[Path]:
    ext = tuple(e.lower() for e in EXTENSIONES)
    return sorted(p for p in carpeta.rglob("*") if p.is_file() and p.suffix.lower() in ext)


def revisar_carpeta(carpeta: Path) -> list[tuple[str, list[Solape] | None, str]]:
    """Devuelve `(ruta_relativa, solapes_o_None, motivo_error)` por cada archivo encontrado."""
    _asegurar_qt()
    resultados: list[tuple[str, list[Solape] | None, str]] = []
    for ruta in _archivos_proyecto(carpeta):
        rel = ruta.relative_to(carpeta).as_posix()
        try:
            resultados.append((rel, _solapes_archivo(ruta), ""))
        except (DiagnosticError, OSError, ValueError, RuntimeError) as exc:
            resultados.append((rel, None, str(exc)))
    if QT and QApplication.instance() is not None:
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    return resultados


def formatear_informe(carpeta: Path, resultados: list[tuple[str, list[Solape] | None, str]]) -> str:
    con_solapes = sum(1 for _, sols, _ in resultados if sols)
    sin_solapes = sum(1 for _, sols, _ in resultados if sols is not None and not sols)
    errores = sum(1 for _, sols, _ in resultados if sols is None)
    lineas = [
        f"# Revisión de solapes: {carpeta.as_posix()}",
        "",
        f"- Archivos revisados: {len(resultados)}",
        f"- Con solapes: {con_solapes}",
        f"- Sin solapes: {sin_solapes}",
        f"- No abiertos: {errores}",
        "",
    ]
    if not resultados:
        lineas.append("No se encontraron archivos `.grafnet` ni `.gcnet`.")
        lineas.append("")
        return "\n".join(lineas)
    for rel, sols, motivo in resultados:
        lineas.append(f"## {rel}")
        lineas.append("")
        if sols is None:
            lineas.append(f"No se pudo abrir: {motivo}")
        elif not sols:
            lineas.append("sin solapes")
        else:
            for s in sols:
                lineas.append(f"- {s.a.nombre} ↔ {s.b.nombre}")
        lineas.append("")
    return "\n".join(lineas)


def generar_informe(carpeta: Path) -> str:
    return formatear_informe(carpeta, revisar_carpeta(carpeta))


def main(argv: list[str] | None = None) -> int:
    ap = ArgumentParser(description="Revisa solapes en archivos .grafnet y .gcnet sin modificarlos.")
    ap.add_argument("carpeta", type=Path, help="Carpeta raíz a revisar (incluye subcarpetas).")
    ap.add_argument("--salida", type=Path, help="Archivo Markdown de salida.")
    args = ap.parse_args(argv)
    carpeta = args.carpeta
    if not carpeta.is_dir():
        sys.stderr.write(f"La carpeta no existe o no es un directorio: {carpeta}\n")
        return 2
    informe = generar_informe(carpeta)
    if args.salida:
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_text(informe, encoding="utf-8", newline="\n")
    else:
        sys.stdout.buffer.write(informe.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
