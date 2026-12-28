# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Ventana principal conectada a 1016x700 y a 860x700: chat y vídeo visibles.

Abren ventanas. Con el rediseño (interruptor a la fila del volumen, «Mensaje:» a
la izquierda del campo y proporción que cede el vídeo con mínimo 110),
la lista muestra al menos 6 filas y el vídeo conserva al menos 100 px.
"""

import queue
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.player import reproductor
from guyrapu.ui import gui, gui_cierre, gui_construccion, tema
from guyrapu.voice import sound_player
from tests.ventanas_prueba import app_de_prueba, destruir


class TestVentanaConectadaFabrica(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def _ventana(self):
        configuracion = {
            "atajos_raw": {}, "filtro_activo": "todos",
            "mostrar_botones_reproductor": True,
            "mostrar_metadatos": True,
            "mostrar_total_superchats": True, "overlay_activo": False,
            "programados_activo": False, "tamanio_fuente_chat": 12,
        }
        stats = SimpleNamespace(leidos=0, superchats=0, descartados=0)
        worker = SimpleNamespace(get_rate=lambda: 0, get_volume=lambda: 100)
        with mock.patch.object(gui.diagnostico, "crear_hilo"), \
                mock.patch.object(reproductor, "disponible",
                                  return_value=True):
            frame = gui.VentanaPrincipal(None, configuracion, queue.Queue(),
                                    stats, worker,
                                    __import__("threading").Event())
        self.addCleanup(destruir, frame)
        return frame

    def _medir(self, frame, ancho=None):
        frame._mostrar_zona(True)
        frame.SetSize((ancho or gui.ANCHO_DEFECTO, gui.ALTO_DEFECTO))
        gui.wx.Yield()
        frame.Layout()
        gui.wx.Yield()
        for i in range(50):
            frame.lb_chat.Append(f"Autor {i}: mensaje de prueba {i}")
        gui.wx.Yield()
        datos = {
            "marco": tuple(frame.GetSize()),
            "cliente": tuple(frame.GetClientSize()),
            "cuaderno": tuple(frame.nb.GetSize()),
            "lista": tuple(frame.lb_chat.GetSize()),
            "filas": frame.lb_chat.GetCountPerPage(),
            "video": tuple(frame._rep_panel._video.GetSize()),
            "min_rep": tuple(frame._rep_panel.GetSizer().GetMinSize()),
        }
        return datos

    def test_lista_muestra_al_menos_seis_filas(self):
        for ancho in (gui.ANCHO_DEFECTO, 860):
            with self.subTest(ancho=ancho):
                frame = self._ventana()
                datos = self._medir(frame, ancho)
                self.assertGreaterEqual(
                    datos["filas"], 6,
                    f"filas={datos['filas']} marco={datos['marco']} "
                    f"cuaderno={datos['cuaderno']} lista={datos['lista']}")

    def test_video_conserva_al_menos_100_de_alto(self):
        for ancho in (gui.ANCHO_DEFECTO, 860):
            with self.subTest(ancho=ancho):
                frame = self._ventana()
                datos = self._medir(frame, ancho)
                self.assertGreaterEqual(
                    datos["video"][1], 100,
                    f"video={datos['video']} min_rep={datos['min_rep']} "
                    f"marco={datos['marco']} cuaderno={datos['cuaderno']}")

    def test_un_mensaje_que_llega_se_cuenta_en_los_datos_de_guy(self):
        frame = self._ventana()
        frame._conectado = True
        frame.agregar_mensaje_chat("Ana", "hola", "12:00")
        datos = frame._riel.guy._datos()
        self.assertEqual(1, datos["mensajes"])
        self.assertEqual(1, datos["personas"])

    def test_la_barra_pone_al_dia_a_guy(self):
        frame = self._ventana()
        with mock.patch.object(
                frame._riel._guy_app, "poner_al_dia") as al_dia:
            frame._actualizar_sb()
        al_dia.assert_called_once_with()

    def test_al_cerrar_la_ventana_guy_deja_de_escuchar_y_calla_el_ambiente(self):
        frame = self._ventana()
        ambiente = mock.Mock()
        frame._riel._guy_app._ambiente = ambiente
        gui_cierre.actualizar_vigilante_obs_cierre(frame)
        ambiente.cerrar.assert_called_once_with()
        self.assertIsNone(sound_player._oyente)

    def _conectada(self):
        frame = self._ventana()
        frame.ShowWithoutActivating()
        frame._conectado = True
        frame._mostrar_zona(True)
        frame._set_conectado_ui(True)
        gui.wx.Yield()
        return frame

    def test_set_titulo_stream_cambia_el_titulo_que_se_ve(self):
        frame = self._conectada()
        self.assertEqual(frame._titulo_enlace.GetLabel(),
                         "Directo conectado")
        frame.set_titulo_stream("Charla en directo")
        gui.wx.Yield()
        self.assertEqual(frame._titulo_enlace.GetLabel(),
                         "Charla en directo")
        self.assertEqual(frame._titulo_enlace.GetName(),
                         "Charla en directo")
        frame.set_titulo_stream("")
        gui.wx.Yield()
        self.assertEqual(frame._titulo_enlace.GetLabel(),
                         "Directo conectado")

    def test_titulo_largo_se_corta_y_se_reacomoda_al_redimensionar(self):
        frame = self._ventana()
        # La ventana es visible pero no activa: el lector no interrumpe.
        frame.ShowWithoutActivating()
        frame.SetMaxSize((2000, 1000))
        frame.SetSize((860, 700))
        frame._conectado = True
        frame._mostrar_zona(True)
        frame._set_conectado_ui(True)
        gui.wx.Yield()
        titulo = ("Título de directo " * 8).strip()
        frame.set_titulo_stream(titulo)
        gui.wx.Yield()
        angosto = frame._titulo_enlace.GetLabel()
        self.assertTrue(angosto.endswith("..."))
        self.assertLess(len(angosto), len(titulo))
        self.assertEqual(frame._titulo_enlace.GetName(), titulo)
        self.assertNotIn("\n", angosto)
        frame.SetSize((1366, 700))
        gui.wx.Yield()
        ancho = frame._titulo_enlace.GetLabel()
        self.assertTrue(ancho.endswith("..."))
        self.assertGreater(len(ancho), len(angosto))


class TestAltoFilaLista(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()

    def test_devuelve_el_alto_de_fila_de_windows(self):
        dialogo = wx.Dialog(None, title="Prueba", name="DialogoAltoFila")
        self.addCleanup(destruir, dialogo)
        lista = wx.ListBox(dialogo, choices=["uno", "dos"], name="Lista")
        tema.poner_fuente_de_lista(lista, 12)
        alto_texto = lista.GetCharHeight()
        with mock.patch.object(
                lista, "GetCharHeight",
                side_effect=AssertionError("usó la vuelta de emergencia")):
            alto = gui_construccion._alto_fila_lista(lista)
        self.assertGreater(alto, alto_texto)


if __name__ == "__main__":
    unittest.main()
