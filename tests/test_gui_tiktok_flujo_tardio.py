# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la ventana cuando el flujo de TikTok llega tarde."""

import queue
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

from guyrapu.ui import gui
from tests.ventanas_prueba import app_de_prueba, destruir


class TestFlujoTardioVentana(unittest.TestCase):

    URL_A = ("https://pull-flv-l1-sg01.tiktokcdn.com"
             "/game/stream-2137954827079778396_hd.flv"
             "?expire=1761247296&sign=aaaa")
    URL_C = ("https://pull-flv-l1-sg01.tiktokcdn.com"
             "/game/stream-9999_hd.flv"
             "?expire=1761247356&sign=bbbb")

    def setUp(self):
        self.app = app_de_prueba()

    def _ventana(self, autoplay=True):
        configuracion = {
            "atajos_raw": {}, "filtro_activo": "todos",
            "mostrar_botones_reproductor": False, "mostrar_metadatos": True,
            "mostrar_total_superchats": True, "overlay_activo": False,
            "programados_activo": False, "autoplay_reproductor": autoplay,
        }
        stats = SimpleNamespace(leidos=0, superchats=0, descartados=0)
        worker = SimpleNamespace(get_rate=lambda: 0, get_volume=lambda: 100)
        with mock.patch.object(gui.diagnostico, "crear_hilo"):
            frame = gui.VentanaPrincipal(None, configuracion,
                                         queue.Queue(), stats, worker,
                                         threading.Event())
        self.addCleanup(destruir, frame)
        frame.ShowWithoutActivating()
        gui.wx.Yield()
        frame._rep_panel = mock.Mock()
        frame._conectado = True
        return frame

    def test_video_tardio_con_autoplay_encendido_reproduce(self):
        frame = self._ventana(autoplay=True)
        frame.configurar_tiktok("manu", "")
        gui.wx.Yield()
        frame._rep_panel.reset_mock()
        frame.configurar_tiktok("manu", self.URL_A)
        gui.wx.Yield()
        frame._rep_panel.set_flujo.assert_called_once_with(
            self.URL_A, autoplay=True)
        self.assertEqual(frame.sesion.url_flujo_tiktok, self.URL_A)

    def test_video_tardio_con_autoplay_apagado_no_reproduce(self):
        frame = self._ventana(autoplay=False)
        frame.configurar_tiktok("manu", "")
        gui.wx.Yield()
        frame._rep_panel.reset_mock()
        frame.configurar_tiktok("manu", self.URL_A)
        gui.wx.Yield()
        frame._rep_panel.set_flujo.assert_called_once_with(
            self.URL_A, autoplay=False)

    def test_reconexion_con_video_previo_no_reproduce_sola(self):
        frame = self._ventana(autoplay=True)
        frame.configurar_tiktok("manu", self.URL_A)
        gui.wx.Yield()
        frame._rep_panel.reset_mock()
        frame.configurar_tiktok("manu", self.URL_C)
        gui.wx.Yield()
        frame._rep_panel.set_flujo.assert_called_once_with(
            self.URL_C, autoplay=False)


if __name__ == "__main__":
    unittest.main()
