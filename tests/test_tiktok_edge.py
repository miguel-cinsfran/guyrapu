# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del Edge invisible de TikTok contra un servidor local."""

import json
import logging
import socket
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.capture import tiktok_edge, tiktok_escritura
from guyrapu.capture.tiktok_escritura import ErrorEscritura, Motivo
from tests.servidor_tiktok_falso import ServidorTikTokFalso


class TestSinEdge(unittest.TestCase):

    def test_abrir_sin_edge_falla_con_su_motivo(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            perfil = Path(tmp) / "perfil"
            with mock.patch.object(tiktok_edge, "ruta_edge",
                                   return_value=None):
                edge = tiktok_edge.EdgeInvisible(
                    perfil, "http://127.0.0.1:9")
                with self.assertRaises(ErrorEscritura) as contexto:
                    edge.abrir()
            self.assertEqual(contexto.exception.motivo, Motivo.SIN_EDGE)
            self.assertFalse(perfil.exists())


class TestOpcionesDeEdge(unittest.TestCase):

    def test_abrir_ata_el_proceso_y_usa_las_opciones_decididas(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            perfil = Path(tmp) / "perfil"
            edge = tiktok_edge.EdgeInvisible(
                perfil, "http://127.0.0.1:9")
            proceso = mock.Mock()
            with mock.patch.object(tiktok_edge, "ruta_edge",
                                   return_value="C:\\Edge\\msedge.exe"), \
                    mock.patch.object(tiktok_edge.subprocess, "Popen",
                                      return_value=proceso) as popen, \
                    mock.patch.object(
                        tiktok_edge.subprocesos,
                        "vincular_a_la_app") as vincular, \
                    mock.patch.object(tiktok_edge, "puerto_libre",
                                      return_value=51234), \
                    mock.patch.object(
                        tiktok_edge.EdgeInvisible, "_conectar_pagina"):
                try:
                    edge.abrir()
                finally:
                    edge.cerrar()
            vincular.assert_called_once_with(proceso)
            argumentos = popen.call_args.args[0]
            self.assertEqual(argumentos, [
                "C:\\Edge\\msedge.exe",
                "--headless=new",
                "--mute-audio",
                "--remote-debugging-port=51234",
                f"--user-data-dir={perfil}",
                "--no-first-run",
                "--disable-extensions",
                "--disable-gpu",
                "--disable-background-networking",
                "--disable-component-update",
                "--disable-sync",
                "about:blank",
            ])
            self.assertNotIn("--remote-allow-origins", argumentos)


class TestConexionesLocales(unittest.TestCase):

    def test_las_tres_conexiones_evitan_el_proxy_del_sistema(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            perfil = Path(tmp) / "perfil"
            edge = tiktok_edge.EdgeInvisible(
                perfil, "http://127.0.0.1:9")
            with mock.patch.object(
                    edge, "_esperar_navegador",
                    return_value="/devtools/browser/x"), \
                    mock.patch.object(edge, "_pedir_pid_navegador"), \
                    mock.patch.object(
                        edge, "_direccion_pagina",
                        return_value="ws://127.0.0.1:1234/devtools/page/x"), \
                    mock.patch.object(edge, "_configurar_pagina"), \
                    mock.patch.object(edge, "_mandar", return_value={}), \
                    mock.patch.object(edge, "_esperar_feed"), \
                    mock.patch.object(tiktok_edge, "connect") as conectar:
                conectar.return_value = object()
                edge._conectar_pagina()
                self.assertIn("proxy", conectar.call_args.kwargs)
                self.assertIsNone(conectar.call_args.kwargs["proxy"])

            contexto = mock.MagicMock()
            contexto.__enter__.return_value = contexto
            contexto.__exit__.return_value = False
            edge._puerto = 1234
            edge._ruta_navegador = "/devtools/browser/x"
            with mock.patch.object(
                    tiktok_edge, "connect", return_value=contexto) as conectar, \
                    mock.patch.object(
                        edge, "_mandar",
                        return_value={"processInfo": []}):
                edge._pedir_pid_navegador(100.0)
                self.assertIn("proxy", conectar.call_args.kwargs)
                self.assertIsNone(conectar.call_args.kwargs["proxy"])

            edge._ws = None
            with mock.patch.object(
                    tiktok_edge, "connect", return_value=contexto) as conectar, \
                    mock.patch.object(edge, "_mandar"):
                edge._pedir_cierre()
                self.assertIn("proxy", conectar.call_args.kwargs)
                self.assertIsNone(conectar.call_args.kwargs["proxy"])


class _Captor(logging.Handler):
    def __init__(self):
        super().__init__()
        self.lineas = []

    def emit(self, registro):
        self.lineas.append(self.format(registro))


@unittest.skipUnless(tiktok_edge.ruta_edge(), "no hay Edge instalado")
class TestEdgeConServidorFalso(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls._servidor = ServidorTikTokFalso()
        cls._origen = cls._servidor.iniciar()
        cls._perfil = Path(cls._tmp.name) / "perfil"
        cls._edge = tiktok_edge.EdgeInvisible(cls._perfil, cls._origen)
        try:
            cls._edge.abrir()
        except Exception:
            cls._servidor.detener()
            cls._tmp.cleanup()
            raise

    @classmethod
    def tearDownClass(cls):
        cls._edge.cerrar()
        cls._servidor.detener()
        cls._tmp.cleanup()
        del cls._tmp
        del cls._servidor
        del cls._origen
        del cls._perfil
        del cls._edge

    def setUp(self):
        self._servidor.reiniciar()

    def test_mensaje_con_comillas_barra_tilde_y_emoji_llega_igual(self):
        texto = 'Hola "mundo" \\ áéíóú ñ 😀'
        resultado = tiktok_escritura._enviar_en_edge(
            self._edge, "streamer", texto, set())
        self.assertEqual(resultado, "mensaje-1")
        pedido = self._servidor.ultimo("/webcast/room/chat/")
        cuerpo = json.loads(pedido["cuerpo"])
        self.assertEqual(cuerpo["content"], texto)

    def test_dos_mensajes_a_la_misma_sala_entran_una_vez(self):
        salas = set()
        tiktok_escritura._enviar_en_edge(
            self._edge, "streamer", "uno", salas)
        tiktok_escritura._enviar_en_edge(
            self._edge, "streamer", "dos", salas)
        self.assertEqual(
            len(self._servidor.pedidos_de("/webcast/room/enter/")), 1)
        self.assertEqual(
            len(self._servidor.pedidos_de("/webcast/room/chat/")), 2)

    def test_mensaje_no_lleva_la_firma_copiada_de_la_pagina(self):
        tiktok_escritura._enviar_en_edge(
            self._edge, "streamer", "sin firma", set())
        pedido = self._servidor.ultimo("/webcast/room/chat/")
        for nombre in ("X-Bogus", "X-Gnarly", "X-Dynosaur", "msToken",
                       "channel_id", "req_from", "search_keywords",
                       "max_time", "related_live_tag", "content_type",
                       "need_room_count"):
            self.assertNotIn(nombre, pedido["consulta"])
        self.assertIn("aid", pedido["consulta"])

    def test_p1_con_chat_conectado_escribe_en_su_sala_sin_preguntar(self):
        from guyrapu.capture import tiktok_salas
        self.addCleanup(tiktok_salas.olvidar, "streamer", "sala-1")
        self._servidor.configurar_sala({
            "status_code": 0,
            "data": {"user": {"roomId": "sala-1"},
                     "liveRoom": {"status": 1}},
        })
        tiktok_salas.anotar("streamer", "sala-1")
        resultado = tiktok_escritura._enviar_en_edge(
            self._edge, "streamer", "hola desde el directo", set())
        self.assertEqual(resultado, "mensaje-1")
        self.assertEqual(
            self._servidor.pedidos_de("/api-live/user/room/"), [])
        entrar = self._servidor.ultimo("/webcast/room/enter/")
        self.assertIn("room_id=sala-1", entrar["cuerpo"])
        mensaje = self._servidor.ultimo("/webcast/room/chat/")
        self.assertEqual(json.loads(mensaje["cuerpo"])["content"],
                         "hola desde el directo")

    def test_p2_sin_chat_conectado_pregunta_y_da_no_en_directo(self):
        self._servidor.configurar_sala({
            "status_code": 0,
            "data": {"user": {"roomId": "sala-1"},
                     "liveRoom": {"status": 1}},
        })
        with self.assertRaises(ErrorEscritura) as contexto:
            tiktok_escritura._enviar_en_edge(
                self._edge, "streamer", "hola", set())
        self.assertEqual(contexto.exception.motivo, Motivo.NO_EN_DIRECTO)
        self.assertEqual(
            len(self._servidor.pedidos_de("/api-live/user/room/")), 1)
        self.assertEqual(
            self._servidor.pedidos_de("/webcast/room/chat/"), [])

    def test_rechazo_trae_su_motivo(self):
        self._servidor.configurar_mensaje({
            "status_code": 1001,
            "data": {"prompts": "No puedes escribir ahora"},
        })
        with self.assertRaises(ErrorEscritura) as contexto:
            tiktok_escritura._enviar_en_edge(
                self._edge, "streamer", "hola", set())
        self.assertEqual(contexto.exception.motivo, Motivo.RECHAZADO)
        self.assertEqual(contexto.exception.detalle,
                         "No puedes escribir ahora")

    def test_la_pagina_no_ve_un_navegador_automatizado(self):
        self.assertIs(
            self._edge.evaluar("() => navigator.webdriver"), False)

    def test_tiene_sesion_con_la_cookie(self):
        self.assertIs(self._edge.tiene_sesion(), True)

    def test_usuario_lee_la_cuenta_de_la_pagina(self):
        self.assertEqual(self._edge.usuario(), "cuenta_uno")
        self.assertEqual(self._edge.identificador(), "1001")

    def test_usuario_sin_el_dato_devuelve_vacio_con_sesion(self):
        self._servidor.configurar_usuario(None, None)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            perfil = Path(tmp) / "perfil"
            edge = tiktok_edge.EdgeInvisible(perfil, self._origen)
            try:
                edge.abrir()
                self.assertIs(edge.tiene_sesion(), True)
                self.assertEqual(edge.usuario(), "")
                self.assertEqual(edge.identificador(), "")
            finally:
                edge.cerrar()

    def test_identificador_sin_el_dato_devuelve_vacio(self):
        self._servidor.configurar_usuario("cuenta-sin-uid", None)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            perfil = Path(tmp) / "perfil"
            edge = tiktok_edge.EdgeInvisible(perfil, self._origen)
            try:
                edge.abrir()
                self.assertEqual(edge.usuario(), "cuenta-sin-uid")
                self.assertEqual(edge.identificador(), "")
            finally:
                edge.cerrar()

    def test_segundo_edge_con_el_perfil_en_uso(self):
        otro = tiktok_edge.EdgeInvisible(self._perfil, self._origen)
        try:
            with self.assertRaises(ErrorEscritura) as contexto:
                otro.abrir()
        finally:
            otro.cerrar()
        self.assertEqual(contexto.exception.motivo, Motivo.PERFIL_EN_USO)
        self.assertTrue((self._perfil / "lockfile").exists())

    def test_al_cerrar_desaparece_lockfile(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            perfil = Path(tmp) / "perfil"
            edge = tiktok_edge.EdgeInvisible(perfil, self._origen)
            try:
                edge.abrir()
                self.assertTrue((perfil / "lockfile").exists())
            finally:
                edge.cerrar()
            self.assertFalse((perfil / "lockfile").exists())

    def test_pagina_no_cargo_no_deja_edge_abierto(self):
        with socket.socket() as sonda:
            sonda.bind(("127.0.0.1", 0))
            puerto = sonda.getsockname()[1]
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            perfil = Path(tmp) / "perfil"
            edge = tiktok_edge.EdgeInvisible(
                perfil, f"http://127.0.0.1:{puerto}")
            try:
                with self.assertRaises(ErrorEscritura) as contexto:
                    edge.abrir()
                self.assertEqual(contexto.exception.motivo,
                                 Motivo.PAGINA_NO_CARGO)
                self.assertFalse((perfil / "lockfile").exists())
            finally:
                edge.cerrar()

    def test_registro_y_error_no_exponen_texto_cookie_ni_firma(self):
        texto = 'texto-secreto "con" \\ tilde á 😀'
        captor = _Captor()
        raiz = logging.getLogger()
        nivel_anterior = raiz.level
        captor.setLevel(logging.DEBUG)
        raiz.addHandler(captor)
        raiz.setLevel(logging.DEBUG)
        try:
            self.assertEqual(self._edge.usuario(),
                             self._servidor.usuario_sesion)
            self.assertEqual(self._edge.identificador(),
                             self._servidor.identificador_sesion)
            tiktok_escritura._enviar_en_edge(
                self._edge, "streamer", texto, set())
            self._servidor.configurar_mensaje({
                "status_code": 0, "data": {}})
            with self.assertRaises(ErrorEscritura) as contexto:
                tiktok_escritura._enviar_en_edge(
                    self._edge, "streamer", texto, set())
        finally:
            raiz.removeHandler(captor)
            raiz.setLevel(nivel_anterior)
        self.assertTrue(captor.lineas)
        registro = "\n".join(captor.lineas)
        error = str(contexto.exception)
        for prohibido in (texto, self._servidor.cookie_sesion,
                          self._servidor.usuario_sesion,
                          self._servidor.identificador_sesion,
                          "X-Bogus", "msToken"):
            self.assertNotIn(prohibido, registro)
            self.assertNotIn(prohibido, error)


if __name__ == "__main__":
    unittest.main()
