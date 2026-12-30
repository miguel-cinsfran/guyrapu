# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Prueba de `eventos_sonido.es_problema`."""

import unittest

from guyrapu.core import eventos_sonido


class TestEsProblema(unittest.TestCase):
    """Solo los sonidos de error y de transmisión con problema son problemas."""

    def test_verdadero_solo_para_error_y_transmision_problema(self):
        for sonido in ("error", "transmision_problema"):
            with self.subTest(sonido=sonido):
                self.assertTrue(eventos_sonido.es_problema(sonido))

    def test_los_demas_son_falsos_aunque_compartan_archivo(self):
        otros = ("aviso", "descarga_fallida", "descarga_parcial",
                 "reconectando_directo", "directo_con_cortes",
                 "restream_destino_caido", "restream_sin_senal",
                 "chat_cortado", "obs_sin_respuesta",
                 "reproduccion_cortada", "copiar", "", None, "otro")
        for sonido in otros:
            with self.subTest(sonido=sonido):
                self.assertFalse(eventos_sonido.es_problema(sonido))


if __name__ == "__main__":
    unittest.main()
