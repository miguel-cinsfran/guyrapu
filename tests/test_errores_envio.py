# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Clasificación y descripción de errores al enviar mensajes al chat."""

import types
import unittest

from guyrapu.youtube import errores_envio


class HttpError(Exception):
    """Doble con el nombre y la forma del HttpError de googleapiclient."""

    def __init__(self, status, motivos, texto="detalle interno"):
        super().__init__(texto)
        self.resp = types.SimpleNamespace(status=status)
        self.error_details = [{"reason": motivo} for motivo in motivos]


def _clase(nombre):
    return type(nombre, (Exception,), {})


class TestDescribirError(unittest.TestCase):
    def test_http_error_lleva_codigo_y_motivos_sin_texto_ajeno(self):
        exc = HttpError(
            403, ["rateLimitExceeded"],
            "HttpError 403 POST https://youtube.googleapis.com/x "
            "mensaje enviado LCID-exclusivo")
        descripcion = errores_envio.describir_error(exc)
        self.assertEqual(descripcion, "HttpError 403 rateLimitExceeded")
        for ajeno in ("POST", "https://", "mensaje enviado", "LCID-exclusivo"):
            self.assertNotIn(ajeno, descripcion)

    def test_http_error_con_varios_motivos(self):
        self.assertEqual(
            errores_envio.describir_error(
                HttpError(503, ["backendError", "internalError"])),
            "HttpError 503 backendError internalError")

    def test_error_comun_solo_deja_el_nombre_de_la_clase(self):
        self.assertEqual(
            errores_envio.describir_error(RuntimeError("detalle privado")),
            "RuntimeError")


class TestEsPasajero(unittest.TestCase):
    def test_http_500_o_mas_es_pasajero(self):
        for status in (500, 503, 599):
            with self.subTest(status=status):
                self.assertTrue(
                    errores_envio.es_pasajero(HttpError(status, [])))
        for status in (400, 403, 499):
            with self.subTest(status=status):
                self.assertFalse(
                    errores_envio.es_pasajero(HttpError(status, [])))

    def test_http_con_motivo_pasajero(self):
        for motivo in ("rateLimitExceeded", "backendError", "internalError"):
            with self.subTest(motivo=motivo):
                self.assertTrue(
                    errores_envio.es_pasajero(HttpError(403, [motivo])))

    def test_http_con_otro_motivo_no_es_pasajero(self):
        self.assertFalse(
            errores_envio.es_pasajero(HttpError(403, ["forbidden"])))

    def test_excepciones_de_red_por_nombre_de_clase(self):
        casos = [
            TimeoutError("x"),
            ConnectionError("x"),
            ConnectionResetError("x"),
            _clase("ServerNotFoundError")("x"),
            _clase("timeout")("x"),
        ]
        for exc in casos:
            with self.subTest(clase=type(exc).__name__):
                self.assertTrue(errores_envio.es_pasajero(exc))

    def test_runtime_error_con_texto_pasajero_no_es_pasajero(self):
        self.assertFalse(
            errores_envio.es_pasajero(RuntimeError("rateLimitExceeded")))
        self.assertFalse(
            errores_envio.es_pasajero(ValueError("backendError")))


if __name__ == "__main__":
    unittest.main()
