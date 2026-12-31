# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del panel de OBS abierto en la pestaña Grabación, sin OBS."""

import threading
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.obs import consultas_transmision
from guyrapu.obs import obs_grabacion
from guyrapu.ui import comandos_grabacion
from guyrapu.ui import control_grabacion
from guyrapu.ui import gui_grabaciones
from guyrapu.ui import gui_transmitir
from guyrapu.ui import obs_ventana
from guyrapu.ui import orden_de_obs
from tests.test_gui_transmision import GestorFalso
from tests.ventanas_prueba import app_de_prueba, destruir
from tests.dobles import HiloInmediato, avisar_de


class PrincipalFalsa:

    def __init__(self, grabar=False, preferido="Mic/Aux", perfil=""):
        self._config = {"grabar_al_transmitir": grabar,
                        "obs_microfono": preferido,
                        "perfil_grabar": perfil}
        self._atajos = {
            "abrir_escena": SimpleNamespace(texto="ctrl+shift+e"),
            "abrir_grabacion": SimpleNamespace(texto="ctrl+shift+g"),
        }


class ClienteGrabacionFalso:
    """Cliente de OBS mínimo que graba sobre el estado del gestor falso."""

    def __init__(self, gestor):
        self.gestor = gestor

    def pedir(self, tipo, datos=None, parada=None):
        if tipo == "GetRecordStatus":
            return {"responseData": {
                "outputActive": self.gestor.grabando,
                "outputPaused": self.gestor.grabacion_en_pausa}}
        if tipo == "StartRecord":
            self.gestor.grabando = True
            return {"responseData": {}}
        if tipo == "StopRecord":
            self.gestor.grabando = False
            return {"responseData": {"outputPath": self.gestor.ruta_grabacion}}
        if tipo == "GetStreamStatus":
            return {"responseData": {"outputActive": False}}
        if tipo == "GetReplayBufferStatus":
            return {"responseData": {"outputActive": False}}
        return {"responseData": {}}


class GestorConexion(GestorFalso):

    def __init__(self, conectado=False):
        super().__init__()
        self._conectado = conectado
        self.veces_conectar = 0

    @property
    def conectado(self):
        return self._conectado

    def conectar(self):
        self.veces_conectar += 1
        self._conectado = True


_APP = None


def setUpModule():
    # Mantiene viva la aplicación para las pruebas que comparten el proceso:
    # al terminar este módulo, otras no crean una propia.
    global _APP
    _APP = app_de_prueba()


def _asegurar_obs(probar_conexion, al_anunciar=None, parada=None):
    return probar_conexion()


def _asegurar_sin_conectar(probar_conexion, al_anunciar=None, parada=None):
    return False


class Evento:
    def Skip(self): pass


class GestorGrabacionLenta(GestorFalso):
    """Simula un OBS que confirma la grabación recién en la tercera consulta."""

    def __init__(self):
        super().__init__()
        self._consultas = 0
        self._objetivo = False

    def _pedir(self, tipo, datos=None, parada=None):
        if tipo == "GetRecordStatus":
            self._consultas += 1
            if self._consultas > 2:
                self.grabando = self._objetivo
            return {"outputActive": self.grabando,
                    "outputPaused": self.grabacion_en_pausa,
                    "outputTimecode": ""}
        if tipo == "StartRecord":
            self._objetivo = True
            self._consultas = 0
            return {}
        if tipo == "StopRecord":
            self._objetivo = False
            self._consultas = 0
            return {"outputPath": "C:/Videos/grabacion.mkv"}
        return {}

    def alternar_grabacion_con_ruta(self, parada=None):
        return obs_grabacion.alternar_con_ruta(self._pedir, parada)


