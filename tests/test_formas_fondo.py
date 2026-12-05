# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las formas de quitar el fondo y de los modos de fondo."""

import unittest

from guyrapu.obs import formas_fondo


class FormasTest(unittest.TestCase):
    def test_estan_las_tres_formas_en_una_sola_tabla(self):
        self.assertEqual([forma.id for forma in formas_fondo.FORMAS],
                         ["ia", "tela_verde", "nvidia"])

    def test_cada_forma_tiene_nombre_para_el_usuario(self):
        for forma in formas_fondo.FORMAS:
            with self.subTest(forma=forma.id):
                self.assertTrue(forma.nombre.strip())

    def test_los_filtros_de_cada_forma(self):
        ia = formas_fondo.forma("ia")
        self.assertEqual(ia.filtros["quitar"], "background_removal")
        self.assertEqual(ia.filtros["desenfocar"], "background_removal")
        verde = formas_fondo.forma("tela_verde")
        self.assertEqual(verde.filtros, {"quitar": "chroma_key_filter"})
        nvidia = formas_fondo.forma("nvidia")
        self.assertEqual(nvidia.filtros["quitar"], "nv_greenscreen_filter")
        self.assertEqual(nvidia.filtros["desenfocar"],
                         "nv_background_blur_filter")


class DisponibilidadTest(unittest.TestCase):
    def test_una_forma_esta_si_alguno_de_sus_filtros_esta(self):
        ia = formas_fondo.forma("ia")
        self.assertTrue(formas_fondo.disponible(
            ia, ["chroma_key_filter", "background_removal"]))
        self.assertFalse(formas_fondo.disponible(
            ia, ["chroma_key_filter"]))
        nvidia = formas_fondo.forma("nvidia")
        self.assertTrue(formas_fondo.disponible(
            nvidia, ["nv_background_blur_filter"]))

    def test_sin_lista_no_hay_ninguna_disponible(self):
        for forma in formas_fondo.FORMAS:
            with self.subTest(forma=forma.id):
                self.assertFalse(formas_fondo.disponible(forma, ()))
                self.assertFalse(formas_fondo.disponible(forma, None))


class AjustesTest(unittest.TestCase):
    def test_la_ia_1_4_1_solo_manda_lo_que_cambia(self):
        ajustes = formas_fondo.ajustes(
            formas_fondo.forma("ia"), "quitar", 50,
            {"blur_background": 0})
        self.assertEqual(ajustes["blur_background"], 0)
        self.assertNotIn("model_select", ajustes)
        self.assertNotIn("useGPU", ajustes)
        self.assertIs(ajustes["enable_image_similarity"], True)
        self.assertEqual(ajustes["mask_every_x_frames"], 2)

    def test_la_ia_1_4_1_desenfoca_segun_la_intensidad(self):
        ajustes = formas_fondo.ajustes(
            formas_fondo.forma("ia"), "desenfocar", 100,
            {"blur_background": 0})
        self.assertEqual(ajustes["blur_background"], 20)
        ajustes = formas_fondo.ajustes(
            formas_fondo.forma("ia"), "desenfocar", 0,
            {"blur_background": 0})
        self.assertEqual(ajustes["blur_background"], 1)

    def test_la_ia_2_0_usa_el_esquema_con_pipeline(self):
        ajustes = formas_fondo.ajustes(
            formas_fondo.forma("ia"), "desenfocar", 50,
            {"v2_PipelineId": 0})
        self.assertEqual(ajustes["v2_PipelineId"], 0)
        self.assertIs(ajustes["v2_BlurBg"], True)
        self.assertAlmostEqual(ajustes["v2_BlurBg_Factor"], 10.0)
        ajustes = formas_fondo.ajustes(
            formas_fondo.forma("ia"), "quitar", 50,
            {"v2_PipelineId": 0})
        self.assertIs(ajustes["v2_BlurBg"], False)

    def test_la_ia_2_0_desenfocar_nunca_da_cero(self):
        ajustes = formas_fondo.ajustes(
            formas_fondo.forma("ia"), "desenfocar", 0,
            {"v2_PipelineId": 0})
        self.assertIs(ajustes["v2_BlurBg"], True)
        self.assertGreater(ajustes["v2_BlurBg_Factor"], 0)
        self.assertAlmostEqual(ajustes["v2_BlurBg_Factor"], 0.1)

    def test_la_tela_verde_no_puede_desenfocar(self):
        with self.assertRaises(ValueError) as contexto:
            formas_fondo.ajustes(
                formas_fondo.forma("tela_verde"), "desenfocar", 50, {})
        self.assertTrue(str(contexto.exception).strip())

    def test_la_tela_verde_es_clave_cromatica_verde(self):
        ajustes = formas_fondo.ajustes(
            formas_fondo.forma("tela_verde"), "quitar", 50, {})
        self.assertEqual(ajustes["key_color_type"], "green")
        self.assertGreaterEqual(ajustes["similarity"], 1)
        self.assertLessEqual(ajustes["similarity"], 1000)

    def test_nvidia_quita_con_threshold_y_desenfoque_con_intensidad(self):
        quitar = formas_fondo.ajustes(
            formas_fondo.forma("nvidia"), "quitar", 100, {})
        self.assertEqual(quitar["mode"], 0)
        self.assertAlmostEqual(quitar["threshold"], 1.0)
        self.assertEqual(quitar["processing_interval"], 1)
        desenfocar = formas_fondo.ajustes(
            formas_fondo.forma("nvidia"), "desenfocar", 40, {})
        self.assertAlmostEqual(desenfocar["intensity"], 0.4)

    def test_una_forma_que_no_hace_ese_modo_lo_rechaza(self):
        with self.assertRaises(ValueError):
            formas_fondo.ajustes(
                formas_fondo.forma("nvidia"), "imagen", 50, {})
        self.assertIsNone(formas_fondo.forma("inventada"))


class ModosTest(unittest.TestCase):
    def test_los_modos_declarados(self):
        self.assertEqual(formas_fondo.MODOS,
                         ("ninguno", "quitar", "desenfocar", "imagen",
                          "video"))

    def test_las_extensiones_decididas(self):
        self.assertEqual(
            set(formas_fondo.EXTENSIONES["imagen"]),
            {"png", "jpg", "jpeg", "webp", "bmp", "gif"})
        self.assertEqual(
            set(formas_fondo.EXTENSIONES["video"]),
            {"mp4", "webm", "mov", "mkv"})

    def test_el_modo_de_un_archivo_no_distingue_mayusculas(self):
        self.assertEqual(formas_fondo.modo_de_archivo("FOTO.PNG"), "imagen")
        self.assertEqual(formas_fondo.modo_de_archivo("fondo.JpEg"), "imagen")
        self.assertEqual(formas_fondo.modo_de_archivo("loop.MKV"), "video")

    def test_un_archivo_que_no_es_de_ningun_modo(self):
        self.assertIsNone(formas_fondo.modo_de_archivo("notas.txt"))
        self.assertIsNone(formas_fondo.modo_de_archivo("sin_extension"))
        self.assertIsNone(formas_fondo.modo_de_archivo(""))


if __name__ == "__main__":
    unittest.main()
