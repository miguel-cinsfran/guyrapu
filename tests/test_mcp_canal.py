# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del canal TCP local, con sockets de verdad."""

import json
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from guyrapu.mcp import atender
from guyrapu.mcp import canal as modulo_canal
from guyrapu.mcp.canal import Canal
from tests.rutas_temporales import redirigir_rutas


def _leer_linea(conexion):
    datos = b""
    while b"\n" not in datos:
        trozo = conexion.recv(65536)
        if not trozo:
            return None
        datos += trozo
    return datos.split(b"\n", 1)[0].decode("utf-8")


def _pedir(puerto, clave, herramienta, argumentos=None, timeout=3.0,
           cliente=None):
    with socket.create_connection(("127.0.0.1", puerto), timeout=timeout) as conexion:
        conexion.settimeout(timeout)
        pedido = {"key": clave, "tool": herramienta,
                  "arguments": argumentos or {}}
        if cliente is not None:
            pedido["client"] = cliente
        conexion.sendall((json.dumps(pedido) + "\n").encode("utf-8"))
        linea = _leer_linea(conexion)
    return json.loads(linea)


def _eco(pedido, plazo):
    return {"ok": True, "parts": [{"text": "eco " + pedido["tool"]}]}


class TestCanal(unittest.TestCase):

    def _arrancar(self, despachar=_eco, **opciones):
        opciones.setdefault("timeout_pedido", 5.0)
        opciones.setdefault("timeout_respuesta", 5.0)
        canal = Canal(despachar, "a" * 48, **opciones)
        puerto = canal.iniciar()
        self.addCleanup(canal.detener)
        return canal, puerto

    def test_escucha_en_un_puerto_que_elige_el_sistema(self):
        _canal, puerto = self._arrancar()
        self.assertIsInstance(puerto, int)
        self.assertGreater(puerto, 0)
        self.assertEqual(modulo_canal.HOST, "127.0.0.1")

    def test_con_la_clave_buena_responde(self):
        _canal, puerto = self._arrancar()
        respuesta = _pedir(puerto, "a" * 48, "status_get")
        self.assertIs(respuesta["ok"], True)
        self.assertEqual(respuesta["parts"][0]["text"], "eco status_get")

    def test_p1_el_pedido_lleva_el_nombre_del_cliente_al_despachar(self):
        vistos = []
        _canal, puerto = self._arrancar(
            despachar=lambda pedido, plazo: vistos.append(pedido) or
            {"ok": True, "parts": [{"text": "eco"}]})
        _pedir(puerto, "a" * 48, "status_get", cliente="claude-code")
        self.assertEqual(vistos[0].get("client"), "claude-code")

    def test_p1_un_pedido_sin_el_campo_sigue_andando_sin_nombre(self):
        vistos = []
        _canal, puerto = self._arrancar(
            despachar=lambda pedido, plazo: vistos.append(pedido) or
            {"ok": True, "parts": [{"text": "eco"}]})
        _pedir(puerto, "a" * 48, "status_get")
        self.assertNotIn("client", vistos[0])

    def test_con_la_clave_mala_rechaza(self):
        _canal, puerto = self._arrancar()
        respuesta = _pedir(puerto, "b" * 48, "status_get")
        self.assertIs(respuesta["ok"], False)

    def test_una_linea_que_no_es_json_se_rechaza(self):
        _canal, puerto = self._arrancar()
        with socket.create_connection(("127.0.0.1", puerto), timeout=3) as conexion:
            conexion.sendall(b"esto no es json\n")
            respuesta = json.loads(_leer_linea(conexion))
        self.assertIs(respuesta["ok"], False)

    def test_una_conexion_callada_no_traba_a_otra(self):
        _canal, puerto = self._arrancar(timeout_pedido=10.0)
        callada = socket.create_connection(("127.0.0.1", puerto), timeout=5)
        try:
            respuesta = _pedir(puerto, "a" * 48, "status_get")
            self.assertIs(respuesta["ok"], True)
        finally:
            callada.close()

    def test_una_lenta_se_suelta_al_vencer_su_plazo(self):
        _canal, puerto = self._arrancar(timeout_pedido=0.3)
        with socket.create_connection(("127.0.0.1", puerto), timeout=3) as conexion:
            conexion.settimeout(3)
            conexion.sendall(b'{"key": "a')
            respuesta = json.loads(_leer_linea(conexion))
        self.assertIs(respuesta["ok"], False)
        self.assertIn("did not receive", respuesta["parts"][0]["text"])

    def test_un_pedido_de_mas_de_cuatro_mib_no_se_ejecuta(self):
        llamadas = []
        _canal, puerto = self._arrancar(
            despachar=lambda pedido, plazo: llamadas.append(pedido))
        exceso = b"x" * (modulo_canal.MAX_BYTES + 1)
        with socket.create_connection(("127.0.0.1", puerto), timeout=5) as conexion:
            conexion.settimeout(5)
            try:
                conexion.sendall(exceso)
            except OSError:
                pass
            try:
                linea = _leer_linea(conexion)
            except OSError:
                linea = None
        self.assertEqual([], llamadas)
        if linea is not None:
            self.assertIs(json.loads(linea)["ok"], False)

    def test_la_novena_conexion_se_cierra_sin_respuesta(self):
        llegaron = [0]
        liberar = threading.Event()
        candado = threading.Lock()

        def bloquear(pedido, plazo):
            with candado:
                llegaron[0] += 1
            liberar.wait(5)
            return {"ok": True, "parts": [{"text": "tarde"}]}

        _canal, puerto = self._arrancar(
            despachar=bloquear, timeout_pedido=10.0, timeout_respuesta=10.0)
        abiertas = []
        try:
            for _ in range(modulo_canal.MAX_CONEXIONES):
                conexion = socket.create_connection(("127.0.0.1", puerto), timeout=5)
                conexion.sendall(b'{"key": "%s", "tool": "status_get"}\n'
                                 % (b"a" * 48))
                abiertas.append(conexion)
            limite = time.monotonic() + 5
            while llegaron[0] < modulo_canal.MAX_CONEXIONES and time.monotonic() < limite:
                time.sleep(0.02)
            self.assertEqual(llegaron[0], modulo_canal.MAX_CONEXIONES)
            with socket.create_connection(("127.0.0.1", puerto), timeout=3) as novena:
                novena.settimeout(2)
                self.assertEqual(novena.recv(1), b"")
        finally:
            liberar.set()
            for conexion in abiertas:
                conexion.close()

    def test_sin_respuesta_del_despachador_dice_que_no_se_hizo_y_se_puede_reintentar(self):
        _canal, puerto = self._arrancar(
            despachar=lambda pedido, plazo: None)
        respuesta = _pedir(puerto, "a" * 48, "status_get")
        self.assertIs(respuesta["ok"], False)
        self.assertIn("try again", respuesta["parts"][0]["text"])

    def test_un_pedido_vencido_no_se_ejecuta(self):
        ejecutada = []

        def espia(argumentos, contexto):
            ejecutada.append(time.monotonic())
            return [{"text": "no debería"}]

        registro = ({
            "name": "fake_get",
            "description": "para la prueba",
            "input_schema": {
                "type": "object", "properties": {},
                "additionalProperties": False,
            },
            "lectura": True,
        },)

        def despachar_tarde(pedido, plazo):
            time.sleep(0.25)
            return atender.atender(
                pedido, {"version": "9.9.9", "idioma": "es"},
                solo_mirar=lambda: False, plazo=plazo,
                registro_herramientas=registro)

        with tempfile.TemporaryDirectory() as tmp:
            with redirigir_rutas(Path(tmp)):
                with mock.patch.dict(atender.ATENDER, {"fake_get": espia}):
                    _canal, puerto = self._arrancar(
                        despachar=despachar_tarde, timeout_respuesta=0.15)
                    respuesta = _pedir(puerto, "a" * 48, "fake_get")
        self.assertEqual([], ejecutada)
        self.assertIs(respuesta["ok"], False)
        self.assertEqual(respuesta["parts"][0]["text"], atender.VENCIDO)


if __name__ == "__main__":
    unittest.main()