class TestPanelObsEnGrabacion(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.anuncios = []
        self.sonar = mock.Mock()

        def anunciar(texto, categoria=""):
            self.anuncios.append(texto)

        self.parches = [
            mock.patch.object(threading, "Thread", HiloInmediato),
            mock.patch.object(obs_ventana.wx, "CallAfter",
                              lambda funcion, *args: funcion(*args)),
            mock.patch.object(obs_ventana.obs_lanzador, "asegurar_obs",
                              _asegurar_sin_conectar),
            mock.patch.object(obs_ventana, "anunciar", anunciar),
            mock.patch.object(control_grabacion, "avisar",
                              avisar_de(anunciar, self.sonar)),
            mock.patch.object(gui_grabaciones.grabaciones, "existentes",
                              return_value=[]),
        ]
        for parche in self.parches:
            parche.start()
        self.addCleanup(self._frenar)
        self.principal = PrincipalFalsa()
        self.gestor = GestorFalso()
        self.gestor._cliente = ClienteGrabacionFalso(self.gestor)
        self.dialogo = self._crear()
        self.anuncios.clear()

    def _frenar(self):
        for parche in reversed(self.parches):
            parche.stop()

    def _crear(self, gestor=None, principal=None,
               pestana=obs_ventana.PESTANA_GRABACION):
        if gestor is not None and not hasattr(gestor, "_cliente"):
            gestor._cliente = ClienteGrabacionFalso(gestor)
        dialogo = obs_ventana.VentanaObs(
            None, principal or self.principal,
            gestor=self.gestor if gestor is None else gestor,
            pestana=pestana)
        self.addCleanup(destruir, dialogo)
        return dialogo

    def _pulsar(self, boton):
        boton.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_BUTTON.typeId, boton.GetId()))

    def _marcar(self, casilla, valor):
        casilla.SetValue(valor)
        casilla.GetEventHandler().ProcessEvent(
            wx.CommandEvent(wx.EVT_CHECKBOX.typeId, casilla.GetId()))

    def _nombres(self, ventana):
        nombres = []
        for hijo in ventana.GetChildren():
            if isinstance(hijo, (wx.TextCtrl, wx.Button, wx.CheckBox,
                                 wx.ListBox)) and hijo.IsShown():
                nombres.append(hijo.GetName())
            nombres.extend(self._nombres(hijo))
        return nombres

    def test_titulo_y_orden_de_tab_de_grabacion(self):
        self.assertEqual(self.dialogo.GetTitle(), "Panel de OBS")
        self.assertEqual(self._nombres(self.dialogo._pagina_grabacion), [
            "Iniciar grabación", "Grabar también al transmitir",
            "Grabaciones y clips"])

    def test_la_pestana_no_tiene_campo_de_estado_ni_actualizar(self):
        pagina = self.dialogo._pagina_grabacion
        self.assertFalse(hasattr(pagina, "txt_estado"))
        self.assertFalse(hasattr(pagina, "btn_actualizar"))

    def test_general_reune_escena_microfono_y_grabacion(self):
        texto = self.dialogo._pagina_general.texto()
        self.assertIn("Escena actual: Principal", texto)
        self.assertIn("Micrófono Mic/Aux: activado", texto)
        self.assertIn("Grabación: detenida", texto)

    def test_volver_a_grabacion_relee_la_lista(self):
        entrada = {"ruta": "C:/Videos/clips/clip.mp4", "fecha": 1000,
                   "tamano": 2 * 1024 * 1024, "tipo": "clip"}
        evento = wx.BookCtrlEvent(
            wx.EVT_NOTEBOOK_PAGE_CHANGED.typeId, self.dialogo.nb.GetId())
        evento.SetSelection(obs_ventana.PESTANA_GRABACION)
        with mock.patch.object(gui_grabaciones.grabaciones, "existentes",
                               return_value=[entrada]):
            self.dialogo.nb.GetEventHandler().ProcessEvent(evento)
        lista = self.dialogo._pagina_grabacion.lista._lista
        self.assertEqual(lista.GetCount(), 1)
        self.assertIn("Clip, clip.mp4", lista.GetString(0))

    def test_abrir_con_pestana_elige_grabacion(self):
        self.assertEqual(self.dialogo.nb.GetSelection(),
                         obs_ventana.PESTANA_GRABACION)

    def test_pausar_aparece_solo_mientras_se_graba(self):
        self.dialogo._pagina_grabacion._grabacion.fijar(True, False)
        nombres = self._nombres(self.dialogo._pagina_grabacion)
        self.assertIn("Detener grabación", nombres)
        self.assertIn("Pausar grabación", nombres)

    def test_al_abrir_enfoca_iniciar_sin_anunciar_el_estado(self):
        self.anuncios.clear()
        dialogo = self._crear()
        self.assertEqual(self.anuncios, [])
        self.assertIs(dialogo.FindFocus(),
                      dialogo._pagina_grabacion._grabacion.boton)

    def test_iniciar_llama_a_la_operacion_comun_y_refresca(self):
        def alternar(gestor, perfil):
            self.gestor.grabando = True
            return "Grabación iniciada", "grabacion_iniciada", True

        with mock.patch.object(comandos_grabacion,
                               "alternar_grabacion_obs",
                               side_effect=alternar) as operacion, \
                mock.patch.object(
                    consultas_transmision, "leer_estado",
                    wraps=consultas_transmision.leer_estado) as leer:
            self._pulsar(self.dialogo._pagina_grabacion._grabacion.boton)
        operacion.assert_called_once_with(self.gestor, "")
        self.assertEqual(leer.call_count, 2)
        self.assertIn("Grabación: en curso, 00:01:02",
                      self.dialogo._pagina_general.texto())

    def test_el_aviso_va_delante_del_anuncio_de_grabacion_iniciada(self):
        dialogo = self._crear(principal=PrincipalFalsa(perfil="Grabar"))
        self.anuncios.clear()
        with mock.patch.object(
                comandos_grabacion, "alternar_grabacion_obs",
                return_value=("Con el directo en marcha, se graba "
                              "con el perfil Directo. Grabación iniciada",
                              "grabacion_iniciada", True)):
            self._pulsar(dialogo._pagina_grabacion._grabacion.boton)
        self.assertEqual(
            self.anuncios[0],
            "Con el directo en marcha, se graba con el perfil Directo. "
            "Grabación iniciada")
        self.sonar.assert_called_with("grabacion_iniciada")

    def test_pasa_el_perfil_elegido_de_la_configuracion(self):
        dialogo = self._crear(principal=PrincipalFalsa(perfil="Grabar"))
        with mock.patch.object(
                comandos_grabacion, "alternar_grabacion_obs",
                return_value=("Grabación iniciada", "grabacion_iniciada",
                              True)) as operacion:
            self._pulsar(dialogo._pagina_grabacion._grabacion.boton)
        operacion.assert_called_once_with(self.gestor, "Grabar")

    def test_el_panel_usa_la_operacion_comun_de_grabacion(self):
        with mock.patch.object(
                comandos_grabacion, "alternar_grabacion_obs",
                return_value=("Grabación iniciada", "grabacion_iniciada",
                              True)) as operacion:
            self._pulsar(self.dialogo._pagina_grabacion._grabacion.boton)
        operacion.assert_called_once_with(self.gestor, "")
        self.assertIn("Grabación iniciada", self.anuncios)
        self.sonar.assert_called_with("grabacion_iniciada")

    def test_el_panel_usa_la_operacion_comun_de_pausa(self):
        self.dialogo._pagina_grabacion._grabacion.fijar(True, False)
        with mock.patch.object(
                comandos_grabacion, "alternar_pausa_obs",
                return_value=("Grabación en pausa", "grabacion_en_pausa",
                              True)) as operacion:
            self._pulsar(self.dialogo._pagina_grabacion._grabacion.pausar)
        operacion.assert_called_once_with(self.gestor)
        self.assertIn("Grabación en pausa", self.anuncios)
        self.sonar.assert_called_with("grabacion_en_pausa")

    def test_pausar_sin_grabacion_avisa_como_el_menu_y_no_toca_obs(self):
        self.dialogo._pagina_grabacion._grabacion.fijar(True, False)
        self.gestor.grabando = False
        with mock.patch.object(
                self.gestor, "alternar_pausa_grabacion") as alternar, \
                mock.patch.object(control_grabacion, "avisar") as avisar:
            self._pulsar(self.dialogo._pagina_grabacion._grabacion.pausar)
        alternar.assert_not_called()
        avisar.assert_called_once_with(
            "No hay ninguna grabación en curso.", "error", error=True)

    def test_tras_pausar_los_botones_muestran_el_estado_nuevo(self):
        self._pulsar(self.dialogo._pagina_grabacion._grabacion.boton)
        pausar = self.dialogo._pagina_grabacion._grabacion.pausar
        self.assertEqual(pausar.GetName(), "Pausar grabación")
        self._pulsar(pausar)
        self.assertEqual(pausar.GetName(), "Reanudar grabación")

    def test_los_botones_siguen_el_estado_confirmado_tras_alternar(self):
        dialogo = self._crear(gestor=GestorGrabacionLenta())
        boton = dialogo._pagina_grabacion._grabacion.boton
        pausar = dialogo._pagina_grabacion._grabacion.pausar
        with mock.patch.object(obs_grabacion.time, "sleep"):
            self._pulsar(boton)
        self.assertEqual(boton.GetName(), "Detener grabación")
        self.assertTrue(pausar.IsShown())
        with mock.patch.object(obs_grabacion.time, "sleep"):
            self._pulsar(boton)
        self.assertEqual(boton.GetName(), "Iniciar grabación")
        self.assertFalse(pausar.IsShown())

    def test_los_botones_suenan_y_anuncian_como_el_panel(self):
        self._pulsar(self.dialogo._pagina_grabacion._grabacion.boton)
        self.sonar.assert_called_with(
            "grabacion_iniciada")
        self.assertIn("Grabación iniciada", self.anuncios)
        self.sonar.reset_mock()
        self._pulsar(self.dialogo._pagina_grabacion._grabacion.pausar)
        self.sonar.assert_called_with(
            "grabacion_en_pausa")
        self.assertIn("Grabación en pausa", self.anuncios)

    def test_la_casilla_llama_a_alternar_grabar_al_transmitir(self):
        with mock.patch.object(
                gui_transmitir, "alternar_grabar_al_transmitir") as alternar:
            self._marcar(self.dialogo._pagina_grabacion.chk_grabar, True)
        alternar.assert_called_once_with(self.principal)

    def test_la_casilla_arranca_con_la_preferencia(self):
        dialogo = self._crear(principal=PrincipalFalsa(grabar=True))
        self.assertTrue(dialogo._pagina_grabacion.chk_grabar.GetValue())

    def _correr_comando_de_menu(self, funcion):
        with mock.patch.object(orden_de_obs, "GestorPanelObs",
                               return_value=self.gestor), \
                mock.patch.object(orden_de_obs, "avisar") as avisar, \
                mock.patch.object(obs_grabacion.time, "sleep"):
            funcion(SimpleNamespace(_config={}))
        return avisar

    def test_p6_grabar_y_pausar_desde_el_menu_actualizan_los_botones(self):
        pagina = self.dialogo._pagina_grabacion
        foco = pagina.chk_grabar
        foco.SetFocus()
        self.anuncios.clear()
        self._correr_comando_de_menu(comandos_grabacion.alternar_grabacion)
        self.assertTrue(pagina._grabacion.grabando)
        self.assertEqual(pagina._grabacion.boton.GetName(),
                         "Detener grabación")
        self.assertTrue(pagina._grabacion.pausar.IsShown())
        self.assertEqual(self.anuncios, [])
        self.assertIs(self.dialogo.FindFocus(), foco)
        self._correr_comando_de_menu(
            comandos_grabacion.alternar_pausa_grabacion)
        self.assertTrue(pagina._grabacion.en_pausa)
        self.assertEqual(pagina._grabacion.pausar.GetName(),
                         "Reanudar grabación")
        self._correr_comando_de_menu(comandos_grabacion.alternar_grabacion)
        self.assertFalse(pagina._grabacion.grabando)
        self.assertEqual(pagina._grabacion.boton.GetName(),
                         "Iniciar grabación")
        self.assertFalse(pagina._grabacion.pausar.IsShown())

    def test_p6_destruir_la_pagina_la_da_de_baja_y_la_orden_sigue(self):
        antes = len(comandos_grabacion._SUSCRIPTORES)
        dialogo = self._crear()
        self.assertGreaterEqual(
            len(comandos_grabacion._SUSCRIPTORES), antes + 1)
        dialogo._pagina_grabacion.Destroy()
        wx.SafeYield()
        self.assertEqual(len(comandos_grabacion._SUSCRIPTORES), antes)
        self._correr_comando_de_menu(comandos_grabacion.alternar_grabacion)
        self.assertTrue(self.gestor.grabando)

    def test_si_no_estaba_conectado_conecta_una_vez(self):
        gestor = GestorConexion(conectado=False)
        with mock.patch.object(obs_ventana.obs_lanzador, "asegurar_obs",
                               return_value=False) as asegurar:
            dialogo = self._crear(gestor=gestor)
        asegurar.assert_called_once()
        self.assertEqual(gestor.veces_conectar, 1)
        self.assertTrue(gestor.conectado)
        self.assertTrue(dialogo._pagina_general.texto())

    def test_si_obs_no_responde_lo_dice_en_el_estado(self):
        gestor = GestorFalso(fallo=True)
        with mock.patch.object(obs_ventana.obs_lanzador, "asegurar_obs",
                               _asegurar_obs):
            dialogo = self._crear(gestor=gestor)
        self.assertIn("OBS no está disponible",
                      dialogo._pagina_general.texto())
        self.assertFalse(dialogo._operaciones.en_vuelo)

    def test_el_atajo_configurado_de_abrir_grabacion_ya_no_cambia_de_pestana(self):
        self.dialogo.nb.SetSelection(obs_ventana.PESTANA_ESCENA)
        evento = mock.Mock()
        evento.GetKeyCode.return_value = ord("G")
        evento.ControlDown.return_value = True
        evento.AltDown.return_value = False
        evento.ShiftDown.return_value = True
        self.dialogo._al_tecla(evento)
        self.assertEqual(self.dialogo.nb.GetSelection(),
                         obs_ventana.PESTANA_ESCENA)
        evento.Skip.assert_called_once_with()

    def test_el_atajo_configurado_de_abrir_escena_ya_no_cambia_de_pestana(self):
        self.dialogo.nb.SetSelection(obs_ventana.PESTANA_GRABACION)
        evento = mock.Mock()
        evento.GetKeyCode.return_value = ord("E")
        evento.ControlDown.return_value = True
        evento.AltDown.return_value = False
        evento.ShiftDown.return_value = True
        self.dialogo._al_tecla(evento)
        self.assertEqual(self.dialogo.nb.GetSelection(),
                         obs_ventana.PESTANA_GRABACION)
        evento.Skip.assert_called_once_with()

    def test_ctrl_mas_tab_deja_que_el_cuaderno_cambie_de_pestana(self):
        evento = mock.Mock()
        evento.GetKeyCode.return_value = wx.WXK_TAB
        evento.ControlDown.return_value = True
        evento.AltDown.return_value = False
        evento.ShiftDown.return_value = False
        self.dialogo._al_tecla(evento)
        evento.Skip.assert_called_once_with()

    def test_cerrar_con_gestor_propio_lo_cierra(self):
        with mock.patch.object(obs_ventana, "GestorPanelObs",
                               return_value=self.gestor):
            dialogo = obs_ventana.VentanaObs(None, self.principal)
        self.addCleanup(destruir, dialogo)
        dialogo._cerrar(Evento())
        self.assertIn(("cerrar",), self.gestor.llamadas)

    def test_cerrar_con_gestor_dado_no_lo_cierra(self):
        self.dialogo._cerrar(Evento())
        self.assertNotIn(("cerrar",), self.gestor.llamadas)


if __name__ == "__main__":
    unittest.main()
