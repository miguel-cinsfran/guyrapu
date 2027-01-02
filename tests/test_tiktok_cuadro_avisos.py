# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de lo que avisa la página del cuadro de TikTok."""

import json
import unittest

from guyrapu.capture import tiktok_cuadro_avisos as avisos


def _aviso(**datos):
    return json.dumps(datos)


class TestLeer(unittest.TestCase):

    def test_un_texto_roto_o_sin_tipo_conocido_se_descarta(self):
        for texto in ("{", "[1, 2]", "null", "", 7, "{}", '{"tipo": "otro"}'):
            with self.subTest(texto=texto):
                self.assertIsNone(avisos.leer(texto))

    def test_un_texto_de_mas_de_veinte_mil_caracteres_se_descarta(self):
        largo = _aviso(tipo="listo", usuario="x" * avisos.LIMITE_TEXTO)
        self.assertIsNone(avisos.leer(largo))

    def test_un_anidado_que_no_se_puede_leer_se_descarta(self):
        self.assertIsNone(avisos.leer("[" * 9000))

    def test_listo_lleva_la_cuenta_y_sin_sesion_no_lleva_nada(self):
        self.assertEqual(avisos.leer(_aviso(tipo="listo", usuario="fulana")),
                         {"tipo": "listo", "usuario": "fulana"})
        self.assertEqual(avisos.leer(_aviso(tipo="sin_sesion")),
                         {"tipo": "sin_sesion"})

    def test_listo_con_una_cuenta_que_no_es_texto_se_descarta(self):
        self.assertIsNone(avisos.leer(_aviso(tipo="listo", usuario=3)))

    def test_sin_cuadro_y_escape_se_reconocen(self):
        self.assertEqual(avisos.leer(_aviso(tipo="sin_cuadro")),
                         {"tipo": "sin_cuadro"})
        self.assertEqual(avisos.leer(_aviso(tipo="escape")),
                         {"tipo": "escape"})

    def test_navegar_solo_va_adelante_o_atras(self):
        self.assertEqual(avisos.leer(_aviso(tipo="navegar", hacia="atras")),
                         {"tipo": "navegar", "hacia": "atras"})
        self.assertIsNone(avisos.leer(_aviso(tipo="navegar", hacia="arriba")))

    def test_las_teclas_de_funcion_y_alt_llegan_con_su_codigo_de_wx(self):
        self.assertEqual(
            avisos.leer(_aviso(tipo="tecla", tecla="F5", alt=False,
                               ctrl=False, shift=False)),
            {"tipo": "tecla", "codigo": 344, "modificadores": 0})
        aviso = avisos.leer(_aviso(tipo="tecla", tecla="x", alt=True,
                                   ctrl=False, shift=False))
        self.assertEqual(aviso["codigo"], ord("X"))
        self.assertEqual(aviso["modificadores"], avisos.MOD_ALT)

    def test_ctrl_y_mayusculas_se_suman_en_los_modificadores(self):
        aviso = avisos.leer(_aviso(tipo="tecla", tecla="p", alt=False,
                                   ctrl=True, shift=True))
        self.assertEqual(aviso["codigo"], ord("P"))
        self.assertEqual(aviso["modificadores"],
                         avisos.MOD_CONTROL | avisos.MOD_SHIFT)

    def test_las_teclas_con_nombre_tienen_el_codigo_de_wx(self):
        codigos = {"Tab": 9, "Escape": 27, "Enter": 13, "Backspace": 8,
                   "Delete": 127, " ": 32, "Home": 313, "End": 312,
                   "PageUp": 366, "PageDown": 367, "ArrowLeft": 314,
                   "ArrowUp": 315, "ArrowRight": 316, "ArrowDown": 317,
                   "F1": 340, "F12": 351}
        for tecla, codigo in codigos.items():
            with self.subTest(tecla=tecla):
                aviso = avisos.leer(_aviso(tipo="tecla", tecla=tecla,
                                           alt=True, ctrl=False, shift=False))
                self.assertEqual(aviso["codigo"], codigo)

    def test_una_tecla_sin_codigo_conocido_va_con_cero(self):
        aviso = avisos.leer(_aviso(tipo="tecla", tecla="Dead", alt=True,
                                   ctrl=False, shift=False))
        self.assertEqual(aviso["codigo"], 0)

    def test_la_respuesta_llega_como_la_espera_interpretar(self):
        aviso = avisos.leer(_aviso(tipo="respuesta", texto="hola",
                                   status=200, body='{"status_code":0}'))
        self.assertEqual(aviso, {
            "tipo": "respuesta", "texto": "hola",
            "respuesta": {"status": 200, "body": '{"status_code":0}'}})

    def test_una_respuesta_con_tipos_malos_se_descarta(self):
        malos = (_aviso(tipo="respuesta", texto="a", status="200", body=""),
                 _aviso(tipo="respuesta", texto="a", status=True, body=""),
                 _aviso(tipo="respuesta", texto="a", status=200, body=3),
                 _aviso(tipo="respuesta", status=200, body=""))
        for texto in malos:
            with self.subTest(texto=texto):
                self.assertIsNone(avisos.leer(texto))


class TestDireccionPermitida(unittest.TestCase):

    def test_tiktok_y_el_anfitrion_de_la_direccion_del_cuadro(self):
        for url in ("https://www.tiktok.com/@x/live", "https://tiktok.com/",
                    "http://127.0.0.1:8000/", "about:blank"):
            with self.subTest(url=url):
                self.assertTrue(avisos.direccion_permitida(url, "127.0.0.1"))

    def test_cualquier_otro_lugar_queda_afuera(self):
        for url in ("https://example.com/", "https://xtiktok.com/",
                    "https://tiktok.com.evil.net/", "http://localhost:8000/",
                    "javascript:alert(1)", "file:///C:/x"):
            with self.subTest(url=url):
                self.assertFalse(avisos.direccion_permitida(url, "127.0.0.1"))


if __name__ == "__main__":
    unittest.main()
