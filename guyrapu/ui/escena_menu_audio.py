# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Menú contextual de una fuente de la pestaña Audio del Panel de OBS."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _


def menu_de_audio(fila, silenciar, probar, filtros, escuchar):
    """Arma el menú de una fila con las acciones de la fuente de audio."""
    menu = wx.Menu()
    _agregar_silencio(menu, fila, silenciar)
    menu.AppendSeparator()
    for etiqueta, accion in _acciones_de_menu(probar, filtros, escuchar):
        _agregar_accion(menu, etiqueta, accion)
    return menu


def _acciones_de_menu(probar, filtros, escuchar):
    return ((_("&Probar nivel"), probar),
            (_("&Filtros…"), filtros),
            (_("&Escuchar"), escuchar))


def _agregar_silencio(menu, fila, silenciar):
    silencio = menu.AppendCheckItem(wx.NewIdRef(), _("Si&lenciar"))
    silencio.Check(bool(fila[1]))
    menu.Bind(wx.EVT_MENU,
              lambda evento: silenciar(evento.IsChecked()),
              id=silencio.GetId())


def _agregar_accion(menu, etiqueta, accion):
    identificador = wx.NewIdRef()
    menu.Append(identificador, etiqueta)
    menu.Bind(wx.EVT_MENU, lambda _evento: accion(), id=identificador)
