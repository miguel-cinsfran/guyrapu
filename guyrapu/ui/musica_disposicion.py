# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se acomoda la ventana de música: sus listas, filas y tamaños."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _
from guyrapu.ui import formulario
from guyrapu.ui.skin import letra, listas


def fijar_alto_de_listas(ventana):
    """Deja cuatro filas en Canciones, tres en la cola y dos en Colecciones."""
    for lista, filas in ((ventana.lb_colecciones, 2),
                         (ventana.lb_temas, 4),
                         (ventana.lb_cola, 3)):
        lista.SetFont(letra.fuente(16))
        alto = filas * listas.alto_fila(lista) + 2 * lista.FromDIP(4)
        ancho = lista.GetMinSize().width
        lista.SetMinSize((ancho, alto))


def disponer(ventana, panel):
    vs = wx.FlexGridSizer(cols=1, vgap=0, hgap=0)
    vs.Add(formulario.con_margen_lateral(_arriba(ventana, panel)), 0,
           wx.EXPAND | wx.TOP, formulario.CONTROL_A_ETIQUETA)
    vs.Add(formulario.con_margen_lateral(_fila_cola(ventana, panel)), 0,
           wx.EXPAND | wx.TOP, formulario.CONTROL_A_ETIQUETA)
    vs.Add(formulario.con_margen_lateral(ventana.lb_cola), 0,
           wx.EXPAND | wx.TOP, formulario.CONTROL_A_ETIQUETA)
    vs.Add(formulario.con_margen_lateral(ventana._fila_igualando(panel)), 0,
           wx.EXPAND | wx.TOP, formulario.CONTROL_A_ETIQUETA)
    vs.Add(formulario.con_margen_lateral(ventana._fila_pie(panel)), 0,
           wx.EXPAND | wx.TOP | wx.BOTTOM, formulario.CONTROL_A_ETIQUETA)
    vs.Add(ventana.banda, 0, wx.EXPAND)
    vs.AddGrowableCol(0, 1)
    vs.AddGrowableRow(0, 3)
    panel.SetSizer(vs)
    marco = wx.BoxSizer(wx.VERTICAL)
    marco.Add(panel, 1, wx.EXPAND)
    ventana.SetSizer(marco)


def _arriba(ventana, panel):
    arriba = wx.BoxSizer(wx.HORIZONTAL)
    izquierda = wx.BoxSizer(wx.VERTICAL)
    # Traductores: rótulo de la lista de colecciones; una sola palabra.
    etiqueta = wx.StaticText(panel, label=_("Coleccione&s:"))
    fila_etiqueta = wx.BoxSizer(wx.HORIZONTAL)
    fila_etiqueta.Add(etiqueta, 0, wx.ALIGN_CENTER_VERTICAL)
    fila_etiqueta.Add((0, ventana.txt_buscar.FromDIP(36)), 0)
    izquierda.Add(fila_etiqueta, 0, wx.BOTTOM,
                  formulario.ETIQUETA_A_CONTROL_EN_RENGLON)
    izquierda.Add(ventana.lb_colecciones, 1, wx.EXPAND)
    derecha = wx.BoxSizer(wx.VERTICAL)
    fila_buscar = wx.BoxSizer(wx.HORIZONTAL)
    formulario.agregar_en_renglon(
        fila_buscar, wx.StaticText(panel, label=_("&Buscar:")),
        ventana.txt_buscar)
    fila_buscar.Add(ventana.filtros.btn, 0,
                    wx.ALIGN_CENTER_VERTICAL | wx.LEFT,
                    formulario.ENTRE_PARES_EN_RENGLON)
    derecha.Add(fila_buscar, 0, wx.EXPAND | wx.BOTTOM,
                formulario.ETIQUETA_A_CONTROL_EN_RENGLON)
    derecha.Add(ventana.filtros.sizer, 0, wx.EXPAND | wx.BOTTOM,
                formulario.ETIQUETA_A_CONTROL_EN_RENGLON)
    derecha.Add(wx.StaticText(panel, label=_("C&anciones:")), 0, wx.BOTTOM,
                formulario.ETIQUETA_A_CONTROL_EN_RENGLON)
    derecha.Add(ventana.lb_temas, 1, wx.EXPAND)
    arriba.Add(izquierda, 0, wx.EXPAND | wx.RIGHT,
               formulario.ETIQUETA_A_CONTROL_EN_RENGLON)
    arriba.Add(derecha, 1, wx.EXPAND)
    return arriba


def _fila_cola(ventana, panel):
    # Traductores: título encima de la cola de reproducción; sin letra de acceso.
    titulo = wx.StaticText(panel, label=_("Cola de reproducción:"))
    fila = wx.BoxSizer(wx.HORIZONTAL)
    fila.Add(titulo, 0, wx.ALIGN_CENTER_VERTICAL)
    fila.AddStretchSpacer(1)
    fila.Add(ventana.btn_cola, 0, wx.ALIGN_CENTER_VERTICAL)
    return fila


def _achicar(ventana, lista, fila, piso):
    while (lista.GetMinSize().height > piso
           and ventana._panel.GetSizer().CalcMin().height
           > ventana.GetClientSize().height):
        ancho, alto = lista.GetMinSize()
        lista.SetMinSize((ancho, alto - fila))


def _achicar_listas(ventana):
    panel = getattr(ventana, "_panel", None)
    if panel is None or panel.GetSizer() is None:
        return
    fila = listas.alto_fila(ventana.lb_temas)
    _achicar(ventana, ventana.lb_temas, fila, fila)
    fila_cola = listas.alto_fila(ventana.lb_cola)
    _achicar(ventana, ventana.lb_cola, fila_cola,
             2 * fila_cola + 2 * ventana.lb_cola.FromDIP(4))
    panel.Layout()


def al_redimensionar(ventana, evento):
    evento.Skip()
    _achicar_listas(ventana)


def ajustar_minimo(ventana):
    """Deja el mínimo y achica Canciones y después la cola si falta alto."""
    panel = ventana._panel
    panel.Layout()
    ventana.banda.ajustar_textos()
    area = wx.Display().GetClientArea()
    ventana.SetMinSize((min(ventana.FromDIP(860), area.width),
                        min(ventana.FromDIP(700), area.height)))
    _achicar_listas(ventana)
    panel.Layout()
