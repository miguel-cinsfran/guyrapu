# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la herramienta MCP que cambia los ajustes de un perfil de OBS."""

import dataclasses
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.core import idioma
from guyrapu.mcp import atender as modulo_atender
from guyrapu.mcp import obs_perfil
from guyrapu.obs import ajustes_perfil, obs_cliente, perfiles_obs
from guyrapu.ui import dialogo_ajustes_perfil
from tests.rutas_temporales import redirigir_rutas
from tests.test_perfil_en_disco import carpeta_de_perfiles, crear_perfil, \
    secciones_reales
from tests.test_perfiles_obs import ClienteFalso

CONTEXTO = {"version": "1.2.3", "idioma": "es"}


class Gestor:
    """El gestor del panel reducido a lo que usa la herramienta."""

    def __init__(self, cliente):
        self._cliente = cliente
        self.conectado = False

    def conectar(self, parada=None):
        self.conectado = True

    def cerrar(self):
        self.conectado = False


class Avisos:
    """Avisador falso: anota la frase."""

    def __init__(self):
        self.llamadas = []

    def __call__(self, frase):
        self.llamadas.append(frase)


def _fabricante(cliente):
    return lambda: Gestor(cliente)


def _cambiar(cliente, argumentos, avisos):
    return obs_perfil.cambiar(
        argumentos, fabricante=_fabricante(cliente), avisar=avisos)


def _cambiar_por(cliente, argumentos, avisos, presentado):
    return obs_perfil.cambiar(
        argumentos, fabricante=_fabricante(cliente), avisar=avisos,
        aplicacion=presentado)


