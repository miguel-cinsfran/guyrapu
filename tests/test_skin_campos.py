# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del aspecto de los cuadros de texto y de su barra vertical."""

import ctypes
import sys
import time
import unittest
from ctypes import wintypes
from pathlib import Path
from unittest import mock

import wx

_RAIZ = Path(__file__).resolve().parent.parent
_QA = _RAIZ / "qa"
if str(_QA) not in sys.path:
    sys.path.insert(0, str(_QA))
from qa import captura_ventana  # noqa: E402

from guyrapu.ui import formulario, paleta, tema
from guyrapu.ui.accesibilidad import ContadorAccesible
from guyrapu.ui.desplegable import crear
from guyrapu.ui.preferencias_comun import crear_panel, fila_label
from guyrapu.ui.skin import campo_combo, campos, desplazamiento, vestir
from guyrapu.ui.tema import _T
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible

_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
_USER32.GetWindowLongW.restype = ctypes.c_long
_USER32.GetSystemMetrics.argtypes = [ctypes.c_int]
_USER32.GetSystemMetrics.restype = ctypes.c_int
_USER32.GetWindowRect.argtypes = [
    wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
_USER32.GetWindowRect.restype = wintypes.BOOL
_USER32.ClientToScreen.argtypes = [
    wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
_USER32.ClientToScreen.restype = wintypes.BOOL
_USER32.SendMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, ctypes.c_void_p]
_USER32.SendMessageW.restype = ctypes.c_ssize_t
_GWL_STYLE = -16
_WS_VSCROLL = 0x00200000
_EM_GETRECT = 0x00B2


class _InfoCombo(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD), ("item", wintypes.RECT),
        ("boton", wintypes.RECT), ("estado", wintypes.DWORD),
        ("combo", wintypes.HWND), ("campo", wintypes.HWND),
        ("lista", wintypes.HWND),
    ]


_USER32.GetComboBoxInfo.argtypes = [
    wintypes.HWND, ctypes.POINTER(_InfoCombo)]
_USER32.GetComboBoxInfo.restype = wintypes.BOOL


def _rgb(color):
    return (color.Red(), color.Green(), color.Blue())


def _estilo(control):
    return _USER32.GetWindowLongW(control.GetHandle(), _GWL_STYLE)


def _tiene_barra(control):
    return bool(_estilo(control) & _WS_VSCROLL)


def _rect_util(control):
    rect = wintypes.RECT()
    _USER32.SendMessageW(
        control.GetHandle(), _EM_GETRECT, 0, ctypes.addressof(rect))
    return rect


def _pixel(imagen, x, y):
    return (imagen.GetRed(x, y), imagen.GetGreen(x, y),
            imagen.GetBlue(x, y))


def _distancia(una, otra):
    return sum((a - b) ** 2 for a, b in zip(una, otra))


def _marco(panel, control):
    for hijo, dx, dy in panel._marcos:
        if hijo is control:
            rect = control.GetRect()
            return wx.Rect(rect.x - dx, rect.y - dy,
                           rect.width + 2 * dx, rect.height + 2 * dy)
    raise AssertionError("el control no tiene marco")


def _imagen_marco(panel):
    ancho, alto = panel.GetClientSize()
    bitmap = wx.Bitmap(max(1, ancho), max(1, alto))
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush(wx.Colour(255, 0, 255)))
    dc.Clear()
    panel._pintar_marcos_skin(dc)
    dc.SelectObject(wx.NullBitmap)
    return bitmap.ConvertToImage()


def _imagen_con_foco(panel, control):
    with mock.patch.object(control, "HasFocus", return_value=True):
        return _imagen_marco(panel)


def _hay_color(imagen, rect, color, tolerancia=20):
    buscado = _rgb(color)
    for y in range(max(0, rect.y),
                   min(imagen.GetHeight(), rect.y + rect.height)):
        for x in range(max(0, rect.x),
                       min(imagen.GetWidth(), rect.x + rect.width)):
            if _distancia(_pixel(imagen, x, y), buscado) <= tolerancia ** 2:
                return True
    return False


