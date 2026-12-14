"""Construye la versión portable para Windows del simulador de escritorio (P-IMP-29).

Uso:  python tools/construir_ejecutable.py --archivo-clave RUTA   (repartible, Nuitka)
      python tools/construir_ejecutable.py --desarrollo           (clave pública, PyInstaller)

Resultado: «dist/GRAFCET Connect/GRAFCET Connect.exe» con sus bibliotecas al lado (modo carpeta) y, en la
construcción repartible, el zip portable y el instalador de Inno Setup (tools/instalador.iss), ambos en dist/.
Esa carpeta entera es el programa. Las bibliotecas de Qt (LGPL v3) quedan como ficheros separados y sustituibles.
Necesita PySide6-Essentials y Nuitka (o pyinstaller con --motor pyinstaller). La clave de distribución debe ser
la misma en todas las versiones: si cambia, los proyectos (.gcnet / .grafnet) guardados antes dejan de abrirse.
"""
from __future__ import annotations

import argparse
import importlib.util
import shutil
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOMBRE = "GRAFCET Connect"
sys.path.insert(0, str(ROOT))
from escritorio import VERSION  # noqa: E402  (la versión se define una sola vez, en escritorio/__init__.py)
ICONO = ROOT / "escritorio" / "recursos" / "grafcet_connect.ico"
try:
    from tools.clave_construccion import obtener_clave, fuentes_aisladas, ErrorClave
except ModuleNotFoundError:
    from clave_construccion import obtener_clave, fuentes_aisladas, ErrorClave
# ezdxf importa matplotlib de forma opcional; el simulador no usa sus backends gráficos.
EXCLUIR_OPCIONALES = ("matplotlib", "contourpy", "kiwisolver")
# QtSvg y QtPrintSupport se incluyen para exportar e imprimir láminas. QtNetwork no se excluye: lo usa
# escritorio/instancia_unica.py (una sola ventana por usuario, desde la 1.1.1); sin él el EXE de PyInstaller no arranca.
EXCLUIR = ["tkinter", "unittest", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtPdf",
           "PySide6.QtOpenGL", "PySide6.QtMultimedia", "PySide6.QtWebEngineCore", *EXCLUIR_OPCIONALES]


def main(argv=None) -> int:
    parser=argparse.ArgumentParser(description="Construir GRAFCET Connect con su clave de sello")
    parser.add_argument("--archivo-clave",type=Path,help="Archivo de clave, fuera del repositorio (al menos 32 bytes)")
    parser.add_argument("--desarrollo",action="store_true",help="Construcción explícita con la clave pública de desarrollo")
    parser.add_argument("--motor",choices=("nuitka","pyinstaller"),help="Repartible: Nuitka por defecto; PyInstaller como alternativa. Desarrollo: PyInstaller por defecto.")
    opciones=parser.parse_args(argv)
    try:
        clave=obtener_clave(ROOT,opciones.archivo_clave,opciones.desarrollo)
    except ErrorClave as exc:
        print("ERROR:",str(exc),flush=True);return 1
    with fuentes_aisladas(ROOT,clave) as fuentes:
        return _construir(fuentes,clave,opciones.motor or ("pyinstaller" if opciones.desarrollo else "nuitka"))


