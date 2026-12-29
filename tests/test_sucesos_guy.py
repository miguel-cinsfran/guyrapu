# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la tabla de sucesos de Guy y de su cuenta del directo."""

import unittest
from types import SimpleNamespace

from guyrapu.core import eventos_sonido, sucesos_guy
from guyrapu.core.config import TIPO_STICKER, TIPO_SUPERCHAT, TIPO_TEXTO
from guyrapu.ui.guy import reacciones


def _registro(tipo=TIPO_TEXTO, autor="Ana", plataforma="youtube",
              identificador=""):
    return SimpleNamespace(tipo=tipo, autor=autor,
                           plataforma=plataforma,
                           identificador=identificador)


class TestTablaSucesos(unittest.TestCase):

    def test_cada_evento_existe_en_el_catalogo_de_sonidos(self):
        catalogo = set(eventos_sonido.EVENTOS)
        for evento in sucesos_guy.SUCESOS:
            with self.subTest(evento=evento):
                self.assertIn(evento, catalogo)

    def test_cada_suceso_tiene_gesto_de_guy(self):
        for evento, suceso in sucesos_guy.SUCESOS.items():
            with self.subTest(evento=evento):
                self.assertIn(suceso, reacciones.GESTOS_POR_SUCESO)
                self.assertEqual(suceso, sucesos_guy.suceso_de(evento))

    def test_cubre_todo_lo_que_pide_p2(self):
        esperados = {
            "conectado": "conectado",
            "al_aire": "al_aire",
            "meta_cumplida": "meta",
            "meta": "meta",
            "regalo_chico": "regalo",
            "regalo_mediano": "regalo",
            "regalo_grande": "regalo",
            "superchat": "regalo",
            "seguir": "seguidor",
            "nuevo_miembro": "miembro",
            "chat_cortado": "corte",
            "restream_sin_senal": "corte",
            "chat_reconectado": "vuelta",
            "restream_senal_vuelve": "vuelta",
            "fin_directo": "fin",
            "directo_finalizado": "fin",
        }
        for evento, suceso in esperados.items():
            with self.subTest(evento=evento):
                self.assertEqual(suceso, sucesos_guy.suceso_de(evento))

    def test_un_evento_ajeno_no_tiene_suceso(self):
        self.assertIsNone(sucesos_guy.suceso_de("mensaje_nuevo"))
        self.assertIsNone(sucesos_guy.suceso_de("guy_campana"))


class TestCuenta(unittest.TestCase):

    def test_cuenta_mensajes_personas_y_regalos(self):
        cuenta = sucesos_guy.Cuenta()
        cuenta.reiniciar(100.0)
        cuenta.anotar(_registro(autor="Ana"), 110.0)
        cuenta.anotar(_registro(autor="Ana"), 120.0)
        cuenta.anotar(_registro(autor="Beto"), 130.0)
        cuenta.anotar(_registro(tipo=TIPO_SUPERCHAT, autor="Carla"), 140.0)
        cuenta.anotar(_registro(tipo=TIPO_STICKER, autor="Carla"), 150.0)
        self.assertEqual(
            {"mensajes": 3, "personas": 2, "regalos": 2, "minutos": 0},
            cuenta.datos(155.0))

    def test_los_minutos_cuentan_desde_conectar(self):
        cuenta = sucesos_guy.Cuenta()
        cuenta.reiniciar(100.0)
        self.assertEqual(0, cuenta.datos(159.9)["minutos"])
        self.assertEqual(1, cuenta.datos(160.0)["minutos"])
        self.assertEqual(25, cuenta.datos(100.0 + 25 * 60)["minutos"])

    def test_reiniciar_al_conectar_borra_la_sesion_anterior(self):
        cuenta = sucesos_guy.Cuenta()
        cuenta.reiniciar(10.0)
        cuenta.anotar(_registro(autor="Ana"), 20.0)
        cuenta.anotar(_registro(tipo=TIPO_SUPERCHAT), 30.0)
        cuenta.reiniciar(500.0)
        self.assertEqual(
            {"mensajes": 0, "personas": 0, "regalos": 0, "minutos": 0},
            cuenta.datos(500.0))

    def test_chat_reconectado_es_vuelta_y_no_reinicia(self):
        cuenta = sucesos_guy.Cuenta()
        cuenta.reiniciar(10.0)
        cuenta.anotar(_registro(autor="Ana"), 20.0)
        self.assertEqual("vuelta", sucesos_guy.suceso_de("chat_reconectado"))
        self.assertEqual(1, cuenta.datos(30.0)["mensajes"])


