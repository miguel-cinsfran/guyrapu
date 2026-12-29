# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la cola de escritura de TikTok, sin abrir Edge de verdad."""

import json
import logging
import tempfile
import threading
import time
import unittest
from unittest import mock

from guyrapu.capture import (
    tiktok_edge, tiktok_entrada, tiktok_escritura, tiktok_sesion)
from guyrapu.capture.tiktok_escritura import (
    ErrorEscritura, EscritorTikTok, Motivo, interpretar)
from guyrapu.core import rutas_tiktok
from tests.rutas_temporales import redirigir_rutas


def _cuerpo(datos):
    return json.dumps(datos)


def _respuesta_sala(estado=2):
    return {"status": 200, "body": _cuerpo({
        "status_code": 0,
        "data": {"user": {"roomId": "sala-1"},
                 "liveRoom": {"status": estado}},
    })}


class RelojFalso:
    """Reloj de prueba que solo avanza cuando la prueba lo pide."""

    def __init__(self, inicio=100.0):
        self._ahora = inicio
        self._lock = threading.Lock()

    def __call__(self):
        with self._lock:
            return self._ahora

    def avanzar(self, segundos):
        with self._lock:
            self._ahora += segundos


class EdgeDoble:
    """Edge sin navegador: anota pedidos y devuelve lo que la prueba diga."""

    def __init__(self, reloj):
        self.reloj = reloj
        self.abierto = False
        self.cerrado = False
        self.intentos_abrir = 0
        self.sesion = True
        self.usuario_sesion = "cuenta_uno"
        self.identificador_sesion = "1001"
        self.fallo_sesion = None
        self.fallo_abrir = None
        self.fallo_sala = None
        self.fallo_entrar = None
        self.fallo_mensaje = None
        self.respuesta_sala = _respuesta_sala()
        self.respuesta_entrar = {
            "status": 200, "body": _cuerpo({"status_code": 0, "data": {}})}
        self.respuesta_mensaje = {
            "status": 200,
            "body": _cuerpo({"status_code": 0,
                             "data": {"msg_id_str": "mensaje-1"}}),
        }
        self.evento_abriendo = None
        self.liberar_abrir = None
        self.entrar_en_mensaje = None
        self.liberar_mensaje = None
        self.registros = []

    def _anotar(self, tipo, datos):
        self.registros.append((self.reloj(), tipo, datos))

    def abrir(self):
        self.intentos_abrir += 1
        if self.evento_abriendo is not None:
            self.evento_abriendo.set()
        if self.liberar_abrir is not None:
            self.liberar_abrir.wait(5.0)
        if self.fallo_abrir is not None:
            raise self.fallo_abrir
        self.abierto = True
        self._anotar("abrir", None)

    def evaluar(self, funcion, *datos):
        if "/api-live/user/room/" in funcion:
            self._anotar("sala", datos)
            if self.fallo_sala is not None:
                raise self.fallo_sala
            return self.respuesta_sala
        if "/webcast/room/enter/" in funcion:
            self._anotar("entrar", datos)
            if self.fallo_entrar is not None:
                raise self.fallo_entrar
            return self.respuesta_entrar
        if "/webcast/room/chat/" in funcion:
            self._anotar("mensaje", datos)
            if self.fallo_mensaje is not None:
                raise self.fallo_mensaje
            if self.entrar_en_mensaje is not None:
                self.entrar_en_mensaje.set()
            if self.liberar_mensaje is not None:
                self.liberar_mensaje.wait(5.0)
            return self.respuesta_mensaje
        raise AssertionError("función inesperada en el Edge doble")

    def tiene_sesion(self):
        if self.fallo_sesion is not None:
            raise self.fallo_sesion
        return self.sesion

    def usuario(self):
        return self.usuario_sesion

    def identificador(self):
        return self.identificador_sesion

    def cerrar(self):
        self.cerrado = True
        self._anotar("cerrar", None)


class FabricaEdge:
    def __init__(self, reloj, al_crear=None):
        self.reloj = reloj
        self.al_crear = al_crear
        self.creados = []

    def __call__(self):
        edge = EdgeDoble(self.reloj)
        if self.al_crear is not None:
            self.al_crear(len(self.creados), edge)
        self.creados.append(edge)
        return edge


