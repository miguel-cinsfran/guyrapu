# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del formato de los cuadros de solo lectura con un control real."""

from __future__ import annotations

import ctypes
import unittest
from ctypes import wintypes
from unittest import mock

import wx

from guyrapu.capture import metadatos
from guyrapu.ui import tema, texto_vestido
from guyrapu.ui.skin import letra
from guyrapu.ui.tema import _T
from tests.ventanas_prueba import app_de_prueba, destruir

_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.SendMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p]
_USER32.SendMessageW.restype = ctypes.c_ssize_t

_EM_GETPARAFORMAT = 0x0400 + 61
_PFM_SPACEAFTER = 0x00000080
_PFM_LINESPACING = 0x00000100
_PFM_SPACEBEFORE = 0x00000040


class _ParaFormat2(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("dwMask", wintypes.DWORD),
        ("wNumbering", wintypes.WORD),
        ("wEffects", wintypes.WORD),
        ("dxStartIndent", wintypes.LONG),
        ("dxRightIndent", wintypes.LONG),
        ("dxOffset", wintypes.LONG),
        ("wAlignment", wintypes.WORD),
        ("cTabCount", ctypes.c_short),
        ("rgxTabs", wintypes.LONG * 32),
        ("dySpaceBefore", wintypes.LONG),
        ("dySpaceAfter", wintypes.LONG),
        ("dyLineSpacing", wintypes.LONG),
        ("sStyle", ctypes.c_short),
        ("bLineSpacingRule", ctypes.c_ubyte),
        ("bOutlineLevel", ctypes.c_ubyte),
        ("wShadingWeight", wintypes.WORD),
        ("wShadingStyle", wintypes.WORD),
        ("wNumberingStart", wintypes.WORD),
        ("wNumberingStyle", wintypes.WORD),
        ("wNumberingTab", wintypes.WORD),
        ("wBorderSpace", wintypes.WORD),
        ("wBorderWidth", wintypes.WORD),
        ("wBorders", wintypes.WORD),
    ]