class TestChatCallado(unittest.TestCase):

    def test_avisa_a_los_cinco_minutos_una_sola_vez(self):
        cuenta = sucesos_guy.Cuenta()
        cuenta.reiniciar(100.0)
        self.assertFalse(cuenta.revisar_silencio(399.9))
        self.assertTrue(cuenta.revisar_silencio(400.0))
        self.assertFalse(cuenta.revisar_silencio(401.0))
        self.assertFalse(cuenta.revisar_silencio(900.0))

    def test_un_mensaje_reinicia_el_silencio(self):
        cuenta = sucesos_guy.Cuenta()
        cuenta.reiniciar(100.0)
        self.assertTrue(cuenta.revisar_silencio(400.0))
        cuenta.anotar(_registro(autor="Ana"), 500.0)
        self.assertFalse(cuenta.revisar_silencio(799.9))
        self.assertTrue(cuenta.revisar_silencio(800.0))
        self.assertFalse(cuenta.revisar_silencio(801.0))

    def test_sin_conectar_no_avisa(self):
        cuenta = sucesos_guy.Cuenta()
        self.assertFalse(cuenta.revisar_silencio(1000.0))


class TestCierreDeSesion(unittest.TestCase):

    def test_desconectado_fin_y_directo_finalizado_cierran_la_sesion(self):
        for evento in ("desconectado", "fin_directo",
                       "directo_finalizado"):
            with self.subTest(evento=evento):
                self.assertIn(evento, sucesos_guy.CIERRAN)
                cuenta = sucesos_guy.Cuenta()
                cuenta.reiniciar(100.0)
                cuenta.anotar(_registro(autor="Ana"), 120.0)
                cuenta.cerrar(400.0)
                self.assertFalse(cuenta.revisar_silencio(1000.0))
                self.assertEqual(
                    {"mensajes": 1, "personas": 1, "regalos": 0,
                     "minutos": 5},
                    cuenta.datos(1000.0))

    def test_un_segundo_cierre_no_corre_los_minutos(self):
        cuenta = sucesos_guy.Cuenta()
        cuenta.reiniciar(100.0)
        cuenta.cerrar(400.0)
        cuenta.cerrar(900.0)
        self.assertEqual(5, cuenta.datos(1500.0)["minutos"])

    def test_chat_cortado_no_cierra_la_cuenta(self):
        self.assertNotIn("chat_cortado", sucesos_guy.CIERRAN)
        cuenta = sucesos_guy.Cuenta()
        cuenta.reiniciar(100.0)
        self.assertTrue(cuenta.revisar_silencio(400.0))
        self.assertEqual(15, cuenta.datos(1000.0)["minutos"])

    def test_un_conectado_posterior_empieza_de_cero(self):
        cuenta = sucesos_guy.Cuenta()
        cuenta.reiniciar(100.0)
        cuenta.anotar(_registro(autor="Ana"), 120.0)
        cuenta.cerrar(400.0)
        cuenta.reiniciar(1200.0)
        self.assertEqual(
            {"mensajes": 0, "personas": 0, "regalos": 0, "minutos": 0},
            cuenta.datos(1200.0))
        self.assertFalse(cuenta.revisar_silencio(1499.0))
        self.assertTrue(cuenta.revisar_silencio(1500.0))


if __name__ == "__main__":
    unittest.main()
