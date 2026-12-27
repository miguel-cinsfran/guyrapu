# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del botón de Guy, con ventanas de verdad."""

import time
import unittest
from unittest import mock

import wx

from guyrapu.ui import tema
from guyrapu.ui.guy import boton as modulo_boton
from guyrapu.ui.guy import pintor, textos, vida
from tests.ventanas_prueba import app_de_prueba, destruir


class TestBotonGuy(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.ventana = wx.Frame(None)
        self.addCleanup(destruir, self.ventana)
        self.anuncios = []
        self.sonidos = []

    def _crear(self, mostrar=True, movimiento=vida.TODO, **extra):
        kwargs = dict(anunciar=self.anuncios.append,
                      sonar=self.sonidos.append, movimiento=movimiento)
        kwargs.update(extra)
        boton = modulo_boton.BotonGuy(
            self.ventana, "#0A3634", **kwargs)
        self.addCleanup(destruir, boton)
        if mostrar:
            self.ventana.Show()
            boton.Show()
            wx.Yield()
        return boton

    @staticmethod
    def _pulsar(boton):
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)

    @staticmethod
    def _relojes(boton):
        return [valor for valor in vars(boton).values()
                if isinstance(valor, wx.Timer)]

    def test_el_nombre_exacto_en_cada_estado_y_no_cambia_al_tocarlo(self):
        boton = self._crear(mostrar=False)
        for texto, situacion in (
                ("sin conexión", vida.SIN_CONEXION),
                ("leyendo el chat", vida.LEYENDO),
                ("en pausa", vida.EN_PAUSA),
                ("al aire", vida.AL_AIRE)):
            with self.subTest(texto=texto):
                boton.poner_estado(texto, situacion)
                self.assertEqual(f"Guy: {texto}", boton.GetName())
                self.assertEqual(f"Guy: {texto}", boton.GetLabel())
        boton.poner_estado("leyendo el chat", vida.LEYENDO)
        nombre = boton.GetName()
        self._pulsar(boton)
        self.assertEqual(nombre, boton.GetName())

    def test_al_activarlo_anuncia_y_suena_y_al_esperar_no_llama(self):
        boton = self._crear(mostrar=True)
        self._pulsar(boton)
        self.assertEqual(1, len(self.anuncios))
        frases = {texto for grupo in textos.TEXTOS.values()
                  for texto in grupo}
        frases |= {texto for grupo in textos.FRASES_DE_SITUACION.values()
                   for texto in grupo}
        self.assertIn(self.anuncios[0], frases)
        self.assertEqual(["campana"], self.sonidos)
        boton._proxima_espera = time.monotonic() - 1
        boton._proximo_parpadeo = time.monotonic() + 100
        boton._al_ocio(None)
        self.assertEqual(1, len(self.anuncios))
        self.assertEqual(["campana"], self.sonidos)

    def test_oculto_no_deja_relojes_andando(self):
        boton = self._crear(mostrar=True)
        relojes = self._relojes(boton)
        self.assertEqual(2, len(relojes))
        self.assertTrue(any(reloj.IsRunning() for reloj in relojes))
        boton.Hide()
        wx.Yield()
        self.assertFalse(any(reloj.IsRunning() for reloj in relojes))
        boton.Show()
        wx.Yield()
        self.assertTrue(any(reloj.IsRunning() for reloj in relojes))

    def test_minimizado_no_deja_relojes_andando(self):
        boton = self._crear(mostrar=True)
        relojes = self._relojes(boton)
        self.ventana.Iconize(True)
        wx.Yield()
        self.assertFalse(any(reloj.IsRunning() for reloj in relojes))
        self.ventana.Iconize(False)
        wx.Yield()
        self.assertTrue(any(reloj.IsRunning() for reloj in relojes))

    def test_destruido_no_deja_relojes_andando(self):
        boton = self._crear(mostrar=True)
        relojes = self._relojes(boton)
        boton.Destroy()
        for reloj in relojes:
            self.assertFalse(reloj.IsRunning())

    def test_sin_animaciones_no_se_mueve_pero_responde(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=False):
            boton = self._crear(mostrar=True)
            relojes = self._relojes(boton)
            self.assertFalse(any(reloj.IsRunning() for reloj in relojes))
            self._pulsar(boton)
            self.assertEqual(1, len(self.anuncios))
            self.assertFalse(any(reloj.IsRunning() for reloj in relojes))

    def test_con_movimiento_al_tocar_solo_se_mueve_al_tocarlo(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=True, movimiento=vida.AL_TOCAR)
            relojes = self._relojes(boton)
            self.assertFalse(any(reloj.IsRunning() for reloj in relojes))
            self._pulsar(boton)
            self.assertTrue(boton._reloj_animacion.IsRunning())

    def test_con_movimiento_ninguno_responde_sin_moverse(self):
        with mock.patch.object(modulo_boton, "_animaciones_activas",
                               return_value=True):
            boton = self._crear(mostrar=True, movimiento=vida.NINGUNO)
            relojes = self._relojes(boton)
            self.assertFalse(any(reloj.IsRunning() for reloj in relojes))
            self._pulsar(boton)
            self.assertEqual(1, len(self.anuncios))
            self.assertFalse(any(reloj.IsRunning() for reloj in relojes))

    def test_el_pintor_reutiliza_los_colores_en_cache(self):
        self.assertIs(pintor._color("#FFFFFF", 1.0),
                      pintor._color("#FFFFFF", 1.0))

    def test_con_alto_contraste_conserva_el_texto_del_boton(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            boton = self._crear(mostrar=False)
            boton.poner_estado("sin conexión", vida.SIN_CONEXION)
            self.assertEqual("Guy: sin conexión", boton.GetName())
            self.assertEqual("Guy: sin conexión", boton.GetLabel())


if __name__ == "__main__":
    unittest.main()
