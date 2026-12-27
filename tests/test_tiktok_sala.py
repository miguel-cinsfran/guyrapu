# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los datos de sala de TikTok: fallback al conectar y pedidos tardíos."""

import asyncio
import json
import sys
import threading
import types
import unittest
from unittest import mock

from guyrapu.capture import tiktok_captura, tiktok_sala


def _age():
    return type("AgeRestrictedError", (Exception,), {})(
        "Age restricted stream. Cannot fetch room info.")


def _datos_sala():
    return {
        "title": "  Charla de prueba  ",
        "owner": {"nickname": "  Ana  "},
        "user_count": 12,
        "stream_url": {
            "flv_pull_url": {"HD1": "  http://x/hd.flv  "},
            "hls_pull_url": "http://x/i.m3u8",
        },
    }


class _ClienteConexion:
    room_info = {}

    def __init__(self, errores=()):
        self.errores = list(errores)
        self.llamadas = []

    async def connect(self, **kwargs):
        self.llamadas.append(kwargs)
        if self.errores:
            raise self.errores.pop(0)


class _Web:
    def __init__(self, respuestas):
        self.respuestas = list(respuestas)
        self.llamadas = 0

    async def fetch_room_info(self):
        self.llamadas += 1
        respuesta = self.respuestas.pop(0)
        if isinstance(respuesta, BaseException):
            raise respuesta
        return respuesta


class _Espera:
    def __init__(self):
        self.segundos = []

    async def __call__(self, segundos):
        self.segundos.append(segundos)


def _modulos_falsos(cliente):
    mod_eventos = types.ModuleType("TikTokLive.events")
    for nombre in ("ConnectEvent", "CommentEvent", "GiftEvent",
                   "DisconnectEvent", "LiveEndEvent", "RoomUserSeqEvent",
                   "JoinEvent"):
        setattr(mod_eventos, nombre, type(nombre, (), {}))
    mod_tiktok = types.ModuleType("TikTokLive")
    mod_tiktok.TikTokLiveClient = lambda unique_id: cliente
    mod_tiktok.events = mod_eventos
    return mod_tiktok, mod_eventos


class _ClienteSesion:
    def __init__(self, parada, datos=None):
        self.eventos = None
        self.parada = parada
        self.room_info = datos
        self.manejadores = {}
        self.llamadas = []
        self.tarea_datos = None
        self.web = types.SimpleNamespace(
            fetch_room_info=mock.AsyncMock(side_effect=AssertionError(
                "no se debía pedir la sala tarde")))

    def on(self, evento):
        def decorar(func):
            self.manejadores[evento] = func
            return func
        return decorar

    async def connect(self, **kwargs):
        self.llamadas.append(kwargs)
        await self.manejadores[self.eventos.ConnectEvent](
            self.eventos.ConnectEvent())
        actual = asyncio.current_task()
        for tarea in asyncio.all_tasks():
            if tarea is actual:
                continue
            if "pedir_datos_tarde" in tarea.get_coro().__qualname__:
                self.tarea_datos = tarea
        await asyncio.sleep(0)
        self.parada.set()

    async def disconnect(self):
        pass


class TestInfoDeSala(unittest.TestCase):

    def test_arma_el_formato_del_panel_y_el_flujo(self):
        self.assertEqual(tiktok_sala.info_de_sala(_datos_sala()), {
            "titulo": "Charla de prueba",
            "canal": "Ana",
            "vistas": 12,
            "en_vivo": True,
            "_url_flujo": "http://x/hd.flv",
        })

    def test_sin_datos_da_campos_vacios(self):
        self.assertEqual(tiktok_sala.info_de_sala(None), {
            "titulo": "",
            "canal": "",
            "vistas": None,
            "en_vivo": True,
            "_url_flujo": "",
        })


class TestConectar(unittest.TestCase):

    def test_sala_no_lista_conecta_de_nuevo_sin_pedir_datos(self):
        cliente = _ClienteConexion([_age()])
        asyncio.run(tiktok_sala.conectar(cliente))
        self.assertEqual(cliente.llamadas, [
            {"fetch_room_info": True, "process_connect_events": False},
            {"fetch_room_info": False, "process_connect_events": False},
        ])

    def test_con_datos_a_la_primera_una_sola_conexion(self):
        cliente = _ClienteConexion()
        asyncio.run(tiktok_sala.conectar(cliente))
        self.assertEqual(cliente.llamadas, [
            {"fetch_room_info": True, "process_connect_events": False},
        ])

    def test_otro_error_no_conecta_de_nuevo(self):
        cliente = _ClienteConexion([RuntimeError("sin red")])
        with self.assertRaisesRegex(RuntimeError, "sin red"):
            asyncio.run(tiktok_sala.conectar(cliente))
        self.assertEqual(len(cliente.llamadas), 1)


class TestReconexionSinDatos(unittest.TestCase):

    def _infos(self, *salas):
        """Lo que recibe la ventana si cada sesión conecta con esos datos."""
        parada = threading.Event()
        pendientes = list(salas)
        infos = []

        def sesion(usuario, parada, on_evento, on_estado, on_info, *_resto):
            on_info(tiktok_sala.info_de_sala(pendientes.pop(0)))
            on_estado("conectado", "")
            if not pendientes:
                parada.set()
            return ConnectionError("corte")

        with mock.patch.object(tiktok_captura, "disponible",
                               return_value=True), \
                mock.patch.object(tiktok_captura, "_sesion",
                                  side_effect=sesion):
            tiktok_captura.capturar_con_reconexion(
                "pepe", {"espera_entre_intentos": 0}, parada,
                on_evento=lambda *a: None, on_info=infos.append)
        return [info["_url_flujo"] for info in infos]

    def test_no_borra_el_video_que_ya_estaba(self):
        self.assertEqual(self._infos(_datos_sala(), {}), ["http://x/hd.flv"])

    def test_los_datos_nuevos_si_llegan(self):
        self.assertEqual(self._infos(_datos_sala(), {}, _datos_sala()),
                         ["http://x/hd.flv"] * 2)

    def test_sin_datos_al_principio_prepara_la_ventana(self):
        self.assertEqual(self._infos({}, _datos_sala()),
                         ["", "http://x/hd.flv"])


