# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Contadores nativos y sus flechas, con el borde recortado."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

import wx

from guyrapu.core import diagnostico
from guyrapu.ui.skin import campos, letra, lienzo
from guyrapu.ui.tema import _T

logger = diagnostico.obtener_logger(__name__)
_MARCO_Y = 3
_USER32 = None
_GDI32 = None
_UXTHEME = None


def _user32():
    global _USER32
    if _USER32 is None:
        _USER32 = ctypes.WinDLL("user32", use_last_error=True)
    return _USER32


def _gdi32():
    global _GDI32
    if _GDI32 is None:
        _GDI32 = ctypes.WinDLL("gdi32", use_last_error=True)
    return _GDI32


def _uxtheme():
    global _UXTHEME
    if _UXTHEME is None:
        _UXTHEME = ctypes.WinDLL("uxtheme", use_last_error=True)
    return _UXTHEME


def _send_message(w):
    user32 = _user32()
    user32.SendMessageW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p]
    user32.SendMessageW.restype = ctypes.c_ssize_t
    return user32.SendMessageW(w.GetHandle(), 0x46A, 0, None)


def _bajada_del_numero(w, alto) -> int:
    """Cuánto se baja la línea de texto para que el número se vea centrado.

    La letra reserva abajo el espacio de los trazos que bajan, y un número no
    los tiene: se compensa la mitad de ese espacio.
    """
    linea = w.GetCharHeight()
    deseo = max(0, (linea - w.GetFont().GetPixelSize().height) // 2)
    return min(max(0, 2 * deseo - 1), max(0, alto - linea))


def _centrar_edicion(w, handle) -> int:
    """Baja el texto lo justo sin cambiar el alto del campo ni su borde bajo."""
    user32 = _user32()
    user32.GetWindowRect.argtypes = [
        wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.GetWindowRect.restype = wintypes.BOOL
    rect_edicion = wintypes.RECT()
    rect_control = wintypes.RECT()
    if not user32.GetWindowRect(handle, ctypes.byref(rect_edicion)):
        raise OSError("GetWindowRect del campo devolvió falso")
    if not user32.GetWindowRect(w.GetHandle(), ctypes.byref(rect_control)):
        raise OSError("GetWindowRect del contador devolvió falso")
    alto = rect_control.bottom - rect_control.top
    ancho = rect_edicion.right - rect_edicion.left
    desplazamiento = _bajada_del_numero(w, alto)
    parent = user32.GetParent(handle)
    if not parent:
        raise OSError("el campo del contador no tiene ventana madre")
    punto = wintypes.POINT(
        rect_edicion.left, rect_control.top + desplazamiento)
    user32.ScreenToClient.argtypes = [
        wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
    user32.ScreenToClient.restype = wintypes.BOOL
    if not user32.ScreenToClient(parent, ctypes.byref(punto)):
        raise OSError("ScreenToClient del campo devolvió falso")
    user32.SetWindowPos.argtypes = [
        wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, wintypes.UINT]
    user32.SetWindowPos.restype = wintypes.BOOL
    if not user32.SetWindowPos(
            handle, None, punto.x, punto.y, ancho, alto - desplazamiento,
            0x0004 | 0x0010):   # NOZORDER, NOACTIVATE
        raise OSError("SetWindowPos del campo devolvió falso")
    return desplazamiento


def _recortar(w, handle, abajo=None) -> None:
    """Recorta la zona visible del campo interno para quitar su línea de borde."""
    user32 = _user32()
    gdi32 = _gdi32()
    user32.GetClientRect.argtypes = [
        wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.GetClientRect.restype = wintypes.BOOL
    rect = wintypes.RECT()
    if not user32.GetClientRect(handle, ctypes.byref(rect)):
        raise OSError("GetClientRect devolvió falso")
    borde = w.FromDIP(2)
    if abajo is None:
        abajo = borde
    gdi32.CreateRectRgn.argtypes = [
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    gdi32.CreateRectRgn.restype = wintypes.HRGN
    region = gdi32.CreateRectRgn(
        borde, borde, rect.right, rect.bottom - abajo)
    if not region:
        raise OSError("CreateRectRgn devolvió cero")
    user32.SetWindowRgn.argtypes = [
        wintypes.HWND, wintypes.HRGN, wintypes.BOOL]
    user32.SetWindowRgn.restype = ctypes.c_int
    if not user32.SetWindowRgn(handle, region, True):
        gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
        gdi32.DeleteObject.restype = wintypes.BOOL
        gdi32.DeleteObject(region)
        raise OSError("SetWindowRgn devolvió falso")


def _recortar_despues(w) -> None:
    try:
        if lienzo.sigue(w):
            w._recorta()
    except Exception as exc:
        logger.warning("No se pudo recortar el contador: %s", exc)


def _al_redimensionar(w, evento) -> None:
    evento.Skip()
    wx.CallAfter(_recortar_despues, w)


def _sin_borde_contador(w) -> None:
    handle = wintypes.HWND(_send_message(w))
    if not handle.value:
        raise OSError("no se encontró el campo del contador")
    uxtheme = _uxtheme()
    uxtheme.SetWindowTheme.argtypes = [
        wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
    uxtheme.SetWindowTheme.restype = ctypes.c_long
    uxtheme.SetWindowTheme(handle, "", "")
    def recortar():
        desplazamiento = _centrar_edicion(w, handle)
        _recortar(w, handle,
                  w.FromDIP(1) if desplazamiento else None)
    w._recorta = recortar
    w.Bind(wx.EVT_SIZE, lambda evento: _al_redimensionar(w, evento))
    _recortar(w, handle)


def _alto_sin_marco(w) -> int:
    """El alto que, con el marco, deja al contador a la par de los otros campos."""
    return max(w.GetCharHeight() + w.FromDIP(4),
               w.FromDIP(36) - 2 * w.FromDIP(_MARCO_Y))


def medir_contador(w) -> None:
    """Prepara un wx.SpinCtrl: borde recortado y marco del padre."""
    try:
        _sin_borde_contador(w)
        fuente_actual = w.GetFont()
        if not w.UseBackgroundColour():
            w.SetBackgroundColour(_T.field)
        if not w.UseForegroundColour():
            w.SetForegroundColour(_T.text)
        w.SetFont(letra.fuente(
            20 if fuente_actual.GetFractionalPointSize() > 12 else 16,
            fuente_actual.GetNumericWeight() > 500))
        w.InvalidateBestSize()
        campos.enmarcar(w, 10, _MARCO_Y, estilo=False, alto=_alto_sin_marco(w))
    except Exception as exc:
        lienzo.fallo(w, "el contador", exc)


def _centrar_numero(w, campo) -> None:
    """Baja el campo de texto y lo estira hasta tocar las flechas."""
    if not lienzo.sigue(campo):
        return
    alto = w.GetClientSize().height
    # Medido el 31/12/2026: escribe un píxel más abajo que el de un entero.
    arriba = max(0, _bajada_del_numero(campo, alto) - 1)
    flechas = next(hijo for hijo in w.GetChildren()
                   if isinstance(hijo, wx.SpinButton))
    izquierda = campo.GetPosition().x
    campo.SetSize(izquierda, arriba,
                  flechas.GetPosition().x - izquierda, alto - arriba)


def _al_estirar_numero(w, evento) -> None:
    evento.Skip()
    wx.CallAfter(_centrar_numero, w, evento.GetEventObject())


def medir_doble(w) -> None:
    """Prepara un wx.SpinCtrlDouble y el campo de texto de adentro."""
    try:
        w.SetFont(letra.fuente(16))
        w.InvalidateBestSize()
        campos.enmarcar(w, 10, _MARCO_Y, alto=_alto_sin_marco(w))
        for hijo in w.GetChildren():
            hijo._medido = True
            if isinstance(hijo, wx.TextCtrl):
                if not hijo.UseBackgroundColour():
                    hijo.SetBackgroundColour(_T.field)
                if not hijo.UseForegroundColour():
                    hijo.SetForegroundColour(_T.text)
                hijo.SetFont(letra.fuente(16))
                hijo.SetWindowStyleFlag(
                    (hijo.GetWindowStyleFlag() & ~wx.BORDER_MASK)
                    | wx.BORDER_NONE)
                # wx lo lleva arriba cada vez que acomoda el contador.
                hijo.Bind(wx.EVT_SIZE,
                          lambda evento: _al_estirar_numero(w, evento))
    except Exception as exc:
        lienzo.fallo(w, "el contador decimal", exc)


def _ancho_de_flechas(w) -> int:
    """El ancho de la ventana de las flechas.

    Un wx.SpinCtrl son dos ventanas, el campo y las flechas, y su
    GetClientSize suma las dos.
    """
    rect = wintypes.RECT()
    user32 = _user32()
    user32.GetClientRect.argtypes = [
        wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.GetClientRect.restype = wintypes.BOOL
    if not user32.GetClientRect(w.GetHandle(), ctypes.byref(rect)):
        raise OSError("GetClientRect de las flechas devolvió falso")
    return rect.right


def _pintar_flechas(w, dc, gc, tamano) -> None:
    gc.SetPen(wx.TRANSPARENT_PEN)
    gc.SetBrush(wx.Brush(_T.field))
    gc.DrawRectangle(0, 0, tamano.x, tamano.y)
    flecha = w.FromDIP(12)
    color = _T.text if w.IsEnabled() else _T.off
    x = (_ancho_de_flechas(w) - flecha) // 2
    lienzo.flecha(gc, x, tamano.y // 4 - flecha // 2, flecha, color,
                  arriba=True)
    lienzo.flecha(gc, x, tamano.y * 3 // 4 - flecha // 2, flecha, color)


def dibujar_flechas(w) -> None:
    """Dibuja las dos flechas de un botón de contador."""
    lienzo.lienzo(w, lambda dc, gc, tamano:
                  _pintar_flechas(w, dc, gc, tamano))
    lienzo.al_cambiar(w, *lienzo.RATON, *lienzo.FOCO)


def dibujar_contador(w) -> None:
    """Dibuja las flechas del contador y vuelve a recortar su campo."""
    dibujar_flechas(w)
    _recortar_despues(w)


def _zona_de_hijos(w):
    zona = wx.Region()
    for hijo in w.GetChildren():
        zona.Union(hijo.GetRect())
    return zona


def _pintar_fondo(dc, _gc, _tamano) -> None:
    dc.SetBackground(wx.Brush(_T.field))
    dc.Clear()


def dibujar_doble(w) -> None:
    """Pinta lo que el campo y las flechas dejan a la vista del contador."""
    # El color de fondo de un wx.SpinCtrlDouble va a su campo, no a él.
    lienzo.lienzo(w, _pintar_fondo, hueco=lambda: _zona_de_hijos(w))


def medir_nada(w) -> None:
    return None


def dibujar_nada(w) -> None:
    return None
