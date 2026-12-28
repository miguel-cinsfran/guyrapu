# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Lee la sección [guy] de config.ini.

Una sola razón para cambiar: qué valores de Guy se aceptan y cuáles caen a
los de fábrica. Puro, sin wx.
"""

from __future__ import annotations

from guyrapu.core.ini_tipado import leer_booleano, leer_entero, leer_texto

MODOS = ("todo", "al_tocar", "ninguno")


def _normalizar_modo(texto):
    valor = texto.lower()
    if valor not in MODOS:
        valor = MODOS[0]
    return valor


def opciones_guy(p) -> dict:
    """La sección [guy] como claves en memoria, con el prefijo guy_."""
    return {
        "guy_mostrar": leer_booleano(p, "guy", "mostrar"),
        "guy_movimientos": _normalizar_modo(
            leer_texto(p, "guy", "movimientos")),
        "guy_sonidos": _normalizar_modo(
            leer_texto(p, "guy", "sonidos")),
        "guy_anunciar": leer_booleano(p, "guy", "anunciar"),
        "guy_ambiente": leer_booleano(p, "guy", "ambiente"),
        "guy_volumen_ambiente": leer_entero(
            p, "guy", "volumen_ambiente", lo=0, hi=100),
    }
