# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La letra de la interfaz: Atkinson Hyperlegible Next, con la de Windows de respaldo."""

from __future__ import annotations

import atexit
import wx

from guyrapu.core import diagnostico, rutas_letra

logger = diagnostico.obtener_logger(__name__)

NOMBRE_LETRA = " ".join(("Atkinson", "Hyperlegible", "Next"))
_ARCHIVOS = (
    "AtkinsonHyperlegibleNext-Regular.ttf",
    "AtkinsonHyperlegibleNext-Bold.ttf",
)

_registrada = False
_cargada = False
_fuentes = {}
atexit.register(_fuentes.clear)


def _cargar() -> bool:
    """Registra los dos archivos una sola vez por proceso."""
    global _registrada, _cargada
    if _registrada:
        return _cargada
    _registrada = True
    carpeta = rutas_letra.carpeta_letra()
    cargada = True
    for nombre in _ARCHIVOS:
        ruta = carpeta / nombre
        try:
            if not ruta.is_file():
                cargada = False
                logger.warning(
                    "No se pudo cargar la letra %s; no existe.", ruta)
                continue
            if not wx.Font.AddPrivateFont(str(ruta)):
                cargada = False
                logger.warning(
                    "No se pudo cargar la letra %s; se usa la de Windows.",
                    ruta)
        except Exception as exc:
            cargada = False
            logger.warning("No se pudo cargar la letra %s: %s", ruta, exc)
    _cargada = cargada
    return _cargada


def _sistema():
    """Los puntos de la letra de Windows y el factor con que crece la nuestra."""
    fuente_sistema = wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT)
    puntos = fuente_sistema.GetFractionalPointSize()
    return fuente_sistema, puntos, max(1.0, puntos / 9.0)


def fuente(pixeles, negrita=False):
    """La letra a `pixeles` de escala 100 %, en puntos que siguen la pantalla.

    Si el usuario agrandó la letra de Windows, crece en proporción. Si los
    archivos no se pudieron cargar, devuelve la letra del sistema.
    """
    cargada = _cargar()
    de_sistema, puntos, factor = _sistema()
    clave = (pixeles, bool(negrita), puntos)
    if clave in _fuentes:
        return _fuentes[clave]
    if not cargada:
        _fuentes[clave] = de_sistema.Bold() if negrita else de_sistema
        return _fuentes[clave]
    tamano = pixeles * 0.75 * factor
    fuente_nueva = wx.Font(
        wx.FontInfo(tamano).FaceName(NOMBRE_LETRA)
        .Weight(700 if negrita else 400))
    if not fuente_nueva.IsOk():
        fuente_nueva = de_sistema.Bold() if negrita else de_sistema
    _fuentes[clave] = fuente_nueva
    return fuente_nueva


def fuente_en_puntos(puntos, negrita=False):
    """La letra nueva con los puntos elegidos, para el chat y los comentarios."""
    if _cargar():
        fuente_nueva = wx.Font(
            wx.FontInfo(float(puntos)).FaceName(NOMBRE_LETRA)
            .Weight(700 if negrita else 400))
        if fuente_nueva.IsOk():
            return fuente_nueva
    de_sistema = wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT)
    de_sistema.SetFractionalPointSize(float(puntos))
    return de_sistema.Bold() if negrita else de_sistema
