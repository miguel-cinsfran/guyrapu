# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la ventana principal con el riel: medidas, estados y atajos.

Abre ventanas.
"""

import queue
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.player import reproductor
from guyrapu.ui import (
    comando_interaccion, gui, gui_menu, menu_obs, recientes_inicio, riel,
    tema)
from guyrapu.ui.guy import textos, vida
from guyrapu.ui.skin import letra
from guyrapu.ui.skin import riel as piel_riel
from guyrapu.ui.tema import _T
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir


class RielBase(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        parche = mock.patch.object(recientes_inicio, "entradas_recientes",
                                   return_value=[])
        parche.start()
        self.addCleanup(parche.stop)

    def _ventana(self, **worker_extra):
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
            esta_pausado=lambda: False, **worker_extra)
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

    @staticmethod
    def _recorrido(frame):
        frame.txt_url.SetFocus()
        wx.Yield()
        vistos = []
        ids = set()
        actual = wx.Window.FindFocus()
        for _ in range(120):
            if actual is None or actual.GetId() in ids:
                break
            ids.add(actual.GetId())
            vistos.append(actual.GetName())
            if not actual.Navigate(wx.NavigationKeyEvent.IsForward):
                break
            wx.Yield()
            actual = wx.Window.FindFocus()
        return vistos


class TestRielMedidas(RielBase):

    def test_p1_riel_a_la_izquierda_con_guy_estado_y_botones(self):
        frame = self._ventana()
        d = frame.FromDIP
        panel = frame._panel_principal
        riel_obj = frame._riel
        guy_panel, secciones = riel_obj.panel_guy, riel_obj.panel_secciones
        self.assertEqual("PanelGuy", guy_panel.GetName())
        self.assertEqual("PanelSecciones", secciones.GetName())
        self.assertIs(guy_panel.GetParent(), panel)
        self.assertIs(secciones.GetParent(), panel)
        self.assertTrue(getattr(guy_panel, piel_riel.MARCA, False))
        self.assertTrue(getattr(secciones, piel_riel.MARCA, False))
        for estado in (False, True):
            if estado:
                frame._conectado = True
                frame._mostrar_zona(True)
                frame._set_conectado_ui(True)
            else:
                frame._conectado = False
                frame._mostrar_zona(False)
                frame._set_conectado_ui(False)
            frame.SetSize((gui.ANCHO_DEFECTO, gui.ALTO_DEFECTO))
            wx.Yield()
            g = guy_panel.GetRect()
            s = secciones.GetRect()
            self.assertEqual((g.x, g.y, g.width), (0, 0, d(236)))
            self.assertEqual((s.x, s.width), (0, d(236)))
            self.assertEqual(s.y, g.height)
            self.assertEqual(s.y + s.height, panel.GetClientSize().height)
            self.assertGreaterEqual(guy_panel.GetSize().height, d(160))
            self.assertGreaterEqual(secciones.GetSize().height, d(264))

    def test_p1_guy_renglones_y_botones_en_su_medida(self):
        frame = self._ventana()
        d = frame.FromDIP
        riel_obj = frame._riel
        guy_panel, secciones = riel_obj.panel_guy, riel_obj.panel_secciones
        guy = riel_obj.guy
        self.assertEqual(guy_panel.GetBackgroundColour(), _T.rail)
        self.assertEqual(secciones.GetBackgroundColour(), _T.rail)
        self.assertEqual(guy.GetRect(), wx.Rect(0, 0, d(236), guy.GetSize().height))
        self.assertGreaterEqual(guy.GetSize().height, d(160))
        self.assertLessEqual(guy.GetSize().height, d(330))
        estado, voz = riel_obj.estado, riel_obj.voz
        self.assertEqual(estado.GetPosition().x, d(20))
        self.assertEqual(estado.GetPosition().y, guy.GetSize().height + d(12))
        self.assertEqual(voz.GetPosition().x, d(20))
        self.assertEqual(voz.GetPosition().y,
                         estado.GetPosition().y + estado.GetSize().height + d(4))
        self.assertEqual(
            voz.GetPosition().y + voz.GetSize().height + d(16),
            guy_panel.GetSize().height)
        self.assertEqual(estado.GetForegroundColour(), _T.rail_t)
        self.assertEqual(voz.GetForegroundColour(), _T.rail_dim)
        self.assertEqual(estado.GetFont().GetWeight(), wx.FONTWEIGHT_BOLD)
        self.assertAlmostEqual(
            estado.GetFont().GetFractionalPointSize(),
            letra.fuente(20, True).GetFractionalPointSize(), places=1)
        self.assertAlmostEqual(
            voz.GetFont().GetFractionalPointSize(),
            letra.fuente(15).GetFractionalPointSize(), places=1)
        self.assertFalse(estado.AcceptsFocus())
        self.assertFalse(voz.AcceptsFocus())
        esperados = ["Música", "OBS", "Interacción", "Descargas",
                     "Inteligencia artificial", "Preferencias"]
        self.assertEqual([b.GetLabel() for b in riel_obj.botones], esperados)
        self.assertEqual([b.GetName() for b in riel_obj.botones], esperados)
        for boton in riel_obj.botones:
            r = boton.GetRect()
            self.assertIs(boton.GetParent(), secciones)
            self.assertEqual(r.x, d(8))
            self.assertEqual(r.width, d(236) - 2 * d(8))
            self.assertEqual(r.height, d(42))
            self.assertIsInstance(boton, wx.Button)
            self.assertIsNotNone(getattr(boton, "_pintar_skin", None))
        for antes, despues in zip(riel_obj.botones[:4],
                                  riel_obj.botones[1:5]):
            self.assertEqual(despues.GetPosition().y,
                             antes.GetPosition().y + d(42))
        pref = riel_obj.botones[-1]
        self.assertEqual(pref.GetPosition().y + pref.GetSize().height + d(12),
                         secciones.GetClientSize().height)

    def test_p1_si_el_alto_no_alcanza_se_achica_guy_y_no_los_botones(self):
        frame = self._ventana()
        riel_obj = frame._riel
        frame.SetSize((gui.ANCHO_DEFECTO, 800))
        wx.Yield()
        alto_grande = riel_obj.guy.GetSize().height
        frame.SetSize((gui.ANCHO_DEFECTO, 650))
        wx.Yield()
        alto_chico = riel_obj.guy.GetSize().height
        self.assertLess(alto_chico, alto_grande)
        self.assertLessEqual(alto_grande, frame.FromDIP(330))
        self.assertGreaterEqual(alto_chico, frame.FromDIP(160))
        for boton in riel_obj.botones:
            self.assertEqual(boton.GetSize().height, frame.FromDIP(42))

    def test_p7_ventana_nace_de_1016_por_700_y_minimo_igual(self):
        frame = self._ventana()
        self.assertEqual((gui.ANCHO_DEFECTO, gui.ALTO_DEFECTO), (1016, 700))
        self.assertEqual(tuple(frame.GetSize()), (1016, 700))
        self.assertEqual(tuple(frame.GetMinSize()), (640, 480))


class TestRielComandos(RielBase):

    def test_p2_cada_boton_llama_a_la_funcion_del_menu(self):
        frame = self._ventana()
        riel_obj = frame._riel
        botones = dict(zip(
            [b.GetLabel() for b in riel_obj.botones], riel_obj.botones))
        with mock.patch.object(frame._musica, "abrir_ventana") as musica, \
                mock.patch.object(menu_obs, "abrir_obs") as obs, \
                mock.patch.object(comando_interaccion, "abrir") as interaccion, \
                mock.patch.object(frame, "_abrir_descargas") as descargas, \
                mock.patch.object(gui_menu, "_abrir_ia") as ia, \
                mock.patch.object(frame, "_on_preferencias") as preferencias:
            for rotulo in botones:
                self._pulsar(botones[rotulo])
        musica.assert_called_once_with()
        obs.assert_called_once_with(frame)
        interaccion.assert_called_once_with(frame)
        descargas.assert_called_once_with()
        ia.assert_called_once_with(frame)
        preferencias.assert_called_once_with(None)

    def test_p3_el_riel_sigue_el_estado_por_actualizar_sb(self):
        frame = self._ventana()
        r = frame._riel
        self.assertEqual(r.estado.GetLabel(), "Sin conexión")
        self.assertEqual(r.guy.GetName(), "Guy: sin conexión")
        self.assertEqual(r.guy.GetLabel(), "Guy: sin conexión")
        self.assertEqual(r.guy._vida.situacion, vida.SIN_CONEXION)
        self.assertEqual(r.voz.GetLabel(), "Voz: —, velocidad 0")
        frame._conectado = True
        frame.sesion.tipo_video = gui.deteccion.LIVE
        frame._actualizar_sb()
        self.assertEqual(r.estado.GetLabel(), "Leyendo el chat")
        self.assertEqual(r.guy.GetName(), "Guy: leyendo el chat")
        self.assertEqual(r.guy._vida.situacion, vida.LEYENDO)
        frame._worker.esta_pausado = lambda: True
        frame._actualizar_sb()
        self.assertEqual(r.estado.GetLabel(), "Lectura en pausa")
        self.assertEqual(r.guy.GetName(), "Guy: lectura en pausa")
        self.assertEqual(r.guy._vida.situacion, vida.EN_PAUSA)
        frame._worker.esta_pausado = lambda: False
        frame._config["silenciar_lectura"] = True
        frame._actualizar_sb()
        self.assertEqual(r.estado.GetLabel(), "Lectura silenciada")
        self.assertEqual(r.guy.GetName(), "Guy: lectura silenciada")
        self.assertEqual(r.guy._vida.situacion, vida.EN_PAUSA)
        frame._config["silenciar_lectura"] = False
        frame._obs_transmitiendo = True
        frame._actualizar_sb()
        self.assertEqual(r.estado.GetLabel(), "En directo")
        self.assertEqual(r.guy.GetName(), "Guy: en directo")
        self.assertEqual(r.guy._vida.situacion, vida.AL_AIRE)
        frame._obs_transmitiendo = False
        frame._supervisor = object()
        frame._actualizar_sb()
        self.assertEqual(r.estado.GetLabel(), "En directo")
        frame._supervisor = None
        frame._obs_vigilante = SimpleNamespace(
            estado=lambda: SimpleNamespace(
                transmision={"outputActive": True}, grabacion={}, escena=""))
        frame._actualizar_sb()
        self.assertEqual(r.estado.GetLabel(), "En directo")
        frame._obs_vigilante = None
        frame.sesion.tipo_video = gui.deteccion.VOD
        frame._actualizar_sb()
        self.assertEqual(r.estado.GetLabel(), "Vídeo conectado")
        self.assertEqual(r.guy.GetName(), "Guy: vídeo conectado")

    def test_p3_segundo_renglon_se_recorta_y_no_cambia_sin_motivo(self):
        frame = self._ventana()
        r = frame._riel
        frame._voz_nombre = "Una voz con un nombre bastante largo para no entrar"
        frame._actualizar_sb()
        texto = r.voz.GetLabel()
        self.assertTrue(texto.endswith("..."))
        self.assertLessEqual(
            r.voz.GetTextExtent(texto)[0], r.voz.GetSize().width)
        with mock.patch.object(
                r.guy, "poner_estado",
                wraps=r.guy.poner_estado) as poner, \
                mock.patch.object(
                    r.estado, "SetLabel", wraps=r.estado.SetLabel) as rotulo, \
                mock.patch.object(
                    r.voz, "SetLabel", wraps=r.voz.SetLabel) as voz, \
                mock.patch.object(r.panel_guy, "Refresh") as refresco:
            frame._actualizar_sb()
        poner.assert_not_called()
        rotulo.assert_not_called()
        voz.assert_not_called()
        refresco.assert_not_called()

    def test_p4_activar_a_guy_anuncia_y_suena_con_la_familia(self):
        anuncios, sonidos = [], []
        with mock.patch.object(riel, "anunciar", anuncios.append), \
                mock.patch.object(riel._snd, "reproducir", sonidos.append):
            frame = self._ventana()
            guy = frame._riel.guy
            nombre = guy.GetName()
            self._pulsar(guy)
        self.assertEqual(len(anuncios), 1)
        frases = {texto for grupo in textos.TEXTOS.values()
                  for texto in grupo}
        frases |= {texto for grupo in textos.FRASES_DE_SITUACION.values()
                   for texto in grupo}
        self.assertIn(anuncios[0], frases)
        self.assertEqual(["guy_campana"], sonidos)
        self.assertEqual(nombre, guy.GetName())


class TestRielTabYAncho(RielBase):

    def test_p5_guy_tras_conectar_y_transmitir_y_botones_al_final(self):
        frame = self._ventana()
        riel_obj = frame._riel
        nombres = self._recorrido(frame)
        guy = riel_obj.guy.GetName()
        conectar = frame.btn_conectar.GetName()
        directo = frame._boton_directo.boton.GetName()
        self.assertEqual(nombres.index(guy), nombres.index(conectar) + 2)
        self.assertEqual(nombres.index(guy), nombres.index(directo) + 1)
        self.assertEqual(nombres[-6:], [b.GetName() for b in riel_obj.botones])
        frame._conectado = True
        frame.sesion.conexion_propia = True
        frame._mostrar_zona(True)
        frame._set_conectado_ui(True)
        wx.Yield()
        frame._actualizar_boton_directo()
        wx.Yield()
        nombres = self._recorrido(frame)
        guy = riel_obj.guy.GetName()
        self.assertEqual(nombres[nombres.index(guy) - 1],
                         frame._boton_directo.boton.GetName())
        self.assertGreater(nombres.index(guy),
                           nombres.index(frame.btn_conectar.GetName()))
        self.assertEqual(nombres[-6:], [b.GetName() for b in riel_obj.botones])

    def test_p6_se_esconde_bajo_879_y_vuelve_en_880_y_mueve_el_foco(self):
        frame = self._ventana()
        r = frame._riel
        d = frame.FromDIP
        frame.SetSize((879, 700))
        wx.Yield()
        self.assertFalse(r.panel_guy.IsShown())
        self.assertFalse(r.panel_secciones.IsShown())
        self.assertEqual(r.ancho_visible(), 0)
        nombres = self._recorrido(frame)
        self.assertNotIn(r.guy.GetName(), nombres)
        self.assertFalse(any(b.GetName() in nombres for b in r.botones))
        frame.SetSize((880, 700))
        wx.Yield()
        self.assertTrue(r.panel_guy.IsShown())
        self.assertTrue(r.panel_secciones.IsShown())
        self.assertEqual(r.ancho_visible(), d(236))
        r.botones[0].SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), r.botones[0])
        frame.SetSize((879, 700))
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), frame.txt_url)

    def test_p8_claro_oscuro_y_alto_contraste(self):
        frame = self._ventana()
        self.assertEqual(frame._riel.panel_guy.GetBackgroundColour(), _T.rail)
        self.addCleanup(tema.usar_paleta, False)
        tema.usar_paleta(True)
        oscura = self._ventana()
        self.assertEqual(oscura._riel.panel_guy.GetBackgroundColour(),
                         _T.rail)
        self.assertEqual(
            (oscura._riel.panel_guy.GetBackgroundColour().Red(),
             oscura._riel.panel_guy.GetBackgroundColour().Green(),
             oscura._riel.panel_guy.GetBackgroundColour().Blue()),
            (0x0B, 0x24, 0x23))
        tema.usar_paleta(False)
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            alta = self._ventana()
            r = alta._riel
            self.assertFalse(r.panel_guy.UseBackgroundColour())
            self.assertFalse(r.panel_secciones.UseBackgroundColour())
            self.assertIsInstance(r.guy, wx.Button)
            self.assertEqual(r.guy.GetLabel(), "Guy: sin conexión")
            self.assertFalse(any(hasattr(b, "_pintar_skin")
                                 for b in r.botones))


if __name__ == "__main__":
    unittest.main()
