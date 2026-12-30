# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La cabecera de las tablas en el tema oscuro, sobre una ventana real."""

import ctypes
import sys
import unittest
from collections import Counter
from ctypes import wintypes
from pathlib import Path
from unittest import mock

import wx

from guyrapu.ui import paleta, tema
from guyrapu.ui.skin import listas
from guyrapu.ui.tema import _T
from tests.ventanas_prueba import app_de_prueba, destruir

_RAIZ = Path(__file__).resolve().parent.parent
_QA = _RAIZ / "qa"
if str(_QA) not in sys.path:
    sys.path.insert(0, str(_QA))
from qa import captura_ventana  # noqa: E402

_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.GetWindowRect.argtypes = [
    wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_USER32.GetWindowRect.restype = wintypes.BOOL
_USER32.ClientToScreen.argtypes = [
    wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
_USER32.ClientToScreen.restype = wintypes.BOOL
_USER32.SendMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p]
_USER32.SendMessageW.restype = ctypes.c_ssize_t

_USER32.PostMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]

_LVM_GETHEADER = 0x101F
_HDM_GETITEMRECT = 0x1207


def _rgb(color):
    return (color.Red(), color.Green(), color.Blue())


def _pixel(imagen, x, y):
    ancho, _alto, rgb = imagen
    i = (y * ancho + x) * 3
    return (rgb[i], rgb[i + 1], rgb[i + 2])


def _luma(pixel):
    r, g, b = pixel
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _ventana_rect(hwnd):
    rect = wintypes.RECT()
    if not _USER32.GetWindowRect(hwnd, ctypes.byref(rect)):
        raise AssertionError("GetWindowRect devolvió falso")
    return rect


def _cliente_en_imagen(hwnd, x, y, rect_dialogo):
    punto = wintypes.POINT(x, y)
    if not _USER32.ClientToScreen(hwnd, ctypes.byref(punto)):
        raise AssertionError("ClientToScreen devolvió falso")
    return punto.x - rect_dialogo.left, punto.y - rect_dialogo.top


