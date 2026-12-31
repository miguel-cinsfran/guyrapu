# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pseudotraducción de los avisos y cuadros del envío al chat.

Sin ventanas: el cuadro va simulado y la API también. El mensaje de
error lo arma `guyrapu/youtube/youtube_api.py`: pasa tal cual, sin marcar.
"""

import time
import types
import unittest
from concurrent.futures import Future
from contextlib import contextmanager
from unittest import mock

import wx

from tests.pseudo_prueba import con_pseudo
from tests.ventanas_prueba import app_de_prueba, destruir
from guyrapu.capture import (
    chat_adicional, deteccion, mensajes_propios, mensajes_vistos)
from guyrapu.capture import programados
from guyrapu.capture.tiktok_escritura import ErrorEscritura, Motivo
from guyrapu.core import plataformas
from guyrapu.ui import chat_acciones, envio_redes, gui, gui_redactar
from guyrapu.ui import gui_envio_chat as envio
from guyrapu.ui.sesion_conectada import SesionConectada


class HttpError(Exception):
    """Doble con el nombre y la forma del HttpError de googleapiclient."""

    def __init__(self, status, motivos, texto="detalle interno"):
        super().__init__(texto)
        self.resp = types.SimpleNamespace(status=status)
        self.error_details = [{"reason": motivo} for motivo in motivos]


def _hilo_inmediato(objetivo, _nombre):
    hilo = mock.Mock()
    hilo.start.side_effect = lambda: objetivo()
    return hilo


class TestPseudoEnvioChat(unittest.TestCase):
    """Los textos propios salen marcados; el error ajeno pasa tal cual."""

    def test_mensaje_enviado_sale_marcado(self):
        frame = mock.Mock()
        frame.sesion.live_chat_id = "LCID"
        with con_pseudo():
            envio.enviar_live_redactado(frame, "hola")
        _accion, mensaje = frame._accion_api.call_args.args
        self.assertTrue(mensaje.startswith("[¡"), mensaje)

    def test_enviando_sale_marcado(self):
        frame = mock.Mock()
        captados = []
        with con_pseudo(), \
                mock.patch.object(gui, "anunciar", captados.append), \
                mock.patch.object(gui.diagnostico, "crear_hilo",
                                  side_effect=_hilo_inmediato), \
                mock.patch.object(gui, "credenciales"), \
                mock.patch.object(gui, "youtube_api"), \
                mock.patch.object(gui.wx, "CallAfter",
                                  side_effect=lambda f, *a: f(*a)):
            envio.accion_api(frame, mock.Mock(), "Mensaje enviado al chat")
        self.assertEqual(captados, ["[¡Enviando!]"])
        frame._api_ok.assert_called_once_with("Mensaje enviado al chat",
                                              "enviado")

    def test_error_de_api_cuadro_propio_y_mensaje_ajeno(self):
        frame = mock.Mock()
        captado = {}

        def caja(padre, mensaje, titulo, etiqueta_ok, *, icono=None):
            captado["mensaje"] = mensaje
            captado["titulo"] = titulo
            return gui.wx.ID_OK

        with con_pseudo(), \
                mock.patch.object(envio.confirmar, "avisar", caja), \
                mock.patch.object(gui._snd, "reproducir"), \
                mock.patch.object(gui, "anunciar"), \
                mock.patch.object(gui.youtube_api, "sesion_caducada",
                                  return_value=False), \
                mock.patch.object(gui.youtube_api, "mensaje_error_api",
                                  return_value="falla ajena"), \
                mock.patch("guyrapu.ui.gui_preferencias.ofrecer_iniciar_sesion",
                           return_value=False):
            envio.api_err(frame, RuntimeError("x"))
        self.assertTrue(captado["titulo"].startswith("[¡"), captado)
        self.assertEqual(captado["mensaje"], "falla ajena")

    def test_sesion_caducada_anuncia_el_mensaje_ajeno(self):
        frame = mock.Mock()
        captados = []
        with con_pseudo(), \
                mock.patch.object(gui.youtube_api, "sesion_caducada",
                                  return_value=True), \
                mock.patch.object(gui.youtube_api, "mensaje_error_api",
                                  return_value="sesión caducada"), \
                mock.patch.object(gui, "anunciar", captados.append), \
                mock.patch.object(gui._snd, "reproducir"), \
                mock.patch("guyrapu.ui.gui_preferencias.ofrecer_iniciar_sesion",
                           return_value=False):
            envio.api_err(frame, RuntimeError("x"))
        self.assertEqual(captados, ["sesión caducada"])
        frame._actualizar_estado_online.assert_called_once_with()

    def test_programados_detenidos_salen_marcados(self):
        for caducada in (True, False):
            with self.subTest(caducada=caducada):
                frame = mock.Mock()
                frame._config = {"programados_activo": True}
                captados = []
                with con_pseudo(), \
                        mock.patch.object(gui.youtube_api, "sesion_caducada",
                                          return_value=caducada), \
                        mock.patch.object(
                            gui, "anunciar_con_sonido",
                            lambda texto, sonido: captados.append(texto)):
                    envio.programado_fallo(frame, RuntimeError("x"))
                self.assertEqual(len(captados), 1)
                self.assertTrue(captados[0].startswith("[¡"), captados)
                self.assertFalse(frame._config["programados_activo"])

    def test_moderar_pregunta_titulo_y_aviso_salen_marcados(self):
        etiquetas = {300: "&Suspender", None: "&Ocultar"}
        for segundos in (300, None):
            with self.subTest(segundos=segundos):
                frame = mock.Mock()
                frame.sesion.live_chat_id = "LCID"
                captado = {}

                def caja(padre, mensaje, titulo, etiqueta_si, etiqueta_no,
                         **kwargs):
                    captado["mensaje"] = mensaje
                    captado["titulo"] = titulo
                    captado["etiqueta_si"] = etiqueta_si
                    captado["etiqueta_no"] = etiqueta_no
                    return True

                with con_pseudo(), \
                        mock.patch.object(envio.confirmar, "preguntar", caja):
                    envio.moderar(frame, "Ana", "CANAL", segundos)
                self.assertTrue(captado["mensaje"].startswith("[¡"),
                                captado)
                self.assertTrue(captado["titulo"].startswith("[¡"), captado)
                self.assertIn(etiquetas[segundos], captado["etiqueta_si"])
                self.assertIn("&Cancelar", captado["etiqueta_no"])
                _accion, ok = frame._accion_api.call_args.args
                self.assertTrue(ok.startswith("[¡"), ok)

    def test_moderar_con_no_no_actua(self):
        frame = mock.Mock()
        with mock.patch.object(envio.confirmar, "preguntar",
                               return_value=False):
            envio.moderar(frame, "Ana", "CANAL", 300)
        frame._accion_api.assert_not_called()

    def test_moderar_al_fallar_no_toca_el_cuadro(self):
        frame = mock.Mock()
        frame.sesion.live_chat_id = "LCID"
        frame._panel_redactar = mock.Mock()
        frame._api_err = lambda exc, texto="": envio.api_err(frame, exc, texto)
        captados = []
        with mock.patch.object(envio.confirmar, "preguntar",
                               return_value=True), \
                mock.patch.object(envio.confirmar, "avisar") as caja, \
                mock.patch.object(gui, "anunciar", captados.append), \
                mock.patch.object(gui._snd, "reproducir"), \
                mock.patch.object(gui.diagnostico, "crear_hilo",
                                  side_effect=_hilo_inmediato), \
                mock.patch.object(gui, "credenciales") as credenciales, \
                mock.patch.object(gui, "logger"), \
                mock.patch.object(gui.youtube_api, "ClienteYouTube",
                                  side_effect=RuntimeError("x")), \
                mock.patch.object(gui.youtube_api, "sesion_caducada",
                                  return_value=False), \
                mock.patch.object(gui.youtube_api, "mensaje_error_api",
                                  return_value="falla"), \
                mock.patch.object(gui.wx, "CallAfter",
                                  side_effect=lambda fn, *a: fn(*a)):
            credenciales.efectivas.return_value = {}
            envio.moderar(frame, "Ana", "CANAL", 300)
            llamada = frame._accion_api.call_args
            accion, mensaje_ok = llamada.args[:2]
            self.assertEqual(llamada.kwargs.get("sonido"), "moderacion")
            self.assertNotIn("texto", llamada.kwargs)
            envio.accion_api(frame, accion, mensaje_ok, "moderacion")
        frame._panel_redactar.devolver.assert_not_called()
        caja.assert_called_once()
        self.assertEqual(caja.call_args.args[1], "falla")
        self.assertEqual(captados, ["Enviando", "falla"])


class TestRespuestaDeComando(unittest.TestCase):
    """La respuesta de un comando al chat, en un hilo y sin avisos."""

    def _frame(self):
        frame = mock.Mock()
        frame.sesion.live_chat_id = "LCID"
        return frame

    def test_manda_el_texto_en_un_hilo(self):
        frame = self._frame()
        cliente = mock.Mock()
        cliente.token_actualizado.return_value = None
        with mock.patch.object(gui, "diagnostico") as diagnostico, \
                mock.patch.object(gui, "youtube_api") as api, \
                mock.patch.object(gui, "credenciales"):
            api.ClienteYouTube.return_value = cliente
            diagnostico.crear_hilo.side_effect = _hilo_inmediato
            envio.enviar_respuesta_chat(frame, "Hola")
        cliente.enviar_mensaje_live.assert_called_once_with("LCID", "Hola")
        diagnostico.crear_hilo.assert_called_once()

    def test_un_fallo_se_registra_y_no_se_anuncia(self):
        frame = self._frame()
        with mock.patch.object(gui, "diagnostico") as diagnostico, \
                mock.patch.object(gui, "youtube_api") as api, \
                mock.patch.object(gui, "credenciales"), \
                mock.patch.object(gui, "anunciar") as anunciar, \
                mock.patch.object(gui, "anunciar_con_sonido") as con_sonido, \
                mock.patch.object(gui, "logger") as logger:
            api.ClienteYouTube.side_effect = RuntimeError("x")
            api.sesion_caducada.return_value = False
            diagnostico.crear_hilo.side_effect = _hilo_inmediato
            envio.enviar_respuesta_chat(frame, "Hola")
        logger.warning.assert_called_once()
        anunciar.assert_not_called()
        con_sonido.assert_not_called()

    def test_p2_el_registro_de_la_respuesta_lleva_codigo_y_motivo(self):
        frame = self._frame()
        with mock.patch.object(gui, "diagnostico") as diagnostico, \
                mock.patch.object(gui, "youtube_api") as api, \
                mock.patch.object(gui, "credenciales"), \
                mock.patch.object(gui, "logger") as logger:
            api.ClienteYouTube.side_effect = HttpError(
                403, ["rateLimitExceeded"])
            api.sesion_caducada.return_value = False
            diagnostico.crear_hilo.side_effect = _hilo_inmediato
            envio.enviar_respuesta_chat(frame, "Hola")
        _formato, descripcion = logger.warning.call_args.args
        self.assertEqual(descripcion, "HttpError 403 rateLimitExceeded")

    def test_p2_el_registro_del_programado_lleva_codigo_y_motivo(self):
        frame = mock.Mock()
        frame._config = {"programados_activo": True}
        frame.sesion.live_chat_id = "LCID"
        frame.programador = programados.ProgramadorMensajes([{"texto": "Hola"}])
        with mock.patch.object(gui, "diagnostico") as diagnostico, \
                mock.patch.object(gui, "youtube_api") as api, \
                mock.patch.object(gui, "credenciales"), \
                mock.patch.object(gui.wx, "CallAfter"), \
                mock.patch.object(gui.time, "time", return_value=1000.0), \
                mock.patch.object(gui, "logger") as logger:
            api.ClienteYouTube.side_effect = HttpError(
                403, ["rateLimitExceeded"])
            api.sesion_caducada.return_value = False
            diagnostico.crear_hilo.side_effect = _hilo_inmediato
            envio.enviar_programado(frame, {"texto": "Hola"}, 1000.0)
        _formato, descripcion = logger.warning.call_args.args
        self.assertEqual(descripcion, "HttpError 403 rateLimitExceeded")


class _EventoEnter:
    def GetKeyCode(self):
        return wx.WXK_RETURN

    def ShiftDown(self):
        return False

    def Skip(self):
        pass


class _MarcoFalso:
    """Marco con los delegados reales de la ventana, sin construirla."""

    _enviar_live_redactado = gui.VentanaPrincipal._enviar_live_redactado
    _accion_api = gui.VentanaPrincipal._accion_api
    _api_ok = gui.VentanaPrincipal._api_ok
    _api_err = gui.VentanaPrincipal._api_err


class TestFalloDevuelveAlCuadro(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()
        cls.ventana = wx.Frame(None)

    @classmethod
    def tearDownClass(cls):
        destruir(cls.ventana)
        del cls.ventana
        del cls.app

    def _preparar(self):
        frame = _MarcoFalso()
        frame.sesion = SesionConectada(live_chat_id="LCID")
        frame._config = {}
        frame._actualizar_estado_online = mock.Mock()
        panel = gui_redactar.PanelRedactar(
            self.ventana, "&Mensaje:", 200, frame._enviar_live_redactado)
        self.addCleanup(panel.Destroy)
        frame._panel_redactar = panel
        return frame, panel

    @contextmanager
    def _entorno(self, frame, pendientes, anuncios, caducada, clientes,
                 ofrecer=None, caja=None):
        if caja is None:
            caja = mock.Mock()
        with mock.patch.object(gui, "diagnostico") as diagnostico, \
                mock.patch.object(gui, "credenciales") as credenciales, \
                mock.patch.object(gui, "logger"), \
                mock.patch.object(gui, "_snd") as snd, \
                mock.patch.object(gui, "anunciar", anuncios.append), \
                mock.patch.object(
                    gui.wx, "CallAfter",
                    side_effect=lambda fn, *a: pendientes.append((fn, a))), \
                mock.patch.object(gui.youtube_api, "ClienteYouTube",
                                  side_effect=clientes), \
                mock.patch.object(gui.youtube_api, "sesion_caducada",
                                  return_value=caducada), \
                mock.patch.object(gui.youtube_api, "mensaje_error_api",
                                  return_value="motivo de prueba"), \
                mock.patch.object(envio.confirmar, "avisar", caja), \
                mock.patch(
                    "guyrapu.ui.gui_preferencias.ofrecer_iniciar_sesion",
                    side_effect=ofrecer, return_value=False) as ofrecer_mock:
            diagnostico.crear_hilo.side_effect = _hilo_inmediato
            credenciales.efectivas.return_value = {}
            yield snd, caja, ofrecer_mock

    def _bombear(self, pendientes):
        while pendientes:
            fn, args = pendientes.pop(0)
            fn(*args)

    def test_fallo_comun_desde_enter_devuelve_el_texto_al_cuadro(self):
        frame, panel = self._preparar()
        pendientes, anuncios, captado = [], [], {}

        def caja(padre, mensaje, titulo, etiqueta_ok, *, icono=None):
            captado["mensaje"] = mensaje
            captado["texto_al_abrir"] = panel.texto.GetValue()
            return wx.ID_OK

        with self._entorno(frame, pendientes, anuncios, False,
                           [RuntimeError("x")], caja=caja) as (snd, _, _):
            panel.texto.SetValue("mensaje que falla")
            panel._on_char_hook(_EventoEnter())
            self.assertEqual(panel.texto.GetValue(), "")
            self._bombear(pendientes)
            snd.reproducir.assert_called_once_with("error")
        esperado = ("motivo de prueba. El texto volvió al cuadro "
                    "Mensaje para el chat.")
        self.assertEqual(panel.texto.GetValue(), "mensaje que falla")
        self.assertEqual(panel.texto.GetInsertionPoint(),
                         len("mensaje que falla"))
        self.assertEqual(captado["mensaje"], esperado)
        self.assertEqual(captado["texto_al_abrir"], "mensaje que falla")
        self.assertEqual(anuncios, ["Enviando", esperado])

    def test_fallo_de_sesion_devuelve_el_texto_antes_de_ofrecer_iniciar_sesion(self):
        frame, panel = self._preparar()
        pendientes, anuncios, visto = [], [], {}

        def ofrecer(padre, config):
            visto["texto"] = panel.texto.GetValue()
            return False

        with self._entorno(frame, pendientes, anuncios, True,
                           [RuntimeError("x")], ofrecer=ofrecer) as (snd, caja, _):
            panel.texto.SetValue("mensaje que falla")
            panel._on_enviar(None)
            self._bombear(pendientes)
            snd.reproducir.assert_called_once_with("error")
            caja.assert_not_called()
        esperado = ("motivo de prueba. El texto volvió al cuadro "
                    "Mensaje para el chat.")
        self.assertEqual(panel.texto.GetValue(), "mensaje que falla")
        self.assertEqual(visto["texto"], "mensaje que falla")
        self.assertEqual(anuncios, ["Enviando", esperado])
        frame._actualizar_estado_online.assert_called_once_with()

    def test_fallo_con_texto_nuevo_guarda_el_texto_sin_tocar_cuadro_ni_cursor(self):
        frame, panel = self._preparar()
        pendientes, anuncios, captado = [], [], {}

        def caja(padre, mensaje, titulo, etiqueta_ok, *, icono=None):
            captado["mensaje"] = mensaje
            captado["texto_al_abrir"] = panel.texto.GetValue()
            return wx.ID_OK

        with self._entorno(frame, pendientes, anuncios, False,
                           [RuntimeError("x")], caja=caja) as (snd, _, _):
            panel.texto.SetValue("mensaje que falla")
            panel._on_enviar(None)
            panel.texto.SetValue("nuevo")
            panel.texto.SetInsertionPoint(2)
            self._bombear(pendientes)
        self.assertEqual(panel.texto.GetValue(), "nuevo")
        self.assertEqual(panel.texto.GetInsertionPoint(), 2)
        esperado = ("motivo de prueba. El texto vuelve al cuadro cuando "
                    "envíes lo que estás escribiendo.")
        self.assertEqual(captado["mensaje"], esperado)
        self.assertEqual(captado["texto_al_abrir"], "nuevo")
        self.assertEqual(anuncios, ["Enviando", esperado])


class EscritorFalso:
    def __init__(self):
        self.preparado = 0
        self.llamadas = []
        self.error = None

    def preparar(self):
        self.preparado += 1

    def enviar(self, usuario, texto):
        self.llamadas.append((usuario, texto))
        futuro = Future()
        if self.error is None:
            futuro.set_result("id")
        else:
            futuro.set_exception(self.error)
        return futuro


class ClienteFalso:
    def __init__(self, error=None):
        self.error = error
        self.enviado = []

    def enviar_mensaje_live(self, lcid, texto):
        self.enviado.append((lcid, texto))
        if self.error is not None:
            raise self.error

    def token_actualizado(self):
        return None


class TestEnvioATodasLasRedes(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app_de_prueba()
        cls.ventana = wx.Frame(None)

    @classmethod
    def tearDownClass(cls):
        destruir(cls.ventana)
        del cls.ventana
        del cls.app

    def tearDown(self):
        mensajes_propios.reiniciar()
        mensajes_vistos.reiniciar()

    def _preparar(self, redes, *, es_tiktok=False, usuario="", propio=True,
                  motivos=None):
        frame = _MarcoFalso()
        frame.sesion = SesionConectada(
            live_chat_id="LCID", tipo_video=deteccion.LIVE,
            es_tiktok=es_tiktok, usuario_tiktok=usuario,
            conexion_propia=propio)
        frame._config = {}
        frame._conectado = True
        frame._actualizar_estado_online = mock.Mock()
        frame._aplicar_preferencias_en_caliente = mock.Mock()
        frame._sesion_api_disponible = lambda: True
        frame._sesion_destino = frame.sesion
        panel = gui_redactar.PanelRedactar(
            self.ventana, "&Mensaje:", 200, frame._enviar_live_redactado)
        self.addCleanup(panel.Destroy)
        frame._panel_redactar = panel
        if motivos is None:
            motivos = {red: "" for red in redes}
        maximos = {plataformas.YOUTUBE: 200, plataformas.TIKTOK: 150}
        panel.actualizar_redes(redes, motivos, maximos)
        return frame, panel

    @contextmanager
    def _entorno(self, escritor, cliente, pendientes, anuncios, *,
                 caducada=False, ofrecer=None, adicional=False,
                 hay_sesion=True, caja=None):
        avisos_ok = []
        avisos_old = []
        cajas = []
        temporizadores = []

        def caja_por_defecto(*args, **_kwargs):
            cajas.append(args)

        def una_vez(ventana, ms, funcion, *args):
            temporizadores.append((ventana, ms, funcion, args))
            return mock.Mock()

        with mock.patch.object(gui, "diagnostico") as diagnostico, \
                mock.patch.object(gui, "credenciales") as credenciales, \
                mock.patch.object(gui, "logger"), \
                mock.patch.object(gui, "_snd") as snd, \
                mock.patch.object(gui, "anunciar", anuncios.append), \
                mock.patch.object(
                    gui.wx, "CallAfter",
                    side_effect=lambda fn, *a: pendientes.append((fn, a))), \
                mock.patch.object(gui.youtube_api, "ClienteYouTube",
                                  return_value=cliente), \
                mock.patch.object(gui.youtube_api, "sesion_caducada",
                                  return_value=caducada), \
                mock.patch.object(gui.youtube_api, "mensaje_error_api",
                                  return_value="motivo de prueba"), \
                mock.patch.object(gui.youtube_api, "google_disponible",
                                  return_value=True), \
                mock.patch.object(
                    envio_redes, "avisar",
                    side_effect=lambda texto, sonido=None: avisos_ok.append(
                        (texto, sonido))), \
                mock.patch.object(
                    envio, "avisar",
                    side_effect=lambda texto, sonido=None: avisos_old.append(
                        (texto, sonido))), \
                mock.patch.object(
                    envio_redes.confirmar, "avisar",
                    side_effect=caja if caja is not None else caja_por_defecto), \
                mock.patch.object(envio_redes.chat_adicional, "usuario",
                                  return_value="pepe"), \
                mock.patch.object(chat_adicional, "activo",
                                  return_value=adicional), \
                mock.patch("guyrapu.capture.tiktok_sesion.hay_sesion",
                           return_value=hay_sesion), \
                mock.patch("guyrapu.capture.tiktok_sesion.usuario",
                           return_value=""), \
                mock.patch("guyrapu.capture.tiktok_escritura.compartido",
                           return_value=escritor), \
                mock.patch("guyrapu.ui.temporizador.una_vez",
                           side_effect=una_vez), \
                mock.patch(
                    "guyrapu.ui.gui_preferencias.ofrecer_iniciar_sesion",
                    side_effect=ofrecer or (lambda *a: False)) as ofrecer_mock:
            diagnostico.crear_hilo.side_effect = _hilo_inmediato
            credenciales.efectivas.return_value = {}
            yield types.SimpleNamespace(
                snd=snd, cajas=cajas, avisos_ok=avisos_ok,
                avisos_old=avisos_old, cred=credenciales,
                ofrecer=ofrecer_mock, temporizadores=temporizadores)

    def _enter(self, panel, pendientes, texto="hola"):
        panel.texto.SetValue(texto)
        panel._on_char_hook(_EventoEnter())
        self._bombear(pendientes)

    def _bombear(self, pendientes):
        while pendientes:
            fn, args = pendientes.pop(0)
            fn(*args)

    def _vencer(self, temporizadores, indice=0):
        _ventana, ms, funcion, args = temporizadores[indice]
        self.assertEqual(ms, 15000)
        funcion(*args)

    def test_p1_en_un_directo_de_tiktok_escribe_en_ese_directo(self):
        frame, panel = self._preparar(
            (plataformas.TIKTOK,), es_tiktok=True, usuario="pepe")
        escritor, cliente = EscritorFalso(), ClienteFalso()
        pendientes, anuncios = [], []
        with self._entorno(escritor, cliente, pendientes, anuncios) as rec:
            self._enter(panel, pendientes)
        self.assertEqual(escritor.llamadas, [("pepe", "hola")])
        self.assertEqual(cliente.enviado, [])
        self.assertEqual(rec.avisos_ok, [
            ("Mensaje enviado a TikTok.", "enviado")])
        self.assertEqual(anuncios, ["Enviando"])

    def test_p3_directo_ajeno_con_adicional_escribe_en_el_que_se_ve(self):
        frame, panel = self._preparar(
            (plataformas.YOUTUBE,), es_tiktok=False, propio=False)
        escritor, cliente = EscritorFalso(), ClienteFalso()
        pendientes, anuncios = [], []
        with self._entorno(escritor, cliente, pendientes, anuncios,
                           adicional=True) as rec:
            envio_redes.refrescar(frame)
            self.assertFalse(panel.envio.IsShown())
            self.assertEqual(panel.redes_elegidas(),
                             (plataformas.YOUTUBE,))
            self._enter(panel, pendientes)
        self.assertEqual(cliente.enviado, [("LCID", "hola")])
        self.assertEqual(escritor.llamadas, [])
        self.assertEqual(rec.avisos_old, [
            ("Mensaje enviado al chat", "enviado")])

    def test_p4_y_p5_a_las_dos_bien_y_un_solo_aviso(self):
        frame, panel = self._preparar(
            (plataformas.YOUTUBE, plataformas.TIKTOK), propio=True)
        escritor, cliente = EscritorFalso(), ClienteFalso()
        pendientes, anuncios = [], []
        with self._entorno(escritor, cliente, pendientes, anuncios,
                           adicional=True) as rec:
            self._enter(panel, pendientes)
            self.assertEqual(rec.avisos_ok, [
                ("Mensaje enviado a YouTube y TikTok.", "enviado")])
            self.assertEqual(cliente.enviado, [("LCID", "hola")])
            self.assertEqual(escritor.llamadas, [("pepe", "hola")])
            self.assertEqual(anuncios, ["Enviando"])
            self.assertTrue(mensajes_propios.es_propio(
                "UID", "hola", lambda: "UID", time.monotonic()))

    def test_p4_falla_tiktok_avisa_y_devuelve_con_ese_destino(self):
        frame, panel = self._preparar(
            (plataformas.YOUTUBE, plataformas.TIKTOK), propio=True)
        escritor, cliente = EscritorFalso(), ClienteFalso()
        escritor.error = ErrorEscritura(Motivo.RECHAZADO, "texto")
        pendientes, anuncios = [], []
        with self._entorno(escritor, cliente, pendientes, anuncios,
                           adicional=True) as rec:
            self._enter(panel, pendientes)
            esperado = (
                "Mensaje enviado a YouTube. TikTok: TikTok rechazó el "
                "mensaje: texto. El texto volvió al cuadro Mensaje para "
                "TikTok.")
            self.assertEqual(rec.avisos_ok, [])
            self.assertEqual(anuncios, ["Enviando", esperado])
            self.assertEqual(rec.cajas[-1][1], esperado)
            self.assertEqual(rec.cajas[-1][2],
                             "Error al enviar el mensaje")
            rec.snd.reproducir.assert_called_once_with("error")
            self.assertEqual(panel.texto.GetValue(), "hola")
            self.assertEqual(panel.envio.GetSelection(), 2)
            self.assertEqual(panel.texto.GetName(), "Mensaje para TikTok")
            self.assertEqual(panel.redes_elegidas(),
                             (plataformas.TIKTOK,))
            pendientes.clear()
            anuncios.clear()
            rec.cajas.clear()
            rec.avisos_ok.clear()
            escritor.error = None
            escritor.llamadas.clear()
            cliente.enviado.clear()
            self._enter(panel, pendientes)
            self.assertEqual(cliente.enviado, [])
            self.assertEqual(escritor.llamadas, [("pepe", "hola")])
            self.assertEqual(panel.envio.GetSelection(), 0)
            self.assertEqual(panel.texto.GetName(),
                             "Mensaje para todas las redes")
            self.assertEqual(rec.avisos_ok, [
                ("Mensaje enviado a TikTok.", "enviado")])

    def test_p5_falla_youtube_el_siguiente_vuelve_al_destino_anterior(self):
        frame, panel = self._preparar(
            (plataformas.YOUTUBE, plataformas.TIKTOK), propio=True)
        escritor = EscritorFalso()
        cliente = ClienteFalso(RuntimeError("x"))
        pendientes, anuncios = [], []
        with self._entorno(escritor, cliente, pendientes, anuncios,
                           adicional=True) as rec:
            self._enter(panel, pendientes)
            esperado = (
                "Mensaje enviado a TikTok. YouTube: motivo de prueba. "
                "El texto volvió al cuadro Mensaje para YouTube.")
            self.assertEqual(rec.cajas[-1][1], esperado)
            self.assertEqual(rec.cajas[-1][1].count("Mensaje enviado"), 1)
            self.assertEqual(panel.envio.GetSelection(), 1)
            self.assertEqual(panel.redes_elegidas(),
                             (plataformas.YOUTUBE,))
            self.assertFalse(mensajes_propios.es_propio(
                "UID", "hola", lambda: "UID", time.monotonic()))
            pendientes.clear()
            cliente.error = None
            cliente.enviado.clear()
            escritor.llamadas.clear()
            self._enter(panel, pendientes)
            self.assertEqual(cliente.enviado, [("LCID", "hola")])
            self.assertEqual(escritor.llamadas, [])
            self.assertEqual(panel.envio.GetSelection(), 0)
            pendientes.clear()
            cliente.enviado.clear()
            escritor.llamadas.clear()
            self._enter(panel, pendientes, texto="otra")
            self.assertEqual(cliente.enviado, [("LCID", "otra")])
            self.assertEqual(escritor.llamadas, [("pepe", "otra")])

    def test_p4_si_fallan_todas_devuelve_sin_cambiar_el_destino(self):
        frame, panel = self._preparar(
            (plataformas.YOUTUBE, plataformas.TIKTOK), propio=True)
        escritor = EscritorFalso()
        escritor.error = ErrorEscritura(Motivo.RECHAZADO, "texto")
        cliente = ClienteFalso(RuntimeError("x"))
        pendientes, anuncios = [], []
        with self._entorno(escritor, cliente, pendientes, anuncios,
                           adicional=True) as rec:
            self._enter(panel, pendientes)
            mensaje = rec.cajas[-1][1]
            self.assertNotIn("Mensaje enviado a", mensaje)
            self.assertIn("YouTube: motivo de prueba", mensaje)
            self.assertIn("TikTok: TikTok rechazó el mensaje: texto", mensaje)
            self.assertTrue(mensaje.endswith(
                "El texto volvió al cuadro Mensaje para todas las redes."))
            self.assertEqual(panel.envio.GetSelection(), 0)
            self.assertEqual(panel.texto.GetValue(), "hola")
            self.assertEqual(len(cliente.enviado), 1)
            self.assertEqual(len(escritor.llamadas), 1)

    def test_p4_tiktok_no_confirma_y_cuenta_su_motivo(self):
        frame, panel = self._preparar(
            (plataformas.YOUTUBE, plataformas.TIKTOK), propio=True)
        escritor = EscritorFalso()
        escritor.error = ErrorEscritura(Motivo.NO_CONFIRMO)
        cliente = ClienteFalso()
        pendientes, anuncios = [], []
        with self._entorno(escritor, cliente, pendientes, anuncios,
                           adicional=True) as rec:
            self._enter(panel, pendientes)
            mensaje = rec.cajas[-1][1]
            self.assertTrue(mensaje.startswith(
                "Mensaje enviado a YouTube. TikTok: TikTok no confirmó el "
                "mensaje."))
            self.assertIn("Comprueba si está en el chat antes", mensaje)

    def test_p4_sesion_de_youtube_vencida_ofrece_iniciarla_despues_del_cuadro(self):
        frame, panel = self._preparar(
            (plataformas.YOUTUBE, plataformas.TIKTOK), propio=True)
        escritor = EscritorFalso()
        cliente = ClienteFalso(RuntimeError("x"))
        pendientes, anuncios, orden = [], [], []

        def caja(*args, **_kwargs):
            orden.append("cuadro")

        def ofrecer(padre, config):
            orden.append("ofrecer")
            return False

        with self._entorno(escritor, cliente, pendientes, anuncios,
                           caducada=True, ofrecer=ofrecer,
                           caja=caja, adicional=True) as rec:
            self._enter(panel, pendientes)
            rec.cred.cerrar_sesion.assert_called_once_with()
            self.assertEqual(orden, ["cuadro", "ofrecer"])
            frame._actualizar_estado_online.assert_called_once_with()
            rec.snd.reproducir.assert_called_once_with("error")
            rec.ofrecer.assert_called_once_with(frame, frame._config)
            self.assertIn("YouTube: motivo de prueba", anuncios[-1])

    def test_p7_todas_las_redes_usa_las_que_se_pueden(self):
        frame, panel = self._preparar(
            (plataformas.YOUTUBE, plataformas.TIKTOK), propio=True)
        escritor, cliente = EscritorFalso(), ClienteFalso()
        pendientes, anuncios = [], []
        with self._entorno(escritor, cliente, pendientes, anuncios,
                           hay_sesion=False) as rec:
            self._enter(panel, pendientes)
        self.assertEqual(cliente.enviado, [("LCID", "hola")])
        self.assertEqual(escritor.llamadas, [])
        self.assertEqual(rec.avisos_old, [
            ("Mensaje enviado al chat", "enviado")])

    def test_p6_responder_a_tiktok_manda_solo_a_tiktok(self):
        frame, panel = self._preparar(
            (plataformas.YOUTUBE, plataformas.TIKTOK), propio=True)
        escritor, cliente = EscritorFalso(), ClienteFalso()
        pendientes, anuncios = [], []
        with self._entorno(escritor, cliente, pendientes, anuncios,
                           adicional=True):
            acciones = chat_acciones.AccionesChat(
                mock.Mock(), mock.Mock(), mock.Mock(), {}, lambda: None,
                frame)
            acciones._responder_autor("Ana", plataformas.TIKTOK)
            self._bombear(pendientes)
            panel.texto.SetValue("@Ana hola")
            panel._on_char_hook(_EventoEnter())
            self._bombear(pendientes)
        self.assertEqual(escritor.llamadas, [("pepe", "@Ana hola")])
        self.assertEqual(cliente.enviado, [])
        self.assertEqual(panel.envio.GetSelection(), 0)

    def test_p5_falla_solo_tiktok_elegido_y_reintenta_en_tiktok(self):
        frame, panel = self._preparar(
            (plataformas.YOUTUBE, plataformas.TIKTOK), propio=True)
        panel.envio.SetSelection(2)
        panel._on_elegir_destino(None)
        escritor = EscritorFalso()
        escritor.error = ErrorEscritura(Motivo.RECHAZADO, "texto")
        cliente = ClienteFalso()
        pendientes, anuncios = [], []
        with self._entorno(escritor, cliente, pendientes, anuncios,
                           adicional=True) as rec:
            self._enter(panel, pendientes)
            esperado = (
                "TikTok: TikTok rechazó el mensaje: texto. El texto volvió "
                "al cuadro Mensaje para TikTok.")
            self.assertEqual(rec.cajas[-1][1], esperado)
            self.assertEqual(panel.envio.GetSelection(), 2)
            self.assertEqual(panel.redes_elegidas(),
                             (plataformas.TIKTOK,))
            self.assertEqual(panel.texto.GetValue(), "hola")
            escritor.error = None
            escritor.llamadas.clear()
            rec.avisos_ok.clear()
            pendientes.clear()
            self._enter(panel, pendientes)
            self.assertEqual(escritor.llamadas, [("pepe", "hola")])
            self.assertEqual(cliente.enviado, [])
            self.assertEqual(rec.avisos_ok, [
                ("Mensaje enviado a TikTok.", "enviado")])

    def test_p5_api_err_con_un_solo_destino_devuelve_con_youtube(self):
        frame, panel = self._preparar(
            (plataformas.YOUTUBE, plataformas.TIKTOK), propio=True)
        escritor = EscritorFalso()
        cliente = ClienteFalso(RuntimeError("x"))
        pendientes, anuncios = [], []
        with self._entorno(escritor, cliente, pendientes, anuncios,
                           adicional=True, hay_sesion=False) as rec:
            self._enter(panel, pendientes)
            self.assertEqual(panel.envio.GetSelection(), 1)
            self.assertEqual(panel.redes_elegidas(),
                             (plataformas.YOUTUBE,))
            self.assertIn("motivo de prueba. El texto volvió al cuadro Mensaje para YouTube.",
                          rec.cajas[-1][1])
            self.assertEqual(panel.texto.GetValue(), "hola")
            cliente.error = None
            cliente.enviado.clear()
            pendientes.clear()
            panel._on_char_hook(_EventoEnter())
            self._bombear(pendientes)
            self.assertEqual(cliente.enviado, [("LCID", "hola")])
            self.assertEqual(escritor.llamadas, [])
            self.assertEqual(panel.envio.GetSelection(), 0)

    def test_p1_si_tiktok_no_muestra_el_mensaje_avisa_al_vencer(self):
        frame, panel = self._preparar(
            (plataformas.TIKTOK,), es_tiktok=True, usuario="pepe")
        escritor, cliente = EscritorFalso(), ClienteFalso()
        pendientes, anuncios = [], []
        reloj = [100.0]
        with self._entorno(escritor, cliente, pendientes, anuncios) as rec, \
                mock.patch.object(envio_redes.time, "monotonic",
                                  side_effect=lambda: reloj[0]), \
                mock.patch("guyrapu.capture.tiktok_sesion.identificador",
                           return_value="UID"):
            self._enter(panel, pendientes)
            self.assertEqual(rec.avisos_ok, [
                ("Mensaje enviado a TikTok.", "enviado")])
            self.assertEqual(len(rec.temporizadores), 1)
            reloj[0] += 15.0
            self._vencer(rec.temporizadores)
        self.assertEqual(rec.avisos_ok, [
            ("Mensaje enviado a TikTok.", "enviado"),
            ("Tu mensaje no apareció en el chat de TikTok. "
             "Puede que los demás no lo vean.", "aviso")])
        self.assertEqual(anuncios, ["Enviando"])

    def test_p3_avisa_una_vez_por_conexion_y_se_reinicia_al_aparecer(self):
        frame, panel = self._preparar(
            (plataformas.TIKTOK,), es_tiktok=True, usuario="pepe")
        escritor, cliente = EscritorFalso(), ClienteFalso()
        pendientes, anuncios = [], []
        reloj = [100.0]
        with self._entorno(escritor, cliente, pendientes, anuncios) as rec, \
                mock.patch.object(envio_redes.time, "monotonic",
                                  side_effect=lambda: reloj[0]), \
                mock.patch("guyrapu.capture.tiktok_sesion.identificador",
                           return_value="UID"):
            self._enter(panel, pendientes, texto="uno")
            reloj[0] += 15.0
            self._vencer(rec.temporizadores, 0)
            self._enter(panel, pendientes, texto="dos")
            reloj[0] += 15.0
            self._vencer(rec.temporizadores, 1)
            self.assertEqual(len([a for a in rec.avisos_ok
                                  if a[1] == "aviso"]), 1)
            self.assertFalse(mensajes_propios.es_propio(
                "UID", "uno", lambda: "UID", reloj[0]))
            self._enter(panel, pendientes, texto="tres")
            reloj[0] += 15.0
            self._vencer(rec.temporizadores, 2)
        self.assertEqual(len([a for a in rec.avisos_ok
                              if a[1] == "aviso"]), 2)

    def test_p4_no_avisa_si_no_se_sabe_el_identificador(self):
        frame, panel = self._preparar(
            (plataformas.TIKTOK,), es_tiktok=True, usuario="pepe")
        escritor, cliente = EscritorFalso(), ClienteFalso()
        pendientes, anuncios = [], []
        reloj = [100.0]
        with self._entorno(escritor, cliente, pendientes, anuncios) as rec, \
                mock.patch.object(envio_redes.time, "monotonic",
                                  side_effect=lambda: reloj[0]), \
                mock.patch("guyrapu.capture.tiktok_sesion.identificador",
                           return_value=""):
            self._enter(panel, pendientes)
            reloj[0] += 15.0
            self._vencer(rec.temporizadores, 0)
        self.assertEqual(rec.avisos_ok, [
            ("Mensaje enviado a TikTok.", "enviado")])

    def test_p4_no_avisa_si_el_envio_fallo(self):
        frame, panel = self._preparar(
            (plataformas.TIKTOK,), es_tiktok=True, usuario="pepe")
        escritor = EscritorFalso()
        escritor.error = ErrorEscritura(Motivo.RECHAZADO, "texto")
        cliente = ClienteFalso()
        pendientes, anuncios = [], []
        with self._entorno(escritor, cliente, pendientes, anuncios) as rec:
            self._enter(panel, pendientes)
        self.assertEqual(rec.temporizadores, [])
        self.assertEqual([a for a in rec.avisos_ok if a[1] == "aviso"], [])

    def test_p4_olvida_el_envio_anotado_si_tiktok_falla(self):
        frame, panel = self._preparar(
            (plataformas.TIKTOK,), es_tiktok=True, usuario="pepe")
        escritor = EscritorFalso()
        escritor.error = ErrorEscritura(Motivo.RECHAZADO, "texto")
        cliente = ClienteFalso()
        pendientes, anuncios = [], []
        with self._entorno(escritor, cliente, pendientes, anuncios):
            self._enter(panel, pendientes)
        self.assertFalse(mensajes_vistos.hay_pendientes())

    def test_p4_no_avisa_si_se_desconecta_antes_del_plazo(self):
        frame, panel = self._preparar(
            (plataformas.TIKTOK,), es_tiktok=True, usuario="pepe")
        escritor, cliente = EscritorFalso(), ClienteFalso()
        pendientes, anuncios = [], []
        reloj = [100.0]
        with self._entorno(escritor, cliente, pendientes, anuncios) as rec, \
                mock.patch.object(envio_redes.time, "monotonic",
                                  side_effect=lambda: reloj[0]), \
                mock.patch("guyrapu.capture.tiktok_sesion.identificador",
                           return_value="UID"):
            self._enter(panel, pendientes)
            frame._conectado = False
            reloj[0] += 15.0
            self._vencer(rec.temporizadores, 0)
        self.assertEqual(rec.avisos_ok, [
            ("Mensaje enviado a TikTok.", "enviado")])

    def test_p4_no_avisa_si_cambia_de_directo_y_vuelve_a_poder_avisar(self):
        for cambio in ("sesion", "usuario"):
            with self.subTest(cambio=cambio):
                mensajes_propios.reiniciar()
                mensajes_vistos.reiniciar()
                frame, panel = self._preparar(
                    (plataformas.TIKTOK,), es_tiktok=True, usuario="pepe")
                escritor, cliente = EscritorFalso(), ClienteFalso()
                pendientes, anuncios = [], []
                reloj = [100.0]
                with self._entorno(
                        escritor, cliente, pendientes, anuncios) as rec, \
                        mock.patch.object(
                            envio_redes.time, "monotonic",
                            side_effect=lambda: reloj[0]), \
                        mock.patch(
                            "guyrapu.capture.tiktok_sesion.identificador",
                            return_value="UID"):
                    self._enter(panel, pendientes, texto="uno")
                    if cambio == "sesion":
                        frame.sesion = SesionConectada(
                            live_chat_id="LCID", tipo_video=deteccion.LIVE,
                            es_tiktok=True, usuario_tiktok="pepe",
                            conexion_propia=True)
                    else:
                        frame.sesion.usuario_tiktok = "otro"
                    reloj[0] += 15.0
                    self._vencer(rec.temporizadores, 0)
                    self.assertEqual(rec.avisos_ok, [
                        ("Mensaje enviado a TikTok.", "enviado")])
                    self._enter(panel, pendientes, texto="dos")
                    reloj[0] += 15.0
                    self._vencer(rec.temporizadores, 1)
                self.assertEqual(rec.avisos_ok, [
                    ("Mensaje enviado a TikTok.", "enviado"),
                    ("Mensaje enviado a TikTok.", "enviado"),
                    ("Tu mensaje no apareció en el chat de TikTok. "
                     "Puede que los demás no lo vean.", "aviso")])

    def test_p2_un_comentario_propio_antes_de_la_respuesta_no_avisa(self):
        frame, panel = self._preparar(
            (plataformas.TIKTOK,), es_tiktok=True, usuario="pepe")
        escritor, cliente = EscritorFalso(), ClienteFalso()
        pendientes, anuncios = [], []
        reloj = [100.0]
        with self._entorno(escritor, cliente, pendientes, anuncios) as rec, \
                mock.patch.object(envio_redes.time, "monotonic",
                                  side_effect=lambda: reloj[0]), \
                mock.patch("guyrapu.capture.tiktok_sesion.identificador",
                           return_value="UID"):
            panel.texto.SetValue("hola")
            panel._on_char_hook(_EventoEnter())
            self.assertFalse(mensajes_propios.es_propio(
                "UID", "otro texto", lambda: "UID", reloj[0]))
            self._bombear(pendientes)
            reloj[0] += 15.0
            self._vencer(rec.temporizadores, 0)
        self.assertEqual(rec.avisos_ok, [
            ("Mensaje enviado a TikTok.", "enviado")])


class TestProgramadoFalloPasajero(unittest.TestCase):
    def _frame(self):
        frame = mock.Mock()
        frame._config = {"programados_activo": True}
        frame.sesion.live_chat_id = "LCID"
        mensaje = {"texto": "Hola", "activo": True, "minutos_min": 10,
                   "minutos_max": 10, "proximo": 900.0}
        frame.programador = programados.ProgramadorMensajes([mensaje])
        frame.programador.en_curso = True
        return frame, mensaje

    def _fallo(self, frame, exc, mensaje, caducada=False, ahora=1000.0):
        with mock.patch.object(gui.time, "time", return_value=ahora), \
                mock.patch.object(gui.youtube_api, "sesion_caducada",
                                  return_value=caducada):
            envio.programado_fallo(frame, exc, mensaje)

    def test_p4_fallo_pasajero_reintenta_en_un_minuto_con_sonido_de_espera(self):
        frame, mensaje = self._frame()
        captados = []
        with mock.patch.object(gui, "anunciar_con_sonido",
                               lambda texto, sonido: captados.append((texto, sonido))), \
                mock.patch.object(gui, "diagnostico") as diagnostico, \
                mock.patch.object(gui, "youtube_api") as api, \
                mock.patch.object(gui, "credenciales"), \
                mock.patch.object(gui.wx, "CallAfter",
                                  side_effect=lambda fn, *a: fn(*a)), \
                mock.patch.object(gui.time, "time", return_value=1000.0), \
                mock.patch.object(gui, "logger"):
            api.ClienteYouTube.side_effect = HttpError(503, ["backendError"])
            api.sesion_caducada.return_value = False
            diagnostico.crear_hilo.side_effect = _hilo_inmediato
            envio.enviar_programado(frame, mensaje, 1000.0)
        self.assertTrue(frame._config["programados_activo"])
        self.assertFalse(frame.programador.en_curso)
        self.assertEqual(mensaje["proximo"], 1060.0)
        self.assertEqual(captados, [(
            "No se pudo enviar el mensaje automático. "
            "Se vuelve a intentar en un minuto.", "espera")])

    def test_p5_tres_fallos_pasajeros_seguidos_apagan_con_aviso(self):
        frame, mensaje = self._frame()
        exc = HttpError(503, ["backendError"])
        captados = []
        with mock.patch.object(gui, "anunciar_con_sonido",
                               lambda texto, sonido: captados.append((texto, sonido))):
            for intento in range(3):
                frame.programador.empezar_envio()
                self._fallo(frame, exc, mensaje, ahora=1000.0 + intento * 60)
        self.assertFalse(frame._config["programados_activo"])
        self.assertEqual(captados, [
            ("No se pudo enviar el mensaje automático. "
             "Se vuelve a intentar en un minuto.", "espera"),
            ("No se pudo enviar el mensaje automático. "
             "Se vuelve a intentar en un minuto.", "espera"),
            ("Los mensajes automáticos se detuvieron por un error del servicio.",
             "aviso"),
        ])

    def test_p5_un_envio_que_sale_bien_vuelve_la_cuenta_a_cero(self):
        frame, mensaje = self._frame()
        exc = HttpError(503, ["backendError"])
        with mock.patch.object(gui, "anunciar_con_sonido"), \
                mock.patch.object(gui.time, "time", return_value=1000.0), \
                mock.patch.object(gui.random, "randint", return_value=0):
            for _ in range(2):
                frame.programador.empezar_envio()
                self._fallo(frame, exc, mensaje)
            envio.programado_enviado(frame, mensaje)
            self.assertEqual(frame.programador.fallos_pasajeros, 0)
            for _ in range(2):
                frame.programador.empezar_envio()
                self._fallo(frame, exc, mensaje)
        self.assertTrue(frame._config["programados_activo"])

    def test_p6_fallo_no_pasajero_apaga_con_su_anuncio_y_aviso(self):
        casos = (
            (True, "Los mensajes automáticos se detuvieron porque la sesión "
                   "de YouTube caducó."),
            (False, "Los mensajes automáticos se detuvieron por un error del "
                    "servicio."),
        )
        for caducada, frase in casos:
            with self.subTest(caducada=caducada):
                frame, mensaje = self._frame()
                captados = []
                with mock.patch.object(
                        gui, "anunciar_con_sonido",
                        lambda texto, sonido: captados.append((texto, sonido))):
                    self._fallo(frame, RuntimeError("rateLimitExceeded"),
                                mensaje, caducada=caducada)
                self.assertFalse(frame._config["programados_activo"])
                self.assertFalse(frame.programador.en_curso)
                self.assertEqual(captados, [(frase, "aviso")])


if __name__ == "__main__":
    unittest.main()
