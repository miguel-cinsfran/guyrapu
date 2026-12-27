# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la firma Ed25519 de las releases."""

import base64
import unittest
from unittest import mock

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from guyrapu.core import firma_release


def _publica(privada):
    crudo = privada.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return base64.b64encode(crudo).decode("ascii")


def _firmar(privada, datos):
    return base64.b64encode(privada.sign(datos))


class TestFirmaRelease(unittest.TestCase):

    def setUp(self):
        self.privada = Ed25519PrivateKey.generate()
        parche = mock.patch.object(
            firma_release, "CLAVE_PUBLICA", _publica(self.privada))
        parche.start()
        self.addCleanup(parche.stop)

    def test_firma_valida_da_verdadero(self):
        datos = b"ab12" * 16 + b"  App-2.3.0.zip"
        self.assertTrue(
            firma_release.firma_valida(datos, _firmar(self.privada, datos)))

    def test_un_byte_cambiado_da_falso(self):
        datos = b"ab12" * 16 + b"  App-2.3.0.zip"
        firma = _firmar(self.privada, datos)
        self.assertFalse(
            firma_release.firma_valida(datos + b"x", firma))

    def test_firma_de_otra_clave_da_falso(self):
        datos = b"ab12" * 16
        otra = Ed25519PrivateKey.generate()
        self.assertFalse(
            firma_release.firma_valida(datos, _firmar(otra, datos)))

    def test_base64_roto_da_falso(self):
        self.assertFalse(
            firma_release.firma_valida(b"ab12" * 16, b"no es base64!!"))

    def test_firma_vacia_da_falso(self):
        self.assertFalse(firma_release.firma_valida(b"ab12" * 16, b""))

    def test_firma_de_largo_equivocado_da_falso(self):
        self.assertFalse(firma_release.firma_valida(
            b"ab12" * 16, base64.b64encode(b"corto")))


if __name__ == "__main__":
    unittest.main()
