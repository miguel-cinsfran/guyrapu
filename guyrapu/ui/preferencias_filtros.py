# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Página Filtros del diálogo de Preferencias.

Dueña de sus controles y de su guardado propio. El diálogo la construye por
composición y le pide `guardar()`.
"""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _
from guyrapu.core.ini_tipado import separar_por_comas
from guyrapu.ui import formulario
from guyrapu.ui.preferencias_comun import ANCHO_NOTA, crear_panel, fila_label
from guyrapu.ui.tema import _T, _pintar


def separar_filtros(texto) -> list:
    """Elementos del campo, escritos con comas o en renglones separados."""
    unido = ",".join(str(texto or "").splitlines())
    return [parte.strip() for parte in unido.split(",") if parte.strip()]


class PaginaFiltros:
    """Página Filtros: palabras y usuarios que no se leen."""

    def __init__(self, config):
        self._config = config

    def construir(self, parent):
        p = crear_panel(parent, "PagFiltros")
        vs = wx.BoxSizer(wx.VERTICAL)
        self._nota(p, vs)
        self.txt_palabras = self._campo(
            p, vs, _("&Palabras silenciadas, una por renglón:"),
            _("Palabras silenciadas, una por renglón"),
            self._config.get("palabras_silenciadas", []))
        self.txt_usuarios = self._campo(
            p, vs, _("&Usuarios silenciados, uno por renglón:"),
            _("Usuarios silenciados, uno por renglón"),
            self._config.get("usuarios_silenciados", []))
        formulario.armar_pagina(p, vs)
        return p

    def _nota(self, p, vs):
        nota = wx.StaticText(p, label=_(
            "Estos filtros ocultan y no leen los mensajes que contengan esas "
            "palabras o de esos usuarios. Se aplican a partir del próximo mensaje."),
            name="NotaFiltros")
        _pintar(nota, fg=_T.dim)
        nota.Wrap(ANCHO_NOTA)
        formulario.agregar_nota(vs, nota)

    def _campo(self, p, vs, rotulo_texto, nombre, valores):
        rotulo = fila_label(p, rotulo_texto)
        campo = wx.TextCtrl(
            p, value="\n".join(valores), style=wx.TE_MULTILINE,
            name=nombre)
        campo.SetMinSize((-1, 5 * campo.GetCharHeight() + 8))
        campo.Bind(wx.EVT_KEY_DOWN, lambda evento, c=campo:
                   self._tecla_tab(evento, c))
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(campo, 0, wx.EXPAND)
        formulario.agregar_fila(vs, rotulo, sizer, apilada=True)
        return campo

    def _tecla_tab(self, evento, control):
        if evento.GetKeyCode() != wx.WXK_TAB:
            evento.Skip()
            return
        direccion = (wx.NavigationKeyEvent.IsBackward if evento.ShiftDown()
                     else wx.NavigationKeyEvent.IsForward)
        control.Navigate(direccion)

    def guardar(self, fijar, en_memoria):
        palabras = ", ".join(separar_filtros(self.txt_palabras.GetValue()))
        fijar("filtros", "palabras_silenciadas", palabras)
        en_memoria["palabras_silenciadas"] = separar_por_comas(palabras)
        usuarios = ", ".join(separar_filtros(self.txt_usuarios.GetValue()))
        fijar("filtros", "usuarios_silenciados", usuarios)
        en_memoria["usuarios_silenciados"] = separar_por_comas(usuarios)
