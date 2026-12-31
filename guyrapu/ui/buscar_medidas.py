# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dónde y de qué tamaño va el panel para buscar en Guyrapu."""

from __future__ import annotations

from collections import namedtuple
import sys

import wx

from guyrapu.ui import buscar_dibujo as dibujo, tema
from guyrapu.ui.accesibilidad import area_contenido
from guyrapu.ui.skin import letra

Disposicion = namedtuple(
    "Disposicion",
    "ancho_lista y_lista alto y_pie margen x_campo y_campo ancho_campo "
    "alto_campo")

_ALTO_CAMPO = 32


def es_windows_11() -> bool:
    """Si la versión de Windows tiene las esquinas redondeadas de DWM."""
    return sys.getwindowsversion().build >= 22000


def _dwm():
    import ctypes
    from ctypes import wintypes
    dwm = ctypes.WinDLL("dwmapi", use_last_error=True)
    dwm.DwmSetWindowAttribute.argtypes = [
        wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
    dwm.DwmSetWindowAttribute.restype = ctypes.c_long
    return dwm


def aplicar_forma(ventana) -> bool:
    """Redondea y colorea el borde con DWM; si no, deja el borde propio."""
    if tema.ALTO_CONTRASTE or not es_windows_11():
        return False
    try:
        import ctypes
        dwm = _dwm()
        hwnd = int(ventana.GetHandle())
        esquinas = ctypes.c_int(2)
        if dwm.DwmSetWindowAttribute(
                hwnd, 33, ctypes.byref(esquinas),
                ctypes.sizeof(esquinas)) != 0:
            return False
        color = dibujo.color_borde()
        valor = ctypes.c_uint(
            color.Red() | (color.Green() << 8) | (color.Blue() << 16))
        return dwm.DwmSetWindowAttribute(
            hwnd, 34, ctypes.byref(valor), ctypes.sizeof(valor)) == 0
    except Exception:
        return False


def _partir_lineas(dc, texto, ancho):
    lineas = []
    actual = ""
    for palabra in str(texto).split():
        prueba = f"{actual} {palabra}".strip()
        if not actual or dc.GetTextExtent(prueba)[0] <= ancho:
            actual = prueba
        else:
            lineas.append(actual)
            actual = palabra
    if actual:
        lineas.append(actual)
    return lineas


def bloque_vacio(w, dc, frase, ayuda, ancho):
    """Renglones y alto del estado vacío; lo usan el tamaño y el dibujo."""
    d = w.FromDIP
    dc.SetFont(letra.fuente(dibujo.LETRA_FRASE, True))
    lineas_frase = _partir_lineas(dc, frase, max(1, ancho))
    alto_frase = dc.GetCharHeight() * len(lineas_frase)
    dc.SetFont(letra.fuente(dibujo.LETRA_AYUDA))
    lineas_ayuda = _partir_lineas(dc, ayuda, max(1, ancho)) if ayuda else []
    alto_ayuda = dc.GetCharHeight() * len(lineas_ayuda)
    total = (d(dibujo.FLOR) + d(dibujo.FLOR_HUECO) + alto_frase
             + (d(dibujo.HUECO_AYUDA) + alto_ayuda if lineas_ayuda else 0))
    return lineas_frase, lineas_ayuda, alto_frase, alto_ayuda, total


def alto_vacio(w, frase, ayuda, ancho) -> int:
    """Alto de la lista sin resultados, con márgenes de 28 y 24."""
    dc = wx.ClientDC(w)
    _lf, _la, _af, _aa, total = bloque_vacio(
        w, dc, frase, ayuda,
        max(1, ancho - 2 * w.FromDIP(dibujo.MARGEN_CAMPO)))
    return total + w.FromDIP(dibujo.VACIO_ARRIBA) + w.FromDIP(dibujo.VACIO_ABAJO)


def pantalla_de(frame):
    """El área útil de la pantalla donde está la ventana principal."""
    indice = wx.Display.GetFromWindow(frame) if frame is not None else -1
    if indice < 0:
        indice = 0
    return wx.Display(indice).GetClientArea()


def ancho_panel(ancho_contenido, d):
    """640, o el contenido menos 48 si no entra."""
    return min(d(dibujo.ANCHO),
               max(1, ancho_contenido - 2 * d(dibujo.MARGEN_LATERAL)))


def colocar_inicial(frame, d):
    """Posición inicial, ancho del panel y área útil de su pantalla."""
    area = pantalla_de(frame)
    if frame is not None and hasattr(frame, "GetClientSize"):
        columna, ancho_contenido = area_contenido(
            frame, frame.GetClientSize().width)
        origen = frame.ClientToScreen((0, 0))
        arriba = frame.GetScreenRect().y
    else:
        columna, ancho_contenido = 0, area.width
        origen, arriba = (area.x, area.y), area.y
    ancho = ancho_panel(ancho_contenido, d)
    x = origen[0] + columna + max(0, (ancho_contenido - ancho) // 2)
    x = max(area.x, min(x, area.x + area.width - ancho))
    return x, arriba + d(dibujo.Y_ARRIBA), ancho, area


def alto_de_lista(cantidad, d, alto_vacio_valor):
    """Alto de la lista: hasta siete filas o el bloque sin resultados."""
    if cantidad:
        return min(cantidad, dibujo.MAX_FILAS) * d(dibujo.ALTO_FILA)
    return alto_vacio_valor


def medida_titulo(alto_linea, d):
    """Margen de arriba y de abajo más el renglón del título."""
    return (d(dibujo.TITULO_ARRIBA) + alto_linea
            + d(dibujo.TITULO_ABAJO))


def disposicion(ancho, d, bloque_titulo, alto_lista_valor, alto_pie,
                con_resultados=False, alto_campo=None):
    """Medidas verticales y del campo para el ancho dado."""
    ancho_lista = ancho - 2 * d(dibujo.MARGEN_FILA)
    y_lista = d(dibujo.ALTO_CAMPO) + d(dibujo.GROSOR_LINEA) + bloque_titulo
    hueco_pie = d(dibujo.HUECO_PIE) if con_resultados else 0
    y_pie = y_lista + alto_lista_valor + hueco_pie
    alto = y_pie + d(dibujo.PIE)
    margen = d(dibujo.MARGEN_CAMPO)
    x_campo = margen + d(dibujo.LUPA) + d(dibujo.HUECO_LUPA)
    if alto_campo is None:
        alto_campo = d(_ALTO_CAMPO)
    y_campo = (d(dibujo.ALTO_CAMPO) - alto_campo) // 2
    ancho_campo = ancho - x_campo - margen
    return Disposicion(
        ancho_lista, y_lista, alto, y_pie, margen, x_campo, y_campo,
        ancho_campo, alto_campo)


def posicion_pie(y_pie, alto_pie, d):
    return y_pie + (d(dibujo.PIE) - alto_pie) // 2


def ajustar_arriba(y, alto, area):
    """Deja el borde de arriba dentro de la pantalla."""
    return max(area.y, min(y, area.y + area.height - alto))


def acomodar_inicial(ventana):
    """Calcula la posición inicial y acomoda los controles del panel."""
    ventana._x, ventana._y, ventana._ancho, _area = colocar_inicial(
        ventana._frame, ventana.FromDIP)
    ventana._primera = True
    reubicar(ventana)


def reubicar(ventana):
    """Acomoda el título, la lista, el campo y el pie en el panel."""
    d = ventana.FromDIP
    ancho = ventana._ancho or d(dibujo.ANCHO)
    bloque = 0
    if ventana._titulo_visible:
        alto_titulo = max(d(dibujo.TITULO_FUENTE),
                          ventana.lbl_titulo.GetCharHeight())
        bloque = medida_titulo(alto_titulo, d)
        ventana.lbl_titulo.SetPosition(
            (d(dibujo.MARGEN_CAMPO),
             d(dibujo.ALTO_CAMPO) + d(dibujo.TITULO_ARRIBA)))
    ventana.lbl_titulo.Show(ventana._titulo_visible)
    ancho_lista = ancho - 2 * d(dibujo.MARGEN_FILA)
    if ventana._resultados:
        alto_lista = alto_de_lista(len(ventana._resultados), d, 0)
    else:
        alto_lista = alto_vacio(
            ventana.lb_resultados, ventana.lb_resultados._vacio_frase,
            ventana.lb_resultados._vacio_ayuda, ancho_lista)
    alto_pie = max(d(dibujo.LETRA_PIE),
                   ventana.lbl_pie.GetCharHeight())
    alto_campo = ventana.txt_buscar.GetCharHeight() or d(_ALTO_CAMPO)
    tamaño = disposicion(
        ancho, d, bloque, alto_lista, alto_pie,
        con_resultados=bool(ventana._resultados), alto_campo=alto_campo)
    ventana.lb_resultados.SetPosition(
        (d(dibujo.MARGEN_FILA), tamaño.y_lista))
    ventana.lb_resultados.SetSize((tamaño.ancho_lista, alto_lista))
    ventana._panel._pie_y = tamaño.y_pie
    ventana.lbl_pie.SetPosition(
        (tamaño.margen,
         posicion_pie(tamaño.y_pie, alto_pie, d)))
    ventana.lbl_pie.SetSize((ancho - 2 * tamaño.margen, alto_pie))
    ventana.txt_buscar.SetPosition((tamaño.x_campo, tamaño.y_campo))
    ventana.txt_buscar.SetSize((tamaño.ancho_campo, tamaño.alto_campo))
    if ventana._primera:
        area = pantalla_de(ventana._frame)
        ventana._y = ajustar_arriba(ventana._y, tamaño.alto, area)
        ventana._primera = False
    ventana._panel.SetSize((ancho, tamaño.alto))
    ventana.SetPosition((ventana._x, ventana._y))
    ventana.SetSize((ancho, tamaño.alto))
    ventana._panel.Refresh()
