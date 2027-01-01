# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la pieza que mide los cuadros de texto de solo lectura.

La cuenta de renglones es pura; el resto abre ventanas con wx.
"""

import ctypes
import time
import unittest
from ctypes import wintypes
from unittest import mock

import wx

from guyrapu.ui import paleta, texto_a_medida
from tests.ventanas_prueba import app_de_prueba, destruir, rect_visible

_USER32 = ctypes.WinDLL("user32", use_last_error=True)
_USER32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
_USER32.GetWindowLongW.restype = ctypes.c_long
_GWL_STYLE = -16
_WS_VSCROLL = 0x00200000


def _tiene_barra(control):
    return bool(_USER32.GetWindowLongW(control.GetHandle(), _GWL_STYLE)
                & _WS_VSCROLL)


def _esperar_barra(control, visible, plazo=3.0):
    fin = time.monotonic() + plazo
    while time.monotonic() < fin:
        if _tiene_barra(control) == visible:
            return
        wx.Yield()
        time.sleep(0.01)
    estado = "visible" if visible else "oculta"
    raise AssertionError(f"la barra no quedó {estado}")


def _lineas_de(campo):
    char = campo.GetCharHeight()
    aire = campo.FromDIP(4) + 2 * campo.FromDIP(7)
    alto = rect_visible(campo).height
    return round((alto - aire) / char)


class TestRenglones(unittest.TestCase):

    def test_una_linea_simple_ocupa_un_renglon(self):
        medir = lambda texto: len(texto) * 10
        self.assertEqual(texto_a_medida.renglones("uno dos", 100, medir), 1)
        self.assertEqual(texto_a_medida.renglones("", 100, medir), 1)

    def test_la_palabra_que_no_entra_baja_al_renglon_siguiente(self):
        medir = lambda texto: len(texto) * 10
        self.assertEqual(
            texto_a_medida.renglones("uno dos tres", 100, medir), 2)

    def test_respeta_los_saltos_de_linea_incluso_los_vacios(self):
        medir = lambda texto: len(texto) * 10
        self.assertEqual(
            texto_a_medida.renglones("uno\n\ndos", 100, medir), 3)

    def test_una_palabra_mas_ancha_que_el_cuadro_se_corta_por_letras(self):
        medir = lambda texto: len(texto) * 10
        self.assertEqual(
            texto_a_medida.renglones("abcdefghijklmnopqrstuvwxyz", 100, medir),
            3)
        self.assertEqual(
            texto_a_medida.renglones("uno abcdefghijklmnopqrst", 100, medir),
            3)

    def test_partir_en_renglones_devuelve_los_renglones_que_cuenta(self):
        medir = lambda texto: len(texto) * 10
        lineas = texto_a_medida.partir_en_renglones(
            "uno dos tres\nabcdefghijklmnopqrstuvwxyz", 100, medir)
        self.assertEqual(
            lineas, ["uno dos", "tres", "abcdefghij", "klmnopqrst",
                     "uvwxyz"])
        self.assertEqual(len(lineas),
                         texto_a_medida.renglones(
                             "uno dos tres\nabcdefghijklmnopqrstuvwxyz",
                             100, medir))


class BaseCampo(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _campo(self, texto, minimo, maximo, ancho=420,
               estilo=wx.TE_MULTILINE | wx.TE_READONLY):
        dialogo = wx.Dialog(None, title="Cuadro de prueba",
                            name="DialogoMedida")
        self.addCleanup(destruir, dialogo)
        panel = wx.Panel(dialogo)
        caja = wx.BoxSizer(wx.VERTICAL)
        campo = wx.TextCtrl(
            panel, value=texto, style=estilo, name="Campo de prueba")
        caja.Add(campo, 0, wx.EXPAND | wx.ALL, 16)
        panel.SetSizer(caja)
        marco = wx.BoxSizer(wx.VERTICAL)
        marco.Add(panel, 1, wx.EXPAND)
        dialogo.SetSizer(marco)
        dialogo.SetClientSize((ancho, 320))
        paleta.pintar_ventana(dialogo)
        texto_a_medida.a_medida(campo, minimo, maximo)
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        dialogo.Layout()
        wx.Yield()
        return dialogo, campo


class TestMedidaDeCampo(BaseCampo):

    def _esperado(self, campo, lineas, minimo=2):
        if minimo == 1 and lineas == 1:
            return campo.FromDIP(36)
        return (lineas * campo.GetCharHeight() + campo.FromDIP(4)
                + 2 * campo.FromDIP(7))

    def test_p1_una_palabra_usa_el_minimo_de_dos_renglones(self):
        _, campo = self._campo("Palabra", 2, 8)
        self.assertEqual(rect_visible(campo).height,
                         self._esperado(campo, 2))

    def test_p1_con_minimo_uno_un_renglon_mide_36(self):
        _, campo = self._campo("Palabra", 1, 2)
        self.assertEqual(rect_visible(campo).height, campo.FromDIP(36))

    def test_p1_tres_renglones_miden_tres_renglones(self):
        _, campo = self._campo("uno\ndos\ntres", 2, 8)
        self.assertEqual(rect_visible(campo).height,
                         self._esperado(campo, 3))

    def test_p2_veinte_renglones_quedan_en_el_maximo_y_se_desplazan(self):
        texto = "\n".join(f"Renglón {n}" for n in range(20))
        _, campo = self._campo(texto, 2, 8)
        self.assertEqual(rect_visible(campo).height,
                         self._esperado(campo, 8))
        self.assertTrue(campo.GetWindowStyle() & wx.TE_READONLY)
        self.assertTrue(campo.GetWindowStyle() & wx.TE_MULTILINE)
        self.assertEqual(campo.GetValue(), texto)
        campo.SetFocus()
        wx.Yield()
        _esperar_barra(campo, True)

    def test_p2_al_angostar_la_ventana_vuelve_a_medir(self):
        texto = " ".join(["palabra"] * 12)
        dialogo, campo = self._campo(texto, 2, 8, ancho=760)
        self.addCleanup(dialogo.Hide)
        alto_ancho = rect_visible(campo).height
        lineas_ancho = _lineas_de(campo)
        dialogo.SetClientSize((260, 320))
        dialogo.Layout()
        wx.Yield()
        alto_angosto = rect_visible(campo).height
        lineas_angosto = _lineas_de(campo)
        self.assertGreater(lineas_angosto, lineas_ancho)
        self.assertGreater(alto_angosto, alto_ancho)
        self.assertEqual(alto_angosto,
                         self._esperado(campo, lineas_angosto, minimo=2))

    def test_p2_no_repite_si_nada_cambio(self):
        original = texto_a_medida.renglones
        llamadas = []

        def contar(*args, **kwargs):
            llamadas.append(args)
            return original(*args, **kwargs)

        dialogo, campo = self._campo("una frase corta", 2, 8)
        with mock.patch.object(
                texto_a_medida, "renglones", side_effect=contar):
            antes = len(llamadas)
            campo.SetValue(campo.GetValue())
            campo.SendSizeEvent()
            wx.Yield()
            self.assertEqual(len(llamadas), antes)
            dialogo.SetClientSize((260, 320))
            dialogo.Layout()
            wx.Yield()
            self.assertGreater(len(llamadas), antes)

    def test_p2_cambiar_el_alto_no_mueve_foco_ni_cursor(self):
        texto = " ".join(["palabra"] * 12)
        dialogo, campo = self._campo(texto, 2, 10, ancho=760)
        campo.SetFocus()
        wx.Yield()
        campo.SetInsertionPoint(5)
        campo.SetSelection(2, 8)
        antes = (wx.Window.FindFocus(), campo.GetInsertionPoint(),
                 campo.GetSelection())
        alto_antes = rect_visible(campo).height
        dialogo.SetClientSize((260, 320))
        dialogo.Layout()
        wx.Yield()
        self.assertNotEqual(rect_visible(campo).height, alto_antes)
        self.assertIs(wx.Window.FindFocus(), antes[0])
        self.assertEqual(campo.GetInsertionPoint(), antes[1])
        self.assertEqual(campo.GetSelection(), antes[2])


class TestCuadrosDelDiseno(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _mostrar(self, dialogo):
        self.addCleanup(destruir, dialogo)
        dialogo.Show()
        self.addCleanup(dialogo.Hide)
        dialogo.Layout()
        wx.Yield()
        return dialogo

    def _comprobar(self, campo, minimo, maximo):
        aire = campo.FromDIP(4) + 2 * campo.FromDIP(7)
        char = campo.GetCharHeight()
        campo.SetValue("Corto.")
        wx.Yield()
        esperado_min = (campo.FromDIP(36) if minimo == 1
                        else minimo * char + aire)
        self.assertEqual(rect_visible(campo).height, esperado_min)
        campo.SetValue("\n".join(f"Línea {n}" for n in range(20)))
        wx.Yield()
        self.assertEqual(rect_visible(campo).height,
                         maximo * char + aire)

    def test_revision_de_obs_de_uno_a_cuatro_renglones(self):
        from guyrapu.obs import obs_prevuelo
        from guyrapu.ui import gui_directo_youtube

        revision = obs_prevuelo.Revision(
            "YouTube", "YouTube", "Sin Título", 1280, 720, "Principal",
            (), (), None, ())
        dialogo = self._mostrar(gui_directo_youtube.DialogoDirectoYoutube(
            None, titulo="Hola", revision=revision))
        self._comprobar(dialogo.txt_revision, 1, 4)

    def test_asistente_de_dos_a_ocho_renglones(self):
        from guyrapu.ui import dialogo_asistente_perfiles

        asistente = self._mostrar(
            dialogo_asistente_perfiles.DialogoAsistentePerfiles(None))
        self._comprobar(asistente.txt_explicacion, 2, 8)

    def test_resumen_de_dos_a_catorce_renglones(self):
        from guyrapu.ui import dialogo_asistente_perfiles

        corto = self._mostrar(
            dialogo_asistente_perfiles.DialogoResumenAsistente(
                None, "Corto."))
        campo = corto.txt_resumen
        aire = (dialogo_asistente_perfiles.AIRE_RESUMEN
                + 2 * campo.FromDIP(7))
        self.assertEqual(
            (rect_visible(campo).height - aire) // campo.GetCharHeight(), 2)
        largo = self._mostrar(
            dialogo_asistente_perfiles.DialogoResumenAsistente(
                None, "\n".join(f"Línea {n}" for n in range(20))))
        campo = largo.txt_resumen
        self.assertEqual(
            (rect_visible(campo).height - aire) // campo.GetCharHeight(),
            dialogo_asistente_perfiles.MAX_RENGLONES)


if __name__ == "__main__":
    unittest.main()
