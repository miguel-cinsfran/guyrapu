# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la ventana de instalación de OBS, con ventanas reales.

Todo `instalar` es de mentira y corre en su hilo, como el de verdad. No se
baja, instala ni abre OBS.
"""

from __future__ import annotations

import os
import threading
import time
import unittest
from types import SimpleNamespace
from unittest import mock

import wx

from guyrapu.core import ventana_al_frente
from guyrapu.core.idioma import _
from guyrapu.obs import obs_cliente, obs_instalador, obs_lanzador
from guyrapu.ui import (ensayo_ventana, formulario, gui_actualizacion,
                        instalar_obs, obs_ventana, texto_de_cuadro)
from guyrapu.voice import sound_player
from tests.ventanas_prueba import app_de_prueba, destruir


def _esperar(condicion, plazo=5.0):
    inicio = time.monotonic()
    while time.monotonic() - inicio < plazo:
        wx.Yield()
        if condicion():
            return True
        time.sleep(0.01)
    wx.Yield()
    return bool(condicion())


def _visible(texto):
    principal, resto = texto_de_cuadro.partir(texto or "")
    if principal and resto:
        return principal + "\n" + resto
    return principal or resto


def _click(control):
    evento = wx.CommandEvent(wx.EVT_BUTTON.typeId, control.GetId())
    evento.SetEventObject(control)
    control.GetEventHandler().ProcessEvent(evento)
    wx.Yield()


class BaseInstalarObs(unittest.TestCase):

    def setUp(self):
        self.app = app_de_prueba()
        self.frame = wx.Frame(None, title="Principal")
        self.addCleanup(destruir, self.frame)
        self.anuncios = []
        self.sonidos = []
        parche_anunciar = mock.patch.object(
            gui_actualizacion, "anunciar",
            side_effect=lambda texto: self.anuncios.append(texto))
        parche_sonar = mock.patch.object(
            sound_player, "reproducir",
            side_effect=lambda sonido: self.sonidos.append(sonido))
        parche_anunciar.start()
        parche_sonar.start()
        self.addCleanup(parche_anunciar.stop)
        self.addCleanup(parche_sonar.stop)

    def _abrir(self, empezar=False, eleccion=None):
        instalar_obs.abrir(self.frame, empezar=empezar, eleccion=eleccion)
        ventana = self.frame._ventana_instalar_obs
        self.addCleanup(destruir, ventana)
        wx.Yield()
        return ventana

    def _instalar(self, funcion, frente=False):
        parche = mock.patch.object(
            instalar_obs.ventana_al_frente, "guyrapu_al_frente",
            return_value=frente)
        parche.start()
        self.addCleanup(parche.stop)
        parche_instalar = mock.patch.object(
            obs_instalador, "instalar", side_effect=funcion)
        doble = parche_instalar.start()
        self.addCleanup(parche_instalar.stop)
        return doble

    def _asegurar(self, funcion=None):
        def asegurar(probar_conexion, al_anunciar=None, parada=None):
            if funcion is None:
                probar_conexion()
                return True
            return funcion(probar_conexion, al_anunciar, parada)
        parche = mock.patch.object(obs_lanzador, "asegurar_obs",
                                   side_effect=asegurar)
        parche.start()
        self.addCleanup(parche.stop)
        return parche

    def _responde(self):
        parche = mock.patch.object(
            ensayo_ventana, "_responde_obs", mock.Mock())
        parche.start()
        self.addCleanup(parche.stop)
        return parche


class TestPreguntaInicial(BaseInstalarObs):

    def setUp(self):
        super().setUp()
        parche = mock.patch.object(obs_lanzador, "ruta_obs", return_value="")
        parche.start()
        self.addCleanup(parche.stop)

    def test_pregunta_inicial_con_peso_y_botones(self):
        ventana = self._abrir()
        self.assertEqual(ventana.GetTitle(), _("Instalar OBS"))
        megas = round(obs_instalador.VERSION.bytes / (1024 * 1024))
        esperado = _(
            "OBS no está instalado.\n"
            "Descarga: {megas} MB, del sitio oficial de OBS.\n"
            "Permiso: Windows lo pide una vez.\n"
            "Después: Guyrapu deja OBS configurado para este equipo."
        ).format(megas=megas)
        self.assertEqual(ventana.txt_estado.GetValue(), _visible(esperado))
        self.assertEqual(ventana.btn_accion.GetLabel(), "&Instalar OBS")
        self.assertTrue(ventana.btn_accion.IsShown())
        self.assertEqual(ventana.btn_cerrar.GetLabel(), "&Ahora no")
        self.assertEqual(self.anuncios.count(esperado), 1)
        self.assertFalse(ventana.gauge.IsShown())
        self.assertEqual(ventana.GetClientSize().height, 320)
        self.assertIs(wx.Window.FindFocus(), ventana.btn_accion)

    def test_p8_el_texto_queda_a_24_del_dibujo_y_los_botones_a_24_del_borde(
            self):
        from guyrapu.ui.skin import desplazamiento

        def comprobar(ventana):
            panel = ventana.panel
            rect_texto = desplazamiento._rect(ventana.txt_estado)
            borde_texto = (ventana.txt_estado.GetPosition().x
                           + rect_texto.left)
            self.assertEqual(borde_texto - ventana.estampa.GetSize().width,
                             formulario.MARGEN)
            botones = (ventana.btn_accion, ventana.btn_cerrar)
            self.assertEqual(
                panel.GetClientSize().width - (
                    botones[-1].GetPosition().x
                    + botones[-1].GetSize().width),
                formulario.MARGEN)
            self.assertEqual(
                panel.GetClientSize().height - (
                    botones[-1].GetPosition().y
                    + botones[-1].GetSize().height),
                formulario.MARGEN)

        comprobar(self._abrir())
        otra = gui_actualizacion.DialogoActualizacion(
            self.frame, "Actualizar algo")
        self.addCleanup(destruir, otra)
        otra.Show()
        wx.Yield()
        comprobar(otra)

    def test_p5_con_letra_al_150_entra_un_estado_de_cuatro_renglones(self):
        from guyrapu.ui.skin import letra

        base = wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT)
        puntos = base.GetFractionalPointSize()
        grande = wx.Font(base)
        grande.SetFractionalPointSize(puntos * 1.5)
        with mock.patch.object(
                letra, "_sistema",
                return_value=(grande, puntos * 1.5, 1.5)):
            letra._fuentes.clear()
            try:
                ventana = self._abrir()
                ventana.progreso(42)
                textos = (
                    _visible(_(instalar_obs.TEXTO_INICIAL).format(
                        megas=round(obs_instalador.VERSION.bytes
                                    / (1024 * 1024)))),
                    _visible(_(instalar_obs.TEXTO_PERMISO)),
                    _visible(_(instalar_obs.TEXTO_ESPERA_PERMISO)),
                    _visible(_(instalar_obs.TEXTO_INSTALANDO)),
                    _visible(_(instalar_obs.TEXTO_COMPROBANDO)),
                    _visible(_(instalar_obs.TEXTO_LISTO)),
                )
                for texto in textos:
                    with self.subTest(texto=texto[:30]):
                        ventana.avance(texto)
                        wx.Yield()
                        self.assertEqual(
                            ventana.GetClientSize().height, 320)
                        self.assertGreater(ventana.estampa.GetSize().height, 0)
                        self.assertEqual(
                            ventana.estampa.GetSize().height,
                            ventana.panel.GetClientSize().height)
                        self.assertTrue(ventana.gauge.IsShown())
                        campo = ventana.txt_estado
                        valor = campo.GetValue()
                        posicion = campo.PositionToCoords(len(valor) - 1)
                        atributo = wx.TextAttr()
                        self.assertTrue(campo.GetStyle(
                            len(valor) - 1, atributo))
                        dc = wx.ClientDC(campo)
                        dc.SetFont(atributo.GetFont())
                        self.assertLessEqual(
                            posicion.y + dc.GetCharHeight(),
                            campo.GetClientSize().height,
                            f"{texto[:40]!r}: {posicion.y} en "
                            f"{campo.GetClientSize().height}")
                        self.assertLessEqual(
                            campo.GetPosition().y
                            + campo.GetSize().height,
                            ventana.btn_accion.GetPosition().y,
                            texto[:40])
                        area = ventana.panel.GetClientSize()
                        for control in (campo, ventana.gauge,
                                        ventana.btn_accion,
                                        ventana.btn_cerrar):
                            pos = control.GetPosition()
                            tam = control.GetSize()
                            self.assertLessEqual(
                                pos.y + tam.height, area.height,
                                texto[:40])
            finally:
                letra._fuentes.clear()

    def test_con_empezar_va_directo_a_la_descarga(self):
        visto = {}

        def instalar(aviso=None, cancelar=None, al_pedir_permiso=None):
            visto["estado"] = (
                self.frame._ventana_instalar_obs.txt_estado.GetValue())
            return obs_instalador.Resultado(
                False, _("Sin conexión."), obs_instalador.SIN_CONEXION)

        self._instalar(instalar, frente=True)
        ventana = self._abrir(empezar=True)
        self.assertTrue(_esperar(lambda: "estado" in visto))
        self.assertEqual(visto["estado"], _("Descargando OBS."))
        self.assertNotEqual(ventana.btn_accion.GetLabel(), "&Instalar OBS")

    def test_obs_ya_instalado_ofrece_crear_perfiles_y_los_abre(self):
        with mock.patch.object(obs_lanzador, "ruta_obs",
                               return_value="C:\\OBS\\obs64.exe"):
            ventana = self._abrir()
        self.assertEqual(ventana.txt_estado.GetValue(),
                         _("OBS ya está instalado."))
        self.assertEqual(ventana.btn_accion.GetLabel(), "&Crear perfiles")
        self.assertTrue(ventana.btn_accion.IsShown())
        with mock.patch("guyrapu.ui.obs_ventana.abrir_obs") as abrir:
            _click(ventana.btn_accion)
        abrir.assert_called_once_with(
            self.frame, self.frame,
            pestana=obs_ventana.PESTANA_PERFILES,
            preparar=True)
        self.assertTrue(ventana.cerrado)

    def test_p4_con_eleccion_ofrece_crear_perfiles_y_la_entrega_al_abrir(self):
        eleccion = (["perfil_grabar"], False)
        with mock.patch.object(obs_lanzador, "ruta_obs",
                               return_value="C:\\OBS\\obs64.exe"):
            ventana = self._abrir(eleccion=eleccion)
        with mock.patch("guyrapu.ui.obs_ventana.abrir_obs") as abrir:
            _click(ventana.btn_accion)
        abrir.assert_called_once_with(
            self.frame, self.frame,
            pestana=obs_ventana.PESTANA_PERFILES,
            preparar=eleccion)
        self.assertTrue(ventana.cerrado)

    def test_segunda_apertura_enfoca_la_misma_ventana(self):
        primera = self._abrir()
        primera.btn_cerrar.SetFocus()
        wx.Yield()
        instalar_obs.abrir(self.frame)
        self.assertIs(self.frame._ventana_instalar_obs, primera)
        self.assertIs(wx.Window.FindFocus(), primera.btn_accion)

    def test_cerrar_con_ahora_no_no_instala(self):
        ventana = self._abrir()
        with mock.patch.object(obs_instalador, "instalar") as instalar:
            _click(ventana.btn_cerrar)
        instalar.assert_not_called()
        self.assertTrue(ventana.cerrado)


class TestFlujoInstalar(BaseInstalarObs):

    def setUp(self):
        super().setUp()
        parche = mock.patch.object(obs_lanzador, "ruta_obs", return_value="")
        parche.start()
        self.addCleanup(parche.stop)
        self._responde()

    def test_p4_con_eleccion_al_terminar_abre_el_panel_con_ella(self):
        eleccion = (["perfil_horizontal"], False)
        self._instalar(
            lambda aviso=None, cancelar=None, al_pedir_permiso=None:
            obs_instalador.Resultado(
                True, _("OBS se instaló y su configuración quedó lista."),
                obs_instalador.INSTALADO),
            frente=True)
        self._asegurar()
        ventana = self._abrir(empezar=True, eleccion=eleccion)
        self.assertTrue(_esperar(
            lambda: ventana.btn_accion.IsShown()
            and ventana.btn_accion.GetLabel() == "&Crear perfiles"))
        with mock.patch("guyrapu.ui.obs_ventana.abrir_obs") as abrir:
            _click(ventana.btn_accion)
        abrir.assert_called_once_with(
            self.frame, self.frame,
            pestana=obs_ventana.PESTANA_PERFILES,
            preparar=eleccion)

    def test_p4_p5_p6_etapas_descarga_instalacion_y_crear_perfiles(self):
        en_descarga = threading.Event()
        seguir_descarga = threading.Event()
        en_instalacion = threading.Event()
        seguir_instalacion = threading.Event()
        termino = threading.Event()

        def instalar(aviso=None, cancelar=None, al_pedir_permiso=None):
            aviso(42)
            en_descarga.set()
            self.assertTrue(seguir_descarga.wait(5))
            aviso(100)
            al_pedir_permiso()
            en_instalacion.set()
            self.assertTrue(seguir_instalacion.wait(5))
            termino.set()
            return obs_instalador.Resultado(
                True, _("OBS se instaló y su configuración quedó lista."),
                obs_instalador.INSTALADO)

        self._instalar(instalar, frente=True)
        self._asegurar()
        ventana = self._abrir()
        _click(ventana.btn_accion)
        self.assertTrue(_esperar(en_descarga.is_set))
        self.assertTrue(_esperar(
            lambda: ventana.txt_estado.GetValue()
            == _("Descargando OBS: 42 por ciento")))
        self.assertEqual(ventana.gauge.GetValue(), 42)
        self.assertTrue(ventana.gauge.IsShown())
        self.assertNotIn(_("Descargando OBS: 42 por ciento"), self.anuncios)
        self.assertEqual(self.anuncios.count(_("Descargando OBS.")), 1)

        seguir_descarga.set()
        self.assertTrue(_esperar(en_instalacion.is_set))
        self.assertTrue(_esperar(
            lambda: ventana.txt_estado.GetValue()
            == _visible(_("Instalando OBS. Puede tardar unos minutos."))))
        self.assertTrue(ventana.gauge.IsShown())
        permiso = _("Windows va a pedir permiso para instalar OBS. Acéptalo "
                    "para seguir.")
        self.assertIn(permiso, self.anuncios)
        self.assertEqual(self.anuncios.count(permiso), 1)
        self.assertEqual(
            self.anuncios.count(
                _("Instalando OBS. Puede tardar unos minutos.")), 1)
        self.assertFalse(ventana.btn_accion.IsShown())
        ventana._espera._al_tiempo(None)
        self.sonidos.clear()

        seguir_instalacion.set()
        self.assertTrue(_esperar(termino.is_set))
        listo = _("OBS está instalado y responde. Falta crear los perfiles, "
                  "con la mejor configuración para este equipo.")
        self.assertTrue(_esperar(
            lambda: ventana.txt_estado.GetValue() == _visible(listo)))
        self.assertTrue(_esperar(lambda: ventana.btn_accion.IsShown()))
        self.assertEqual(ventana.btn_accion.GetLabel(), "&Crear perfiles")
        self.assertEqual(
            self.anuncios[-2],
            _(instalar_obs.TEXTO_COMPROBANDO))
        self.assertEqual(
            self.anuncios.count(
                _(instalar_obs.TEXTO_COMPROBANDO)), 1)
        self.assertIn("listo", self.sonidos)
        self.assertIs(wx.Window.FindFocus(), ventana.btn_accion)
        with mock.patch("guyrapu.ui.obs_ventana.abrir_obs") as abrir:
            _click(ventana.btn_accion)
        abrir.assert_called_once_with(
            self.frame, self.frame,
            pestana=obs_ventana.PESTANA_PERFILES,
            preparar=True)
        self.assertTrue(ventana.cerrado)

    def test_p5_sin_frente_avisa_y_espera_continuar(self):
        sigue = threading.Event()
        termino = threading.Event()

        def instalar(aviso=None, cancelar=None, al_pedir_permiso=None):
            al_pedir_permiso()
            sigue.set()
            termino.set()
            return obs_instalador.Resultado(
                True, _("OBS se instaló y su configuración quedó lista."),
                obs_instalador.INSTALADO)

        self._instalar(instalar, frente=False)
        self._asegurar()
        ventana = self._abrir()
        _click(ventana.btn_accion)
        espera = _("OBS está listo para instalarse. Falta tu permiso.")
        self.assertTrue(_esperar(
            lambda: ventana.txt_estado.GetValue() == _visible(espera)))
        self.assertTrue(ventana.btn_accion.IsShown())
        self.assertEqual(ventana.btn_accion.GetLabel(), "&Continuar")
        self.assertIs(wx.Window.FindFocus(), ventana.btn_accion)
        self.assertIn("aviso", self.sonidos)
        self.assertFalse(sigue.is_set())
        self.assertEqual(self.anuncios.count(espera), 1)
        self.assertNotIn(
            _("Windows va a pedir permiso para instalar OBS. Acéptalo para "
              "seguir."), self.anuncios)
        _click(ventana.btn_accion)
        self.assertTrue(_esperar(sigue.is_set))
        self.assertTrue(_esperar(termino.is_set))
        self.assertTrue(_esperar(lambda: ventana.btn_accion.IsShown()))
        self.assertEqual(ventana.btn_accion.GetLabel(), "&Crear perfiles")

    def test_p5_sin_frente_cerrar_el_permiso_cancela(self):
        termino = threading.Event()
        visto = {}

        def instalar(aviso=None, cancelar=None, al_pedir_permiso=None):
            try:
                al_pedir_permiso()
            except Exception as error:
                visto["error"] = error
                raise
            finally:
                termino.set()
            return obs_instalador.Resultado(
                True, _("OBS se instaló."), obs_instalador.INSTALADO)

        self._instalar(instalar, frente=False)
        self._asegurar()
        ventana = self._abrir()
        _click(ventana.btn_accion)
        espera = _("OBS está listo para instalarse. Falta tu permiso.")
        self.assertTrue(_esperar(
            lambda: ventana.txt_estado.GetValue() == _visible(espera)))
        ventana.Close()
        wx.Yield()
        self.assertTrue(_esperar(termino.is_set))
        self.assertTrue(ventana.cerrado)
        self.assertIn("error", visto)
        self.assertNotIn("error", self.sonidos)

    def test_p5_con_frente_dice_el_aviso_y_sigue(self):
        en_instalacion = threading.Event()
        seguir = threading.Event()

        def instalar(aviso=None, cancelar=None, al_pedir_permiso=None):
            al_pedir_permiso()
            en_instalacion.set()
            self.assertTrue(seguir.wait(5))
            return obs_instalador.Resultado(
                False, _("Sin conexión. Comprueba la conexión y vuelve a "
                         "intentarlo."), obs_instalador.SIN_CONEXION)

        self._instalar(instalar, frente=True)
        ventana = self._abrir()
        _click(ventana.btn_accion)
        self.assertTrue(_esperar(en_instalacion.is_set))
        self.assertTrue(_esperar(
            lambda: ventana.txt_estado.GetValue()
            == _visible(_("Instalando OBS. Puede tardar unos minutos."))))
        self.assertIn(
            _("Windows va a pedir permiso para instalar OBS. Acéptalo para "
              "seguir."), self.anuncios)
        self.assertNotIn("aviso", self.sonidos)
        self.assertFalse(ventana.btn_accion.IsShown())
        seguir.set()

    def test_p7_fallo_dice_motivo_y_reintentar_vuelve_a_descargar(self):
        llamadas = []
        segunda_en_descarga = threading.Event()
        seguir_segunda = threading.Event()

        def instalar(aviso=None, cancelar=None, al_pedir_permiso=None):
            llamadas.append(1)
            if len(llamadas) == 1:
                return obs_instalador.Resultado(
                    False, _("Sin conexión. Comprueba la conexión y vuelve a "
                             "intentarlo."), obs_instalador.SIN_CONEXION)
            segunda_en_descarga.set()
            self.assertTrue(seguir_segunda.wait(5))
            return obs_instalador.Resultado(
                False, _("No se pudo iniciar el instalador de OBS. Vuelve a "
                         "intentarlo."), obs_instalador.FALLO)

        self._instalar(instalar, frente=True)
        ventana = self._abrir()
        _click(ventana.btn_accion)
        frase = _("Sin conexión. Comprueba la conexión y vuelve a intentarlo.")
        self.assertTrue(_esperar(
            lambda: ventana.txt_estado.GetValue() == _visible(frase)))
        self.assertTrue(ventana.btn_accion.IsShown())
        self.assertEqual(ventana.btn_accion.GetLabel(), "&Reintentar")
        self.assertIs(wx.Window.FindFocus(), ventana.btn_accion)
        self.assertIn("error", self.sonidos)
        self.assertEqual(self.anuncios.count(frase), 1)

        _click(ventana.btn_accion)
        self.assertTrue(_esperar(segunda_en_descarga.is_set))
        self.assertTrue(_esperar(
            lambda: ventana.txt_estado.GetValue() == _("Descargando OBS.")))
        self.assertEqual(len(llamadas), 2)
        self.assertFalse(ventana.btn_accion.IsShown())
        seguir_segunda.set()
        frase2 = _("No se pudo iniciar el instalador de OBS. Vuelve a "
                   "intentarlo.")
        self.assertTrue(_esperar(
            lambda: ventana.txt_estado.GetValue() == _visible(frase2)))

    def test_p2_reintentar_vuelve_a_empezar_el_texto_del_avance(self):
        llamadas = []
        seguir_primera = threading.Event()
        seguir_segunda = threading.Event()
        termino = threading.Event()

        def instalar(aviso=None, cancelar=None, al_pedir_permiso=None):
            llamadas.append(1)
            if len(llamadas) == 1:
                aviso(40)
                self.assertTrue(seguir_primera.wait(5))
                return obs_instalador.Resultado(
                    False, _("Sin conexión."), obs_instalador.SIN_CONEXION)
            aviso(10)
            termino.set()
            self.assertTrue(seguir_segunda.wait(5))
            return obs_instalador.Resultado(
                False, _("Sin conexión."), obs_instalador.SIN_CONEXION)

        self._instalar(instalar, frente=True)
        ventana = self._abrir()
        _click(ventana.btn_accion)
        self.assertTrue(_esperar(
            lambda: ventana.txt_estado.GetValue()
            == _visible(_("Descargando OBS: 40 por ciento"))))
        seguir_primera.set()
        self.assertTrue(_esperar(lambda: ventana.btn_accion.IsShown()))
        _click(ventana.btn_accion)
        self.assertTrue(_esperar(termino.is_set))
        self.assertTrue(_esperar(
            lambda: ventana.txt_estado.GetValue()
            == _visible(_("Descargando OBS: 10 por ciento"))))
        seguir_segunda.set()

    def test_p7_cancelado_no_suena_a_error(self):
        def instalar(aviso=None, cancelar=None, al_pedir_permiso=None):
            return obs_instalador.Resultado(
                False, _("Instalación cancelada."), obs_instalador.CANCELADO)

        self._instalar(instalar, frente=True)
        ventana = self._abrir()
        _click(ventana.btn_accion)
        frase = _("Instalación cancelada.")
        self.assertTrue(_esperar(
            lambda: ventana.txt_estado.GetValue() == _visible(frase)))
        self.assertNotIn("error", self.sonidos)
        self.assertEqual(ventana.btn_accion.GetLabel(), "&Reintentar")

    def test_p7_cerrar_durante_la_descarga_la_cancela(self):
        en_descarga = threading.Event()
        soltar = threading.Event()
        termino = threading.Event()
        visto = {}

        def instalar(aviso=None, cancelar=None, al_pedir_permiso=None):
            aviso(10)
            en_descarga.set()
            self.assertTrue(soltar.wait(5))
            visto["cancelar"] = cancelar()
            termino.set()
            return obs_instalador.Resultado(
                False, _("Instalación cancelada."), obs_instalador.CANCELADO)

        self._instalar(instalar, frente=True)
        ventana = self._abrir()
        _click(ventana.btn_accion)
        self.assertTrue(_esperar(en_descarga.is_set))
        self.assertFalse(ventana.cancelado.is_set())
        ventana.Close()
        wx.Yield()
        self.assertTrue(ventana.cerrado)
        self.assertTrue(ventana.cancelado.is_set())
        soltar.set()
        self.assertTrue(_esperar(termino.is_set))
        self.assertTrue(visto["cancelar"])
        self.assertNotIn("error", self.sonidos)

    def test_p7_cerrar_durante_la_instalacion_dice_el_resultado(self):
        en_instalacion = threading.Event()
        soltar = threading.Event()
        termino = threading.Event()

        def instalar(aviso=None, cancelar=None, al_pedir_permiso=None):
            al_pedir_permiso()
            en_instalacion.set()
            self.assertTrue(soltar.wait(5))
            termino.set()
            return obs_instalador.Resultado(
                True, _("OBS se instaló y su configuración quedó lista."),
                obs_instalador.INSTALADO)

        self._instalar(instalar, frente=True)
        self._asegurar()
        with mock.patch.object(
                instalar_obs, "anunciar_con_sonido") as avisar:
            ventana = self._abrir()
            _click(ventana.btn_accion)
            self.assertTrue(_esperar(en_instalacion.is_set))
            self.assertTrue(_esperar(lambda: not ventana.cancelado.is_set()))
            ventana.Close()
            wx.Yield()
            self.assertTrue(ventana.cerrado)
            soltar.set()
            self.assertTrue(_esperar(termino.is_set))
            self.assertTrue(_esperar(lambda: avisar.called))
        avisar.assert_called_once_with(
            _("OBS se instaló y su configuración quedó lista."), "listo")

    def test_p6_si_obs_no_responde_reintentar_solo_comprueba(self):
        intentos = []

        def asegurar(probar_conexion, al_anunciar=None, parada=None):
            intentos.append(1)
            if len(intentos) == 1:
                raise obs_cliente.ObsError("OBS no responde.")
            probar_conexion()
            return True

        self._asegurar(asegurar)
        parche_instalar = self._instalar(
            lambda aviso=None, cancelar=None, al_pedir_permiso=None:
            obs_instalador.Resultado(
                True, _("OBS se instaló y su configuración quedó lista."),
                obs_instalador.INSTALADO), frente=True)
        with mock.patch.object(obs_cliente, "mensaje_de_fallo_obs",
                               return_value="OBS no respondió.") as mensaje:
            ventana = self._abrir()
            _click(ventana.btn_accion)
            self.assertTrue(_esperar(
                lambda: ventana.txt_estado.GetValue() == "OBS no respondió."))
            mensaje.assert_called()
        self.assertTrue(ventana.btn_accion.IsShown())
        self.assertEqual(ventana.btn_accion.GetLabel(), "&Reintentar")
        self.assertIs(wx.Window.FindFocus(), ventana.btn_accion)
        self.assertIn("error", self.sonidos)
        _click(ventana.btn_accion)
        self.assertTrue(_esperar(
            lambda: ventana.txt_estado.GetValue()
            == _visible(_("OBS está instalado y responde. Falta crear los "
                          "perfiles, con la mejor configuración para este "
                          "equipo."))))
        self.assertEqual(len(intentos), 2)
        self.assertEqual(ventana.btn_accion.GetLabel(), "&Crear perfiles")
        parche_instalar.assert_called_once()


class TestGuyrapuAlFrente(unittest.TestCase):

    def test_con_la_ventana_real_del_frente(self):
        app_de_prueba()
        actual = ventana_al_frente.ventana_al_frente()
        esperado = actual is not None and actual.pid == os.getpid()
        self.assertEqual(
            ventana_al_frente.guyrapu_al_frente(), esperado)

    def test_otro_proceso_no_es_el_propio(self):
        ajena = SimpleNamespace(pid=os.getpid() + 1)
        with mock.patch.object(ventana_al_frente, "ventana_al_frente",
                               return_value=ajena):
            self.assertFalse(ventana_al_frente.guyrapu_al_frente())
        propia = SimpleNamespace(pid=os.getpid())
        with mock.patch.object(ventana_al_frente, "ventana_al_frente",
                               return_value=propia):
            self.assertTrue(ventana_al_frente.guyrapu_al_frente())


if __name__ == "__main__":
    unittest.main()
