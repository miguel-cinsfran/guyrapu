# Copyright (C) 2026 Miguel Ángel Insfrán Caballero. Condiciones adicionales en NOTICE.
# SPDX-License-Identifier: GPL-3.0-only
"""Pruebas de las secciones y las páginas del manual para la IA."""

import re
import tempfile
import unittest
from pathlib import Path

from guyrapu.mcp import guia
from tests.rutas_temporales import redirigir_rutas

MANUAL = (
    "# Guyrapu\n"
    "\n"
    "## <a id=\"chat\"></a>El chat\n"
    "Texto del chat.\n"
    "### Eventos\n"
    "Más texto.\n"
    "## Voces\n"
    "Texto de voces.\n"
)


class TestSecciones(unittest.TestCase):

    def test_saca_los_titulos_de_nivel_dos_sin_ancla(self):
        self.assertEqual(guia.secciones(MANUAL), ["El chat", "Voces"])

    def test_los_de_nivel_tres_quedan_dentro(self):
        self.assertNotIn("Eventos", guia.secciones(MANUAL))

    def test_el_cuerpo_va_del_titulo_al_siguiente(self):
        cuerpo = guia.cuerpo(MANUAL, "El chat")
        self.assertTrue(cuerpo.startswith("## El chat"))
        self.assertIn("### Eventos", cuerpo)
        self.assertNotIn("Voces", cuerpo)

    def test_una_seccion_que_no_existe_no_tiene_cuerpo(self):
        self.assertIsNone(guia.cuerpo(MANUAL, "No existe"))

    def test_el_cuerpo_quita_el_ancla_html_en_cualquier_linea(self):
        texto = (
            "# Guyrapu\n"
            "## <a id=\"panel-obs\"></a>Panel de OBS\n"
            "Texto.\n"
            "### <a id=\"general\"></a>General\n"
            "Más texto.\n"
        )
        cuerpo = guia.cuerpo(texto, "Panel de OBS")
        self.assertNotIn("<a", cuerpo)
        self.assertIn("## Panel de OBS", cuerpo)
        self.assertIn("### General", cuerpo)
        self.assertNotIn("<a", guia.pagina(cuerpo, 1))


class TestPagina(unittest.TestCase):

    def test_una_seccion_corta_avisa_que_son_todas_las_lineas(self):
        pagina = guia.pagina("uno\ndos", 1)
        self.assertTrue(pagina.endswith("(Lines 1 to 2 of 2.)"), pagina)

    def test_desde_mas_alla_del_final_dice_cuantas_hay(self):
        self.assertEqual(guia.pagina("uno\ndos", 9),
                         "(There are 2 lines: none from 9.)")

    def test_pagina_por_peso_y_sigue_donde_corresponde(self):
        lineas = [f"linea {numero:04d} " + "x" * 190 for numero in range(1, 601)]
        texto = "\n".join(lineas)
        primera = guia.pagina(texto, 1)
        self.assertLessEqual(len(primera.encode("utf-8")),
                             guia.MOST_BYTES + 200)
        coincidencia = re.search(r"the rest from (\d+)", primera)
        self.assertIsNotNone(coincidencia, primera[-120:])
        segunda = guia.pagina(texto, int(coincidencia.group(1)))
        self.assertNotEqual(primera, segunda)

    def test_la_ultima_pagina_cierra_sin_resto(self):
        texto = "\n".join(f"linea {numero}" for numero in range(1, 601))
        desde = 1
        for _ in range(100):
            pagina = guia.pagina(texto, desde)
            coincidencia = re.search(r"the rest from (\d+)", pagina)
            if coincidencia is None:
                self.assertIn("(Lines ", pagina)
                self.assertTrue(pagina.endswith(".)"), pagina)
                return
            desde = int(coincidencia.group(1))
        self.fail("la paginación no terminó")

    def test_una_linea_mas_larga_que_la_pagina_se_corta_y_lo_dice(self):
        texto = "a" * (guia.MOST_BYTES + 10)
        pagina = guia.pagina(texto, 1)
        self.assertIn(" (cut here: the line goes on for 10 bytes more)", pagina)
        self.assertIn("(Lines 1 to 1 of 1.)", pagina)


class TestLeer(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.raiz = Path(self._tmp.name)
        (self.raiz / "docs" / "es").mkdir(parents=True)
        (self.raiz / "docs" / "en").mkdir(parents=True)
        (self.raiz / "docs" / "es" / "MANUAL.md").write_text(
            "# Manual en español\n## Uno\n", encoding="utf-8")
        (self.raiz / "docs" / "en" / "MANUAL.md").write_text(
            "# Manual in English\n## One\n", encoding="utf-8")

    def test_lee_el_idioma_de_la_interfaz(self):
        with redirigir_rutas(self.raiz):
            self.assertIn("English", guia.leer("en"))
            self.assertIn("español", guia.leer("es"))

    def test_sin_manual_del_idioma_cae_al_español(self):
        with redirigir_rutas(self.raiz):
            self.assertIn("español", guia.leer("fr"))


if __name__ == "__main__":
    unittest.main()
