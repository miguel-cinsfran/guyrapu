# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de dónde va la fuente de fondo detrás de la cámara."""

import unittest

from guyrapu.obs import fondo_geometria, geometria_fuente


def transformacion(**cambios):
    datos = {
        "positionX": 0.0, "positionY": 0.0,
        "sourceWidth": 400.0, "sourceHeight": 200.0,
        "width": 400.0, "height": 200.0,
        "scaleX": 1.0, "scaleY": 1.0,
        "rotation": 0.0, "alignment": 5,
        "boundsType": "OBS_BOUNDS_NONE", "boundsAlignment": 0,
        "boundsWidth": 0.0, "boundsHeight": 0.0,
        "cropLeft": 0.0, "cropRight": 0.0,
        "cropTop": 0.0, "cropBottom": 0.0,
        "cropToBounds": False,
    }
    datos.update(cambios)
    return datos


class TransformacionFondoTest(unittest.TestCase):
    def comprobar_rect(self, obtenido, esperado):
        for valor, referencia in zip(obtenido, esperado):
            self.assertAlmostEqual(valor, referencia, delta=1.0)

    def test_una_camara_con_marco_llena_y_recorta(self):
        camara = transformacion(
            sourceWidth=800, sourceHeight=600, width=800, height=600,
            positionX=800, positionY=450, alignment=5,
            boundsType="OBS_BOUNDS_SCALE_INNER", boundsAlignment=5,
            boundsWidth=1600, boundsHeight=900)
        fondo = fondo_geometria.transformacion_fondo(camara)
        self.assertEqual(fondo["boundsType"], "OBS_BOUNDS_SCALE_OUTER")
        self.assertIs(fondo["cropToBounds"], True)
        self.assertEqual(fondo["boundsAlignment"], 5)
        self.assertEqual(fondo["rotation"], 0.0)
        self.comprobar_rect(
            geometria_fuente.rectangulo_dibujado(fondo),
            geometria_fuente.rectangulo_dibujado(camara))

    def test_una_camara_sin_marco_queda_igual(self):
        camara = transformacion(positionX=300, positionY=300, alignment=5)
        fondo = fondo_geometria.transformacion_fondo(camara)
        self.comprobar_rect(
            geometria_fuente.rectangulo_dibujado(fondo),
            geometria_fuente.rectangulo_dibujado(camara))

    def test_una_camara_girada_conserva_el_giro_y_el_rectangulo(self):
        camara = transformacion(
            positionX=300, positionY=100, rotation=90, alignment=5)
        fondo = fondo_geometria.transformacion_fondo(camara)
        self.assertEqual(fondo["rotation"], 90)
        self.comprobar_rect(
            geometria_fuente.rectangulo_dibujado(fondo),
            geometria_fuente.rectangulo_dibujado(camara))

    def test_el_rectangulo_del_fondo_es_siempre_el_dibujado_de_la_camara(self):
        camaras = (
            transformacion(),
            transformacion(positionX=300, positionY=300, alignment=0),
            transformacion(positionX=300, positionY=300, alignment=5),
            transformacion(
                sourceWidth=800, sourceHeight=600, width=800, height=600,
                positionX=800, positionY=450, alignment=0,
                boundsType="OBS_BOUNDS_SCALE_INNER", boundsAlignment=0,
                boundsWidth=1600, boundsHeight=900),
            transformacion(
                sourceWidth=800, sourceHeight=600, width=800, height=600,
                positionX=300, positionY=300,
                boundsType="OBS_BOUNDS_SCALE_OUTER",
                boundsWidth=400, boundsHeight=200, cropToBounds=True),
            transformacion(
                sourceWidth=640, sourceHeight=480, width=320, height=240,
                positionX=1260, positionY=640, scaleX=0.5, scaleY=0.5,
                cropLeft=40, cropRight=40),
            transformacion(
                sourceWidth=200, sourceHeight=400,
                positionX=800, positionY=450, rotation=30,
                boundsType="OBS_BOUNDS_SCALE_INNER", boundsAlignment=5,
                boundsWidth=1600, boundsHeight=900),
            transformacion(
                scaleX=-1, scaleY=-1, positionX=300, positionY=300,
                alignment=0),
        )
        for camara in camaras:
            with self.subTest(camara=camara):
                fondo = fondo_geometria.transformacion_fondo(camara)
                self.assertIsNotNone(fondo)
                self.comprobar_rect(
                    geometria_fuente.rectangulo_dibujado(fondo),
                    geometria_fuente.rectangulo_dibujado(camara))

    def test_sin_imagen_medible_no_hay_fondo(self):
        self.assertIsNone(fondo_geometria.transformacion_fondo(
            transformacion(sourceWidth=0, sourceHeight=0, width=0, height=0)))
        self.assertIsNone(fondo_geometria.transformacion_fondo(None))


