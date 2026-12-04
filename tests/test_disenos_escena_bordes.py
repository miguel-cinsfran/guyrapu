# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la alineación del contenido dentro de cada lugar del diseño."""

import unittest

from guyrapu.obs import disenos_escena as disenos


class BordesDivididaTest(unittest.TestCase):
    def test_vertical_pega_cada_parte_a_la_linea_que_separa(self):
        juego = disenos.Fuente("Juego", "otra", 1920, 1080)
        camara = disenos.Fuente("Cámara", "camara", 1280, 720)
        diseno = disenos.Diseno(
            clase="dividida", izquierda="Juego", derecha="Cámara",
            modos={"Juego": "ajustar", "Cámara": "ajustar"})
        arriba, abajo = disenos.calcular(
            1080, 1920, [juego, camara], diseno)
        self.assertEqual(arriba["boundsAlignment"], 8)
        self.assertEqual(abajo["boundsAlignment"], 4)

    def test_horizontal_pega_cada_parte_a_la_linea_que_separa(self):
        juego = disenos.Fuente("Juego", "otra", 1920, 1080)
        camara = disenos.Fuente("Cámara", "camara", 1280, 720)
        diseno = disenos.Diseno(
            clase="dividida", izquierda="Juego", derecha="Cámara",
            modos={"Juego": "ajustar", "Cámara": "ajustar"})
        izquierda, derecha = disenos.calcular(
            1920, 1080, [juego, camara], diseno)
        self.assertEqual(izquierda["boundsAlignment"], 2)
        self.assertEqual(derecha["boundsAlignment"], 1)

    def test_llenar_tambien_se_pega_a_la_linea_que_separa(self):
        juego = disenos.Fuente("Juego", "otra", 1920, 1080)
        camara = disenos.Fuente("Cámara", "camara", 1280, 720)
        diseno = disenos.Diseno(
            clase="dividida", izquierda="Juego", derecha="Cámara",
            modos={"Juego": "llenar", "Cámara": "llenar"})
        arriba, abajo = disenos.calcular(
            1080, 1920, [juego, camara], diseno)
        self.assertEqual(arriba["boundsAlignment"], 8)
        self.assertEqual(abajo["boundsAlignment"], 4)
        self.assertEqual(arriba["estado"], disenos.ESTADO_LLENA)
        self.assertEqual(abajo["estado"], disenos.ESTADO_LLENA)


class BordesImagenEnImagenTest(unittest.TestCase):
    def _camara(self, lienzo, juego, tamano="mediana",
                esquina="inferior-derecha", modos=None):
        camara = disenos.Fuente("Cámara", "camara", 1280, 720)
        diseno = disenos.Diseno(
            clase="imagen_en_imagen", principal="Juego", secundaria="Cámara",
            esquina=esquina, tamano=tamano, modos=modos or {})
        resultados = disenos.calcular(lienzo[0], lienzo[1],
                                       [juego, camara], diseno)
        return resultados[0]

    def test_esquina_del_rectangulo_visible_del_ejemplo(self):
        juego = disenos.Fuente("Juego", "otra", 1920, 1080)
        camara = self._camara(
            (1080, 1920), juego, modos={"Juego": "ajustar"})
        self.assertEqual(
            (camara["positionX"], camara["positionY"]), (788, 1100))
        self.assertEqual(
            (camara["boundsWidth"], camara["boundsHeight"]), (270, 152))

    def test_esquina_de_la_banda_vertical_centrada(self):
        juego = disenos.Fuente("Juego", "otra", 1080, 1920)
        camara = self._camara(
            (1920, 1080), juego, modos={"Juego": "ajustar"})
        self.assertEqual(
            (camara["positionX"], camara["positionY"]), (1100, 972))
        self.assertEqual(
            (camara["boundsWidth"], camara["boundsHeight"]), (152, 86))

    def test_principal_que_llena_usa_el_area_entera(self):
        juego = disenos.Fuente("Juego", "otra", 1920, 1080)
        camara = self._camara(
            (1080, 1920), juego, modos={"Juego": "llenar"})
        self.assertEqual(
            (camara["positionX"], camara["positionY"]), (788, 1730))
        self.assertEqual(
            (camara["boundsWidth"], camara["boundsHeight"]), (270, 152))

    def test_principal_sin_tamano_usa_el_area_entera(self):
        juego = disenos.Fuente("Juego", "otra", 0, 0)
        camara = self._camara(
            (1080, 1920), juego, modos={"Juego": "ajustar"})
        self.assertEqual(
            (camara["positionX"], camara["positionY"]), (788, 1730))
        self.assertEqual(
            (camara["boundsWidth"], camara["boundsHeight"]), (270, 152))

    def test_misma_proporcion_es_igual_a_la_de_hoy(self):
        esperado = {
            ("superior-izquierda", "chica"): (38, 22, 384, 216),
            ("superior-izquierda", "mediana"): (38, 22, 480, 270),
            ("superior-izquierda", "grande"): (38, 22, 640, 360),
            ("superior-derecha", "chica"): (1498, 22, 384, 216),
            ("superior-derecha", "mediana"): (1402, 22, 480, 270),
            ("superior-derecha", "grande"): (1242, 22, 640, 360),
            ("inferior-izquierda", "chica"): (38, 842, 384, 216),
            ("inferior-izquierda", "mediana"): (38, 788, 480, 270),
            ("inferior-izquierda", "grande"): (38, 698, 640, 360),
            ("inferior-derecha", "chica"): (1498, 842, 384, 216),
            ("inferior-derecha", "mediana"): (1402, 788, 480, 270),
            ("inferior-derecha", "grande"): (1242, 698, 640, 360),
        }
        juego = disenos.Fuente("Juego", "otra", 1920, 1080)
        for esquina in disenos.ESQUINAS:
            for tamano in disenos.TAMANOS:
                with self.subTest(esquina=esquina, tamano=tamano):
                    camara = self._camara(
                        (1920, 1080), juego, tamano=tamano, esquina=esquina,
                        modos={"Juego": "ajustar"})
                    obtenido = (
                        camara["positionX"], camara["positionY"],
                        camara["boundsWidth"], camara["boundsHeight"])
                    self.assertEqual(obtenido, esperado[esquina, tamano])


if __name__ == "__main__":
    unittest.main()