class TestCambiar(unittest.TestCase):

    def setUp(self):
        idioma.instalar(idioma.IDIOMA_ORIGINAL)
        self.addCleanup(idioma._reiniciar)
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)
        self._disponibles = mock.patch.object(
            obs_perfil.codificadores_obs, "codificadores_disponibles",
            return_value=ajustes_perfil.CODIFICADORES)
        self._disponibles.start()
        self.addCleanup(self._disponibles.stop)

    def _cliente(self, perfiles=("A", "B"), actual="A", **estado):
        return ClienteFalso(perfiles, actual=actual, **estado)

    def test_p1_cambia_solo_lo_pedido(self):
        cliente = self._cliente()
        antes = perfiles_obs.leer_ajustes(cliente, "A")
        _cambiar(cliente, {"fps": 60, "bitrate_audio": 192}, Avisos())
        despues = perfiles_obs.leer_ajustes(cliente, "A")
        self.assertEqual(despues,
                         dataclasses.replace(antes, fps=60,
                                             bitrate_audio=192))

    def test_p1_cambia_el_perfil_pedido_y_deja_el_actual(self):
        with carpeta_de_perfiles() as base:
            crear_perfil(base, "B", secciones_reales())
            cliente = self._cliente()
            antes = perfiles_obs.leer_ajustes(cliente, "B")
            _cambiar(cliente,
                     {"profile": "B", "fps": 50, "canales": "Mono"},
                     Avisos())
            despues = perfiles_obs.leer_ajustes(cliente, "B")
            self.assertEqual(cliente.actual, "A")
            self.assertEqual(despues,
                             dataclasses.replace(
                                 antes, fps=50, canales="Mono"))

    def test_p2_rechaza_con_una_salida_en_marcha(self):
        for salida in ("transmision", "grabacion", "buffer"):
            with self.subTest(salida=salida):
                cliente = self._cliente(**{salida: True})
                avisos = Avisos()
                with self.assertRaises(obs_cliente.ObsError) as contexto:
                    _cambiar(cliente, {"fps": 60}, avisos)
                self.assertIn("No se puede cambiar el perfil de OBS",
                              str(contexto.exception))
                self.assertFalse([tipo for tipo in cliente.tipos()
                                  if tipo.startswith("Set")])
                self.assertEqual([], avisos.llamadas)

    def test_p2_rechaza_un_perfil_que_no_existe(self):
        cliente = self._cliente()
        avisos = Avisos()
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            _cambiar(cliente, {"profile": "Fantasma", "fps": 60}, avisos)
        self.assertIn("no tiene un perfil", str(contexto.exception))
        self.assertFalse([tipo for tipo in cliente.tipos()
                          if tipo.startswith("Set")])
        self.assertEqual([], avisos.llamadas)

    def test_p2_rechaza_un_valor_que_no_pasa_validar(self):
        cliente = self._cliente()
        avisos = Avisos()
        with self.assertRaises(ValueError) as contexto:
            _cambiar(cliente, {"bitrate_audio": 100}, avisos)
        self.assertIn("bitrate de audio", str(contexto.exception))
        self.assertFalse([tipo for tipo in cliente.tipos()
                          if tipo.startswith("Set")])
        self.assertEqual([], avisos.llamadas)

    def test_p3_rechaza_codificador_bitrate_y_preset_en_avanzado(self):
        esperado = idioma._(dialogo_ajustes_perfil.TEXTO_AVANZADO)
        for campo, valor in (("codificador", "qsv"),
                             ("bitrate_video", 3000),
                             ("preset", "fast")):
            with self.subTest(campo=campo):
                cliente = self._cliente()
                cliente.configurar(
                    "A", parametros={("Output", "Mode"): "Advanced"})
                avisos = Avisos()
                with self.assertRaises(ValueError) as contexto:
                    _cambiar(cliente, {campo: valor}, avisos)
                self.assertEqual(str(contexto.exception), esperado)
                self.assertFalse([tipo for tipo in cliente.tipos()
                                  if tipo.startswith("Set")])
                self.assertEqual([], avisos.llamadas)

    def test_p3_rechaza_un_codificador_que_el_equipo_no_tiene(self):
        with mock.patch.object(
                obs_perfil.codificadores_obs, "codificadores_disponibles",
                return_value=("x264",)):
            cliente = self._cliente()
            avisos = Avisos()
            with self.assertRaises(ValueError) as contexto:
                _cambiar(cliente, {"codificador": "nvenc"}, avisos)
            self.assertIn("nvenc", str(contexto.exception))
            self.assertFalse([tipo for tipo in cliente.tipos()
                              if tipo.startswith("Set")])
            self.assertEqual([], avisos.llamadas)

    def test_p4_la_clave_el_servidor_la_carpeta_y_el_monitoreo_no_son_argumentos(self):
        propiedades = obs_perfil.esquema()["properties"]
        for nombre in ("clave", "servidor", "carpeta_grabacion",
                       "monitoreo_id", "monitoreo_nombre"):
            with self.subTest(propiedad=nombre):
                self.assertNotIn(nombre, propiedades)

    def test_p4_un_argumento_de_esos_se_rechaza_sin_tocar_obs(self):
        respuesta = modulo_atender.atender(
            {"tool": "obs_profile_set", "arguments": {"clave": "secreta"}},
            CONTEXTO, solo_mirar=lambda: False)
        self.assertIs(respuesta["ok"], False)
        self.assertIn("clave", respuesta["parts"][0]["text"])

    def test_el_avisador_llega_por_el_contexto(self):
        avisos = Avisos()
        with mock.patch.object(
                obs_perfil, "cambiar",
                return_value=[{"text": "ok"}]) as cambiar:
            respuesta = modulo_atender.atender(
                {"tool": "obs_profile_set", "arguments": {"fps": 60}},
                {**CONTEXTO, "avisar": avisos}, solo_mirar=lambda: False)
        cambiar.assert_called_once_with(
            {"fps": 60}, avisar=avisos, aplicacion=None)
        self.assertIs(respuesta["ok"], True)

    def test_p5_avisa_y_responde_el_antes_para_deshacer(self):
        cliente = self._cliente(("A",), actual="A")
        avisos = Avisos()
        respuesta = _cambiar(
            cliente, {"fps": 60, "preset": "faster"}, avisos)
        self.assertEqual(avisos.llamadas, [
            "Una aplicación de IA cambió el perfil A de OBS: "
            "fotogramas por segundo de 30 a 60; preset de veryfast a faster."])
        self.assertEqual(respuesta[0]["text"], (
            'Profile A changed: fps 30 -> 60; preset veryfast -> faster. '
            'To undo, call obs_profile_set with: '
            '{"profile": "A", "fps": 30, "preset": "veryfast"}.'))
        _cambiar(cliente, {"profile": "A", "fps": 30, "preset": "veryfast"},
                 Avisos())
        despues = perfiles_obs.leer_ajustes(cliente, "A")
        self.assertEqual((despues.fps, despues.preset), (30, "veryfast"))

    def test_el_aviso_empieza_con_el_nombre_del_cliente(self):
        cliente = self._cliente(("A",), actual="A")
        avisos = Avisos()
        _cambiar_por(cliente, {"fps": 60}, avisos, "claude-code")
        self.assertEqual(avisos.llamadas, [
            "Claude Code cambió el perfil A de OBS: "
            "fotogramas por segundo de 30 a 60."])

    def test_si_los_valores_ya_eran_esos_no_guarda_ni_avisa(self):
        cliente = self._cliente(("A",), actual="A")
        avisos = Avisos()
        respuesta = _cambiar(cliente, {"fps": 30}, avisos)
        self.assertEqual(respuesta, [
            {"text": "Profile A already had those values."}])
        self.assertEqual([], avisos.llamadas)
        self.assertFalse([tipo for tipo in cliente.tipos()
                          if tipo.startswith("Set")])

    def test_sin_ajustes_se_rechaza_sin_conectar_y_nombra_los_campos(self):
        cliente = self._cliente(("A",), actual="A")
        with self.assertRaises(ValueError) as contexto:
            _cambiar(cliente, {}, Avisos())
        texto = str(contexto.exception)
        self.assertTrue(texto.startswith("Nothing to change."))
        for nombre, _etiqueta, _regla in obs_perfil.CAMPOS:
            self.assertIn(nombre, texto)
        self.assertEqual([], cliente.tipos())

    def test_si_guardar_falla_no_avisa(self):
        cliente = self._cliente(("A",), actual="A")
        avisos = Avisos()
        with mock.patch.object(obs_perfil.perfiles_obs, "guardar_ajustes",
                               side_effect=obs_cliente.ObsError("falla")):
            with self.assertRaises(obs_cliente.ObsError):
                _cambiar(cliente, {"fps": 60}, avisos)
        self.assertEqual([], avisos.llamadas)


if __name__ == "__main__":
    unittest.main()
