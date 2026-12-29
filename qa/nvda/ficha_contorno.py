# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lo que rodea a un control en la ventana: su recuadro y su cuadro.

El recuadro se busca con la regla de NVDA entre las ventanas anteriores del
control. El cuadro es el título de la ventana y las etiquetas visibles de sus
wx.StaticText, en profundidad. No lee el contenido del control.
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes

from qa.nvda import ficha_opciones

GW_HWNDPREV = 3
GWL_STYLE = -16
GA_PARENT = 1
ES_MULTILINE = 0x0004
EM_LINEINDEX = 0x00BB
EM_LINELENGTH = 0x00C1
EM_GETLINE = 0x00C4
EM_LINEFROMCHAR = 0x00C9
_ROLES_SIN_VOZ = (9, 10)
BS_TIPOMASCARA = 0x0F
BS_GROUPBOX = 0x07

_USUARIO = ctypes.WinDLL("user32", use_last_error=True)
_USUARIO.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
_USUARIO.GetWindow.restype = wintypes.HWND
_USUARIO.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
_USUARIO.GetAncestor.restype = wintypes.HWND
_USUARIO.GetDesktopWindow.restype = wintypes.HWND
_USUARIO.SendMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_void_p]
_USUARIO.SendMessageW.restype = ctypes.c_ssize_t
_USUARIO.GetClassNameW.argtypes = [
    wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_USUARIO.GetClassNameW.restype = ctypes.c_int
_USUARIO.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
_USUARIO.GetWindowLongW.restype = wintypes.LONG
_USUARIO.IsWindowVisible.argtypes = [wintypes.HWND]
_USUARIO.IsWindowVisible.restype = wintypes.BOOL
_USUARIO.GetWindowRect.argtypes = [
    wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_USUARIO.GetWindowRect.restype = wintypes.BOOL
_USUARIO.GetWindowTextLengthW.argtypes = [wintypes.HWND]
_USUARIO.GetWindowTextLengthW.restype = ctypes.c_int
_USUARIO.GetWindowTextW.argtypes = [
    wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_USUARIO.GetWindowTextW.restype = ctypes.c_int


def _rect(hwnd):
    rect = wintypes.RECT()
    if not _USUARIO.GetWindowRect(hwnd, ctypes.byref(rect)):
        return None
    return rect


def _clase(hwnd) -> str:
    bufer = ctypes.create_unicode_buffer(256)
    _USUARIO.GetClassNameW(hwnd, bufer, len(bufer))
    return bufer.value


def _texto(hwnd) -> str:
    largo = _USUARIO.GetWindowTextLengthW(hwnd)
    bufer = ctypes.create_unicode_buffer(largo + 1)
    _USUARIO.GetWindowTextW(hwnd, bufer, len(bufer))
    return bufer.value


def _contiene(afuera, adentro) -> bool:
    return (afuera.left <= adentro.left and afuera.top <= adentro.top
            and afuera.right >= adentro.right
            and afuera.bottom >= adentro.bottom)


def grupo_de(hwnd) -> str:
    """El nombre del recuadro que contiene al control, o '' si no hay."""
    if not hwnd:
        return ""
    rect_control = _rect(hwnd)
    if rect_control is None:
        return ""
    hermana = _USUARIO.GetWindow(hwnd, GW_HWNDPREV)
    while hermana:
        estilo = _USUARIO.GetWindowLongW(hermana, GWL_STYLE)
        if ((estilo & BS_TIPOMASCARA) == BS_GROUPBOX
                and _clase(hermana).casefold() == "button"
                and _USUARIO.IsWindowVisible(hermana)):
            rect_grupo = _rect(hermana)
            if (rect_grupo is not None
                    and _contiene(rect_grupo, rect_control)):
                return _texto(hermana)
        hermana = _USUARIO.GetWindow(hermana, GW_HWNDPREV)
    return ""


def renglon_del_cursor(hwnd):
    """El renglón donde está el cursor de un cuadro de varios renglones, que
    es lo que NVDA lee al llegar; None si no es uno de esos.

    Depende de dónde corta el ancho del cuadro, y el valor entero no."""
    if (not hwnd or "edit" not in _clase(hwnd).casefold()
            or not _USUARIO.GetWindowLongW(hwnd, GWL_STYLE) & ES_MULTILINE):
        return None
    ultimo = ctypes.c_size_t(-1).value
    linea = _USUARIO.SendMessageW(hwnd, EM_LINEFROMCHAR, ultimo, None)
    inicio = _USUARIO.SendMessageW(hwnd, EM_LINEINDEX, linea, None)
    largo = _USUARIO.SendMessageW(hwnd, EM_LINELENGTH, max(inicio, 0), None)
    # La primera palabra del búfer le dice a Windows cuánto entra.
    bufer = ctypes.create_unicode_buffer(max(largo, 1) + 2)
    bufer[0] = chr(len(bufer) - 1)
    copiados = _USUARIO.SendMessageW(hwnd, EM_GETLINE, linea, bufer)
    return bufer[:copiados].rstrip("\r\n")


def contenedores_de(hwnd, leer) -> list:
    """Rol y nombre de las ventanas que encierran al control, de afuera
    hacia adentro, sin las que NVDA calla (ventana y cliente).

    `leer(hwnd)` da las propiedades MSAA de una ventana."""
    cadena = []
    escritorio = _USUARIO.GetDesktopWindow()
    padre = _USUARIO.GetAncestor(hwnd, GA_PARENT) if hwnd else None
    while padre and padre != escritorio:
        datos = leer(padre)
        if datos.get("rol") not in _ROLES_SIN_VOZ:
            cadena.insert(0, (datos.get("rol"), datos.get("nombre")))
        padre = _USUARIO.GetAncestor(padre, GA_PARENT)
    return cadena


def visible(control) -> bool:
    while control is not None:
        if not control.IsShown():
            return False
        control = control.GetParent()
    return True


def titulo_de(ventana) -> str:
    try: return ventana.GetTitle() or ""
    except Exception: return ""


def ventana_por_titulo(ventana, titulo):
    import wx

    if not titulo or titulo == "Ventana principal":
        if ventana is None:
            raise RuntimeError("no hay ventana principal")
        return ventana
    objetivo = titulo.strip().lower()
    candidatas = list(wx.GetTopLevelWindows())
    if ventana is not None:
        candidatas.append(ventana)
    for abierta in candidatas:
        if visible(abierta) and objetivo in titulo_de(abierta).lower():
            return abierta
    raise RuntimeError(f"no hay ventana «{titulo}»")


def _etiqueta(control):
    try:
        if not control.IsShownOnScreen():
            return None
        return {"nombre": control.GetName(),
                "texto": control.GetLabelText()}
    except Exception:
        return None


def leer_cuadro(ventana) -> dict:
    """El título y las etiquetas visibles de los wx.StaticText, en profundidad."""
    import wx

    textos = []

    def recorrer(control):
        for hijo in control.GetChildren():
            if isinstance(hijo, wx.StaticText):
                etiqueta = _etiqueta(hijo)
                if etiqueta is not None:
                    textos.append(etiqueta)
            recorrer(hijo)

    recorrer(ventana)
    return {"titulo": titulo_de(ventana), "textos": textos,
            "menus": ficha_opciones.leer_barra(ventana)}


def linea_cuadro(cuadro, valor_variable, normalizar) -> str:
    """El primer renglón de la ficha."""
    datos = cuadro or {}
    titulo = normalizar(datos.get("titulo"))
    textos = []
    for item in datos.get("textos") or ():
        if isinstance(item, dict):
            if item.get("nombre") in valor_variable:
                continue
            texto = item.get("texto")
        else:
            texto = item
        if texto in valor_variable:
            continue
        textos.append(normalizar(texto))
    return f"cuadro titulo={titulo!r} textos={textos!r}"


def lineas_cuadro(cuadro, valor_variable, normalizar) -> list[str]:
    """El renglón del cuadro y, si la hay, la barra de menús antes del resto."""
    lineas = [linea_cuadro(cuadro, valor_variable, normalizar)]
    lineas.extend(ficha_opciones.armar(
        (cuadro or {}).get("menus"), normalizar))
    return lineas