class AlineadoTest(unittest.TestCase):
    def test_el_fondo_recien_calculado_esta_alineado(self):
        camara = transformacion(
            sourceWidth=800, sourceHeight=600, width=800, height=600,
            positionX=800, positionY=450,
            boundsType="OBS_BOUNDS_SCALE_INNER", boundsWidth=1600,
            boundsHeight=900)
        self.assertTrue(fondo_geometria.alineado(
            camara, fondo_geometria.transformacion_fondo(camara)))

    def test_un_pixel_de_diferencia_sigue_alineado(self):
        camara = transformacion(positionX=300, positionY=300, alignment=5)
        fondo = fondo_geometria.transformacion_fondo(camara)
        fondo["positionX"] += 1
        self.assertTrue(fondo_geometria.alineado(camara, fondo))

    def test_dos_pixeles_de_diferencia_no_estan_alineados(self):
        camara = transformacion(positionX=300, positionY=300, alignment=5)
        fondo = fondo_geometria.transformacion_fondo(camara)
        fondo["positionX"] += 2
        self.assertFalse(fondo_geometria.alineado(camara, fondo))

    def test_sin_fondo_no_esta_alineado(self):
        camara = transformacion(positionX=300, positionY=300)
        self.assertFalse(fondo_geometria.alineado(camara, None))

    def test_misma_posicion_pero_otro_tamano_no_esta_alineado(self):
        camara = transformacion(
            sourceWidth=800, sourceHeight=600, width=800, height=600,
            positionX=800, positionY=450)
        fondo = fondo_geometria.transformacion_fondo(camara)
        fondo["boundsType"] = "OBS_BOUNDS_SCALE_INNER"
        fondo["boundsWidth"] = 400
        fondo["boundsHeight"] = 300
        self.assertFalse(fondo_geometria.alineado(camara, fondo))


def _elemento(nombre, identificador, indice, **cambios):
    transformada = transformacion(**cambios)
    return {"sourceName": nombre, "sceneItemId": identificador,
            "sceneItemIndex": indice, "sceneItemEnabled": True,
            "sceneItemTransform": transformada}


class PedidosFondoTest(unittest.TestCase):

    def _tipos(self, pedidos):
        return [tipo for tipo, _datos in pedidos]

    def test_ya_alineado_no_pide_nada(self):
        camara = _elemento("Cámara", 1, 1)
        transformada = fondo_geometria.transformacion_fondo(
            camara["sceneItemTransform"])
        fondo = _elemento("Fondo", 2, 0)
        fondo["sceneItemTransform"] = transformada
        self.assertEqual(fondo_geometria.pedidos_fondo(
            [fondo, camara], "Cámara", "Fondo"), [])

    def test_corrige_el_indice_si_otra_fuente_quedo_en_medio(self):
        medio = _elemento("Juego", 3, 1)
        camara = _elemento("Cámara", 1, 2)
        fondo = _elemento("Fondo", 2, 0)
        fondo["sceneItemTransform"] = fondo_geometria.transformacion_fondo(
            camara["sceneItemTransform"])
        pedidos = fondo_geometria.pedidos_fondo(
            [fondo, medio, camara], "Cámara", "Fondo")
        self.assertEqual(self._tipos(pedidos), ["SetSceneItemIndex"])
        self.assertEqual(pedidos[0][1]["sceneItemIndex"], 1)
        self.assertEqual(pedidos[0][1]["sceneItemId"], 2)

    def test_corrige_el_tamano_y_deja_el_indice(self):
        camara = _elemento("Cámara", 1, 1, boundsType="OBS_BOUNDS_SCALE_INNER",
                           boundsWidth=1600, boundsHeight=900,
                           sourceWidth=800, sourceHeight=600)
        fondo = _elemento("Fondo", 2, 0)
        pedidos = fondo_geometria.pedidos_fondo([fondo, camara],
                                                "Cámara", "Fondo")
        self.assertEqual(self._tipos(pedidos), ["SetSceneItemTransform"])
        self.assertEqual(pedidos[0][1]["sceneItemTransform"]["boundsType"],
                         "OBS_BOUNDS_SCALE_OUTER")

    def test_copia_la_visibilidad_si_difiere(self):
        camara = _elemento("Cámara", 1, 1)
        camara["sceneItemEnabled"] = False
        fondo = _elemento("Fondo", 2, 0)
        fondo["sceneItemTransform"] = fondo_geometria.transformacion_fondo(
            camara["sceneItemTransform"])
        pedidos = fondo_geometria.pedidos_fondo([fondo, camara],
                                                "Cámara", "Fondo")
        self.assertEqual(self._tipos(pedidos), ["SetSceneItemEnabled"])
        self.assertFalse(pedidos[0][1]["sceneItemEnabled"])

    def test_sin_la_camara_o_sin_el_fondo_no_pide_nada(self):
        camara = _elemento("Cámara", 1, 1)
        self.assertEqual(fondo_geometria.pedidos_fondo(
            [camara], "Cámara", "Fondo"), [])
        self.assertEqual(fondo_geometria.pedidos_fondo(
            [_elemento("Fondo", 2, 0)], "Cámara", "Fondo"), [])


if __name__ == "__main__":
    unittest.main()
