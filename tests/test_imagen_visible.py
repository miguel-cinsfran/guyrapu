# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cuándo se ve el recuadro del vídeo del reproductor, sin interfaz ni VLC."""

import unittest

from guyrapu.player.imagen_visible import ESPERA_SIN_IMAGEN, ImagenVisible


class TestImagenVisible(unittest.TestCase):

    def test_p1_sin_salidas_no_se_ve(self):
        imagen = ImagenVisible()
        self.assertFalse(imagen.vuelta(0, False, 10.0))
        self.assertFalse(imagen.vuelta(0, False, 20.0))

    def test_p2_con_una_salida_aparece_y_sigue_visible(self):
        imagen = ImagenVisible()
        self.assertTrue(imagen.vuelta(1, False, 10.0))
        self.assertTrue(imagen.vuelta(1, False, 11.0))
        self.assertTrue(imagen.vuelta(2, False, 12.0))

    def test_p3_desaparece_dos_segundos_despues_de_la_ultima_salida(self):
        imagen = ImagenVisible()
        self.assertTrue(imagen.vuelta(1, False, 10.0))
        self.assertTrue(imagen.vuelta(1, False, 11.0))
        self.assertTrue(imagen.vuelta(0, False, 11.0 + ESPERA_SIN_IMAGEN - 0.01))
        self.assertFalse(imagen.vuelta(0, False, 11.0 + ESPERA_SIN_IMAGEN))

    def test_p3_un_corte_corto_no_parpadea(self):
        imagen = ImagenVisible()
        self.assertTrue(imagen.vuelta(1, False, 10.0))
        self.assertTrue(imagen.vuelta(0, False, 11.5))
        self.assertTrue(imagen.vuelta(1, False, 11.6))
        self.assertTrue(imagen.vuelta(0, False, 12.0))

    def test_p3_al_detener_a_pedido_desaparece_enseguida(self):
        imagen = ImagenVisible()
        self.assertTrue(imagen.vuelta(1, False, 10.0))
        self.assertFalse(imagen.detener())
        self.assertFalse(imagen.vuelta(0, False, 10.1))

    def test_p3_al_empezar_otro_video_renueva_el_plazo(self):
        imagen = ImagenVisible()
        self.assertTrue(imagen.vuelta(1, False, 10.0))
        self.assertTrue(imagen.renovar(20.0))
        self.assertTrue(imagen.vuelta(0, False, 21.5))
        self.assertFalse(imagen.vuelta(0, False, 22.0))

    def test_p4_pantalla_completa_conserva_lo_ultimo(self):
        visible = ImagenVisible()
        self.assertTrue(visible.vuelta(1, False, 10.0))
        self.assertTrue(visible.vuelta(0, True, 20.0))
        oculto = ImagenVisible()
        self.assertFalse(oculto.vuelta(0, False, 10.0))
        self.assertFalse(oculto.vuelta(1, True, 20.0))


if __name__ == "__main__":
    unittest.main()
