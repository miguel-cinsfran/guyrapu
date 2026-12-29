# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las herramientas MCP que leen OBS."""

import base64
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.mcp import atender
from guyrapu.mcp import obs_lectura
from guyrapu.obs import ajustes_perfil, obs_cliente, obs_panel
from tests.rutas_temporales import redirigir_rutas
from tests.test_obs_captura_ia import armar_bmp, dato_imagen
from tests.test_obs_panel import DobleObs, elemento

CONTEXTO = {"version": "1.2.3", "idioma": "es"}
CLAVE = "CLAVE-MARCADA-123"


class DobleCompleto(DobleObs):
    def __init__(self, *, estudio=False, vista="", jpeg=b"JPEG", bmp=None,
                 servicio=None, carpeta="", **kwargs):
        super().__init__(**kwargs)
        self.estudio = estudio
        self.vista = vista
        self.jpeg = jpeg
        if bmp is None:
            bmp = armar_bmp(16, 9)
        self.bmp = bmp
        self.servicio = servicio if servicio is not None else {
            "server": "rtmp://servidor", "key": CLAVE}
        self.carpeta = carpeta

    def _anotar(self, tipo, datos, parada):
        self.llamadas.append((tipo, dict(datos or {}), parada))

    def pedir(self, tipo, datos=None, parada=None):
        if tipo == "GetStudioModeEnabled":
            self._anotar(tipo, datos, parada)
            return {"responseData": {"studioModeEnabled": self.estudio}}
        if tipo == "GetCurrentPreviewScene":
            self._anotar(tipo, datos, parada)
            return {"responseData": {"currentPreviewSceneName": self.vista}}
        if tipo == "GetSourceScreenshot":
            self._anotar(tipo, datos, parada)
            formato = (datos or {}).get("imageFormat")
            if formato == "jpg":
                return {"responseData": {
                    "imageData": dato_imagen(self.jpeg, "jpg")}}
            return {"responseData": {
                "imageData": dato_imagen(self.bmp, "bmp")}}
        if tipo == "GetStreamServiceSettings":
            self._anotar(tipo, datos, parada)
            return {"responseData": {
                "streamServiceSettings": dict(self.servicio)}}
        if tipo == "GetRecordDirectory":
            self._anotar(tipo, datos, parada)
            return {"responseData": {"recordDirectory": self.carpeta}}
        return super().pedir(tipo, datos, parada)


def _fabricante(cliente):
    return lambda: obs_panel.GestorPanelObs(cliente)


FUERA = elemento(1, "Juego", 0, x=5000, y=0, ancho=100, alto=100)


class TestEscenas(unittest.TestCase):

    def test_lista_escenas_marca_al_aire_y_vista_previa(self):
        doble = DobleCompleto(
            escenas=("Juego", "Chat", "Cam"), escena="Juego",
            estudio=True, vista="Chat")
        texto = obs_lectura.escenas({}, fabricante=_fabricante(doble))[0]["text"]
        self.assertEqual(texto, "Juego (current scene)\nChat (preview)\nCam")
        self.assertFalse(doble.conectado)

    def test_sin_modo_estudio_no_pide_vista_previa(self):
        doble = DobleCompleto(escenas=("Juego", "Chat"), escena="Juego")
        texto = obs_lectura.escenas({}, fabricante=_fabricante(doble))[0]["text"]
        self.assertEqual(texto, "Juego (current scene)\nChat")
        tipos = [tipo for (tipo, _datos, _parada) in doble.llamadas]
        self.assertNotIn("GetCurrentPreviewScene", tipos)


