# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pinta cada ventana con la paleta crema y salvia, por un solo camino.

Recorre la ventana y sus hijos en profundidad y pinta según la clase del
control: la ventana, paneles y grupos llevan el crema, los campos el
blanco, los botones su tono y los textos el gris oscuro. Solo pone el
fondo o el texto que el control no tenga ya puestos, así respeta todo
color con papel propio (notas en `dim`, errores en `red`, el vídeo en
negro). El botón por defecto de la ventana tiene papel fijo y sale
siempre. Con el contraste alto de Windows no hace nada: mandan los colores
del sistema.
"""

from __future__ import annotations

import wx

from guyrapu.ui import rotulos_accesibles, tema
from guyrapu.ui.skin import vestir
from guyrapu.ui.tema import _T

_FONDO = (wx.Dialog, wx.Frame, wx.Panel, wx.ScrolledWindow)
_CAMPOS = (wx.TextCtrl, wx.ListBox, wx.ListCtrl, wx.Choice, wx.ComboBox,
           wx.SpinCtrl)
_BOTONES = (wx.Button,)
_SOLO_TEXTO = (wx.StaticText, wx.CheckBox, wx.RadioButton)


def _sin_color(propio) -> bool:
    """Si el control no trae color propio puesto a mano."""
    try:
        return not propio()
    except Exception:
        return True


def _pintar_deslizador(control) -> None:
    """Deslizador o medidor con el fondo de su padre, si no trae uno propio."""
    if _sin_color(control.UseBackgroundColour):
        tema._pintar(control, bg=control.GetParent().GetBackgroundColour())


def _pintar_fondo(control) -> None:
    """Ventana, panel o zona desplazable con crema y texto gris."""
    if _sin_color(control.UseBackgroundColour):
        tema._pintar(control, bg=_T.bg)
    if _sin_color(control.UseForegroundColour):
        tema._pintar(control, fg=_T.text)


def _pintar_campo(control) -> None:
    """Campo o lista con blanco y texto gris."""
    if _sin_color(control.UseBackgroundColour):
        tema._pintar(control, bg=_T.field)
    if _sin_color(control.UseForegroundColour):
        tema._pintar(control, fg=_T.text)


def _pintar_boton(control) -> None:
    """Botón secundario con su tono y su texto."""
    if _sin_color(control.UseBackgroundColour):
        tema._pintar(control, bg=_T.btn)
    if _sin_color(control.UseForegroundColour):
        tema._pintar(control, fg=_T.btn_t)


def _pintar_texto(control) -> None:
    """Texto suelto con el gris principal."""
    if _sin_color(control.UseForegroundColour):
        tema._pintar(control, fg=_T.text)


# Cada clase de control con su pintor, en orden: primero el caso
# particular del deslizador y después los generales.
_PINTORES = (
    ((wx.Slider, wx.Gauge), _pintar_deslizador),
    (_FONDO, _pintar_fondo),
    (_CAMPOS, _pintar_campo),
    (_BOTONES, _pintar_boton),
    (_SOLO_TEXTO, _pintar_texto),
)


def _pintar_control(control) -> None:
    """Pinta un control con el pintor de su clase, si tiene uno."""
    for clases, pintar in _PINTORES:
        if isinstance(control, clases):
            pintar(control)
            return


def _pintar_principal(ventana) -> None:
    """El botón por defecto de la ventana sale como principal."""
    try:
        principal = ventana.GetDefaultItem()
    except Exception:
        principal = None
    if principal is not None:
        tema.boton_principal(principal)


def _reacomodar(ventana) -> None:
    """Recalcula la disposición de cada control que tiene sizer."""
    pendientes = [ventana]
    while pendientes:
        control = pendientes.pop()
        if control.GetSizer() is not None:
            control.Layout()
        pendientes.extend(reversed(control.GetChildren()))


def _sizer_de_ventana(ventana):
    """El sizer que manda el tamaño del contenido de la ventana."""
    sizer = ventana.GetSizer()
    if sizer is not None:
        return sizer
    for hijo in ventana.GetChildren():
        if isinstance(hijo, wx.Panel) and hijo.IsShown():
            sizer = hijo.GetSizer()
            if sizer is not None:
                return sizer
    return None


def _igualar_anchos(ventana) -> None:
    """Devuelve al mismo ancho los botones que nacieron con ancho común."""
    grupos = []
    vistos = set()
    pendientes = [ventana]
    while pendientes:
        control = pendientes.pop()
        grupo = getattr(control, "_grupo_ancho", None)
        if grupo is not None and id(grupo) not in vistos:
            vistos.add(id(grupo))
            grupos.append(grupo)
        pendientes.extend(control.GetChildren())
    for grupo, etiquetas in grupos:
        if any(boton.GetLabel() != etiqueta
               for boton, etiqueta in zip(grupo, etiquetas)):
            continue
        ancho = max(boton.GetBestSize().width for boton in grupo)
        for boton in grupo:
            boton.SetMinSize((ancho, boton.GetMinSize().height))


def _visible_en_ventana(control, ventana) -> bool:
    padre = control.GetParent()
    while padre is not None and padre is not ventana:
        if not padre.IsShown():
            return False
        padre = padre.GetParent()
    return True


def _ancho_necesario(ventana, sizer_raiz, ancho_cliente) -> int:
    """Ancho cliente que pide el sizer raíz y cada página o panel visible."""
    necesario = sizer_raiz.GetMinSize().width
    pendientes = [ventana]
    while pendientes:
        control = pendientes.pop()
        sizer = control.GetSizer()
        if sizer is not None and sizer is not sizer_raiz:
            en_libro = isinstance(control.GetParent(), wx.BookCtrlBase)
            visible = (control.IsShown() or en_libro) and _visible_en_ventana(
                control, ventana)
            cliente = control.GetClientSize().width
            if visible and cliente > 0:
                extra = 0
                if isinstance(control, wx.ScrolledWindow):
                    extra = wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X)
                falta = sizer.GetMinSize().width + extra - cliente
                if falta > 0:
                    necesario = max(necesario, ancho_cliente + falta)
        pendientes.extend(control.GetChildren())
    return necesario


def _ajustar_al_contenido_y_a_la_pantalla(ventana) -> None:
    """Crece hasta lo que pide el contenido, sin pasar nunca de la pantalla."""
    if not isinstance(ventana, wx.TopLevelWindow):
        return
    sizer = _sizer_de_ventana(ventana)
    if sizer is None:
        return
    actual = ventana.GetSize()
    cliente = ventana.GetClientSize()
    borde_x = actual.width - cliente.width
    borde_y = actual.height - cliente.height
    necesidad = wx.Size(_ancho_necesario(ventana, sizer, cliente.width),
                        sizer.GetMinSize().height)
    area = wx.Display(ventana).GetClientArea()
    tope_alto = area.height
    maximo = ventana.GetMaxSize().height
    if maximo > 0:
        tope_alto = min(tope_alto, maximo)
    ancho = min(area.width, max(actual.width, necesidad.width + borde_x))
    alto = min(area.height, max(
        actual.height, min(necesidad.height + borde_y, tope_alto)))
    minimo = ventana.GetMinSize()
    if minimo.width > area.width or minimo.height > area.height:
        ventana.SetMinSize((min(minimo.width, area.width),
                            min(minimo.height, area.height)))
    if (ancho, alto) == (actual.width, actual.height):
        return
    # Crece desde el centro: las ventanas se centran antes de pintarse, y con
    # la esquina fija la parte nueva se saldría de la pantalla.
    x, y = ventana.GetPosition()
    x = min(x - (ancho - actual.width) // 2, area.x + area.width - ancho)
    y = min(y - (alto - actual.height) // 2, area.y + area.height - alto)
    ventana.SetSize(max(area.x, x), max(area.y, y), ancho, alto)


def _selecciones(ventana):
    """Selecciones de texto no vacías, para reponerlas tras redimensionar."""
    guardadas = []
    pendientes = [ventana]
    while pendientes:
        control = pendientes.pop()
        if isinstance(control, wx.TextCtrl):
            inicio, fin = control.GetSelection()
            if inicio != fin:
                guardadas.append((control, inicio, fin))
        pendientes.extend(control.GetChildren())
    return guardadas


def pintar_ventana(ventana) -> None:
    """Aplica la paleta, la letra y el aspecto propio de la app."""
    de_sistema = wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT)
    puntos_sistema = de_sistema.GetFractionalPointSize()
    selecciones = _selecciones(ventana)
    rotulos_accesibles.enlazar(ventana)
    if not tema.ALTO_CONTRASTE:
        vestir.medir(ventana)
    pendientes = [ventana]
    while pendientes:
        control = pendientes.pop()
        if not tema.ALTO_CONTRASTE and not vestir.en_riel(control):
            _pintar_control(control)
        tema.agrandar_letra(control, puntos_sistema)
        pendientes.extend(reversed(control.GetChildren()))
    _igualar_anchos(ventana)
    # Deja al día los anchos y mínimos que lee el ajuste de tamaño.
    _reacomodar(ventana)
    _ajustar_al_contenido_y_a_la_pantalla(ventana)
    for control, inicio, fin in selecciones:
        control.SetSelection(inicio, fin)
    if tema.ALTO_CONTRASTE:
        return
    _pintar_principal(ventana)
    vestir.dibujar(ventana)
    ventana.Refresh()