class TestCabeceraTablaOscura(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self._alto_contraste = tema.ALTO_CONTRASTE
        self.addCleanup(setattr, tema, "ALTO_CONTRASTE",
                        self._alto_contraste)
        tema.ALTO_CONTRASTE = False
        tema.usar_paleta(True)
        self.addCleanup(tema.usar_paleta, False)
        if not self.app.MSWEnableDarkMode(wx.App.DarkMode_Always):
            raise AssertionError("no se pudo activar el modo oscuro de la app")
        self.addCleanup(self.app.MSWEnableDarkMode, wx.App.DarkMode_Auto)

    def test_la_casilla_de_cada_fila_se_ve_marcada_o_vacia(self):
        dialogo, tabla = self._tabla(casillas=True)
        tabla.CheckItem(1, True)
        self.assertEqual(self._filas_con_acento(dialogo, tabla), [1])
        tabla.CheckItem(1, False)
        tabla.CheckItem(2, True)
        self.assertEqual(self._filas_con_acento(dialogo, tabla), [2])

    def test_el_raton_cambia_la_casilla_en_todo_su_dibujo(self):
        _dialogo, tabla = self._tabla(casillas=True)
        fila = tabla.GetItemRect(1)
        medio = fila.y + fila.height // 2
        for x, cambia in ((11, True), (19, True), (27, True), (40, False)):
            with self.subTest(x=x):
                antes = tabla.IsItemChecked(1)
                punto = (medio << 16) | (fila.x + tabla.FromDIP(x))
                # El botón se suelta antes: Windows espera el arrastre.
                _USER32.PostMessageW(tabla.GetHandle(), 0x0202, 0, punto)
                _USER32.SendMessageW(tabla.GetHandle(), 0x0201, 1, punto)
                wx.Yield()
                self.assertEqual(tabla.IsItemChecked(1) != antes, cambia)

    def _filas_con_acento(self, dialogo, tabla):
        wx.Yield()
        captura_ventana.pintar_completo(dialogo, (dialogo, tabla))
        imagen = captura_ventana._dibujar_ventana_a_rgb(dialogo)
        rect_dialogo = _ventana_rect(dialogo.GetHandle())
        acento = _rgb(_T.accent)
        filas = []
        for indice in range(tabla.GetItemCount()):
            fila = tabla.GetItemRect(indice)
            x, y = _cliente_en_imagen(
                tabla.GetHandle(), fila.x + tabla.FromDIP(12),
                fila.y + fila.height // 2 - tabla.FromDIP(6), rect_dialogo)
            if _pixel(imagen, x, y) == acento:
                filas.append(indice)
        return filas

    def _tabla(self, casillas=False):
        dialogo = wx.Dialog(None, title="Tabla", size=(560, 280),
                            name="DialogoTablaCabecera")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelTablaCabecera")
        vs = wx.BoxSizer(wx.VERTICAL)
        tabla = wx.ListCtrl(
            panel, style=wx.LC_REPORT | wx.LC_SINGLE_SEL,
            name="Sonidos")
        tabla.EnableCheckBoxes(casillas)
        tabla.InsertColumn(0, "Sonido", width=240)
        tabla.InsertColumn(1, "Familia", width=160)
        for indice in range(4):
            tabla.InsertItem(indice, f"Sonido {indice + 1}")
            tabla.SetItem(indice, 1, f"Familia {indice + 1}")
        vs.Add(tabla, 1, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        paleta.pintar_ventana(dialogo)
        dialogo.Layout()
        wx.Yield()
        return dialogo, tabla

    def _cabecera(self, dialogo, tabla):
        captura_ventana.pintar_completo(dialogo, (dialogo, tabla))
        imagen = captura_ventana._dibujar_ventana_a_rgb(dialogo)
        rect_dialogo = _ventana_rect(dialogo.GetHandle())
        handle = listas._enviar(tabla, _LVM_GETHEADER, 0, None)
        self.assertTrue(handle)
        rect_cabecera = _ventana_rect(wintypes.HWND(handle))
        x0 = rect_cabecera.left - rect_dialogo.left
        y0 = rect_cabecera.top - rect_dialogo.top
        x1 = rect_cabecera.right - rect_dialogo.left
        y1 = rect_cabecera.bottom - rect_dialogo.top
        item = wintypes.RECT()
        _USER32.SendMessageW(
            wintypes.HWND(handle), _HDM_GETITEMRECT, 0,
            ctypes.addressof(item))
        return imagen, (x0, y0, x1, y1), item

    def _pertenece(self, rect, x, y):
        x0, y0, x1, y1 = rect
        return x0 <= x < x1 and y0 <= y < y1

    def test_p6_en_oscuro_la_cabecera_tiene_el_fondo_de_la_app(self):
        dialogo, tabla = self._tabla()
        imagen, rect, _item = self._cabecera(dialogo, tabla)
        colores = Counter(
            _pixel(imagen, x, y)
            for y in range(rect[1], rect[3])
            for x in range(rect[0], rect[2])
            if self._pertenece(rect, x, y))
        dominante = colores.most_common(1)[0][0]
        self.assertEqual(
            dominante, _rgb(_T.bg),
            f"cabecera {rect}, dominante {dominante}, esperado {_rgb(_T.bg)}, "
            f"colores {colores.most_common(8)}")
        self.assertEqual(
            _pixel(imagen, rect[2] - 10, (rect[1] + rect[3]) // 2),
            _rgb(_T.bg))

    def test_p6_entre_columnas_no_hay_raya_mas_clara_que_el_texto(self):
        dialogo, tabla = self._tabla()
        imagen, rect, item = self._cabecera(dialogo, tabla)
        handle = listas._enviar(tabla, _LVM_GETHEADER, 0, None)
        rect_dialogo = _ventana_rect(dialogo.GetHandle())
        limite_x, limite_y = _cliente_en_imagen(
            wintypes.HWND(handle), item.right, 0, rect_dialogo)
        pixeles = [
            _pixel(imagen, x, y)
            for y in range(rect[1], rect[3])
            for x in range(rect[0], rect[2])
            if self._pertenece(rect, x, y)]
        mas_claro = max(pixeles, key=_luma)
        raya = [_pixel(imagen, x, y)
                for x in range(max(rect[0], limite_x - 2),
                               min(rect[2], limite_x + 3))
                for y in range(rect[1], rect[3])]
        luma_texto = _luma(_rgb(_T.dim))
        self.assertLessEqual(
            _luma(mas_claro), luma_texto + 1,
            f"rect {rect}, raya en x={limite_x}, limite {limite_x}/{limite_y}, "
            f"mas_claro {mas_claro} luma {_luma(mas_claro):.1f} "
            f"texto {_rgb(_T.dim)} luma {luma_texto:.1f} "
            f"raya {Counter(raya).most_common(5)}")

    def test_p7_el_texto_los_nombres_y_los_encabezados_no_cambian(self):
        dialogo, tabla = self._tabla()
        self._cabecera(dialogo, tabla)
        self.assertEqual(
            [tabla.GetColumn(i).GetText() for i in range(2)],
            ["Sonido", "Familia"])
        self.assertEqual(tabla.GetName(), "Sonidos")
        self.assertEqual(
            [tabla.GetItemText(i, 0) for i in range(4)],
            [f"Sonido {i + 1}" for i in range(4)])

    def test_con_contraste_alto_la_cabecera_queda_nativa(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            _dialogo, tabla = self._tabla()
        self.assertFalse(hasattr(tabla, "_cabecera_oscura"))


if __name__ == "__main__":
    unittest.main()
