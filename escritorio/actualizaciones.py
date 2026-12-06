"""Actualización en segundo plano y al cerrar (nivel 2).

La comprobación consulta la última publicación de GitHub en un hilo aparte, con 5 s de espera y sin reintentos. Solo se
envía el agente «GRAFCET-Connect/<versión>»: ningún dato personal ni del proyecto. Si falla por cualquier motivo, el
arranque no hace nada; la comprobación manual sí informa.

Si la aplicación es una instalación de Inno Setup (ejecutable compilado con `unins000.exe` y clave de desinstalación
del AppId coincidente en HKLM o HKCU), el usuario puede descargar en segundo plano el instalador oficial
(`GRAFCET-Connect-<versión>-setup.exe`), verificando origen HTTPS en `SrLaguarto/GRAFCET-Connect/releases/download/` y
huella SHA-256 (`digest`). Al aceptar el cierre de la ventana se vuelve a comprobar la huella y se lanza el instalador
desacoplado en modo muy silencioso con ventana de progreso propia (`/VERYSILENT /SUPPRESSMSGBOXES /NORESTART
/NOCANCEL /ACTUALIZACION`). Las versiones portables o ejecutadas
desde el código fuente, y los fallos de descarga, abren la sección de descarga de la web (`URL_DESCARGA_WEB`). Tras
actualizar, «Actualizado a la X · Ver novedades» queda en la cabecera hasta pulsarla o cerrarla; las novedades (del LEEME)
solo se muestran al pulsarla o desde «Ayuda > Novedades de esta versión».

Ajustes (`QSettings`):
- `actualizaciones/al_arrancar` (bool, por defecto sí).
- `actualizaciones/ultima_version` (str): detecta el primer arranque tras cambiar de versión.
- `actualizaciones/ignorada` (legado; sin efecto).

La red, la descarga, la detección de instalación y el lanzamiento son inyectables para que las pruebas no toquen
Internet ni ejecuten un instalador real. `GRAFCONNECT_SIN_ACTUALIZAR`, `--captura` y `--prueba-*` se deciden en
`escritorio.ventana.main`.
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any, Callable, NamedTuple
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen

from PySide6.QtCore import QObject, QSettings, QStandardPaths, Signal

from . import VERSION

URL_ULTIMA = "https://api.github.com/repos/SrLaguarto/GRAFCET-Connect/releases/latest"
ESPERA_S = 5
ESPERA_DESCARGA_S = 20
TAMANO_BLOQUE = 65536
CLAVE_AL_ARRANCAR = "actualizaciones/al_arrancar"
CLAVE_IGNORADA = "actualizaciones/ignorada"
CLAVE_ULTIMA_VERSION = "actualizaciones/ultima_version"
VARIABLE_SIN_ACTUALIZAR = "GRAFCONNECT_SIN_ACTUALIZAR"
PREFIJO_URL = "https://github.com/SrLaguarto/GRAFCET-Connect/"
PREFIJO_DESCARGA = PREFIJO_URL + "releases/download/"
URL_PUBLICACIONES = PREFIJO_URL + "releases/latest"
APP_ID_INNO = "{6F0C2D8E-3B7A-4C55-9E1D-6A2B9C4E7F10}"
SUBCLAVE_DESINSTALACION = rf"Software\Microsoft\Windows\CurrentVersion\Uninstall\{APP_ID_INNO}_is1"
ARGUMENTOS_INSTALADOR = ("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/NOCANCEL", "/ACTUALIZACION")
ARGUMENTO_REABRIR = "/REABRIR"  # solo con «Instalar ahora»: el instalador abre el programa al terminar
URL_DESCARGA_WEB ="https://grafcetconnect.com/#descarga"  # portable y fallos: la sección de descarga de la web


# Nuitka marca cada módulo compilado con `__compiled__` y no pone `sys.frozen` (eso es de PyInstaller).
EMPAQUETADO = bool(getattr(sys, "frozen", False)) or "__compiled__" in globals()


def ruta_ejecutable() -> Path:
    """El ejecutable real. Con Nuitka, `sys.executable` es un «python.exe» que no existe: vale `sys.argv[0]`."""
    for candidato in (sys.argv[0] if sys.argv else "", sys.executable):
        if candidato and Path(candidato).is_file():
            return Path(candidato).resolve()
    return Path(sys.executable).resolve()


def ruta_leeme() -> Path:
    """LEEME.txt junto al ejecutable compilado; desde el código fuente, el de `escritorio/`."""
    if EMPAQUETADO:
        return ruta_ejecutable().parent / "LEEME.txt"
    return Path(__file__).resolve().parent / "LEEME.txt"


def novedades(version: str = VERSION, ruta: Path | None = None) -> list[str]:
    """Las líneas del apartado «Novedades <versión>» del LEEME (sin el título); vacía si no está o no se puede leer."""
    try:
        lineas = (ruta or ruta_leeme()).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return []
    titulo = f"Novedades {version}"
    for i, linea in enumerate(lineas):
        if linea.strip() == titulo:
            bloque = []
            for siguiente in lineas[i + 1:]:
                if not siguiente.strip():
                    break
                bloque.append(siguiente.rstrip())
            return bloque
    return []


class Resultado(NamedTuple):
    estado: str  # "nueva" | "al_dia" | "fallo"
    version: str = ""
    url: str = ""
    url_instalador: str = ""
    sha256: str = ""
    nombre_instalador: str = ""


class _DescargaCancelada(Exception):
    """Señal interna para abortar la descarga al cerrarse la aplicación."""


class _SoloHttpsRedirect(HTTPRedirectHandler):
    """Rechaza redirecciones fuera de HTTPS durante la descarga del instalador."""

    def redirect_request(self, req: Request, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> Any:
        if not isinstance(newurl, str) or not newurl.startswith("https://"):
            raise ValueError("Redirección no segura fuera de HTTPS")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def url_segura(url: Any) -> str:
    """La URL de la publicación solo se abre si es del repositorio del proyecto; cualquier otra usa la última."""
    return url if isinstance(url, str) and url.startswith(PREFIJO_URL) else URL_PUBLICACIONES


def url_release_version(version: str) -> str:
    """URL de la publicación correspondiente a `version`, validada contra el repositorio oficial."""
    limpia = version.strip().lstrip("vV") if isinstance(version, str) else ""
    if numeros_version(limpia) is None:
        return URL_PUBLICACIONES
    return url_segura(f"{PREFIJO_URL}releases/tag/v{limpia}")


def url_descarga_segura(url: Any) -> bool:
    """Solo se admiten descargas directas desde las releases oficiales del proyecto por HTTPS."""
    return isinstance(url, str) and url.startswith(PREFIJO_DESCARGA)


def nombre_instalador_esperado(version: str) -> str:
    """Nombre exacto del instalador oficial para `version`."""
    return f"GRAFCET-Connect-{version}-setup.exe"


def extraer_sha256(digest: Any) -> str:
    """Extrae la huella SHA-256 en minúsculas desde `sha256:<hex>` o devuelve cadena vacía."""
    if not isinstance(digest, str):
        return ""
    texto = digest.strip()
    if not texto.lower().startswith("sha256:"):
        return ""
    valor = texto[7:].strip().lower()
    return valor if re.fullmatch(r"[0-9a-f]{64}", valor) else ""


def numeros_version(texto: Any) -> tuple[int, ...] | None:
    """«v1.0.2» -> (1, 0, 2). None si no es una versión numérica con puntos."""
    if not isinstance(texto, str):
        return None
    texto = texto.strip()
    if texto[:1] in ("v", "V"):
        texto = texto[1:]
    if not re.fullmatch(r"\d+(\.\d+)*", texto):
        return None
    return tuple(int(p) for p in texto.split("."))


def es_mas_nueva(candidata: Any, actual: str = VERSION) -> bool:
    """Compara como tuplas numéricas, rellenando con ceros (1.0 == 1.0.0)."""
    a, b = numeros_version(candidata), numeros_version(actual)
    if a is None or b is None:
        return False
    largo = max(len(a), len(b))
    return a + (0,) * (largo - len(a)) > b + (0,) * (largo - len(b))


def _buscar_asset_instalador(datos: dict[str, Any], version: str) -> tuple[str, str, str]:
    nombre = nombre_instalador_esperado(version)
    assets = datos.get("assets")
    if not isinstance(assets, list):
        return "", "", ""
    for asset in assets:
        if not isinstance(asset, dict) or asset.get("name") != nombre:
            continue
        url = asset.get("browser_download_url", "")
        url_str = url if isinstance(url, str) else ""
        return url_str, extraer_sha256(asset.get("digest")), nombre
    return "", "", ""


def interpretar(texto: Any, actual: str = VERSION) -> Resultado:
    """Convierte la respuesta JSON de GitHub en un resultado; cualquier defecto es «fallo»."""
    try:
        datos = json.loads(texto)
        etiqueta, url = datos["tag_name"], datos.get("html_url", "")
        if numeros_version(etiqueta) is None or not isinstance(url, str):
            return Resultado("fallo")
    except (ValueError, TypeError, KeyError, AttributeError):
        return Resultado("fallo")
    version = etiqueta.strip().lstrip("vV")
    if not es_mas_nueva(etiqueta, actual):
        return Resultado("al_dia", version, url)
    url_inst, sha256, nombre = _buscar_asset_instalador(datos, version)
    return Resultado("nueva", version, url, url_inst, sha256, nombre)


def obtener_http(url: str, agente: str, espera: float) -> str:
    peticion = Request(url, headers={"User-Agent": agente, "Accept": "application/vnd.github+json"})
    with urlopen(peticion, timeout=espera) as respuesta:  # noqa: S310 (URL fija, https)
        return respuesta.read().decode("utf-8")


def consultar(obtener: Callable[[str, str, float], str] | None = None, actual: str = VERSION) -> Resultado:
    """Una consulta síncrona (se ejecuta en el hilo): nunca lanza."""
    try:
        return interpretar((obtener or obtener_http)(URL_ULTIMA, f"GRAFCET-Connect/{actual}", ESPERA_S), actual)
    except Exception:  # sin red, proxy, límite de peticiones, certificado… todo cuenta como «no se pudo»
        return Resultado("fallo")


def al_arrancar_activo(ajustes: QSettings) -> bool:
    return ajustes.value(CLAVE_AL_ARRANCAR, True, type=bool)


def ignorada(ajustes: QSettings) -> str:
    return str(ajustes.value(CLAVE_IGNORADA, "") or "")


def ignorar(ajustes: QSettings, version: str) -> None:
    ajustes.setValue(CLAVE_IGNORADA, version)
    ajustes.sync()


def registrar_arranque(ajustes: QSettings, version_actual: str = VERSION) -> bool:
    """Registra la versión actual y devuelve True solo si ha cambiado respecto a una versión previa guardada."""
    anterior = str(ajustes.value(CLAVE_ULTIMA_VERSION, "") or "")
    if anterior == version_actual:
        return False
    ajustes.setValue(CLAVE_ULTIMA_VERSION, version_actual)
    ajustes.sync()
    return bool(anterior)


def carpeta_actualizaciones() -> Path:
    """Carpeta local del usuario donde se guardan y limpian los instaladores descargados."""
    base = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.GenericDataLocation)
    if not base:
        base = os.environ.get("LOCALAPPDATA", "")
    if not base:
        raise OSError("No se pudo localizar la carpeta local de datos del usuario")
    return Path(base) / "GRAFCET Connect" / "actualizaciones"


def limpiar_actualizaciones(carpeta: Path, conservar: Path | None = None) -> None:
    """Elimina instaladores y archivos temporales previos en `carpeta`."""
    if not carpeta.is_dir():
        return
    objetivo = conservar.resolve() if conservar is not None else None
    for elemento in carpeta.iterdir():
        if not elemento.is_file():
            continue
        if objetivo is not None:
            try:
                if elemento.resolve() == objetivo:
                    continue
            except OSError:
                pass
        try:
            elemento.unlink(missing_ok=True)
        except OSError:
            pass


def sha256_archivo(ruta: Path) -> str:
    """Calcula el resumen SHA-256 en minúsculas de `ruta` leyendo por bloques."""
    resumen = hashlib.sha256()
    with ruta.open("rb") as archivo:
        while True:
            bloque = archivo.read(TAMANO_BLOQUE)
            if not bloque:
                break
            resumen.update(bloque)
    return resumen.hexdigest().lower()


def instalador_valido(ruta: Any, sha256_esperado: str) -> bool:
    """Comprueba que el instalador existe y su huella SHA-256 coincide exactamente."""
    if not ruta or not isinstance(sha256_esperado, str):
        return False
    esperado = sha256_esperado.strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", esperado):
        return False
    archivo = Path(ruta)
    if not archivo.is_file():
        return False
    try:
        return sha256_archivo(archivo) == esperado
    except OSError:
        return False


def _normalizar_ruta(ruta: str | Path) -> str:
    texto = str(ruta).strip().rstrip("\\/")
    return os.path.normcase(os.path.normpath(texto))


def _leer_ubicaciones_instalacion() -> list[str]:
    """Consulta en HKLM y HKCU la clave de desinstalación de Inno Setup para el AppId oficial."""
    if os.name != "nt":
        return []
    import winreg

    ubicaciones: list[str] = []
    wow64 = getattr(winreg, "KEY_WOW64_64KEY", 0)
    modos = (winreg.KEY_READ | wow64, winreg.KEY_READ) if wow64 else (winreg.KEY_READ,)
    for raiz in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for modo in modos:
            try:
                with winreg.OpenKey(raiz, SUBCLAVE_DESINSTALACION, 0, modo) as clave:
                    for nombre in ("InstallLocation", "Inno Setup: App Path"):
                        try:
                            valor, _ = winreg.QueryValueEx(clave, nombre)
                        except OSError:
                            continue
                        if isinstance(valor, str) and valor.strip():
                            ubicaciones.append(valor)
                break
            except OSError:
                continue
    return ubicaciones


def es_instalacion(
    ejecutable: str | Path | None = None,
    frozen: bool | None = None,
    leer_registro: Callable[[], list[str]] | None = None,
) -> bool:
    """Devuelve True solo si corre desde un ejecutable instalado por Inno Setup en su carpeta registrada."""
    en_ejecutable = EMPAQUETADO if frozen is None else bool(frozen)
    if not en_ejecutable:
        return False
    ruta_exe = Path(ejecutable).resolve() if ejecutable else ruta_ejecutable()
    carpeta = ruta_exe.parent
    if not (carpeta / "unins000.exe").is_file():
        return False
    ubicaciones = (leer_registro or _leer_ubicaciones_instalacion)()
    objetivo = _normalizar_ruta(carpeta)
    return any(_normalizar_ruta(u) == objetivo for u in ubicaciones if isinstance(u, str) and u.strip())


def descargar_http(
    url: str,
    destino: Path,
    agente: str,
    espera: float,
    al_progreso: Callable[[int, int], None] | None = None,
    cancelar: threading.Event | None = None,
) -> None:
    """Descarga el instalador por HTTPS (redirecciones HTTPS incluidas) escribiendo a `destino`."""
    if not url_descarga_segura(url):
        raise ValueError("URL de descarga fuera de la ruta oficial")
    abridor = build_opener(_SoloHttpsRedirect())
    peticion = Request(url, headers={"User-Agent": agente})
    with abridor.open(peticion, timeout=espera) as respuesta:
        url_final = respuesta.geturl()
        if not isinstance(url_final, str) or not url_final.startswith("https://"):
            raise ValueError("Respuesta fuera de HTTPS")
        cabecera_tam = respuesta.headers.get("Content-Length", "")
        total = int(cabecera_tam) if isinstance(cabecera_tam, str) and cabecera_tam.isdigit() else 0
        recibido = 0
        with destino.open("wb") as salida:
            while True:
                if cancelar is not None and cancelar.is_set():
                    raise _DescargaCancelada()
                bloque = respuesta.read(TAMANO_BLOQUE)
                if not bloque:
                    break
                salida.write(bloque)
                recibido += len(bloque)
                if al_progreso is not None:
                    al_progreso(recibido, total)


def lanzar_instalador(ruta: Path, argumentos: tuple[str, ...] = ARGUMENTOS_INSTALADOR) -> bool:
    """Lanza el instalador desacoplado de la aplicación actual sin matarla."""
    if os.name == "nt":
        parametros = subprocess.list2cmdline(list(argumentos))
        codigo = ctypes.windll.shell32.ShellExecuteW(None, "open", str(ruta), parametros, str(ruta.parent), 1)
        return int(codigo) > 32
    subprocess.Popen([str(ruta), *argumentos], start_new_session=True, close_fds=True)
    return True


class Comprobador(QObject):
    """Lanza la consulta en un hilo y entrega `resultado(manual, Resultado)` en el hilo de la interfaz."""
    resultado = Signal(bool, object)

    def __init__(self, parent: QObject | None = None, obtener: Callable[[str, str, float], str] | None = None,
                 sincrono: bool = False) -> None:
        super().__init__(parent)
        self.obtener = obtener
        self.sincrono = sincrono  # las pruebas lo piden para no esperar al hilo
        self.hilo: threading.Thread | None = None
        self._cerrojo = threading.Lock()
        self._en_marcha = False
        self._manual_pendiente = False  # una comprobación manual pedida con otra en marcha: su resultado se enseña con mensaje

    def comprobar(self, manual: bool = False) -> None:
        if self.sincrono:
            self.resultado.emit(manual, consultar(self.obtener))
            return
        with self._cerrojo:
            if self._en_marcha:
                self._manual_pendiente = self._manual_pendiente or manual  # no se lanza otra: la que corre contesta por las dos
                return
            self._en_marcha, self._manual_pendiente = True, False

        def trabajo() -> None:
            r = consultar(self.obtener)
            with self._cerrojo:
                como_manual, self._manual_pendiente, self._en_marcha = manual or self._manual_pendiente, False, False
            try:
                self.resultado.emit(como_manual, r)
            except RuntimeError:
                pass  # la ventana ya no existe

        self.hilo = threading.Thread(target=trabajo, name="comprobar-actualizaciones", daemon=True)
        self.hilo.start()


class Descargador(QObject):
    """Descarga el instalador en segundo plano, comprueba su SHA-256 y limpia ficheros inválidos o antiguos."""
    progreso = Signal(int, int)
    terminado = Signal(bool, str, str)

    def __init__(
        self,
        parent: QObject | None = None,
        descargar: Callable[..., None] | None = None,
        carpeta: Path | Callable[[], Path] | None = None,
        sincrono: bool = False,
    ) -> None:
        super().__init__(parent)
        self.descargar_fn = descargar
        self.carpeta = carpeta
        self.sincrono = sincrono
        self.hilo: threading.Thread | None = None
        self._cerrojo = threading.Lock()
        self._en_marcha = False
        self._cancelar = threading.Event()

    def resolver_carpeta(self) -> Path:
        if callable(self.carpeta):
            return Path(self.carpeta())
        if self.carpeta is not None:
            return Path(self.carpeta)
        return carpeta_actualizaciones()

    def cancelar(self) -> None:
        self._cancelar.set()

    def descargar(self, r: Resultado) -> None:
        with self._cerrojo:
            if self._en_marcha:
                return
            self._en_marcha = True
            self._cancelar.clear()
        if self.sincrono:
            self._ejecutar(r)
            return
        self.hilo = threading.Thread(target=self._ejecutar, args=(r,), name="descargar-actualizacion", daemon=True)
        self.hilo.start()

    def _emitir_progreso(self, recibido: int, total: int) -> None:
        try:
            self.progreso.emit(recibido, total)
        except RuntimeError:
            pass

    def _emitir_fin(self, exito: bool, ruta: str, version: str) -> None:
        try:
            self.terminado.emit(exito, ruta, version)
        except RuntimeError:
            pass

    def _ejecutar(self, r: Resultado) -> None:
        temporal: Path | None = None
        destino: Path | None = None
        exito = False
        try:
            carpeta = self.resolver_carpeta()
            carpeta.mkdir(parents=True, exist_ok=True)
            limpiar_actualizaciones(carpeta)
            nombre = nombre_instalador_esperado(r.version)
            valido = (
                url_descarga_segura(r.url_instalador)
                and bool(r.sha256)
                and bool(r.version)
                and Path(nombre).name == nombre
            )
            if valido:
                destino = carpeta / nombre
                temporal = carpeta / f"{nombre}.part"
                fn = self.descargar_fn or descargar_http
                fn(
                    r.url_instalador,
                    temporal,
                    f"GRAFCET-Connect/{VERSION}",
                    ESPERA_DESCARGA_S,
                    self._emitir_progreso,
                    self._cancelar,
                )
                if not self._cancelar.is_set() and instalador_valido(temporal, r.sha256):
                    os.replace(temporal, destino)
                    exito = True
        except Exception:
            exito = False
        finally:
            if temporal is not None:
                try:
                    temporal.unlink(missing_ok=True)
                except OSError:
                    pass
            if not exito and destino is not None:
                try:
                    destino.unlink(missing_ok=True)
                except OSError:
                    pass
            with self._cerrojo:
                self._en_marcha = False
        self._emitir_fin(exito, str(destino) if exito and destino is not None else "", r.version)
