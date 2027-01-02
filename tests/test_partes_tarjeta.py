# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Qué dice cada renglón de una tarjeta y qué papel tiene cada tramo."""

import unittest
from types import SimpleNamespace

from guyrapu.interaction import partes_tarjeta as partes
from guyrapu.interaction.partes_tarjeta import (
    CANTIDAD, NOMBRE, NORMAL, SECUNDARIO, TITULO, Renglon, Tramo)


def _textos(renglones):
    return [[(tramo.texto, tramo.papel) for tramo in renglon.tramos]
            for renglon in renglones]


class DePlantillaTest(unittest.TestCase):
    def test_alerta_con_nombre_cantidad_y_mensaje_en_renglon_propio(self):
        renglones = partes.de_plantilla(
            "{usuario} envió un Super Chat de {cantidad}: {texto}",
            {"usuario": "Ana", "cantidad": "$5",
             "texto": "¡Gracias por los directos!"})
        self.assertEqual(_textos(renglones), [
            [("Ana", NOMBRE), (" envió un Super Chat de ", SECUNDARIO),
             ("$5", CANTIDAD)],
            [("¡Gracias por los directos!", NORMAL)],
        ])

    def test_mensaje_vacio_no_deja_renglon_ni_dos_puntos_sueltos(self):
        renglones = partes.de_plantilla(
            "{usuario} envió un Super Chat de {cantidad}: {texto}",
            {"usuario": "Ana", "cantidad": "$5", "texto": ""})
        self.assertEqual(_textos(renglones), [
            [("Ana", NOMBRE), (" envió un Super Chat de ", SECUNDARIO),
             ("$5", CANTIDAD)],
        ])

    def test_texto_en_el_medio_se_queda_en_su_lugar(self):
        renglones = partes.de_plantilla(
            "{usuario} dice {texto} y listo",
            {"usuario": "Ana", "texto": "hola"})
        self.assertEqual(_textos(renglones), [
            [("Ana", NOMBRE), (" dice ", SECUNDARIO), ("hola", NORMAL),
             (" y listo", SECUNDARIO)],
        ])

    def test_sin_variables_va_entera_en_papel_normal(self):
        renglones = partes.de_plantilla("Hola a todos", {})
        self.assertEqual(_textos(renglones), [[("Hola a todos", NORMAL)]])

    def test_sin_nombre_ni_cantidad_el_texto_alrededor_es_normal(self):
        renglones = partes.de_plantilla("Gracias {texto}",
                                        {"texto": "por venir"})
        self.assertEqual(_textos(renglones), [
            [("Gracias", NORMAL)],
            [("por venir", NORMAL)],
        ])

    def test_mensaje_del_publico_que_dice_usuario_no_se_reemplaza(self):
        renglones = partes.de_plantilla(
            "{usuario} pregunta: {texto}",
            {"usuario": "Ana", "texto": "{usuario}"})
        self.assertEqual(_textos(renglones), [
            [("Ana", NOMBRE), (" pregunta", SECUNDARIO)],
            [("{usuario}", NORMAL)],
        ])

    def test_valores_con_saltos_de_linea_se_aplanan(self):
        renglones = partes.de_plantilla("{texto}", {"texto": "uno\ndos"})
        self.assertEqual(_textos(renglones), [[("uno dos", NORMAL)]])

    def test_plantilla_vacia_no_deja_renglones(self):
        self.assertEqual(partes.de_plantilla("{texto}", {"texto": ""}), ())


class DeTextoTest(unittest.TestCase):
    def test_cada_renglon_del_texto_va_en_papel_normal(self):
        renglones = partes.de_texto("Primero\n\nSegundo")
        self.assertEqual(_textos(renglones), [
            [("Primero", NORMAL)], [("Segundo", NORMAL)]])

    def test_texto_vacio_no_deja_renglones(self):
        self.assertEqual(partes.de_texto(""), ())


class DePiezaTest(unittest.TestCase):
    def test_usa_las_partes_de_la_pieza_cuando_las_trae(self):
        renglon = Renglon((Tramo("Ana", NOMBRE),))
        pieza = SimpleNamespace(texto="Ana", datos={"partes": (renglon,)})
        self.assertEqual(partes.de_pieza(pieza), (renglon,))

    def test_sin_partes_arma_los_renglones_del_texto(self):
        pieza = SimpleNamespace(texto="uno\ndos", datos={})
        self.assertEqual(_textos(partes.de_pieza(pieza)),
                         [[("uno", NORMAL)], [("dos", NORMAL)]])


class RenglonTest(unittest.TestCase):
    def test_los_renglones_nuevos_nacen_sin_valor_ni_barra(self):
        renglon = partes.de_texto("x")[0]
        self.assertEqual(renglon.valor, "")
        self.assertIsNone(renglon.fraccion)
        self.assertEqual(renglon.escala, 1.0)
        self.assertEqual(TITULO, "titulo")


if __name__ == "__main__":
    unittest.main()