class TestTextoVestido(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.ventana = wx.Frame(None)
        self.addCleanup(destruir, self.ventana)
        self.control = wx.TextCtrl(
            self.ventana, value="",
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2,
            name="Prueba")
        self.addCleanup(destruir, self.control)

    def _atributo(self, posicion):
        atributo = wx.TextAttr()
        self.assertTrue(self.control.GetStyle(posicion, atributo))
        return atributo

    def _parrafo(self, inicio=0, fin=None):
        if fin is None:
            fin = len(self.control.GetValue())
        self.control.SetSelection(inicio, fin)
        formato = _ParaFormat2()
        formato.cbSize = ctypes.sizeof(formato)
        formato.dwMask = _PFM_LINESPACING | _PFM_SPACEAFTER
        _USER32.SendMessageW(
            self.control.GetHandle(), _EM_GETPARAFORMAT, 0,
            ctypes.addressof(formato))
        self.control.SetInsertionPoint(0)
        return formato

    def _letra(self, atributo, pixeles, negrita):
        esperada = letra.fuente(pixeles, negrita)
        self.assertAlmostEqual(
            atributo.GetFont().GetFractionalPointSize(),
            esperada.GetFractionalPointSize(), places=1)
        self.assertEqual(
            atributo.GetFont().GetNumericWeight() > 500, negrita)

    def test_estado_pone_la_primera_frase_en_grande_y_el_resto_abajo(self):
        texto = ("Hay una versión nueva, la 3.1.0. La instalada es la 3.0.0. "
                 "La descarga pesa 12 MB.")
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            texto_vestido.estado(self.control, texto)
        principal = "Hay una versión nueva, la 3.1.0."
        visible = f"{principal}\nLa instalada es la 3.0.0. La descarga pesa 12 MB."
        self.assertEqual(self.control.GetValue(), visible)
        self.assertEqual(self.control.GetValue().split(), texto.split())
        primero = self._atributo(0)
        self._letra(primero, 24, True)
        self.assertEqual(primero.GetTextColour(), _T.text)
        resto = self._atributo(len(principal) + 1)
        self._letra(resto, 16, False)
        self.assertEqual(resto.GetTextColour(), _T.dim)
        self.assertEqual(self.control.GetInsertionPoint(), 0)
        self.assertEqual(self.control.GetSelection(), (0, 0))

    def test_tramos_de_estado_usan_la_misma_particion_y_las_mismas_letras(
            self):
        from guyrapu.ui import texto_de_cuadro

        texto = ("Hay una versión nueva, la 3.1.0. La instalada es la 3.0.0. "
                 "La descarga pesa 12 MB.")
        principal, resto = texto_de_cuadro.partir(texto)
        tramos = texto_vestido.tramos_de_estado(texto)
        self.assertEqual([trozo for trozo, _fuente in tramos],
                         [principal, resto])
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            texto_vestido.estado(self.control, texto)
        self._letra(self._atributo(0), 24, True)
        self._letra(self._atributo(len(principal) + 1), 16, False)
        self.assertAlmostEqual(
            tramos[0][1].GetFractionalPointSize(),
            self._atributo(0).GetFont().GetFractionalPointSize(), places=1)
        self.assertEqual(tramos[0][1].GetNumericWeight() > 500, True)
        self.assertAlmostEqual(
            tramos[1][1].GetFractionalPointSize(),
            self._atributo(len(principal) + 1).GetFont()
            .GetFractionalPointSize(), places=1)
        self.assertEqual(tramos[1][1].GetNumericWeight() > 500, False)
        una = texto_vestido.tramos_de_estado("Una sola frase.")
        self.assertEqual([trozo for trozo, _fuente in una],
                         ["Una sola frase."])
        self.assertTrue(una[0][1].GetNumericWeight() > 500)
        larga = "a" * 145 + "."
        otro = texto_vestido.tramos_de_estado(larga)
        self.assertEqual([trozo for trozo, _fuente in otro], [larga])
        self.assertFalse(otro[0][1].GetNumericWeight() > 500)
        vacio = texto_vestido.tramos_de_estado("")
        self.assertEqual([trozo for trozo, _fuente in vacio], [""])

    def test_p8_estado_deja_doce_pixeles_entre_la_primera_frase_y_el_resto(
            self):
        texto = "Primera frase. Segunda frase."
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            texto_vestido.estado(self.control, texto)
        self.assertEqual(self.control.GetValue(),
                         "Primera frase.\nSegunda frase.")
        self.assertEqual(self.control.GetInsertionPoint(), 0)
        self.assertEqual(self.control.GetSelection(), (0, 0))
        formato = self._parrafo(0, len("Primera frase."))
        self.assertEqual(formato.dwMask & _PFM_SPACEAFTER, _PFM_SPACEAFTER)
        self.assertEqual(formato.dySpaceAfter, 12 * 15)

    def test_estado_vacio_una_frase_y_varias_lineas(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            texto_vestido.estado(self.control, "")
            self.assertEqual(self.control.GetValue(), "")
            self.assertEqual(self.control.GetInsertionPoint(), 0)

            texto_vestido.estado(self.control, "Una sola frase.")
            self.assertEqual(self.control.GetValue(), "Una sola frase.")
            self._letra(self._atributo(0), 24, True)
            self.assertEqual(self.control.GetInsertionPoint(), 0)

            varias = "Primera línea\nSegunda línea\nTercera."
            texto_vestido.estado(self.control, varias)
            self.assertEqual(self.control.GetValue(), varias)
            self._letra(self._atributo(0), 24, True)
            self._letra(self._atributo(len("Primera línea") + 1), 16, False)
            self.assertEqual(self.control.GetInsertionPoint(), 0)

            larga = "a" * 145 + "."
            texto_vestido.estado(self.control, larga)
            self.assertEqual(self.control.GetValue(), larga)

    def test_novedades_diez_y_seis_con_interlineado_y_espacio(self):
        texto = "\n".join([
            "Versión 1.2.3",
            "Corrige la lectura del chat",
            "Mejora la voz",
            "Suma atajos",
            "Arregla descargas",
            "Actualiza yt-dlp",
        ])
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            texto_vestido.novedades(self.control, texto)
        self.assertEqual(self.control.GetValue(), texto)
        atributo = self._atributo(0)
        self._letra(atributo, 16, False)
        self.assertEqual(atributo.GetTextColour(), _T.text)
        formato = self._parrafo()
        self.assertEqual(formato.bLineSpacingRule, 5)
        self.assertEqual(formato.dyLineSpacing, 24)
        self.assertEqual(formato.dySpaceAfter, 6 * 20)
        self.assertEqual(
            formato.dwMask & (_PFM_LINESPACING | _PFM_SPACEAFTER),
            _PFM_LINESPACING | _PFM_SPACEAFTER)
        self.assertEqual(self.control.GetInsertionPoint(), 0)
        self.assertEqual(self.control.GetSelection(), (0, 0))

    def test_novedades_vacias_y_de_una_frase(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            texto_vestido.novedades(self.control, "")
            self.assertEqual(self.control.GetValue(), "")
            self.assertEqual(self.control.GetInsertionPoint(), 0)

            texto_vestido.novedades(self.control, "Una sola frase.")
            self.assertEqual(self.control.GetValue(), "Una sola frase.")
            self._letra(self._atributo(0), 16, False)
            self.assertEqual(self.control.GetInsertionPoint(), 0)


class TestInformacionVestida(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.ventana = wx.Frame(None)
        self.addCleanup(destruir, self.ventana)
        self.control = wx.TextCtrl(
            self.ventana, value="",
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_AUTO_URL | wx.TE_RICH2,
            name="Prueba")
        self.addCleanup(destruir, self.control)

    def _pintar(self, meta, conectado=False):
        with mock.patch.object(tema, "ALTO_CONTRASTE", False):
            texto_vestido.info(self.control, metadatos.tramos(meta, conectado))

    def _atributo(self, posicion):
        atributo = wx.TextAttr()
        self.assertTrue(self.control.GetStyle(posicion, atributo))
        return atributo

    def _espacio_antes(self, posicion):
        self.control.SetSelection(posicion, posicion + 1)
        formato = _ParaFormat2()
        formato.cbSize = ctypes.sizeof(formato)
        formato.dwMask = _PFM_SPACEBEFORE
        _USER32.SendMessageW(
            self.control.GetHandle(), _EM_GETPARAFORMAT, 0,
            ctypes.addressof(formato))
        self.control.SetInsertionPoint(0)
        return formato.dySpaceBefore

    def _letra(self, atributo, pixeles, negrita):
        esperada = letra.fuente(pixeles, negrita)
        # El control guarda el tamaño redondeado al punto entero: 17 px son
        # 12,75 pt y se leen como 13.
        self.assertAlmostEqual(
            atributo.GetFont().GetFractionalPointSize(),
            esperada.GetFractionalPointSize(), places=0)
        self.assertEqual(
            atributo.GetFont().GetNumericWeight() > 500, negrita)

    def test_titulo_en_negrita_de_20_etiquetas_en_gris_y_valores_en_texto(self):
        self._pintar({"titulo": "Un título", "canal": "El Canal"})
        self.assertEqual(self.control.GetValue(), "Un título\nCanal: El Canal")
        titulo = self._atributo(0)
        self._letra(titulo, 20, True)
        self.assertEqual(titulo.GetTextColour(), _T.text)
        etiqueta = self._atributo(len("Un título\n"))
        self.assertEqual(etiqueta.GetTextColour(), _T.dim)
        valor = self._atributo(len("Un título\nCanal: "))
        self.assertEqual(valor.GetTextColour(), _T.text)

    def test_descripcion_en_negrita_de_17_con_12_de_aire_arriba(self):
        self._pintar({"titulo": "T", "descripcion": "Hola"})
        self.assertEqual(self.control.GetValue(), "T\n\nDescripción:\nHola")
        encabezado = self._atributo(len("T\n\n"))
        self._letra(encabezado, 17, True)
        self.assertEqual(encabezado.GetTextColour(), _T.text)
        self.assertEqual(self._espacio_antes(len("T\n\n")), 12 * 15)
        cuerpo = self._atributo(len("T\n\nDescripción:\n"))
        self.assertEqual(cuerpo.GetTextColour(), _T.text)
        self.assertFalse(cuerpo.GetFont().GetNumericWeight() > 500)

    def test_sin_informacion_es_el_aviso_sin_estilos_propios(self):
        self._pintar({})
        self.assertEqual(self.control.GetValue(), metadatos.texto_vacio(False))

    def test_un_emoji_en_el_titulo_no_corre_los_colores(self):
        self._pintar({"titulo": "\U0001F534 Hoy", "canal": "C"})
        # En el control, el emoji ocupa dos posiciones.
        self._letra(self._atributo(5), 20, True)
        etiqueta = self._atributo(7)
        self.assertEqual(etiqueta.GetTextColour(), wx.Colour(tema._T.dim))
        self.assertEqual(self._atributo(13).GetTextColour(),
                         wx.Colour(tema._T.dim))
        self.assertEqual(self._atributo(14).GetTextColour(),
                         wx.Colour(tema._T.text))

    def test_contraste_alto_usa_los_colores_de_windows(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            texto_vestido.info(
                self.control,
                metadatos.tramos({"titulo": "T", "canal": "C"}))
        esperado = wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT)
        etiqueta = self._atributo(len("T\n"))
        self.assertEqual(etiqueta.GetTextColour().GetRGB(), esperado.GetRGB())



if __name__ == "__main__":
    unittest.main()
