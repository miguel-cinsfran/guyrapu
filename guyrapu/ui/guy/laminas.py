# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Las piezas pintadas del paisaje: dónde va cada una y su mapa al tamaño de la pantalla."""
import atexit
import logging
from pathlib import Path

import wx

logger = logging.getLogger(f"guyrapu.{__name__}")

CARPETA = Path(__file__).with_name("imagenes")
# El archivo de cada lámina mide el doble que su zona.
DOBLE = 2
NOMBRES = (
    "alta_amarillo_dia", "alta_amarillo_noche", "alta_blanco_dia",
    "alta_blanco_noche", "alta_rosa_dia", "alta_rosa_noche",
    "baja_amarillo_dia", "baja_amarillo_noche", "baja_blanco_dia",
    "baja_blanco_noche", "baja_rosa_dia", "baja_rosa_noche",
    "cobertera", "estrellas", "flor_amarillo", "flor_blanco", "flor_rosa",
    "luna", "luna_dorada",
    "nube_0_dia", "nube_0_noche", "nube_1_dia", "nube_1_noche",
    "nube_2_dia", "nube_2_noche",
    "plumon_0", "plumon_1", "plumon_2", "remera", "sol",
    "tierra_amarillo_dia", "tierra_amarillo_noche", "tierra_blanco_dia",
    "tierra_blanco_noche", "tierra_rosa_dia", "tierra_rosa_noche",
    "tormenta_0", "tormenta_1", "tormenta_2",
)
# (x, y, ancho, alto) de cada familia, en unidades de la escena.
ZONAS = {
    "tierra": (-18, 62, 236, 120), "alta": (112, -72, 170, 132),
    "baja": (-96, 112, 364, 88),
    "estrellas": (-18, -148, 236, 330), "sol": (-124, -124, 248, 248),
    "luna": (-120, -120, 240, 240),
    "nube_0": (-63, -55.4, 126, 75.6), "nube_1": (-46.5, -40.9, 93, 55.8),
    "plumon": (-8, -2, 16, 19), "remera": (-8, -2, 16, 52),
    "cobertera": (-8, -2, 16, 52),
    "flor": (-9, -9, 18, 18),
    "nube_2": (-37.5, -33, 75, 45), "tormenta": (-96, -84, 192, 116),
}
_escaladas, _mapas, _plumas, _fallidas, _flores = {}, {}, {}, set(), {}
# Las plumas son del motor de dibujo: soltarlas después de que se apaga tumba el proceso.
atexit.register(_plumas.clear)
# Lo que mide cada pluma sin escalar: (ancho, largo).
PLUMA = {"plumon": (12, 14), "remera": (12, 48), "cobertera": (12, 48)}


def zona(nombre):
    """La zona de la familia más larga que empieza como `nombre`."""
    return ZONAS[max((f for f in ZONAS if nombre.startswith(f)), key=len)]


def _anotar_falla(nombre, error):
    if nombre not in _fallidas:
        _fallidas.add(nombre)
        logger.warning("No se pudo leer la lámina %s: %s", nombre, str(error))


def _leer(nombre):
    try:
        # Sin LogNull, una lámina que falla deja un cuadro modal de wx.
        with wx.LogNull():
            imagen = wx.Image(
                str(CARPETA / f"{nombre}.webp"), wx.BITMAP_TYPE_WEBP)
        if not imagen.IsOk():
            raise ValueError("la imagen no es válida")
    except Exception as error:
        _anotar_falla(nombre, error)
        return None
    return imagen


def _transparente(ancho, alto):
    imagen = wx.Image(max(1, ancho), max(1, alto))
    imagen.InitAlpha()
    alfa = imagen.GetAlphaBuffer()
    alfa[:] = bytes(len(alfa))
    return imagen


def _escalada(nombre, pixeles):
    """La pieza al tamaño de la pantalla. Si cambia el tamaño, las viejas se sueltan."""
    if _escaladas.get("pixeles") != pixeles:
        _escaladas.clear()
        _mapas.clear()
        _escaladas["pixeles"] = pixeles
    if nombre not in _escaladas:
        _x, _y, ancho, alto = zona(nombre)
        medidas = (max(1, round(ancho * pixeles)),
                   max(1, round(alto * pixeles)))
        imagen = _leer(nombre)
        if imagen is None:
            _escaladas[nombre] = _transparente(*medidas)
        else:
            _escaladas[nombre] = imagen.Scale(
                *medidas, wx.IMAGE_QUALITY_HIGH)
    return _escaladas[nombre]


def flor(tamano):
    """La flor rosa al tamaño pedido, sin tocar las láminas del paisaje.

    Se lee una vez por tamaño; si no se puede leer devuelve None.
    """
    tamano = max(1, int(round(tamano)))
    if tamano not in _flores:
        imagen = _leer("flor_rosa")
        _flores[tamano] = (
            None if imagen is None
            else wx.Bitmap(imagen.Scale(
                tamano, tamano, wx.IMAGE_QUALITY_HIGH)))
    return _flores[tamano]


def pluma(gc, nombre, tono):
    """La pluma teñida, ya en el formato del dibujo, y su zona sin escalar."""
    clave = nombre, tono
    if clave not in _plumas:
        if nombre not in _escaladas:
            _x, _y, ancho, alto = zona(nombre)
            imagen = _leer(nombre)
            _escaladas[nombre] = (
                imagen if imagen is not None
                else _transparente(ancho * DOBLE, alto * DOBLE))
        c = wx.Colour(tono)
        _plumas[clave] = gc.CreateBitmap(wx.Bitmap(
            _escaladas[nombre].AdjustChannels(
                c.Red() / 255, c.Green() / 255, c.Blue() / 255, 1)))
    return _plumas[clave]


def mapa(nombre, pixeles, opacidad=1.0):
    """El mapa ya reducido: así cada cuadro solo lo copia y no lo vuelve a escalar."""
    clave = (nombre, round(pixeles, 3), round(opacidad * 16))
    if clave not in _mapas:
        im = _escalada(nombre, clave[1])
        if clave[2] >= 16:
            mapa_ = wx.Bitmap(im)
        else:
            mapa_ = wx.Bitmap(im.AdjustChannels(1, 1, 1, clave[2] / 16))
        _mapas[clave] = mapa_
    return _mapas[clave]
