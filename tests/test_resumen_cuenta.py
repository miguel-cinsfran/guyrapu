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


class TestFilasCuenta(unittest.TestCase):

    def test_p1_con_cuenta_una_fila_por_dato_con_nombre_y_valor(self):
        destinos = [_canal(1, "TikTok: uno"),
                    _canal(2, "YouTube: dos", activo=False)]
        filas = resumen_cuenta.filas(
            True, "Ana", destinos, 3, youtube="YouTube en Restream: uno.")
        self.assertEqual(
            ["Cuenta: Ana", "TikTok: uno, activo",
             "YouTube: dos, desactivado", "Perfiles: 3",
             "YouTube: YouTube en Restream: uno."],
            [fila.texto for fila in filas])
        self.assertEqual(("Cuenta", "Ana"),
                         (filas[0].nombre, filas[0].valor))
        self.assertEqual(("TikTok: uno", "Activo"),
                         (filas[1].nombre, filas[1].valor))
        self.assertEqual(("YouTube: dos", "Desactivado"),
                         (filas[2].nombre, filas[2].valor))
        self.assertEqual(("Perfiles", "3"),
                         (filas[3].nombre, filas[3].valor))

    def test_p1_sin_nombre_la_cuenta_dice_conectada(self):
        self.assertEqual(
            "Cuenta: Conectada",
            resumen_cuenta.filas(True, "", [], 1)[0].texto)

    def test_p1_los_destinos_activos_van_antes_que_los_desactivados(self):
        destinos = [_canal(1, "YouTube: dos", activo=False),
                    _canal(2, "TikTok: uno")]
        filas = resumen_cuenta.filas(True, "Ana", destinos, 1)
        self.assertEqual(
            ["TikTok: uno, activo", "YouTube: dos, desactivado"],
            [fila.texto for fila in filas[1:3]])

    def test_p1_los_errores_van_al_final_como_aviso_y_los_vacios_se_quitan(
            self):
        filas = resumen_cuenta.filas(
            True, "Ana", [_canal(1, "TikTok: uno")], 1,
            errores=("No se pudieron leer los destinos.", ""))
        self.assertEqual(
            ["Cuenta: Ana", "TikTok: uno, activo", "Perfiles: 1",
             "Aviso: No se pudieron leer los destinos."],
            [fila.texto for fila in filas])
        self.assertTrue(filas[-1].atencion)
        self.assertFalse(any(fila.atencion for fila in filas[:-1]))

    def test_p2_sin_destinos_la_fila_destinos_lo_dice(self):
        self.assertEqual(
            "Destinos: Ninguno. Agrégalos en la pestaña Destinos.",
            resumen_cuenta.filas(True, "Ana", [], 1)[1].texto)

    def test_p2_sin_perfiles_la_fila_perfiles_lo_dice(self):
        self.assertEqual(
            "Perfiles: Ninguno. Créalos en la pestaña Perfiles.",
            resumen_cuenta.filas(
                True, "Ana", [_canal(1, "TikTok: uno")], 0)[-1].texto)

    def test_p3_sin_cuenta_no_hay_filas_y_los_errores_siguen(self):
        self.assertEqual((), resumen_cuenta.filas(False, "", [], 0))
        self.assertEqual(
            ["Aviso: Credenciales rechazadas"],
            [fila.texto for fila in resumen_cuenta.filas(
                False, "", [], 0, errores=("Credenciales rechazadas",))])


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
