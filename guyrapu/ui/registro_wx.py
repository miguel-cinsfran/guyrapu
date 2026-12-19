# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Reenvío del registro de wx al registro de Guyrapu."""

import wx

from guyrapu.core import diagnostico

# El nombre fija el logger de gui: los mensajes de wx siguen saliendo por él.
logger = diagnostico.obtener_logger("guyrapu.ui.gui")


class _LogWx(wx.Log):
    """Reenvia el log de wx al logger del modulo sin recortar el texto."""

    def DoLogRecord(self, level, msg, info):
        # Mensaje entero, sin recortar: es lo unico para diagnosticar
        if level in (wx.LOG_FatalError, wx.LOG_Error, wx.LOG_Warning):
            logger.warning("wx: %s", msg)
        else:
            logger.debug("wx: %s", msg)
