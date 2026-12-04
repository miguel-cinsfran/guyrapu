# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Enciende y apaga el canal local de las aplicaciones de IA.

Una sola razón para cambiar: cómo se ata el canal a la ventana y cómo se
pasa cada pedido al hilo de la interfaz. No dibuja nada.
"""

from __future__ import annotations

import threading
import time

import wx

from guyrapu.core import config
from guyrapu.core import config_mcp
from guyrapu.core import idioma
from guyrapu.core.idioma import _
from guyrapu.mcp import atender
from guyrapu.mcp import herramientas
from guyrapu.mcp import puerta
from guyrapu.mcp.canal import Canal
from guyrapu.ui.accesibilidad import anunciar_con_sonido


def _primera_linea(error):
    lineas = str(error).splitlines()
    return lineas[0] if lineas else repr(error)


def encender(frame):
    """Empieza a escuchar a la IA si la configuración lo permite."""
    if not config_mcp.activo():
        return
    clave = puerta.nueva_clave()
    canal = Canal(_despachar, clave)
    try:
        puerto = canal.iniciar()
        puerta.escribir(puerto, clave)
    except OSError as error:
        canal.detener()
        anunciar_con_sonido(
            _("No se pudo abrir la conexión para aplicaciones de IA: "
              "{motivo}.").format(motivo=_primera_linea(error)),
            "error")
        return
    frame._mcp = (canal, clave)


def apagar(frame):
    """Deja de escuchar y borra la puerta propia."""
    estado = vars(frame).get("_mcp")
    if estado is None:
        return
    canal, clave = estado
    canal.detener()
    puerta.borrar_si_es(clave)
    frame._mcp = None


def sincronizar(frame):
    """Abre o cierra el canal si `[mcp] activo` ya no coincide con su estado."""
    encendido = vars(frame).get("_mcp") is not None
    if config_mcp.activo():
        if not encendido:
            encender(frame)
    elif encendido:
        apagar(frame)


def _en_hilo_de_trabajo(nombre):
    entrada = herramientas.buscar(nombre)
    return entrada is not None and \
        entrada.get("hilo") == herramientas.HILO_TRABAJO


def _avisar(frase):
    anunciar_con_sonido(frase, "aviso")


def _atender(pedido, plazo):
    return atender.atender(
        pedido,
        {
            "version": config.APP_VERSION,
            "idioma": idioma.idioma_actual() or idioma.IDIOMA_ORIGINAL,
            "avisar": _avisar,
        },
        solo_mirar=config_mcp.solo_mirar,
        plazo=plazo,
    )


def _despachar(pedido, plazo):
    if _en_hilo_de_trabajo(pedido.get("tool")):
        return _atender(pedido, plazo)
    resultado = {}
    listo = threading.Event()

    def _correr():
        try:
            resultado["valor"] = _atender(pedido, plazo)
        finally:
            listo.set()

    wx.CallAfter(_correr)
    restante = plazo - time.monotonic()
    if restante <= 0 or not listo.wait(restante):
        return None
    return resultado.get("valor")