class TestPedidosTarde(unittest.TestCase):

    def test_los_datos_llegan_al_tercer_pedido(self):
        web = _Web([RuntimeError("boquete"), _age(), _datos_sala()])
        cliente = types.SimpleNamespace(web=web)
        espera = _Espera()
        infos = []
        with self.assertLogs(tiktok_sala.logger, level="DEBUG") as registro:
            asyncio.run(tiktok_sala.pedir_datos_tarde(
                cliente, infos.append, esperar=espera))
        self.assertEqual(web.llamadas, 3)
        self.assertEqual(espera.segundos, [20, 20, 20])
        self.assertEqual(infos, [tiktok_sala.info_de_sala(_datos_sala())])
        self.assertIn("boquete", "\n".join(registro.output))

    def test_sin_datos_agota_el_limite_y_termina(self):
        web = _Web([_age() for _ in range(20)])
        cliente = types.SimpleNamespace(web=web)
        espera = _Espera()
        infos = []

        async def correr():
            await tiktok_sala.pedir_datos_tarde(
                cliente, infos.append, esperar=espera)
            return [t for t in asyncio.all_tasks()
                    if t is not asyncio.current_task()]

        self.assertEqual(asyncio.run(correr()), [])
        self.assertEqual(web.llamadas, 9)
        self.assertEqual(espera.segundos, [20] * 9)
        self.assertEqual(infos, [])

    def test_un_limite_de_tiktok_termina_los_pedidos(self):
        web = _Web([json.JSONDecodeError("Expecting value", "", 0)])
        cliente = types.SimpleNamespace(web=web)
        espera = _Espera()
        infos = []
        asyncio.run(tiktok_sala.pedir_datos_tarde(
            cliente, infos.append, esperar=espera))
        self.assertEqual(web.llamadas, 1)
        self.assertEqual(espera.segundos, [20])
        self.assertEqual(infos, [])

    def test_la_tarea_cancelada_no_deja_ninguna_viva(self):
        web = _Web([_datos_sala()])
        cliente = types.SimpleNamespace(web=web)
        infos = []

        async def correr():
            iniciada = asyncio.Event()

            async def esperar_siempre(segundos):
                iniciada.set()
                await asyncio.Event().wait()

            tarea = asyncio.create_task(tiktok_sala.pedir_datos_tarde(
                cliente, infos.append, esperar=esperar_siempre))
            await iniciada.wait()
            tarea.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await tarea
            return [t for t in asyncio.all_tasks()
                    if t is not asyncio.current_task()]

        self.assertEqual(asyncio.run(correr()), [])
        self.assertEqual(web.llamadas, 0)
        self.assertEqual(infos, [])


class TestSesionConSala(unittest.TestCase):

    def _sesion(self, cliente, on_info):
        parada = threading.Event()
        mod_tiktok, mod_eventos = _modulos_falsos(cliente)
        cliente.eventos = mod_eventos
        with mock.patch.dict(sys.modules, {"TikTokLive": mod_tiktok,
                                           "TikTokLive.events": mod_eventos}):
            error = tiktok_captura._sesion(
                "pepe", parada, lambda *a: None, None, on_info, None)
        return error

    def _cliente(self, datos=None):
        return _ClienteSesion(threading.Event(), datos)

    def test_con_datos_a_la_primera_una_sola_conexion_y_un_aviso(self):
        cliente = self._cliente(datos=_datos_sala())
        infos = []
        error = self._sesion(cliente, infos.append)
        self.assertIsNone(error)
        self.assertEqual(cliente.llamadas, [
            {"fetch_room_info": True, "process_connect_events": False},
        ])
        self.assertEqual(infos, [tiktok_sala.info_de_sala(_datos_sala())])
        self.assertIsNone(cliente.tarea_datos)
        cliente.web.fetch_room_info.assert_not_called()

    def test_los_datos_tardios_llegan_a_la_ventana(self):
        cliente = self._cliente(datos={})
        cliente.web.fetch_room_info = mock.AsyncMock(
            return_value=_datos_sala())
        original = cliente.connect

        async def conectar_y_esperar(**kwargs):
            await original(**kwargs)
            await asyncio.wait_for(cliente.tarea_datos, 5)

        cliente.connect = conectar_y_esperar
        infos = []
        with mock.patch.object(tiktok_sala, "ESPERA_SALA_TARDE", 0.01):
            error = self._sesion(cliente, infos.append)
        self.assertIsNone(error)
        self.assertEqual([info["_url_flujo"] for info in infos],
                         ["", "http://x/hd.flv"])

    def test_al_cerrar_la_sesion_no_queda_la_tarea_de_datos(self):
        cliente = self._cliente(datos={})
        error = self._sesion(cliente, lambda d: None)
        self.assertIsNone(error)
        self.assertIsNotNone(cliente.tarea_datos)
        self.assertTrue(cliente.tarea_datos.cancelled())


if __name__ == "__main__":
    unittest.main()