class TestEscena(unittest.TestCase):

    def test_escena_al_aire_con_su_descripcion_y_problemas(self):
        doble = DobleCompleto(
            escenas=("Juego",), escena="Juego", elementos=[FUERA],
            entradas=[{"inputName": "Juego", "inputKind": "game_capture"}])
        texto = obs_lectura.escena({}, fabricante=_fabricante(doble))[0]["text"]
        self.assertTrue(texto.startswith("Escena actual: Juego."), texto)
        self.assertIn("Problems:", texto)
        self.assertIn("queda entera fuera", texto)

    def test_escena_pedida_usa_su_nombre_y_sus_elementos(self):
        doble = DobleCompleto(
            escenas=("Juego", "Otra"), escena="Juego", elementos=[FUERA])
        texto = obs_lectura.escena(
            {"scene": "Otra"}, fabricante=_fabricante(doble))[0]["text"]
        self.assertTrue(texto.startswith("Escena: Otra."), texto)
        self.assertIn(("GetSceneItemList", {"sceneName": "Otra"}, None),
                      doble.llamadas)

    def test_escena_sin_problemas_graves_muestra_solo_avisos(self):
        doble = DobleCompleto(
            escenas=("Juego",), escena="Juego",
            elementos=[elemento(1, "Juego", 0, x=-320, y=0,
                                ancho=1600, alto=900, alineacion=5)])
        texto = obs_lectura.escena({}, fabricante=_fabricante(doble))[0]["text"]
        self.assertIn("Warnings:", texto)
        self.assertNotIn("Problems:", texto)

    def test_una_escena_que_no_existe_es_error_con_la_lista(self):
        doble = DobleCompleto(escenas=("Juego", "Otra"), escena="Juego")
        original = obs_panel.GestorPanelObs
        with tempfile.TemporaryDirectory() as tmp, \
                redirigir_rutas(Path(tmp)), \
                mock.patch.object(obs_lectura.obs_panel, "GestorPanelObs",
                                  lambda: original(doble)):
            respuesta = atender.atender(
                {"tool": "scene_get", "arguments": {"scene": "Fantasma"}},
                CONTEXTO, solo_mirar=lambda: False)
        self.assertIs(respuesta["ok"], False)
        texto = respuesta["parts"][0]["text"]
        self.assertIn("There is no scene named Fantasma.", texto)
        self.assertIn("Juego", texto)
        self.assertIn("Otra", texto)
        self.assertNotIn("Problems:", texto)


class TestImagen(unittest.TestCase):

    BLANCA = armar_bmp(50, 40, [(x, 0) for x in range(40)])

    def test_imagen_del_aire_es_jpeg_con_su_linea(self):
        doble = DobleCompleto(
            escenas=("Juego",), escena="Juego", bmp=self.BLANCA)
        partes = obs_lectura.imagen({}, fabricante=_fabricante(doble))
        self.assertEqual(partes[0]["mime"], "image/jpeg")
        self.assertEqual(base64.b64decode(partes[0]["image"]), b"JPEG")
        self.assertIn("Juego", partes[1]["text"])
        self.assertIn("1280x720", partes[1]["text"])
        self.assertNotIn("black", partes[1]["text"].lower())

    def test_imagen_de_otra_escena_usa_su_nombre_y_el_lienzo(self):
        doble = DobleCompleto(
            escenas=("Juego", "Otra"), escena="Juego", lienzo=(1600, 900),
            bmp=self.BLANCA)
        partes = obs_lectura.imagen(
            {"scene": "Otra"}, fabricante=_fabricante(doble))
        capturas = [datos for (tipo, datos, _parada) in doble.llamadas
                    if tipo == "GetSourceScreenshot"]
        self.assertEqual(capturas[0]["sourceName"], "Otra")
        self.assertEqual(capturas[0]["imageWidth"], 1280)
        self.assertIn("Otra", partes[1]["text"])
        self.assertIn("1280x720", partes[1]["text"])

    def test_imagen_negra_dice_el_motivo_probable(self):
        doble = DobleCompleto(
            escenas=("Juego",), escena="Juego", elementos=[], entradas=[],
            bmp=armar_bmp(16, 9))
        texto = obs_lectura.imagen(
            {}, fabricante=_fabricante(doble))[1]["text"]
        self.assertIn("black", texto.lower())
        self.assertIn("no screen, window, game or camera capture", texto)


