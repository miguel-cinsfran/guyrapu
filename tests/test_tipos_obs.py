# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la tabla única de tipos de fuente de OBS."""

import dataclasses
import unittest
from types import SimpleNamespace

from tests.pseudo_prueba import con_pseudo
from guyrapu.core.idioma import _
from guyrapu.obs import tipos_obs


class TablaTest(unittest.TestCase):

    def test_tiene_los_once_tipos_conocidos_una_vez(self):
        self.assertEqual(
            [tipo.nombre_obs for tipo in tipos_obs.TIPOS],
            ["dshow_input", "monitor_capture", "window_capture",
             "game_capture", "image_source", "ffmpeg_source",
             "browser_source", "text_gdiplus", "wasapi_input_capture",
             "wasapi_output_capture", "wasapi_process_output_capture"])

    def test_las_constantes_son_los_nombres_de_la_tabla(self):
        self.assertEqual(
            (tipos_obs.CAMARA, tipos_obs.PANTALLA, tipos_obs.VENTANA,
             tipos_obs.JUEGO, tipos_obs.IMAGEN, tipos_obs.VIDEO,
             tipos_obs.NAVEGADOR, tipos_obs.TEXTO, tipos_obs.MICROFONO,
             tipos_obs.ESCRITORIO, tipos_obs.AUDIO_APLICACION),
            ("dshow_input", "monitor_capture", "window_capture",
             "game_capture", "image_source", "ffmpeg_source",
             "browser_source", "text_gdiplus", "wasapi_input_capture",
             "wasapi_output_capture", "wasapi_process_output_capture"))

    def test_cada_tipo_tiene_clave_texto_y_motivo(self):
        self.assertEqual(
            {tipo.nombre_obs: tipo.clave for tipo in tipos_obs.TIPOS},
            {"dshow_input": "camara", "monitor_capture": "pantalla",
             "window_capture": "ventana", "game_capture": "juego",
             "image_source": "imagen", "ffmpeg_source": "multimedia",
             "browser_source": "pagina", "text_gdiplus": "texto",
             "wasapi_input_capture": "", "wasapi_output_capture": "",
             "wasapi_process_output_capture": ""})
        self.assertEqual(
            {tipo.nombre_obs: tipo.etiqueta for tipo in tipos_obs.TIPOS
             if tipo.etiqueta},
            {"window_capture": "captura de ventana",
             "game_capture": "captura de juego",
             "monitor_capture": "captura de pantalla",
             "dshow_input": "cámara", "browser_source": "navegador",
             "image_source": "imagen", "ffmpeg_source": "vídeo",
             "text_gdiplus": "texto"})
        self.assertEqual(
            {tipo.nombre_obs: tipo.motivo for tipo in tipos_obs.TIPOS
             if tipo.motivo},
            {"window_capture": "la ventana capturada no está abierta o "
                               "está minimizada",
             "game_capture": "el juego no está abierto o OBS todavía no lo "
                             "captura",
             "monitor_capture": "OBS no puede capturar esa pantalla",
             "dshow_input": "la cámara no está conectada o la está usando "
                            "otra aplicación"})

    def test_las_entradas_son_inmutables(self):
        with self.assertRaises(dataclasses.FrozenInstanceError):
            tipos_obs.TIPOS[0].nombre_obs = "otro"

    def test_los_textos_salen_traducidos_al_usarse(self):
        with con_pseudo():
            for tipo in tipos_obs.TIPOS:
                with self.subTest(tipo=tipo.nombre_obs):
                    if tipo.etiqueta:
                        self.assertTrue(_(tipo.etiqueta).startswith("[¡"))
                    if tipo.motivo:
                        self.assertTrue(_(tipo.motivo).startswith("[¡"))


class GruposTest(unittest.TestCase):

    def test_los_grupos_tienen_los_tipos_de_hoy(self):
        self.assertEqual(tipos_obs.CAPTURAS,
                         ("monitor_capture", "window_capture",
                          "game_capture"))
        self.assertEqual(tipos_obs.CAPTURAS_CON_VENTANA,
                         ("window_capture", "game_capture"))
        self.assertEqual(tipos_obs.CAPTURAS_Y_CAMARA,
                         ("monitor_capture", "window_capture",
                          "game_capture", "dshow_input"))
        self.assertEqual(tipos_obs.CAPTURAS_RECORTABLES,
                         ("window_capture", "monitor_capture"))
        self.assertEqual(tipos_obs.AUDIOS,
                         ("wasapi_input_capture", "wasapi_output_capture",
                          "wasapi_process_output_capture"))

    def test_busqueda_y_version_de_texto(self):
        self.assertIs(tipos_obs.de_nombre("browser_source"),
                      tipos_obs.de_nombre(tipos_obs.NAVEGADOR))
        self.assertIsNone(tipos_obs.de_nombre("color_source_v3"))
        self.assertTrue(tipos_obs.es_texto("text_gdiplus"))
        self.assertTrue(tipos_obs.es_texto("text_gdiplus_v3"))
        self.assertFalse(tipos_obs.es_texto("browser_source"))
        self.assertEqual(tipos_obs.texto_versionado(3),
                         "text_gdiplus_v3")