def _construir(fuentes, clave, motor) -> int:
    repartible=clave is not None
    work = ROOT / "build"
    args = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed", "--onedir",
            "--name", NOMBRE, "--paths", str(fuentes), "--distpath", str(ROOT / "dist"), "--workpath", str(work),
            "--specpath", str(work), "--collect-all=pypdfium2_raw", "--icon", str(ICONO),
            "--add-data", str(ICONO) + os.pathsep + "escritorio/recursos",
            *[f"--exclude-module={m}" for m in EXCLUIR],
            *(["--hidden-import=escritorio._clave_sello"] if repartible else []),
            str(fuentes / "escritorio" / "simulador.py")]
    if motor == "nuitka":
        if importlib.util.find_spec("nuitka") is None:
            print("ERROR: Nuitka no está instalado. No se ha instalado ni cambiado de vía automáticamente; puede elegir --motor pyinstaller.",flush=True)
            return 1
        args = [
            sys.executable, "-m", "nuitka", "--mode=standalone", "--enable-plugin=pyside6",
            "--assume-yes-for-downloads", "--windows-console-mode=disable",
            "--include-package-data=pypdfium2_raw", "--include-package-data=ezdxf",
            "--windows-icon-from-ico=" + str(ICONO),
            "--include-data-files=" + str(ICONO) + "=escritorio/recursos/grafcet_connect.ico",
            "--company-name=" + NOMBRE, "--product-name=" + NOMBRE,
            "--file-description=" + NOMBRE + ": editor y simulador GRAFCET",
            "--file-version=" + VERSION + ".0", "--product-version=" + VERSION + ".0",
            "--output-filename=" + NOMBRE + ".exe", "--output-dir=" + str(work / "nuitka"),
            *[f"--nofollow-import-to={m}" for m in EXCLUIR_OPCIONALES],
            *(["--include-module=escritorio._clave_sello"] if repartible else []),
            str(fuentes / "escritorio" / "simulador.py"),
        ]
    print(" ".join(args), flush=True)
    # PATH de herramientas ajenas puede contener DLL con el mismo nombre y otra ABI
    # (p. ej. icuuc.dll de Poppler). Qt usa la ICU de Windows. La compilación solo
    # necesita el intérprete actual y las herramientas del sistema, no ese PATH.
    env = os.environ.copy()
    env.pop("GRAFCONNECT_CLAVE_SELLO",None)
    # La app de Claude y Python de la Microsoft Store redirigen %LOCALAPPDATA%: el compilador que descarga Nuitka
    # quedaría a medias. Su caché va en build/, fuera de esa carpeta.
    env.setdefault("NUITKA_CACHE_DIR", str(ROOT / "build" / "nuitka-cache"))
    windows = Path(env.get("SystemRoot", r"C:\Windows"))
    env["PATH"] = os.pathsep.join(map(str, (Path(sys.executable).parent, windows / "System32", windows)))
    # Se compila desde las fuentes aisladas (con la clave inyectada), nunca desde el paquete del repositorio.
    env["PYTHONPATH"] = str(fuentes)
    r = subprocess.run(args, cwd=fuentes, env=env)
    env.pop("PYTHONPATH", None)
    if r.returncode:
        return r.returncode
    dist = ROOT / "dist" / NOMBRE
    if motor == "nuitka":
        origen=work/"nuitka"/"simulador.dist"
        if not origen.is_dir():
            print("ERROR: Nuitka no generó la carpeta standalone esperada.",flush=True);return 1
        if dist.exists():
            if not dist.resolve().is_relative_to((ROOT/"dist").resolve()):raise ValueError("Destino de construcción no válido")
            try:
                shutil.rmtree(dist)
            except PermissionError:
                print("ERROR: no se puede sustituir dist/" + NOMBRE + ": el programa se está ejecutando desde esa "
                      "carpeta. Ciérrelo y vuelva a construir.", flush=True)
                return 1
        shutil.copytree(origen,dist)
    shutil.copy(ROOT / "escritorio" / "LEEME.txt", dist / "LEEME.txt")
    shutil.copytree(ROOT / "web" / "guia", dist / "guia", dirs_exist_ok=True)
    # El ejemplo que se entrega también lleva el sello de la misma distribución.
    sys.path.insert(0,str(ROOT))
    from grafcet.contenedor import empaquetar,guardar_atomico
    from escritorio.proyecto_archivo import EXTENSION
    from escritorio.sello import CLAVE as CLAVE_DESARROLLO
    origen = ROOT / "tests" / "fixtures" / "prueba_modbus_digital"
    ejemplo_dist = dist / f"Prueba-Modbus{EXTENSION}"
    guardar_atomico(ejemplo_dist, empaquetar(origen, clave if clave is not None else CLAVE_DESARROLLO))
    shutil.copy(ROOT / "docs" / "PRIMERA_CONEXION_MODBUS.md", dist / "PRIMERA_CONEXION_MODBUS.md")
    _copiar_licencias(dist / "licencias")
    # Un build correcto no basta: comprobar la carga de Qt y el dibujo en el EXE.
    with tempfile.TemporaryDirectory(prefix="grafcet-arranque-") as tmp:
        captura = Path(tmp) / "arranque.png"
        prueba_env = {**env, "QT_QPA_PLATFORM": "offscreen", "QT_QPA_FONTDIR": str(windows / "Fonts")}
        try:
            prueba = subprocess.run([str(dist / (NOMBRE + ".exe")), "--ejemplo", "repeticion", "--captura", str(captura)],
                                    cwd=dist, env=prueba_env, timeout=30)
        except subprocess.TimeoutExpired:
            print("ERROR: el ejecutable no completó la prueba de arranque en 30 s.", flush=True)
            return 1
        if prueba.returncode or not captura.is_file() or captura.stat().st_size == 0:
            print("ERROR: el ejecutable no pudo arrancar y generar su captura.", flush=True)
            return 1
        print("Prueba de arranque del ejecutable superada (Qt y captura).", flush=True)
        try:
            archivo=subprocess.run([str(dist/(NOMBRE+".exe")),"--prueba-contenedor"],cwd=dist,env=prueba_env,timeout=30)
        except subprocess.TimeoutExpired:
            print("ERROR: el ejecutable no completó la comprobación de ZIP y sello.",flush=True);return 1
        if archivo.returncode:
            print("ERROR: falló ZIP o sello en el ejecutable empaquetado.",flush=True);return 1
        print("Contenedor y sello del ejecutable comprobados.",flush=True)
        if repartible:
            ejemplo = str(ejemplo_dist)
            dis = subprocess.run([str(dist / (NOMBRE + ".exe")), "--prueba-distribucion", ejemplo],
                                 cwd=dist, env=prueba_env, timeout=30)
            if dis.returncode:
                print("ERROR: el ejecutable no lleva la clave de distribución.", flush=True)
                return 1
            print("Clave de distribución comprobada en el ejecutable.", flush=True)
        informe = Path(tmp) / "propiedades.txt"
        subprocess.run([str(dist / (NOMBRE + ".exe")), "--prueba-propiedades", str(informe)], cwd=dist, env=prueba_env,
                       timeout=30)
        resultado = informe.read_text(encoding="utf-8") if informe.is_file() else "sin informe"
        if resultado != "ok":
            print("ERROR: el diálogo Propiedades del archivo falla en el ejecutable:\n" + resultado, flush=True)
            return 1
        print("Propiedades del archivo comprobadas en el ejecutable.", flush=True)
    from tools.comprobar_servidor_web import comprobar
    if not comprobar(dist / (NOMBRE + ".exe"), dist, prueba_env):
        return 1
    size = sum(f.stat().st_size for f in dist.rglob("*") if f.is_file())
    print(f"\nListo: {dist / (NOMBRE + '.exe')}  ({size / 1e6:.0f} MB en la carpeta)")
    if repartible:
        return _entregas(dist)
    return 0


