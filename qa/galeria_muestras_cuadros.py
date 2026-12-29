# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Muestras del cuadro de mensaje propio, armadas como en sus pruebas."""

from __future__ import annotations

MUESTRAS = []


def _registrar(nombre, clase, variante, armar):
    MUESTRAS.append((nombre, clase, variante, armar))


def _pregunta_corta(datos):
    import wx

    from guyrapu.ui import cuadro_mensaje

    cuadro = cuadro_mensaje.CuadroMensaje(
        None, "¿Quieres continuar?", "Confirmar",
        wx.OK | wx.CANCEL | wx.ICON_QUESTION)
    cuadro.SetOKCancelLabels("&Sí", "&Cancelar")
    return cuadro


def _eliminar(datos):
    import wx

    from guyrapu.ui import cuadro_mensaje

    cuadro = cuadro_mensaje.CuadroMensaje(
        None,
        "¿Quieres eliminar la lista «Rock»? Esta acción no se puede "
        "deshacer.",
        "Música",
        wx.OK | wx.CANCEL | wx.CANCEL_DEFAULT | wx.ICON_WARNING
        | cuadro_mensaje.PELIGRO)
    cuadro.SetOKCancelLabels("&Eliminar", "&Cancelar")
    return cuadro


def _aviso_dos_parrafos(datos):
    import wx

    from guyrapu.ui import cuadro_mensaje

    cuadro = cuadro_mensaje.CuadroMensaje(
        None,
        "El directo terminó.\n\nSe guardó una copia del chat en la carpeta "
        "de datos.",
        "Directo finalizado", wx.OK | wx.ICON_INFORMATION)
    cuadro.SetOKLabel("&Aceptar")
    return cuadro


def _error_largo(datos):
    import wx

    from guyrapu.ui import cuadro_mensaje

    detalle = " ".join([
        "Comprueba que OBS esté abierto y que el servidor de OBS esté "
        "activo."] * 8)
    mensaje = (
        "No se pudo iniciar la transmisión porque OBS no respondió. "
        + detalle)
    cuadro = cuadro_mensaje.CuadroMensaje(
        None, mensaje, "Error de transmisión", wx.OK | wx.ICON_ERROR)
    cuadro.SetOKLabel("&Aceptar")
    return cuadro


_registrar("cuadro_pregunta_corta", "CuadroMensaje", "pregunta_corta",
           _pregunta_corta)
_registrar("cuadro_eliminar", "CuadroMensaje", "eliminar", _eliminar)
_registrar("cuadro_aviso_dos_parrafos", "CuadroMensaje",
           "aviso_dos_parrafos", _aviso_dos_parrafos)
_registrar("cuadro_error_largo", "CuadroMensaje", "error_largo",
           _error_largo)