def _esperar(condicion, plazo=3.0):
    limite = time.monotonic() + plazo
    while time.monotonic() < limite:
        if condicion():
            return True
        time.sleep(0.01)
    return bool(condicion())


def _quedo_abierto(escritor):
    # El doble se marca abierto antes de que el hilo anote su último uso.
    with escritor._cond:
        return escritor._edge is not None


def _avisar(escritor):
    with escritor._cond:
        escritor._cond.notify_all()


class _Captor(logging.Handler):
    def __init__(self):
        super().__init__()
        self.lineas = []

    def emit(self, registro):
        self.lineas.append(self.format(registro))


class TestPedidosTikTok(unittest.TestCase):

    def test_los_pedidos_a_la_pagina_viven_en_tiktok_pedidos(self):
        from guyrapu.capture import tiktok_pedidos
        self.assertIn("/api-live/user/room/", tiktok_pedidos._JS_SALA)
        self.assertIn("/webcast/room/enter/", tiktok_pedidos._JS_ENTRAR)
        self.assertIn("/webcast/room/chat/", tiktok_pedidos._JS_MENSAJE)


class TestInterpretar(unittest.TestCase):

    def _falla(self, respuesta, motivo, detalle=None):
        with self.assertRaises(ErrorEscritura) as contexto:
            interpretar(respuesta)
        self.assertEqual(contexto.exception.motivo, motivo)
        if detalle is not None:
            self.assertEqual(contexto.exception.detalle, detalle)

    def test_cero_con_msg_id_esta_bien(self):
        respuesta = {"status": 200, "body": _cuerpo({
            "status_code": 0, "data": {"msg_id_str": "id-7"}})}
        self.assertEqual(interpretar(respuesta), "id-7")

    def test_el_rechazo_deja_su_codigo_en_el_registro(self):
        respuesta = {"status": 200, "body": _cuerpo({
            "status_code": 1001, "data": {"prompts": "Conexión inestable"}})}
        with self.assertLogs(tiktok_escritura.logger, "DEBUG") as registro:
            self._falla(respuesta, Motivo.RECHAZADO, "Conexión inestable")
        self.assertIn("1001", registro.output[0])

    def test_codigo_distinto_es_rechazo_con_prompts(self):
        respuesta = {"status": 200, "body": _cuerpo({
            "status_code": 1001,
            "data": {"prompts": "No puedes escribir ahora",
                     "message": "otro"}})}
        self._falla(respuesta, Motivo.RECHAZADO, "No puedes escribir ahora")

    def test_codigo_distinto_sin_prompts_usa_message(self):
        respuesta = {"status": 200, "body": _cuerpo({
            "status_code": 1001, "data": {"message": "Sala cerrada"}})}
        self._falla(respuesta, Motivo.RECHAZADO, "Sala cerrada")

    def test_http_403_o_429_al_mandar_es_limitado(self):
        for codigo in (403, 429):
            with self.subTest(codigo=codigo):
                self._falla({"status": codigo, "body": ""},
                            Motivo.LIMITADO)

    def test_texto_de_limitado(self):
        from guyrapu.capture import tiktok_textos
        self.assertEqual(
            tiktok_textos.texto(ErrorEscritura(Motivo.LIMITADO)),
            "TikTok no acepta mensajes en este momento. Espera unos minutos "
            "y vuelve a intentarlo.")

    def test_cuerpo_vacio_no_confirmo(self):
        self._falla({"status": 200, "body": ""}, Motivo.NO_CONFIRMO)

    def test_cuerpo_que_no_es_json_no_confirmo(self):
        self._falla({"status": 200, "body": "<html>error</html>"},
                    Motivo.NO_CONFIRMO)

    def test_http_distinto_de_200_no_confirmo(self):
        respuesta = {"status": 502, "body": _cuerpo({
            "status_code": 0, "data": {"msg_id_str": "id-7"}})}
        self._falla(respuesta, Motivo.NO_CONFIRMO)

    def test_cero_sin_msg_id_no_confirmo(self):
        respuesta = {"status": 200,
                     "body": _cuerpo({"status_code": 0, "data": {}})}
        self._falla(respuesta, Motivo.NO_CONFIRMO)


