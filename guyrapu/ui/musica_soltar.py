# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Soltar archivos en la ventana de música y pegarlos con Ctrl+V.

Las dos entradas llaman a `agregar_rutas`: lee las rutas en un hilo, con
`archivos_sueltos`, y vuelve por `wx.CallAfter` al control, que es quien
agrega y avisa. La ventana puede cerrarse mientras tanto sin perder nada.
"""

from __future__ import annotations

import wx

from guyrapu.core import diagnostico
from guyrapu.music import archivos_sueltos

logger = diagnostico.obtener_logger(__name__)


class _SoltarArchivos(wx.FileDropTarget):
    """Recibe lo soltado sobre un control de la ventana."""

    def __init__(self, control, biblioteca_de):
        super().__init__()
        self._control = control
        self._biblioteca_de = biblioteca_de

    def OnDropFiles(self, x, y, filenames):
        agregar_rutas(self._control, filenames, self._biblioteca_de())
        return True


def instalar(ventana, control, biblioteca_de) -> None:
    """Acepta archivos en la ventana y en cada control que tiene dentro.

    Windows entrega lo soltado al control que está bajo el ratón, y una lista
    no reenvía al padre: por eso cada control lleva su propio destino. El
    Ctrl+V se atiende con la tecla de la ventana. `biblioteca_de` da el índice
    de la ventana, que se lee en el hilo de la interfaz.
    """
    for control_hijo in _con_descendientes(ventana):
        control_hijo.SetDropTarget(_SoltarArchivos(control, biblioteca_de))
    ventana.Bind(wx.EVT_CHAR_HOOK, lambda evento: _tecla(
        control, biblioteca_de, evento))


def agregar_rutas(control, rutas, biblioteca) -> None:
    """Suma al final de la cola el audio de esas rutas, sin trabar la ventana."""
    diagnostico.crear_hilo(
        _leer_y_agregar, "musica-sueltos",
        args=(control, tuple(rutas), biblioteca)).start()


def _leer_y_agregar(control, rutas, biblioteca) -> None:
    try:
        audio = archivos_sueltos.audio_de_rutas(rutas)
        temas = control.temas_de_archivos(audio, biblioteca) if audio else ()
    except Exception:
        # Si la lectura falla entera, el usuario lo oye igual: no queda callado.
        logger.exception("No se pudieron leer los archivos soltados")
        temas = ()
    if temas:
        wx.CallAfter(control.agregar_al_final, temas)
    else:
        wx.CallAfter(control.avisar_sin_audio)


def _tecla(control, biblioteca_de, evento):
    """Ctrl+V con archivos en el portapapeles los agrega; el resto pasa igual.

    En un campo de escribir no se toca, así el texto sigue pegándose ahí.
    """
    if (evento.GetKeyCode() == ord("V") and evento.ControlDown()
            and not evento.AltDown() and not evento.ShiftDown()
            and not isinstance(wx.Window.FindFocus(), wx.TextCtrl)):
        archivos = _archivos_del_portapapeles()
        if archivos:
            agregar_rutas(control, archivos, biblioteca_de())
            return
    evento.Skip()


def _archivos_del_portapapeles() -> list[str]:
    portapapeles = wx.TheClipboard
    if not portapapeles.Open():
        return []
    try:
        if not portapapeles.IsSupported(wx.DataFormat(wx.DF_FILENAME)):
            return []
        datos = wx.FileDataObject()
        if not portapapeles.GetData(datos):
            return []
        return list(datos.GetFilenames())
    finally:
        portapapeles.Close()


def _con_descendientes(ventana):
    pendientes = [ventana]
    while pendientes:
        control = pendientes.pop()
        yield control
        pendientes.extend(control.GetChildren())
