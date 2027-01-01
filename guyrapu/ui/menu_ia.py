# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Menú Inteligencia artificial de la barra principal.

Qué comandos de IA tiene la barra y qué ventana o consulta abre cada uno.
"""

import wx

from guyrapu.core.idioma import _


def construir(frame, mb):
    m = wx.Menu()
    mi_ia = m.Append(
        wx.ID_ANY,
        _("Preguntar a la &IA sobre la imagen…") + frame._accel("preguntar_ia"))
    mi_rapida = m.Append(
        wx.ID_ANY,
        _("Consul&ta rápida a la IA") + frame._accel("consulta_rapida_ia"))
    mb.Append(m, _("Inteligencia arti&ficial"))
    frame._bind_menu(mi_ia, abrir_ia, frame)
    frame._bind_menu(mi_rapida, consulta_rapida, frame)


def abrir_ia(frame):
    from guyrapu.ui import ia_ventana
    ia_ventana.abrir_ventana(frame)


def consulta_rapida(frame):
    from guyrapu.ui import ia_consulta_rapida
    ia_consulta_rapida.consultar(frame)
