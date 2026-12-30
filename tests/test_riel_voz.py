# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la fila de voz del riel y de lo que hace cada botón.

Abre ventanas.
"""

import queue
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core import anuncio_ajuste, atajos
from guyrapu.player import reproductor
from guyrapu.ui import gui, recientes_inicio, tema
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir

NOMBRES = (
    "Silenciar lectura",
    "Pausar lectura",
    "Bajar volumen de la voz",
    "Subir volumen de la voz",
)


class _Worker:
    def __init__(self):
        self.pausado = False
        self.volumen = 100

    def get_rate(self):
        return 0

    def get_volume(self):
        return self.volumen

    def esta_pausado(self):
        return self.pausado

    def toggle_pausa(self):
        self.pausado = not self.pausado

    def cambiar_volumen(self, delta):
        self.volumen = max(0, min(100, self.volumen + delta))


class FilaVozBase(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        parche = mock.patch.object(
            recientes_inicio, "entradas_recientes", return_value=[])
        parche.start()
        self.addCleanup(parche.stop)

    def _ventana(self, configuracion_extra=None):
        configuracion = {
            "atajos_raw": {}, "filtro_activo": "todos",
            "mostrar_botones_reproductor": True,
            "mostrar_metadatos": True,
            "mostrar_total_superchats": True, "overlay_activo": False,
            "programados_activo": False, "tamanio_fuente_chat": 12,
        }
        if configuracion_extra:
            configuracion.update(configuracion_extra)
        stats = SimpleNamespace(leidos=0, superchats=0, descartados=0)
        worker = _Worker()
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

    @staticmethod
    def _pulsar(boton):
        evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId())
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    @staticmethod
    def _menu(frame, item):
        with mock.patch.object(
                wx, "CallAfter", side_effect=lambda fn, *a: fn(*a)):
            evento = wx.CommandEvent(wx.EVT_MENU.typeId, item.GetId())
            frame.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    @staticmethod
    def _item_de_menu(frame, texto):
        barra = frame.GetMenuBar()
        for indice in range(barra.GetMenuCount()):
            menu = barra.GetMenu(indice)
            for item in menu.GetMenuItems():
                if item.GetItemLabelText() == texto:
                    return item
        raise AssertionError(f"No está el ítem {texto}")

    @staticmethod
    def _tecla(frame, codigo):
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.SetKeyCode(codigo)
        foco = wx.Window.FindFocus()
        destino = foco if foco is not None else frame._riel.contenedor
        destino.GetEventHandler().ProcessEvent(evento)
        wx.Yield()


class TestFilaVozMedidas(FilaVozBase):

    def test_p1_cuatro_botones_bajo_la_voz_en_orden_y_medidas(self):
        frame = self._ventana()
        r = frame._riel
        d = frame.FromDIP
        fila = r.fila_voz
        botones = fila.botones
        self.assertEqual([b.GetName() for b in botones], list(NOMBRES))
        self.assertEqual([b.GetLabel() for b in botones], list(NOMBRES))
        self.assertEqual(
            [b.simbolo for b in botones],
            ["speaker-high", "pause", "minus", "plus"])
        self.assertFalse(any(b.encendido for b in botones))
        panel = fila.panel
        self.assertEqual(panel.GetName(), "PanelVoz")
        self.assertEqual(panel.GetBackgroundColour(), tema._T.rail)
        self.assertEqual(panel.GetPosition().y,
                         r.panel_guy.GetSize().height)
        self.assertEqual(r.voz.GetPosition().y + r.voz.GetSize().height
                         + d(8), r.panel_guy.GetSize().height)
        self.assertEqual(panel.GetSize().height, d(36))
        self.assertEqual(botones[0].GetPosition().x, d(12))
        for boton in botones:
            self.assertEqual(boton.GetSize(), wx.Size(d(36), d(36)))
        for antes, despues in zip(botones, botones[1:]):
            self.assertEqual(despues.GetPosition().x,
                             antes.GetPosition().x
                             + antes.GetSize().width + d(8))
        self.assertEqual(panel.GetPosition().y + panel.GetSize().height
                         + d(12), r.panel_secciones.GetPosition().y)

    def test_p7_globos_con_el_nombre_y_la_tecla_del_menu(self):
        frame = self._ventana()
        botones = frame._riel.fila_voz.botones
        self.assertEqual(
            [b.GetToolTipText() for b in botones],
            ["Silenciar lectura (F4)", "Pausar lectura (F5)",
             "Bajar volumen de la voz (F11)", "Subir volumen de la voz (F12)"])
        frame._atajos = atajos.parsear_atajos({"pausa": "f3"})
        frame._actualizar_sb()
        self.assertEqual(botones[1].GetToolTipText(),
                         "Pausar lectura (F3)")
        self.assertEqual(frame._accel("pausa"), "\tF3")
        frame._config["silenciar_lectura"] = True
        frame._actualizar_sb()
        self.assertEqual(botones[0].GetToolTipText(),
                         "Activar lectura (F4)")


class TestFilaVozEstado(FilaVozBase):

    def test_p3_nombres_simbolos_y_encendido_siguen_el_estado(self):
        frame = self._ventana()
        r = frame._riel
        botones = r.fila_voz.botones
        frame._config["silenciar_lectura"] = True
        frame._worker.pausado = True
        frame._actualizar_sb()
        self.assertEqual(botones[0].GetName(), "Activar lectura")
        self.assertEqual(botones[0].simbolo, "speaker-slash")
        self.assertTrue(botones[0].encendido)
        self.assertEqual(botones[1].GetName(), "Reanudar lectura")
        self.assertEqual(botones[1].simbolo, "play")
        self.assertTrue(botones[1].encendido)
        self.assertFalse(botones[2].encendido)
        self.assertFalse(botones[3].encendido)
        frame._config["silenciar_lectura"] = False
        frame._worker.pausado = False
        frame._actualizar_sb()
        self.assertEqual(botones[0].GetName(), "Silenciar lectura")
        self.assertEqual(botones[0].simbolo, "speaker-high")
        self.assertFalse(botones[0].encendido)
        self.assertEqual(botones[1].GetName(), "Pausar lectura")
        self.assertEqual(botones[1].simbolo, "pause")
        self.assertFalse(botones[1].encendido)

    def test_p8_alto_contraste_dos_renglones_rotulos_y_nombres(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            frame = self._ventana()
            botones = frame._riel.fila_voz.botones
            self.assertEqual(
                [b.GetLabel() for b in botones],
                ["Silenciar", "Pausar", "−", "+"])
            self.assertEqual([b.GetName() for b in botones], list(NOMBRES))
            self.assertEqual(
                [b.GetToolTipText() for b in botones],
                ["Silenciar lectura (F4)", "Pausar lectura (F5)",
                 "Bajar volumen de la voz (F11)",
                 "Subir volumen de la voz (F12)"])
            for boton in botones:
                self.assertFalse(hasattr(boton, "_pintar_skin"))
            posiciones = [(b.GetPosition().x, b.GetPosition().y)
                          for b in botones]
            self.assertEqual(posiciones[0][1], posiciones[1][1])
            self.assertEqual(posiciones[2][1], posiciones[3][1])
            self.assertLess(posiciones[0][1], posiciones[2][1])
            for izquierda, derecha in ((0, 1), (2, 3)):
                self.assertLess(
                    botones[izquierda].GetPosition().x,
                    botones[derecha].GetPosition().x)
            frame._config["silenciar_lectura"] = True
            frame._actualizar_sb()
            self.assertEqual(botones[0].GetLabel(), "Silenciar")
            self.assertEqual(botones[0].GetName(), "Activar lectura")
            self.assertEqual(botones[0].GetToolTipText(),
                             "Activar lectura (F4)")


class TestFilaVozComandos(FilaVozBase):

    def test_p2_silenciar_boton_y_menu_mismo_estado_y_aviso(self):
        frame = self._ventana()
        boton = frame._riel.fila_voz.botones[0]
        boton.SetFocus()
        wx.Yield()
        with mock.patch.object(gui, "anunciar") as anunciar, \
                mock.patch.object(gui, "guardar_opcion") as guardar:
            self._pulsar(boton)
            self.assertIs(wx.Window.FindFocus(), boton)
            self.assertTrue(frame._config["silenciar_lectura"])
            self.assertTrue(frame.mi_sil_lectura.IsChecked())
            anunciar.assert_called_once_with("Lectura silenciada")
            guardar.assert_called_once_with(
                gui.RUTA_CONFIG, "sesion", "silenciar_lectura", "true")
            self.assertEqual(boton.GetName(), "Activar lectura")
            self.assertEqual(boton.simbolo, "speaker-slash")
            self.assertTrue(boton.encendido)
            self._menu(frame, frame.mi_sil_lectura)
            self.assertFalse(frame._config["silenciar_lectura"])
            self.assertFalse(frame.mi_sil_lectura.IsChecked())
            self.assertEqual(anunciar.call_count, 2)
            self.assertEqual(anunciar.call_args.args[0], "Lectura activada")
            self.assertIs(wx.Window.FindFocus(), boton)
        frame._actualizar_sb()
        self.assertEqual(boton.GetName(), "Silenciar lectura")
        self.assertEqual(boton.simbolo, "speaker-high")
        self.assertFalse(boton.encendido)

    def test_p2_pausar_boton_y_tecla_mismo_estado_aviso_y_sonido(self):
        frame = self._ventana()
        boton = frame._riel.fila_voz.botones[1]
        boton.SetFocus()
        wx.Yield()
        with mock.patch.object(gui, "anunciar") as anunciar, \
                mock.patch.object(gui._snd, "reproducir") as sonar:
            self._pulsar(boton)
            self.assertIs(wx.Window.FindFocus(), boton)
            self.assertTrue(frame._worker.esta_pausado())
            self.assertEqual(frame.mi_pausa.GetItemLabelText(),
                             "Reanudar lectura")
            self.assertEqual(anunciar.call_args.args[0], "Pausado")
            self.assertEqual(sonar.call_args.args[0], "pausa")
            self.assertEqual(boton.GetName(), "Reanudar lectura")
            self.assertEqual(boton.simbolo, "play")
            self.assertTrue(boton.encendido)
            self._menu(frame, frame.mi_pausa)
            self.assertFalse(frame._worker.esta_pausado())
            self.assertEqual(frame.mi_pausa.GetItemLabelText(),
                             "Pausar lectura")
            self.assertEqual(anunciar.call_args.args[0], "Reanudado")
            self.assertEqual(sonar.call_args.args[0], "reanudar")
            self.assertIs(wx.Window.FindFocus(), boton)
        frame._actualizar_sb()
        self.assertEqual(boton.GetName(), "Pausar lectura")
        self.assertEqual(boton.simbolo, "pause")
        self.assertFalse(boton.encendido)

    def test_p2_volumen_bajar_y_subir_boton_y_menu_mismo_aviso(self):
        frame = self._ventana()
        botones = frame._riel.fila_voz.botones
        bajar = self._item_de_menu(frame, "Bajar volumen de la voz")
        subir = self._item_de_menu(frame, "Subir volumen de la voz")
        with mock.patch.object(gui, "anunciar") as anunciar, \
                mock.patch.object(gui, "guardar_opcion"), \
                mock.patch.object(
                    anuncio_ajuste, "COMPARTIDO",
                    anuncio_ajuste.AnuncioAjuste()):
            self._pulsar(botones[2])
            self.assertEqual(frame._worker.volumen, 95)
            aviso_boton = anunciar.call_args.args[0]
            frame._worker.volumen = 100
            anuncio_ajuste.COMPARTIDO = anuncio_ajuste.AnuncioAjuste()
            self._menu(frame, bajar)
            self.assertEqual(frame._worker.volumen, 95)
            self.assertEqual(anunciar.call_args.args[0], aviso_boton)
            anuncio_ajuste.COMPARTIDO = anuncio_ajuste.AnuncioAjuste()
            self._pulsar(botones[3])
            self.assertEqual(frame._worker.volumen, 100)
            aviso_subir = anunciar.call_args.args[0]
            frame._worker.volumen = 95
            anuncio_ajuste.COMPARTIDO = anuncio_ajuste.AnuncioAjuste()
            self._menu(frame, subir)
            self.assertEqual(frame._worker.volumen, 100)
            self.assertEqual(anunciar.call_args.args[0], aviso_subir)

    def test_p10_pausar_sin_conexion_funciona_y_no_deshabilita(self):
        frame = self._ventana()
        self.assertFalse(frame._conectado)
        botones = frame._riel.fila_voz.botones
        self.assertTrue(all(b.IsEnabled() for b in botones))
        with mock.patch.object(gui, "anunciar"), \
                mock.patch.object(gui._snd, "reproducir"):
            self._pulsar(botones[1])
        self.assertTrue(frame._worker.esta_pausado())
        self.assertTrue(all(b.IsEnabled() for b in botones))

    def test_p4_y_p5_en_la_tira_solo_se_alcanzan_las_dos_visibles(self):
        frame = self._ventana()
        d = frame.FromDIP
        r = frame._riel
        botones = r.fila_voz.botones
        frame.SetSize((879, 700))
        wx.Yield()
        self.assertEqual(r.fila_voz.panel.GetSize().width, d(56))
        self.assertEqual(botones[0].GetPosition().x, d(10))
        self.assertEqual(botones[0].GetPosition().y, d(12))
        self.assertEqual(botones[1].GetPosition().x, d(10))
        self.assertEqual(botones[1].GetPosition().y,
                         botones[0].GetPosition().y
                         + botones[0].GetSize().height + d(8))
        botones[0].SetFocus()
        wx.Yield()
        self._tecla(frame, wx.WXK_RIGHT)
        self.assertIs(wx.Window.FindFocus(), botones[1])
        self._tecla(frame, wx.WXK_RIGHT)
        self.assertIs(wx.Window.FindFocus(), botones[1])
        self._tecla(frame, wx.WXK_DOWN)
        self.assertIs(wx.Window.FindFocus(), r.botones[0])
        self._tecla(frame, wx.WXK_UP)
        self.assertIs(wx.Window.FindFocus(), botones[0])
        for boton in botones[2:]:
            self.assertFalse(boton.IsShown())
            self.assertFalse(boton.AcceptsFocusFromKeyboard())


if __name__ == "__main__":
    unittest.main()
