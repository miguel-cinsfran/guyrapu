# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la conexión corta con OBS, sin interfaz gráfica."""

import json
import threading
import unittest
from unittest import mock

from websockets.exceptions import ConnectionClosed
from websockets.sync.server import serve

from guyrapu.obs import conexion_corta, obs_cliente


class ClienteFalso:
    def __init__(self, fallo_al_conectar=None, fallo_al_cerrar=None):
        self.fallo_al_conectar = fallo_al_conectar
        self.fallo_al_cerrar = fallo_al_cerrar
        self.conectado = False
        self.cerrado = False

    def conectar(self):
        if self.fallo_al_conectar is not None:
            raise self.fallo_al_conectar
        self.conectado = True

    def cerrar(self):
        self.cerrado = True
        if self.fallo_al_cerrar is not None:
            raise self.fallo_al_cerrar


class TestAbierta(unittest.TestCase):

    def test_conecta_entrega_y_cierra_al_salir(self):
        cliente = ClienteFalso()
        with conexion_corta.abierta(lambda: cliente) as entregado:
            self.assertIs(entregado, cliente)
            self.assertTrue(cliente.conectado)
        self.assertTrue(cliente.cerrado)

    def test_sin_crear_usa_el_cliente_y_los_ajustes_al_llamar(self):
        cliente = ClienteFalso()
        with mock.patch.object(obs_cliente, "leer_ajustes",
                               return_value=mock.sentinel.ajustes) as leer, \
                mock.patch.object(obs_cliente, "ClienteObs",
                                  return_value=cliente) as crear:
            with conexion_corta.abierta() as entregado:
                self.assertIs(entregado, cliente)
        leer.assert_called_once_with()
        crear.assert_called_once_with(mock.sentinel.ajustes)
        self.assertTrue(cliente.cerrado)

    def test_crear_propio_entrega_el_gestor(self):
        gestor = ClienteFalso()
        with conexion_corta.abierta(lambda: gestor) as entregado:
            self.assertIs(entregado, gestor)
        self.assertTrue(gestor.conectado)
        self.assertTrue(gestor.cerrado)

    def test_fallo_al_conectar_cierra_y_no_entrega(self):
        error = obs_cliente.ObsError("sin OBS")
        cliente = ClienteFalso(fallo_al_conectar=error)
        with self.assertRaises(obs_cliente.ObsError) as contexto:
            with conexion_corta.abierta(lambda: cliente):
                self.fail("no debe entregar el cliente")
        self.assertIs(contexto.exception, error)
        self.assertTrue(cliente.cerrado)

    def test_fallo_en_la_operacion_cierra_y_propaga(self):
        cliente = ClienteFalso()
        with self.assertRaises(ValueError):
            with conexion_corta.abierta(lambda: cliente):
                raise ValueError("falló la operación")
        self.assertTrue(cliente.cerrado)

    def test_fallo_al_cerrar_tras_el_exito_no_tapa_el_resultado(self):
        cliente = ClienteFalso(fallo_al_cerrar=OSError("no cierra"))
        resultado = None
        with self.assertLogs(conexion_corta.logger, level="DEBUG"):
            with conexion_corta.abierta(lambda: cliente):
                resultado = "listo"
        self.assertEqual(resultado, "listo")
        self.assertTrue(cliente.cerrado)

    def test_fallo_al_cerrar_tras_el_error_conserva_el_error(self):
        cliente = ClienteFalso(fallo_al_cerrar=OSError("no cierra"))
        with self.assertLogs(conexion_corta.logger, level="DEBUG"):
            with self.assertRaisesRegex(ValueError, "de la operación"):
                with conexion_corta.abierta(lambda: cliente):
                    raise ValueError("de la operación")
        self.assertTrue(cliente.cerrado)


def _atender_obs(conexion):
    conexion.send(json.dumps({"op": 0, "d": {"rpcVersion": 1}}))
    conexion.recv()
    conexion.send(json.dumps({"op": 2, "d": {}}))
    try:
        conexion.recv()
    except ConnectionClosed:
        return


class TestServidorLocal(unittest.TestCase):

    def test_conecta_con_un_obs_local_y_cierra_al_salir(self):
        with serve(_atender_obs, "127.0.0.1", 0) as escucha:
            puerto = escucha.socket.getsockname()[1]
            hilo = threading.Thread(target=escucha.serve_forever, daemon=True)
            hilo.start()
            ajustes = obs_cliente.AjustesObs(True, puerto, "")
            try:
                with mock.patch.object(obs_cliente, "leer_ajustes",
                                       return_value=ajustes):
                    with conexion_corta.abierta() as cliente:
                        self.assertTrue(cliente.conectado)
                self.assertFalse(cliente.conectado)
            finally:
                escucha.shutdown()
                hilo.join(2)


if __name__ == "__main__":
    unittest.main()
