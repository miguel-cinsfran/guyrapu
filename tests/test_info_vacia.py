# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Textos vacíos de la pestaña Información y su entrada por la ventana.

Abre ventanas: se corre en la PC donde no está el dueño.
"""

import queue
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.capture import metadatos
from guyrapu.player import reproductor
from guyrapu.ui import gui, gui_sesion, recientes_inicio
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir

VACIO_SIN_VIDEO = (
    "No hay información. Aquí aparecen el canal, las vistas y la "
    "descripción del vídeo. Conecta un vídeo o un directo para verlos.")
VACIO_CON_VIDEO = "No hay información de este vídeo."


class TestTextosDeInformacion(unittest.TestCase):

    def test_p2_los_dos_textos_vacios(self):
        self.assertEqual(metadatos.formatear({}, conectado=False),
                         VACIO_SIN_VIDEO)
        self.assertEqual(metadatos.formatear(None, conectado=False),
                         VACIO_SIN_VIDEO)
        self.assertEqual(metadatos.formatear({}, conectado=True),
                         VACIO_CON_VIDEO)
        self.assertEqual(metadatos.formatear(None, conectado=True),
                         VACIO_CON_VIDEO)

    def test_p2_con_datos_lo_de_hoy(self):
        meta = {
            "titulo": "Un título", "canal": "El Canal", "vistas": 30044,
            "descripcion": "Hola\nmundo",
        }
        texto = metadatos.formatear(meta, conectado=True)
        self.assertEqual(texto, (
            "Un título\nCanal: El Canal\nVistas: 30.044\n\n"
            "Descripción:\nHola\nmundo"))


class TestInformacionEnLaVentana(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        parche = mock.patch.object(
            recientes_inicio, "entradas_recientes", return_value=[])
        parche.start()
        self.addCleanup(parche.stop)

    def _ventana(self):
        configuracion = {
            "atajos_raw": {}, "filtro_activo": "todos",
            "mostrar_botones_reproductor": True,
            "mostrar_metadatos": True,
            "mostrar_total_superchats": True, "overlay_activo": False,
            "programados_activo": False, "tamanio_fuente_chat": 12,
        }
        stats = SimpleNamespace(leidos=0, superchats=0, descartados=0)
        worker = SimpleNamespace(
            get_rate=lambda: 0, get_volume=lambda: 100,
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
        return frame

    def test_p2_nace_con_el_texto_sin_video(self):
        frame = self._ventana()
        self.assertEqual(frame.txt_info.GetValue(), VACIO_SIN_VIDEO)
        self.assertEqual(frame.txt_info.GetInsertionPoint(), 0)

    def test_p2_set_metadatos_conectado_sin_datos_y_con_datos(self):
        frame = self._ventana()
        frame._conectado = True
        frame.set_metadatos({})
        self.assertEqual(frame.txt_info.GetValue(), VACIO_CON_VIDEO)
        self.assertEqual(frame.txt_info.GetInsertionPoint(), 0)
        frame.set_metadatos({
            "titulo": "Un título", "canal": "El Canal", "vistas": 30044})
        texto = frame.txt_info.GetValue()
        self.assertIn("Un título", texto)
        self.assertIn("Canal: El Canal", texto)
        self.assertIn("Vistas: 30.044", texto)
        self.assertEqual(frame.txt_info.GetInsertionPoint(), 0)

    def test_p2_limpiar_la_sesion_vuelve_al_texto_sin_video(self):
        frame = self._ventana()
        frame._conectado = True
        frame.set_metadatos({"titulo": "Un título"})
        self.assertIn("Un título", frame.txt_info.GetValue())
        frame._reiniciar_datos_sesion()
        self.assertEqual(frame.txt_info.GetValue(), VACIO_SIN_VIDEO)
        self.assertEqual(frame.txt_info.GetInsertionPoint(), 0)

    def test_p2_al_conectar_sin_datos_cambia_el_texto_vacio(self):
        frame = self._ventana()
        with mock.patch.object(gui_sesion, "anunciar"), \
                mock.patch.object(gui_sesion._snd, "reproducir"), \
                mock.patch.object(gui.wx, "CallAfter"):
            gui_sesion.set_conectado(frame, True)
        self.assertTrue(frame._conectado)
        self.assertEqual(frame.txt_info.GetValue(), VACIO_CON_VIDEO)


if __name__ == "__main__":
    unittest.main()
