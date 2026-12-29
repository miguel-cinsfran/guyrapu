# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Letras de acceso subrayadas según el estado de la interfaz de Windows.

Abre ventanas reales; se corre en la PC donde no está el dueño.
"""

import ctypes
import unittest
from ctypes import wintypes
from unittest import mock

import wx

from guyrapu.ui import paleta
from guyrapu.ui.skin import lienzo
from tests.ventanas_prueba import app_de_prueba, destruir

_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.SendMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_USER32.SendMessageW.restype = ctypes.c_ssize_t
_USER32.SetForegroundWindow.argtypes = [wintypes.HWND]
_USER32.SetForegroundWindow.restype = wintypes.BOOL
_USER32.GetForegroundWindow.restype = wintypes.HWND
_USER32.keybd_event.argtypes = [
    wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_size_t]

_WM_CHANGEUISTATE = 0x0127
_WM_QUERYUISTATE = 0x0129
_UIS_SET = 0x0001
_UIS_CLEAR = 0x0002
_UISF_HIDEACCEL = 0x0002
_VK_MENU = 0x12
_VK_A = 0x41
_VK_ESCAPE = 0x1B
_KEYEVENTF_KEYUP = 0x0002


def _cambiar_estado(ventana, accion, bandera):
    wparam = (accion & 0xFFFF) | ((bandera & 0xFFFF) << 16)
    return _USER32.SendMessageW(
        ventana.GetHandle(), _WM_CHANGEUISTATE, wparam, 0)


def _estado(ventana):
    return _USER32.SendMessageW(
        ventana.GetHandle(), _WM_QUERYUISTATE, 0, 0)


def _pixel(imagen, x, y):
    return (imagen.GetRed(x, y), imagen.GetGreen(x, y),
            imagen.GetBlue(x, y))


def _capturar(control):
    ancho, alto = control.GetSize()
    bitmap = wx.Bitmap(max(1, ancho), max(1, alto))
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush(lienzo.fondo_de(control)))
    dc.Clear()
    dc.SetBackgroundMode(wx.TRANSPARENT)
    gc = wx.GraphicsContext.Create(dc)
    with mock.patch.object(wx, "GetMousePosition",
                           return_value=wx.Point(-10000, -10000)):
        control._pintar_skin(dc, gc, wx.Size(max(1, ancho), max(1, alto)))
    del gc
    dc.SelectObject(wx.NullBitmap)
    return bitmap.ConvertToImage()


def _diferencias(imagen_a, imagen_b):
    return [
        (x, y)
        for y in range(imagen_a.GetHeight())
        for x in range(imagen_a.GetWidth())
        if _pixel(imagen_a, x, y) != _pixel(imagen_b, x, y)]


def _teclas(pasos):
    for codigo, arriba in pasos:
        _USER32.keybd_event(
            codigo, 0, _KEYEVENTF_KEYUP if arriba else 0, 0)


class _Base(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _armar(self):
        dialogo = wx.Dialog(None, title="Letra de acceso",
                            name="DialogoLetraAcceso", size=(520, 420))
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelLetraAcceso")
        boton = wx.Button(panel, label="&Aceptar", name="BotonLetraAcceso")
        casilla = wx.CheckBox(panel, label="&Casilla",
                              name="CasillaLetraAcceso")
        opcion = wx.RadioButton(panel, label="&Opción",
                                name="OpcionLetraAcceso")
        cuaderno = wx.Notebook(panel, name="CuadernoLetraAcceso")
        cuaderno.AddPage(
            wx.Panel(cuaderno, name="PaginaLetraAcceso"), "&Pestaña")
        vertical = wx.BoxSizer(wx.VERTICAL)
        for control in (boton, casilla, opcion):
            vertical.Add(control, 0, wx.EXPAND | wx.ALL, 8)
        vertical.Add(cuaderno, 1, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(vertical)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        dialogo.Show()
        dialogo.Layout()
        wx.Yield()
        paleta.pintar_ventana(dialogo)
        dialogo.Layout()
        wx.Yield()
        return dialogo, {
            "boton": boton, "casilla": casilla,
            "opcion": opcion, "cuaderno": cuaderno}

    def _al_frente(self, dialogo):
        for _ in range(5):
            dialogo.Raise()
            _USER32.SetForegroundWindow(dialogo.GetHandle())
            wx.Yield()
            if _USER32.GetForegroundWindow() == dialogo.GetHandle():
                return
        self.fail("la ventana de prueba no quedó al frente")

    def _pulsar(self, dialogo, pasos, antes=None):
        self._al_frente(dialogo)

        def enviar():
            if antes is not None:
                antes()
            _teclas(pasos)

        wx.CallLater(100, enviar)
        guardia = wx.CallLater(900, self.app.ExitMainLoop)
        self.app.MainLoop()
        if guardia.IsRunning():
            guardia.Stop()
        wx.Yield()

    def _referencia_sin_subrayado(self, control, letra_acceso):
        def sin_subrayado(_control, etiqueta):
            return letra_acceso.separar(etiqueta)[0], -1
        with mock.patch.object(
                letra_acceso, "para_dibujar", side_effect=sin_subrayado):
            return _capturar(control)


class TestSubrayado(_Base):

    def test_p1_oculto_ningun_control_dibujado_lleva_subrayado(self):
        dialogo, controles = self._armar()
        boton = controles["boton"]
        boton.SetFocus()
        wx.Yield()
        _cambiar_estado(dialogo, _UIS_SET, _UISF_HIDEACCEL)
        wx.Yield()
        oculta_boton = _capturar(boton)
        _cambiar_estado(dialogo, _UIS_CLEAR, _UISF_HIDEACCEL)
        wx.Yield()
        cambios = _diferencias(oculta_boton, _capturar(boton))
        self.assertTrue(
            cambios, "el estado de Windows no cambió el subrayado del botón")
        _cambiar_estado(dialogo, _UIS_SET, _UISF_HIDEACCEL)
        wx.Yield()
        from guyrapu.ui.skin import letra_acceso
        for nombre, control in controles.items():
            with self.subTest(control=nombre):
                oculta = _capturar(control)
                referencia = self._referencia_sin_subrayado(
                    control, letra_acceso)
                self.assertEqual(
                    _diferencias(oculta, referencia), [],
                    "con el estado oculto se subraya")
        _cambiar_estado(dialogo, _UIS_CLEAR, _UISF_HIDEACCEL)
        wx.Yield()
        for nombre, control in controles.items():
            with self.subTest(visible=nombre):
                visible = _capturar(control)
                referencia = self._referencia_sin_subrayado(
                    control, letra_acceso)
                self.assertTrue(
                    _diferencias(referencia, visible),
                    "con el estado visible falta el subrayado")

    def test_p2_al_pulsar_alt_aparecen_y_se_repintan_todos(self):
        dialogo, controles = self._armar()
        controles["boton"].SetFocus()
        wx.Yield()
        _cambiar_estado(dialogo, _UIS_SET, _UISF_HIDEACCEL)
        wx.Yield()
        for control in controles.values():
            control.Update()
        ocultas = {
            nombre: _capturar(control)
            for nombre, control in controles.items()}
        pinturas = {nombre: 0 for nombre in controles}
        for nombre, control in controles.items():
            def contar(evento, nombre=nombre):
                pinturas[nombre] += 1
                evento.Skip()
            control.Bind(wx.EVT_PAINT, contar)

        def limpiar():
            for nombre in pinturas:
                pinturas[nombre] = 0

        self._pulsar(dialogo, (
            (_VK_MENU, False), (_VK_MENU, True),
            (_VK_ESCAPE, False), (_VK_ESCAPE, True)), antes=limpiar)
        self.assertFalse(_estado(dialogo) & _UISF_HIDEACCEL)
        for nombre, control in controles.items():
            with self.subTest(control=nombre):
                self.assertFalse(_estado(control) & _UISF_HIDEACCEL)
                self.assertTrue(
                    _diferencias(ocultas[nombre], _capturar(control)),
                    "al pulsar Alt no apareció el subrayado")
                self.assertGreater(
                    pinturas[nombre], 0,
                    "Windows no repintó el control al pulsar Alt")

    def test_p3_estado_visible_muestra_el_subrayado_sin_pulsar_alt(self):
        dialogo, controles = self._armar()
        _cambiar_estado(dialogo, _UIS_CLEAR, _UISF_HIDEACCEL)
        wx.Yield()
        from guyrapu.ui.skin import letra_acceso
        for nombre, control in controles.items():
            with self.subTest(control=nombre):
                self.assertFalse(_estado(control) & _UISF_HIDEACCEL)
                visible = _capturar(control)
                referencia = self._referencia_sin_subrayado(
                    control, letra_acceso)
                self.assertTrue(
                    _diferencias(referencia, visible),
                    "con subrayar siempre encendido no se ve el subrayado")

    def test_p4_alt_con_la_letra_activa_el_boton_con_o_sin_subrayado(self):
        dialogo, controles = self._armar()
        boton = controles["boton"]
        clics = []
        boton.Bind(wx.EVT_BUTTON, lambda _evento: clics.append(1))
        boton.SetFocus()
        wx.Yield()
        pasos = (
            (_VK_MENU, False), (_VK_A, False), (_VK_A, True),
            (_VK_MENU, True), (_VK_ESCAPE, False), (_VK_ESCAPE, True))
        for accion in (_UIS_SET, _UIS_CLEAR):
            with self.subTest(estado=accion):
                _cambiar_estado(dialogo, accion, _UISF_HIDEACCEL)
                wx.Yield()
                clics.clear()
                self._pulsar(dialogo, pasos)
                self.assertEqual(clics, [1])
        self.assertEqual(boton.GetLabel(), "&Aceptar")
        self.assertEqual(controles["casilla"].GetLabel(), "&Casilla")
        self.assertEqual(controles["opcion"].GetLabel(), "&Opción")
        self.assertEqual(
            controles["cuaderno"].GetPageText(0), "&Pestaña")

    def test_p5_texto_no_se_corre_ni_cambia_de_ancho_con_subrayado(self):
        dialogo, controles = self._armar()
        boton = controles["boton"]
        boton.SetFocus()
        wx.Yield()
        _cambiar_estado(dialogo, _UIS_SET, _UISF_HIDEACCEL)
        wx.Yield()
        oculta = _capturar(boton)
        _cambiar_estado(dialogo, _UIS_CLEAR, _UISF_HIDEACCEL)
        wx.Yield()
        visible = _capturar(boton)
        cambios = _diferencias(oculta, visible)
        self.assertTrue(cambios, "no apareció el subrayado")
        filas = {y for _x, y in cambios}
        columnas = {x for x, _y in cambios}
        self.assertLessEqual(
            max(filas) - min(filas), 4,
            "cambió algo más que la rayita del subrayado")
        self.assertLess(
            max(columnas) - min(columnas), oculta.GetWidth() // 2,
            "se subrayó más de una letra")


class TestLetraAcceso(unittest.TestCase):

    def test_separar_conserva_el_mas_doble_y_quita_la_marca(self):
        from guyrapu.ui.skin import letra_acceso
        self.assertEqual(
            letra_acceso.separar("&Aceptar"), ("Aceptar", 0))
        self.assertEqual(
            letra_acceso.separar("E&liminar"), ("Eliminar", 1))
        self.assertEqual(
            letra_acceso.separar("Tom && Ana"), ("Tom & Ana", -1))
        self.assertEqual(
            letra_acceso.separar("Tom && &Salir"), ("Tom & Salir", 6))

    def test_para_dibujar_respeta_windows_y_si_falla_subraya(self):
        from guyrapu.ui.skin import letra_acceso
        control = mock.Mock()
        control.GetHandle.return_value = 1
        with mock.patch.object(letra_acceso, "_USER32") as user32:
            user32.SendMessageW.return_value = _UISF_HIDEACCEL
            self.assertEqual(
                letra_acceso.para_dibujar(control, "E&liminar"),
                ("Eliminar", -1))
            user32.SendMessageW.return_value = 0
            self.assertEqual(
                letra_acceso.para_dibujar(control, "E&liminar"),
                ("Eliminar", 1))
            self.assertEqual(
                letra_acceso.para_dibujar(control, "Tom && Ana"),
                ("Tom & Ana", -1))
            user32.SendMessageW.assert_called_with(
                control.GetHandle(), _WM_QUERYUISTATE, 0, 0)


if __name__ == "__main__":
    unittest.main()
