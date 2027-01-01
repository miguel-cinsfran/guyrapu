# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Filas de atajos de la página Atajos de Preferencias.

Abre ventanas. Comprueba el dibujo de cada fila, sus medidas, el texto que
lee NVDA y los contratos de foco y captura.
"""

import ctypes
import tempfile
import unittest
from ctypes import wintypes
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core import config as cfg
from guyrapu.ui import atajos_captura, formulario, tema
from guyrapu.ui import paleta, preferencias_atajos
from guyrapu.ui.skin import letra, lienzo
from guyrapu.ui.tema import _T
from guyrapu.voice import motores
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import (app_de_prueba, armar_preferencias,
                                   destruir, pagina_por_titulo)


ACCION_EDITABLE = "rep_play"

_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.SendMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
_USER32.SendMessageW.restype = ctypes.c_ssize_t
_WM_CHANGEUISTATE = 0x0127
_UIS_SET = 0x0001
_UIS_CLEAR = 0x0002
_UISF_HIDEACCEL = 0x0002


def _cambiar_estado(ventana, accion):
    wparam = (accion & 0xFFFF) | (_UISF_HIDEACCEL << 16)
    _USER32.SendMessageW(
        ventana.GetHandle(), _WM_CHANGEUISTATE, wparam, 0)


def _distintos(imagen_a, imagen_b):
    for y in range(imagen_a.GetHeight()):
        for x in range(imagen_a.GetWidth()):
            if _pixel(imagen_a, x, y) != _pixel(imagen_b, x, y):
                return True
    return False


def _rgb(color):
    return (color.Red(), color.Green(), color.Blue())


def _cerca(pixel, color, tolerancia=0):
    buscado = _rgb(color)
    return all(abs(a - b) <= tolerancia for a, b in zip(pixel, buscado))


def _pixel(imagen, x, y):
    return (imagen.GetRed(x, y), imagen.GetGreen(x, y),
            imagen.GetBlue(x, y))


def _contraste(uno, otro):
    def luminancia(color):
        def lineal(canal):
            canal = canal / 255.0
            return (canal / 12.92 if canal <= 0.03928
                    else ((canal + 0.055) / 1.055) ** 2.4)
        return (0.2126 * lineal(color.Red())
                + 0.7152 * lineal(color.Green())
                + 0.0722 * lineal(color.Blue()))
    clara, oscura = sorted((luminancia(uno), luminancia(otro)),
                           reverse=True)
    return (clara + 0.05) / (oscura + 0.05)


def _caja_color(imagen, color, tolerancia=0, zona=None):
    x0, y0, x1, y1 = zona or (0, 0, imagen.GetWidth(), imagen.GetHeight())
    xs, ys = [], []
    for y in range(max(0, y0), min(imagen.GetHeight(), y1)):
        for x in range(max(0, x0), min(imagen.GetWidth(), x1)):
            if _cerca(_pixel(imagen, x, y), color, tolerancia):
                xs.append(x)
                ys.append(y)
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def _tiene_color_en(imagen, color, tolerancia=0, zona=None):
    return _caja_color(imagen, color, tolerancia, zona) is not None


def _tiene_color(imagen, color, tolerancia=0):
    return _tiene_color_en(imagen, color, tolerancia)


def _capturar(control, raton=None):
    ancho, alto = control.GetSize()
    bitmap = wx.Bitmap(max(1, ancho), max(1, alto))
    dc = wx.MemoryDC(bitmap)
    dc.SetBackground(wx.Brush(lienzo.fondo_de(control)))
    dc.Clear()
    dc.SetBackgroundMode(wx.TRANSPARENT)
    gc = wx.GraphicsContext.Create(dc)
    posicion = raton if raton is not None else wx.Point(-10000, -10000)
    with mock.patch.object(wx, "GetMousePosition", return_value=posicion):
        control._pintar_skin(dc, gc, wx.Size(max(1, ancho), max(1, alto)))
    del gc
    dc.SelectObject(wx.NullBitmap)
    return bitmap.ConvertToImage()


def _activar(boton):
    boton.GetEventHandler().ProcessEvent(
        wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId()))


class _Base(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ruta = Path(self.tmp.name)
        (self.ruta / "config.ini").write_text(cfg._CONFIG_FALLBACK,
                                              encoding="utf-8")
        parche = redirigir_rutas(self.ruta)
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _dialogo(self):
        with mock.patch.object(motores, "listar_voces",
                               return_value=["Voz de prueba"]):
            dialogo = armar_preferencias({}, "Atajos")
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _pagina(self):
        return self._dialogo().pagina_atajos

    def _mostrar(self, dialogo):
        for indice in range(dialogo.nb.GetPageCount()):
            if dialogo.nb.GetPageText(indice) == "Atajos":
                dialogo.nb.SetSelection(indice)
                break
        dialogo.Show()
        dialogo.Layout()
        pagina_por_titulo(dialogo, "Atajos").Layout()
        wx.Yield()

    def _pagina_en_cuadro(self, ancho):
        dialogo = wx.Dialog(None, title="Atajos",
                            size=(ancho, 600), name="DialogoAtajosPrueba")
        self.addCleanup(destruir, dialogo)
        pagina_obj = preferencias_atajos.PaginaAtajos(dialogo, {})
        panel = pagina_obj.construir(dialogo)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        dialogo.Show()
        dialogo.Layout()
        paleta.pintar_ventana(dialogo)
        dialogo.Layout()
        panel.Layout()
        wx.Yield()
        return panel, pagina_obj


class TestDibujoFilaAtajo(_Base):

    def test_p1_accion_a_la_izquierda_y_combinacion_a_la_derecha(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_atajos
        self._mostrar(dialogo)
        boton = pagina._botones_atajo[ACCION_EDITABLE]
        ancho, alto = boton.GetSize()
        self.assertEqual(alto, boton.FromDIP(36))
        imagen = _capturar(boton)
        caja = _caja_color(imagen, _T.tonal, 2)
        self.assertIsNotNone(caja)
        self.assertGreater(caja[0], ancho // 2)
        self.assertTrue(_tiene_color_en(imagen, _T.text, 40,
                                        (0, 0, caja[0], alto)))
        self.assertTrue(_tiene_color_en(imagen, _T.text, 20,
                                        (caja[0], caja[1], caja[2] + 1,
                                         caja[3] + 1)))
        self.assertEqual(_pixel(imagen, 2, alto // 2), _rgb(_T.field))
        rect = boton.GetScreenRect()
        raton = wx.Point(rect.x + rect.width // 2,
                         rect.y + rect.height // 2)
        imagen_sobre = _capturar(boton, raton=raton)
        self.assertEqual(_pixel(imagen_sobre, 2, alto // 2), _rgb(_T.soft))
        with mock.patch.object(letra, "fuente", wraps=letra.fuente) as fuente:
            _capturar(boton)
        llamadas = {llamada.args for llamada in fuente.call_args_list}
        self.assertIn((15, False), llamadas)
        self.assertIn((13, True), llamadas)
        from guyrapu.ui.skin import fila_atajo
        partes = fila_atajo.funcion(boton)()
        etiqueta = atajos_captura.etiqueta_de_accion(ACCION_EDITABLE)
        self.assertEqual(partes, (
            etiqueta,
            atajos_captura.mostrar_atajo(
                cfg.todos_los_atajos_default()[ACCION_EDITABLE]),
            "normal"))

    def test_p6_sobre_la_fila_la_combinacion_va_sobre_field(self):
        self.addCleanup(tema.usar_paleta, False)
        for oscura in (False, True):
            with self.subTest(oscura=oscura):
                tema.usar_paleta(oscura)
                dialogo = self._dialogo()
                pagina = dialogo.pagina_atajos
                self._mostrar(dialogo)
                boton = pagina._botones_atajo[ACCION_EDITABLE]
                ancho, alto = boton.GetSize()
                rect = boton.GetScreenRect()
                raton = wx.Point(rect.x + rect.width // 2,
                                 rect.y + rect.height // 2)
                imagen = _capturar(boton, raton=raton)
                self.assertEqual(_pixel(imagen, 2, alto // 2),
                                 _rgb(_T.soft))
                zona = (ancho // 2, 0, ancho, alto)
                self.assertTrue(
                    _tiene_color_en(imagen, _T.field, 2, zona=zona),
                    "la combinación no va sobre field con el puntero encima")
                self.assertFalse(
                    _tiene_color_en(imagen, _T.tonal, 2, zona=zona))
                self.assertGreaterEqual(
                    _contraste(_T.text, _T.field), 4.5)

    def test_p2_fijo_y_vacio_van_en_gris_sin_recuadro(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_atajos
        self._mostrar(dialogo)
        fijo = pagina._botones_atajo["salir"]
        imagen = _capturar(fijo)
        self.assertFalse(_tiene_color(imagen, _T.tonal, 2))
        self.assertTrue(_tiene_color_en(
            imagen, _T.dim, 40, zona=(imagen.GetWidth() // 2, 0,
                                      imagen.GetWidth(), imagen.GetHeight())))
        with mock.patch.object(letra, "fuente", wraps=letra.fuente) as fuente:
            _capturar(fijo)
        llamadas = {llamada.args for llamada in fuente.call_args_list}
        self.assertIn((13, False), llamadas)
        self.assertNotIn((13, True), llamadas)
        etiqueta = atajos_captura.etiqueta_de_accion(ACCION_EDITABLE)
        pagina._valores_atajo[ACCION_EDITABLE] = ""
        pagina._restaurar_etiqueta_atajo(ACCION_EDITABLE, etiqueta)
        vacio = pagina._botones_atajo[ACCION_EDITABLE]
        imagen = _capturar(vacio)
        self.assertFalse(_tiene_color(imagen, _T.tonal, 2))
        self.assertTrue(_tiene_color_en(
            imagen, _T.dim, 40, zona=(imagen.GetWidth() // 2, 0,
                                      imagen.GetWidth(), imagen.GetHeight())))
        from guyrapu.ui.skin import fila_atajo
        self.assertEqual(fila_atajo.funcion(fijo)(), (
            atajos_captura.etiqueta_de_accion("salir"),
            atajos_captura.mostrar_atajo(
                cfg.todos_los_atajos_default()["salir"]), "fijo"))
        self.assertEqual(fila_atajo.funcion(vacio)(), (
            etiqueta, atajos_captura.mostrar_atajo(""), "vacio"))

    def test_p3_espera_lleva_recuadro_de_acento_y_vuelve_al_salir(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_atajos
        self._mostrar(dialogo)
        boton = pagina._botones_atajo[ACCION_EDITABLE]
        with mock.patch.object(preferencias_atajos, "anunciar"):
            _activar(boton)
        imagen = _capturar(boton)
        self.assertTrue(_tiene_color_en(
            imagen, _T.accent, 20, zona=(imagen.GetWidth() // 2, 0,
                                         imagen.GetWidth(), imagen.GetHeight())))
        self.assertTrue(_tiene_color_en(
            imagen, _T.primary_t, 40, zona=(imagen.GetWidth() // 2, 0,
                                            imagen.GetWidth(), imagen.GetHeight())))
        with mock.patch.object(letra, "fuente", wraps=letra.fuente) as fuente:
            _capturar(boton)
        self.assertIn((13, True),
                      {llamada.args for llamada in fuente.call_args_list})
        from guyrapu.ui.skin import fila_atajo
        etiqueta = atajos_captura.etiqueta_de_accion(ACCION_EDITABLE)
        self.assertEqual(fila_atajo.funcion(boton)(), (
            etiqueta, "Pulsa la combinación", "esperando"))
        modos = {accion: fila_atajo.funcion(otro)()[2]
                 for accion, otro in pagina._botones_atajo.items()}
        self.assertEqual([accion for accion, modo in modos.items()
                          if modo == "esperando"], [ACCION_EDITABLE])
        evento = mock.Mock()
        evento.GetKeyCode.return_value = wx.WXK_ESCAPE
        evento.GetModifiers.return_value = wx.MOD_NONE
        with mock.patch.object(preferencias_atajos, "anunciar"):
            pagina._on_tecla_captura(evento)
        imagen = _capturar(boton)
        self.assertFalse(_tiene_color(imagen, _T.accent, 10))
        self.assertTrue(_tiene_color(imagen, _T.tonal, 2))

    def test_p6_las_filas_forman_una_sola_tarjeta_con_esquinas_en_los_extremos(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_atajos
        self._mostrar(dialogo)
        acciones = next(acciones for _titulo, acciones in cfg.ATAJOS_GRUPOS
                        if len(acciones) >= 3)
        primera = pagina._botones_atajo[acciones[0]]
        media = pagina._botones_atajo[acciones[1]]
        anterior = pagina._botones_atajo[acciones[-2]]
        ultima = pagina._botones_atajo[acciones[-1]]
        self.assertEqual(
            media.GetPosition().y - (primera.GetPosition().y
                                     + primera.GetSize().height), 0)
        self.assertEqual(
            ultima.GetPosition().y - (anterior.GetPosition().y
                                      + anterior.GetSize().height), 0)
        imagen_primera = _capturar(primera)
        imagen_media = _capturar(media)
        self.assertTrue(_cerca(_pixel(imagen_primera, 2, 2), _T.bg, 8))
        self.assertTrue(_cerca(_pixel(imagen_media, 2, 2), _T.field, 8))
        self.assertTrue(_cerca(
            _pixel(imagen_media, imagen_media.GetWidth() // 2, 0),
            _T.edge, 30))
        # Entre dos filas hay una sola línea: la de arriba de cada una.
        self.assertTrue(_cerca(
            _pixel(imagen_media, imagen_media.GetWidth() // 2,
                   imagen_media.GetHeight() - 1), _T.field, 8))

    def test_p4_filas_a_dos_de_separacion_con_tope_de_640(self):
        panel, pagina = self._pagina_en_cuadro(1100)
        acciones = next(acciones for _titulo, acciones in cfg.ATAJOS_GRUPOS
                        if len(acciones) > 1)
        primera = pagina._botones_atajo[acciones[0]]
        segunda = pagina._botones_atajo[acciones[1]]
        self.assertEqual(primera.GetSize().height, primera.FromDIP(36))
        self.assertEqual(
            segunda.GetPosition().y - (primera.GetPosition().y
                                       + primera.GetSize().height),
            0)
        disponible = panel.GetClientSize().width - 2 * formulario.MARGEN
        for boton in pagina._botones_atajo.values():
            self.assertAlmostEqual(boton.GetSize().width, disponible,
                                   delta=1)
        panel_angosto, _pagina_angosta = self._pagina_en_cuadro(520)
        boton = _pagina_angosta._botones_atajo[acciones[0]]
        disponible = panel_angosto.GetClientSize().width - 2 * formulario.MARGEN
        self.assertAlmostEqual(boton.GetSize().width, disponible, delta=1)

    def test_accion_larga_se_corta_y_la_combinacion_sigue_entera(self):
        original = atajos_captura.etiqueta_de_accion
        larga = "Una acción larguísima que no entra en la fila del atajo"

        def etiqueta(accion):
            return larga if accion == ACCION_EDITABLE else original(accion)

        with mock.patch.object(preferencias_atajos, "etiqueta_de_accion",
                               side_effect=etiqueta):
            dialogo = self._dialogo()
        pagina = dialogo.pagina_atajos
        self._mostrar(dialogo)
        boton = pagina._botones_atajo[ACCION_EDITABLE]
        imagen = _capturar(boton)
        caja = _caja_color(imagen, _T.tonal, 2)
        self.assertIsNotNone(caja)
        combinacion = atajos_captura.mostrar_atajo(
            cfg.todos_los_atajos_default()[ACCION_EDITABLE])
        dc = wx.MemoryDC()
        dc.SetFont(letra.fuente(13, True))
        ancho_texto = dc.GetTextExtent(combinacion).x
        esperado = ancho_texto + 2 * boton.FromDIP(8)
        self.assertAlmostEqual(caja[2] - caja[0] + 1, esperado, delta=2)
        from guyrapu.ui.skin import fila_atajo
        with mock.patch.object(fila_atajo, "_acortar",
                               wraps=fila_atajo._acortar) as acortar:
            _capturar(boton)
        llamada = next(llamada for llamada in acortar.call_args_list
                       if llamada.args[1] == larga)
        self.assertLessEqual(boton.FromDIP(12) + llamada.args[2], caja[0])

    def test_foco_pinta_el_mismo_borde_de_acento(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_atajos
        self._mostrar(dialogo)
        boton = pagina._botones_atajo[ACCION_EDITABLE]
        sin_foco = _capturar(boton)
        self.assertFalse(_tiene_color(sin_foco, _T.accent, 10))
        with mock.patch.object(boton, "HasFocus", return_value=True):
            con_foco = _capturar(boton)
        self.assertTrue(_tiene_color(con_foco, _T.accent, 10))

    def test_subrayado_de_la_accion_sigue_el_estado_de_windows(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_atajos
        self._mostrar(dialogo)
        boton = pagina._botones_atajo[ACCION_EDITABLE]
        from guyrapu.ui.skin import fila_atajo
        fila_atajo.poner(boton, lambda: ("&Reproducir", "Ctrl+P", "normal"))
        _cambiar_estado(dialogo, _UIS_SET)
        wx.Yield()
        oculta = _capturar(boton)
        _cambiar_estado(dialogo, _UIS_CLEAR)
        wx.Yield()
        visible = _capturar(boton)
        self.assertTrue(
            _distintos(oculta, visible),
            "el subrayado de la fila no sigue el estado de Windows")


class TestTextosYContratos(_Base):

    def _esperados(self, pagina, valores):
        esperados = {}
        for accion in pagina._botones_atajo:
            etiqueta = atajos_captura.etiqueta_de_accion(accion)
            texto = atajos_captura.etiqueta_boton(
                etiqueta, valores.get(accion, ""))
            if accion in cfg.ATAJOS_FIJOS:
                texto = f"{texto} (fija)"
            esperados[accion] = texto
        return esperados

    def _comprobar(self, pagina, esperados):
        for accion, texto in esperados.items():
            with self.subTest(accion=accion):
                self.assertEqual(pagina._botones_atajo[accion].GetLabel(),
                                 texto)

    def test_p5_texto_de_los_botones_igual_que_la_base(self):
        pagina = self._pagina()
        base = cfg.todos_los_atajos_default()
        self._comprobar(pagina, self._esperados(pagina, base))
        etiqueta = atajos_captura.etiqueta_de_accion(ACCION_EDITABLE)
        with mock.patch.object(preferencias_atajos, "anunciar"):
            pagina._capturar_atajo(ACCION_EDITABLE, etiqueta)
        en_espera = self._esperados(pagina, base)
        en_espera[ACCION_EDITABLE] = f"{etiqueta}: pulsa la combinación"
        self._comprobar(pagina, en_espera)
        with mock.patch.object(preferencias_atajos, "anunciar"):
            pagina._salir_captura_atajo(True)
        self._comprobar(pagina, self._esperados(pagina, base))
        evento = mock.Mock()
        evento.GetKeyCode.return_value = wx.WXK_RETURN
        evento.GetModifiers.return_value = wx.MOD_NONE
        with mock.patch.object(preferencias_atajos, "anunciar"):
            pagina._capturar_atajo(ACCION_EDITABLE, etiqueta)
            pagina._on_tecla_captura(evento)
        sin_atajo = dict(base)
        sin_atajo[ACCION_EDITABLE] = ""
        self._comprobar(pagina, self._esperados(pagina, sin_atajo))
        with mock.patch.object(preferencias_atajos, "anunciar"):
            pagina._restablecer_atajos(None)
        self._comprobar(pagina, self._esperados(pagina, base))

    def test_mismos_controles_nombres_orden_y_ayuda(self):
        pagina = self._pagina()
        orden = [accion for _titulo, acciones in cfg.ATAJOS_GRUPOS
                 for accion in acciones]
        self.assertEqual(list(pagina._botones_atajo), orden)
        for accion in orden:
            boton = pagina._botones_atajo[accion]
            with self.subTest(accion=accion):
                self.assertEqual(boton.GetName(), f"Atajo_{accion}")
                self.assertTrue(boton.IsEnabled())
                self.assertTrue(boton.AcceptsFocusFromKeyboard())
                if accion in cfg.ATAJOS_FIJOS:
                    self.assertEqual(boton.GetToolTipText(), "")
                else:
                    self.assertEqual(
                        boton.GetToolTipText(),
                        "Pulsa para capturar una nueva combinación.")

    def test_activar_abre_espera_y_esc_cancela_con_el_foco_en_la_fila(self):
        dialogo = self._dialogo()
        pagina = dialogo.pagina_atajos
        self._mostrar(dialogo)
        boton = pagina._botones_atajo[ACCION_EDITABLE]
        etiqueta = atajos_captura.etiqueta_de_accion(ACCION_EDITABLE)
        boton.SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), boton)
        ayuda = atajos_captura._AREA_AYUDA.get(
            cfg.ATAJOS_AREA.get(ACCION_EDITABLE), "")
        with mock.patch.object(preferencias_atajos, "anunciar") as anunciar:
            _activar(boton)
        self.assertEqual(pagina._capturando_atajo,
                         (ACCION_EDITABLE, etiqueta))
        anunciar.assert_called_once_with(
            atajos_captura.texto_de_espera(etiqueta, ayuda))
        evento = mock.Mock()
        evento.GetKeyCode.return_value = wx.WXK_ESCAPE
        evento.GetModifiers.return_value = wx.MOD_NONE
        with mock.patch.object(preferencias_atajos, "anunciar") as anunciar:
            pagina._on_tecla_captura(evento)
        self.assertIsNone(pagina._capturando_atajo)
        anunciar.assert_called_once_with("Sin cambios")
        self.assertIs(wx.Window.FindFocus(), boton)

    def test_p6_con_contraste_alto_la_pagina_queda_como_hoy(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            dialogo = self._dialogo()
            pagina = dialogo.pagina_atajos
        acciones = next(acciones for _titulo, acciones in cfg.ATAJOS_GRUPOS
                        if len(acciones) > 1)
        primera = pagina._botones_atajo[acciones[0]]
        segunda = pagina._botones_atajo[acciones[1]]
        self.assertEqual(
            primera.GetContainingSizer().GetItem(primera).GetBorder(), 0)
        self.assertEqual(
            segunda.GetContainingSizer().GetItem(segunda).GetBorder(), 12)
        self.assertNotEqual(primera.GetMaxSize().width,
                            primera.FromDIP(640))
        self.assertFalse(hasattr(primera, "_pintar_skin"))
        self.assertFalse(getattr(primera, "_medido", False))


if __name__ == "__main__":
    unittest.main()