class TestEscrituraTikTok(unittest.TestCase):

    def setUp(self):
        self._tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(redirigir_rutas(self._tmp))
        self.enterContext(mock.patch.object(tiktok_entrada, "ESPERA", 0))

    def _armar(self, reposo=60, al_crear=None):
        reloj = RelojFalso()
        fabrica = FabricaEdge(reloj, al_crear)
        escritor = EscritorTikTok(fabrica, reloj, reposo=reposo)
        self.addCleanup(escritor.cerrar)
        return escritor, reloj, fabrica

    def test_orden_y_espera_minima_entre_mensajes(self):
        escritor, reloj, fabrica = self._armar()
        escritor.preparar()
        self.assertTrue(_esperar(
            lambda: fabrica.creados and fabrica.creados[0].abierto))
        futuros = [escritor.enviar("streamer", texto)
                   for texto in ("uno", "dos", "tres")]
        self.assertTrue(_esperar(futuros[0].done))
        edge = fabrica.creados[0]
        self.assertEqual(edge.registros[-1][2][1], "uno")
        self.assertFalse(_esperar(futuros[1].done, plazo=0.2))
        reloj.avanzar(0.5)
        _avisar(escritor)
        self.assertFalse(_esperar(futuros[1].done, plazo=0.1))
        reloj.avanzar(0.4)
        _avisar(escritor)
        self.assertTrue(_esperar(futuros[1].done))
        self.assertFalse(futuros[2].done())
        reloj.avanzar(0.9)
        _avisar(escritor)
        self.assertTrue(_esperar(futuros[2].done))
        mensajes = [registro for registro in edge.registros
                    if registro[1] == "mensaje"]
        self.assertEqual([registro[2][1] for registro in mensajes],
                         ["uno", "dos", "tres"])
        self.assertGreaterEqual(mensajes[1][0] - mensajes[0][0], 0.9)
        self.assertGreaterEqual(mensajes[2][0] - mensajes[1][0], 0.9)

    def test_preparar_no_bloquea_y_mensaje_espera_a_que_abra(self):
        abriendo = threading.Event()
        liberar = threading.Event()

        def al_crear(_indice, edge):
            edge.evento_abriendo = abriendo
            edge.liberar_abrir = liberar

        escritor, _reloj, fabrica = self._armar(al_crear=al_crear)
        hilo = threading.Thread(target=escritor.preparar)
        hilo.start()
        hilo.join(1.0)
        self.assertFalse(hilo.is_alive())
        self.assertTrue(abriendo.wait(2.0))
        self.assertFalse(fabrica.creados[0].abierto)
        futuro = escritor.enviar("streamer", "espera")
        self.assertFalse(_esperar(futuro.done, plazo=0.15))
        liberar.set()
        self.assertTrue(_esperar(futuro.done))
        self.assertEqual(futuro.result(), "mensaje-1")
        self.assertTrue(fabrica.creados[0].abierto)

    def test_preparar_repetido_no_abre_segundo_y_renueva_reposo(self):
        escritor, reloj, fabrica = self._armar()
        escritor.preparar()
        self.assertTrue(_esperar(lambda: _quedo_abierto(escritor)))
        escritor.preparar()
        self.assertEqual(len(fabrica.creados), 1)
        reloj.avanzar(50.0)
        escritor.preparar()
        reloj.avanzar(20.0)
        _avisar(escritor)
        self.assertFalse(_esperar(
            lambda: fabrica.creados[0].cerrado, plazo=0.2))
        reloj.avanzar(40.0)
        _avisar(escritor)
        self.assertTrue(_esperar(lambda: fabrica.creados[0].cerrado))
        self.assertEqual(len(fabrica.creados), 1)

    def test_cierre_por_reposo_y_reapertura(self):
        escritor, reloj, fabrica = self._armar()
        escritor.preparar()
        self.assertTrue(_esperar(lambda: _quedo_abierto(escritor)))
        reloj.avanzar(60.0)
        _avisar(escritor)
        self.assertTrue(_esperar(lambda: fabrica.creados[0].cerrado))
        futuro = escritor.enviar("streamer", "otra vez")
        self.assertTrue(_esperar(futuro.done))
        self.assertEqual(futuro.result(), "mensaje-1")
        self.assertEqual(len(fabrica.creados), 2)
        self.assertTrue(fabrica.creados[1].abierto)

    def test_no_confirmo_no_se_repite_y_siguiente_usa_edge_nuevo(self):
        def al_crear(indice, edge):
            if indice == 0:
                edge.respuesta_mensaje = {
                    "status": 200,
                    "body": _cuerpo({"status_code": 0, "data": {}}),
                }

        escritor, reloj, fabrica = self._armar(al_crear=al_crear)
        primero = escritor.enviar("streamer", "uno")
        self.assertTrue(_esperar(primero.done))
        with self.assertRaises(ErrorEscritura) as contexto:
            primero.result()
        self.assertEqual(contexto.exception.motivo, Motivo.NO_CONFIRMO)
        primer_edge = fabrica.creados[0]
        self.assertTrue(_esperar(lambda: primer_edge.cerrado))
        mensajes = [r for r in primer_edge.registros if r[1] == "mensaje"]
        self.assertEqual(len(mensajes), 1)
        reloj.avanzar(0.9)
        segundo = escritor.enviar("streamer", "dos")
        self.assertTrue(_esperar(segundo.done))
        self.assertEqual(segundo.result(), "mensaje-1")
        self.assertEqual(len(fabrica.creados), 2)
        self.assertTrue(fabrica.creados[1].abierto)

    def test_perder_conexion_en_mensaje_usa_edge_nuevo(self):
        def al_crear(indice, edge):
            if indice == 0:
                edge.fallo_mensaje = ConnectionResetError("cortada")

        escritor, reloj, fabrica = self._armar(al_crear=al_crear)
        primero = escritor.enviar("streamer", "uno")
        self.assertTrue(_esperar(primero.done))
        with self.assertRaises(ErrorEscritura) as contexto:
            primero.result()
        self.assertEqual(contexto.exception.motivo, Motivo.NO_CONFIRMO)
        self.assertTrue(_esperar(lambda: fabrica.creados[0].cerrado))
        reloj.avanzar(0.9)
        segundo = escritor.enviar("streamer", "dos")
        self.assertTrue(_esperar(segundo.done))
        self.assertEqual(len(fabrica.creados), 2)

    def test_fallo_pidiendo_sala_o_entrando_no_manda_mensaje(self):
        for etapa in ("sala", "entrar"):
            with self.subTest(etapa=etapa):
                def al_crear(_indice, edge, etapa=etapa):
                    setattr(edge, f"fallo_{etapa}",
                            ErrorEscritura(Motivo.PAGINA_NO_CARGO))

                escritor, _reloj, fabrica = self._armar(
                    al_crear=al_crear)
                futuro = escritor.enviar("streamer", "no sale")
                self.assertTrue(_esperar(futuro.done))
                with self.assertRaises(ErrorEscritura) as contexto:
                    futuro.result()
                self.assertEqual(contexto.exception.motivo,
                                 Motivo.PAGINA_NO_CARGO)
                edge = fabrica.creados[0]
                self.assertEqual(
                    [r for r in edge.registros if r[1] == "mensaje"], [])
                self.assertTrue(_esperar(lambda: edge.cerrado))
                escritor.cerrar()

    def test_error_inesperado_antes_del_mensaje_es_pagina_no_cargo(self):
        for etapa in ("sesion", "sala", "entrar"):
            with self.subTest(etapa=etapa):
                def al_crear(_indice, edge, etapa=etapa):
                    setattr(edge, f"fallo_{etapa}",
                            RuntimeError("falla no prevista"))

                escritor, _reloj, fabrica = self._armar(
                    al_crear=al_crear)
                futuro = escritor.enviar("streamer", "no sale")
                self.assertTrue(_esperar(futuro.done))
                with self.assertRaises(ErrorEscritura) as contexto:
                    futuro.result()
                self.assertEqual(contexto.exception.motivo,
                                 Motivo.PAGINA_NO_CARGO)
                edge = fabrica.creados[0]
                self.assertEqual(
                    [r for r in edge.registros if r[1] == "mensaje"], [])
                self.assertTrue(_esperar(lambda: edge.cerrado))
                escritor.cerrar()

    def test_fallo_pidiendo_mensaje_es_no_confirmo(self):
        def al_crear(_indice, edge):
            edge.fallo_mensaje = ErrorEscritura(Motivo.PAGINA_NO_CARGO)

        escritor, _reloj, fabrica = self._armar(al_crear=al_crear)
        futuro = escritor.enviar("streamer", "pudo salir")
        self.assertTrue(_esperar(futuro.done))
        with self.assertRaises(ErrorEscritura) as contexto:
            futuro.result()
        self.assertEqual(contexto.exception.motivo, Motivo.NO_CONFIRMO)
        edge = fabrica.creados[0]
        mensajes = [r for r in edge.registros if r[1] == "mensaje"]
        self.assertEqual(len(mensajes), 1)
        self.assertTrue(_esperar(lambda: edge.cerrado))

    def test_usuario_no_esta_en_directo(self):
        def al_crear(_indice, edge):
            edge.respuesta_sala = _respuesta_sala(estado=4)

        escritor, _reloj, fabrica = self._armar(al_crear=al_crear)
        futuro = escritor.enviar("streamer", "hola")
        self.assertTrue(_esperar(futuro.done))
        with self.assertRaises(ErrorEscritura) as contexto:
            futuro.result()
        self.assertEqual(contexto.exception.motivo,
                         Motivo.NO_EN_DIRECTO)
        edge = fabrica.creados[0]
        self.assertEqual([r for r in edge.registros
                          if r[1] in ("entrar", "mensaje")], [])

    def test_si_la_entrada_se_acepta_despues_el_mensaje_sale_una_vez(self):
        def al_crear(_indice, edge):
            aceptada = edge.respuesta_entrar
            edge.respuesta_entrar = {
                "status": 200,
                "body": _cuerpo({"status_code": 4003098,
                                 "data": {"prompts": "Conexión inestable"}}),
            }
            anotar = edge._anotar

            def _anotar(tipo, datos):
                anotar(tipo, datos)
                if [r[1] for r in edge.registros].count("entrar") == 3:
                    edge.respuesta_entrar = aceptada

            edge._anotar = _anotar

        escritor, _reloj, fabrica = self._armar(al_crear=al_crear)
        futuro = escritor.enviar("streamer", "hola")
        self.assertTrue(_esperar(futuro.done))
        self.assertEqual(futuro.result(), "mensaje-1")
        tipos = [r[1] for r in fabrica.creados[0].registros]
        self.assertEqual((tipos.count("entrar"), tipos.count("mensaje")), (3, 1))

    def test_cerrar_no_espera_a_los_intentos_de_entrada(self):
        def al_crear(_indice, edge):
            edge.respuesta_entrar = {
                "status": 200, "body": _cuerpo({"status_code": 4003098})}

        escritor, _reloj, fabrica = self._armar(al_crear=al_crear)
        with mock.patch.object(tiktok_entrada, "ESPERA", 20):
            futuro = escritor.enviar("streamer", "hola")
            self.assertTrue(_esperar(lambda: fabrica.creados and any(
                r[1] == "entrar" for r in fabrica.creados[0].registros)))
            inicio = time.monotonic()
            escritor.cerrar()
        self.assertLess(time.monotonic() - inicio, 5)
        self.assertIsInstance(futuro.exception(), ErrorEscritura)

    def test_rechazo_al_entrar_no_manda_mensaje(self):
        def al_crear(_indice, edge):
            edge.respuesta_entrar = {
                "status": 200,
                "body": _cuerpo({"status_code": 100,
                                 "data": {"prompts": "Sala llena"}}),
            }

        escritor, _reloj, fabrica = self._armar(al_crear=al_crear)
        futuro = escritor.enviar("streamer", "hola")
        self.assertTrue(_esperar(futuro.done))
        with self.assertRaises(ErrorEscritura) as contexto:
            futuro.result()
        self.assertEqual(contexto.exception.motivo, Motivo.RECHAZADO)
        self.assertEqual(contexto.exception.detalle, "Sala llena")
        edge = fabrica.creados[0]
        self.assertEqual(
            [r[1] for r in edge.registros].count("entrar"), 1)
        self.assertEqual([r for r in edge.registros
                          if r[1] == "mensaje"], [])

    def test_p4_http_403_o_429_al_entrar_es_limitado_y_descarta_edge(self):
        for codigo in (403, 429):
            with self.subTest(codigo=codigo):
                def al_crear(indice, edge, codigo=codigo):
                    if indice == 0:
                        edge.respuesta_entrar = {
                            "status": codigo, "body": ""}

                escritor, reloj, fabrica = self._armar(
                    al_crear=al_crear)
                futuro = escritor.enviar("streamer", "hola")
                self.assertTrue(_esperar(futuro.done))
                with self.assertRaises(ErrorEscritura) as contexto:
                    futuro.result()
                self.assertEqual(contexto.exception.motivo, Motivo.LIMITADO)
                edge = fabrica.creados[0]
                self.assertEqual([r for r in edge.registros
                                  if r[1] == "mensaje"], [])
                self.assertTrue(_esperar(lambda: edge.cerrado))
                self.assertEqual(len(fabrica.creados), 1)
                self.assertFalse(futuro.cancelled())
                reloj.avanzar(0.9)
                _avisar(escritor)
                segundo = escritor.enviar("streamer", "otra vez")
                self.assertTrue(_esperar(segundo.done))
                self.assertEqual(segundo.result(), "mensaje-1")
                self.assertEqual(len(fabrica.creados), 2)
                escritor.cerrar()

    def test_p4_http_403_o_429_al_mandar_es_limitado_y_descarta_edge(self):
        for codigo in (403, 429):
            with self.subTest(codigo=codigo):
                def al_crear(indice, edge, codigo=codigo):
                    if indice == 0:
                        edge.respuesta_mensaje = {
                            "status": codigo, "body": ""}

                escritor, reloj, fabrica = self._armar(
                    al_crear=al_crear)
                futuro = escritor.enviar("streamer", "hola")
                self.assertTrue(_esperar(futuro.done))
                with self.assertRaises(ErrorEscritura) as contexto:
                    futuro.result()
                self.assertEqual(contexto.exception.motivo, Motivo.LIMITADO)
                edge = fabrica.creados[0]
                mensajes = [r for r in edge.registros
                            if r[1] == "mensaje"]
                self.assertEqual(len(mensajes), 1)
                self.assertTrue(_esperar(lambda: edge.cerrado))
                self.assertEqual(len(fabrica.creados), 1)
                reloj.avanzar(0.9)
                _avisar(escritor)
                segundo = escritor.enviar("streamer", "otra vez")
                self.assertTrue(_esperar(segundo.done))
                self.assertEqual(segundo.result(), "mensaje-1")
                self.assertEqual(len(fabrica.creados), 2)
                escritor.cerrar()

    def test_sin_sesion_borra_la_marca(self):
        tiktok_sesion.marcar_sesion("cuenta_uno", "1001")
        self.assertTrue(tiktok_sesion.hay_sesion())
        self.assertEqual(tiktok_sesion.usuario(), "cuenta_uno")
        self.assertEqual(tiktok_sesion.identificador(), "1001")

        def al_crear(_indice, edge):
            edge.sesion = False

        escritor, _reloj, _fabrica = self._armar(al_crear=al_crear)
        try:
            futuro = escritor.enviar("streamer", "hola")
            self.assertTrue(_esperar(futuro.done))
            with self.assertRaises(ErrorEscritura) as contexto:
                futuro.result()
            self.assertEqual(contexto.exception.motivo,
                             Motivo.SIN_SESION)
            self.assertFalse(tiktok_sesion.hay_sesion())
            self.assertEqual(tiktok_sesion.usuario(), "")
            self.assertEqual(tiktok_sesion.identificador(), "")
        finally:
            escritor.cerrar()

    def test_abrir_con_sesion_renueva_el_usuario_de_la_marca(self):
        captor = _Captor()
        raiz = logging.getLogger()
        nivel = raiz.level
        captor.setLevel(logging.DEBUG)
        raiz.addHandler(captor)
        raiz.setLevel(logging.DEBUG)

        def al_crear(indice, edge):
            edge.usuario_sesion = f"cuenta-{indice + 1}"
            edge.identificador_sesion = str(1001 + indice)

        escritor, _reloj, fabrica = self._armar(al_crear=al_crear)
        try:
            escritor.preparar()
            self.assertTrue(_esperar(
                lambda: fabrica.creados and fabrica.creados[0].abierto))
            self.assertTrue(_esperar(
                lambda: tiktok_sesion.usuario() == "cuenta-1"))
            self.assertEqual(tiktok_sesion.identificador(), "1001")
            self.assertTrue(tiktok_sesion.hay_sesion())
            escritor.cerrar()
            escritor.preparar()
            self.assertTrue(_esperar(
                lambda: len(fabrica.creados) == 2
                and fabrica.creados[1].abierto))
            self.assertTrue(_esperar(
                lambda: tiktok_sesion.usuario() == "cuenta-2"))
            self.assertEqual(tiktok_sesion.identificador(), "1002")
        finally:
            raiz.removeHandler(captor)
            raiz.setLevel(nivel)
        registro = "\n".join(captor.lineas)
        for prohibido in ("cuenta-1", "cuenta-2", "1001", "1002"):
            self.assertNotIn(prohibido, registro)

    def test_abrir_con_sesion_sin_dato_deja_sesion_con_usuario_vacio(self):
        def al_crear(_indice, edge):
            edge.usuario_sesion = ""
            edge.identificador_sesion = ""

        escritor, _reloj, fabrica = self._armar(al_crear=al_crear)
        escritor.preparar()
        self.assertTrue(_esperar(
            lambda: fabrica.creados and fabrica.creados[0].abierto))
        self.assertTrue(_esperar(tiktok_sesion.hay_sesion))
        self.assertEqual(tiktok_sesion.usuario(), "")
        self.assertEqual(tiktok_sesion.identificador(), "")

    def test_motivos_al_abrir_llegan_al_future(self):
        for motivo in (Motivo.SIN_EDGE, Motivo.PERFIL_EN_USO,
                       Motivo.PAGINA_NO_CARGO):
            with self.subTest(motivo=motivo):
                def al_crear(_indice, edge, motivo=motivo):
                    edge.fallo_abrir = ErrorEscritura(motivo)

                escritor, _reloj, _fabrica = self._armar(
                    al_crear=al_crear)
                futuro = escritor.enviar("streamer", "hola")
                self.assertTrue(_esperar(futuro.done))
                with self.assertRaises(ErrorEscritura) as contexto:
                    futuro.result()
                self.assertEqual(contexto.exception.motivo, motivo)
                escritor.cerrar()

    def test_preparar_que_falla_no_reintenta_y_enviar_reintenta(self):
        def al_crear(indice, edge):
            motivo = (Motivo.SIN_EDGE if indice == 0
                      else Motivo.PERFIL_EN_USO)
            edge.fallo_abrir = ErrorEscritura(motivo)

        escritor, _reloj, fabrica = self._armar(al_crear=al_crear)
        escritor.preparar()
        self.assertTrue(_esperar(
            lambda: len(fabrica.creados) == 1
            and fabrica.creados[0].intentos_abrir == 1))
        self.assertFalse(_esperar(
            lambda: len(fabrica.creados) > 1, plazo=0.2))
        futuro = escritor.enviar("streamer", "hola")
        self.assertTrue(_esperar(futuro.done))
        with self.assertRaises(ErrorEscritura) as contexto:
            futuro.result()
        self.assertEqual(contexto.exception.motivo,
                         Motivo.PERFIL_EN_USO)
        self.assertEqual(len(fabrica.creados), 2)

    def test_cancelar_durante_el_envio_no_mata_el_hilo(self):
        escritor, _reloj, fabrica = self._armar()
        escritor.preparar()
        self.assertTrue(_esperar(
            lambda: fabrica.creados and fabrica.creados[0].abierto))
        edge = fabrica.creados[0]
        edge.entrar_en_mensaje = threading.Event()
        edge.liberar_mensaje = threading.Event()
        futuro = escritor.enviar("streamer", "en curso")
        self.assertTrue(edge.entrar_en_mensaje.wait(2.0))
        self.assertFalse(futuro.cancel())
        edge.liberar_mensaje.set()
        self.assertTrue(_esperar(futuro.done))
        self.assertEqual(futuro.result(), "mensaje-1")

    def test_cancelar_pendiente_al_abrir_falla_con_un_solo_edge(self):
        abriendo = threading.Event()
        liberar = threading.Event()

        def al_crear(_indice, edge):
            edge.fallo_abrir = ErrorEscritura(Motivo.SIN_EDGE)
            edge.evento_abriendo = abriendo
            edge.liberar_abrir = liberar

        escritor, _reloj, fabrica = self._armar(al_crear=al_crear)
        primero = escritor.enviar("streamer", "uno")
        self.assertTrue(abriendo.wait(2.0))
        segundo = escritor.enviar("streamer", "dos")
        self.assertTrue(primero.cancel())
        liberar.set()
        self.assertTrue(_esperar(segundo.done))
        with self.assertRaises(ErrorEscritura) as contexto:
            segundo.result()
        self.assertEqual(contexto.exception.motivo, Motivo.SIN_EDGE)
        self.assertEqual(len(fabrica.creados), 1)

    def test_hilo_caido_falla_pendientes_y_cierra_edge(self):
        escritor, reloj, fabrica = self._armar()
        escritor.preparar()
        self.assertTrue(_esperar(
            lambda: fabrica.creados and fabrica.creados[0].abierto))
        edge = fabrica.creados[0]
        primero = escritor.enviar("streamer", "uno")
        self.assertTrue(_esperar(primero.done))
        segundo = escritor.enviar("streamer", "dos")
        tercero = escritor.enviar("streamer", "tres")
        with mock.patch.object(
                escritor, "_tomar_pedido",
                side_effect=RuntimeError("falla inesperada")):
            reloj.avanzar(0.9)
            _avisar(escritor)
            self.assertTrue(_esperar(
                lambda: segundo.done() and tercero.done(), plazo=1.5))
        for futuro in (segundo, tercero):
            with self.assertRaises(ErrorEscritura) as contexto:
                futuro.result()
            self.assertEqual(contexto.exception.motivo,
                             Motivo.PAGINA_NO_CARGO)
        self.assertTrue(_esperar(lambda: edge.cerrado, plazo=1.5))

    def test_cerrar_cancela_los_mensajes_en_espera(self):
        escritor, _reloj, fabrica = self._armar()
        escritor.preparar()
        self.assertTrue(_esperar(
            lambda: fabrica.creados and fabrica.creados[0].abierto))
        primero = escritor.enviar("streamer", "uno")
        self.assertTrue(_esperar(primero.done))
        segundo = escritor.enviar("streamer", "dos")
        tercero = escritor.enviar("streamer", "tres")
        escritor.cerrar()
        self.assertEqual(primero.result(), "mensaje-1")
        self.assertTrue(segundo.cancelled())
        self.assertTrue(tercero.cancelled())
        self.assertTrue(fabrica.creados[0].cerrado)