class TestPerfil(unittest.TestCase):

    def _ajustes(self):
        return ajustes_perfil.AjustesPerfil(
            servidor="rtmp://servidor", clave=CLAVE,
            codificador="nvenc", preset="p4")

    def test_ajustes_del_perfil_actual_sin_la_clave(self):
        doble = DobleCompleto(
            perfiles=["Principal", "TikTok"], perfil_actual="Principal",
            parametros={
                ("SimpleOutput", "StreamEncoder"): {"parameterValue": "nvenc"},
                ("SimpleOutput", "NVENCPreset2"): {"parameterValue": "p4"},
                ("SimpleOutput", "VBitrate"): {"parameterValue": "6000"},
            })
        texto = obs_lectura.perfil(
            {}, fabricante=_fabricante(doble))[0]["text"]
        self.assertIn("Profile: Principal", texto)
        self.assertIn("TikTok", texto)
        self.assertIn("servidor: rtmp://servidor", texto)
        self.assertIn("ancho_lienzo", texto)
        self.assertIn("monitoreo_nombre", texto)
        self.assertNotIn("clave", texto)
        self.assertNotIn(CLAVE, texto)
        self.assertNotIn("CLAVE-MARCADA", texto)
        self.assertIn("Allowed values:", texto)
        self.assertIn("p1, p2, p3, p4, p5, p6, p7", texto)
        self.assertIn("a positive integer", texto)

    def test_los_codificadores_permitidos_son_los_de_este_equipo(self):
        doble = DobleCompleto(
            perfiles=["Principal"], perfil_actual="Principal")
        with mock.patch.object(
                obs_lectura.codificadores_obs, "codificadores_disponibles",
                return_value=("nvenc", "x264")):
            texto = obs_lectura.perfil(
                {}, fabricante=_fabricante(doble))[0]["text"]
        self.assertIn("codificador: nvenc, x264", texto)
        self.assertNotIn("qsv", texto)

    def test_con_una_salida_en_marcha_devuelve_el_texto_de_obs(self):
        doble = DobleCompleto(
            perfiles=["Principal"], perfil_actual="Principal")
        doble.transmitiendo = True
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            obs_lectura.perfil({}, fabricante=_fabricante(doble))
        self.assertIn("No se puede cambiar el perfil de OBS",
                      str(contexto.exception))

    def test_perfil_pedido_se_pasa_a_leer_ajustes(self):
        doble = DobleCompleto(
            perfiles=["Principal", "TikTok"], perfil_actual="Principal")
        ajustes = self._ajustes()
        with mock.patch.object(obs_lectura.perfiles_obs, "leer_ajustes",
                               return_value=ajustes) as leer:
            texto = obs_lectura.perfil(
                {"profile": "TikTok"}, fabricante=_fabricante(doble))[0]["text"]
        leer.assert_called_once_with(doble, "TikTok")
        self.assertIn("TikTok", texto)
        self.assertNotIn(CLAVE, texto)


class TestSinObs(unittest.TestCase):

    MENSAJE = ("No se pudo conectar con OBS. Comprueba que OBS esté abierto "
               "y que su servidor WebSocket esté activado.")

    class Gestor:
        def conectar(self, parada=None):
            raise obs_cliente.ObsError(TestSinObs.MENSAJE)

        def cerrar(self):
            pass

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self._redirigir = redirigir_rutas(Path(self._tmp.name))
        self._redirigir.__enter__()
        self.addCleanup(self._redirigir.__exit__, None, None, None)

    def test_cada_herramienta_responde_is_error_y_el_texto_de_la_app(self):
        with mock.patch.object(obs_lectura.obs_panel, "GestorPanelObs",
                               lambda: self.Gestor()):
            for nombre, argumentos in (
                    ("scene_list", {}), ("scene_get", {}),
                    ("scene_image_get", {}), ("obs_profile_get", {})):
                with self.subTest(herramienta=nombre):
                    respuesta = atender.atender(
                        {"tool": nombre, "arguments": argumentos},
                        CONTEXTO, solo_mirar=lambda: False)
                    self.assertIs(respuesta["ok"], False)
                    self.assertEqual(respuesta["parts"][0]["text"],
                                     self.MENSAJE)


if __name__ == "__main__":
    unittest.main()
