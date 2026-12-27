import ctypes

from PySide6.QtGui import QGuiApplication

PRIMEIRA_AREA = 0
CARDINAL = 6
SUBSTITUIR = 0


def fixar_na_primeira_area(janela):
    if QGuiApplication.platformName() != "xcb":
        return
    x11 = ctypes.CDLL("libX11.so.6")
    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
    x11.XInternAtom.restype = ctypes.c_ulong
    x11.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
    x11.XChangeProperty.argtypes = [
        ctypes.c_void_p,
        ctypes.c_ulong,
        ctypes.c_ulong,
        ctypes.c_ulong,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_void_p,
        ctypes.c_int,
    ]
    x11.XCloseDisplay.argtypes = [ctypes.c_void_p]
    tela = x11.XOpenDisplay(None)
    if not tela:
        return
    valor = ctypes.c_ulong(PRIMEIRA_AREA)
    x11.XChangeProperty(
        tela,
        janela.winId(),
        x11.XInternAtom(tela, b"_NET_WM_DESKTOP", 0),
        CARDINAL,
        32,
        SUBSTITUIR,
        ctypes.byref(valor),
        1,
    )
    x11.XCloseDisplay(tela)
