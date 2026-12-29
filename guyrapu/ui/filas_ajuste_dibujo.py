# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dibujo de las filas de ajuste y de sus superficies."""

from __future__ import annotations

import wx

from guyrapu.ui.filas_ajuste_fila import ALTO_MINIMO, MARGEN, MARGEN_FILA
from guyrapu.ui.skin import lienzo
from guyrapu.ui.tema import _T


def _rect_fila(fila):
    rects = [v.GetRect() for v in fila.windows
             if lienzo.sigue(v) and v.IsShown()]
    rects = [r for r in rects if r.width > 0 and r.height > 0]
    if not rects:
        return None
    return wx.Rect(
        min(r.x for r in rects), min(r.y for r in rects),
        max(r.x + r.width for r in rects) - min(r.x for r in rects),
        max(r.y + r.height for r in rects) - min(r.y for r in rects))


def _pintar_grupo(panel, gc, visibles, izquierda, derecha) -> None:
    d = panel.FromDIP
    cajas = []
    for fila, rect in visibles:
        extra = (max(d(ALTO_MINIMO), rect.height) - rect.height) // 2
        cajas.append((fila, rect.y - d(MARGEN_FILA) - extra,
                      rect.y + rect.height + d(MARGEN_FILA) + extra))
    if not cajas:
        return
    arriba, abajo = cajas[0][1], cajas[-1][2]
    lienzo.redondo(gc, izquierda, arriba, derecha - izquierda,
                   abajo - arriba, d(8), _T.field, _T.edge, d(1))
    gc.SetPen(wx.Pen(_T.edge, d(1)))
    for indice in range(1, len(cajas)):
        anterior, fila = cajas[indice - 1][0], cajas[indice][0]
        if (fila.kind == "boton" or (
                isinstance(anterior.control, wx.Slider)
                and isinstance(fila.control, wx.Slider))):
            continue
        y = (cajas[indice - 1][2] + cajas[indice][1]) / 2
        gc.StrokeLine(izquierda + d(MARGEN), y,
                      derecha - d(MARGEN), y)


def reserva_actual(panel) -> int:
    nativa = panel.GetSize().width - panel.GetClientSize().width
    return max(0, wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X) - nativa)


def pintar(panel, gc, estado) -> None:
    d = panel.FromDIP
    izquierda = d(MARGEN)
    derecha = panel.GetClientSize().width - d(MARGEN) - reserva_actual(panel)
    if derecha <= izquierda:
        return
    for grupo in estado.grupos:
        visibles = []
        for fila in grupo.filas:
            rect = _rect_fila(fila)
            if rect is not None:
                visibles.append((fila, rect))
        if visibles:
            _pintar_grupo(panel, gc, visibles, izquierda, derecha)
