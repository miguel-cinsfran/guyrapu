# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Dibujo de las filas de ajuste y de sus superficies."""

from __future__ import annotations

import wx

from guyrapu.ui import filas_ajuste_aire
from guyrapu.ui.filas_ajuste_fila import MARGEN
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


def _filas_visibles(grupo):
    return [fila for fila in grupo.filas if _rect_fila(fila) is not None]


def rect_superficie(panel, estado, grupo):
    """El rectángulo de la superficie de un grupo, en coordenadas del panel."""
    d = panel.FromDIP
    izquierda = d(estado.margen)
    derecha = (panel.GetClientSize().width - d(estado.margen)
               - reserva_actual(panel))
    if derecha <= izquierda:
        return None
    cajas = []
    for fila in _filas_visibles(grupo):
        posicion = fila.row_sizer.GetPosition()
        tamano = fila.row_sizer.GetSize()
        cajas.append((posicion.y, posicion.y + tamano.height))
    if not cajas:
        return None
    arriba = min(caja[0] for caja in cajas)
    abajo = max(caja[1] for caja in cajas)
    return wx.Rect(izquierda, arriba, derecha - izquierda, abajo - arriba)


def _pintar_grupo(panel, gc, visibles, superficie) -> None:
    if superficie is None:
        return
    d = panel.FromDIP
    cajas = []
    for fila in visibles:
        posicion = fila.row_sizer.GetPosition()
        tamano = fila.row_sizer.GetSize()
        cajas.append((fila, posicion.y, posicion.y + tamano.height))
    if not cajas:
        return
    izquierda = superficie.x
    derecha = superficie.x + superficie.width
    arriba = superficie.y
    abajo = superficie.y + superficie.height
    lienzo.redondo(gc, izquierda, arriba, derecha - izquierda,
                   abajo - arriba, d(8), _T.field, _T.edge, d(1))
    gc.SetPen(wx.Pen(_T.edge, d(1)))
    for indice in range(1, len(cajas)):
        anterior, fila = cajas[indice - 1][0], cajas[indice][0]
        if not filas_ajuste_aire.hay_linea(
                anterior.kind, fila.kind,
                anterior_deslizador=isinstance(anterior.control, wx.Slider),
                actual_deslizador=isinstance(fila.control, wx.Slider)):
            continue
        y = (cajas[indice - 1][2] + cajas[indice][1]) / 2
        gc.StrokeLine(izquierda + d(MARGEN), y,
                      derecha - d(MARGEN), y)


def reserva_actual(panel) -> int:
    if not isinstance(panel, wx.ScrolledWindow):
        return 0
    nativa = panel.GetSize().width - panel.GetClientSize().width
    return max(0, wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X) - nativa)


def pintar(panel, gc, estado) -> None:
    for grupo in estado.grupos:
        superficie = rect_superficie(panel, estado, grupo)
        if superficie is None:
            continue
        visibles = _filas_visibles(grupo)
        if visibles:
            _pintar_grupo(panel, gc, visibles, superficie)
