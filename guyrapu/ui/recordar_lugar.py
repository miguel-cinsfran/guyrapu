# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Recuerda el lugar y el tamaño de una ventana entre aperturas.

`poner` se llama antes de mostrarla; `guardar` al cerrarla. El tamaño se
guarda en píxeles independientes de la escala y la posición en píxeles de
pantalla, en la sección `[ventanas]` del `config.ini`.
"""

from __future__ import annotations

import configparser
import os

import wx

from guyrapu.core import config, diagnostico, lugar_ventana, paths

SECCION = lugar_ventana.SECCION
_VARS_SIN_LUGAR = ("GUYRAPU_QA_ANUNCIOS", "GUYRAPU_QA_ORDENES",
                   "GUYRAPU_QA_RESULTADOS", "GUYRAPU_SIN_LUGARES")
logger = diagnostico.obtener_logger(__name__)


def _bloqueado() -> bool:
    """En el banco, la galería o las pruebas no se toca el config.ini real."""
    return any(os.environ.get(variable) for variable in _VARS_SIN_LUGAR)


def _leer(clave: str) -> str:
    try:
        parser = configparser.ConfigParser(
            interpolation=None, default_section="__none__")
        parser.read(paths.config_ini(), encoding="utf-8")
        if not parser.has_option(SECCION, clave):
            return ""
        return (parser.get(SECCION, clave, fallback="") or "").strip()
    except Exception as error:
        logger.debug("no se pudo leer el lugar de %s: %s", clave, error)
        return ""


def _pantallas() -> list[lugar_ventana.Pantalla]:
    pantallas = []
    try:
        for indice in range(wx.Display.GetCount()):
            pantalla = wx.Display(indice)
            area = pantalla.GetClientArea()
            escala = float(pantalla.GetScaleFactor()) or 1.0
            pantallas.append(lugar_ventana.Pantalla(
                area.x, area.y, area.width, area.height, escala))
    except Exception as error:
        logger.debug("no se pudieron leer las pantallas: %s", error)
        return []
    return pantallas


def _alto_titulo() -> int:
    try:
        alto = wx.SystemSettings.GetMetric(wx.SYS_CAPTION_Y)
        if alto and alto > 0:
            return int(alto)
    except Exception as error:
        logger.debug("no se pudo medir la barra de título: %s", error)
    return 24


def _redimensionable(ventana) -> bool:
    try:
        return bool(ventana.GetWindowStyleFlag() & wx.RESIZE_BORDER)
    except Exception as error:
        logger.debug("no se pudo leer el estilo de la ventana: %s", error)
        return False


def _centrar(centrar) -> None:
    try:
        centrar()
    except Exception as error:
        logger.debug("no se pudo centrar la ventana: %s", error)


def _fijar_normal(ventana) -> None:
    try:
        pos = ventana.GetPosition()
        tamano = ventana.GetSize()
        ventana._lugar_normal = (
            int(pos.x), int(pos.y), int(tamano.width), int(tamano.height))
    except Exception as error:
        logger.debug("no se pudo anotar el rectángulo normal: %s", error)


def _pantalla_de_ventana(ventana, pantallas):
    if not pantallas:
        return None
    try:
        indice = wx.Display.GetFromWindow(ventana)
        if 0 <= indice < len(pantallas):
            return pantallas[indice]
    except Exception as error:
        logger.debug("no se pudo saber la pantalla de la ventana: %s", error)
    return pantallas[0]


def _encajar_en(ventana, pantalla) -> None:
    if pantalla is None:
        return
    try:
        pos = ventana.GetPosition()
        tamano = ventana.GetSize()
        x = min(max(pos.x, pantalla.x),
                pantalla.x + pantalla.ancho - tamano.width)
        y = min(max(pos.y, pantalla.y),
                pantalla.y + pantalla.alto - tamano.height)
        ventana.SetPosition((x, y))
    except Exception as error:
        logger.debug("no se pudo encajar la ventana en la pantalla: %s", error)


def _centrar_con_tamano(ventana, lugar, centrar, redimensionable):
    pantallas = _pantallas()
    pantalla = _pantalla_de_ventana(ventana, pantallas)
    if pantalla is not None:
        escala = pantalla.escala if pantalla.escala > 0 else 1.0
        ancho = min(max(1, round(lugar.ancho * escala)), pantalla.ancho)
        alto = min(max(1, round(lugar.alto * escala)), pantalla.alto)
        if redimensionable:
            ventana.SetSize((ancho, alto))
    _centrar(centrar)
    _encajar_en(ventana, pantalla)


def _aplicar(ventana, rect, redimensionable) -> None:
    x, y, ancho, alto = rect
    if redimensionable:
        ventana.SetSize((ancho, alto))
    ventana.SetPosition((x, y))


def _restaurar(ventana, clave, centrar) -> None:
    redimensionable = _redimensionable(ventana)
    lugar = lugar_ventana.leer(_leer(clave))
    if lugar is None:
        _centrar(centrar)
        _fijar_normal(ventana)
        return
    if not redimensionable:
        tamano = ventana.ToDIP(ventana.GetSize())
        lugar = lugar_ventana.Lugar(
            lugar.x, lugar.y, int(tamano.width), int(tamano.height), False)
    rect = lugar_ventana.acomodar(lugar, _pantallas(), _alto_titulo())
    if rect is None:
        _centrar_con_tamano(ventana, lugar, centrar, redimensionable)
    else:
        _aplicar(ventana, rect, redimensionable)
    _fijar_normal(ventana)
    if redimensionable and lugar.maximizada:
        try:
            ventana.Maximize()
        except Exception as error:
            logger.debug("no se pudo maximizar la ventana: %s", error)


def _al_moverse(ventana, evento) -> None:
    try:
        if not ventana.IsIconized() and not ventana.IsMaximized():
            tamano = ventana.GetSize()
            if tamano.width > 0 and tamano.height > 0:
                _fijar_normal(ventana)
    except Exception as error:
        logger.debug("no se pudo seguir el lugar de la ventana: %s", error)
    evento.Skip()


def _al_mostrar(ventana, clave, evento) -> None:
    try:
        if not evento.IsShown():
            guardar(ventana, clave)
    except Exception as error:
        logger.debug("no se pudo guardar el lugar al ocultarse: %s", error)
    evento.Skip()


def _seguir(ventana, clave) -> None:
    ventana.Bind(wx.EVT_MOVE,
                 lambda evento: _al_moverse(ventana, evento))
    ventana.Bind(wx.EVT_SIZE,
                 lambda evento: _al_moverse(ventana, evento))
    if isinstance(ventana, wx.Dialog):
        ventana.Bind(
            wx.EVT_SHOW,
            lambda evento: _al_mostrar(ventana, clave, evento))


def _texto_actual(ventana) -> str:
    normal = getattr(ventana, "_lugar_normal", None)
    if normal is None:
        pos = ventana.GetPosition()
        tamano = ventana.GetSize()
        normal = (pos.x, pos.y, tamano.width, tamano.height)
    x, y, ancho, alto = normal
    dip = ventana.ToDIP(wx.Size(int(ancho), int(alto)))
    maximizada = (bool(ventana.IsMaximized())
                  and not bool(ventana.IsIconized()))
    if not _redimensionable(ventana):
        maximizada = False
    return lugar_ventana.escribir(lugar_ventana.Lugar(
        int(x), int(y), int(dip.width), int(dip.height), maximizada))


def poner(ventana, clave: str, centrar) -> None:
    """Restaura el lugar guardado antes de mostrar la ventana, o centra."""
    if _bloqueado() or not isinstance(ventana, wx.Window):
        _centrar(centrar)
        return
    try:
        ventana._lugar_clave = clave
        ventana._lugar_normal = None
        ventana._lugar_base = None
        ventana._lugar_guardado = False
        _restaurar(ventana, clave, centrar)
        _seguir(ventana, clave)
        ventana._lugar_base = _texto_actual(ventana)
    except Exception as error:
        logger.debug("no se pudo recordar el lugar de %s: %s", clave, error)
        _centrar(centrar)


def guardar(ventana, clave: str | None = None) -> None:
    """Guarda el lugar al cerrar, una vez y solo si cambió. Nunca lanza."""
    if _bloqueado() or not isinstance(ventana, wx.Window):
        return
    if clave is None:
        clave = getattr(ventana, "_lugar_clave", None)
    if not clave or getattr(ventana, "_lugar_guardado", False):
        return
    try:
        if not ventana:
            return
        texto = _texto_actual(ventana)
        if texto == getattr(ventana, "_lugar_base", None):
            return
        ventana._lugar_guardado = True
        ventana._lugar_base = texto
        config.guardar_opcion(paths.config_ini(), SECCION, clave, texto)
    except Exception as error:
        logger.debug("no se pudo guardar el lugar de %s: %s", clave, error)
