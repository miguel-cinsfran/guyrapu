# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Inicio de sesión de YouTube desde una ventana, con dobles y sin ventanas."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.ui import sesion_youtube
from guyrapu.youtube import credenciales
from tests.rutas_temporales import redirigir_rutas

TOKEN = '{"refresh_token": "x"}'


class VentanaFalsa:
    """Ventana mínima: conoce su vida y anota sus manejadores de destrucción."""

    def __init__(self):
        self.viva = True
        self.manejadores = []

    def Bind(self, _evento, manejador):
        self.manejadores.append(manejador)

    def __bool__(self):
        return self.viva

    def destruir(self):
        self.viva = False
        evento = mock.Mock()
        evento.GetEventObject.return_value = self
        for manejador in list(self.manejadores):
            manejador(evento)


class EsperaFalsa:
    instancias = []

    def __init__(self, ventana):
        self.ventana = ventana
        self.empezada = False
        self.terminada = "sin terminar"
        EsperaFalsa.instancias.append(self)

    def empezar(self):
        self.empezada = True

    def terminar(self, sonido):
        self.terminada = sonido


class TestSesionYouTube(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._rutas = redirigir_rutas(Path(self._tmp.name))
        self._rutas.__enter__()
        self.addCleanup(self._rutas.__exit__, None, None, None)
        EsperaFalsa.instancias = []
        parche = mock.patch.object(
            sesion_youtube, "EsperaSonora", EsperaFalsa)
        parche.start()
        self.addCleanup(parche.stop)
        self.ventana = VentanaFalsa()
        self.cambios = []
        self.sesion = sesion_youtube.SesionYouTube(
            self.ventana, lambda: self.cambios.append(True))

    def _red(self, iniciar=None, correr=False, bibliotecas=True):
        hilo = mock.Mock()
        self._objetivo = None

        def crear_hilo(target, nombre):
            self._objetivo = target
            if correr:
                hilo.start.side_effect = target
            return hilo

        if iniciar is None:
            def iniciar(_cid, _secreto):
                return TOKEN
        self._parches = [
            mock.patch.object(
                sesion_youtube.diagnostico, "crear_hilo",
                side_effect=crear_hilo),
            mock.patch.object(
                sesion_youtube.youtube_api, "iniciar_sesion",
                side_effect=iniciar),
            mock.patch.object(
                sesion_youtube.youtube_api, "google_disponible",
                return_value=bibliotecas),
            mock.patch.object(
                sesion_youtube.wx, "CallAfter",
                side_effect=lambda f, *a: f(*a)),
            mock.patch.object(sesion_youtube, "anunciar"),
            mock.patch.object(sesion_youtube, "avisar"),
            mock.patch.object(sesion_youtube.confirmar, "avisar"),
            mock.patch.object(sesion_youtube._snd, "reproducir"),
            mock.patch.object(credenciales, "guardar_campo"),
        ]
        iniciados = []
        for parche in self._parches:
            iniciados.append(parche.start())
            self.addCleanup(parche.stop)
        self.crear, self.login, _disponible, _call, self.anunciar, \
            self.avisar, self.confirmar, self.sonar, self.guardar = iniciados
        return hilo

    def test_iniciar_con_cliente_propio_sigue_el_mismo_camino_que_preferencias(
            self):
        self._red(correr=True)
        self.sesion.iniciar("ID", "SECRETO")
        self.login.assert_called_once_with("ID", "SECRETO")
        self.crear.assert_called_once()
        self.assertEqual(self.crear.call_args.args[1], "OAuthLogin")
        self.guardar.assert_called_once_with("token", TOKEN)
        self.assertTrue(EsperaFalsa.instancias[0].empezada)
        self.assertEqual(EsperaFalsa.instancias[0].terminada, None)
        self.assertEqual(self.cambios, [True, True])
        self.avisar.assert_called_once_with(
            "Sesión iniciada correctamente.", "conectado")
        self.anunciar.assert_called_once_with(
            "Abriendo el navegador para iniciar sesión. Autoriza y vuelve "
            "aquí.")
        self.sonar.assert_not_called()
        self.confirmar.assert_not_called()
        self.assertFalse(self.sesion.en_curso)

    def test_sin_cliente_usa_el_cliente_de_la_app(self):
        self._red(correr=True)
        with mock.patch.object(
                sesion_youtube.credenciales, "efectivas",
                return_value={"oauth_client_id": "ID-APP",
                              "oauth_client_secret": "SEC-APP"}):
            self.sesion.iniciar()
        self.login.assert_called_once_with("ID-APP", "SEC-APP")

    def test_sin_ningun_cliente_avisa_faltan_datos_y_no_inicia(self):
        self._red()
        with mock.patch.object(
                sesion_youtube.credenciales, "efectivas", return_value={}):
            self.sesion.iniciar()
        self.confirmar.assert_called_once_with(
            self.ventana,
            "Rellena el ID y el secreto de cliente OAuth antes de iniciar "
            "sesión.",
            "Faltan datos", "Aceptar",
            icono=sesion_youtube.confirmar.ICON_WARNING)
        self.crear.assert_not_called()
        self.login.assert_not_called()
        self.assertFalse(any(e.empezada for e in EsperaFalsa.instancias))
        self.assertFalse(self.sesion.en_curso)

    def test_sin_bibliotecas_anuncia_el_motivo_y_no_inicia(self):
        self._red(bibliotecas=False)
        self.sesion.iniciar()
        self.anunciar.assert_called_once_with(
            "Faltan las bibliotecas de Google.")
        self.crear.assert_not_called()
        self.login.assert_not_called()
        self.assertFalse(any(e.empezada for e in EsperaFalsa.instancias))

    def test_mientras_espera_anuncia_el_motivo_y_no_lanza_otro(self):
        self._red()
        self.sesion.iniciar("ID", "SECRETO")
        self.assertTrue(self.sesion.en_curso)
        self.anunciar.reset_mock()
        self.sesion.iniciar("ID", "SECRETO")
        self.assertEqual(self.crear.call_count, 1)
        self.login.assert_not_called()
        self.assertEqual(self.anunciar.call_args.args[0],
                         "Esperando la autorización en el navegador.")

    def test_error_avisa_como_preferencias_y_vuelve_a_no_estar_en_curso(
            self):
        def iniciar(_cid, _secreto):
            raise OSError("sin red")

        self._red(iniciar=iniciar, correr=True)
        self.sesion.iniciar("ID", "SECRETO")
        self.assertEqual(self.cambios, [True, True])
        self.assertFalse(self.sesion.en_curso)
        self.avisar.assert_not_called()
        self.sonar.assert_called_once_with("error")
        self.assertEqual(self.anunciar.call_args_list[-1].args[0],
                         "No se pudo iniciar sesión.")
        self.confirmar.assert_called_once()
        self.assertIn("No se pudo iniciar sesión:\n\nsin red",
                      self.confirmar.call_args.args[1])
        self.assertEqual(self.confirmar.call_args.args[2],
                         "Error de inicio de sesión")
        self.assertIs(
            self.confirmar.call_args.kwargs["icono"],
            sesion_youtube.confirmar.ICON_ERROR)

    def test_ventana_destruida_ignora_el_resultado_y_no_toca_nada(self):
        self._red()
        self.sesion.iniciar("ID", "SECRETO")
        self.ventana.destruir()
        self.cambios.clear()
        self.anunciar.reset_mock()
        self.avisar.reset_mock()
        self.sonar.reset_mock()
        self._objetivo()
        self.assertEqual(self.cambios, [])
        self.avisar.assert_not_called()
        self.sonar.assert_not_called()
        self.confirmar.assert_not_called()
        self.assertEqual(
            EsperaFalsa.instancias[0].terminada, "sin terminar")

    def test_ventana_destruida_ignora_tambien_el_error(self):
        def iniciar(_cid, _secreto):
            raise OSError("sin red")

        self._red(iniciar=iniciar)
        self.sesion.iniciar("ID", "SECRETO")
        self.ventana.destruir()
        self.anunciar.reset_mock()
        self.sonar.reset_mock()
        self._objetivo()
        self.sonar.assert_not_called()
        self.assertEqual(self.anunciar.call_count, 0)
        self.confirmar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
