# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Cómo se arma el enlace al formulario de incidencias de GitHub."""

import unittest
from urllib.parse import parse_qs, urlparse

from guyrapu.core import config, enlace_incidencia


class TestEnlace(unittest.TestCase):

    def test_los_campos_y_el_titulo_van_codificados_con_su_id(self):
        primera = "Falla al abrir el chat " + "x" * 80
        descripcion = primera + "\nSolo pasa con el chat conectado."
        url, con_informe = enlace_incidencia.enlace(
            descripcion, "Que el chat siga abierto.", "INFORME")
        self.assertTrue(con_informe)
        self.assertTrue(url.startswith(
            config.URL_REPOSITORIO + "/issues/new?template=problema.yml"))
        datos = parse_qs(urlparse(url).query)
        self.assertEqual(datos["que-paso"], [descripcion])
        self.assertEqual(datos["que-esperabas"],
                         ["Que el chat siga abierto."])
        self.assertEqual(datos["informe"], ["INFORME"])
        self.assertEqual(datos["title"], [primera[:80]])

    def test_sin_espacio_la_url_no_lleva_el_informe_y_entra_en_el_tope(self):
        url, con_informe = enlace_incidencia.enlace(
            "Se rompe", "Que no se rompa", "x" * 9000)
        self.assertFalse(con_informe)
        self.assertNotIn("informe", parse_qs(urlparse(url).query))
        self.assertLessEqual(len(url), 8000)

    def test_texto_con_acentos_saltos_ampersand_y_numeral_vuelve_igual(self):
        descripcion = "No abre: ñandú & #1\nSegunda línea"
        esperabas = "Que abra & cierre\nsin errores"
        informe = "Informe con ñ, & y #2\notra línea"
        url, con_informe = enlace_incidencia.enlace(
            descripcion, esperabas, informe)
        self.assertTrue(con_informe)
        datos = parse_qs(urlparse(url).query)
        self.assertEqual(datos["que-paso"], [descripcion])
        self.assertEqual(datos["que-esperabas"], [esperabas])
        self.assertEqual(datos["informe"], [informe])

    def test_el_texto_copiado_lleva_lo_escrito_y_el_informe_en_orden(self):
        self.assertEqual(
            enlace_incidencia.texto_completo("A", "B", "C"),
            "Descripción del problema:\nA\n\n"
            "Resultado esperado:\nB\n\nC")


if __name__ == "__main__":
    unittest.main()
