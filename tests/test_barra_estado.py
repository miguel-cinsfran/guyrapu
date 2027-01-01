# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de los anchos y los textos de la barra de estado (sin ventanas)."""

import unittest

from guyrapu.ui.barra_estado import anchos_barra_estado, textos_barra_estado


def medir(texto):
    return len(texto) * 7


class TestAnchosBarraEstado(unittest.TestCase):

    def test_devuelve_cuatro_anchos(self):
        self.assertEqual(len(anchos_barra_estado(medir)), 4)

    def test_estado_y_voz_son_proporcionales(self):
        anchos = anchos_barra_estado(medir)
        self.assertLess(anchos[0], 0)
        self.assertLess(anchos[1], 0)

    def test_la_voz_tiene_una_vez_y_media_el_lugar_del_estado(self):
        estado, voz, *_ = anchos_barra_estado(medir)
        self.assertGreaterEqual(voz / estado, 1.5)

    def test_fijos_miden_la_muestra_mas_el_margen(self):
        anchos = anchos_barra_estado(medir)
        muestras = {2: "Cola: 9999, leídos: 99999",
                    3: "Super Chats: 999 (US$99999.99)"}
        for indice, muestra in muestras.items():
            self.assertEqual(anchos[indice], medir(muestra) + 24)

    def test_usa_la_funcion_medir_recibida(self):
        anchos = anchos_barra_estado(len)
        self.assertEqual(anchos[3],
                         len("Super Chats: 999 (US$99999.99)") + 24)


class TestTextosBarraEstado(unittest.TestCase):

    def test_cuatro_campos_con_los_siete_datos_de_hoy(self):
        textos = textos_barra_estado(
            conectado=True, titulo="Charla con la comunidad", silenciada=False,
            voz="Sabina", velocidad=4, volumen=100, cola=3, leidos=120,
            superchats="Super Chats: 2 (US$5.00)", mostrar_superchats=True)
        self.assertEqual(textos, [
            "Conectado: Charla con la comunidad",
            "Voz: Sabina, velocidad 4, volumen 100 %",
            "Cola: 3, leídos: 120",
            "Super Chats: 2 (US$5.00)",
        ])

    def test_desconectado_y_sin_superchats(self):
        textos = textos_barra_estado(
            conectado=False, titulo="", silenciada=False, voz="Sabina",
            velocidad=4, volumen=100, cola=0, leidos=0,
            superchats="Super Chats: 0", mostrar_superchats=False)
        self.assertEqual(textos[0], "Desconectado")
        self.assertEqual(textos[3], "")

    def test_lectura_silenciada_se_anuncia_en_el_estado(self):
        textos = textos_barra_estado(
            conectado=False, titulo="", silenciada=True, voz="Sabina",
            velocidad=4, volumen=100, cola=0, leidos=0,
            superchats="", mostrar_superchats=True)
        self.assertEqual(textos[0], "Desconectado [lectura silenciada]")

    def test_dato_ilegible_sale_con_la_raya(self):
        textos = textos_barra_estado(
            conectado=True, titulo="", silenciada=False, voz=None,
            velocidad=None, volumen=None, cola=None, leidos=None,
            superchats="", mostrar_superchats=True)
        self.assertEqual(textos[1], "Sin voz elegida")
        self.assertEqual(textos[2], "Cola: —, leídos: —")

    def test_p6_sin_voz_elegida_es_el_mismo_texto_en_la_barra(self):
        for voz in ("", None, "—"):
            with self.subTest(voz=voz):
                textos = textos_barra_estado(
                    conectado=True, titulo="", silenciada=False, voz=voz,
                    velocidad=4, volumen=100, cola=0, leidos=0,
                    superchats="", mostrar_superchats=True)
                self.assertEqual(textos[1], "Sin voz elegida")

    def test_conectando_reemplaza_a_desconectado(self):
        textos = textos_barra_estado(
            conectado=False, titulo="", silenciada=False, voz="Sabina",
            velocidad=4, volumen=100, cola=0, leidos=0,
            superchats="", mostrar_superchats=True, conectando=True)
        self.assertEqual(textos[0], "Conectando")
        silenciada = textos_barra_estado(
            conectado=False, titulo="", silenciada=True, voz="Sabina",
            velocidad=4, volumen=100, cola=0, leidos=0,
            superchats="", mostrar_superchats=True, conectando=True)
        self.assertEqual(silenciada[0], "Conectando [lectura silenciada]")

    def test_p6_titulo_cortado_termina_en_puntos_suspensivos(self):
        de_35 = "a" * 35
        textos = textos_barra_estado(
            conectado=True, titulo=de_35, silenciada=False, voz="Sabina",
            velocidad=4, volumen=100, cola=0, leidos=0,
            superchats="", mostrar_superchats=True)
        self.assertEqual(textos[0], f"Conectado: {de_35}")
        self.assertNotIn("...", textos[0])
        de_36 = "b" * 36
        textos = textos_barra_estado(
            conectado=True, titulo=de_36, silenciada=False, voz="Sabina",
            velocidad=4, volumen=100, cola=0, leidos=0,
            superchats="", mostrar_superchats=True)
        self.assertEqual(textos[0], "Conectado: " + "b" * 32 + "...")
        self.assertTrue(textos[0].endswith("..."))


if __name__ == "__main__":
    unittest.main()