class TestCompartido(unittest.TestCase):

    def setUp(self):
        self._tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(redirigir_rutas(self._tmp))

    def test_compartido_crea_uno_solo_y_cerrar_compartido_lo_cierra(self):
        creados = []

        def fabrica(crear_edge, reloj, reposo=60):
            escritor = mock.Mock()
            escritor.crear_edge = crear_edge
            escritor.reloj = reloj
            escritor.reposo = reposo
            escritor.cerrado = 0
            escritor.cerrar.side_effect = (
                lambda: setattr(escritor, "cerrado", escritor.cerrado + 1))
            creados.append(escritor)
            return escritor

        class EdgeFalso:
            def __init__(self, perfil, origen):
                self.perfil = perfil
                self.origen = origen

        with mock.patch.object(tiktok_escritura, "_compartido", None), \
                mock.patch.object(
                    tiktok_escritura, "EscritorTikTok",
                    side_effect=fabrica) as clase, \
                mock.patch.object(
                    tiktok_edge, "EdgeInvisible", EdgeFalso), \
                mock.patch.object(
                    tiktok_escritura.time, "monotonic",
                    return_value=77.0):
            tiktok_escritura.cerrar_compartido()
            self.assertEqual(clase.call_count, 0)
            primero = tiktok_escritura.compartido()
            segundo = tiktok_escritura.compartido()
            self.assertIs(primero, segundo)
            self.assertEqual(clase.call_count, 1)
            crear_edge, reloj = clase.call_args.args
            self.assertEqual(reloj(), 77.0)
            edge = crear_edge()
            self.assertEqual(edge.perfil, rutas_tiktok.perfil())
            self.assertEqual(edge.origen, tiktok_edge.ORIGEN)
            tiktok_escritura.cerrar_compartido()
            self.assertEqual(primero.cerrado, 1)
            self.assertIs(tiktok_escritura.compartido(), primero)
            self.assertEqual(clase.call_count, 1)


if __name__ == "__main__":
    unittest.main()
