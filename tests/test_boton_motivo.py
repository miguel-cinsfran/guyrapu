# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Botones con motivo: el rótulo de Windows entero y a la vista solo la acción.

Abre ventanas.
"""

import unittest
from unittest import mock

import wx

from guyrapu.ui import boton_motivo, iconos, paleta, tema
from guyrapu.ui.tema import _T
from tests.ventanas_prueba import app_de_prueba, destruir


def _capturar(control):
    ancho, alto = control.GetSize()
    bitmap = wx.Bitmap(max(1, ancho), max(1, alto))
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush(control.GetParent().GetBackgroundColour()))
    dc.Clear()
    dc.SetBackgroundMode(wx.TRANSPARENT)
    gc = wx.GraphicsContext.Create(dc)
    with mock.patch.object(wx, "GetMousePosition",
                           return_value=wx.Point(-10000, -10000)):
        control._pintar_skin(dc, gc, wx.Size(max(1, ancho), max(1, alto)))
    del gc
    dc.SelectObject(wx.NullBitmap)
    return bitmap.ConvertToImage()


def _tiene_color(imagen, color):
    buscado = (color.Red(), color.Green(), color.Blue())
    for y in range(imagen.GetHeight()):
        for x in range(imagen.GetWidth()):
            pixel = (imagen.GetRed(x, y), imagen.GetGreen(x, y),
                     imagen.GetBlue(x, y))
            if pixel == buscado:
                return True
    return False


class TestBotonMotivo(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.frame = wx.Frame(None)
        self.addCleanup(destruir, self.frame)
        self.panel = wx.Panel(self.frame)
        self.base = "&Recargar comentarios"
        self.motivo = ("falta la clave de API para leer comentarios. Escríbela "
                       "en Preferencias, categoría YouTube")

    def _boton(self):
        boton = wx.Button(self.panel, label=self.base, name="Recargar")
        self.addCleanup(destruir, boton)
        return boton

    def test_rotulo_de_windows_conserva_el_motivo_entero(self):
        boton = self._boton()
        boton_motivo.poner(boton, self.base, self.motivo)
        self.assertEqual(
            boton.GetLabel(),
            "&Recargar comentarios (falta la clave de API para leer comentarios. "
            "Escríbela en Preferencias, categoría YouTube)")
        self.assertEqual(boton.GetToolTipText(), self.motivo)
        self.assertEqual(getattr(boton, "_rotulo_visible", ""), self.base)
        self.assertTrue(boton.IsEnabled())

    def test_mide_lo_que_mide_la_accion_y_no_el_motivo(self):
        solo = self._boton()
        con_motivo = self._boton()
        boton_motivo.poner(solo, self.base, "")
        boton_motivo.poner(con_motivo, self.base, self.motivo)
        self.assertEqual(con_motivo.GetMinSize().width,
                         solo.GetMinSize().width)
        self.assertEqual(con_motivo.GetMaxSize().width,
                         solo.GetMinSize().width)
        completo = wx.Button(self.panel, label=con_motivo.GetLabel(),
                             name="Completo")
        self.addCleanup(destruir, completo)
        self.assertLess(con_motivo.GetMinSize().width,
                        completo.GetBestSize().width)

    def test_medir_boton_con_icono_conserva_lugar_y_ancho(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("con alto contraste dibuja Windows")
        sin_icono = self._boton()
        con_icono = self._boton()
        con_icono.SetBitmap(iconos.icono(
            "play", wx.Colour("white")))
        boton_motivo.poner(sin_icono, self.base, "")
        boton_motivo.poner(con_icono, self.base, "")
        ancho_sin = sin_icono.GetMinSize().width
        ancho_icono = con_icono.GetMinSize().width
        self.assertGreaterEqual(
            ancho_icono - ancho_sin,
            con_icono.GetBitmap().GetWidth() + con_icono.FromDIP(8))
        boton_motivo.poner(con_icono, self.base, self.motivo)
        self.assertEqual(con_icono.GetMinSize().width, ancho_icono)
        self.assertEqual(con_icono.GetMaxSize().width, ancho_icono)
        boton_motivo.poner(con_icono, self.base, "")
        self.assertEqual(con_icono.GetMinSize().width, ancho_icono)
        self.assertEqual(con_icono.GetMaxSize().width, ancho_icono)

    def test_medir_boton_respeta_el_ancho_de_la_accion(self):
        solo = self._boton()
        con_motivo = self._boton()
        boton_motivo.poner(solo, self.base, "")
        boton_motivo.poner(con_motivo, self.base, self.motivo)
        paleta.pintar_ventana(self.frame)
        self.assertEqual(con_motivo.GetMinSize().width,
                         solo.GetMinSize().width)
        self.assertEqual(con_motivo.GetMaxSize().width,
                         solo.GetMinSize().width)

    def test_p3_poner_marca_el_motivo_y_al_perderlo_repinta(self):
        boton = self._boton()
        boton_motivo.poner(boton, self.base, self.motivo)
        self.assertTrue(getattr(boton, "_con_motivo", False))
        self.assertEqual(getattr(boton, "_rotulo_visible", ""), self.base)
        with mock.patch.object(boton, "Refresh") as refrescar:
            boton_motivo.poner(boton, self.base, "")
        self.assertFalse(boton._con_motivo)
        self.assertEqual(getattr(boton, "_rotulo_visible", ""), "")
        refrescar.assert_called_once_with(False)

    def test_al_ir_se_el_motivo_vuelven_color_ancho_y_ayuda(self):
        if tema.ALTO_CONTRASTE:
            self.skipTest("con alto contraste dibuja Windows")
        boton = self._boton()
        boton_motivo.poner(boton, self.base, "")
        paleta.pintar_ventana(self.frame)
        self.frame.ShowWithoutActivating()
        self.frame.Layout()
        wx.Yield()
        ancho_antes = boton.GetSize().width
        boton_motivo.poner(boton, self.base, self.motivo)
        self.frame.Layout()
        wx.Yield()
        self.assertEqual(boton.GetSize().width, ancho_antes)
        self.assertTrue(_tiene_color(_capturar(boton), _T.dim))
        boton_motivo.poner(boton, self.base, "")
        self.frame.Layout()
        wx.Yield()
        self.assertEqual(boton.GetLabel(), self.base)
        self.assertEqual(getattr(boton, "_rotulo_visible", ""), "")
        self.assertEqual(boton.GetToolTipText(), "")
        self.assertEqual(boton.GetSize().width, ancho_antes)
        self.assertFalse(_tiene_color(_capturar(boton), _T.dim))

    def test_alto_contraste_muestra_la_accion_y_mide_como_sin_motivo(self):
        boton = self._boton()
        solo = self._boton()
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            boton_motivo.poner(solo, self.base, "")
            boton_motivo.poner(boton, self.base, self.motivo)
        self.assertEqual(boton.GetLabel(), self.base)
        self.assertEqual(getattr(boton, "_rotulo_visible", ""), self.base)
        self.assertEqual(boton.GetMinSize().width, solo.GetMinSize().width)
        self.assertEqual(boton.GetMaxSize().width, solo.GetMaxSize().width)
        self.assertEqual(boton.GetToolTipText(), self.motivo)
        self.assertEqual(
            boton.GetName(),
            "Recargar comentarios (falta la clave de API para leer comentarios. "
            "Escríbela en Preferencias, categoría YouTube)")
        self.assertTrue(boton.IsEnabled())


if __name__ == "__main__":
    unittest.main()
