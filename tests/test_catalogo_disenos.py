# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas del catálogo de diseños elegibles para una escena."""

import tempfile
import unittest
from pathlib import Path

from guyrapu.core import idioma
from guyrapu.core.idioma import _
from guyrapu.obs import (catalogo_disenos, disenos_escena, disenos_fabrica,
                         disenos_guardados, disposiciones_propias)
from tests.rutas_temporales import redirigir_rutas

DISPOSICION = {
    "escena": "Escena",
    "ancho": 1920,
    "alto": 1080,
    "fuentes": [],
}


def _fuentes():
    return [
        disenos_escena.Fuente("Cámara", "camara"),
        disenos_escena.Fuente("Juego", "otra"),
    ]


class CatalogoDisenosTest(unittest.TestCase):

    def setUp(self):
        idioma.instalar("es")
        self.addCleanup(idioma._reiniciar)
        self.temporal = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporal.cleanup)
        parche = redirigir_rutas(Path(self.temporal.name))
        parche.__enter__()
        self.addCleanup(parche.__exit__, None, None, None)

    def _fabrica(self, nombre):
        return next(
            entrada for entrada in catalogo_disenos.entradas()
            if entrada.tipo == catalogo_disenos.FABRICA
            and entrada.nombre == _(nombre))

    def test_p1_ordena_fabrica_guardados_y_disposiciones_con_su_tipo(self):
        disenos_guardados.guardar_diseno(
            "Mi diseño", disenos_escena.Diseno(clase="pantalla_completa"))
        disposiciones_propias.guardar("Foto", dict(DISPOSICION))
        entradas = catalogo_disenos.entradas()
        fabrica = [_(item.nombre) for item in disenos_fabrica.FABRICA]
        self.assertEqual([entrada.nombre for entrada in entradas],
                         fabrica + ["Mi diseño", "Foto"])
        self.assertEqual(
            [entrada.tipo for entrada in entradas],
            [catalogo_disenos.FABRICA] * len(fabrica)
            + [catalogo_disenos.GUARDADO, catalogo_disenos.DISPOSICION])

    def test_p1_sin_disposiciones_y_con_guardados_dados(self):
        disposiciones_propias.guardar("Foto", dict(DISPOSICION))
        guardado = disenos_escena.Diseno(clase="dividida")
        entradas = catalogo_disenos.entradas(
            guardados=[("Dado", guardado)], con_disposiciones=False)
        self.assertEqual(
            [(entrada.tipo, entrada.nombre) for entrada in entradas],
            [(catalogo_disenos.FABRICA, _(item.nombre))
             for item in disenos_fabrica.FABRICA]
            + [(catalogo_disenos.GUARDADO, "Dado")])
        self.assertIs(entradas[-1].diseno, guardado)

    def test_p2_completa_fabrica_con_el_papel_de_cada_lugar(self):
        diseno = catalogo_disenos.completar(
            self._fabrica("Imagen en imagen"), _fuentes())
        self.assertEqual((diseno.principal, diseno.secundaria),
                         ("Juego", "Cámara"))

    def test_p2_completa_guardado_con_el_papel_principal_en_cada_lugar(self):
        guardado = disenos_escena.Diseno(clase="dividida")
        entrada = next(
            entrada for entrada in catalogo_disenos.entradas(
                guardados=[("Mío", guardado)], con_disposiciones=False)
            if entrada.nombre == "Mío")
        diseno = catalogo_disenos.completar(entrada, _fuentes())
        self.assertEqual((diseno.izquierda, diseno.derecha),
                         ("Juego", "Cámara"))

    def test_p3_nombre_de_fabrica_original_y_traducido(self):
        fabrica = disenos_fabrica.FABRICA[0]
        carpeta = Path(__file__).resolve().parents[1] / "idiomas"
        anterior = idioma.idioma_actual()
        try:
            idioma.instalar("en", carpeta)
            traducido = _(fabrica.nombre)
            self.assertNotEqual(traducido, fabrica.nombre)
            self.assertTrue(catalogo_disenos.ocupado(fabrica.nombre))
            self.assertTrue(catalogo_disenos.ocupado(traducido))
        finally:
            idioma.instalar(anterior)
        self.assertEqual(idioma.idioma_actual(), anterior)

    def test_p3_nombre_de_guardado_y_disposicion_se_normaliza(self):
        disenos_guardados.guardar_diseno(
            "Mi diseño", disenos_escena.Diseno(clase="pantalla_completa"))
        disposiciones_propias.guardar("Foto", dict(DISPOSICION))
        self.assertTrue(catalogo_disenos.ocupado("  mi diseño  "))
        self.assertTrue(catalogo_disenos.ocupado("FOTO"))
        self.assertFalse(catalogo_disenos.ocupado("Otro"))

    def test_p2_la_disposicion_lleva_su_nombre_y_el_tipo_al_final(self):
        disposiciones_propias.guardar("Foto", dict(DISPOSICION))
        entrada = next(
            entrada for entrada in catalogo_disenos.entradas()
            if entrada.tipo == catalogo_disenos.DISPOSICION)
        self.assertEqual(entrada.etiqueta, "Foto, disposición guardada")


if __name__ == "__main__":
    unittest.main()
