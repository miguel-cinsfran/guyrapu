# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Menú Música de la barra principal."""

from __future__ import annotations

import wx

from guyrapu.core.idioma import _


def construir(frame, mb):
    m = wx.Menu()
    frame.mi_musica_ventana = m.Append(
        wx.ID_ANY, _("&Elegir música…") + frame._accel("musica_ventana"))
    m.AppendSeparator()
    frame.mi_musica_play = m.Append(
        wx.ID_ANY, _("Reproducir o &pausar") + frame._accel("musica_play"))
    frame.mi_musica_siguiente = m.Append(
        wx.ID_ANY, _("&Siguiente canción") + frame._accel("musica_siguiente"))
    frame.mi_musica_anterior = m.Append(
        wx.ID_ANY, _("Canción &anterior") + frame._accel("musica_anterior"))
    frame.mi_musica_vol_mas = m.Append(
        wx.ID_ANY, _("Subir &volumen") + frame._accel("musica_vol_mas"))
    frame.mi_musica_vol_menos = m.Append(
        wx.ID_ANY, _("&Bajar volumen") + frame._accel("musica_vol_menos"))
    frame.mi_musica_que_suena = m.Append(
        wx.ID_ANY, _("Anunciar &canción actual") + frame._accel("musica_que_suena"))
    frame.mi_musica_adelantar = m.Append(
        wx.ID_ANY, _("Avanzar 10 segu&ndos") + frame._accel("musica_adelantar"))
    frame.mi_musica_retroceder = m.Append(
        wx.ID_ANY, _("Re&troceder 10 segundos") + frame._accel("musica_retroceder"))
    m.AppendSeparator()
    frame.mi_musica_silenciar = m.AppendCheckItem(
        wx.ID_ANY, _("Silenciar &música") + frame._accel("musica_silenciar"))
    mi_detener = m.Append(
        wx.ID_ANY, _("&Detener música") + frame._accel("musica_detener"))
    frame.mi_musica_aleatorio = m.AppendCheckItem(
        wx.ID_ANY, _("&Orden aleatorio") + frame._accel("musica_aleatorio"))
    frame.mi_musica_aleatorio.Check(
        bool(frame._config.get("musica_aleatorio", False)))
    mi_repetir = m.Append(
        wx.ID_ANY, _("Cambiar &repetición") + frame._accel("musica_repetir"))
    mb.Append(m, _("&Música"))
    for item, accion in (
            (frame.mi_musica_ventana, "abrir_ventana"),
            (frame.mi_musica_play, "reproducir_o_pausar"),
            (frame.mi_musica_siguiente, "siguiente"),
            (frame.mi_musica_anterior, "anterior"),
            (frame.mi_musica_vol_mas, "subir_volumen"),
            (frame.mi_musica_vol_menos, "bajar_volumen"),
            (frame.mi_musica_que_suena, "que_suena"),
            (frame.mi_musica_adelantar, "adelantar"),
            (frame.mi_musica_retroceder, "retroceder"),
            (frame.mi_musica_silenciar, "alternar_silencio"),
            (mi_detener, "detener"),
            (frame.mi_musica_aleatorio, "alternar_aleatorio"),
            (mi_repetir, "ciclar_repetir")):
        frame._bind_menu(item, lambda a=accion: getattr(frame._musica, a)())
