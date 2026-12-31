# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de Música y del Panel de OBS como ventanas independientes.

Abren ventanas reales.
"""

import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import wx

from guyrapu.core import config
from guyrapu.core.idioma import _
from guyrapu.music import anuncios
from guyrapu.obs import guardian_diseno, ultimo_diseno
from guyrapu.ui import (gui_cierre, gui_grabaciones, gui_musica,
                        gui_vigilancia_obs, musica_ventana,
                        musica_ventana_igualando, obs_ventana)
from tests import test_guardian_diseno as base_guardian
from tests.test_gui_transmision import GestorFalso as GestorPanelFalso
from tests.test_guardian_diseno import GestorFalso, _elemento
from tests.rutas_temporales import redirigir_rutas
from tests.ventanas_prueba import app_de_prueba, destruir


def _activar(ventana, activa):
    evento = wx.ActivateEvent(wx.wxEVT_ACTIVATE, bool(activa))
    ventana.GetEventHandler().ProcessEvent(evento)
    wx.Yield()


def _apagar_activa(ventana):
    from guyrapu.ui import ventana_independiente
    with mock.patch.object(
            ventana_independiente, "es_la_activa", return_value=False):
        _activar(ventana, False)


def _esperar(condicion, plazo=5.0):
    inicio = time.monotonic()
    while time.monotonic() - inicio < plazo:
        wx.Yield()
        if condicion():
            return True
        time.sleep(0.01)
    wx.Yield()
    return bool(condicion())


def _ventana_de(clave):
    try:
        from guyrapu.ui import ventana_independiente
        return ventana_independiente.ventana_de(clave)
    except Exception:
        return None


def _cerrar_abiertas():
    try:
        from guyrapu.ui import ventana_independiente
        ventana_independiente.cerrar_todas()
    except Exception:
        pass


class BaseVentanas(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.frame = wx.Frame(None, title="Principal")
        self.frame._config = {
            "obs_microfono": "Mic/Aux", "grabar_al_transmitir": False,
            "musica_carpeta": "", "musica_volumen": 50,
            "musica_decir": "titulo", "musica_decir_pausa": True,
        }
        self.frame._alive = True
        self.frame._obs_transmitiendo = False
        self.frame.Show()
        wx.Yield()
        self.addCleanup(destruir, self.frame)
        self.anuncios = []
        for modulo in (obs_ventana, gui_musica, musica_ventana,
                       musica_ventana_igualando):
            parche = mock.patch.object(
                modulo, "anunciar",
                side_effect=lambda texto, urgente=True, _m=modulo:
                self.anuncios.append(texto))
            parche.start()
            self.addCleanup(parche.stop)
        self.addCleanup(_cerrar_abiertas)

    def _abrir_panel(self, pestana=obs_ventana.PESTANA_ESCENA,
                     gestor=None, preparar=False):
        gestor = gestor or GestorPanelFalso()
        with mock.patch.object(obs_ventana.VentanaObs, "_en_hilo"), \
                mock.patch.object(
                    obs_ventana.VentanaObs, "ShowModal",
                    side_effect=AssertionError("el panel no debe ser modal")), \
                mock.patch.object(
                    gui_grabaciones.grabaciones, "existentes",
                    return_value=[]):
            obs_ventana.abrir_obs(
                self.frame, self.frame, gestor=gestor, pestana=pestana,
                preparar=preparar)
        return _ventana_de("obs")

    def _cerrar_control(self, control):
        _cerrar_abiertas()
        control.cerrar()

    def _control_musica(self):
        control = gui_musica.ControlMusica(self.frame)
        self.addCleanup(self._cerrar_control, control)
        return control

    def _abrir_musica(self):
        control = self._control_musica()
        with mock.patch.object(
                musica_ventana.VentanaMusica, "ShowModal",
                side_effect=AssertionError("la música no debe ser modal")):
            control.abrir_ventana()
        return _ventana_de("musica"), control


class TestVentanasIndependientes(BaseVentanas):

    def test_con_el_panel_abierto_la_principal_sigue_habilitada(self):
        self.frame.Show()
        panel = self._abrir_panel()
        self.assertIsNotNone(panel)
        self.assertTrue(panel.IsShown())
        self.assertTrue(self.frame.IsEnabled())

    def test_destruir_un_hijo_no_da_la_ventana_por_cerrada(self):
        from guyrapu.ui import ventana_independiente
        clave = "prueba_hijo"
        self.addCleanup(ventana_independiente.olvidar, clave)
        boton = wx.Button(self.frame, label="Foco de vuelta")
        boton.SetPosition((0, 0))
        self.frame.Layout()
        boton.SetFocus()
        wx.Yield()
        dialogo = wx.Dialog(None, title="Prueba hija")
        self.addCleanup(destruir, dialogo)
        ventana_independiente.mostrar(clave, dialogo, principal=self.frame)
        hijo = wx.Panel(dialogo)
        hijo.Destroy()
        wx.SafeYield()
        self.assertIs(ventana_independiente.ventana_de(clave), dialogo)
        creadas = []

        def crear():
            creadas.append(1)
            return wx.Dialog(None, title="Otra")

        abierta = ventana_independiente.abrir(
            clave, crear, principal=self.frame)
        self.assertIs(abierta, dialogo)
        self.assertEqual(creadas, [])
        ventana_independiente.cerrar(dialogo)
        wx.Yield()
        self.assertIsNone(ventana_independiente.ventana_de(clave))
        self.assertTrue(_esperar(lambda: wx.Window.FindFocus() is boton))
        self.assertIs(wx.Window.FindFocus(), boton)

    def test_un_anuncio_diferido_se_calla_si_la_ventana_se_cerro(self):
        from guyrapu.ui import ventana_independiente
        dichos = []
        dialogo = wx.Dialog(None, title="Prueba")
        self.addCleanup(destruir, dialogo)
        ventana_independiente.mostrar(
            "prueba_anuncio", dialogo, al_limpiar=lambda: None)
        ventana_independiente.anunciar_diferido(
            dialogo, "abierta", dichos.append)
        wx.Yield()
        ventana_independiente.anunciar_diferido(
            dialogo, "cerrada", dichos.append)
        ventana_independiente.cerrar(dialogo)
        wx.Yield()
        self.assertEqual(dichos, ["abierta"])

    def test_con_musica_abierta_la_principal_sigue_habilitada(self):
        self.frame.Show()
        ventana, _control = self._abrir_musica()
        self.assertIsNotNone(ventana)
        self.assertTrue(ventana.IsShown())
        self.assertTrue(self.frame.IsEnabled())

    def test_las_dos_tienen_titulo_icono_y_se_minimizan(self):
        panel = self._abrir_panel()
        ventana, _control = self._abrir_musica()
        self.assertIsNone(panel.GetParent())
        self.assertIsNone(ventana.GetParent())
        self.assertEqual(panel.GetTitle(), _("Panel de OBS"))
        self.assertEqual(ventana.GetTitle(), _("Música"))
        self.assertGreater(panel.GetIcons().GetIconCount(), 0)
        self.assertGreater(ventana.GetIcons().GetIconCount(), 0)
        panel.Iconize(True)
        ventana.Iconize(True)
        wx.Yield()
        self.assertTrue(panel.IsIconized())
        self.assertTrue(ventana.IsIconized())

    def test_pedir_dos_veces_el_panel_trae_el_mismo_y_cambia_pestana(self):
        panel = self._abrir_panel(obs_ventana.PESTANA_GENERAL)
        panel.Iconize(True)
        wx.Yield()
        self.anuncios.clear()
        self._abrir_panel(obs_ventana.PESTANA_AUDIO)
        self.assertIs(_ventana_de("obs"), panel)
        self.assertFalse(panel.IsIconized())
        self.assertEqual(panel.nb.GetSelection(), obs_ventana.PESTANA_AUDIO)
        self.assertIn(_("El Panel de OBS ya está abierto"), self.anuncios)

    def test_pedir_dos_veces_musica_trae_la_misma_y_avisa(self):
        ventana, control = self._abrir_musica()
        self.anuncios.clear()
        with mock.patch.object(
                musica_ventana, "abrir_ventana",
                side_effect=AssertionError("no debe abrir otra")) as abrir:
            control.abrir_ventana()
        abrir.assert_not_called()
        self.assertIs(_ventana_de("musica"), ventana)
        self.assertIn(anuncios.TEXTO_VENTANA_ABIERTA, self.anuncios)

    def test_recuerdan_su_lugar_en_la_seccion_ventanas(self):
        from guyrapu.ui import ventana_independiente
        with tempfile.TemporaryDirectory() as tmp, redirigir_rutas(tmp), \
                mock.patch.dict(os.environ):
            os.environ.pop("GUYRAPU_SIN_LUGARES", None)
            ruta = Path(tmp) / "config.ini"
            ruta.write_text(config._CONFIG_FALLBACK, encoding="utf-8")
            panel = self._abrir_panel()
            panel.Show()
            wx.Yield()
            panel.SetPosition((180, 10))
            wx.Yield()
            pos_panel = tuple(panel.GetPosition())
            ventana, control = self._abrir_musica()
            ventana.Show()
            wx.Yield()
            ventana.SetPosition((70, 10))
            wx.Yield()
            pos_musica = tuple(ventana.GetPosition())
            ventana_independiente.cerrar(panel)
            ventana_independiente.cerrar(ventana)
            wx.SafeYield()
            control.cerrar()
            parser = config._mk_parser()
            parser.read(ruta, encoding="utf-8")
            self.assertTrue(parser.get(
                "ventanas", "obs", fallback="").strip())
            self.assertTrue(parser.get(
                "ventanas", "musica", fallback="").strip())
            panel2 = self._abrir_panel()
            self.assertEqual(tuple(panel2.GetPosition()), pos_panel)
            ventana2, _control2 = self._abrir_musica()
            self.assertEqual(tuple(ventana2.GetPosition()), pos_musica)


class TestCierreVentanas(BaseVentanas):

    def _probar_cierre(self, clase, clave, forma):
        llamadas = []
        original = clase._limpiar

        def contar(ventana):
            llamadas.append(ventana)
            return original(ventana)

        if clave == "obs":
            with mock.patch.object(obs_ventana.VentanaObs, "_limpiar", contar):
                ventana = self._abrir_panel()
        else:
            with mock.patch.object(musica_ventana.VentanaMusica, "_limpiar",
                                   contar):
                ventana, _control = self._abrir_musica()
        self.assertIsNotNone(ventana)
        boton = wx.Button(self.frame, label="Foco")
        boton.SetPosition((0, 0))
        self.frame.Layout()
        boton.SetFocus()
        wx.Yield()
        self.assertIs(wx.Window.FindFocus(), boton)
        if forma == "escape":
            evento = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
            evento.SetKeyCode(wx.WXK_ESCAPE)
            ventana.GetEventHandler().ProcessEvent(evento)
        elif forma == "cerrar":
            cerrar = (ventana.btn_cerrar if clave == "obs"
                      else ventana.btn_cerrar)
            evento = wx.CommandEvent(
                wx.EVT_BUTTON.typeId, cerrar.GetId())
            evento.SetEventObject(cerrar)
            cerrar.GetEventHandler().ProcessEvent(evento)
        else:
            # La X no pasa por el botón Cerrar: se desengancha para que la
            # prueba mire solo el cierre de la ventana.
            ventana.btn_cerrar.Unbind(wx.EVT_BUTTON)
            evento = wx.CloseEvent(wx.wxEVT_CLOSE_WINDOW)
            evento.SetEventObject(ventana)
            ventana.GetEventHandler().ProcessEvent(evento)
        wx.Yield()
        self.assertEqual(len(llamadas), 1)
        self.assertTrue(_esperar(lambda: not ventana))
        self.assertTrue(_esperar(
            lambda: wx.Window.FindFocus() is boton))
        self.assertIs(wx.Window.FindFocus(), boton)

    def test_escape_cierra_y_limpia_una_vez(self):
        self._probar_cierre(obs_ventana.VentanaObs, "obs", "escape")
        self._probar_cierre(musica_ventana.VentanaMusica, "musica", "escape")

    def test_boton_cerrar_cierra_y_limpia_una_vez(self):
        self._probar_cierre(
            obs_ventana.VentanaObs, "obs", "cerrar")
        self._probar_cierre(
            musica_ventana.VentanaMusica, "musica", "cerrar")

    def test_la_x_cierra_y_limpia_una_vez(self):
        self._probar_cierre(obs_ventana.VentanaObs, "obs", "x")
        self._probar_cierre(
            musica_ventana.VentanaMusica, "musica", "x")

    def test_al_volver_recupera_el_control_que_tenia_el_foco(self):
        panel = self._abrir_panel()
        boton = wx.Button(panel, label="Dentro")
        boton.SetPosition((0, 0))
        panel.Layout()
        boton.SetFocus()
        wx.Yield()
        _activar(panel, False)
        boton_principal = wx.Button(self.frame, label="Principal")
        boton_principal.SetFocus()
        wx.Yield()
        _activar(panel, True)
        self.assertTrue(_esperar(
            lambda: wx.Window.FindFocus() is boton))

    def test_salir_de_la_app_cierra_las_dos_antes_de_la_musica(self):
        eventos = []
        original_panel = obs_ventana.VentanaObs._limpiar

        def limpiar_panel(ventana):
            eventos.append("panel")
            return original_panel(ventana)

        original_musica = musica_ventana.VentanaMusica._limpiar

        def limpiar_musica(ventana):
            eventos.append("musica")
            return original_musica(ventana)

        with mock.patch.object(obs_ventana.VentanaObs, "_limpiar",
                               limpiar_panel):
            panel = self._abrir_panel()
        with mock.patch.object(musica_ventana.VentanaMusica, "_limpiar",
                               limpiar_musica):
            ventana, control = self._abrir_musica()
        self.assertIsNotNone(ventana)
        control.cerrar = mock.Mock(
            side_effect=lambda: eventos.append("motor"))
        with mock.patch.object(gui_cierre, "comprobar_cierre"), \
                mock.patch.object(gui_cierre.overlay_servidor, "apagar"), \
                mock.patch.object(gui_cierre._snd, "cerrar"), \
                mock.patch.object(gui_cierre.atenuacion, "detener"), \
                mock.patch.object(
                    gui_cierre.diagnostico, "hilos_vivos_de_la_aplicacion",
                    return_value=()), \
                mock.patch.object(
                    gui_cierre.diagnostico, "registrar_cierre_pedido"), \
                mock.patch("guyrapu.ui.gui_mcp.apagar"), \
                mock.patch("guyrapu.ui.gui_sesion.guardar_resumen_sesion"):
            frame = mock.Mock()
            frame._config = {"confirmar_salida": False}
            frame._apagando = False
            frame._alive = True
            frame._conectado = False
            frame._supervisor = None
            frame._obs_transmitiendo = False
            frame._obs_vigilante = None
            frame._diagnostico_parada = mock.Mock()
            frame.chat_vivo = mock.Mock()
            frame.on_desconectar_cb = None
            frame._parada = threading.Event()
            frame._rep_panel = mock.Mock()
            frame._musica = control
            frame._recientes = mock.Mock()
            frame._worker = mock.Mock()
            frame._timer = mock.Mock()
            frame._diagnostico_timer = mock.Mock()
            gui_cierre.apagar(frame)
        self.assertEqual(eventos, ["panel", "musica", "motor"])
        self.assertTrue(panel._operaciones.cerrando)
        self.assertIsNone(control._ventanas.get("musica"))
        wx.SafeYield()
        self.assertFalse(panel)
        self.assertFalse(ventana)


class TestGuardianPanel(BaseVentanas):

    def test_con_el_panel_abierto_y_sin_usar_el_guardian_trabaja(self):
        panel = self._abrir_panel()
        self.assertIsNotNone(panel)
        gestor = GestorFalso([_elemento(positionX=9)])
        guardian = guardian_diseno.GuardianDiseno(
            crear_gestor=lambda: gestor,
            ventana_obs_abierta=gui_vigilancia_obs._panel_obs_abierto)
        _activar(panel, True)
        self.assertTrue(_esperar(
            lambda: gui_vigilancia_obs._panel_obs_abierto()))
        _apagar_activa(panel)
        self.assertTrue(_esperar(
            lambda: not gui_vigilancia_obs._panel_obs_abierto()))
        with mock.patch.object(
                ultimo_diseno, "ultimo",
                return_value=("Uno", base_guardian.DISENO)):
            guardian._ronda(mock.Mock(), gestor)
        self.assertEqual(gestor.aplicaciones, 1)

    def test_mientras_se_usa_el_panel_el_guardian_no_trabaja(self):
        panel = self._abrir_panel()
        _activar(panel, True)
        self.assertTrue(_esperar(
            lambda: gui_vigilancia_obs._panel_obs_abierto()))
        gestor = GestorFalso([_elemento(positionX=9)])
        guardian = guardian_diseno.GuardianDiseno(
            crear_gestor=lambda: gestor,
            ventana_obs_abierta=gui_vigilancia_obs._panel_obs_abierto)
        with mock.patch.object(
                ultimo_diseno, "ultimo",
                return_value=("Uno", base_guardian.DISENO)):
            guardian._ronda(mock.Mock(), gestor)
        self.assertEqual(gestor.aplicaciones, 0)
        listo, soltar = threading.Event(), threading.Event()

        def tarea():
            listo.set()
            soltar.wait(5.0)

        panel._operaciones.en_hilo(tarea)
        self.assertTrue(listo.wait(5.0))
        _apagar_activa(panel)
        self.assertTrue(_esperar(
            lambda: gui_vigilancia_obs._panel_obs_abierto()))
        soltar.set()
        self.assertTrue(_esperar(
            lambda: not gui_vigilancia_obs._panel_obs_abierto()))


if __name__ == "__main__":
    unittest.main()
