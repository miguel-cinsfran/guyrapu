# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""El dibujo de Guy en un mapa de bits, con lo que recibe y sin conocer el botón."""
import wx

from guyrapu.ui.guy import escena, figura, pintor

# Desde cuántos trazos repetidos vale la pena guardarlos pintados.
CONVIENE = 20
COLOR_FOCO = "#EAF5F3"


class Dibujo:
    """Pinta la escena y la figura, y guarda los mapas del paisaje quieto."""

    def __init__(self):
        self.escenas = {}
        self._antes = self._base = None

    def _preparar_gc(self, gc, ancho, alto):
        e = ancho / figura.ANCHO
        gc.Scale(e, e)
        gc.Translate(-figura.IZQUIERDA,
                     alto / e - figura.ARRIBA - figura.ALTO)

    def pintar_escena(self, ancho, alto, par, desde, t, gran, fase,
                      color="rosa", otro=None, mudanza=0.0):
        cielo = escena.entre(desde or par, par, t)[0]
        mapa = wx.Bitmap(ancho, alto, 32)
        dc = wx.MemoryDC(mapa)
        dc.SetBackground(wx.Brush(cielo))
        dc.Clear()
        gc = wx.GraphicsContext.Create(dc)
        self._preparar_gc(gc, ancho, alto)
        pintor.pintar(gc, figura.fondo(
            par, desde, t, gran, fase, color, otro, mudanza))
        gc.Flush()
        del gc
        dc.SelectObject(wx.NullBitmap)
        return mapa

    def mapa_escena(self, ancho, alto, pose, par, desde, t, color, otro):
        gran = pose.get("gran", 0.0)
        mudanza = pose.get("mudanza", 0.0)
        if desde is None and gran <= 0 and not (0 < mudanza <= 1):
            clave = (par, color, ancho, alto)
            mapa = self.escenas.get(clave)
            if mapa is None:
                mapa = self.pintar_escena(
                    ancho, alto, par, None, 1.0, 0.0, 0.0,
                    color, None, 0.0)
                # Sin esto, cada ancho por el que pasa la ventana deja su mapa.
                self.escenas = {k: v for k, v in self.escenas.items()
                                if k[2:] == (ancho, alto)}
                self.escenas[clave] = mapa
            return mapa
        return self.pintar_escena(
            ancho, alto, par, desde, t, gran, pose.get("fase", 0.0),
            color, otro, mudanza)

    def _dibujar_anillo(self, dc, ancho, alto, grosor, radio):
        borde = wx.GraphicsContext.Create(dc)
        borde.SetPen(borde.CreatePen(
            wx.GraphicsPenInfo(COLOR_FOCO).Width(grosor)))
        borde.SetBrush(wx.TRANSPARENT_BRUSH)
        borde.DrawRoundedRectangle(
            grosor / 2, grosor / 2, ancho - grosor, alto - grosor, radio)
        borde.Flush()
        del borde

    def _pintar_guy(self, dc, mapa, fondo, trazos):
        """Pinta los trazos sobre el fondo, sin repetir los primeros si son los del cuadro anterior.

        Al hablar solo se mueve el pico: el cuerpo entero sale de `_base`.
        """
        antes = self._antes[1] if self._antes and self._antes[0] is fondo else ()
        iguales = next((i for i, (a, b) in enumerate(zip(antes, trazos)) if a is not b and a != b),
                       min(len(antes), len(trazos)))
        hechos = 0
        if self._base and self._base[0] is fondo and self._base[1] <= iguales:
            hechos = self._base[1]
            dc.DrawBitmap(self._base[2], 0, 0)
        else:
            self._base = None
        if iguales - hechos >= CONVIENE:
            self._pintar(dc, mapa, trazos[hechos:iguales])
            hechos = iguales
            dc.SelectObject(wx.NullBitmap)
            self._base = fondo, iguales, mapa.GetSubBitmap(wx.Rect(mapa.GetSize()))
            dc.SelectObject(mapa)
        self._pintar(dc, mapa, trazos[hechos:])
        self._antes = fondo, trazos

    def _pintar(self, dc, mapa, trazos):
        gc = wx.GraphicsContext.Create(dc)
        self._preparar_gc(gc, *mapa.GetSize())
        pintor.pintar(gc, trazos)
        gc.Flush()

    def dibujar_mapa(self, ancho, alto, pose, par, desde, t, color, otro,
                     con_foco, grosor, radio, con_guy=True):
        escena_mapa = self.mapa_escena(
            ancho, alto, pose, par, desde, t, color, otro)
        mapa = wx.Bitmap(ancho, alto, 32)
        dc = wx.MemoryDC(mapa)
        dc.DrawBitmap(escena_mapa, 0, 0)
        if con_guy:
            self._pintar_guy(dc, mapa, escena_mapa, figura.guy(
                pose, color, otro, par, desde, t, alto * figura.ANCHO / ancho))
            if con_foco:
                self._dibujar_anillo(dc, ancho, alto, grosor, radio)
        dc.SelectObject(wx.NullBitmap)
        return mapa
