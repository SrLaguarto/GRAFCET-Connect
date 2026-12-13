"""Capacidad de fuentes para procesos de pruebas Qt offscreen en Windows."""
import ctypes
import os

LIMITE_STREAMS_FUENTES = 8192
_crt = None


def preparar_fuentes_offscreen():
    global _crt
    plataforma = os.environ.get("QT_QPA_PLATFORM", "").partition(":")[0]
    if os.name != "nt" or plataforma != "offscreen":
        return None
    if _crt is None:
        _crt = ctypes.CDLL("ucrtbase", use_errno=True)
        _crt._getmaxstdio.argtypes = ()
        _crt._getmaxstdio.restype = ctypes.c_int
        _crt._setmaxstdio.argtypes = (ctypes.c_int,)
        _crt._setmaxstdio.restype = ctypes.c_int
    actual = _crt._getmaxstdio()
    if actual < LIMITE_STREAMS_FUENTES:
        resultado = _crt._setmaxstdio(LIMITE_STREAMS_FUENTES)
        if resultado != LIMITE_STREAMS_FUENTES:
            raise OSError(ctypes.get_errno(), "No se pudo preparar la capacidad de fuentes del banco Qt")
    return _crt._getmaxstdio()


def vaciar_pendientes(app):
    """Destruye ya lo que la suite dejó pendiente antes de cambiar el estilo global de la aplicación.

    El programa solo cambia el estilo global al arrancar, sin ventanas. En la suite, al llegar a esas pruebas
    quedan unos 21 000 widgets de pruebas anteriores y unos 400 000 objetos que solo libera el recolector de
    Python (60 000 envoltorios Qt). Si el recolector salta en mitad de `setStyle`, mientras Qt recorre y
    repule todos los widgets, destruye objetos Qt a medio recorrido y el proceso termina de golpe.
    """
    import gc
    from PySide6.QtCore import QEvent

    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    gc.collect()
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
