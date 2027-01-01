# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""La ventana principal muestra «Conectando» mientras espera la respuesta.

Abre ventanas. Cubre el momento de pulsar Conectar y cada camino que termina
la espera: conectado, cancelado, enlace no válido y fallo del servicio.
"""

import queue
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.capture import deteccion
from guyrapu.core.idioma import _
from guyrapu.player import reproductor
from guyrapu.ui import gui, gui_sesion
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir


class TestConectando(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        parche = mock.patch(
            "guyrapu.ui.recientes_inicio.entradas_recientes",
            return_value=[])
        parche.start()
        self.addCleanup(parche.stop)

    def _ventana(self):
        configuracion = {
            "atajos_raw": {}, "filtro_activo": "todos",
            "mostrar_botones_reproductor": False,
            "mostrar_metadatos": True,
            "mostrar_total_superchats": True, "overlay_activo": False,
            "programados_activo": False,
        }
        stats = SimpleNamespace(leidos=0, superchats=0, descartados=0)
        worker = SimpleNamespace(get_rate=lambda: 0, get_volume=lambda: 100,
                                 esta_pausado=lambda: False)
        with redirigir_rutas(self.temporal.name), \
                mock.patch.object(gui.diagnostico, "crear_hilo"), \
                mock.patch.object(reproductor, "disponible",
                                  return_value=True):
            frame = gui.VentanaPrincipal(
                None, configuracion, queue.Queue(), stats, worker,
                threading.Event())
        self.addCleanup(destruir, frame)
        frame.ShowWithoutActivating()
        wx.Yield()
        frame.on_conectar_cb = mock.Mock()
        frame.on_desconectar_cb = mock.Mock()
        return frame

    def _empezar(self, frame):
        frame.txt_url.SetValue("https://www.youtube.com/watch?v=abcdefghijk")
        with mock.patch.object(gui_sesion, "anunciar") as anunciar, \
                mock.patch.object(gui_sesion._snd, "reproducir") as sonar:
            gui_sesion.on_conectar(frame, None)
        self.assertEqual(
            [llamada.args[0] for llamada in anunciar.call_args_list],
            ["Conectando"])
        sonar.assert_called_once_with("conectando")
        self.assertTrue(frame._conectando)
        self.assertEqual(frame.lbl_tipo.GetLabel(),
                         "Conectando. Puede tardar unos segundos.")
        self.assertEqual(frame._riel.estado.GetLabel(), "Conectando")
        self.assertEqual(frame.sb.GetStatusText(0), "Conectando")
        frame.on_conectar_cb.assert_called_once_with(
            "https://www.youtube.com/watch?v=abcdefghijk")

    def _vuelta_inicial(self, frame):
        self.assertFalse(frame._conectando)
        self.assertEqual(frame.lbl_tipo.GetLabel(), _(gui.MENSAJE_INICIAL))
        self.assertEqual(frame._riel.estado.GetLabel(), "Desconectado")
        self.assertEqual(frame.sb.GetStatusText(0), "Desconectado")

    def test_al_pulsar_conectar_avisa_en_la_linea_la_columna_y_la_barra(self):
        frame = self._ventana()
        self._empezar(frame)

    def test_al_conectarse_termina_la_espera(self):
        frame = self._ventana()
        self._empezar(frame)
        with mock.patch.object(frame._com_panel, "set_video"), \
                mock.patch.object(frame._rep_panel, "set_video"):
            frame.set_tipo_video(deteccion.LIVE, "abcdefghijk")
        with mock.patch.object(gui_sesion, "anunciar"), \
                mock.patch.object(gui_sesion._snd, "reproducir"), \
                mock.patch.object(gui.wx, "CallAfter"), \
                mock.patch.object(gui_sesion.wx, "CallAfter"):
            frame.set_conectado(True)
        wx.Yield()
        self.assertFalse(frame._conectando)
        self.assertEqual(frame.lbl_tipo.GetLabel(),
                         "Directo: leyendo el chat.")
        self.assertEqual(frame._riel.estado.GetLabel(), "Leyendo el chat")
        self.assertEqual(frame.sb.GetStatusText(0), "Conectado")

    def test_al_cancelar_vuelve_todo_a_lo_de_antes(self):
        frame = self._ventana()
        self._empezar(frame)
        with mock.patch.object(gui_sesion, "anunciar"), \
                mock.patch.object(gui_sesion._snd, "reproducir"), \
                mock.patch.object(gui.wx, "CallAfter"), \
                mock.patch.object(gui_sesion.wx, "CallAfter"):
            gui_sesion.on_conectar(frame, None)
        wx.Yield()
        frame.on_desconectar_cb.assert_called_once_with()
        self._vuelta_inicial(frame)

    def test_con_enlace_no_valido_vuelve_todo_a_lo_de_antes(self):
        frame = self._ventana()
        self._empezar(frame)
        with mock.patch.object(gui_sesion, "anunciar"), \
                mock.patch.object(gui_sesion._snd, "reproducir"), \
                mock.patch.object(gui_sesion.confirmar, "avisar"):
            frame.url_invalida()
        wx.Yield()
        self._vuelta_inicial(frame)

    def test_con_fallo_del_servicio_vuelve_todo_a_lo_de_antes(self):
        frame = self._ventana()
        self._empezar(frame)
        with mock.patch.object(gui_sesion, "anunciar"), \
                mock.patch.object(gui_sesion._snd, "reproducir"), \
                mock.patch.object(gui.wx, "CallAfter"), \
                mock.patch.object(gui_sesion.wx, "CallAfter"):
            frame.set_conectado(False)
        wx.Yield()
        self._vuelta_inicial(frame)


if __name__ == "__main__":
    unittest.main()
