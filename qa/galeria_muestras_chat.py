# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Muestras de los cuadros que se abren desde la lista del chat.

Cada `armar(datos)` devuelve el cuadro ya construido sobre un chat vacío.
Los dobles y el aislamiento de archivos los pone quien llama.
"""

from __future__ import annotations

import logging
from unittest import mock

logger = logging.getLogger(__name__)

MUESTRAS = []


def _registrar(nombre, clase, variante, armar):
    MUESTRAS.append((nombre, clase, variante, armar))


def destruir(ventana):
    import wx
    try:
        ventana.Destroy()
        wx.SafeYield()
    except Exception as exc:
        logger.debug("No se pudo destruir la ventana: %s", exc)


def _acciones_chat(datos):
    import wx
    from guyrapu.ui import chat_acciones
    from guyrapu.ui.chat_vivo import ControladorChat

    padre = wx.Frame(None)
    datos.pila.callback(destruir, padre)
    lista = wx.ListBox(padre)
    chat = ControladorChat(
        lista, 500, activo=lambda: True,
        autor_oculto=lambda autor: False,
        formatear=lambda *a: "", al_superchat=lambda monto: None)
    return padre, chat_acciones.AccionesChat(
        lista, chat, mock.Mock(), {}, lambda: None, padre)


def _buscar_chat(datos):
    from guyrapu.ui import chat_buscar

    padre, acciones = _acciones_chat(datos)
    return chat_buscar.CuadroBuscarChat(padre, acciones)


def _participacion(datos):
    from guyrapu.ui import chat_participacion

    padre, acciones = _acciones_chat(datos)
    return chat_participacion.VentanaParticipacion(padre, acciones)


_registrar("participacion", "VentanaParticipacion", "con_datos", _participacion)
_registrar("buscar_chat", "CuadroBuscarChat", "con_datos", _buscar_chat)
