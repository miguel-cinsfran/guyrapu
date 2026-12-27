# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
import unittest

from guyrapu.capture import tiktok_textos
from guyrapu.capture.tiktok_escritura import ErrorEscritura, Motivo


class TestTextosDeTikTok(unittest.TestCase):

    def test_cada_motivo_tiene_un_texto_distinto(self):
        textos = {tiktok_textos.texto(ErrorEscritura(m)) for m in Motivo}
        self.assertEqual(len(textos), len(Motivo))

    def test_el_rechazo_dice_lo_que_explico_tiktok(self):
        self.assertEqual(
            tiktok_textos.texto(ErrorEscritura(Motivo.RECHAZADO, "Muy rápido")),
            "TikTok rechazó el mensaje: Muy rápido")

    def test_el_detalle_de_otro_motivo_no_se_muestra(self):
        self.assertEqual(
            tiktok_textos.texto(ErrorEscritura(Motivo.NO_EN_DIRECTO, "x")),
            "La cuenta no está en directo en TikTok.")

    def test_un_error_desconocido_no_muestra_su_texto_interno(self):
        texto = tiktok_textos.texto(RuntimeError("KeyError: sala"))
        self.assertTrue(texto.startswith("No se pudo conectar con TikTok."))


if __name__ == "__main__":
    unittest.main()
