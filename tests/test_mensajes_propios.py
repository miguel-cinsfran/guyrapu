# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas puras de cómo se reconoce el mensaje propio que vuelve por TikTok."""

import unittest
from unittest import mock

from guyrapu.capture import mensajes_propios, mensajes_vistos


def _uid():
    return "UID"


class TestMensajesPropios(unittest.TestCase):

    def setUp(self):
        mensajes_propios.reiniciar()
        mensajes_vistos.reiniciar()
        self.addCleanup(mensajes_propios.reiniciar)
        self.addCleanup(mensajes_vistos.reiniciar)

    def test_una_anotacion_descarta_una_sola_vez(self):
        mensajes_propios.anotar("hola", 100.0)
        self.assertTrue(mensajes_propios.es_propio(
            "UID", "hola", _uid, 110.0))
        self.assertFalse(mensajes_propios.es_propio(
            "UID", "hola", _uid, 111.0))

    def test_dos_anotaciones_del_mismo_texto_descartan_dos_veces(self):
        mensajes_propios.anotar("hola", 100.0)
        mensajes_propios.anotar("hola", 101.0)
        self.assertTrue(mensajes_propios.es_propio(
            "UID", "hola", _uid, 110.0))
        self.assertTrue(mensajes_propios.es_propio(
            "UID", "hola", _uid, 111.0))
        self.assertFalse(mensajes_propios.es_propio(
            "UID", "hola", _uid, 112.0))

    def test_el_mismo_texto_de_otra_cuenta_no_se_descarta(self):
        mensajes_propios.anotar("hola", 100.0)
        self.assertFalse(mensajes_propios.es_propio(
            "OTRA", "hola", _uid, 110.0))
        self.assertTrue(mensajes_propios.es_propio(
            "UID", "hola", _uid, 111.0))

    def test_el_mismo_texto_con_otra_cuenta_en_el_canal_no_se_descarta(self):
        mensajes_propios.anotar("hola", 100.0)
        self.assertFalse(mensajes_propios.es_propio(
            "UID", "hola", lambda: "OTRA", 110.0))
        self.assertTrue(mensajes_propios.es_propio(
            "UID", "hola", _uid, 111.0))

    def test_la_misma_cuenta_con_otro_texto_no_se_descarta(self):
        mensajes_propios.anotar("hola", 100.0)
        self.assertFalse(mensajes_propios.es_propio(
            "UID", "otra cosa", _uid, 110.0))
        self.assertTrue(mensajes_propios.es_propio(
            "UID", "hola", _uid, 111.0))

    def test_no_cuentan_los_espacios_de_mas(self):
        mensajes_propios.anotar("  hola   mundo  ", 100.0)
        self.assertTrue(mensajes_propios.es_propio(
            "UID", "hola mundo", _uid, 110.0))

    def test_pasados_sesenta_segundos_ya_no_se_descarta(self):
        mensajes_propios.anotar("hola", 100.0)
        self.assertFalse(mensajes_propios.es_propio(
            "UID", "hola", _uid, 160.0))
        self.assertTrue(mensajes_propios.es_propio(
            "UID", "hola", _uid, 159.9))

    def test_una_anotacion_vencida_no_tapa_otra_nueva_del_mismo_texto(self):
        mensajes_propios.anotar("hola", 100.0)
        mensajes_propios.anotar("hola", 200.0)
        self.assertTrue(mensajes_propios.es_propio(
            "UID", "hola", _uid, 210.0))

    def test_sin_identificador_no_se_descarta_nada(self):
        mensajes_propios.anotar("hola", 100.0)
        self.assertFalse(mensajes_propios.es_propio(
            "UID", "hola", lambda: "", 110.0))
        self.assertTrue(mensajes_propios.es_propio(
            "UID", "hola", _uid, 111.0))

    def test_sin_texto_anotado_no_se_lee_el_identificador(self):
        identificar = mock.Mock(return_value="UID")
        self.assertFalse(mensajes_propios.es_propio(
            "UID", "hola", identificar, 110.0))
        identificar.assert_not_called()

    def test_con_la_anotacion_vencida_no_se_lee_el_identificador(self):
        mensajes_propios.anotar("hola", 100.0)
        identificar = mock.Mock(return_value="UID")
        self.assertFalse(mensajes_propios.es_propio(
            "UID", "hola", identificar, 160.0))
        identificar.assert_not_called()

    def test_las_vencidas_se_borran_al_anotar(self):
        mensajes_propios.anotar("viejo", 100.0)
        mensajes_propios.anotar("nuevo", 200.0)
        self.assertEqual(
            [texto for texto, _momento in mensajes_propios._anotados],
            ["nuevo"])

    def test_olvidar_borra_la_anotacion(self):
        mensajes_propios.anotar("hola", 100.0)
        mensajes_propios.olvidar("hola")
        self.assertFalse(mensajes_propios.es_propio(
            "UID", "hola", _uid, 110.0))

    def test_un_comentario_de_la_cuenta_marca_visto_aunque_cambie_el_texto(self):
        conexion = object()
        envio = mensajes_vistos.anotar_envio(100.0, conexion)
        self.assertFalse(mensajes_propios.es_propio(
            "UID", "otro texto", _uid, 105.0))
        self.assertFalse(mensajes_vistos.corresponde_avisar(
            envio, conexion, 115.0))

    def test_un_comentario_de_otra_cuenta_no_marca_el_envio(self):
        conexion = object()
        envio = mensajes_vistos.anotar_envio(100.0, conexion)
        self.assertFalse(mensajes_propios.es_propio(
            "OTRA", "hola", _uid, 105.0))
        self.assertTrue(mensajes_vistos.corresponde_avisar(
            envio, conexion, 115.0))


if __name__ == "__main__":
    unittest.main()