class ConsumidoresTest(unittest.TestCase):

    def test_tipos_fuente_lee_la_tabla(self):
        from guyrapu.obs import tipos_fuente

        self.assertEqual(tipos_fuente.TIPOS_CAPTURA,
                         ("captura de ventana", "captura de juego"))
        for tipo in tipos_obs.TIPOS:
            with self.subTest(tipo=tipo.nombre_obs):
                self.assertEqual(
                    tipos_fuente.clave_de_obs(tipo.nombre_obs), tipo.clave)
        self.assertEqual(tipos_fuente.clave_de_obs("text_gdiplus_v2"),
                         "texto")
        self.assertEqual(tipos_fuente.clave_de_obs("color_source_v3"), "")
        self.assertTrue(tipos_fuente.hay_captura(
            (SimpleNamespace(tipo="captura de ventana"),)))
        self.assertTrue(tipos_fuente.hay_captura(
            (SimpleNamespace(tipo="captura de juego"),)))
        self.assertFalse(tipos_fuente.hay_captura(
            (SimpleNamespace(tipo="captura de pantalla"),)))
        self.assertFalse(tipos_fuente.hay_captura(
            (SimpleNamespace(tipo="cámara"),)))

    def test_obs_prevuelo_lee_la_tabla(self):
        from guyrapu.obs import obs_prevuelo

        self.assertEqual(
            obs_prevuelo._TIPOS,
            {"window_capture": "captura de ventana",
             "game_capture": "captura de juego",
             "monitor_capture": "captura de pantalla",
             "dshow_input": "cámara", "browser_source": "navegador",
             "image_source": "imagen", "ffmpeg_source": "vídeo",
             "text_gdiplus_v3": "texto", "text_gdiplus": "texto"})

    def test_revision_escena_lee_la_tabla(self):
        from guyrapu.obs import revision_escena

        self.assertEqual(
            revision_escena._MOTIVOS,
            {"window_capture": "la ventana capturada no está abierta o "
                               "está minimizada",
             "game_capture": "el juego no está abierto o OBS todavía no lo "
                             "captura",
             "monitor_capture": "OBS no puede capturar esa pantalla",
             "dshow_input": "la cámara no está conectada o la está usando "
                            "otra aplicación"})

    def test_aplicar_diseno_clasifica_igual(self):
        from guyrapu.obs import aplicar_diseno

        def tipo(clase):
            return aplicar_diseno._tipo(
                {"sourceName": "F", "inputKind": clase}, set())

        for clase in ("monitor_capture", "window_capture", "game_capture"):
            self.assertEqual(tipo(clase), "captura")
        self.assertEqual(tipo("dshow_input"), "camara")
        self.assertEqual(tipo("browser_source"), "otra")
        self.assertEqual(tipo("wasapi_input_capture"), "otra")

    def test_obs_captura_ia_conserva_su_grupo(self):
        from guyrapu.obs import obs_captura_ia

        self.assertEqual(obs_captura_ia.TIPOS_CAPTURA,
                         ("monitor_capture", "window_capture",
                          "game_capture", "dshow_input"))
        self.assertEqual(
            obs_captura_ia.motivo_negra(
                [("Cámara", "dshow_input")], {"Cámara": {}}),
            ("sin_elegir", "Cámara"))


class CodificadoresTest(unittest.TestCase):

    def test_la_prioridad_vive_en_un_solo_lugar(self):
        from guyrapu.obs import ajustes_perfil, codificadores_obs

        self.assertIs(codificadores_obs.PRIORIDAD,
                      ajustes_perfil.PRIORIDAD_CODIFICADORES)
        self.assertEqual(codificadores_obs.PRIORIDAD,
                         ("nvenc", "qsv", "amd", "x264"))


if __name__ == "__main__":
    unittest.main()
