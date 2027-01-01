# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La barra de estado nativa con el fondo, el texto y la línea de la ventana.

Windows dibuja la barra con su gris y pega el texto al borde. Se atiende su
dibujo propio sin reemplazar el control, porque NVDA+Fin lee sus cuatro
campos de ahí. Con contraste alto manda Windows y esta pieza no hace nada.
"""

from __future__ import annotations

import wx

from guyrapu.ui import riel_estado, tema
from guyrapu.ui.skin import letra, lienzo
from guyrapu.ui.tema import _T

_SANGRIA = 20
_HUECO = 2


def _dibujar(w, dc, _gc, tamano) -> None:
    dc.SetBackground(wx.Brush(_T.bg))
    dc.Clear()
    dc.SetPen(wx.Pen(_T.edge, 1))
    dc.DrawLine(0, 0, tamano.x, 0)
    dc.SetFont(letra.fuente(15))
    dc.SetTextForeground(_T.dim)
    dc.SetBackgroundMode(wx.TRANSPARENT)
    for indice in range(w.GetFieldsCount()):
        rect = w.GetFieldRect(indice)
        texto = w.GetStatusText(indice)
        if not texto or rect.width <= 0 or rect.height <= 0:
            continue
        margen = w.FromDIP(_SANGRIA if indice == 0 else _HUECO)
        disponible = max(0, rect.width - margen - w.FromDIP(_HUECO))
        texto = riel_estado.ajustar_texto(
            texto, lambda t: dc.GetTextExtent(t)[0], disponible)
        alto = dc.GetTextExtent(texto)[1]
        dc.DrawText(texto, rect.x + margen,
                    rect.y + max(0, (rect.height - alto) // 2))


def vestir(w) -> None:
    """Pinta la barra de estado nativa con los colores de la app."""
    if tema.ALTO_CONTRASTE:
        return
    lienzo.lienzo(w, lambda dc, gc, tamano: _dibujar(w, dc, gc, tamano))
