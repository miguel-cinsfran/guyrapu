# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del resumen de Cuenta y de la fila de un perfil de Restream.

Es lógica pura: no abre ventanas ni sale a la red.
"""

import unittest

from guyrapu.restream import resumen_cuenta
from guyrapu.restream.api import Canal
from guyrapu.restream.perfiles import Perfil


def _canal(identificador, texto, activo=True):
    plataforma, _separador, nombre = texto.partition(": ")
    return Canal(identificador, 0, plataforma, nombre, "", activo)


def _perfil(nombre="Canal", canales=(1,), orientacion="horizontal",
            youtube=False):
    return Perfil(nombre=nombre, canales=canales, orientacion=orientacion,
                  youtube=youtube)


class TestResumenCuenta(unittest.TestCase):

    def test_sin_cuenta_dice_el_texto_largo(self):
        self.assertEqual(
            "Sin cuenta de Restream conectada.\n"
            "Restream transmite a varias plataformas a la vez. Conecta la "
            "cuenta para elegir los destinos y armar perfiles.",
            resumen_cuenta.resumen(False, "", [], 0))

    def test_con_cuenta_dice_nombre_cantidades_y_plurales(self):
        destinos = [_canal(1, "TikTok: uno"), _canal(2, "YouTube: dos",
                                                     activo=False)]
        self.assertEqual(
            "Cuenta conectada: Ana.\nDestinos activos: TikTok: uno.\n"
            "Destinos desactivados: YouTube: dos.\n3 perfiles.",
            resumen_cuenta.resumen(True, "Ana", destinos, 3))

    def test_con_cuenta_singulares(self):
        self.assertEqual(
            "Cuenta conectada: Ana.\nDestinos activos: TikTok: uno.\n1 perfil.",
            resumen_cuenta.resumen(
                True, "Ana", [_canal(1, "TikTok: uno")], 1))

    def test_sin_nombre_no_inventa_uno(self):
        self.assertEqual(
            "Cuenta de Restream conectada.\nDestinos activos: TikTok: uno.\n1 perfil.",
            resumen_cuenta.resumen(
                True, "", [_canal(1, "TikTok: uno")], 1))

    def test_sin_destinos_dice_el_paso_que_falta(self):
        self.assertEqual(
            "Cuenta conectada: Ana.\nNo hay destinos activos.\n0 perfiles.\n"
            "Todavía no hay destinos. Agrégalos en la pestaña Destinos.",
            resumen_cuenta.resumen(True, "Ana", [], 0))

    def test_con_destinos_y_sin_perfiles_dice_el_paso_que_falta(self):
        self.assertEqual(
            "Cuenta conectada: Ana.\nDestinos activos: TikTok: uno.\n0 perfiles.\n"
            "Todavía no hay perfiles. Créalos en la pestaña Perfiles.",
            resumen_cuenta.resumen(
                True, "Ana", [_canal(1, "TikTok: uno")], 0))

    def test_p6_sin_destinos_activos_lo_dice_y_lista_los_desactivados(self):
        self.assertEqual(
            "Cuenta conectada: Ana.\nNo hay destinos activos.\n"
            "Destinos desactivados: YouTube: dos.\n1 perfil.",
            resumen_cuenta.resumen(
                True, "Ana", [_canal(2, "YouTube: dos", activo=False)], 1))

    def test_con_destinos_y_perfiles_no_dice_ningun_paso(self):
        texto = resumen_cuenta.resumen(
            True, "Ana", [_canal(1, "TikTok: uno")], 1)
        self.assertNotIn("Todavía no hay", texto)

    def test_suma_la_linea_de_youtube_y_los_errores(self):
        texto = resumen_cuenta.resumen(
            True, "Ana", [_canal(1, "TikTok: uno")], 1,
            youtube="YouTube en Restream: uno.",
            errores=("No se pudieron leer los destinos.", ""))
        self.assertEqual(
            "Cuenta conectada: Ana.\nDestinos activos: TikTok: uno.\n1 perfil.\n"
            "YouTube en Restream: uno.\n"
            "No se pudieron leer los destinos.",
            texto)


class TestFranjaCuenta(unittest.TestCase):

    def test_conectando_dice_los_dos_renglones_en_normal(self):
        self.assertEqual(
            ("Conectando con Restream…",
             "Termina de iniciar sesión en el navegador.",
             resumen_cuenta.TONO_NORMAL),
            resumen_cuenta.franja(
                False, "", [], 0, trabajo="conectar"))

    def test_desconectando_no_lleva_segundo_renglon(self):
        self.assertEqual(
            ("Desconectando de Restream…", "",
             resumen_cuenta.TONO_NORMAL),
            resumen_cuenta.franja(
                True, "Ana", [_canal(1, "TikTok: uno")], 1,
                trabajo="desconectar"))

    def test_sin_cuenta_avisa_que_la_conecte(self):
        self.assertEqual(
            ("Sin cuenta de Restream",
             "Conéctala para transmitir a varias plataformas a la vez.",
             resumen_cuenta.TONO_APAGADO),
            resumen_cuenta.franja(False, "", [], 0))

    def test_con_cuenta_dice_las_cantidades_sin_el_nombre(self):
        destinos = [_canal(1, "TikTok: uno"),
                    _canal(2, "YouTube: dos", activo=False)]
        titular, detalle, tono = resumen_cuenta.franja(
            True, "Ana", destinos, 2)
        self.assertEqual(("Cuenta de Restream conectada",
                          "2 destinos, 1 activo. 2 perfiles.",
                          resumen_cuenta.TONO_NORMAL),
                         (titular, detalle, tono))
        self.assertNotIn("Ana", titular + detalle)

    def test_con_error_dice_el_titular_que_corresponde_y_el_primer_error(self):
        for conectada, titular in ((True, "Cuenta de Restream conectada"),
                                   (False, "Sin cuenta de Restream")):
            with self.subTest(conectada=conectada):
                self.assertEqual(
                    (titular, "No se pudieron leer los destinos.",
                     resumen_cuenta.TONO_AVISO),
                    resumen_cuenta.franja(
                        conectada, "Ana", [], 0,
                        errores=("No se pudieron leer los destinos.",
                                 "Otro error.")))


class TestFilaPerfil(unittest.TestCase):

    def test_un_perfil_con_solo_youtube_nombra_youtube(self):
        self.assertEqual(
            "Canal, horizontal: YouTube",
            resumen_cuenta.fila_perfil(_perfil(canales=(), youtube=True)))

    def test_un_perfil_sin_destinos_ni_youtube_sigue_sin_destinos(self):
        self.assertEqual(
            "Canal, horizontal, sin destinos",
            resumen_cuenta.fila_perfil(_perfil(canales=())))

    def test_un_perfil_con_destinos_y_youtube_nombra_youtube_al_final(self):
        self.assertEqual(
            "Canal, horizontal: TikTok: uno, YouTube",
            resumen_cuenta.fila_perfil(
                _perfil(canales=(1,), youtube=True), {1: "TikTok: uno"}, True))
        self.assertEqual(
            "Canal, horizontal: YouTube, falta un destino",
            resumen_cuenta.fila_perfil(
                _perfil(canales=(2,), youtube=True), {}, True))

    def test_p4_ambas_dice_horizontal_y_vertical_a_la_vez(self):
        self.assertEqual(
            "Canal, horizontal y vertical a la vez: TikTok: uno, YouTube",
            resumen_cuenta.fila_perfil(
                _perfil(canales=(1,), orientacion="ambas", youtube=True),
                {1: "TikTok: uno"}, True))

    def test_nombra_los_destinos_en_orden(self):
        perfil = _perfil(canales=(1, 2))
        self.assertEqual(
            "Canal, horizontal: TikTok: uno, YouTube: dos",
            resumen_cuenta.fila_perfil(
                perfil, {1: "TikTok: uno", 2: "YouTube: dos"}, True))

    def test_sin_destinos_lo_dice(self):
        self.assertEqual(
            "Canal, vertical, sin destinos",
            resumen_cuenta.fila_perfil(
                _perfil(orientacion="vertical", canales=()), {}, True))

    def test_un_destino_faltante(self):
        self.assertEqual(
            "Canal, horizontal: TikTok: uno, falta un destino",
            resumen_cuenta.fila_perfil(
                _perfil(canales=(1, 2)), {1: "TikTok: uno"}, True))

    def test_dos_destinos_faltantes(self):
        self.assertEqual(
            "Canal, horizontal: TikTok: uno, faltan 2 destinos",
            resumen_cuenta.fila_perfil(
                _perfil(canales=(1, 2, 3)), {1: "TikTok: uno"}, True))

    def test_sin_destinos_leidos_no_cuenta_faltantes(self):
        self.assertEqual(
            "Canal, horizontal",
            resumen_cuenta.fila_perfil(_perfil(canales=(1, 2)), {}, False))

    def test_todos_los_destinos_faltantes(self):
        self.assertEqual(
            "Canal, horizontal, faltan 2 destinos",
            resumen_cuenta.fila_perfil(_perfil(canales=(1, 2)), {}, True))


if __name__ == "__main__":
    unittest.main()
