# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de la galería de fondos de fábrica: la tabla y sus archivos."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from babel.messages import pofile

from guyrapu.core import paths
from guyrapu.core import rutas_fondos
from guyrapu.obs import formas_fondo
from guyrapu.obs import galeria_fondos
from scripts import generar_fondos
from scripts import traducciones


def _gris(imagen):
    """La imagen como una matriz de gris reducida a 160 x 90."""
    import cv2
    gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)
    return cv2.resize(gris, (160, 90))


def _diferencia_media(primero, segundo):
    """Diferencia media entre dos cuadros de gris, en la escala de 0 a 255."""
    import numpy as np
    return float(np.abs(primero.astype(float) - segundo.astype(float)).mean())



class TestTabla(unittest.TestCase):

    def test_p1_la_tabla_tiene_cuatro_imagenes_y_dos_videos(self):
        self.assertEqual(len(galeria_fondos.FONDOS), 6)
        self.assertEqual(
            [fondo.modo for fondo in galeria_fondos.FONDOS],
            ["imagen"] * 4 + ["video"] * 2)
        self.assertEqual(
            len({fondo.id for fondo in galeria_fondos.FONDOS}), 6)

    def test_p1_cada_archivo_corresponde_a_su_modo(self):
        for fondo in galeria_fondos.FONDOS:
            with self.subTest(fondo=fondo.id):
                self.assertEqual(
                    formas_fondo.modo_de_archivo(fondo.archivo), fondo.modo)

    def test_p1_cada_fondo_da_la_ruta_instalada_de_su_archivo(self):
        with tempfile.TemporaryDirectory() as tmp:
            instalacion = Path(tmp)
            with mock.patch.object(paths, "carpeta_instalacion",
                                   return_value=instalacion):
                for fondo in galeria_fondos.FONDOS:
                    with self.subTest(fondo=fondo.id):
                        self.assertEqual(
                            galeria_fondos.ruta(fondo),
                            instalacion / "fondos" / fondo.archivo)

    def test_p1_nombres_y_descripciones_estan_traducidos_al_ingles(self):
        ruta = traducciones.ruta_po(traducciones.CARPETA_IDIOMAS, "en")
        with ruta.open("rb") as archivo:
            catalogo = pofile.read_po(archivo)
        for fondo in galeria_fondos.FONDOS:
            for texto in (fondo.nombre, fondo.descripcion):
                with self.subTest(fondo=fondo.id, texto=texto):
                    mensaje = catalogo.get(texto)
                    self.assertIsNotNone(mensaje)
                    self.assertTrue(mensaje.string)
                    self.assertNotIn("fuzzy", mensaje.flags)


class TestArchivos(unittest.TestCase):
    def test_p5_cada_entrada_tiene_su_archivo_y_no_sobra_ninguno(self):
        carpeta = rutas_fondos.carpeta_fondos()
        self.assertTrue(carpeta.is_dir(), f"falta la carpeta {carpeta}")
        presentes = {ruta.name for ruta in carpeta.iterdir() if ruta.is_file()}
        esperados = {fondo.archivo for fondo in galeria_fondos.FONDOS}
        self.assertEqual(sorted(esperados - presentes), [],
                         "faltan archivos de la tabla")
        self.assertEqual(sorted(presentes - esperados), [],
                         "hay archivos sin entrada en la tabla")

    def test_p3_cada_video_se_mueve_entre_la_ida_y_la_vuelta(self):
        import cv2
        for fondo in galeria_fondos.FONDOS:
            if fondo.modo != "video":
                continue
            with self.subTest(fondo=fondo.id):
                captura = cv2.VideoCapture(str(
                    rutas_fondos.carpeta_fondos() / fondo.archivo))
                try:
                    cuadros = []
                    for numero in (0, 144):
                        captura.set(cv2.CAP_PROP_POS_FRAMES, numero)
                        leido, imagen = captura.read()
                        self.assertTrue(leido, f"no se pudo leer el cuadro {numero}")
                        cuadros.append(_gris(imagen))
                finally:
                    captura.release()
                diferencia = _diferencia_media(*cuadros)
                self.assertGreaterEqual(
                    diferencia, 3.0,
                    f"{fondo.archivo} no se mueve: la diferencia es {diferencia:.2f}")

    def test_p2_los_lineales_llegan_al_segundo_color_en_el_borde(self):
        import cv2
        linea = (0, 160, 320, 480, 640, 800, 960, 1120, 1279)
        lineales = [
            fondo for fondo in galeria_fondos.FONDOS
            if fondo.modo == "imagen"
            and generar_fondos.PARAMETROS[fondo.id]["tipo"] == "linear"]
        self.assertTrue(lineales)
        for fondo in lineales:
            with self.subTest(fondo=fondo.id):
                imagen = cv2.imread(str(
                    rutas_fondos.carpeta_fondos() / fondo.archivo),
                    cv2.IMREAD_GRAYSCALE)
                fila = [int(imagen[360, x]) for x in linea]
                saltos = [segundo - primero
                          for primero, segundo in zip(fila, fila[1:])]
                self.assertTrue(
                    all(salto > 0 for salto in saltos),
                    f"{fondo.archivo} no crece de forma pareja: {fila}")
                self.assertLessEqual(
                    max(saltos) - min(saltos), 12,
                    f"{fondo.archivo} crece a saltos: {fila}")


if __name__ == "__main__":
    unittest.main()
