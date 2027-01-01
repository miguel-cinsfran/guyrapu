# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la ventana principal con el riel: medidas, estados y atajos.

Abre ventanas.
"""

import queue
import tempfile
import threading
import time
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.downloads import descargas
from guyrapu.player import reproductor
from guyrapu.ui import (
    comando_interaccion, gui, menu_ia, menu_obs, recientes_inicio, riel,
    tema)
from guyrapu.ui.guy import textos, vida
from guyrapu.ui.skin import iconos_riel, iconos_vivos, letra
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

    def _ventana(self, configuracion_extra=None, **worker_extra):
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

    def _tecla(self, frame, codigo, mods=wx.MOD_NONE):
        evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
        evento.SetKeyCode(codigo)
        if mods & wx.MOD_CONTROL:
            evento.SetControlDown(True)
        if mods & wx.MOD_ALT:
            evento.SetAltDown(True)
        if mods & wx.MOD_SHIFT:
            evento.SetShiftDown(True)
        foco = wx.Window.FindFocus()
        destino = foco if foco is not None else frame._riel.contenedor
        destino.GetEventHandler().ProcessEvent(evento)
        wx.Yield()

    @staticmethod
    def _nombres_riel(r):
        return {r.guy.GetName(),
                *(b.GetName() for b in r.fila_voz.botones),
                *(b.GetName() for b in r.botones)}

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
        contenedor = riel_obj.contenedor
        self.assertEqual("PanelGuy", guy_panel.GetName())
        self.assertEqual("PanelSecciones", secciones.GetName())
        self.assertIs(guy_panel.GetParent(), contenedor)
        self.assertIs(secciones.GetParent(), contenedor)
        self.assertIs(contenedor.GetParent(), panel)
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
            fila = riel_obj.fila_voz.panel.GetRect()
            s = secciones.GetRect()
            self.assertEqual((g.x, g.y, g.width), (0, 0, d(236)))
            self.assertEqual((fila.x, fila.y, fila.width),
                             (0, g.height, d(236)))
            self.assertEqual((s.x, s.width), (0, d(236)))
            self.assertEqual(s.y, fila.y + fila.height + d(12))
            self.assertEqual(s.y + s.height,
                             contenedor.GetClientSize().height)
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
            voz.GetPosition().y + voz.GetSize().height + d(8),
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
        esperados = ["Buscar", "Música", "OBS", "Interacción", "Descargas",
                     "Inteligencia artificial", "Preferencias", "Menú"]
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
        pref = riel_obj.botones[-2]
        menu = riel_obj.botones[-1]
        self.assertEqual(menu.GetName(), "Menú")
        self.assertEqual(menu._icono_riel, "list")
        self.assertEqual(menu.GetPosition().y,
                         pref.GetPosition().y + pref.GetSize().height)
        self.assertEqual(menu.GetPosition().y + menu.GetSize().height + d(12),
                         secciones.GetClientSize().height)

    def test_p1_si_el_alto_no_alcanza_se_achica_guy_y_no_los_botones(self):
        from guyrapu.ui import riel_secciones
        frame = self._ventana()
        r = frame._riel
        frame.SetSize((gui.ANCHO_DEFECTO, 900))
        wx.Yield()
        alto_grande = r.guy.GetSize().height
        for boton in r.botones:
            self.assertEqual(boton.GetSize().height, frame.FromDIP(42))
        frame.SetSize((gui.ANCHO_DEFECTO, 650))
        wx.Yield()
        alto_chico = r.guy.GetSize().height
        self.assertLess(alto_chico, alto_grande)
        self.assertLessEqual(alto_grande, frame.FromDIP(330))
        self.assertGreaterEqual(alto_chico, frame.FromDIP(160))
        for boton in r.botones:
            self.assertEqual(boton.GetSize().height, frame.FromDIP(36))
            self.assertLessEqual(
                boton.GetPosition().y + boton.GetSize().height,
                r.panel_secciones.GetClientSize().height)
        frame.SetSize((640, 480))
        wx.Yield()
        self.assertGreaterEqual(r.guy.GetSize().height, frame.FromDIP(160))
        for boton in r.botones:
            self.assertGreaterEqual(boton.GetSize().height, frame.FromDIP(36))
            if boton.IsShown():
                self.assertLessEqual(
                    boton.GetPosition().y + boton.GetSize().height,
                    r.panel_secciones.GetClientSize().height)
        self.assertEqual(riel_secciones.alto_que_toca(800, 8, 72), 42)
        self.assertEqual(riel_secciones.alto_que_toca(400, 8, 72), 36)

    def test_p7_ventana_nace_de_1016_por_700_y_minimo_igual(self):
        frame = self._ventana()
        self.assertEqual((gui.ANCHO_DEFECTO, gui.ALTO_DEFECTO), (1016, 700))
        self.assertEqual(tuple(frame.GetSize()), (1016, 700))
        self.assertEqual(tuple(frame.GetMinSize()), (640, 480))

    def test_p3_el_contenedor_es_barra_de_herramientas_secciones(self):
        frame = self._ventana()
        contenedor = frame._riel.contenedor
        self.assertFalse(contenedor.AcceptsFocus())
        accesible = contenedor.GetAccessible()
        self.assertIsNotNone(accesible)
        self.assertEqual(accesible.GetName(wx.ACC_SELF),
                         (wx.ACC_OK, "Secciones"))
        self.assertEqual(accesible.GetRole(wx.ACC_SELF),
                         (wx.ACC_OK, wx.ROLE_SYSTEM_TOOLBAR))


class TestRielComandos(RielBase):

    def test_p2_cada_boton_llama_a_la_funcion_del_menu(self):
        frame = self._ventana()
        riel_obj = frame._riel
        botones = dict(zip(
            [b.GetLabel() for b in riel_obj.botones], riel_obj.botones))
        from guyrapu.ui import (
            barra_escondida, buscar_ventana, menu_de_columna)
        with mock.patch.object(frame._musica, "abrir_ventana") as musica, \
                mock.patch.object(menu_obs, "abrir_obs") as obs, \
                mock.patch.object(comando_interaccion, "abrir") as interaccion, \
                mock.patch.object(frame, "_abrir_descargas") as descargas, \
                mock.patch.object(menu_ia, "abrir_ia") as ia, \
                mock.patch.object(frame, "_on_preferencias") as preferencias, \
                mock.patch.object(menu_de_columna, "abrir") as abrir_menu, \
                mock.patch.object(buscar_ventana, "abrir") as buscar:
            for rotulo in botones:
                self._pulsar(botones[rotulo])
        buscar.assert_called_once_with(frame)
        musica.assert_called_once_with()
        obs.assert_called_once_with(frame)
        interaccion.assert_called_once_with(frame)
        descargas.assert_called_once_with()
        ia.assert_called_once_with(frame)
        preferencias.assert_called_once_with(None)
        abrir_menu.assert_called_once_with(
            frame, barra_escondida.para(frame).manija, botones["Menú"])

    def test_p3_el_riel_sigue_el_estado_por_actualizar_sb(self):
        frame = self._ventana()
        r = frame._riel
        self.assertEqual(r.estado.GetLabel(), "Desconectado")
        self.assertEqual(r.guy.GetName(), "Guy: desconectado")
        self.assertEqual(r.guy.GetLabel(), "Guy: desconectado")
        self.assertEqual(r.guy._vida.situacion, vida.SIN_CONEXION)
        self.assertEqual(r.voz.GetLabel(), "Sin voz elegida")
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
        from tests.test_nombre_msaa import _accesible
        self.assertEqual(_accesible(r.voz.GetHandle()).accName(0), texto)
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

    def test_p6_sin_voz_elegida_en_columna_barra_y_nombre_accesible(self):
        from tests.test_nombre_msaa import _accesible
        frame = self._ventana()
        r = frame._riel
        self.assertEqual(r.voz.GetLabel(), "Sin voz elegida")
        self.assertEqual(frame.sb.GetStatusText(1), "Sin voz elegida")
        self.assertEqual(
            _accesible(r.voz.GetHandle()).accName(0), r.voz.GetLabel())
        frame._voz_nombre = "Ana"
        frame._actualizar_sb()
        self.assertEqual(r.voz.GetLabel(), "Voz: Ana, velocidad 0")
        self.assertEqual(frame.sb.GetStatusText(1),
                         "Voz: Ana, velocidad 0, volumen 100 %")
        self.assertEqual(
            _accesible(r.voz.GetHandle()).accName(0), r.voz.GetLabel())

    def test_p4_activar_a_guy_anuncia_y_suena_con_la_familia(self):
        anuncios, sonidos = [], []
        with mock.patch.object(riel, "anunciar",
                              lambda texto, **_: anuncios.append(texto)), \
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

    def test_p1_la_columna_es_una_sola_parada_y_la_ultima_de_la_ventana(self):
        from guyrapu.ui import riel_foco
        frame = self._ventana()
        r = frame._riel
        self.assertIsInstance(r.guy, riel_foco.Enfocable)
        for boton in r.botones:
            self.assertIsInstance(boton, riel_foco.Enfocable)
        de_riel = self._nombres_riel(r)
        nombres = self._recorrido(frame)
        self.assertEqual([n for n in nombres if n in de_riel],
                         [r.guy.GetName()])
        self.assertEqual(nombres[-1], r.guy.GetName())
        r.botones[1].SetFocus()
        wx.Yield()
        self.assertIs(r.foco.vigente(), r.botones[1])
        nombres = self._recorrido(frame)
        self.assertEqual([n for n in nombres if n in de_riel],
                         [r.botones[1].GetName()])
        self.assertEqual(nombres[-1], r.botones[1].GetName())
        frame._conectado = True
        frame.sesion.conexion_propia = True
        frame._mostrar_zona(True)
        frame._set_conectado_ui(True)
        wx.Yield()
        frame._actualizar_boton_directo()
        wx.Yield()
        nombres = self._recorrido(frame)
        self.assertEqual([n for n in nombres if n in de_riel],
                         [r.botones[1].GetName()])
        self.assertEqual(nombres[-1], r.botones[1].GetName())

    def test_p2_flechas_inicio_y_fin_en_la_columna(self):
        frame = self._ventana()
        r = frame._riel
        guy, botones = r.guy, r.botones
        fila = r.fila_voz.botones
        self.assertEqual(botones[-1].GetName(), "Menú")
        guy.SetFocus()
        wx.Yield()
        self._tecla(frame, wx.WXK_DOWN)
        self.assertIs(wx.Window.FindFocus(), fila[0])
        self._tecla(frame, wx.WXK_DOWN)
        self.assertIs(wx.Window.FindFocus(), botones[0])
        self._tecla(frame, wx.WXK_RIGHT)
        self.assertIs(wx.Window.FindFocus(), botones[1])
        self._tecla(frame, wx.WXK_UP)
        self.assertIs(wx.Window.FindFocus(), botones[0])
        self._tecla(frame, wx.WXK_LEFT)
        self.assertIs(wx.Window.FindFocus(), fila[0])
        self._tecla(frame, wx.WXK_UP)
        self.assertIs(wx.Window.FindFocus(), guy)
        self._tecla(frame, wx.WXK_UP)
        self.assertIs(wx.Window.FindFocus(), guy)
        self._tecla(frame, wx.WXK_HOME)
        self.assertIs(wx.Window.FindFocus(), guy)
        self._tecla(frame, wx.WXK_END)
        self.assertIs(wx.Window.FindFocus(), botones[-1])
        self._tecla(frame, wx.WXK_DOWN)
        self.assertIs(wx.Window.FindFocus(), botones[-1])
        self._tecla(frame, wx.WXK_HOME)
        self.assertIs(wx.Window.FindFocus(), guy)
        botones[0].SetFocus()
        wx.Yield()
        self._tecla(frame, wx.WXK_DOWN, wx.MOD_CONTROL)
        self.assertIs(wx.Window.FindFocus(), botones[0])
        self._tecla(frame, wx.WXK_DOWN, wx.MOD_ALT)
        self.assertIs(wx.Window.FindFocus(), botones[0])
        self._tecla(frame, wx.WXK_DOWN, wx.MOD_SHIFT)
        self.assertIs(wx.Window.FindFocus(), botones[0])

    def test_p2_evt_char_hook_recibe_las_flechas_con_foco_real(self):
        frame = self._ventana()
        r = frame._riel
        r.guy.SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), r.guy)
        self._tecla(frame, wx.WXK_DOWN)
        self.assertIs(wx.Window.FindFocus(), r.fila_voz.botones[0])

    def test_p4_recorrido_de_la_columna_con_la_fila_de_voz_en_medio(self):
        frame = self._ventana()
        r = frame._riel
        fila = r.fila_voz.botones
        r.guy.SetFocus()
        wx.Yield()
        self._tecla(frame, wx.WXK_DOWN)
        self.assertIs(wx.Window.FindFocus(), fila[0])
        self.assertEqual(fila[0].GetName(), "Silenciar lectura")
        self._tecla(frame, wx.WXK_DOWN)
        self.assertIs(wx.Window.FindFocus(), r.botones[0])
        self._tecla(frame, wx.WXK_UP)
        self.assertIs(wx.Window.FindFocus(), fila[0])
        for boton in fila[1:]:
            self._tecla(frame, wx.WXK_RIGHT)
            self.assertIs(wx.Window.FindFocus(), boton)
        self._tecla(frame, wx.WXK_RIGHT)
        self.assertIs(wx.Window.FindFocus(), fila[-1])
        self._tecla(frame, wx.WXK_LEFT)
        self.assertIs(wx.Window.FindFocus(), fila[-2])
        self._tecla(frame, wx.WXK_UP)
        self.assertIs(wx.Window.FindFocus(), r.guy)
        self._tecla(frame, wx.WXK_DOWN)
        self.assertIs(wx.Window.FindFocus(), fila[0])
        self._tecla(frame, wx.WXK_DOWN)
        self.assertIs(wx.Window.FindFocus(), r.botones[0])
        self._tecla(frame, wx.WXK_UP)
        self.assertIs(wx.Window.FindFocus(), fila[0])
        self._tecla(frame, wx.WXK_END)
        self.assertIs(wx.Window.FindFocus(), r.botones[-1])
        self._tecla(frame, wx.WXK_HOME)
        self.assertIs(wx.Window.FindFocus(), r.guy)

    def test_p2_enter_y_espacio_siguen_abriendo_como_hoy(self):
        frame = self._ventana()
        r = frame._riel
        boton = r.botones[1]
        with mock.patch.object(frame._musica, "abrir_ventana") as abrir:
            self._pulsar(boton)
        abrir.assert_called_once_with()

    def test_p5_tira_angosta_bajo_880_y_vuelve_en_880(self):
        frame = self._ventana()
        r = frame._riel
        d = frame.FromDIP
        frame.SetSize((879, 700))
        wx.Yield()
        self.assertTrue(r.contenedor.IsShown())
        self.assertFalse(r.panel_guy.IsShown())
        self.assertTrue(r.panel_secciones.IsShown())
        self.assertFalse(r.guy.IsShown())
        self.assertFalse(r.estado.IsShown())
        self.assertFalse(r.voz.IsShown())
        self.assertTrue(r.fila_voz.panel.IsShown())
        self.assertEqual(r.fila_voz.panel.GetPosition().y, 0)
        self.assertEqual(r.fila_voz.panel.GetSize().width, d(56))
        self.assertEqual(r.fila_voz.panel.GetSize().height, d(92))
        self.assertEqual(r.fila_voz.panel.GetPosition().y
                         + r.fila_voz.panel.GetSize().height + d(12),
                         r.panel_secciones.GetPosition().y)
        self.assertTrue(r.fila_voz.botones[0].IsShown())
        self.assertTrue(r.fila_voz.botones[1].IsShown())
        self.assertFalse(r.fila_voz.botones[2].IsShown())
        self.assertFalse(r.fila_voz.botones[3].IsShown())
        self.assertEqual(r.ancho_visible(), d(56))
        self.assertEqual(r.panel_secciones.GetSize().width, d(56))
        self.assertEqual(r.contenedor.GetSize().width, d(56))
        for boton in r.botones:
            self.assertTrue(boton.IsShown())
            self.assertTrue(getattr(boton, "_riel_estrecho", False))
            self.assertEqual(boton.GetToolTipText(), boton.GetName())
            self.assertEqual(boton.GetName(), boton.GetLabel())
        de_riel = self._nombres_riel(r)
        nombres = self._recorrido(frame)
        self.assertEqual([n for n in nombres if n in de_riel],
                         [r.fila_voz.botones[0].GetName()])
        self.assertNotIn(r.guy.GetName(), nombres)
        frame.SetSize((880, 700))
        wx.Yield()
        self.assertTrue(r.panel_guy.IsShown())
        self.assertTrue(r.panel_secciones.IsShown())
        self.assertTrue(r.guy.IsShown())
        self.assertTrue(r.estado.IsShown())
        self.assertTrue(r.voz.IsShown())
        for boton in r.fila_voz.botones:
            self.assertTrue(boton.IsShown())
        self.assertEqual(r.ancho_visible(), d(236))
        self.assertEqual(r.panel_secciones.GetSize().width, d(236))
        for boton in r.botones:
            self.assertFalse(getattr(boton, "_riel_estrecho", False))
            self.assertEqual(boton.GetToolTipText(), "")
        r.guy.SetFocus()
        wx.Yield()
        frame.SetSize((879, 700))
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), r.fila_voz.botones[0])
        r.botones[2].SetFocus()
        wx.Yield()
        frame.SetSize((880, 700))
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), r.botones[2])
        frame.SetSize((879, 700))
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), r.botones[2])

    def test_p5_la_tira_dibuja_solo_el_icono_centrado_de_22(self):
        frame = self._ventana()
        r = frame._riel
        frame.SetSize((860, 700))
        wx.Yield()
        boton = r.botones[0]
        dc, gc = mock.Mock(), mock.Mock()
        piel_riel._dibujar_contenido(boton, dc, gc, wx.Size(40, 42))
        lado = boton.FromDIP(22)
        gc.DrawBitmap.assert_called_once()
        self.assertEqual(gc.DrawBitmap.call_args.args[1:],
                         ((40 - lado) // 2, (42 - lado) // 2, lado, lado))
        dc.DrawLabel.assert_not_called()

    def test_p6_alto_contraste_tira_con_palabras_y_ancho_de_la_mas_larga(self):
        with mock.patch.object(tema, "ALTO_CONTRASTE", True):
            frame = self._ventana()
            r = frame._riel
            frame.SetSize((860, 700))
            wx.Yield()
            self.assertEqual(
                [b.GetLabel() for b in r.botones],
                ["Buscar", "Música", "OBS", "Interacción", "Descargas",
                 "Inteligencia artificial", "Preferencias", "Menú"])
            self.assertGreater(r.ancho_visible(), frame.FromDIP(56))
            for boton in r.botones:
                self.assertFalse(hasattr(boton, "_pintar_skin"))
                if boton.GetName() == "Menú":
                    self.assertFalse(boton.IsShown())
                    continue
                self.assertTrue(boton.IsShown())
                self.assertGreaterEqual(
                    boton.GetSize().width,
                    boton.GetTextExtent(boton.GetLabel())[0])
            for boton in r.fila_voz.botones[:2]:
                self.assertFalse(hasattr(boton, "_pintar_skin"))
                self.assertTrue(boton.IsShown())
                self.assertGreaterEqual(
                    boton.GetSize().width,
                    boton.GetTextExtent(boton.GetLabel())[0])
            self.assertGreaterEqual(
                r.panel_secciones.GetSize().width, r.ancho_visible())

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
            self.assertEqual(r.guy.GetLabel(), "Guy: desconectado")
            self.assertFalse(any(hasattr(b, "_pintar_skin")
                                 for b in r.botones))


class TestRielGuy(RielBase):

    def _aplicar(self, frame, **cambios):
        from guyrapu.ui import guy_en_la_app
        frame._config.update(cambios)
        frame._riel.aplicar_opciones(
            guy_en_la_app.opciones_desde_config(frame._config))

    def test_p2_sin_guy_sale_del_dibujo_del_tab_y_vuelve(self):
        frame = self._ventana()
        r = frame._riel
        guy = r.guy
        self._aplicar(frame, guy_mostrar=False)
        wx.Yield()
        self.assertFalse(guy.IsEnabled())
        self.assertTrue(r.panel_guy.IsShown())
        self.assertTrue(r.estado.IsShown())
        self.assertTrue(r.voz.IsShown())
        self.assertNotIn(guy.GetName(), self._recorrido(frame))
        from guyrapu.ui.guy import boton as modulo_boton
        mapa = guy._dibujar_mapa(236, 212)
        pose = guy._pose_actual()
        par, desde, t = guy._cielo.ver(modulo_boton.time.monotonic())
        esperada = guy._dibujo.mapa_escena(
            236, 212, pose, par, desde, t, guy._color, guy._otro)
        self.assertEqual(mapa.ConvertToImage().GetData(),
                         esperada.ConvertToImage().GetData())
        self._aplicar(frame, guy_mostrar=True)
        wx.Yield()
        self.assertTrue(guy.IsEnabled())
        r.botones[0].SetFocus()
        wx.Yield()
        self._tecla(frame, wx.WXK_HOME)
        self.assertIs(wx.Window.FindFocus(), guy)
        self.assertEqual(r.foco.vigente(), guy)
        mapa = guy._dibujar_mapa(236, 212)
        self.assertNotEqual(mapa.ConvertToImage().GetData(),
                            esperada.ConvertToImage().GetData())
        self.assertTrue(guy._reloj_ocio.IsRunning())

    def test_p2_si_tenia_el_foco_pasa_al_cuadro_del_enlace(self):
        frame = self._ventana()
        r = frame._riel
        r.guy.SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), r.guy)
        self._aplicar(frame, guy_mostrar=False)
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), frame.txt_url)

    def test_p7_con_guy_oculto_la_columna_empieza_en_la_fila_de_voz(self):
        frame = self._ventana()
        r = frame._riel
        fila = r.fila_voz.botones
        self._aplicar(frame, guy_mostrar=False)
        wx.Yield()
        self.assertFalse(r.guy.AcceptsFocusFromKeyboard())
        self.assertEqual(r.foco.vigente(), fila[0])
        de_riel = self._nombres_riel(r)
        nombres = self._recorrido(frame)
        self.assertEqual([n for n in nombres if n in de_riel],
                         [fila[0].GetName()])
        fila[0].SetFocus()
        wx.Yield()
        self._tecla(frame, wx.WXK_HOME)
        self.assertIs(wx.Window.FindFocus(), fila[0])
        self._tecla(frame, wx.WXK_UP)
        self.assertIs(wx.Window.FindFocus(), fila[0])
        self._tecla(frame, wx.WXK_DOWN)
        self.assertIs(wx.Window.FindFocus(), r.botones[0])

    def test_p2_sin_guy_no_suena_no_se_mueve_ni_anuncia(self):
        anuncios, sonidos = [], []
        with mock.patch.object(riel, "anunciar",
                              lambda texto, **_: anuncios.append(texto)), \
                mock.patch.object(riel._snd, "reproducir", sonidos.append):
            frame = self._ventana()
        r = frame._riel
        guy = r.guy
        self._aplicar(frame, guy_mostrar=False)
        wx.Yield()
        anuncios.clear()
        self._pulsar(guy)
        guy._al_ocio(None)
        self.assertIsNone(guy.reaccionar("regalo", 1000.0))
        self.assertEqual([], anuncios)
        # Otra Guyrapu abierta ocupa los atajos globales y eso suena aparte.
        self.assertEqual(
            [], [s for s in sonidos if s.startswith("guy_")])
        self.assertIsNone(guy._gesto)
        self.assertFalse(guy._reloj_ocio.IsRunning())
        self.assertFalse(guy._reloj_animacion.IsRunning())

    def test_p8_al_abrir_aplica_la_configuracion_de_guy(self):
        frame = self._ventana(configuracion_extra={
            "guy_mostrar": False,
            "guy_movimientos": "al_tocar",
            "guy_sonidos": "ninguno",
            "guy_anunciar": True,
            "guy_ambiente": True,
            "guy_volumen_ambiente": 30,
        })
        r = frame._riel
        op = r._guy_app.opciones
        self.assertIs(op.mostrar, False)
        self.assertEqual(op.movimiento, "al_tocar")
        self.assertIs(op.sonidos_solos, False)
        self.assertIs(op.sonidos_al_tocar, False)
        self.assertIs(op.anunciar, True)
        self.assertIs(op.ambiente, True)
        self.assertEqual(op.volumen_ambiente, 0.3)
        self.assertFalse(r.guy.IsEnabled())
        self.assertEqual(r.guy._movimiento, "al_tocar")
        self.assertEqual(r.guy._vida.movimiento, "al_tocar")
        self.assertFalse(r.guy._reloj_ocio.IsRunning())

    def test_p5_el_gesto_espontaneo_anuncia_su_texto(self):
        from guyrapu.ui.guy import boton as modulo_boton
        frame = self._ventana()
        guy = frame._riel.guy
        anuncios = []
        self._aplicar(frame, guy_anunciar=True)
        with mock.patch.object(
                modulo_boton, "_animaciones_activas", return_value=True), \
                mock.patch.object(guy, "_en_pantalla", return_value=True), \
                mock.patch.object(guy, "_puede_anunciar_solo",
                                  return_value=True), \
                mock.patch.object(guy, "_anunciar", anuncios.append), \
                mock.patch.object(guy._vida, "esperar",
                                  return_value=("ladear", 12.0)), \
                mock.patch.object(modulo_boton, "time") as reloj:
            reloj.monotonic.return_value = 1000.0
            reloj.perf_counter.return_value = 1000.0
            guy._proxima_espera = 1000.0
            guy._proximo_parpadeo = 2000.0
            guy._fin_parpadeo = None
            guy._al_ocio(None)
        self.assertEqual(1, len(anuncios))
        self.assertIn(anuncios[0], textos.TEXTOS["ladear"])


class TestRielIconosVivos(RielBase):

    def setUp(self):
        super().setUp()
        self.reloj = [1000.0]
        for objeto, nombre, valor in (
                (iconos_vivos, "_animaciones_activas", lambda: True),
                (tema, "ALTO_CONTRASTE", False)):
            parche = mock.patch.object(objeto, nombre, valor)
            parche.start()
            self.addCleanup(parche.stop)

    def _vivo(self):
        frame = self._ventana()
        vivos = frame._riel._vivos
        vivos._reloj = lambda: self.reloj[0]
        return frame, frame._riel, vivos

    @staticmethod
    def _corriendo(vivos):
        return bool(vivos._timer is not None and vivos._timer.IsRunning())

    @staticmethod
    def _musica(sonando=True, pausada=False, terminada=False):
        return SimpleNamespace(
            actual=object() if sonando else None,
            pausado=pausada, terminado=terminada)

    @staticmethod
    def _esperar(condicion, plazo=2.0):
        fin = time.monotonic() + plazo
        while time.monotonic() < fin:
            wx.Yield()
            if condicion():
                return
            time.sleep(0.01)
        raise AssertionError("la condición no se cumplió en el plazo")

    def test_p1_gesto_de_320_y_el_siguiente_foco_corta_el_anterior(self):
        frame, r, vivos = self._vivo()
        b0, b1 = r.botones[1], r.botones[2]
        b0.SetFocus()
        wx.Yield()
        self.assertTrue(self._corriendo(vivos))
        self.reloj[0] += 0.160
        vivos._al_cuadro()
        self.assertEqual((0.0, -3.0, 0.0, 1.0), b0._pose_icono)
        b1.SetFocus()
        wx.Yield()
        vivos._al_cuadro()
        self.assertEqual(iconos_vivos.REPOSO, b0._pose_icono)
        self.reloj[0] += 0.160
        vivos._al_cuadro()
        self.assertNotEqual(iconos_vivos.REPOSO, b1._pose_icono)
        self.reloj[0] += 0.160
        vivos._al_cuadro()
        self.assertEqual(iconos_vivos.REPOSO, b1._pose_icono)
        self.assertFalse(self._corriendo(vivos))

    def test_p1_entrar_con_el_mouse_hace_el_gesto(self):
        frame, r, vivos = self._vivo()
        boton = r.botones[1]
        evento = wx.MouseEvent(wx.wxEVT_ENTER_WINDOW)
        evento.SetEventObject(boton)
        boton.GetEventHandler().ProcessEvent(evento)
        wx.Yield()
        self.assertTrue(self._corriendo(vivos))
        self.reloj[0] += 0.160
        vivos._al_cuadro()
        self.assertEqual((0.0, -3.0, 0.0, 1.0), boton._pose_icono)

    def test_p2_musica_corre_mientras_suena_y_al_pausar_se_detiene(self):
        frame, r, vivos = self._vivo()
        estado = {"actual": object(), "pausado": False, "terminado": False}
        with mock.patch.object(frame._musica, "estado",
                               side_effect=lambda: SimpleNamespace(**estado)):
            frame._actualizar_sb()
            self.assertTrue(self._corriendo(vivos))
            self.assertIn(r.botones[1], vivos._sostenidos)
            self.reloj[0] += 0.600
            vivos._al_cuadro()
            self.assertEqual((0.0, -2.0, 0.0, 1.0),
                             r.botones[1]._pose_icono)
            estado["pausado"] = True
            frame._actualizar_sb()
            self.reloj[0] += 0.160
            vivos._al_cuadro()
            self.assertEqual(iconos_vivos.REPOSO, r.botones[1]._pose_icono)
            self.assertFalse(self._corriendo(vivos))

    def test_p2_obs_se_mueve_al_transmitir_o_grabar_y_para_al_terminar(self):
        frame, r, vivos = self._vivo()
        estado = {"outputs": (False, False)}
        def leer():
            transmision, grabacion = estado["outputs"]
            return SimpleNamespace(
                transmision={"outputActive": transmision},
                grabacion={"outputActive": grabacion})
        frame._obs_vigilante = SimpleNamespace(estado=leer)
        for outputs, espera in (((True, False), True),
                                ((False, True), True),
                                ((False, False), False)):
            with self.subTest(outputs=outputs):
                estado["outputs"] = outputs
                frame._actualizar_sb()
                self.assertEqual(espera, r.botones[2] in vivos._sostenidos)
                if espera:
                    self.assertTrue(self._corriendo(vivos))
                    self.reloj[0] += 0.100
                    vivos._al_cuadro()
        frame._actualizar_sb()
        self.reloj[0] += 0.160
        vivos._al_cuadro()
        self.assertEqual(iconos_vivos.REPOSO, r.botones[2]._pose_icono)
        self.assertFalse(self._corriendo(vivos))

    def test_p2_descargas_se_mueve_solo_mientras_descarga(self):
        frame, r, vivos = self._vivo()
        item = SimpleNamespace(estado="descargando")
        manejador = SimpleNamespace(lista=lambda: [item])
        with mock.patch.object(descargas, "_gestor_unico", manejador):
            frame._actualizar_sb()
            self.assertIn(r.botones[4], vivos._sostenidos)
            self.reloj[0] += 0.500
            vivos._al_cuadro()
            self.assertEqual((0.0, 3.0, 0.0, 1.0),
                             r.botones[4]._pose_icono)
            item.estado = "completado"
            frame._actualizar_sb()
            self.reloj[0] += 0.160
            vivos._al_cuadro()
            self.assertEqual(iconos_vivos.REPOSO, r.botones[4]._pose_icono)
            self.assertFalse(self._corriendo(vivos))

    def test_p3_sin_nada_en_movimiento_no_hay_reloj(self):
        frame, r, vivos = self._vivo()
        self.assertFalse(self._corriendo(vivos))
        frame._actualizar_sb()
        self.assertFalse(self._corriendo(vivos))
        vivos.gesto(r.botones[0])
        self.assertTrue(self._corriendo(vivos))
        self.reloj[0] += 0.320
        vivos._al_cuadro()
        self.assertFalse(self._corriendo(vivos))

    def test_p4_animaciones_apagadas_o_alto_contraste_no_se_mueve(self):
        for parche in (
                mock.patch.object(iconos_vivos, "_animaciones_activas",
                                  return_value=False),
                mock.patch.object(tema, "ALTO_CONTRASTE", True)):
            with parche:
                frame, r, vivos = self._vivo()
                with mock.patch.object(
                        frame._musica, "estado",
                        return_value=self._musica()):
                    frame._actualizar_sb()
                vivos.gesto(r.botones[0])
                self.assertFalse(self._corriendo(vivos))
                self.assertFalse(vivos._sostenidos)

    def test_p5_minimizada_u_oculta_detiene_y_al_volver_sigue(self):
        frame, r, vivos = self._vivo()
        with mock.patch.object(frame._musica, "estado",
                               return_value=self._musica()):
            frame._actualizar_sb()
            self.assertTrue(self._corriendo(vivos))
            frame.Iconize(True)
            wx.Yield()
            self._esperar(lambda: not self._corriendo(vivos))
            frame.Iconize(False)
            frame.Show()
            wx.Yield()
            self._esperar(lambda: self._corriendo(vivos))
            frame.Hide()
            wx.Yield()
            self._esperar(lambda: not self._corriendo(vivos))
            frame.Show()
            wx.Yield()
            self._esperar(lambda: self._corriendo(vivos))

    def test_p6_nombres_no_cambian_y_no_anuncia_ni_suena(self):
        frame, r, vivos = self._vivo()
        nombres = [(b.GetName(), b.GetLabel()) for b in r.botones]
        with mock.patch.object(frame._musica, "estado",
                               return_value=self._musica()), \
                mock.patch.object(riel, "anunciar") as anunciar, \
                mock.patch.object(riel._snd, "reproducir") as sonar:
            frame._actualizar_sb()
            self.reloj[0] += 0.600
            vivos._al_cuadro()
            vivos.gesto(r.botones[0])
            self.reloj[0] += 0.160
            vivos._al_cuadro()
        self.assertEqual(nombres,
                         [(b.GetName(), b.GetLabel()) for b in r.botones])
        anunciar.assert_not_called()
        sonar.assert_not_called()

    def test_p4_cada_cuadro_redibuja_solo_el_icono_con_4_px_de_margen(self):
        frame, r, vivos = self._vivo()
        botones = r.botones
        refrescos = [mock.patch.object(b, "RefreshRect") for b in botones]
        iniciados = [parche.start() for parche in refrescos]
        try:
            vivos.gesto(botones[1])
            self.reloj[0] += 0.040
            vivos._al_cuadro()
            self.assertEqual(1, iniciados[1].call_count)
            for indice, otro in enumerate(iniciados):
                if indice != 1:
                    otro.assert_not_called()
            margen = botones[1].FromDIP(iconos_vivos.MARGEN_PX)
            rect = piel_riel.rect_icono(botones[1])
            esperado = wx.Rect(rect.x - margen, rect.y - margen,
                               rect.width + 2 * margen,
                               rect.height + 2 * margen)
            self.assertEqual(esperado, iniciados[1].call_args.args[0])
        finally:
            for parche in refrescos:
                parche.stop()

    def test_p4_el_cuadro_del_icono_se_pinta_rapido_y_lo_demas_completo(self):
        frame, r, vivos = self._vivo()
        boton = r.botones[0]
        tamano = boton.GetClientSize()
        rect = piel_riel.rect_icono(boton, tamano)
        margen = boton.FromDIP(iconos_vivos.MARGEN_PX)
        zona = wx.Rect(rect.x - margen, rect.y - margen,
                       rect.width + 2 * margen, rect.height + 2 * margen)
        for caja, rapido in ((zona, True),
                             (wx.Rect(0, 0, tamano.x, tamano.y), False)):
            with self.subTest(rapido=rapido):
                region = mock.Mock()
                region.IsEmpty.return_value = False
                region.GetBox.return_value = caja
                evento = mock.Mock()
                with mock.patch.object(boton, "GetUpdateRegion",
                                       return_value=region), \
                        mock.patch.object(piel_riel, "_pintar_rapido") as pintar:
                    piel_riel._al_pintar_riel(boton, evento)
                if rapido:
                    pintar.assert_called_once_with(boton, caja, tamano)
                    evento.Skip.assert_not_called()
                else:
                    pintar.assert_not_called()
                    evento.Skip.assert_called_once_with()

    def test_p1_el_cuadro_rapido_deja_el_icono_igual_que_el_completo(self):
        frame, r, vivos = self._vivo()

        def leer(boton, zona):
            mapa = wx.Bitmap(zona.width, zona.height, 24)
            memoria = wx.MemoryDC(mapa)
            memoria.Blit(0, 0, zona.width, zona.height,
                         wx.ClientDC(boton), zona.x, zona.y)
            memoria.SelectObject(wx.NullBitmap)
            return bytes(mapa.ConvertToImage().GetData())

        for boton in r.botones:
            zona = piel_riel.rect_icono(boton)
            zona.Inflate(boton.FromDIP(iconos_vivos.MARGEN_PX))
            for ms in (0, 160):
                with self.subTest(boton=boton.GetName(), ms=ms):
                    boton._pose_icono = iconos_vivos.pose(
                        boton._icono_riel, iconos_vivos.GESTO, ms)
                    boton.Refresh()
                    boton.Update()
                    completo = leer(boton, zona)
                    with mock.patch.object(
                            piel_riel, "_pintar_rapido",
                            wraps=piel_riel._pintar_rapido) as rapido:
                        boton.RefreshRect(zona, False)
                        boton.Update()
                    rapido.assert_called_once()
                    distinto = max(abs(a - b) for a, b in zip(
                        completo, leer(boton, zona)))
                    self.assertLessEqual(distinto, 2)

    def test_p2_destruir_un_control_de_la_columna_no_corta_el_movimiento(self):
        frame, r, vivos = self._vivo()
        sobrante = wx.Window(r.panel_secciones)
        sobrante.Destroy()
        wx.Yield()
        vivos.gesto(r.botones[0])
        self.assertTrue(self._corriendo(vivos))

    def test_p5_el_icono_se_dibuja_desde_un_mapa_al_doble(self):
        frame, r, vivos = self._vivo()
        boton = r.botones[1]
        lado = boton.FromDIP(22)
        mapa = iconos_riel.icono_doble("music-notes", _T.rail_dim, lado)
        self.assertEqual((lado * 2, lado * 2),
                         (mapa.GetWidth(), mapa.GetHeight()))
        boton._pose_icono = (0.0, -3.0, 0.0, 1.0)
        dc, gc = mock.Mock(), mock.Mock()
        with mock.patch.object(iconos_riel, "icono_doble",
                               wraps=iconos_riel.icono_doble) as doble:
            piel_riel._dibujar_contenido(boton, dc, gc, wx.Size(236, 42))
            doble.assert_called_once_with("music-notes", _T.rail_dim, lado)
        gc.DrawBitmap.assert_called_once()
        bitmap, _x, _y, ancho, alto = gc.DrawBitmap.call_args.args
        self.assertEqual(lado * 2, bitmap.GetWidth())
        self.assertEqual((lado, lado), (ancho, alto))


if __name__ == "__main__":
    unittest.main()