def _grosor_borde(imagen, rect, color, fondo):
    buscado, base = _rgb(color), _rgb(fondo)
    x = rect.x + rect.width // 2
    filas = 0
    for y in range(max(0, rect.y),
                   min(imagen.GetHeight(), rect.y + 12)):
        pixel = _pixel(imagen, x, y)
        if _distancia(pixel, buscado) < _distancia(pixel, base):
            filas += 1
        elif filas:
            break
    return filas


def _descendientes(ventana):
    for hijo in ventana.GetChildren():
        yield hijo
        yield from _descendientes(hijo)


def _ventana_rect(hwnd):
    rect = wintypes.RECT()
    if not _USER32.GetWindowRect(hwnd, ctypes.byref(rect)):
        raise AssertionError("GetWindowRect devolvió falso")
    return rect


def _campo_en_imagen(dialogo, control):
    rect_ventana = _ventana_rect(dialogo.GetHandle())
    panel = control.GetParent()
    rect = rect_visible(control)
    punto = wintypes.POINT(0, 0)
    if not _USER32.ClientToScreen(panel.GetHandle(), ctypes.byref(punto)):
        raise AssertionError("ClientToScreen devolvió falso")
    return (punto.x - rect_ventana.left + rect.x,
            punto.y - rect_ventana.top + rect.y,
            rect.width, rect.height)


