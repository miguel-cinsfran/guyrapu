# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de lo que ofrece el cuadro Fondo de la cámara, sin ventanas."""

import unittest

from guyrapu.obs import fondo_opciones


TODO = ("background_removal", "chroma_key_filter",
        "nv_greenscreen_filter", "nv_background_blur_filter")


class ModosTest(unittest.TestCase):

    def test_los_modos_van_en_el_orden_del_cuadro(self):
        self.assertEqual(
            [modo for modo, _etiqueta in fondo_opciones.MODOS],
            ["ninguno", "quitar", "desenfocar", "imagen", "video"])

    def test_modos_devuelve_las_etiquetas_traducidas(self):
        etiquetas = [etiqueta for _modo, etiqueta in fondo_opciones.modos()]
        self.assertEqual(
            etiquetas,
            ["Sin cambios", "Eliminar el fondo", "Desenfocar el fondo",
             "Imagen", "Vídeo"])

    def test_el_indice_de_un_modo_desconocido_es_el_primero(self):
        self.assertEqual(fondo_opciones.indice_modo("otro"), 0)
        self.assertEqual(fondo_opciones.indice_modo("video"), 4)


class GaleriaTest(unittest.TestCase):

    def test_solo_las_imagenes_para_imagen(self):
        filas = fondo_opciones.filas_galeria("imagen")
        self.assertEqual(len(filas), 4)
        self.assertTrue(all(":" in texto for _id, texto in filas))
        self.assertTrue(filas[0][1].startswith("Azul de noche: "))

    def test_solo_los_videos_para_video(self):
        filas = fondo_opciones.filas_galeria("video")
        self.assertEqual(len(filas), 2)
        self.assertTrue(filas[0][1].startswith("Luces suaves: "))

    def test_el_fondo_actual_de_la_galeria_se_reconoce_por_su_ruta(self):
        fila = fondo_opciones.filas_galeria("imagen")[1]
        ruta = str(fondo_opciones.ruta_de_fila("imagen", fila[0]))
        self.assertEqual(
            fondo_opciones.indice_galeria("imagen", ruta), 1)

    def test_un_archivo_que_no_es_de_la_galeria_no_tiene_fila(self):
        self.assertEqual(
            fondo_opciones.indice_galeria("imagen", "C:/otra/foto.png"), -1)


class FormasTest(unittest.TestCase):

    def test_con_todo_instalado_las_tres_formas_estan_disponibles(self):
        formas = fondo_opciones.formas_para("quitar", TODO, True)
        self.assertEqual([forma.id for forma in formas],
                         ["ia", "tela_verde", "nvidia"])
        self.assertTrue(all(forma.disponible for forma in formas))

    def test_una_forma_que_obs_no_trae_queda_con_su_motivo(self):
        formas = fondo_opciones.formas_para(
            "quitar", ("chroma_key_filter",), True)
        por_id = {forma.id: forma for forma in formas}
        self.assertFalse(por_id["ia"].disponible)
        self.assertIn("este OBS no la tiene", por_id["ia"].etiqueta)
        self.assertTrue(por_id["tela_verde"].disponible)

    def test_sin_complemento_la_ia_dice_ia_falta_el_complemento(self):
        formas = fondo_opciones.formas_para("quitar", TODO, False)
        ia = next(forma for forma in formas if forma.id == "ia")
        self.assertFalse(ia.disponible)
        self.assertEqual(ia.etiqueta, "IA, falta el complemento")

    def test_la_tela_verde_no_se_ofrece_para_desenfocar(self):
        formas = fondo_opciones.formas_para("desenfocar", TODO, True)
        self.assertEqual([forma.id for forma in formas], ["ia", "nvidia"])

    def test_imagen_y_video_usan_las_formas_de_eliminar(self):
        for modo in ("imagen", "video"):
            with self.subTest(modo=modo):
                self.assertEqual(
                    [forma.id for forma in fondo_opciones.formas_para(
                        modo, TODO, True)],
                    ["ia", "tela_verde", "nvidia"])

    def test_instalar_solo_sin_complemento_instalado(self):
        self.assertTrue(fondo_opciones.ofrecer_instalar(False))
        self.assertFalse(fondo_opciones.ofrecer_instalar(True))

    def test_una_forma_inexistente_no_esta_disponible(self):
        self.assertFalse(fondo_opciones.forma_disponible(
            "otra", TODO, True, "quitar"))


class ResumenTest(unittest.TestCase):

    def _resumen(self, **datos):
        return fondo_opciones.resumen(fondo_opciones.Eleccion(**datos))

    def test_sin_cambios(self):
        self.assertEqual(self._resumen(modo="ninguno"), "Sin cambios")

    def test_eliminar_dice_con_que_forma(self):
        self.assertEqual(self._resumen(modo="quitar", forma="ia"),
                         "Fondo eliminado con IA del complemento")

    def test_desenfocar_dice_la_intensidad(self):
        self.assertEqual(self._resumen(modo="desenfocar", forma="nvidia",
                                       intensidad=40),
                         "Fondo desenfocado, intensidad 40")

    def test_imagen_dice_el_nombre_del_archivo(self):
        self.assertEqual(self._resumen(modo="imagen",
                                       archivo="C:/fondos/noche.png"),
                         "Imagen de fondo: noche.png")

    def test_video_dice_el_nombre_del_archivo(self):
        self.assertEqual(self._resumen(modo="video",
                                       archivo="C:/fondos/aurora.mp4"),
                         "Vídeo de fondo: aurora.mp4")


if __name__ == "__main__":
    unittest.main()
