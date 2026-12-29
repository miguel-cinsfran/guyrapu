# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las regiones de la ventana Música y de F6 / Mayús+F6.

Abre la ventana real para comprobar el foco y el anuncio.
"""

import unittest
from unittest import mock

from guyrapu.ui import musica_regiones, musica_ventana
from tests.pseudo_prueba import con_pseudo
from tests.ventanas_prueba import app_de_prueba, destruir

try:
    import wx
    _HAY_WX = True
except Exception:
    wx = None
    _HAY_WX = False


class Evento:
    """Doble mínimo de un evento de teclado de wx."""

    def __init__(self, keycode=0, mods=0):
        self._keycode = keycode
        self._mods = mods
        self.skipped = False

    def GetKeyCode(self):
        return self._keycode

    def GetModifiers(self):
        return self._mods

    def Skip(self):
        self.skipped = True


class TestRegionesMusica(unittest.TestCase):
    """La cuenta de la zona siguiente es una función pura."""

    def test_p1_avanza_y_retrocede_entre_las_cuatro_zonas(self):
        regiones = musica_regiones
        zonas = regiones.zonas_visibles(True)
        self.assertEqual(zonas, (
            regiones.ZONA_COLECCIONES, regiones.ZONA_CANCIONES,
            regiones.ZONA_COLA, regiones.ZONA_REPRODUCCION))
        for actual, siguiente in zip(zonas, zonas[1:] + zonas[:1]):
            with self.subTest(actual=actual, paso=1):
                self.assertEqual(
                    regiones.zona_siguiente(actual, 1, True), siguiente)
        for actual, anterior in zip(zonas, zonas[-1:] + zonas[:-1]):
            with self.subTest(actual=actual, paso=-1):
                self.assertEqual(
                    regiones.zona_siguiente(actual, -1, True), anterior)

    def test_p2_la_cola_solo_entra_si_esta_visible(self):
        regiones = musica_regiones
        self.assertEqual(regiones.zonas_visibles(False), (
            regiones.ZONA_COLECCIONES, regiones.ZONA_CANCIONES,
            regiones.ZONA_REPRODUCCION))
        self.assertEqual(
            regiones.zona_siguiente(
                regiones.ZONA_CANCIONES, 1, False),
            regiones.ZONA_REPRODUCCION)
        self.assertEqual(
            regiones.zona_siguiente(
                regiones.ZONA_REPRODUCCION, -1, False),
            regiones.ZONA_CANCIONES)

    def test_p5_fuera_de_zona_va_a_la_siguiente_o_a_la_anterior(self):
        regiones = musica_regiones
        casos = (
            # hueco, cola visible, paso, esperada
            (1, True, 1, regiones.ZONA_CANCIONES),
            (1, True, -1, regiones.ZONA_COLECCIONES),
            (2, False, 1, regiones.ZONA_REPRODUCCION),
            (2, False, -1, regiones.ZONA_CANCIONES),
            (3, True, 1, regiones.ZONA_REPRODUCCION),
            (3, True, -1, regiones.ZONA_COLA),
            (0, True, 1, regiones.ZONA_COLECCIONES),
            (0, True, -1, regiones.ZONA_REPRODUCCION),
            (4, True, 1, regiones.ZONA_COLECCIONES),
            (4, True, -1, regiones.ZONA_REPRODUCCION),
        )
        for hueco, visible, paso, esperada in casos:
            with self.subTest(hueco=hueco, visible=visible, paso=paso):
                self.assertEqual(
                    regiones.zona_siguiente(None, paso, visible, hueco),
                    esperada)


@unittest.skipUnless(_HAY_WX, "wxPython no está instalado")
class TestVentanaRegiones(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.anuncios = []
        self._parche = mock.patch.object(
            musica_ventana, "anunciar",
            lambda texto, urgente=True: self.anuncios.append(texto))
        self._parche.start()
        self.ventana = None

    def tearDown(self):
        if self.ventana is not None:
            self.ventana._cancelar_temporizador()
            self.ventana._parar_igualando()
            destruir(self.ventana)
        self._parche.stop()

    def _abrir(self, control):
        self.ventana = musica_ventana.VentanaMusica(None, control)
        self.anuncios.clear()
        return self.ventana

    def _biblioteca(self):
        from tests.test_musica_ventana import _biblioteca_de
        return _biblioteca_de("Rock", "Jazz")

    def _control(self, cola_visible=False, filtros=False):
        from tests.test_musica_ventana import ControlFalso
        return ControlFalso(
            biblioteca=self._biblioteca(), cola_visible=cola_visible,
            filtros_guardados=(filtros, "", "coleccion"))

    def _pulsar(self, codigo=wx.WXK_F6, mods=0):
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.SetKeyCode(codigo)
        evento.SetControlDown(bool(mods & wx.MOD_CONTROL))
        evento.SetShiftDown(bool(mods & wx.MOD_SHIFT))
        evento.SetAltDown(bool(mods & wx.MOD_ALT))
        self.ventana.GetEventHandler().ProcessEvent(evento)

    def test_p1_f6_y_mayus_f6_recorren_las_zonas_en_los_dos_sentidos(self):
        self._abrir(self._control(cola_visible=True))
        ida = (
            (self.ventana.lb_colecciones, self.ventana.lb_temas),
            (self.ventana.lb_temas, self.ventana.lb_cola),
            (self.ventana.lb_cola, self.ventana.banda.btn_reproducir),
            (self.ventana.banda.btn_reproducir,
             self.ventana.lb_colecciones),
        )
        for origen, destino in ida:
            origen.SetFocus()
            self._pulsar(wx.WXK_F6)
            self.assertIs(wx.Window.FindFocus(), destino)
        vuelta = (
            (self.ventana.lb_colecciones,
             self.ventana.banda.btn_reproducir),
            (self.ventana.banda.btn_reproducir, self.ventana.lb_cola),
            (self.ventana.lb_cola, self.ventana.lb_temas),
            (self.ventana.lb_temas, self.ventana.lb_colecciones),
        )
        for origen, destino in vuelta:
            origen.SetFocus()
            self._pulsar(wx.WXK_F6, wx.MOD_SHIFT)
            self.assertIs(wx.Window.FindFocus(), destino)

    def test_p2_desde_canciones_sin_cola_f6_va_a_reproducir(self):
        self._abrir(self._control())
        self.assertFalse(self.ventana.lb_cola.IsShown())
        self.ventana.lb_temas.SetFocus()
        self._pulsar(wx.WXK_F6)
        self.assertIs(wx.Window.FindFocus(),
                      self.ventana.banda.btn_reproducir)
        self.ventana.banda.btn_reproducir.SetFocus()
        self._pulsar(wx.WXK_F6, wx.MOD_SHIFT)
        self.assertIs(wx.Window.FindFocus(), self.ventana.lb_temas)

    def test_p3_reproduccion_enfoca_reproducir_o_pausar(self):
        self._abrir(self._control(cola_visible=True))
        self.ventana.lb_cola.SetFocus()
        self._pulsar(wx.WXK_F6)
        self.assertIs(wx.Window.FindFocus(),
                      self.ventana.banda.btn_reproducir)
        self.ventana.banda.btn_siguiente.SetFocus()
        self._pulsar(wx.WXK_F6)
        self.assertIs(wx.Window.FindFocus(), self.ventana.lb_colecciones)

    def test_p4_anuncia_reproduccion_despues_de_mover_el_foco(self):
        self._abrir(self._control(cola_visible=True))
        self.ventana.lb_cola.SetFocus()
        acciones = []
        original = self.ventana.banda.btn_reproducir.SetFocus

        def enfocar():
            acciones.append("foco")
            original()

        with mock.patch.object(
                self.ventana.banda.btn_reproducir, "SetFocus",
                side_effect=enfocar), mock.patch.object(
                musica_ventana, "anunciar", acciones.append):
            self._pulsar(wx.WXK_F6)
        self.assertEqual(acciones, ["foco", "Reproducción"])
        with con_pseudo():
            self.ventana.lb_cola.SetFocus()
            self._pulsar(wx.WXK_F6)
        self.assertEqual(self.anuncios[-1], "[¡Reproducción!]")

    def test_p4_las_tres_listas_no_anuncian_nada(self):
        self._abrir(self._control(cola_visible=True))
        for origen, destino, paso in (
                (self.ventana.lb_colecciones, self.ventana.lb_temas, 1),
                (self.ventana.lb_temas, self.ventana.lb_cola, 1),
                (self.ventana.lb_cola, self.ventana.lb_temas, -1)):
            origen.SetFocus()
            mods = wx.MOD_SHIFT if paso < 0 else 0
            self._pulsar(wx.WXK_F6, mods)
            self.assertIs(wx.Window.FindFocus(), destino)
        self.assertEqual(self.anuncios, [])

    def test_p5_desde_fuera_de_zona_va_a_la_siguiente_o_la_anterior(self):
        self._abrir(self._control(filtros=True))
        for control in (self.ventana.txt_buscar,
                        self.ventana.filtros.cb_mostrar):
            control.SetFocus()
            self._pulsar(wx.WXK_F6)
            self.assertIs(wx.Window.FindFocus(), self.ventana.lb_temas)
            control.SetFocus()
            self._pulsar(wx.WXK_F6, wx.MOD_SHIFT)
            self.assertIs(wx.Window.FindFocus(),
                          self.ventana.lb_colecciones)
        self.ventana.btn_cerrar.SetFocus()
        self._pulsar(wx.WXK_F6)
        self.assertIs(wx.Window.FindFocus(),
                      self.ventana.banda.btn_reproducir)
        self.ventana.btn_cerrar.SetFocus()
        self._pulsar(wx.WXK_F6, wx.MOD_SHIFT)
        self.assertIs(wx.Window.FindFocus(), self.ventana.lb_temas)
        self.ventana._alternar_cola()
        self.ventana.btn_cerrar.SetFocus()
        self._pulsar(wx.WXK_F6, wx.MOD_SHIFT)
        self.assertIs(wx.Window.FindFocus(), self.ventana.lb_cola)

    def test_f6_con_ctrl_o_alt_no_se_toma(self):
        self._abrir(self._control())
        for mods in (wx.MOD_CONTROL, wx.MOD_ALT,
                     wx.MOD_CONTROL | wx.MOD_SHIFT):
            with self.subTest(mods=mods):
                self.ventana.lb_temas.SetFocus()
                evento = Evento(wx.WXK_F6, mods)
                self.ventana._tecla_atajo(evento)
                self.assertIs(wx.Window.FindFocus(), self.ventana.lb_temas)
                self.assertTrue(evento.skipped)
