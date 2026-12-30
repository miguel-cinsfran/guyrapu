# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Atajos globales de los comandos: Ctrl+Alt+Mayús más un número.

Se registran al arrancar, con la ventana principal abierta, y valen en
cualquier programa. Si otro programa ya usa uno, se dice una vez con su
nombre. El número se elige en cada comando.
"""

from __future__ import annotations

import wx

from guyrapu.ui import comandos_en_vivo, grupo_de_atajos

# Acciones de la botonera, en orden: el índice da el id y el número.
ORDEN = tuple(f"disparador_{numero}" for numero in range(1, 10))

# Base de los ids propios para `RegisterHotKey`, lejos de las otras áreas.
BASE_IDS = 0xB500


def combinacion_ctrl_alt_mayus_numero(
        texto: str | None) -> tuple[int, int] | None:
    """Traduce Ctrl+Alt+Mayús más un número a lo que pide `RegisterHotKey`.

    Devuelve `(wx.MOD_CONTROL | wx.MOD_ALT | wx.MOD_SHIFT, ord(dígito))`.
    Los tres modificadores valen en cualquier orden. Cualquier otra cosa da
    None.
    """
    partes = (texto or "").strip().lower().replace(" ", "").split("+")
    if len(partes) != 4:
        return None
    if set(partes[:3]) != {"ctrl", "alt", "shift"}:
        return None
    tecla = partes[3]
    if len(tecla) != 1 or not tecla.isascii() or not tecla.isdigit():
        return None
    if tecla == "0":
        return None
    return (wx.MOD_CONTROL | wx.MOD_ALT | wx.MOD_SHIFT, ord(tecla))


class BotoneraAtajos(grupo_de_atajos.GrupoDeAtajos):
    """Las nueve combinaciones globales que llaman a los comandos.

    `frame` es la ventana principal: de ella salen la ventana que registra
    las combinaciones y la instancia de comandos en vivo. Nunca lanza:
    registrar o soltar puede fallar y se informa con el aviso.
    """

    def __init__(self, frame) -> None:
        acciones = {
            accion: (lambda numero=numero:
                     comandos_en_vivo.disparar(frame, numero))
            for numero, accion in enumerate(ORDEN, start=1)}
        super().__init__(
            frame, acciones, ORDEN, BASE_IDS,
            combinacion_ctrl_alt_mayus_numero, self._textos,
            getattr(frame, "_config", {}))

    def _textos(self) -> dict:
        """Las nueve combinaciones, acción → texto guardado."""
        return {accion: f"ctrl+alt+shift+{numero}"
                for numero, accion in enumerate(ORDEN, start=1)}
