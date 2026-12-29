# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dibujo en doble búfer, formas y textos comunes de los controles."""

from __future__ import annotations

import wx

from guyrapu.core import diagnostico
from guyrapu.ui.tema import _T

logger = diagnostico.obtener_logger(__name__)

RATON = (wx.EVT_ENTER_WINDOW, wx.EVT_LEAVE_WINDOW, wx.EVT_LEFT_DOWN,
         wx.EVT_LEFT_UP)
# Tomada al importar: quien la reemplace en una muestra no deja nada congelado.
_despues = wx.CallAfter
FOCO = (wx.EVT_SET_FOCUS, wx.EVT_KILL_FOCUS)
# Windows dibuja estos cambios en el acto, sin pasar por EVT_PAINT.
_CAMBIOS = ("SetSelection", "SetStringSelection", "SetString", "SetValue",
            "SetLabel", "Check", "Enable", "Disable")


def sigue(w) -> bool:
    """Si la ventana de wx todavía se puede usar."""
    try:
        return bool(w) and not w.IsBeingDeleted()
    except RuntimeError:
        return False


def fallo(w, pieza, exc) -> None:
    """Deja anotado un fallo nativo y marca el control para no dibujarlo."""
    logger.warning("No se pudo vestir %s: %s. Queda el dibujo de Windows.",
                   pieza, exc)
    w._skin_fallido = True


def _soltar(w) -> None:
    try:
        if sigue(w):
            w.Thaw()
            w.Refresh(False)
    except RuntimeError:
        pass


def al_cambiar(w, *eventos) -> None:
    """Congela y repinta una sola vez los cambios de estado que dibuja Windows."""
    # Las opciones de un grupo las crea wx, no Python: cuando se destruyen,
    # `bool(w)` sigue diciendo que existen y usarlas cierra la aplicación.
    identificador = w.GetId()
    vivo = [True]

    def destruido(evento):
        evento.Skip()
        if evento.GetEventObject().GetId() == identificador:
            vivo.clear()

    def _(evento):
        evento.Skip()
        try:
            if w.IsFrozen():
                return
            w.Freeze()
            _despues(lambda: _soltar(w) if vivo else None)
        except RuntimeError:
            pass
    w.Bind(wx.EVT_WINDOW_DESTROY, destruido)
    for evento in eventos:
        w.Bind(evento, _)


def _repintar_tras(w, nombre) -> None:
    """Pide pintar el control entero después de cambiarlo por código."""
    original = getattr(w, nombre, None)
    if original is None:
        return

    def cambiar(*args, **kwargs):
        resultado = original(*args, **kwargs)
        w.Refresh(False)
        return resultado
    setattr(w, nombre, cambiar)


def redondo(gc, x, y, ancho, alto, radio, relleno=None, borde=None,
            grosor=1) -> None:
    """Rectángulo redondeado con relleno y borde opcionales."""
    if relleno is not None:
        gc.SetBrush(wx.Brush(relleno))
    else:
        gc.SetBrush(wx.TRANSPARENT_BRUSH)
    if borde is not None:
        pluma = wx.GraphicsPenInfo(borde).Width(grosor)
        gc.SetPen(gc.CreatePen(pluma))
    else:
        gc.SetPen(wx.TRANSPARENT_PEN)
    desplazamiento = grosor / 2 if borde is not None else 0
    gc.DrawRoundedRectangle(
        x + desplazamiento, y + desplazamiento,
        ancho - 2 * desplazamiento, alto - 2 * desplazamiento, radio)


def fondo_de(w):
    """El color que hay detrás del control."""
    propio = getattr(w, "_fondo_grupo", None)
    if propio is not None:
        return propio
    padre = w.GetParent()
    if isinstance(padre, wx.RadioBox):
        return _T.field
    return padre.GetBackgroundColour()


def lienzo(w, pintar, arriba=lambda: 0, hueco=None) -> None:
    """Pinta el control en doble búfer, con su zona visible recortable."""
    def _(evento):
        try:
            dc = wx.PaintDC(w)
            tamano = w.GetClientSize()
            if tamano.x < 1 or tamano.y < 1:
                return
            bitmap = wx.Bitmap(tamano.x, tamano.y, 24)
            memoria = wx.MemoryDC(bitmap)
            memoria.SetBackground(wx.Brush(fondo_de(w)))
            memoria.Clear()
            memoria.SetBackgroundMode(wx.TRANSPARENT)
            gc = wx.GraphicsContext.Create(memoria)
            pintar(memoria, gc, tamano)
            del gc
            y0 = arriba()
            if hueco is not None:
                zona = wx.Region(0, 0, tamano.x, tamano.y)
                zona.Subtract(hueco())
                dc.SetDeviceClippingRegion(zona)
            if y0 < tamano.y:
                dc.Blit(0, y0, tamano.x, tamano.y - y0, memoria, 0, y0)
        except RuntimeError:
            pass
    w._pintar_skin = pintar
    for nombre in _CAMBIOS:
        _repintar_tras(w, nombre)
    w.Bind(wx.EVT_PAINT, _)
    w.Bind(wx.EVT_ERASE_BACKGROUND, lambda evento: None)


def flecha(gc, x, y, tamano, color, arriba=False) -> None:
    """Triángulo de desplegable, con los tres puntos del caret-down del material."""
    izquierda = x + tamano * 0.19
    derecha = x + tamano * 0.81
    centro = x + tamano * 0.5
    if arriba:
        puntos = ((centro, y + tamano * 0.30),
                  (derecha, y + tamano * 0.62),
                  (izquierda, y + tamano * 0.62))
    else:
        puntos = ((izquierda, y + tamano * 0.38),
                  (derecha, y + tamano * 0.38),
                  (centro, y + tamano * 0.70))
    ruta = gc.CreatePath()
    ruta.MoveToPoint(*puntos[0])
    ruta.AddLineToPoint(*puntos[1])
    ruta.AddLineToPoint(*puntos[2])
    ruta.CloseSubpath()
    gc.SetPen(wx.TRANSPARENT_PEN)
    gc.SetBrush(wx.Brush(color))
    gc.FillPath(ruta)