def _iscc() -> Path | None:
    """El compilador de Inno Setup, si está instalado (para el usuario o para todos)."""
    candidatos = [os.environ.get("ISCC", ""),
                  Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe",
                  Path(os.environ.get("ProgramFiles(x86)", "")) / "Inno Setup 6" / "ISCC.exe",
                  Path(os.environ.get("ProgramFiles", "")) / "Inno Setup 6" / "ISCC.exe"]
    return next((Path(c) for c in candidatos if c and Path(c).is_file()), None)


def _entregas(dist: Path) -> int:
    """Las dos formas de repartir la misma carpeta: el zip portable y el instalador (tools/instalador.iss)."""
    salida = ROOT / "dist"
    base = salida / f"GRAFCET-Connect-{VERSION}-win64"
    zip_portable = shutil.make_archive(str(base), "zip", root_dir=salida, base_dir=NOMBRE)
    print(f"Portable: {zip_portable}", flush=True)
    zip_fijo = salida / "GRAFCET-Connect-portable.zip"
    shutil.copyfile(zip_portable, zip_fijo)
    print(f"Portable con nombre fijo (súbalo también a la release): {zip_fijo}", flush=True)
    iscc = _iscc()
    if iscc is None:
        print("AVISO: Inno Setup no está instalado; no se ha creado el instalador.", flush=True)
        return 0
    orden = [str(iscc), "/Q", f"/DVersion={VERSION}", f"/DOrigen={dist}", f"/DSalida={salida}", f"/DRaiz={ROOT}",
             str(ROOT / "tools" / "instalador.iss")]
    if subprocess.run(orden).returncode:
        print("ERROR: Inno Setup no pudo crear el instalador.", flush=True)
        return 1
    instalador = salida / f"GRAFCET-Connect-{VERSION}-setup.exe"
    print(f"Instalador: {instalador}", flush=True)
    # Copia con nombre fijo: subida también a cada release, deja un enlace que siempre baja la última versión
    # (https://github.com/SrLaguarto/GRAFCET-Connect/releases/latest/download/GRAFCET-Connect-setup.exe).
    fijo = salida / "GRAFCET-Connect-setup.exe"
    shutil.copyfile(instalador, fijo)
    print(f"Instalador con nombre fijo (súbalo también a la release): {fijo}", flush=True)
    return 0


# Distribuciones que van dentro del ejecutable y cuya licencia exige acompañar su texto.
TERCEROS = ("PySide6_Essentials", "shiboken6", "pypdfium2", "ezdxf", "numpy", "fonttools", "pyparsing",
            "typing_extensions")


def _copiar_licencias(destino: Path) -> None:
    """Licencia propia, avisos de terceros y textos de licencia de cada biblioteca incluida."""
    import importlib.metadata as metadata
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir(parents=True)
    shutil.copy(ROOT / "LICENSE", destino / "GRAFCET-Connect-GPL-3.0.txt")
    for fichero in (ROOT / "licencias").iterdir():
        shutil.copy(fichero, destino / fichero.name)
    licencia_python = Path(sys.base_prefix) / "LICENSE.txt"
    if licencia_python.is_file():
        (destino / "Python").mkdir()
        shutil.copy(licencia_python, destino / "Python" / "LICENSE.txt")
    for nombre in TERCEROS:
        distribucion = metadata.distribution(nombre)
        for archivo in distribucion.files or []:
            ruta = str(archivo).replace("\\", "/")
            es_licencia = "/licenses/" in ruta or any(k in ruta.upper() for k in ("LICEN", "COPYING", "NOTICE"))
            if not es_licencia or "Qt-Commercial" in ruta:  # Qt va con la LGPL, no con la licencia comercial
                continue
            origen = Path(distribucion.locate_file(archivo))
            relativa = ruta.split("/licenses/", 1)[1] if "/licenses/" in ruta else Path(ruta).name
            final = destino / nombre / relativa
            final.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(origen, final)

if __name__ == "__main__":
    sys.exit(main())