class TestContadorCentrado(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _dialogo(self):
        dialogo = wx.Dialog(None, title="Contador", name="DialogoContador",
                            size=(460, 220))
        self.addCleanup(destruir, dialogo)
        panel = crear_panel(dialogo, "PagContador")
        vs = wx.BoxSizer(wx.VERTICAL)
        contador = ContadorAccesible(
            panel, min=0, max=9999, initial=1024, name="Cuenta")
        formulario.agregar_fila(
            vs, fila_label(panel, "&Cuenta:"), contador, numerico=True)
        formulario.armar_pagina(panel, vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        paleta.pintar_ventana(dialogo)
        dialogo.ShowWithoutActivating()
        dialogo.Layout()
        wx.Yield()
        return dialogo, contador

    def test_p7_el_numero_queda_centrado_en_alto_en_su_campo(self):
        dialogo, contador = self._dialogo()
        campo = rect_visible(contador)
        self.assertEqual(campo.height, contador.FromDIP(36))
        captura_ventana.pintar_completo(
            dialogo, (dialogo, *_descendientes(dialogo)))
        ancho, alto, rgb = captura_ventana._dibujar_ventana_a_rgb(dialogo)
        imagen = wx.Image(ancho, alto, bytes(rgb))
        from guyrapu.ui.skin import contadores
        handle = wintypes.HWND(contadores._send_message(contador))
        rect_edicion = _ventana_rect(handle)
        rect_ventana = _ventana_rect(dialogo.GetHandle())
        x0 = rect_edicion.left - rect_ventana.left + 1
        x1 = rect_edicion.right - rect_ventana.left - 1
        fx, fy, fw, fh = _campo_en_imagen(dialogo, contador)
        x0, x1 = max(fx, x0), min(fx + fw, x1)
        fondo, texto = _rgb(_T.field), _rgb(_T.text)
        filas = []
        for yy in range(fy, fy + fh):
            cuantos = 0
            for xx in range(x0, x1):
                pixel = _pixel(imagen, xx, yy)
                if (_distancia(pixel, texto)
                        < _distancia(pixel, fondo) * 0.5):
                    cuantos += 1
            if cuantos >= 2:
                filas.append(yy)
        self.assertTrue(filas, (campo, (x0, x1, fy, fh)))
        arriba = filas[0] - fy
        abajo = fy + fh - 1 - filas[-1]
        self.assertLessEqual(abs(arriba - abajo), 1,
                             (arriba, abajo, filas, campo))


class TestSkinCampos(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _crear_dialogo(self):
        dialogo = wx.Dialog(None, title="Campos", name="DialogoCampos")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelCampos")
        caja = wx.BoxSizer(wx.VERTICAL)
        panel.SetSizer(caja)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        return dialogo, panel

    def _agregar_campo(self, panel, estilo, texto, lineas=4, ancho=None,
                       color=None):
        campo = wx.TextCtrl(panel, value=texto, style=estilo, name="Campo")
        if color is not None:
            campo.SetBackgroundColour(color)
        alto = lineas * campo.GetCharHeight() + 8
        minimo = (campo.FromDIP(ancho) if ancho else -1, alto)
        campo.SetMinSize(minimo)
        panel.GetSizer().Add(campo, 1, wx.EXPAND | wx.ALL, 8)
        return campo

    def _mostrar(self, dialogo):
        dialogo.Fit()
        dialogo.Layout()
        dialogo.Show()
        dialogo.Layout()
        wx.Yield()
        paleta.pintar_ventana(dialogo)
        dialogo.Layout()
        wx.Yield()

    def _un_campo(self, estilo, texto, lineas=6, ancho=240):
        dialogo, panel = self._crear_dialogo()
        campo = self._agregar_campo(
            panel, estilo, texto, lineas=lineas, ancho=ancho)
        self._mostrar(dialogo)
        return dialogo, campo

    def _esperar_barra(self, campo, visible, plazo=3.0):
        fin = time.monotonic() + plazo
        while time.monotonic() < fin:
            if _tiene_barra(campo) == visible:
                return
            wx.Yield()
            time.sleep(0.01)
        estado = "visible" if visible else "oculta"
        self.fail(f"la barra no quedó {estado}")

    def _texto_limite(self, campo, ancho_util):
        dc = wx.ClientDC(campo)
        dc.SetFont(campo.GetFont())
        barra = _USER32.GetSystemMetrics(2)
        minimo = ancho_util - barra + 1
        maximo = ancho_util - 1
        base = ("palabra " * 80).strip()
        for corte in range(len(base), 0, -1):
            candidato = base[:corte].rstrip()
            ancho = dc.GetTextExtent(candidato).x
            if minimo < ancho <= maximo:
                return candidato
        self.fail("no se encontró un texto que quepa solo sin la barra")

    def test_p1_solo_lectura_toma_el_fondo_y_borde_tenue(self):
        dialogo, panel = self._crear_dialogo()
        lectura = self._agregar_campo(
            panel, wx.TE_MULTILINE | wx.TE_READONLY, "uno\ndos")
        escritura = self._agregar_campo(
            panel, wx.TE_MULTILINE, "uno\ndos")
        propio = self._agregar_campo(
            panel, wx.TE_MULTILINE | wx.TE_READONLY, "uno\ndos",
            color=wx.Colour(12, 34, 56))
        self._mostrar(dialogo)
        self.assertEqual(lectura.GetBackgroundColour(), _T.bg)
        self.assertEqual(escritura.GetBackgroundColour(), _T.field)
        self.assertEqual(propio.GetBackgroundColour(),
                         wx.Colour(12, 34, 56))
        imagen = _imagen_marco(panel)
        rect_lectura = _marco(panel, lectura)
        rect_escritura = _marco(panel, escritura)
        centro_lectura = (rect_lectura.x + rect_lectura.width // 2,
                          rect_lectura.y + rect_lectura.height // 2)
        centro_escritura = (
            rect_escritura.x + rect_escritura.width // 2,
            rect_escritura.y + rect_escritura.height // 2)
        self.assertEqual(_pixel(imagen, *centro_lectura), _rgb(_T.bg))
        self.assertEqual(_pixel(imagen, *centro_escritura), _rgb(_T.field))
        self.assertTrue(_hay_color(imagen, rect_lectura, _T.edge))
        self.assertTrue(
            _hay_color(imagen, rect_escritura, _T.edge_control))

    def test_p4_lista_con_edge_y_cuadro_de_escritura_con_edge_control(self):
        dialogo, panel = self._crear_dialogo()
        lista = wx.ListBox(panel, choices=["uno", "dos"], name="Lista")
        lista.SetMinSize((220, 80))
        panel.GetSizer().Add(lista, 1, wx.EXPAND | wx.ALL, 8)
        campo = self._agregar_campo(
            panel, wx.TE_MULTILINE, "uno\ndos", lineas=4, ancho=220)
        self._mostrar(dialogo)
        rect_lista = _marco(panel, lista)
        rect_campo = _marco(panel, campo)
        with mock.patch.object(lista, "HasFocus", return_value=False), \
                mock.patch.object(campo, "HasFocus", return_value=False):
            imagen = _imagen_marco(panel)
        self.assertTrue(_hay_color(imagen, rect_lista, _T.edge))
        self.assertFalse(_hay_color(imagen, rect_lista, _T.edge_control))
        self.assertTrue(_hay_color(imagen, rect_campo, _T.edge_control))
        imagen_lista = _imagen_con_foco(panel, lista)
        imagen_campo = _imagen_con_foco(panel, campo)
        self.assertTrue(_hay_color(imagen_lista, rect_lista, _T.accent))
        self.assertTrue(_hay_color(imagen_campo, rect_campo, _T.accent))
        grosor_lista = _grosor_borde(
            imagen_lista, rect_lista, _T.accent, _T.field)
        grosor_campo = _grosor_borde(
            imagen_campo, rect_campo, _T.accent, _T.field)
        self.assertEqual(grosor_lista, grosor_campo)
        self.assertGreaterEqual(grosor_lista, 2)

    def test_p2_con_foco_los_dos_llevan_el_mismo_borde(self):
        dialogo, panel = self._crear_dialogo()
        lectura = self._agregar_campo(
            panel, wx.TE_MULTILINE | wx.TE_READONLY, "uno\ndos")
        escritura = self._agregar_campo(
            panel, wx.TE_MULTILINE, "uno\ndos")
        self._mostrar(dialogo)
        rect_lectura = _marco(panel, lectura)
        rect_escritura = _marco(panel, escritura)
        imagen_lectura = _imagen_con_foco(panel, lectura)
        imagen_escritura = _imagen_con_foco(panel, escritura)
        self.assertTrue(_hay_color(imagen_lectura, rect_lectura, _T.accent))
        self.assertTrue(
            _hay_color(imagen_escritura, rect_escritura, _T.accent))
        grosor_lectura = _grosor_borde(
            imagen_lectura, rect_lectura, _T.accent, _T.bg)
        grosor_escritura = _grosor_borde(
            imagen_escritura, rect_escritura, _T.accent, _T.field)
        self.assertEqual(grosor_lectura, grosor_escritura)
        self.assertGreaterEqual(grosor_lectura, 2)

    def test_p3_barra_solo_si_el_texto_no_entra(self):
        with self.subTest("corto"):
            _, campo = self._un_campo(
                wx.TE_MULTILINE | wx.TE_READONLY, "uno\ndos")
            self._esperar_barra(campo, False)
        with self.subTest("largo"):
            largo = "\n".join(f"línea {n}" for n in range(30))
            _, campo = self._un_campo(wx.TE_MULTILINE, largo, lineas=4)
            self._esperar_barra(campo, True)
        with self.subTest("crece y se achica"):
            _, campo = self._un_campo(wx.TE_MULTILINE, "uno", lineas=4)
            self._esperar_barra(campo, False)
            campo.AppendText(
                "\n" + "\n".join(f"línea {n}" for n in range(20)))
            self._esperar_barra(campo, True)
            campo.SetValue("uno")
            self._esperar_barra(campo, False)

    def test_p3_no_toca_la_barra_si_ya_esta_como_corresponde(self):
        with self.subTest("oculta"):
            _, campo = self._un_campo(
                wx.TE_MULTILINE, "uno", lineas=4)
            self._esperar_barra(campo, False)
            with mock.patch.object(
                    desplazamiento, "_mostrar",
                    wraps=desplazamiento._mostrar) as mostrar:
                campo.SendSizeEvent()
                wx.Yield()
            mostrar.assert_not_called()
        with self.subTest("visible"):
            largo = "\n".join(f"línea {n}" for n in range(30))
            _, campo = self._un_campo(
                wx.TE_MULTILINE, largo, lineas=4)
            self._esperar_barra(campo, True)
            with mock.patch.object(
                    desplazamiento, "_mostrar",
                    wraps=desplazamiento._mostrar) as mostrar:
                campo.SendSizeEvent()
                wx.Yield()
            mostrar.assert_not_called()
            self.assertTrue(_tiene_barra(campo))

    def test_p3_limite_justo_donde_la_barra_suma_un_renglon(self):
        _, campo = self._un_campo(wx.TE_MULTILINE, "uno", lineas=4)
        self._esperar_barra(campo, False)
        rect = _rect_util(campo)
        alto_util = rect.bottom - rect.top
        ancho_util = rect.right - rect.left
        cupo = max(1, alto_util // campo.GetCharHeight())
        texto = self._texto_limite(campo, ancho_util)
        limite = " ".join([texto] * cupo)
        campo.SetValue(limite)
        self._esperar_barra(campo, False)
        largo = "\n".join(f"línea {n}" for n in range(cupo * 4 + 5))
        campo.SetValue(largo)
        self._esperar_barra(campo, True)
        campo.SetValue(limite)
        self._esperar_barra(campo, False)
        for _ in range(3):
            campo.SendSizeEvent()
            wx.Yield()
            self.assertFalse(_tiene_barra(campo))
        dialogo, panel = self._crear_dialogo()
        inicial = self._agregar_campo(
            panel, wx.TE_MULTILINE, limite, lineas=4)
        self._mostrar(dialogo)
        self._esperar_barra(inicial, False)

    def test_p3_se_salta_los_cuadros_que_no_corresponden(self):
        casos = (
            "sin barra",
            "sin corte",
        )
        for nombre in casos:
            with self.subTest(nombre):
                dialogo, panel = self._crear_dialogo()
                if nombre == "sin barra":
                    estilo = wx.TE_MULTILINE | wx.TE_NO_VSCROLL
                    texto = "uno\ndos"
                else:
                    estilo = wx.TE_MULTILINE | wx.TE_DONTWRAP
                    texto = "x" * 400
                campo = self._agregar_campo(panel, estilo, texto)
                antes = _estilo(campo)
                with mock.patch.object(
                        desplazamiento, "_ajustar") as ajustar:
                    self._mostrar(dialogo)
                ajustar.assert_not_called()
                self.assertEqual(_estilo(campo), antes)

    def test_p1_rico_barra_solo_si_el_texto_no_entra(self):
        dialogo, campo = self._un_campo(
            wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2,
            "uno\ndos", lineas=4)
        self._esperar_barra(campo, False)
        largo = "\n".join(f"línea {n}" for n in range(30))
        campo.SetValue(largo)
        self._esperar_barra(campo, True)
        campo.SetValue("uno")
        self._esperar_barra(campo, False)
        campo.AppendText("\n" + largo)
        self._esperar_barra(campo, True)

    def test_p3_rico_vacio_sin_barra_y_cien_renglones_con_barra(self):
        _dialogo, campo = self._un_campo(
            wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2, "", lineas=4)
        self._esperar_barra(campo, False)
        largo = "\n".join(f"línea {n}" for n in range(100))
        campo.SetValue(largo)
        self._esperar_barra(campo, True)
        campo.SetValue("")
        self._esperar_barra(campo, False)

    def test_p1_rico_barra_al_cambiar_el_tamano_de_la_ventana(self):
        dialogo, panel = self._crear_dialogo()
        medio = "\n".join(f"línea {n}" for n in range(20))
        campo = self._agregar_campo(
            panel, wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2,
            medio, lineas=3)
        self._mostrar(dialogo)
        self._esperar_barra(campo, True)
        ancho, alto = dialogo.GetSize()
        dialogo.SetSize((ancho, alto + 15 * campo.GetCharHeight()))
        dialogo.Layout()
        self._esperar_barra(campo, False)
        dialogo.SetSize((ancho, alto))
        dialogo.Layout()
        self._esperar_barra(campo, True)

    def test_p1_rico_barra_al_cambiar_el_formato(self):
        dialogo, campo = self._un_campo(
            wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2,
            "uno\ndos\ntres", lineas=4)
        self._esperar_barra(campo, False)
        atributo = wx.TextAttr()
        fuente = campo.GetFont()
        fuente.SetFractionalPointSize(
            fuente.GetFractionalPointSize() * 2.5)
        atributo.SetFont(fuente)
        campo.SetStyle(0, len(campo.GetValue()), atributo)
        self._esperar_barra(campo, True)

    def test_p1_rico_barra_no_cambia_el_texto_ni_la_seleccion(self):
        dialogo, campo = self._un_campo(
            wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2,
            "uno\ndos\ntres\ncuatro", lineas=4)
        self._esperar_barra(campo, False)
        campo.SetFocus()
        wx.Yield()
        campo.SetInsertionPoint(4)
        campo.SetSelection(1, 5)

        def estado():
            return (
                campo.GetValue(), campo.GetInsertionPoint(),
                campo.GetSelection(), campo.GetStringSelection(),
                dialogo.FindFocus() is campo, campo.GetName(),
                campo.GetClassName(), campo.IsEditable(),
                campo.IsMultiLine())

        antes = estado()
        ancho, alto = campo.GetSize()
        minimo = campo.GetMinSize()
        chico = campo.GetCharHeight() + 4
        campo.SetMinSize((minimo.width, chico))
        campo.SetSize((ancho, chico))
        campo.SendSizeEvent()
        self._esperar_barra(campo, True)
        self.assertEqual(estado(), antes)
        campo.SetMinSize(minimo)
        campo.SetSize((ancho, alto))
        campo.SendSizeEvent()
        self._esperar_barra(campo, False)
        self.assertEqual(estado(), antes)

    def test_p4_mostrar_o_esconder_la_barra_no_cambia_el_texto(self):
        dialogo, campo = self._un_campo(
            wx.TE_MULTILINE, "uno\ndos\ntres\ncuatro")
        self._esperar_barra(campo, False)
        campo.SetFocus()
        wx.Yield()
        self.assertIs(dialogo.FindFocus(), campo)
        campo.SetInsertionPoint(4)
        campo.SetSelection(1, 5)

        def estado():
            return (
                campo.GetValue(), campo.GetInsertionPoint(),
                campo.GetSelection(), campo.GetStringSelection(),
                dialogo.FindFocus() is campo, campo.GetName(),
                campo.GetClassName(), campo.IsEditable(),
                campo.IsMultiLine())

        antes = estado()
        ancho, alto = campo.GetSize()
        minimo = campo.GetMinSize()
        chico = campo.GetCharHeight() + 4
        campo.SetMinSize((minimo.width, chico))
        campo.SetSize((ancho, chico))
        campo.SendSizeEvent()
        self._esperar_barra(campo, True)
        self.assertEqual(estado(), antes)
        campo.SetMinSize(minimo)
        campo.SetSize((ancho, alto))
        campo.SendSizeEvent()
        self._esperar_barra(campo, False)
        self.assertEqual(estado(), antes)

    def test_p3_un_fallo_de_user32_se_registra_una_vez(self):
        _, campo = self._un_campo(wx.TE_MULTILINE, "uno", lineas=3)
        self._esperar_barra(campo, False)
        with mock.patch.object(
                desplazamiento, "_user32",
                side_effect=OSError("sin user32")), \
                mock.patch.object(
                    desplazamiento.logger, "warning") as aviso:
            campo.AppendText(
                "\n" + "\n".join(f"línea {n}" for n in range(10)))
            wx.Yield()
            campo.AppendText("\notra")
            wx.Yield()
        self.assertEqual(aviso.call_count, 1)
        self.assertFalse(_tiene_barra(campo))

    def test_p5_sin_borde_marca_no_dibuja_recuadro_y_con_foco_sale_el_anillo(self):
        from guyrapu.ui.skin import campos
        dialogo, panel = self._crear_dialogo()
        campo = self._agregar_campo(
            panel, wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2,
            "uno\ndos", lineas=4, ancho=240)
        setattr(campo, campos.MARCA_SIN_BORDE, True)
        self._mostrar(dialogo)
        rect = _marco(panel, campo)
        with mock.patch.object(campo, "HasFocus", return_value=False):
            imagen = _imagen_marco(panel)
        self.assertFalse(_hay_color(imagen, rect, _T.edge))
        self.assertFalse(_hay_color(imagen, rect, _T.edge_control))
        imagen_foco = _imagen_con_foco(panel, campo)
        self.assertTrue(_hay_color(imagen_foco, rect, _T.accent))
        self.assertGreaterEqual(
            _grosor_borde(imagen_foco, rect, _T.accent, _T.bg), 2)

    def _alto_real(self, control):
        rect = wintypes.RECT()
        if not _USER32.GetWindowRect(control.GetHandle(), ctypes.byref(rect)):
            self.fail("GetWindowRect devolvió falso")
        return rect.bottom - rect.top

    def _ventana_desplegables(self):
        dialogo = wx.Dialog(None, title="Desplegables",
                            name="DialogoDesplegables")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelDesplegables")
        caja = wx.BoxSizer(wx.VERTICAL)
        panel.SetSizer(caja)
        controles = {}
        for tipo in ("desplegable", "combo"):
            for posicion in ("centrado", "estirado"):
                fila = wx.BoxSizer(wx.HORIZONTAL)
                rotulo = wx.StaticText(panel, label=f"{tipo} {posicion}:")
                if tipo == "desplegable":
                    control = crear(panel, f"{tipo} {posicion}",
                                    ["Uno", "Dos"])
                else:
                    control = wx.ComboBox(
                        panel, choices=["Uno", "Dos"], style=wx.CB_DROPDOWN,
                        name=f"{tipo} {posicion}")
                formulario.agregar_en_renglon(
                    fila, rotulo, control, expandir=posicion == "estirado")
                caja.Add(fila, 0, wx.EXPAND | wx.ALL, 8)
                controles[(tipo, posicion)] = control
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        dialogo.SetClientSize((520, 260))
        paleta.pintar_ventana(dialogo)
        return dialogo, controles

    def _campo_interno(self, combo):
        info = _InfoCombo()
        info.cb = ctypes.sizeof(info)
        if not _USER32.GetComboBoxInfo(combo.GetHandle(), ctypes.byref(info)):
            self.fail("GetComboBoxInfo devolvió falso")
        self.assertTrue(info.campo)
        return _ventana_rect(info.campo)

    def _centro_del_campo(self, combo, momento):
        campo = self._campo_interno(combo)
        control = _ventana_rect(combo.GetHandle())
        centro_campo = (campo.top + campo.bottom) / 2
        centro_control = (control.top + control.bottom) / 2
        self.assertLessEqual(abs(centro_campo - centro_control), 1,
                             (momento, campo, control))
        self.assertEqual(
            campo.bottom - campo.top,
            combo.GetCharHeight() + combo.FromDIP(2),
            (momento, campo, control))
        self.assertEqual(campo.left - control.left,
                         combo.FromDIP(campos.MARGEN_X), momento)
        hueco = campo_combo._hueco_combo(combo)
        self.assertEqual(
            combo.ClientToScreen(hueco.GetPosition()),
            wx.Point(campo.left, campo.top), (momento, campo, control))
        self.assertEqual(
            hueco.GetSize(),
            wx.Size(campo.right - campo.left, campo.bottom - campo.top),
            (momento, campo, control))

    def test_p1_el_campo_del_desplegable_queda_centrado(self):
        dialogo = wx.Dialog(None, title="Combo", name="DialogoCombo",
                            size=(460, 220))
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo, name="PanelCombo")
        vs = wx.BoxSizer(wx.VERTICAL)
        combo = wx.ComboBox(panel, choices=["Uno", "Dos"],
                            style=wx.CB_DROPDOWN, name="Combo")
        vs.Add(combo, 0, wx.EXPAND | wx.ALL, 12)
        panel.SetSizer(vs)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        paleta.pintar_ventana(dialogo)
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        dialogo.Layout()
        wx.Yield()
        self._centro_del_campo(combo, "al abrir")
        dialogo.SetSize((620, 280))
        dialogo.Layout()
        wx.Yield()
        self._centro_del_campo(combo, "al cambiar la ventana")
        combo.SetSize((combo.GetSize().width, combo.FromDIP(46)))
        wx.Yield()
        self.assertEqual(combo.GetSize().height, combo.FromDIP(46))
        self._centro_del_campo(combo, "al cambiar el tamaño del control")
        combo.SetValue("texto escrito")
        wx.Yield()
        self._centro_del_campo(combo, "después de escribir")
        puntos = combo.GetFont().GetFractionalPointSize()
        for escala in (1.4, 1.3, 1.0, 0.8):
            fuente = wx.Font(combo.GetFont())
            fuente.SetFractionalPointSize(puntos * escala)
            combo.SetFont(fuente)
            wx.Yield()
            self._centro_del_campo(combo, f"con la letra por {escala}")
        combo.SetFont(combo.GetFont().Bold())
        wx.Yield()
        self._centro_del_campo(combo, "con la misma letra en negrita")

    def test_p1_desplegables_miden_36_al_abrir_al_redimensionar_y_al_mostrarse(
            self):
        dialogo, controles = self._ventana_desplegables()
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        dialogo.Layout()
        wx.SafeYield()

        def comprobar(momento):
            for (tipo, posicion), control in controles.items():
                with self.subTest(momento=momento, tipo=tipo,
                                  posicion=posicion):
                    self.assertEqual(
                        self._alto_real(control), control.FromDIP(36))

        comprobar("al abrir")
        ancho, alto = dialogo.GetSize()
        dialogo.SetSize((ancho + 120, alto + 80))
        dialogo.Layout()
        wx.SafeYield()
        comprobar("al redimensionar")
        dialogo.Hide()
        wx.SafeYield()
        dialogo.Show()
        dialogo.Layout()
        wx.SafeYield()
        comprobar("al ocultar y mostrar")

    def test_p5_con_alto_contraste_no_cambia_nada(self):
        dialogo, panel = self._crear_dialogo()
        lectura = self._agregar_campo(
            panel, wx.TE_MULTILINE | wx.TE_READONLY, "uno\ndos")
        escritura = self._agregar_campo(
            panel, wx.TE_MULTILINE, "uno\ndos")
        dialogo.Fit()
        dialogo.Layout()
        campos = (lectura, escritura)
        antes = [(_rgb(c.GetBackgroundColour()),
                  _rgb(c.GetForegroundColour()), _estilo(c))
                 for c in campos]
        with mock.patch.object(tema, "ALTO_CONTRASTE", True), \
                mock.patch.object(vestir, "medir") as medir, \
                mock.patch.object(vestir, "dibujar") as dibujar, \
                mock.patch.object(desplazamiento, "vigilar") as vigilar:
            paleta.pintar_ventana(dialogo)
        medir.assert_not_called()
        dibujar.assert_not_called()
        vigilar.assert_not_called()
        despues = [(_rgb(c.GetBackgroundColour()),
                    _rgb(c.GetForegroundColour()), _estilo(c))
                   for c in campos]
        self.assertEqual(despues, antes)
        self.assertFalse(hasattr(panel, "_marcos"))


if __name__ == "__main__":
    unittest.main()
